#!/usr/bin/env python3
"""Find visible changes of any colour against a registered empty tray."""
import argparse
import json
from pathlib import Path
import subprocess

from tray_frames import PX_PER_MM, read_frame
from tray_silhouettes import inspect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("empty", type=Path)
    parser.add_argument("loaded", type=Path)
    parser.add_argument("--threshold", type=int, default=32, choices=range(1,256), metavar="1..255")
    args = parser.parse_args()
    try:
        result = inspect(read_frame(args.empty), read_frame(args.loaded), args.threshold)
        print(json.dumps(dict(photo=args.loaded.name, px_per_mm=PX_PER_MM, threshold=args.threshold,
                              **result), indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Could not inspect the tray: {error}\n")


if __name__ == "__main__":
    main()
