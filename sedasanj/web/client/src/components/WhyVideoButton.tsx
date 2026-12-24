import { Icon } from "./SiteIcon";
import { useEffect, useRef, useState } from "react";
import { request } from "../api";
import ProcessingIndicator from "./ProcessingIndicator";

interface StoryQuestion {
  question: string;
  video_media_id: string;
  children?: StoryQuestion[];
}
interface IntroStep {
  title?: string;
  video_media_id: string;
}
interface WhyVideoContent {
  title: string;
  avatar_media_id: string;
  video_media_id: string;
  intro_steps?: IntroStep[];
  play_caption: string;
  autoplay: boolean;
  panel_position: "start" | "end";
  questions: StoryQuestion[];
  cta_button_text: string;
  cta_button_link: string;
  cta_phone_label: string;
  cta_phone: string;
}

export interface WhyVideoState {
  content: WhyVideoContent | null;
  open: boolean;
  setOpen: (open: boolean) => void;
}

const mediaUrl = (id: string) => `/v1/help/media/${encodeURIComponent(id)}`;

/** Loads the admin-managed landing video and owns the lightbox open state shared by every trigger on the page. */
export function useWhyVideo(): WhyVideoState {
  const [content, setContent] = useState<WhyVideoContent | null>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    let live = true;
    request<{ content: WhyVideoContent }>("/v1/site/pages/landing_video")
      .then((page) => live && setContent(page.content))
      .catch(() => undefined);
    return () => { live = false; };
  }, []);
  return { content, open, setOpen };
}

const PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
const telHref = (phone: string) => `tel:${phone.replace(/[۰-۹]/g, (digit) => String(PERSIAN_DIGITS.indexOf(digit))).replace(/[^+0-9]/g, "")}`;
const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

function pathKey(path: number[]) {
  return path.join(".");
}

function getQuestion(questions: StoryQuestion[], path: number[]): StoryQuestion | null {
  let list = questions;
  let node: StoryQuestion | null = null;
  for (const index of path) {
    const item = list[index];
    if (!item) return null;
    node = item;
    list = item.children ?? [];
  }
  return node;
}

/** Story panel (bottom corner, modal) that plays the admin-managed intro video, then the answer to each clicked question, and ends with the admin-managed call to action. Renders nothing until a video is uploaded. */
export function WhyVideoDialog({ video }: { video: WhyVideoState }) {
  const { content, open, setOpen } = video;
  const dialog = useRef<HTMLDialogElement>(null);
  const player = useRef<HTMLVideoElement>(null);
  const [asked, setAsked] = useState<Set<string>>(new Set());
  const [currentPath, setCurrentPath] = useState<number[] | null>(null);
  const [introIndex, setIntroIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [ended, setEnded] = useState(false);
  const [paused, setPaused] = useState(false);
  const [time, setTime] = useState({ now: 0, total: 0 });

  useEffect(() => {
    const node = dialog.current;
    if (!node) return;
    if (open && !node.open) node.showModal();
    if (!open && node.open) node.close();
    if (!open) { setAsked(new Set()); setCurrentPath(null); setIntroIndex(0); }
  }, [open, content]);

  if (!content) return null;

  const introSteps = (content.intro_steps && content.intro_steps.length > 0)
    ? content.intro_steps
    : (content.video_media_id ? [{ title: "", video_media_id: content.video_media_id }] : []);
  const safeIntroIndex = introSteps.length ? Math.min(introIndex, introSteps.length - 1) : 0;
  const currentIntro = introSteps[safeIntroIndex];

  const availableQuestions = (): { question: StoryQuestion; path: number[]; depth: number }[] => {
    const result: { question: StoryQuestion; path: number[]; depth: number }[] = [];
    const walk = (list: StoryQuestion[], path: number[], parentAnswered: boolean) => {
      list.forEach((item, index) => {
        const nextPath = [...path, index];
        const key = pathKey(nextPath);
        if (asked.has(key)) {
          walk(item.children ?? [], nextPath, true);
        } else if (parentAnswered || path.length === 0) {
          result.push({ question: item, path: nextPath, depth: path.length });
        }
      });
    };
    walk(content.questions ?? [], [], true);
    return result;
  };

  const currentQuestion = currentPath ? getQuestion(content.questions ?? [], currentPath) : null;
  const sourceId = currentPath
    ? (currentQuestion?.video_media_id ?? currentIntro?.video_media_id ?? content.video_media_id)
    : (currentIntro?.video_media_id ?? content.video_media_id);

  const hasCta = !!(content.cta_button_text && content.cta_button_link) || !!content.cta_phone;
  const available = availableQuestions();
  const showCta = ended && available.length === 0 && hasCta;

  const resetPlayback = () => {
    setLoading(true);
    setEnded(false);
    setPaused(false);
    setTime({ now: 0, total: 0 });
  };

  const playQuestion = (path: number[]) => {
    setCurrentPath(path);
    setAsked((prev) => {
      const next = new Set(prev);
      next.add(pathKey(path));
      return next;
    });
    resetPlayback();
  };

  const playIntro = (index?: number) => {
    if (index !== undefined) setIntroIndex(index);
    setCurrentPath(null);
    resetPlayback();
  };

  const toggle = () => {
    const node = player.current;
    if (!node) return;
    if (node.paused) void node.play().catch(() => setPaused(true)); else node.pause();
  };

  if (!introSteps.length && !content.video_media_id) return null;

  return (
    <dialog className="why-story" data-position={content.panel_position} ref={dialog} aria-label={content.title || "چرا صداسنج؟"} onClose={() => setOpen(false)} onClick={(event) => { if (event.target === dialog.current) setOpen(false); }}>
      {open && <>
        <video
          key={sourceId}
          ref={player}
          className="why-story-video"
          src={mediaUrl(sourceId)}
          autoPlay={currentPath !== null || content.autoplay}
          playsInline
          onClick={toggle}
          onLoadedData={() => setLoading(false)}
          onWaiting={() => setLoading(true)}
          onCanPlay={() => setLoading(false)}
          onPlaying={() => { setLoading(false); setPaused(false); }}
          onPause={(event) => setPaused(!event.currentTarget.ended)}
          onTimeUpdate={(event) => setTime({ now: event.currentTarget.currentTime, total: event.currentTarget.duration || 0 })}
          onEnded={() => setEnded(true)}
        />
        <div className="why-story-top">
          <div className="why-story-bar" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={time.total ? Math.round((time.now / time.total) * 100) : 0}><span style={{ inlineSize: `${time.total ? (time.now / time.total) * 100 : 0}%` }}/></div>
          <span className="why-story-time" dir="ltr">{clock(Math.max(0, time.total - time.now))}</span>
          <button className="why-story-close" type="button" aria-label="بستن" onClick={() => setOpen(false)}><svg viewBox="0 0 24 24" focusable="false" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button>
        </div>
        {loading && <button className="why-story-icon why-story-center audio-play-loading" type="button" disabled aria-busy="true" aria-label="در حال بارگذاری ویدئو"><ProcessingIndicator label="در حال بارگذاری ویدئو"/></button>}
        {paused && !loading && !ended && <button className="why-story-icon why-story-center" type="button" aria-label="ادامه پخش" onClick={toggle}><svg viewBox="0 0 24 24" focusable="false"><path d="M8 5v14l11-7z"/></svg></button>}
        {ended && !showCta && <button className="why-story-icon why-story-center" type="button" aria-label="پخش دوباره" onClick={() => currentPath ? playQuestion(currentPath) : playIntro(safeIntroIndex)}><svg viewBox="0 0 24 24" focusable="false"><path d="M12 5V2L7 6l5 4V7a5 5 0 1 1-5 5H5a7 7 0 1 0 7-7z"/></svg></button>}
        <div className="why-story-bottom">
          {currentPath === null && introSteps.length > 1 && (
            <div className="why-story-steps">
              <button type="button" className="why-story-step-nav" disabled={safeIntroIndex === 0} onClick={() => playIntro(safeIntroIndex - 1)}>مرحله قبل</button>
              <span className="why-story-step-label">{currentIntro?.title || `مرحله ${safeIntroIndex + 1} از ${introSteps.length}`}</span>
              <button type="button" className="why-story-step-nav" disabled={safeIntroIndex === introSteps.length - 1} onClick={() => playIntro(safeIntroIndex + 1)}>مرحله بعد</button>
            </div>
          )}
          {available.length > 0 && <div className="why-story-questions">{available.map(({ question, path, depth }) => (
            <button key={pathKey(path)} type="button" style={{ marginInlineStart: `${depth * 12}px` }} onClick={() => playQuestion(path)}>{question.question}</button>
          ))}</div>}
          {showCta && <div className="why-story-cta">
            {content.cta_button_text && content.cta_button_link && <a className="why-story-cta-main" href={content.cta_button_link} onClick={() => setOpen(false)}>{content.cta_button_text}<Icon name="arrow" size={18}/></a>}
            {content.cta_phone && <a className="why-story-cta-phone" href={telHref(content.cta_phone)}>{content.cta_phone_label && <span>{content.cta_phone_label}</span>}<bdi dir="ltr">{content.cta_phone}</bdi></a>}
            <button type="button" className="why-story-cta-replay" onClick={() => currentPath ? playQuestion(currentPath) : playIntro(safeIntroIndex)}><Icon name="refresh" size={18}/>پخش دوباره</button>
          </div>}
          {currentPath !== null && <button className="why-story-home" type="button" aria-label="بازگشت به ویدئوی اصلی" onClick={() => playIntro(safeIntroIndex)}><svg viewBox="0 0 24 24" focusable="false"><path d="M12 3 2 12h3v8h5v-6h4v6h5v-8h3z"/></svg></button>}
        </div>
      </>}
    </dialog>
  );
}

/** Large pulsing play button for the hero, with the admin-managed GIF avatar behind the play icon; opens the shared lightbox. Hidden until a video is uploaded. */
export function WhyVideoPlay({ video }: { video: WhyVideoState }) {
  const { content, setOpen } = video;
  const [avatarFailed, setAvatarFailed] = useState(false);
  if (!content?.video_media_id && !(content?.intro_steps && content.intro_steps.length)) return null;
  return (
    <button className="why-video-play" type="button" aria-haspopup="dialog" aria-label={`پخش ویدئو: ${content?.title || "چرا صداسنج؟"}`} onClick={() => setOpen(true)}>
      <span className="why-video-play-box" aria-hidden="true">{content?.avatar_media_id && !avatarFailed && <img className="content-original" src={mediaUrl(content.avatar_media_id)} alt="" onError={() => setAvatarFailed(true)}/>}<svg viewBox="0 0 24 24" focusable="false"><path d="M8 5v14l11-7z"/></svg>{content?.play_caption && <span className="why-video-play-caption">{content.play_caption}</span>}</span>
    </button>
  );
}

/** Floating "why Sedasanj?" button: admin-managed label and GIF avatar; opens the shared lightbox. `hidden` hides it while the hero play button is on screen. */
export default function WhyVideoButton({ video, hidden = false }: { video: WhyVideoState; hidden?: boolean }) {
  const { content, setOpen } = video;
  const [avatarFailed, setAvatarFailed] = useState(false);
  const spanRef = useRef<HTMLSpanElement>(null);
  const [marquee, setMarquee] = useState(false);
  useEffect(() => {
    const node = spanRef.current;
    if (!node) return;
    const check = () => setMarquee(node.scrollWidth > node.clientWidth + 1);
    check();
    const observer = new ResizeObserver(check);
    observer.observe(node);
    window.addEventListener("resize", check);
    return () => { observer.disconnect(); window.removeEventListener("resize", check); };
  }, [content?.title]);
  if (!content?.video_media_id && !(content?.intro_steps && content.intro_steps.length)) return null;
  return (
    <button className={`why-video-button${marquee ? " why-video-button--marquee" : ""}`} type="button" hidden={hidden} onClick={() => setOpen(true)} aria-haspopup="dialog">
      {content?.avatar_media_id && !avatarFailed && <img className="content-original" src={mediaUrl(content.avatar_media_id)} alt="" width="44" height="44" onError={() => setAvatarFailed(true)}/>}
      <span ref={spanRef}>{content?.title || "چرا صداسنج؟"}</span>
    </button>
  );
}