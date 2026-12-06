import importlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
checker = importlib.import_module("check-index")


def frame(*parts):
    w, h = checker.SIZE
    data = bytearray(b"\xfa\xfa\xfa" * (w * h))
    for cx, cy in parts:
        x = (cx - checker.WINDOW[0]) * 6
        y = (cy - checker.WINDOW[1]) * 6
        for row in range(y - 4, y + 5):
            start = 3 * (row * w + x - 18)
            data[start : start + 3 * 37] = b"\x11\x66\x70" * 37
    return data


class IndexedStripTest(unittest.TestCase):
    def run_case(self, advanced, second, first=None, clearance=4):
        return checker.assess(
            frame(),
            [frame(*(first or [(80, 70)])), frame(*advanced), frame(*second)],
            32,
            clearance,
        )

    def test_spacing_and_incomplete_transfers(self):
        downstream = [(80, 110)]
        both = [(80, 70), *downstream]
        report = self.run_case(downstream, both)
        self.assertEqual(report["status"], "two_spaced_footprints_observed")
        self.assertEqual(report["apparent_travel_mm"], 40)
        self.assertAlmostEqual(report["projected_axial_gap_mm"], 38.5)
        for advanced, second, expected in [
            ([(80, 72)], both, "landing_not_cleared_downstream"),
            ([], both, "advanced_footprint_unresolved"),
            (downstream, downstream, "second_release_unresolved"),
            (downstream, [(80, 70), (80, 114)], "previous_footprint_changed_on_release"),
        ]:
            with self.subTest(expected=expected):
                self.assertEqual(self.run_case(advanced, second)["reason"], expected)
        self.assertEqual(
            self.run_case(downstream, both, first=[(72, 70), (89, 70)])["reason"],
            "multiple_landing_footprints",
        )
        self.assertEqual(
            self.run_case(downstream, both, clearance=40)["reason"], "insufficient_visible_gap"
        )

    def test_connected_pair_is_not_counted_as_one_blue_body(self):
        loaded = frame((74, 70), (86, 70))
        w, _ = checker.SIZE
        # Black connecting wire makes one silhouette around two teal bodies.
        y = (70 - checker.WINDOW[1]) * 6
        left = (74 - checker.WINDOW[0]) * 6 + 19
        right = (86 - checker.WINDOW[0]) * 6 - 18
        loaded[3 * (y * w + left) : 3 * (y * w + right)] = bytes(3 * (right - left))
        report = checker.assess(frame(), [loaded, loaded, loaded], 32, 4)
        self.assertEqual(report["phases"]["first_release"]["footprints"], 1)
        self.assertEqual(report["reason"], "multiple_body_cues_in_footprint")


    def test_isolated_speck_is_not_a_release(self):
        image = frame()
        width, _ = checker.SIZE
        for y in range(120, 123):
            start = 3 * (y * width + 140)
            image[start:start + 9] = bytes(9)
        report = checker.assess(frame(), [image, image, image], 32, 4)
        self.assertEqual(report["reason"], "small_foreground_unresolved")

    def test_long_runout_and_reserved_landing_area(self):
        stop = frame((80,92))
        index = frame((80,132))
        second = frame((80,92),(80,132))
        captures = [stop,index,second]
        initial = checker.assess(frame(),captures,32,4)
        self.assertEqual(initial["reason"],"first_release_unresolved")
        self.assertAlmostEqual(initial["first_centroid_from_lip_mm"],40,delta=0.1)
        result = checker.assess(frame(),captures,32,4,landing_end=105)
        self.assertEqual(result["status"],"two_spaced_footprints_observed")
        self.assertEqual(checker.assess(frame(),[stop,frame((80,102)),second],32,4,105)["reason"],
                         "landing_not_cleared_downstream")

    def test_group_releases_remain_in_review(self):
        for count in (3, 4, 5):
            group = [(66 + i*7, 70) for i in range(count)]
            with self.subTest(count=count):
                for report, phase in [
                    (self.run_case([(80,110)], [], first=group), "first_release"),
                    (self.run_case([(80,110)], [(80,110),*group]), "second_release")
                ]:
                    self.assertEqual(report["status"], "review")
                    self.assertEqual(report["phase"], phase)
                    self.assertEqual(report["reason"], "multiple_landing_footprints")
                    self.assertEqual(report["phases"][phase]["landing_footprints"], count)
