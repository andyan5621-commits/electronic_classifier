import test from 'node:test';
import assert from 'node:assert/strict';
import { setImmediate } from 'node:timers/promises';
import { openSorterPort } from '../lib/serial.js';

function simulatedPort(onStop = () => {}, probeCheck = false) {
  let device;
  const commands = [];
  const readable = new ReadableStream({ start(c) { device = c; } });
  const send = frame => device.enqueue(new TextEncoder().encode(JSON.stringify(frame) + '\r\n'));
  const writable = new WritableStream({
    write(bytes) {
      const command = new TextDecoder().decode(bytes).trim();
      commands.push(command);
      if (command === 'HELLO') send({ event: 'ready', protocol: 1, running: false, probeCheck });
      if (command === 'CAL MEASURE') send({ event: 'probeMeasurement', id: 1, resistanceOhms: 4700 });
      if (command === 'START') send({ event: 'started' });
      if (command === 'STOP') {
        onStop(send);
        send({ event: 'stopped' });
      }
    }
  });
  return {
    commands, readable, writable, send,
    async open(options) { assert.equal(options.baudRate, 115200); },
    async close() { assert.ok(!readable.locked && !writable.locked); }
  };
}

test('serial session acknowledges each physical exit exactly once', async () => {
  const port = simulatedPort();
  const confirmed = [], faults = [];
  let finish;
  const disconnected = new Promise(resolve => { finish = resolve; });
  await openSorterPort(port, () => ({ binId: 3 }), {
    onSorted: decision => confirmed.push(decision), onFault: msg => faults.push(msg),
    onDisconnect: finish
  });
  port.send({ event: 'measurement', id: 1 });
  await setImmediate();
  assert.deepEqual(port.commands, ['HELLO', 'START', 'ROUTE 1 3']);
  assert.deepEqual(confirmed, []);
  port.send({ event: 'sorted', id: 1, binId: 3 });
  port.send({ event: 'sorted', id: 1, binId: 3 });
  await disconnected;
  assert.deepEqual(confirmed, [{ binId: 3 }]);
  assert.match(faults[0], /confirmation/);
  assert.equal(port.commands.at(-1), 'STOP');
});

test('wrong exit and premature second measurement stop a session with no confirmed count', async () => {
  for (const unexpected of [{ event: 'sorted', id: 1, binId: 4 }, { event: 'measurement', id: 2 }]) {
    const port = simulatedPort();
    let finish;
    const disconnected = new Promise(resolve => { finish = resolve; });
    let count = 0;
    await openSorterPort(port, () => ({ binId: 1 }), { onSorted: () => count++, onDisconnect: finish });
    port.send({ event: 'measurement', id: 1 });
    port.send(unexpected);
    await disconnected;
    assert.equal(count, 0);
    assert.equal(port.commands.at(-1), 'STOP');
  }
});

test('manual stop releases locks and is idempotent', async () => {
  const port = simulatedPort();
  const session = await openSorterPort(port, () => ({}));
  await Promise.all([session.close(), session.close()]);
  assert.deepEqual(port.commands, ['HELLO', 'START', 'STOP']);
});

test('USB probe check takes one measurement without feeding or routing', async () => {
  const port = simulatedPort(undefined, true);
  const reading = await openSorterPort(port, m => ({ value: m.resistanceOhms }), {}, { probeOnly: true });
  assert.deepEqual(port.commands, ['HELLO', 'CAL MEASURE', 'STOP']);
  assert.equal(reading.decision.value, 4700);
  assert.equal(reading.measurement.event, 'probeMeasurement');
});

test('probe check releases an older controller without a motion command', async () => {
  const port = simulatedPort();
  await assert.rejects(openSorterPort(port, () => {}, {}, { probeOnly: true }), /CAL MEASURE support/);
  assert.deepEqual(port.commands, ['HELLO']);
});

test('a part already falling at disconnect is counted on its final exit acknowledgement', async () => {
  const port = simulatedPort(send => send({ event: 'sorted', id: 1, binId: 2 }));
  const confirmed = [];
  const session = await openSorterPort(port, () => ({ binId: 2 }), { onSorted: d => confirmed.push(d) });
  port.send({ event: 'measurement', id: 1 });
  await setImmediate();
  await session.close();
  assert.deepEqual(confirmed, [{ binId: 2 }]);
});
