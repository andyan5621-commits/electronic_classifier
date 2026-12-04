// Protocol 1. Keep one measurement in flight until the bin exit beam confirms it.
export async function openSorterPort(port, route, callbacks = {}, { probeOnly = false } = {}) {
  await port.open({ baudRate: 115200 });
  const reader = port.readable.getReader();
  const writer = port.writable.getWriter();
  const encoder = new TextEncoder();
  const decoder = new TextDecoder();
  let state = 'hello';
  let probeRequested = false;
  let pending = null;
  let lastId = 0;
  let pendingAt = 0;
  let lastSeen = Date.now();
  let timer;
  let closing;
  let stopped;
  let receiveTask;
  let writes = Promise.resolve();
  let onReady, onFailed;
  const handshake = new Promise((resolve, reject) => { onReady = resolve; onFailed = reject; });

  function send(command) {
    writes = writes.then(() => writer.write(encoder.encode(command + '\n')));
    return writes;
  }

  function close(issue) {
    if (closing) return closing;
    const finishDrop = !issue && state === 'running';
    state = finishDrop ? 'stopping' : 'closed';
    clearInterval(timer);
    onFailed(issue || new Error('USB session closed.'));
    closing = (async () => {
      let timeout;
      try {
        const ack = new Promise(resolve => { stopped = resolve; });
        if (!probeOnly || probeRequested) await send('STOP');
        if (finishDrop) {
          // Firmware completes a release already in progress before acknowledging STOP.
          const clean = await Promise.race([ack, new Promise(resolve => {
            timeout = setTimeout(() => resolve(false), 3500);
          })]);
          if (!clean) callbacks.onFault?.('Stop was not confirmed. Inspect the nest and bins before restarting.');
        }
      } catch {
        if (finishDrop) callbacks.onFault?.('USB connection lost while stopping. Check the bins.');
      } finally {
        clearTimeout(timeout);
        state = 'closed';
      }
      try { await reader.cancel(); } catch { /* unplugged */ }
      await receiveTask;
      reader.releaseLock();
      writer.releaseLock();
      try { await port.close(); } catch { /* unplugged */ }
      callbacks.onDisconnect?.();
    })();
    if (issue) callbacks.onFault?.(issue.message);
    return closing;
  }

  async function handle(event) {
    lastSeen = Date.now();
    if (event.event === 'fault') throw new Error(event.message || 'Sorter fault.');
    if (event.event === 'ready') {
      if (event.protocol !== 1) throw new Error('Unsupported sorter protocol.');
      if (event.running) throw new Error('Sorter is already running. Inspect the station before reconnecting.');
      if (state === 'starting') return; // boot announcement and HELLO response can be adjacent
      if (state !== 'hello') throw new Error('The controller restarted during a batch.');
      if (probeOnly && !event.probeCheck) throw new Error('Upload the firmware with CAL MEASURE support before using the probe check.');
      state = 'starting';
      probeRequested = probeOnly;
      await send(probeOnly ? 'CAL MEASURE' : 'START');
    } else if (probeOnly) {
      if (state !== 'starting' || event.event !== 'probeMeasurement') throw new Error('Unexpected event during the probe check.');
      state = 'sampled';
      onReady({ measurement: event, decision: route(event) });
    } else if (event.event === 'started') {
      if (state !== 'starting') throw new Error('Unexpected start acknowledgement.');
      state = 'running';
      callbacks.onStatus?.('Sorter connected. Waiting for a part.');
      onReady();
    } else if (event.event === 'measurement') {
      if (state === 'stopping') return;
      if (state !== 'running' || pending || !Number.isSafeInteger(event.id) || event.id <= lastId) {
        throw new Error('Unexpected measurement sequence. Inspect the test nest.');
      }
      lastId = event.id;
      const decision = route(event);
      pending = { id: event.id, decision };
      pendingAt = Date.now();
      callbacks.onMeasurement?.(event, decision);
      await send(`ROUTE ${event.id} ${decision.binId}`);
    } else if (event.event === 'sorted') {
      if (!['running', 'stopping'].includes(state) || !pending || event.id !== pending.id || event.binId !== pending.decision.binId) {
        throw new Error('Bin confirmation did not match the pending route.');
      }
      const { decision } = pending;
      pending = null;
      callbacks.onSorted?.(decision);
    } else if (event.event === 'stopped') {
      if (state === 'stopping') {
        stopped(true);
        return;
      }
      throw new Error('The controller stopped. Check the sorter before reconnecting.');
    }
  }

  receiveTask = (async () => {
    let buffer = '';
    try {
      while (state !== 'closed') {
        const { value, done } = await reader.read();
        if (state === 'closed') break;
        if (done) throw new Error('USB device disconnected.');
        buffer += decoder.decode(value, { stream: true });
        let newline;
        while (state !== 'closed' && (newline = buffer.indexOf('\n')) >= 0) {
          const line = buffer.slice(0, newline).trim();
          buffer = buffer.slice(newline + 1);
          if (line.length > 4096) throw new Error('Invalid serial frame size.');
          if (line) await handle(JSON.parse(line));
        }
        if (buffer.length > 4096) throw new Error('Serial device sent an unterminated frame.');
      }
    } catch (error) {
      if (state === 'stopping') stopped(false);
      else if (state !== 'closed') void close(error);
    }
  })();
  const openedAt = Date.now();
  timer = setInterval(() => {
    if (probeOnly && state === 'starting' && Date.now() - openedAt > 17000) {
      void close(new Error('Probe measurement timed out. Inspect the wiring and disconnect the part after discharge.'));
    } else if ((state === 'hello' || (!probeOnly && state === 'starting')) && Date.now() - openedAt > 8000) {
      void close(new Error('Controller handshake timed out. Check the port and firmware.'));
    } else if (state === 'running' && (Date.now() - lastSeen > 12000 || (pending && Date.now() - pendingAt > 15000))) {
      void close(new Error('Controller timed out. Check the chute before resuming.'));
    } else if (state === 'hello' || state === 'running') {
      void send(state === 'hello' ? 'HELLO' : 'PING').catch(error => close(error));
    }
  }, 1500);
  void send('HELLO').catch(error => close(error));
  try {
    const reading = await handshake;
    if (probeOnly) {
      await close();
      return reading;
    }
    return { close: () => close() };
  } catch (error) {
    await close();
    throw error;
  }
}
