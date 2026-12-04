// The Uno applies a step through 100 kΩ to the part under test.
export const SOURCE_OHMS = 100_000;
export const EARLY_US = 300;
export const MID_US = 3_000;

export const probeFamilies = [
  {
    type: 'resistor',
    label: 'Resistor',
    field: 'resistanceOhms',
    range: [1_000, 1_000_000],
    acquisitionTimeUs: () => 48000,
    trace(value) {
      const ratio = value / (SOURCE_OHMS + value);
      return [ratio, ratio, ratio];
    },
    display(value, digits = 3) {
      return value >= 1e6 ? format(value / 1e6, 'MΩ', digits) : format(value / 1e3, 'kΩ', digits);
    }
  },
  {
    type: 'capacitor',
    label: 'Capacitor',
    field: 'capacitanceFarads',
    range: [47e-9, 10e-6],
    acquisitionTimeUs: value => Math.ceil(5.2 * SOURCE_OHMS * value * 1e6),
    minimumFinalRatio: 0.985,
    trace(value, earlyUs, midUs, settledUs) {
      const tauUs = SOURCE_OHMS * value * 1e6;
      return [earlyUs, midUs, settledUs].map(time => -Math.expm1(-time / tauUs));
    },
    display(value, digits = 3) {
      return value >= 1e-6 ? format(value * 1e6, 'µF', digits) : format(value * 1e9, 'nF', digits);
    }
  }
];

function format(value, unit, digits) {
  return Number(value.toPrecision(digits)) + ' ' + unit;
}

// A small k-nearest-neighbours model trained on labeled, simulated step responses.
// The corpus spans the operating range and ADC quantization. No bin IDs are features.
const examples = [];
for (const family of probeFamilies) {
  const [low, high] = family.range;
  for (let i = 0; i <= 96; i++) {
    const value = low * (high / low) ** (i / 96);
    for (const offset of [-2, 0, 2]) {
      const settledUs = family.acquisitionTimeUs(value);
      const raw = family.trace(value, EARLY_US, MID_US, settledUs);
      const vector = raw.map(v => Math.max(0, Math.min(1, (Math.round(v * 1023) + offset) / 1023)));
      examples.push({ family, vector });
    }
  }
}

function distance(a, b) {
  return Math.hypot(...a.map((v, i) => v - b[i]));
}

export function identifyProbe(measurement) {
  if (!measurement || measurement.quality !== 'ok') {
    return { message: measurement?.reason || 'The probe could not obtain a reliable reading.' };
  }
  const vector = [measurement.earlyRatio, measurement.midRatio, measurement.settledRatio];
  if (!vector.every(v => Number.isFinite(v) && v >= 0 && v <= 1.02)) {
    return { message: 'A normalized voltage sample is missing or out of range.' };
  }
  const { earlyUs, midUs, settledUs } = measurement;
  if (![earlyUs, midUs, settledUs].every(Number.isFinite) ||
      Math.abs(earlyUs - EARLY_US) > 125 || Math.abs(midUs - MID_US) > 125 ||
      settledUs <= midUs || settledUs > 5_700_000) {
    return { message: 'Probe timing fell outside the calibrated sampling window.' };
  }
  const neighbours = examples.map(sample => ({
    family: sample.family, distance: distance(vector, sample.vector)
  })).sort((a, b) => a.distance - b.distance).slice(0, 5);
  const family = neighbours[0].family;
  if (neighbours.some(n => n.family !== family) || neighbours[4].distance > 0.075) {
    return { message: 'The voltage trace did not match a supported component response.' };
  }
  const value = measurement[family.field];
  if (!Number.isFinite(value) || value < family.range[0] || value > family.range[1]) {
    return { message: 'The fitted value is missing or outside the probe range.' };
  }
  const expected = family.trace(value, earlyUs, midUs, settledUs);
  if (vector.some((v, i) => Math.abs(v - expected[i]) > 0.022) ||
      measurement.settledRatio < (family.minimumFinalRatio ?? 0)) {
    return { message: 'The fitted value and the sampled voltage trace disagree.' };
  }
  return { family, value };
}
