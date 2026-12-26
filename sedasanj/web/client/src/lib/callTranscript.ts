import type { CallDetail, Utterance } from "../types";

const parties: Record<string, [string, string]> = {
  inbound: ["مشتری", "اپراتور"],
  outbound: ["اپراتور", "مشتری"],
  internal: ["همکار تماس‌گیرنده", "همکار پاسخ‌دهنده"],
};

export function presentTranscript(
  turns: Utterance[],
  call: Pick<CallDetail, "direction" | "call_type" | "speaker_mode" | "speaker_labels">,
  mode = call.speaker_mode,
) {
  const mono = mode?.startsWith("mono");
  const pair = call.direction && Object.hasOwn(parties, call.direction)
    ? parties[call.direction]
    : null;
  const identified = !mono && pair && call.call_type === "answered";
  const speakerLabels: Record<number, string> = mono
    ? { 0: "گوینده ۱", 1: "گوینده ۲" }
    : identified
      ? { 0: pair[0], 1: pair[1] }
      : call.speaker_labels;

  // Channel zero is the originator even when the operator placed the call.
  const rightChannel = identified ? 0 : (turns[0]?.channel ?? 0);
  const firstCaller = identified ? turns.findIndex(turn => turn.channel === 0) : -1;
  const conversationTurns = firstCaller > 0
    ? [turns[firstCaller], ...turns.slice(0, firstCaller), ...turns.slice(firstCaller + 1)]
    : turns;
  return { conversationTurns, speakerLabels, rightChannel };
}
