import assert from 'node:assert/strict';
import { spawn, execFileSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve, dirname } from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';
import { routeMeasurement } from '../lib/station.js';

const root = fileURLToPath(new URL('../', import.meta.url));
const output = await mkdtemp(join(tmpdir(), 'benchsort-controller-'));
const executable = join(output, process.platform === 'win32' ? 'scenario.exe' : 'scenario');
const windowsCompiler = 'C:/msys64/ucrt64/bin/g++.exe';
const compiler = process.env.CXX || (process.platform === 'win32' && existsSync(windowsCompiler) ? windowsCompiler : 'g++');
const fixture = resolve(root, 'tools/firmware-test');

async function exercise(mode, bin) {
  const cpu = spawn(executable, [mode, String(bin)], { stdio: ['pipe', 'pipe', 'inherit'], timeout: 10000 });
  const finished = new Promise((ok, fail) => {
    cpu.once('error', fail);
    cpu.once('close', (code, signal) => code === 0 ? ok() : fail(Error('Simulator exited: ' + (signal || code))));
  });
  const events = [];
  let decision;
  for await (const line of createInterface({ input: cpu.stdout })) {
    const event = JSON.parse(line);
    if (event.event === 'pong') continue;
    events.push(event);
    if (['measurement', 'probeMeasurement'].includes(event.event)) {
      decision = routeMeasurement(event);
      if (event.event === 'measurement') cpu.stdin.end(`ROUTE ${event.id} ${decision.binId}\n`);
    }
  }
  await finished;
  const names = events.map(e => e.event);
  if (mode === 'probe' || mode === 'openProbe') {
    assert.deepEqual(names, ['ready', 'probeMeasurement']);
  } else if (mode === 'liftJam') {
    assert.deepEqual(names, ['ready', 'started', 'fault']);
    assert.match(events.at(-1).message, /throat/);
  } else if (mode === 'wrongExit' || mode === 'selectorError') {
    assert.deepEqual(names, ['ready', 'started', 'measurement', 'fault']);
    assert.match(events.at(-1).message, mode === 'wrongExit' ? /unexpected exit/i : /settle/i);
  } else {
    assert.deepEqual(names, ['ready', 'started', 'measurement', 'sorted']);
    assert.equal(events.at(-1).binId, bin);
  }
  if (decision) assert.equal(decision.binId, bin);
  console.log(`Passed ${mode}, box ${bin}`);
}

try {
  const args = ['-std=c++17', '-O2', '-I' + fixture, '-I' + join(root, 'firmware/electronic_sorter'),
    join(fixture, 'scenario.cpp'), '-o', executable];
  if (process.platform === 'win32') args.unshift('-static');
  const env = { ...process.env };
  if (process.platform === 'win32' && dirname(compiler) !== '.') env.PATH = dirname(compiler) + ';' + process.env.PATH;
  execFileSync(compiler, args, { stdio: 'inherit', env });
  for (const mode of ['sort', 'probe']) {
    for (let bin = 0; bin <= 6; bin++) await exercise(mode, bin);
  }
  await exercise('openProbe', 0);
  for (const mode of ['slowLift', 'liftJam', 'wrongExit', 'selectorError']) await exercise(mode, 3);
} finally {
  await rm(output, { recursive: true, force: true });
}
