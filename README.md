# BenchSort

BenchSort is a local controller and simulator for a tabletop component sorter. Pour a shallow batch of compatible loose through-hole parts into the hopper. A shuttle presents one part to a pair of electrical contacts, the controller samples its response, and a rotating chute delivers it to a value-labeled box. A detector at each outlet confirms delivery.

The simulator runs immediately on a computer. The physical machine is a prototype design that needs fabrication, calibration, and bench testing.

For the photographed batch of bent breadboard parts, see the [mixed tray intake experiment and offline photo locator](mechanical/intake/mixed-tray.md).

Use [the three-photo replay](mechanical/intake/tray-trial.md) to register an empty/before/after sequence, find an isolated departure and inspect projected lead clearance.

Several bent-lead resistors slid down the trial ramp together. The [stopped-group workflow](mechanical/intake/group-cycle.md) screens a settled charge for one hand-inspectable part and keeps tangled or unknown material in a removable review catch. The [A4 card patterns](mechanical/intake/group-parts.pdf) and [assembly drawing](mechanical/intake/group-handling.svg) cover this unpowered bench prototype.

## Run a batch

### Docker development container

The isolated workspace lives in the Docker volume `benchsort_workspace` at `/workspace`. A second volume holds the container's Codex sessions and login. The Windows checkout contains the launcher and the original project snapshot. Later container edits persist in the workspace volume.

On this machine Docker Engine runs in Ubuntu under WSL 2. Run this in PowerShell to start the services and resume the transferred conversation. On first use, complete the device sign-in in your browser.

```powershell
wsl -d Ubuntu -u root --exec sh /mnt/c/electronic_classifier/container/manage.sh resume
```

Use `shell` in place of `resume` to edit files or run `npm test` and `npm run test:firmware` inside the container. To put a Windows file in `/workspace/inbox/`, use the following command and substitute its path. Reusing the same filename replaces the previous copy.

```powershell
wsl -d Ubuntu -u root --exec sh /mnt/c/electronic_classifier/container/manage.sh import "/mnt/c/Users/YOUR_NAME/Pictures/components.jpg"
```

The development container has no Windows bind mounts, Docker socket, USB passthrough or published ports. The firewall permits outbound public HTTP and HTTPS and local DNS resolution. It blocks incoming network connections and private network destinations. Public web requests can also upload data. For an internal dashboard check, start `npm start` in the container and request `http://127.0.0.1:5173/` from another container shell. The Docker administrator on the host controls both volumes. Removing the volumes deletes their contents.

### Run directly on the host

Use Node.js 20 or newer. From the project folder run

```sh
node server.js
```

Open [the local dashboard](http://127.0.0.1:5173/) and choose **Run batch**. In the default layout, the 20-part sample includes a 68 kΩ resistor with no assigned bin and a part with unstable contact. Use **Review only** to see why those parts were diverted. **Reset** replays the same batch. **Load mixed batch** makes a fresh one. Simulated and device counts are separate and last for the current page session.

The dashboard, models and tests use the Node and browser standard libraries. Everything runs locally. No package installation or API key is required.

## Build the physical sorter

The first feeder accepts **geometry-matched axial resistors and discharged, unpolarized axial capacitors**. Straight leads, body clearance and a common lead span let the same pocket and probe handle both types. Common radial capacitors need lead forming or a different feed and contact fixture. Electrical signatures alone cannot certify the identity of arbitrary components or detect every pair of tangled parts. Commission this machine with a known inventory.

Start with the [USB-only probe instructions](HARDWARE.md#test-the-probe-first) and [priced parts list](PROCUREMENT.md). The [probe check page](http://127.0.0.1:5173/probe.html) can measure a clipped axial or radial reference part, show the difference from a meter reading and save the raw results. This first check needs no motors or feeder.

The [hardware build guide](HARDWARE.md) covers the parts list, mechanical dimensions, pin-by-pin wiring, actuator setup, sensor checks, and calibration with reference parts. Open the [Uno sketch](firmware/electronic_sorter/electronic_sorter.ino) in Arduino IDE to upload it. After commissioning, close Serial Monitor and choose **Connect & start sorter** in the dashboard using desktop Chrome or Edge on localhost. Selecting the port and completing the handshake starts the feeder. [Web Serial documentation](https://developer.chrome.com/docs/capabilities/serial/)

Use the [machine layout](mechanical/layout/README.md) to align the [return hopper and belt lift](mechanical/hopper/README.md), [rotating selector](mechanical/selector/README.md) and seven outlets. Use the [full-scale feeder and probe templates](mechanical/intake/README.md) for the intake and the [printable trays, stations and chute outlet](mechanical/print/) for the bins. A parametric [CAD generator](mechanical/generate-bins.mjs) can produce an alternate layout and drilling coordinates.

| Boxes | Accepted values | Acceptance window |
|---|---|---|
| 1–3, resistors | 2.2 kΩ, 4.7 kΩ, 10 kΩ | ±5% of each nominal value |
| 4–6, capacitors | 100 nF, 1 µF, 4.7 µF | ±15% of each nominal value |
| 0, review | Unmatched values, inconclusive or inconsistent readings | Any measurement without a unique accepted destination |

These are binning windows around the **measured** value. The part's factory tolerance is unknown. A failed gate, selector, or exit confirmation stops the mechanism so an operator can clear it and reconcile the bins.

## How identification works

The Uno applies a step through 100 kΩ and measures the early, intermediate and final voltage. A resistor settles to a divider voltage. A capacitor charges over time. The Uno fits the capacitance from multiple points during the rise or checks the resistance with a second 10 kΩ source.

The host trains a five-nearest-neighbours model locally on 582 labeled synthetic reference traces across the two supported families. The model uses three voltage ratios, checks agreement among nearby examples, then compares the predicted family's response against the fitted value at the actual sample times. Weak matches go to review. A separate routing rule selects an eligible physical box. Synthetic tests exercise the software. Sorting accuracy and throughput on a built machine still require measurement.

The **Marking lookup** tool also decodes a typed marking. For example, `104` can mean a 100 kΩ resistor or a 100 nF capacitor. A character n-gram model ranks plausible interpretations when the marking gives it evidence. The physical sorter uses the electrical measurement.

## Integrate or extend

The feeder and test nest must fit the parts as received. For breadboard-formed resistors, the spacing between the two bent legs, their lengths and their tendency to hook together determine the intake design. Use the existing straight-lead drawings only for stock that meets their envelope. A bent-lead intake can use the same electrical classifier once its contacts reach both leads.

The shared [routing interface](lib/routing.js) also accepts an identified part number. A future through-hole IC station could use a package guide and a camera to read a manufacturer's marking, resolve it against a known catalog, and call the router as below. Ambiguous markings go to review. Reading a marking establishes a candidate identity; a functional check would need a socket, verified orientation and a test procedure for that part. The current feeder, probe firmware and dashboard configuration support the two passive families. The IC example is a software integration point for a future head.

```js
import { routeIdentification } from './lib/routing.js';

const identified = { type: 'op-amp', display: 'LM358P', partNumber: 'LM358P' };
const boxes = [{ id: 2, type: 'op-amp', partNumber: 'LM358P' }];
const decision = routeIdentification(identified, boxes);
// decision.binId is 2. Confirm the physical drop before increasing the box count.
```

The routing library is an ES module that works in Node and in a browser. This example represents a flat 10 kΩ resistor trace from a 10-bit ADC.

```js
import { routeMeasurement } from './lib/station.js';

const decision = routeMeasurement({
  quality: 'ok',
  resistanceOhms: 10000,
  capacitanceFarads: null,
  earlyRatio: 93 / 1023, midRatio: 93 / 1023, settledRatio: 93 / 1023,
  earlyUs: 300, midUs: 3000, settledUs: 48000
});
console.log(decision.binId, decision.display); // 3, 10 kΩ
```

- **Reassign a box.** Use the dashboard's box settings between batches to choose each component type, value and tolerance. Empty and relabel the physical boxes before starting another run. For integration, `configureBins(specs)` in [station.js](lib/station.js) validates and activates a six-box layout. The routing function also accepts a bin array as its second argument. ID 0 is reserved for review.
- **Add a measured family.** Extend the probe and [controller firmware](firmware/electronic_sorter/controller.cpp) with a measurement that distinguishes that family. Register its value field, operating range, acquisition time, predicted trace and formatter in [probe.js](lib/probe.js). Assign a bin and add known-good and reject fixtures to [the routing tests](test/station.test.js). A family requiring different excitation or additional features also needs a corresponding acquisition and model change.
- **Add a package shape.** The stopped-strip screen can describe a body and its visible leads independently of its electrical identity. For a future DIP op-amp module, add package and orientation recognition, a pickup tool that clears both pin rows, and marking-based identification against supported part numbers. Any powered test would also need a matching socket, a verified pinout and supply limits for that exact part. Unknown ICs currently go to review. [Package profiles](mechanical/intake/package-profiles.md)
- **Add marking formats.** Register the component's parsers, units and labeled examples in [components.js](lib/components.js). The standalone `classify(text, hint)` function and marking lookup discover registered types automatically.
- **Add physical boxes.** Expand the selector positions and exit sensor I/O in the firmware, extend the rack and bin map, and calibrate each new outlet. The supplied controller has seven physical outlets.

## Verify

```sh
node --test
```

The suite covers independent ADC fixtures for all six boxes, noisy and invalid measurements, bin boundaries, ambiguous markings, serial handshakes, duplicate and wrong exit events, and stopping during a drop. The build guide includes the separate acceptance checks for the assembled machine.

The prototype firmware compiled and linked for the ATmega328P with the Arduino AVR core and Servo library. Run the repeatable controller simulation with `npm run test:firmware` and a C++17 compiler. The runner detects the standard Windows MSYS2 UCRT64 compiler on this machine and otherwise uses `g++` on PATH. Set `CXX` to select another compiler. The scenarios cover isolated probe measurements, full sorting, a delayed feed, a stalled lift, selector error and a wrong exit.

In that integration check, the controller code ran against simulated ADC inputs, position switches, and beam detectors. The JavaScript classifier returned a route for each measurement. All six target values and the review case reached their expected virtual exits, and a wrong-exit pulse triggered a fault.

## Reproduce a release

The private repository tracks implementation history on `main`. Annotated `v*` tags identify tested prototype milestones. See the [release notes](CHANGELOG.md) for the included capabilities and outstanding physical checks. The `inbox/` directory, local login, pinned conversation and imported photos belong to the operator.

For a new installation, clone the repository, check out the desired tag, then run these commands from its root in a Linux or WSL shell with Docker Compose and Git available.

```sh
docker compose build
sh container/manage.sh seed
sh container/manage.sh shell
```

The seed command copies the committed snapshot into an empty Docker volume. It refuses to overwrite an existing workspace. The shell opens in `/workspace`. A development clone that needs to commit and push can instead use `git clone` inside a fresh volume with the operator's GitHub credentials. On the existing BenchSort machine the volume already contains that working repository.

For the full local verification run, install Node.js 20+, a C++17 compiler, Python 3 and ImageMagick 6 with `convert` and `identify`. The test suites use synthetic inputs and run without a GitHub runner, camera or controller.

```sh
npm test
npm run test:firmware
python3 -m unittest discover -s test -p 'test_*.py'
```

### Windows photo shortcut

Place `container/bsend.cmd` in the Windows folder containing the photos. With the existing Ubuntu WSL setup, it imports all JPG, JPEG and PNG files alongside it into the BenchSort inbox. Double-click it in File Explorer, or enter `.\bsend` from that folder in a Windows terminal. Files with the same names replace the previous inbox copies.

To install it from the running container to the existing forwarding folder, run this once from Windows:

```powershell
wsl -d Ubuntu -u root --cd /mnt/c/electronic_classifier --exec docker compose cp dev:/workspace/container/bsend.cmd /mnt/c/Users/YOUR_NAME/Desktop/forwarding/bsend.cmd
```
