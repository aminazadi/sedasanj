import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(new URL("../src/pages/Assistant.tsx", import.meta.url), "utf8");
const css = await readFile(new URL("../src/index.css", import.meta.url), "utf8");
const landing = await readFile(new URL("../src/pages/Landing.tsx", import.meta.url), "utf8");

const indicator = page.match(/export function TypingIndicator[\s\S]*?\n}/)?.[0] ?? "";

test("the indicator leads with the processing mark and the label follows it", () => {
  assert.match(indicator, /<div [^>]*dir="rtl"[^>]*role="status"/, "keep the loader on the right even in LTR chat rows");
  const mark = indicator.indexOf("<ConversationProcessingIndicator");
  const text = indicator.indexOf("assistant-thinking-text");
  assert.ok(mark >= 0 && text > mark, "the mark must come before the label");
});

test("three animated dots are drawn at the end of the label, not typed into it", () => {
  assert.match(indicator, /assistant-thinking-text">\{label\}<b className="assistant-thinking-dots" aria-hidden="true">/);
  assert.equal((indicator.match(/<i \/>/g) || []).length, 3);
  assert.match(css, /\.assistant-thinking-dots\s*{[^}]*display: inline-flex/);
  assert.match(css, /\.assistant-thinking-dots i\s*{[^}]*animation: assistant-thinking-dot/);
});

test("a sent message does not claim the model is already thinking", () => {
  assert.match(page, /DEFAULT_TYPING_LABEL = "در حال بررسی درخواست"/);
  assert.doesNotMatch(page, /در حال فکر کردن/);
  assert.doesNotMatch(landing, /در حال فکر کردن/);
  // The dots live in the component, so labels must not carry their own "...".
  assert.doesNotMatch(landing, /label[^\n]*\.\.\./);
  assert.match(landing, /text: DEFAULT_TYPING_LABEL/);
});

test("reduced motion keeps the status legible without the dot bounce", () => {
  // The file has several reduced-motion blocks; the one that disables the
  // thinking shimmer is the one that must also settle the dots.
  const blocks = [...css.matchAll(/@media \(prefers-reduced-motion: reduce\) \{\n  \.assistant-thinking-text[\s\S]*?\n\}/g)];
  const block = blocks[0]?.[0] ?? "";
  assert.ok(block, "no reduced-motion rule for the thinking label");
  assert.match(block, /\.assistant-thinking-dots i\s*{[^}]*animation: none/);
});
