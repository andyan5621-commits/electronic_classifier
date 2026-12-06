# December 6 lift diagnostics

The private rectified stills show no outside-target region with a demonstrated shift greater than **1.0 mm**. At the original threshold, all 21 outside-target foreground regions had repeatable matches. Their best shifts were 0–0.236 mm, and the largest upper endpoint of the image-plane diagnostic intervals was 0.6084 mm. The stills lack an independently measured inter-frame registration bound. The bench criterion also covers individual body centres and lead tips, which require separate measurements. See the [tray pickup acceptance criteria](tray-target.md).

## What changed outside the target

The original target box was `(63, 108, 81, 126)` mm. At 32 levels in any 8-bit RGB channel, `check-lift.py` reproduces `change_outside_target`, with 1,164 initial target pixels, zero residual target pixels and **9,850** changed pixels outside the box. The outside count is 0.864% of the outside area, or 273.6 mm² of thresholded image pixels at 6 px/mm.

Each outside change can be classified using the two foreground masks formed against the empty frame at the same threshold.

| Pixel position relative to the foreground masks | Outside changes |
| --- | ---: |
| Foreground in both stills | 5,033 |
| Foreground only before | 2,179 |
| Foreground only after | 1,983 |
| Below the foreground threshold in both stills | 655 |
| **Total** | **9,850** |

- Of the 655 outside changes below both foreground thresholds, 648 were one pixel from the foreground union and seven were two pixels away, counting diagonal neighbours. All 9,850 changes were on or within two pixels of a visible foreground footprint. This localization includes bodies, leads, shadows and edge pixels.
- Across the 1,107,508 outside pixels below both foreground thresholds, the median signed after-minus-before RGB change was `(+4, 0, −3)` levels. The median and 99th percentile of the largest absolute channel change per pixel were 5 and 11 levels. On the matched foreground, three regions with best shift `(0, 0)` still had 461 changed pixels in their combined before/after footprints.
- The 21 best offsets were `(−1, +1)` px for 11 regions, `(0, +1)` px for seven and `(0, 0)` for three. On the same 1,137,961 comparison pixels away from the target and shifted frame borders, comparing at `(−1, +1)` px reduced the count from 9,850 to 8,400 (14.7%). Comparing at `(0, +1)` px reduced it to 7,932 (19.5%). Small shared apparent offsets account for part of the sensitivity of the raw count. The remaining count is concentrated around substantially overlapping footprints. The stills cannot isolate the contributions of subpixel registration, lighting, shadows, or local changes.

The before/after mask unions of the 21 matches contain 9,186 of the raw changes. The table shows the largest counts and the region with the widest interval. Bounds are half-open in rectified pixels, with +X right and +Y down. All four displayed distance intervals start at zero.

| Before bounds `[left, top, right, bottom)` | Raw changes in mask union | Best shift `(dx, dy)` in px | Best mask IoU | Image-plane upper endpoint, mm |
| --- | ---: | --- | ---: | ---: |
| `[669, 522, 763, 592)` | 911 | `(−1, +1)` | 0.870 | 0.472 |
| `[508, 782, 574, 862)` | 742 | `(−1, +1)` | 0.928 | 0.472 |
| `[572, 936, 653, 1030)` | 714 | `(−1, +1)` | 0.964 | 0.609 |
| `[680, 661, 781, 750)` | 638 | `(−1, +1)` | 0.973 | 0.472 |

Widening the search from 10 to 30 mm per axis gave the same 21 matches and intervals. At primary thresholds of 24 and 40, the raw count was 12,818 and 7,786, respectively. The 24 run withheld six estimates when its lower sensitivity threshold of 16 changed the masks or weakened the match. The other 15 intervals stayed below 1.0 mm. The 40 run retained 21 estimates with upper endpoints at or below 0.570 mm.

## Run offline

Use Python 3.10 or later and ImageMagick with `identify` and `convert` on PATH. The tool uses the Python standard library and the existing tray decoder. It reads three single 960 × 1200 stills and writes JSON to stdout.

```sh
frames=inbox/analysis/lift-dec6
python3 tools/check-lift.py "$frames/empty.png" "$frames/before.png" "$frames/after.png" \
  --box-mm 63 108 81 126
python3 tools/diagnose-lift.py "$frames/empty.png" "$frames/before.png" "$frames/after.png" \
  --box-mm 63 108 81 126
python3 -m unittest discover -s test -p 'test_diagnose_lift.py' -v
```

Add `--search-mm 30`, `--threshold 24` or `--threshold 40` to reproduce the sensitivity checks. The `raw` counts use the same max-channel difference and target-box rounding as the original check. `--large-mm` sets the reporting threshold, which defaults to 1.0 mm.

## Interpret the displacement report

1. The tool builds 8-connected foreground regions from the empty-to-loaded pair for each still. The default measurement minimum is 36 pixels per region. Raw counts include all pixels. Regions with bounds crossing the target box or touching the field edge are withheld from matching. If either foreground mask covers over one third of the tray at any tested threshold, the report retains the raw counts and withholds displacement estimates.
2. The tool scores integer translations inside the search window by mask intersection over union (IoU). A match needs at least 0.75 IoU and a margin of 0.08 over competing source and destination matches. An accepted fit must stay clear of the search and field boundaries and preserve its association at thresholds eight levels below and above the primary setting, clipped to 1–255. A region at a sensitivity threshold must share at least 70% of the larger footprint's area with its primary-threshold counterpart. At the primary fit, the median absolute max-channel RGB difference on overlapping pixels must be below the primary threshold. The report lists unmatched after regions and reports a null displacement for withheld estimates.
3. The distance interval spans the translation magnitudes within 0.03 IoU of the best fit at each tested threshold, expanded by one pixel per axis as a radial allowance of √2 px. It is a sensitivity interval for image-plane translation under this foreground model. Add `--registration-error-mm` only with an independently established radial inter-frame error bound. The tool expands the interval by that allowance and reports the comparison to the limit separately. The shared offset across foreground regions is descriptive and is never subtracted from the individual shifts.

An `above_limit` result requires the lower endpoint to exceed the limit. `straddles_limit` and withheld estimates leave the question open. A whole-region fit can miss a rotation, an individual lead-tip shift, an occlusion, or displacement beyond the search window. The empty reference and rectification describe the paper plane. Raised features can shift in projection as viewpoint changes. The stills establish that the target footprint cleared at the recorded threshold. Destination arrival is a separate bench observation.
