import { readFile } from 'node:fs/promises';
import { DEFAULT_BINS, routeMeasurement } from '../lib/station.js';

const usage = 'Usage: node tools/evaluate-probe.mjs <probe-readings.json>';
const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);

function expectedDefaultBin({ type, value }) {
  // Use the reference value and type alone. Allow for rounding at tolerance endpoints.
  const matches = DEFAULT_BINS.filter(bin => bin.type === type &&
    Math.abs(value - bin.nominal) <= bin.nominal * (bin.tolerance + 1e-12));
  return matches.length === 1 ? matches[0].id : 0;
}

function summarizeValues(values, referenceValue) {
  const count = values.length;
  if (count === 0) {
    return {
      count, min: null, max: null, spread: null,
      meanErrorPercent: null, meanAbsoluteErrorPercent: null, maxAbsoluteErrorPercent: null
    };
  }

  let min = Infinity;
  let max = -Infinity;
  let meanError = 0;
  let meanAbsoluteError = 0;
  let maxAbsoluteError = 0;
  for (const value of values) {
    min = Math.min(min, value);
    max = Math.max(max, value);
    const error = (value - referenceValue) / referenceValue;
    meanError += error / count;
    meanAbsoluteError += Math.abs(error) / count;
    maxAbsoluteError = Math.max(maxAbsoluteError, Math.abs(error));
  }
  const percent = error => {
    const result = 100 * error;
    return Number.isFinite(result) ? result : null;
  };
  return {
    count, min, max, spread: count > 1 ? max - min : null,
    meanErrorPercent: percent(meanError),
    meanAbsoluteErrorPercent: percent(meanAbsoluteError),
    maxAbsoluteErrorPercent: percent(maxAbsoluteError)
  };
}

function evaluate(samples) {
  if (!Array.isArray(samples)) throw new Error('Expected a Probe check export (a JSON array).');

  const groups = new Map();
  const invalidRows = [];
  let labelledAttempts = 0;
  let unlabelledAttempts = 0;

  for (const [index, sample] of samples.entries()) {
    const measurement = sample?.measurement;
    if (!isRecord(sample) || !isRecord(measurement) || !['ok', 'review'].includes(measurement.quality)) {
      invalidRows.push({ row: index + 1, reason: 'Expected a raw measurement with quality ok or review.' });
      continue;
    }
    const reference = sample.reference;
    if (reference === null || reference === undefined) {
      unlabelledAttempts++;
      continue;
    }
    if (!isRecord(reference) || !['resistor', 'capacitor'].includes(reference.type) ||
        !Number.isFinite(reference.value) || reference.value <= 0) {
      invalidRows.push({ row: index + 1, reason: 'Expected a resistor or capacitor reference with a positive numeric value.' });
      continue;
    }

    const { type, value } = reference;
    const key = `${type}:${value}`;
    if (!groups.has(key)) {
      groups.set(key, {
        reference: { type, value }, expectedBinId: expectedDefaultBin(reference),
        attempts: 0, review: 0, unresolved: 0, wrongFamily: 0,
        routingAgreement: { matches: 0, mismatches: 0 }, values: []
      });
    }
    const group = groups.get(key);
    const decision = routeMeasurement(measurement, DEFAULT_BINS);
    labelledAttempts++;
    group.attempts++;
    if (decision.status === 'review') group.review++;
    if (decision.type === 'unknown') group.unresolved++;
    else if (decision.type !== type) group.wrongFamily++;
    else group.values.push(decision.value);

    if (decision.binId === group.expectedBinId) group.routingAgreement.matches++;
    else group.routingAgreement.mismatches++;
  }

  return {
    rows: samples.length, labelledAttempts, unlabelledAttempts, invalidRows,
    references: [...groups.values()].map(({ values, ...group }) => ({
      ...group, values: summarizeValues(values, group.reference.value)
    }))
  };
}

const args = process.argv.slice(2);
if (args.length === 1 && args[0] === '--help') {
  console.log(usage);
} else if (args.length !== 1) {
  console.error(usage);
  process.exitCode = 1;
} else {
  try {
    const contents = await readFile(args[0], 'utf8');
    console.log(JSON.stringify(evaluate(JSON.parse(contents)), null, 2));
  } catch (error) {
    const message = error instanceof SyntaxError ? `Invalid JSON. ${error.message}` : error.message;
    console.error(`Cannot evaluate ${JSON.stringify(args[0])}. ${message}`);
    process.exitCode = 1;
  }
}
