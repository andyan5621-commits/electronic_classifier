import { EARLY_US, MID_US, identifyProbe, probeFamilies } from './probe.js';
import { routeIdentification } from './routing.js';

import { openSorterPort } from './serial.js';

export async function connectSorter(callbacks) {
  if (!globalThis.navigator?.serial) {
    throw new Error('USB control requires a Web Serial browser such as desktop Chrome or Edge on localhost.');
  }
  const port = await navigator.serial.requestPort();
  return openSorterPort(port, routeMeasurement, callbacks);
}

// Bin ID is the physical chute position. Relative tolerance is per nominal value.
export const DEFAULT_BINS = Object.freeze([
  { id: 0, type: 'review', label: 'Review', display: 'Review' },
  { id: 1, type: 'resistor', label: 'Resistor', display: '2.2 kΩ', nominal: 2200, tolerance: 0.05 },
  { id: 2, type: 'resistor', label: 'Resistor', display: '4.7 kΩ', nominal: 4700, tolerance: 0.05 },
  { id: 3, type: 'resistor', label: 'Resistor', display: '10 kΩ', nominal: 10000, tolerance: 0.05 },
  { id: 4, type: 'capacitor', label: 'Capacitor', display: '100 nF', nominal: 100e-9, tolerance: 0.15 },
  { id: 5, type: 'capacitor', label: 'Capacitor', display: '1 µF', nominal: 1e-6, tolerance: 0.15 },
  { id: 6, type: 'capacitor', label: 'Capacitor', display: '4.7 µF', nominal: 4.7e-6, tolerance: 0.15 }
].map(Object.freeze));
export const BINS = [...DEFAULT_BINS];

export function configureBins(specs) {
  const outputs = DEFAULT_BINS.slice(1);
  if (!Array.isArray(specs) || specs.length !== outputs.length) {
    throw new Error('Provide one setting for each of the six value boxes.');
  }
  const selected = outputs.map(({ id }) => {
    const config = specs.find(s => s?.id === id);
    const family = probeFamilies.find(f => f.type === config?.type);
    if (!family) throw new Error(`Choose a supported component type for bin ${id}.`);
    const { type, nominal, tolerance } = config;
    const [min, max] = family.range;
    if (!Number.isFinite(nominal) || nominal < min || nominal > max) {
      throw new Error(`Bin ${id} needs a value between ${family.display(min)} and ${family.display(max)}.`);
    }
    if (!Number.isFinite(tolerance) || tolerance <= 0 || tolerance >= 1) {
      throw new Error(`Bin ${id} needs a tolerance greater than 0% and below 100%.`);
    }
    const display = family.display(nominal, 12);
    return { id, type, label: family.label, display, nominal, tolerance };
  });
  for (const [index, a] of selected.entries()) {
    const b = selected.slice(index + 1).find(b => a.type === b.type &&
      a.nominal * (1 - a.tolerance) <= b.nominal * (1 + b.tolerance) &&
      b.nominal * (1 - b.tolerance) <= a.nominal * (1 + a.tolerance));
    if (b) throw new Error(`Bins ${a.id} and ${b.id} accept overlapping values. Adjust their values or tolerances.`);
  }
  // Publish only after all settings pass validation so the active layout stays consistent.
  BINS.splice(0, BINS.length, DEFAULT_BINS[0], ...selected);
  return BINS;
}

export function routeMeasurement(measurement, bins = BINS) {
  const { family, value, message } = identifyProbe(measurement);
  const identification = family ? { type: family.type, display: family.display(value), value } : { message };
  return routeIdentification(identification, bins);
}

function simulatedMeasurement(family, value, random) {
  const earlyUs = EARLY_US + Math.round(random() * 45);
  const midUs = MID_US + Math.round(random() * 45);
  const settledUs = family.acquisitionTimeUs(value);
  const [earlyRatio, midRatio, settledRatio] = family.trace(value, earlyUs, midUs, settledUs)
    .map(v => Math.max(0, Math.min(1, Math.round(v * 1023 + random() * 2 - 1) / 1023)));
  return {
    quality: 'ok', earlyUs, midUs, settledUs, earlyRatio, midRatio, settledRatio,
    resistanceOhms: null, capacitanceFarads: null, [family.field]: value
  };
}

export function sampleBatch(random = Math.random) {
  const batch = [];
  for (const bin of BINS.filter(b => b.nominal)) {
    const family = probeFamilies.find(f => f.type === bin.type);
    const spread = Math.min(0.025, bin.tolerance / 2);
    const low = Math.max(family.range[0], bin.nominal * (1 - spread));
    const high = Math.min(family.range[1], bin.nominal * (1 + spread));
    for (let n = 0; n < 3; n++) {
      batch.push(simulatedMeasurement(family, low + (high - low) * random(), random));
    }
  }
  batch.push(simulatedMeasurement(probeFamilies[0], 68000, random));
  batch.push({ quality: 'review', reason: 'Unstable contact at the probe.' });
  for (let i = batch.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [batch[i], batch[j]] = [batch[j], batch[i]];
  }
  return batch;
}
