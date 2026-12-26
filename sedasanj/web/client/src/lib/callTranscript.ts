import type { CallDetail, Utterance } from "../types";

const TURN_MERGE_GAP_MS = 1200;

function cleanTranscriptText(value: string): string {
  return value.replace(/\s+/g, " ").trim();
}

export function buildConversationTurns(utterances: Utterance[], preserveInterruptions = false): Utterance[] {
  const ordered = [...utterances].sort(
    (left, right) => left.t_start_ms - right.t_start_ms || left.channel - right.channel,
  );
  const turns: Utterance[] = [];
  const activeUntil = new Map<number, number>();
  for (const utterance of ordered) {
    const text = cleanTranscriptText(utterance.text);
    if (!text) continue;
    const current = { ...utterance, text };
    const previous = turns.at(-1);
    const interrupted = preserveInterruptions && previous && current.t_start_ms > previous.t_end_ms &&
      (activeUntil.get(1 - current.channel) ?? 0) > previous.t_end_ms;
    activeUntil.set(current.channel, Math.max(activeUntil.get(current.channel) ?? 0, current.t_end_ms));
    if (
      previous && !interrupted &&
      previous.channel === current.channel &&
      current.t_start_ms <= previous.t_end_ms + TURN_MERGE_GAP_MS
    ) {
      const overlaps = current.t_start_ms <= previous.t_end_ms;
      const mergedText =
        overlaps && (current.text === previous.text || previous.text.endsWith(current.text))
          ? previous.text
          : overlaps && current.text.startsWith(previous.text)
            ? current.text
            : `${previous.text} ${current.text}`;
      turns[turns.length - 1] = {
        ...previous,
        t_end_ms: Math.max(previous.t_end_ms, current.t_end_ms),
        text: mergedText,
        uncertain: previous.uncertain || current.uncertain,
      };
    } else {
      turns.push(current);
    }
  }
  return turns;
}

const parties: Record<string, [string, string]> = {
  inbound: ["مشتری", "اپراتور"],
  outbound: ["اپراتور", "مشتری"],
  internal: ["همکار تماس‌گیرنده", "همکار پاسخ‌دهنده"],
};

export function presentTranscript(
  utterances: Utterance[],
  call: Pick<CallDetail, "direction" | "call_type" | "speaker_mode" | "speaker_labels">,
  mode = call.speaker_mode,
) {
  const turns = buildConversationTurns(utterances, call.call_type === "answered");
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
  const conversationTurns: DisplayTurn[] = call.call_type === "answered" ? interleaveTurns(turns) : turns;
  return { conversationTurns, speakerLabels, rightChannel };
}

type DisplayTurn = Utterance & { estimated?: boolean };
type Span = Pick<Utterance, "t_start_ms" | "t_end_ms">;

// Only infer pauses for fully enclosed interruptions. Crossing spans may be simultaneous.
function interleaveTurns(turns: Utterance[]): DisplayTurn[] {
  const result: DisplayTurn[] = [];
  for (const [index, turn] of turns.entries()) {
    const windows: Span[] = [];
    let cursor = turn.t_start_ms;
    for (let i = index + 1; i < turns.length; i++) {
      const other = turns[i];
      if (other.t_start_ms >= turn.t_end_ms) break;
      if (other.channel === turn.channel || other.t_start_ms <= turn.t_start_ms ||
          other.t_end_ms <= other.t_start_ms || other.t_end_ms >= turn.t_end_ms) continue;
      if (other.t_start_ms > cursor) {
        windows.push({ t_start_ms: cursor, t_end_ms: other.t_start_ms });
      }
      cursor = Math.max(cursor, other.t_end_ms);
    }
    if (!windows.length) {
      result.push(turn);
      continue;
    }
    windows.push({ t_start_ms: cursor, t_end_ms: turn.t_end_ms });
    result.push(...splitText(turn, windows));
  }
  return result.sort((a, b) => a.t_start_ms - b.t_start_ms || a.channel - b.channel);
}

function splitText(turn: Utterance, windows: Span[]): DisplayTurn[] {
  const words = turn.text.split(/\s+/);
  if (words.length < windows.length) return [turn];

  // Approximate speech length by letters, favoring nearby sentence and clause endings.
  const weights = [0];
  for (const word of words) {
    weights.push(weights.at(-1)! + Math.max(1, word.replace(/[^\p{L}\p{N}]/gu, "").length));
  }
  const duration = windows.reduce((sum, span) => sum + span.t_end_ms - span.t_start_ms, 0);
  const total = weights[words.length];
  let elapsed = 0;
  let start = 0;
  return windows.map((span, index) => {
    elapsed += span.t_end_ms - span.t_start_ms;
    const remaining = windows.length - index - 1;
    let end = words.length;
    if (remaining) {
      const target = total * elapsed / duration;
      let best = Infinity;
      for (let cut = start + 1; cut <= words.length - remaining; cut++) {
        const word = words[cut - 1];
        const bonus = /[.!؟?…]$/.test(word) ? 5 : /[،,؛:]$/.test(word) ? 3 : 0;
        const score = Math.abs(weights[cut] - target) - bonus;
        if (score < best) {
          end = cut;
          best = score;
        }
        if (weights[cut] > target + 5) break;
      }
    }
    const text = words.slice(start, end).join(" ");
    start = end;
    return { ...turn, ...span, text, estimated: true };
  });
}
