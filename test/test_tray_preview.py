import importlib.util
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    "tray_preview", Path(__file__).resolve().parents[1] / "tools" / "tray-preview.py"
)
tray_preview = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tray_preview)


def teal_rectangles(width, height, rectangles):
    pixels = bytearray(b"\xf0\xf0\xf0" * (width * height))
    for left, top, right, bottom in rectangles:
        row = b"\x2c\x84\x91" * (right - left)
        for y in range(top, bottom):
            start = (y * width + left) * 3
            pixels[start:start + len(row)] = row
    return pixels


class TrayPreviewTest(unittest.TestCase):
    def locate(self, rectangles, roi=(0, 0, 1, 1)):
        width, height = 140, 110
        pixels = teal_rectangles(width, height, rectangles)
        # Use the seed mask directly to isolate the component and shape rules.
        with patch.object(tray_preview, "convert", side_effect=lambda _args, data: data):
            return tray_preview.locate(pixels, width, height, 6, roi)

    def test_touching_at_an_angle_gets_review_and_isolated_body_stays_candidate(self):
        candidates, reviews = self.locate([
            (12, 14, 54, 26), (49, 23, 61, 64),
            (80, 14, 120, 26),
        ])
        self.assertEqual(candidates, [
            {"center_px": [100, 20], "bounds_px": [80, 14, 119, 25],
             "visible_color_mm": [6.7, 2.0]},
        ])
        self.assertEqual(reviews, [
            {"bounds_px": [12, 14, 60, 63], "reason": "exceeds_candidate_size"},
        ])

    def test_touching_shapes_can_fit_the_candidate_size_limits(self):
        candidates, reviews = self.locate([
            (12, 14, 47, 24), (42, 22, 52, 48),
            (77, 16, 115, 27), (77, 27, 115, 38),
            (78, 60, 102, 80),
        ])
        self.assertEqual([item["bounds_px"] for item in candidates], [[78, 60, 101, 79]])
        self.assertEqual(reviews, [
            {"bounds_px": [12, 14, 51, 47], "reason": "possible_touching_parts"},
            {"bounds_px": [77, 16, 114, 37], "reason": "possible_touching_parts"},
        ])

    def test_tiny_thin_and_roi_clipped_regions_are_ignored(self):
        self.assertEqual(self.locate([
            (25, 10, 28, 13), (25, 18, 110, 21), (11, 42, 70, 95),
        ], roi=(0.1, 0, 1, 1)), ([], []))

    def test_oversized_region_keeps_full_bounds_without_retaining_points(self):
        width, height = 500, 300
        mask = bytearray(width * height)
        for y in range(10, 270):
            mask[y * width + 10:y * width + 450] = b"\xff" * 440
        mask[280 * width + 470] = 255
        self.assertEqual(list(tray_preview.regions(mask, width, height)), [
            ([10, 10, 449, 269], None),
            ([470, 280, 470, 280], [(470, 280)]),
        ])
        self.assertEqual(self.locate([(10, 10, 120, 100)]), ([], [
            {"bounds_px": [10, 10, 119, 99], "reason": "exceeds_candidate_size"},
        ]))

    @unittest.skipUnless(shutil.which("convert"), "ImageMagick convert is unavailable")
    def test_morphological_close_keeps_a_banded_body_together(self):
        width, height = 90, 50
        pixels = teal_rectangles(width, height, [(20, 15, 38, 27), (42, 15, 60, 27)])
        candidates, reviews = tray_preview.locate(pixels, width, height, 6, (0, 0, 1, 1))
        self.assertEqual([item["bounds_px"] for item in candidates], [[20, 15, 59, 26]])
        self.assertEqual(reviews, [])


if __name__ == "__main__":
    unittest.main()
