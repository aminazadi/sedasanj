import assert from "node:assert/strict";
import test from "node:test";
import { presentTranscript } from "../src/lib/callTranscript.ts";

const call = {
  call_type: "answered", direction: "outbound", speaker_mode: "dual_channel",
  speaker_labels: { 0: "اپراتور", 1: "مشتری" },
};
const response = { channel: 1, t_start_ms: 1000, t_end_ms: 14000, text: "بفرمایید" };
const opening = { channel: 0, t_start_ms: 3000, t_end_ms: 4000, text: "سلام" };
const next = { ...opening, t_start_ms: 8000, t_end_ms: 10000, text: "خوبی؟" };
const turns = Object.freeze([response, opening, next]);

for (const [direction, caller, callee] of [
  ["inbound", "مشتری", "اپراتور"],
  ["outbound", "اپراتور", "مشتری"],
  ["internal", "همکار تماس‌گیرنده", "همکار پاسخ‌دهنده"],
]) {
  test(direction + " keeps the caller on the right when the other party speaks first", () => {
    const result = presentTranscript(turns, { ...call, direction });
    assert.equal(result.rightChannel, 0);
    assert.deepEqual(result.speakerLabels, { 0: caller, 1: callee });
    assert.deepEqual(result.conversationTurns, turns);
    assert.equal(result.conversationTurns[0].t_start_ms, 1000);
  });
}

test("switching mono and stereo revisions changes attribution without reordering", () => {
  const mono = presentTranscript(turns, call, "mono_diarized");
  assert.equal(mono.rightChannel, 1);
  assert.equal(mono.speakerLabels[1], "گوینده ۲");
  assert.deepEqual(mono.conversationTurns, turns);
  const stereo = presentTranscript(turns, {
    ...call, speaker_mode: "mono_unknown", speaker_labels: mono.speakerLabels,
  }, "dual_channel");
  assert.equal(stereo.speakerLabels[0], "اپراتور");
  assert.deepEqual(stereo.conversationTurns[0], response);
});

test("unknown directions, voicemail and incomplete conversations retain timing", () => {
  for (const overrides of [{ direction: null }, { call_type: "voicemail" }]) {
    assert.deepEqual(presentTranscript(turns, { ...call, ...overrides }).conversationTurns, turns);
  }
  for (const items of [[], [response], [opening], [opening, next]]) {
    assert.deepEqual(presentTranscript(items, call).conversationTurns, items);
  }
});

for (const direction of ["inbound", "outbound"]) {
  test(direction + " interleaves both interruptions inside the customer's 1–14s segment", () => {
    const channel = direction === "inbound" ? 0 : 1;
    const customer = { ...response, channel, text: "جانم بفرمایید. سلام علیکم، ممنونم قربان، چرا امیرجان شروعش کردی؟", uncertain: true };
    const operator = [opening, next].map(item => ({ ...item, channel: 1 - channel }));
    const { conversationTurns: result, speakerLabels } = presentTranscript([customer, ...operator], { ...call, direction });
    assert.equal(speakerLabels[channel], "مشتری");
    assert.deepEqual(result.map(t => [t.t_start_ms, t.t_end_ms]), [
      [1000, 3000], [3000, 4000], [4000, 8000], [8000, 10000], [10000, 14000],
    ]);
    assert.deepEqual(result.filter(t => !t.estimated), operator);
    const parts = result.filter(t => t.estimated);
    assert.equal(parts[0].text, "جانم بفرمایید.");
    assert.equal(parts.map(t => t.text).join(" "), customer.text);
    assert.ok(parts.every(t => t.channel === channel && t.uncertain));
    assert.equal(customer.t_end_ms, 14000);
  });
}

test("crossing, simultaneous and zero-length spans do not force a split", () => {
  const long = { ...response, text: "سلام وقت شما بخیر" };
  for (const other of [{ ...opening, t_end_ms: 15000 }, { ...opening, t_end_ms: 3000 }]) {
    assert.deepEqual(presentTranscript([long, other], call).conversationTurns, [long, other]);
  }
  const tied = { ...opening, t_start_ms: 1000 };
  assert.deepEqual(presentTranscript([tied, long], call).conversationTurns, [tied, long]);
});

test("voicemail is unchanged and diarized mono can interleave without assigning roles", () => {
  const rows = [{ ...response, text: "سلام وقت شما بخیر" }, opening];
  assert.deepEqual(presentTranscript(rows, { ...call, call_type: "voicemail" }).conversationTurns, rows);
  const mono = presentTranscript(rows, call, "mono_diarized");
  assert.equal(mono.conversationTurns.length, 3);
  assert.equal(mono.speakerLabels[1], "گوینده ۲");
});

test("two close interruptions stay separate even with unsorted input", () => {
  const long = { ...response, text: "صبح بخیر. سلام. حال شما چطور است؟" };
  const second = { ...next, t_start_ms: 4900, t_end_ms: 6300 };
  const result = presentTranscript([second, opening, long], call);
  assert.deepEqual(result.conversationTurns.map(t => t.channel), [1, 0, 1, 0, 1]);
  assert.equal(presentTranscript([second, opening], call).conversationTurns.length, 1);
});
