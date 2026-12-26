import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import ts from 'typescript';

const source = readFileSync(new URL('../src/components/voice/incomingNotification.ts', import.meta.url), 'utf8');
const js = ts.transpile(source, { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 });
const { notifyIncoming, notifyCaller, requestOnPanelLoad, enableNotifications, notificationPermission } = await import('data:text/javascript,' + encodeURIComponent(js));

test('panel load requests permission once and a click focuses the original tab', async () => {
  const events = [];
  let current;
  globalThis.window = {
    isSecureContext: true,
    focus() { events.push('focus'); },
    Notification: class {
      static permission = 'default';
      static async requestPermission() { events.push('request'); return this.permission = 'granted'; }
      constructor(title) { current = this; events.push(title); }
      close() { events.push('close'); }
    },
  };
  assert.equal(notifyIncoming(assert.fail, assert.fail, '101'), undefined);
  assert.deepEqual(events, []);
  await Promise.all([requestOnPanelLoad(), requestOnPanelLoad()]);
  assert.equal(notificationPermission(), 'granted');
  notifyIncoming(() => events.push('reveal'), assert.fail, '101');
  current.onclick();
  assert.deepEqual(events, ['request', 'تماس ورودی', 'focus', 'reveal', 'close']);
  assert.equal(current.onclick, null);
  const stop = notifyIncoming(assert.fail, assert.fail, '101');
  stop();
  assert.equal(current.onclick, null);
  assert.equal(events.at(-1), 'close');
});

test('blocked and unsupported environments leave ringing alone', async () => {
  globalThis.window = { isSecureContext: true };
  assert.equal(notificationPermission(), 'unsupported');
  window.Notification = class {
    static permission = 'denied';
    constructor() { throw new TypeError(); }
  };
  assert.equal(await enableNotifications(), 'denied');
  assert.equal(notifyIncoming(assert.fail, assert.fail, '101'), undefined);
  window.Notification.permission = 'granted';
  let failed = false;
  notifyIncoming(assert.fail, () => { failed = true; }, '101');
  assert.ok(failed);
});

test('lookup failure shows the number and late results cannot reopen a cancelled call', async () => {
  const messages = [];
  globalThis.window = { isSecureContext: true, Notification: class {
    static permission = 'granted';
    constructor(_, options) { messages.push(options.body); }
    close() {}
  } };
  const cancel = notifyCaller('1001', async () => ({ name: 'old' }), assert.fail, assert.fail);
  cancel();
  notifyCaller('09121234567', async () => { throw Error('offline'); }, assert.fail, assert.fail);
  await new Promise(setImmediate);
  assert.equal(messages.length, 1);
  assert.match(messages[0], /09121234567/);
});

test('slow phonebook lookup falls back once and aborts the pending request', async () => {
  const messages = [];
  globalThis.window = { isSecureContext: true, Notification: class {
    static permission = 'granted';
    constructor(_, options) { messages.push(options.body); }
    close() {}
  } };
  let finish, signal;
  notifyCaller('303', value => {
    signal = value;
    return new Promise(resolve => { finish = resolve; });
  }, assert.fail, assert.fail);
  await new Promise(resolve => setTimeout(resolve, 850));
  assert.ok(signal.aborted);
  finish({ name: 'late' });
  await new Promise(setImmediate);
  assert.equal(messages.length, 1);
  assert.match(messages[0], /303/);
});
