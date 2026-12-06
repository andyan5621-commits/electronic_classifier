# Replay a mixed-tray pickup trial

This offline workflow links three original camera files to the observed departure area and a numbered view of the remaining tray. It uses the [printed target](tray-target.md), Python 3 and ImageMagick 6. Keep the four printed black discs visible. Write output under `inbox/analysis/` to retain the captures and their derivatives inside the private workspace.

Run from the root of the project. Give the images in **empty, before pickup, after pickup** order. The three top-edge arguments tell the rectifier which side of each stored picture faces the sheet's printed heading. Use `--tool-width-mm` for the widest projected envelope of the intended tip during the overhead approach. A placeholder width makes the output a fit-planning exercise.

```sh
python3 tools/tray-trial.py inbox/empty.jpg inbox/before.jpg inbox/after.jpg \
  inbox/analysis/trial-01 --top-edges right top top --tool-width-mm 4
```

Choose a new trial directory per run. Misregistration, incomplete fiducials or an input error stop processing before a results folder is published. The command keeps a SHA-256 digest of each capture, an analysis-source fingerprint, and the Python and ImageMagick versions in `results/trial.json`. All output remains local.

## Inspect the spread

Open `results/before-screen.svg` and `results/after-screen.svg` in a browser. Each file embeds the corresponding private tray image. Numbers match the IDs in its companion JSON. Each frame numbers its own regions independently.

- A green outline marks an axial-shaped body for **manual inspection**. The rule expects one plausible teal body, a visible projected length of 4.5–8 mm, a width of 1.3–3.2 mm, an aspect ratio of at least 2.2, and two branches extending beyond the padded body box. Small circles show estimated ends of those branches.
- Purple outlines mark other visible material and unresolved geometry. Reasons in the JSON distinguish mixed body count, package envelope, unresolved extensions and inadequate clearance. A clear-looking single body with a hidden leg still needs side inspection.
- The clearance screen checks the entire silhouette rectangle against other detected rectangles and the field edge, with half the stated tool width plus a 2 mm margin. Shadows may enlarge a rectangle. Low-contrast wires can disappear. The two-dimensional projection cannot prove physical clearance or electrical identity.

The screen can also run on one registered empty and one registered loaded frame using `tools/screen-tray.py EMPTY LOADED --tool-width-mm 4 --overlay view.svg`. It evaluates sparse spreads of up to 300 reported regions.

## Interpret the departure

The replay looks for a single isolated before footprint with no after overlap. Every other footprint needs a distinct after match with at least 65% rectangle overlap by intersection over union. A contrast island under 36 pixels fully enclosed in a larger footprint is retained in the screen and raw change results and omitted from box counting. A split, merge or distant shift can leave the inferred departure unresolved. To examine a known pickup area, pass `--box-mm LEFT TOP RIGHT BOTTOM` in field coordinates. The manifest records when the operator supplied the box.

For the matching method and its uncertainty intervals, see [lift diagnostics](lift-diagnostics.md). For individual captures without a full trial, see [automatic registration](auto-registration.md).

When there is a target, read both `raw-change.json` and `displacement.json`. Raw pixel changes can arise from lighting and a slight change in camera pose. The displacement check compares projected shapes across multiple thresholds. A removed silhouette provides evidence of a departure. Verify delivery to the unpowered nest separately and count the parts there. A tray observation cannot confirm which box received a part.

## Check the registration

The four black discs fit the projective transform. The eight short black ticks next to the blank field provide independent checks. Each `*-registration.json` contains the measured offset from the nominal centre of every visible tick. Cropped, low-contrast or oddly shaped strokes are marked unresolved. Offsets measure how well the photo agrees with the nominal printed artwork. They do not measure printer scale against a physical ruler, lens distortion throughout the interior, lead height or absolute robot positioning.

## First photographed departure

In the December 6 trial, region 15 in the before frame contained one blue body with a projected colour footprint of about 6.9 × 2.1 mm. Its footprint cleared completely at the default contrast threshold. The 21 other substantial before regions each matched an after footprint. One small island inside a larger after footprint accounts for the extra segmented region. The maximum best-fit shift of the matched footprints was one rectified pixel (0.17 mm). All 4,237 pixels above threshold outside the target were within two pixels of visible foreground. Small edge and appearance changes explain why the strict raw-change screen still requested review.

All eight check ticks were observed in each capture. Their maximum radial offset from nominal was 0.47 mm when rounded up; the largest change between corresponding before/after offsets was 0.49 mm when rounded up. These checks cover eight specific printed strokes. The photo sequence does not establish a bound for every lead tip. A 4 mm tool envelope was assumed for the projected clearance screen. It is an example width pending measurement of a physical head. Nest arrival was outside the frame.

To open a numbered overlay on Windows, copy that single SVG out from PowerShell. Substitute your trial directory and Windows destination. Each exported overlay includes the corresponding photo.

```powershell
wsl -d Ubuntu -u root --cd /mnt/c/electronic_classifier --exec docker compose cp dev:/workspace/inbox/analysis/trial-01/results/before-screen.svg /mnt/c/electronic_classifier/before-screen.svg
```

## Tweezers trial and pickup order

The operator reported that 3 of 5 tweezer lifts left neighbouring components undisturbed. This is a disturbance count. The trial did not measure clearances for individual lifts, identify which footprints were attempted, or give a count of successful cup deliveries. It cannot establish a minimum safe spacing or compare tweezers with suction.

The screen now suggests a single next action in `next_step`. Of the axial shapes already eligible for manual inspection, inspect the one with the largest projected gap first. Use a fresh registered image after any lift, tray movement or accidental drag. IDs and distances from the old frame expire. In the archived before frame, using the example 4 mm tool envelope, four regions cleared the existing screen. Region 5 ranked first at 8.67 mm. This ranking has yet to be verified in a pickup trial.

After the tweezer trial, the operator tried a tap and stronger shaking. The resistors slid together on the base and remained close. For this batch the screen now sends clearance-blocked leftovers directly to review. The previous retry-count flag remains accepted for older scripts. Keep the tool withdrawn, and recapture before using any region ID after the scene changes.

The next intake experiment is [metered loading onto an indexing strip](indexed-feed.md). It targets spacing between successive arrivals. Already interlocked groups need their own review path.
