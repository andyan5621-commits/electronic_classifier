#!/usr/bin/env python3
"""Compare four stationary views of a hand-indexed strip on the printed field."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from lift_diagnostics import components, delta, intersects
from tray_colour import locate
from tray_frames import FIELD_PX, PX_PER_MM, read_frame

# Observation window in sheet coordinates. The outer strip edges and the
# upstream stock stay outside this crop; touching a crop edge withholds the fit.
WINDOW = (48, 50, 112, 145)
LANDING = (60, 52, 100, 88)
SIZE = ((WINDOW[2] - WINDOW[0]) * PX_PER_MM, (WINDOW[3] - WINDOW[1]) * PX_PER_MM)
PHASES = ("first_release", "advanced", "second_release")


def window_rgb(frame):
    left, top, right, bottom = (v * PX_PER_MM for v in WINDOW)
    return b"".join(
        frame[3 * (y * FIELD_PX[0] + left) : 3 * (y * FIELD_PX[0] + right)]
        for y in range(top, bottom)
    )


def stationary_regions(empty, loaded, threshold, local_landing):
    contrast = delta(empty, loaded)
    if sum(v >= threshold for v in contrast) > len(contrast) / 3:
        raise ValueError("background_changed")
    return components(contrast, SIZE, local_landing, threshold, 9)


def translated_overlap(a, b):
    # Centre-based translation estimate only. A changed outline, rotation or
    # failed transfer is withheld when the shifted silhouettes disagree.
    dx, dy = (round(v - u) for u, v in zip(a.center, b.center))
    w, h = SIZE
    shifted = set()
    for i in a.points:
        y, x = divmod(i, w)
        if 0 <= x + dx < w and 0 <= y + dy < h:
            shifted.add((y + dy) * w + x + dx)
    shared = len(shifted & b.points)
    return shared / (len(a.points) + len(b.points) - shared)


def grouped_colour_cue(pixels, regions):
    bodies, ambiguous = locate(pixels, *SIZE, PX_PER_MM, (0, 0, 1, 1))
    for region in regions:
        # Only count cues on a changed footprint; marks on the fixed shelf
        # can otherwise be mistaken for part bodies.
        count = sum(
            y * SIZE[0] + x in region.points for x, y in (body["center_px"] for body in bodies)
        )
        if count > 1:
            return "multiple_body_cues_in_footprint"
        for cue in ambiguous:
            l, t, r, b = cue["bounds_px"]
            if intersects(region.bounds, (l, t, r + 1, b + 1)):
                return "ambiguous_coloured_footprint"
    return None


def assess(empty, captures, threshold, clearance, landing_end=LANDING[3]):
    if not LANDING[1] < landing_end < WINDOW[3]:
        raise ValueError("Landing end must lie downstream of the lip and inside the observation window.")
    landing = (*LANDING[:3], landing_end)
    local_landing = tuple(round((v - WINDOW[i % 2]) * PX_PER_MM) for i, v in enumerate(landing))
    report = dict(
        status="review",
        threshold=threshold,
        required_gap_mm=clearance,
        window_mm=WINDOW,
        landing_mm=landing,
        phases={},
    )
    initial = indexed = None
    for name, pixels in zip(PHASES, captures, strict=True):
        report["phase"] = name
        try:
            regions = stationary_regions(empty, pixels, threshold, local_landing)
        except ValueError as error:
            report["reason"] = str(error)
            return report
        report["phases"][name] = {"footprints": len(regions)}
        if any(len(r.points) < PX_PER_MM**2 for r in regions):
            report["reason"] = "small_foreground_unresolved"
            return report
        if any(r.role == "field_edge" for r in regions):
            report["reason"] = "partial_footprint"
            return report
        cue = grouped_colour_cue(pixels, regions)
        if cue:
            report["reason"] = cue
            return report
        if name in ("first_release", "second_release"):
            arrivals = sum(r.role == "target" for r in regions)
            report["phases"][name]["landing_footprints"] = arrivals
            if arrivals > 1:
                report["reason"] = "multiple_landing_footprints"
                return report
        if name == "first_release":
            if len(regions) == 1:
                region = regions[0]
                # Centroid and footprint end in the stopped frame, relative to the lip.
                report["first_centroid_from_lip_mm"] = round(
                    WINDOW[1] + (region.center[1] + 0.5) / PX_PER_MM - LANDING[1], 2)
                report["first_downstream_extent_from_lip_mm"] = round(
                    WINDOW[1] + region.bounds[3] / PX_PER_MM - LANDING[1], 2)
            if len(regions) != 1 or regions[0].role != "target":
                report["reason"] = "first_release_unresolved"
                return report
            initial = regions[0]
        elif name == "advanced":
            if len(regions) != 1:
                report["reason"] = "advanced_footprint_unresolved"
                return report
            indexed = regions[0]
            travel = (indexed.center[1] - initial.center[1]) / PX_PER_MM
            report["apparent_travel_mm"] = round(travel, 2)
            if intersects(indexed.bounds, local_landing) or indexed.bounds[1] < local_landing[3]:
                report["reason"] = "landing_not_cleared_downstream"
                return report
            if translated_overlap(initial, indexed) < 0.75:
                report["reason"] = "indexed_outline_changed"
                return report
        else:
            at_lip = [r for r in regions if r.role == "target"]
            downstream = [r for r in regions if r.bounds[1] >= local_landing[3]]
            if len(regions) != 2 or len(at_lip) != 1 or len(downstream) != 1:
                report["reason"] = "second_release_unresolved"
                return report
            old = downstream[0]
            shift = math.dist(indexed.center, old.center) / PX_PER_MM
            axial_gap = (old.bounds[1] - at_lip[0].bounds[3]) / PX_PER_MM
            report.update(
                previous_footprint_shift_mm=round(shift, 2),
                projected_axial_gap_mm=round(axial_gap, 2),
            )
            if shift > 1 or translated_overlap(indexed, old) < 0.75:
                report["reason"] = "previous_footprint_changed_on_release"
                return report
            if axial_gap < clearance:
                report["reason"] = "insufficient_visible_gap"
                return report
    report["status"] = "two_spaced_footprints_observed"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("empty", "first", "advanced", "second"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--top-edges",
        nargs=4,
        choices=("top", "bottom", "left", "right"),
        help="heading in each raw photo; omit for already rectified 960 x 1200 frames",
    )
    parser.add_argument(
        "--gap-mm", type=float, default=4, help="experimental minimum visible axial gap"
    )
    parser.add_argument(
        "--threshold", type=int, choices=range(1, 256), default=32, metavar="1..255"
    )
    parser.add_argument("--landing-end-y-mm", type=int, default=LANDING[3],
                        help="downstream edge of the reserved landing area in field coordinates")
    args = parser.parse_args()
    if not math.isfinite(args.gap_mm) or args.gap_mm <= 0:
        parser.error("Provide a finite positive gap.")
    try:
        paths = [args.empty, args.first, args.advanced, args.second]
        with tempfile.TemporaryDirectory() as folder:
            frames = []
            for i, path in enumerate(paths):
                if args.top_edges:
                    rectified = Path(folder) / f"{i}.png"
                    subprocess.run(
                        [
                            sys.executable,
                            Path(__file__).with_name("rectify-tray.py"),
                            path,
                            rectified,
                            "--auto",
                            "--top-edge",
                            args.top_edges[i],
                        ],
                        check=True,
                    )
                    path = rectified
                frames.append(window_rgb(read_frame(path)))
        print(json.dumps(assess(frames[0], frames[1:], args.threshold, args.gap_mm, args.landing_end_y_mm), indent=2))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Index check failed: {error}\n")


if __name__ == "__main__":
    main()
