import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import ts from "typescript";

const source = await readFile(new URL("../src/lib/panelAccess.ts", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ES2022 } }).outputText;
const { canVisitPanel, hasPanelAccess, isPublicMarketingPath, SETTINGS_ACCESS, panelHome } = await import(`data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`);
const limited = { role: "org_admin", panelPermissions: ["calls", "users"] };

test("public marketing pages are detected so the panel drops its content padding", () => {
  for (const path of ["/about", "/contact", "/solutions", "/jalase-negar", "/terms", "/privacy", "/cancellation", "/terms/"]) {
    assert.equal(isPublicMarketingPath(path), true, path);
  }
  for (const path of ["/", "/help", "/help/getting-started", "/contact-us", "/term", "/setup"]) {
    assert.equal(isPublicMarketingPath(path), false, path);
  }
});

test("restricted admins cannot reach unselected sections through direct or nested URLs", () => {
  for (const path of ["/", "/meetings", "/meetings/123", "/contacts", "/assistant", "/scheduled-reports/runs/1", "/account", "/account-settings/data/history"]) {
    assert.equal(canVisitPanel(limited, path), false, path);
  }
  assert.equal(canVisitPanel(limited, "/calls/123"), true);
  assert.equal(canVisitPanel(limited, "/voicemails"), true);
});

test("account settings honor the tab query and retain only selected sections", () => {
  assert.equal(canVisitPanel(limited, "/account-settings"), true);
  for (const [tab, section] of Object.entries(SETTINGS_ACCESS)) {
    assert.equal(canVisitPanel(limited, "/account-settings", `?tab=${tab}`), section === "users");
  }
  assert.equal(canVisitPanel(limited, "/kpi-settings"), false);
});

test("messenger settings and their legacy URL require an organization admin with integrations access", () => {
  const sessions = [
    [{ role: "org_admin", panelPermissions: ["integrations"] }, true],
    [{ role: "org_admin", panelPermissions: ["reports"] }, false],
    [{ role: "operator", panelPermissions: ["integrations"] }, false],
  ];
  for (const [session, allowed] of sessions) {
    assert.equal(canVisitPanel(session, "/account-settings", "?tab=messenger&messengerTab=chats"), allowed);
    assert.equal(canVisitPanel(session, "/messenger-bots"), allowed);
  }
});

test("empty grants keep profile and help available without granting panel sections", () => {
  const empty = { role: "org_admin", panelPermissions: [] };
  for (const path of ["/profile", "/help", "/help/errors/panel_access_denied"]) assert.equal(canVisitPanel(empty, path), true);
  assert.equal(canVisitPanel(empty, "/account-settings"), false);
  assert.equal(hasPanelAccess(empty, "calls"), false);
});


test("export center pages follow the section of their data", () => {
  assert.equal(canVisitPanel(limited, "/exports/calls"), true);
  assert.equal(canVisitPanel(limited, "/exports/reports"), false);
  const meetingsOnly = { role: "operator", panelPermissions: ["meetings"] };
  assert.equal(canVisitPanel(meetingsOnly, "/exports/meetings"), true);
  assert.equal(canVisitPanel(meetingsOnly, "/exports/calls"), false);
});

test("login lands on the first permitted section when dashboard access is absent", () => {
  assert.equal(panelHome(limited), "/calls");
  assert.equal(panelHome({ role: "org_admin", panelPermissions: [] }), "/profile");
});


test("articles and tutorials remain available to every panel role, including empty grants", () => {
  for (const role of ["org_admin", "supervisor", "operator", "viewer"]) {
    const session = { role, panelPermissions: [] };
    for (const path of ["/help", "/help/getting-started", "/help/errors/SS-UPL-0401"]) {
      assert.equal(canVisitPanel(session, path), true, `${role}: ${path}`);
    }
  }
});

test("setup tabs share one page and honor their own sections", () => {
  const admin = { role: "org_admin", panelPermissions: ["setup", "api_docs"] };
  assert.equal(canVisitPanel(admin, "/setup"), true);
  for (const [tab, allowed] of [["setup", true], ["docs", true], ["servers", false], ["releases", false]]) {
    assert.equal(canVisitPanel(admin, "/setup", `?tab=${tab}`), allowed, tab);
  }
  const operator = { role: "operator", panelPermissions: ["api_docs"] };
  assert.equal(canVisitPanel(operator, "/setup", "?tab=docs"), true);
  assert.equal(canVisitPanel(operator, "/setup", "?tab=setup"), false);
  assert.equal(panelHome({ role: "org_admin", panelPermissions: ["api_docs"] }), "/setup");
});
