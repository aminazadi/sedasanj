import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(new URL("../src/pages/Assistant.tsx", import.meta.url), "utf8");
const css = await readFile(new URL("../src/index.css", import.meta.url), "utf8");

/** The class list the row element is painted with, from `renderConversation`. */
const rowClass = page.match(/assistant-sidebar-item group relative w-full transition-colors duration-200 \$\{([^`]+)\}`/)?.[1] ?? "";

test("an unselected conversation reads as body text, not as a tinted green title", () => {
  assert.ok(rowClass, "renderConversation no longer paints .assistant-sidebar-item");
  assert.match(rowClass, /:\s*"text-\[color:var\(--ink\)\]"/);
  // The old idle color was the brand green at 90% opacity, which read as a link/title.
  assert.doesNotMatch(rowClass, /rgb\(var\(--color-primary-rgb\)\/0\.9\)/);
});

test("the selected row keeps its brand treatment so it still stands out", () => {
  assert.match(rowClass, /is-active bg-\[rgb\(var\(--color-primary-rgb\)\/0\.1\)\] font-bold text-\[var\(--color-primary-dark\)\]/);
});

test("hover still moves an unselected row to the brand green", () => {
  // The idle --ink utility sits on the same element as this rule, so the rule must
  // stay !important or the new idle color would swallow the hover cue.
  assert.match(css, /\.assistant-sidebar-item:not\(\.is-active\):hover\s*{[^}]*color: var\(--color-primary-dark\) !important/);
  assert.match(css, /\.assistant-sidebar-item:hover svg\s*{[^}]*color: var\(--color-primary\) !important/);
});
