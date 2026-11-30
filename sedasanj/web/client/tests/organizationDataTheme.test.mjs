import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const css = await readFile(new URL("../src/pages/organization-data.css", import.meta.url), "utf8");

test("the data tab cards use the themed canvas instead of a light-only surface", () => {
  assert.match(css, /\.org-data-card\s*{[^}]*background: var\(--color-canvas\)/);
  assert.doesNotMatch(css, /var\(--surface/);
  assert.doesNotMatch(css, /#f2f0ef/i);
  assert.doesNotMatch(css, /#[0-9a-f]{3,6}\b/i);
  assert.doesNotMatch(css, /rgb\(75 110 72/);
});

test("muted text, headings and focus rings follow the theme tokens", () => {
  assert.match(css, /\.org-data-muted[^{]*{[^}]*color: var\(--ink-soft\)/);
  assert.match(css, /\.org-data-heading\s*{[^}]*color: var\(--color-primary\)/);
  assert.match(css, /\.org-data-controls :is\(button, input, select, a, summary\):focus-visible\s*{[^}]*var\(--color-primary\)/);
});

test("summary boxes, warnings and run status chips are theme-aware", () => {
  assert.match(css, /\.org-data-counts > div[^{]*{[^}]*background: var\(--color-selected\)[^}]*color: var\(--color-primary-dark\)/);
  assert.match(css, /\.org-data-caution\s*{[^}]*background: var\(--badge-warning-bg\)[^}]*color: var\(--badge-warning-text\)/);
  assert.match(css, /\.org-data-status--succeeded[^{]*{[^}]*var\(--badge-success-bg\)[^}]*var\(--badge-success-text\)/);
  assert.match(css, /\.org-data-status--failed\s*{[^}]*var\(--badge-danger-bg\)[^}]*var\(--badge-danger-text\)/);
});
