import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ToastProvider } from "../../src/components/Toast";
import { AuthProvider } from "../../src/auth";
import TenantDatabases from "../../src/pages/TenantDatabases";
import OrganizationData from "../../../client/src/pages/OrganizationData";
import "../../src/index.css";

const first = "11111111-1111-4111-8111-111111111111";
const second = "22222222-2222-4222-8222-222222222222";
const gib = 1024 ** 3;
const measuredAt = "2026-12-07T04:30:00Z";
const inventory = {
  measured_at: measuredAt, audio_retention_days: 30, audio_bytes: 4096,
  assistant_file_bytes: 2048, archive_bytes: 1024, pending_audio_cleanup_bytes: 512,
  database_bytes: null, database_backup_bytes: 0, duplicate_audio_candidate_bytes: 0,
  largest_relations: [], object_store: null,
};
const gift = {
  measured_at: measuredAt, gift_bytes: 10 * gib, live_audio_bytes: 5 * gib,
  pending_audio_cleanup_bytes: gib, available_gift_bytes: 4 * gib, over_gift_bytes: 0,
};
const tick = (ms = 70) => new Promise(resolve => setTimeout(resolve, ms));
let failOrganization = true;
const observationPaths: string[] = [];

window.fetch = async (input) => {
  const { pathname } = new URL(String(input), location.origin);
  if (pathname === "/v1/account/data/backup/settings") return Response.json({
    enabled: false, cadence: "daily", local_time: "03:00", weekday: 0,
    destination: {}, timezone: "Asia/Tehran", next_run_at: null, max_bytes: 5 * gib,
    has_password: false, has_recovery_key: false, allow_plain_ftp: false,
  });
  if (pathname === "/v1/admin/tenant-databases") return Response.json({
    total: 2, items: [first, second].map((tenant_id, i) => ({
      tenant_id, tenant_name: `سازمان ${i + 1}`, database_status: "ready",
    })),
  });
  if (pathname.endsWith("/storage/observation")) {
    observationPaths.push(pathname);
    if (pathname.startsWith("/v1/account/") && failOrganization) return Response.json({}, { status: 503 });
    if (pathname.includes(second)) {
      await tick(230);
      return Response.json({ ...gift, gift_bytes: gib, available_gift_bytes: 0, over_gift_bytes: 5 * gib });
    }
    return Response.json(gift);
  }
  if (pathname.endsWith("/storage")) return Response.json(inventory);
  throw new Error(`Unexpected request: ${pathname}`);
};

function check(condition: unknown, message: string) {
  if (!condition) throw new Error(message);
}

function button(name: string, parent: ParentNode = document) {
  const match = Array.from(parent.querySelectorAll("button")).find(item => item.textContent?.trim() === name);
  if (!match) throw new Error(`Missing button: ${name}`);
  return match;
}

async function run() {
  const root = createRoot(document.getElementById("root")!);
  root.render(<BrowserRouter key="client"><ToastProvider><OrganizationData /></ToastProvider></BrowserRouter>);
  await tick();
  check(document.body.textContent?.includes("فایل‌های دستیار"), "Gift report errors must not hide existing inventory");
  check(document.body.textContent?.includes("گزارش فضای هدیه در دسترس نیست"), "Gift report errors have a localized state");
  failOrganization = false;
  button("دریافت دوبارهٔ فضای هدیه").click();
  await tick();
  const summary = () => document.querySelector('[aria-label="فضای هدیهٔ صوت ابری"]')?.textContent;
  check(summary()?.includes("۱۰ گیبی‌بایت") && summary()?.includes("۴ گیبی‌بایت"), "Report displays exact gift and available bytes");
  check(!summary()?.includes("مصرف بیشتر از هدیه"), "Available capacity does not display an overage");

  const url = new URL(location.href);
  url.searchParams.set("storage", first);
  history.replaceState(null, "", url);
  root.render(<BrowserRouter key="staff"><AuthProvider><ToastProvider><TenantDatabases /></ToastProvider></AuthProvider></BrowserRouter>);
  await tick();
  check(summary()?.includes("۱۰ گیبی‌بایت"), "The admin report opens from the URL");
  const secondRow = Array.from(document.querySelectorAll("tbody tr")).find(row => row.textContent?.includes("سازمان 2"))!;
  button("مصرف فضا", secondRow).click();
  await tick();
  check(!summary()?.includes("۱۰ گیبی‌بایت"), "Switching tenant hides the previous tenant's snapshot during loading");
  check(new URL(location.href).searchParams.get("storage") === second, "Selected tenant remains in the URL");
  await tick(230);
  check(summary()?.includes("مصرف بیشتر از هدیه") && summary()?.includes("۵ گیبی‌بایت"), "Overage is visible for the selected tenant");
  const observationCount = observationPaths.length;
  button("اندازه‌گیری فایل‌های استوریج").click();
  await tick();
  check(observationPaths.length === observationCount, "Scanning physical objects does not request another gift snapshot");
  check(document.documentElement.scrollWidth <= innerWidth + 1, "Storage reports fit the viewport");
  root.unmount();
}

run().then(() => {
  document.getElementById("results")!.textContent = JSON.stringify({ passed: true });
}).catch((error: Error) => {
  document.getElementById("results")!.textContent = JSON.stringify({ passed: false, error: error.message });
});
