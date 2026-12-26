import assert from "node:assert/strict";
import test from "node:test";
import { callContactNumber } from "../src/lib/callContact.mjs";

test("prefill the external party with normalized digits", () => {
  const call = { caller_number: "+989121234567", dialed_number: "۰۲۱۱۲۳۴۵۶۷۸" };
  assert.equal(callContactNumber({ ...call, direction: "inbound", dialed_name: "Desk" }), "09121234567");
  assert.equal(callContactNumber({ ...call, direction: "outbound", caller_name: "Desk" }), "02112345678");
});

test("omit known parties, internal calls, demos and unusable numbers", () => {
  const call = { caller_number: "09121234567", dialed_number: "101" };
  for (const patch of [
    { caller_name: "Customer" }, { direction: "outbound", dialed_name: "Customer" },
    { direction: "internal" }, { voicemail_context: "quick_demo" },
    { caller_number: "anonymous" }, { caller_number: null },
  ]) assert.equal(callContactNumber({ ...call, ...patch }), null);
});
