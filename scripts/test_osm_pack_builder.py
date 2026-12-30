#!/usr/bin/env python3
"""Unit tests for kairn-regions-data/scripts/osm_pack_builder.py water geometry & classification."""
import io
import json
import math
import os
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osm_pack_builder import (  # noqa: E402
    PACK_SCHEMA_VERSION,
    POLY_BRIDGE,
    PT_SPORT_SKATEBOARD,
    PT_SPORT_VOLLEYBALL,
    attach_localized_fields,
    classify_osm_micro_feature,
    classify_osm_poi_type,
    classify_osm_trail_meta,
    dedupe_and_merge_pois,
    download_file,
    encode_kbl1,
    encode_kmd1,
    encode_ktr1,
    encode_ktr2,
    extract_osm_poi_names,
    extract_polygon_rings_with_holes,
    parse_geonames_alt_names_lines,
    process_water_feature,
    signed_polygon_area_m2,
)
from regions_catalog import CURATED_PEAKS, CURATED_PEAK_LOCALIZED_NAMES  # noqa: E402
import update_regions  # noqa: E402


class TestOsmPackBuilderWater(unittest.TestCase):
    def _always_in_bbox(self, _pts):
        return True

    def test_river_multipolygon_with_island_emits_river_area_and_cw_hole(self):
        # 500 m x 200 m river channel with an inner island (~60 m x 60 m = 3600 m2)
        outer = [
            [30.5000, 36.5800],
            [30.5055, 36.5800],
            [30.5055, 36.5818],
            [30.5000, 36.5818],
            [30.5000, 36.5800],
        ]
        island = [
            [30.5020, 36.5806],
            [30.5020, 36.5812],
            [30.5027, 36.5812],
            [30.5027, 36.5806],
            [30.5020, 36.5806],
        ]
        feat = {
            "type": "Feature",
            "properties": {
                "natural": "water",
                "water": "river",
                "intermittent": "yes",
                "name": "Kemer Cay",
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [outer, island],
            },
        }
        rings = extract_polygon_rings_with_holes(feat["geometry"])
        self.assertEqual(len(rings), 1)
        self.assertEqual(len(rings[0][1]), 1)

        idx_state = [0]
        feats, wfeats = process_water_feature("antalya_taurus", feat, self._always_in_bbox, idx_state)
        self.assertEqual(len(feats), 2)
        self.assertEqual(len(wfeats), 2)

        outer_rec, isl_rec = feats
        self.assertEqual(outer_rec["kind"], 12)
        self.assertEqual(outer_rec["difficulty"], 1)
        self.assertEqual(outer_rec["name"], "Kemer Cay")
        self.assertGreater(signed_polygon_area_m2(outer_rec["points"][:-1]), 0.0)

        self.assertEqual(isl_rec["kind"], 12)
        self.assertEqual(isl_rec["difficulty"], 1)
        self.assertEqual(isl_rec["id"], f"{outer_rec['id']}_isl_0")
        self.assertEqual(isl_rec["name"], "")
        self.assertLess(signed_polygon_area_m2(isl_rec["points"][:-1]), 0.0)

    def test_intermittent_river_line_sets_difficulty_and_preserves_bends(self):
        # River with an ~8 m meander bend (which old 0.00018 deg / 20 m tolerance flattened)
        coords = [
            [30.51000, 36.58000],
            [30.51100, 36.58007],  # ~7.8 m lateral bend
            [30.51200, 36.58000],
        ]
        feat = {
            "type": "Feature",
            "properties": {
                "waterway": "river",
                "intermittent": "yes",
                "name": "Agva Deresi",
            },
            "geometry": {
                "type": "LineString",
                "coordinates": coords,
            },
        }
        feats, wfeats = process_water_feature("antalya_taurus", feat, self._always_in_bbox, [0])
        self.assertEqual(len(feats), 1)
        self.assertEqual(len(wfeats), 1)
        rec = feats[0]
        self.assertEqual(rec["kind"], 7)
        self.assertEqual(rec["difficulty"], 1)
        self.assertEqual(len(rec["points"]), 3, "8 m river bend must survive tighter ~5 m RDP simplification")

    def test_filters_swimming_pools_wastewater_and_tiny_puddles(self):
        pool = {
            "type": "Feature",
            "properties": {"natural": "water", "leisure": "swimming_pool"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[30.5, 36.5], [30.502, 36.5], [30.502, 36.502], [30.5, 36.502], [30.5, 36.5]]],
            },
        }
        wastewater = {
            "type": "Feature",
            "properties": {"natural": "water", "water": "wastewater"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[30.5, 36.5], [30.502, 36.5], [30.502, 36.502], [30.5, 36.502], [30.5, 36.5]]],
            },
        }
        tiny_puddle = {
            "type": "Feature",
            "properties": {"natural": "water"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[30.5000, 36.5000], [30.5002, 36.5000], [30.5002, 36.5002], [30.5000, 36.5002], [30.5000, 36.5000]]],
            },
        }
        for bad in (pool, wastewater, tiny_puddle):
            f, w = process_water_feature("test_reg", bad, self._always_in_bbox, [0])
            self.assertEqual(f, [])
            self.assertEqual(w, [])


class TestOsmPackBuilderLocalization(unittest.TestCase):
    def test_extract_osm_poi_names_preserves_local_and_translations(self):
        props = {
            "name": "Гора Эльбрус",
            "name:en": "Mount Elbrus",
            "name:ru": "Эльбрус",
            "name:tr": "Elbruz Dağı",
        }
        base_name, loc = extract_osm_poi_names(props, max_len=60)
        self.assertEqual(base_name, "Mount Elbrus")
        self.assertEqual(loc["name_en"], "Mount Elbrus")
        self.assertEqual(loc["name_ru"], "Эльбрус")
        self.assertEqual(loc["name_tr"], "Elbruz Dağı")
        self.assertEqual(loc["name_local"], "Гора Эльбрус")

        poi = {"id": "p1", "name": base_name}
        attach_localized_fields(poi, **loc)
        self.assertNotIn("name_en", poi)  # omitted because equal to base name
        self.assertEqual(poi["name_ru"], "Эльбрус")
        self.assertEqual(poi["name_tr"], "Elbruz Dağı")
        self.assertEqual(poi["name_local"], "Гора Эльбрус")

    def test_extract_osm_poi_names_when_only_local_present(self):
        base_name, loc = extract_osm_poi_names({"name": "Казбек", "name:ru": "Казбек"})
        self.assertEqual(base_name, "Казбек")
        self.assertNotIn("name_local", loc)
        self.assertEqual(loc["name_ru"], "Казбек")

    def test_parse_geonames_alt_names_lines_ranks_preferred_and_non_historic(self):
        lines = [
            "1\t524901\tru\tMoscou\t0\t0\t0\t0",
            "2\t524901\tru\tТретий Рим\t1\t0\t0\t1",  # historic even though preferred!
            "3\t524901\tru\tМосква\t1\t0\t0\t0",
            "4\t524901\ten\tMoscow City Colloquial\t0\t0\t1\t0",
            "5\t524901\ten\tMoscow\t1\t1\t0\t0",
            "6\t524901\ttr\tMoskova\t1\t0\t0\t0",
            "7\t999999\tru\tOtherCity\t1\t0\t0\t0",
            b"8\t745044\tru\t\xd0\xa6\xd0\xb0\xd1\x80\xd1\x8c\xd0\xb3\xd1\x80\xd0\xb0\xd0\xb4\t0\t0\t0\t1",
            "9\t745044\ttr\tİstanbul\t1\t0\t0\t0",
        ]
        parsed = parse_geonames_alt_names_lines(lines, {"524901", "745044"})
        self.assertEqual(parsed["524901"]["name_ru"], "Москва")
        self.assertEqual(parsed["524901"]["name_en"], "Moscow")
        self.assertEqual(parsed["524901"]["name_tr"], "Moskova")
        self.assertEqual(parsed["745044"]["name_tr"], "İstanbul")
        # Historic only fallback still parses if no non-historic exists
        self.assertIn("name_ru", parsed["745044"])
        self.assertNotIn("999999", parsed)

    def test_dedupe_and_merge_pois_merges_translations_across_aliases_and_yo(self):
        cands = [
            {
                "id": "hi_prio",
                "name": "Belukha Mountain",
                "lat": 49.806,
                "lon": 86.589,
                "elevation": 4506.0,
                "type": "PEAK",
                "prominence": 0.98,
                "name_ru": "Белуха",
            },
            {
                "id": "lo_prio_osm",
                "name": "Белуха",
                "lat": 49.806,
                "lon": 86.589,
                "elevation": 4500.0,
                "type": "PEAK",
                "prominence": 0.85,
                "name_tr": "Beluça",
                "name_local": "Белуха",
            },
            {
                "id": "yo_1",
                "name": "Зелёная гора",
                "lat": 43.100,
                "lon": 42.100,
                "elevation": 1800.0,
                "type": "PEAK",
                "prominence": 0.70,
            },
            {
                "id": "yo_2",
                "name": "Зеленая гора",
                "lat": 43.100,
                "lon": 42.100,
                "elevation": 1790.0,
                "type": "PEAK",
                "prominence": 0.60,
                "name_en": "Zelenaya Mountain",
            },
        ]
        deduped = dedupe_and_merge_pois(cands, limit=10)
        self.assertEqual(len(deduped), 2)
        by_id = {p["id"]: p for p in deduped}
        self.assertIn("hi_prio", by_id)
        self.assertEqual(by_id["hi_prio"]["name_ru"], "Белуха")
        self.assertEqual(by_id["hi_prio"]["name_tr"], "Beluça")
        self.assertEqual(by_id["hi_prio"]["name_local"], "Белуха")
        self.assertEqual(by_id["yo_1"]["name_en"], "Zelenaya Mountain")

    def test_curated_peak_localized_names_covers_all_curated_peaks(self):
        for row in CURATED_PEAKS:
            pid = row[0]
            self.assertIn(pid, CURATED_PEAK_LOCALIZED_NAMES, f"Missing CURATED_PEAK_LOCALIZED_NAMES entry for {pid}")
            entry = CURATED_PEAK_LOCALIZED_NAMES[pid]
            self.assertTrue(entry.get("name_ru"), f"Missing name_ru for {pid}")
            if pid.startswith("ru_pk_"):
                self.assertTrue(entry.get("name_local"), f"Missing Russian name_local for {pid}")

    def test_encode_ktr2_preserves_extended_kinds_and_flags(self):
        records = [
            {
                "id": "gl_1",
                "name": "Bezengi Glacier",
                "ref": "",
                "is_marked": False,
                "difficulty": 0,
                "kind": 24,  # GLACIER
                "points": [(43.10, 43.05), (43.11, 43.06)],
            },
            {
                "id": "tr_1",
                "name": "Alpine Ridge",
                "ref": "E4",
                "is_marked": True,
                "difficulty": 2,
                "kind": 0,  # TRAIL
                "is_private": True,
                "is_ford": True,
                "points": [(43.20, 43.10), (43.21, 43.11)],
            },
            {
                "id": "rw_1",
                "name": "Narrow Gauge",
                "ref": "",
                "is_marked": False,
                "difficulty": 0,
                "kind": 25,  # RAILWAY
                "points": [(43.30, 43.15), (43.31, 43.16)],
            },
        ]
        blob = encode_ktr2(records)
        self.assertEqual(blob[:4], b"KTR2")
        import struct
        count = struct.unpack(">I", blob[4:8])[0]
        self.assertEqual(count, 3)
        # First record header: flags1=0, kind=24, flags2=0
        self.assertEqual(blob[8], 0)
        self.assertEqual(blob[9], 24)
        self.assertEqual(blob[10], 0)

    def test_classify_osm_trail_meta_and_poi_type(self):
        diff, is_priv, is_ford = classify_osm_trail_meta({
            "sac_scale": "demanding_mountain_hiking",
            "access": "private",
            "ford": "yes",
        })
        self.assertEqual(diff, 2)
        self.assertTrue(is_priv)
        self.assertTrue(is_ford)

        self.assertEqual(classify_osm_poi_type({"natural": "spring"})[0], "SPRING")
        self.assertEqual(classify_osm_poi_type({"amenity": "drinking_water"})[0], "SPRING")
        self.assertEqual(classify_osm_poi_type({"waterway": "waterfall"})[0], "WATERFALL")
        self.assertEqual(classify_osm_poi_type({"tourism": "alpine_hut"})[0], "HUT")
        self.assertEqual(classify_osm_poi_type({"amenity": "shelter"})[0], "HUT")
        self.assertEqual(classify_osm_poi_type({"tourism": "camp_site"})[0], "CAMP")
        self.assertEqual(classify_osm_poi_type({"amenity": "parking"})[0], "PARKING")
        self.assertEqual(classify_osm_poi_type({"tourism": "viewpoint"})[0], "VIEWPOINT")

    def _unpack_ktr1_flags_list(self, blob):
        self.assertEqual(blob[:4], b"KTR1")
        count = struct.unpack(">I", blob[4:8])[0]
        pos = 8
        out = []
        for _ in range(count):
            flags = blob[pos]
            pos += 1
            for _ in range(3):
                slen = blob[pos]
                pos += 1 + slen
            pts_cnt = struct.unpack(">H", blob[pos:pos + 2])[0]
            pos += 2 + 8 + max(0, pts_cnt - 1) * 4
            out.append(flags)
        self.assertEqual(pos, len(blob))
        return out

    def _unpack_ktr2_headers_list(self, blob):
        self.assertEqual(blob[:4], b"KTR2")
        count = struct.unpack(">I", blob[4:8])[0]
        pos = 8
        out = []
        for _ in range(count):
            flags1 = blob[pos]
            kind_ord = blob[pos + 1]
            flags2 = blob[pos + 2]
            pos += 3
            for _ in range(3):
                slen = blob[pos]
                pos += 1 + slen
            pts_cnt = struct.unpack(">H", blob[pos:pos + 2])[0]
            pos += 2 + 8 + max(0, pts_cnt - 1) * 4
            out.append((flags1, kind_ord, flags2))
        self.assertEqual(pos, len(blob))
        return out

    def test_encode_ktr1_skips_ktr2_kinds_and_maps_cliff_bridge_steps_and_hydro(self):
        pts = [(43.10, 43.05), (43.11, 43.06)]
        records = [
            {"id": "c1", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 23, "points": pts},
            {"id": "g1", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 24, "points": pts},
            {"id": "r1", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 25, "points": pts},
            {"id": "p1", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 26, "points": pts},
            {"id": "b1", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 0, "is_bridge": True, "points": pts},
            {"id": "s1", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 0, "is_steps": True, "points": pts},
            {"id": "a1", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 10, "is_intermittent": True, "points": pts},
            {"id": "w1", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 7, "is_intermittent": True, "points": pts},
        ]
        blob = encode_ktr1(records)
        flags = self._unpack_ktr1_flags_list(blob)
        self.assertEqual(len(flags), 5)  # GLACIER(24), RAILWAY(25), POWER_LINE(26) skipped
        decoded = [((f >> 3) & 31, (f >> 1) & 3) for f in flags]
        self.assertEqual(
            decoded,
            [
                (31, 0),  # CLIFF -> WIRE_KIND_CLIFF (31)
                (30, 0),  # TRAIL + is_bridge -> 30
                (29, 0),  # TRAIL + is_steps -> 29
                (10, 0),  # AERIALWAY -> 10, NOT treated as hydro
                (7, 1),   # RIVER + is_intermittent -> diff=1
            ],
        )

    def test_encode_ktr2_hydro_intermittent_includes_river_not_aerialway(self):
        pts = [(43.10, 43.05), (43.11, 43.06)]
        records = [
            {"id": "rv", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 7, "is_intermittent": True, "points": pts},
            {"id": "aw", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 10, "is_intermittent": True, "points": pts},
        ]
        blob = encode_ktr2(records)
        headers = self._unpack_ktr2_headers_list(blob)
        self.assertEqual([(k, (f1 >> 1) & 3) for f1, k, _ in headers], [(7, 1), (10, 0)])

    def test_cmd_check_only_flags_old_pack_schema_or_missing_trails_v2(self):
        fake_countries = {"testland": {}}
        fake_regions = [{"id": "tl_north", "country": "testland", "pbf_urls": ["https://example.invalid/tl.osm.pbf"]}]

        def run_check(manifest_obj):
            with tempfile.TemporaryDirectory() as tmp:
                m_path = os.path.join(tmp, "manifest.json")
                out_path = os.path.join(tmp, "github_output.txt")
                with open(m_path, "w", encoding="utf-8") as f:
                    json.dump(manifest_obj, f)
                args = type("Args", (), {
                    "manifest": m_path,
                    "country": "all",
                    "min_age_days": 21.0,
                    "force": False,
                    "github_output": out_path,
                })()
                buf = io.StringIO()
                with (
                    patch.object(update_regions, "COUNTRIES", fake_countries),
                    patch.object(update_regions, "REGIONS", fake_regions),
                    patch.object(update_regions, "fetch_geofabrik_timestamp", return_value="2026-12-01T00:00:00Z"),
                    redirect_stdout(buf),
                ):
                    update_regions.cmd_check_only(args)
                with open(out_path, encoding="utf-8") as f:
                    return dict(line.strip().split("=", 1) for line in f if "=" in line), buf.getvalue()

        # Legacy entry (fresh timestamp, no pack_schema or trails_v2) -> must rebuild
        out1, log1 = run_check({
            "regions": {
                "tl_north": {
                    "osm_timestamp": "2026-12-01T00:00:00Z",
                    "files": {"trails.bin.gz": {"url": "x"}},
                },
            },
        })
        self.assertEqual(out1["has_updates"], "true")
        self.assertEqual(json.loads(out1["countries_matrix"]), ["testland"])
        self.assertIn("trails_v2.bin.gz", log1)

        # pack_schema == 2 without trails_v2.bin.gz -> must rebuild
        out2, _ = run_check({
            "regions": {
                "tl_north": {
                    "pack_schema": PACK_SCHEMA_VERSION,
                    "osm_timestamp": "2026-12-01T00:00:00Z",
                    "files": {"trails.bin.gz": {"url": "x"}},
                },
            },
        })
        self.assertEqual(out2["has_updates"], "true")

        # pack_schema == PACK_SCHEMA_VERSION without micro_details.kmd.gz -> must rebuild
        out2b, _ = run_check({
            "regions": {
                "tl_north": {
                    "pack_schema": PACK_SCHEMA_VERSION,
                    "osm_timestamp": "2026-12-01T00:00:00Z",
                    "files": {
                        "trails.bin.gz": {"url": "x"},
                        "trails_v2.bin.gz": {"url": "x2"},
                        "buildings.kbld.gz": {"url": "x3"},
                    },
                },
            },
        })
        self.assertEqual(out2b["has_updates"], "true")

        # pack_schema == PACK_SCHEMA_VERSION with all required files and fresh timestamp -> skip
        out3, _ = run_check({
            "regions": {
                "tl_north": {
                    "pack_schema": PACK_SCHEMA_VERSION,
                    "osm_timestamp": "2026-12-01T00:00:00Z",
                    "files": {
                        "trails.bin.gz": {"url": "x"},
                        "trails_v2.bin.gz": {"url": "x2"},
                        "buildings.kbld.gz": {"url": "x3"},
                        "micro_details.kmd.gz": {"url": "x4"},
                    },
                },
            },
        })
        self.assertEqual(out3["has_updates"], "false")
        self.assertEqual(json.loads(out3["countries_matrix"]), [])

    def test_encode_kbl1_writes_valid_header_and_cell_index(self):
        ring = [(36.880, 30.700), (36.880, 30.701), (36.881, 30.701), (36.881, 30.700)]
        blob = encode_kbl1([(ring, 1, 12, "10A")])
        self.assertEqual(blob[:4], b"KBL1")
        cell_size_e5, cell_count = struct.unpack(">HI", blob[4:10])
        self.assertEqual(cell_size_e5, 2500)
        self.assertEqual(cell_count, 1)

    def test_encode_kbl1_supports_holes_and_building_name_flags(self):
        outer = [(36.8800, 30.7000), (36.8800, 30.7010), (36.8810, 30.7010), (36.8810, 30.7000)]
        hole = [(36.8803, 30.7003), (36.8803, 30.7007), (36.8807, 30.7007), (36.8807, 30.7003)]
        blob = encode_kbl1([(outer, 1, 18, "42", [hole], "Museum")])
        self.assertEqual(blob[:4], b"KBL1")
        _, cell_count = struct.unpack(">HI", blob[4:10])
        self.assertEqual(cell_count, 1)
        data_off, data_len = struct.unpack(">II", blob[14:22])
        payload = blob[data_off:data_off + data_len]
        count = struct.unpack(">H", payload[:2])[0]
        self.assertEqual(count, 1)
        flags = payload[2]
        self.assertEqual(flags & 0x07, 1)
        self.assertTrue(flags & 0x08)   # height
        self.assertTrue(flags & 0x10)   # housenumber
        self.assertTrue(flags & 0x40)   # holes
        self.assertTrue(flags & 0x80)   # name
        # Parse past height(1), hn(1+2), name(1+6) -> vertex count 4
        pos = 3 + 1 + (1 + 2)
        name_len = payload[pos]
        self.assertEqual(payload[pos + 1:pos + 1 + name_len], b"Museum")
        pos += 1 + name_len
        v_count = payload[pos]
        self.assertEqual(v_count, 4)
        # Skip v_count(1) + lat0/lon0(4) + 3 deltas(6) -> hole_count == 1
        hole_pos = pos + 1 + 4 + 6
        self.assertEqual(payload[hole_pos], 1)

    def test_encode_kmd1_and_classify_micro_details(self):
        ring = [(36.8800, 30.7000), (36.8800, 30.7005), (36.8805, 30.7005), (36.8805, 30.7000)]
        polys, lines, pts = classify_osm_micro_feature({"man_made": "bridge", "name": "Old Bridge"}, "Polygon", [ring])
        self.assertEqual(len(polys), 1)
        self.assertEqual(polys[0][1], POLY_BRIDGE)

        _, _, v_pts = classify_osm_micro_feature({"leisure": "pitch", "sport": "volleyball"}, "Point", [[(36.8802, 30.7002)]])
        self.assertEqual(v_pts[0][2], PT_SPORT_VOLLEYBALL)

        _, _, s_pts = classify_osm_micro_feature({"leisure": "pitch", "sport": "skateboard"}, "Point", [[(36.8803, 30.7003)]])
        self.assertEqual(s_pts[0][2], PT_SPORT_SKATEBOARD)

        blob = encode_kmd1(polys, lines, v_pts + s_pts)
        self.assertEqual(blob[:4], b"KMD1")
        cell_size_e5, cell_count = struct.unpack(">HI", blob[4:10])
        self.assertEqual(cell_size_e5, 2500)
        self.assertEqual(cell_count, 1)

    def test_encode_ktr1_fallback_and_ktr2_urban_and_aeroway_ordinals(self):
        pts = [(36.88, 30.70), (36.89, 30.71), (36.89, 30.70), (36.88, 30.70)]
        records = [
            {"id": "pk", "name": "Park", "ref": "", "is_marked": False, "difficulty": 0, "kind": 31, "points": pts},
            {"id": "ind", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 32, "points": pts},
            {"id": "com", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 33, "points": pts},
            {"id": "inst", "name": "Campus", "ref": "", "is_marked": False, "difficulty": 0, "kind": 34, "points": pts},
            {"id": "spt", "name": "Stadium", "ref": "", "is_marked": False, "difficulty": 0, "kind": 35, "points": pts},
            {"id": "ap", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 36, "points": pts},
            {"id": "rw", "name": "RWY 18", "ref": "", "is_marked": False, "difficulty": 0, "kind": 37, "lod_tier": 1, "points": pts[:2]},
        ]
        ktr1_flags = self._unpack_ktr1_flags_list(encode_ktr1(records))
        # PARK(31)->19, INDUSTRIAL(32)->16, COMMERCIAL(33)->16, INSTITUTIONAL(34)->16, SPORTS(35)->19; AEROWAY_*(36,37) skipped
        self.assertEqual([(f >> 3) & 31 for f in ktr1_flags], [19, 16, 16, 16, 19])

        ktr2_headers = self._unpack_ktr2_headers_list(encode_ktr2(records))
        self.assertEqual([k for _, k, _ in ktr2_headers], [31, 32, 33, 34, 35, 36, 37])
        self.assertEqual((ktr2_headers[6][2] >> 4) & 3, 1)

    def test_encode_ktr2_special_zones_and_road_lod_tier(self):
        pts = [(36.88, 30.70), (36.89, 30.71), (36.89, 30.70), (36.88, 30.70)]
        records = [
            {"id": "mil", "name": "Base", "ref": "", "is_marked": False, "difficulty": 0, "kind": 27, "points": pts},
            {"id": "cem", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 28, "points": pts},
            {"id": "qry", "name": "", "ref": "", "is_marked": False, "difficulty": 0, "kind": 29, "points": pts},
            {"id": "rd", "name": "D400", "ref": "D400", "is_marked": False, "difficulty": 0, "kind": 3, "lod_tier": 1, "is_bridge": True, "points": pts[:2]},
        ]
        blob = encode_ktr2(records)
        headers = self._unpack_ktr2_headers_list(blob)
        self.assertEqual([k for _, k, _ in headers], [27, 28, 29, 3])
        rd_flags2 = headers[3][2]
        self.assertEqual((rd_flags2 >> 4) & 3, 1)
        self.assertEqual(rd_flags2 & 1, 1)

    def test_classify_extended_urban_and_travel_pois(self):
        self.assertEqual(classify_osm_poi_type({"amenity": "pharmacy"})[0], "MEDICAL")
        self.assertEqual(classify_osm_poi_type({"amenity": "bank"})[0], "BANK")
        self.assertEqual(classify_osm_poi_type({"amenity": "place_of_worship"})[0], "WORSHIP")
        self.assertEqual(classify_osm_poi_type({"amenity": "fuel"})[0], "FUEL")
        self.assertEqual(classify_osm_poi_type({"leisure": "park"})[0], "PARK")
        self.assertEqual(classify_osm_poi_type({"tourism": "museum"})[0], "ATTRACTION")
        self.assertEqual(classify_osm_poi_type({"tourism": "hotel"})[0], "LODGING")
        self.assertEqual(classify_osm_poi_type({"public_transport": "station"})[0], "PARKING")
        self.assertEqual(classify_osm_poi_type({"leisure": "water_park"})[0], "ATTRACTION")
        self.assertEqual(classify_osm_poi_type({"emergency": "fire_lookout"})[0], "INFO")
        self.assertEqual(classify_osm_poi_type({"sport": "climbing"})[0], "SPORT")
        self.assertEqual(classify_osm_poi_type({"historic": "caravanserai"})[0], "RUINS")

    def test_download_file_clears_tmp_on_range_error_and_uses_backoff(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dst = os.path.join(tmpdir, "test.osm.pbf")
            tmp = dst + ".tmp"
            with open(tmp, "wb") as f:
                f.write(b"stale-partial")

            cmds = []
            sleeps = []

            def fake_run(cmd):
                cmds.append(list(cmd))
                if len(cmds) == 1:
                    return type("Res", (), {"returncode": 33})()
                with open(tmp, "wb") as f:
                    f.write(b"fresh-complete-data")
                return type("Res", (), {"returncode": 0})()

            with patch.dict(os.environ, {"GITHUB_ACTIONS": ""}), patch(
                "osm_pack_builder.subprocess.run", side_effect=fake_run
            ), patch("osm_pack_builder.time.sleep", side_effect=lambda s: sleeps.append(s)):
                download_file("https://example.com/test.osm.pbf", dst)

            self.assertEqual(len(cmds), 2)
            self.assertIn("-C", cmds[0])
            self.assertNotIn("-C", cmds[1])
            self.assertEqual(len(sleeps), 1)
            self.assertGreater(sleeps[0], 2.0)
            with open(dst, "rb") as f:
                self.assertEqual(f.read(), b"fresh-complete-data")


class TestDownloadFile(unittest.TestCase):
    def test_fails_fast_on_consecutive_curl_7(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dst = os.path.join(tmpdir, "blocked.osm.pbf")
            calls = []

            def fake_run(cmd):
                calls.append(list(cmd))
                return type("Res", (), {"returncode": 7})()

            with patch("osm_pack_builder.subprocess.run", side_effect=fake_run), patch(
                "osm_pack_builder.time.sleep"
            ):
                with self.assertRaises(RuntimeError) as ctx:
                    download_file("https://example.com/blocked.osm.pbf", dst)

            self.assertIn("connection refused", str(ctx.exception))
            self.assertEqual(len(calls), 6)

    def test_retries_transient_error_and_succeeds(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dst = os.path.join(tmpdir, "ok.osm.pbf")
            tmp = dst + ".tmp"
            calls = []

            def fake_run(cmd):
                calls.append(list(cmd))
                if len(calls) < 3:
                    return type("Res", (), {"returncode": 28})()
                with open(tmp, "wb") as f:
                    f.write(b"pbf-bytes")
                return type("Res", (), {"returncode": 0})()

            with patch("osm_pack_builder.subprocess.run", side_effect=fake_run), patch(
                "osm_pack_builder.time.sleep"
            ):
                download_file("https://example.com/ok.osm.pbf", dst)

            self.assertEqual(len(calls), 3)
            with open(dst, "rb") as f:
                self.assertEqual(f.read(), b"pbf-bytes")


if __name__ == "__main__":
    unittest.main()
