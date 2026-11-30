import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const source = await readFile(
  new URL("../../shared/components/JalaliDatePicker.tsx", import.meta.url),
  "utf8",
);

test("the calendar trigger and panel paint with the themed canvas, not a light-only cream", () => {
  assert.match(source, /className="[^"]*\bbg-canvas\b[^"]*"/);
  assert.doesNotMatch(source, /#f2f0ef/i);
  assert.doesNotMatch(source, /#F2F0EF/);
});

test("calendar text, selection and hover use the brand tokens that flip with the theme", () => {
  assert.doesNotMatch(source, /#4B6E48/);
  assert.doesNotMatch(source, /#898989/);
  assert.match(source, /text-primary-dark/);
  assert.match(source, /text-neutral-400/);
  assert.match(source, /hover:bg-brand-500 hover:text-canvas/);
  assert.match(source, /bg-brand-500 text-canvas/);
  // `primary` is not a top-level Tailwind color here (only `brand`/`primary-dark`/`primary-light`),
  // so a bare `bg-primary`/`text-primary` class would silently render nothing.
  assert.doesNotMatch(source, /\b(?:bg|text|border|outline)-primary(?![\w-])/);
});

test("the panel keeps the marker the other overlays use to ignore outside clicks", () => {
  assert.match(source, /data-date-picker-panel/);
});
