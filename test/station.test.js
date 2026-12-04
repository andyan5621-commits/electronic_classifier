import test from 'node:test';
import assert from 'node:assert/strict';
import { BINS, DEFAULT_BINS, configureBins, routeMeasurement, sampleBatch } from '../lib/station.js';
import { classify } from '../lib/classifier.js';

// Independent ADC fixtures, rounded as they would be on a 10-bit Uno.
const fixtures = [
  [1, 2200, 22, 22, 22, 48000],
  [2, 4700, 46, 46, 46, 48000],
  [3, 10000, 93, 93, 93, 48000],
  [4, 100e-9, 30, 265, 1015, 48000],
  [5, 1e-6, 3, 30, 1023, 768000],
  [6, 4.7e-6, 1, 7, 1021, 3000000]
];

function measured([bin, value, early, mid, end, settledUs]) {
  return {
    quality: 'ok', earlyUs: 300, midUs: 3000, settledUs,
    earlyRatio: early / 1023, midRatio: mid / 1023, settledRatio: end / 1023,
    resistanceOhms: bin <= 3 ? value : null,
    capacitanceFarads: bin > 3 ? value : null
  };
}

for (const fixture of fixtures) {
  test('noisy independent probe fixture reaches bin ' + fixture[0], () => {
    for (const noise of [-1, 0, 1]) {
      const m = measured(fixture);
      m.midRatio += noise / 1023;
      assert.equal(routeMeasurement(m).binId, fixture[0]);
    }
  });
}

test('review receives failed, incomplete, out-of-family and contradictory measurements', () => {
  const m = measured(fixtures[2]);
  for (const suspect of [
    null, {}, { ...m, quality: 'review' }, { ...m, earlyRatio: NaN },
    { ...m, settledRatio: 0.6 }, { ...m, resistanceOhms: 4700 },
    { ...m, earlyUs: -20 }, { ...m, settledUs: 2200 }, { ...m, resistanceOhms: null },
    { ...m, earlyRatio: 0.4, midRatio: 0.3, settledRatio: 0.1 }
  ]) {
    assert.equal(routeMeasurement(suspect).binId, 0);
  }
});

test('routing includes tolerance endpoints and rejects unmatched or overlapping bins', () => {
  const m = measured(fixtures[2]);
  assert.equal(routeMeasurement({ ...m, resistanceOhms: 10500 }).binId, 3);
  assert.equal(routeMeasurement({ ...m, resistanceOhms: 10501 }).binId, 0);
  assert.equal(routeMeasurement(m, [...BINS, { ...BINS[3], id: 8 }]).binId, 0);
});

test('each simulated batch contains all six values plus two review cases', () => {
  for (let run = 0; run < 10; run++) {
    const counts = Array(7).fill(0);
    for (const part of sampleBatch()) counts[routeMeasurement(part).binId]++;
    assert.deepEqual(counts, [2, 3, 3, 3, 3, 3, 3]);
  }
});

test('marking decoder handles units, typed hints, ambiguity, and invalid input', () => {
  assert.equal(classify('4k7').candidates[0].value, 4700);
  assert.equal(classify('100 nF').candidates[0].value, 1e-7);
  assert.equal(classify('104').status, 'ambiguous');
  assert.equal(classify('104', 'resistor').candidates[0].value, 100000);
  assert.equal(classify('104', 'capacitor').candidates[0].value, 1e-7);
  assert.equal(classify('1 mΩ').candidates[0].value, 0.001);
  assert.equal(classify('1 MΩ').candidates[0].value, 1e6);
  assert.equal(classify('unknown').status, 'unrecognized');
});

test('switch layouts atomically, reroute live readings and retain defaults', () => {
  const defaults = DEFAULT_BINS.slice(1);
  const custom = defaults.map(b => b.id === 1 ? { ...b, nominal: 3300 } : b);
  try {
    configureBins(custom);
    assert.equal(BINS[1].display, '3.3 kΩ');
    assert.equal(routeMeasurement(measured(fixtures[0])).binId, 0);
    assert.ok(sampleBatch().some(m => routeMeasurement(m).binId === 1));
    assert.throws(() => configureBins(custom.map(b => ({ ...b, tolerance: 0.9 }))), /overlap/);
    assert.throws(() => configureBins(custom.map(b => ({ ...b, nominal: NaN }))), /value/);
    assert.equal(BINS[1].nominal, 3300);
  } finally {
    configureBins(defaults);
  }
  assert.equal(routeMeasurement(measured(fixtures[0])).binId, 1);
});
