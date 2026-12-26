import assert from 'node:assert/strict';
import { getEventListeners } from 'node:events';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import test from 'node:test';
import * as sip from 'sip.js';
import ts from 'typescript';

const require = createRequire(import.meta.url);
function load(file, mocks = {}) {
  const source = readFileSync(new URL(`../src/components/voice/${file}`, import.meta.url), 'utf8');
  const js = ts.transpile(source, { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX });
  const exports = {};
  Function('exports', 'require', js)(exports, name => mocks[name] ?? (name === 'sip.js' ? sip : require(name)));
  return exports;
}

test('real SIP.js managers release only their own window listeners', async t => {
  globalThis.window = new EventTarget();
  t.after(() => { delete globalThis.window; });
  const { createManager } = load('sessionManager.ts');
  const original = window.addEventListener;
  window.addEventListener('online', () => {});
  const create = () => createManager('wss://example.invalid', { userAgentOptions: { logBuiltinEnabled: false, logConfiguration: false } });
  const one = create(), two = create();
  assert.equal(window.addEventListener, original);
  await one.disconnect();
  assert.equal(getEventListeners(window, 'online').length, 2);
  assert.equal(getEventListeners(window, 'beforeunload').length, 1);
  await two.disconnect();
  assert.equal(getEventListeners(window, 'online').length, 1);
  assert.equal(getEventListeners(window, 'beforeunload').length, 0);
});

function renderComponent(file, name, mocks) {
  let index;
  const slots = [];
  const react = {
    ...require('react'),
    useState(initial) {
      const i = index++;
      if (!(i in slots)) slots[i] = typeof initial === 'function' ? initial() : initial;
      return [slots[i], value => { slots[i] = typeof value === 'function' ? value(slots[i]) : value; }];
    },
    useRef(initial) { return slots[index++] ??= { current: initial }; },
    useEffect(fn, deps) {
      const i = index++;
      if (!slots[i] || deps.some((v, n) => v !== slots[i].deps[n])) {
        slots[i]?.stop?.();
        slots[i] = { deps, stop: fn() };
      }
    },
  };
  const component = load(file, { react, './phone': load('phone.ts'), ...mocks })[name];
  return props => { index = 0; return component(props); };
}

function nodes(node) {
  if (Array.isArray(node)) return node.flatMap(nodes);
  if (!node?.props) return [];
  return [node, ...nodes(node.props.children)];
}

test('only one tab owns registration and a waiting tab takes over on release', async t => {
  const previous = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  const queued = [];
  let available = true;
  const locks = {
    request(name, options, callback) {
      if (typeof options === 'function') { callback = options; options = {}; }
      if (options?.ifAvailable) {
        if (!available) return Promise.resolve(callback(null));
        available = false;
        return Promise.resolve(callback({ name }));
      }
      return new Promise(resolve => queued.push({ callback, resolve }));
    },
  };
  Object.defineProperty(globalThis, 'navigator', { value: { locks }, configurable: true });
  t.after(() => {
    if (previous) Object.defineProperty(globalThis, 'navigator', previous);
    else delete globalThis.navigator;
  });
  const { acquireManagerLock } = load('sessionManager.ts');
  const events = [];
  const stopOne = acquireManagerLock('tenant:user', () => events.push('one:leader'), () => events.push('one:waiting'));
  await new Promise(setImmediate);
  const stopTwo = acquireManagerLock('tenant:user', () => events.push('two:leader'), () => events.push('two:waiting'));
  await new Promise(setImmediate);
  assert.deepEqual(events, ['one:leader', 'two:waiting']);
  stopOne();
  const next = queued.shift();
  assert.ok(next);
  next.resolve(next.callback({ name: 'sedasanj-voice:tenant:user' }));
  await new Promise(setImmediate);
  assert.equal(events.at(-1), 'two:leader');
  stopTwo();
});

test('pending ICE locks destination; cancelled INVITE cannot change or hang up next call', async t => {
  globalThis.document = new EventTarget();
  globalThis.AudioContext = class { state = 'suspended'; async resume() {} };
  globalThis.window = Object.assign(new EventTarget(), {
    setTimeout: (fn, ms) => setTimeout(fn, ms).unref(), clearTimeout,
    setInterval: (fn, ms) => setInterval(fn, ms).unref(), clearInterval,
  });
  t.after(() => { delete globalThis.document; delete globalThis.AudioContext; delete globalThis.window; });
  const alerts = [];
  window.isSecureContext = true;
  window.Notification = class {
    static permission = 'granted';
    constructor(_, options) { this.body = options.body; alerts.push(this); }
    close() { this.closed = true; }
  };
  let delegate, resolveIce;
  const calls = [], hungUp = [];
  const phone = {
    async connect() {}, isConnected: () => true, async register() { delegate.onRegistered(); },
    call(uri, _, { requestDelegate }) {
      const call = { uri, requestDelegate };
      calls.push(call);
      delegate.onCallCreated(call);
      return new Promise((_, reject) => { call.reject = reject; });
    },
    async hangup(call) { hungUp.push(call); delegate.onCallHangup(call); },
  };
  const render = renderComponent('Softphone.tsx', 'default', {
    './media': load('media.ts'),
    './incomingNotification': load('incomingNotification.ts'),
    './ContactSummary': { ContactSummary: () => null },
    './VoiceContacts': { default: () => null },
    'react-router-dom': { useSearchParams: () => [new URLSearchParams(), () => {}] },
    '../ProcessingIndicator': { default: () => null },
    './phone': { ...load('phone.ts'), callTone: () => null },
    './sessionManager': {
      acquireManagerLock(_, leader) { leader(); return () => {}; },
      createManager(_, options) { delegate = options.delegate; return { phone, async disconnect() {} }; },
    },
    '../../api': { request: async path => path.endsWith('caller-name') ? { name: 'مریم' } : path.endsWith('ice') ? new Promise(resolve => { resolveIce = resolve; }) :
      { username: 'test', domain: 'test.sedasanj.ir', password: 'dummy', emergency: [] } },
  });
  let target = { number: '101' };
  const ui = () => nodes(render({ target }));
  const press = label => ui().find(n => n.type === 'button' && n.props['aria-label'] === label).props.onClick();
  ui();
  await new Promise(setImmediate);
  assert.equal(typeof resolveIce, 'function');
  const pending = press('تماس');
  target = { number: '202' };
  ui();
  assert.equal(ui().find(n => n.type === 'input').props.value, '101');
  resolveIce([{}]);
  await new Promise(setImmediate);
  assert.match(calls[0].uri, /^sip:101@/);
  await press('قطع تماس');
  const next = { remoteIdentity: { uri: { user: '303' } } };
  delegate.onCallCreated(next);
  assert.equal(alerts.length, 0);
  delegate.onCallReceived(next);
  ui();
  calls[0].requestDelegate.onReject({ message: { statusCode: 487 } });
  calls[0].reject(Error('cancelled'));
  await pending;
  assert.deepEqual(hungUp, [calls[0]]);
  assert.ok(ui().find(n => n.type === 'button' && n.props['aria-label'] === 'پاسخ'));
  assert.equal(alerts.length, 1);
  assert.match(alerts[0].body, /مریم.*303/);
  delegate.onCallHangup(next);
  ui();
  assert.equal(alerts[0].closed, true);
  let answered;
  phone.answer = async call => { answered = call; delegate.onCallAnswered(call); };
  const incoming = { remoteIdentity: { uri: { user: '404' } } };
  delegate.onCallCreated(incoming);
  delegate.onCallReceived(incoming);
  await press('پاسخ');
  assert.equal(answered, incoming);
  let expire;
  const original = window.setTimeout;
  window.setTimeout = (fn, ms) => ms === 3000 ? (expire = fn, 0) : original(fn, ms);
  phone.hangup = () => new Promise(() => {});
  const stale = delegate;
  await press('قطع تماس');
  assert.equal(typeof expire, 'function');
  expire();
  await new Promise(setImmediate);
  assert.notEqual(delegate, stale);
  stale.onCallHangup(incoming);
  assert.ok(ui().some(n => n.props['aria-label'] === 'تماس'));
  void press('تماس');
  resolveIce([{}]);
  await new Promise(setImmediate);
  assert.equal(calls.length, 2);
  delegate.onServerDisconnect();
  delegate.onRegistered();
  resolveIce([{}]);
  assert.ok(ui().some(n => n.props['aria-label'] === 'تماس'));
});

test('operator status recovers, retains call on network error and closes on denied permission', async () => {
  let poll, result;
  class ApiError extends Error { status = 403; }
  const render = renderComponent('VoiceCallButton.tsx', 'VoiceProvider', {
    '../../auth': { useAuth: () => ({ session: { role: 'operator', tenantId: 't', userId: 'u' } }) },
    '../../api': { ApiError, request: async () => { if (result instanceof Error) throw result; return result; } },
    './bridge': { watchBridge(load, update, _, pause) {
      assert.equal(pause, false);
      poll = async value => { result = value; update(await load().catch(() => null)); };
    } },
  });
  const ui = () => render({}).props;
  assert.equal(ui().value, null);
  await poll({ enabled: true, ready: false, reason: 'trunk_unregistered' });
  ui().value('101');
  const message = () => nodes(ui().children[1]).find(n => n.props.role === 'status').props.children;
  assert.match(message(), /ثبت ترانک/);
  await poll({ enabled: true, ready: false, reason: 'untrusted detail' });
  assert.doesNotMatch(message(), /untrusted detail/);
  await poll({ enabled: true, ready: false, reason: 'disabled' });
  assert.match(message(), /غیرفعال/);
  await poll(Error('offline'));
  assert.match(message(), /دوباره تلاش کنید/);
  await poll({ enabled: true, ready: true, extension: '100', registration_revision: 'first' });
  assert.equal(nodes(ui().children[1]).find(n => n.key === 't:u:100').props.registrationRevision, 'first');
  await poll(Error('offline'));
  assert.ok(nodes(ui().children[1]).some(n => n.key === 't:u:100'));
  const phone = nodes(ui().children[1]).find(n => n.key === 't:u:100');
  phone.props.onActive(true);
  await poll({ enabled: true, ready: true, extension: '100', registration_revision: 'second' });
  assert.equal(nodes(ui().children[1]).find(n => n.key === 't:u:100').props.registrationRevision, 'second');
  await poll({ enabled: true, ready: false, extension: '100', reason: 'sync_pending' });
  assert.ok(nodes(ui().children[1]).some(n => n.key === 't:u:100'));
  phone.props.onActive(false);
  assert.ok(!nodes(ui().children[1]).some(n => n.key === 't:u:100'));
  await poll(new ApiError());
  assert.equal(ui().value, null);
  await poll({ enabled: true, ready: true });
  assert.ok(nodes(ui().children[1]).some(n => n.type === 'button' && n.props.title === 'تماس با تلفن سازمان'));
});

test('one ICE lease per owner, soft refresh, hard expiry, cancellation and retry', async t => {
  const { iceLease } = load('media.ts');
  let now = 1000000;
  t.mock.method(Date, 'now', () => now);
  const jobs = [];
  const lease = iceLease(signal => new Promise((resolve, reject) => jobs.push({ signal, resolve, reject })));
  lease.warm();
  const first = lease.get();
  assert.equal(jobs.length, 1);
  const servers = [{ urls: 'turn:public.test' }, { urls: 'turn:internal.test' }];
  jobs[0].resolve(servers);
  assert.equal(await first, servers);
  now += 305000;
  assert.equal(await lease.get(), servers);
  jobs[1].reject({ status: 503 });
  await new Promise(setImmediate);
  now += 180000;
  const expired = lease.get();
  lease.reset();
  assert.equal(jobs[2].signal.aborted, true);
  await assert.rejects(expired, /SS-VOICE-0008/);
  jobs[2].resolve(servers);
  const next = lease.get();
  jobs[3].resolve([]);
  await assert.rejects(next, /SS-VOICE-0008/);
  const retry = lease.get();
  jobs[4].resolve(servers);
  assert.equal(await retry, servers);
});

test('a suspended ICE preload cannot block redial or overwrite a fresh grant after wake', async t => {
  const { iceLease } = load('media.ts');
  let now = 100000;
  t.mock.method(Date, 'now', () => now);
  const jobs = [];
  const lease = iceLease(signal => new Promise(resolve => jobs.push({ signal, resolve })));
  lease.warm();
  now += 605000;
  const next = lease.get();
  assert.equal(jobs.length, 2);
  assert.ok(jobs[0].signal.aborted);
  const fresh = [{ urls: 'turn:fresh.test' }];
  jobs[1].resolve(fresh);
  assert.equal(await next, fresh);
  jobs[0].resolve([{ urls: 'turn:expired.test' }]);
  await new Promise(setImmediate);
  assert.equal(await lease.get(), fresh);
  lease.reset();
  const delayed = lease.get();
  now += 605000;
  jobs[2].resolve([{ urls: 'turn:expired.test' }]);
  await assert.rejects(delayed, /SS-VOICE-0008/);
  const retry = lease.get();
  jobs[3].resolve(fresh);
  assert.equal(await retry, fresh);
});

test('relay SDP, stale microphone permissions and audio-only RTP counters', async t => {
  const pc = Object.assign(new EventTarget(), {
    async getStats() { return [
      { type: 'inbound-rtp', kind: 'video', packetsReceived: 4 },
      { type: 'inbound-rtp', kind: 'audio', packetsReceived: 9 },
      { type: 'outbound-rtp', mediaType: 'audio', packetsSent: 7 },
    ]; },
  });
  let capture, config, body = '', current = true, stopped = false;
  const failures = [];
  const { createMedia, audioPackets } = load('media.ts', { 'sip.js': { Web: {
    defaultSessionDescriptionHandlerFactory(factory) {
      capture = factory;
      return (_, options) => {
        config = options.peerConnectionConfiguration;
        return { peerConnection: pc, async getDescription() { return { body }; }, close() {} };
      };
    },
  } } });
  const servers = [{ urls: 'turn:public.test' }, { urls: 'turn:internal.test' }];
  const handler = createMedia({}, servers, true, () => current, hint => failures.push(hint));
  assert.deepEqual(config, { iceServers: servers, iceTransportPolicy: 'relay' });
  await assert.rejects(handler.getDescription(), /SS-VOICE-0009/);
  assert.match(failures[0], /TURN.*SS-VOICE-0009/);
  body = 'a=candidate:1 1 UDP 1 192.0.2.1 49160 typ relay\r\n';
  assert.equal((await handler.getDescription()).body, body);
  assert.deepEqual(await audioPackets(pc), { sent: 7, received: 9 });
  pc.connectionState = 'failed';
  pc.dispatchEvent(new Event('connectionstatechange'));
  assert.equal(failures.length, 2);
  assert.match(failures[1], /SS-VOICE-0008/);
  const previous = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  Object.defineProperty(globalThis, 'navigator', { configurable: true, value: { mediaDevices: {
    async getUserMedia() { return { getTracks: () => [{ stop() { stopped = true; } }] }; },
  } } });
  t.after(() => previous ? Object.defineProperty(globalThis, 'navigator', previous) : delete globalThis.navigator);
  const late = capture({ audio: true });
  current = false;
  await assert.rejects(late);
  assert.ok(stopped);
  handler.close();
});

test('hung ICE fetch times out and a denied renewal invalidates the cached grant', async t => {
  const { iceLease } = load('media.ts');
  t.mock.timers.enable({ apis: ['Date', 'setTimeout'] });
  const servers = [{ urls: 'turn:example.test' }];
  let requests = 0;
  const lease = iceLease(async () => {
    requests++;
    if (requests === 1) return new Promise(() => {});
    if (requests === 2) return servers;
    throw Object.assign(new Error('denied'), { status: 403 });
  });
  const pending = assert.rejects(lease.get(), /SS-VOICE-0008/);
  t.mock.timers.tick(5000);
  await pending;
  assert.equal(await lease.get(), servers);
  t.mock.timers.tick(300000);
  lease.warm();
  await new Promise(setImmediate);
  await assert.rejects(lease.get(), /denied/);
  assert.equal(requests, 4);
});

test('only the owner refreshes a rotated SIP account, deferring reconnect until the call ends', async t => {
  globalThis.document = new EventTarget();
  globalThis.window = Object.assign(new EventTarget(), {
    setTimeout: (fn, ms) => setTimeout(fn, ms).unref(), clearTimeout,
    setInterval: (fn, ms) => setInterval(fn, ms).unref(), clearInterval,
  });
  t.after(() => { delete globalThis.document; delete globalThis.window; });
  let now = 0;
  t.mock.method(Date, 'now', () => now);
  const clients = [];
  let becomeOwner, disconnects = 0, calls = 0;
  const render = renderComponent('Softphone.tsx', 'default', {
    './media': load('media.ts'),
    './incomingNotification': load('incomingNotification.ts'),
    './ContactSummary': { ContactSummary: () => null },
    './VoiceContacts': { default: () => null },
    'react-router-dom': { useSearchParams: () => [new URLSearchParams(), () => {}] },
    '../ProcessingIndicator': { default: () => null },
    './sessionManager': {
      acquireManagerLock(_, leader, waiting) { waiting(); becomeOwner = leader; return () => {}; },
      createManager(_, options) {
        const client = {
          ...options, connected: true,
          phone: {
            isConnected: () => client.connected,
            async connect() {},
            async register() { options.delegate.onRegistered(); },
            async call() { calls++; },
          },
          async disconnect() { disconnects++; },
        };
        clients.push(client);
        return client;
      },
    },
    '../../api': { request: async path => path.endsWith('ice') ? [{}] :
      { username: 'test', domain: 'test.sedasanj.ir', password: 'dummy', emergency: [] } },
  });
  const flush = () => new Promise(setImmediate);
  const target = { number: '101' };
  const ui = registrationRevision => nodes(render({ target, registrationRevision }));
  ui('a');
  ui('b');
  await flush();
  assert.equal(clients.length, 0);
  becomeOwner();
  await flush();
  ui('b');
  assert.equal(clients.length, 1);
  assert.equal(clients[0].registererOptions.expires, 120);
  assert.equal(clients[0].registererOptions.refreshFrequency, 50);
  ui('c');
  await flush();
  ui('c');
  assert.equal(clients.length, 2);
  const incoming = { remoteIdentity: { uri: { user: '202' } } };
  const { delegate } = clients[1];
  delegate.onCallCreated(incoming);
  delegate.onCallReceived(incoming);
  ui('d');
  delegate.onCallAnswered(incoming);
  ui('e');
  window.dispatchEvent(new Event('online'));
  await flush();
  assert.equal(disconnects, 1);
  assert.equal(clients.length, 2);
  delegate.onCallHangup(incoming);
  ui('e');
  await flush();
  ui('e');
  assert.equal(clients.length, 3);
  assert.equal(disconnects, 2);
  document.dispatchEvent(new Event('visibilitychange'));
  await flush();
  assert.equal(clients.length, 3);
  now += 121000;
  document.dispatchEvent(new Event('visibilitychange'));
  await flush();
  assert.equal(clients.length, 4);
  clients[3].connected = false;
  await ui('e').find(n => n.props['aria-label'] === 'تماس').props.onClick();
  await flush();
  assert.equal(calls, 0);
  assert.equal(clients.length, 5);
  assert.equal(disconnects, 4);
});
