import { useEffect, useState } from "react";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import { request } from "../api";
import { ErrorBox, Loading } from "../components/Widgets";

/**
 * The platform-default bot for each messenger, plus the onboarding copy every `/start` answers.
 *
 * This is the deployment-wide bot a chat can pair with when an organization runs none of its own,
 * so it is the super-admin's to deploy and only a super-admin's to edit. A tenant can never save
 * this token — `bots.register` refuses it — which is why this page exists at all.
 *
 * Three independent switches, deliberately kept apart: `available` is the build-level gate (Rubika
 * ships off until the server enables it), `enabled` says whether the platform is offered at all,
 * and `configured` says whether a working bot exists behind it. A platform can be enabled with no
 * bot (the honest state right after a fresh install) and disabled with a live bot (a kill switch
 * that must not delete the token).
 */
interface DefaultBot {
  platform: string;
  label: string;
  available: boolean;
  unavailable_reason?: string;
  enabled: boolean;
  configured: boolean;
  token_help: string;
  id?: string;
  bot_label?: string | null;
  token_hint?: string | null;
  external_id?: string;
  status?: "active" | "disabled";
  webhook_registered?: boolean;
}

interface Diagnosis {
  platform: string;
  platform_available: boolean;
  platform_enabled: boolean;
  bot_status: string;
  webhook_secret_stored: boolean;
  public_base_url: string;
  public_base_url_set: boolean;
  token: {
    ok: boolean;
    code?: string;
    detail?: string;
    username?: string | null;
    external_id?: string;
  };
  webhook: {
    supported: boolean;
    ok?: boolean;
    registered?: boolean;
    url_matches_expected?: boolean;
    pending_update_count?: number | null;
    last_error_message?: string | null;
    detail?: string;
    code?: string;
  };
}

function messageOf(exc: unknown): string {
  if (exc && typeof exc === "object" && "message" in exc) return String((exc as Error).message);
  return "خطای غیرمنتظره رخ داد؛ دوباره تلاش کنید.";
}

function Check({ ok, children }: { ok: boolean; children: React.ReactNode }) {
  return (
    <li className="flex items-start gap-2">
      <span className={ok ? "text-emerald-600" : "text-rose-600"}>{ok ? "✓" : "✗"}</span>
      <span>{children}</span>
    </li>
  );
}

function DiagnosisBox({ result }: { result: Diagnosis }) {
  const webhook = result.webhook;
  const pending = webhook.pending_update_count ?? 0;
  return (
    <div className="rounded-lg bg-slate-50 p-3 text-sm leading-7">
      <ul className="space-y-1">
        <Check ok={result.platform_available}>
          {result.platform_available
            ? "این پیام‌رسان در نسخهٔ فعلی پشتیبانی می‌شود."
            : "این پیام‌رسان در نسخهٔ فعلی خاموش است؛ متغیر MESSENGER_RUBIKA_ENABLED را روی سرور فعال کنید."}
        </Check>
        <Check ok={result.platform_enabled}>
          {result.platform_enabled
            ? "پیام‌رسان برای سازمان‌ها فعال است."
            : "پیام‌رسان برای سازمان‌ها فعال نیست؛ کلید «فعال برای سازمان‌ها» را روشن کنید."}
        </Check>
        <Check ok={result.bot_status === "active"}>
          {result.bot_status === "active"
            ? "ربات پیش‌فرض فعال است."
            : "ربات پیش‌فرض غیرفعال است؛ توکن را دوباره ذخیره کنید."}
        </Check>
        <Check ok={result.public_base_url_set}>
          {result.public_base_url_set
            ? `آدرس عمومی سرور برای وبهوک: ${result.public_base_url}`
            : "آدرس PUBLIC_BASE_URL تنظیم نشده؛ تا تنظیم نشدن آن وبهوک ثبت نمی‌شود."}
        </Check>
        <Check ok={result.token.ok}>
          {result.token.ok
            ? `توکن ربات معتبر است${result.token.username ? ` (${result.token.username})` : ""}.`
            : `توکن ربات پذیرفته نشد؛ ${result.token.detail ?? "تنظیمات را بررسی کنید."}`}
        </Check>
        <Check ok={result.webhook_secret_stored}>
          {result.webhook_secret_stored
            ? "کلید وبهوک ثبت شده است."
            : "وبهوک هنوز تنظیم نشده؛ دکمهٔ «تنظیم وبهوک» را بزنید."}
        </Check>
        {webhook.supported ? (
          <>
            <Check ok={Boolean(webhook.registered)}>
              {webhook.registered
                ? "وبهوک در پیام‌رسان ثبت شده است."
                : "پیام‌رسان هیچ وبهوکی برای این ربات ندارد؛ دوباره «تنظیم وبهوک» را بزنید."}
            </Check>
            <Check ok={Boolean(webhook.url_matches_expected)}>
              {webhook.url_matches_expected
                ? "آدرس وبهوک با آدرس فعلی سرور یکی است."
                : "آدرس وبهوک با آدرس فعلی سرور یکی نیست؛ وبهوک را دوباره تنظیم کنید."}
            </Check>
            {pending > 0 ? (
              <Check ok={false}>
                {`${pending} پیام در صف پیام‌رسان مانده است؛ یعنی پیام‌رسان نتوانسته به وبهوک ما برسد. دسترسی عمومی سرور و گواهی HTTPS را بررسی کنید.`}
              </Check>
            ) : null}
            {webhook.last_error_message ? (
              <Check ok={false}>{`آخرین خطای پیام‌رسان: ${webhook.last_error_message}`}</Check>
            ) : null}
          </>
        ) : (
          <li className="text-slate-600">
            {webhook.detail ??
              "این پیام‌رسان اطلاعات وبهوک را برنمی‌گرداند؛ دسترسی عمومی آدرس سرور را دستی بررسی کنید."}
          </li>
        )}
      </ul>
    </div>
  );
}

function OnboardingCard() {
  const [url, setUrl] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    request<{ tutorial_url: string | null }>("/v1/admin/messenger/onboarding")
      .then((value) => {
        setUrl(value.tutorial_url ?? "");
        setLoaded(true);
      })
      .catch((reason) => {
        setError(messageOf(reason));
        setLoaded(true);
      });
  }, []);

  async function save(next: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const saved = await request<{ tutorial_url: string | null }>(
        "/v1/admin/messenger/onboarding",
        { method: "PUT", body: { tutorial_url: next.trim() } },
      );
      setUrl(saved.tutorial_url ?? "");
      setNotice(saved.tutorial_url ? "لینک آموزش ذخیره شد." : "لینک آموزش حذف شد.");
    } catch (exc) {
      setError(messageOf(exc));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel space-y-3">
      <div>
        <h2 className="font-bold">پیام خوش‌آمد ربات</h2>
        <p className="mt-1 text-xs leading-6 text-slate-500">
          وقتی کاربری <bdi dir="ltr">/start</bdi> می‌فرستد، ربات نام «هوشیار» را معرفی می‌کند و
          از او می‌خواهد کد اتصالش را بفرستد. اگر لینک آموزش را اینجا وارد کنید، همان لینک در
          انتهای پیام نمایش داده می‌شود؛ اگر خالی بماند، بخش آموزش در پیام نمایش داده نمی‌شود.
        </p>
      </div>
      {!loaded ? (
        <Loading />
      ) : (
        <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
          <label>
            <span className="label">لینک آموزش اتصال (اختیاری)</span>
            <input
              className="input font-mono"
              dir="ltr"
              autoComplete="off"
              spellCheck={false}
              placeholder="https://example.com/help/messenger"
              value={url}
              disabled={busy}
              onChange={(event) => setUrl(event.target.value)}
            />
          </label>
          <div className="flex items-end gap-2">
            <button className="btn" disabled={busy} onClick={() => void save(url)}>
              ذخیره
            </button>
            <button
              className="btn-ghost"
              disabled={busy || !url.trim()}
              onClick={() => void save("")}
            >
              حذف لینک
            </button>
          </div>
        </div>
      )}
      {error ? <p className="text-sm text-rose-700">{error}</p> : null}
      {notice ? <p className="text-sm text-emerald-700">{notice}</p> : null}
    </section>
  );
}

function PlatformCard({
  bot,
  onChanged,
}: {
  bot: DefaultBot;
  onChanged: (next: DefaultBot) => void;
}) {
  const [token, setToken] = useState("");
  const [label, setLabel] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [diagnosis, setDiagnosis] = useState<Diagnosis | null>(null);

  async function run(action: () => Promise<DefaultBot | void>) {
    setBusy(true);
    setError(null);
    setNotice(null);
    setDiagnosis(null);
    try {
      const next = await action();
      if (next) onChanged({ ...bot, ...next });
    } catch (exc) {
      setError(messageOf(exc));
    } finally {
      setBusy(false);
    }
  }

  async function saveToken() {
    await run(async () => {
      const saved = await request<DefaultBot>(`/v1/admin/messenger/default-bots/${bot.platform}`, {
        method: "PUT",
        body: { token: token.trim(), label: label.trim() || null },
      });
      setToken("");
      setLabel("");
      setNotice("توکن ذخیره شد. اکنون وبهوک را تنظیم کنید.");
      return saved;
    });
  }

  async function toggleEnabled(enabled: boolean) {
    await run(async () => {
      await request(`/v1/admin/messenger/platforms/${bot.platform}`, {
        method: "PUT",
        body: { enabled },
      });
      setNotice(enabled ? "این پیام‌رسان برای سازمان‌ها فعال شد." : "این پیام‌رسان غیرفعال شد.");
      return { ...bot, enabled };
    });
  }

  async function diagnose() {
    if (!bot.id) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    setDiagnosis(null);
    try {
      setDiagnosis(
        await request<Diagnosis>(`/v1/admin/messenger/default-bots/${bot.id}/diagnose`, {
          method: "POST",
        }),
      );
    } catch (exc) {
      setError(messageOf(exc));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-bold">{bot.label}</h2>
        <div className="flex items-center gap-3">
          <span
            className={`rounded-full px-2 py-0.5 text-xs ${
              bot.configured
                ? "bg-emerald-50 text-emerald-700"
                : "bg-slate-100 text-slate-600"
            }`}
          >
            {bot.configured ? "ربات تنظیم شده" : "ربات تنظیم نشده"}
          </span>
          {bot.configured && bot.webhook_registered ? (
            <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-xs text-emerald-700">
              وبهوک ثبت شده
            </span>
          ) : null}
          <ToggleSwitch
            checked={bot.enabled}
            disabled={busy || !bot.available}
            onChange={(checked) => void toggleEnabled(checked)}
            label="فعال برای سازمان‌ها"
          />
        </div>
      </div>
      {!bot.available ? (
        <p className="rounded-lg bg-amber-50 p-3 text-sm leading-6 text-amber-800">
          {bot.unavailable_reason ?? "این پیام‌رسان در نسخهٔ فعلی فعال نیست."}
        </p>
      ) : null}
      <p className="text-xs leading-6 text-slate-500">{bot.token_help}</p>
      {bot.token_hint ? (
        <p className="text-xs text-slate-500">
          توکن فعلی با{" "}
          <bdi dir="ltr" className="font-mono">
            …{bot.token_hint}
          </bdi>{" "}
          تمام می‌شود{bot.external_id ? ` · شناسهٔ ربات: ${bot.external_id}` : ""}.
        </p>
      ) : null}
      {bot.available ? (
        <div className="grid gap-3 sm:grid-cols-2">
          <label>
            <span className="label">نام دلخواه (اختیاری)</span>
            <input
              className="input"
              value={label}
              maxLength={120}
              disabled={busy}
              placeholder={bot.bot_label || "ربات پیش‌فرض"}
              onChange={(event) => setLabel(event.target.value)}
            />
          </label>
          <label>
            <span className="label">توکن ربات (فقط نوشتنی)</span>
            <input
              className="input font-mono"
              dir="ltr"
              autoComplete="off"
              spellCheck={false}
              value={token}
              disabled={busy}
              placeholder="توکن را از BotFather همان پیام‌رسان بگیرید"
              onChange={(event) => setToken(event.target.value)}
            />
          </label>
        </div>
      ) : null}
      <div className="flex flex-wrap items-center gap-2">
        {bot.available ? (
          <button
            className="btn"
            disabled={busy || token.trim().length < 10}
            onClick={() => void saveToken()}
          >
            {bot.configured ? "جایگزینی توکن" : "ذخیرهٔ توکن"}
          </button>
        ) : null}
        {bot.id ? (
          <button
            className="btn-ghost"
            disabled={busy}
            onClick={() =>
              void run(async () => {
                const result = await request<{ path: string }>(
                  `/v1/admin/messenger/default-bots/${bot.id}/set-webhook`,
                  { method: "POST" },
                );
                setNotice(`وبهوک ثبت شد: ${result.path}`);
              })
            }
          >
            تنظیم وبهوک
          </button>
        ) : null}
        {bot.id ? (
          <button className="btn-ghost" disabled={busy} onClick={() => void diagnose()}>
            بررسی وضعیت
          </button>
        ) : null}
        {bot.id && bot.status === "active" ? (
          <button
            className="btn-ghost text-rose-600"
            disabled={busy}
            onClick={() =>
              void run(async () => {
                const next = await request<DefaultBot>(
                  `/v1/admin/messenger/default-bots/${bot.id}`,
                  { method: "DELETE" },
                );
                setNotice("ربات غیرفعال شد و وبهوک آن حذف شد.");
                return next;
              })
            }
          >
            غیرفعال کردن ربات
          </button>
        ) : null}
      </div>
      {diagnosis ? <DiagnosisBox result={diagnosis} /> : null}
      {error ? <p className="text-sm text-rose-700">{error}</p> : null}
      {notice ? <p className="text-sm text-emerald-700">{notice}</p> : null}
    </section>
  );
}

export default function MessengerDefaultBots() {
  const [bots, setBots] = useState<DefaultBot[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    request<DefaultBot[]>("/v1/admin/messenger/default-bots")
      .then(setBots)
      .catch((reason) => setError(messageOf(reason)));
  }, []);

  if (!bots) return error ? <ErrorBox message={error} /> : <Loading />;

  return (
    <div className="w-full min-w-0 space-y-4">
      <div>
        <h1 className="text-2xl font-bold">ربات پیش‌فرض پیام‌رسان‌ها</h1>
        <p className="mt-1 text-sm leading-6 text-slate-500">
          ربات پیش‌فرض مخصوص کل سامانه است، نه یک سازمان. سازمانی که ربات اختصاصی ندارد، گفتگو را با
          همین ربات به حساب خود متصل می‌کند. توکن رمزنگاری ذخیره می‌شود و فقط چهار کاراکتر آخر آن
          نمایش داده می‌شود. اگر پیام‌رسانی را فعال نکنید، حتی با وجود توکن، در صفحهٔ سازمان‌ها دیده
          نمی‌شود. با دکمهٔ «بررسی وضعیت» می‌توانید ببینید پیام‌رسان کدام مرحله را رد می‌کند.
        </p>
      </div>
      <ErrorBox message={error} />
      <OnboardingCard />
      {bots.map((bot) => (
        <PlatformCard
          key={bot.platform}
          bot={bot}
          onChanged={(next) =>
            setBots(bots.map((item) => (item.platform === next.platform ? next : item)))
          }
        />
      ))}
    </div>
  );
}
