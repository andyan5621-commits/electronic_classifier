# Rotating chute selector

This build connects the fixed [probe nest](../intake/README.md) to the seven [printed bin stations](../print/). Dimensions are in millimetres. Use the existing [station drill map](../print/drill-layout-mm.csv) and [printed outlet](../print/chute-outlet.stl). The orienter and catch guides need bench qualification with the parts you intend to run.

## Patterns and printed pieces

Print [transport-floor.svg](transport-floor.svg) and [orienter-and-mounts.svg](orienter-and-mounts.svg) at actual size on A4 landscape. Disable page fitting. Check the 50 mm span and both sides of the 20 mm square within 0.25 before transferring the solid cut lines. Support and drill patterns show the reusable bearing and outlet interfaces. Transfer other mounting holes from the hardware while it is aligned and clamped.

| Piece | Quantity | Starting material or print setup |
|---|---:|---|
| Floor panels A and B, walls and cover | 1 set | Smooth 0.8–1.2 PETG or sealed stiff sheet. Support the full length from underneath. A clear removable cover makes sticking parts visible. |
| Orienter faces and outlet seat | 1 set | Smooth 1–1.5 PETG or aluminum. Join the four faces on their outsides and deburr every edge. |
| [Outlet cheek](outlet-cheek.stl) | 2 | PETG, broad back flat on the print bed. Fettle off the brim and smooth the tapered edge. |
| [Upper station catch guide](station-catch-upper.stl) | 7 | PETG, wide open face up. Use two perimeter lines on the 0.8 walls. |
| [Lower station catch guide](station-catch-lower.stl) | 7 | PETG, wide open face up. Use two perimeter lines on the 0.8 walls. |
| Pivot and drive | 1 set | Straight 8 mm steel shaft, two 608 bearings, two pairs of keeper plates, 8 mm shaft collars, two 40-tooth GT2 pulleys, 220 mm closed 2 mm-pitch belt, servo bracket and 10 kΩ linear potentiometer with flexible shaft coupling. |

The guide meshes regenerate with `node mechanical/selector/generate-guides.mjs`. Import the STL files as millimetres.

## Fixed datums and vertical stack

Set the station board origin at the vertical shaft. With the arm at bin 3, positive Y runs along its centre outward and positive X is toward bins 4–6. On the arm, these axes rotate with the chute. All listed Z heights reference the top face of the station board. The arm needs ±60° of indexed travel at 20° steps, with space for stops outside those positions. A starting board area runs from X−385 to X+385 and from Y−85 to Y+445. Allow additional room for the guard and for withdrawing the trays.

| Feature | Location at bin 3 |
|---|---|
| Fixed trap centre | X0, Y0, leads at nominal Z310 in the closed probe nest |
| Floor at receiver entry | Y−55, Z264 |
| Floor at pivot | Y0, Z243.9 |
| Floor panel joint | Y+115, Z202 |
| Floor end and orienter inboard top | Y+285, Z140 |
| Orienter outboard top | Y+360, Z140 |
| Orienter bottom | Centre Y+338, Z98 |
| Printed outlet | Centre Y+338, top Z98 and bottom Z73 |
| Upper station guide | Centre Y+338, top Z69 and bottom Z58 |
| Station beam | Y+338, Z55, across X |
| Lower station guide | Centre Y+338, top Z50 and bottom Z42 |

On each station, the beam and catch guide centres sit 18 behind the front. Transfer the mounting dimensions using the station's own facing direction. The guide heights leave 4 nominal clearance under the moving outlet and 8 for the optical path between the two stationary guides. Keep pole mounts, wire tails, guards and rotating hardware out of the open fall path.

## Assemble the rotating arm

1. Make a rigid fixed bridge with two horizontal bearing carriers centred at X0, Y0. Start with bearing centres near Z112 and Z190. Cut the Ø22 bores to fit the actual bearings and use the Ø10 keeper bores to leave clearance around the inner races. Fasten the carriers through the four Ø4.5 holes. Align them on the shaft before tightening, then retain the shaft axially with collars bearing against the inner races. Keep the highest shaft hardware below the receiving floor. Use a rigid arm cradle and bolt a braced backbone, such as a 20 ×20 aluminum tube, to a hub clamped to the shaft. Check that the bearings carry the arm without relying on the servo or potentiometer for support.
2. Set the substrate or backbone slope from the table. The two floor panels each develop to 180.95 and descend 62 over a 170 horizontal projection. Butt the floor joint over a backer. Attach the 22-high side strips to exterior angles and fit a removable lid from Y+65 onward. Keep the back and wide sides of the receiver enclosed, with the top open under the fixed trap. The sidewalls stay outside the trap's swept plan envelope and the sloped floor stays below it. Mount an outer guard over the entire rotating area and shield the fixed drop from the trap.
3. Use a Pololu FS5106B positional servo or equivalent with its output axis vertical. Mount the matching drive pulley to its supplied horn through a rigid adapter. Put the shaft and servo pulley pitch planes near Z143 and start with the servo axis at X−70, Y0. A 220 mm GT2 belt with equal 40-tooth pulleys has 70 mm nominal centre spacing. Slot the servo mount along X so the belt can be fitted and moderately tensioned. Add adjustable independent stops around ±62° to ±63° and cover the belt. Centre the drive and potentiometer at bin 3 before setting angles. The nominal selector uses 1:1 motion. Determine and limit the actual servo swing using unloaded pulses before connecting its horn. The observed FS5106B span of roughly 700–2300 µs is a tuning range for that model. Keep operating positions clear of end stops. Check that the bin 4 command from centre moves the outlet toward +X. [FS5106B specifications](https://www.pololu.com/product/3425)
4. Couple the 10 kΩ linear potentiometer coaxially to the bottom of the shaft with a short flexible coupling and a fixed slotted bracket. Select the coupling bores to match the shaft and pot. Leave radial and axial float as the coupler permits. Keep ±63° inside the pot's usable electrical and mechanical travel and put the wiper near midscale at bin 3. Use a fixed strain relief. Route A1 and the potentiometer reference wires clear of the actuator leads.
5. Assemble the orienter with its top 74 ×75, bottom 66 ×13 and vertical depth 42. Install the two side faces mirrored, with the bottom offset 15.5 outward from the top centre. The longer inboard panel is continuous from the main floor into the orienter; the steep outboard face redirects far tips down the outlet. Fit a clear cover over the top of the head, keeping it high enough for parts to turn inside. Set the bottom on the upright printed outlet with interior faces flush and no ledges. Connect it to the backbone using vertical outriggers beyond the outside edges and two flange straps from the drawing. Keep screw heads and straps at Z73 or higher and check passage over the station posts through the full sweep.
6. Temporarily tape a cheek to each end wall inside the outlet. Mount their long taper at the top. With 0.15-thick removable transfer film per cheek, the lower part of the outlet is 63.5 clear across X. File or shim to keep the throat parallel and between 63.3 and 63.8 clear. Neither cheek nor an adhesive edge may protrude below the outlet, stand proud at the top, or snag a lead. If your print runs tight, fit the cheeks with a flat gauge before installing them. A 61 span needs room to turn and slide without springing the leads against the walls.

## Fit the stationary catches

1. Place an upper guide between each pair of sensor posts, centred on its beam and level at Z58–69. The 72.6 outer width leaves 0.5 clear per side between the nominal 73.6 post gap. Hold each side with a measured thin removable pad or side clip that fits that gap without bowing the guide. Keep fasteners, clips and pads above the optical opening and outside the arm sweep. Check the clear width after mounting.
2. Set a lower flare on the cup rim at Z42, under each upper guide. Its bottom opening is 66 ×20 and lines up with the tray's 66 clear width. Use thin removable adhesive under the tangential sides or fit removable clips outside the fall path. The upper mouth is 71 ×22 at Z50 and remains below the beam. Take the flare out with the tray if the rim geometry requires it.
3. Look through each beam aperture and make sure there is a direct line from transmitter to receiver at Z55. Leave the eight millimetre vertical gap between guides open and check that all empty receivers read clear before a drop test. The upper guide's 16-to-14 radial taper arrests outward drift before this gap. At nominal widths, the difference between the 71 catch mouth and the 63.5 cheeked outlet leaves 3.75 per side for the combined centring error, manufacturing tolerances and drift. Aim for no more than 2 tangential centre error at the outlet, from either approach, to retain margin. At radius 338 this is about 0.34°. Calibrate using real feedback and measured physical capture. Adjust the arm, guides or drive if repeatability exceeds the clearance budget.

## Commission the path at both extremes

- With the actuators isolated, swing an empty chute over all stations and through both stops. Use a gauge for the moving outlet to fixed catch clearance, including the strap, clips and screw heads. Open the trap and then swing the chute through both extreme orientations to check clearance. Keep the fixed trap sweep inside a 45 radius from the pivot. With the stated heights the floor beneath a 45 radius is at most Z260.4 and the underside of a 30-long fully open trap starts near Z270, leaving about 9.6 nominal clearance at the closest conservative envelope.
- First drop individual qualified parts through a disconnected, hand-indexed arm at −60°, 0° and +60°. At either extreme, a horizontal 61 span along fixed X projects 26.4 to either side in the chute's radial direction. In the 100-wide receiver, a release whose centre remains within 12 of X0, Y0 clears the entrance from Y−55 to Y+40, including its rotated ends. Observe the actual release centre, bounce and tip path. The chute runs 74 wide into the orienter to let yawed parts turn before the slit.
- Check the largest body at pitched and yawed attitudes before loading a batch. For an 11.5 ×26.5 body the projected radial width is about 12.4 at 2° yaw on a level part. The 13 radial outlet requires nearly tangential alignment or enough pitch for the part to fall through without bridging. Watch the clear head and confirm the downstream tip leads the turn. Smooth or adjust the orienter if a lead catches an inside joint, a part hangs diagonally, or a body repeatedly reaches the throat at too large an angle. Fit the roof and guards during powered operation.
- With an empty tray at each station, centre the outlet to the upper guide from both directions, read back its calibrated position, and measure the tangential error. Check that radial position still follows R338. Hand-feed at least ten releases each with the shortest, longest, smallest-diameter and largest-diameter allowed parts at both extreme angles. Then do at least ten mixed powered releases per station with the guard fitted. Confirm each falls into the selected cup, interrupts only the selected beam once, and leaves the path empty. Rerun a station after any guide or feedback change. Qualify the envelope on this fixture before adding hopper stock.
