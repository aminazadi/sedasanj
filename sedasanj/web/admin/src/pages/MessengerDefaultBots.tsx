import { useEffect, useState } from "react";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import { request } from "../api";
import { ErrorBox, Loading } from "../components/Widgets";

/**
 * The platform-default bot for each messenger.
 *
 * This is the deployment-wide bot a chat can pair with when an organization runs none of its own,
 * so it is the super-admin's to deploy and only a super-admin's to edit. A tenant can never save
 * this token — `bots.register` refuses it — which is why this page exists at all.
 *
 * Two independent switches, deliberately kept apart: `enabled` says whether the platform is offered
 * at all, `configured` says whether a working bot exists behind it. A platform can be enabled with
 * no bot (the honest state right after a fresh install) and disabled with a live bot (a kill switch
 * that must not delete the token).
 */
interface DefaultBot {
  platform: string;
  label: string;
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

function messageOf(exc: unknown): string {
  if (exc && typeof exc === "object" && "message" in exc) return String((exc as Error).message);
  return "خطای غیرمنتظره رخ داد؛ دوباره تلاش کنید.";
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

  async function run(action: () => Promise<DefaultBot | void>) {
    setBusy(true);
    setError(null);
    setNotice(null);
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
            disabled={busy}
            onChange={(checked) => void toggleEnabled(checked)}
            label="فعال برای سازمان‌ها"
          />
        </div>
      </div>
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
      <div className="flex flex-wrap items-center gap-2">
        <button
          className="btn"
          disabled={busy || token.trim().length < 10}
          onClick={() => void saveToken()}
        >
          {bot.configured ? "جایگزینی توکن" : "ذخیرهٔ توکن"}
        </button>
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
    <div className="max-w-4xl space-y-4">
      <div>
        <h1 className="text-2xl font-bold">ربات پیش‌فرض پیام‌رسان‌ها</h1>
        <p className="mt-1 text-sm leading-6 text-slate-500">
          ربات پیش‌فرض مخصوص کل سامانه است، نه یک سازمان. سازمانی که ربات اختصاصی ندارد، گفتگو را با
          همین ربات به حساب خود متصل می‌کند. توکن رمزنگاری ذخیره می‌شود و فقط چهار کاراکتر آخر آن
          نمایش داده می‌شود. اگر پیام‌رسانی را فعال نکنید، حتی با وجود توکن، در صفحهٔ سازمان‌ها دیده
          نمی‌شود.
        </p>
      </div>
      <ErrorBox message={error} />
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
