"""Self-contained OSM + GeoNames + SRTM offline vector pack builder for kairn-regions-data.

Uses only Python 3 standard library, `osmium` CLI, and `curl`.
"""
import array
import collections
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import json
import math
import os
import random
import struct
import subprocess
import sys
import time
import urllib.request
import zipfile

from regions_catalog import CURATED_PEAKS, CURATED_PEAK_LOCALIZED_NAMES, format_hgt_name

USER_AGENT = "KairnRegionsSync/1.0"
PACK_SCHEMA_VERSION = 4


def fetch_geofabrik_timestamp(pbf_url):
    """Returns ISO-8601 UTC timestamp string (YYYY-MM-DDTHH:MM:SSZ) for a Geofabrik extract, or None."""
    state_url = pbf_url.replace("-latest.osm.pbf", "-updates/state.txt")
    for attempt in range(3):
        try:
            req = urllib.request.Request(state_url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read().decode("utf-8", "ignore")
            for line in body.splitlines():
                if line.startswith("timestamp="):
                    raw_ts = line.split("=", 1)[1].strip().replace("\\:", ":").rstrip("\r")
                    dt = parse_iso_utc(raw_ts)
                    if dt is not None:
                        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            if attempt < 2:
                time.sleep(2)

    # Fallback: HTTP HEAD Last-Modified on the PBF URL
    for attempt in range(3):
        try:
            req = urllib.request.Request(pbf_url, method="HEAD", headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                lm = resp.headers.get("Last-Modified")
                if lm:
                    dt = parsedate_to_datetime(lm).astimezone(timezone.utc)
                    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            if attempt < 2:
                time.sleep(2)
    return None


def parse_iso_utc(ts_str):
    if not ts_str:
        return None
    s = ts_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def download_file(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".tmp"
    print(f"Downloading {url} -> {dst}...", flush=True)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        time.sleep(random.uniform(1.0, 4.0))
    max_attempts = 15
    consecutive_conn_refused = 0
    for attempt in range(max_attempts):
        cmd = ["curl", "-fL"]
        if os.path.exists(tmp) and os.path.getsize(tmp) > 0:
            cmd.extend(["-C", "-"])
        cmd.extend(
            [
                "--connect-timeout",
                "20",
                "--speed-time",
                "20",
                "--speed-limit",
                "10240",
                "-A",
                USER_AGENT,
                "-o",
                tmp,
                url,
            ]
        )
        res = subprocess.run(cmd)
        if res.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 0:
            os.replace(tmp, dst)
            print(f"Downloaded {os.path.basename(dst)} ({os.path.getsize(dst) / 1024 / 1024:.1f} MB)", flush=True)
            return
        if res.returncode == 7:
            consecutive_conn_refused += 1
            if consecutive_conn_refused >= 6:
                raise RuntimeError(
                    f"Failed to download {url}: connection refused (curl exit 7) "
                    f"{consecutive_conn_refused} times in a row — runner IP may be temporarily "
                    "rate-limited by host; re-run workflow for a fresh runner."
                )
        else:
            consecutive_conn_refused = 0
        if res.returncode == 33 or (os.path.exists(tmp) and os.path.getsize(tmp) == 0):
            try:
                os.remove(tmp)
            except OSError:
                pass
        if attempt + 1 < max_attempts:
            delay = min(90.0, 5.0 * (1.6 ** attempt)) + random.uniform(0.5, 4.5)
            print(
                f"  curl exited {res.returncode}, retrying ({attempt + 2}/{max_attempts}) in {delay:.1f}s...",
                flush=True,
            )
            time.sleep(delay)
    raise RuntimeError(f"Failed to download {url} after {max_attempts} attempts")


class HgtTileSampler:
    """Samples 1201x1201 SRTM .hgt.gz elevation tiles lazily (local tiles_dir or remote raw GitHub)."""

    def __init__(
        self,
        tiles_dir=None,
        repo_raw_base_url="https://raw.githubusercontent.com/serdispatcher/kairn-regions-data/main",
        cache_dir="/tmp/kairn_hgt_cache",
    ):
        self.tiles_dir = tiles_dir
        self.repo_raw_base_url = repo_raw_base_url.rstrip("/")
        self.cache_dir = cache_dir
        self._mem = {}
        self._missing = set()

    def _tile_array(self, la, lo):
        ns = "N" if la >= 0 else "S"
        ew = "E" if lo >= 0 else "W"
        fname = f"{ns}{abs(la):02d}{ew}{abs(lo):03d}.hgt.gz"
        if fname in self._mem:
            return self._mem[fname]
        if fname in self._missing:
            return None

        gz_bytes = None
        if self.tiles_dir:
            local_path = os.path.join(self.tiles_dir, fname)
            if os.path.exists(local_path):
                with open(local_path, "rb") as f:
                    gz_bytes = f.read()

        if gz_bytes is None:
            cached_path = os.path.join(self.cache_dir, fname)
            if os.path.exists(cached_path) and os.path.getsize(cached_path) > 0:
                with open(cached_path, "rb") as f:
                    gz_bytes = f.read()
            else:
                url = f"{self.repo_raw_base_url}/tiles/{fname}"
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        gz_bytes = resp.read()
                    os.makedirs(self.cache_dir, exist_ok=True)
                    tmp = cached_path + ".tmp"
                    with open(tmp, "wb") as f:
                        f.write(gz_bytes)
                    os.replace(tmp, cached_path)
                except Exception:
                    self._missing.add(fname)
                    return None

        try:
            raw = gzip.decompress(gz_bytes)
            if len(raw) != 1201 * 1201 * 2:
                self._missing.add(fname)
                return None
            arr = array.array("h")
            arr.frombytes(raw)
            if sys.byteorder == "little":
                arr.byteswap()
            # Keep memory bounded on runners
            if len(self._mem) >= 24:
                self._mem.pop(next(iter(self._mem)))
            self._mem[fname] = arr
            return arr
        except Exception:
            self._missing.add(fname)
            return None

    def sample_elev(self, lat, lon):
        la = int(math.floor(lat))
        lo = int(math.floor(lon))
        arr = self._tile_array(la, lo)
        if arr is None:
            return 0.0
        row = max(0, min(1200, int(round((1.0 - (lat - la)) * 1200.0))))
        col = max(0, min(1200, int(round((lon - lo) * 1200.0))))
        val = arr[row * 1201 + col]
        if val <= -32768 or val < -500 or val > 9000:
            return 0.0
        return float(val)


def rdp_simplify(pts, eps_deg):
    if len(pts) <= 2:
        return pts
    keep = [False] * len(pts)
    keep[0] = True
    keep[-1] = True
    stack = [(0, len(pts) - 1)]
    eps_sq = eps_deg * eps_deg
    while stack:
        i, j = stack.pop()
        if j - i <= 1:
            continue
        ax, ay = pts[i][1], pts[i][0]
        bx, by = pts[j][1], pts[j][0]
        dx, dy = bx - ax, by - ay
        len_sq = dx * dx + dy * dy
        max_d2 = -1.0
        max_k = -1
        for k in range(i + 1, j):
            px, py = pts[k][1], pts[k][0]
            if len_sq <= 1e-16:
                d2 = (px - ax) ** 2 + (py - ay) ** 2
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / len_sq))
                proj_x = ax + t * dx
                proj_y = ay + t * dy
                d2 = (px - proj_x) ** 2 + (py - proj_y) ** 2
            if d2 > max_d2:
                max_d2 = d2
                max_k = k
        if max_d2 > eps_sq and max_k != -1:
            keep[max_k] = True
            stack.append((i, max_k))
            stack.append((max_k, j))
    return [pts[idx] for idx in range(len(pts)) if keep[idx]]


def encode_ktr1(trails):
    buf = bytearray(b"KTR1")
    valid_records = []

    def split_large_jumps(pts):
        out_pts = [pts[0]]
        for k in range(1, len(pts)):
            la0, lo0 = out_pts[-1]
            la1, lo1 = pts[k]
            steps = max(1, int(math.ceil(max(abs(la1 - la0), abs(lo1 - lo0)) / 0.25)))
            for s in range(1, steps + 1):
                f = s / steps
                out_pts.append((la0 + (la1 - la0) * f, lo0 + (lo1 - lo0) * f))
        return out_pts

    def _ktr1_kind_ord(raw_kind):
        k = int(raw_kind or 0)
        if k in (31, 35):  # PARK, SPORTS -> MEADOW
            return 19
        if k in (32, 33, 34):  # INDUSTRIAL, COMMERCIAL, INSTITUTIONAL -> RESIDENTIAL_AREA
            return 16
        return k

    for t in trails:
        kind_ord = _ktr1_kind_ord(t.get("kind"))
        if kind_ord >= 24:
            continue
        if len(t["points"]) < 2:
            continue
        pts = split_large_jumps(t["points"])
        if len(pts) < 2:
            continue
        if kind_ord == 15 and t.get("id", "").startswith("tr_ne_land_"):
            valid_records.append((t, t["id"], pts))
        else:
            for chunk_start in range(0, len(pts) - 1, 3500):
                sub = pts[chunk_start:chunk_start + 3501]
                if len(sub) < 2:
                    continue
                rec_id = t["id"] if chunk_start == 0 else f"{t['id']}_{chunk_start}"
                valid_records.append((t, rec_id, sub))

    buf.extend(struct.pack(">I", len(valid_records)))
    for t, rec_id, pts in valid_records:
        kind_ord = _ktr1_kind_ord(t.get("kind"))
        if kind_ord == 0:
            if t.get("is_paved_urban"):
                is_b = bool(t.get("is_bridge"))
                is_s = bool(t.get("is_steps"))
                tier = int(t.get("lod_tier") or 0)
                if is_b and is_s:
                    wire_kind = 28
                elif is_b:
                    wire_kind = 27
                elif is_s:
                    wire_kind = 26
                elif tier == 1:
                    wire_kind = 23
                elif tier == 2:
                    wire_kind = 24
                else:
                    wire_kind = 25
            elif t.get("is_bridge"):
                wire_kind = 30
            elif t.get("is_steps"):
                wire_kind = 29
            else:
                wire_kind = 0
        elif kind_ord == 23:
            wire_kind = 31
        else:
            wire_kind = kind_ord
        is_hydro = kind_ord in (7, 8, 9, 12)
        diff = 1 if (is_hydro and t.get("is_intermittent")) else (int(t.get("difficulty") or 0) & 3)
        flags = (1 if t["is_marked"] else 0) | (diff << 1) | ((wire_kind & 31) << 3)
        buf.append(flags)
        for s in (rec_id, t.get("name") or "", t.get("ref") or ""):
            b = s.encode("utf-8")[:240]
            buf.append(len(b))
            buf.extend(b)
        buf.extend(struct.pack(">H", len(pts)))
        lat0 = int(round(pts[0][0] * 1e5))
        lon0 = int(round(pts[0][1] * 1e5))
        buf.extend(struct.pack(">ii", lat0, lon0))
        prev_lat, prev_lon = lat0, lon0
        for p in pts[1:]:
            cur_lat = int(round(p[0] * 1e5))
            cur_lon = int(round(p[1] * 1e5))
            dlat = max(-32767, min(32767, cur_lat - prev_lat))
            dlon = max(-32767, min(32767, cur_lon - prev_lon))
            buf.extend(struct.pack(">hh", dlat, dlon))
            prev_lat += dlat
            prev_lon += dlon
    return bytes(buf)


def encode_ktr2(trails):
    """Encodes a 'KTR2' binary trail bundle matching Kotlin EmbeddedTrailRepository.encodeKtr2."""
    buf = bytearray(b"KTR2")
    valid_records = []

    def split_large_jumps(raw_pts):
        out_pts = [raw_pts[0]]
        for k in range(1, len(raw_pts)):
            la0, lo0 = out_pts[-1]
            la1, lo1 = raw_pts[k]
            steps = max(1, math.ceil(max(abs(la1 - la0), abs(lo1 - lo0)) / 0.25))
            for s in range(1, steps + 1):
                f = s / steps
                out_pts.append((la0 + (la1 - la0) * f, lo0 + (lo1 - lo0) * f))
        return out_pts

    for t in trails:
        if len(t["points"]) < 2:
            continue
        pts = split_large_jumps(t["points"])
        if len(pts) < 2:
            continue
        if t.get("kind") == 15 and t.get("id", "").startswith("tr_ne_land_"):
            valid_records.append((t, t["id"], pts))
        else:
            for chunk_start in range(0, len(pts) - 1, 3500):
                sub = pts[chunk_start:chunk_start + 3501]
                if len(sub) < 2:
                    continue
                rec_id = t["id"] if chunk_start == 0 else f"{t['id']}_{chunk_start}"
                valid_records.append((t, rec_id, sub))

    buf.extend(struct.pack(">I", len(valid_records)))
    for t, rec_id, pts in valid_records:
        kind_ord = int(t["kind"]) & 0xFF
        is_hydro = kind_ord in (7, 8, 9, 12)
        diff = 1 if (is_hydro and t.get("is_intermittent")) else (int(t.get("difficulty") or 0) & 3)
        flags1 = (1 if t.get("is_marked") else 0) | (diff << 1)
        flags2 = (
            (1 if t.get("is_bridge") else 0)
            | (2 if t.get("is_steps") else 0)
            | (4 if t.get("is_paved_urban") else 0)
            | (8 if t.get("is_intermittent") else 0)
            | ((int(t.get("lod_tier") or 0) & 3) << 4)
            | (64 if t.get("is_private") else 0)
            | (128 if t.get("is_ford") else 0)
        )
        buf.append(flags1)
        buf.append(kind_ord)
        buf.append(flags2)
        for s in (rec_id, t.get("name") or "", t.get("ref") or ""):
            b = s.encode("utf-8")[:240]
            buf.append(len(b))
            buf.extend(b)
        buf.extend(struct.pack(">H", len(pts)))
        lat0 = int(round(pts[0][0] * 1e5))
        lon0 = int(round(pts[0][1] * 1e5))
        buf.extend(struct.pack(">ii", lat0, lon0))
        prev_lat, prev_lon = lat0, lon0
        for p in pts[1:]:
            cur_lat = int(round(p[0] * 1e5))
            cur_lon = int(round(p[1] * 1e5))
            dlat = max(-32767, min(32767, cur_lat - prev_lat))
            dlon = max(-32767, min(32767, cur_lon - prev_lon))
            buf.extend(struct.pack(">hh", dlat, dlon))
            prev_lat += dlat
            prev_lon += dlon
    return bytes(buf)


def classify_osm_trail_meta(tags):
    """Returns (difficulty 0/1/2, is_private, is_ford) from OSM way/relation properties."""
    sac = str(tags.get("sac_scale") or "").strip().lower()
    via_ferrata = str(tags.get("via_ferrata_scale") or "").strip()
    if via_ferrata or any(k in sac for k in ("demanding", "alpine", "difficult")):
        diff = 2
    elif "mountain" in sac:
        diff = 1
    else:
        diff = 0
    access = str(tags.get("access") or "").strip().lower()
    foot = str(tags.get("foot") or "").strip().lower()
    is_private = access in ("private", "no") or foot in ("private", "no")
    ford_val = str(tags.get("ford") or "").strip().lower()
    ww_val = str(tags.get("waterway") or "").strip().lower()
    is_ford = ford_val in ("yes", "stepping_stones") or ww_val == "ford"
    return diff, is_private, is_ford


def classify_osm_poi_type(tags):
    """Maps OSM POI tags to (PoiType_name, base_prominence) or (None, 0.0)."""
    nat = tags.get("natural")
    tour = tags.get("tourism")
    hist = tags.get("historic")
    amen = tags.get("amenity")
    man_made = tags.get("man_made")
    hw = tags.get("highway")
    rw = tags.get("railway")
    ww = tags.get("waterway")
    mpass = tags.get("mountain_pass")

    if nat in ("peak", "volcano"):
        return "PEAK", 0.50
    if mpass == "yes" or nat == "saddle":
        return "SADDLE", 0.50
    if tour in ("alpine_hut", "wilderness_hut") or amen == "shelter":
        return "HUT", 0.56
    if tour in ("camp_site", "caravan_site"):
        return "CAMP", 0.48
    if ww == "waterfall":
        return "WATERFALL", 0.52
    if nat == "spring" or amen == "drinking_water" or man_made in ("water_well", "water_tap"):
        return "SPRING", 0.42
    if amen == "parking" or hw == "bus_stop" or rw in ("station", "halt") or str(tags.get("public_transport") or "").strip().lower() == "station":
        return "PARKING", 0.36
    if tour == "viewpoint":
        return "VIEWPOINT", 0.44
    if hist in ("ruins", "castle", "monastery", "fort", "archaeological_site", "monument", "memorial", "caravanserai"):
        return "RUINS", 0.56
    if nat == "cave_entrance":
        return "CAVE", 0.48

    shop = str(tags.get("shop") or "").strip().lower()
    leisure = str(tags.get("leisure") or "").strip().lower()
    healthcare = str(tags.get("healthcare") or "").strip().lower()
    place = str(tags.get("place") or "").strip().lower()
    emergency = str(tags.get("emergency") or "").strip().lower()
    sport = str(tags.get("sport") or "").strip().lower()

    if amen in ("pharmacy", "hospital", "clinic", "doctors") or healthcare in ("pharmacy", "hospital", "clinic"):
        return "MEDICAL", 0.42
    if amen in ("bank", "atm"):
        return "BANK", 0.36
    if amen == "place_of_worship":
        return "WORSHIP", 0.40
    if amen == "fuel":
        return "FUEL", 0.40
    if amen in ("cafe", "restaurant", "fast_food", "bakery"):
        return "FOOD", 0.34
    if amen == "toilets":
        return "TOILETS", 0.28
    if tour in ("hotel", "hostel", "guest_house", "motel", "chalet", "apartment"):
        return "LODGING", 0.38
    if tour in ("museum", "attraction", "gallery", "theme_park", "zoo") or leisure == "water_park":
        return "ATTRACTION", 0.46
    if tour == "information" or emergency == "fire_lookout":
        return "INFO", 0.34
    if shop in ("supermarket", "convenience", "bakery", "mall", "outdoor", "sports"):
        return "SHOP", 0.34
    if leisure == "park" or nat == "beach":
        return "PARK", 0.36
    if sport == "climbing":
        return "SPORT", 0.36
    if place in ("suburb", "quarter", "neighbourhood", "town", "village"):
        return "SETTLEMENT", 0.45
    return None, 0.0


_SKIP_BUILDING_TYPES = {"no", "roof", "carport", "ruins", "tent", "static_caravan"}
_TINY_BUILDING_TYPES = {"shed", "greenhouse", "hut", "garage", "garages", "kiosk", "toilets"}
_FIRM_TRACK_SURFACES = {"asphalt", "paved", "compacted", "gravel", "concrete", "fine_gravel"}
_ROUGH_TRACK_SURFACES = {"mud", "sand", "grass", "rock", "pebblestone", "ground", "earth"}


def _classify_road_lod_tier(hw, props):
    if hw in ("motorway", "motorway_link", "trunk", "trunk_link"):
        return 1
    if hw in ("primary", "primary_link"):
        return 2
    if hw in ("secondary", "secondary_link"):
        return 3
    if hw in ("tertiary", "tertiary_link"):
        return 1
    if hw in ("unclassified", "residential", "living_street"):
        return 2
    if hw in ("service", "road", "pedestrian"):
        return 3
    if hw == "track":
        tt = str(props.get("tracktype") or "").strip().lower()
        surf = str(props.get("surface") or "").strip().lower()
        if tt in ("grade1", "grade2") or (not tt and surf in _FIRM_TRACK_SURFACES):
            return 1
        if tt in ("grade4", "grade5") or (not tt and surf in _ROUGH_TRACK_SURFACES):
            return 3
        return 2
    return 0


def _approx_building_area_m2(pts):
    if len(pts) < 3:
        return 0.0
    cos_lat = math.cos(math.radians(pts[0][0]))
    s = 0.0
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        x1 = pts[i][1] * 111320.0 * cos_lat
        y1 = pts[i][0] * 111320.0
        x2 = pts[j][1] * 111320.0 * cos_lat
        y2 = pts[j][0] * 111320.0
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def _dp_simplify_closed_building(pts, tol_m=0.6):
    if len(pts) <= 4:
        return pts
    closed = pts + [pts[0]]
    keep = [False] * len(closed)
    keep[0] = keep[-1] = True
    stack = [(0, len(closed) - 1)]
    cos_lat = math.cos(math.radians(closed[0][0]))
    while stack:
        i, j = stack.pop()
        if j - i <= 1:
            continue
        ax, ay = closed[i][1] * 111320.0 * cos_lat, closed[i][0] * 111320.0
        bx, by = closed[j][1] * 111320.0 * cos_lat, closed[j][0] * 111320.0
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        best_d, best_k = -1.0, -1
        for k in range(i + 1, j):
            px, py = closed[k][1] * 111320.0 * cos_lat, closed[k][0] * 111320.0
            if l2 <= 1e-6:
                d = math.hypot(px - ax, py - ay)
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
                d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            if d > best_d:
                best_d, best_k = d, k
        if best_d > tol_m and best_k != -1:
            keep[best_k] = True
            stack.append((i, best_k))
            stack.append((best_k, j))
    out = [p for p, k in zip(closed[:-1], keep[:-1]) if k]
    return out if len(out) >= 3 else pts


def _classify_building(tags):
    b = (tags.get("building") or "").lower()
    if b in ("hut", "cabin", "shelter", "alpine_hut"):
        return 4
    if b in ("mosque", "church", "chapel", "cathedral", "temple", "synagogue", "shrine", "historic") or tags.get("amenity") == "place_of_worship":
        return 3
    if b in ("industrial", "warehouse", "factory", "manufacture", "hangar"):
        return 2
    if b in ("commercial", "retail", "hotel", "office", "school", "university", "hospital", "public", "civic", "supermarket", "mall", "train_station"):
        return 1
    return 0


def _parse_building_height_m(tags):
    raw_h = tags.get("height")
    if raw_h:
        s = str(raw_h).lower().replace("m", "").strip()
        try:
            v = float(s.split()[0])
            if 1.5 <= v <= 250.0:
                return int(round(v))
        except Exception:
            pass
    raw_lvl = tags.get("building:levels")
    if raw_lvl:
        try:
            lv = float(str(raw_lvl).strip().split(";")[0])
            if 1.0 <= lv <= 80.0:
                return min(255, int(round(lv * 3.2)))
        except Exception:
            pass
    return 0


def _clean_building_name(raw):
    if not raw:
        return None
    s = " ".join(str(raw).split()).strip()
    if not s or not any(ch.isalpha() for ch in s):
        return None
    encoded = s.encode("utf-8")
    if len(encoded) > 96:
        s = encoded[:96].decode("utf-8", errors="ignore").strip()
    return s or None


def encode_kbl1(buildings, cell_size_e5=2500):
    cell_deg = cell_size_e5 / 1e5
    by_cell = collections.defaultdict(list)
    for b_item in buildings:
        ring, cls, h_m, hn = b_item[:4]
        holes = b_item[4] if len(b_item) > 4 else []
        bname = b_item[5] if len(b_item) > 5 else None
        c_lat = int(math.floor(ring[0][0] / cell_deg))
        c_lon = int(math.floor(ring[0][1] / cell_deg))
        by_cell[(c_lat, c_lon)].append((ring, cls, h_m, hn, holes, bname))

    sorted_keys = sorted(by_cell.keys())
    cell_payloads = []
    for c_lat, c_lon in sorted_keys:
        items = by_cell[(c_lat, c_lon)]
        origin_lat_e5 = c_lat * cell_size_e5
        origin_lon_e5 = c_lon * cell_size_e5
        buf = bytearray()
        buf.extend(struct.pack(">H", len(items)))
        for ring, cls, h_m, hn, holes, bname in items:
            prev_lat = int(round(ring[0][0] * 1e5))
            prev_lon = int(round(ring[0][1] * 1e5))
            d_lats = []
            d_lons = []
            wide = False
            for lat, lon in ring[1:]:
                cur_lat = int(round(lat * 1e5))
                cur_lon = int(round(lon * 1e5))
                dl = cur_lat - prev_lat
                dn = cur_lon - prev_lon
                if dl < -128 or dl > 127 or dn < -128 or dn > 127:
                    wide = True
                d_lats.append(dl)
                d_lons.append(dn)
                prev_lat, prev_lon = cur_lat, cur_lon

            hn_bytes = hn.encode("utf-8")[:240] if hn else b""
            name_bytes = bname.encode("utf-8")[:96].decode("utf-8", errors="ignore").encode("utf-8") if bname else b""
            valid_holes = [h for h in (holes or []) if 3 <= len(h) <= 255][:255]
            has_h = h_m > 0
            has_hn = len(hn_bytes) > 0
            has_holes = len(valid_holes) > 0
            has_name = len(name_bytes) > 0
            flags = (
                (cls & 0x07)
                | (0x08 if has_h else 0)
                | (0x10 if has_hn else 0)
                | (0x20 if wide else 0)
                | (0x40 if has_holes else 0)
                | (0x80 if has_name else 0)
            )
            buf.append(flags)
            if has_h:
                buf.append(min(255, max(1, h_m)))
            if has_hn:
                buf.append(len(hn_bytes))
                buf.extend(hn_bytes)
            if has_name:
                buf.append(len(name_bytes))
                buf.extend(name_bytes)
            buf.append(len(ring))
            lat0_off = max(-32768, min(32767, int(round(ring[0][0] * 1e5)) - origin_lat_e5))
            lon0_off = max(-32768, min(32767, int(round(ring[0][1] * 1e5)) - origin_lon_e5))
            buf.extend(struct.pack(">hh", lat0_off, lon0_off))
            for dl, dn in zip(d_lats, d_lons):
                if wide:
                    buf.extend(struct.pack(">hh", max(-32768, min(32767, dl)), max(-32768, min(32767, dn))))
                else:
                    buf.append(dl & 0xFF)
                    buf.append(dn & 0xFF)
            if has_holes:
                buf.append(len(valid_holes))
                for hole in valid_holes:
                    hp_lat = int(round(hole[0][0] * 1e5))
                    hp_lon = int(round(hole[0][1] * 1e5))
                    hdl, hdn = [], []
                    h_wide = False
                    for hlat, hlon in hole[1:]:
                        cl = int(round(hlat * 1e5))
                        cn = int(round(hlon * 1e5))
                        dl = cl - hp_lat
                        dn = cn - hp_lon
                        if dl < -128 or dl > 127 or dn < -128 or dn > 127:
                            h_wide = True
                        hdl.append(dl)
                        hdn.append(dn)
                        hp_lat, hp_lon = cl, cn
                    buf.append(1 if h_wide else 0)
                    buf.append(len(hole))
                    buf.extend(
                        struct.pack(
                            ">hh",
                            max(-32768, min(32767, int(round(hole[0][0] * 1e5)) - origin_lat_e5)),
                            max(-32768, min(32767, int(round(hole[0][1] * 1e5)) - origin_lon_e5)),
                        )
                    )
                    for dl, dn in zip(hdl, hdn):
                        if h_wide:
                            buf.extend(struct.pack(">hh", max(-32768, min(32767, dl)), max(-32768, min(32767, dn))))
                        else:
                            buf.append(dl & 0xFF)
                            buf.append(dn & 0xFF)
        cell_payloads.append(((c_lat, c_lon), bytes(buf)))

    header_size = 10
    index_size = len(cell_payloads) * 12
    out = bytearray()
    out.extend(b"KBL1")
    out.extend(struct.pack(">HI", cell_size_e5, len(cell_payloads)))
    offset = header_size + index_size
    for (c_lat, c_lon), payload in cell_payloads:
        out.extend(struct.pack(">hhII", c_lat, c_lon, offset, len(payload)))
        offset += len(payload)
    for _, payload in cell_payloads:
        out.extend(payload)
    return bytes(out)


def build_buildings_kbl1_from_pbf(pbf_path, out_gz_path, within_region_bbox, work_dir):
    fpbf = os.path.join(work_dir, "_tmp_buildings.osm.pbf")
    gseq = os.path.join(work_dir, "_tmp_buildings.geojsonseq")
    subprocess.run(["osmium", "tags-filter", "-O", pbf_path, "w/building", "r/building", "-o", fpbf], check=True)
    subprocess.run(["osmium", "export", "-O", "-f", "geojsonseq", fpbf, "-o", gseq], check=True)
    os.remove(fpbf)

    buildings = []
    for feat in iter_geojsonseq(gseq):
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        if gtype == "Polygon":
            polys = [geom.get("coordinates", [])]
        elif gtype == "MultiPolygon":
            polys = [poly for poly in geom.get("coordinates", []) if poly]
        else:
            continue
        props = feat.get("properties") or {}
        btype = (props.get("building") or "").lower()
        if not btype or btype in _SKIP_BUILDING_TYPES:
            continue
        cls = _classify_building(props)
        h_m = _parse_building_height_m(props)
        hn = (props.get("addr:housenumber") or "").strip() or None
        bname = _clean_building_name(props.get("name"))
        for poly_rings in polys:
            if not poly_rings:
                continue
            raw_ring = poly_rings[0]
            pts = [(c[1], c[0]) for c in raw_ring if len(c) >= 2]
            if len(pts) >= 4 and pts[0] == pts[-1]:
                pts = pts[:-1]
            if len(pts) < 3 or not within_region_bbox(pts):
                continue
            area = _approx_building_area_m2(pts)
            if area < 20.0 or (btype in _TINY_BUILDING_TYPES and area < 35.0):
                continue
            simp = _dp_simplify_closed_building(pts, tol_m=0.6)
            if len(simp) < 3 or len(simp) > 180:
                continue
            hole_rings = []
            for raw_hole in poly_rings[1:]:
                hpts = [(c[1], c[0]) for c in raw_hole if len(c) >= 2]
                if len(hpts) >= 4 and hpts[0] == hpts[-1]:
                    hpts = hpts[:-1]
                if len(hpts) < 3 or _approx_building_area_m2(hpts) < 12.0:
                    continue
                hsimp = _dp_simplify_closed_building(hpts, tol_m=0.6)
                if 3 <= len(hsimp) <= 180:
                    hole_rings.append(hsimp)
            buildings.append((simp, cls, h_m, hn, hole_rings, bname))
    os.remove(gseq)

    raw_blob = encode_kbl1(buildings)
    gz_blob = gzip.compress(raw_blob, compresslevel=9)
    b_sz, b_sha = _sha256_and_write(out_gz_path, gz_blob)
    return b_sz, len(raw_blob), b_sha, len(buildings)


# --- KMD1 Micro-Details ---
POLY_PLAYGROUND = 0
POLY_PITCH = 1
POLY_SWIMMING_POOL = 2
POLY_PEDESTRIAN_PLAZA = 3
POLY_PARKING = 4
POLY_GARDEN = 5
POLY_GRASS = 6
POLY_BRIDGE = 7

SUBTYPE_GENERIC = 0
SUBTYPE_BASKETBALL = 1
SUBTYPE_SOCCER = 2
SUBTYPE_TENNIS = 3
SUBTYPE_VOLLEYBALL = 4
SUBTYPE_FITNESS = 5
SUBTYPE_SKATEBOARD = 6

LINE_FENCE = 0
LINE_WALL = 1
LINE_HEDGE = 2
LINE_URBAN_STREAM = 3
LINE_ONEWAY_ARROW = 4
LINE_CYCLEWAY = 5

PT_PLAYGROUND = 0
PT_PITCH_GENERIC = 1
PT_SPORT_BASKETBALL = 2
PT_SPORT_SOCCER = 3
PT_SPORT_TENNIS = 4
PT_SPORT_FITNESS = 5
PT_SWIMMING_POOL = 6
PT_FOUNTAIN = 7
PT_BENCH = 8
PT_WASTE_BASKET = 9
PT_RECYCLING = 10
PT_TREE = 11
PT_PICNIC_TABLE = 12
PT_TOILETS = 13
PT_PARKING = 14
PT_DRINKING_WATER = 15
PT_TRAFFIC_SIGNALS = 16
PT_CROSSING = 17
PT_CAFE = 18
PT_RESTAURANT = 19
PT_SHOP_MARKET = 20
PT_HOTEL = 21
PT_BBQ = 22
PT_SHELTER_GAZEBO = 23
PT_RESIDENTIAL_LABEL = 24
PT_SPORT_VOLLEYBALL = 25
PT_SPORT_SKATEBOARD = 26


def _micro_simplify(pts, max_pts=240, min_step_e5=1):
    if len(pts) <= 2:
        return pts
    out = [pts[0]]
    prev_lat_e5 = round(pts[0][0] * 1e5)
    prev_lon_e5 = round(pts[0][1] * 1e5)
    for lat, lon in pts[1:-1]:
        la = round(lat * 1e5)
        lo = round(lon * 1e5)
        if abs(la - prev_lat_e5) >= min_step_e5 or abs(lo - prev_lon_e5) >= min_step_e5:
            out.append((lat, lon))
            prev_lat_e5, prev_lon_e5 = la, lo
    out.append(pts[-1])
    if len(out) > max_pts:
        step = max(2, math.ceil(len(out) / max_pts))
        sampled = out[::step]
        if sampled[-1] != out[-1]:
            sampled.append(out[-1])
        out = sampled[:max_pts]
    return out


def _micro_centroid(pts):
    n = len(pts)
    return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)


def _micro_sport_subtype_and_point_kind(sport_val):
    s = (sport_val or "").strip().lower()
    if "basketball" in s:
        return SUBTYPE_BASKETBALL, PT_SPORT_BASKETBALL
    if "soccer" in s or "football" in s:
        return SUBTYPE_SOCCER, PT_SPORT_SOCCER
    if "tennis" in s or "padel" in s:
        return SUBTYPE_TENNIS, PT_SPORT_TENNIS
    if "volleyball" in s or "beachvolleyball" in s:
        return SUBTYPE_VOLLEYBALL, PT_SPORT_VOLLEYBALL
    if "fitness" in s or "exercise" in s or "gymnastics" in s:
        return SUBTYPE_FITNESS, PT_SPORT_FITNESS
    if "skateboard" in s:
        return SUBTYPE_SKATEBOARD, PT_SPORT_SKATEBOARD
    return SUBTYPE_GENERIC, PT_PITCH_GENERIC


def classify_osm_micro_feature(tags, geom_type, coords_list):
    """Classifies an OSM feature into `(polygons, lines, points)` for `KMD1`."""
    polys, lines, points = [], [], []
    leisure = (tags.get("leisure") or "").strip().lower()
    amenity = (tags.get("amenity") or "").strip().lower()
    barrier = (tags.get("barrier") or "").strip().lower()
    waterway = (tags.get("waterway") or "").strip().lower()
    highway = (tags.get("highway") or "").strip().lower()
    oneway = (tags.get("oneway") or "").strip().lower()
    natural = (tags.get("natural") or "").strip().lower()
    landuse = (tags.get("landuse") or "").strip().lower()
    man_made = (tags.get("man_made") or "").strip().lower()
    tourism = (tags.get("tourism") or "").strip().lower()
    shop = (tags.get("shop") or "").strip().lower()
    area_tag = (tags.get("area") or "").strip().lower()
    indoor = (tags.get("indoor") or "").strip().lower()
    location = (tags.get("location") or "").strip().lower()
    water = (tags.get("water") or "").strip().lower()
    is_indoor_pool = indoor in ("yes", "true", "1") or location == "indoor"
    is_pool = (
        leisure == "swimming_pool"
        or amenity == "swimming_pool"
        or (natural == "water" and water in ("pool", "swimming_pool"))
    )
    name = (tags.get("name") or tags.get("name:en") or "").strip()

    if geom_type == "Polygon" and coords_list and len(coords_list[0]) >= 3:
        ring = coords_list[0]
        if ring[0] == ring[-1] and len(ring) > 3:
            ring = ring[:-1]
        ring = _micro_simplify(ring, max_pts=200)
        if len(ring) >= 3:
            c_lat, c_lon = _micro_centroid(ring)
            if leisure == "playground":
                polys.append((ring, POLY_PLAYGROUND, 0, name or None))
                points.append((c_lat, c_lon, PT_PLAYGROUND, name or None))
                return polys, lines, points
            if leisure == "pitch":
                sub, pt_k = _micro_sport_subtype_and_point_kind(tags.get("sport") or "")
                polys.append((ring, POLY_PITCH, sub, name or None))
                points.append((c_lat, c_lon, pt_k, name or None))
                return polys, lines, points
            if leisure == "fitness_station":
                polys.append((ring, POLY_PITCH, SUBTYPE_FITNESS, name or None))
                points.append((c_lat, c_lon, PT_SPORT_FITNESS, name or None))
                return polys, lines, points
            if is_pool:
                if not is_indoor_pool:
                    polys.append((ring, POLY_SWIMMING_POOL, 0, None))
                    points.append((c_lat, c_lon, PT_SWIMMING_POOL, None))
                return polys, lines, points
            if (highway == "pedestrian" and area_tag in ("yes", "true", "1")) or (tags.get("place") or "").strip().lower() == "square":
                polys.append((ring, POLY_PEDESTRIAN_PLAZA, 0, name or None))
                return polys, lines, points
            if amenity == "parking":
                polys.append((ring, POLY_PARKING, 0, name or None))
                points.append((c_lat, c_lon, PT_PARKING, name or None))
                return polys, lines, points
            if leisure == "garden":
                polys.append((ring, POLY_GARDEN, 0, name or None))
                return polys, lines, points
            if landuse in ("grass", "flowerbed"):
                polys.append((ring, POLY_GRASS, 0, None))
                return polys, lines, points
            if man_made == "bridge":
                polys.append((ring, POLY_BRIDGE, 0, name or None))
                return polys, lines, points
            if landuse == "residential" and name:
                points.append((c_lat, c_lon, PT_RESIDENTIAL_LABEL, name))
                return polys, lines, points

    if geom_type == "LineString" and coords_list and len(coords_list[0]) >= 2:
        pts = _micro_simplify(coords_list[0], max_pts=200)
        if len(pts) >= 2:
            if barrier == "fence":
                lines.append((pts, LINE_FENCE))
            elif barrier in ("wall", "retaining_wall"):
                lines.append((pts, LINE_WALL))
            elif barrier == "hedge":
                lines.append((pts, LINE_HEDGE))
            elif waterway in ("stream", "drain", "ditch", "canal"):
                lines.append((pts, LINE_URBAN_STREAM))
            elif highway == "cycleway" or (highway in ("path", "footway") and (tags.get("bicycle") or "").strip().lower() == "designated"):
                lines.append((pts, LINE_CYCLEWAY))
            elif highway in (
                "motorway", "motorway_link", "trunk", "trunk_link",
                "primary", "primary_link", "secondary", "secondary_link",
                "tertiary", "tertiary_link", "residential", "unclassified",
                "living_street", "service",
            ):
                if oneway in ("yes", "1", "true"):
                    lines.append((pts, LINE_ONEWAY_ARROW))
                elif oneway == "-1":
                    lines.append((list(reversed(pts)), LINE_ONEWAY_ARROW))
            if lines:
                return polys, lines, points

    pt_lat, pt_lon = None, None
    if geom_type == "Point" and coords_list and coords_list[0]:
        pt_lat, pt_lon = coords_list[0][0]
    elif coords_list and coords_list[0]:
        pt_lat, pt_lon = _micro_centroid(coords_list[0])
    if pt_lat is None:
        return polys, lines, points

    if leisure == "playground":
        points.append((pt_lat, pt_lon, PT_PLAYGROUND, name or None))
    elif leisure == "pitch":
        _, pt_k = _micro_sport_subtype_and_point_kind(tags.get("sport") or "")
        points.append((pt_lat, pt_lon, pt_k, name or None))
    elif leisure == "fitness_station":
        points.append((pt_lat, pt_lon, PT_SPORT_FITNESS, name or None))
    elif is_pool:
        if not is_indoor_pool:
            points.append((pt_lat, pt_lon, PT_SWIMMING_POOL, None))
    elif amenity == "fountain":
        points.append((pt_lat, pt_lon, PT_FOUNTAIN, name or None))
    elif amenity == "bench":
        points.append((pt_lat, pt_lon, PT_BENCH, None))
    elif amenity == "waste_basket":
        points.append((pt_lat, pt_lon, PT_WASTE_BASKET, None))
    elif amenity == "recycling":
        points.append((pt_lat, pt_lon, PT_RECYCLING, None))
    elif natural == "tree":
        points.append((pt_lat, pt_lon, PT_TREE, None))
    elif leisure == "picnic_table":
        points.append((pt_lat, pt_lon, PT_PICNIC_TABLE, None))
    elif amenity == "toilets":
        points.append((pt_lat, pt_lon, PT_TOILETS, None))
    elif amenity == "parking":
        points.append((pt_lat, pt_lon, PT_PARKING, name or None))
    elif amenity == "drinking_water":
        points.append((pt_lat, pt_lon, PT_DRINKING_WATER, None))
    elif highway == "traffic_signals":
        points.append((pt_lat, pt_lon, PT_TRAFFIC_SIGNALS, None))
    elif highway == "crossing":
        points.append((pt_lat, pt_lon, PT_CROSSING, None))
    elif amenity == "cafe":
        points.append((pt_lat, pt_lon, PT_CAFE, name or None))
    elif amenity in ("restaurant", "fast_food", "bar", "pub"):
        points.append((pt_lat, pt_lon, PT_RESTAURANT, name or None))
    elif shop in ("supermarket", "convenience", "bakery", "greengrocer"):
        points.append((pt_lat, pt_lon, PT_SHOP_MARKET, name or None))
    elif tourism in ("hotel", "hostel", "guest_house", "motel", "apartment"):
        points.append((pt_lat, pt_lon, PT_HOTEL, name or None))
    elif amenity == "bbq":
        points.append((pt_lat, pt_lon, PT_BBQ, None))
    elif amenity == "shelter":
        points.append((pt_lat, pt_lon, PT_SHELTER_GAZEBO, None))

    return polys, lines, points


def encode_kmd1(polygons, lines, points, cell_size_e5=2500):
    """Encodes micro-detail geometries into `KMD1` bytes matching `Kmd1Codec` in Kotlin."""
    cell_deg = cell_size_e5 / 1e5
    poly_by_cell = collections.defaultdict(list)
    line_by_cell = collections.defaultdict(list)
    point_by_cell = collections.defaultdict(list)
    all_cells = set()

    for ring, kind, subtype, name in polygons:
        if len(ring) < 3 or len(ring) > 255:
            continue
        key = (math.floor(ring[0][0] / cell_deg), math.floor(ring[0][1] / cell_deg))
        all_cells.add(key)
        poly_by_cell[key].append((ring, kind, subtype, name))

    for pts, kind in lines:
        if len(pts) < 2 or len(pts) > 255:
            continue
        key = (math.floor(pts[0][0] / cell_deg), math.floor(pts[0][1] / cell_deg))
        all_cells.add(key)
        line_by_cell[key].append((pts, kind))

    for lat, lon, kind, name in points:
        key = (math.floor(lat / cell_deg), math.floor(lon / cell_deg))
        all_cells.add(key)
        point_by_cell[key].append((lat, lon, kind, name))

    sorted_keys = sorted(all_cells)
    cell_payloads = []

    for key in sorted_keys:
        c_lat, c_lon = key
        origin_lat_e5 = c_lat * cell_size_e5
        origin_lon_e5 = c_lon * cell_size_e5
        buf = bytearray()

        c_polys = poly_by_cell.get(key, [])[:65535]
        buf.extend(struct.pack(">H", len(c_polys)))
        for ring, kind, subtype, name in c_polys:
            prev_lat = round(ring[0][0] * 1e5)
            prev_lon = round(ring[0][1] * 1e5)
            deltas = []
            wide = False
            for lat, lon in ring[1:]:
                cur_lat = round(lat * 1e5)
                cur_lon = round(lon * 1e5)
                dl = cur_lat - prev_lat
                dn = cur_lon - prev_lon
                if dl < -128 or dl > 127 or dn < -128 or dn > 127:
                    wide = True
                deltas.append((dl, dn))
                prev_lat, prev_lon = cur_lat, cur_lon
            name_bytes = name.encode("utf-8")[:120].decode("utf-8", errors="ignore").encode("utf-8") if name else b""
            has_subtype = subtype != 0
            has_name = len(name_bytes) > 0
            flags = (kind & 0x0F) | (0x10 if has_subtype else 0) | (0x20 if has_name else 0) | (0x40 if wide else 0)
            buf.append(flags)
            if has_subtype:
                buf.append(subtype & 0xFF)
            if has_name:
                buf.append(len(name_bytes))
                buf.extend(name_bytes)
            buf.append(len(ring))
            lat0_off = max(-32768, min(32767, round(ring[0][0] * 1e5) - origin_lat_e5))
            lon0_off = max(-32768, min(32767, round(ring[0][1] * 1e5) - origin_lon_e5))
            buf.extend(struct.pack(">hh", lat0_off, lon0_off))
            for dl, dn in deltas:
                if wide:
                    buf.extend(struct.pack(">hh", max(-32768, min(32767, dl)), max(-32768, min(32767, dn))))
                else:
                    buf.extend(struct.pack(">bb", dl, dn))

        c_lines = line_by_cell.get(key, [])[:65535]
        buf.extend(struct.pack(">H", len(c_lines)))
        for pts, kind in c_lines:
            prev_lat = round(pts[0][0] * 1e5)
            prev_lon = round(pts[0][1] * 1e5)
            deltas = []
            wide = False
            for lat, lon in pts[1:]:
                cur_lat = round(lat * 1e5)
                cur_lon = round(lon * 1e5)
                dl = cur_lat - prev_lat
                dn = cur_lon - prev_lon
                if dl < -128 or dl > 127 or dn < -128 or dn > 127:
                    wide = True
                deltas.append((dl, dn))
                prev_lat, prev_lon = cur_lat, cur_lon
            flags = (kind & 0x0F) | (0x40 if wide else 0)
            buf.append(flags)
            buf.append(len(pts))
            lat0_off = max(-32768, min(32767, round(pts[0][0] * 1e5) - origin_lat_e5))
            lon0_off = max(-32768, min(32767, round(pts[0][1] * 1e5) - origin_lon_e5))
            buf.extend(struct.pack(">hh", lat0_off, lon0_off))
            for dl, dn in deltas:
                if wide:
                    buf.extend(struct.pack(">hh", max(-32768, min(32767, dl)), max(-32768, min(32767, dn))))
                else:
                    buf.extend(struct.pack(">bb", dl, dn))

        c_points = point_by_cell.get(key, [])[:65535]
        buf.extend(struct.pack(">H", len(c_points)))
        for lat, lon, kind, name in c_points:
            name_bytes = name.encode("utf-8")[:120].decode("utf-8", errors="ignore").encode("utf-8") if name else b""
            has_name = len(name_bytes) > 0
            flags = (kind & 0x1F) | (0x20 if has_name else 0)
            buf.append(flags)
            lat_off = max(-32768, min(32767, round(lat * 1e5) - origin_lat_e5))
            lon_off = max(-32768, min(32767, round(lon * 1e5) - origin_lon_e5))
            buf.extend(struct.pack(">hh", lat_off, lon_off))
            if has_name:
                buf.append(len(name_bytes))
                buf.extend(name_bytes)

        cell_payloads.append((key, bytes(buf)))

    header_size = 10
    index_size = len(cell_payloads) * 12
    out = bytearray()
    out.extend(b"KMD1")
    out.extend(struct.pack(">HI", cell_size_e5, len(cell_payloads)))
    offset = header_size + index_size
    for (c_lat, c_lon), payload in cell_payloads:
        out.extend(struct.pack(">hhII", c_lat, c_lon, offset, len(payload)))
        offset += len(payload)
    for _, payload in cell_payloads:
        out.extend(payload)
    return bytes(out)


def build_micro_details_kmd1_from_pbf(pbf_path, out_gz_path, within_region_bbox, work_dir):
    fpbf = os.path.join(work_dir, "_tmp_micro.osm.pbf")
    gseq = os.path.join(work_dir, "_tmp_micro.geojsonseq")
    tag_filters = [
        "nwr/leisure=playground,pitch,fitness_station,swimming_pool,garden,picnic_table",
        "nwr/amenity=fountain,bench,waste_basket,recycling,toilets,parking,drinking_water,cafe,restaurant,fast_food,bar,pub,bbq,shelter,swimming_pool",
        "wr/water=pool,swimming_pool",
        "w/barrier=fence,wall,retaining_wall,hedge",
        "w/waterway=stream,drain,ditch,canal",
        "w/oneway=yes,-1,1,true",
        "w/highway=pedestrian,cycleway",
        "n/natural=tree",
        "n/highway=traffic_signals,crossing",
        "nwr/shop=supermarket,convenience,bakery,greengrocer",
        "nwr/tourism=hotel,hostel,guest_house,motel,apartment",
        "wr/landuse=residential,grass,flowerbed",
        "wr/man_made=bridge",
    ]
    subprocess.run(["osmium", "tags-filter", "-O", pbf_path, *tag_filters, "-o", fpbf], check=True)
    subprocess.run(["osmium", "export", "-O", "-u", "type_id", "-f", "geojsonseq", fpbf, "-o", gseq], check=True)
    os.remove(fpbf)

    all_polys, all_lines, all_points = [], [], []
    for feat in iter_geojsonseq(gseq):
        props = feat.get("properties") or {}
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates")
        if not coords:
            continue
        if gtype == "Point":
            clist = [[(coords[1], coords[0])]]
            if not within_region_bbox(clist[0]):
                continue
            ps, ls, pts = classify_osm_micro_feature(props, gtype, clist)
            all_polys.extend(ps)
            all_lines.extend(ls)
            all_points.extend(pts)
        elif gtype == "LineString":
            clist = [[(c[1], c[0]) for c in coords]]
            if not clist[0] or not within_region_bbox(clist[0]):
                continue
            ps, ls, pts = classify_osm_micro_feature(props, gtype, clist)
            all_polys.extend(ps)
            all_lines.extend(ls)
            all_points.extend(pts)
        elif gtype == "Polygon":
            clist = [[(c[1], c[0]) for c in coords[0]]]
            if not clist[0] or not within_region_bbox(clist[0]):
                continue
            ps, ls, pts = classify_osm_micro_feature(props, gtype, clist)
            all_polys.extend(ps)
            all_lines.extend(ls)
            all_points.extend(pts)
        elif gtype == "MultiPolygon":
            for poly_coords in coords:
                if not poly_coords or not poly_coords[0]:
                    continue
                clist = [[(c[1], c[0]) for c in poly_coords[0]]]
                if not within_region_bbox(clist[0]):
                    continue
                ps, ls, pts = classify_osm_micro_feature(props, "Polygon", clist)
                all_polys.extend(ps)
                all_lines.extend(ls)
                all_points.extend(pts)
    os.remove(gseq)

    raw_blob = encode_kmd1(all_polys, all_lines, all_points)
    gz_blob = gzip.compress(raw_blob, compresslevel=9)
    m_sz, m_sha = _sha256_and_write(out_gz_path, gz_blob)
    return m_sz, len(raw_blob), m_sha, len(all_polys), len(all_lines), len(all_points)


def iter_geojsonseq(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.lstrip("\x1e").strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except Exception:
                continue


def extract_rings(geom):
    gtype = geom.get("type")
    coords = geom.get("coordinates") or []
    if gtype == "Polygon" and coords:
        return [coords[0]]
    if gtype == "MultiPolygon":
        return [poly[0] for poly in coords if poly]
    if gtype == "LineString":
        return [coords]
    if gtype == "MultiLineString":
        return list(coords)
    return []


def extract_polygon_rings_with_holes(geom):
    gtype = geom.get("type")
    coords = geom.get("coordinates") or []
    if gtype == "Polygon" and coords:
        return [(coords[0], coords[1:])]
    if gtype == "MultiPolygon":
        return [(poly[0], poly[1:]) for poly in coords if poly]
    return []


def signed_polygon_area_m2(pts):
    if len(pts) < 3:
        return 0.0
    lat0 = pts[0][0]
    cos_lat = max(0.1, math.cos(math.radians(lat0)))
    xy = [((lo - pts[0][1]) * 111320.0 * cos_lat, (la - lat0) * 111320.0) for la, lo in pts]
    area2 = 0.0
    for i in range(len(xy)):
        x1, y1 = xy[i]
        x2, y2 = xy[(i + 1) % len(xy)]
        area2 += x1 * y2 - x2 * y1
    return area2 * 0.5


def polygon_area_m2(pts):
    return abs(signed_polygon_area_m2(pts))


def orient_ring(pts, ccw=True):
    if len(pts) < 4:
        return list(pts)
    ring = list(pts)
    if ring[-1] != ring[0]:
        ring.append(ring[0])
    sa = signed_polygon_area_m2(ring[:-1])
    if (ccw and sa < 0.0) or (not ccw and sa > 0.0):
        ring.reverse()
    return ring


_JUNK_WATER_TAGS = frozenset({
    "wastewater",
    "sewage",
    "ditch",
    "drain",
    "pool",
    "reflecting_pool",
    "fountain",
})
_RIVER_AREA_WATER_TAGS = frozenset({"river", "riverbank", "canal", "lagoon"})


def process_water_feature(rid, feat, within_region_bbox, idx_state):
    """Converts one OSM water GeoJSON feature into Kairn Trail records and water-only records."""
    geom, props = feat.get("geometry") or {}, feat.get("properties") or {}
    ww = (props.get("waterway") or "").lower()
    nat = (props.get("natural") or "").lower()
    lu = (props.get("landuse") or "").lower()
    name = (props.get("name:en") or props.get("name") or "").strip()[:50]
    interm = props.get("intermittent") == "yes" or props.get("seasonal") == "yes"
    diff = 1 if interm else 0
    gtype = geom.get("type")

    new_feats = []
    new_wfeats = []

    if ww in ("river", "stream") and gtype in ("LineString", "MultiLineString"):
        if props.get("tunnel") in ("culvert", "yes", "covered"):
            return [], []
        kind = 7 if ww == "river" else 8
        eps = 0.00001 if ww == "river" else 0.000012
        for line in extract_rings(geom):
            if len(line) < 2:
                continue
            raw_pts = [(c[1], c[0]) for c in line]
            if not within_region_bbox(raw_pts):
                continue
            simp = rdp_simplify(raw_pts, eps)
            if len(simp) >= 2:
                idx_state[0] += 1
                rec = {
                    "id": f"{rid}_rv_{idx_state[0]}",
                    "name": name,
                    "ref": "",
                    "is_marked": False,
                    "difficulty": diff,
                    "kind": kind,
                    "points": simp,
                }
                new_feats.append(rec)
                if kind == 7:
                    new_wfeats.append(rec)
    elif (nat == "water" or ww == "riverbank" or lu == "reservoir") and gtype in ("Polygon", "MultiPolygon"):
        leisure = (props.get("leisure") or "").lower()
        water_tag = (props.get("water") or "").lower()
        if leisure == "swimming_pool" or water_tag in _JUNK_WATER_TAGS:
            return new_feats, new_wfeats
        kind = 12 if (ww == "riverbank" or water_tag in _RIVER_AREA_WATER_TAGS) else 9
        tag_pref = "rva" if kind == 12 else "lk"
        min_area = 600.0 if name else 1500.0
        for outer_coords, inner_list in extract_polygon_rings_with_holes(geom):
            if len(outer_coords) < 4:
                continue
            raw_outer = [(c[1], c[0]) for c in outer_coords]
            if not within_region_bbox(raw_outer):
                continue
            if polygon_area_m2(raw_outer) < min_area:
                continue
            oriented_outer = orient_ring(raw_outer, ccw=True)
            simp_outer = rdp_simplify(oriented_outer, 0.000045)
            if len(simp_outer) < 4:
                continue
            if simp_outer[0] != simp_outer[-1]:
                simp_outer.append(simp_outer[0])
            idx_state[0] += 1
            parent_id = f"{rid}_{tag_pref}_{idx_state[0]}"
            outer_rec = {
                "id": parent_id,
                "name": name,
                "ref": "",
                "is_marked": False,
                "difficulty": diff,
                "kind": kind,
                "points": simp_outer,
            }
            new_feats.append(outer_rec)
            new_wfeats.append(outer_rec)
            for i_idx, inner_coords in enumerate(inner_list):
                if len(inner_coords) < 4:
                    continue
                raw_inner = [(c[1], c[0]) for c in inner_coords]
                if polygon_area_m2(raw_inner) < 1200.0:
                    continue
                oriented_inner = orient_ring(raw_inner, ccw=False)
                simp_inner = rdp_simplify(oriented_inner, 0.000045)
                if len(simp_inner) < 4:
                    continue
                if simp_inner[0] != simp_inner[-1]:
                    simp_inner.append(simp_inner[0])
                isl_rec = {
                    "id": f"{parent_id}_isl_{i_idx}",
                    "name": "",
                    "ref": "",
                    "is_marked": False,
                    "difficulty": diff,
                    "kind": kind,
                    "points": simp_inner,
                }
                new_feats.append(isl_rec)
                new_wfeats.append(isl_rec)

    return new_feats, new_wfeats


def _slug_from_url(url):
    return url.split("/")[-1].replace("-latest.osm.pbf", "")


def _merge_and_dedupe_pbfs(part_paths, dst_pbf, work_dir):
    merged_pbf = os.path.join(work_dir, os.path.basename(dst_pbf) + ".merged.osm.pbf")
    deduped_opl = os.path.join(work_dir, os.path.basename(dst_pbf) + ".dedup.opl")
    subprocess.run(["osmium", "merge", "-O", *part_paths, "-o", merged_pbf], check=True)
    proc = subprocess.Popen(
        ["osmium", "cat", "-f", "opl", merged_pbf],
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    seen = set()
    with open(deduped_opl, "w", encoding="utf-8") as out_f:
        assert proc.stdout is not None
        for line in proc.stdout:
            if not line:
                continue
            sp = line.find(" ")
            head = line[:sp] if sp > 0 else line.strip()
            if head and head[0] in ("n", "w", "r") and head[1:].isdigit():
                key = (head[0], head[1:])
                if key in seen:
                    continue
                seen.add(key)
            out_f.write(line)
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"osmium cat exited {rc}")
    subprocess.run(["osmium", "cat", "-O", "-F", "opl", deduped_opl, "-o", dst_pbf], check=True)
    for p in (merged_pbf, deduped_opl):
        if os.path.exists(p):
            os.remove(p)


def extract_and_merge_pbfs(regions, work_dir):
    """Downloads source Geofabrik PBFs one by one, extracts region bboxes, and deletes source PBFs immediately."""
    os.makedirs(work_dir, exist_ok=True)
    url_order = []
    for reg in regions:
        for u in reg["pbf_urls"]:
            if u not in url_order:
                url_order.append(u)

    for url in url_order:
        slug = _slug_from_url(url)
        regs = [r for r in regions if url in r["pbf_urls"]]
        pending = []
        for reg in regs:
            rid = reg["id"]
            final_pbf = os.path.join(work_dir, f"{rid}.osm.pbf")
            part_pbf = os.path.join(work_dir, f"{rid}__{slug}.osm.pbf")
            if not os.path.exists(final_pbf) and not os.path.exists(part_pbf):
                pending.append((reg, part_pbf))
        if not pending:
            continue

        src_pbf = os.path.join(work_dir, f"{slug}-latest.osm.pbf")
        download_file(url, src_pbf)
        for reg, part_pbf in pending:
            min_la = min(t[0] for t in reg["tiles"]) - 0.15
            max_la = max(t[0] for t in reg["tiles"]) + 1.15
            min_lo = min(t[1] for t in reg["tiles"]) - 0.15
            max_lo = max(t[1] for t in reg["tiles"]) + 1.15
            bbox = f"{min_lo},{min_la},{max_lo},{max_la}"
            print(f"  Extracting {reg['id']} from {slug} (bbox={bbox})...", flush=True)
            subprocess.run(["osmium", "extract", "-O", "-s", "simple", "--bbox", bbox, src_pbf, "-o", part_pbf], check=True)
        if os.path.exists(src_pbf):
            os.remove(src_pbf)
            print(f"  Removed {os.path.basename(src_pbf)} to free runner disk space.", flush=True)

    out_paths = {}
    for reg in regions:
        rid = reg["id"]
        final_pbf = os.path.join(work_dir, f"{rid}.osm.pbf")
        if not os.path.exists(final_pbf):
            parts = [os.path.join(work_dir, f"{rid}__{_slug_from_url(u)}.osm.pbf") for u in reg["pbf_urls"]]
            if len(parts) == 1:
                os.replace(parts[0], final_pbf)
            else:
                _merge_and_dedupe_pbfs(parts, final_pbf, work_dir)
                for p in parts:
                    if os.path.exists(p):
                        os.remove(p)
        out_paths[rid] = final_pbf
    return out_paths


def ensure_geonames(code, geonames_dir):
    txt_path = os.path.join(geonames_dir, f"{code}.txt")
    if os.path.exists(txt_path) and os.path.getsize(txt_path) > 0:
        return txt_path
    os.makedirs(geonames_dir, exist_ok=True)
    zip_path = os.path.join(geonames_dir, f"{code}.zip")
    download_file(f"https://download.geonames.org/export/dump/{code}.zip", zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extract(f"{code}.txt", geonames_dir)
    if os.path.exists(zip_path):
        os.remove(zip_path)
    return txt_path


LOCALIZED_FIELDS = ("name_en", "name_ru", "name_tr", "name_local")


def has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04ff" for ch in str(text or ""))


def attach_localized_fields(poi, name_en=None, name_ru=None, name_tr=None, name_local=None):
    base_name = str(poi.get("name") or "").strip()
    if not base_name:
        return poi
    for field, val in (
        ("name_en", name_en),
        ("name_ru", name_ru),
        ("name_tr", name_tr),
        ("name_local", name_local),
    ):
        if val is not None:
            cleaned = str(val).strip()
            if cleaned and cleaned != base_name:
                poi[field] = cleaned
    return poi


def extract_osm_poi_names(props, max_len=60):
    if not isinstance(props, dict):
        return "", {}
    raw_local = str(props.get("name") or "").strip()
    raw_en = str(props.get("name:en") or "").strip()
    raw_ru = str(props.get("name:ru") or "").strip()
    raw_tr = str(props.get("name:tr") or "").strip()
    base_name = (raw_en or raw_local)[:max_len]
    loc = {}
    if raw_en:
        loc["name_en"] = raw_en[:max_len]
    if raw_ru:
        loc["name_ru"] = raw_ru[:max_len]
    if raw_tr:
        loc["name_tr"] = raw_tr[:max_len]
    if raw_local and raw_local[:max_len] != base_name:
        loc["name_local"] = raw_local[:max_len]
    return base_name, loc


def parse_geonames_alt_names_lines(lines, target_gids):
    if not target_gids:
        return {}
    wanted = {str(g) for g in target_gids}
    best = {}
    for raw in lines:
        line = raw.decode("utf-8", "replace") if isinstance(raw, (bytes, bytearray)) else raw
        parts = line.rstrip("\r\n").split("\t")
        if len(parts) < 4:
            continue
        gid = parts[1]
        if gid not in wanted:
            continue
        lang = parts[2]
        if lang not in ("en", "ru", "tr"):
            continue
        val = parts[3].strip()
        if not val:
            continue
        is_pref = parts[4] if len(parts) > 4 else ""
        is_short = parts[5] if len(parts) > 5 else ""
        is_coll = parts[6] if len(parts) > 6 else ""
        is_hist = parts[7] if len(parts) > 7 else ""
        score = (
            (4 if is_pref == "1" else 0)
            + (2 if is_short == "1" else 0)
            - (2 if is_coll == "1" else 0)
            - (4 if is_hist == "1" else 0)
            + (3 if lang == "ru" and has_cyrillic(val) else 0)
        )
        non_hist = 0 if is_hist == "1" else 1
        cand_rank = (non_hist, score)
        key = (gid, lang)
        prev = best.get(key)
        if prev is None or cand_rank > prev[0]:
            best[key] = (cand_rank, val)

    out = collections.defaultdict(dict)
    for (gid, lang), (_, val) in best.items():
        out[gid][f"name_{lang}"] = val
    return dict(out)


def ensure_geonames_alt_names(geonames_dir):
    os.makedirs(geonames_dir, exist_ok=True)
    tsv_path = os.path.join(geonames_dir, "alternateNames_en_ru_tr.tsv")
    if os.path.exists(tsv_path) and os.path.getsize(tsv_path) > 0:
        return tsv_path
    zip_path = os.path.join(geonames_dir, "alternateNamesV2.zip")
    tmp_tsv = tsv_path + ".tmp"
    try:
        download_file("https://download.geonames.org/export/dump/alternateNamesV2.zip", zip_path)
        with zipfile.ZipFile(zip_path, "r") as zf, open(tmp_tsv, "wb") as out_f:
            with zf.open("alternateNamesV2.txt", "r") as in_f:
                for raw in in_f:
                    parts = raw.split(b"\t", 4)
                    if len(parts) >= 3 and parts[2] in (b"en", b"ru", b"tr"):
                        out_f.write(raw)
        os.replace(tmp_tsv, tsv_path)
        return tsv_path
    except Exception as exc:
        print(f"Warning: could not fetch GeoNames alternateNamesV2 ({exc}); continuing without alt names", flush=True)
        if os.path.exists(tmp_tsv):
            os.remove(tmp_tsv)
        return None
    finally:
        if os.path.exists(zip_path):
            os.remove(zip_path)


def load_geonames_alt_names(geonames_dir, target_gids):
    if not target_gids:
        return {}
    tsv_path = ensure_geonames_alt_names(geonames_dir)
    if not tsv_path or not os.path.exists(tsv_path):
        return {}
    with open(tsv_path, "r", encoding="utf-8", errors="replace") as f:
        return parse_geonames_alt_names_lines(f, target_gids)


def _norm_poi_key_name(text):
    return str(text or "").strip().lower().replace("ё", "е")[:12]


def _poi_all_keys(poi):
    cell_lat = round(poi["lat"] * 120)
    cell_lon = round(poi["lon"] * 120)
    ptype = poi["type"]
    keys = []
    seen_norm = set()
    for field in ("name",) + LOCALIZED_FIELDS:
        val = poi.get(field)
        if not val:
            continue
        norm = _norm_poi_key_name(val)
        if norm and norm not in seen_norm:
            seen_norm.add(norm)
            keys.append((ptype, cell_lat, cell_lon, norm))
    return keys


def dedupe_and_merge_pois(candidates, limit=8000):
    sorted_cands = sorted(candidates, key=lambda p: (-p["prominence"], -p["elevation"]))
    deduped = []
    grid = {}
    for raw_p in sorted_cands:
        p = dict(raw_p)
        keys = _poi_all_keys(p)
        winner = None
        for key_cell in keys:
            if key_cell in grid:
                winner = grid[key_cell]
                break
        if winner is not None:
            for field in LOCALIZED_FIELDS:
                val = p.get(field)
                if val and not winner.get(field) and val != winner["name"]:
                    winner[field] = val
            # Merge bare `name` from duplicate into winner's `name_local` if Cyrillic/non-identical and `name_local` missing?
            # Only copy explicit localized fields to avoid overwriting canonical Latin names as `name_local`.
            for key_cell in _poi_all_keys(winner):
                grid.setdefault(key_cell, winner)
            continue
        if len(deduped) >= limit:
            continue
        deduped.append(p)
        for key_cell in keys:
            grid[key_cell] = p
    return deduped


def _sha256_and_write(path, data_bytes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data_bytes)
    os.replace(tmp, path)
    return len(data_bytes), hashlib.sha256(data_bytes).hexdigest()


def build_region_pack(
    reg,
    pbf_path,
    sampler,
    geonames_dir,
    out_assets_dir,
    prev_entry,
    osm_timestamp,
    release_base_url,
    work_dir,
):
    """Builds <rid>__trails.bin.gz, <rid>__pois.json.gz, <rid>__water.bin.gz and returns manifest entry."""
    rid = reg["id"]
    min_la = float(min(t[0] for t in reg["tiles"]))
    max_la = float(max(t[0] for t in reg["tiles"]) + 1)
    min_lo = float(min(t[1] for t in reg["tiles"]))
    max_lo = float(max(t[1] for t in reg["tiles"]) + 1)
    clip_pad = 0.15
    feats = []
    wfeats = []

    def within_region_bbox(pts):
        for la, lo in pts:
            if (min_la - clip_pad) <= la <= (max_la + clip_pad) and (min_lo - clip_pad) <= lo <= (max_lo + clip_pad):
                return True
        return False

    def run_tmp_export(tag_args, tag_name):
        fpbf = os.path.join(work_dir, f"_tmp_{rid}_{tag_name}.osm.pbf")
        gseq = os.path.join(work_dir, f"_tmp_{rid}_{tag_name}.geojsonseq")
        subprocess.run(["osmium", "tags-filter", "-O", pbf_path, *tag_args, "-o", fpbf], check=True)
        subprocess.run(["osmium", "export", "-O", "-f", "geojsonseq", fpbf, "-o", gseq], check=True)
        if os.path.exists(fpbf):
            os.remove(fpbf)
        return gseq

    def pick_name(props):
        return (props.get("name:en") or props.get("name") or "").strip()

    # 1. Marked hiking/foot/mtb routes
    gseq = run_tmp_export(["r/route=hiking,foot,mtb"], "routes")
    idx = 0
    for feat in iter_geojsonseq(gseq):
        geom, props = feat.get("geometry") or {}, feat.get("properties") or {}
        name = pick_name(props)[:50]
        ref = (props.get("ref") or "")[:15]
        diff, is_private, is_ford = classify_osm_trail_meta(props)
        for line in extract_rings(geom):
            if len(line) < 2:
                continue
            raw_pts = [(c[1], c[0]) for c in line]
            if not within_region_bbox(raw_pts):
                continue
            simp = rdp_simplify(raw_pts, 0.00008)
            if len(simp) >= 2:
                idx += 1
                feats.append(
                    {
                        "id": f"{rid}_rt_{idx}",
                        "name": name,
                        "ref": ref,
                        "is_marked": True,
                        "difficulty": max(1, diff),
                        "kind": 0,
                        "is_private": is_private,
                        "is_ford": is_ford,
                        "points": simp,
                    }
                )
    os.remove(gseq)

    # 2. Highways / roads / tracks / paths / railways / power lines / aerialways / cliffs / piers / aeroways
    gseq = run_tmp_export(
        [
            "w/highway",
            "w/aerialway",
            "w/railway=rail,light_rail,narrow_gauge",
            "w/power=line,minor_line",
            "w/natural=cliff",
            "w/man_made=pier,breakwater",
            "w/aeroway=runway,taxiway",
        ],
        "hw",
    )
    idx = 0
    for feat in iter_geojsonseq(gseq):
        geom = feat.get("geometry") or {}
        if geom.get("type") != "LineString":
            continue
        coords = geom.get("coordinates") or []
        if len(coords) < 2:
            continue
        props = feat.get("properties") or {}
        hw = props.get("highway")
        aerial = props.get("aerialway")
        rw = props.get("railway")
        pwr = props.get("power")
        nat = props.get("natural")
        mm = props.get("man_made")
        aw = props.get("aeroway")

        lod_override = None
        if hw:
            if hw == "service" and props.get("service") in ("parking_aisle", "driveway", "drive-through"):
                continue
            tunnel = props.get("tunnel") == "yes"
            if hw in ("motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"):
                kind, eps = (4 if tunnel else 3), 0.000005
            elif hw in ("tertiary", "tertiary_link", "unclassified", "road"):
                kind, eps = 2, 0.000005
            elif hw in ("residential", "living_street", "service"):
                kind, eps = 2, 0.000005
            elif hw == "track":
                kind, eps = 1, 0.00001
            elif hw in ("path", "footway", "bridleway", "steps", "pedestrian"):
                kind, eps = 0, 0.000005
            else:
                continue
        elif mm == "pier":
            kind, eps = 5, 0.00004
        elif mm == "breakwater":
            kind, eps = 6, 0.00004
        elif aw == "runway":
            kind, eps, lod_override = 37, 0.00004, 1
        elif aw == "taxiway":
            kind, eps, lod_override = 37, 0.00004, 2
        elif aerial in ("cable_car", "gondola", "chair_lift", "drag_lift", "t-bar", "j-bar", "platter", "rope_tow", "mixed_lift", "goods"):
            kind, eps = 10, 0.00008
        elif rw in ("rail", "light_rail", "narrow_gauge"):
            kind, eps = 25, 0.00010
        elif pwr in ("line", "minor_line"):
            kind, eps = 26, 0.00015
        elif nat == "cliff":
            kind, eps = 23, 0.00004
        else:
            continue

        raw_pts = [(c[1], c[0]) for c in coords]
        if not within_region_bbox(raw_pts):
            continue
        simp = rdp_simplify(raw_pts, eps)
        if len(simp) >= 2:
            idx += 1
            diff, is_private, is_ford = classify_osm_trail_meta(props)
            lod_tier = lod_override if lod_override is not None else (_classify_road_lod_tier(hw, props) if hw else 0)
            bridge_val = str(props.get("bridge") or "").strip().lower()
            feats.append(
                {
                    "id": f"{rid}_hw_{idx}",
                    "name": pick_name(props)[:50],
                    "ref": (props.get("ref") or "")[:15],
                    "is_marked": False,
                    "difficulty": diff,
                    "kind": kind,
                    "lod_tier": lod_tier,
                    "is_bridge": bridge_val not in ("", "no", "false"),
                    "is_steps": hw == "steps",
                    "is_private": is_private,
                    "is_ford": is_ford,
                    "points": simp,
                }
            )
    os.remove(gseq)

    # 3. Waterways & water polygons
    gseq = run_tmp_export(
        ["w/waterway=river,stream", "nwr/natural=water", "nwr/waterway=riverbank", "nwr/landuse=reservoir"],
        "water",
    )
    water_idx = [0]
    for feat in iter_geojsonseq(gseq):
        new_f, new_w = process_water_feature(rid, feat, within_region_bbox, water_idx)
        if new_f:
            feats.extend(new_f)
        if new_w:
            wfeats.extend(new_w)
    os.remove(gseq)

    # 4. Landcover & coastline
    gseq = run_tmp_export(
        [
            "nwr/natural=wood,scrub,heath,bare_rock,scree,shingle,grassland,beach,sand,wetland,glacier",
            "nwr/landuse=forest,residential,commercial,retail,industrial,meadow,grass,village_green,recreation_ground,farmland,orchard,vineyard,military,cemetery,quarry",
            "nwr/military",
            "nwr/leisure=park,nature_reserve,stadium,sports_centre,track,golf_course",
            "nwr/amenity=parking,school,university,college,kindergarten,hospital",
            "nwr/office=government",
            "nwr/power=plant",
            "nwr/aeroway=apron,helipad",
            "nwr/boundary=protected_area,national_park",
            "w/natural=coastline",
        ],
        "lc",
    )
    idx = 0
    for feat in iter_geojsonseq(gseq):
        geom, props = feat.get("geometry") or {}, feat.get("properties") or {}
        nat, lu, lei, bnd = props.get("natural"), props.get("landuse"), props.get("leisure"), props.get("boundary")
        am, off, pw, aw = props.get("amenity"), props.get("office"), props.get("power"), props.get("aeroway")
        gtype = geom.get("type")
        name = pick_name(props)[:50]
        if nat == "coastline" and gtype in ("LineString", "MultiLineString"):
            for line in extract_rings(geom):
                if len(line) < 2:
                    continue
                raw_pts = [(c[1], c[0]) for c in line]
                if not within_region_bbox(raw_pts):
                    continue
                simp = rdp_simplify(raw_pts, 0.00008)
                if len(simp) >= 2:
                    idx += 1
                    feats.append(
                        {"id": f"{rid}_coast_{idx}", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 11, "points": simp}
                    )
            continue
        if gtype not in ("Polygon", "MultiPolygon"):
            continue
        if nat == "wood" or lu == "forest":
            kind, eps = 13, 0.00030
        elif bnd in ("protected_area", "national_park") or lei == "nature_reserve":
            kind, eps = 14, 0.00035
        elif lu == "residential":
            kind, eps = 16, 0.00022
        elif am == "parking":
            kind, eps = 30, 0.00018
        elif lei == "park" or lu in ("recreation_ground", "village_green"):
            kind, eps = 31, 0.00022
        elif lu == "industrial" or pw == "plant":
            kind, eps = 32, 0.00022
        elif lu in ("commercial", "retail"):
            kind, eps = 33, 0.00022
        elif am in ("school", "university", "college", "kindergarten", "hospital") or off == "government":
            kind, eps = 34, 0.00020
        elif lei in ("stadium", "sports_centre", "track", "golf_course"):
            kind, eps = 35, 0.00020
        elif aw in ("apron", "helipad"):
            kind, eps = 36, 0.00018
        elif nat in ("scrub", "heath"):
            kind, eps = 17, 0.00028
        elif nat in ("bare_rock", "scree", "shingle"):
            kind, eps = 18, 0.00028
        elif nat == "glacier":
            kind, eps = 24, 0.00028
        elif nat == "grassland" or lu in ("meadow", "grass"):
            kind, eps = 19, 0.00028
        elif nat in ("beach", "sand"):
            kind, eps = 20, 0.00022
        elif lu in ("farmland", "orchard", "vineyard"):
            kind, eps = 21, 0.00030
        elif nat == "wetland":
            kind, eps = 22, 0.00030
        elif lu == "military" or (props.get("military") and props.get("military") != "no"):
            kind, eps = 27, 0.00022
        elif lu == "cemetery":
            kind, eps = 28, 0.00022
        elif lu == "quarry":
            kind, eps = 29, 0.00022
        else:
            continue
        for ring in extract_rings(geom):
            if len(ring) < 4:
                continue
            pts = [(c[1], c[0]) for c in ring]
            if not within_region_bbox(pts):
                continue
            la_min, la_max = min(p[0] for p in pts), max(p[0] for p in pts)
            lo_min, lo_max = min(p[1] for p in pts), max(p[1] for p in pts)
            if max(la_max - la_min, lo_max - lo_min) < 0.0006:
                continue
            simp = rdp_simplify(pts, eps)
            if len(simp) >= 4:
                if simp[0] != simp[-1]:
                    simp.append(simp[0])
                idx += 1
                feats.append(
                    {"id": f"{rid}_lc_{idx}", "name": name if kind in (14, 27, 28, 29, 31, 34, 35, 36) else "", "ref": "", "is_marked": False, "difficulty": 0, "kind": kind, "points": simp}
                )
    os.remove(gseq)

    # 5. POIs: curated + GeoNames + OSM
    tile_set = {(int(t[0]), int(t[1])) for t in reg["tiles"]}
    buf_deg, min_buf_ele = 1.05, 1400.0
    candidates = []
    for pid, name, lat, lon, ele, ptype, prom in CURATED_PEAKS:
        in_core = (int(math.floor(lat)), int(math.floor(lon))) in tile_set
        in_buf = (
            ptype == "PEAK"
            and ele >= min_buf_ele
            and (min_la - buf_deg) <= lat <= (max_la + buf_deg)
            and (min_lo - buf_deg) <= lon <= (max_lo + buf_deg)
        )
        if in_core or in_buf:
            poi = {"id": pid, "name": name, "lat": lat, "lon": lon, "elevation": ele, "type": ptype, "prominence": prom}
            curated_loc = CURATED_PEAK_LOCALIZED_NAMES.get(pid)
            if curated_loc:
                attach_localized_fields(poi, **curated_loc)
            candidates.append(poi)

    for gcode in reg["geonames"]:
        gtxt = ensure_geonames(gcode, geonames_dir)
        with open(gtxt, encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) < 17:
                    continue
                lat, lon = float(parts[4]), float(parts[5])
                in_core = (int(math.floor(lat)), int(math.floor(lon))) in tile_set
                in_buf_box = (min_la - buf_deg) <= lat <= (max_la + buf_deg) and (min_lo - buf_deg) <= lon <= (max_lo + buf_deg)
                if not in_core and not in_buf_box:
                    continue
                gid, name = parts[0], parts[1].strip()
                if not name:
                    continue
                fclass, fcode = parts[6], parts[7]
                pop = int(parts[14]) if parts[14].isdigit() else 0
                elev_str, dem_str = parts[15].strip(), parts[16].strip()
                raw_ele = (
                    float(elev_str)
                    if elev_str and elev_str.lstrip("-").isdigit()
                    else (
                        float(dem_str)
                        if dem_str and dem_str.lstrip("-").isdigit() and float(dem_str) > -500
                        else max(2.0, round(sampler.sample_elev(lat, lon)))
                    )
                )
                ele = max(2.0, min(9000.0, raw_ele))
                ptype, prom = None, 0.45
                if fclass == "P" and in_core:
                    if fcode in ("PPLC", "PPLA"):
                        ptype, prom = "SETTLEMENT", 0.85 if pop >= 300_000 else 0.78
                    elif fcode == "PPLA2":
                        ptype, prom = "SETTLEMENT", 0.66 if pop >= 35_000 else 0.60
                    elif fcode == "PPLA3":
                        ptype, prom = "SETTLEMENT", 0.52
                    elif fcode == "PPL":
                        ptype, prom = "SETTLEMENT", 0.54 if pop >= 5_000 else (0.44 if pop >= 500 else 0.36)
                elif fclass == "T":
                    if fcode in ("MT", "PK", "VLC", "HLL", "PT"):
                        ele = max(ele, round(sampler.sample_elev(lat, lon)))
                        min_req = 120.0 if fcode in ("MT", "PK", "VLC") else 350.0
                        if not in_core:
                            min_req = min_buf_ele
                        if ele >= min_req:
                            ptype, prom = "PEAK", min(0.95, 0.42 + (ele / 8848.0) * 0.50)
                    elif fcode in ("PASS", "SDL") and in_core:
                        ptype, prom = "SADDLE", min(0.74, 0.46 + (ele / 5500.0) * 0.24)
                elif fclass == "S" and in_core:
                    if fcode in ("ANS", "CSTL", "RUIN", "MNMT", "FT"):
                        ptype, prom = "RUINS", 0.56
                    elif fcode == "CAVE":
                        ptype, prom = "CAVE", 0.48
                    elif fcode in ("HUT", "SHLT"):
                        ptype, prom = "HUT", 0.48
                    elif fcode == "CMP":
                        ptype, prom = "CAMP", 0.46
                elif fclass == "H" and in_core:
                    if fcode in ("FLLS", "WTRW"):
                        ptype, prom = "WATERFALL", 0.50
                    elif fcode in ("SPNG", "WLL"):
                        ptype, prom = "SPRING", 0.42
                if ptype:
                    candidates.append(
                        {
                            "id": f"rg_{rid}_{gid}",
                            "name": name,
                            "lat": round(lat, 5),
                            "lon": round(lon, 5),
                            "elevation": float(round(ele)),
                            "type": ptype,
                            "prominence": round(prom, 3),
                            "_gid": gid,
                            "_gcode": gcode,
                        }
                    )

    gn_target_gids = {c["_gid"] for c in candidates if c.get("_gid")}
    gn_alt_map = load_geonames_alt_names(geonames_dir, gn_target_gids) if gn_target_gids else {}
    for c in candidates:
        gid = c.pop("_gid", None)
        gcode = c.pop("_gcode", None)
        if not gid:
            continue
        alt = gn_alt_map.get(gid) or {}
        name_en = alt.get("name_en")
        name_ru = alt.get("name_ru")
        name_tr = alt.get("name_tr")
        name_local = None
        g_up = str(gcode or "").upper()
        if g_up in ("RU", "BY") and name_ru:
            name_local = name_ru
        elif g_up == "TR" and name_tr:
            name_local = name_tr
        attach_localized_fields(c, name_en=name_en, name_ru=name_ru, name_tr=name_tr, name_local=name_local)

    gseq = run_tmp_export(
        [
            "n/natural=peak,volcano,spring,cave_entrance,saddle",
            "n/mountain_pass=yes",
            "n/waterway=waterfall",
            "nwr/amenity=shelter,drinking_water,parking,pharmacy,hospital,clinic,doctors,bank,atm,place_of_worship,fuel,cafe,restaurant,fast_food,bakery,toilets",
            "n/man_made=water_well,water_tap",
            "n/highway=bus_stop",
            "n/railway=station,halt",
            "nwr/public_transport=station",
            "n/emergency=fire_lookout",
            "nwr/sport=climbing",
            "nwr/tourism=camp_site,caravan_site,alpine_hut,wilderness_hut,viewpoint,hotel,hostel,guest_house,motel,museum,attraction,gallery,information",
            "nwr/shop=supermarket,convenience,bakery,mall,outdoor,sports",
            "nwr/leisure=park,water_park",
            "nwr/historic=ruins,castle,monastery,fort,archaeological_site,monument,memorial,caravanserai",
        ],
        "pois",
    )
    osm_idx = 0
    for feat in iter_geojsonseq(gseq):
        geom = feat.get("geometry") or {}
        gtype, coords = geom.get("type"), geom.get("coordinates") or []
        if gtype == "Point" and len(coords) >= 2:
            lon, lat = coords[0], coords[1]
        elif gtype in ("Polygon", "MultiPolygon"):
            rings = extract_rings(geom)
            if not rings or not rings[0]:
                continue
            lat = sum(c[1] for c in rings[0]) / len(rings[0])
            lon = sum(c[0] for c in rings[0]) / len(rings[0])
        else:
            continue
        if (int(math.floor(lat)), int(math.floor(lon))) not in tile_set:
            continue
        props = feat.get("properties") or {}
        name, osm_loc = extract_osm_poi_names(props, max_len=60)
        if not name:
            continue
        ele = None
        if props.get("ele"):
            try:
                ele = float(str(props["ele"]).split(";")[0].replace("m", "").strip())
            except Exception:
                ele = None
        if ele is None:
            ele = max(2.0, round(sampler.sample_elev(lat, lon)))
        ptype, prom = classify_osm_poi_type(props)
        if not ptype:
            continue
        if ptype == "PEAK":
            prom = min(0.95, 0.44 + (ele / 8848.0) * 0.48)
        elif ptype == "SADDLE":
            prom = min(0.75, 0.48 + (ele / 5500.0) * 0.24)
        osm_idx += 1
        poi = {
            "id": f"{rid}_osm_{osm_idx}",
            "name": name,
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "elevation": float(round(max(2.0, min(9000.0, ele)))),
            "type": ptype,
            "prominence": round(prom, 3),
        }
        attach_localized_fields(poi, **osm_loc)
        candidates.append(poi)
    os.remove(gseq)

    deduped = dedupe_and_merge_pois(candidates, limit=14000)

    raw_pois = json.dumps({"pois": deduped}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    gz_pois = gzip.compress(raw_pois, compresslevel=9)
    p_sz, p_sha = _sha256_and_write(os.path.join(out_assets_dir, f"{rid}__pois.json.gz"), gz_pois)

    raw_trails_v1 = encode_ktr1(feats)
    gz_trails_v1 = gzip.compress(raw_trails_v1, compresslevel=9)
    t1_sz, t1_sha = _sha256_and_write(os.path.join(out_assets_dir, f"{rid}__trails.bin.gz"), gz_trails_v1)

    raw_trails_v2 = encode_ktr2(feats)
    gz_trails_v2 = gzip.compress(raw_trails_v2, compresslevel=9)
    t2_sz, t2_sha = _sha256_and_write(os.path.join(out_assets_dir, f"{rid}__trails_v2.bin.gz"), gz_trails_v2)

    raw_water = encode_ktr1(wfeats)
    gz_water = gzip.compress(raw_water, compresslevel=9)
    w_sz, w_sha = _sha256_and_write(os.path.join(out_assets_dir, f"{rid}__water.bin.gz"), gz_water)

    b_sz, b_raw_sz, b_sha, b_cnt = build_buildings_kbl1_from_pbf(
        pbf_path,
        os.path.join(out_assets_dir, f"{rid}__buildings.kbld.gz"),
        within_region_bbox,
        work_dir,
    )

    m_sz, m_raw_sz, m_sha, m_polys, m_lines, m_pts = build_micro_details_kmd1_from_pbf(
        pbf_path,
        os.path.join(out_assets_dir, f"{rid}__micro_details.kmd.gz"),
        within_region_bbox,
        work_dir,
    )

    print(
        f"Region {rid}: {len(deduped)} POIs ({p_sz/1024:.0f} KB), "
        f"{len(feats)} trails/roads/lc (KTR1 {t1_sz/1024/1024:.2f} MB, KTR2 {t2_sz/1024/1024:.2f} MB), "
        f"{len(wfeats)} water ({w_sz/1024:.0f} KB), "
        f"{b_cnt} buildings ({b_sz/1024:.0f} KB), "
        f"micro {m_polys}p/{m_lines}l/{m_pts}pt ({m_sz/1024:.0f} KB)",
        flush=True,
    )

    if os.path.exists(pbf_path):
        os.remove(pbf_path)

    next_ver = int((prev_entry or {}).get("version", 0)) + 1
    rel_base = release_base_url.rstrip("/")
    entry = {
        "id": rid,
        "version": next_ver,
        "pack_schema": PACK_SCHEMA_VERSION,
        "osm_timestamp": osm_timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "name_en": reg["name_en"],
        "name_ru": reg["name_ru"],
        "name_tr": reg["name_tr"],
        "bbox": [min_la, min_lo, max_la, max_lo],
        "tiles": [format_hgt_name(la, lo) for la, lo in sorted(reg["tiles"])],
        "horizon_tiles": [format_hgt_name(la, lo) for la, lo in sorted(reg.get("horizon_tiles", []))],
        "files": {
            "trails.bin.gz": {"url": f"{rel_base}/{rid}__trails.bin.gz", "size": t1_sz, "raw_size": len(raw_trails_v1), "sha256": t1_sha},
            "trails_v2.bin.gz": {"url": f"{rel_base}/{rid}__trails_v2.bin.gz", "size": t2_sz, "raw_size": len(raw_trails_v2), "sha256": t2_sha},
            "pois.json.gz": {"url": f"{rel_base}/{rid}__pois.json.gz", "size": p_sz, "raw_size": len(raw_pois), "sha256": p_sha},
            "water.bin.gz": {"url": f"{rel_base}/{rid}__water.bin.gz", "size": w_sz, "raw_size": len(raw_water), "sha256": w_sha},
            "buildings.kbld.gz": {"url": f"{rel_base}/{rid}__buildings.kbld.gz", "size": b_sz, "raw_size": b_raw_sz, "sha256": b_sha},
            "micro_details.kmd.gz": {"url": f"{rel_base}/{rid}__micro_details.kmd.gz", "size": m_sz, "raw_size": m_raw_sz, "sha256": m_sha},
        },
    }
    return entry
