import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import { BrandLogo } from "./BrandLogo";
import meetingRecordingArt from "../assets/meeting-recording.webp";
import { srcSetFor } from "../lib/imageSources";

const faDigits = (value: string) => value.replace(/\d/g, (digit) => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)]);

// The app bar's live pill (recording_screen.dart `_HeaderTimer`): elapsed time
// in Latin order with Persian digits, beside a pulsing red dot.
function RecTimer({ running }: { running: boolean }) {
  const [sec, setSec] = useState(167);
  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => setSec((v) => v + 1), 1000);
    return () => window.clearInterval(id);
  }, [running]);
  const mm = String(Math.floor(sec / 60)).padStart(2, "0");
  const ss = String(sec % 60).padStart(2, "0");
  return <span className={`rec-timer${running ? " is-live" : ""}`} dir="ltr"><i aria-hidden="true"/>{faDigits(`${mm}:${ss}`)}</span>;
}

// A fuller, realistic snippet of an actual meeting being transcribed, with a
// few sample attendees so the speaker-separation feature shows too. Real
// speech is mostly long sentences, so the loop is weighted that way: five of
// the nine lines fill the caption band. `_TypedCaption` caps at three lines
// (`maxLines: 3`) and the stage's 88dp band is exactly 3 × 15dp × 1.9, so
// every long line here is kept under that — the picture shows what the app
// really renders, not a sentence it would clip.
const REC_LINES: { speaker: string; text: string }[] = [
  { speaker: "امیر رضایی", text: "خب شروع می‌کنیم" },
  { speaker: "سارا احمدی", text: "سلام، در خدمتم" },
  { speaker: "نیما کریمی", text: "بریم سراغ گزارش فصل" },
  {
    speaker: "سارا احمدی",
    text: "این رشد بیشتر از پیش‌بینی اول فصل است و اگر همین روند تا پایان سال ادامه داشته باشد، هدف سالانه را زودتر از موعد محقق می‌کنیم.",
  },
  { speaker: "نیما کریمی", text: "نزدیک هجده درصد" },
  {
    speaker: "امیر رضایی",
    text: "چند کاربر گفته‌اند گزارش هفتگی برای جلسه‌های کوتاه زیادی مفصل است؛ پیشنهاد می‌کنم برای جلسه‌های زیر بیست دقیقه یک قالب خلاصه‌تر بسازیم.",
  },
  {
    speaker: "سارا احمدی",
    text: "ویرایش دستی متن بعد از هر تغییر به سرور فرستاده می‌شود و اگر اینترنت قطع باشد، تغییرات تا وصل شدن دوباره در صف می‌مانند.",
  },
  {
    speaker: "نیما کریمی",
    text: "کیفیت فایل ذخیره‌شده روی گوشی همان کیفیت ضبط است و فقط حجمش برای ارسال با شبکهٔ ضعیف زیاد است، پس فشرده‌سازی به مرحلهٔ ارسال منتقل می‌شود.",
  },
  {
    speaker: "امیر رضایی",
    text: "دربارهٔ زمان انتشار، تیم فنی می‌گوید تا چهارشنبه تست نهایی تمام می‌شود و اگر مشکلی پیش نیاید، نسخهٔ جدید آخر هفته منتشر می‌شود.",
  },
];

// The app's own placeholder waveform (AudioWaveformPlayer's `_emptyWaveform`):
// 84 peak bars between 0.18 and 0.79, so the frozen picture matches a screen
// captured before the real peaks were computed.
const PH_WAVE = Array.from({ length: 84 }, (_, i) => 0.18 + ((i * 17) % 11) / 18);

/** The four screens the deck walks through, in the order the app is used. */
export const PH_SCREENS = ["home", "setup", "live", "detail"] as const;
/** How long each screen stays up by itself; the pickup ring is filled over the
 *  same time, so the ring is the screen's own progress, not a decoration. */
export const PH_DWELL: Record<PhScreen, number> = { home: 6000, setup: 5000, live: 11000, detail: 10000 };
export type PhScreen = (typeof PH_SCREENS)[number];
/** The shell's four tabs (`_SsBottomBar`): the app bar and body follow them. */
export type PhTab = "sessions" | "people" | "badges" | "documents" | "settings" | "account";
/** The saved meeting's four tabs, in the app's own order. */
export type PhDetailTab = "notes" | "speakers" | "attendees" | "output";

// Sample meetings for the home list: a title, the Jalali day and clock, the
// recording length and the two-line transcript preview the list shows.
const PH_MEETINGS = [
  {
    title: "جلسهٔ هفتگی تیم محصول",
    day: "۲ آذر ۱۴۰۴",
    time: "۱۰:۳۰",
    duration: "۴۸:۱۲",
    status: "complete",
    preview:
      "دستور جلسهٔ امروز سه بخش دارد: بررسی نتیجهٔ آزمون نسخهٔ آزمایشی، جمع‌بندی بازخورد کاربران دربارهٔ گزارش هفتگی، و تصمیم دربارهٔ زمان انتشار نسخهٔ بعدی که به نظر می‌رسد تا پایان همین هفته آماده شود.",
  },
  {
    title: "هماهنگی با تیم فروش دربارهٔ قرارداد",
    day: "۱ آذر ۱۴۰۴",
    time: "۱۶:۰۰",
    duration: "۳۲:۴۰",
    status: "uploading",
    preview:
      "مشتری می‌خواهد پیش از امضای قرارداد، فهرست کامل قابلیت‌ها و محدودیت‌های نسخهٔ سازمانی را ببیند؛ پیشنهاد شد یک جلسهٔ کوتاه هفتهٔ آینده با حضور کارشناس فنی برگزار شود.",
  },
  {
    title: "بازبینی عملکرد تیم پشتیبانی",
    day: "۱ آذر ۱۴۰۴",
    time: "۰۹:۱۵",
    duration: "۲۱:۰۸",
    status: "complete",
    preview:
      "میانگین زمان پاسخ‌گویی به تماس‌ها نسبت به ماه گذشته حدود دو دقیقه کمتر شده و بیشتر شکایت‌ها هم دربارهٔ مراحل نصب اولیه بوده است.",
  },
  {
    title: "بررسی نسخهٔ جدید با تیم فنی",
    day: "۲۸ آبان ۱۴۰۴",
    time: "۱۱:۴۵",
    duration: "۵۶:۰۳",
    status: "failed",
    preview:
      "تست نهایی روی سه گوشی مختلف انجام شد؛ تنها مشکل باقی‌مانده مصرف باتری در ضبط‌های بیشتر از یک ساعت است که پیش از انتشار برطرف می‌شود.",
  },
  {
    title: "گفت‌وگو با مشتری دربارهٔ بازخوردها",
    day: "۲۷ آبان ۱۴۰۴",
    time: "۱۴:۲۰",
    duration: "۱۸:۳۷",
    status: "processing",
    preview:
      "کاربران از دقت متن راضی بودند ولی خواستار خروجی کوتاه‌تر برای جلسه‌های روزانه شدند؛ قرار شد قالب خلاصه به نسخهٔ بعدی اضافه شود.",
  },
];

// Attendees of the saved meeting (the Attendees tab): the name and how much
// each one spoke, which is what `_AttendeesTab` badges.
const PH_ATTENDEES = [
  { name: "امیر رضایی", lines: 46, spoken: "۱۸:۴۰" },
  { name: "سارا احمدی", lines: 52, spoken: "۲۱:۰۵" },
  { name: "نیما کریمی", lines: 38, spoken: "۸:۲۷" },
];

// People and voices: the people whose voices the app can pick out, with the
// voiceprints that back each one (`_PersonTile`'s badges).
const PH_PEOPLE = [
  { name: "سارا احمدی", samples: 5, note: "اشتراکی با سازمان", tone: "neutral" },
  { name: "نیما کریمی", samples: 3, note: "", tone: "" },
  { name: "امیر رضایی", samples: 2, note: "همکار (فقط‌خواندنی)", tone: "neutral" },
  { name: "رها موسوی", samples: 0, note: "", tone: "warning" },
] as const;

// The saved transcript: a realistic full-page body, long enough to fill the tab
// and scroll the way the editor does. Each paragraph is the segment the app
// stores — a speaker, then what they said — so the editor shows the same
// `name: text` pattern the app writes.
const PH_TRANSCRIPT: Array<[string, string]> = [
  ["امیر رضایی", "خب شروع می‌کنیم؛ دستور جلسهٔ امروز سه بخش دارد: بررسی نتیجهٔ آزمون نسخهٔ آزمایشی، جمع‌بندی بازخورد کاربران دربارهٔ گزارش هفتگی، و تصمیم دربارهٔ زمان انتشار نسخهٔ بعدی."],
  ["امیر رضایی", "نتیجهٔ آزمون خوب بود؛ نرخ خطای رونویسی در جلسه‌های چهار نفره به کمتر از شش درصد رسیده و زمان پردازش هر ساعت صدا هم حدود یک‌سوم کوتاه‌تر شده است."],
  ["سارا احمدی", "چند کاربر گفته‌اند گزارش هفتگی برای جلسه‌های کوتاه زیادی مفصل است؛ پیشنهاد می‌کنم برای جلسه‌های زیر بیست دقیقه یک قالب خلاصه‌تر بسازیم و بقیهٔ بخش‌ها را اختیاری کنیم."],
  ["نیما کریمی", "من با این پیشنهاد موافقم، ولی بهتر است اول با دو سه مشتری صحبت کنیم و ببینیم کدام بخش‌ها را واقعاً استفاده می‌کنند؛ اگر کسی از بخش «ریسک‌ها» استفاده نمی‌کند، نگه داشتنش فقط گزارش را شلوغ می‌کند."],
  ["سارا احمدی", "یک نکتهٔ دیگر هم دربارهٔ متن جلسه هست: ویرایش دستی الان بعد از هر تغییر دوباره به سرور فرستاده می‌شود و اگر اینترنت قطع باشد، تغییرات تا وصل شدن دوباره در صف می‌مانند."],
  ["امیر رضایی", "خروجی صوتی را هم بررسی کردیم؛ کیفیت فایل ذخیره‌شده روی گوشی همان کیفیت ضبط است و فقط حجم آن برای ارسال با شبکهٔ ضعیف زیاد است، پس فشرده‌سازی را به مرحلهٔ ارسال منتقل می‌کنیم."],
  ["نیما کریمی", "دربارهٔ زمان انتشار، تیم فنی می‌گوید تا چهارشنبه تست نهایی تمام می‌شود و اگر مشکلی پیش نیاید، نسخهٔ جدید را آخر هفته منتشر می‌کنیم."],
  ["سارا احمدی", "جلسهٔ بعدی هفتهٔ آینده در همین ساعت برگزار می‌شود و تا آن موقع هر کس نتیجهٔ بررسی بخش خودش را در همین گزارش بنویسد تا وقت جلسه صرف خواندن جزئیات نشود."],
];

/** One screen of the mockup; all four share the handset's status row. */
function PhStatus() {
  return <div className="phone-status"><span dir="ltr">{faDigits("9:41")}</span><div><svg viewBox="0 0 24 24" fill="currentColor"><path d="M2 20h3V15H2zM7 20h3V11H7zM12 20h3V7h-3zM17 20h3V3h-3z"/></svg><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"><path d="M2 9a15 15 0 0 1 20 0M5.5 13a10 10 0 0 1 13 0M9 17a5 5 0 0 1 6 0"/></svg><b><i/></b></div></div>;
}

// The coin-shaped diamond control: `SsDiamondButton`. `half` is the diamond's
// half-diagonal, so the visible square's side is half × √2 (38.2dp at half 27,
// 53.7dp at the 38 of a primary action) and its corner radius is 12dp.
function PhDiamond({ half, variant, children }: { half: number; variant: "outline" | "stop" | "red" | "green"; children?: ReactNode }) {
  return <span className={`ph-diamond ph-diamond-${variant}`} style={{ "--d": half } as CSSProperties}>{children}</span>;
}

/**
 * Material's `Icons.chevron_right`. In the app that icon carries
 * `matchTextDirection: true`, so an RTL page mirrors it: it points **left**
 * and is what the app means by "forward" (meetings_screen.dart:650 spells
 * that out). Drawn as an SVG rather than typed as `‹`, because the bidi
 * algorithm mirrors the U+2039 glyph inside RTL text and the character would
 * flip back to the wrong way — a vector never re-mirrors.
 */
function PhChevron({ className = "", size }: { className?: string; size?: number }) {
  return <svg className={className} viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m15 5-7 7 7 7"/></svg>;
}

// The app bar's back button (`SsAppBar` → Flutter's BackButton →
// `Icons.arrow_back`). Also `matchTextDirection: true`, so in RTL it points
// **right**, toward the page's start edge. Every screen of the deck shares
// it — the saved meeting's own app bar included, which in the app is the same
// `SsAppBar` and therefore the same arrow.
function PhBack() {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>;
}

// The hand-drawn mic shared by the record diamond and the recording screen's
// start button (`SsMicGlyph`): the capsule, its cradle and the stand.
function PhMic({ className = "" }: { className?: string }) {
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><rect x="8.8" y="2.8" width="6.4" height="11.4" rx="3.2"/><path d="M18.75 11.81a6.8 6.8 0 0 1-13.5 0"/><path d="M12 17.8V21M8.6 21h6.8"/></svg>;
}

/** `SsProcessingMark`: four squares in a 2×2 grid that tap in turn, in the
 *  app's four brand tones. Decorative next to the busy label it accompanies. */
function PhProcessingMark() {
  return <span className="ph-processing" aria-hidden="true"><i/><i/><i/><i/></span>;
}

/**
 * The bottom bar's silhouette (`_BarPainter`): a flat top edge that dips into a
 * V under the raised record diamond. `lift` is where the bar's top edge sits,
 * `half` the V's half-width (the diamond's own 38 plus the 16dp drop), and the
 * corners are filleted, so the port is the painter's rounded polyline rather
 * than a plain triangle.
 */
function phBarPath(lift: number, half: number, radius: number, width: number, cx: number) {
  const points: Array<[number, number]> = [[0, lift], [cx - half, lift], [cx, lift + half], [cx + half, lift], [width, lift]];
  const f = (n: number) => n.toFixed(2);
  let d = `M${f(points[0][0])} ${f(points[0][1])}`;
  for (let i = 1; i < points.length - 1; i++) {
    const prev = points[i - 1], corner = points[i], next = points[i + 1];
    const toPrev = Math.hypot(prev[0] - corner[0], prev[1] - corner[1]);
    const toNext = Math.hypot(next[0] - corner[0], next[1] - corner[1]);
    const r = Math.min(radius, toPrev / 2, toNext / 2);
    const start = [corner[0] + ((prev[0] - corner[0]) / toPrev) * r, corner[1] + ((prev[1] - corner[1]) / toPrev) * r];
    const end = [corner[0] + ((next[0] - corner[0]) / toNext) * r, corner[1] + ((next[1] - corner[1]) / toNext) * r];
    d += ` L${f(start[0])} ${f(start[1])} Q${f(corner[0])} ${f(corner[1])} ${f(end[0])} ${f(end[1])}`;
  }
  const last = points[points.length - 1];
  return `${d} L${f(last[0])} ${f(last[1])} L${f(width)} 132 L0 132 Z`;
}
const PH_BAR = phBarPath(60, 54, 12, 384, 318);

/** The hand-drawn navigation glyphs of `_GlyphPainter`, on its 24 grid. */
function PhGlyph({ kind, className = "" }: { kind: "sessions" | "people" | "badges" | "documents"; className?: string }) {
  const line = { fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round", strokeLinejoin: "round" } as const;
  if (kind === "sessions") {
    return <svg className={className} viewBox="0 0 24 24" {...line} strokeWidth={2.4}>{[6, 11, 17, 11, 6].map((h, i) => <path key={i} d={`M${4 + i * 4} ${12 - h / 2}V${12 + h / 2}`}/>)}</svg>;
  }
  if (kind === "people") {
    return <svg className={className} viewBox="0 0 24 24" {...line}><circle cx="10" cy="8" r="3.4"/><path d="M3.5 20Q3.5 13.5 10 13.5T16.5 20"/><path d="M18.6 6.4a2.7 2.7 0 0 1 0 4.4M18.2 13.9q2.3.7 2.3 5.1"/></svg>;
  }
  if (kind === "badges") {
    return <svg className={className} viewBox="0 0 24 24" {...line}><circle cx="12" cy="9" r="5.4"/><path d="m8.4 13.6-1.6 7 5.2-2.6 5.2 2.6-1.6-7"/><path d="m10.4 9 1.1 1.1 2.3-2.3"/></svg>;
  }
  return <svg className={className} viewBox="0 0 24 24" {...line}><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><path d="M9 12h6M9 16h6"/></svg>;
}

/**
 * The shell's bottom bar: canvas surface, the V notch cut for the record
 * diamond, then the four tabs. Sizes are the widget's own constants — a 72dp
 * bar lifted 60dp, a 108dp slot for the diamond, 26dp glyphs and a 12dp label.
 */
function PhNavBar({ selected = "sessions", onSelect, onRecord }: { selected?: PhTab; onSelect?: (tab: PhTab) => void; onRecord?: () => void }) {
  const tabs: Array<["sessions" | "people" | "badges" | "documents", string]> = [["sessions", "جلسات"], ["people", "افراد"], ["badges", "نشان‌ها"], ["documents", "اسناد"]];
  return <div className="ph-navbar">
    <svg className="ph-navbar-shape" viewBox="0 0 384 132" preserveAspectRatio="none" aria-hidden="true"><path d={PH_BAR}/></svg>
    {/* The diamond sits in the bar's right-hand slot, raised, with the app's
        fixed red gradient, its dot texture and the white mic glyph. It is the
        bar's own new-record action, so it opens the recording setup. */}
    <button type="button" className="ph-record" onClick={onRecord} aria-label="ضبط جلسهٔ جدید"><span className="ph-record-fill"><PhMic className="ph-record-mic"/></span></button>
    <div className="ph-navbar-row">
      <span className="ph-navbar-slot"/>
      {tabs.map(([kind, label]) => <button key={kind} type="button" className={`ph-nav-tab${kind === selected ? " is-selected" : ""}`} onClick={onSelect ? () => onSelect(kind) : undefined} aria-current={kind === selected ? "page" : undefined}><PhGlyph kind={kind} className="ph-nav-glyph"/><small>{label}</small></button>)}
    </div>
  </div>;
}

/**
 * One meeting card of the home list (`_MeetingTile`): the title with its
 * overflow menu, one meta row (calendar + Jalali day and clock, then the
 * duration chip at the end), and the two-line preview. The card's own padding
 * is LTRB(16, 12, 4, 14) — a tighter end so the menu button and the chip sit
 * closer to the edge — and everything under the title row ends 12dp in, which
 * is what keeps the rows aligned with each other.
 */
function PhMeetingCard({ item, onOpen }: { item: (typeof PH_MEETINGS)[number]; onOpen?: () => void }) {
  return <div className="ph-card">
    <div className="ph-card-head"><b>{item.title}</b><svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="12" cy="19" r="1.7"/></svg></div>
    <div className="ph-card-meta"><span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><rect x="4" y="5.5" width="16" height="15"/><path d="M4 10h16M8.5 3v4M15.5 3v4"/></svg>{item.day} · {item.time}</span><span className="ph-chip"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M9 2.5h6"/></svg>{item.duration}</span></div>
    <p className="ph-card-preview">{item.preview}</p>
    {item.status === "failed" && <p className="ph-card-failed">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5M12 16.2h.01"/></svg>
      <span>پردازش ناموفق بود؛ جزئیات جلسه را باز کنید.</span>
    </p>}
    {(item.status === "processing" || item.status === "uploading") && <p className="ph-card-busy">
      <PhProcessingMark/>
      <span>{item.status === "uploading" ? "در حال ارسال به صداسنج" : "در حال پردازش در صداسنج"}</span>
    </p>}
    {onOpen && <button type="button" className="ph-card-open" aria-label={`باز کردن ${item.title}`} onClick={onOpen}/>}
  </div>;
}

/** The shell app bar at the top of every tab: the drawer button, then either
 *  the 104dp wordmark (meetings) or the tab's own title, the tab's own actions,
 *  and the account/settings actions the real shell keeps on every screen. */
function PhShellBar({ tab, onTab, extra }: { tab: PhTab; onTab?: (tab: PhTab) => void; extra?: ReactNode }) {
  const title: Record<PhTab, string | null> = { sessions: null, people: "افراد و صدا", badges: "نشان‌های من", documents: "کتابخانهٔ اسناد", settings: "تنظیمات", account: "حساب من" };
  return <div className="ph-appbar">
    <span className="ph-appbar-leading"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></span>
    {title[tab] ? <span className="ph-appbar-title">{title[tab]}</span> : <BrandLogo className="ph-brand" color="currentColor"/>}
    <span className="ph-appbar-actions">
      {extra}
      {tab === "people" && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="10" cy="9" r="3.6"/><path d="M3.5 20q0-5.6 6.5-5.6t6.5 5.6"/><path d="M19 6v6M16 9h6"/></svg>}
      <button type="button" className="ph-appbar-action" onClick={() => onTab?.("account")} aria-label="حساب من"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="8.6"/><circle cx="12" cy="9.4" r="2.7"/><path d="M7.4 17.6Q7.6 13.6 12 13.6T16.6 17.6"/></svg></button>
      <button type="button" className="ph-appbar-action" onClick={() => onTab?.("settings")} aria-label="تنظیمات"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{[[6.5, 15], [12, 8.5], [17.5, 16]].map(([y, kx]) => <g key={y}><path d={`M4 ${y}H${kx - 2.7}M${kx + 2.7} ${y}H20`}/><circle cx={kx} cy={y} r="2.2"/></g>)}</svg></button>
    </span>
  </div>;
}

const PH_FILTERS = [
  ["all", "همه"],
  ["processing", "در حال پردازش"],
  ["complete", "کامل"],
  ["failed", "ناموفق"],
] as const;
type PhFilter = (typeof PH_FILTERS)[number][0];

/**
 * The meetings tab: the credit strip, then the list. The app bar becomes a
 * search field when the search action is tapped, and the filter action opens
 * the same all / processing / complete / failed menu as the app.
 */
function PhHome({ onOpenMeeting, onTab }: { onOpenMeeting?: () => void; onTab?: (tab: PhTab) => void }) {
  const [searchOpen, setSearchOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<PhFilter>("all");
  const [filterOpen, setFilterOpen] = useState(false);
  const needle = query.trim();
  const matchesFilter = (status: (typeof PH_MEETINGS)[number]["status"]) =>
    filter === "all" || (filter === "processing" ? status === "processing" || status === "uploading" : status === filter);
  const items = PH_MEETINGS.filter((item) => matchesFilter(item.status)
    && (!needle || [item.title, item.day, item.time, item.preview].some((field) => field.includes(needle))));
  const filterLabel = PH_FILTERS.find(([key]) => key === filter)?.[1] ?? "همه";
  function clear() {
    setQuery("");
    setFilter("all");
  }
  return <div className="ph-screen ph-home">
    {searchOpen
      ? <div className="ph-appbar ph-searchbar">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>
          <input autoFocus value={query} onChange={(event) => setQuery(event.target.value)} placeholder="جست‌وجو در عنوان، تاریخ و متن جلسه" aria-label="جست‌وجو"/>
          <button type="button" className="ph-appbar-action" onClick={() => { setSearchOpen(false); setQuery(""); }} aria-label="بستن جست‌وجو"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button>
        </div>
      : <PhShellBar tab="sessions" onTab={onTab} extra={<>
          <button type="button" className="ph-appbar-action" onClick={() => { setSearchOpen(true); setFilterOpen(false); }} aria-label="جست‌وجو"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg></button>
          <button type="button" className={`ph-appbar-action${filter !== "all" ? " is-active" : ""}`} onClick={() => setFilterOpen((open) => !open)} aria-label="فیلتر جلسه‌ها" aria-expanded={filterOpen}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M4 6h16l-6 7v6l-4 2v-8Z"/></svg></button>
        </>}/>}
    {filterOpen && <div className="ph-filter-menu" role="menu" aria-label="فیلتر جلسه‌ها">
      {PH_FILTERS.map(([key, label]) => <button key={key} type="button" role="menuitemradio" aria-checked={filter === key} className={filter === key ? "is-active" : ""} onClick={() => { setFilter(key); setFilterOpen(false); }}>
        <span>{label}</span>
        {filter === key && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg>}
      </button>)}
    </div>}
    <div className="ph-list">
      {/* _CreditStrip: remaining plan hours, with a way into the plans page.
          The chevron is the app's `Icons.chevron_right`, which mirrors to
          point left in RTL — the same direction as every other "forward". */}
      <div className="ph-strip"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round"><path d="M13 2 4 14h6l-1 8 9-12h-6Z"/></svg><b>۱۲ ساعت اعتبار</b><small>مدیریت</small><PhChevron className="ph-strip-chevron"/></div>
      {filter !== "all" && <div className="ph-filter-chip"><span>فیلتر: {filterLabel}</span><button type="button" onClick={() => setFilter("all")} aria-label="پاک کردن فیلتر"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div>}
      {items.length === 0
        ? <div className="ph-empty">
            <b>جلسه‌ای پیدا نشد</b>
            <p>عبارت جست‌وجو یا فیلتر را تغییر دهید.</p>
            <button type="button" onClick={clear}>پاک کردن فیلترها</button>
          </div>
        : items.map((item) => <PhMeetingCard key={item.title} item={item} onOpen={onOpenMeeting}/>)}
    </div>
  </div>;
}

/** People and voices: the people cards, each with its chevron and voiceprint
 *  badge (`_PersonTile`). */
function PhPeople({ onTab }: { onTab?: (tab: PhTab) => void }) {
  return <div className="ph-screen ph-people">
    <PhShellBar tab="people" onTab={onTab}/>
    <div className="ph-scroll">
      {PH_PEOPLE.map((person) => <div key={person.name} className="ph-person">
        <div className="ph-person-head"><b>{person.name}</b><PhChevron className="ph-person-chevron"/></div>
        <div className="ph-person-badges">
          <span className={`ph-badge${person.samples === 0 ? " is-warning" : ""}`}>{person.samples === 0 ? "بدون ردصدا" : `${faDigits(String(person.samples))} نمونه صدا`}</span>
          {person.note && <span className="ph-badge is-neutral">{person.note}</span>}
        </div>
      </div>)}
    </div>
  </div>;
}

const PH_BADGES = [
  { title: "اولین جلسه", text: "اولین جلسه را ضبط کنید", earned: true, progress: "۱ از ۱" },
  { title: "پنج جلسه", text: "پنج جلسه ضبط شده داشته باشید", earned: true, progress: "۵ از ۵" },
  { title: "بیست جلسه", text: "بیست جلسه ضبط کنید", earned: false, progress: "۱۲ از ۲۰" },
  { title: "اولین سند", text: "اولین سند جلسه ساخته شود", earned: true, progress: "۱ از ۱" },
  { title: "ده سند", text: "ده سند بسازید", earned: false, progress: "۶ از ۱۰" },
  { title: "سه دسته", text: "از سه دستهٔ خروجی استفاده کنید", earned: false, progress: "۲ از ۳" },
  { title: "دو هفتهٔ پیاپی", text: "دو هفته پیاپی جلسه ضبط کنید", earned: true, progress: "۲ از ۲" },
  { title: "چهار هفتهٔ پیاپی", text: "چهار هفته پیاپی جلسه ضبط کنید", earned: false, progress: "۳ از ۴" },
];

/** Badges tab: level, XP and streak, then every badge with its progress. */
function PhBadges({ onTab }: { onTab?: (tab: PhTab) => void }) {
  const earned = PH_BADGES.filter((badge) => badge.earned).length;
  return <div className="ph-screen ph-badges">
    <PhShellBar tab="badges" onTab={onTab}/>
    <div className="ph-scroll">
      <div className="ph-level-card">
        <div className="ph-level-head"><b>سطح ۳</b><span className="ph-badge">{faDigits(String(earned))} از {faDigits(String(PH_BADGES.length))} نشان</span></div>
        <div className="ph-level-bar" aria-hidden="true"><i style={{ width: "60%" }}/></div>
        <p>۱۸۰ امتیاز از ۳۰۰ برای سطح بعد</p>
        <span className="ph-streak">۴ هفتهٔ پیاپی دارای جلسه</span>
      </div>
      <div className="ph-section-label">همهٔ نشان‌ها</div>
      {PH_BADGES.map((badge) => <div key={badge.title} className={`ph-badge-row${badge.earned ? " is-earned" : ""}`}>
        <span className="ph-badge-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="9" r="5.4"/><path d="m8.4 13.6-1.6 7 5.2-2.6 5.2 2.6-1.6-7"/></svg></span>
        <span className="ph-badge-main"><b>{badge.title}</b><small>{badge.text}</small></span>
        <span className="ph-badge-progress">{badge.earned ? "گرفته‌شده" : badge.progress}</span>
      </div>)}
    </div>
  </div>;
}

const PH_DOCUMENTS = [
  { type: "صورت‌جلسه", title: "جلسهٔ هفتگی تیم محصول", date: "۲۱ آذر ۱۴۰۵", status: "done" },
  { type: "خلاصهٔ مدیریتی", title: "جلسهٔ هفتگی تیم محصول", date: "۲۱ آذر ۱۴۰۵", status: "done" },
  { type: "صورت‌جلسه", title: "هماهنگی با تیم فروش دربارهٔ قرارداد", date: "۱۹ آذر ۱۴۰۵", status: "processing" },
  { type: "صورت‌جلسه", title: "بازبینی عملکرد تیم پشتیبانی", date: "۱۵ آذر ۱۴۰۵", status: "failed" },
] as const;
const PH_DOC_STATUS: Record<string, [string, string]> = {
  done: ["آماده", "is-ok"], processing: ["در حال ساخت", "is-wait"], failed: ["ناموفق", "is-danger"],
};

/** Documents tab: the library search, the count and one row per built document. */
function PhDocuments({ onTab }: { onTab?: (tab: PhTab) => void }) {
  return <div className="ph-screen ph-documents">
    <PhShellBar tab="documents" onTab={onTab}/>
    <div className="ph-search-static"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg><span>جست‌وجو در عنوان جلسه</span></div>
    <div className="ph-scroll">
      <div className="ph-doc-count">۱۲ سند</div>
      {PH_DOCUMENTS.map((doc) => {
        const [label, tone] = PH_DOC_STATUS[doc.status] ?? ["آماده", "is-ok"];
        return <div key={`${doc.type}-${doc.title}`} className="ph-doc-row">
          <span className="ph-doc-file"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><path d="M9 12h6M9 16h6"/></svg></span>
          <span className="ph-doc-main"><b>{doc.title}</b><small>{doc.type} · {doc.date}</small></span>
          <span className={`ph-badge ${tone}`}>{label}</span>
        </div>;
      })}
    </div>
  </div>;
}

/** Settings: the scrollable tab strip, then the switch cards. */
function PhSettings({ onTab }: { onTab?: (tab: PhTab) => void }) {
  const settingsTabs = ["ضبط جلسات", "اتصال به سازمان", "مدل‌ها", "نسخه اپ"];
  const switches: Array<[string, string, boolean]> = [
    ["ارسال جلسه", "پس از پایان ضبط، متن برای ساخت صورت‌جلسه به صداسنج ارسال می‌شود.", true],
    ["نوشتن نام گوینده در متن", "هنگام ضبط، نام هر گوینده کنار متن می‌آید.", true],
    ["نوشتن خنده، گریه و صداهای دیگر در متن", "صداهایی مثل [خنده] و [گریه] بین دو قلاب در متن می‌آیند.", false],
  ];
  return <div className="ph-screen ph-settings">
    <PhShellBar tab="settings" onTab={onTab}/>
    <div className="ph-subtabs">{settingsTabs.map((label, i) => <span key={label} className={i === 0 ? "is-active" : ""}>{label}{i === 0 && <i className="ph-tab-bar"/>}</span>)}</div>
    <div className="ph-scroll">
      {switches.map(([title, body, on]) => <div key={title} className="ph-switch-card">
        <div className="ph-switch-head"><b>{title}</b><span className={`ph-switch${on ? " is-on" : ""}`} aria-hidden="true"><i/></span></div>
        <p>{body}</p>
      </div>)}
    </div>
  </div>;
}

/** My account: the identity card, the balance, then the links. */
function PhAccount({ onTab }: { onTab?: (tab: PhTab) => void }) {
  const links: Array<[string, string]> = [["اعتبار اضافه", "بسته‌های خریداری‌شده و تاریخ انقضا"], ["کتابخانهٔ اسناد", "همهٔ سندهای ساخته‌شده"], ["تاریخچهٔ مصرف", "ساعت پردازش هر روز"], ["دستگاه‌های واردشده", "گوشی‌های واردشده به این حساب"]];
  return <div className="ph-screen ph-account">
    <PhShellBar tab="account" onTab={onTab}/>
    <div className="ph-scroll">
      <div className="ph-identity">
        <span className="ph-avatar">س</span>
        <span className="ph-identity-name"><b>سارا احمدی</b><small dir="ltr">{faDigits("0912 345 6789")}</small></span>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 20h4L19.5 8.5a2.1 2.1 0 0 0-3-3L5 17v3Z"/><path d="m14 6 3 3"/></svg>
      </div>
      <div className="ph-balance">
        <div className="ph-balance-head"><b>پلن برنزی</b><span className="ph-badge">فعال</span></div>
        <div className="ph-balance-number"><b>۱۲</b><small>ساعت باقی‌مانده</small></div>
      </div>
      {links.map(([title, sub]) => <div key={title} className="ph-link">
        <span className="ph-link-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 6h16v13H4z"/><path d="M4 10h16M9 6V4M15 6V4"/></svg></span>
        <span><b>{title}</b><small>{sub}</small></span>
        <PhChevron/>
      </div>)}
    </div>
  </div>;
}

export type PhSetupSheet = "attendees" | "type";

/** One row of the pre-recording card: title, subtitle, the app's chevron. */
function PhStep({ title, sub, onClick }: { title: string; sub: string; onClick?: () => void }) {
  return <button type="button" className="ph-step" onClick={onClick}>
    <span><b>{title}</b><small>{sub}</small></span>
    <PhChevron className="ph-step-chevron"/>
  </button>;
}

/** Recording, before the mic opens: illustration, instructions, the two setup
 *  rows — each opening the picker sheet the app shows — and the pulsing start
 *  diamond, which in the app is `SsDiamondButton(pulse: true)` and therefore
 *  **red**, not green. */
function PhSetup({ onBack, onStart, sheet, onSheet }: { onBack?: () => void; onStart?: () => void; sheet: PhSetupSheet | null; onSheet: (sheet: PhSetupSheet | null) => void }) {
  const type = sheet === "type";
  return <div className="ph-screen ph-setup">
    <div className="rec-appbar">
      <button type="button" className="rec-appbar-back" onClick={onBack} aria-label="بازگشت"><PhBack/></button>
      <span className="rec-appbar-title">ضبط جلسه</span>
      <span className="rec-appbar-actions"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.5 2.3c-.7.35-1.1.9-1.1 1.7v.4"/><path d="M12 17.2h.01"/></svg></span>
    </div>
    <div className="ph-setup-body">
      <img className="ph-illustration" src={meetingRecordingArt} srcSet={srcSetFor(meetingRecordingArt)} sizes="(max-width: 860px) 250px, 310px" alt="" aria-hidden="true"/>
      <p className="ph-setup-hint">قبل از شروع جلسه لطفا موارد زیر را مشخص کنید</p>
      <div className="ph-steps">
        <PhStep title="حاضران جلسه" sub="۳ نفر: سارا احمدی، نیما کریمی، امیر رضایی" onClick={() => onSheet("attendees")}/>
        <span className="ph-step-line"/>
        <PhStep title="نوع خروجی درخواستی" sub="صورت جلسه عمومی" onClick={() => onSheet("type")}/>
      </div>
    </div>
    <div className="ph-start"><button type="button" className="ph-start-btn" onClick={onStart} aria-label="شروع ضبط" aria-describedby="ph-simulation-note"><PhDiamond half={38} variant="red"><PhMic className="ph-start-mic"/></PhDiamond></button><small>شروع ضبط</small><span id="ph-simulation-note" className="sr-only">شبیه‌سازی با داده‌های نمونه، بدون ضبط صدا</span></div>
    {sheet && <div className="ph-sheet-wrap">
      <button type="button" className="ph-sheet-scrim" onClick={() => onSheet(null)} aria-label="بستن"/>
      <div className="ph-sheet" role="group" aria-label={type ? "نوع جلسه" : "حاضران جلسه"}>
        <span className="ph-sheet-grip" aria-hidden="true"/>
        <div className="ph-sheet-head">
          <b>{type ? "نوع جلسه" : "حاضران جلسه"}</b>
          {!type && <span className="ph-sheet-action"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><circle cx="10" cy="8" r="3.4"/><path d="M3.5 19q0-5 6.5-5t6.5 5"/><path d="M19 6v6M16 9h6"/></svg>افزودن فرد جدید</span>}
        </div>
        <div className="ph-sheet-search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg><span>{type ? "جستجوی نوع جلسه" : "جستجوی نام"}</span></div>
        <div className="ph-sheet-body">
          {type
            ? [["صورت جلسه عمومی", "صورت‌جلسه‌ی کامل این جلسه؛ همیشه در دسترس است.", true], ["خلاصهٔ مدیریتی", "خلاصهٔ کوتاه تصمیم‌ها و اقدام‌ها برای مدیران.", false], ["صورت جلسهٔ فروش", "قالب مخصوص جلسه‌های فروش با فیلدهای مشتری و مبلغ.", false]].map(([title, desc, on]) => <div key={String(title)} className={`ph-type-card${on ? " is-selected" : ""}`}>
                <span><b>{title as string}</b><small>{desc as string}</small></span>
                <span className="ph-radio" aria-hidden="true">{on && <i/>}</span>
              </div>)
            : PH_PEOPLE.map((person) => <div key={person.name} className="ph-check-row">
                <span><b>{person.name}</b>{person.samples === 0 && <small>نمونهٔ صدا ثبت نشده</small>}</span>
                <span className="ph-check" aria-hidden="true">{person.samples > 0 && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 4.5 4.5L19 7"/></svg>}</span>
              </div>)}
        </div>
        <div className="ph-sheet-footer"><button type="button" onClick={() => onSheet(null)} autoFocus>بازگشت به ضبط</button></div>
      </div>
    </div>}
  </div>;
}

/** Recording, live: the app bar timer, the orb, the newest sentence, the controls. */
function PhLive({ running, onBack, onStop }: { running: boolean; onBack?: () => void; onStop?: () => void }) {
  return <div className="ph-screen ph-live">
    <div className="rec-appbar">
      <button type="button" className="rec-appbar-back" onClick={onBack} aria-label="بازگشت"><PhBack/></button>
      <span className="rec-appbar-title">ضبط جلسه</span>
      <span className="rec-appbar-actions"><RecTimer running={running}/><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.5 2.3c-.7.35-1.1.9-1.1 1.7v.4"/><path d="M12 17.2h.01"/></svg></span>
    </div>
    <div className="rec-stage">
      <div className={`rec-orb${running ? " is-live" : ""}`} aria-hidden="true"><i/><i/><i/><i/></div>
      <RecTranscript start={running}/>
    </div>
    <div className="rec-controls">
      <div><PhDiamond half={27} variant="outline"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="8" r="3.2"/><path d="M5.5 19.5c1.4-3.2 4-4.8 6.5-4.8s5.1 1.6 6.5 4.8"/></svg></PhDiamond><small>صاحب سخن</small></div>
      <div><PhDiamond half={27} variant="outline"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M12 15a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3Z"/><path d="M19 11a7 7 0 0 1-14 0M12 18v3"/></svg></PhDiamond><small>سکوت</small></div>
      <div><PhDiamond half={27} variant="outline"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z"/></svg></PhDiamond><small>توقف موقت</small></div>
      <div><button type="button" className="ph-ctl" onClick={onStop} aria-label="پایان و ذخیره"><PhDiamond half={27} variant="stop"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M6 6h12v12H6z"/></svg></PhDiamond></button><small>پایان و ذخیره</small></div>
    </div>
  </div>;
}

/** Conversation inside the speakers tab: `SpeakerLinesCard` — each line is its
 *  speaker label in primary followed by the sentence, grouped so consecutive
 *  lines by one person share a single label. */
function PhSpeakerLines() {
  const groups: Array<[string, string[]]> = [
    ["امیر رضایی", ["خب شروع می‌کنیم؛ دستور جلسهٔ امروز سه بخش دارد."]],
    ["سارا احمدی", ["نتیجهٔ آزمون نسخهٔ آزمایشی خوب بود؛", "نرخ خطا در جلسه‌های چهار نفره به کمتر از شش درصد رسیده."]],
    ["نیما کریمی", ["زمان پردازش هر ساعت صدا هم حدود یک‌سوم کوتاه‌تر شده است."]],
    ["امیر رضایی", ["پس بریم سراغ گزارش هفتگی و قالب خلاصه‌تر."]],
  ];
  return <div className="ph-speaker-card">
    <div className="ph-card-title"><b>گفت‌وگو</b></div>
    {groups.map(([name, lines], gi) => <div key={gi} className="ph-speaker-group">
      <small>{name}</small>
      {lines.map((line, li) => <p key={li}>{line}</p>)}
    </div>)}
  </div>;
}

/**
 * The saved meeting: app bar with the title, the four tabs, then the tab the
 * visitor picks — the transcript editor with its long text, the speakers and
 * their labelled lines, the attendees with how much each spoke, or the output
 * with its own two-tab document view. The waveform player stays at the bottom
 * on the transcript tab, as `bottomNavigationBar` does in the app.
 */
function PhDetail({ tab, onTab, onBack }: { tab: PhDetailTab; onTab: (tab: PhDetailTab) => void; onBack?: () => void }) {
  const tabs: Array<[PhDetailTab, string]> = [["notes", "متن جلسه"], ["speakers", "گوینده‌ها"], ["attendees", "حاضران"], ["output", "خروجی"]];
  const glyph: Record<PhDetailTab, ReactNode> = {
    notes: <><rect x="5" y="3" width="14" height="18"/><path d="M9 8h6M9 12h6M9 16h4"/></>,
    speakers: <><circle cx="12" cy="8" r="3.2"/><path d="M5.5 19.5c1.4-3.2 4-4.8 6.5-4.8s5.1 1.6 6.5 4.8"/><path d="M19 6.5a3 3 0 0 1 0 4"/></>,
    attendees: <><circle cx="9" cy="8" r="3"/><path d="M3.5 19q0-5 5.5-5t5.5 5"/><path d="M16 5.5a3 3 0 0 1 0 5M17.5 14q3 .8 3 5"/></>,
    output: <><path d="m12 3 1.6 4.4L18 9l-4.4 1.6L12 15l-1.6-4.4L6 9l4.4-1.6Z"/><path d="M5 16.5 5.8 18.7 8 19.5l-2.2.8L5 22.5l-.8-2.2L2 19.5l2.2-.8Z"/></>,
  };
  return <div className="ph-screen ph-detail">
    <div className="rec-appbar">
      <button type="button" className="rec-appbar-back" onClick={onBack} aria-label="بازگشت"><PhBack/></button>
      <span className="rec-appbar-title ph-detail-title">جلسهٔ هفتگی تیم محصول</span>
      <span className="rec-appbar-actions"><svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="12" cy="19" r="1.7"/></svg></span>
    </div>
    {/* TabBar with `TabAlignment.fill`: each tab centres its icon and label on
        one quarter of the strip; the active one's 2dp primary bar sits on the
        strip's own bottom border. */}
    <div className="ph-tabs">
      {tabs.map(([kind, label]) => <button key={kind} type="button" className={`ph-tab${kind === tab ? " is-active" : ""}`} onClick={() => onTab(kind)} aria-current={kind === tab ? "page" : undefined}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{glyph[kind]}</svg><small>{label}</small>{kind === tab && <i className="ph-tab-bar"/>}</button>)}
    </div>
    <div className="ph-detail-body">
      {tab === "notes" && <>
        {/* TranscriptEditor's tool strip, then the text: body 14dp at 1.9 line
            height, the way the app's editor sets it. */}
        <div className="ph-toolbar">
          {["copy", "share", "undo", "redo", "find", "tidy"].map((tool) => <span key={tool} className="ph-tool" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{tool === "copy" ? <><rect x="9" y="9" width="12" height="12"/><path d="M5 15V5h10"/></> : tool === "share" ? <><path d="M12 15V3"/><path d="m8 7 4-4 4 4"/><path d="M5 12v8h14v-8"/></> : tool === "undo" ? <><path d="M4 9h11a5 5 0 0 1 0 10h-4"/><path d="m8 5-4 4 4 4"/></> : tool === "redo" ? <><path d="M20 9H9a5 5 0 0 0 0 10h4"/><path d="m16 5 4 4-4 4"/></> : tool === "find" ? <><path d="M14 4h6v6M20 4l-7 7"/><circle cx="9" cy="15" r="5"/><path d="m13 19 3 3"/></> : <><path d="m12 3 1.6 4.4L18 9l-4.4 1.6L12 15l-1.6-4.4L6 9l4.4-1.6Z"/><path d="M18 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8Z"/></>}</svg></span>)}
        </div>
        <div className="ph-text">{PH_TRANSCRIPT.map(([name, text], i) => <p key={i}><b className="ph-text-speaker">{name}:</b> {text}</p>)}</div>
      </>}
      {tab === "speakers" && <div className="ph-scroll">
        <div className="ph-naming-card">
          <b>نام‌گذاری صداهای ناشناس</b>
          <p>هر نمونه را جدا نام‌گذاری کنید تا در جلسه‌های بعد خودکار شناخته شود.</p>
          <div className="ph-naming-row"><span><small>گوینده ۳ · ۴۲ ثانیه</small><em>«می‌گم گزارش رو…»</em></span><b>نام‌گذاری</b></div>
        </div>
        <PhSpeakerLines/>
      </div>}
      {tab === "attendees" && <div className="ph-scroll">
        {PH_ATTENDEES.map((person) => <div key={person.name} className="ph-attendee">
          <span><b>{person.name}</b><span className="ph-person-badges"><span className="ph-badge">{faDigits(String(person.lines))} خط</span><span className="ph-badge is-neutral">مدت صحبت {person.spoken}</span></span></span>
          <PhChevron className="ph-attendee-chevron"/>
        </div>)}
      </div>}
      {tab === "output" && <div className="ph-output">
        <div className="ph-output-tabs"><span className="is-active">صورت‌جلسه<i className="ph-tab-bar"/></span><span>سایر اسناد</span></div>
        <div className="ph-doc">
          <div className="ph-doc-band"><b>صورت‌جلسهٔ جلسهٔ هفتگی تیم محصول</b><span className="ph-doc-actions"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><rect x="9" y="9" width="12" height="12"/><path d="M5 15V5h10"/></svg><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M20 12a8 8 0 1 1-2.3-5.7"/><path d="M20 4v5h-5"/></svg></span></div>
          <div className="ph-doc-body">
            <b>خلاصه</b>
            <p>جلسه با مرور نتیجهٔ آزمون نسخهٔ آزمایشی آغاز شد؛ نرخ خطای رونویسی به کمتر از شش درصد رسیده و تصمیم گرفته شد برای جلسه‌های کوتاه قالب خلاصه‌تر ساخته شود.</p>
            <b>تصمیم‌ها</b>
            <ul><li>انتشار نسخهٔ جدید آخر هفته، پس از تست نهایی</li><li>ساخت قالب خلاصه برای جلسه‌های زیر بیست دقیقه</li></ul>
            <b>اقدام‌ها</b>
            <p>هر عضو نتیجهٔ بررسی بخش خودش را تا جلسهٔ بعد در همین گزارش می‌نویسد.</p>
          </div>
        </div>
      </div>}
    </div>
    {tab === "notes" && <>
      {/* `_transcriptStatus` in the app: the editor hands the detail screen the
          word/line count, the player's own position / total (LTR, tabular) and
          the save state, and it floats just above the player. */}
      <div className="ph-statusrow"><span className="ph-words">۱۴۲ کلمه · ۸ بخش</span><span className="ph-times" dir="ltr">{faDigits("00:00")} / {faDigits("48:12")}</span><span className="ph-saved"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 4 4L19 6"/></svg>ذخیره شد</span></div>
      {/* AudioWaveformPlayer (`audio_waveform_player.dart`): one 38 dp row —
          the filled play button, the tappable wave, then the ⋮ menu that holds
          the speed and the share item. The waveform painter centres bars of
          `(slot - 2).clamp(1, 4)` on the row's midline, `(peak * (h - 6))`
          tall, over a faint accent line, with a primary cursor at the head. */}
      <div className="ph-player">
        <span className="ph-play" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 4.5v15l12-7.5-12-7.5Z"/></svg></span>
        <div className="ph-wave" aria-hidden="true">{PH_WAVE.map((peak, i) => <i key={i} style={{ "--peak": peak } as CSSProperties}/>)}<span className="ph-wave-cursor"/></div>
        <span className="ph-menu" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="12" cy="19" r="1.8"/></svg></span>
      </div>
    </>}
  </div>;
}

function RecTranscript({ start }: { start: boolean }) {
  const [autoplay] = useState(() => typeof window === "undefined" || !window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [lineIndex, setLineIndex] = useState(autoplay ? 0 : REC_LINES.length - 1);
  const [charCount, setCharCount] = useState(autoplay ? 0 : REC_LINES[REC_LINES.length - 1].text.length);
  useEffect(() => {
    if (!autoplay || !start) return;
    let cancelled = false;
    let timer: ReturnType<typeof window.setTimeout>;
    const step = (line: number, chars: number) => {
      if (cancelled) return;
      const text = REC_LINES[line].text;
      if (chars < text.length) {
        chars += 1;
        setCharCount(chars);
        timer = window.setTimeout(() => step(line, chars), 45);
      } else {
        // The stage is a loop, not a one-shot: hold the finished sentence for
        // a beat, then start over from the first speaker.
        const next = line < REC_LINES.length - 1 ? line + 1 : 0;
        timer = window.setTimeout(() => {
          setLineIndex(next);
          setCharCount(0);
          step(next, 0);
        }, line < REC_LINES.length - 1 ? 650 : 2200);
      }
    };
    step(0, 0);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [autoplay, start]);
  // LiveVoiceStage's `_LiveCaption` shows one sentence at a time (an
  // AnimatedSwitcher swaps the previous one out), with the speaker's name
  // leading it — the same `Name: text` a saved segment carries.
  const { speaker, text } = REC_LINES[Math.min(lineIndex, REC_LINES.length - 1)];
  return <div className="rec-caption" aria-label={`${speaker}: ${text}`}>
    <p aria-hidden="true"><b className="rec-speaker">{speaker}:</b>{text.slice(0, charCount)}{charCount < text.length ? <i className="uc-caret"/> : null}</p>
  </div>;
}

export type PhDeckProps = {
  screen: PhScreen;
  running: boolean;
  tab?: PhTab;
  detailTab?: PhDetailTab;
  setupSheet?: PhSetupSheet | null;
  onTab?: (tab: PhTab) => void;
  onDetailTab?: (tab: PhDetailTab) => void;
  onSheet?: (sheet: PhSetupSheet | null) => void;
  onScreen?: (screen: PhScreen) => void;
};

export function PhDeck({ screen, running, tab = "sessions", detailTab = "notes", setupSheet = null, onTab, onDetailTab, onSheet, onScreen }: PhDeckProps) {
  return <div className={`site-app-screen ph-deck ph-deck-${screen}`}>
    <PhStatus/>
    <span className="phone-camera"/>
    {screen === "home" && <>
      {tab === "sessions" && <PhHome onOpenMeeting={() => onScreen?.("detail")} onTab={onTab}/>}
      {tab === "people" && <PhPeople onTab={onTab}/>}
      {tab === "badges" && <PhBadges onTab={onTab}/>}
      {tab === "documents" && <PhDocuments onTab={onTab}/>}
      {tab === "settings" && <PhSettings onTab={onTab}/>}
      {tab === "account" && <PhAccount onTab={onTab}/>}
      <PhNavBar selected={tab} onSelect={onTab} onRecord={() => onScreen?.("setup")}/>
    </>}
    {screen === "setup" && <PhSetup sheet={setupSheet} onSheet={(sheet) => onSheet?.(sheet)} onBack={() => onScreen?.("home")} onStart={() => onScreen?.("live")}/>}
    {screen === "live" && <PhLive running={running} onBack={() => onScreen?.("setup")} onStop={() => onScreen?.("detail")}/>}
    {screen === "detail" && <PhDetail tab={detailTab} onTab={(tab) => onDetailTab?.(tab)} onBack={() => onScreen?.("home")}/>}
    <span className="phone-home"/>
  </div>;
}

export const PH_DEMO_VIEWS = {
  setup: { screen: "setup" },
  live: { screen: "live" },
  sessions: { screen: "home", tab: "sessions" },
  people: { screen: "home", tab: "people" },
  badges: { screen: "home", tab: "badges" },
  documents: { screen: "home", tab: "documents" },
  settings: { screen: "home", tab: "settings" },
  account: { screen: "home", tab: "account" },
  notes: { screen: "detail", detailTab: "notes" },
  speakers: { screen: "detail", detailTab: "speakers" },
  attendees: { screen: "detail", detailTab: "attendees" },
  output: { screen: "detail", detailTab: "output" },
} satisfies Record<string, Pick<PhDeckProps, "screen" | "tab" | "detailTab">>;
export type PhDemoView = keyof typeof PH_DEMO_VIEWS;

export const PH_DEMO_ENTRY: Record<PhScreen, PhDemoView> = {
  home: "sessions", setup: "setup", live: "live", detail: "notes",
};
