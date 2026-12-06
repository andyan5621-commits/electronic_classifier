# Metered loading onto a moving strip

The operator observed that both tapping and stronger shaking moved adjacent resistors together on the tray. Three of five tweezer lifts left neighbours undisturbed. These observations motivate controlling **where the next part lands**. They do not establish which pairs were mechanically interlocked.

## Unpowered mock-up

Use a strip of matte paper as a hand-advanced belt and a separate stiff card as a loading shelf. Let its smooth lip slightly overlap the strip. Keep the shelf fixed while the strip moves beneath it. The original bulk-pour goal requires a metering stage upstream of this shelf. Manually releasing stock from the lip in this experiment tests only the transfer and spacing stage.

1. With the strip stationary, ease a loose part off the lip. Also try a close pair with leads bent as received. Keep individual releases and pairs labelled separately. Stop if a lead catches at the lip.
2. Hold back the next release and advance the strip until the entire previous footprint, including its lead tips, clears the landing area. Stop before releasing again. If a body skids on the strip, use its observed travel to decide when the landing area is clear.
3. Inspect the stationary landing area after each release. An isolated footprint can enter the normal camera screen. Two touching bodies, a hidden tip, or a carried clump remains unpowered and goes to review. After any shift, take a fresh view. A connected silhouette can contain several components.
4. Record the releases, clear single presentations, grouped arrivals, snags and actual gap between nearest visible tips. This separates failure to meter one item upstream from loss of spacing on the strip. Establish performance on repeated bulk-fed transfers before specifying a motor or claiming automatic separation.

## Starting dimensions

The largest bounding-box diagonal among 22 before-frame regions in the December 6 replay was 28.1 mm. This figure includes projected leads and shadows and applies only to that spread. As a starting layout, mark release centres 40 mm apart. For two footprints each extending at most 14.1 mm either side of its placement centre along travel, with each centre landing within 2 mm of its mark, the minimum axial gap is 40 − 2 × 14.1 − 2 × 2 = 7.8 mm. This is a geometric example: the lip does not guarantee centre placement, and a hooked pair can arrive as one unit. Verify the actual footprints and landing scatter. Keep registration marks outside the camera's empty-reference working field.

## Short physical trial

Lay a matte paper strip on a flat table. Rest the smooth edge of a stiff card just over the strip. Keep the lip in the same position while the strip slides under it. A ruler beside the strip is sufficient for the first manual trial.

First ease a single bent resistor down the card onto the strip. Hold the card still, pull the strip 40 mm away from the lip, and stop. Check whether both lead tips cleared the landing area. Release a second resistor there. Record whether the first rode along, skidded, or caught at the lip, and whether the two parts ended up clear of one another.

### Five-resistor release result

The operator repeated the staggered, single-layer pile trial. Several resistors crossed together on some attempts and the whole remaining group slid almost immediately on others. There is no per-attempt log from which to estimate a single-release rate or determine whether the leads hooked. The observed group releases rule out relying on levelling the card after the first body crosses. No repeat of this tilt trial is needed.

Keep the strip as transport for settled parts. Move the one-at-a-time selection step to a stationary inspection area, where the camera can inspect a whole arrival before any pickup. Screen isolated bodies individually and take a fresh view after each lift. Keep crowded or unresolved material unpowered for review. The [stopped-strip bench design](group-handling.md) uses a pre-counted charge and a removable review catch. Its [group inspection replay](group-cycle.md) tracks one selected departure at a time. Bulk dosing and powered pickup still require development and physical testing. The original single-release strip checker now explicitly labels several distinct footprints in the landing area as a grouped arrival and returns review. Footprints can merge or fragment, so their number is not a verified part count.

## Optional camera measurement

Use the [setup drawing](strip-setup.svg) with the fixed [A4 camera target](tray-target.pdf) for measurement. The nominal release centre is (80, 70) mm. Pull the strip toward increasing Y, parallel to the long side of the sheet. Use an unmarked strip long enough that it continues to cover the observation window through the full stroke. Keep the four printed black discs visible and the shelf lip and camera in fixed positions. Keep upstream stock outside the observed strip window. For the first transfer, take four stills with hands withdrawn:

1. Empty shelf and empty strip in place.
2. First part stationary on the strip.
3. Strip advanced and stopped, **before** the next release.
4. Second release stationary, with the first footprint still in view.

Run from the project root, replacing the names with your four files. The top edges specify where the printed heading appears in each stored image. For already rectified 960 × 1200 PNGs, omit the top edges.

```sh
python3 tools/check-index.py inbox/empty.jpg inbox/first.jpg inbox/advanced.jpg inbox/second.jpg \
  --top-edges top top top top > inbox/index-report.json
```

The check compares each phase with the empty reference in a fixed 64 × 95 mm window. The landing rectangle runs from (60, 52) to (100, 88) mm. A first footprint must fit in the landing rectangle. Its entire visible outline must clear the downstream boundary after the index. The shape match checks at least 75% silhouette overlap after compensating for translation. After the second release, the first footprint must still match with no more than 1 mm of apparent centroid shift. The program reports observed travel and edge-to-edge axial gap. The default 4 mm gap is an experimental setting and can be changed with `--gap-mm`. Independent registration and inspection of fine lead tips are still required for physical tolerances.

Connected regions under nine pixels are ignored by segmentation. A detected island smaller than 1 mm², a clipped footprint, a broad scene change, evidence of two coloured bodies in one footprint, or a failed phase yields a review reason. Two spaced footprints cannot establish two single components: a closely stacked pair can look like one package. Verify body counts at the lip. The checker reads stopped-frame evidence and issues no actuator commands.

### Software verification

Two real resistor outlines from the earlier tray photo were placed on an empty reference in a synthetic sequence. Moving the first outline by exactly 40 mm in software produced a reported travel of 40 mm and a projected gap of 28 mm after the second release. In a separate replay, a 5 mm advance left the landing area occupied and the checker reported review. These replays check the interpretation of images. Paper friction, grouped arrivals and snag rates need the physical trial above.

## Single-resistor ramp observation

In the hand trial a resistor accelerated down the cardboard, cleared the lip without snagging, and slid approximately 30–40 mm forward on the stationary paper. After settling, it stayed in place relative to the moving paper. This supports separating the landing and indexing phases. It is one qualitative observation; the exact footprint end, landing scatter and strip travel were not measured.

The original drawing reserves 36 mm downstream of the lip. For repeat captures, inspect the reported first centroid and downstream extent relative to the lip, including the bent tips. These are final positions, not measurements of the sliding path. Before evaluating a batch, reserve a landing zone covering representative settling footprints plus a margin. For example, `--landing-end-y-mm 105` reserves 53 mm after the lip at Y 52. This is a trial setting. The checker requires the previous footprint to clear that whole zone before the next release. Keep the 40 mm strip advance separate from the distance travelled during landing. Upstream single-part release is still unverified.
