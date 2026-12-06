# Build the sorter

The Arduino Uno R3 controls the hopper, probe and seven-bin chute. The browser classifies each electrical measurement and tells the Uno where to send the part. The Uno moves one part at a time and reports a sorted part only after the selected bin detects it. The design and firmware are available here. The assembled mechanism, throughput and accuracy require bench validation.

For small breadboard resistors with curled leads and mixed radial packages, use the [mixed tray prototype plan](mechanical/intake/mixed-tray.md) before fabricating the straight-lead assembly below.

## Parts the first build accepts

Use loose, electrically isolated axial through-hole resistors and **unpolarized, discharged** axial capacitors with straight, clean leads. The fixture applies up to 5 V in either orientation, so use capacitors rated for at least 5 V. Keep polarized electrolytics, tantalums, charged or salvaged power capacitors, batteries and connected circuits out of the hopper. The discharge circuit removes the fixture's test charge.

The electrical screening range is approximately 1 kΩ to 1 MΩ and 47 nF to 10 µF for simple, low-leakage parts. The seven physical outputs start with the following assignments. The dashboard can reassign bins 1–6 between batches. Empty and relabel them to match the active layout.

| Bin ID | Label |
|---|---|
| 0 | Review |
| 1 | 2.2 kΩ |
| 2 | 4.7 kΩ |
| 3 | 10 kΩ |
| 4 | 100 nF |
| 5 | 1 µF |
| 6 | 4.7 µF |

Use one mechanical envelope per batch. For a starting set, select an axial resistor series with bodies about 8–9 mm in diameter, such as the straight-lead Yageo RSF300 size. The Vishay MKT1813 line has axial film options near the same diameter at 100 nF and 1 µF, and an 11.5 mm maximum diameter for its 63 V 4.7 µF part. For example, the data sheet gives 10.5 mm × 19 mm for the 630 V 100 nF body and 8.5 mm × 19 mm for the 100 V 1 µF body. Measure actual parts before making the pocket. Similar-looking part numbers can have different body sizes. The higher ratings in this example are for body size matching. [Yageo RSF data sheet](https://yageogroup.com/content/datasheet/asset/file/YAGEO-RSF_DATASHEET#page=3), [Vishay MKT1813 data sheet](https://www.vishay.com/docs/26013/mkt1813.pdf)

The rail and contact layout below uses one lead on either side of the body. Raw radial parts need their own orienting track and probe nest for two same-side leads. To pour a batch mixing axial and radial parts, first form their leads to a common fixture geometry and test that each body meets the same single-pocket fit. For axial stock, leave equal lead lengths or use a trimming jig to produce a common tip-to-tip span. Keep solder residue and sharp bends out of the track. Qualified loose parts can be poured together without touching each part during the run.

## Test the probe first

The [Stage 1 parts list](PROCUREMENT.md) is enough to try the electrical classifier with two clips on a breadboard. This works with axial or radial leads. Use the same discharged, unpolarized stock and voltage ratings described above.

1. With USB disconnected, put the MCP6002-I/P across the breadboard centre gap. Identify pin 1 from the package notch or dot. Connect pin 8 to Uno 5 V and pin 4 to GND. Place 100 nF directly between pins 8 and 4. Connect pin 5 to GND and pin 7 to pin 6 to terminate the unused amplifier.
2. Make a shared TEST row. Connect D4 through 10 kΩ, D5 through 100 kΩ, and D6 through 1 kΩ to that row. Connect TEST to op-amp pin 3. Tie pins 1 and 2 together and connect pin 1 through 100 Ω to A0. The two test clips go to TEST and GND. Keep both short. Leave the actuator supply disconnected.
3. Upload the [Uno sketch](firmware/electronic_sorter/electronic_sorter.ino). With the clips separated, use Serial Monitor at 115200 baud with newline, send `CAL OPEN`, record the reported zero and open counts, then close Serial Monitor. On the bench-only circuit D2 is pulled high internally, so the empty nest reads clear.
4. Open [Probe check](http://127.0.0.1:5173/probe.html) in desktop Chrome or Edge. Clip a known resistor, enter its independently measured reference value, and choose **Measure over USB**. The Uno discharges the probe before and after the reading. After the result arrives, repeat with an unpolarized capacitor. Each measurement opens and closes the selected USB port. Servo outputs stay detached on reset and throughout a probe-only session.
5. Repeat with the clips separated and shorted. Both cases should return a review reason. Reclip the same known parts several times to check contact repeatability. **Save readings** downloads the raw timed voltage ratios, reference values, fitted values and relative differences for later analysis. If a probe voltage fault occurs, keep actuator power off, disconnect USB and discharge and check the isolated part before handling it.

Replay an exported USB probe log against independent references with the [bench-evidence scorer](firmware/PROBE-EVALUATION.md).

## Materials

| Quantity | Item |
|---:|---|
| 1 | Arduino Uno R3 and USB data cable |
| 1 | MCP6002 dual rail-to-rail op-amp, preferably 8-pin PDIP for prototyping |
| 1 | SN74HC165 8-bit parallel-load shift register, 16-pin package |
| 1 each | 10 kΩ and 100 kΩ 0.1% series resistors, 1 kΩ discharge resistor and 100 Ω ADC isolation resistor |
| 1 each | 10 kΩ linear potentiometer for chute feedback, 100 kΩ feedback pull-down |
| 10 | 5 V through-beam emitters/receivers with active-low, open-collector receiver signals |
| 10 | 10 kΩ detector pull-ups |
| 3 each | Roller-lever microswitches and external 3.9 kΩ pull-ups for gate home, trap closed and clamp closed |
| 4 | FEETECH FS5106B positional servos, nominal calibration of 700–2300 µs across 180° |
| 1 each | 5 V vibration motor and Pololu 2371 geared lift motor operated from the 5 V actuator rail |
| 2 each | Logic-level N-channel MOSFET, 680 Ω gate resistor, 100 kΩ gate pull-down and flyback diode, one set per motor |
| 1 set | Switched and fused actuator supply, branch distribution and bulk capacitor |
| 2 or more | 100 nF bypass capacitors, one directly across each logic IC supply |
| 1 set | Guarded hopper, adjustable rails, one-part shuttle, spring-loaded probe mechanism, trapdoor, rotating chute, seven bins and mounting hardware |

Choose the actuator supply by adding the four servo stall-current ratings and both motor stall currents, then allow headroom. It often takes several amps. Use the Uno's USB 5 V rail for the measurement and logic circuitry if the measured total fits the available USB current. For example, ten 20 mA emitters use about 200 mA before receiver and board current. Keep the two positive rails separate. Join logic, motor and servo grounds at one common point, with separate return wires from the probe and the actuators. Size the actuator fuse, cutoff switch, wiring and connectors for the supply. Use a cover over the feeder and linkages. Switch off actuator power and unplug USB before putting hands into the machine. [Uno R3 documentation](https://docs.arduino.cc/hardware/uno-rev3/), [Example active-low beam detector wiring](https://learn.adafruit.com/ir-breakbeam-sensors)

## Hopper, clamp and chute

Use the [overall machine layout](mechanical/layout/README.md) to bring the hopper, probe and selector into one coordinate system. The [full-scale intake templates](mechanical/intake/README.md) give the rail spacing, shuttle travel, floor aperture and probe positions for the axial fixture. Check the printed scale against a ruler before cutting.

1. **Orient.** Build the [bulk hopper, cleated lift, rail track and return trough](mechanical/hopper/README.md). The guarded belt raises parts from the lower collector, and misplaced parts can fall through the screening gap into the return trough. Mount the vibrator on the isolated rail subframe. A part rides with one straight axial lead on each rail and the body hanging in the central slot. Add close side guides along the lead tips, plus an adjustable roof or brush at the lane entrance to sweep stacked parts back into the hopper. Start at about 15° slope and adjust by observing which parts bridge. Position the stock beam across the lift-foot collector and the throat beam just upstream of the shuttle as shown on the hopper drawings. Fill only a shallow layer until feeding is consistent.
2. **Meter.** Build a two-position sliding shuttle under the throat. At home the pocket accepts one component over a solid floor. A cover and the solid section of the shuttle close off the incoming queue before the filled pocket reaches the separate cutout over the nest. The floor cutout releases the whole part in the eject position. Dimension the pocket along the direction of travel so the largest body fits with clearance and two of the smallest bodies cannot fit. With body diameters measured from 7.5 to 11.5 mm, try a 13 mm pocket. As starting dimensions for bodies up to 26.5 mm long, use an approximately 29 mm central rail gap and 60 mm ±1 mm tip-to-tip span, with side walls roughly 63 mm apart. Leave clearance across the entire lead span at the release cutout. Cover the pocket so a second body cannot stack above the first. Spring-bias the mechanism toward home and adjust the home switch to engage before the servo reaches its mechanical limit.
3. **Probe.** Catch the released part on two insulated guides over the closed trapdoor. Use a V groove at each contact so it captures one lead. Press each lead against a separate spring contact with one insulated servo-driven yoke. Mount the contacts at fixed positions reached by the shortest qualified leads, outside the longest body. Put the nest beam through the body zone below the lead line, where the smallest body will hold it blocked. Adjust the clamp switch to engage only after both contacts compress. Test that opening the clamp leaves the part resting on the closed trap; the trap should release the part without the leads hooking on the probes.
4. **Route.** Use the [selector patterns and assembly dimensions](mechanical/selector/README.md) to build the supported, belt-driven chute from the trap to the bins. Fit its outlet cheeks and stationary catch guides. The servo drives the pivot. Use a linkage or pulley ratio that gives a 20° step between the seven outlet positions and couple the potentiometer directly to the chute pivot. Keep servo endpoints short of hard stops. Use the printable bin stations below to give the parts clearance around the outlet and a dedicated beam for each bin. Spring-bias the trap toward closed and mount its switch to confirm closure.

## Printable bin stations

The [print files](mechanical/print/) give each bin its own fixed station with a removable tray and two sensor posts. One common chute outlet moves above them. The 66 mm clear tangential opening accommodates the suggested 60 mm ±1 mm lead span. The seven station fronts sit on a 320 mm radius arc with 20° steps. The model leaves at least 8.2 mm between neighboring station envelopes with sensor heads projecting up to 10 mm outside the posts.

| Model | Quantity | Default print dimensions |
|---|---:|---|
| [Bin station](mechanical/print/bin-station.stl) | 7 | 86.6 × 104 × 69 mm |
| [Removable tray](mechanical/print/review-and-value-bin.stl) | 7 | 71.2 × 97 × 38 mm |
| [Chute outlet](mechanical/print/chute-outlet.stl) | 1 | 71.2 × 30.2 × 25 mm |

1. Import the STLs in millimeters, with each flat base on the print bed. An individual 104 × 87 mm bed area is enough for the largest footprint if you turn it 90°. Allow space for any brim. Check the sensor apertures and tie slots for bridging in the slicer, and clear them after printing. Print one station and one tray first. The tray should lift about 4 mm over the stop and then slide away from the pivot.
2. Use [the drill layout](mechanical/print/drill-layout-mm.csv) to place the stations on a flat board. Set the origin at the chute pivot, +Y toward the central bin (ID 3) and +X toward bins 4–6. Orient all station fronts toward the pivot. Drill the four M3 mounting holes per station and use button-head screws that sit below the tray. Label the trays with their bin IDs and values.
3. Center the transmitter and receiver across the 8 mm square apertures on each station. Secure the heads on the outside of the posts with ties up to 2.5 mm wide through the upper or lower slots, clear of the optical axis. Keep the beam tails and connectors clear of the adjacent station and the rotating chute. The default beam line is 18 mm behind the station front, at 55 mm above the mounting board.
4. Attach the printed outlet by its four flange holes to the end of the rotating chute. Keep its long opening tangential to the arc and its center above the beam. At the default dimensions, start with the outlet bottom 73 mm above the board. The 13 mm radial dimension constrains the part near the beam while the original 66 mm tangential opening takes two tapered cheeks for a 63.5 mm clear width. Fit the 71 mm stationary catch mouth described in the selector instructions. Run each size through each station to check that the body breaks the right beam once. Adjust position and chute slope if parts miss the beam, bounce or lodge in the outlet.

To adjust the radius, tray or sensor clearance, run the dependency-free [CAD generator](mechanical/generate-bins.mjs) with Node.js. Its default files are included, and `--help` lists the available parameters. It checks mesh closure, part footprint and the minimum 5 mm separation between station envelopes before writing the STLs and layout coordinates. The printed fit and drop path require bench validation.

```powershell
node mechanical/generate-bins.mjs mechanical/custom --inner-radius 340 --bin-span 68 --bed-width 150 --bed-depth 150
```

## Wiring

| Uno | Connection |
|---|---|
| D0, D1 | Reserved for USB serial |
| D2 | Nest beam receiver, low when blocked |
| D3 | SN74HC165 SH/LD, pin 1 |
| D4 | 10 kΩ resistor to TEST |
| D5 | 100 kΩ resistor to TEST |
| D6 | 1 kΩ resistor to TEST |
| D7 | Two MOSFET gates, each through its own 680 Ω resistor, with a 100 kΩ pull-down at each gate |
| D8 | SN74HC165 CLK, pin 2 |
| D9 | Shuttle servo signal |
| D10 | Clamp servo signal |
| D11 | Trapdoor servo signal |
| D12 | Chute servo signal |
| D13 | Lower hopper stock beam, low when blocked |
| A0 | Buffered TEST voltage through 100 Ω |
| A1 | Chute potentiometer wiper with 100 kΩ to ground, pot ends to logic 5 V and ground |
| A2 | Gate home switch, normally open contact to ground |
| A3 | Trap closed switch, normally open contact to ground |
| A4 | Clamp closed switch, normally open contact to ground |
| A5 | SN74HC165 non-inverted QH, pin 9 |

Wire one DUT contact to TEST and the other to logic ground. Keep TEST short, clean and clear of motor wiring. On the MCP6002, connect TEST to pin 3, connect pin 1 back to pin 2, and feed A0 through 100 Ω from pin 1. Pin 8 is logic 5 V and pin 4 is ground. On the unused amplifier connect pin 5 to ground and pin 7 to pin 6. The ADC uses the Uno's normal supply reference. [MCP6002 data sheet and pinout](https://www.microchip.com/en-us/product/MCP6002)

On the SN74HC165, connect pin 16 to logic 5 V, and pins 8, 10 and 15 to ground. Leave pin 7 unused. Each receiver signal gets a 10 kΩ pull-up to logic 5 V. Use these parallel inputs. [SN74HC165 data sheet](https://www.ti.com/lit/ds/symlink/sn74hc165.pdf)

| Input | IC pin | Receiver |
|---|---:|---|
| A | 11 | Throat |
| B | 12 | Bin 0 |
| C | 13 | Bin 1 |
| D | 14 | Bin 2 |
| E | 3 | Bin 3 |
| F | 4 | Bin 4 |
| G | 5 | Bin 5 |
| H | 6 | Bin 6 |

Give each motor a fused positive feed from actuator 5 V and connect its negative wire to its own MOSFET drain. Connect each source to common ground. Put one flyback diode across each motor with its cathode at actuator 5 V. Use an external 3.9 kΩ pull-up to logic 5 V at each of A2, A3 and A4. Add bulk decoupling near the servo connectors and a 100 nF bypass at each logic chip.

## Upload and calibrate

Open [electronic_sorter.ino](firmware/electronic_sorter/electronic_sorter.ino) in Arduino IDE, install the Arduino AVR Boards core and the Arduino Servo library if needed, select **Arduino Uno**, then upload. Arduino CLI can compile the same sketch with `arduino-cli compile --fqbn arduino:avr:uno firmware/electronic_sorter`. [Arduino CLI compile reference](https://docs.arduino.cc/arduino-cli/commands-reference/arduino-cli_compile)

1. Leave servo horns off for the first commanded motion. The controller leaves servos detached until a run or a calibration move is requested. In an empty guarded fixture, the idle command `CAL PARK` sets the gate home, clamp open, trap closed and chute to bin 0 without starting the feeder. Align and reconnect linkages with actuator power off. Open Serial Monitor at 115200 baud with newline enabled. The Uno sends a `ready` event after boot. Use `CAL STATUS` while stopped to see the probe and chute ADC readings, the switch states and the beam states. Interrupt each bin beam individually and confirm `exitMask` becomes `1 << binId`. After parking the empty fixture, gate and trap should show 1, clamp should show 0, and all beams should show clear.
2. With the nest empty, send `CAL OPEN`. Record `fineOpenAdc` and `coarseOpenAdc` and enter them as `FINE_OPEN_ADC` and `COARSE_OPEN_ADC` in [controller.cpp](firmware/electronic_sorter/controller.cpp). Check that open reads near the upper ADC rail and `zeroAdc` is at most 8. With power off, measure the series resistors before wiring them in, or lift one leg to measure them. Set `FINE_OHMS` and `COARSE_OHMS` to those measured values.
3. Use an uncoupled servo to verify the pulse range first. The FS5106B default maps 700–2300 µs to 0–180°. Adjust the seven `BIN_ANGLES` so the chute centers on each outlet. After uploading, send `CAL BIN 0` through `CAL BIN 6` individually and use `CAL STATUS` after the motion settles to record each `positionAdc`. Put those counts into `BIN_POSITION_ADC`, in bin order. Recheck from both approach directions to measure backlash. The controller requires feedback to stay within one ADC count for 150 ms after moving and rechecks the position immediately before opening the trap. Use the measured ADC slope at each station to convert one count into millimetres of outlet displacement. Verify no more than 2 mm tangential error from both approach directions, including backlash and ADC uncertainty. Fix the linkage or feedback resolution if it cannot meet the physical catch clearance.
4. Run known standards one at a time. Compare measured 2.2 kΩ, 4.7 kΩ and 10 kΩ parts with a meter, and the 100 nF, 1 µF and 4.7 µF parts with an LCR meter or a characterized standard. If the capacitance error is a repeatable scale error across the range, multiply `CAP_SCALE` by reference capacitance divided by reported capacitance. Poor consistency points to contact, supply noise or capacitor leakage. Recheck the standards after any change. Keep calibration margins for part value tolerances and for capacitance changing with voltage.
5. Test with one part of every intended geometry, then a small known mixed batch, then the intended hopper fill. Confirm every chute map and look for catches, two-part feeds, holds and missed exit pulses. During commissioning deliberately block an exit, prevent the shuttle from completing a feed, and disconnect the host while the nest is occupied. Verify the controller stops and preserves the unconfirmed part count. Close Serial Monitor before connecting the browser to the COM port.

## Measurement and controller behavior

The inactive sources are high impedance. The Uno discharges TEST through 1 kΩ, waits at least 150 ms, checks that the ADC is low and then drives D5 through 100 kΩ. The initial current into a short is about 50 µA for the coarse source or 0.5 mA for the fine source. Discharging a part at 5 V starts at about 5 mA. The op-amp buffers the 10-bit ADC.

A resistor gives a flat trace at `V/Vopen = R/(R + Rseries)`. The firmware checks it with a second 10 kΩ step and uses the better-resolved range. A capacitor gives a rising trace described by `V/Vopen = 1 - exp(-t/(Rseries*C))`. The firmware estimates capacitance at multiple points on the rise and accepts a consistent fit once the trace reaches about 98.5% of the open voltage. Typical charge-step lengths on the sampling schedule are 48 ms for a stable resistor, 48 ms for 100 nF, 768 ms for 1 µF and 3 s for 4.7 µF. The largest supported capacitances can use 5.5 s. Feed, discharge, release and actuator settling add several seconds per part. Open or short probes, unstable traces and unsupported values go to review if the part can be safely released.

The Uno discharges again before allowing a route. It retains the part on a host timeout or bad position, allows up to six seconds of lift priming per attempt, allows 300 ms of pocket fill after a throat detection, reports a feed fault after three unsuccessful attempts with stock detected, and reports a drop fault if the expected bin never confirms or another exit fires. The protocol is 115200 baud, newline-delimited ASCII commands and JSON events. `HELLO` requests `ready` while idle. The `probeCheck` capability advertises `CAL MEASURE`, which returns one discharged `probeMeasurement` and goes idle. That command has no routing phase. `START` starts the sequencer. Send `PING` every 2–3 seconds during a run. Lack of a heartbeat for 15 seconds stops feeding. The Uno publishes `measurement` with the part ID, value estimates, quality and 100 kΩ trace ratios at about 300 µs, 3000 µs and the end of the trace. It includes the actual ADC capture times. Send `ROUTE <id> <binId>` within eight seconds. Only bin 0 is permitted for a controller review result. A matching `sorted` event follows confirmation from the requested bin detector. `STOP` parks the mechanism. If the trap has already opened, the Uno finishes checking that release before reporting `stopped`.

If a fault leaves a part in the nest, trap or chute, isolate actuator power and unplug USB, clear the mechanism, and reconcile that part with the physical bins before restarting. The controller does not count a faulted release it could not verify.
