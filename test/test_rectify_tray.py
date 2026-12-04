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
