import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const read = (path) => readFile(new URL(path, import.meta.url), "utf8");

const files = {
  pageSize: await read("../../shared/components/PageSizeSelect.tsx"),
  filterBar: await read("../../shared/components/FilterBar.tsx"),
  searchSelect: await read("../src/components/SearchSelect.tsx"),
  overflowMenu: await read("../src/components/OverflowMenu.tsx"),
};

test("no dropdown menu paints a hard-coded light surface or light-only text", () => {
  for (const [name, source] of Object.entries(files)) {
    assert.doesNotMatch(source, /#F2F0EF/i, `${name} still hard-codes the light canvas`);
    assert.doesNotMatch(source, /#B2AC88/i, `${name} still hard-codes the light accent`);
    assert.doesNotMatch(source, /#4B6E48/i, `${name} still hard-codes the light primary`);
    assert.doesNotMatch(source, /#898989/i, `${name} still hard-codes the light neutral`);
  }
});

test("menus sit on the themed canvas so they turn dark with the rest of the app", () => {
  assert.match(files.pageSize, /bg-canvas/);
  assert.match(files.filterBar, /bg-canvas/);
  assert.match(files.searchSelect, /bg-\[var\(--color-canvas\)\]/);
  assert.match(files.overflowMenu, /bg-\[var\(--color-canvas\)\]/);
});

test("hover and selection use the selected token instead of white or slate", () => {
  assert.match(files.pageSize, /hover:bg-selected/);
  assert.match(files.pageSize, /bg-selected font-medium text-primary-dark/);
  assert.match(files.filterBar, /hover:bg-selected/);
  assert.match(files.searchSelect, /bg-selected/);
  assert.match(files.overflowMenu, /hover:bg-selected/);
  for (const [name, source] of Object.entries(files)) {
    assert.doesNotMatch(source, /text-slate-700/, `${name} keeps a light-only item color`);
  }
});

test("the filter menu's switch tracks and badge follow the theme", () => {
  assert.match(files.filterBar, /bg-brand-500 px-1 text-xs text-canvas/);
  assert.match(files.filterBar, /checked \? "bg-brand-500" : "bg-\[var\(--color-accent\)\]"/);
});
