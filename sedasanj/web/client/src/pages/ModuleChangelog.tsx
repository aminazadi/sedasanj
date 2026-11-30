import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import ReleaseTimeline, { type ReleaseEntry } from "@cbi/web-shared/components/ReleaseTimeline";
import { ErrorBox, Loading } from "../components/Widgets";
import { PageHeader } from "../components/PageHeader";
import { loadReleases, sanitizeHtml } from "../moduleUpdates";

export default function ModuleChangelog({ embedded = false }: { embedded?: boolean }) {
  const [params, setParams] = useSearchParams();
  const product = params.get("product") === "issabel-recuploader" ? "issabel-recuploader" : "freepbx-recuploader";
  const [entries, setEntries] = useState<ReleaseEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setEntries(null);
    setError(null);
    loadReleases(product)
      .then((page) => setEntries(page.items))
      .catch((err) => setError((err as Error).message));
  }, [product]);

  // The servers tab links to one version; scroll to it once the timeline has rendered.
  useEffect(() => {
    if (!entries?.length) return;
    const hash = window.location.hash.slice(1);
    if (!hash) return;
    document.getElementById(hash)?.scrollIntoView({ block: "center" });
  }, [entries]);

  return (
    <div className="space-y-4">
      {embedded ? null : <PageHeader title="تغییرات نسخه‌های ماژول مرکز تلفن" description="هر نسخهٔ جدید در صفحهٔ «Seda Sanj» پنل مرکز تلفن شما با یک دکمه نصب می‌شود؛ پیش از نصب، فایل امضا و یک نسخهٔ پشتیبان گرفته می‌شود." />}
      <ErrorBox message={error} />
      <div className="flex flex-wrap items-center gap-2">
        <select className="input max-w-xs" aria-label="نوع مرکز تلفن" value={product} onChange={(event) => setParams((current) => { const next = new URLSearchParams(current); next.set("product", event.target.value); return next; })}>
          <option value="freepbx-recuploader">FreePBX</option><option value="issabel-recuploader">ایزابل</option>
        </select>
      </div>
      <section className="card">
        {entries === null && !error ? <Loading /> : <ReleaseTimeline entries={entries ?? []} sanitize={sanitizeHtml} />}
      </section>
    </div>
  );
}
