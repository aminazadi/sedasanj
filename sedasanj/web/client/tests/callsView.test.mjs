import assert from "node:assert/strict";
import test from "node:test";

import {
  callsFiltersKey,
  callsView,
  nextPlaylistRecording,
  selectedPlaylistIndex,
  syncCallsFilterDraft,
  withCallsView,
} from "../src/lib/callsView.mjs";

test("playlist is the default and switching views preserves the current list and selection", () => {
  const current = new URLSearchParams("q=hello&direction=inbound&page=2&page_size=10&call=b");
  assert.equal(callsView(current), "playlist");
  assert.equal(callsView(new URLSearchParams("view=unknown")), "playlist");

  const table = withCallsView(current, "table");
  assert.equal(callsView(table), "table");
  assert.equal(current.has("view"), false);
  assert.deepEqual(withCallsView(table, "playlist"), current);
  assert.equal(callsFiltersKey(table), callsFiltersKey(current));
  assert.equal(callsFiltersKey(table), "direction=inbound&q=hello");
});

test("selection falls back to the first filtered row when a saved ID is absent", () => {
  const items = [{ id: "a" }, { id: "b" }];
  assert.equal(selectedPlaylistIndex(items, "b"), 1);
  assert.equal(selectedPlaylistIndex(items, "removed"), 0);
  assert.equal(selectedPlaylistIndex(items, null), 0);
});

test("automatic advance skips missed calls and stops at the end of the page", () => {
  const items = [
    { id: "a", call_type: "answered" },
    { id: "b", call_type: "no_answer" },
    { id: "c", call_type: "voicemail" },
  ];
  assert.equal(nextPlaylistRecording(items, 0), items[2]);
  assert.equal(nextPlaylistRecording(items, 2), undefined);
});

test("search updates preserve unsubmitted filters while navigation restores applied filters", () => {
  const previous = { q: "", direction: "", status: "" };
  const draft = { ...previous, direction: "inbound" };
  const searched = { ...previous, q: "0912" };
  assert.deepEqual(syncCallsFilterDraft(draft, previous, searched), { ...draft, q: "0912" });
  const navigated = { ...searched, status: "busy" };
  assert.deepEqual(syncCallsFilterDraft(draft, searched, navigated), navigated);
});
