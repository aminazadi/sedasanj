import { useToast } from "@cbi/web-shared/components/Toast";
import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Empty, ErrorBox } from "./Widgets";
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

type Tab = "bots" | "connect" | "chats";

/**
 * Connecting a messenger bot and pairing a chat.
 *
 * The order the backend enforces is the order of the tabs: a token must prove itself with `getMe`
 * before it is stored, a webhook must be registered before the platform will call us, and a chat
 * must redeem a pairing code before any report or assistant answer may go to it. One tab per
 * stage, so the page shows the step you are on instead of every step at once.
 */
export default function MessengerBotsSettings() {
  const [platforms, setPlatforms] = useState<MessengerPlatform[]>([]);
  const [bots, setBots] = useState<MessengerBot[]>([]);
  const [links, setLinks] = useState<MessengerLink[]>([]);
  const [error, setError] = useState("");
  const notify = useToast();
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedTab = searchParams.get("messengerTab");
  const tab = requestedTab === "connect" || requestedTab === "chats" ? requestedTab : "bots";

  function selectTab(nextTab: Tab) {
    const next = new URLSearchParams(searchParams);
    next.set("messengerTab", nextTab);
    setSearchParams(next);
  }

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
    try {
      await action();
    } catch (exc) {
      setError(messageOf(exc));
    } finally {
      setBusy(false);
    }
  }

  const spec = platforms.find((item) => item.platform === platform);

  const tabs: { id: Tab; label: string; description: string }[] = [
    {
      id: "bots",
      label: "ربات‌ها",
      description: loading ? "توکن ربات و تنظیم وبهوک" : `${bots.length ? `${bots.length} ربات` : "توکن ربات و تنظیم وبهوک"}`,
    },
    { id: "connect", label: "اتصال گفتگو", description: "ساخت کد یک‌بارمصرف برای وصل کردن گفتگو" },
    {
      id: "chats",
      label: "گفتگوهای متصل",
      description: loading ? "گفتگوهای دریافت‌کنندهٔ گزارش" : `${links.length ? `${links.length} گفتگو` : "گفتگوهای دریافت‌کنندهٔ گزارش"}`,
    },
  ];

  return (
    <div className="space-y-4">
      <ErrorBox message={error} />

      <nav ref={(node) => { node?.querySelector<HTMLElement>('[aria-current="page"]')?.scrollIntoView({ block: "nearest", inline: "center" }); }} className="panel-tabs panel-tabs-fill" aria-label="بخش‌های ربات‌های پیام‌رسان">
        {tabs.map((item) => (
          <button
            key={item.id}
            type="button"
            title={item.description}
            aria-current={tab === item.id ? "page" : undefined}
            onClick={() => selectTab(item.id)}
            className="panel-tab"
          >
            <span className="panel-tab-label">{item.label}</span>
            <span className="panel-tab-desc">{item.description}</span>
          </button>
        ))}
      </nav>

      {tab === "bots" ? (
        <div className="space-y-4">
          <section className="card">
            <h2 className="font-bold">افزودن ربات</h2>
            <p className="section-hint">
              صداسنج پیش از ذخیره با خود پیام‌رسان بررسی می‌کند که این توکن به یک ربات واقعی تعلق
              دارد؛ توکن کامل هرگز نمایش داده نمی‌شود.
            </p>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <label>
                <span className="label">پیام‌رسان</span>
                <select
                  className="input"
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
              <label>
                <span className="label">نام دلخواه</span>
                <input
                  className="input"
                  value={label}
                  maxLength={120}
                  placeholder="مثلاً ربات گزارش سازمان"
                  onChange={(event) => setLabel(event.target.value)}
                />
              </label>
            </div>
            <label className="mt-3 block">
              <span className="label">توکن ربات</span>
              <input
                className="input font-mono"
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
              <p className="field-hint">
                {spec.token_help} سقف متن {spec.max_text_chars.toLocaleString("fa-IR")} کاراکتر و
                سقف فایل {formatBytes(spec.max_file_bytes)} است.
              </p>
            ) : null}
            <div className="form-actions mt-4">
              <button
                className="btn"
                disabled={busy || token.trim().length < 10}
                onClick={() =>
                  run(async () => {
                    await createBot({
                      platform,
                      token: token.trim(),
                      label: label.trim() || null,
                    });
                    setToken("");
                    setLabel("");
                    notify("ربات ذخیره شد. اکنون وبهوک را تنظیم کنید.");
                    await reload();
                  })
                }
              >
                ذخیرهٔ ربات
              </button>
            </div>
          </section>

          <section className="card">
            <h2 className="font-bold">ربات‌های متصل</h2>
            {loading ? (
              <p className="field-hint">در حال بارگذاری…</p>
            ) : bots.length === 0 ? (
              <Empty>هنوز رباتی ثبت نشده است.</Empty>
            ) : (
              <ul className="mt-3 divide-y divide-[color:var(--line)]">
                {bots.map((bot) => (
                  <li key={bot.id} className="py-3 first:pt-0 last:pb-0">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <strong className="text-sm">
                          {bot.label || platformLabel(platforms, bot.platform)}
                        </strong>
                        <span className="ms-2 text-xs text-slate-500" dir="ltr">
                          {platformLabel(platforms, bot.platform)} · …{bot.token_hint || "----"}
                        </span>
                      </div>
                      <span className={`badge ${bot.status === "active" ? "badge-success" : "badge-neutral"}`}>
                        {bot.status === "active" ? "فعال" : "غیرفعال"}
                      </span>
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
                      <span className={`badge ${bot.webhook_registered ? "badge-success" : "badge-warning"}`}>
                        {bot.webhook_registered ? "وبهوک تنظیم شده" : "وبهوک تنظیم نشده"}
                      </span>
                      <button
                        className="btn-ghost"
                        disabled={busy}
                        onClick={() =>
                          run(async () => {
                            await setWebhook(bot.id);
                            notify(
                              "وبهوک ثبت شد؛ از این پس پیام‌های این ربات به صداسنج می‌رسد.",
                            );
                            await reload();
                          })
                        }
                      >
                        تنظیم وبهوک
                      </button>
                      <button
                        className="btn-ghost"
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
                        className="btn-danger"
                        disabled={busy}
                        onClick={() =>
                          run(async () => {
                            await deleteBot(bot.id);
                            notify("ربات غیرفعال شد و گفتگوهای متصل آن قطع شدند.");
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
        </div>
      ) : null}

      {tab === "connect" ? (
        <section className="card">
          <h2 className="font-bold">ساخت کد اتصال</h2>
          <p className="section-hint">
            کد را در همان پیام‌رسان به ربات بفرستید. هر کد فقط یک‌بار و برای یکی از اعضای سازمان
            معتبر است و پس از چند دقیقه منقضی می‌شود.
          </p>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <label>
              <span className="label">پیام‌رسان</span>
              <select
                className="input"
                value={pairingPlatform}
                onChange={(event) => setPairingPlatform(event.target.value)}
              >
                {platforms.map((item) => (
                  <option key={item.platform} value={item.platform}>
                    {item.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span className="label">ربات</span>
              <select
                className="input"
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
            </label>
          </div>
          <div className="form-actions mt-4">
            <button
              className="btn"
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
          </div>
          {pairing ? (
            <div className="mt-4 border border-[color:var(--color-primary)] bg-[var(--color-selected)] p-4">
              <div className="flex items-center justify-between gap-2">
                <code className="text-lg font-black tracking-[0.3em]" dir="ltr">
                  {pairing.code}
                </code>
                <button
                  className="btn-ghost"
                  onClick={() => {
                    void navigator.clipboard?.writeText(pairing.code);
                    notify("کد کپی شد.");
                  }}
                >
                  کپی
                </button>
              </div>
              <p className="mt-2 text-xs leading-6 text-slate-600">{pairing.instructions}</p>
              <p className="field-hint">
                اعتبار: {pairing.ttl_minutes} دقیقه — این کد دیگر نمایش داده نمی‌شود.
              </p>
            </div>
          ) : null}
        </section>
      ) : null}

      {tab === "chats" ? (
        <section className="card">
          <h2 className="font-bold">گفتگوهای متصل</h2>
          {loading ? (
            <p className="field-hint">در حال بارگذاری…</p>
          ) : links.length === 0 ? (
            <Empty>هنوز گفتگویی متصل نشده است.</Empty>
          ) : (
            <ul className="mt-3 divide-y divide-[color:var(--line)]">
              {links.map((link) => (
                <li
                  key={link.id}
                  className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs first:pt-0 last:pb-0"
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
                      className="btn-ghost"
                      disabled={busy}
                      onClick={() =>
                        run(async () => {
                          await sendTest(link.id);
                          notify("پیام آزمایشی ارسال شد؛ اگر در گفتگو دیدید، مسیر درست است.");
                        })
                      }
                    >
                      ارسال آزمایشی
                    </button>
                    <button
                      className="btn-ghost"
                      disabled={busy}
                      onClick={() =>
                        run(async () => {
                          await unlinkChat(link.id);
                          notify("اتصال گفتگو قطع شد.");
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
      ) : null}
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
