#!/usr/bin/env python3
"""Upgrades regional 1x1 deg DEM tiles in kairn-regions-data to Copernicus GLO-30 1-arcsec (3601x3601, ~30 m)."""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import copernicus_glo30_to_hgt as glo30
import regions_catalog as rc

RAW_HGT_BYTES_1S = glo30.RAW_HGT_BYTES_1S  # 25,934,402 bytes


def tile_filename(la: int, lo: int) -> str:
    return f"{glo30.tile_stem(la, lo)}.hgt"


def region_tile_coords(reg: dict) -> list[tuple[int, int]]:
    coords = set()
    for la, lo in reg.get("tiles", []):
        coords.add((int(la), int(lo)))
    for la, lo in reg.get("horizon_tiles", []):
        coords.add((int(la), int(lo)))
    return sorted(coords)


def pending_tiles_for_country(country: str, manifest: dict) -> list[tuple[int, int]]:
    tiles_meta = manifest.get("tiles", {})
    coords = set()
    for reg in rc.REGIONS:
        if reg["country"] != country:
            continue
        for c in region_tile_coords(reg):
            tname = tile_filename(c[0], c[1])
            if tiles_meta.get(tname, {}).get("raw_size") != RAW_HGT_BYTES_1S:
                coords.add(c)
    return sorted(coords)


def download_skadi_srtm1_gz(la: int, lo: int) -> bytes | None:
    ns = f"N{la:02d}" if la >= 0 else f"S{-la:02d}"
    stem = glo30.tile_stem(la, lo)
    url = f"https://s3.amazonaws.com/elevation-tiles-prod/skadi/{ns}/{stem}.hgt.gz"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Kairn-GLO30-Builder/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            gz_bytes = resp.read()
        raw = gzip.decompress(gz_bytes)
        if len(raw) == RAW_HGT_BYTES_1S:
            return raw
    except Exception:
        return None
    return None


def cmd_check_only(args: argparse.Namespace) -> None:
    manifest = json.load(open(args.manifest, encoding="utf-8"))
    country_arg = (args.country or "all_pending").strip().lower() or "all_pending"
    if country_arg.startswith("country:"):
        country_arg = country_arg.split(":", 1)[1].strip() or "all_pending"
    if country_arg in ("all", "all_pending"):
        candidates = list(rc.COUNTRIES)
    else:
        if country_arg not in rc.COUNTRIES:
            raise SystemExit(f"Unknown country '{country_arg}'. Available: {', '.join(rc.COUNTRIES)}")
        candidates = [country_arg]

    countries_to_upgrade = []
    for c in candidates:
        pending = pending_tiles_for_country(c, manifest)
        if pending:
            countries_to_upgrade.append(c)
            print(f"  [UPGRADE] {c:16s} -> {len(pending)} tiles need GLO-30", flush=True)
        else:
            print(f"  [OK     ] {c:16s} -> all tiles already GLO-30", flush=True)

    has_updates = "true" if countries_to_upgrade else "false"
    matrix_json = json.dumps(countries_to_upgrade)
    print(f"has_updates={has_updates}, countries_matrix={matrix_json}", flush=True)
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as f:
            f.write(f"has_updates={has_updates}\n")
            f.write(f"countries_matrix={matrix_json}\n")


def cmd_build_country(args: argparse.Namespace) -> None:
    country = args.build_country
    manifest = json.load(open(args.manifest, encoding="utf-8"))
    pending = pending_tiles_for_country(country, manifest)
    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)
    cog_cache = os.path.join(args.work_dir, "cog_cache")
    os.makedirs(cog_cache, exist_ok=True)

    if not pending:
        print(f"All tiles for '{country}' are already GLO-30.", flush=True)
        with open(args.meta_out, "w", encoding="utf-8") as f:
            json.dump({"tiles": {}}, f, indent=2)
        return

    print(f"Building {len(pending)} GLO-30 tiles for '{country}'...", flush=True)

    # Prefetch needed COGs + East/South/SE neighbors for seamless 1-pixel borders
    cog_coords = set()
    for la, lo in pending:
        cog_coords.update([(la, lo), (la, lo + 1), (la - 1, lo), (la - 1, lo + 1)])

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(glo30.download_cog, la, lo, cog_cache) for la, lo in sorted(cog_coords)]
        for fut in concurrent.futures.as_completed(futs):
            try:
                fut.result()
            except Exception:
                pass

    decoded_cache: dict = {}
    tiles_meta = {}
    release_base = f"https://github.com/{args.repo}/releases/download/{args.release_tag}"

    for idx, (la, lo) in enumerate(pending, 1):
        tname = tile_filename(la, lo)
        asset_name = f"tiles__{tname}.gz"
        out_gz = os.path.join(args.out_dir, asset_name)

        raw_bytes = None
        source_tag = "glo30"
        try:
            raw_bytes, _ = glo30.build_grid_registered_hgt_bytes(la, lo, cog_cache, decoded_cache)
        except Exception as exc:
            print(f"  [{idx}/{len(pending)}] {tname}: GLO-30 COG error ({exc}), trying Skadi SRTM1...", flush=True)
            raw_bytes = None

        if raw_bytes is None or len(raw_bytes) != RAW_HGT_BYTES_1S:
            raw_bytes = download_skadi_srtm1_gz(la, lo)
            source_tag = "srtm1_skadi"

        if raw_bytes is None or len(raw_bytes) != RAW_HGT_BYTES_1S:
            print(f"  [{idx}/{len(pending)}] {tname}: absent in GLO-30 & Skadi (keeping existing)", flush=True)
            continue

        gz_bytes = gzip.compress(raw_bytes, compresslevel=6)
        with open(out_gz, "wb") as f:
            f.write(gz_bytes)
        sha = hashlib.sha256(gz_bytes).hexdigest()
        tiles_meta[tname] = {
            "url": f"{release_base}/{asset_name}",
            "size": len(gz_bytes),
            "raw_size": RAW_HGT_BYTES_1S,
            "sha256": sha,
        }
        print(f"  [{idx}/{len(pending)}] {tname} ({source_tag}) -> {len(gz_bytes) / 1024 / 1024:.2f} MB", flush=True)

        # Keep decoded_cache bounded to avoid OOM on large countries
        if len(decoded_cache) > 16:
            decoded_cache.clear()

    with open(args.meta_out, "w", encoding="utf-8") as f:
        json.dump({"tiles": tiles_meta}, f, ensure_ascii=False, indent=2)
    print(f"Built {len(tiles_meta)}/{len(pending)} GLO-30 tiles for '{country}'.", flush=True)


def cmd_merge_meta(args: argparse.Namespace) -> None:
    manifest = json.load(open(args.manifest, encoding="utf-8"))
    merged = 0
    for fname in sorted(os.listdir(args.merge_meta)):
        if not fname.endswith(".json"):
            continue
        data = json.load(open(os.path.join(args.merge_meta, fname), encoding="utf-8"))
        t = data.get("tiles", {})
        manifest.setdefault("tiles", {}).update(t)
        merged += len(t)
    manifest["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(args.manifest, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"Merged {merged} GLO-30 tile entries into {args.manifest}.", flush=True)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--check-only", action="store_true")
    p.add_argument("--build-country", type=str)
    p.add_argument("--merge-meta", type=str)
    p.add_argument("--manifest", required=True)
    p.add_argument("--country", default="all_pending")
    p.add_argument("--github-output", default="")
    p.add_argument("--out-dir", default="build/assets")
    p.add_argument("--meta-out", default="build/meta_tiles.json")
    p.add_argument("--work-dir", default="build/work")
    p.add_argument("--release-tag", default="regions-latest")
    p.add_argument("--repo", default="serdispatcher/kairn-regions-data")
    args = p.parse_args()

    if args.check_only:
        cmd_check_only(args)
    elif args.build_country:
        cmd_build_country(args)
    elif args.merge_meta:
        cmd_merge_meta(args)
    else:
        p.error("Specify --check-only, --build-country, or --merge-meta")


if __name__ == "__main__":
    main()
