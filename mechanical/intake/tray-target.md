# Mixed-tray camera and pickup target

## Print and set up

1. Print the [PDF target](tray-target.pdf) or [SVG target](tray-target.svg) on matte white A4 paper in portrait at 100% (Actual Size). Disable page fitting, headers and footers. Measure between the end-tick centres on each scale bar with a tool that resolves 0.25 mm or finer. Both spans must read 100.00 ± 0.25 mm. Reprint if either fails.
2. Fix the sheet flat to a rigid tray, clear of the field and the four black discs. Mount the camera perpendicular to the tray and light it from both sides with diffuse light. Keep all four discs fully visible with margin, and keep the sheet heading at the top. Lock the camera position, focus, exposure and lighting for the run. Capture an empty reference frame.
3. Use the disc centres in the order below to map image pixels to the sheet plane. Rectify the full target or retain the raw frame for marker detection, then crop the field for part observations. Recheck the mapping after moving the camera or sheet.

## Coordinates

The blank field is 160 mm wide by 200 mm tall. Its top-left corner is (0, 0), with +X right and +Y down when the heading is upright. The detached corner ticks align with the edges. Page coordinates start at the upper-left of the 210 × 297 mm sheet. Each disc is 6 mm in diameter.

| Disc | Field X (mm) | Field Y (mm) | Page X (mm) | Page Y (mm) |
| --- | ---: | ---: | ---: | ---: |
| TL | −8 | −8 | 17 | 40 |
| TR | 168 | −8 | 193 | 40 |
| BR | 168 | 208 | 193 | 256 |
| BL | −8 | 208 | 17 | 256 |

## Bench runs and pass criteria

These are prototype acceptance thresholds. Record the observed counts and distances for each setup.

| Check | Procedure | Pass |
| --- | --- | --- |
| Camera mapping | Before and after the runs, place nine temporary fine crosses near the combinations of X = 10, 80, 150 and Y = 10, 100, 190 mm. Establish their actual coordinates using a metric rule and square referenced to the field corner ticks. Photograph the crosses flat against the sheet. Use only the four discs to fit the mapping. Remove the crosses for part frames. | All four discs visible in every scored frame. At all nine checks in each reference frame, the rectified cross centre is within 1.0 mm of its measured position by Euclidean distance. |
| Pick eligibility | Photograph three fresh mixed spreads with 10 eligible parts in each, plus 20 blocked targets across the spreads. Include five targets in each blocked case: touching a neighbour, a hidden lead tip, an outline crossing the field edge, and inadequate tool clearance. Keep the discs clear. Record reference labels by inspecting the laid-out parts and reviewing the raw images before scoring the camera results. | At least 27/30 eligible parts each receive one clear call on the correct body with both lead tips accounted for. Zero clear calls on the 20 blocked targets, zero duplicate clear calls and zero clear calls on empty field. |
| Manual pickup and release | Preselect 10 eligible targets in each of three fresh spreads and include each available body shape in the batch. Hand-lift each by the body with the intended tip, raise it at least 10 mm, hold for 2 s, then carry it to a fixed unpowered inspection nest and release it 10 mm above the floor. Take a still before and after each attempt and verify the arrival. Score the first attempt for each target, including drops and failed lifts. | At least 27/30 attempts lift one part and deliver it on release. Zero double lifts, zero neighbouring body centres or lead tips shifting more than 1.0 mm between stills, and zero new lead kinks or permanent tip shifts greater than 0.5 mm relative to the body. |

For an eligible target, the full body and both lead tips must be visible and the complete outline must lie inside the field. Dry-run the intended approach and withdrawal to establish the tool's swept footprint. Require at least 2 mm between that footprint and other outlines or the field edge. Keep uncertain targets pending. Check lead height and physical clearance from the side before each lift. Record pickup results separately from camera calls. Keep the nest unpowered for every part in this experiment.

For each run, save the setup settings, nest position and stills. Log the spread and part IDs, body shape, field X/Y of the body centre, reference label, camera call, pickup tip, outcome and any measured displacement. Photograph each pickup sample before and after at the same orientation against a metric reference, and inspect from the side for changed bends. If an attempt disturbs a later target, score the disturbance and restore the target and its neighbours to their recorded positions before proceeding. Repeat the run after changing the setup. See the [mixed tray experiment](mixed-tray.md) for the batch context.

Use the [camera check commands](camera-check.md) to rectify the frames and inspect movement during the lift trial.
