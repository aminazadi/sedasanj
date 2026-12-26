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
  test(direction + " puts the caller first on the right without grouping later turns", () => {
    const result = presentTranscript(turns, { ...call, direction });
    assert.equal(result.rightChannel, 0);
    assert.deepEqual(result.speakerLabels, { 0: caller, 1: callee });
    assert.deepEqual(result.conversationTurns, [opening, response, next]);
    assert.equal(result.conversationTurns[0].t_start_ms, 3000);
  });
}

test("switching mono and stereo revisions changes attribution and ordering together", () => {
  const mono = presentTranscript(turns, call, "mono_diarized");
  assert.equal(mono.rightChannel, 1);
  assert.equal(mono.speakerLabels[1], "گوینده ۲");
  assert.deepEqual(mono.conversationTurns, turns);
  const stereo = presentTranscript(turns, {
    ...call, speaker_mode: "mono_unknown", speaker_labels: mono.speakerLabels,
  }, "dual_channel");
  assert.equal(stereo.speakerLabels[0], "اپراتور");
  assert.equal(stereo.conversationTurns[0], opening);
});

test("unknown directions, voicemail and incomplete conversations retain timing", () => {
  for (const overrides of [{ direction: null }, { call_type: "voicemail" }]) {
    assert.deepEqual(presentTranscript(turns, { ...call, ...overrides }).conversationTurns, turns);
  }
  for (const items of [[], [response], [opening], [opening, next]]) {
    assert.deepEqual(presentTranscript(items, call).conversationTurns, items);
  }
});
