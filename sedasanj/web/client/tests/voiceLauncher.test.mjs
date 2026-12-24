import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const source = readFileSync(new URL("../src/components/voice/VoiceCallButton.tsx", import.meta.url), "utf8");
const css = readFileSync(new URL("../src/index.css", import.meta.url), "utf8");
const file = ts.createSourceFile("VoiceCallButton.tsx", source, ts.ScriptTarget.Latest, true);

function attr(node, name) {
  const prop = node.openingElement.attributes.properties.find(item => ts.isJsxAttribute(item) && item.name.getText() === name);
  return prop?.initializer && ts.isStringLiteral(prop.initializer) ? prop.initializer.text : undefined;
}

function findJsx(classNamePart) {
  const matches = [];
  (function visit(node) {
    if (ts.isJsxElement(node) && (attr(node, "className")?.split(/\s+/) ?? []).includes(classNamePart)) matches.push(node);
    ts.forEachChild(node, visit);
  })(file);
  return matches;
}

const [dock] = findJsx("voice-dock");
const [launcher] = findJsx("voice-launcher");

test("the call launcher is docked at the right edge of the workspace (after the desktop menu)", () => {
  assert.ok(dock, "VoiceProvider no longer renders .voice-dock");
  assert.equal(attr(dock, "dir"), "rtl");
  const className = attr(dock, "className");
  assert.match(className, /\bjustify-start\b/);
  assert.doesNotMatch(className, /\bjustify-center\b/);
  assert.match(className, /\bpx-4\b/);
  assert.match(css, /@media \(min-width: 1024px\)\s*{\s*\.voice-dock\s*{\s*right:\s*var\(--voice-menu-width, 0px\);/);
});

test("the call launcher is a standard 48px icon-only button without text", () => {
  assert.ok(launcher, "VoiceProvider no longer renders .voice-launcher");
  const className = attr(launcher, "className");
  assert.match(className, /\bh-12\b/);
  assert.match(className, /\bw-12\b/);
  assert.doesNotMatch(className, /\bpx-6\b/);
  assert.equal(attr(launcher, "aria-label"), "تماس با تلفن سازمان");
  assert.equal(attr(launcher, "title"), "تماس با تلفن سازمان");
  const visibleText = launcher.children
    .filter(child => ts.isJsxText(child) && !child.containsOnlyTriviaWhiteSpaces)
    .map(child => child.text.trim());
  assert.deepEqual(visibleText, []);
  const textExpressions = launcher.children
    .filter(child => ts.isJsxExpression(child) && typeof child.expression?.text === "string");
  assert.deepEqual(textExpressions, []);
  const icons = launcher.children
    .filter(child => ts.isJsxSelfClosingElement(child) && child.tagName.getText() === "Icon");
  assert.equal(icons.length, 1);
});

test("the launcher keeps its circular shape despite the global radius reset", () => {
  assert.match(css, /\.voice-launcher\s*{[^}]*border-radius:\s*9999px\s*!important/);
});
