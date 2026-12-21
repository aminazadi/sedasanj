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
