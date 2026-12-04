#!/usr/bin/env python3
"""Unit tests for kairn-regions-data/scripts/osm_pack_builder.py water geometry & classification."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osm_pack_builder import (  # noqa: E402
    extract_polygon_rings_with_holes,
    process_water_feature,
    signed_polygon_area_m2,
)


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


if __name__ == "__main__":
    unittest.main()
