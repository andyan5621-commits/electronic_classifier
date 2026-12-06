import importlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
trial = importlib.import_module("tray-trial")


def scan(*boxes):
    return dict(
        status="observed",
        regions=[dict(id=i + 1, bounds_px=list(box)) for i, box in enumerate(boxes)],
    )


class TrialAssociationTest(unittest.TestCase):
    def test_isolated_disappearance(self):
        old = scan((100, 100, 150, 155), (20, 20, 50, 45))
        result = trial.infer_departure(old, scan((101, 99, 151, 154)))
        self.assertEqual(result["region_id"], 2)
        self.assertEqual(result["box_mm"], [17 / 6, 17 / 6, 54 / 6, 49 / 6])

    def test_contained_fragment_does_not_count_as_an_extra_body(self):
        old = scan((100, 100, 150, 155), (20, 20, 50, 45))
        new = scan((100, 100, 150, 155), (120, 125, 124, 130))
        new["regions"][1]["changed_pixels"] = 12
        self.assertEqual(trial.infer_departure(old, new)["region_id"], 2)
        new["regions"][1]["bounds_px"] = (300, 300, 304, 305)
        self.assertIsNone(trial.infer_departure(old, new))

    def test_partial_or_ambiguous_evidence(self):
        b = (100, 100, 150, 155)
        for before, after in [
            (scan(b), scan(b)),
            (scan(b, b), scan(b)),
            (scan(b, (151, 152, 165, 161)), scan(b)),
            (scan(b, (200, 220, 225, 230)), scan((110, 110, 170, 170))),
            (scan((0, 100, 10, 110)), scan()),
            (scan(b), dict(status="recapture")),
        ]:
            self.assertIsNone(trial.infer_departure(before, after))
