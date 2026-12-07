import assert from "node:assert/strict";
import test from "node:test";
import { orderProcessingEvents, processingEventState } from "../src/components/timelineUtils.mjs";

test("processing events are ordered by time without modifying the input", () => {
  const events = [{ id: "b", created_at: "2026-01-02T00:00:00Z" }, { id: "a", created_at: "2026-01-01T00:00:00Z" }];
  assert.deepEqual(orderProcessingEvents(events).map((event) => event.id), ["a", "b"]);
  assert.equal(events[0].id, "b");
});

test("call and meeting statuses distinguish active, retrying and completed stages", () => {
  assert.equal(processingEventState({ status: "receiving" }).tone, "active");
  assert.equal(processingEventState({ status: "stored" }).tone, "success");
  assert.equal(processingEventState({ status: "processing" }).tone, "active");
  assert.equal(processingEventState({ status: "failed_retryable" }).tone, "warning");
  assert.equal(processingEventState({ status: "failed_terminal" }).tone, "error");
  assert.equal(processingEventState({ status: "complete" }).tone, "success");
  assert.equal(processingEventState({ status: "running", level: "success" }).tone, "success");
});
