import { useCallback, useEffect, useState } from "react";
import { PageHeader } from "../components/PageHeader";
import { Empty, ErrorBox } from "../components/Widgets";
import {
  createBot,
  createPairingCode,
  deleteBot,
  formatBytes,
  listBots,
  listLinks,
  listPlatforms,
  sendTest,
  setWebhook,
  unlinkChat,
  updateBot,
  type MessengerBot,
  type MessengerLink,
  type MessengerPlatform,
  type PairingCode,
} from "../lib/messenger";

/**
 * Connecting a messenger bot and pairing a chat.
 *
 * The order on screen is the order the backend enforces: a token must prove itself with `getMe`
 * before it is stored, a webhook must be registered before the platform will call us, and a chat
 * must redeem a pairing code before any report or assistant answer may go to it. The page says that
 * out loud rather than leaving an operator to discover it from an error.
 */
export default function MessengerBots() {
  const [platforms, setPlatforms] = useState<MessengerPlatform[]>([]);
  const [bots, setBots] = useState<MessengerBot[]>([]);
  const [links, setLinks] = useState<MessengerLink[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  const [platform, setPlatform] = useState("telegram");
  const [token, setToken] = useState("");
  const [label, setLabel] = useState("");
  const [pairing, setPairing] = useState<PairingCode | null>(null);
  const [pairingPlatform, setPairingPlatform] = useState("telegram");
  const [pairingBot, setPairingBot] = useState("");

  const reload = useCallback(async () => {
    try {
      const [nextBots, nextLinks] = await Promise.all([listBots(), listLinks()]);
      setBots(nextBots);
      setLinks(nextLinks);
      setError("");
    } catch (exc) {
      setError(messageOf(exc));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    listPlatforms()
      .then(setPlatforms)
      .catch((exc) => setError(messageOf(exc)));
    void reload();
  }, [reload]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await action();
    } catch (exc) {
      setError(messageOf(exc));
    } finally {
      setBusy(false);
    }
  }

  const spec = platforms.find((item) => item.platform === platform);

  return (
    <div className="space-y-6">
      <PageHeader
        title="ربات‌های پیام‌رسان"
        description="گزارش‌های زمان‌بندی‌شده را به گفتگوهای پیام‌رسان بفرستید و از داخل پیام‌رسان با دستیار گفتگو کنید."
      />
      <ErrorBox message={error} />
      {notice ? (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm text-emerald-700">
          {notice}
        </div>
      ) : null}

      <section className="panel-card space-y-4 p-4">
        <h2 className="text-sm font-bold">افزودن ربات</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-xs font-bold text-slate-600">
            پیام‌رسان
            <select
              className="input mt-1 w-full"
              value={platform}
              onChange={(event) => setPlatform(event.target.value)}
            >
              {platforms.map((item) => (
                <option key={item.platform} value={item.platform}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs font-bold text-slate-600">
            نام دلخواه
            <input
              className="input mt-1 w-full"
              value={label}
              maxLength={120}
              placeholder="مثلاً ربات گزارش سازمان"
              onChange={(event) => setLabel(event.target.value)}
            />
          </label>
        </div>
        <label className="block text-xs font-bold text-slate-600">
          توکن ربات
          <input
            className="input mt-1 w-full font-mono"
            dir="ltr"
            value={token}
            // A token is a credential with a long tail; it should not sit in a browser's
            // autofill history.
            autoComplete="off"
            spellCheck={false}
            onChange={(event) => setToken(event.target.value)}
          />
        </label>
        {spec ? (
          <p className="text-xs leading-6 text-slate-500">
            {spec.token_help} سقف متن {spec.max_text_chars.toLocaleString("fa-IR")} کاراکتر و سقف
            فایل {formatBytes(spec.max_file_bytes)} است.
          </p>
        ) : null}
        <button
          className="btn btn-primary"
          disabled={busy || token.trim().length < 10}
          onClick={() =>
            run(async () => {
              await createBot({ platform, token: token.trim(), label: label.trim() || null });
              setToken("");
              setLabel("");
              setNotice("ربات ذخیره شد. اکنون وبهوک را تنظیم کنید.");
              await reload();
            })
          }
        >
          ذخیرهٔ ربات
        </button>
        <p className="text-xs text-slate-500">
          صداسنج پیش از ذخیره با خود پیام‌رسان بررسی می‌کند که این توکن به یک ربات واقعی تعلق دارد؛
          توکن کامل هرگز نمایش داده نمی‌شود.
        </p>
      </section>

      <section className="panel-card space-y-3 p-4">
        <h2 className="text-sm font-bold">ربات‌های متصل</h2>
        {loading ? (
          <p className="text-xs text-slate-500">در حال بارگذاری…</p>
        ) : bots.length === 0 ? (
          <Empty>هنوز رباتی ثبت نشده است.</Empty>
        ) : (
          <ul className="space-y-3">
            {bots.map((bot) => (
              <li key={bot.id} className="rounded-lg border border-slate-200 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <strong className="text-sm">{bot.label || platformLabel(platforms, bot.platform)}</strong>
                    <span className="ms-2 text-xs text-slate-500" dir="ltr">
                      {platformLabel(platforms, bot.platform)} · …{bot.token_hint || "----"}
                    </span>
                  </div>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                      bot.status === "active"
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-slate-100 text-slate-500"
                    }`}
                  >
                    {bot.status === "active" ? "فعال" : "غیرفعال"}
                  </span>
                </div>
                <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
                  <span
                    className={`rounded px-2 py-0.5 ${
                      bot.webhook_registered
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-amber-50 text-amber-700"
                    }`}
                  >
                    {bot.webhook_registered ? "وبهوک تنظیم شده" : "وبهوک تنظیم نشده"}
                  </span>
                  <button
                    className="btn btn-ghost"
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        await setWebhook(bot.id);
                        setNotice("وبهوک ثبت شد؛ از این پس پیام‌های این ربات به صداسنج می‌رسد.");
                        await reload();
                      })
                    }
                  >
                    تنظیم وبهوک
                  </button>
                  <button
                    className="btn btn-ghost"
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        await updateBot(bot.id, {
                          status: bot.status === "active" ? "disabled" : "active",
                        });
                        await reload();
                      })
                    }
                  >
                    {bot.status === "active" ? "غیرفعال کردن" : "فعال کردن"}
                  </button>
                  <button
                    className="btn btn-ghost text-rose-600"
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        await deleteBot(bot.id);
                        setNotice("ربات غیرفعال شد و گفتگوهای متصل آن قطع شدند.");
                        await reload();
                      })
                    }
                  >
                    حذف ربات
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="panel-card space-y-3 p-4">
        <h2 className="text-sm font-bold">ساخت کد اتصال</h2>
        <p className="text-xs leading-6 text-slate-500">
          کد را در همان پیام‌رسان به ربات بفرستید. هر کد فقط یک‌بار و برای یکی از اعضای سازمان
          معتبر است و پس از چند دقیقه منقضی می‌شود.
        </p>
        <div className="grid gap-2 sm:grid-cols-2">
          <select
            className="input w-full"
            value={pairingPlatform}
            onChange={(event) => setPairingPlatform(event.target.value)}
          >
            {platforms.map((item) => (
              <option key={item.platform} value={item.platform}>
                {item.label}
              </option>
            ))}
          </select>
          <select
            className="input w-full"
            value={pairingBot}
            onChange={(event) => setPairingBot(event.target.value)}
          >
            <option value="">ربات پیش‌فرض سازمان</option>
            {bots
              .filter((bot) => bot.platform === pairingPlatform)
              .map((bot) => (
                <option key={bot.id} value={bot.id}>
                  {bot.label || `…${bot.token_hint || ""}`}
                </option>
              ))}
          </select>
        </div>
        <button
          className="btn btn-primary"
          disabled={busy}
          onClick={() =>
            run(async () => {
              setPairing(
                await createPairingCode({
                  platform: pairingPlatform,
                  bot_id: pairingBot || null,
                }),
              );
            })
          }
        >
          ساخت کد اتصال
        </button>
        {pairing ? (
          <div className="rounded-lg border border-brand/30 bg-brand/5 p-3">
            <div className="flex items-center justify-between gap-2">
              <code className="text-lg font-black tracking-[0.3em]" dir="ltr">
                {pairing.code}
              </code>
              <button
                className="btn btn-ghost"
                onClick={() => {
                  void navigator.clipboard?.writeText(pairing.code);
                  setNotice("کد کپی شد.");
                }}
              >
                کپی
              </button>
            </div>
            <p className="mt-2 text-xs leading-6 text-slate-600">{pairing.instructions}</p>
            <p className="text-[11px] text-slate-500">
              اعتبار: {pairing.ttl_minutes} دقیقه — این کد دیگر نمایش داده نمی‌شود.
            </p>
          </div>
        ) : null}
      </section>

      <section className="panel-card space-y-3 p-4">
        <h2 className="text-sm font-bold">گفتگوهای متصل</h2>
        {links.length === 0 ? (
          <Empty>هنوز گفتگویی متصل نشده است.</Empty>
        ) : (
          <ul className="space-y-2">
            {links.map((link) => (
              <li
                key={link.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 p-3 text-xs"
              >
                <span>
                  <strong>{platformLabel(platforms, link.platform)}</strong>
                  {link.bot_label ? ` · ${link.bot_label}` : ""}
                  <span className="ms-2 text-slate-500" dir="ltr">
                    {link.chat_id_masked}
                  </span>
                </span>
                <span className="flex items-center gap-2">
                  <button
                    className="btn btn-ghost"
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        await sendTest(link.id);
                        setNotice("پیام آزمایشی ارسال شد؛ اگر در گفتگو دیدید، مسیر درست است.");
                      })
                    }
                  >
                    ارسال آزمایشی
                  </button>
                  <button
                    className="btn btn-ghost"
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        await unlinkChat(link.id);
                        setNotice("اتصال گفتگو قطع شد.");
                        await reload();
                      })
                    }
                  >
                    قطع اتصال
                  </button>
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function platformLabel(platforms: MessengerPlatform[], code: string): string {
  return platforms.find((item) => item.platform === code)?.label ?? code;
}

function messageOf(exc: unknown): string {
  if (exc && typeof exc === "object" && "message" in exc) return String((exc as Error).message);
  return "خطای غیرمنتظره رخ داد؛ دوباره تلاش کنید.";
}
