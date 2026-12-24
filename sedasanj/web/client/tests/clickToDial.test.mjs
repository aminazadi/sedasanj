import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

test("dial actions use raw remote numbers outside links and playback buttons", () => {
  for (const [page, record] of Object.entries({
    "pages/Contacts": "contact",
    "pages/Calls": "call",
    "pages/CallDetail": "call",
    "components/CallsPlaylist": "item",
  })) {
    const source = readFileSync(new URL(`../src/${page}.tsx`, import.meta.url), "utf8");
    const file = ts.createSourceFile(`${page}.tsx`, source, ts.ScriptTarget.Latest, true);
    const buttons = [];
    function visit(node) {
      if (ts.isJsxSelfClosingElement(node) && node.tagName.getText() === "VoiceCallButton") {
        buttons.push(node.attributes.properties.find(prop => prop.name?.getText() === "number")?.initializer?.expression.getText());
        for (let parent = node.parent; parent; parent = parent.parent) {
          if (ts.isJsxElement(parent)) assert.doesNotMatch(parent.openingElement.getText(), /^<(button|a|Link)\b|role="link"/, page);
        }
      }
      ts.forEachChild(node, visit);
    }
    visit(file);
    assert.deepEqual(buttons, [record === "contact" ? "contact.phone_number" :
      `${record}.direction === "outbound" ? ${record}.dialed_number : ${record}.caller_number`], page);
  }
});

test("the call detail header call button uses the bordered action button", () => {
  const detail = readFileSync(new URL("../src/pages/CallDetail.tsx", import.meta.url), "utf8");
  const detailFile = ts.createSourceFile("CallDetail.tsx", detail, ts.ScriptTarget.Latest, true);
  let actionClass, className;
  (function visit(node) {
    if (ts.isVariableDeclaration(node) && node.name.getText() === "CALL_ACTION_CLASS" && node.initializer && ts.isStringLiteral(node.initializer)) {
      actionClass = node.initializer.text;
    }
    if (ts.isJsxSelfClosingElement(node) && node.tagName.getText() === "VoiceCallButton") {
      className = node.attributes.properties.find(prop => ts.isJsxAttribute(prop) && prop.name.getText() === "className")?.initializer;
      className = className && ts.isJsxExpression(className) ? className.expression?.getText() : undefined;
    }
    ts.forEachChild(node, visit);
  })(detailFile);
  assert.ok(actionClass, "CallDetail no longer defines CALL_ACTION_CLASS");
  for (const token of ["border", "border-[var(--color-neutral)]", "bg-canvas", "h-10", "w-10"]) {
    assert.ok(actionClass.split(/\s+/).includes(token), `CALL_ACTION_CLASS lacks ${token}`);
  }
  assert.equal(className, "CALL_ACTION_CLASS");

  const button = readFileSync(new URL("../src/components/voice/VoiceCallButton.tsx", import.meta.url), "utf8");
  const buttonFile = ts.createSourceFile("VoiceCallButton.tsx", button, ts.ScriptTarget.Latest, true);
  let buttonClass;
  (function visit(node) {
    if (ts.isJsxOpeningElement(node) && node.tagName.getText() === "button") {
      buttonClass = node.attributes.properties.find(prop => ts.isJsxAttribute(prop) && prop.name.getText() === "className")?.initializer;
    }
    ts.forEachChild(node, visit);
  })(buttonFile);
  assert.ok(buttonClass && ts.isJsxExpression(buttonClass) && buttonClass.expression && ts.isBinaryExpression(buttonClass.expression),
    "VoiceCallButton no longer accepts a className override");
  assert.equal(buttonClass.expression.left.getText(), "className");
  assert.match(buttonClass.expression.right.getText(), /inline-flex items-center p-2 text-emerald-600/);
});
