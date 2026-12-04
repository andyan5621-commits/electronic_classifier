# Full-machine layout

Use the [top and side assembly views](assembly.svg) to lay out the base and supports. The drawing is a scaled overview for assembly. Transfer individual cuts from the [hopper](../hopper/README.md), [intake](../intake/README.md) and [selector](../selector/README.md) sheets. Use the original [bin drill coordinates](../print/drill-layout-mm.csv) for the station holes. All dimensions below are in millimetres.

## Set one origin

Mark **P** at the selector shaft centre on the **top** of the base. X is across the leads, +Y points toward bin 3, and Z is above the base. The following datums reconcile the part drawings.

| Feature | X | Y | Z |
|---|---:|---:|---:|
| Selector shaft and station-board origin P | 0 | 0 | 0 at board top |
| Intake origin I, shuttle home centre | 0 | −30 | 336 at fixed floor top |
| Shuttle release window, intake Y+30 | 0 | 0 | 336 at fixed floor top |
| Nest centre and closed lead line | 0 | 0 | 310 |
| Trap centre, top when closed | 0 | 0 | 303 |
| Trap hinge axis | Across X | +15 | 301.5 nominal |
| Rail high end | 0 | −160 | 385.3 |
| Rail lip above home pocket | 0 | −30 | 350.5 |
| Lift head shaft | +112 | −185 | 418 |
| Lift foot shaft | +112 | −278 | 218.6 |
| Return high end | 0 | −75 | 349 |
| Return low end | 0 | −322 | 263 |
| Collector floor exit | +112 | −297 | About 226 |

For intake or hopper coordinates, keep X, subtract 30 from Y and add 336 to Z to transfer them onto the base. The nest Y0 is already aligned with P. For the arm and rotating bin coordinates, take a clockwise heading \(\theta\) from +Y. Rotate local \((x,y)\) to \((x\cos\theta+y\sin\theta,\ -x\sin\theta+y\cos\theta)\) on the base. Bin 0 is −60°, bin 3 is 0° and bin 6 is +60°. Station fronts are at radius 320, with beam centres and the outlet path at radius 338.

## Base, supports and service space

1. Start with a flat, braced **840 × 890** base, X−420 to X+420 and Y−440 to Y+450. The outer station corners reach about X±389. Put P on the centreline, 440 forward of the rear edge. Mark the station arc and drill their four-hole patterns from the CSV. Use stiff sheet stock, such as 18–21 mm plywood on a frame, or joined rigid panels with a common flat mounting plane. Shim any step at the joint. The guard should fit within those bounds, with room for its cable bends and hinges.
2. Leave a working area of about **1000 × 1150** around the machine, X±500 and Y−560 to Y+590. Withdraw each tray radially after lifting it about 4 above the stop. Leave at least 110 of unobstructed pull travel beyond each seated tray, plus hand access. Leave space behind the hopper to pour into the bulk ramp and open the fixed guard for cleaning with power isolated. Use a removable or hinged clear front guard so it can clear the tray paths when open. Provide access to the actuator cutoff without reaching past a guard.
3. Use a rear gantry to carry the intake and shuttle. Starting upright centres are X±85, Y−118, with stock up to 30 square. Keep any adjacent posts and lower gussets at Y−103 or farther rearward. Cantilever the intake deck from the gantry to the fixed floor at Z336. Keep fixed braces, wiring and drive links above Z296 wherever they enter the receiver's plan area. The trap plate is the intended exception. Keep its sides and screw heads inside the checked trap envelope. Drive its hinge from outside the drop path using a crank that stays high through the stroke. Put the hopper/lift supports on the rear part of the frame, away from the rotating arm.
4. Build the selector bearing bridge low and narrow. A starting arrangement is two 20-square uprights at X0, Y±30 with tabs to the 48-square bearing carriers at Z112 and Z190. Keep upper fixed plates, tabs and screw heads within radius 48 and at or below Z198. Keep the arm's under-floor hardware no more than 22 below its floor in that radius. In plan the bridge posts start at \(|Y|=20\), leaving space for the pulley/belt near Z143. Keep a corridor X−88 to X+18, \(|Y|\le18\), Z133–153 for the drive hardware. Check the actual pulley, adapter and belt flex before drilling the mounts. Use low gussets outside the coupling envelope and support the pivot in both bearings. Keep the servo, pot and cable clamps off the load path.
5. Fence the selector's moving zone, including the receiver, arm and outlet. The nominal head corners reach roughly radius 362. Allow radius 370 for the moving assembly and use independent ±62° to ±63° stops. Mount stationary guard posts outside the swept volume or above it with clearance. Leave the actual trap drop, optical paths and tray service path open. Check the loaded arm height, not just the unloaded geometry. Size the upper hopper cover to the actual motor and head guide. Z485 is a starting height for the upper guard. Cut and drill the support stock, guard, flexible links, head hood, motor brackets and gussets to the purchased hardware and fit checks.

## Gauge the interfaces

| Interface | Nominal check | What to verify on the machine |
|---|---|---|
| Shuttle release to receiver | Release shares P in plan. Lead line Z310, trap top Z303. Receiver floor Z243.9 at P. | Galvanically isolated probes and trap swing clear. Test the fall at both extreme angles and between bins. |
| Open trap to moving floor/walls | Trap hardware within R45 and down to about Z270. Highest floor within R45 is about Z260.4. The inside receiver walls start at least 50 from P. | Use a clearance gauge through both stops with the trap open. Allow for fastener heads and trap sag. Aim for at least 5 between all hard parts. |
| Bearing bridge to moving arm | Floor ≥226.4 within R48. With underside depth ≤22 and bridge top ≤198, nominal gap is ≥6.4. | Gauge at least 5 through the full sweep and stops. Reduce protrusions or remount supports if it closes up. |
| Hopper/return to selector | Main lift sits beside the return. The return's nearest end to P is Y−75/Z349. The bare selector floor can reach rearward about 74.4. Allow up to 80 rearward and Z290 in that region for its walls and fasteners. | Leave at least 10 between the return, belt lift and their fixed guards. Keep rails and return supports out of the receiver sweep. Any leg forward of Y−103 needs its own clearance check. |
| Chute outlet to stationary catch | Outlet lower edge Z73, catch top Z69. Beam Z55 between guide bottoms/tops. | Check the 4 nominal gap, including clips and screw heads, through every transit and with the working load. Keep tangential centring error ≤2 at R338 and the optics clear. |

Before fitting fixed guards and with power isolated, swing the arm with the trap open through both stops. Test a rigid dummy spanning the largest part size, then actual qualified parts. Stack-up, friction, deflection, cleat clearance and repeatable part orientation depend on the fabricated unit. Use the staged tests in each module guide to establish them.
