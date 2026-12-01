import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const details = await readFile(new URL("../src/components/TaskDetails.tsx", import.meta.url), "utf8");
const css = await readFile(new URL("../src/index.css", import.meta.url), "utf8");

/** The desktop panel's class list, the only place that styles the aside's frame. */
const panelClass = details.match(/aria-label="جزئیات و پیگیری کار" className="([^"]+)"/)?.[1] ?? "";

test("the detail panel never uses the responsive card utility", () => {
  assert.ok(panelClass, "TaskDetails no longer paints the detail aside");
  // `lg:card` compiles to `background-color: rgb(255 255 255)`. The panel only ever
  // carries that responsive variant, never a bare `.card`, so `.panel-shell .card`
  // (the rule that retints card surfaces to the themed canvas) never applies and the
  // panel stays white in dark mode while its text flips to the light ink.
  assert.doesNotMatch(panelClass, /(^|\s)(sm|md|lg|xl|2xl):card(\s|$)/);
  assert.doesNotMatch(panelClass, /(^|\s)card(\s|$)/);
});

test("the desktop frame is drawn from theme tokens instead", () => {
  assert.match(panelClass, /lg:border\b/);
  assert.match(panelClass, /lg:border-\[color:var\(--line\)\]/);
  // The fill stays the themed canvas the panel already sets for both layouts.
  assert.match(panelClass, /bg-\[var\(--color-canvas\)\]/);
});

test("the themed canvas is what dark mode retints on panel surfaces", () => {
  // Guards the assumption above: card and field surfaces inside the panel must keep
  // resolving to --color-canvas, which theme-vars.css redeclares under data-theme="dark".
  assert.match(css, /\.panel-shell \.card,[\s\S]{0,200}?background: var\(--color-canvas\)/);
});
