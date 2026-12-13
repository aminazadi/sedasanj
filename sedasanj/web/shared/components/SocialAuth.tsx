import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import bale from "../assets/bale.webp";
import bazaar from "../assets/bazaar.webp";
import telegram from "../assets/telegram.webp";
import socialLinkArt from "../assets/auth/social-link.svg";
import socialOrganizationArt from "../assets/auth/social-organization.svg";
import socialStartArt from "../assets/auth/social-start.svg";
import socialVerifyArt from "../assets/auth/social-verify.svg";
import { cssUrl } from "../lib/cssUrl";
import {
  canAutoComplete, clearPending, launchStep, readPending, savePending,
} from "../lib/socialFlow";
import DialogShell from "./DialogShell";
import "./social-auth.css";

export const socialLabels = {
  google: "گوگل",
  github: "گیت‌هاب",
  telegram: "تلگرام",
  bale: "بله",
  bazaar: "بازار",
};
export type Provider = keyof typeof socialLabels;
export type Surface = "customer" | "signup" | "quick_demo" | "jalase" | "staff";
export type SocialRequest = <T>(path: string, options?: { method?: string; body?: unknown; retry?: boolean }) => Promise<T>;
export interface SocialSession {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  token_type: string;
  requires_payment?: boolean;
  plan?: string;
}
interface Flow {
  flow_id: string;
  proof: string;
  url: string;
  browser_code?: string;
  bale_command?: string;
}
interface Verified {
  verified: boolean;
  linked: boolean;
  requires_totp: boolean;
  email?: string;
}
interface Account {
  user_id: string;
  organization_name: string;
  active: boolean;
  requires_totp: boolean;
}
interface PhoneProof {
  verified_token: string;
  accounts: Account[];
}

const endpoint = "/v1/social-auth";
const defaultMessage = "اتصال برقرار نشد. اینترنت را بررسی کنید و دوباره تلاش کنید.";
const normalize = (value: string) => value.replace(/[۰-۹٠-٩]/g, (digit) =>
  String(digit.charCodeAt(0) & 15),
);
const resumeMessage = "ادامهٔ ورود پیدا نشد. دوباره از دکمهٔ سرویس شروع کنید.";
const failedMessage = "تأیید ورود انجام نشد. دوباره از دکمهٔ سرویس شروع کنید.";

function storage(): Storage | null {
  try {
    return localStorage;
  } catch {
    return null;
  }
}

const brandImages: Partial<Record<Provider, string>> = { bale, telegram, bazaar };

function Brand({ provider }: { provider: Provider }) {
  const image = brandImages[provider];
  if (image) return <img alt="" src={image} width="20" height="20" />;
  if (provider === "github") return (
    <svg aria-hidden="true" viewBox="0 0 16 16" width="20" height="20" fill="currentColor">
      <path d="M8 0a8 8 0 0 0-2.53 15.59c.4.07.55-.17.55-.38v-1.49c-2.23.49-2.7-.95-2.7-.95-.37-.92-.89-1.17-.89-1.17-.73-.5.06-.49.06-.49.8.06 1.22.83 1.22.83.71 1.22 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.65-.89-3.65-3.96 0-.88.31-1.59.82-2.15-.08-.2-.35-1.02.08-2.13 0 0 .67-.21 2.2.82A7.66 7.66 0 0 1 8 3.84c.68 0 1.36.09 2 .27 1.53-1.03 2.2-.82 2.2-.82.43 1.11.16 1.93.08 2.13.51.56.82 1.27.82 2.15 0 3.08-1.87 3.75-3.66 3.95.29.25.54.73.54 1.48v2.21c0 .21.15.46.55.38A8 8 0 0 0 8 0Z" />
    </svg>
  );
  return <svg aria-hidden="true" viewBox="0 0 48 48" width="20" height="20">
    <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.2 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.42 13.72 17.73 9.5 24 9.5Z"/>
    <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6C44.4 38.03 46.98 31.9 46.98 24.55Z"/>
    <path fill="#FBBC05" d="M10.54 28.59a14.41 14.41 0 0 1 0-9.18l-7.98-6.19a24 24 0 0 0 0 21.56Z"/>
    <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.91-5.8l-7.73-6c-2.15 1.45-4.92 2.3-8.18 2.3-6.27 0-11.58-4.22-13.46-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48Z"/>
  </svg>;
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="social-field"><span>{label}</span>{children}</label>;
}

export default function SocialAuth({
  request, surface, plan = "demo", onSession, accountPath, onConnections,
}: {
  request: SocialRequest;
  surface: Surface;
  plan?: string;
  onSession?: (session: SocialSession) => void;
  accountPath?: string;
  onConnections?: () => void;
}) {
  const instance = accountPath ? "profile" : surface;
  const storageKey = "ss.social." + instance;
  const [providers, setProviders] = useState<Provider[]>([]);
  const [connected, setConnected] = useState<Provider[]>([]);
  const [active, setActive] = useState<Provider | null>(null);
  const [flow, setFlow] = useState<Flow | null>(null);
  const [launched, setLaunched] = useState(false);
  const [verified, setVerified] = useState<Verified | null>(null);
  const [disconnect, setDisconnect] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [mobile, setMobile] = useState("");
  const [otpId, setOtpId] = useState("");
  const [sms, setSms] = useState("");
  const [phone, setPhone] = useState<PhoneProof | null>(null);
  const [account, setAccount] = useState("");
  const [email, setEmail] = useState("");
  const [sentEmail, setSentEmail] = useState("");
  const [mailCode, setMailCode] = useState("");
  const [organization, setOrganization] = useState("");
  const [manager, setManager] = useState("");
  const [totp, setTotp] = useState("");
  const [password, setPassword] = useState("");
  const [usePhone, setUsePhone] = useState(false);
  const [baleCode, setBaleCode] = useState("");
  const [baleSent, setBaleSent] = useState(false);
  const [autoCheck, setAutoCheck] = useState(false);
  const [signingIn, setSigningIn] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const autoCompleted = useRef(false);

  function refreshConnections() {
    if (accountPath) void request<{ providers: Provider[] }>(accountPath)
      .then(result => setConnected(result.providers)).catch(() => undefined);
  }

  useEffect(() => {
    void request<{ providers: Provider[] }>(endpoint + "/providers/" + surface)
      .then(result => setProviders(result.providers)).catch(() => undefined);
    refreshConnections();
    const params = new URLSearchParams(location.search);
    const provider = params.get("social");
    const outcome = params.get("social_status");
    const known = provider && provider in socialLabels ? provider as Provider : null;
    const previous = readPending<{ flow: Flow; provider: Provider }>(storage(), storageKey);
    if (previous && provider === previous.provider) {
      setActive(previous.provider);
      if (outcome === "error") {
        setError(failedMessage);
        clearPending(storage(), storageKey);
      } else {
        setFlow(previous.flow);
        setAutoCheck(outcome === "ok");
      }
    } else if (known && outcome) {
      // The provider returned without its pending flow: storage was cleared
      // (private window, another device) or the flow was started elsewhere.
      setActive(known);
      setError(outcome === "error" ? failedMessage : resumeMessage);
    }
  }, [request, surface, accountPath, storageKey]);

  useEffect(() => {
    function onStorage(event: StorageEvent) {
      if (event.key === storageKey && event.newValue === null && active) close();
    }
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
    // close() only resets this dialog's state.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [storageKey, active]);

  useEffect(() => {
    if (active && !dialog.current?.open) dialog.current?.showModal();
    if (!active && dialog.current?.open) dialog.current.close();
  }, [active]);

  function updateUrl(provider?: Provider) {
    const url = new URL(location.href);
    if (provider) url.searchParams.set("social", provider);
    else url.searchParams.delete("social");
    url.searchParams.delete("social_status");
    history.replaceState(history.state, "", url);
  }

  function close() {
    setActive(null);
    setFlow(null);
    setLaunched(false);
    setVerified(null);
    setDisconnect(false);
    setError("");
    setMobile("");
    setOtpId("");
    setSms("");
    setPhone(null);
    setAccount("");
    setEmail("");
    setSentEmail("");
    setMailCode("");
    setOrganization("");
    setManager("");
    setTotp("");
    setPassword("");
    setUsePhone(false);
    setBaleCode("");
    setBaleSent(false);
    setSigningIn(false);
    autoCompleted.current = false;
    clearPending(storage(), storageKey);
    updateUrl();
  }

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try { await action(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : defaultMessage); }
    finally { setBusy(false); }
  }

  function post<T>(action: string, body: unknown) {
    return request<T>(endpoint + "/" + action, { method: "POST", body, retry: false });
  }
  function payload(current: Flow | null = flow) {
    return { flow_id: current?.flow_id, proof: current?.proof };
  }

  function start(provider: Provider) {
    setActive(provider);
    updateUrl(provider);
    if (connected.includes(provider)) {
      setDisconnect(true);
      return;
    }
    const popup = provider === "bale" || surface === "staff" ? null : window.open("about:blank", "_blank");
    if (popup) popup.opener = null;
    const returnTo = new URL(location.href);
    returnTo.searchParams.delete("social");
    returnTo.searchParams.delete("social_status");
    void run(async () => {
      try {
        const current = await post<Flow>("start", {
          provider, surface, plan, return_to: returnTo.toString(),
        });
        setFlow(current);
        savePending(storage(), storageKey, { flow: current, provider });
        if (popup && !popup.closed && current.browser_code) {
          const form = popup.document.createElement("form");
          form.method = "post";
          form.action = current.url;
          const input = popup.document.createElement("input");
          input.type = "hidden";
          input.name = "browser_code";
          input.value = current.browser_code;
          form.append(input);
          popup.document.body.append(form);
          form.submit();
          setLaunched(true);
        }
      } catch (reason) {
        popup?.close();
        throw reason;
      }
    });
  }

  async function status() {
    if (flow?.bale_command) await post("bale", { ...payload(), code: baleCode });
    const result = await post<Verified>("status", payload());
    if (!result.verified) throw new Error("پس از تأیید ورود در پنجرهٔ سرویس، دوباره ادامه را بزنید.");
    setVerified(result);
    setEmail(result.email || "");
  }

  useEffect(() => {
    if (!autoCheck) return;
    setAutoCheck(false);
    if (flow) void run(status);
    // The restored flow arrives in the same render that enables the check.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoCheck]);

  useEffect(() => {
    if (!active || !flow || flow.bale_command || verified || disconnect) return;
    let stopped = false;
    let timer = 0;
    let delay = 2000;
    const check = async () => {
      if (stopped) return;
      if (document.visibilityState === "visible") {
        try {
          const result = await post<Verified>("status", payload());
          if (stopped) return;
          if (result.verified) {
            setVerified(result);
            setEmail(result.email || "");
            return;
          }
        } catch (reason) {
          const code = (reason as { code?: string } | null)?.code;
          if (code === "social_auth_unavailable" || code === "social_auth_expired") {
            setError("تأیید ورود انجام نشد. دوباره از دکمهٔ سرویس شروع کنید.");
            return;
          }
        }
      }
      delay = Math.min(Math.round(delay * 1.5), 15000);
      timer = window.setTimeout(() => void check(), delay);
    };
    timer = window.setTimeout(() => void check(), delay);
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, flow, verified, disconnect]);

  async function sendSms() {
    const result = await request<{ otp_id: string }>("/v1/auth/phone/request", {
      method: "POST", body: { mobile }, retry: false,
    });
    setOtpId(result.otp_id);
    setSms("");
  }

  async function verifySms() {
    const result = disconnect
      ? await request<PhoneProof>("/v1/auth/phone/verify", {
        method: "POST", body: { otp_id: otpId, code: sms }, retry: false,
      })
      : await post<PhoneProof>("mobile/verify", { ...payload(), otp_id: otpId, code: sms });
    setPhone(result);
    if (result.accounts.length === 1) setAccount(result.accounts[0].user_id);
  }

  async function sendEmail() {
    await post("email", { ...payload(), email });
    setSentEmail(email);
    setMailCode("");
  }

  const newAccount = !accountPath && !verified?.linked && surface !== "staff";
  const needsPhone = (newAccount || Boolean(accountPath && usePhone));
  const candidate = phone?.accounts.find(item => item.user_id === account);
  const existing = Boolean(phone?.accounts.length);
  const fullSignup = newAccount && Boolean(phone) && !existing;
  // The provider already verified this address, so no second email code is needed.
  const trustedEmail = Boolean(fullSignup && verified?.email && email &&
    verified.email.toLowerCase() === email.toLowerCase());
  const stepUp = accountPath && !usePhone;
  const useTotp = Boolean(accountPath || verified?.requires_totp || candidate?.requires_totp);

  async function finish() {
    if (accountPath) {
      await request(disconnect ? `${accountPath}/${active}/disconnect` : accountPath, {
        method: "POST",
        body: { ...(!disconnect ? payload() : {}), password: password || undefined,
          mobile_grant: phone?.verified_token, totp: totp || undefined },
        retry: false,
      });
      refreshConnections();
      onConnections?.();
    } else {
      const result = await post<SocialSession>("complete", {
        ...payload(), mobile_grant: phone?.verified_token, user_id: account || undefined,
        email: fullSignup ? email : undefined,
        email_code: fullSignup && !trustedEmail ? mailCode : undefined,
        organization: organization || undefined, manager: manager || undefined,
        totp: totp || undefined,
      });
      onSession?.(result);
    }
    close();
  }

  // A linked account with no second factor needs no more input: complete the
  // sign-in as soon as the provider verification lands, showing the panel
  // loading instead of asking for another click.
  useEffect(() => {
    if (!canAutoComplete(verified, { accountPath: Boolean(accountPath), disconnect })) return;
    if (autoCompleted.current) return;
    autoCompleted.current = true;
    setSigningIn(true);
    void run(finish).finally(() => setSigningIn(false));
    // The ref keeps this to one run per verification; finish reads this render's state.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [verified]);

  function submit() {
    if (!verified && !disconnect) void run(status);
    else if (needsPhone && !otpId) void run(sendSms);
    else if (needsPhone && !phone) void run(verifySms);
    else if (fullSignup && !trustedEmail && sentEmail !== email) void run(sendEmail);
    else void run(finish);
  }

  const launch = launchStep(Boolean(flow), launched);
  const actions = providers.filter(provider => !connected.includes(provider));
  const visible = accountPath ? [...actions, ...connected] : providers;
  const artwork = signingIn ? undefined
    : disconnect ? socialLinkArt
      : verified ? (fullSignup ? socialOrganizationArt : socialVerifyArt)
        : socialStartArt;
  const title = signingIn ? "در حال ورود به حساب"
    : `${disconnect ? "قطع اتصال" : accountPath ? "اتصال حساب" : "ادامه با حساب"}${active ? " " + socialLabels[active] : ""}`;
  return <>
    {visible.length > 0 && <section className="social-entry" aria-label="حساب‌های اجتماعی" dir="rtl">
      {accountPath && <h2>حساب‌های اجتماعی</h2>}
      <div className="social-grid">
        {visible.map(provider => <button key={provider} type="button" className="social-brand"
          data-provider={provider} onClick={() => start(provider)}>
          <Brand provider={provider} />
          <span>{connected.includes(provider) ? "قطع اتصال " : accountPath ? "اتصال به " : "ادامه با "}{socialLabels[provider]}</span>
        </button>)}
      </div>
    </section>}
    <DialogShell
      dialogRef={dialog}
      open={Boolean(active)}
      title={title}
      titleId={`social-title-${instance}`}
      className="social-dialog"
      formClassName="social-form"
      artwork={artwork ? <div className="social-artwork" style={{ backgroundImage: cssUrl(artwork) }} aria-hidden="true" /> : undefined}
      error={error ? <p role="alert" className="social-error">{error}</p> : undefined}
      busy={busy || signingIn}
      onSubmit={submit}
      onClose={close}
      actions={signingIn ? undefined : <>
        <button type="button" className="social-secondary" disabled={busy} onClick={close}>بازگشت</button>
        {((flow && launch !== "waiting") || disconnect) &&
          !(surface === "staff" && !accountPath && verified && !verified.linked) &&
          <button type="submit" className="social-primary demo-button" disabled={busy}>
            {busy ? "در حال بررسی…" : disconnect ? "قطع اتصال" :
              verified && needsPhone && !otpId ? "ارسال پیامک" :
              verified && fullSignup && !trustedEmail && sentEmail !== email ? "ارسال کد ایمیل" :
              verified && newAccount && existing ? "تأیید اتصال و ورود" : "ادامه"}
          </button>}
      </>}
    >
      {signingIn ? <div className="social-loading" role="status" aria-live="polite">
        <span className="social-loading-mark" aria-hidden="true"><span /><span /><span /><span /></span>
        <p>در حال ورود به حساب ، لطفا منتظر باشید ...</p>
      </div> : <>
        {!verified && !disconnect && launch === "waiting" && <div className="social-waiting" role="status" aria-live="polite">
          <span className="social-loading-mark" aria-hidden="true"><span /><span /><span /><span /></span>
          <p className="social-hint">در حال انتظار برای تأیید در {active && socialLabels[active]}… پس از تأیید، خودکار ادامه می‌دهیم.</p>
        </div>}
        {!verified && !disconnect && launch === "fallback" && flow && <div className="social-step">
          <a className="social-launch" href={flow.url} target="_blank" rel="noreferrer">باز کردن {active && socialLabels[active]}</a>
          {flow.bale_command ? <>
            <p className="social-hint">این دستور را در گفت‌وگوی خصوصی بازو بفرستید و کد دریافتی را وارد کنید.</p>
            <div className="social-command">
              <code dir="ltr">{flow.bale_command}</code>
              <button type="button" className="social-copy" onClick={() => void run(async () => navigator.clipboard.writeText(flow.bale_command!))}>کپی</button>
            </div>
            <button type="button" className="social-open" disabled={busy} onClick={() => void run(async () => {
              const result = await post<{ sent: boolean }>("bale/check", payload());
              if (!result.sent) throw new Error("پیام بازو دریافت نشده است. ابتدا دستور بالا را در بله بفرستید.");
              setBaleSent(true);
            })}>بررسی پیام و ارسال کد</button>
            {baleSent && <p role="status" className="social-status">کد در گفت‌وگوی بازو ارسال شد.</p>}
            <Field label="کد بله"><input dir="ltr" autoComplete="one-time-code" inputMode="numeric"
              pattern="[0-9]{6}" required value={baleCode} onChange={event => setBaleCode(normalize(event.target.value))} /></Field>
          </> : <>
            <p className="social-hint">پس از تأیید در سرویس برگردید. اگر مرورگر کد خواست، کد زیر را وارد کنید.</p>
            <div className="social-command">
              <code dir="ltr">{flow.browser_code}</code>
              <button type="button" className="social-copy" disabled={busy}
                onClick={() => void run(async () => navigator.clipboard.writeText(flow.browser_code || ""))}>کپی</button>
            </div>
          </>}
        </div>}
        {(verified || disconnect) && <>
          {surface === "staff" && !accountPath && !verified?.linked &&
            <p>با روش فعلی وارد پنل شوید و حساب اجتماعی را از بخش امنیت متصل کنید.</p>}
          {accountPath && surface !== "staff" &&
            <button type="button" className="social-open" disabled={busy} onClick={() => setUsePhone(!usePhone)}>
              {usePhone ? "تأیید با گذرواژه" : "تأیید با پیامک"}
            </button>}
          {needsPhone && !phone && <>
            <Field label="شماره موبایل"><input dir="ltr" type="tel" required value={mobile}
              disabled={Boolean(otpId)} onChange={event => setMobile(normalize(event.target.value))} /></Field>
            {otpId && <><Field label="کد پیامک"><input dir="ltr" autoComplete="one-time-code"
              inputMode="numeric" pattern="[0-9]{6}" required value={sms}
              onChange={event => setSms(normalize(event.target.value))} /></Field>
              <button className="social-open" type="button" onClick={() => void run(sendSms)} disabled={busy}>ارسال دوباره</button></>}
          </>}
          {newAccount && existing && <Field label="اتصال به حساب قبلی">
            <select required value={account} onChange={event => setAccount(event.target.value)}>
              <option value="">سازمان را انتخاب کنید</option>
              {phone?.accounts.map(item => <option key={item.user_id} value={item.user_id} disabled={!item.active}>
                {item.organization_name}
              </option>)}
            </select>
          </Field>}
          {fullSignup && <>
            <Field label="ایمیل"><input dir="ltr" type="email" autoComplete="email" required value={email}
              onChange={event => setEmail(event.target.value)} /></Field>
            {(trustedEmail || sentEmail === email) && <>
              {!trustedEmail && <>
                <Field label="کد تأیید ایمیل"><input dir="ltr" inputMode="numeric" pattern="[0-9]{6}" required
                  value={mailCode} onChange={event => setMailCode(normalize(event.target.value))} /></Field>
                <button className="social-open" type="button" disabled={busy} onClick={() => void run(sendEmail)}>ارسال دوبارهٔ ایمیل</button>
              </>}
              <Field label="نام سازمان"><input required minLength={2} maxLength={120} value={organization} onChange={event => setOrganization(event.target.value)} /></Field>
              <Field label="نام صاحب حساب"><input required minLength={2} maxLength={80} value={manager} onChange={event => setManager(event.target.value)} /></Field>
            </>}
          </>}
          {stepUp && <Field label="گذرواژهٔ فعلی"><input dir="ltr" autoComplete="current-password" type="password" required
            value={password} onChange={event => setPassword(event.target.value)} /></Field>}
          {useTotp && <Field label={accountPath ? "کد دومرحله‌ای (در صورت فعال بودن)" : "کد دومرحله‌ای"}>
            <input dir="ltr" inputMode="numeric" pattern="[0-9]{6}" autoComplete="one-time-code" value={totp}
              required={!accountPath} onChange={event => setTotp(normalize(event.target.value))} />
          </Field>}
        </>}
      </>}
    </DialogShell>
  </>;
}
