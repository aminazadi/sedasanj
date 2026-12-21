import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import ts from "typescript";
import * as jsx from "react/jsx-runtime";

const source = await readFile(new URL("../src/components/DateRangePicker.tsx", import.meta.url), "utf8");
const js = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
}).outputText;

test("custom dates stay local until a complete range is confirmed", () => {
  let draft = null;
  const changes = [];
  const exports = {};
  const modules = {
    react: { useState: () => [draft, (next) => { draft = next; }] },
    "react/jsx-runtime": jsx,
    "react-dom": { createPortal: (element) => element },
    "../api": { fmt: { calendarDate: String } },
    "./FormDialog": { default: "dialog" },
    "@cbi/web-shared/components/JalaliDatePicker": { default: "calendar" },
  };
  new Function("exports", "require", "document", js)(exports, (id) => modules[id], { body: {} });
  const render = () => exports.DateRangePicker({ range: "7", from: "", to: "", onChange: (v) => changes.push(v) }).props.children;
  const open = () => render()[0].props.children[1].props.onClick();
  const dialog = () => render()[1].props.children.props;
  let stopped = false;
  render()[1].props.onSubmit({ stopPropagation: () => { stopped = true; } });
  assert.equal(stopped, true);
  const pick = (day) => dialog().children.props.children[1].props.onChange(day);
  open();
  pick("2026-03-22");
  pick("2026-03-20");
  assert.equal(dialog().submitDisabled, true);
  dialog().onSubmit();
  pick("2026-03-23");
  dialog().onClose();
  assert.deepEqual(changes, []);
  open();
  assert.equal(dialog().submitDisabled, true);
  pick("2026-03-20");
  pick("2026-03-23");
  dialog().onSubmit();
  assert.deepEqual(changes, [{ range: "custom", from: "2026-03-20", to: "2026-03-23" }]);
  assert.equal(dialog().open, false);
});
