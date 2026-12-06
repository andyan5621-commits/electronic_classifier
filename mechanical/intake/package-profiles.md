# Projected package profiles for unpowered inspection

`screen-tray.py` uses the axial profile by default. Choose `--profile mixed` to include compact blue bead-like shapes in the same manual inspection queue. Supply a registered empty frame and a registered loaded frame at 960 × 1200 pixels (6 px/mm). Use the full projected width of the intended tool. [Camera registration](auto-registration.md)

```sh
python3 tools/screen-tray.py EMPTY.png LOADED.png --tool-width-mm 4 \
  --profile mixed --overlay mixed.svg
```

Python callers can use `screen(empty, loaded, threshold, tip_width_mm, profile="mixed")`. The frame arguments are RGB buffers from `tray_frames.read_frame`. Omitting `profile` or passing `"axial"` uses the original axial report format and rules. Mixed reports include `"profile": "mixed"`. When a region matches a body profile, `package_profile` is `axial` or `bead`. Read `status` and `reasons` to determine whether there is enough projected evidence for hand inspection. The optional overlay labels each region and marks estimated ends of resolved extensions.

## Screen criteria

- Both profiles require one visible body candidate from the tray's teal/blue colour locator and no overlapping colour cluster. A merged footprint with multiple candidates or a cluster goes to `review` with `unresolved_body_count`. A body outside both trial envelopes gives `outside_mixed_trial_profiles` in mixed mode.
- The axial profile uses a 4.5–8 mm projected coloured length, a 1.3–3.2 mm width and a length-to-width ratio of at least 2.2. The existing screen looks for two visible branches past the padded colour box.
- The bead profile requires both projected coloured dimensions to be 2–5.5 mm and their ratio to be at most 1.5. Changed blue pixels must occupy 55–90% of the colour bounding box. For this check blue exceeds green and exceeds red by at least 25 on the 8-bit RGB scale. These trial limits describe a compact, visibly blue footprint in the archived lighting.
- Bead extensions must have two attached exits at least 0.5 mm apart just outside the colour box padded by one pixel. Outside a 1 mm pad for the body shadow, each exit must still correspond to one attached trace extending at least 1 mm by connected pixel steps. Each distance band along that trace is limited to 2 mm across, and the estimated ends must be at least 1 mm apart. The bead silhouette must fit within 20 mm on each image axis. Traces can leave the same side of the body. Tiny contrast islands under nine pixels are ignored for these checks. Missing, merged, detached, short or extra substantial traces go to `review` with `lead_extents_unresolved`.
- Both profiles require clearance from the entire silhouette rectangle to the field edge or the closest other silhouette rectangle. The required distance is half the tool width plus 2 mm. With a 4 mm tool, a projected gap under 4 mm yields `insufficient_projected_clearance`. The eligible region with the largest projected gap remains the first manual inspection suggestion. Use a fresh view after any physical change to the scene.

`inspect_by_hand` applies to an unpowered manual fit check. Check the sides for height, concealed leads and overlapping material. Shadows and low-contrast leads affect the projected outline, and a single projection can hide where traces join. These observations provide no electrical identification, pin assignment, rating, or authorization to energize a part or actuate the station.

## December 6 camera replay

The original target photos `IMG_1112.jpg` (empty), `IMG_1109.jpg` (before) and `IMG_1110.jpg` (after) were rectified using the archived heading directions (`right`, `top`, `top`). The results below use threshold 32 and a 4 mm tool. IDs refer to the automatic rectification of each loaded frame. [Reproduction commands](auto-registration.md#choose-the-orientation)

| Loaded photo | Axial regions eligible | Isolated blue bead in mixed | Touching bead and resistor in mixed | First suggestion in mixed |
| --- | --- | --- | --- | --- |
| `IMG_1109.jpg` | 5, 6, 15, 19 | 17, `inspect_by_hand`, 4.17 mm gap | 18, `unresolved_body_count` | 5, 8.67 mm gap |
| `IMG_1110.jpg` | 5, 6, 19, 20 | 17, `inspect_by_hand`, 10.24 mm gap | 18, `unresolved_body_count` | 17, 10.24 mm gap |

The isolated bead measured approximately 4.4 × 3.9 mm before and 4.5 × 3.9 mm after. The axial profile sent it to review in both frames. The touching footprint stayed in review at 5.17 mm of clearance in both frames. Clearance describes the distance to other footprints and edges and cannot resolve touching material within a footprint.

Run the profile tests with `python3 -m unittest discover -s test -p 'test_tray_package_profiles.py' -v`. The camera test verifies all three original SHA-256 hashes before rectifying the photos and skips the replay if a private capture is missing or its hash differs. Synthetic fixtures cover same-side and opposed extensions, axial compatibility, missing, short, detached, crossing and extra extensions, a common stem, touching bodies, broad material, unsupported body shapes and colour, and field-edge and neighbour clearance.
