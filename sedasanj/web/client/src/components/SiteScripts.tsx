import { appendSiteScripts, dropForeignSiteScripts, type ScriptManifest } from "../lib/siteScripts.mjs";
import { useEffect } from "react";
import { useAuth } from "../auth";
import { request } from "../api";

// Keep execution document-scoped, including React StrictMode's effect replay.
let activeScope: string | null = null;
let appliedScope: string | null = null;
let runId = 0;

export default function SiteScripts() {
  const { session, loading } = useAuth();
  const scope = session ? "customer" : "public";
  useEffect(() => {
    if (loading) return;
    const id = ++runId;
    const switching = activeScope !== null && activeScope !== scope;
    activeScope = scope;
    let cancelled = false;
    const isActive = () => !cancelled && runId === id && activeScope === scope;
    // Swap the tags in place instead of reloading the document: a reload right after login painted
    // the freshly rendered panel for a moment and then showed the boot overlay in front of it.
    if (switching) {
      appliedScope = null;
      dropForeignSiteScripts(document, scope);
    }
    if (appliedScope === scope) return;
    void request<ScriptManifest>(`/v1/site/scripts/${scope}`)
      .then(async manifest => {
        if (!isActive() || appliedScope === scope) return;
        appliedScope = scope;
        await appendSiteScripts(manifest, scope, {
          document,
          isActive,
          reportFailure: () => console.warn("Site script failed to load; check the configured URL and browser CSP report, then reload."),
        });
      }).catch(() => console.warn("Site scripts could not be loaded; reload the page to retry."));
    return () => { cancelled = true; };
  }, [loading, scope]);
  return null;
}
