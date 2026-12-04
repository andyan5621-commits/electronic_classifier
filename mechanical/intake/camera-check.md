# Rectify the tray photo and inspect a manual lift

Print the [camera target](tray-target.svg) and verify its two scale bars using the [bench procedure](tray-target.md). A single metric calibration applies to the flat paper surface. Raised bodies and curled leads have parallax. Keep the camera, tray and lighting fixed for a comparison.

## Convert a photo to millimetres

In an image editor, read the pixel centres of the four printed black discs. Use the original stored orientation and dimensions. If your editor auto-rotates a phone image, export that orientation to a PNG before reading the coordinates. Supply the four centres in printed TL, TR, BR, BL order. For example, for a frame with markers at (50,100), (850,100), (750,975) and (150,975):

```sh
python3 tools/rectify-tray.py inbox/example.png /tmp/tray.png \
  50,100 850,100 750,975 150,975
python3 tools/tray-preview.py /tmp/tray.png /tmp/overlay.jpg \
  --pixels-per-mm 6 > /tmp/regions.json
```

Replace the example coordinates with those measured in your frame. The first command crops and rectifies the working field to 960 × 1200 pixels. Convert a pixel centre to tray millimetres using (x + 0.5)/6 and (y + 0.5)/6. Verify calibration independently at nine locations using the bench procedure. Images from the initial photo batch used a ruler and lack the printed markers. Use their ruler calibration directly with the locator as shown in the [original tray experiment](mixed-tray.md).

## Inspect a lift

Capture and rectify an empty reference, a loaded tray before the lift, and the same tray after the lift with the hand or pickup tip fully withdrawn. Store the frames losslessly. Select a tight rectangle enclosing one body's entire outline, tips and shadow in the initial frame. Any neighbouring part inside the rectangle invalidates this comparison. For example, inspect a rectangle extending from (60,30) to (80,55) mm using:

```sh
python3 tools/check-lift.py /tmp/empty.png /tmp/before.png /tmp/after.png \
  --box-mm 60 30 80 55
```

The check compares 8-bit RGB pixels with a default change threshold of 32 levels in any channel. Within the target box, it compares each loaded frame against the empty tray. In the rest of the field it compares the before and after frames. It reports whether the target area resembles the original empty tray, along with counts of residual and changed pixels. The initial prototype thresholds are 36 pixels of initial contrast and fewer than 9 pixels each of residual and outside change. They need characterization with repeated empty captures under actual lighting.

A clean-looking departure could still represent a dropped part or two overlapping parts leaving together. Log arrival and the part count by independent observation in the unpowered nest. The photo tools run offline and have no actuator or probe connection.

## Locate packages of other colours

Run `python3 tools/inspect-tray.py /tmp/empty.png /tmp/before.png` on a registered empty and loaded pair. It reports bounding rectangles of connected changes of at least nine pixels, including bodies in colours the teal locator misses. It flags regions that reach the field edge. Use `--threshold` to adjust the minimum contrast in an 8-bit RGB channel and record the setting. If over a third of the tray changes, it requests a new capture or a thinner spread. Check two empty captures first to establish the nuisance detections for your camera setup.

A region can contain several touching parts or a shadow. A low-contrast lead can break into fragments. Use the region list to inspect coverage across package colours. It supplies neither a part count nor electrical identification.
