import { openSorterPort } from '/lib/serial.js';
import { routeMeasurement } from '/lib/station.js';

const byId = id => document.getElementById(id);
const samples = [];
const units = { 'Ω': ['resistor', 1], 'kΩ': ['resistor', 1e3], 'nF': ['capacitor', 1e-9], 'µF': ['capacitor', 1e-6] };
let port;

function status(message, error = false) {
  byId('probe-status').textContent = message;
  byId('probe-status').dataset.error = error;
}

function showSample(reading, reference) {
  const { decision, measurement } = reading;
  const errorPercent = reference?.type === decision.type && Number.isFinite(decision.value)
    ? 100 * (decision.value - reference.value) / reference.value : null;
  samples.push({ timestamp: new Date().toISOString(), reference, errorPercent, measurement, identified: {
    type: decision.type, value: decision.value ?? null, display: decision.display
  } });
  const row = byId('readings').insertRow(0);
  const difference = reference && errorPercent === null ? 'Type mismatch or unresolved' : '—';
  for (const text of [samples.length, decision.display, reference?.display ?? '—',
    errorPercent === null ? difference : errorPercent.toFixed(2) + '%']) row.insertCell().textContent = text;
  byId('empty').hidden = true;
  byId('results').hidden = false;
  byId('save').disabled = false;
  status(decision.type === 'unknown' ? decision.message : 'Measurement complete. You can change parts.', decision.type === 'unknown');
}

byId('sample-form').addEventListener('submit', async event => {
  event.preventDefault();
  if (byId('measure').disabled) return;
  if (!navigator.serial) return status('Use desktop Chrome or Edge on localhost for USB access.', true);
  const value = byId('reference').valueAsNumber;
  const unit = byId('unit').value;
  const [type, factor] = units[unit];
  if (byId('reference').value && (!Number.isFinite(value * factor) || value <= 0)) return status('Use a positive reference value.', true);
  const reference = Number.isFinite(value) ? { type, value: value * factor, display: value + ' ' + unit } : null;
  byId('measure').disabled = byId('forget-port').disabled = true;
  try {
    port ??= await navigator.serial.requestPort();
    status('Capturing the probe response and discharging the part…');
    showSample(await openSorterPort(port, routeMeasurement, {}, { probeOnly: true }), reference);
  } catch (error) {
    status(error.name === 'NotFoundError' ? 'No USB device selected.' : error.message, true);
  } finally {
    byId('measure').disabled = byId('forget-port').disabled = false;
    byId('forget-port').hidden = !port;
  }
});

byId('forget-port').addEventListener('click', () => {
  port = null;
  byId('forget-port').hidden = true;
  status('Choose the new device on the next measurement.');
});

byId('save').addEventListener('click', () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(samples, null, 2)], { type: 'application/json' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'benchsort-probe-readings.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
