import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
from lift_diagnostics import diagnose


SIZE = (96, 84)
TARGET = (5, 58, 25, 78)
BACKGROUND = (235, 235, 235)
SHAPE = [(x, y) for y in range(7) for x in range(9)] + [(x, 2) for x in range(9, 14)]


def frame(size=SIZE, background=BACKGROUND):
    return bytearray(bytes(background) * (size[0] * size[1]))


def paint(pixels, origin, shape=SHAPE, color=(45, 80, 110), size=SIZE):
    for x, y in shape:
        i = 3 * ((origin[1] + y) * size[0] + origin[0] + x)
        pixels[i:i + 3] = bytes(color)
    return pixels


def report(before, after, radius=18, registration=None, empty=None):
    return diagnose(frame() if empty is None else empty, before, after, SIZE, TARGET,
                    6, 32, 36, radius, 1.0, registration)


class LiftDisplacementTest(unittest.TestCase):
    def test_exact_stationary_and_translated_shapes_with_exposure_change(self):
        before = paint(frame(), (23, 22))
        for shift, expected in [((0, 0), "at_or_below_limit"), ((-2, 3), "at_or_below_limit"),
                                ((7, 0), "straddles_limit"), ((14, -8), "above_limit")]:
            with self.subTest(shift=shift):
                after = paint(frame(background=(241, 238, 232)), (23 + shift[0], 22 + shift[1]),
                              color=(51, 83, 107))
                result = report(before, after, registration=0.25)
                self.assertEqual(len(result["regions"]), 1)
                region = result["regions"][0]
                self.assertEqual(region["status"], "matched")
                displacement = region["displacement"]
                self.assertEqual(displacement["shift_px"], shift)
                self.assertEqual(displacement["image_plane"]["comparison"], expected)
                low, high = displacement["image_plane"]["interval_mm"]
                self.assertLessEqual(low, displacement["distance_mm"])
                self.assertGreaterEqual(high, displacement["distance_mm"])
                adjusted_low, adjusted_high = displacement["with_registration_allowance"]["interval_mm"]
                self.assertAlmostEqual(adjusted_low, max(0, low - 0.25))
                self.assertAlmostEqual(adjusted_high, high + 0.25)
                self.assertFalse(result["unmatched_after_regions"])
                self.assertEqual(result["raw"]["changed_pixels_elsewhere"] == 0, shift == (0, 0))

    def test_registration_allowance_can_make_large_shift_indeterminate(self):
        before, after = paint(frame(), (23, 22)), paint(frame(), (34, 22))
        displacement = report(before, after, registration=0.75)["regions"][0]["displacement"]
        self.assertEqual(displacement["image_plane"]["comparison"], "above_limit")
        self.assertEqual(displacement["with_registration_allowance"]["comparison"], "straddles_limit")
        self.assertIsNone(report(before, after)["regions"][0]["displacement"]["with_registration_allowance"])

    def test_duplicate_silhouettes_are_ambiguous_in_both_directions(self):
        two = paint(paint(frame(), (18, 20)), (48, 20))
        one = paint(frame(), (33, 20))
        for before, after in [(one, two), (two, one)]:
            with self.subTest(before_regions=1 if before is one else 2):
                result = report(before, after)
                self.assertTrue(result["regions"])
                for region in result["regions"]:
                    self.assertEqual(region["status"], "ambiguous_match")
                    self.assertIsNone(region["displacement"])
                self.assertEqual(len(result["unmatched_after_regions"]), 2 if after is two else 1)

    def test_search_boundary_and_no_match_beyond_search(self):
        before = paint(frame(), (23, 22))
        for dx, status in [(18, "search_boundary"), (30, "no_strong_match")]:
            with self.subTest(dx=dx):
                result = report(before, paint(frame(), (23 + dx, 22)))
                self.assertEqual(result["regions"][0]["status"], status)
                self.assertIsNone(result["regions"][0]["displacement"])
                self.assertEqual(len(result["unmatched_after_regions"]), 1)

    def test_target_removal_and_edge_exclusions(self):
        before = paint(paint(paint(frame(), (7, 65)), (0, 12)), (20, 72))
        after = paint(paint(frame(), (0, 12)), (20, 72))
        result = report(before, after)
        self.assertEqual(result["raw"]["initial_pixels"], len(SHAPE) + 30)
        self.assertEqual(len(result["target_regions"]["before"]), 1)
        self.assertFalse(result["target_regions"]["after"])
        self.assertEqual(result["raw"]["residual_pixels"], 30)
        self.assertEqual([r["status"] for r in result["regions"]], ["field_edge", "target_boundary"])
        self.assertTrue(all(r["displacement"] is None for r in result["regions"]))

    def test_threshold_dependent_merge_and_changed_appearance(self):
        original = paint(paint(frame(), (23, 22)), (46, 22))
        joined = paint(original.copy(), (36, 24), [(x, 0) for x in range(10)], (207, 207, 207))
        result = report(original, joined)
        self.assertEqual([r["status"] for r in result["regions"]],
                         ["threshold_sensitive", "threshold_sensitive"])
        self.assertTrue(all(r["unstable_threshold"] == 24 for r in result["regions"]))
        result = report(paint(frame(), (23, 22), color=(0, 0, 180)),
                        paint(frame(), (23, 22), color=(0, 180, 180)))
        self.assertEqual(result["regions"][0]["status"], "appearance_changed")
        self.assertIsNone(result["regions"][0]["displacement"])

    def test_raw_partition_and_proximity(self):
        before = paint(frame(), (23, 22))
        after = paint(frame(), (24, 22))
        for point in [(23, 21), (23, 20), (23, 19)]:
            paint(before, point, [(0, 0)], (205, 205, 205))
            paint(after, point, [(0, 0)], (250, 250, 250))
        raw = report(before, after)["raw"]
        self.assertEqual(raw["changed_by_foreground_membership"],
                         dict(both=0, before_only=7, after_only=7, neither=3))
        self.assertEqual(raw["changed_pixels_elsewhere"], 17)
        self.assertEqual(raw["changed_beyond_foreground_1px"], 2)
        self.assertEqual(raw["changed_beyond_foreground_2px"], 1)

    def test_common_shift_remains_a_diagnostic(self):
        before, after = frame(), frame()
        for origin in [(12, 12), (43, 19), (75, 43)]:
            paint(before, origin)
            paint(after, (origin[0] - 1, origin[1] + 1))
        result = report(before, after)
        self.assertEqual([r["displacement"]["shift_px"] for r in result["regions"]], [(-1, 1)] * 3)
        comparison = result["common_shift_check"]
        self.assertEqual(comparison["median_region_shift_px"], (-1, 1))
        self.assertEqual(comparison["trials"][0]["changed_pixels"], 0)
        self.assertEqual(comparison["trials"][1]["changed_pixels"], result["raw"]["changed_pixels_elsewhere"])

    def test_empty_and_broad_foreground(self):
        self.assertEqual(report(frame(), frame())["regions"], [])
        broad = report(frame(background=(195, 195, 195)), frame())
        self.assertEqual(broad["status"], "foreground_too_broad")
        self.assertEqual(broad["raw"]["changed_pixels_elsewhere"], SIZE[0] * SIZE[1] - 400)
        self.assertIsNone(broad["common_shift_check"])

    def test_long_uniform_shape_has_a_wide_near_best_interval(self):
        size = (440, 84)
        shape = [(x, y) for x in range(350) for y in range(9)]
        image = paint(frame(size), (30, 22), shape, size=size)
        result = diagnose(frame(size), image, image, size, TARGET, 6, 32, 36, 18, 1.0, None)
        displacement = result["regions"][0]["displacement"]
        self.assertEqual(displacement["shift_px"], (0, 0))
        self.assertIn((5, 0), displacement["plausible_grid_offsets_px"])
        self.assertEqual(displacement["image_plane"]["comparison"], "straddles_limit")

    def test_cli_matches_legacy_raw_counts_on_rectified_files(self):
        size = (960, 1200)
        with tempfile.TemporaryDirectory() as folder:
            frames = [
                frame(size),
                paint(paint(frame(size), (70, 70), size=size), (200, 150), size=size),
                paint(frame(size), (213, 143), size=size),
            ]
            paths = [Path(folder) / (name + ".ppm") for name in ("empty", "before", "after")]
            for path, pixels in zip(paths, frames):
                path.write_bytes(b"P6\n960 1200\n255\n" + pixels)
            args = [*paths, "--box-mm", "10", "10", "20", "20"]
            original = json.loads(subprocess.check_output([sys.executable, TOOLS / "check-lift.py", *args]))
            actual = json.loads(subprocess.check_output([sys.executable, TOOLS / "diagnose-lift.py", *args]))
            for key in ("initial_pixels", "residual_pixels", "changed_pixels_elsewhere"):
                self.assertEqual(actual["raw"][key], original[key])
            self.assertEqual(actual["regions"][0]["displacement"]["shift_px"], [13, -7])


if __name__ == "__main__":
    unittest.main()
