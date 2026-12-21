export interface PanelSession { role: string; panelPermissions?: readonly string[] | null }
export interface PanelAccessOption { key: string; label: string; roles: string[]; assignable: boolean }

export function hasPanelAccess(session: PanelSession | null | undefined, section: string): boolean {
  return Boolean(session && (session.panelPermissions == null || session.panelPermissions.includes(section)));
}

export const SETTINGS_ACCESS: Record<string, string> = {
  scoring: "scoring_settings", ai: "ai_settings", kpi: "kpi_settings", users: "users",
  jalase: "integrations", integrations: "integrations", messenger: "integrations", data: "data",
};

/** The setup page merges four former pages into tabs, each keeping its own panel section. */
export const SETUP_TABS: Record<string, string> = {
  setup: "setup", servers: "pbx_servers", releases: "releases", docs: "api_docs",
};

/**
 * Public marketing pages (about, contact, solutions, Jalase-Negar, legal) keep
 * the panel sidebar when the user is signed in, but they bring their own page
 * frame and gutters, so the panel's padded content wrapper must not wrap them.
 */
export function isPublicMarketingPath(path: string): boolean {
  return /^\/(?:about|contact|solutions|jalase-negar|terms|privacy|cancellation)(?:\/|$)/.test(path);
}

export function canVisitPanel(session: PanelSession | null | undefined, path: string, search = ""): boolean {
  if (path === "/profile" || /^(\/help|\/about|\/contact|\/jalase-negar|\/terms|\/privacy|\/cancellation)(\/|$)/.test(path)) return true;
  if (path.startsWith("/account-settings/data")) return hasPanelAccess(session, "data");
  if (path === "/account-settings" || path === "/kpi-settings" || path === "/messenger-bots") {
    const tab = path === "/kpi-settings" ? "kpi"
      : path === "/messenger-bots" ? "messenger" : new URLSearchParams(search).get("tab");
    if (tab === "messenger" && session?.role !== "org_admin") return false;
    return tab && SETTINGS_ACCESS[tab] ? hasPanelAccess(session, SETTINGS_ACCESS[tab])
      : Object.values(SETTINGS_ACCESS).some(section => hasPanelAccess(session, section));
  }
  if (path === "/setup") {
    const tab = new URLSearchParams(search).get("tab");
    if (tab && SETUP_TABS[tab]) return hasPanelAccess(session, SETUP_TABS[tab]);
    return Object.values(SETUP_TABS).some(section => hasPanelAccess(session, section));
  }
  const sections: Array<[string, string]> = [
    ["/", "dashboard"], ["/calls", "calls"], ["/voicemails", "calls"],
    ["/meetings", "meetings"], ["/jalase-negar-install", "meetings"], ["/exports/reports", "reports"],
    ["/exports/meetings", "meetings"], ["/exports/calls", "calls"],
    ["/contacts", "contacts"], ["/extensions", "extensions"],
    ["/tasks", "tasks"], ["/assistant", "assistant"], ["/scheduled-reports", "reports"],
    ["/operator-scores", "scores"], ["/account", "billing"], ["/checkout", "billing"],
    ["/billing", "billing"], ["/payment-result", "billing"], ["/install", "setup"],
    ["/freepbx-servers", "pbx_servers"], ["/module-changelog", "releases"], ["/api-docs", "api_docs"],
  ];
  const section = sections.find(([prefix]) => path === prefix || (prefix !== "/" && path.startsWith(prefix + "/")))?.[1];
  return section ? hasPanelAccess(session, section) : true;
}

export function panelHome(session: PanelSession): string {
  return ["/", "/calls", "/meetings", "/contacts", "/extensions", "/tasks", "/assistant",
    "/scheduled-reports", "/operator-scores", "/account", "/account-settings", "/setup",
    "/freepbx-servers", "/module-changelog", "/api-docs"].find(path => canVisitPanel(session, path)) ?? "/profile";
}
