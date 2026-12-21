import RelatedArticles from "../components/RelatedArticles";
import { useScrollHeader } from "../components/useScrollHeader";
import SiteFooter from "../components/SiteFooter";
import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent as ReactKeyboardEvent } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import logo from "../assets/sedasanj-refined-master.webp";
import { srcSetFor } from "../lib/imageSources";
import heroBackdrop from "../assets/hero-office.webp";
import integrationBanner from "../assets/telephony-integration-banner-desktop.webp";
import integrationBannerMobile from "../assets/telephony-integration-banner-mobile.webp";
import awarenessArt from "../assets/operator-awareness.svg";
import meetingRecordingArt from "../assets/meeting-recording.webp";
import { BrandLogo } from "../components/BrandLogo";
import ucGov from "../assets/usecases/gov.svg";
import ucFinance from "../assets/usecases/finance.svg";
import ucHealth from "../assets/usecases/health.svg";
import ucSales from "../assets/usecases/sales.svg";
import ucSupport from "../assets/usecases/support.svg";
import ucCommerce from "../assets/usecases/commerce.svg";
import planDemoImage from "../assets/plan-demo.webp";
import planBronzeImage from "../assets/plan-bronze.webp";
import planSilverImage from "../assets/plan-silver.webp";
import planGoldImage from "../assets/plan-gold.webp";
import "./Landing.css";
import { fmt, request, SENTIMENT_LABELS } from "../api";
import type { PublicPlan } from "../types";
import QuickDemoEntry from "../components/QuickDemoEntry";
import WhyVideoButton, { WhyVideoDialog, WhyVideoPlay, useWhyVideo } from "../components/WhyVideoButton";
import { Icon, type IconName } from "../components/SiteIcon";
import ThemeToggleButton from "../components/ThemeToggleButton";
import telegramLogo from "../assets/social/telegram.svg";
import baleLogo from "../assets/social/bale.svg";
import rubikaLogo from "../assets/social/rubika.svg";
import AssistantMark from "../components/AssistantMark";
import ConversationBubble from "../components/ConversationBubble";
import { AssistantCharts } from "../components/AssistantCharts";
import { CallSources, DEFAULT_TYPING_LABEL, TypingIndicator } from "./Assistant";
import FileTypeIcon from "../components/FileTypeIcon";
import type { AssistantCallSource, AssistantChart } from "../types";

const benefits: Array<{ icon: IconName; title: string; body: string }> = [
  { icon: "chart", title: "داشبورد و گزارش‌های مدیریتی", body: "حجم تماس‌ها، روند کیفیت پاسخ‌گویی و وضعیت عملکرد تیم را در یک نگاه بررسی کنید و گزارش‌ها را بر اساس بازه زمانی و اپراتور فیلتر کنید." },
  { icon: "target", title: "ارزیابی کیفیت و عملکرد اپراتورها", body: "مکالمات را با معیارهای ارزیابی سازمان امتیازدهی کنید؛ عملکرد اپراتورها را مقایسه کنید و نقاط قوت و نیازهای آموزشی تیم را بشناسید." },
  { icon: "message", title: "متن و خلاصه قابل جست‌وجوی تماس‌ها", body: "به متن فارسی، خلاصه و نکات کلیدی مکالمات دسترسی داشته باشید؛ بدون شنیدن تمام فایل صوتی، جزئیات موردنیاز برای بررسی هر تماس را پیدا کنید." },
  { icon: "pulse", title: "تحلیل موضوع، احساس و نتیجه تماس", body: "موضوعات پرتکرار، لحن مشتری و نتیجه مکالمات را بررسی کنید تا دلایل نارضایتی و تماس‌های نیازمند توجه مدیر را شناسایی کنید." },
  { icon: "tasks", title: "مدیریت پیگیری‌ها و تعهدات", body: "اقدام‌های بعدی استخراج‌شده از مکالمات را همراه با وضعیت و سررسید مدیریت کنید و برای بررسی جزئیات، مستقیماً به تماس مرتبط برگردید." },
  { icon: "headset", title: "دستیار هوشمند سازمان", body: "درباره تماس‌ها، تحلیل‌ها و عملکرد اپراتورها سؤال بپرسید و پاسخ مستند به داده‌های سازمان را همراه با ارجاع به مکالمات مرتبط دریافت کنید." },
];

type UseCase = { id: string; icon: IconName; label: string; title: string; body: string; source?: { label: string; url?: string } };
const useCases: UseCase[] = [
  { id: "gov", icon: "shield", label: "سازمان‌های دولتی", title: "پیش از آنکه شکایت به بازرسی برسد", body: "سازمان بازرسی کل کشور سالانه حدود ۱۰۰ هزار شکایت و گزارش از سامانهٔ ۱۳۶ دریافت می‌کند. اگر مدیر دستگاه بداند کدام موضوع و کدام واحد بیشترین تماس پیگیری را می‌سازد، گره را پیش از تبدیل‌شدن تماس به شکایت باز می‌کند؛ آن هم روی سرور خود سازمان.", source: { label: "سخنان رئیس سازمان بازرسی کل کشور، اختبار", url: "https://www.ekhtebar.ir/امکان-ثبت-شکایت-از-عملکرد-دستگاهها/" } },
  { id: "finance", icon: "lock", label: "بانک، بیمه و مالی", title: "پیش از شکایت رسمی، تماس را بشنوید", body: "بیمهٔ مرکزی در نُه ماههٔ نخست ۱۴۰۳ بیش از ۵٬۸۰۰ شکایت از شرکت‌های بیمه ثبت کرده است. مدیر شعبه‌ای که قولی به مشتری داده و پیگیری نشده، نخستین حلقهٔ همین مسیر است؛ صداسنج تعهدها، سررسیدها و تماس‌های پرریسک را پیش از رسیدن به شکایت نشان می‌دهد.", source: { label: "آمار بیمهٔ مرکزی ایران، بازنشر در رسانه‌های بیمه‌ای" } },
  { id: "health", icon: "pulse", label: "درمان و کلینیک‌ها", title: "هر نوبتِ خالی، هزینه‌ای است که دیده نمی‌شود", body: "در مطالعه‌ای روی کلینیک‌های سرپایی یک بیمارستان در تهران، حدود ۵۰ درصد نوبت‌ها بدون مراجعهٔ بیمار ماند. مدیر کلینیکی که دلیل لغو و ساعت‌های شلوغ تماس پذیرش را از متن تماس‌ها ببیند، یادآوری و ظرفیت نوبت را بر پایهٔ داده تنظیم می‌کند.", source: { label: "پژوهش Missed Appointments، بیمارستان‌های سرپایی تهران", url: "https://repository.brieflands.com/items/acabd84f-3dd1-4c7e-abab-7aa1420bd9ca" } },
  { id: "sales", icon: "trend", label: "فروش و بازاریابی", title: "ساعت اول تعیین می‌کند فروش بماند یا برود", body: "پژوهش هاروارد بیزینس ریویو نشان داد شرکت‌هایی که ظرف یک ساعت به سرنخ آنلاین پاسخ می‌دهند، حدود هفت برابر بیشتر احتمال دارد آن را به مشتری بالقوهٔ واجد شرایط تبدیل کنند. صداسنج تماس‌های آمادهٔ خرید را که هنوز پیگیری نشده‌اند به مدیر فروش نشان می‌دهد.", source: { label: "Harvard Business Review، «The Short Life of Online Sales Leads»", url: "https://scholarsarchive.byu.edu/facpub/9711" } },
  { id: "support", icon: "headset", label: "پشتیبانی و پس از فروش", title: "سومین تماس برای یک خرابی، فقط یک تماس نیست", body: "مشتری برای بار سوم دربارهٔ همان خرابی زنگ می‌زند و هر بار با کارشناسی تازه از صفر شروع می‌کند. صداسنج تماس‌های تکراری و بدترشدن لحن مشتری را کنار هم نشان می‌دهد تا مدیر پشتیبانی به‌جای پاسخ دوباره، علت ریشه‌ای را رفع کند." },
  { id: "commerce", icon: "message", label: "فروشگاه و خدمات آنلاین", title: "سفارش دیر می‌رسد؛ مشتری اول زنگ می‌زند", body: "مشتری دو بار وضعیت سفارش را پرسیده و هنوز پاسخ روشنی نگرفته است. پیش از آنکه سفارش مرجوع شود یا مشتری برود، صداسنج از دل همین تماس‌ها نشان می‌دهد ارسال یا مرجوعی در کدام مرحله گیر کرده است." },
];

const steps = [
  { icon: "phone" as const, title: "دریافت امن تماس", body: "تماس‌های مرکز تلفن به‌صورت خودکار و همراه با اطلاعات لازم وارد جریان تحلیل می‌شوند." },
  { icon: "message" as const, title: "تبدیل گفتار به متن", body: "گفت‌وگوی مشتری و اپراتور تفکیک می‌شود تا محتوای تماس دقیق و قابل جست‌وجو باشد." },
  { icon: "brain" as const, title: "استخراج بینش", body: "موضوع، لحن، نتیجه و نکات مهم هر مکالمه برای بررسی مدیر آماده می‌شود." },
  { icon: "chart" as const, title: "سنجش کیفیت", body: "شاخص‌های ارزیابی، روند تیم و تماس‌های نیازمند توجه کنار هم قرار می‌گیرند." },
  { icon: "tasks" as const, title: "تعریف اقدام بعدی", body: "پیگیری‌های لازم ثبت می‌شوند تا بینش حاصل از تماس به بهبود قابل سنجش برسد." },
];

const planArt: Record<string, { className: string; image: string }> = {
  demo: { className: "plan-art-demo", image: planDemoImage },
  bronze: { className: "plan-art-bronze", image: planBronzeImage },
  silver: { className: "plan-art-silver", image: planSilverImage },
  gold: { className: "plan-art-gold", image: planGoldImage },
};

function PlanArtwork({ code, name }: { code: string; name: string }) {
  const art = planArt[code] ?? planArt.bronze;
  return <img className={`site-plan-art content-original ${art.className}`} src={art.image} alt={`تصویر پلن ${name}`} loading="lazy" decoding="async" />;
}

function AnimatedPrice({ value, formatted }: { value: number | null; formatted: string }) {
  const [display, setDisplay] = useState(formatted);
  const currentValue = useRef<number | null>(value);
  useEffect(() => {
    if (value == null || currentValue.current == null || value === currentValue.current) {
      currentValue.current = value;
      setDisplay(formatted);
      return;
    }
    const from = currentValue.current;
    const to = value;
    const duration = 650;
    const start = performance.now();
    let frame = 0;
    const tick = (now: number) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - (1 - progress) ** 3;
      setDisplay(fmt.int(Math.round(from + (to - from) * eased)));
      if (progress < 1) frame = requestAnimationFrame(tick);
      else { currentValue.current = to; setDisplay(formatted); }
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, formatted]);
  return <strong aria-live="polite">{display}</strong>;
}


const ucPhotos: Record<string, { src: string; alt: string }> = {
  gov: { src: ucGov, alt: "طراحی خطی ساختمان دولتی و سرور اختصاصی در محدودهٔ امن سازمان" },
  finance: { src: ucFinance, alt: "طراحی خطی مکالمهٔ تلفنی و قراردادی که بند پرریسک آن علامت خورده است" },
  health: { src: ucHealth, alt: "طراحی خطی تقویم نوبت‌دهی کلینیک و مکالمهٔ تلفنی" },
  sales: { src: ucSales, alt: "طراحی خطی مکالمهٔ فروش که به هدف خرید می‌رسد" },
  support: { src: ucSupport, alt: "طراحی خطی هدست پشتیبانی و تیکت تکراری با سه بار تماس" },
  commerce: { src: ucCommerce, alt: "طراحی خطی بستهٔ سفارش در مسیر ارسال و پرسش مشتری دربارهٔ پیگیری" },
};
const ucNodes = useCases.map((_, i) => {
  const angle = (-90 + (360 / useCases.length) * i) * (Math.PI / 180);
  const x = 50 + 38 * Math.cos(angle);
  const y = 50 + 38 * Math.sin(angle);
  const mx = (50 + x) / 2 - Math.sin(angle) * 7;
  const my = (50 + y) / 2 + Math.cos(angle) * 7;
  return { x, y, d: `M50 50 Q${mx.toFixed(2)} ${my.toFixed(2)} ${x.toFixed(2)} ${y.toFixed(2)}`, r: `M${x.toFixed(2)} ${y.toFixed(2)} Q${mx.toFixed(2)} ${my.toFixed(2)} 50 50` };
});

function UseCases() {
  const [active, setActive] = useState(0);
  const refs = useRef<Array<HTMLButtonElement | null>>([]);
  const current = useCases[active];
  const [paused, setPaused] = useState(false);
  const [typedCount, setTypedCount] = useState(0);
  const [autoplay] = useState(() => typeof window === "undefined" || !window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const activeTotal = useCases[active].title.length + useCases[active].body.length;
  useEffect(() => {
    if (!autoplay) { setTypedCount(Number.MAX_SAFE_INTEGER); return; }
    setTypedCount(0);
    const timer = window.setInterval(() => {
      setTypedCount((n) => {
        if (n >= activeTotal) { window.clearInterval(timer); return n; }
        return n + 2;
      });
    }, 30);
    return () => window.clearInterval(timer);
  }, [active, autoplay, activeTotal]);
  const typed = typedCount >= activeTotal;
  function onKey(event: ReactKeyboardEvent, index: number) {
    const last = useCases.length - 1;
    const forward = event.key === "ArrowDown" || event.key === "ArrowLeft";
    const back = event.key === "ArrowUp" || event.key === "ArrowRight";
    const next = forward ? (index === last ? 0 : index + 1) : back ? (index === 0 ? last : index - 1) : event.key === "Home" ? 0 : event.key === "End" ? last : -1;
    if (next < 0) return;
    event.preventDefault();
    setActive(next);
    refs.current[next]?.focus();
  }
  return <section className="site-section site-usecases" id="usecases">
    <div className="site-container">
      <h2>چرا به صداسنج نیاز دارید؟</h2>
      <div className="uc-stage" onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)} onFocus={() => setPaused(true)} onBlur={() => setPaused(false)}>
        <div className="uc-orbit" role="tablist" aria-label="حوزه‌های کاربرد صداسنج" aria-orientation="vertical">
          <svg className="uc-branches" viewBox="0 0 100 100" aria-hidden="true" focusable="false">
            {ucNodes.map((n, i) => <path key={useCases[i].id} d={n.d} pathLength={1} className="uc-branch"/>)}
            <path key={`on-${current.id}`} d={ucNodes[active].d} pathLength={1} className="uc-branch uc-branch-on"/>
            <g key={`flow-${current.id}`} className="uc-flow" aria-hidden="true">
              {[0, 1, 2, 3, 4].flatMap((k) => [
                <circle key={`o-${k}`} r={0.9 + (k % 3) * 0.35} className="uc-flow-dot" opacity="0">
                  <animateMotion dur="2.6s" begin={`${(k * 0.52).toFixed(2)}s`} repeatCount="indefinite" path={ucNodes[active].d} keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines=".45 0 .55 1"/>
                  <animate attributeName="opacity" values="0;.9;.9;0" keyTimes="0;.2;.8;1" dur="2.6s" begin={`${(k * 0.52).toFixed(2)}s`} repeatCount="indefinite"/>
                </circle>,
                <circle key={`i-${k}`} r={0.9 + ((k + 1) % 3) * 0.35} className="uc-flow-dot uc-flow-back" opacity="0">
                  <animateMotion dur="2.9s" begin={`${(k * 0.58 + 0.3).toFixed(2)}s`} repeatCount="indefinite" path={ucNodes[active].r} keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines=".45 0 .55 1"/>
                  <animate attributeName="opacity" values="0;.9;.9;0" keyTimes="0;.2;.8;1" dur="2.9s" begin={`${(k * 0.58 + 0.3).toFixed(2)}s`} repeatCount="indefinite"/>
                </circle>,
              ])}
            </g>
          </svg>
          <div className="uc-core" aria-hidden="true"><span className="uc-ring"/><span className="uc-ring uc-ring-late"/><svg className="uc-pulse" viewBox="0 0 24 24" width="30" height="30" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path className="uc-pulse-base" d="M2 12h5l2-7 4 14 2-7h7" pathLength={1}/><path className="uc-pulse-beat" d="M2 12h5l2-7 4 14 2-7h7" pathLength={1}/></svg><span className="uc-core-label">صداسنج</span></div>
          {useCases.map((item, index) => <button key={item.id} ref={(el) => { refs.current[index] = el; }} type="button" role="tab" id={`usecase-tab-${item.id}`} aria-selected={index === active} aria-controls="usecase-panel" tabIndex={index === active ? 0 : -1} className={`uc-node${ucNodes[index].y < 45 ? " is-above" : ""}${index === active ? " is-active" : ""}`} style={{ left: `${ucNodes[index].x}%`, top: `${ucNodes[index].y}%` }} onClick={() => setActive(index)} onMouseEnter={() => setActive(index)} onKeyDown={(event) => onKey(event, index)}>
            <span className="uc-node-dot"><img src={ucPhotos[item.id].src} alt={ucPhotos[item.id].alt} width={120} height={120} loading="lazy" decoding="async"/>{autoplay && typed && index === active ? <svg className={`uc-node-progress${paused ? " is-paused" : ""}`} viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><rect x="0" y="0" width="100" height="100" pathLength={1} onAnimationEnd={() => setActive((v) => (v + 1) % useCases.length)}/></svg> : null}</span><span className="uc-node-label">{ucShortLabels[item.id] ?? item.label}</span>
          </button>)}
        </div>
        <div className="uc-bubble" role="tabpanel" id="usecase-panel" aria-labelledby={`usecase-tab-${current.id}`}>
          {useCases.map((item, index) => {
            const on = index === active;
            return <div key={item.id} className={`uc-panel${on ? " is-on" : ""}`} aria-hidden={!on} {...(on ? {} : { inert: "" as unknown as boolean })}>
              {on && autoplay && !typed ? <>
                <h3 aria-label={item.title}><span aria-hidden="true">{item.title.slice(0, typedCount)}{typedCount < item.title.length ? <i className="uc-caret"/> : null}</span></h3>
                <p aria-label={item.body}><span aria-hidden="true">{item.body.slice(0, Math.max(0, typedCount - item.title.length))}{typedCount >= item.title.length ? <i className="uc-caret"/> : null}</span></p>
              </> : <>
                <h3>{item.title}</h3>
                <p>{item.body}</p>
              </>}
            </div>;
          })}
        </div>
      </div>
    </div>
  </section>;
}

type AppFile = { version: string; size: number; download_path: string };
type AppDownloads = { android: AppFile | null; windows: AppFile | null; macos: AppFile | null; stores: Record<string, string> };
const STORE_LABELS: Array<[string, string]> = [
  ["bazaar", "کافه‌بازار"], ["myket", "مایکت"], ["google_play", "گوگل‌پلی"],
  ["app_store", "اپ‌استور"], ["anardoni", "اناردونی"], ["sibapp", "سیب‌اپ"],
];
const FILE_LABELS: Array<["android" | "windows" | "macos", string]> = [
  ["android", "اندروید (فایل APK)"], ["windows", "ویندوز"], ["macos", "مک"],
];
const sizeLabel = (bytes: number) => `${fmt.int(Math.max(1, Math.round(bytes / (1024 * 1024))))} مگابایت`;

function DownloadDialog({ data, onClose }: { data: AppDownloads; onClose: () => void }) {
  const node = useRef<HTMLDialogElement>(null);
  useEffect(() => { node.current?.showModal(); }, []);
  const files = FILE_LABELS.filter(([key]) => data[key]);
  const stores = STORE_LABELS.filter(([key]) => data.stores[key]);
  return <dialog ref={node} className="site-dl-dialog" aria-labelledby="site-dl-title" onClose={onClose} onClick={(event) => { if (event.target === node.current) node.current?.close(); }}>
    <div className="site-dl-head"><h3 id="site-dl-title">دانلود جلسه‌نگار</h3><button type="button" className="site-dl-close" aria-label="بستن" onClick={() => node.current?.close()}><Icon name="x" size={18}/></button></div>
    {files.length > 0 && <><h4>دانلود مستقیم</h4><ul className="site-dl-list">{files.map(([key, label]) => { const file = data[key]!; return <li key={key}><a href={file.download_path} download><span><Icon name="download" size={16}/>{label}</span><small dir="ltr">v{file.version} · {sizeLabel(file.size)}</small></a></li>; })}</ul></>}
    {stores.length > 0 && <><h4>فروشگاه‌ها</h4><ul className="site-dl-list">{stores.map(([key, label]) => <li key={key}><a href={data.stores[key]} target="_blank" rel="noopener noreferrer"><span><Icon name="arrow" size={16}/>{label}</span></a></li>)}</ul></>}
  </dialog>;
}
const ucShortLabels: Record<string, string> = {
  gov: "سازمان‌های دولتی",
  finance: "بانک و بیمه",
  health: "مرکز درمانی",
  sales: "تیم فروش",
  support: "پشتیبانی",
  commerce: "فروشگاه آنلاین",
};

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
const PH_SCREENS = ["home", "setup", "live", "detail"] as const;
/** How long each screen stays up by itself; the pickup ring is filled over the
 *  same time, so the ring is the screen's own progress, not a decoration. */
const PH_DWELL: Record<PhScreen, number> = { home: 6000, setup: 5000, live: 11000, detail: 10000 };
type PhScreen = (typeof PH_SCREENS)[number];
/** The shell's four tabs (`_SsBottomBar`): the app bar and body follow them. */
type PhTab = "sessions" | "people" | "settings" | "account";
/** The saved meeting's four tabs, in the app's own order. */
type PhDetailTab = "notes" | "speakers" | "attendees" | "output";

// Sample meetings for the home list: a title, the Jalali day and clock, the
// recording length and the two-line transcript preview the list shows.
const PH_MEETINGS = [
  {
    title: "جلسهٔ هفتگی تیم محصول",
    day: "۲ آذر ۱۴۰۴",
    time: "۱۰:۳۰",
    duration: "۴۸:۱۲",
    preview:
      "دستور جلسهٔ امروز سه بخش دارد: بررسی نتیجهٔ آزمون نسخهٔ آزمایشی، جمع‌بندی بازخورد کاربران دربارهٔ گزارش هفتگی، و تصمیم دربارهٔ زمان انتشار نسخهٔ بعدی که به نظر می‌رسد تا پایان همین هفته آماده شود.",
  },
  {
    title: "هماهنگی با تیم فروش دربارهٔ قرارداد",
    day: "۱ آذر ۱۴۰۴",
    time: "۱۶:۰۰",
    duration: "۳۲:۴۰",
    preview:
      "مشتری می‌خواهد پیش از امضای قرارداد، فهرست کامل قابلیت‌ها و محدودیت‌های نسخهٔ سازمانی را ببیند؛ پیشنهاد شد یک جلسهٔ کوتاه هفتهٔ آینده با حضور کارشناس فنی برگزار شود.",
  },
  {
    title: "بازبینی عملکرد تیم پشتیبانی",
    day: "۱ آذر ۱۴۰۴",
    time: "۰۹:۱۵",
    duration: "۲۱:۰۸",
    preview:
      "میانگین زمان پاسخ‌گویی به تماس‌ها نسبت به ماه گذشته حدود دو دقیقه کمتر شده و بیشتر شکایت‌ها هم دربارهٔ مراحل نصب اولیه بوده است.",
  },
  {
    title: "بررسی نسخهٔ جدید با تیم فنی",
    day: "۲۸ آبان ۱۴۰۴",
    time: "۱۱:۴۵",
    duration: "۵۶:۰۳",
    preview:
      "تست نهایی روی سه گوشی مختلف انجام شد؛ تنها مشکل باقی‌مانده مصرف باتری در ضبط‌های بیشتر از یک ساعت است که پیش از انتشار برطرف می‌شود.",
  },
  {
    title: "گفت‌وگو با مشتری دربارهٔ بازخوردها",
    day: "۲۷ آبان ۱۴۰۴",
    time: "۱۴:۲۰",
    duration: "۱۸:۳۷",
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
function PhDiamond({ half, variant, children }: { half: number; variant: "outline" | "stop" | "red" | "green"; children?: React.ReactNode }) {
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
function PhGlyph({ kind, className = "" }: { kind: "sessions" | "people" | "settings" | "account"; className?: string }) {
  const line = { fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round", strokeLinejoin: "round" } as const;
  if (kind === "sessions") {
    return <svg className={className} viewBox="0 0 24 24" {...line} strokeWidth={2.4}>{[6, 11, 17, 11, 6].map((h, i) => <path key={i} d={`M${4 + i * 4} ${12 - h / 2}V${12 + h / 2}`}/>)}</svg>;
  }
  if (kind === "people") {
    return <svg className={className} viewBox="0 0 24 24" {...line}><circle cx="10" cy="8" r="3.4"/><path d="M3.5 20Q3.5 13.5 10 13.5T16.5 20"/><path d="M18.6 6.4a2.7 2.7 0 0 1 0 4.4M18.2 13.9q2.3.7 2.3 5.1"/></svg>;
  }
  if (kind === "settings") {
    return <svg className={className} viewBox="0 0 24 24" {...line}>{[[6.5, 15], [12, 8.5], [17.5, 16]].map(([y, kx]) => <g key={y}><path d={`M4 ${y}H${kx - 2.7}M${kx + 2.7} ${y}H20`}/><circle cx={kx} cy={y} r="2.2"/></g>)}</svg>;
  }
  return <svg className={className} viewBox="0 0 24 24" {...line}><circle cx="12" cy="12" r="8.6"/><circle cx="12" cy="9.4" r="2.7"/><path d="M7.4 17.6Q7.6 13.6 12 13.6T16.6 17.6"/></svg>;
}

/**
 * The shell's bottom bar: canvas surface, the V notch cut for the record
 * diamond, then the four tabs. Sizes are the widget's own constants — a 72dp
 * bar lifted 60dp, a 108dp slot for the diamond, 26dp glyphs and a 12dp label.
 */
function PhNavBar({ selected = "sessions", onSelect, onRecord }: { selected?: PhTab; onSelect?: (tab: PhTab) => void; onRecord?: () => void }) {
  const tabs: Array<[PhTab, string]> = [["sessions", "جلسات"], ["people", "افراد"], ["settings", "تنظیمات"], ["account", "حساب"]];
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
    {onOpen && <button type="button" className="ph-card-open" aria-label={`باز کردن ${item.title}`} onClick={onOpen}/>}
  </div>;
}

/** The shell app bar at the top of every tab: the drawer button, then either
 *  the 104dp wordmark (meetings) or the tab's own title, with that tab's
 *  actions at the end. */
function PhShellBar({ tab }: { tab: PhTab }) {
  const title: Record<PhTab, string | null> = { sessions: null, people: "افراد و صدا", settings: "تنظیمات", account: "حساب من" };
  return <div className="ph-appbar">
    <span className="ph-appbar-leading"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></span>
    {title[tab] ? <span className="ph-appbar-title">{title[tab]}</span> : <BrandLogo className="ph-brand" color="currentColor"/>}
    <span className="ph-appbar-actions">
      {tab === "sessions" && <><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 6h16l-6 7v6l-4 2v-8Z"/></svg></>}
      {tab === "people" && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="10" cy="9" r="3.6"/><path d="M3.5 20q0-5.6 6.5-5.6t6.5 5.6"/><path d="M19 6v6M16 9h6"/></svg>}
      {tab === "account" && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>}
    </span>
  </div>;
}

/**
 * The meetings tab: the credit strip, then the list. The first group needs no
 * header in the app (the list opens 10dp in and later groups carry their own
 * 38dp pill), and the list runs on past the fold behind the bar, exactly like
 * the real one.
 */
function PhHome({ onOpenMeeting }: { onOpenMeeting?: () => void }) {
  return <div className="ph-screen ph-home">
    <PhShellBar tab="sessions"/>
    <div className="ph-list">
      {/* _CreditStrip: remaining plan hours, with a way into the plans page.
          The chevron is the app's `Icons.chevron_right`, which mirrors to
          point left in RTL — the same direction as every other "forward". */}
      <div className="ph-strip"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round"><path d="M13 2 4 14h6l-1 8 9-12h-6Z"/></svg><b>۱۲ ساعت اعتبار</b><small>مدیریت</small><PhChevron className="ph-strip-chevron"/></div>
      {PH_MEETINGS.slice(0, 3).map((item) => <PhMeetingCard key={item.title} item={item} onOpen={onOpenMeeting}/>)}
      <span className="ph-group"><span>این هفته</span></span>
      <PhMeetingCard item={PH_MEETINGS[3]} onOpen={onOpenMeeting}/>
      <PhMeetingCard item={PH_MEETINGS[4]} onOpen={onOpenMeeting}/>
    </div>
  </div>;
}

/** People and voices: the people cards, each with its chevron and voiceprint
 *  badge (`_PersonTile`). */
function PhPeople() {
  return <div className="ph-screen ph-people">
    <PhShellBar tab="people"/>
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

/** Settings: the scrollable tab strip, then the switch cards. */
function PhSettings() {
  const settingsTabs = ["ضبط جلسات", "اتصال به سازمان", "مدل‌ها", "نسخه اپ"];
  const switches: Array<[string, string, boolean]> = [
    ["ارسال جلسه", "پس از پایان ضبط، متن برای ساخت صورت‌جلسه به صداسنج ارسال می‌شود.", true],
    ["نوشتن نام گوینده در متن", "هنگام ضبط، نام هر گوینده کنار متن می‌آید.", true],
    ["نوشتن خنده، گریه و صداهای دیگر در متن", "صداهایی مثل [خنده] و [گریه] بین دو قلاب در متن می‌آیند.", false],
  ];
  return <div className="ph-screen ph-settings">
    <PhShellBar tab="settings"/>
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
function PhAccount() {
  const links: Array<[string, string]> = [["اعتبار اضافه", "بسته‌های خریداری‌شده و تاریخ انقضا"], ["کتابخانهٔ اسناد", "همهٔ سندهای ساخته‌شده"], ["تاریخچهٔ مصرف", "ساعت پردازش هر روز"], ["دستگاه‌های واردشده", "گوشی‌های واردشده به این حساب"]];
  return <div className="ph-screen ph-account">
    <PhShellBar tab="account"/>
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

type PhSetupSheet = "attendees" | "type";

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
  const glyph: Record<PhDetailTab, React.ReactNode> = {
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

type PhDeckProps = {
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

function PhDeck({ screen, running, tab = "sessions", detailTab = "notes", setupSheet = null, onTab, onDetailTab, onSheet, onScreen }: PhDeckProps) {
  return <div className={`site-app-screen ph-deck ph-deck-${screen}`}>
    <PhStatus/>
    <span className="phone-camera"/>
    {screen === "home" && <>
      {tab === "sessions" && <PhHome onOpenMeeting={() => onScreen?.("detail")}/>}
      {tab === "people" && <PhPeople/>}
      {tab === "settings" && <PhSettings/>}
      {tab === "account" && <PhAccount/>}
      <PhNavBar selected={tab} onSelect={onTab} onRecord={() => onScreen?.("setup")}/>
    </>}
    {screen === "setup" && <PhSetup sheet={setupSheet} onSheet={(sheet) => onSheet?.(sheet)} onBack={() => onScreen?.("home")} onStart={() => onScreen?.("live")}/>}
    {screen === "live" && <PhLive running={running} onBack={() => onScreen?.("setup")} onStop={() => onScreen?.("detail")}/>}
    {screen === "detail" && <PhDetail tab={detailTab} onTab={(tab) => onDetailTab?.(tab)} onBack={() => onScreen?.("home")}/>}
    <span className="phone-home"/>
  </div>;
}

const PH_DEMO_VIEWS = {
  setup: { screen: "setup" },
  live: { screen: "live" },
  sessions: { screen: "home", tab: "sessions" },
  people: { screen: "home", tab: "people" },
  settings: { screen: "home", tab: "settings" },
  account: { screen: "home", tab: "account" },
  notes: { screen: "detail", detailTab: "notes" },
  speakers: { screen: "detail", detailTab: "speakers" },
  attendees: { screen: "detail", detailTab: "attendees" },
  output: { screen: "detail", detailTab: "output" },
} satisfies Record<string, Pick<PhDeckProps, "screen" | "tab" | "detailTab">>;
type PhDemoView = keyof typeof PH_DEMO_VIEWS;

const PH_DEMO_ENTRY: Record<PhScreen, PhDemoView> = {
  home: "sessions", setup: "setup", live: "live", detail: "notes",
};

function AppDownload() {
  const [data, setData] = useState<AppDownloads | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  function load() {
    setState("loading");
    request<AppDownloads>("/v1/jalase-negar/downloads")
      .then((result) => { setData(result); setState("ready"); })
      .catch(() => setState("error"));
  }
  useEffect(load, []);
  const phoneRef = useRef<HTMLDivElement | null>(null);
  // The handset is laid out at the app's real size and then scaled as one
  // picture, so on a laptop the whole phone fits under the sticky header in
  // one view and everything inside it — type, icons, dock — keeps its ratio.
  // `--ph-scale` is the room left divided by the frame's real height;
  // `--ph-natural-h` lets the frame give back the height the transform frees
  // (a transform does not change layout), so the pickup row stays right under
  // it. Below the two-column breakpoint the phone is left at 1:1.
  useEffect(() => {
    const deck = phoneRef.current;
    const phone = deck?.closest<HTMLElement>(".site-app-phone");
    if (!deck || !phone) return;
    const fit = () => {
      if (!window.matchMedia("(min-width: 861px)").matches) {
        phone.style.setProperty("--ph-scale", "1");
        phone.style.setProperty("--ph-natural-h", "0px");
        return;
      }
      // offsetHeight ignores the transform, so this never feeds itself.
      const natural = phone.offsetHeight;
      if (!natural) return;
      const headerH = document.querySelector<HTMLElement>(".site-header")?.getBoundingClientRect().height ?? 0;
      const section = phone.closest<HTMLElement>(".site-app");
      const pickup = document.querySelector<HTMLElement>(".site-app-pickup");
      if (!section) return;
      // Everything the section spends besides the handset itself, measured
      // around it rather than assumed: the space above the phone (section
      // padding, and any centring the copy column forces), the space below the
      // pickup row, the row's own gap and its height. All of these keep their
      // size while the handset scales, because the transform is cancelled by
      // the negative margin, so this cannot feed back into the next fit.
      const phoneBox = phone.getBoundingClientRect();
      const sectionBox = section.getBoundingClientRect();
      const pickupBox = pickup?.getBoundingClientRect();
      const above = phoneBox.top - sectionBox.top;
      const below = pickupBox
        ? sectionBox.bottom - pickupBox.bottom + (pickupBox.top - phoneBox.bottom) + pickupBox.height
        : sectionBox.bottom - phoneBox.bottom;
      // The visible height; a phone's sliding toolbar should not change it.
      const viewport = window.visualViewport?.height ?? window.innerHeight;
      // The sticky header sits over the top of that view.
      const room = viewport - headerH - above - below;
      const scale = Math.min(1, Math.max(0.55, room / natural));
      phone.style.setProperty("--ph-scale", scale.toFixed(4));
      phone.style.setProperty("--ph-natural-h", `${natural}px`);
    };
    fit();
    const observer = new ResizeObserver(fit);
    observer.observe(phone);
    window.addEventListener("resize", fit);
    return () => { observer.disconnect(); window.removeEventListener("resize", fit); };
  }, []);
  // The deck only runs while the handset is on screen; scrolling away freezes
  // it, so the animation never competes with the rest of the page.
  const [phoneInView, setPhoneInView] = useState(false);
  useEffect(() => {
    const node = phoneRef.current;
    if (!node || typeof IntersectionObserver === "undefined") { setPhoneInView(true); return; }
    const observer = new IntersectionObserver(([entry]) => setPhoneInView(entry.isIntersecting), { threshold: 0.25 });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  // The four screens walk by themselves, in the order the app is used. Each
  // stays up long enough to be read: the home list and the saved meeting need
  // the most, the live stage gets the time its transcript takes to type out.
  // The pickup ring under the handset is driven by exactly these same
  // numbers, so its fill always shows how long this screen has left.
  const [screen, setScreen] = useState<PhScreen>("home");
  const [previewPaused, setPreviewPaused] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const params = new URLSearchParams(location.search);
  const requestedView = params.get("jalase-demo");
  const demoView = requestedView && Object.prototype.hasOwnProperty.call(PH_DEMO_VIEWS, requestedView)
    ? requestedView as PhDemoView : null;
  const demoLauncher = useRef<HTMLButtonElement>(null);
  const [setupSheet, setSetupSheet] = useState<PhSetupSheet | null>(null);
  const focusAfterSwitch = useRef(false);
  const demoActive = demoView !== null;
  useEffect(() => {
    const deck = phoneRef.current;
    if (!deck) return;
    deck.inert = !demoActive;
    if (!focusAfterSwitch.current) return;
    focusAfterSwitch.current = false;
    if (demoActive) {
      const record = deck.querySelector<HTMLButtonElement>(".ph-start-btn");
      record?.focus({ preventScroll: true });
      record?.scrollIntoView({ block: "nearest", behavior: "instant" });
    } else {
      demoLauncher.current?.focus({ preventScroll: true });
      demoLauncher.current?.querySelector(".site-demo-launch-label")?.scrollIntoView({ block: "nearest", behavior: "instant" });
    }
  }, [demoActive]);
  const previewRunning = phoneInView && !previewPaused && !demoView;
  function setDemoView(view: PhDemoView | null) {
    const nextParams = new URLSearchParams(location.search);
    if (view) nextParams.set("jalase-demo", view);
    else nextParams.delete("jalase-demo");
    navigate({ pathname: location.pathname, search: nextParams.toString(), hash: location.hash }, { replace: true, preventScrollReset: true });
    if (view !== "setup") setSetupSheet(null);
  }
  function switchDemo(view: "setup" | null) {
    focusAfterSwitch.current = true;
    setDemoView(view);
  }
  useEffect(() => {
    if (!previewRunning) return;
    const next = PH_SCREENS[(PH_SCREENS.indexOf(screen) + 1) % PH_SCREENS.length];
    const id = window.setTimeout(() => setScreen(next), PH_DWELL[screen]);
    return () => window.clearTimeout(id);
  }, [previewRunning, screen]);
  const screenTitle = {
    home: "جلسه‌های من", setup: "ضبط جلسهٔ جدید", live: "ضبط جلسه", detail: "جلسهٔ هفتگی تیم محصول",
  }[screen];
  const fileCount = data ? FILE_LABELS.filter(([key]) => data[key]).length : 0;
  const storeCount = data ? Object.keys(data.stores).length : 0;
  // Only the Android file and nothing else: skip the dialog and start the download directly.
  const directOnly = !!data?.android && fileCount === 1 && storeCount === 0;
  const hasAny = fileCount + storeCount > 0;
  return <section className="site-hero site-app" id="app"><div className="site-container site-split site-app-grid">
    <div className="site-app-copy">
      <h2 className="site-hero-title site-hero-title-flow">راحت‌تر و هر زمان <span className="site-hero-title-accent">خروجی حرفه‌ای از جلسات</span> داشته باشید</h2>
      <p className="site-app-pitch">با جلسه‌نگار <strong>جلسه‌های حضوری را ضبط کنید</strong>، <em>متن فارسی</em> گفت‌وگو با انتساب دقیق به اعضای جلسه را دریافت کنید و آن را به <em>پنل سازمان</em> بفرستید.</p>
      <div className="site-actions">
        {state === "ready" && data && directOnly && <a className="site-button" href={data.android!.download_path} download><Icon name="download" size={18}/>دانلود جلسه‌نگار</a>}
        {state === "ready" && data && hasAny && !directOnly && <button className="site-button" type="button" onClick={() => setDialogOpen(true)}><Icon name="download" size={18}/>دانلود جلسه‌نگار</button>}
        {state === "loading" && <button className="site-button" type="button" disabled aria-busy="true"><Icon name="download" size={18}/>در حال آماده‌سازی لینک دانلود…</button>}
        {state === "error" && <button className="site-button site-button-outline" type="button" onClick={load}><Icon name="refresh" size={18}/>تلاش دوباره</button>}
        {state === "ready" && !hasAny && <button className="site-button" type="button" disabled><Icon name="download" size={18}/>دانلود به‌زودی در دسترس خواهد بود</button>}
        <Link className="site-button site-button-outline" to="/help/jalase-negar-android-install"><Icon name="layers" size={18}/>راهنمای نصب</Link>
      </div>
    </div>
    {dialogOpen && data && <DownloadDialog data={data} onClose={() => setDialogOpen(false)}/>}
    <div className="site-app-visual">
      <div className={`site-app-phone ${demoActive ? "site-demo-active" : "site-demo-preview"}`}>
        <span className="phone-btn phone-btn-power"/><span className="phone-btn phone-btn-vol"/>
        <div className="site-app-bezel" ref={phoneRef}
          aria-hidden={demoActive ? undefined : true}
          role={demoActive ? "group" : undefined}
          aria-label={demoActive ? "دموی تعاملی جلسه‌نگار با داده‌های نمونه" : undefined}
          onKeyDown={(event) => {
            if (event.key === "Escape" && setupSheet) {
              event.stopPropagation();
              setSetupSheet(null);
            }
          }}>
          {demoView
            ? <PhDeck {...PH_DEMO_VIEWS[demoView]} running={phoneInView} setupSheet={setupSheet}
                onTab={setDemoView} onDetailTab={setDemoView} onSheet={setSetupSheet}
                onScreen={(next) => setDemoView(PH_DEMO_ENTRY[next])}/>
            : <PhDeck screen={screen} running={previewRunning}/>}
        </div>
        {!demoActive && <button ref={demoLauncher} type="button" className="site-demo-launch" onClick={() => switchDemo("setup")} data-pulse={previewRunning ? "true" : undefined}>
          <span className="site-demo-launch-label">
            <span className="site-demo-finger" aria-hidden="true">👇</span>
            <span>دموی جلسه‌نگار را امتحان کنید</span>
          </span>
        </button>}
      </div>
      <div className="site-app-pickup">
        {demoActive ? <button type="button" className="ph-pickup" onClick={() => switchDemo(null)}>
          <Icon name="refresh" size={18}/><span className="ph-pickup-label">بازگشت به پیش‌نمایش</span>
        </button> : <button type="button" className={`ph-pickup${previewPaused ? " is-paused" : ""}`} onClick={() => setPreviewPaused(!previewPaused)} aria-label={previewPaused ? "ادامهٔ نمایش خودکار" : "توقف نمایش خودکار"}>
          <span className="ph-pickup-dial">
            <svg className={`ph-pickup-ring${previewPaused ? " is-idle" : ""}`} viewBox="0 0 44 44" aria-hidden="true" key={screen} style={{ "--dwell": `${PH_DWELL[screen]}ms` } as CSSProperties}>
              <circle cx="22" cy="22" r="19"/>
              {previewRunning && <circle cx="22" cy="22" r="19" className="ph-pickup-fill"/>}
            </svg>
            <span className="ph-pickup-icon">
              {previewPaused
                ? <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.2v13.6L19 12z"/></svg>
                : <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 5h3.4v14H7zM13.6 5H17v14h-3.4z"/></svg>}
            </span>
          </span>
          <span className="ph-pickup-label">{previewPaused ? "نمایش خودکار متوقف است" : screenTitle}</span>
        </button>}
      </div>
    </div>
  </div></section>;
}

const SAT_ORDER = ["happy", "satisfied", "neutral", "sad", "angry"] as const;
const SAT_EMOJI: Record<string, string> = { angry: "😡", sad: "😢", neutral: "😐", satisfied: "🙂", happy: "😄" };
const SAT_TONES: Record<string, string> = { happy: "#176b34", satisfied: "#1c5aa3", neutral: "#4a5059", sad: "#b04a07", angry: "#b42318" };
// Illustrative call counts per sentiment. The first picture has neutral and sad on top; afterwards a different sentiment leads on every tick.
const SAT_START = [118, 162, 436, 318, 64];
function nextSatCounts(previous: number[]): number[] {
  const lead = (previous.indexOf(Math.max(...previous)) + 1 + Math.floor(Math.random() * (SAT_ORDER.length - 1))) % SAT_ORDER.length;
  return SAT_ORDER.map((_, i) => (i === lead ? 380 + Math.floor(Math.random() * 90) : 60 + Math.floor(Math.random() * 230)));
}

function CountNumber({ value, format = fmt.int }: { value: number; format?: (value: number) => string }) {
  const [shown, setShown] = useState(0);
  const from = useRef(0);
  useEffect(() => {
    const start = performance.now();
    const origin = from.current;
    let frame = 0;
    const tick = (now: number) => {
      const progress = Math.min((now - start) / 1100, 1);
      const next = origin + (value - origin) * (1 - (1 - progress) ** 3);
      from.current = next;
      setShown(next);
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value]);
  return <>{format(shown)}</>;
}

function SatisfactionShowcase() {
  const ref = useRef<HTMLElement>(null);
  const [visible, setVisible] = useState(false);
  const [values, setValues] = useState(SAT_START);
  const calm = typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver === "undefined") { setVisible(true); return; }
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting), { threshold: 0.35 });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    if (!visible || calm) return;
    const timer = window.setInterval(() => setValues(nextSatCounts), 3800);
    return () => window.clearInterval(timer);
  }, [visible, calm]);
  useEffect(() => { if (!visible) setValues(SAT_START); }, [visible]);
  const counts = visible ? values : SAT_START.map(() => 0);
  const total = counts.reduce((sum, count) => sum + count, 0);
  const top = counts.indexOf(Math.max(...counts));
  return <section className="site-section site-satisfaction" id="satisfaction" ref={ref}>
    <div className="site-container">
      <h2>حال مشتری‌هایتان را در یک نگاه ببینید</h2>
      <div className="sat-grid">
        {SAT_ORDER.map((key, i) => <div className="sat-item" key={key} style={{ "--sat-tone": SAT_TONES[key] } as CSSProperties}>
          <span className={`sat-emoji${i === top && visible ? " is-top" : ""}`} role="img" aria-label={SENTIMENT_LABELS[key]}>{SAT_EMOJI[key]}</span>
          <strong className="sat-count"><CountNumber value={counts[i]}/></strong>
          <span className="sat-label">{SENTIMENT_LABELS[key]}</span>
          <span className="sat-share"><CountNumber value={total ? (counts[i] * 100) / total : 0} format={(v) => `${fmt.decimal(v)}٪`}/></span>
        </div>)}
      </div>
    </div>
  </section>;
}

type DemoTurn =
  | { side: "user"; text: string }
  | { side: "assistant"; kind: "text"; text: string }
  | { side: "assistant"; kind: "chart"; text: string }
  | { side: "assistant"; kind: "table"; text: string }
  | { side: "assistant"; kind: "file"; text: string; fileName: string };

// The dots are drawn after the label (`TypingIndicator`), so the labels
// themselves carry no trailing punctuation.
const TYPING_LABELS: Record<"text" | "chart" | "table" | "file", string> = {
  text: DEFAULT_TYPING_LABEL,
  chart: "در حال آماده‌سازی نمودار",
  table: "در حال بررسی تماس‌ها",
  file: "در حال تولید فایل",
};

const ASSISTANT_DEMO: DemoTurn[] = [
  { side: "assistant", kind: "text", text: "سلام! من هوشیارم. دربارهٔ تماس‌ها، تحلیل‌ها و عملکرد تیم هر سؤالی دارید بپرسید." },
  { side: "user", text: "روند تماس‌های هفتهٔ اخیر رو نشونم بده" },
  { side: "assistant", kind: "chart", text: "در هفتهٔ اخیر حجم تماس‌ها نسبت به هفتهٔ قبل حدود ۱۴٪ رشد داشته؛ شنبه و چهارشنبه پرتماس‌ترین روزها بوده‌اند:" },
  { side: "user", text: "امروز چند تماس با لحن نارضایتی داشتیم؟ با جزئیات بده" },
  { side: "assistant", kind: "table", text: "امروز ۳ تماس با لحن نارضایتی ثبت شده؛ جزئیات هر تماس:" },
  { side: "user", text: "یک فایل اکسل از همین گزارش برام بساز" },
  { side: "assistant", kind: "file", text: "فایل آماده شد:", fileName: "گزارش-تماس‌های-نارضایتی.csv" },
  { side: "user", text: "ممنونم، همین کافیه" },
  { side: "assistant", kind: "text", text: "خواهش می‌کنم! هر وقت نیاز به بررسی تماس‌ها یا عملکرد تیم داشتید، من اینجام." },
];

const DEMO_CHART: AssistantChart = {
  id: "demo-weekly-calls",
  title: "حجم تماس‌های هفتهٔ اخیر",
  type: "line",
  size: "full",
  value_label: "تعداد تماس",
  data: [
    { label: "شنبه", value: 88 },
    { label: "یک‌شنبه", value: 74 },
    { label: "دوشنبه", value: 81 },
    { label: "سه‌شنبه", value: 69 },
    { label: "چهارشنبه", value: 92 },
    { label: "پنجشنبه", value: 54 },
    { label: "جمعه", value: 31 },
  ],
};

const DEMO_CALL_SOURCES: AssistantCallSource[] = [
  { call_id: "demo-1", started_at: "2026-11-22T09:14:00+03:30", ended_at: "2026-11-22T09:21:00+03:30", caller_number: "09120000001", dialed_number: "02100000", direction: "inbound", agent_extension: "104", duration_ms: 7 * 60000, status: "answered", summary: "مشتری از تأخیر در ارسال سفارش گلایه داشت و خواستار پیگیری فوری شد.", intent: "complaint", sentiment: "angry" },
  { call_id: "demo-2", started_at: "2026-11-22T11:02:00+03:30", ended_at: "2026-11-22T11:09:00+03:30", caller_number: "09120000002", dialed_number: "02100000", direction: "inbound", agent_extension: "108", duration_ms: 6 * 60000, status: "answered", summary: "پیگیری تعویض کالای معیوب که از هفتهٔ قبل پاسخ روشنی دریافت نکرده بود.", intent: "complaint", sentiment: "sad" },
  { call_id: "demo-3", started_at: "2026-11-22T14:47:00+03:30", ended_at: "2026-11-22T14:52:00+03:30", caller_number: "09120000003", dialed_number: "02100000", direction: "inbound", agent_extension: "104", duration_ms: 5 * 60000, status: "answered", summary: "تأخیر در پاسخ‌گویی واحد پشتیبانی فنی و نارضایتی از زمان انتظار.", intent: "technical_support", sentiment: "sad" },
];

function demoCsvContent(): string {
  const header = ["تاریخ و زمان", "شماره تماس‌گیرنده", "لحن", "خلاصه"];
  const rows = DEMO_CALL_SOURCES.map((source) => [
    source.started_at ? fmt.dateTime(source.started_at) : "—",
    source.caller_number ? fmt.digits(source.caller_number) : "—",
    source.sentiment ? SENTIMENT_LABELS[source.sentiment] ?? source.sentiment : "—",
    source.summary ?? "—",
  ]);
  return [header, ...rows].map((row) => row.map((cell) => `"${String(cell).replace(/"/g, '""')}"`).join(",")).join("\r\n");
}

function DemoFileDownload({ name }: { name: string }) {
  function download() {
    const blob = new Blob([`﻿${demoCsvContent()}`], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    link.click();
    URL.revokeObjectURL(url);
  }
  return <button type="button" onClick={download} className="inline-flex max-w-full items-baseline gap-1 align-baseline text-[var(--color-primary)] underline underline-offset-4 hover:text-[color:var(--color-primary-dark)]">
    <span className="self-center"><FileTypeIcon name={name} size={16} /></span>
    <span className="min-w-0 break-words">دریافت <bdi dir="ltr">{name}</bdi></span>
  </button>;
}

function AssistantShowcase() {
  const ref = useRef<HTMLDivElement>(null);
  const bodyRef = useRef<HTMLDivElement>(null);
  const [inView, setInView] = useState(false);
  const [shown, setShown] = useState(0);
  const [typingLabel, setTypingLabel] = useState<string | null>(null);
  const [userTyped, setUserTyped] = useState<{ index: number; chars: number } | null>(null);
  const [expandedCallId, setExpandedCallId] = useState<string | null>(null);
  const [autoplay] = useState(() => typeof window === "undefined" || !window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver === "undefined") { setInView(true); return; }
    const observer = new IntersectionObserver(([entry]) => { if (entry.isIntersecting) { setInView(true); observer.disconnect(); } }, { threshold: 0.3 });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!inView) return;
    if (!autoplay) { setShown(ASSISTANT_DEMO.length); return; }
    let cancelled = false;
    let timer: ReturnType<typeof window.setTimeout>;
    function step(index: number) {
      if (cancelled || index >= ASSISTANT_DEMO.length) return;
      const turn = ASSISTANT_DEMO[index];
      if (turn.side === "assistant") {
        setTypingLabel(TYPING_LABELS[turn.kind]);
        const thinkingTime = turn.kind === "text" ? 900 : 1500;
        timer = window.setTimeout(() => {
          if (cancelled) return;
          setTypingLabel(null);
          setShown(index + 1);
          timer = window.setTimeout(() => step(index + 1), 600);
        }, thinkingTime);
      } else {
        timer = window.setTimeout(() => {
          if (cancelled) return;
          let chars = 0;
          setUserTyped({ index, chars: 0 });
          const typeNext = () => {
            if (cancelled) return;
            chars += 1;
            setUserTyped({ index, chars });
            if (chars < turn.text.length) { timer = window.setTimeout(typeNext, 28); return; }
            timer = window.setTimeout(() => {
              if (cancelled) return;
              setUserTyped(null);
              setShown(index + 1);
              timer = window.setTimeout(() => step(index + 1), 500);
            }, 400);
          };
          typeNext();
        }, 400);
      }
    }
    step(0);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [inView, autoplay]);

  useEffect(() => {
    bodyRef.current?.scrollTo({ top: bodyRef.current.scrollHeight, behavior: autoplay ? "smooth" : "auto" });
  }, [shown, typingLabel, userTyped, autoplay]);

  function toggleCall(callId: string) {
    setExpandedCallId((current) => (current === callId ? null : callId));
  }

  return <section className="site-section site-assistant" id="assistant">
    <div className="site-container site-split site-assistant-grid">
      <div className="site-assistant-copy">
        <AssistantMark className="site-assistant-mark" />
        <h2>سؤال از شما، پاسخ از هوشیار</h2>
        <p className="site-assistant-sub">از وضعیت تماس‌ها و لحن مشتری تا نمودارها و گزارش‌های قابل دانلود؛ کافی‌ست از هوشیار بپرسید تا بر پایهٔ داده‌های سازمان شما، بدون جست‌وجو میان گزارش‌ها، پاسخ دقیق بگیرید.</p>
        <div className="site-assistant-actions">
          <button type="button" className="site-button" onClick={() => document.getElementById("public-assistant-trigger")?.click()}>
            <Icon name="message" size={18} /><span>از هوشیار بپرس</span>
          </button>
        </div>
      </div>
      <div className="site-assistant-demo" ref={ref} aria-label="نمونهٔ گفت‌وگو با هوشیار">
        <div className="site-assistant-demo-body" ref={bodyRef}>
          {ASSISTANT_DEMO.slice(0, shown).map((turn, index) => {
            if (turn.side === "user") return <ConversationBubble key={index} side="user"><p>{turn.text}</p></ConversationBubble>;
            return <ConversationBubble key={index} side="assistant" wide>
              <p>{turn.text}</p>
              {turn.kind === "chart" ? <AssistantCharts charts={[DEMO_CHART]} compact /> : null}
              {turn.kind === "table" ? <CallSources sources={DEMO_CALL_SOURCES} expandedCallId={expandedCallId} onToggle={toggleCall} /> : null}
              {turn.kind === "file" ? <DemoFileDownload name={turn.fileName} /> : null}
            </ConversationBubble>;
          })}
          {typingLabel ? <div className="flex w-full items-end justify-start gap-4" dir="ltr">
            <TypingIndicator label={typingLabel} />
          </div> : null}
        </div>
        <div className={`site-assistant-demo-input${userTyped ? " is-typing" : ""}`}>
          <span className="site-assistant-demo-input-text">{userTyped ? <>{ASSISTANT_DEMO[userTyped.index].text.slice(0, userTyped.chars)}<i className="uc-caret" /></> : "هر سؤالی دربارهٔ تماس‌ها بپرسید…"}</span>
          <span className={`site-assistant-send${userTyped && userTyped.chars > 0 ? " is-enabled" : ""}`}><Icon name="send" size={16} /><span>ارسال</span></span>
        </div>
      </div>
    </div>
  </section>;
}

interface ArticleCard { thumbnail_url?: string | null; category_title?: string | null; id: string; slug: string; title: string; summary: string; published_at: string | null }

function LatestArticles() {
  const [items, setItems] = useState<ArticleCard[] | null>(null);
  useEffect(() => {
    request<{ items: ArticleCard[] }>("/v1/help/articles?kind=article&limit=9")
      .then((r) => setItems(r.items))
      .catch(() => setItems([]));
  }, []);
  if (!items || items.length === 0) return null;
  return <section className="site-section site-articles" id="articles"><div className="site-container">
    <h2>مقالات و آموزش‌ها</h2>
    <RelatedArticles items={items} title={null} />
    <p className="site-pricing-note"><Link to="/help">همهٔ مقالات و آموزش‌ها</Link></p>
  </div></section>;
}

export default function Landing() {
  const whyVideo = useWhyVideo();
  const heroRef = useRef<HTMLElement>(null);
  const [heroInView, setHeroInView] = useState(true);
  useEffect(() => {
    const node = heroRef.current;
    if (!node || typeof IntersectionObserver === "undefined") return undefined;
    const observer = new IntersectionObserver(([entry]) => setHeroInView(entry.isIntersecting), { threshold: 0.4 });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  const [, setParams] = useSearchParams();
  const [menuOpen, setMenuOpen] = useState(false);
  const { headerRef, headerClass } = useScrollHeader(menuOpen);
  const [plans, setPlans] = useState<PublicPlan[]>([]);
  const [plansState, setPlansState] = useState<"loading" | "ready" | "error">("loading");
  function loadPlans() {
    setPlansState("loading");
    request<PublicPlan[]>("/v1/plans").then((items) => { setPlans(items); setPlansState("ready"); }).catch(() => setPlansState("error"));
  }
  useEffect(loadPlans, []);
  useEffect(() => {
    if (!menuOpen) return;
    const close = (event: KeyboardEvent) => { if (event.key === "Escape") setMenuOpen(false); };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [menuOpen]);
  function openQuickDemo() {
    setParams((current) => { const next = new URLSearchParams(current); next.set("quickDemo", "1"); return next; });
  }
  return <div className="marketing-site" dir="rtl">
    <header ref={headerRef} className={headerClass}><div className="site-container site-nav">
      <a href="#top" aria-label="صداسنج، صفحه اصلی"><img className="site-logo" src={logo} alt="صداسنج"/></a>
      <nav id="site-navigation" className={menuOpen ? "site-links is-open" : "site-links"} aria-label="منوی اصلی">
        <a href="#app" onClick={() => setMenuOpen(false)}><Icon name="download" size={16}/><span>جلسه‌نگار</span></a><a href="#pricing" onClick={() => setMenuOpen(false)}><Icon name="chart" size={16}/><span>تعرفه‌ها</span></a><Link to="/solutions"><Icon name="brain" size={16}/><span>راهکارهای سازمانی</span></Link><Link to="/help"><Icon name="tasks" size={16}/><span>مقالات</span></Link><Link to="/about"><Icon name="users" size={16}/><span>درباره ما</span></Link><Link to="/contact"><Icon name="phone" size={16}/><span>تماس با ما</span></Link>
      </nav>
      <div className="site-nav-actions"><ThemeToggleButton className="site-theme-toggle"/><Link className="site-login-button" to="/login"><span>ورود به پنل</span><Icon name="arrow" size={16} className="site-login-arrow"/></Link><button className="site-menu" aria-controls="site-navigation" aria-expanded={menuOpen} aria-label={menuOpen ? "بستن منو" : "باز کردن منو"} onClick={() => setMenuOpen(!menuOpen)}><Icon name={menuOpen ? "x" : "menu"}/></button></div>
    </div></header>
    <main id="top">
      <section className="site-hero" ref={heroRef}><img className="site-hero-backdrop" src={heroBackdrop} srcSet={srcSetFor(heroBackdrop)} sizes="max(100vw, 160svh)" alt="" aria-hidden="true" width={1774} height={887} {...{ fetchpriority: "high" }} decoding="async"/><div className="site-container site-split">
        <div><h1 className="site-hero-title site-hero-title-flow">هر آنچه از <span className="site-hero-title-accent">پردازش صوت</span> در سازمانتان نیاز دارید</h1><p>هر مکالمه به متن، خلاصه و تحلیل تبدیل می‌شود؛ بدون اینکه کسی ساعت‌ها فایل صوتی گوش کند.</p><div className="site-actions"><button className="site-button site-hero-demo" type="button" onClick={openQuickDemo}><svg className="hero-demo-border" aria-hidden="true" focusable="false"><rect className="hero-demo-border-track" pathLength="100"/><rect className="hero-demo-border-trail" pathLength="100"/></svg><span>تست صداسنج در کمتر از ۶۰ ثانیه</span></button><a className="site-hero-features-link" href="#features"><span>مشاهده امکانات</span><Icon name="arrowDown" size={18}/></a></div></div>
        <div className="site-hero-play"><WhyVideoPlay video={whyVideo}/></div>
      </div>
        <button className="site-scroll-down" type="button" aria-label="رفتن به بخش بعدی" onClick={() => document.getElementById("features")?.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" })}><span className="site-scroll-text" dir="ltr">Scroll Down</span><span className="site-scroll-icon" aria-hidden="true"/></button>
      </section>
      <section className="site-section" id="features"><div className="site-container"><h2>همه‌چیز برای درک بهتر تماس‌ها آمادست</h2><div className="site-benefits">{benefits.map((item) => <article key={item.title}><Icon name={item.icon} size={32}/><h3>{item.title}</h3><p>{item.body}</p></article>)}</div></div></section>
      <section className="site-integration-banner" id="integration" aria-label="اتصال سامانه تلفنی به صداسنج"><picture><source media="(max-width: 760px)" srcSet={srcSetFor(integrationBannerMobile) || integrationBannerMobile} sizes="100vw"/><img src={integrationBanner} srcSet={srcSetFor(integrationBanner)} sizes="(max-width: 1160px) 100vw, 1160px" width={1600} height={536} alt="اتصال Issabel و FreePBX به داشبورد تحلیل مکالمات صداسنج" loading="lazy" decoding="async"/></picture><div className="site-integration-copy"><h2>به‌راحتی به تلفن ابری شما متصل می‌شود</h2><p>صداسنج با ماژول حرفه‌ای روی FreePBX و Issabel نصب می‌شود و همهٔ فرایندها به‌صورت خودکار انجام می‌شوند.</p><a className="site-button" href="https://github.com/aminazadi/Sedasanj-Module.git" target="_blank" rel="noreferrer"><Icon name="download" size={18}/>دانلود ماژول</a></div></section>
      <UseCases/>
      <section className="site-section" id="workflow">
        <div className="site-container">
          <h2>از مکالمه تا اقدام همه زیر ذره‌بین</h2>
          <div className="workflow-timeline" aria-label="مسیر تبدیل تماس به اقدام مدیریتی">
            <svg className="timeline-art desktop-art" viewBox="0 0 1000 180" preserveAspectRatio="none" fill="none" aria-hidden="true">
              <defs><marker id="timeline-arrow-desktop" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto"><path d="M7 1 1 4l6 3"/></marker></defs>
              <path className="timeline-path desktop-path" d="M900 30 C820 30 800 126 700 126 S580 30 500 30 380 126 300 126 180 30 100 30" markerEnd="url(#timeline-arrow-desktop)"/>
              <path className="timeline-progress desktop-path" d="M900 30 C820 30 800 126 700 126 S580 30 500 30 380 126 300 126 180 30 100 30"/>
            </svg>
            <svg className="timeline-art mobile-art" viewBox="0 0 48 900" preserveAspectRatio="none" fill="none" aria-hidden="true">
              <defs><marker id="timeline-arrow-mobile" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto"><path d="m1 1 3 6 3-6"/></marker></defs>
              <path className="timeline-path" d="M24 36 C24 100 8 154 24 221 S40 340 24 407 8 526 24 593 40 712 24 779" markerEnd="url(#timeline-arrow-mobile)"/>
              <path className="timeline-progress" d="M24 36 C24 100 8 154 24 221 S40 340 24 407 8 526 24 593 40 712 24 779"/>
            </svg>
            <ol className="site-steps">
              {steps.map((item) => <li key={item.title}><span className="timeline-node"><Icon name={item.icon} size={28}/></span><div><h3>{item.title}</h3><p>{item.body}</p></div></li>)}
            </ol>
          </div>
        </div>
      </section>
      <AssistantShowcase/>
      <section className="site-section" id="messenger-bots" aria-labelledby="messenger-title">
        <div className="site-container site-split">
          <div className="site-assistant-copy">
            <h2 id="messenger-title">هوشیار در پیام‌رسان شما</h2>
            <p className="site-assistant-sub">با ربات‌های پیام‌رسان صداسنج، دربارهٔ تماس‌ها از هوشیار بپرسید و گزارش‌های زمان‌بندی‌شده را در همان گفت‌وگو دریافت کنید.</p>
          </div>
          <ul className="site-messenger-logos" aria-label="پیام‌رسان‌های پشتیبانی‌شده">
            <li><span><img src={telegramLogo} alt="" width={48} height={48}/></span>تلگرام</li>
            <li><span><img src={baleLogo} alt="" width={48} height={48}/></span>بله</li>
            <li><span><img src={rubikaLogo} alt="" width={48} height={48}/></span>روبیکا</li>
          </ul>
        </div>
      </section>
      <section className="site-awareness" id="awareness">
        <svg className="awareness-launch-edge" style={{ overflow: "visible" }} viewBox="0 0 1440 180" preserveAspectRatio="xMaxYMin slice" fill="none" aria-hidden="true" focusable="false">
          <path fill="var(--site-canvas)" d="M0 0H1440V68C1360 98 1300 54 1236 68C1160 84 1134 136 1040 132C920 126 864 50 732 58C590 66 552 142 408 130C260 118 180 48 0 92Z"/>
          <path stroke="var(--brand-rose-pale)" strokeWidth="2" opacity=".55" d="M0 112C180 68 260 138 408 150C552 162 590 86 732 78C864 70 920 146 1040 152C1134 156 1170 100 1220 88"/>
          <defs>
            <clipPath id="launch-sky"><path d="M0 0H1440V68C1360 98 1300 54 1236 68C1160 84 1134 136 1040 132C920 126 864 50 732 58C590 66 552 142 408 130C260 118 180 48 0 92Z"/></clipPath>
            <linearGradient id="launch-trail" x1="1200" y1="0" x2="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stopColor="var(--brand-highlight)"/><stop offset=".5" stopColor="var(--brand-rose-pale)"/><stop offset="1" stopColor="var(--color-accent)"/></linearGradient>
          </defs>
          <g clipPath="url(#launch-sky)">
            <path fill="url(#launch-trail)" d="M1192 52C1192 70 1176 80 1140 88C1100 94 1060 98 1020 96C920 92 880 22 740 24C600 26 560 84 410 84C260 84 200 14 0 52V150H1300L1262 78C1232 74 1216 66 1216 52Z"/>
            <path fill="var(--color-selected)" opacity=".9" d="M1201 54C1200 72 1184 86 1150 94C1110 104 1070 112 1020 110C920 106 880 46 740 46C600 46 560 112 410 112C260 112 200 40 0 80V150H1290L1250 80C1226 76 1208 68 1208 54Z"/>
            <path stroke="#fff" strokeWidth="1.6" strokeLinecap="round" opacity=".7" d="M1199 60C1196 78 1170 90 1130 98C1090 108 1050 120 1010 118"/>
          </g>
          <g fill="var(--brand-highlight)"><circle cx="1182" cy="56" r="2.2" opacity=".8"/><circle cx="1226" cy="60" r="1.8" opacity=".7"/><circle cx="1174" cy="68" r="1.5" opacity=".6"/><circle cx="1234" cy="48" r="1.4" opacity=".6"/></g>
          <g transform="translate(1204 9) rotate(12 0 40)">
            <path fill="var(--brand-rose)" d="M-11 29Q-18 44 0 56Q18 44 11 29Z"/>
            <path fill="var(--brand-rose-pale)" d="M-7 30Q-10 41 0 49Q10 41 7 30Z"/>
            <path fill="var(--brand-cream)" d="M-3.5 30Q-5 37 0 42Q5 37 3.5 30Z"/>
            <path fill="var(--brand-rose-pale)" stroke="var(--brand-plum-deep)" strokeWidth="2.5" strokeLinejoin="round" d="M-15 2L-34 26L-32 47L-12 32M15 2L34 26L32 47L12 32"/>
            <path fill="var(--brand-cream)" stroke="var(--brand-plum-deep)" strokeWidth="3" d="M0-49C-23-30-25 6-15 33H15C25 6 23-30 0-49Z"/>
            <path fill="var(--brand-rose-pale)" d="M9-34C20-14 18 14 11 31H15C25 6 23-30 0-49Z"/>
            <path fill="var(--brand-rose-pale)" d="M0-47C-9-39-14-30-17-20H17C14-30 9-39 0-47Z"/>
            <circle cy="-4" r="12" fill="var(--brand-rose)" stroke="var(--brand-plum-deep)" strokeWidth="2.5"/>
            <circle cy="-4" r="8" fill="var(--brand-plum-deep)"/>
            <path stroke="#fff" strokeWidth="2.2" strokeLinecap="round" d="M-4-7L0-11"/>
            <path stroke="var(--brand-plum-deep)" strokeWidth="2.5" strokeLinecap="round" d="M-12 22H12"/>
          </g>
          <path stroke="var(--brand-rose)" strokeWidth="2" strokeLinecap="round" d="M1300 34V46M1294 40H1306M1124 38V46M1120 42H1128M1276 -2V8M1271 3H1281"/>
        </svg>
        <div className="site-container site-awareness-grid">
        <div>
          <h2>وقتی بدانند شنیده می‌شوند، <span className="site-awareness-hl">بهتر عمل می‌کنند</span></h2>
          <p>در پژوهشی، وقتی عملکرد کارکنان پایش شد، فروش حدود <mark>۷ درصد</mark> بالاتر رفت.</p>
        </div>
        <img className="content-original" src={awarenessArt} alt="هدست در مرکز موج‌های صدا و نتیجه‌ی بررسی مکالمات" loading="lazy" width="794" height="749"/>
      </div>
        <svg className="awareness-bottom-edge" viewBox="0 0 1440 180" preserveAspectRatio="none" fill="none" aria-hidden="true" focusable="false">
          <g transform="translate(1440 180) rotate(180)">
            <path fill="var(--site-canvas)" d="M0 0H1440V68C1360 98 1300 54 1236 68C1160 84 1134 136 1040 132C920 126 864 50 732 58C590 66 552 142 408 130C260 118 180 48 0 92Z"/>
            <path stroke="var(--brand-rose-pale)" strokeWidth="2" opacity=".55" d="M0 112C180 68 260 138 408 150C552 162 590 86 732 78C864 70 920 146 1040 152C1134 156 1170 100 1220 88"/>
            <path fill="var(--brand-highlight)" d="M0 80C210 36 266 114 410 112C554 110 600 42 740 44C900 46 948 130 1050 114C1128 102 1168 66 1204 66C1160 90 1148 132 1040 132C920 126 864 50 732 58C590 66 552 142 408 130C260 118 180 48 0 92Z"/>
          </g>
        </svg>
      </section>
      <SatisfactionShowcase/>
      <section className="site-section site-security" id="security"><div className="site-container"><h2>امنیت در تمام مراحل</h2><div className="site-benefits">{([{ icon: "shield", title: "حریم خصوصی", body: "داده‌ها و اطلاعات تماس هر سازمان در پایگاه داده‌ای مستقل نگهداری می‌شوند تا مرز روشنی میان اطلاعات سازمان‌ها برقرار باشد." }, { icon: "lock", title: "کنترل دسترسی", body: "برای هر کاربر نقش و سطح دسترسی مشخصی تعریف می‌شود تا اعضای تیم فقط به بخش‌ها و اطلاعات مرتبط با مسئولیت خود دسترسی داشته باشند." }, { icon: "layers", title: "استقرار منعطف", body: "سامانه می‌تواند روی سرورهای اختصاصی سازمان شما نصب و اجرا شود؛ در این حالت زیرساخت و داده‌ها در محیط تحت مدیریت خودتان باقی می‌مانند." }] as typeof benefits).map((item) => <article key={item.title}><Icon name={item.icon} size={28}/><h3>{item.title}</h3><p>{item.body}</p></article>)}</div></div></section>
      <section className="site-section" id="pricing"><div className="site-container"><h2>پلن‌های مقرون بصرفه</h2>        {plansState === "loading" && <p className="site-status" role="status">در حال دریافت پلن‌ها…</p>}
        {plansState === "error" && <div className="site-status" role="alert"><p>دریافت پلن‌ها انجام نشد.</p><button className="site-button site-button-outline" onClick={loadPlans}><Icon name="refresh" size={18}/>تلاش دوباره</button></div>}
        {plansState === "ready" && !plans.length && <p className="site-status">در حال حاضر پلنی برای نمایش وجود ندارد.</p>}
        <div className="site-plans">{plans.map((plan) => {
          const trial = plan.is_trial;
          const price = plan.annual_price_toman;
          const extra = plan.extra_operator_annual_toman;
          const buyable = trial || price != null;
          return <article className={`site-plan${plan.featured ? " site-plan-featured" : ""}${trial ? " site-plan-trial" : ""}`} key={plan.code}>
            <div className="site-plan-badge-row">{plan.featured ? <span className="site-plan-badge"><Icon name="spark" size={14}/>پیشنهاد صداسنج</span> : trial ? <span className="site-plan-badge site-plan-badge-trial">فرصتی برای آشنایی</span> : null}</div>
            <PlanArtwork code={plan.code} name={plan.name}/>
            <h3>{plan.name}</h3>
            <div className="site-price">
              <AnimatedPrice value={trial ? null : price} formatted={trial ? (plan.trial_days ? `${fmt.int(plan.trial_days)} روز رایگان` : "رایگان") : price == null ? "تماس بگیرید" : fmt.int(price)}/>
              {!trial && price != null && <span>تومان <span className="site-price-period">/ سال</span></span>}
              {trial && <span className="site-trial-caption">صداسنج را در عمل تجربه کنید</span>}
            </div>
            <ul>
              <li><Icon name="check" size={15}/><span>{fmt.int(plan.base_operators)} کاربر اپراتور</span></li>
              <li><Icon name="check" size={15}/><span>{fmt.int(plan.assistant_monthly_messages)} پیام دستیار در ماه</span></li>
              <li><Icon name="check" size={15}/><span>{fmt.int(plan.monthly_included_minutes)} دقیقه رایگان {trial ? "در دوره آزمایشی" : "در ماه"}</span></li>
              <li><Icon name="check" size={15}/><span>هر دقیقه اضافه {fmt.toman(plan.overage_price_per_minute_toman)}</span></li>
              {plan.allows_extra_operators && extra != null && <li><Icon name="check" size={15}/><span>اپراتور اضافه: {fmt.toman(extra)} / سال</span></li>}
            </ul>
            <div className="site-plan-action">{buyable ? <Link className={`site-plan-icon-button${plan.featured ? "" : " site-plan-icon-button-outline"}`} to={`/signup?plan=${encodeURIComponent(plan.code)}`} aria-label={trial ? "شروع آزمایش رایگان" : `انتخاب پلن ${plan.name}`} title={trial ? "شروع آزمایش رایگان" : `انتخاب پلن ${plan.name}`}>
              <Icon name="arrow" size={22}/>
            </Link> : <Link className="site-plan-icon-button site-plan-icon-button-outline" to="/contact" aria-label="تماس با فروش" title="تماس با فروش"><Icon name="arrow" size={22}/></Link>}</div>
          </article>;
        })}</div>
        <p className="site-pricing-note">نصب اولیه رایگان است. برای استقرار اختصاصی <Link to="/contact">با ما تماس بگیرید.</Link></p>
      </div></section>
      <AppDownload/>
      <LatestArticles/>
      <QuickDemoEntry />
    </main>
    <WhyVideoButton video={whyVideo} hidden={heroInView}/>
    <WhyVideoDialog video={whyVideo}/>
    <SiteFooter />
  </div>;
}
