import assert from "node:assert/strict";
import test from "node:test";
import {
  SOCIAL_FLOW_TTL_MS,
  canAutoComplete,
  clearPending,
  submitSocialLaunch,
  readPending,
  savePending,
} from "../../shared/lib/socialFlow.ts";

function memoryStorage() {
  const values = new Map();
  return {
    values,
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
    removeItem: (key) => values.delete(key),
  };
}

const pending = { flow: { flow_id: "flow-1", proof: "proof-1" }, provider: "google" };

test("a pending social flow survives the handoff to the OAuth return tab", () => {
  const storage = memoryStorage();
  savePending(storage, "ss.social.customer", pending, 1_000);
  assert.deepEqual(readPending(storage, "ss.social.customer", 2_000), pending);
});

test("an expired pending flow is discarded instead of resumed", () => {
  const storage = memoryStorage();
  savePending(storage, "key", pending, 1_000);
  const expired = 1_000 + SOCIAL_FLOW_TTL_MS + 1;
  assert.equal(readPending(storage, "key", expired), null);
  assert.equal(storage.values.has("key"), false);
});

test("corrupt stored data does not break sign-in", () => {
  const storage = memoryStorage();
  storage.setItem("key", "{not json");
  assert.equal(readPending(storage, "key"), null);
  assert.equal(storage.values.has("key"), false);

  storage.setItem("key", JSON.stringify({ value: pending }));
  assert.equal(readPending(storage, "key"), null);
});

test("clearPending removes the handoff", () => {
  const storage = memoryStorage();
  savePending(storage, "key", pending);
  clearPending(storage, "key");
  assert.equal(readPending(storage, "key"), null);
});

test("unavailable storage is optional", () => {
  const blocked = {
    getItem() { throw new Error("blocked"); },
    setItem() { throw new Error("blocked"); },
    removeItem() { throw new Error("blocked"); },
  };
  savePending(blocked, "key", pending);
  assert.equal(readPending(blocked, "key"), null);
  clearPending(blocked, "key");
  assert.equal(readPending(null, "key"), null);
});

test("a linked account without a second factor signs in without another click", () => {
  const verified = { verified: true, linked: true, requires_totp: false };
  assert.equal(canAutoComplete(verified), true);
});

test("accounts that still need input keep the dialog interactive", () => {
  assert.equal(canAutoComplete(null), false);
  assert.equal(canAutoComplete({ verified: false, linked: true, requires_totp: false }), false);
  assert.equal(canAutoComplete({ verified: true, linked: false, requires_totp: false }), false, "new accounts need a mobile grant");
  assert.equal(canAutoComplete({ verified: true, linked: true, requires_totp: true }), false, "second factor must be typed");
});

test("profile links and disconnect never complete on their own", () => {
  const verified = { verified: true, linked: true, requires_totp: false };
  assert.equal(canAutoComplete(verified, { accountPath: true }), false);
  assert.equal(canAutoComplete(verified, { disconnect: true }), false);
});

for (const staff of [true, false]) {
  test(`social launch posts once without exposing a credential in the URL (staff=${staff})`, () => {
    const fields = {};
    let submitted = 0;
    const form = {
      append(input) { fields[input.name] = input.value; },
      submit() { submitted++; },
      remove() {},
    };
    const doc = { createElement: tag => tag === "form" ? form : {}, body: { append() {} } };
    const url = "https://api.example/v1/social-auth/launch/state";
    submitSocialLaunch(doc, url, "credential", staff);
    assert.equal(form.method, "post");
    assert.equal(form.action, staff ? "/v1/social-auth/relay" : url);
    assert.equal(submitted, 1);
    assert.deepEqual(fields, { launch_token: "credential", ...(staff ? {state: "state"} : {}) });
  });
}
