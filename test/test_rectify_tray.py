"""Exercise the same ImageMagick entry point used with bench photos."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "rectify-tray.py"


class RectificationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.photo = Path(temp.name) / "photo.png"
        self.output = Path(temp.name) / "flat.png"
        # Independent check at the intersection of the photographed diagonals.
        subprocess.run(["convert", "-size", "900x1100", "xc:white", "-fill", "black",
                        "-draw", "circle 450,600 462,600", str(self.photo)], check=True)
        self.corners = ["50,100", "850,100", "750,975", "150,975"]

    def run_tool(self, corners):
        return subprocess.run([sys.executable, str(TOOL), str(self.photo), str(self.output),
                               *corners], capture_output=True, text=True)

    def test_perspective_and_scale(self):
        result = self.run_tool(self.corners)
        self.assertEqual(result.returncode, 0, result.stderr)
        size = subprocess.check_output(["identify", "-format", "%wx%h", str(self.output)])
        self.assertEqual(size, b"960x1200")
        center = subprocess.check_output(["convert", str(self.output), "-format",
                                          "%[fx:p{480,600}.r]", "info:"])
        self.assertLess(float(center), 0.1)
        self.assertNotEqual(self.run_tool(self.corners).returncode, 0)

    def test_crossed_and_clipped_targets(self):
        for corners in ([*self.corners[:2], *self.corners[2:][::-1]],
                        ["-1,100", *self.corners[1:]]):
            self.assertNotEqual(self.run_tool(corners).returncode, 0)
            self.assertFalse(self.output.exists())


class AutomaticRegistrationTest(unittest.TestCase):
    MARKERS = ((70, 65), (950, 65), (950, 1145), (70, 1145))

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.photo = Path(temp.name) / "photo.png"
        self.output = Path(temp.name) / "flat.png"

    def draw_target(self, markers=MARKERS, extra=""):
        discs = " ".join(f"circle {x},{y} {x + 15},{y}" for x, y in markers)
        # A red spot at field (40,60) mm checks orientation and scale. The
        # dark objects in the field include a disc as well as an elongated part.
        subprocess.run(["convert", "-size", "1050x1200", "xc:#e5e5e5", "-draw",
                        f"fill '#222222' {discs} circle 525,640 540,640 "
                        "rectangle 350,750 395,782 fill red circle 310,405 315,405 " + extra,
                        str(self.photo)], check=True)

    def run_tool(self, *args, photo=None):
        return subprocess.run([sys.executable, str(TOOL), str(photo or self.photo), str(self.output),
                               *args], capture_output=True, text=True)

    def assert_rejected(self, result, message):
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        self.assertFalse(self.output.exists())

    def test_perspective_and_quarter_turns(self):
        self.draw_target()
        slanted = self.photo.with_name("slanted.png")
        subprocess.run(["convert", str(self.photo), "-virtual-pixel", "edge", "-distort", "Perspective",
                        "70,65 105,120 950,65 886,71 950,1145 955,1100 70,1145 55,1155",
                        str(slanted)], check=True)
        rotated = self.photo.with_name("rotated.png")
        for angle, edge in ((0, "top"), (90, "right"), (180, "bottom"), (270, "left")):
            with self.subTest(angle=angle):
                subprocess.run(["convert", str(slanted), "-rotate", str(angle), str(rotated)], check=True)
                result = self.run_tool("--auto", "--top-edge", edge, photo=rotated)
                self.assertEqual(result.returncode, 0, result.stderr)
                observed = subprocess.check_output(["convert", str(self.output), "-format",
                                                    "%wx%h %[fx:p{240,360}.r-p{240,360}.g]", "info:"],
                                                   text=True)
                size, red = observed.split()
                self.assertEqual(size, "960x1200")
                self.assertGreater(float(red), 0.8)
                self.output.unlink()

    def test_orientation_is_required_and_must_face_short_edge(self):
        self.draw_target()
        self.assert_rejected(self.run_tool("--auto"), "with --top-edge")
        corners = [f"{x},{y}" for x, y in self.MARKERS]
        self.assert_rejected(self.run_tool(*corners, "--auto", "--top-edge", "top"), "omit the manual")
        self.assert_rejected(self.run_tool("--auto", "--top-edge", "left"), "short side")
        rotated = self.photo.with_name("diagonal.png")
        subprocess.run(["convert", str(self.photo), "-background", "#e5e5e5", "-rotate", "45",
                        str(rotated)], check=True)
        self.assert_rejected(self.run_tool("--auto", "--top-edge", "top", photo=rotated), "edge is unclear")

    def test_missing_clipped_and_obscured_discs(self):
        for markers, extra in ((self.MARKERS[:3], ""),
                               (((6, 65), *self.MARKERS[1:]), ""),
                               (self.MARKERS, "fill '#e5e5e5' rectangle 63,46 80,84")):
            with self.subTest(markers=markers, extra=extra):
                self.draw_target(markers, extra)
                self.assert_rejected(self.run_tool("--auto", "--top-edge", "top"), "four complete")

    def test_competing_layouts_across_thresholds(self):
        self.draw_target(extra="fill '#666666' circle 116,65 131,65")
        self.assert_rejected(self.run_tool("--auto", "--top-edge", "top"), "Ambiguous fiducial layouts")
