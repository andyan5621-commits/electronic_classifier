import test from 'node:test';
import assert from 'node:assert/strict';
import { routeIdentification } from '../lib/routing.js';

test('a future identification head can route resolved IC catalog numbers to the shared bins', () => {
  const part = { type: 'op-amp', partNumber: 'LM358P', display: 'LM358P' };
  const bin = { id: 2, type: 'op-amp', partNumber: 'LM358P' };
  assert.equal(routeIdentification(part, [bin]).binId, 2);
  for (const other of [{ ...bin, partNumber: 'LM358' }, { ...bin, type: 'resistor' }]) {
    assert.equal(routeIdentification(part, [other]).binId, 0);
  }
  assert.equal(routeIdentification(part, [bin, { ...bin, id: 3 }]).binId, 0);
  assert.equal(routeIdentification({ ...part, value: 358 }, [bin]).binId, 0);
  assert.equal(routeIdentification({ message: 'Marking obscured.' }, [bin]).message, 'Marking obscured.');
});
