import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import postcss from "postcss";

const css = postcss.parse(await readFile(new URL("../src/pages/shared-scheduled-report.css", import.meta.url), "utf8"));
const mobile = css.nodes.find(rule => rule.name === "media" && rule.params === "(max-width: 639px)");

function mobileStyles(selector) {
  const rule = mobile?.nodes.find(node => node.selector === `.shared-report ${selector}`);
  assert.ok(rule, `Missing mobile styles for ${selector}`);
  return Object.fromEntries(rule.nodes.map(({ prop, value }) => [prop, value]));
}

test("the public report shows three wrapping tabs with touch-sized controls", () => {
  const track = mobileStyles(".doc-tabs");
  assert.equal(track["grid-template-columns"], "repeat(3, minmax(0, 1fr))");
  assert.equal(track["inline-size"], "100%");
  const tab = mobileStyles('.doc-tabs > [role="tab"]');
  assert.equal(tab["white-space"], "normal");
  const action = mobileStyles(".document-header button");
  for (const size of [tab["min-block-size"], action["min-block-size"], action["min-inline-size"]]) {
    assert.ok(size?.endsWith("rem") && Number.parseFloat(size) >= 2.75);
  }
});

test("wide report tables scroll independently on mobile", () => {
  const scrollport = mobileStyles(".markdown-message .overflow-x-auto");
  assert.equal(scrollport["overscroll-behavior-inline"], "contain");
  const cells = mobileStyles(".markdown-message :is(th, td)");
  assert.ok(cells["min-inline-size"]);
});
