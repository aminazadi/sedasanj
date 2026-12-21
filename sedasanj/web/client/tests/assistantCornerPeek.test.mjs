import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const trigger = await readFile(new URL("../src/components/AssistantCornerTrigger.tsx", import.meta.url), "utf8");
const quick = await readFile(new URL("../src/components/QuickAssistantWidget.tsx", import.meta.url), "utf8");
const publicWidget = await readFile(new URL("../src/components/PublicAssistantWidget.tsx", import.meta.url), "utf8");
const css = await readFile(new URL("../src/index.css", import.meta.url), "utf8");

test("panel loader hands off to the real assistant button only when motion is allowed", async () => {
  const app = await readFile(new URL("../src/App.tsx", import.meta.url), "utf8");
  assert.match(app, /const showAssistant = [^;]*!session \|\|/);
  assert.match(app, /hasPanelAccess\(session, "assistant"\)/);
  assert.match(app, /showAssistant && <div ref=\{loaderMark\} aria-hidden="true"[^>]*motion-reduce:hidden/);
  assert.match(app, /if \(!start \|\| window.matchMedia\("\(prefers-reduced-motion: reduce\)"\).matches\) return/);
  assert.match(app, /const end = trigger.getBoundingClientRect\(\)/);
  assert.match(app, /bottom-\[calc\(50%\+.*\n.*size-\[min\(7rem/);
  assert.match(app, /trigger.animate\([\s\S]*start.left - end.left[\s\S]*start.bottom - end.bottom.*start.width \/ end.width/);
});

test("public and panel widgets share dark header contrast and have no corner tooltip", () => {
  for (const widget of [quick, publicWidget]) {
    assert.match(widget, /<AssistantCornerTrigger .*label="باز کردن هوشیار"/);
    assert.match(widget, /quick-assistant-header/);
    assert.match(widget, /quick-assistant-subtitle/);
  }
  assert.doesNotMatch(trigger, /quick-assistant-hint/);
  assert.match(css, /:root\[data-theme="dark"\] .quick-assistant-subtitle \{ color: #302337; \}/);
});

test("the trigger tucks itself when idle and returns for pointer or keyboard", () => {
  assert.match(trigger, /const IDLE_TUCK_MS = \d+/);
  assert.match(trigger, /setTucked\(true\)/);
  assert.match(trigger, /onPointerEnter=\{\(\) => \{[^}]*setTucked\(false\)/);
  assert.match(trigger, /onPointerLeave=/);
  assert.match(trigger, /onFocus=\{\(\) => \{[^}]*setTucked\(false\)/);
  assert.match(trigger, /data-tucked=\{tucked\}/);
  assert.match(trigger, /aria-expanded=\{open\}/);
});

test("tucked styling lays the robot on its side and is neutralized when open", () => {
  assert.match(css, /\.quick-assistant-trigger\s*{[^}]*transform:[^}]*scale\(1\.02\)/);
  assert.match(css, /\.quick-assistant-trigger\[data-tucked="true"\]\s*{[^}]*translate\(-60%/);
  assert.match(css, /\.quick-assistant-trigger\[data-tucked="true"\] \.quick-assistant-robot\s*{[^}]*rotate\(90deg\)/);
  assert.match(css, /\.quick-assistant-trigger\[data-tucked="true"\]\s*{[^}]*transition-delay: 320ms/);
  assert.match(css, /\.quick-assistant-robot\s*{[^}]*560ms[^}]*240ms/);
  assert.match(trigger, /className="quick-assistant-robot"/);
  assert.match(css, /\.quick-assistant-trigger\[data-open="true"\]\s*{[^}]*opacity: 0/);
  assert.match(css, /@keyframes quick-assistant-peek/);
});

test("the hidden robot occasionally lifts its head like a cat at the wall", () => {
  assert.match(trigger, /const PEEK_FIRST_MS = \d+/);
  assert.match(trigger, /const PEEK_HOLD_MS = \d+/);
  assert.match(trigger, /const PEEK_EVERY_MS = \d+/);
  assert.match(trigger, /setPeeking\(true\)/);
  assert.match(trigger, /data-peeking=\{peeking\}/);
  assert.match(trigger, /matchMedia\("\(hover: none\)"\)/);
  assert.match(trigger, /matchMedia\("\(prefers-reduced-motion: reduce\)"\)/);
  assert.match(css, /\.quick-assistant-trigger\[data-tucked="true"\]\[data-peeking="true"\]\s*{[^}]*translate\(-58%/);
  assert.match(css, /\.quick-assistant-trigger\[data-tucked="true"\]\[data-peeking="true"\] \.quick-assistant-robot\s*{[^}]*rotate\(0deg\)[^}]*900ms/);
});

test("touch screens keep the robot upright and reduced motion disables the peek", () => {
  assert.match(css, /@media \(hover: none\)\s*{\s*\.quick-assistant-trigger\[data-tucked="true"\]\s*{[^}]*translate\(-26%/);
  assert.match(css, /\.quick-assistant-trigger\[data-tucked="true"\] \.quick-assistant-robot \{ transform: rotate\(0deg\); \}/);
  assert.match(css, /@media \(prefers-reduced-motion: reduce\)/);
  assert.match(css, /\.quick-assistant-mark-wrap \{ animation: none; \}/);
});
