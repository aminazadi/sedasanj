import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import postcss from "postcss";

const css = postcss.parse(readFileSync(new URL("../../shared/styles/theme-vars.css", import.meta.url), "utf8"));
const light = new Map();
const systemDark = new Map();
const explicitDark = new Map();

css.walkRules((rule) => {
  const palette = rule.selector === ":root" ? light
    : rule.selector === ':root[data-theme="dark"]' ? explicitDark
    : rule.selector === ':root:not([data-theme="light"])' && rule.parent.params === "(prefers-color-scheme: dark)" ? systemDark
    : null;
  if (palette) rule.walkDecls(/^--/, (decl) => palette.set(decl.prop, decl.value));
});

function luminance(value) {
  const channels = value.startsWith("#")
    ? value.slice(1).match(/../g).map((channel) => Number.parseInt(channel, 16))
    : value.match(/\d+/g).map(Number);
  return channels.reduce((sum, channel, index) => {
    const srgb = channel / 255;
    const linear = srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
    return sum + linear * [0.2126, 0.7152, 0.0722][index];
  }, 0);
}

for (const [mode, overrides] of [["light", []], ["explicit dark", explicitDark], ["system dark", systemDark]]) {
  test(`dotted backgrounds stay faint in ${mode}`, () => {
    const palette = new Map([...light, ...overrides]);
    const opacity = Number(palette.get("--pattern-opacity"));
    assert.ok(opacity > 0 && opacity <= 0.15);
  });

  test(`brand colors maintain text contrast in ${mode}`, () => {
    const palette = new Map([...light, ...overrides]);
    const resolve = (value) => value.replace(/var\((--[\w-]+)\)/g, (_, token) => resolve(palette.get(token)));
    for (const [ink, surface] of [
      ["var(--ink)", "var(--color-canvas)"],
      ["var(--ink)", "var(--color-selected)"],
      ["var(--color-neutral)", "var(--color-canvas)"],
      ["var(--color-primary)", "var(--color-canvas)"],
      ["var(--color-primary)", "var(--color-selected)"],
      ["var(--color-primary-dark)", "var(--color-selected)"],
      ["#ffffff", "var(--color-primary-solid)"],
      ["var(--brand-on-dark)", "var(--sidebar-top)"],
      ["var(--brand-plum-deep)", "var(--brand-cream)"],
      ...["success", "danger", "warning", "info", "neutral", "orange", "violet"].map(
        (tone) => [`var(--badge-${tone}-text)`, `var(--badge-${tone}-bg)`],
      ),
    ]) {
      const values = [ink, surface].map((value) => luminance(resolve(value)));
      const contrast = (Math.max(...values) + 0.05) / (Math.min(...values) + 0.05);
      assert.ok(contrast >= 4.5, `${ink} on ${surface}: ${contrast.toFixed(2)}`);
    }
  });
}
