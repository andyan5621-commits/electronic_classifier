import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "rectify-tray.py"


class CheckmarkTest(unittest.TestCase):
    def test_reserved_strokes_check_warp_independently(self):
        # Four input discs define a perfectly rectangular warp at 4 px/mm.
        # Check it with six nominal ticks, one displaced tick and one missing tick.
        with tempfile.TemporaryDirectory() as folder:
            photo = Path(folder) / "sheet.png"
            output = Path(folder) / "field.png"
            strokes = []
            for x, y, sx, sy in [
                (82, 82, -1, -1),
                (722, 82, 1, -1),
                (722, 882, 1, 1),
                (82, 882, -1, 1),
            ]:
                strokes.append(f"line {x+8*sx},{y} {x+24*sx},{y}")
                if x == 82 and y == 882:
                    continue
                x += 2 if (x, y) == (722, 882) else 0
                strokes.append(f"line {x},{y+8*sy} {x},{y+24*sy}")
            subprocess.run(
                [
                    "convert",
                    "-size",
                    "820x970",
                    "xc:white",
                    "-stroke",
                    "black",
                    "-strokewidth",
                    "1",
                    "-draw",
                    " ".join(strokes),
                    str(photo),
                ],
                check=True,
            )
            data = subprocess.check_output(
                [
                    sys.executable,
                    str(TOOL),
                    str(photo),
                    str(output),
                    "50,50",
                    "754,50",
                    "754,914",
                    "50,914",
                    "--check-marks",
                ]
            )
            ticks = json.loads(data)["ticks"]
            self.assertEqual(len(ticks), 8)
            self.assertEqual(ticks[-1]["status"], "unresolved")
            self.assertAlmostEqual(ticks[5]["offset_mm"][0], 0.5, delta=0.16)
            for i in [0, 1, 2, 3, 4, 6]:
                self.assertLess(ticks[i]["radial_mm"], 0.2)
