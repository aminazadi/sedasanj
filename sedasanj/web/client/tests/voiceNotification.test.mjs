import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import ts from 'typescript';

const source = readFileSync(new URL('../src/components/voice/incomingNotification.ts', import.meta.url), 'utf8');
const js = ts.transpile(source, { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 });
const { notifyIncoming, enableNotifications, notificationPermission } = await import('data:text/javascript,' + encodeURIComponent(js));

test('only an explicit gesture requests permission and a click focuses the original tab', async () => {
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
  assert.equal(notifyIncoming(assert.fail, assert.fail), undefined);
  assert.deepEqual(events, []);
  assert.equal(await enableNotifications(), 'granted');
  notifyIncoming(() => events.push('reveal'), assert.fail);
  current.onclick();
  assert.deepEqual(events, ['request', 'تماس ورودی', 'focus', 'reveal', 'close']);
  assert.equal(current.onclick, null);
  const stop = notifyIncoming(assert.fail, assert.fail);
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
  assert.equal(notifyIncoming(assert.fail, assert.fail), undefined);
  window.Notification.permission = 'granted';
  let failed = false;
  notifyIncoming(assert.fail, () => { failed = true; });
  assert.ok(failed);
});
