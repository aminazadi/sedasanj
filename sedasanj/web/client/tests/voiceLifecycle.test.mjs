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
  globalThis.AudioContext = class { state = 'running'; async resume() {} };
  globalThis.window = Object.assign(new EventTarget(), { setTimeout, clearTimeout });
  t.after(() => { delete globalThis.AudioContext; delete globalThis.window; });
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
    async connect() {}, async register() { delegate.onRegistered(); },
    call(uri, _, { requestDelegate }) {
      const call = { uri, requestDelegate };
      calls.push(call);
      delegate.onCallCreated(call);
      return new Promise((_, reject) => { call.reject = reject; });
    },
    async hangup(call) { hungUp.push(call); delegate.onCallHangup(call); },
  };
  const render = renderComponent('Softphone.tsx', 'default', {
    './incomingNotification': load('incomingNotification.ts'),
    './ContactSummary': { ContactSummary: () => null },
    './VoiceContacts': { default: () => null },
    'react-router-dom': { useSearchParams: () => [new URLSearchParams(), () => {}] },
    '../ProcessingIndicator': { default: () => null },
    './phone': { ...load('phone.ts'), callTone: () => null },
    './sessionManager': {
      acquireManagerLock(_, leader) { leader(); return () => {}; },
      createManager(_, options) { delegate = options.delegate; return { phone }; },
    },
    '../../api': { request: async path => path.endsWith('caller-name') ? { name: 'مریم' } : path.endsWith('ice') ? new Promise(resolve => { resolveIce = resolve; }) :
      { username: 'test', domain: 'test.sedasanj.ir', password: 'dummy', emergency: [] } },
  });
  let target = { number: '101' };
  const ui = () => nodes(render({ target }));
  const press = label => ui().find(n => n.type === 'button' && n.props['aria-label'] === label).props.onClick();
  ui();
  await new Promise(setImmediate);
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
  await poll({ enabled: true, ready: true, extension: '100' });
  assert.ok(nodes(ui().children[1]).some(n => n.key === 't:u:100'));
  await poll(Error('offline'));
  assert.ok(nodes(ui().children[1]).some(n => n.key === 't:u:100'));
  await poll(new ApiError());
  assert.equal(ui().value, null);
  await poll({ enabled: true, ready: true });
  assert.ok(nodes(ui().children[1]).some(n => n.type === 'button' && n.props.title === 'تماس با تلفن سازمان'));
});
