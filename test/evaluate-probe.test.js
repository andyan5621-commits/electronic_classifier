import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const cli = fileURLToPath(new URL('../tools/evaluate-probe.mjs', import.meta.url));

async function run(t, contents) {
  const dir = await mkdtemp(join(tmpdir(), 'benchsort-evaluate-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const path = join(dir, 'probe readings.json');
  await writeFile(path, contents);
  const result = spawnSync(process.execPath, [cli, path], { encoding: 'utf8' });
  assert.ifError(result.error);
  return result;
}

async function evaluate(t, samples) {
  const { status, stderr, stdout } = await run(t, JSON.stringify(samples));
  assert.equal(status, 0, stderr);
  assert.equal(stderr, '');
  return JSON.parse(stdout);
}

// Representative Uno frames with independent counts from a 10-bit ADC.
function measurement(counts, settledUs, values) {
  const [earlyRatio, midRatio, settledRatio] = counts.map(count => count / 1023);
  return {
    event: 'probeMeasurement', id: 1, quality: 'ok', reason: null,
    earlyUs: 300, midUs: 3000, settledUs, earlyRatio, midRatio, settledRatio,
    resistanceOhms: null, capacitanceFarads: null, ...values
  };
}

function resistor(resistanceOhms, count) {
  return measurement([count, count, count], 48000, { resistanceOhms });
}

const capacitor = measurement([30, 265, 1015], 48000, { capacitanceFarads: 100e-9 });
const failedContact = {
  ...measurement([0, 0, 0], 48000), quality: 'review', reason: 'The probe read open or shorted.'
};
const r2200 = { type: 'resistor', value: 2200 };
const c100n = { type: 'capacitor', value: 100e-9 };

function sample(reference, raw) {
  return {
    timestamp: '2026-01-01T00:00:00.000Z', reference, measurement: raw,
    // Deliberately stale. Scoring should depend on the raw frame and reference.
    identified: { type: 'resistor', value: 2200, display: '2.2 kΩ' }, errorPercent: 0
  };
}

test('scores repeat readings, a wrong family, and a failed contact against references', async t => {
  const report = await evaluate(t, [
    sample({ ...r2200, display: '2.2 kΩ' }, resistor(2156, 22)),
    sample({ ...r2200, display: '2200 Ω' }, resistor(2266, 23)),
    sample(r2200, capacitor),
    sample(r2200, failedContact),
    sample(c100n, capacitor)
  ]);

  assert.deepEqual({ ...report, references: report.references.length }, {
    rows: 5, labelledAttempts: 5, unlabelledAttempts: 0, invalidRows: [], references: 2
  });
  const { values: { meanErrorPercent, ...resistorValues }, ...resistorResult } = report.references[0];
  assert.deepEqual({ ...resistorResult, values: resistorValues }, {
    reference: r2200, expectedBinId: 1, attempts: 4, review: 1, unresolved: 1, wrongFamily: 1,
    routingAgreement: { matches: 2, mismatches: 2 },
    values: { count: 2, min: 2156, max: 2266, spread: 110,
      meanAbsoluteErrorPercent: 2.5, maxAbsoluteErrorPercent: 3 }
  });
  assert.ok(Math.abs(meanErrorPercent - 0.5) < 1e-12);
  assert.deepEqual(report.references[1], {
    reference: c100n, expectedBinId: 4, attempts: 1, review: 0, unresolved: 0, wrongFamily: 0,
    routingAgreement: { matches: 1, mismatches: 0 },
    values: { count: 1, min: 100e-9, max: 100e-9, spread: null,
      meanErrorPercent: 0, meanAbsoluteErrorPercent: 0, maxAbsoluteErrorPercent: 0 }
  });
});

test('derives expected bins from references at tolerance endpoints and outside the layout', async t => {
  const { references: [outside, endpoint, differentBin, incomplete] } = await evaluate(t, [
    sample({ type: 'resistor', value: 68000 }, resistor(68000, 414)),
    sample({ type: 'resistor', value: 68000 }, failedContact),
    sample({ type: 'capacitor', value: 85e-9 }, capacitor),
    sample({ type: 'resistor', value: 4700 }, resistor(10000, 93)),
    sample({ type: 'resistor', value: 10000 }, { ...resistor(10000, 93), midRatio: null })
  ]);

  assert.equal(outside.expectedBinId, 0);
  assert.equal(outside.review, 2);
  assert.equal(outside.unresolved, 1);
  assert.equal(outside.values.count, 1);
  assert.deepEqual(outside.routingAgreement, { matches: 2, mismatches: 0 });
  assert.equal(endpoint.expectedBinId, 4);
  assert.deepEqual(endpoint.routingAgreement, { matches: 1, mismatches: 0 });
  assert.equal(differentBin.expectedBinId, 2);
  assert.equal(differentBin.wrongFamily, 0);
  assert.equal(differentBin.values.min, 10000);
  assert.deepEqual(differentBin.routingAgreement, { matches: 0, mismatches: 1 });
  assert.equal(incomplete.unresolved, 1);
  assert.deepEqual(incomplete.values, { count: 0, min: null, max: null, spread: null,
    meanErrorPercent: null, meanAbsoluteErrorPercent: null, maxAbsoluteErrorPercent: null });
  assert.deepEqual(incomplete.routingAgreement, { matches: 0, mismatches: 1 });
});

test('old exports with omitted references and blank references supply zero scored evidence', async t => {
  const report = await evaluate(t, [sample(undefined, resistor(2200, 22)), sample(null, failedContact)]);
  assert.deepEqual(report, {
    rows: 2, labelledAttempts: 0, unlabelledAttempts: 2, invalidRows: [], references: []
  });
});

test('reports malformed records without counting them or unlabelled records against a reference', async t => {
  const { rows, labelledAttempts, unlabelledAttempts, invalidRows, references } = await evaluate(t, [
    null,
    { reference: r2200, identified: { type: 'resistor', value: 2200 } },
    sample(r2200, {}),
    sample({ type: 'inductor', value: 2200 }, resistor(2200, 22)),
    sample({ type: 'resistor', value: '2200' }, resistor(2200, 22)),
    sample({ type: 'resistor', value: 0 }, resistor(2200, 22)),
    sample(null, resistor(2200, 22)),
    sample(r2200, resistor(2200, 22))
  ]);

  assert.equal(rows, 8);
  assert.equal(labelledAttempts, 1);
  assert.equal(unlabelledAttempts, 1);
  assert.deepEqual(invalidRows.map(({ row }) => row), [1, 2, 3, 4, 5, 6]);
  assert.match(invalidRows[1].reason, /raw measurement/);
  assert.match(invalidRows[4].reason, /positive numeric value/);
  assert.equal(references.length, 1);
  assert.equal(references[0].attempts, 1);
  assert.deepEqual(references[0].routingAgreement, { matches: 1, mismatches: 0 });
});

test('rejects invalid JSON and a non-array export with a CLI error', async t => {
  for (const [contents, message] of [['[', /Invalid JSON/], ['{"samples":[]}', /JSON array/]]) {
    const { status, stderr, stdout } = await run(t, contents);
    assert.equal(status, 1);
    assert.equal(stdout, '');
    assert.match(stderr, message);
  }
});
