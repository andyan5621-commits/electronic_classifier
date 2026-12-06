#!/usr/bin/env python3
"""Plan or verify one unpowered transfer from a stationary mixed group."""

import argparse
import hashlib
import importlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

from tray_frames import PX_PER_MM, read_frame
from tray_fiducials import TOP_EDGES
from tray_silhouettes import inspect

screening = importlib.import_module("screen-tray")
infer_departure = importlib.import_module("tray-trial").infer_departure
compare = importlib.import_module("check-lift").compare
SURFACES = {"strip": (48, 52, 112, 145), "tray": (0, 0, 160, 200)}
STRIP_LANDING = (62, 54, 98, 86)
THRESHOLD = 32


def surface_screen(empty, loaded, width, surface, profile):
    scan = screening.screen(empty, loaded, THRESHOLD, width, profile)
    if scan["status"] != "observed":
        return scan
    left, top, right, bottom = (round(v * PX_PER_MM) for v in SURFACES[surface])
    xmin, ymin, xmax, ymax = (round(v * PX_PER_MM) for v in STRIP_LANDING)
    for region in scan["regions"]:
        x0, y0, x1, y1 = region["bounds_px"]
        edge = min(x0 - left, y0 - top, right - x1 - 1, bottom - y1 - 1) / PX_PER_MM
        if edge < 0:
            return dict(status="material_outside_work_area", regions=[])
        if surface == "strip" and not (xmin <= x0 <= x1 < xmax and ymin <= y0 <= y1 < ymax):
            return dict(status="charge_outside_landing_area", regions=[])
        if edge < width / 2 + 2:
            region["status"] = "review"
            if "insufficient_projected_clearance" not in region["reasons"]:
                region["reasons"].append("insufficient_projected_clearance")
        region["lower_bound_visible_gap_mm"] = min(
            region["lower_bound_visible_gap_mm"], round(edge, 2)
        )
    return scan


def frame_key(empty, loaded, width, surface, profile):
    key = hashlib.sha256(f"group-v1/{surface}/{profile}/{width.hex()}/{THRESHOLD}".encode("ascii"))
    for data in (empty, loaded):
        key.update(data)
    return key.hexdigest()


def plan(scan, key):
    step = screening.next_step(scan, 0)
    eligible = [r for r in scan["regions"] if r["status"] == "inspect_by_hand"]
    targets = sorted(eligible, key=lambda r: -r["lower_bound_visible_gap_mm"])
    return dict(
        next_step=step,
        frame_key=key,
        footprints=len(scan["regions"]) if scan["status"] == "observed" else None,
        options=[
            dict(
                target=f"{key}/{r['id']}",
                bounds_px=r["bounds_px"],
                projected_gap_mm=r["lower_bound_visible_gap_mm"],
                package_shape=r.get("package_profile", "axial"),
            )
            for r in targets
        ],
    )


def verify(before, after, key, target, raw, arrivals):
    if target not in {
        f"{key}/{r['id']}" for r in before["regions"] if r["status"] == "inspect_by_hand"
    }:
        return {"action": "hold_for_review", "reason": "stale_or_ineligible_target"}
    departure = infer_departure(before, after)
    if departure is None or f"{key}/{departure['region_id']}" != target:
        return {"action": "hold_for_review", "reason": "selected_departure_not_identified"}
    change = raw(departure["box_mm"])
    evidence = dict(departure=departure, raw_change=change)
    if change["initial_pixels"] < 36 or change["residual_pixels"] >= 9:
        return dict(action="hold_for_review", reason="target_clearance_unconfirmed", **evidence)
    if arrivals != 1:
        return dict(action="hold_for_review", reason="single_nest_arrival_unconfirmed", **evidence)
    if change["changed_pixels_elsewhere"] >= 9:
        return dict(action="hold_for_review", reason="inspect_outside_changes", **evidence)
    return dict(action="inspect_part_in_unpowered_nest", **evidence)


def close_batch(empty, loaded, cleared, counts, fixture_checked):
    charged, nest, review = counts
    initial = inspect(empty, loaded, THRESHOLD)
    observation = inspect(empty, cleared, THRESHOLD)
    evidence = dict(
        charged=charged,
        confirmed_nest_total=nest,
        retained_review_total=review,
        fixture_checked=fixture_checked,
        changed_pixels=observation["changed_pixels"],
    )
    reason = None
    if charged < 1 or min(nest, review) < 0 or nest + review != charged:
        reason = "batch_count_mismatch"
    elif not any(r["changed_pixels"] >= 36 for r in initial["regions"]):
        reason = "occupied_batch_frame_needed"
    elif cleared in (empty, loaded):
        reason = "fresh_clear_frame_needed"
    elif observation["changed_pixels"] >= 9:
        reason = "inspect_clear_frame_changes"
    elif not fixture_checked:
        reason = "check_fixture_and_reseat_empty_catch"
    if reason:
        return dict(action="keep_loading_dock_blocked", reason=reason, **evidence)
    return dict(action="ready_for_manual_reset", **evidence)


def register_photos(paths, edges, folder):
    rectify = importlib.import_module("rectify-tray").rectify
    frames = []
    for i, (path, edge) in enumerate(zip(paths, edges)):
        frame = folder / f"{i}.png"
        report = rectify(path, frame, None, top_edge=edge, check_marks=True)
        if any(t["status"] != "observed" or t["radial_mm"] > 1 for t in report["ticks"]):
            raise ValueError(
                f"{path.name}: check all eight printed ticks and the target alignment."
            )
        frames.append(frame)
    return frames


def run(args, paths):
    empty, loaded = map(read_frame, paths[:2])
    key = frame_key(empty, loaded, args.tool_width_mm, args.surface, args.profile)
    if args.close_batch:
        cleared = read_frame(paths[2])
        result = close_batch(empty, loaded, cleared, args.close_batch, args.fixture_checked)
        return dict(frame_key=key, next_step=result)
    before = surface_screen(empty, loaded, args.tool_width_mm, args.surface, args.profile)
    report = plan(before, key)
    if args.overlay:
        if args.overlay.exists():
            raise ValueError(f"{args.overlay}: choose a new overlay filename.")
        if before["status"] == "observed":
            screening.write_overlay(args.overlay, paths[1], before)
            report["overlay"] = str(args.overlay)
        else:
            report["overlay"] = None
    if args.after:
        after_pixels = read_frame(paths[2])
        after = surface_screen(empty, after_pixels, args.tool_width_mm, args.surface, args.profile)
        result = verify(
            before,
            after,
            key,
            args.target,
            lambda box: compare(empty, loaded, after_pixels, box, THRESHOLD),
            args.arrivals,
        )
        # Previous locations expire even when verification requires intervention.
        report = dict(
            frame_key=key, target=args.target, observed_arrivals=args.arrivals, next_step=result
        )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "empty", type=Path, help="registered empty surface, including stationary shelf"
    )
    parser.add_argument("loaded", type=Path, help="registered stopped group before this lift")
    parser.add_argument("--tool-width-mm", required=True, type=float)
    parser.add_argument(
        "--top-edges",
        nargs="+",
        choices=TOP_EDGES,
        help="heading direction in each raw photo; omit for registered frames",
    )
    parser.add_argument("--surface", choices=SURFACES, default="strip")
    parser.add_argument("--profile", choices=screening.PROFILES, default="axial")
    parser.add_argument("--overlay", type=Path, help="new SVG of before-frame regions")
    parser.add_argument("--target", help="exact target string from the before-frame plan")
    parser.add_argument("--after", type=Path, help="registered frame after withdrawing the tool")
    parser.add_argument(
        "--arrivals", type=int, help="independently observed count in the initially empty nest"
    )
    parser.add_argument(
        "--close-batch",
        nargs=3,
        type=int,
        metavar=("CHARGED", "NEST", "REVIEW"),
        help="counted charge, total witnessed nest transfers and retained review parts",
    )
    parser.add_argument(
        "--fixture-checked",
        action="store_true",
        help="operator checked lip, carrier, lane, edges and bench, and reseated empty catch",
    )
    args = parser.parse_args()
    if not math.isfinite(args.tool_width_mm) or args.tool_width_mm <= 0:
        parser.error("Provide a finite positive width.")
    if args.close_batch:
        if not args.after or args.target or args.arrivals is not None or args.overlay:
            parser.error("Use --close-batch with --after and no pickup options.")
    elif (
        args.fixture_checked
        or bool(args.target) != bool(args.after)
        or (args.overlay and args.after)
        or (args.arrivals is not None and (not args.target or args.arrivals < 0))
    ):
        parser.error(
            "Use --overlay only when planning. Verify a pickup with --after, --target and an optional nonnegative arrival count."
        )
    paths = [args.empty, args.loaded] + ([args.after] if args.after else [])
    if args.top_edges and len(paths) != len(args.top_edges):
        parser.error("Provide one heading direction per photo in empty, loaded, after order.")
    try:
        with tempfile.TemporaryDirectory() as temp:
            if args.top_edges:
                paths = register_photos(paths, args.top_edges, Path(temp))
            report = run(args, paths)
            report.update(
                surface=args.surface, profile=args.profile, tool_width_mm=args.tool_width_mm
            )
            print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Group inspection failed: {error}\n")


if __name__ == "__main__":
    main()
