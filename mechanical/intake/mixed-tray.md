# Mixed tray intake experiment

Use this branch of the design for the breadboard parts in IMG_1103–1107. The existing straight-lead hopper is a separate fixture for larger parts. Its 29 mm body gap and 40–48 mm spread between probe seats exceed the usable lead span of many parts in this batch. The curled tips also give an approaching shuttle edges to catch.

Use the [printable camera target and bench protocol](tray-target.md) for a repeatable field and the [camera checks](camera-check.md) for rectification, whole-tray inspection and before/after lift comparison.

## What the sample establishes

The ruler in IMG_1104 spans approximately 40 original-image pixels per millimetre. The isolated banded body on the right has a visible coloured area about 6.8 × 2.2 mm. These are projected dimensions from one example. The grid and ruler lie below the top of the parts. Tilt, lens distortion and shadows limit their use for machining tolerances.

The batch includes banded axial bodies with parallel, splayed and hooked legs, bead-shaped and box-shaped two-lead packages, glass-bodied axial parts, and cylindrical cans with leads emerging from one end. The hand-held views show height differences that an overhead body outline misses. Treat cans as potentially polarized, and any unverified two-lead package as electrically unknown. Package shape alone does not establish a safe test voltage, polarity or value.

For original target photos, use the [three-frame replay](tray-trial.md). The [unpowered pickup coupon](../pickup/README.md) provides interchangeable tip geometry and a repeatable physical fit test.

## Flat tray and pickup experiment

1. Start with a removable, flat, matte tray with a pale unmarked surface. For the first trial use a clear working field about 160 × 200 mm, with a surrounding margin for the camera to see the outermost tips. Mount the camera perpendicular to the tray and use diffuse light from both sides. Calibrate at the working plane with the ruler, then move it outside the analysis area.
2. Spread one shallow pour on the tray. Locate coloured bodies first. A future pickup gate also needs the complete part outline, including both lead tips, and clearance for the swept tool. If two outlines touch, a lead disappears under a neighbour, or the boundary leaves the frame, keep that region pending. The observed common sliding under tray agitation left adjacent parts close together. Hold the remaining crowded regions for review and trial [spacing successive arrivals during loading](indexed-feed.md).
3. Before fitting a motor, attempt body lifts on each shape by hand with the intended pickup tip. Record dropped parts, double lifts and neighbouring parts moved per attempted lift. Narrow resistor barrels and flat box tops may need different tips. Compare tray images before and after each lift and verify one arrival at the destination.
4. Deposit unidentified parts in an **unpowered inspection nest**. Hand-place known compatible samples in the existing clip probe to develop the second stage. An eventual automated two-contact fixture needs two independently positioned insulated contacts and confirmation that each lands on a distinct exposed lead. Keep unknown, polarized and multi-pin parts on an unpowered path to review. A verified family and rating are prerequisites for enabling the existing 5 V probe.
5. Check every bin with the lightest bodies before reusing the selector. A small part can fall beside the current single exit beam. Count only confirmed deliveries and halt on a missed confirmation.

Use the [lead gauge](lead-gauge.svg) for physical pitch and height checks before choosing the pickup and contact travel. The next bench evidence is a repeatable single-body lift and a clean release with the original bends intact.

## Run the offline locator

The preview uses Python 3 and ImageMagick's `convert`. These examples run inside the project container. Supply a new JPEG output filename on each run. The JSON coordinates refer to the resized preview, with origin at its upper left.

```bash
python3 tools/tray-preview.py inbox/IMG_1104.png /tmp/tray-preview.jpg \
  --pixels-per-mm 40.1 --roi .02 .32 .98 .98 > /tmp/tray-preview.json
```

The ROI gives the left, top, right and bottom edges as fractions of the frame. The locator joins nearby teal or blue pixels across narrow colour bands and filters the coloured areas by projected size. It found 13 candidates in that close-up region and 49 in the overview region (23.1 px/mm, ROI .04 .05 .81 .91). The isolated right-hand resistor in the close-up produced one box. The locator also marks one review region in the close-up and two in the overview with dashed purple rectangles. The close-up review region covers the touching pair at the left. It remains a single unresolved group. Individual colour bands can also split into multiple boxes. Dark, glass and yellow packages need additional detectors.

The boxes mark visible coloured regions. They provide no clearance, pickup, identity or electrical-test authorization. This offline experiment issues no motion commands.
