import importlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
next_step = importlib.import_module("screen-tray").next_step


class TrayPriorityTest(unittest.TestCase):
    def test_isolation_first_excluding_unresolved_regions(self):
        rows = [dict(id=i, lower_bound_visible_gap_mm=gap, status=status, reasons=[])
                for i, gap, status in [(1, 4.1, "inspect_by_hand"), (2, 12, "review"),
                                       (3, 8.7, "inspect_by_hand")]]
        self.assertEqual(next_step(dict(status="observed", regions=rows), 0)["region_id"], 3)

    def test_crowded_regions_go_directly_to_review(self):
        row = dict(status="review", reasons=["insufficient_projected_clearance"])
        result = dict(status="observed", regions=[row])
        for attempts in (0, 1, 2, 5):
            self.assertEqual(next_step(result, attempts),
                             dict(action="review_remaining", reason="insufficient_projected_clearance"))
        row["reasons"] = ["outside_axial_trial_profile"]
        self.assertEqual(next_step(result, 0)["reason"], "unresolved_shapes")
        self.assertEqual(next_step(dict(status="observed", regions=[]), 0)["action"], "verify_empty_tray")
        self.assertEqual(next_step(dict(status="recapture_or_spread_batch"), 0)["action"], "inspect_scene")
