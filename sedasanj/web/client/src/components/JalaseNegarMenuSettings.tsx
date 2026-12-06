import { useToast } from "@cbi/web-shared/components/Toast";
import { useState } from "react";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import { request } from "../api";
import { invalidateJalaseMenu } from "../lib/jalaseMenu";
import { Empty, ErrorBox } from "./Widgets";
import { useResource } from "@cbi/web-shared/lib/useResource";

interface MenuEntry { code: string; label: string; hidden?: boolean }
interface MenuResponse { items: MenuEntry[]; hidden: string[]; categories: MenuEntry[] }

/** Org admins choose which Jalase-Negar document categories show in the panel's Jalase-Negar menu group. */
export default function JalaseNegarMenuSettings() {
  const notify = useToast();
  const [version, setVersion] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const menu = useResource<MenuResponse>((signal) => request<MenuResponse>("/v1/jalase/org-menu", { signal }), [version]);

  async function toggle(code: string, hidden: boolean) {
    setBusy(code);
    setError(null);
    try {
      await request(`/v1/jalase/org-menu/${encodeURIComponent(code)}/hidden`, { method: "PUT", body: { hidden } });
      notify(hidden ? "گزینه از منوی جلسه‌نگار پنهان شد." : "گزینه در منوی جلسه‌نگار نمایش داده می‌شود.");
      // The sidebar keeps this list between visits; drop it so the next page load shows the change.
      invalidateJalaseMenu();
      setVersion((current) => current + 1);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(null);
    }
  }

  const categories = menu.data?.categories ?? [];
  return (
    <section className="card space-y-4" aria-labelledby="jalase-negar-menu-title">
      <div>
        <h2 id="jalase-negar-menu-title" className="font-bold">منوی جلسه‌نگار</h2>
        <p className="section-hint">هر دسته‌ای که خاموش کنید از گروه «جلسه‌نگار» در منوی کناری حذف می‌شود و اسناد آن پاک نمی‌شوند.</p>
      </div>
      <ErrorBox message={menu.error ?? null} />
      <ErrorBox message={error} transient />
      {!menu.loading && categories.length === 0 ? <Empty>هنوز دسته‌ای برای جلسه‌نگار منتشر نشده است.</Empty> : null}
      <ul className="menu-toggle-grid">
        {categories.map((entry) => (
          <li key={entry.code} className="menu-toggle-item">
            <span className={`menu-toggle-label ${entry.hidden ? "is-off" : ""}`}>{entry.label}</span>
            <ToggleSwitch
              checked={!entry.hidden}
              disabled={busy === entry.code}
              onChange={(checked) => void toggle(entry.code, !checked)}
              label={`نمایش «${entry.label}» در منو`}
              labelClassName="sr-only"
            />
          </li>
        ))}
      </ul>
    </section>
  );
}
