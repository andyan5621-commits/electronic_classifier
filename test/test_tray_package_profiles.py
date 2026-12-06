"""Exercise the opt-in profile on synthetic scenes and the private camera archive."""

import hashlib
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
screener = importlib.import_module("screen-tray")
rectify = importlib.import_module("rectify-tray").rectify
read_frame = importlib.import_module("tray_frames").read_frame


def at(report, x, y):
    region, = [r for r in report["regions"]
               if r["bounds_px"][0] <= x <= r["bounds_px"][2]
               and r["bounds_px"][1] <= y <= r["bounds_px"][3]]
    return region


def bead(x, y, *leads, color="rgb(25,92,168)"):
    return " ".join([
        "stroke black stroke-width 3 fill none",
        *["polyline " + " ".join(f"{x + dx},{y + dy}" for dx, dy in lead) for lead in leads],
        f"stroke none fill {color} circle {x},{y} {x + 12},{y}",
    ])


LEFT = ((-7, 6), (-7, 18), (-10, 23), (-10, 38))
RIGHT = ((7, 6), (7, 18), (10, 23), (10, 38))


class TrayPackageProfilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        cls.empty = folder / "empty.png"
        cls.loaded = folder / "loaded.png"
        cls.overlay = folder / "mixed.svg"
        subprocess.run(["convert", "-size", "960x1200", "xc:white", str(cls.empty)], check=True)
        shapes = [
            bead(120, 120, LEFT, RIGHT),
            bead(330, 120, ((-7, -7), (-30, -30)), ((7, 7), (30, 30))),
            "stroke black stroke-width 3 fill none polyline 521,145 521,120 538,120 "
            "polyline 567,120 583,120 583,145 "
            "stroke none fill rgb(44,132,145) rectangle 535,114 570,126",
            bead(120, 320, LEFT),
            bead(330, 320, LEFT, ((7, 6), (7, 18))),  # No substantial second extension.
            bead(540, 320, LEFT, RIGHT, ((0, -6), (0, -35))),
            bead(750, 320, ((-7, 6), (13, 35)), ((7, 6), (-13, 35))),  # Crossing.
            bead(120, 550, ((0, 7), (0, 16), (-15, 35)), ((0, 16), (15, 35))),  # Shared stem.
            bead(330, 550, LEFT, RIGHT) + " fill rgb(44,132,145) rectangle 322,586 359,597",
            bead(540, 550, LEFT, RIGHT, color="rgb(184,143,20)"),
            "stroke black stroke-width 3 line 743,555 743,588 line 757,555 757,588 "
            "stroke none fill rgb(25,92,168) rectangle 738,538 762,562",
            bead(120, 770, LEFT, RIGHT) + " fill black rectangle 151,791 160,800",
            bead(330, 770, LEFT) + " stroke black stroke-width 3 line 337,790 337,808",
            bead(540, 770, LEFT, RIGHT) + " stroke none fill black rectangle 542,796 564,821",
            bead(25, 960, LEFT, RIGHT),
            bead(15, 1080, LEFT, RIGHT),
        ]
        subprocess.run(["convert", str(cls.empty), "-draw", " ".join(shapes), str(cls.loaded)],
                       check=True)
        cls.frames = (read_frame(cls.empty), read_frame(cls.loaded))
        cls.axial = screener.screen(*cls.frames, 32, 4)
        cls.mixed = screener.screen(*cls.frames, 32, 4, profile="mixed")

    def test_default_and_axial_shape(self):
        self.assertEqual(self.axial, screener.screen(*self.frames, 32, 4, profile="axial"))
        self.assertNotIn("profile", self.axial)
        self.assertEqual(at(self.axial, 120, 120)["reasons"], ["outside_axial_trial_profile"])
        axial = at(self.axial, 550, 120)
        self.assertEqual(axial["status"], "inspect_by_hand")
        self.assertEqual(at(self.mixed, 550, 120), dict(axial, package_profile="axial"))
        with self.assertRaisesRegex(ValueError, "Unknown package profile"):
            screener.screen(*self.frames, 32, 4, profile="bead")

    def test_two_independent_extensions(self):
        self.assertEqual(self.mixed["profile"], "mixed")
        for x, y in ((120, 120), (330, 120)):
            with self.subTest(center=(x, y)):
                region = at(self.mixed, x, y)
                self.assertEqual(region["package_profile"], "bead")
                self.assertEqual(region["status"], "inspect_by_hand")
                self.assertEqual(len(region["projected_extents_px"]), 2)

    def test_unresolved_extensions_and_unsupported_shapes(self):
        for x, y, reason in [
            (120, 320, "lead_extents_unresolved"),  # One lead.
            (330, 320, "lead_extents_unresolved"),  # Stub.
            (540, 320, "lead_extents_unresolved"),  # Three leads.
            (750, 320, "lead_extents_unresolved"),  # Crossing.
            (120, 550, "lead_extents_unresolved"),  # Shared stem.
            (330, 550, "unresolved_body_count"),  # Touching blue bead and axial body.
            (540, 550, "unresolved_body_count"),  # Yellow compact body.
            (750, 550, "outside_mixed_trial_profiles"),  # Blue square.
            (330, 770, "lead_extents_unresolved"),  # Detached lead.
            (540, 770, "lead_extents_unresolved"),  # Broad extra material in a trace.
        ]:
            with self.subTest(center=(x, y)):
                region = at(self.mixed, x, y)
                self.assertEqual(region["status"], "review")
                self.assertIn(reason, region["reasons"])

    def test_bead_still_requires_tool_clearance(self):
        for x, y in ((120, 770), (25, 960)):
            with self.subTest(center=(x, y)):
                region = at(self.mixed, x, y)
                self.assertEqual(region["package_profile"], "bead")
                self.assertEqual(len(region["projected_extents_px"]), 2)
                self.assertEqual(region["status"], "review")
                self.assertEqual(region["reasons"], ["insufficient_projected_clearance"])

        edge = at(self.mixed, 15, 1080)
        self.assertEqual(edge["status"], "review")
        self.assertNotIn("package_profile", edge)
        self.assertEqual(edge["reasons"],
                         ["outside_mixed_trial_profiles", "insufficient_projected_clearance"])

    def test_cli_mixed_overlay_and_axial_default(self):
        command = [sys.executable, str(TOOLS / "screen-tray.py"), str(self.empty), str(self.loaded),
                   "--tool-width-mm", "4"]
        default = json.loads(subprocess.check_output(command))
        mixed = json.loads(subprocess.check_output(
            [*command, "--profile", "mixed", "--overlay", str(self.overlay)]))
        self.assertEqual(default, dict(self.axial, next_step=screener.next_step(self.axial, 0)))
        self.assertEqual(mixed, dict(self.mixed, next_step=screener.next_step(self.mixed, 0)))
        self.assertTrue(self.overlay.exists())
        invalid = subprocess.run([*command, "--profile", "bead"], capture_output=True, text=True)
        self.assertEqual(invalid.returncode, 2)


CAMERA_FRAMES = (
    ("IMG_1112.jpg", "right", "4890d249fb17776b2e75a6f10188fdf4fb089483d120603af1397bd59d9bd9e4"),
    ("IMG_1109.jpg", "top", "efe686fbfc613db33da8e90ac4a51896a89feb8004ae4f72f7899c2b70965056"),
    ("IMG_1110.jpg", "top", "fd9bca42552ff368e144008e0a511881dae5364bfce04eed8ee6ec0e709e7469"),
)


class TrayPackageArchiveTest(unittest.TestCase):
    def test_original_captures_distinguish_isolated_and_touching_beads(self):
        with tempfile.TemporaryDirectory() as folder:
            verified = []
            for name, top_edge, expected in CAMERA_FRAMES:
                try:
                    capture = (ROOT / "inbox" / name).read_bytes()
                except FileNotFoundError:
                    self.skipTest(f"Private December 6 capture {name} is unavailable")
                if hashlib.sha256(capture).hexdigest() != expected:
                    self.skipTest(f"{name} does not match the December 6 capture SHA-256")
                photo = Path(folder) / name
                photo.write_bytes(capture)
                verified.append((photo, top_edge))
            frames = []
            for photo, top_edge in verified:
                path = photo.with_suffix(".png")
                rectify(photo, path, None, top_edge=top_edge)
                frames.append(read_frame(path))
        for loaded, axial_ids in zip(frames[1:], ([5, 6, 15, 19], [5, 6, 19, 20])):
            with self.subTest(axial_ids=axial_ids):
                axial = screener.screen(frames[0], loaded, 32, 4)
                mixed = screener.screen(frames[0], loaded, 32, 4, profile="mixed")
                self.assertEqual([r["id"] for r in axial["regions"]
                                  if r["status"] == "inspect_by_hand"], axial_ids)
                self.assertEqual([r["id"] for r in mixed["regions"]
                                  if r["status"] == "inspect_by_hand"], sorted(axial_ids + [17]))
                self.assertEqual(at(axial, 337, 719)["reasons"], ["outside_axial_trial_profile"])
                isolated = at(mixed, 337, 719)
                self.assertEqual(isolated["id"], 17)
                self.assertEqual(isolated["package_profile"], "bead")
                self.assertEqual(len(isolated["projected_extents_px"]), 2)
                touching = at(mixed, 553, 793)
                self.assertEqual(touching["id"], 18)
                self.assertEqual(touching["status"], "review")
                self.assertEqual(touching["reasons"], ["unresolved_body_count"])
