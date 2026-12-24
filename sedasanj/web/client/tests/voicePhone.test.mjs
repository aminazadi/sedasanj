import assert from 'node:assert/strict';
import test from 'node:test';
import { readFile } from 'node:fs/promises';
import ts from 'typescript';

const source = await readFile(new URL('../src/components/voice/phone.ts', import.meta.url), 'utf8');
const js = ts.transpile(source, { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 });
const { blockedDestination, callTone, dialLead, dialNumber, dialPlan, dialUri, dtmf, formatDuration, probeIceServer, rejection, progress, selectIceServers, tone } = await import(`data:text/javascript,${encodeURIComponent(js)}`);

const code = await readFile(new URL('../src/components/voice/bridge.ts', import.meta.url), 'utf8');
const { watchBridge, hintLabel } = await import(`data:text/javascript,${encodeURIComponent(ts.transpile(code, { module: ts.ModuleKind.ESNext }))}`);

test('PBX hints preserve combinations and distinguish idle from unknown', () => {
  for (const state of [undefined, -2, -1, 32, null]) assert.equal(hintLabel(state), 'نامشخص');
  assert.equal(hintLabel(0), 'آزاد');
  assert.equal(hintLabel(9), 'در حال استفاده، در حال زنگ خوردن');
  assert.equal(hintLabel(22), 'اشغال، خارج از دسترس، در حالت انتظار');
});

test('presence clears stale snapshots on failure and pauses while hidden', async t => {
  let tick;
  globalThis.window = {
    setTimeout(fn, ms) { assert.equal(ms, 3000); tick = fn; return 1; },
    clearTimeout(id) { if (id === 1) tick = undefined; },
  };
  globalThis.document = new EventTarget();
  const updates = [];
  const stop = watchBridge(async () => {
    if (updates.length) throw Error('offline');
    return { states: { '101': 0 } };
  }, value => updates.push(value), 3000);
  t.after(() => { stop(); delete globalThis.window; delete globalThis.document; });
  await new Promise(setImmediate);
  await tick();
  document.hidden = true;
  document.dispatchEvent(new Event('visibilitychange'));
  assert.equal(tick, undefined);
  assert.deepEqual(updates, [{ states: { '101': 0 } }, null, undefined]);
});

test('bridge hides stale status, refreshes on return and stops on unmount', async t => {
  globalThis.window = globalThis;
  globalThis.document = new EventTarget();
  const updates = [];
  const pending = [];
  const stop = watchBridge(signal => new Promise(resolve => pending.push({ resolve, signal })), value => updates.push(value));
  t.after(() => { stop(); delete globalThis.window; delete globalThis.document; });
  function hide(hidden) {
    document.hidden = hidden;
    document.dispatchEvent(new Event('visibilitychange'));
  }
  hide(true);
  assert.equal(pending[0].signal.aborted, true);
  hide(false);
  pending[1].resolve({ online: true, host_uuid: 'current' });
  pending[0].resolve({ online: false, host_uuid: 'stale' });
  await new Promise(setImmediate);
  assert.deepEqual(updates, [undefined, { online: true, host_uuid: 'current' }]);
  stop();
  hide(false);
  assert.equal(pending.length, 2);
});

test('voice accepts localized numeric destinations but blocks feature codes and unsafe targets', () => {
  assert.equal(dialNumber('۰۹۱۲-٣٤٥ ٦٧٨٩'), '09123456789');
  assert.equal(dialNumber('+44 (123)'), '+44123');
  assert.equal(dialNumber('0044123'), '0044123');
  assert.equal(dialUri('*21#', 'pbx.example'), 'sip:*21%23@pbx.example');
  for (const raw of ['۱۱۰', '٠١١٥', '112', '125', '999', '+999', '000', '*21#', '#21#', '*97', '*911#', '#110', '+911', '00112',
    '123@host', '111\r\nX', '', '*#', '1'.repeat(33)]) {
    assert.equal(dialNumber(raw), '', raw);
  }
  assert.equal(blockedDestination(dialNumber('998'), ['998']), true);
  assert.equal(blockedDestination(dialNumber('1001'), []), false);
  assert.equal(blockedDestination(dialNumber('+44123'), []), false);
  assert.equal(blockedDestination(dialNumber('*21#'), []), true);
  assert.equal(blockedDestination('', []), true);
});

test('ringback stops on media and late progress cannot reopen a finished call', () => {
  assert.equal(progress('dialing', 100, false), 'dialing');
  for (const code of [180, 183]) {
    assert.ok(tone(progress('dialing', code, false)));
    assert.equal(tone(progress('ringing', code, true)), null);
    for (const state of ['connected', 'ended', 'busy', 'incoming', 'held']) assert.equal(progress(state, code, true), state);
  }
});

test('call duration is shown as mm:ss and grows past an hour', () => {
  assert.equal(formatDuration(0), '00:00');
  assert.equal(formatDuration(9), '00:09');
  assert.equal(formatDuration(65), '01:05');
  assert.equal(formatDuration(600), '10:00');
  assert.equal(formatDuration(3661), '1:01:01');
  assert.equal(formatDuration(-5), '00:00');
  assert.equal(formatDuration(12.9), '00:12');
});

test('busy, congestion, cancellation and rejection produce distinct outcomes', () => {
  assert.equal(rejection(486), 'busy');
  assert.equal(rejection(600), 'busy');
  assert.equal(rejection(603), 'rejected');
  assert.equal(rejection(487), 'ended');
  assert.notDeepEqual(tone(rejection(486)), tone(rejection(503)));
  assert.equal(tone('connected'), null);
  assert.deepEqual(callTone('earlyMedia'), tone('ringing'));
  assert.equal(callTone('connected'), null);
});

test('ICE server selection skips unreachable TURN servers', async () => {
  const servers = [
    { urls: ['turn:turn.sedasanj.ir:3478?transport=udp'], username: 'u', credential: 'c' },
    { urls: ['turn:172.29.47.88:3478?transport=udp'], username: 'u', credential: 'c' },
  ];
  const asked = [];
  const internal = await selectIceServers(servers, async server => {
    asked.push(server.urls[0]);
    return server.urls[0].includes('172.29.47.88');
  });
  assert.deepEqual(asked, [servers[0].urls[0], servers[1].urls[0]]);
  assert.deepEqual(internal, [servers[1]]);
  assert.deepEqual(await selectIceServers(servers, async server => server === servers[0]), [servers[0]]);
  assert.deepEqual(await selectIceServers(servers, async () => false), servers);
  assert.deepEqual(await selectIceServers([servers[0]], async () => { throw Error('probe skipped'); }), [servers[0]]);
});

test('ICE probe resolves on the first relay candidate and closes the peer connection', async t => {
  const connections = [];
  class FakePeerConnection {
    constructor(config) { this.config = config; this.closed = false; connections.push(this); }
    createDataChannel() {}
    async createOffer() { return { type: 'offer', sdp: 'v=0' }; }
    async setLocalDescription() {}
    close() { this.closed = true; }
  }
  globalThis.RTCPeerConnection = FakePeerConnection;
  t.after(() => { delete globalThis.RTCPeerConnection; });
  const pending = probeIceServer({ urls: ['turn:example.test:3478'] }, 50);
  const pc = connections[0];
  assert.equal(pc.config.iceTransportPolicy, 'relay');
  assert.deepEqual(pc.config.iceServers, [{ urls: ['turn:example.test:3478'] }]);
  pc.onicecandidate({ candidate: { type: 'host', candidate: 'candidate:1 1 udp 1 127.0.0.1 1 typ host' } });
  pc.onicecandidate({ candidate: { type: 'relay', candidate: 'candidate:2 1 udp 1 1.2.3.4 5 typ relay raddr 0.0.0.0 rport 0' } });
  assert.equal(await pending, true);
  assert.equal(pc.closed, true);
  const failed = probeIceServer({ urls: ['turn:unreachable.test:3478'] }, 20);
  assert.equal(await failed, false);
  assert.equal(connections[1].closed, true);
});

test('every keypad key has its own DTMF pair and the dial plan replays them in order', () => {
  const keys = '123456789*0#';
  const pairs = keys.split('').map(dtmf);
  assert.equal(pairs.filter(pair => pair.length === 2).length, keys.length);
  assert.equal(new Set(pairs.map(pair => pair.join('/'))).size, keys.length);
  assert.deepEqual(dtmf('1'), [697, 1209]);
  assert.deepEqual(dtmf('0'), [941, 1336]);
  assert.deepEqual(dtmf('+'), []);
  const plan = dialPlan('10+2');
  assert.deepEqual(plan.steps.map(step => step.at), [0, 0.24, 0.42, 0.78]);
  assert.deepEqual(plan.steps.map(step => step.hz), [dialLead, dtmf('1'), dtmf('0'), dtmf('2')]);
  assert.equal(plan.ringAt, 0.96);
  assert.deepEqual(dialPlan('').steps, []);
  assert.equal(dialPlan('').ringAt, 0);
});
