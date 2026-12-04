from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "check-lift.py"


class LiftObservationTest(unittest.TestCase):
    def test_registered_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            empty, before, extra = [Path(folder) / (s + ".png") for s in ("empty", "before", "extra")]
            subprocess.run(["convert", "-size", "960x1200", "xc:white", str(empty)], check=True)
            for path, rectangle in [(before, "rectangle 70,70 90,100"),
                                    (extra, "rectangle 300,70 330,100")]:
                subprocess.run(["convert", str(empty), "-fill", "black", "-draw", rectangle,
                                str(path)], check=True)
            for first, last, expected in [
                (before, empty, "target_area_resembles_empty_reference"),
                (before, before, "target_area_still_occupied"),
                (before, extra, "change_outside_target"),
                (empty, empty, "insufficient_initial_contrast")]:
                with self.subTest(expected=expected):
                    data = subprocess.check_output([sys.executable, str(TOOL), str(empty),
                                                    str(first), str(last), "--box-mm",
                                                    "10", "10", "20", "20"])
                    self.assertEqual(json.loads(data)["observation"], expected)
