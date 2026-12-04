import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "inspect-tray.py"


class SilhouetteTest(unittest.TestCase):
    def test_dark_package_yellow_package_edge_and_scene_shift(self):
        with tempfile.TemporaryDirectory() as folder:
            empty, loaded = [Path(folder) / (s + ".png") for s in ("empty", "loaded")]
            subprocess.run(["convert", "-size", "960x1200", "xc:white", str(empty)], check=True)
            subprocess.run(["convert", str(empty), "-fill", "black", "-draw", "rectangle 0,40 25,65",
                            "-fill", "yellow", "-draw", "rectangle 200,50 215,68", str(loaded)], check=True)
            def run():
                return json.loads(subprocess.check_output([sys.executable, str(TOOL), str(empty),
                                                           str(loaded)]))
            regions = run()["regions"]
            self.assertEqual([r["bounds_px"] for r in regions], [[0,40,25,65], [200,50,215,68]])
            self.assertEqual([r["touches_field_edge"] for r in regions], [True, False])
            subprocess.run(["convert", "-size", "960x1200", "xc:gray", str(loaded)], check=True)
            self.assertEqual(run()["status"], "recapture_or_spread_batch")
