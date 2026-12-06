# Inspect a stopped group

Use this offline replay when several loose parts settle together. The strip stays clamped and the operator transfers one eligible part at a time into an empty, unpowered nest. The default screen looks for the geometry of the photographed blue axial bodies. Use `--profile mixed` to include the experimental bead-shaped package screen. Each candidate still needs a side view and a check for hooked neighbours before lifting. The [bench layout](group-handling.md), [printable card parts](group-parts.pdf) and [package profiles](package-profiles.md) describe the physical limits.

## Plan a lift

Take a reference photo with the fixture empty. Pin the loading dock and seat the catch in the same position for every photo. Take a second photo after the charge settles. Withdraw hands and keep the nest and bulk supply outside the printed field. Photograph all four black discs and all eight check ticks. Use a fixed camera and steady lighting.

Run from the repository root. Replace the example 4 mm width with the measured full swept width of the tool as seen from above, including both tweezer tips at working separation. In this example the heading is at the top in both stored photos.

```sh
python3 tools/group-cycle.py inbox/empty.jpg inbox/settled.jpg --tool-width-mm 4 \
  --top-edges top top --overlay inbox/settled-screen.svg
```

Open the new SVG to locate the numbered outlines. The first option has the largest conservative projected gap. Each option has its own `target` string. Keep the one for the body actually inspected. A merged footprint can contain several components, so use the physically counted charge for later reconciliation. Keep crowded or unsupported packages in the review catch.

In strip mode, the complete settled outlines must lie within the 36 × 32 mm landing inset in the drawing. The screen checks tool clearance to neighbours and the edge of the usable strip downstream of the lip. A detected spill withholds every candidate. Use `--surface tray` for the older full-field flat tray. Raw photos are registered with four discs and the replay requires all eight check ticks within 1 mm of nominal. That 1 mm limit is a trial setting. For independently registered 960 × 1200 field images, omit `--top-edges`.

## Verify the transfer

Start with an empty nest. Observe how many parts arrive and take the after photo with the tool withdrawn. Use the same surface, profile and tool width as the plan. For the example below, substitute the complete target string from the plan and the actual observed arrival count. Omit `--arrivals` if nobody saw the nest.

```sh
target='paste the selected target string here'
python3 tools/group-cycle.py inbox/empty.jpg inbox/settled.jpg --tool-width-mm 4 \
  --target "$target" --after inbox/after.jpg --top-edges top top top --arrivals 1
```

The check requires that the selected outline disappeared, the other footprints still have unique matches, and exactly one part arrived in the nest. With a contrast threshold of 32 on any 8-bit RGB channel, the target box must have at least 36 initially changed pixels and fewer than nine residual pixels. Nine or more changed pixels elsewhere hold the transfer for inspection. Lighting, registration and small lead movements can all trigger that hold. The raw counts accompany the result. A passing result directs a human to inspect the part in the unpowered nest. Electrical measurement and a confirmed exit are separate operations.

After any lift or disturbance, take the next decision from a new settled view. Run the planning command with that view as its second argument. The target string binds the decoded reference, loaded image, surface, package profile and tool width. This is a stateless replay. Identical pixels and settings reproduce the same string, so the operator records which capture belongs to the current batch.

## Close the batch

Keep the loading dock pinned. Transfer any remaining material to the removable catch, count it at review, check the lip, carrier, strip edges, tongue and surrounding bench, and reseat an empty catch. Photograph the cleared fixture. Use the original **occupied** settled photo as the second argument. For a charge of three with one confirmed nest transfer and two retained for review, run

```sh
python3 tools/group-cycle.py inbox/empty.jpg inbox/settled.jpg --tool-width-mm 4 \
  --after inbox/cleared.jpg --top-edges top top top --close-batch 3 1 2 --fixture-checked
```

Supply `--fixture-checked` only after physically inspecting and reseating the fixture. The checker holds the dock if the counts differ, the occupied frame lacks a visible footprint, the clear frame duplicates an earlier frame, or at least nine pixels anywhere differ from the empty reference above threshold. A clear result requests a deliberate manual reset. The program sends no commands to the feeder, probe or boxes.

## Replay evidence

In a synthetic three-body charge, one isolated resistor and two touching bodies yielded two silhouettes. The replay offered the isolated resistor, accepted its clean removal with one witnessed arrival, and sent the touching pair to review. Batch closeout then required all three pieces to be accounted for. The regression test exercises the public command through all three phases.

On the December 6 tray photographs, the axial screen offered four of 22 projected outlines at the assumed 4 mm tool width. Region 15 disappeared and its box had zero residual pixels. The nest was outside the photographs and 4,237 pixels elsewhere changed above threshold. The replay held the transfer. No real part delivery or value-bin result was credited. [Three-photo analysis](tray-trial.md#first-photographed-departure)
