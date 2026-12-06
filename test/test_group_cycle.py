"""Stationary group decisions, including the public replay command."""

import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
cycle = importlib.import_module("group-cycle")


def region(i, bounds, eligible):
    return dict(
        id=i,
        bounds_px=bounds,
        reasons=[],
        changed_pixels=100,
        lower_bound_visible_gap_mm=8,
        status="inspect_by_hand" if eligible else "review",
    )


class VerificationTests(unittest.TestCase):
    def setUp(self):
        target = region(1, [400, 390, 450, 410], True)
        crowd = region(2, [405, 460, 458, 490], False)
        self.before = dict(status="observed", regions=[target, crowd])
        self.after = dict(status="observed", regions=[crowd])
        self.raw = dict(initial_pixels=50, residual_pixels=0, changed_pixels_elsewhere=0)

    def verify(self, target="capture/1", arrivals=1):
        return cycle.verify(
            self.before, self.after, "capture", target, lambda box: self.raw, arrivals
        )

    def test_witness_and_image_gates(self):
        self.assertEqual(self.verify()["action"], "inspect_part_in_unpowered_nest")
        for count in (None, 0, 2):
            self.assertEqual(
                self.verify(arrivals=count)["reason"], "single_nest_arrival_unconfirmed"
            )
        self.raw["changed_pixels_elsewhere"] = 9
        self.assertEqual(self.verify()["reason"], "inspect_outside_changes")
        self.raw["residual_pixels"] = 9
        self.assertEqual(self.verify()["reason"], "target_clearance_unconfirmed")

    def test_extra_departure_and_stale_or_ambiguous_choice(self):
        for target in ("older/1", "capture/2"):
            self.assertEqual(self.verify(target)["reason"], "stale_or_ineligible_target")
        self.after["regions"] = []
        self.assertEqual(self.verify()["reason"], "selected_departure_not_identified")

    def test_target_key_binds_settings_and_both_frames(self):
        args = (b"empty", b"A", 4.0, "strip", "axial")
        key = cycle.frame_key(*args)
        for i, other in enumerate([b"E", b"B", 3.5, "tray", "mixed"]):
            variant = list(args)
            variant[i] = other
            self.assertNotEqual(cycle.frame_key(*variant), key)

    def test_outside_landing_and_small_tool_clearance(self):
        for box, expected in (
            ([371, 350, 412, 380], "charge_outside_landing_area"),
            ([250, 350, 320, 380], "material_outside_work_area"),
            ([390, 325, 435, 335], "observed"),
        ):
            scan = dict(status="observed", regions=[region(1, box, True)])
            with patch.object(cycle.screening, "screen", return_value=scan):
                result = cycle.surface_screen(b"", b"", 4, "strip", "axial")
            self.assertEqual(result["status"], expected)
            self.assertEqual(cycle.plan(result, "key")["options"], [])


class GroupReplayTests(unittest.TestCase):
    def test_three_bodies_one_pick_and_retained_touching_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            empty, group, remainder, clear = [
                Path(folder) / (s + ".png") for s in ("empty", "loaded", "after", "clear")
            ]
            subprocess.run(["convert", "-size", "960x1200", "xc:white", str(empty)], check=True)
            pair = (
                "stroke black stroke-width 2 line 410,462 500,462 "
                "stroke none fill rgb(44,132,145) rectangle 414,456 449,468 rectangle 461,456 496,468"
            )
            single = (
                "stroke black stroke-width 3 fill none polyline 402,409 402,384 419,384 "
                "polyline 448,384 464,384 464,409 "
                "stroke none fill rgb(44,132,145) rectangle 416,378 451,390"
            )

            def draw(dest, shapes):
                subprocess.run(["convert", str(empty), "-draw", shapes, str(dest)], check=True)

            draw(group, pair + " " + single)
            draw(remainder, pair)
            draw(clear, "fill gray point 550,610")

            def command(loaded, *args):
                return json.loads(
                    subprocess.check_output(
                        [
                            sys.executable,
                            TOOLS / "group-cycle.py",
                            empty,
                            loaded,
                            "--tool-width-mm",
                            "4",
                            *args,
                        ]
                    )
                )

            first = command(group)
            self.assertEqual(first["footprints"], 2)
            self.assertEqual(first["next_step"]["action"], "inspect_one_by_hand")
            self.assertEqual(len(first["options"]), 1)
            picked = command(
                group,
                "--target",
                first["options"][0]["target"],
                "--after",
                remainder,
                "--arrivals",
                "1",
            )
            self.assertEqual(picked["next_step"]["action"], "inspect_part_in_unpowered_nest")
            self.assertNotIn("options", picked)
            self.assertEqual(command(remainder)["next_step"]["action"], "review_remaining")
            closed = command(
                group, "--close-batch", "3", "1", "2", "--after", clear, "--fixture-checked"
            )
            self.assertEqual(closed["next_step"]["action"], "ready_for_manual_reset")

    def test_closeout_requires_fresh_clear_frame_and_accounted_catch(self):
        initial = dict(changed_pixels=100, regions=[dict(changed_pixels=100)])
        for end, counts, checked, changed, reason in (
            (b"C", (3, 1, 1), True, 0, "batch_count_mismatch"),
            (b"E", (3, 1, 2), True, 0, "fresh_clear_frame_needed"),
            (b"C", (3, 1, 2), True, 9, "inspect_clear_frame_changes"),
            (b"C", (3, 1, 2), False, 8, "check_fixture_and_reseat_empty_catch"),
        ):
            with patch.object(
                cycle, "inspect", side_effect=[initial, dict(changed_pixels=changed)]
            ):
                result = cycle.close_batch(b"E", b"L", end, counts, checked)
            self.assertEqual(result["action"], "keep_loading_dock_blocked")
            self.assertEqual(result["reason"], reason)
