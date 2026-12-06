"""Registered sparse scenes exercise the full offline screening entry point."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

TOOL = Path(__file__).resolve().parents[1] / "tools" / "screen-tray.py"


class ScreenTrayTest(unittest.TestCase):
    def test_isolated_axial_nearby_and_mixed_shapes(self):
        with tempfile.TemporaryDirectory() as folder:
            empty, loaded, overlay = [
                Path(folder) / f for f in ("empty.png", "loaded.png", "screen.svg")
            ]
            subprocess.run(["convert", "-size", "960x1200", "xc:white", str(empty)], check=True)
            shapes = [
                # Separate bent leads extend beyond both body ends.
                "stroke black stroke-width 3 fill none polyline 101,145 101,120 118,120",
                "polyline 147,120 163,120 163,145",
                "stroke none fill rgb(44,132,145) rectangle 115,114 150,126",
                # Two teal bodies attached to one dark outline.
                "stroke black stroke-width 2 line 310,120 395,120",
                "stroke none fill rgb(44,132,145) rectangle 315,114 350,126",
                "rectangle 365,114 400,126",
                # An unknown shape near the field edge.
                "fill black rectangle 1,550 23,570",
            ]
            subprocess.run(
                ["convert", str(empty), "-draw", " ".join(shapes), str(loaded)], check=True
            )
            cmd = [sys.executable, str(TOOL), str(empty), str(loaded), "--tool-width-mm", "4"]
            report = json.loads(subprocess.check_output([*cmd, "--overlay", str(overlay)]))
            regions = report["regions"]
            self.assertEqual(len(regions), 3)
            self.assertEqual(regions[0]["status"], "inspect_by_hand")
            self.assertEqual(len(regions[0]["projected_extents_px"]), 2)
            self.assertIn("unresolved_body_count", regions[1]["reasons"])
            self.assertIn("insufficient_projected_clearance", regions[2]["reasons"])
            self.assertEqual(ElementTree.parse(overlay).getroot().get("viewBox"), "0 0 960 1200")
            self.assertNotEqual(
                subprocess.run([*cmd, "--overlay", str(overlay)], capture_output=True).returncode, 0
            )
