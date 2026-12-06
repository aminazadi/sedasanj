import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { activeNavTarget, pageTitleFor } from "../src/lib/panelNav.mjs";

const MENU = ["/", "/calls", "/meetings", "/meetings?output_type=counseling", "/meetings?output_type=clean_text", "/jalase-negar-install", "/setup", "/help"];

const LABELS = {
  "/": "داشبورد",
  "/calls": "تماس‌ها",
  "/meetings": "صورت‌جلسات عمومی",
  "/meetings?output_type=counseling": "صورت جلسهٔ مشاوره",
  "/setup": "راه‌اندازی",
};

test("Extensions appears exactly once under Account and Settings", async () => {
  const layout = await readFile(new URL("../src/components/Layout.tsx", import.meta.url), "utf8");
  const groups = [...layout.matchAll(/label: "([^"]+)",\s*items: \[([\s\S]*?)\]/g)];
  const extensionGroups = groups
    .filter(([, , items]) => items.includes('to: "/extensions"'))
    .map(([, label]) => label);

  assert.deepEqual(extensionGroups, ["حساب و تنظیمات"]);
  assert.equal([...layout.matchAll(/to: "\/extensions"/g)].length, 1);
});

test("Messenger Bots opens inside account settings, including from old bookmarks", async () => {
  const [layout, app, settings, messenger] = await Promise.all(
    ["components/Layout.tsx", "App.tsx", "pages/AccountSettings.tsx", "components/MessengerBotsSettings.tsx"]
      .map((file) => readFile(new URL(`../src/${file}`, import.meta.url), "utf8")),
  );
  assert.doesNotMatch(layout, /to: "\/messenger-bots"/);
  assert.match(app, /path="\/messenger-bots" element=\{<Navigate to="\/account-settings\?tab=messenger" replace \/>\}/);
  assert.match(settings, /id: "messenger", label: "ربات‌های پیام‌رسان"/);
  assert.match(settings, /tab === "messenger" \? <MessengerBotsSettings \/>/);
  assert.match(messenger, /searchParams\.get\("messengerTab"\)/);
  assert.match(messenger, /next\.set\("messengerTab", nextTab\)/);
});

test("a document category marks its own sidebar item, not the general list", () => {
  assert.equal(activeNavTarget(MENU, "/meetings", "?output_type=counseling"), "/meetings?output_type=counseling");
  assert.equal(activeNavTarget(MENU, "/meetings", "?output_type=clean_text"), "/meetings?output_type=clean_text");
});

test("the general list keeps its own item and ignores the order of the query", () => {
  assert.equal(activeNavTarget(MENU, "/meetings", ""), "/meetings");
  assert.equal(activeNavTarget(MENU, "/meetings", "?status=complete&output_type=counseling"), "/meetings?output_type=counseling");
  assert.equal(activeNavTarget(MENU, "/meetings", "?output_type=counseling&status=complete"), "/meetings?output_type=counseling");
});

test("view-only query changes keep the category marked", () => {
  for (const search of ["?output_type=counseling&page=3", "?output_type=counseling&page_size=50", "?output_type=counseling&tab=transcript"]) {
    assert.equal(activeNavTarget(MENU, "/meetings", search), "/meetings?output_type=counseling", search);
  }
});

test("real filters keep the general list off, but a session-output tab keeps it marked", () => {
  assert.equal(activeNavTarget(MENU, "/meetings", "?q=بودجه"), null);
  assert.equal(activeNavTarget(MENU, "/meetings", "?output_type=retired"), "/meetings");
  assert.equal(activeNavTarget(MENU, "/meetings", "?output_type=retired&page=2"), "/meetings");
});

test("a plain item owns its detail pages, and only those", () => {
  assert.equal(activeNavTarget(MENU, "/calls/abc-123", ""), "/calls");
  assert.equal(activeNavTarget(MENU, "/meetings/abc-123", ""), "/meetings");
  assert.equal(activeNavTarget(MENU, "/meetings-archive", ""), null);
  assert.equal(activeNavTarget(MENU, "/calls-archive", ""), null);
  assert.equal(activeNavTarget(MENU, "/", ""), "/");
});

test("the mobile header names a category page after its category", () => {
  const categories = { "/meetings?output_type=counseling": "صورت جلسهٔ مشاوره" };
  assert.equal(pageTitleFor("/meetings", "", LABELS), "صورت‌جلسات عمومی");
  assert.equal(pageTitleFor("/meetings", "?output_type=counseling", LABELS, categories), "صورت جلسهٔ مشاوره");
  assert.equal(pageTitleFor("/meetings", "?output_type=counseling&page=2", LABELS, categories), "صورت جلسهٔ مشاوره");
  assert.equal(pageTitleFor("/meetings", "?output_type=retired", LABELS, categories), "صورت‌جلسات عمومی");
  assert.equal(pageTitleFor("/setup", "", LABELS), "راه‌اندازی");
  assert.equal(pageTitleFor("/account/transactions", "", {}, { "/account/transactions": "تراکنش‌ها" }), "تراکنش‌ها");
  assert.equal(pageTitleFor("/not-in-the-menu", "", LABELS), "پنل کاربری");
});
