#!/usr/bin/env python3
"""Replay an empty/before/after manual tray trial from original photos."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from tray_frames import FIELD_PX, PX_PER_MM

TOOLS = Path(__file__).resolve().parent


def run_tool(name, *args, report=False):
    data = subprocess.check_output([sys.executable, str(TOOLS / name), *map(str, args)])
    return json.loads(data) if report else None


def area(box):
    l, t, r, b = box
    return (r - l + 1) * (b - t + 1)


def intersection(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0]) + 1) * max(
        0, min(a[3], b[3]) - max(a[1], b[1]) + 1
    )


def footprint_regions(scan):
    # A detached glint can form a tiny island inside a larger footprint.
    # Preserve it in the scan and in raw-change evidence. It does not get
    # a second vote in box association when fully enclosed by a larger box.
    regions = scan["regions"]
    return [
        r
        for r in regions
        if r.get("changed_pixels", 36) >= 36
        or not any(
            o.get("changed_pixels", 36) >= 36
            and area(o["bounds_px"]) > area(r["bounds_px"])
            and intersection(r["bounds_px"], o["bounds_px"]) == area(r["bounds_px"])
            for o in regions
        )
    ]


def infer_departure(before, after):
    """Require a single isolated disappearance and unique high-overlap frame associations."""
    if before["status"] != "observed" or after["status"] != "observed":
        return None
    before_regions = footprint_regions(before)
    old = [r["bounds_px"] for r in before_regions]
    new = [r["bounds_px"] for r in footprint_regions(after)]
    if len(new) + 1 != len(old) or len(old) > 300:
        return None
    missing, paired = [], set()
    for i, box in enumerate(old):
        overlaps = [(j, intersection(box, b)) for j, b in enumerate(new) if intersection(box, b)]
        if not overlaps:
            missing.append(i)
            continue
        matches = [
            j for j, overlap in overlaps if overlap / (area(box) + area(new[j]) - overlap) >= 0.65
        ]
        if len(matches) != 1 or matches[0] in paired:
            return None
        paired.add(matches[0])
    if len(missing) != 1 or len(paired) != len(new):
        return None
    idx = missing[0]
    l, t, r, b = old[idx]
    padded = [l - 3, t - 3, r + 3, b + 3]
    if min(padded) < 0 or padded[2] >= FIELD_PX[0] or padded[3] >= FIELD_PX[1]:
        return None
    if any(intersection(padded, other) for j, other in enumerate(old) if j != idx):
        return None
    if any(intersection(padded, other) for other in new):
        return None
    mm = [
        padded[0] / PX_PER_MM,
        padded[1] / PX_PER_MM,
        (padded[2] + 1) / PX_PER_MM,
        (padded[3] + 1) / PX_PER_MM,
    ]
    return {"region_id": before_regions[idx]["id"], "box_mm": mm}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def analysis_version():
    files = (
        "tray-trial.py",
        "rectify-tray.py",
        "tray_fiducials.py",
        "tray_checkmarks.py",
        "screen-tray.py",
        "tray_package_profiles.py",
        "tray_frames.py",
        "tray_colour.py",
        "tray_silhouettes.py",
        "check-lift.py",
        "diagnose-lift.py",
        "lift_diagnostics.py",
    )
    digest = hashlib.sha256()
    for name in files:
        digest.update(name.encode("ascii") + b"\0")
        digest.update(hashlib.sha256((TOOLS / name).read_bytes()).digest())
    version = subprocess.check_output(["convert", "-version"], text=True).splitlines()[0]
    return dict(
        schema=1,
        sources_sha256=digest.hexdigest(),
        python=sys.version.split()[0],
        imagemagick=version,
    )


def replay(args, work):
    manifest = {}
    frames = []
    for name, src, edge in zip(
        ("empty", "before", "after"), (args.empty, args.before, args.after), args.top_edges
    ):
        frame = work / (name + ".png")
        manifest[name] = dict(
            file=src.name, sha256=hashlib.sha256(src.read_bytes()).hexdigest(), top_edge=edge
        )
        marks = run_tool(
            "rectify-tray.py",
            src,
            frame,
            "--auto",
            "--top-edge",
            edge,
            "--check-marks",
            report=True,
        )
        write_json(work / (name + "-registration.json"), marks)
        frames.append(frame)
    if len({v["sha256"] for v in manifest.values()}) != 3:
        raise ValueError("Provide three different captures.")
    scans = []
    for name, loaded in zip(("before", "after"), frames[1:]):
        scan = run_tool(
            "screen-tray.py",
            frames[0],
            loaded,
            "--tool-width-mm",
            args.tool_width_mm,
            "--overlay",
            work / (name + "-screen.svg"),
            report=True,
        )
        write_json(work / (name + "-screen.json"), scan)
        scans.append(scan)
    target = infer_departure(*scans)
    summary = dict(
        analysis=analysis_version(),
        source=manifest,
        tool_width_mm=args.tool_width_mm,
        observed_region_counts=[
            len(scan["regions"]) if scan["status"] == "observed" else None for scan in scans
        ],
        departure=target,
        status="operator_review_required",
    )
    chosen_box = args.box_mm or (target["box_mm"] if target else None)
    if chosen_box:
        summary["diagnostic_box_mm"] = chosen_box
        summary["box_source"] = "operator" if args.box_mm else "frame_association"
        raw = run_tool("check-lift.py", *frames, "--box-mm", *chosen_box, report=True)
        write_json(work / "raw-change.json", raw)
        summary["raw_observation"] = raw["observation"]
        diagnostics = run_tool("diagnose-lift.py", *frames, "--box-mm", *chosen_box, report=True)
        write_json(work / "displacement.json", diagnostics)
    write_json(work / "trial.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("empty", "before", "after", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--top-edges",
        nargs=3,
        choices=("top", "left", "right", "bottom"),
        required=True,
        metavar=("EMPTY", "BEFORE", "AFTER"),
        help="printed heading in each stored image",
    )
    parser.add_argument(
        "--tool-width-mm", type=float, required=True, help="full projected tool width"
    )
    parser.add_argument(
        "--box-mm",
        nargs=4,
        type=float,
        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
        help="optional operator-selected lift area in tray millimetres",
    )
    args = parser.parse_args()
    if args.box_mm:
        l, t, r, b = args.box_mm
        if not (0 <= l < r <= FIELD_PX[0] / PX_PER_MM and 0 <= t < b <= FIELD_PX[1] / PX_PER_MM):
            parser.error("Provide a box inside the tray field.")
    if not math.isfinite(args.tool_width_mm) or args.tool_width_mm <= 0:
        parser.error("Provide a positive finite tool width.")
    try:
        # Reserve a new output directory. Reports become visible together under results/.
        args.output.mkdir()
        try:
            with tempfile.TemporaryDirectory(dir=args.output) as stage:
                summary = replay(args, Path(stage))
                Path(stage).rename(args.output / "results")
        except BaseException:
            if not any(args.output.iterdir()):
                args.output.rmdir()
            raise
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Trial replay failed: {error}\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
