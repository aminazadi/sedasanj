import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(new URL("../src/pages/Landing.tsx", import.meta.url), "utf8");
const demo = await readFile(new URL("../src/components/JalasePhoneDemo.tsx", import.meta.url), "utf8");
const css = await readFile(new URL("../src/pages/Landing.css", import.meta.url), "utf8");

const fitEffect = page.match(/useEffect\(\(\) => \{\n    const deck = phoneRef\.current;[\s\S]*?\n  \}, \[\]\);/)?.[0] ?? "";
const phoneCss = css.match(/\.marketing-site \.site-app-phone \{[^}]*transform: scale\(var\(--ph-scale[\s\S]*?\}/)?.[0] ?? "";

test("the handset is scaled as one picture, not re-laid out at a smaller width", () => {
  assert.ok(phoneCss, "the transform rule is gone");
  assert.match(phoneCss, /transform: scale\(var\(--ph-scale, 1\)\)/);
  assert.match(phoneCss, /transform-origin: top center/);
  // The frame's width must stay the one the mockup is drawn at.
  const width = css.match(/\.marketing-site \.site-app-phone \{[^}]*width: (\d+)px/)?.[1];
  assert.equal(width, "396", "the frame's own width must not become a viewport calculation");
});

test("the transform's freed height is given back to the layout", () => {
  // A transform does not change layout: without this, the pickup row floats
  // far under the scaled picture.
  assert.match(phoneCss, /margin-block-end: calc\(var\(--ph-natural-h, 0px\) \* \(var\(--ph-scale, 1\) - 1\)\)/);
});

test("the fit measures the phone's surroundings instead of guessing them", () => {
  assert.ok(fitEffect, "the fit effect is gone");
  assert.match(fitEffect, /phone\.offsetHeight/);
  // Section padding, the pickup row and its gaps are read from the DOM.
  assert.match(fitEffect, /getBoundingClientRect\(\)/);
  assert.match(fitEffect, /sectionBox\.bottom/);
  assert.match(fitEffect, /pickupBox/);
  // A phone's sliding toolbars must not change the scale mid-scroll.
  assert.match(fitEffect, /visualViewport\?\.height \?\? window\.innerHeight/);
  assert.match(fitEffect, /setProperty\("--ph-scale"/);
  assert.match(fitEffect, /setProperty\("--ph-natural-h"/);
});

test("below the two-column breakpoint the handset is left at its real size", () => {
  assert.match(fitEffect, /matchMedia\("\(min-width: 861px\)"\)/);
  assert.match(fitEffect, /--ph-scale", "1"/);
  assert.match(fitEffect, /--ph-natural-h", "0px"/);
});

test("the meeting player is the app's one row: play, wave, menu", () => {
  const player = demo.match(/\{tab === "notes" && <>\n([\s\S]*?)\n    <\/>\}/)?.[1] ?? "";
  assert.ok(player, "the notes player is gone");
  // The editor's status row floats above the player, carrying the times the
  // player used to show (`_statusRow(showTime: true)`).
  const status = player.indexOf('className="ph-statusrow"');
  assert.ok(status >= 0, "the status row is gone");
  assert.match(player, /className="ph-words"/);
  assert.match(player, /className="ph-times"/);
  assert.ok(status < player.indexOf('className="ph-player"'), "the status row must float above the player");
  // `_buildControls` is one 38dp row: filled play, the wave, the ⋮ menu. In an
  // RTL row the first child sits on the right, so this DOM order puts the play
  // button where the app has it. No separate control row or time span survives
  // from the older reading.
  const sequence = [...player.matchAll(/className="(ph-play|ph-wave|ph-menu|ph-player-row|ph-time|ph-ctrl)"/g)].map((m) => m[1]);
  assert.deepEqual(sequence, ["ph-play", "ph-wave", "ph-menu"], "the player's row is out of order");
});

test("the attendee picker puts the name first and its checkbox trailing", () => {
  assert.match(css, /\.ph-check-row > span:first-child \{ flex: 1; min-width: 0; \}/);
  assert.doesNotMatch(css, /\.ph-check-row > span:nth-child\(2\) \{ flex: 1/);
});

test("the preview has one keyboard-accessible launcher and keeps playback separate", () => {
  assert.match(page, /deck\.inert = !demoActive/);
  assert.match(page, /!demoActive && <button[^>]+className="site-demo-launch" onClick=\{\(\) => switchDemo\("setup"\)\}/);
  assert.match(page, /onClick=\{\(\) => setPreviewPaused\(!previewPaused\)\}/);
  assert.doesNotMatch(page, /site-demo-dialog/);
  assert.doesNotMatch(page, /site-demo-pointer/);
  assert.match(page, /className="site-demo-finger" aria-hidden="true">👇/);
  assert.match(css, /\.site-demo-launch\[data-pulse="true"\] \.site-demo-finger \{\s+animation: site-demo-tap/);
  assert.match(css, /\.site-demo-launch\[data-pulse="true"\] \.site-demo-launch-label::after \{\s+animation: site-demo-pulse/);
});
