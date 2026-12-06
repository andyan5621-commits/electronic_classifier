# Register tray photos automatically

Use the [printed A4 tray target](tray-target.md) with all four black discs visible and a margin of light paper around each disc. The rectifier uses Python 3 and ImageMagick (`identify` and `convert`). It writes a new 960 × 1200 PNG at 6 pixels/mm. Pixel centres map to tray millimetres as `(x + 0.5)/6, (y + 0.5)/6`.

## Choose the orientation

With `--auto`, set `--top-edge` to the stored-image edge that faces the printed heading. Use `top`, `right`, `bottom`, or `left`. The four discs look the same after a 180° turn, so use the heading to choose between the two short sides. The rectifier reads the pixel raster as stored. If your viewer applies EXIF rotation, view the stored raster or export the displayed orientation to a new file before choosing the edge.

Run the following from the repository root for the three marked imports. `IMG_1112.jpg` is the empty reference, stored with its heading on the right.

```sh
tray_auto_tmp=$(mktemp -d)
python3 tools/rectify-tray.py inbox/IMG_1109.jpg "$tray_auto_tmp/before.png" --auto --top-edge top
python3 tools/rectify-tray.py inbox/IMG_1110.jpg "$tray_auto_tmp/after.png" --auto --top-edge top
python3 tools/rectify-tray.py inbox/IMG_1112.jpg "$tray_auto_tmp/empty.png" --auto --top-edge right
identify -format '%f %wx%h\n' "$tray_auto_tmp"/*.png
python3 tools/check-lift.py "$tray_auto_tmp/empty.png" "$tray_auto_tmp/before.png" "$tray_auto_tmp/after.png" --box-mm 63 108 81 126
```

## Detection and manual fallback

The detector looks for a unique clockwise quadrilateral of isolated dark discs. It checks two brightness thresholds and verifies the expected 6 mm diameter and light paper around each disc under the proposed perspective transform. It exits with an error before writing a PNG if it finds competing layouts, cannot verify all four discs, or cannot select an edge in the specified direction. Frame the target with crisp discs and moderate perspective. If the heading points diagonally, or glare or clutter prevents detection, retake the photo or follow the [manual workflow](camera-check.md).

Manual mode takes four marker centres in printed TL, TR, BR, BL order in the stored raster. Substitute your measured centres in the command below.

```sh
python3 tools/rectify-tray.py inbox/example.png /tmp/tray.png 50,100 850,100 750,975 150,975
```

Use the original ruler workflow for the earlier unmarked imports. Verify metric accuracy with the [independent nine-point bench check](tray-target.md#bench-runs-and-pass-criteria) before using the mapping for measurements.

## Verification commands

The synthetic tests generate their own inputs and exercise both CLI modes. The photo checks use ignored `inbox/` inputs and temporary local outputs.

```sh
python3 -m unittest discover -s test -p 'test_rectify_tray.py' -v
python3 -m unittest discover -s test -p 'test_*.py' -v
git diff --check
```

Compare the three outputs against the existing private rectifications. ImageMagick reports an RMSE and returns status 1 when the pixels differ.

```sh
for frame in before after empty; do
  printf '%s ' "$frame"
  compare -metric RMSE "inbox/analysis/lift-dec6/$frame.png" "$tray_auto_tmp/$frame.png" null: 2>&1
  printf '\n'
done
```

Check that the earlier ruler-only imports and a long-side choice for the empty frame fail without creating an output.

```sh
tray_reject_tmp=$(mktemp -d)
for photo in inbox/IMG_110[3-7].png; do
  if python3 tools/rectify-tray.py "$photo" "$tray_reject_tmp/rejected.png" --auto --top-edge top; then
    printf 'Unexpected registration: %s\n' "$photo" >&2
    exit 1
  fi
  test ! -e "$tray_reject_tmp/rejected.png" || exit 1
done

tray_edge_tmp=$(mktemp -d)
if python3 tools/rectify-tray.py inbox/IMG_1112.jpg "$tray_edge_tmp/rejected.png" --auto --top-edge top; then
  exit 1
fi
test ! -e "$tray_edge_tmp/rejected.png"
```
