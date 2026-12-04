# Bulk hopper and return lift

These drawings fit the [axial shuttle and probe nest](../intake/README.md). The part envelope is a 60 ±1 mm lead span, 0.5–1.0 mm wire, and a 7.5–11.5 mm diameter body up to 26.5 mm long. Install this feeder before setting the shuttle stops. The sheet geometry has been checked digitally. The angle, feed reliability and motor sizing to the load need bench validation.

Print these four sheets on A4 landscape at 100%, with fitting, headers and footers turned off. Verify the 50 mm scale bar and both sides of the 20 mm square between the centres of their lines. Correct printer scaling if the error exceeds 0.25 mm. All dimensions below are in millimetres. Cut solid outlines and fold only the labelled dashed bend lines. Other dashed lines are setup references.

| Sheet | Cut |
|---|---|
| [Orienting track](orienting-track.svg) | Two handed lead rails and two side guide strips |
| [Lift frame](lift-frame.svg) | Two side cheeks and one upper guard blank |
| [Bulk trays](bulk-trays.svg) | One inlet ramp and one lift-foot collector |
| [Transfer troughs](transfer-troughs.svg) | Two full return sections and one head transfer section |

Use smooth 0.8–1.2 mm aluminum or foldable plastic for the trays, 1 mm smooth aluminum for the rails, 3 mm aluminum or 6 mm plywood for the cheeks, and clear 2–3 mm polycarbonate for the guards. Deburr metal, turn sharp lip edges away from parts, and leave all seam and hardware heads flush in the part path.

## Set the frame

Use the top of the shuttle's fixed floor as Z0. X is across the leads. Y0 is the home pocket centre and +Y points toward the release window. Raise the intake deck enough to clear the lift foot, bulk trays and belt guard below it. The locations below are starting datums for slotted brackets. Space lift frame cheeks about 76–78 apart inside, confirm clearance with your actual belt and pulleys, and set the lift centre plane at X+112. Place the return trough on X0 so it passes beside the lift.

| Datum | X | Y | Z |
|---|---:|---:|---:|
| Rail pair at high end | 0 | −130 | 49.3 |
| Rail pair at shuttle lip | 0 | 0 | 14.5 |
| Lift head shaft centre | +112 | −155 | 82 |
| Lift foot shaft centre, at 65° and 220 centre distance | +112 | −248 | −117.4 |
| Collector floor exit near foot | +112 | −267 | About −110 |
| Return trough high end | 0 | −45 | 13 |
| Return trough low end | 0 | −292 | −73 |

1. Mount the cheeks parallel on spacers with the lift rising 65° toward +Y. Use two 36 mm drums with faces at least as wide as the 72 mm belt. Use a roughly 550 mm endless belt or make its final length to fit the drum centres and tension adjustment. With matched drums the nominal loop is about 553 mm. Fit full-width, rounded flexible cleats about 14 mm high at no more than 40 mm pitch. Keep the inside belt surface smooth. Make a short fixed loading apron that brings the collector to the pickup cleat path without rubbing the belt. Cover any remaining lead-sized gaps with a fixed baffle. Rotate the belt by hand through a full revolution and confirm the cleats clear both aprons and the sides.
2. Mount each 6 mm drum shaft in independent bearings on both cheeks. At the foot, use slidably mounted bearing plates on both sides and adjust them equally to tension and track the belt without skew. At the head, bolt the gearmotor to a separate bracket and use a flexible 3-to-6 mm shaft coupling. Keep all belt tension on the drum bearings. Guard the coupling, pulley wraps, return run and exposed cleats.
3. Use the shorter folded head trough to get parts from the +Y side of the lift head to the first 30 mm of the rails. Start with the head trough angled down about 18° and use a rounded guide under the head hood to catch the falling stock and turn it toward X0. Place the trough so its outlet sits about 5–8 above the lead-bearing rail surfaces and use a short rounded baffle to direct the drop, leaving the central gap open. Trim the trough at the dashed 120 mark only if it reaches with clearance. Where the parts ride over the head, fit the scoop and hood to the actual drums and cleats. Gauge at least 4 mm between the hood and the full moving cleat envelope, then verify the thickest part can clear the catch opening. The stock should fall off the belt into the trough without being swept round onto the return run.
4. Put the full return troughs under the rail gap. Overlap the two sections by about 18–19 so the downhill piece lies below the upstream one. The roughly 262 mm combined length gives about a 19° slope. Fold the walls up and use side brackets to keep fasteners out of the sliding floor. The return outlet discharges above the high-side bulk ramp. Verify the full 61 mm part length can pass along the trough, including across the joint.

## Fit the loading ramp and rail pair

1. Mount the bulk ramp so its floor drops toward +X from X−35 to X+75 at about 20°. Its 104 mm side-to-side floor runs approximately from Y−383 to Y−280. Mount the lift-foot collector opening to meet its low edge. The collector floor is 74 mm wide centred at X+112. Tilt it down about 8° toward +Y and transfer that same tilt to the bulk ramp along the seam. Use a flush strip to cross the seam and close the upstream ends with smooth sheet. The inlet ramp should catch the return outlet at X0, Y−292. Start with a shallow layer so the inlet can distribute stock across the conveyor.
2. Mount the lead rails at the listed datums and support each from outside the central gap. Use the slotted holes to set both bearing faces level across X. Recess screw heads or clamp from the outer edges so they cannot catch a lead. Mount the lead-tip guide faces at X±31.5. Set the exit gap initially to 32. Check the maximum 26.5 mm body with 59 mm leads at both sides of its lateral play and widen the exit gap as needed. The ends of both leads must keep bearing at every allowed position. Stiffen the rails with two independent angle supports. Leave space below the rails for falling stock and their optics.
3. Drop stock from the head transfer onto the 42 mm lead gap near the upper end of the rails. A lead spanning each side catches and rolls down to the shuttle. Pieces arriving lengthwise or with one end unsupported fall through the gap into the return trough and go back into the bulk ramp. Fit a soft brush over the rails about 60 mm from entry, across the taper into the 32 mm gap. Start with the straight bristle tips about 6.5 above the rail surfaces. The brush limits stacking and leaves dislodged parts over the return trough. Bring both rails to the same rounded lip at Y0 so an aligned part enters the home pocket. If skewed parts run over the lip, try two equal 0.6 mm removable rise shims at the line marked 124 on the rail sheet. The leading lead can pause at the shims while the other lead catches up. Keep or remove them based on the skew and jam checks below.
4. Mount the 5 V eccentric vibrator on a stiff overhead bar that ties the two upper rail supports together near Y−95. Keep the bar at least 16 above the rail surfaces and out of the landing path. Clamp the motor body and leave the eccentric weight free inside a separate fixed guard. Isolate that rail subframe with thin rubber mounts and limit movement with hard stops. Use a small overlapping fixed entry baffle to take up motion at the head. Reference the final rail lip to the fixed shuttle with measured clearance so vibration cannot push it into the slide. Bolt the belt lift and drive to the rigid main frame. Leave wires enough slack for movement.

## Connect the lift and sensors

- **D7 actuators.** Use two 5 V actuator branches controlled by the same Arduino D7 output. Give the vibrator and geared lift motor individual logic-level MOSFETs, gate resistors, pull-downs and flyback diodes. Use 36 mm drums and measure their actual speed with stock on the belt. The 60 rpm figure below is an example for calculating transit time. A compatible 6 V geared motor may be operated at 5 V if it starts the loaded belt and meets the measured feed speed. Size the actuator supply, switch, fuse and grounds for both motor stall currents plus the servo load. With D7 off, neither motor should move.
- **D13 stock beam.** Run it across the collector near Y−290, about 3 above the collector floor, just before the belt. Place it so incoming stock crosses the beam and a backed-up layer holds it blocked. Shield the receiver from ambient light. Keep the lens bodies outside the lead path.
- **Throat beam.** Use HC165 input A, across the rails 118 from entry, about 2.5 below the lead-bearing plane. Put the optics through or below the guide supports so the smallest body blocks their line. Feed the receiver lead along the outside of the moving supports and keep it out of the return.
- **Priming check.** Measure the lowest loaded belt speed with a marked cleat and compare `(220 mm + cleat pitch) ÷ speed in mm/s` with the firmware's maximum priming period. For example, 36 mm drums at 60 loaded rpm give about 113 mm/s and roughly 2.3 s including a 40 mm cleat gap. Use the actual measured speed and allow time for landing and reorientation. The firmware limits priming and faults on repeated unsuccessful feeds with stock detected. A return loop can still bridge if several leads lock across the rails. Clear that fault with power isolated and recheck the loaded geometry.

## Commissioning checks

- With power isolated, pass the longest and shortest parts through each clearance, including the cleats, transfer, return seam, rail taper, rail lip and home pocket. Feed several deliberately lengthwise or off-centre parts onto the wide gap and trace them back to the same bulk pool. Verify the return diverges from the lift drive and guards throughout.
- Start the guarded lift with a small known batch. Confirm the head transfer does not pinch a lead between the cleats and the hood. Observe what happens when two articles arrive crossed at the brush, and tune the head landing, brush and guides before increasing the load. A stubborn bridge may need clearing even with the return path available.
- Confirm each sensor changes state and that three unsuccessful feed attempts with stock detected raise a fault. A new component should enter the home pocket level and stay in the single-part opening through the shuttle stroke. After bench validation, find a fill level at which recirculated stock can enter freely and no leads bridge the hopper or brush.
