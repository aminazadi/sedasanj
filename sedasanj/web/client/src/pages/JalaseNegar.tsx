import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { QRCodeSVG } from "qrcode.react";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, request } from "../api";
import { useAuth } from "../auth";
import { canVisitPanel, panelHome } from "../lib/panelAccess";
import PublicPageFrame from "../components/PublicPageFrame";
import { Icon, type IconName } from "../components/SiteIcon";
import { PhDeck, PH_DEMO_ENTRY, PH_DEMO_VIEWS, PH_DWELL, PH_SCREENS, type PhDemoView, type PhSetupSheet } from "../components/JalasePhoneDemo";
import meetingArt from "../assets/page-hero-jalase.webp";
import { srcSetFor } from "../lib/imageSources";
import "./JalaseNegar.css";

type AppFile = { version: string; size: number; sha256: string; download_path: string };
type AppDownloads = { android: AppFile | null; windows: AppFile | null; macos: AppFile | null; stores: Record<string, string> };
type PlatformKey = "android" | "windows" | "macos";

const PLATFORMS: Array<{ key: PlatformKey; label: string; note: string; icon: IconName }> = [
  { key: "android", label: "اندروید", note: "فایل APK برای گوشی", icon: "phone" },
  { key: "windows", label: "ویندوز", note: "نصب‌کنندهٔ ویندوز", icon: "layers" },
  { key: "macos", label: "مک", note: "نصب‌کنندهٔ مک", icon: "layers" },
];
const STORE_LABELS: Record<string, string> = {
  bazaar: "کافه‌بازار", myket: "مایکت", google_play: "گوگل‌پلی",
  app_store: "اپ‌استور", anardoni: "اناردونی", sibapp: "سیب‌اپ",
};

const FEATURES: Array<{ icon: IconName; title: string; text: string }> = [
  {
    icon: "phone", title: "ضبط جلسه با یک لمس",
    text: "ضبط را شروع کنید، موقتاً متوقفش کنید و دوباره ادامه دهید. ضبط در پس‌زمینه ادامه پیدا می‌کند و جلسه حتی با خاموش‌شدن صفحه از دست نمی‌رود.",
  },
  {
    icon: "message", title: "متن زندهٔ فارسی",
    text: "هم‌زمان با ضبط، هر جمله پس از یک مکث کوتاه به متن تبدیل می‌شود. نمایش متن زنده را می‌توانید خاموش کنید؛ رونویسی ادامه پیدا می‌کند.",
  },
  {
    icon: "users", title: "تفکیک و نام‌گذاری گوینده‌ها",
    text: "برای هر فرد یک‌بار نمونهٔ صدا ثبت کنید تا نامش کنار گفته‌هایش بیاید. خطوط گفت‌وگو را هم می‌توانید دستی به گویندهٔ دیگر بدهید یا بین دو نفر تقسیم کنید.",
  },
  {
    icon: "tasks", title: "ویرایشگر کامل متن جلسه",
    text: "جست‌وجو و جایگزینی، واگرد و بازگرد، یکدست‌سازی نویسه‌ها و فاصله‌ها، ادغام خطوط و کپی یا اشتراک‌گذاری متن؛ همه در همان صفحهٔ جلسه.",
  },
  {
    icon: "pulse", title: "بازبینی با پخش موج صدا",
    text: "روی موج صدا بزنید یا بکشید تا به همان بخش بروید، سرعت پخش را تغییر دهید و متن را با شنیدن همان لحظه از صدا اصلاح کنید.",
  },
  {
    icon: "send", title: "از گوشی تا پنل سازمان",
    text: "با یک کد اتصال به صداسنج وصل شوید؛ متن و صدا برای ساخت صورت‌جلسه ارسال می‌شوند و اسناد جلسه در کتابخانهٔ سازمان بایگانی می‌مانند.",
  },
];

const STEPS = [
  {
    title: "نصب و اتصال",
    text: "جلسه‌نگار را از همین صفحه نصب کنید و با اسکن QR، فایل پیکربندی یا متن تنظیمات، به سازمان خود وصل شوید.",
  },
  {
    title: "ضبط و متن",
    text: "جلسه را ضبط کنید؛ متن فارسی زنده نوشته می‌شود و با ثبت نمونهٔ صدای حاضران، هر جمله به گوینده‌اش نسبت داده می‌شود.",
  },
  {
    title: "ارسال و تحویل",
    text: "جلسه را به صداسنج بفرستید تا صورت‌جلسه، خلاصه و تصمیم‌ها در پنل ساخته شوند و برای پیگیری بایگانی بمانند.",
  },
];

const FAQ = [
  {
    q: "آیا برای ضبط جلسه اینترنت لازم است؟",
    a: "نه. ضبط و رونویسی روی گوشی انجام می‌شود و فهرست جلسه‌ها بدون اینترنت هم باز می‌شود. اینترنت برای ارسال جلسه به صداسنج و دریافت به‌روزرسانی لازم است.",
  },
  {
    q: "داده‌های جلسه کجا نگه‌داری می‌شود؟",
    a: "فایل صوتی و متن ابتدا روی دستگاه شما ذخیره می‌شوند. وقتی خودتان جلسه را به سازمان می‌فرستید، در پنل صداسنج هم نگه‌داری می‌شود؛ جزئیات در صفحهٔ حریم خصوصی آمده است.",
  },
  {
    q: "چطور به سازمان وصل شوم؟",
    a: "از پنل صداسنج، «تنظیمات حساب ← اتصال‌ها ← اپ جلسه‌نگار» را باز کنید و کد اتصال بسازید. سپس در اپ، کد را اسکن کنید یا فایل پیکربندی را انتخاب کنید.",
  },
  {
    q: "چطور به‌روزرسانی کنم؟",
    a: "در نسخهٔ اندرویدی که مستقیم نصب شده، از تنظیمات اپ «بررسی به‌روزرسانی» را بزنید. برای ویندوز و مک، نسخهٔ جدید را از همین صفحه نصب کنید.",
  },
  {
    q: "فایل نصب نمی‌شود؛ چه کنم؟",
    a: "هنگام باز کردن فایل APK، اجازهٔ «نصب از این منبع» را برای مرورگر بدهید و دوباره نصب را شروع کنید. راهنمای گام‌به‌گام در مقالهٔ راهنمای نصب است.",
  },
  {
    q: "نام گوینده‌ها را چطور مشخص کنم؟",
    a: "در بخش «افراد و صدا»، با رضایت خود فرد یک نمونهٔ صدا ثبت کنید. گوینده‌های ناشناس را هم می‌توانید پس از ضبط، در جزئیات جلسه نام‌گذاری کنید.",
  },
];


const sizeLabel = (bytes: number) => `${fmt.int(Math.max(1, Math.round(bytes / (1024 * 1024))))} مگابایت`;

/** The same interactive handset demo as the landing page, driven locally:
    it walks the four screens by itself until the visitor takes over. */
function JlPhone() {
  const [view, setView] = useState<PhDemoView | null>(null);
  const [setupSheet, setSetupSheet] = useState<PhSetupSheet | null>(null);
  const [preview, setPreview] = useState(0);
  const deck = useRef<HTMLDivElement | null>(null);
  const demoActive = view !== null;
  useEffect(() => {
    if (deck.current) deck.current.inert = !demoActive;
  }, [demoActive]);
  useEffect(() => {
    if (demoActive || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const id = window.setTimeout(() => setPreview((index) => (index + 1) % PH_SCREENS.length), PH_DWELL[PH_SCREENS[preview]]);
    return () => window.clearTimeout(id);
  }, [demoActive, preview]);
  function closeDemo() {
    setView(null);
    setSetupSheet(null);
  }
  return <div className="jl-phone-wrap">
    <div className="site-app-phone">
      <span className="phone-btn phone-btn-power"/>
      <span className="phone-btn phone-btn-vol"/>
      <div className="site-app-bezel" ref={deck}
        aria-hidden={demoActive ? undefined : true}
        role={demoActive ? "group" : undefined}
        aria-label={demoActive ? "دموی تعاملی جلسه‌نگار با داده‌های نمونه" : undefined}>
        {view
          ? <PhDeck {...PH_DEMO_VIEWS[view]} running setupSheet={setupSheet}
              onTab={(tab) => setView(tab)} onDetailTab={(tab) => setView(tab)} onSheet={setSetupSheet}
              onScreen={(next) => setView(PH_DEMO_ENTRY[next])}/>
          : <PhDeck screen={PH_SCREENS[preview]} running/>}
      </div>
    </div>
    <div className="site-app-pickup">
      {demoActive
        ? <button type="button" className="ph-pickup" onClick={closeDemo}>
            <Icon name="refresh" size={18}/><span className="ph-pickup-label">بازگشت به پیش‌نمایش</span>
          </button>
        : <button type="button" className="ph-pickup" onClick={() => setView("setup")}>
            <span className="ph-pickup-dial"><span className="ph-pickup-icon"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.2v13.6L19 12z"/></svg></span></span>
            <span className="ph-pickup-label">دموی جلسه‌نگار را امتحان کنید</span>
          </button>}
    </div>
  </div>;
}

function Fingerprint({ value }: { value: string }) {
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setCopied(false), 1600);
    return () => window.clearTimeout(timer);
  }, [copied]);
  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
    } catch {
      // The fingerprint stays selectable when the clipboard is unavailable.
    }
  }
  return <span className="jl-fingerprint">
    <span className="jl-fingerprint-label">اثر انگشت SHA-256</span>
    <code dir="ltr" title={value}>{value}</code>
    <button type="button" onClick={copy} aria-label="کپی اثر انگشت فایل">{copied ? "کپی شد" : <Icon name="copy" size={14}/>}</button>
  </span>;
}

export default function JalaseNegar() {
  const { session } = useAuth();
  const showMeetings = session && canVisitPanel(session, "/meetings");
  const downloads = useResource<AppDownloads>((signal) => request<AppDownloads>("/v1/jalase-negar/downloads", { signal }), []);
  const [outputLimit, setOutputLimit] = useState(9);
  const outputs = useResource<{ items: { code: string; title: string; description: string; thumbnail_url: string | null }[] }>(
    (signal) => request("/v1/jalase-negar/catalog/output-types", { signal }), [],
  );
  const data = downloads.data;
  const files = data ? PLATFORMS.filter(({ key }) => data[key]) : [];
  const stores = data ? Object.keys(data.stores).filter((key) => data.stores[key]) : [];
  const nothingYet = data && files.length === 0 && stores.length === 0;

  return <PublicPageFrame>
    <main className="page-main jalase-page">
      <section className="site-hero jalase-hero">
        <img className="site-hero-backdrop" src={meetingArt} srcSet={srcSetFor(meetingArt)} sizes="max(100vw, 160svh)" alt="" aria-hidden="true" width={1500} height={750} {...{ fetchpriority: "high" }} decoding="async"/>
        <div className="site-container jalase-hero-grid">
          <div className="jalase-hero-copy">
            <h1>جلسه را ضبط کنید؛ <span className="site-hero-title-accent">صورت‌جلسهٔ فارسی</span> را تحویل بگیرید.</h1>
            <p className="jalase-lead">جلسه‌نگار گفت‌وگوی فارسی را هم‌زمان با ضبط به متن تبدیل می‌کند، گوینده‌ها را از هم جدا می‌کند و جلسه را به پنل سازمان می‌فرستد؛ صورت‌جلسه، خلاصه و تصمیم‌ها همان‌جا آماده می‌شوند.</p>
            <div className="site-actions">
              <a className="site-button" href="#download"><Icon name="download" size={18}/>دانلود جلسه‌نگار</a>
              <Link className="site-button site-button-outline" to="/help/jalase-negar-android-install"><Icon name="layers" size={18}/>راهنمای نصب</Link>
            </div>
            <ul className="jalase-hero-points">
              <li><Icon name="message" size={17}/>متن زندهٔ فارسی</li>
              <li><Icon name="users" size={17}/>تفکیک گوینده‌ها</li>
              <li><Icon name="lock" size={17}/>ضبط آفلاین روی دستگاه</li>
            </ul>
          </div>
          <JlPhone/>
        </div>
      </section>

      <section className="site-section jalase-features-section">
        <div className="site-container">
          <h2>هر چیزی که یک جلسهٔ کاری لازم دارد</h2>
          <p className="jalase-intro">از ضبط و متن تا گوینده‌ها، ویرایش و ارسال؛ همه از یک اپ روی گوشی شما.</p>
          <div className="jl-features">
            {FEATURES.map((feature) => <article key={feature.title}>
              <span className="jl-feature-icon"><Icon name={feature.icon} size={26}/></span>
              <h3>{feature.title}</h3>
              <p>{feature.text}</p>
            </article>)}
          </div>
        </div>
      </section>

      <section className="site-section jalase-steps-section">
        <div className="site-container">
          <h2>سه گام تا صورت‌جلسه</h2>
          <ol className="jl-steps">
            {STEPS.map((step, index) => <li key={step.title}>
              <span className="jl-step-num">{fmt.digits(String(index + 1))}</span>
              <strong>{step.title}</strong>
              <span>{step.text}</span>
            </li>)}
          </ol>
        </div>
      </section>

      {outputs.data?.items.length !== 0 && <section className="site-section" aria-labelledby="jl-outputs-title">
        <div className="site-container">
          <h2 id="jl-outputs-title">دسته‌های فعال خروجی جلسه</h2>
          {outputs.error ? <div className="jl-download-state" role="alert">
            <p>فهرست دسته‌ها دریافت نشد. اتصال اینترنت را بررسی کنید و دوباره تلاش کنید.</p>
            <button className="site-button site-button-outline" type="button" onClick={() => outputs.reload()}><Icon name="refresh" size={16}/>تلاش دوباره</button>
          </div> : outputs.data ? <>
            <div id="jl-outputs" className="jl-features jl-outputs" role="region" aria-labelledby="jl-outputs-title" tabIndex={0}>
            {outputs.data.items.slice(0, outputLimit).map((item) => <article key={item.code}>
              {item.thumbnail_url ? <img className="jl-feature-icon" loading="lazy" src={item.thumbnail_url} alt=""/> :
                <span className="jl-feature-icon"><Icon name="layers" size={24}/></span>}
              <div><h3>{item.title}</h3>{item.description && <p>{item.description}</p>}</div>
            </article>)}
            </div>
            {outputs.data.items.length > outputLimit && <div className="jl-more">
              <button className="site-button site-button-outline" type="button" aria-controls="jl-outputs" onClick={() => {
                setOutputLimit(outputLimit + 9);
                requestAnimationFrame(() => document.getElementById("jl-outputs")?.children[outputLimit]?.scrollIntoView({ block: "nearest", inline: "start" }));
              }}>نمایش بیشتر</button>
            </div>}
          </> : <p className="jalase-intro" role="status">در حال دریافت دسته‌ها…</p>}
        </div>
      </section>}

      <section className="site-section jalase-privacy-section">
        <div className="site-container">
          <h2>صدا و متن، اول روی دستگاه شما</h2>
          <p className="jalase-intro">جلسه‌نگار برای کار کردن به ابر نیاز ندارد؛ ارسال به سازمان تصمیم شماست.</p>
          <div className="jl-privacy">
            <article><Icon name="phone" size={26}/><h3>پردازش محلی</h3><p>ضبط و رونویسی روی گوشی انجام می‌شود؛ فهرست جلسه‌ها و پخش صدا بدون اینترنت هم کار می‌کنند.</p></article>
            <article><Icon name="send" size={26}/><h3>ارسال با انتخاب شما</h3><p>متن و صدا فقط وقتی به سازمان می‌روند که جلسه را بفرستید؛ ویرایش‌های ارسال‌نشده روی دستگاه می‌مانند.</p></article>
            <article><Icon name="shield" size={26}/><h3>دسترسی سازمانی</h3><p>در پنل، نقش و سطح دسترسی هر کاربر تعیین می‌کند چه جلسه‌ها و اسنادی را ببیند. جزئیات در <Link to="/privacy">حریم خصوصی</Link>.</p></article>
          </div>
        </div>
      </section>

      <section className="site-section jalase-download-section" id="download">
        <div className="site-container">
          <h2>جلسه‌نگار را روی دستگاه خود نصب کنید</h2>
          <p className="jalase-intro">نسخه‌ها از سرور صداسنج خوانده می‌شوند؛ همیشه آخرین نسخهٔ منتشرشده را می‌گیرید.</p>
          <div className="jl-download-layout">
            <div className="jl-download-list">
              {downloads.error ? <div className="jl-download-state" role="alert">
                <p>دریافت لینک‌های دانلود انجام نشد.</p>
                <button className="site-button site-button-outline" type="button" onClick={() => downloads.reload()}><Icon name="refresh" size={16}/>تلاش دوباره</button>
              </div> : null}
              {downloads.loading && !data ? <div className="jl-download-state" role="status"><span className="jl-download-spinner" aria-hidden="true"/><p>در حال دریافت نسخه‌ها…</p></div> : null}
              {data ? PLATFORMS.map(({ key, label, note, icon }) => {
                const file = data[key];
                return <article className="jl-download-card" key={key}>
                  <span className="jl-download-icon"><Icon name={icon} size={24}/></span>
                  <div className="jl-download-body">
                    <h3>{label}</h3>
                    <p>{note}{file ? <> · نسخهٔ <bdi dir="ltr">v{file.version}</bdi> · {sizeLabel(file.size)}</> : " · به‌زودی"}</p>
                    {file ? <Fingerprint value={file.sha256}/> : null}
                  </div>
                  {file
                    ? <a className="site-button" href={file.download_path} download>دریافت<Icon name="download" size={16}/></a>
                    : <span className="jl-download-soon">در دسترس نیست</span>}
                </article>;
              }) : null}
              {stores.length > 0 ? <div className="jl-store-links">
                <span>از فروشگاه‌های اپلیکیشن هم می‌توانید نصب کنید:</span>
                {stores.map((key) => <a key={key} className="site-button site-button-outline" href={data!.stores[key]} target="_blank" rel="noopener noreferrer">{STORE_LABELS[key] ?? key}<Icon name="arrow" size={15}/></a>)}
              </div> : null}
              {nothingYet ? <p className="jl-download-empty">هنوز نسخه‌ای برای دانلود منتشر نشده است؛ کمی بعد دوباره سر بزنید.</p> : null}
            </div>
            <aside className="jl-requirements">
              <h3>پیش از نصب</h3>
              <ul>
                <li><Icon name="phone" size={16}/>اندروید با فایل APK؛ نسخهٔ منتشرشده برای پردازندهٔ arm64 ساخته شده است.</li>
                <li><Icon name="headset" size={16}/>میکروفون گوشی برای ضبط جلسه.</li>
                <li><Icon name="lock" size={16}/>حساب سازمانی صداسنج برای ارسال جلسه‌ها.</li>
                <li><Icon name="pulse" size={16}/>اینترنت فقط برای ارسال به پنل و به‌روزرسانی.</li>
                <li><Icon name="layers" size={16}/>ویندوز و مک برای کار دسکتاپ.</li>
              </ul>
              <Link className="jl-text-link" to="/help/jalase-negar-android-install">راهنمای کامل نصب<Icon name="arrow" size={16}/></Link>
            </aside>
          </div>
        </div>
      </section>

      <section className="site-section jalase-pairing-section">
        <div className="site-container jl-pairing">
          <div className="jl-split-copy">
            <h2>با یک کد، در چند ثانیه وصل شوید.</h2>
            <p>در پنل صداسنج، «تنظیمات حساب ← اتصال‌ها ← اپ جلسه‌نگار» را باز کنید و کد اتصال بسازید. کد را در اپ اسکن کنید، فایل پیکربندی را انتخاب کنید یا متن تنظیمات را بچسبانید.</p>
            <ul className="jl-check-list">
              <li><Icon name="clock" size={16}/>کد ۱۵ دقیقه معتبر و یک‌بارمصرف است؛ آن را برای کسی ارسال نکنید.</li>
              <li><Icon name="lock" size={16}/>توکن دریافتی روی گوشی و در فضای امن ذخیره می‌شود.</li>
              <li><Icon name="refresh" size={16}/>دستگاه‌های متصل را هر وقت بخواهید از پنل جدا کنید.</li>
            </ul>
          </div>
          <figure className="jl-qr">
            <span className="jl-qr-sample">نمونه</span>
            <QRCodeSVG value='{"app":"jalase-negar","sample":true,"note":"این کد نمونه است؛ کد اتصال واقعی را از پنل صداسنج بسازید"}' size={168} bgColor="#ffffff" fgColor="#1b3021" level="M"/>
            <figcaption>کد اتصال واقعی فقط از پنل سازمان ساخته می‌شود.</figcaption>
          </figure>
        </div>
      </section>

      <section className="site-section jalase-install-section">
        <div className="site-container">
          <h2>از نصب تا اولین ضبط</h2>
          <ol className="jl-install-steps">
            <li><span><Icon name="download" size={24}/></span><div><b>۱. دریافت برنامه</b><p>از <a href="#download">بخش دانلود</a> نسخهٔ مناسب دستگاهتان را بگیرید.</p></div></li>
            <li><span><Icon name="layers" size={24}/></span><div><b>۲. باز کردن فایل</b><p>فایل را باز کنید. در اندروید، اگر لازم بود، نصب از این منبع را مجاز کنید.</p></div></li>
            <li><span><Icon name="check" size={24}/></span><div><b>۳. نصب برنامه</b><p>«نصب» را بزنید و پس از پایان نصب، جلسه‌نگار را باز کنید.</p></div></li>
            <li><span><Icon name="shield" size={24}/></span><div><b>۴. تنظیم دسترسی‌ها</b><p>برای ضبط، میکروفون و برای ضبط در پس‌زمینه، اعلان‌ها را فعال کنید.</p></div></li>
            <li><span><Icon name="key" size={24}/></span><div><b>۵. اتصال به پنل</b><p>کد اتصال را اسکن کنید یا با فایل یا متن وارد کنید. حالا ضبط را شروع کنید.</p></div></li>
          </ol>
        </div>
      </section>

      <section className="site-section jalase-faq-section">
        <div className="site-container">
          <h2>پرسش‌های متداول</h2>
          <div className="jl-faq">
            {FAQ.map((item) => <details key={item.q}>
              <summary>{item.q}<span aria-hidden="true"/></summary>
              <p>{item.a}</p>
            </details>)}
          </div>
        </div>
      </section>

      <section className="site-cta">
        <div className="site-container">
          <h2>جلسهٔ بعدی را با خیال راحت‌تر برگزار کنید</h2>
          <p>{!session && "حساب سازمانی بسازید، "}جلسه‌نگار را نصب کنید و صورت‌جلسه را از پنل تحویل بگیرید.</p>
          <div className="jl-cta-actions">
            <Link className="site-button" to={!session ? "/signup?plan=demo" : showMeetings ? "/meetings" : panelHome(session)}>
              {!session ? "شروع تست رایگان" : showMeetings ? "مشاهده جلسه‌ها" : "رفتن به پنل"}<Icon name="arrow" size={18}/>
            </Link>
            <Link className="site-button site-button-outline" to="/contact">تماس با ما</Link>
          </div>
        </div>
      </section>
    </main>
  </PublicPageFrame>;
}
