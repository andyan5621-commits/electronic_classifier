import { classify, listComponents } from "/lib/classifier.js";
import { decimalPattern } from "/lib/engineering.js";
import { BINS, DEFAULT_BINS, configureBins, connectSorter, routeMeasurement, sampleBatch } from "/lib/station.js";

const element = (id) => document.getElementById(id);
const binsById = new Map();
const number = new Intl.NumberFormat("en", { maximumFractionDigits: 2 });
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const binElements = new Map();

function makeView() {
  return { entries: [], counts: new Map(), pending: null };
}

let simulation = makeView();
let device = makeView();
let batch = [];
let timer;
let simulationStatus = "ready";
let mode = "simulation";
let link = null;
let connecting = false;
let disconnecting = false;
let deviceFault = false;
let reviewOnly = false;
let renderedView;
let renderedCount = 0;
let renderedReview = false;

function node(tag, className, value) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (value !== undefined) item.textContent = value;
  return item;
}

function buildBins() {
  const container = element("bins");
  const bins = [...BINS].sort((a, b) => (a.id === 0) - (b.id === 0) || a.id - b.id);
  container.replaceChildren();
  binElements.clear();
  binsById.clear();
  for (const bin of bins) {
    binsById.set(bin.id, bin);
    const isReview = bin.id === 0;
    const card = node("div", isReview ? "bin bin-review" : "bin");
    card.dataset.type = bin.type;
    const count = node("span", "bin-count", "0");
    if (isReview) {
      const details = node("div");
      details.append(
        node("div", "bin-value", bin.label),
        node("div", "bin-type", "Unresolved or outside bin tolerance")
      );
      card.append(details, count);
    } else {
      const row = node("div", "bin-top");
      row.append(node("span", "bin-id", "Bin " + bin.id), count);
      card.append(row, node("div", "bin-value", bin.display), node("div", "bin-type", titleCase(bin.type)));
    }
    container.append(card);
    binElements.set(bin.id, { card, count });
  }
}

function titleCase(value) {
  return value ? value[0].toUpperCase() + value.slice(1) : "";
}

function scaled(value, scales) {
  const scale = scales.find(([factor]) => Math.abs(value) >= factor) ?? scales.at(-1);
  return number.format(value / scale[0]) + " " + scale[1];
}

const resistanceScales = [[1e6, "MΩ"], [1e3, "kΩ"], [1, "Ω"], [1e-3, "mΩ"]];
const capacitanceScales = [[1e-3, "mF"], [1e-6, "µF"], [1e-9, "nF"], [1e-12, "pF"]];

function measurementText(measurement) {
  const ratios = [measurement.earlyRatio, measurement.midRatio, measurement.settledRatio];
  if (ratios.every(Number.isFinite)) {
    return "ADC " + ratios.map((ratio) => number.format(100 * ratio) + "%").join(" → ");
  }
  const values = [];
  if (Number.isFinite(measurement.resistanceOhms)) {
    values.push(scaled(measurement.resistanceOhms, resistanceScales));
  }
  if (Number.isFinite(measurement.capacitanceFarads)) {
    values.push(scaled(measurement.capacitanceFarads, capacitanceScales));
  }
  return values.length ? values.join(" · ") : "No usable reading";
}

function isReview(decision) {
  return decision.binId === 0 || decision.status === "review";
}

function destination(decision) {
  return isReview(decision) ? binsById.get(0)?.label ?? "Review" : "Bin " + decision.binId;
}

function record(view, measurement, decision) {
  view.entries.push({ measurement, decision, index: view.entries.length + 1 });
  view.counts.set(decision.binId, (view.counts.get(decision.binId) ?? 0) + 1);
  view.pending = null;
}

function renderBins(view) {
  const latest = view.entries.at(-1);
  for (const [id, { card, count }] of binElements) {
    const quantity = view.counts.get(id) ?? 0;
    count.textContent = quantity;
    count.setAttribute("aria-label", quantity + (quantity === 1 ? " part" : " parts"));
    card.dataset.active = latest?.decision.binId === id;
  }
}

function activityRow({ index, measurement, decision }) {
  const reviewing = isReview(decision);
  const row = node("tr");
  const part = node("td", "", "#" + String(index).padStart(3, "0"));
  const reading = node("td", "", measurement ? measurementText(measurement) : "—");
  const value = node("td", "", decision.display || (reviewing ? "Needs review" : "—"));
  if (decision.message) value.append(node("span", "reading-note", decision.message));
  const location = node("td");
  const chip = node("span", "route-chip", destination(decision));
  chip.dataset.review = reviewing;
  location.append(chip);
  row.append(part, reading, value, location);
  return row;
}

function renderActivity(view) {
  const empty = element("activity-empty");
  const table = element("activity-table");
  const rows = element("activity-rows");
  if (renderedView !== view || renderedReview !== reviewOnly) {
    rows.replaceChildren();
    renderedView = view;
    renderedCount = 0;
    renderedReview = reviewOnly;
  }
  for (let index = renderedCount; index < view.entries.length; index++) {
    const entry = view.entries[index];
    if (!reviewOnly || isReview(entry.decision)) rows.prepend(activityRow(entry));
  }
  renderedCount = view.entries.length;
  table.hidden = !rows.childElementCount;
  empty.hidden = !table.hidden;
  if (reviewOnly) {
    empty.textContent = "No parts have been sent to review.";
  } else if (mode === "simulation") {
    empty.textContent = "Run the batch to see measured values and bin destinations here.";
  } else {
    empty.textContent = "Confirmed parts will appear here after they exit the sorter.";
  }

  const pending = view.pending;
  const active = element("active-reading");
  if (pending) {
    active.textContent = "Measured " + measurementText(pending.measurement) + " · Awaiting " + destination(pending.decision);
  }
  active.hidden = !pending;
  element("show-all").setAttribute("aria-pressed", String(!reviewOnly));
  element("show-review").setAttribute("aria-pressed", String(reviewOnly));
}

function renderControl(view) {
  const connected = link !== null;
  const simulated = mode === "simulation";
  const running = simulated && simulationStatus === "running";
  const count = view.entries.length;
  const status = simulated
    ? simulationStatus
    : deviceFault
      ? "fault"
      : connected ? "running" : "disconnected";
  const label = element("mode-label");
  label.lastChild.textContent = simulated ? "Simulation mode" : "Device mode";
  label.dataset.connected = connected;

  element("connect-label").textContent = connecting ? "Connecting…" : disconnecting ? "Disconnecting…" : connected ? "Stop & disconnect" : "Connect & start sorter";
  element("connect-button").disabled = connecting || disconnecting;
  element("simulation-controls").hidden = !simulated;
  element("device-controls").hidden = simulated;
  const setupLocked = running || connected || connecting || disconnecting;
  element("setup-fields").disabled = setupLocked;
  element("setup-lock").hidden = !setupLocked;

  const pill = element("batch-status");
  pill.dataset.status = status;
  const statusText = !simulated && connected && !deviceFault ? "Connected" : titleCase(status);
  if (pill.textContent !== statusText) pill.textContent = statusText;
  element("feed-label").textContent = simulated ? "Simulated feed" : "Device feed";
  element("instrument").dataset.stage = view.pending ? "measure" : count > 0 ? "route" : "feed";

  if (!simulated) {
    element("simulation-button").hidden = connected;
    element("simulation-button").disabled = connecting || disconnecting;
    const confirmed = count + (count === 1 ? " confirmed part" : " confirmed parts");
    element("device-progress").textContent = connected && !count ? "Waiting for the first confirmed part." : confirmed;
    return;
  }

  const remaining = batch.length - count;
  element("parts-processed").textContent = count;
  element("parts-total").textContent = " / " + batch.length;
  element("parts-remaining").textContent = remaining + " in hopper";
  const progress = element("batch-progress");
  progress.max = batch.length || 1;
  progress.value = count;
  element("run-label").textContent = running ? "Pause batch" : status === "paused" ? "Resume batch" : "Run batch";
  element("run-icon").dataset.icon = running ? "pause" : "play";
  element("run-button").disabled = connecting || remaining === 0;
  element("load-button").disabled = running || connecting;
  element("reset-button").disabled = running || connecting || (count === 0 && !view.pending);
}

function render() {
  const view = mode === "simulation" ? simulation : device;
  renderControl(view);
  renderBins(view);
  renderActivity(view);
}

function resetSimulation() {
  clearTimeout(timer);
  simulation = makeView();
  simulationStatus = "ready";
  render();
}

function loadSimulation() {
  batch = sampleBatch();
  resetSimulation();
}

function runStep() {
  if (simulationStatus !== "running") return;
  const current = simulation.pending;
  if (current) {
    record(simulation, current.measurement, current.decision);
    if (simulation.entries.length === batch.length) simulationStatus = "complete";
  } else {
    const measurement = batch[simulation.entries.length];
    simulation.pending = { measurement, decision: routeMeasurement(measurement) };
  }
  render();
  if (simulationStatus === "running") {
    timer = setTimeout(runStep, reducedMotion.matches ? 220 : current ? 280 : 460);
  }
}

function pauseSimulation() {
  if (simulationStatus !== "running") return;
  clearTimeout(timer);
  simulationStatus = "paused";
  render();
}

function toggleSimulation() {
  if (simulationStatus === "running") {
    pauseSimulation();
  } else if (simulation.entries.length < batch.length) {
    simulationStatus = "running";
    runStep();
  }
}

function connectionMessage(message, fault = false) {
  const status = element("connection-message");
  status.textContent = message;
  status.hidden = !message;
  status.dataset.fault = fault;
}

function deviceDisconnected() {
  if (!link && !connecting) return;
  link = null;
  device.pending = null;
  if (!deviceFault) connectionMessage("Device disconnected.");
  render();
}

async function disconnectDevice() {
  const current = link;
  disconnecting = true;
  render();
  try {
    await current.close();
    deviceDisconnected();
  } catch (error) {
    connectionMessage(error.message || "The device could not be disconnected.", true);
  } finally {
    disconnecting = false;
    render();
  }
}

async function toggleDevice() {
  if (link) {
    await disconnectDevice();
    return;
  }
  if (!("serial" in navigator)) {
    connectionMessage("USB connection requires Web Serial. Open BenchSort in desktop Chrome or Edge to connect a sorter.", true);
    return;
  }

  pauseSimulation();
  connecting = true;
  deviceFault = false;
  connectionMessage("");
  render();
  let disconnected = false;
  try {
    const connection = await connectSorter({
      onMeasurement(measurement, decision) {
        device.pending = { measurement, decision };
        connectionMessage("");
        if (mode === "device") render();
      },
      onStatus(message) {
        connectionMessage(message);
      },
      onSorted(decision) {
        record(device, device.pending?.measurement ?? null, decision);
        if (mode === "device") render();
      },
      onFault(message) {
        device.pending = null;
        deviceFault = true;
        connectionMessage(message, true);
        if (mode === "device") render();
      },
      onDisconnect() {
        disconnected = true;
        deviceDisconnected();
      },
    });
    mode = "device";
    if (!disconnected) {
      link = connection;
      if (!element("connection-message").textContent) connectionMessage("Sorter connected.");
    }
  } catch (error) {
    if (error.name === "NotFoundError") {
      connectionMessage("No device was selected. You can connect whenever the sorter is ready.");
    } else {
      connectionMessage(error.message || "The sorter connection could not be opened.", true);
    }
  } finally {
    connecting = false;
    render();
  }
}

element("run-button").addEventListener("click", toggleSimulation);
element("load-button").addEventListener("click", loadSimulation);
element("reset-button").addEventListener("click", resetSimulation);
element("connect-button").addEventListener("click", toggleDevice);
element("simulation-button").addEventListener("click", () => {
  mode = "simulation";
  connectionMessage("");
  render();
});
element("show-all").addEventListener("click", () => {
  reviewOnly = false;
  renderActivity(mode === "simulation" ? simulation : device);
});
element("show-review").addEventListener("click", () => {
  reviewOnly = true;
  renderActivity(mode === "simulation" ? simulation : device);
});

const markingInput = element("marking");
const markingHint = element("marking-hint");
for (const { type, label } of listComponents()) {
  const option = node("option", "", label);
  option.value = type;
  markingHint.append(option);
}

function decodeMarking() {
  const result = classify(markingInput.value, markingHint.value);
  const output = element("marking-result");
  output.dataset.status = result.status;
  markingInput.setAttribute("aria-invalid", String(result.status === "unrecognized"));
  output.replaceChildren(node("p", "", result.message));
  for (const candidate of result.candidates) {
    const card = node("article", "marking-candidate");
    card.append(
      node("h3", "", candidate.display + " · " + candidate.label),
      node("p", "", candidate.explanation)
    );
    output.append(card);
  }
  if (!markingInput.value.trim()) markingInput.focus();
}

element("marking-form").addEventListener("submit", (event) => {
  event.preventDefault();
  decodeMarking();
});

markingHint.addEventListener("change", () => {
  if (markingInput.value.trim()) decodeMarking();
});

markingInput.addEventListener("input", () => markingInput.removeAttribute("aria-invalid"));

for (const sample of document.querySelectorAll("[data-marking]")) {
  sample.addEventListener("click", () => {
    markingInput.value = sample.dataset.marking;
    markingHint.value = "auto";
    decodeMarking();
  });
}


const boxStorageKey = "benchsort.boxes.v1";
const setupRows = new Map();

function savedRange(bin) {
  const scale = bin.type === "resistor" ? resistanceScales : capacitanceScales;
  return scaled(bin.nominal * (1 - bin.tolerance), scale) + " to " + scaled(bin.nominal * (1 + bin.tolerance), scale);
}

function editableNominal(bin) {
  const scales = bin.type === "resistor" ? resistanceScales : capacitanceScales;
  const [factor, unit] = scales.find(([size]) => bin.nominal >= size) ?? scales.at(-1);
  return Number((bin.nominal / factor).toPrecision(12)) + " " + unit;
}

function labeledField(label, field) {
  const group = node("label", "", label);
  group.htmlFor = field.id;
  group.append(field);
  return group;
}

function buildBoxInputs(source) {
  const grid = element("setup-grid");
  grid.replaceChildren();
  setupRows.clear();
  for (const bin of source) {
    if (bin.id === 0) continue;
    const row = node("section", "setup-row");
    const title = node("h3", "", "Box " + bin.id);
    title.id = "setup-box-" + bin.id;
    row.setAttribute("aria-labelledby", title.id);

    const type = node("select");
    type.id = "setup-type-" + bin.id;
    for (const component of listComponents()) {
      const option = node("option", "", component.label);
      option.value = component.type;
      type.append(option);
    }
    type.value = bin.type;

    const value = node("input");
    value.id = "setup-nominal-" + bin.id;
    value.type = "text";
    value.value = editableNominal(bin);
    value.required = true;
    value.autocomplete = "off";
    value.spellcheck = false;

    const tolerance = node("input");
    tolerance.id = "setup-tolerance-" + bin.id;
    tolerance.type = "number";
    tolerance.value = Number((bin.tolerance * 100).toPrecision(10));
    tolerance.step = "any";
    tolerance.min = "0";
    tolerance.max = "100";
    tolerance.required = true;

    const currentBin = binsById.get(bin.id);
    const range = node("p", "setup-range", currentBin ? "Saved range " + savedRange(currentBin) : "");
    for (const input of [value, tolerance]) {
      input.addEventListener("input", () => input.removeAttribute("aria-invalid"));
    }
    row.append(title, labeledField("Type", type), labeledField("Value", value), labeledField("Tolerance (%)", tolerance), range);
    grid.append(row);
    setupRows.set(bin.id, { type, value, tolerance });
  }
}

function setupMessage(message, error = false) {
  const status = element("setup-message");
  status.textContent = message;
  status.hidden = !message;
  status.dataset.error = error;
}

function invalidBox(field, message) {
  field.setAttribute("aria-invalid", "true");
  field.focus();
  throw new Error(message);
}

function boxSpecs() {
  const specs = [];
  for (const [id, { type, value, tolerance }] of setupRows) {
    const text = value.value.trim();
    const units = { resistor: "Ω", capacitor: "nF" };
    const input = decimalPattern.test(text) && units[type.value] ? text + " " + units[type.value] : text;
    const result = classify(input, type.value);
    const candidate = result.candidates[0];
    if (!candidate || candidate.value <= 0) {
      invalidBox(value, "Box " + id + " needs a valid " + type.value + " value.");
    }
    const percent = Number(tolerance.value);
    if (!tolerance.value || !Number.isFinite(percent) || percent <= 0 || percent >= 100) {
      invalidBox(tolerance, "Box " + id + " needs a tolerance greater than 0% and below 100%.");
    }
    specs.push({ id, type: candidate.type, nominal: candidate.value, tolerance: percent / 100 });
  }
  return specs;
}

function restoreSavedBoxes() {
  try {
    const saved = localStorage.getItem(boxStorageKey);
    if (saved) configureBins(JSON.parse(saved));
  } catch {
    // The setup remains usable when storage is disabled or an older assignment is invalid.
  }
}

element("setup-form").addEventListener("submit", (event) => {
  event.preventDefault();
  if (element("setup-fields").disabled) return;

  try {
    const specs = boxSpecs();
    configureBins(specs);
    try {
      localStorage.setItem(boxStorageKey, JSON.stringify(specs));
    } catch {
      // The applied setup continues to work for this session.
    }
    buildBins();
    buildBoxInputs(BINS);
    device = makeView();
    loadSimulation();
    setupMessage("Box setup applied. Counts cleared and a fresh simulation loaded.");
  } catch (error) {
    setupMessage(error.message || "The box setup could not be applied.", true);
  }
});

element("setup-defaults").addEventListener("click", () => {
  buildBoxInputs(DEFAULT_BINS);
  setupMessage("Default assignments loaded. Apply and reset counts to save them.");
});

restoreSavedBoxes();
buildBins();
buildBoxInputs(BINS);
loadSimulation();
