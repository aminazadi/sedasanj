import assert from "node:assert/strict";
import test from "node:test";
import {
  SOCIAL_FLOW_TTL_MS,
  clearPending,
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
