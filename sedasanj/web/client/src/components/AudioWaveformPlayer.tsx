import { useEffect, useMemo, useRef, useState, type MouseEvent, type RefObject } from "react";
import { Skeleton, SkeletonRegion } from "@cbi/web-shared/components/Skeleton";
import { fmt } from "../api";
import ProcessingIndicator from "./ProcessingIndicator";

const BAR_COUNT = 84;
const PLAYBACK_RATES = [1, 1.25, 1.5, 2] as const;
const PLAYBACK_RATE_STORAGE_KEY = "sedasanj.callAudio.playbackRate";
const EMPTY_WAVEFORM = Array.from({ length: BAR_COUNT }, (_, index) =>
  0.18 + ((index * 17) % 11) / 18,
);

function formatTime(value: number): string {
  const safeValue = Number.isFinite(value) && value > 0 ? Math.floor(value) : 0;
  return fmt.duration(safeValue * 1000);
}

function readPlaybackRate(): (typeof PLAYBACK_RATES)[number] {
  try {
    const storedRate = Number(window.localStorage.getItem(PLAYBACK_RATE_STORAGE_KEY));
    return PLAYBACK_RATES.find((rate) => rate === storedRate) ?? 1;
  } catch {
    return 1;
  }
}

function buildPeaks(buffer: AudioBuffer): number[] {
  const peaks = Array<number>(BAR_COUNT).fill(0);
  for (let channelIndex = 0; channelIndex < buffer.numberOfChannels; channelIndex += 1) {
    const channel = buffer.getChannelData(channelIndex);
    for (let index = 0; index < BAR_COUNT; index += 1) {
      const start = Math.floor(index * channel.length / BAR_COUNT);
      const end = Math.floor((index + 1) * channel.length / BAR_COUNT);
      for (let sample = start; sample < end; sample += 1) {
        peaks[index] = Math.max(peaks[index], Math.abs(channel[sample]));
      }
    }
  }
  const maximum = Math.max(...peaks, 0.01);
  return peaks.map((peak) => peak / maximum);
}

type AudioWaveformPlayerProps = {
  audioRef: RefObject<HTMLAudioElement>;
  downloadName: string;
  src: string;
  onError: () => void;
  onWaveformReady?: () => void;
  streaming?: boolean;
  compact?: boolean;
  /** Subject of the recording in the header and aria label; defaults to the call wording. */
  title?: string;
  /** Reports the playback position in seconds on every time update (e.g. to highlight the spoken turn). */
  onTimeChange?: (seconds: number) => void;
  onPlayingChange?: (playing: boolean) => void;
  onEnded?: () => void;
  onAutoplayBlocked?: () => void;
  autoPlay?: boolean;
};

const controlClassName = "flex h-11 w-11 shrink-0 items-center justify-center border border-[color:var(--line)] bg-[var(--color-canvas)] text-ink transition hover:border-[var(--color-primary)] hover:bg-[var(--color-accent)] hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]";
const compactPlayerClass = "grid grid-cols-[auto_minmax(0,1fr)_auto_auto] items-center gap-x-1 bg-canvas";

function CompactWaveformSkeleton() {
  return (
    <div className="col-start-2 row-start-1 flex h-9 min-w-0 items-center gap-px px-2" dir="ltr" aria-hidden="true">
      {EMPTY_WAVEFORM.filter((_, index) => index % 2 === 0).map((peak, index) => (
        <Skeleton key={index} className="min-w-0 flex-1" style={{ height: Math.round(peak * 26) }} />
      ))}
    </div>
  );
}

function CompactMenuSkeleton() {
  return (
    <div className="col-start-4 row-start-1 grid h-9 w-9 place-items-center" aria-hidden="true">
      <Skeleton className="h-2 w-4" />
    </div>
  );
}

export function CompactAudioPlayerSkeleton({ preparing = false }: { preparing?: boolean }) {
  return (
    <SkeletonRegion label="در حال آماده‌سازی صدا">
      <div className={compactPlayerClass} dir="rtl" aria-hidden="true">
        {preparing ? (
          <div className="audio-play-loading col-start-1 row-start-1 grid h-9 w-9 place-items-center bg-[var(--color-primary)]">
            <ProcessingIndicator label="در حال آماده‌سازی صدا" />
          </div>
        ) : <Skeleton className="col-start-1 row-start-1 h-9 w-9" />}
        <CompactWaveformSkeleton />
        <Skeleton className="col-start-3 row-start-1 h-3 w-16" />
        <CompactMenuSkeleton />
      </div>
    </SkeletonRegion>
  );
}

export default function AudioWaveformPlayer({ audioRef, downloadName, src, onError, onWaveformReady, streaming = false, compact = false, title = "فایل صوتی تماس", onTimeChange, onPlayingChange, onEnded, onAutoplayBlocked, autoPlay = true }: AudioWaveformPlayerProps) {
  const [duration, setDuration] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [muted, setMuted] = useState(false);
  const [playbackRate, setPlaybackRate] = useState<(typeof PLAYBACK_RATES)[number]>(readPlaybackRate);
  const [peaks, setPeaks] = useState<number[] | null>(null);
  const [mediaLoading, setMediaLoading] = useState(true);
  const [waveLoading, setWaveLoading] = useState(!streaming);
  const progress = duration > 0 ? Math.min(1, currentTime / duration) : 0;
  const activeBars = Math.round(progress * BAR_COUNT);
  const playerLoading = mediaLoading || (waveLoading && !playing);
  const compactLoading = compact && playerLoading;
  const secondaryControlClass = compact
    ? "flex h-9 w-9 shrink-0 items-center justify-center text-[var(--color-neutral)] hover:text-[var(--color-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-primary)]"
    : controlClassName;

  const waveformReady = useRef(onWaveformReady);
  waveformReady.current = onWaveformReady;
  useEffect(() => {
    setPeaks(null);
    setWaveLoading(!streaming);
    if (streaming) return;
    const controller = new AbortController();
    if (typeof AudioContext === "undefined") { setWaveLoading(false); return; }
    const context = new AudioContext();

    void fetch(src, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("Audio waveform download failed");
        return response.arrayBuffer();
      })
      .then((data) => context.decodeAudioData(data))
      .then((buffer) => {
        if (!controller.signal.aborted) setPeaks(buildPeaks(buffer));
      })
      .catch(() => undefined)
      .finally(() => {
        if (!controller.signal.aborted) { setWaveLoading(false); waveformReady.current?.(); }
        if (context.state !== "closed") void context.close();
      });

    return () => {
      controller.abort();
      if (context.state !== "closed") void context.close();
    };
  }, [src, streaming]);

  useEffect(() => { setMediaLoading(true); }, [src]);

  useEffect(() => {
    const audio = audioRef.current;
    if (audio) {
      audio.playbackRate = playbackRate;
      audio.preservesPitch = true;
    }
    try {
      window.localStorage.setItem(PLAYBACK_RATE_STORAGE_KEY, String(playbackRate));
    } catch {
      return;
    }
  }, [audioRef, playbackRate, src]);

  const autoplayBlocked = useRef(onAutoplayBlocked);
  autoplayBlocked.current = onAutoplayBlocked;
  useEffect(() => {
    if (!autoPlay) return;
    const audio = audioRef.current;
    void audio?.play().catch(() => {
      if (audioRef.current === audio) autoplayBlocked.current?.();
    });
  }, [audioRef, autoPlay, src]);

  const waveformLabel = useMemo(
    () => `موقعیت پخش ${formatTime(currentTime)} از ${formatTime(duration)}${peaks ? "" : "، موج نمایشی"}`,
    [currentTime, duration, peaks],
  );

  function togglePlayback() {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.paused) void audio.play().catch(onError);
    else audio.pause();
  }

  function seek(event: MouseEvent<HTMLButtonElement>) {
    const audio = audioRef.current;
    if (!audio || !Number.isFinite(audio.duration) || audio.duration <= 0) return;
    const bounds = event.currentTarget.getBoundingClientRect();
    if (bounds.width <= 0) return;
    const ratio = Math.min(1, Math.max(0, (event.clientX - bounds.left) / bounds.width));
    const target = ratio * audio.duration;
    if (Number.isFinite(target)) audio.currentTime = target;
  }

  function toggleMute() {
    const audio = audioRef.current;
    if (!audio) return;
    audio.muted = !audio.muted;
    setMuted(audio.muted);
  }

  function increasePlaybackRate() {
    const currentIndex = PLAYBACK_RATES.indexOf(playbackRate);
    const nextRate = PLAYBACK_RATES[(currentIndex + 1) % PLAYBACK_RATES.length];
    if (audioRef.current) {
      audioRef.current.playbackRate = nextRate;
      audioRef.current.preservesPitch = true;
    }
    setPlaybackRate(nextRate);
  }

  const secondaryControls = (
        <div className="flex items-center gap-2">
          <button
            type="button"
            className={secondaryControlClass}
            onClick={toggleMute}
            aria-label={muted ? "فعال‌کردن صدا" : "قطع صدا"}
            title={muted ? "فعال‌کردن صدا" : "قطع صدا"}
          >
            {muted ? (
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5Z" /><path d="m17 9 5 5m0-5-5 5" /></svg>
            ) : (
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5Z" /><path d="M15 9a4 4 0 0 1 0 6m3-9a8 8 0 0 1 0 12" /></svg>
            )}
          </button>
          <button
            type="button"
            className={`${secondaryControlClass} text-xs font-extrabold tabular-nums`}
            onClick={increasePlaybackRate}
            aria-label={`سرعت پخش ${playbackRate} برابر؛ برای افزایش کلیک کنید`}
            title="افزایش سرعت پخش"
          >
            {fmt.decimal(playbackRate, 2)}×
          </button>
          <a
            className={secondaryControlClass}
            href={src}
            download={`${downloadName}.wav`}
            aria-label="دانلود فایل صوتی"
            title="دانلود فایل صوتی"
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" aria-hidden="true"><path d="M12 3v12m0 0 5-5m-5 5-5-5M4 20h16" /></svg>
          </a>
        </div>
  );

  return (
    <div className={compact ? compactPlayerClass : "border border-[color:var(--line)] bg-canvas/70 px-4 py-3 shadow-sm sm:px-5"} dir="rtl">
      <audio
        ref={audioRef}
        src={src}
        className="hidden"
        preload="metadata"
        aria-label={title}
        onLoadStart={() => setMediaLoading(true)}
        onWaiting={() => setMediaLoading(true)}
        onCanPlay={() => setMediaLoading(false)}
        onPlaying={() => setMediaLoading(false)}
        onDurationChange={(event) => setDuration(Number.isFinite(event.currentTarget.duration) ? event.currentTarget.duration : 0)}
        onTimeUpdate={(event) => {
          const seconds = Number.isFinite(event.currentTarget.currentTime) ? event.currentTarget.currentTime : 0;
          setCurrentTime(seconds);
          onTimeChange?.(seconds);
        }}
        onPlay={() => { setPlaying(true); onPlayingChange?.(true); }}
        onPause={() => {
          setPlaying(false);
          if (compact && duration > 0) setMediaLoading(false);
          onPlayingChange?.(false);
        }}
        onEnded={() => {
          setPlaying(false);
          onPlayingChange?.(false);
          onEnded?.();
        }}
        onError={() => { setMediaLoading(false); onError(); }}
      />
      <div className={`flex items-center justify-between gap-3 ${compact ? "col-start-3 row-start-1" : "mb-3"}`}>
        {!compact && <div>
          <p className="text-sm font-extrabold text-ink">{title}</p>
          <p className="mt-0.5 text-[11px] text-[var(--color-neutral)]">برای جابه‌جایی روی موج کلیک کنید</p>
        </div>}
        {compactLoading ? <Skeleton className="h-3 w-16" /> : <span className="shrink-0 text-xs font-medium tabular-nums text-[var(--color-neutral)]">
          {formatTime(currentTime)} / {formatTime(duration)}
        </span>}
      </div>

      {compactLoading ? <CompactWaveformSkeleton /> : <button
        type="button"
        className={`group relative flex ${compact ? "col-start-2 row-start-1 h-9 min-w-0 gap-px" : "h-16 gap-[3px] border-y border-[color:var(--line)] bg-[rgb(var(--color-canvas-rgb)/0.6)]"} w-full items-center overflow-hidden px-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]`}
        onClick={seek}
        onKeyDown={(event) => {
          const audio = audioRef.current;
          if (!audio || !duration || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
          event.preventDefault();
          if (event.key === "Home") audio.currentTime = 0;
          else if (event.key === "End") audio.currentTime = duration;
          else audio.currentTime = Math.min(duration, Math.max(0, audio.currentTime + (event.key === "ArrowRight" ? 5 : -5)));
        }}
        aria-label={waveformLabel}
        title={peaks ? "موج صدا" : "موج نمایشی؛ برای جابه‌جایی در صدا کلیک کنید"}
        dir="ltr"
      >
        <span className="pointer-events-none absolute inset-x-2 top-1/2 h-px bg-[rgb(var(--color-accent-rgb)/0.6)]" aria-hidden="true" />
        {(peaks ?? EMPTY_WAVEFORM).map((peak, index) => (
          <span
            key={index}
            className={`audio-wave-bar relative min-w-[1px] flex-1 transition-all duration-150 ${index < activeBars ? "bg-[var(--color-primary)]" : "bg-[var(--color-accent)] group-hover:bg-[var(--color-neutral)]"}`}
            style={{ height: `${Math.max(compact ? 3 : 6, Math.round(peak * (compact ? 26 : 52)))}px`, opacity: index < activeBars ? 1 : 0.72 }}
            aria-hidden="true"
          />
        ))}
        <span
          className="pointer-events-none absolute inset-y-1 w-0.5 bg-[var(--color-primary)] shadow-[0_0_0_3px_rgb(var(--color-primary-rgb)/0.12)]"
          style={{ left: `calc(${progress * 100}% - 1px)` }}
          aria-hidden="true"
        />
      </button>}
      <div className={`${compact ? "contents" : "mt-2 flex flex-wrap items-center justify-between gap-2"}`} dir="rtl">
        <div className={compact ? "col-start-1 row-start-1" : "flex items-center gap-2"}>
          <button
            type="button"
            className={`audio-play-loading flex ${compact ? "h-9 w-9" : "h-11 w-11"} shrink-0 items-center justify-center border border-[var(--color-primary)] bg-[var(--color-primary)] text-white transition hover:bg-[#3f5f3d] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]`}
            onClick={togglePlayback}
            aria-busy={playerLoading}
            aria-label={compactLoading && playing ? "توقف پخش" : playerLoading ? "در حال آماده‌سازی صدا" : playing ? "توقف پخش" : "پخش فایل صوتی"}
          >
            {playerLoading ? <ProcessingIndicator label="در حال آماده‌سازی صدا" /> : playing ? (
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 5h4v14H6zM14 5h4v14h-4z" /></svg>
            ) : (
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="m8 5 11 7-11 7V5Z" /></svg>
            )}
          </button>
          {!compact && <span className="text-xs font-medium text-[var(--color-neutral)]">{playing ? "در حال پخش" : "آماده پخش"}</span>}
        </div>

        {compactLoading ? <CompactMenuSkeleton /> : compact ? (
          <details className="relative col-start-4 row-start-1">
            <summary className="flex h-9 w-9 cursor-pointer list-none items-center justify-center text-[var(--color-neutral)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-primary)]" aria-label="گزینه‌های پخش" title="گزینه‌های پخش">
              <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden="true"><circle cx="12" cy="5" r="1.7" /><circle cx="12" cy="12" r="1.7" /><circle cx="12" cy="19" r="1.7" /></svg>
            </summary>
            <div className="absolute bottom-full end-0 z-20 mb-1 flex items-center border border-[color:var(--line)] bg-canvas p-1 shadow-lg">{secondaryControls}</div>
          </details>
        ) : secondaryControls}
      </div>
    </div>
  );
}
