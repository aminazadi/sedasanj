import { useToast } from "@cbi/web-shared/components/Toast";
import { Icon } from "@iconify/react";
import arrowLeftIcon from "@iconify-icons/lucide/arrow-left";
import checkIcon from "@iconify-icons/lucide/check";
import clipboardIcon from "@iconify-icons/lucide/copy";
import clockIcon from "@iconify-icons/lucide/clock";
import downloadIcon from "@iconify-icons/lucide/download";
import phoneDeviceIcon from "@iconify-icons/lucide/smartphone";
import scanIcon from "@iconify-icons/lucide/scan-line";
import shieldOffIcon from "@iconify-icons/lucide/shield-off";
import triangleAlertIcon from "@iconify-icons/lucide/triangle-alert";
import unlinkIcon from "@iconify-icons/lucide/unlink";
import xIcon from "@iconify-icons/lucide/x";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BrandQrCode } from "./BrandQrCode";
import { jalaseNegarConfig } from "../agentConfig";
import { fmt, request } from "../api";
import { downloadJsonFile } from "../utils/download";
import ConfirmDialog from "./ConfirmDialog";
import { ErrorBox } from "./Widgets";
import { EMPTY_STATE_ART } from "./pageArt";
import type { MeetingDevice, MeetingPairingCode } from "../types";

/** The backend issues pairing codes with a 15-minute lifetime. */
const PAIRING_TTL_MS = 15 * 60 * 1000;

export default function JalaseNegarPairing() {
  const notify = useToast();
  const [pairing, setPairing] = useState<MeetingPairingCode | null>(null);
  const [devices, setDevices] = useState<MeetingDevice[]>([]);
  const [devicesLoading, setDevicesLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [revokeCandidate, setRevokeCandidate] = useState<MeetingDevice | null>(null);
  const [codeDialogOpen, setCodeDialogOpen] = useState(false);
  const [now, setNow] = useState(() => Date.now());

  const loadDevices = useCallback(async () => {
    try {
      const response = await request<{ items: MeetingDevice[] }>("/v1/meetings/devices");
      setDevices(response.items);
      setError(null);
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setDevicesLoading(false);
    }
  }, []);

  useEffect(() => { void loadDevices(); }, [loadDevices]);

  useEffect(() => {
    if (!pairing) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [pairing]);

  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setCopied(false), 2500);
    return () => window.clearTimeout(timer);
  }, [copied]);

  async function createCode() {
    setBusy(true);
    setError(null);
    setCopied(false);
    try {
      setPairing(await request<MeetingPairingCode>("/v1/meetings/devices/pairing-codes", { method: "POST", body: {} }));
      notify("کد اتصال ساخته شد.");
      setNow(Date.now());
      setCodeDialogOpen(true);
      // The app pairs with this code; refresh the list so a fresh device shows up after it connects.
      void loadDevices();
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function copyCode() {
    if (!pairing) return;
    try {
      await navigator.clipboard.writeText(pairing.pairing_code);
      notify("کد اتصال کپی شد.");
      setCopied(true);
    } catch {
      setError("کپی خودکار ممکن نشد؛ کد را دستی انتخاب و کپی کنید.");
    }
  }

  async function revoke(device: MeetingDevice) {
    setBusy(true);
    setError(null);
    try {
      await request<void>(`/v1/meetings/devices/${device.id}`, { method: "DELETE" });
      notify("اتصال دستگاه لغو شد.");
      setRevokeCandidate(null);
      await loadDevices();
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const expiresInMs = pairing ? Date.parse(pairing.expires_at) - now : 0;
  const expired = pairing !== null && expiresInMs <= 0;
  const config = pairing ? jalaseNegarConfig(pairing.server_url, pairing.pairing_code, pairing.expires_at) : "";
  const minutes = Math.floor(Math.max(0, expiresInMs) / 60000);
  const seconds = Math.floor((Math.max(0, expiresInMs) % 60000) / 1000);
  const remaining = `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  const remainingPercent = pairing ? Math.max(0, Math.min(100, (expiresInMs / PAIRING_TTL_MS) * 100)) : 0;
  const isExpiringSoon = pairing !== null && !expired && expiresInMs <= 2 * 60 * 1000;
  const activeDevices = devices.filter((device) => !device.revoked_at);
  const lastUsedAt = activeDevices.reduce<string | null>(
    (latest, device) => (device.last_used_at && (!latest || device.last_used_at > latest) ? device.last_used_at : latest),
    null,
  );

  useEffect(() => {
    if (!codeDialogOpen) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setCodeDialogOpen(false);
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [codeDialogOpen]);

  useEffect(() => {
    if (expired) setCodeDialogOpen(false);
  }, [expired]);

  return (
    <section className="card integ-card pair-shell" aria-labelledby="jalase-negar-title">
      <header className="pair-head">
        <div className="pair-head-copy">
          <h2 id="jalase-negar-title" className="pair-title">اتصال اپ جلسه‌نگار</h2>
          <ul className="pair-facts">
            <li><Icon icon={clockIcon} className="h-4 w-4" aria-hidden="true" /><span>{lastUsedAt ? `آخرین فعالیت: ${fmt.dateTime(lastUsedAt)}` : "هنوز جلسه‌ای ارسال نشده است"}</span></li>
            <li><Icon icon={shieldOffIcon} className="h-4 w-4" aria-hidden="true" /><span>دسترسی هر دستگاه جداگانه قابل ابطال است</span></li>
          </ul>
        </div>
        <div className="pair-head-actions">
          <span className={`pair-status ${activeDevices.length ? "is-online" : "is-idle"}`}>
            {activeDevices.length ? `${fmt.int(activeDevices.length)} دستگاه متصل` : "در انتظار اتصال"}
          </span>
          <Link className="btn-ghost" to="/jalase-negar-install"><Icon icon={downloadIcon} className="h-4 w-4" aria-hidden="true" />نصب اپ</Link>
          <Link className="btn-ghost" to="/meetings">جلسه‌ها</Link>
        </div>
      </header>

      <div className="pair-body">
        <ErrorBox message={error} />
        <div className="pair-stage">
          <section className="pair-block" aria-labelledby="pair-code-title">
            <div className="pair-block-head">
              <h3 className="pair-block-title" id="pair-code-title">کد اتصال</h3>
              {pairing && !expired ? (
                <span className={`pair-timer ${isExpiringSoon ? "is-low" : ""}`} dir="ltr" data-keep-latin-digits aria-label={`${minutes} دقیقه و ${seconds} ثانیه باقی مانده`}>
                  {remaining}
                </span>
              ) : null}
            </div>
            <div className="pair-block-body">
              {pairing && !expired ? (
                <div className="pair-active">
                  <Icon icon={scanIcon} className="h-5 w-5" aria-hidden="true" />
                  <div className="pair-active-copy">
                    <strong>کد اتصال فعال است</strong>
                    <p>تا {remaining} دیگر معتبر است؛ برای دیدن QR و کد، پنجرهٔ اتصال را باز کنید.</p>
                  </div>
                  <div className="pair-active-actions">
                    <button type="button" className="btn" onClick={() => setCodeDialogOpen(true)}>نمایش کد اتصال</button>
                    <button type="button" className="btn-ghost" onClick={() => void createCode()} disabled={busy}>{busy ? "در حال ساخت…" : "کد جدید"}</button>
                  </div>
                </div>
              ) : (
                <div className="pair-empty">
                  <img className="panel-empty__art" src={EMPTY_STATE_ART} alt="" aria-hidden="true" loading="lazy" decoding="async" />
                  <strong>{expired ? "کد قبلی منقضی شد" : "هنوز کد اتصالی نساخته‌اید"}</strong>
                  <p>{expired ? "برای ادامه، یک کد تازه بسازید و آن را در اپ اسکن کنید." : "یک کد یک‌بارمصرف بسازید و در اپ جلسه‌نگار اسکن کنید؛ پس از اتصال، جلسه‌های ضبط‌شده خودکار به پنل ارسال می‌شوند."}</p>
                  <button type="button" className="btn" onClick={() => void createCode()} disabled={busy}>{busy ? "در حال ساخت…" : expired ? "ساخت کد جدید" : "ساخت کد اتصال"}</button>
                </div>
              )}
            </div>
          </section>

          <section className="pair-block" aria-labelledby="pair-devices-title">
            <div className="pair-block-head">
              <h3 className="pair-block-title" id="pair-devices-title">دستگاه‌های متصل <span className="pair-block-count">({fmt.int(activeDevices.length)})</span></h3>
              <Link to="/jalase-negar-install" className="pair-help-link">راهنمای اتصال<Icon icon={arrowLeftIcon} className="h-4 w-4" aria-hidden="true" /></Link>
            </div>
            <div className="pair-block-body">
              {devicesLoading ? <p className="pair-muted">در حال دریافت دستگاه‌ها…</p> : null}
              {!devicesLoading && activeDevices.length === 0 ? (
                <div className="pair-empty">
                  <img className="panel-empty__art" src={EMPTY_STATE_ART} alt="" aria-hidden="true" loading="lazy" decoding="async" />
                  <p>هنوز دستگاهی متصل نیست. پس از اسکن کد، دستگاه‌ها همین‌جا فهرست می‌شوند و می‌توانید دسترسی هرکدام را جداگانه ابطال کنید.</p>
                </div>
              ) : null}
              {activeDevices.length > 0 ? (
                <ul className="device-list">
                  {activeDevices.map((device) => (
                    <li key={device.id} className="device-row">
                      <span className="device-icon" aria-hidden="true"><Icon icon={phoneDeviceIcon} className="h-4 w-4" /></span>
                      <div className="device-body">
                        <div className="device-head">
                          <strong>{device.label || "دستگاه بدون نام"}</strong>
                          <span className="device-id" dir="ltr" data-keep-latin-digits>{device.token_prefix}…</span>
                        </div>
                        <p className="device-meta">
                          <span>آخرین فعالیت: {device.last_used_at ? fmt.dateTime(device.last_used_at) : "هنوز استفاده نشده"}</span>
                          <span>اتصال: {fmt.date(device.created_at)}</span>
                        </p>
                      </div>
                      <button type="button" className="device-revoke" onClick={() => setRevokeCandidate(device)} disabled={busy} aria-label={`ابطال دسترسی ${device.label || "دستگاه بدون نام"}`}>
                        <Icon icon={unlinkIcon} className="h-4 w-4" aria-hidden="true" />ابطال
                      </button>
                    </li>
                  ))}
                </ul>
              ) : null}
              {activeDevices.length > 0 ? (
                <p className="pair-foot-note">اگر دستگاه‌تان گم شده یا دیگر استفاده نمی‌شود، دسترسی آن را ابطال کنید؛ برای اتصال دوباره کد جدید لازم است.</p>
              ) : null}
            </div>
          </section>
        </div>
      </div>

      {codeDialogOpen && pairing && !expired ? (
        <div
          className="pair-modal"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setCodeDialogOpen(false);
          }}
        >
          <div className="pair-modal-card" role="dialog" aria-modal="true" aria-labelledby="pair-dialog-title" dir="rtl">
            <header className="pair-modal-head">
              <div className="pair-modal-copy">
                <div className="pair-modal-title-row">
                  <h2 id="pair-dialog-title" className="pair-modal-title">اتصال دستگاه جدید</h2>
                  <span className={`pair-timer ${isExpiringSoon ? "is-low" : ""}`} dir="ltr" data-keep-latin-digits aria-label={`${minutes} دقیقه و ${seconds} ثانیه باقی مانده`}>
                    {remaining}
                  </span>
                </div>
                <p className="pair-modal-sub">کد یک‌بارمصرف را با دوربین اپ جلسه‌نگار اسکن کنید، یا فایل پیکربندی را در اپ بارگذاری کنید.</p>
              </div>
              <button type="button" className="pair-modal-close" onClick={() => setCodeDialogOpen(false)} aria-label="بستن پنجره" autoFocus>
                <Icon icon={xIcon} className="h-4 w-4" aria-hidden="true" />
              </button>
            </header>

            <div className="pair-modal-body">
              <div className="pair-code">
                <div className="pair-qr">
                  <BrandQrCode value={config} size={184} level="M" marginSize={2} title="کد اتصال اپ جلسه‌نگار" />
                  <span>اسکن با دوربین اپ</span>
                </div>
                <div className="pair-code-info">
                  <div>
                    <p className="pair-label">کد یک‌بارمصرف</p>
                    <div className="pair-code-value">
                      <p className="pair-code-text" dir="ltr" data-keep-latin-digits>{pairing.pairing_code}</p>
                      <button type="button" className="pair-copy" onClick={() => void copyCode()}>
                        <Icon icon={copied ? checkIcon : clipboardIcon} className="h-4 w-4" aria-hidden="true" />
                        {copied ? "کپی شد" : "کپی"}
                      </button>
                    </div>
                    <span className="sr-only" role="status" aria-live="polite">{copied ? "کد اتصال کپی شد" : ""}</span>
                  </div>
                  <div className="pair-progress">
                    <div className="pair-progress-row">
                      <span>اعتبار باقی‌مانده</span>
                      <span className={isExpiringSoon ? "is-low" : undefined} dir="ltr" data-keep-latin-digits>{remaining}</span>
                    </div>
                    <div className={`pair-progress-bar ${isExpiringSoon ? "is-low" : ""}`} role="presentation">
                      <span style={{ width: `${remainingPercent}%` }} />
                    </div>
                  </div>
                  <p className="pair-note">
                    <Icon icon={triangleAlertIcon} className="h-4 w-4" aria-hidden="true" />
                    این کد یک‌بارمصرف است و برای امنیت حساب، آن را با کسی به اشتراک نگذارید.
                  </p>
                </div>
              </div>

              <footer className="pair-modal-foot">
                <button type="button" className="btn" onClick={() => void createCode()} disabled={busy}>{busy ? "در حال ساخت…" : "ساخت کد جدید"}</button>
                <button type="button" className="btn-ghost" onClick={() => downloadJsonFile("jalase-negar-config.json", config)}><Icon icon={downloadIcon} className="h-4 w-4" aria-hidden="true" />دانلود فایل پیکربندی</button>
                <button type="button" className="btn-ghost pair-modal-done" onClick={() => setCodeDialogOpen(false)}>بستن</button>
              </footer>
            </div>
          </div>
        </div>
      ) : null}

      <ConfirmDialog
        open={revokeCandidate !== null}
        title="ابطال دسترسی دستگاه"
        description="این دستگاه دیگر نمی‌تواند جلسه ارسال کند. برای اتصال دوباره باید کد اتصال جدید بسازید."
        confirmLabel="ابطال دسترسی"
        destructive
        busy={busy}
        onCancel={() => setRevokeCandidate(null)}
        onConfirm={() => { if (revokeCandidate) void revoke(revokeCandidate); }}
      />
    </section>
  );
}
