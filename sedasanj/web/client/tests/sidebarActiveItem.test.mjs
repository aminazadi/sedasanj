import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const layout = await readFile(new URL("../src/components/Layout.tsx", import.meta.url), "utf8");
const meetings = await readFile(new URL("../src/pages/Meetings.tsx", import.meta.url), "utf8");
const settings = await readFile(new URL("../src/components/JalaseNegarMenuSettings.tsx", import.meta.url), "utf8");

test("the sidebar decides the active item once, from path and query together", () => {
  assert.match(layout, /activeNavTarget\(groups\.flatMap/);
  assert.match(layout, /location\.pathname, location\.search\)/);
  // NavLink's own isActive ignores the query, so the menu must not rely on it.
  assert.doesNotMatch(layout, /\bNavLink\b/);
  assert.doesNotMatch(layout, /isActive: pathActive/);
});

test("every item paints itself from that one decision and marks it for assistive tech", () => {
  assert.match(layout, /const isActive = item\.to === activeTarget;/);
  assert.match(layout, /aria-current=\{isActive \? "page" : undefined\}/);
});

test("the highlight pill re-measures when the winning item changes", () => {
  // The category list arrives after the first render and the categories share /meetings, so a
  // pathname-only dependency leaves the pill on whichever item was active when the page loaded.
  assert.match(layout, /\}, \[activeTarget, collapsed, openGroups\]\);/);
  assert.doesNotMatch(layout, /\}, \[location\.pathname, collapsed, openGroups\]\);/);
});

test("the sidebar and the meetings page read the one shared category list", () => {
  assert.match(layout, /useJalaseMenu\(meetingsAccess \? session\?\.tenantId : null\)/);
  assert.match(meetings, /useJalaseMenu\(session\?\.tenantId\)/);
  // An admin hiding a category must not be papered over by a cached list.
  assert.match(settings, /invalidateJalaseMenu\(\)/);
});

test("the meetings page is titled خروجی جلسات and keeps the category filter", () => {
  assert.match(meetings, /outputTypeFromSearch\(searchKey\)/);
  assert.match(meetings, /title="خروجی جلسات"/);
  // Tabs expose every session output on one page.
  assert.match(meetings, /panel-tabs/);
  // The mobile header still resolves the page name.
  assert.match(layout, /menuTitles/);
  assert.match(layout, /getPageTitle\(location\.pathname, location\.search, menuTitles\)/);
});
