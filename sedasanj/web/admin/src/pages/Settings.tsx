import SiteScriptsSettings from "../components/SiteScriptsSettings";
import TwoFactorSettings from "../components/TwoFactorSettings";
import QuickDemoSettings from "../components/QuickDemoSettings";
import SiteContactSettings from "../components/SiteContactSettings";
import SmsTemplateSettings from "../components/SmsTemplateSettings";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import ThemeSwitch from "@cbi/web-shared/components/ThemeSwitch";
import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { fmt, request } from "../api";
import { ErrorBox, Loading } from "../components/Widgets";
import type { AssistantKnowledgeStatus, ChainStep, PlatformSettings, ProviderModel, RouteCheckResult } from "../types";

const LLM_KINDS = new Set(["llm", "language", "chat", "text"]);
const KIND_LABELS: Record<string, string> = {
  asr: "پیاده‌سازی صوت",
  llm: "مدل زبانی",
  decision: "تصمیم‌گیری",
  embedding: "Embedding",
};
const ASSISTANT_TOOLS: Array<[string, string]> = [
  ["get_current_time", "تاریخ و زمان فعلی"],
  ["search_calls", "جست‌وجوی تماس‌ها"],
  ["get_call_details", "جزئیات تماس"],
  ["search_transcripts", "جست‌وجوی متن مکالمات"],
  ["search_knowledge", "جست‌وجوی دانش سازمانی"],
  ["get_call_analysis", "تحلیل تماس"],
  ["get_call_analytics", "آمار تماس‌ها"],
  ["get_operator_performance", "عملکرد اپراتورها"],
  ["visualize_statistics", "نمودارهای آماری"],
  ["export_data", "خروجی گرفتن داده‌ها"],
];
// AISERVICE architectures that can decode Silero-VAD speech spans.
const SILERO_ARCHITECTURES = new Set(["nemoCtc", "transducer", "fasterWhisper"]);

type SettingsTab = "connection" | "models" | "assistant" | "audio" | "correction" | "prompts" | "security" | "quick-demo" | "sms-templates" | "site-contact";
const SETTINGS_TABS: Array<{ id: SettingsTab; label: string }> = [
  { id: "connection", label: "اتصال سرویس‌ها" },
  { id: "models", label: "مدل‌ها و مسیرها" },
  { id: "assistant", label: "ابزارهای دستیار" },
  { id: "audio", label: "پردازش صوت" },
  { id: "correction", label: "تصحیح متن" },
  { id: "prompts", label: "پرامپت‌ها" },
  { id: "security", label: "امنیت" },
  { id: "quick-demo", label: "تست سریع و پیامک" },
  { id: "sms-templates", label: "قالب‌های پیامک" },
  { id: "site-contact", label: "تنظیمات سایت" },
];
function normalizeApiKey(value: string): string {
  let secret = value.trim();
  if (/^bearer\s+/i.test(secret)) {
    secret = secret.replace(/^bearer\s+/i, "").trim();
  }
  if (
    secret.length >= 2 &&
    ((secret.startsWith('"') && secret.endsWith('"')) ||
      (secret.startsWith("'") && secret.endsWith("'")))
  ) {
    secret = secret.slice(1, -1).trim();
  }
  return secret;
}

function modelOptionLabel(model: ProviderModel): string {
  const bits = [model.display_name || model.id];
  if (model.recommended) bits.push("پیشنهادی");
  if (model.available === false) bits.push("نصب‌نشده");
  else if (model.status && model.status !== "ready") bits.push(model.status);
  return bits.join(" — ");
}

const CUSTOM_MODEL_OPTION = "__custom__";

function ModelSelect({
  id,
  label,
  value,
  models,
  onChange,
  required = false,
  sourceLabel = "AISERVICE",
}: {
  id: string;
  label: string;
  value: string;
  models: ProviderModel[];
  onChange: (value: string) => void;
  required?: boolean;
  sourceLabel?: string;
}) {
  const [customMode, setCustomMode] = useState(false);
  const selected = models.find((model) => model.id === value);
  const custom = Boolean(value) && !selected;
  const invalid = custom && /\s/.test(value);
  return (
    <div>
      <label className="label" htmlFor={id}>{label}</label>
      {customMode ? (
        <div className="flex items-center gap-2">
          <input
            id={id}
            className="input"
            dir="ltr"
            value={value}
            maxLength={200}
            placeholder="شناسه مدل (model-id)"
            onChange={(event) => onChange(event.target.value.trim())}
            required={required}
          />
          <button type="button" className="btn-ghost shrink-0" onClick={() => setCustomMode(false)}>
            انتخاب از فهرست
          </button>
        </div>
      ) : (
        <select
          id={id}
          className="input"
          dir="ltr"
          value={value}
          onChange={(event) => {
            const next = event.target.value;
            if (next === CUSTOM_MODEL_OPTION) {
              setCustomMode(true);
              return;
            }
            onChange(next);
          }}
          required={required}
        >
          <option value="">انتخاب مدل از {sourceLabel}</option>
          {custom ? <option value={value}>مدل سفارشی: {value}</option> : null}
          <option value={CUSTOM_MODEL_OPTION}>مدل سفارشی… (شناسه دستی)</option>
          {models.map((model) => (
            <option key={`${model.kind}:${model.id}`} value={model.id}>
              {modelOptionLabel(model)}
            </option>
          ))}
        </select>
      )}
      {invalid ? (
        <p className="mt-1 text-xs font-medium text-rose-700">
          شناسه مدل سفارشی نباید فاصله داشته باشد.
        </p>
      ) : custom ? (
        <p className="mt-1 text-xs font-medium text-amber-700">
          مدل سفارشی در کاتالوگ {sourceLabel} نیست؛ پس از ذخیره با «بررسی مسیر» صحت آن را بسنجید.
        </p>
      ) : selected?.available === false ? (
        <p className="mt-1 text-xs font-medium text-amber-700">
          این مدل در {sourceLabel} آماده نیست؛ ابتدا در {sourceLabel} آن را نصب یا فعال کنید.
        </p>
      ) : selected?.description ? (
        <p className="mt-1 text-xs leading-5 text-slate-500">{selected.description}</p>
      ) : null}
    </div>
  );
}

function ModelPriorityList({
  id,
  label,
  value,
  models,
  onChange,
  min = 1,
  max = 5,
}: {
  id: string;
  label: string;
  value: string[];
  min?: number;
  max?: number;
  models: ProviderModel[];
  onChange: (value: string[]) => void;
}) {
  const [customId, setCustomId] = useState("");
  const available = models.filter((model) => !value.includes(model.id));
  const customInvalid = Boolean(customId) && /\s/.test(customId);
  function move(index: number, offset: number) {
    const target = index + offset;
    if (target < 0 || target >= value.length) return;
    const next = [...value];
    [next[index], next[target]] = [next[target], next[index]];
    onChange(next);
  }
  function addCustom() {
    const modelId = customId.trim();
    if (!modelId || customInvalid || value.includes(modelId) || value.length >= max) return;
    onChange([...value, modelId]);
    setCustomId("");
  }
  return (
    <div className="space-y-2">
      <label className="label" htmlFor={id}>{label}</label>
      <ol className="space-y-2">
        {value.map((modelId, index) => (
          <li key={modelId} className="flex items-center gap-2 border border-slate-200 bg-canvas p-2">
            <span className="w-6 text-center text-xs text-slate-500">{fmt.int(index + 1)}</span>
            <span className="min-w-0 flex-1 truncate text-sm" dir="ltr">{modelId}</span>
            <button type="button" className="btn-ghost px-2" disabled={index === 0} onClick={() => move(index, -1)} aria-label="انتقال به بالا">↑</button>
            <button type="button" className="btn-ghost px-2" disabled={index === value.length - 1} onClick={() => move(index, 1)} aria-label="انتقال به پایین">↓</button>
            <button type="button" className="btn-ghost px-2 text-rose-700" disabled={value.length <= min} onClick={() => onChange(value.filter((item) => item !== modelId))}>حذف</button>
          </li>
        ))}
      </ol>
      <select id={id} className="input" value="" disabled={value.length >= max} onChange={(event) => event.target.value && onChange([...value, event.target.value])}>
        <option value="">افزودن مدل fallback</option>
        {available.map((model) => <option key={model.id} value={model.id}>{modelOptionLabel(model)}</option>)}
      </select>
      <div className="flex items-center gap-2">
        <input
          className="input"
          dir="ltr"
          value={customId}
          maxLength={200}
          placeholder="شناسه مدل سفارشی (model-id)"
          onChange={(event) => setCustomId(event.target.value.trim())}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              addCustom();
            }
          }}
        />
        <button type="button" className="btn-ghost shrink-0" disabled={value.length >= max || !customId || customInvalid || value.includes(customId)} onClick={addCustom}>
          افزودن مدل سفارشی
        </button>
      </div>
      {customInvalid ? (
        <p className="text-xs font-medium text-rose-700">شناسه مدل سفارشی نباید فاصله داشته باشد.</p>
      ) : null}
    </div>
  );
}

function isBifrostProvider(provider: string): boolean {
  return provider === "bifrost_direct";
}

function isDirectProvider(provider: string): boolean {
  return provider === "ninerouter_direct" || isBifrostProvider(provider);
}

function directValue(provider: string, bifrostValue: string, nineRouterValue: string, localValue: string): string {
  if (isBifrostProvider(provider)) return bifrostValue;
  return provider === "ninerouter_direct" ? nineRouterValue : localValue;
}

function directModels(provider: string, bifrostList: ProviderModel[], nineRouterList: ProviderModel[], localList: ProviderModel[]): ProviderModel[] {
  if (isBifrostProvider(provider)) return bifrostList;
  return provider === "ninerouter_direct" ? nineRouterList : localList;
}

function directLabel(provider: string): string {
  if (isBifrostProvider(provider)) return "Bifrost";
  return provider === "ninerouter_direct" ? "9Router" : "AISERVICE";
}

function directPatch(provider: string, bifrostKey: string, nineRouterKey: string, localKey: string, value: string): Partial<PlatformSettings> {
  const key = isBifrostProvider(provider) ? bifrostKey : provider === "ninerouter_direct" ? nineRouterKey : localKey;
  return { [key]: value } as Partial<PlatformSettings>;
}

const routeCheckLabels: Record<string, string> = {
  asr: "تبدیل صوت",
  analysis: "تحلیل مکالمات",
  assistant: "دستیار سازمانی",
  correction: "تصحیح متن",
  coach: "مربی",
  meeting: "صورت‌جلسه",
  decision: "تصمیم‌گیری",
  embedding: "Embedding",
  diarization: "تشخیص گویندگان",
};

// The three provider destinations every model-backed capability can run on.
const PROVIDER_OPTIONS: Array<[PlatformSettings["analysis_provider"], string]> = [
  ["aiservice", "AISERVICE"],
  ["ninerouter_direct", "9Router مستقیم"],
  ["bifrost_direct", "Bifrost مستقیم"],
];

// Capabilities that support a primary provider plus fallbacks (embedding is excluded:
// vectors from two models are not comparable).
const CAPABILITY_LINKS = [
  ["asr", "تبدیل صوت"], ["diarization", "تشخیص گویندگان"],
  ["analysis", "تحلیل مکالمات"], ["assistant", "دستیار سازمانی"],
  ["coach", "مربی ارتباط با مشتری"], ["meeting", "صورت‌جلسه"],
  ["decision", "تصمیم‌گیری"], ["embedding", "Embedding"],
  ["sentiment", "تحلیل لحن"], ["capacity", "ظرفیت و محدودیت‌ها"],
] as const;

const CHAIN_CAPABILITIES = ["asr", "analysis"] as const;
type ChainCapability = (typeof CHAIN_CAPABILITIES)[number];

// ASR stores its provider under a different key than the chat capabilities.
const providerKeyFor = (capability: ChainCapability): keyof PlatformSettings =>
  capability === "asr" ? "asr_ai_provider" : (`${capability}_provider` as keyof PlatformSettings);

const CHAIN_PROVIDERS: Array<[ChainStep["provider"], string]> = [
  ["aiservice", "AISERVICE"],
  ["ninerouter_direct", "9Router مستقیم"],
  ["bifrost_direct", "Bifrost مستقیم"],
];

function parseChain(raw: string | undefined): ChainStep[] {
  if (!raw) return [];
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed
      .flatMap((item) => {
        if (!item || typeof item !== "object") return [];
        const step = item as Partial<ChainStep>;
        if (!step.provider) return [];
        return [{ provider: step.provider, model: String(step.model ?? "") }];
      })
      .slice(0, 3);
  } catch {
    return [];
  }
}

export default function Settings() {
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedTab = searchParams.get("tab");
  const activeTab: SettingsTab = SETTINGS_TABS.some((tab) => tab.id === requestedTab)
    ? requestedTab as SettingsTab
    : "connection";
  const [settings, setSettings] = useState<PlatformSettings | null>(null);
  const [savedSettings, setSavedSettings] = useState<PlatformSettings | null>(null);
  const [saving, setSaving] = useState(false);
  const [models, setModels] = useState<ProviderModel[]>([]);
  const [modelsError, setModelsError] = useState<string | null>(null);
  const [apiKeyDraft, setApiKeyDraft] = useState("");
  const [nineRouterKeyDraft, setNineRouterKeyDraft] = useState("");
  const [nineRouterModels, setNineRouterModels] = useState<ProviderModel[]>([]);
  const [bifrostKeyDraft, setBifrostKeyDraft] = useState("");
  const [bifrostModels, setBifrostModels] = useState<ProviderModel[]>([]);
  const [testingBifrost, setTestingBifrost] = useState(false);
  const [testingNineRouter, setTestingNineRouter] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loadingModels, setLoadingModels] = useState(false);
  const [testingCorrection, setTestingCorrection] = useState(false);
  const [knowledge, setKnowledge] = useState<AssistantKnowledgeStatus | null>(null);
  const [routeCheck, setRouteCheck] = useState<RouteCheckResult | null>(null);
  const [chains, setChains] = useState<Partial<Record<ChainCapability, ChainStep[]>>>({});
  const [checkingRoutes, setCheckingRoutes] = useState(false);
  const [retryingKnowledge, setRetryingKnowledge] = useState(false);

  async function loadKnowledge() {
    try {
      setKnowledge(await request<AssistantKnowledgeStatus>("/v1/admin/assistant/knowledge-status"));
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function checkRoutes() {
    setCheckingRoutes(true);
    setError(null);
    try {
      setRouteCheck(await request<RouteCheckResult>("/v1/admin/route-check", { method: "POST" }));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setCheckingRoutes(false);
    }
  }

  async function loadModels() {
    setLoadingModels(true);
    setModelsError(null);
    try {
      setModels(await request<ProviderModel[]>("/v1/admin/models"));
    } catch (err) {
      setModels([]);
      setModelsError((err as Error).message);
    } finally {
      setLoadingModels(false);
    }
  }

  function connectionDraft() {
    return {
      ninerouter_base_url: settings?.ninerouter_base_url,
      ninerouter_connect_timeout_seconds: settings?.ninerouter_connect_timeout_seconds,
      ninerouter_read_timeout_seconds: settings?.ninerouter_read_timeout_seconds,
      ...(nineRouterKeyDraft.trim() ? { ninerouter_api_key: normalizeApiKey(nineRouterKeyDraft) } : {}),
    };
  }

  async function loadNineRouterModels(useDraft = true) {
    setLoadingModels(true);
    setModelsError(null);
    try {
      const kinds = ["chat", "stt", "embedding"];
      const results = await Promise.allSettled(kinds.map((kind) =>
        request<ProviderModel[]>(`/v1/admin/ninerouter/models?kind=${kind}`, useDraft
          ? { method: "POST", body: connectionDraft() } : undefined),
      ));
      setNineRouterModels(results.flatMap((result) => result.status === "fulfilled" ? result.value : []));
      const failures = results.flatMap((result, index) => result.status === "rejected"
        ? [`${kinds[index]}: ${(result.reason as Error).message}`] : []);
      if (failures.length) setModelsError(failures.join("؛ "));
    } finally {
      setLoadingModels(false);
    }
  }

  async function testNineRouter() {
    setTestingNineRouter(true);
    setError(null);
    try {
      await request("/v1/admin/ninerouter/test", { method: "POST", body: connectionDraft() });
      setNotice("اتصال مستقیم 9Router با موفقیت بررسی شد.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setTestingNineRouter(false);
    }
  }

  function bifrostDraft() {
    return {
      bifrost_base_url: settings?.bifrost_base_url,
      bifrost_connect_timeout_seconds: settings?.bifrost_connect_timeout_seconds,
      bifrost_read_timeout_seconds: settings?.bifrost_read_timeout_seconds,
      ...(bifrostKeyDraft.trim() ? { bifrost_api_key: normalizeApiKey(bifrostKeyDraft) } : {}),
    };
  }

  async function loadBifrostModels(useDraft = true) {
    setLoadingModels(true);
    setModelsError(null);
    try {
      const kinds = ["chat", "stt", "embedding"];
      const results = await Promise.allSettled(kinds.map((kind) =>
        request<ProviderModel[]>(`/v1/admin/bifrost/models?kind=${kind}`, useDraft
          ? { method: "POST", body: bifrostDraft() } : undefined),
      ));
      setBifrostModels(results.flatMap((result) => result.status === "fulfilled" ? result.value : []));
      const failures = results.flatMap((result, index) => result.status === "rejected"
        ? [`bifrost ${kinds[index]}: ${(result.reason as Error).message}`] : []);
      if (failures.length) setModelsError(failures.join("؛ "));
    } finally {
      setLoadingModels(false);
    }
  }

  async function testBifrost() {
    setTestingBifrost(true);
    setError(null);
    try {
      await request("/v1/admin/bifrost/test", { method: "POST", body: bifrostDraft() });
      setNotice("اتصال Bifrost با موفقیت بررسی شد.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setTestingBifrost(false);
    }
  }

  useEffect(() => {
    request<PlatformSettings>("/v1/admin/settings")
      .then((data) => {
        setSettings(data);
        setSavedSettings(data);
        if (data.api_key_configured) {
          void loadModels();
        }
        if (data.ninerouter_api_key_configured) void loadNineRouterModels(false);
        if (data.bifrost_api_key_configured) void loadBifrostModels(false);
      })
      .catch((err) => setError(err.message));
  }, []);
  useEffect(() => { if (activeTab === "assistant") void loadKnowledge(); }, [activeTab]);
  useEffect(() => {
    const capability = searchParams.get("capability");
    if (activeTab === "models" && CAPABILITY_LINKS.some(([id]) => id === capability)) {
      document.getElementById(`capability-${capability}`)?.scrollIntoView({ block: "start" });
    }
  }, [activeTab, searchParams]);

  const asrModels = useMemo(
    () => models.filter((model) => model.kind === "asr"),
    [models],
  );
  const llmModels = useMemo(
    () => models.filter((model) => LLM_KINDS.has(model.kind)),
    [models],
  );
  const decisionModels = useMemo(
    () => models.filter((model) => model.kind === "decision"),
    [models],
  );
  const embeddingModels = useMemo(
    () => models.filter((model) => model.kind === "embedding"),
    [models],
  );
  // AISERVICE ships the diarization bundle as its own catalogue kind. Older builds reported
  // it as "llm", so anything whose id names diarization is accepted too.
  const diarizationModels = useMemo(
    () =>
      models.filter(
        (model) => model.kind === "diarization" || /diariz|speaker/i.test(model.id),
      ),
    [models],
  );
  // Voice-sentiment models are usually absent from the AISERVICE catalogue (they load from
  // the HF hub), so the picker relies on the custom-model entry as well.
  const emotionModels = useMemo(
    () => models.filter((model) => model.kind === "emotion" || /emotion2vec/i.test(model.id)),
    [models],
  );
  // Silero-VAD spans can be decoded by sherpa (Shenava) and faster-whisper models only.
  const sileroAsrModels = useMemo(
    () => asrModels.filter((model) => model.architecture !== null && SILERO_ARCHITECTURES.has(model.architecture)),
    [asrModels],
  );
  const nineRouterAsrModels = useMemo(() => nineRouterModels.filter((model) => model.kind === "asr"), [nineRouterModels]);
  const bifrostAsrModels = useMemo(() => bifrostModels.filter((model) => model.kind === "asr"), [bifrostModels]);
  const bifrostEmbeddingModels = useMemo(() => bifrostModels.filter((model) => model.kind === "embedding"), [bifrostModels]);
  const nineRouterLlmModels = useMemo(() => nineRouterModels.filter((model) => LLM_KINDS.has(model.kind)), [nineRouterModels]);
  const bifrostLlmModels = useMemo(() => bifrostModels.filter((model) => LLM_KINDS.has(model.kind)), [bifrostModels]);
  const nineRouterEmbeddingModels = useMemo(() => nineRouterModels.filter((model) => model.kind === "embedding"), [nineRouterModels]);
  const modelCounts = useMemo(
    () => models.reduce<Record<string, number>>((result, model) => {
      result[model.kind] = (result[model.kind] || 0) + 1;
      return result;
    }, {}),
    [models],
  );
  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!settings) return;
    setError(null);
    setNotice(null);
    if (saving) return;
    // Hidden tab fields must not block the active tab's submission.
    const invalidField = Array.from(event.currentTarget.elements).find((element) =>
      (element instanceof HTMLInputElement || element instanceof HTMLSelectElement || element instanceof HTMLTextAreaElement)
      && element.getClientRects().length > 0 && !element.checkValidity(),
    ) as HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement | undefined;
    if (invalidField) {
      setError(invalidField.validationMessage || "مقدار واردشده معتبر نیست.");
      invalidField.focus();
      return;
    }
    try {
      setSaving(true);
      const body: Record<string, unknown> = {};
      if (activeTab === "connection") {
        body.voicesanj_base_url = settings.voicesanj_base_url;
        if (settings.api_key_configured || apiKeyDraft.trim()) {
          body.llm_provider = settings.llm_provider;
          body.asr_provider = settings.asr_provider;
        }
        if (apiKeyDraft.trim()) {
          body.api_key = normalizeApiKey(apiKeyDraft);
        }
        body.ninerouter_base_url = settings.ninerouter_base_url;
        body.ninerouter_connect_timeout_seconds = settings.ninerouter_connect_timeout_seconds;
        body.ninerouter_read_timeout_seconds = settings.ninerouter_read_timeout_seconds;
        if (nineRouterKeyDraft.trim()) body.ninerouter_api_key = normalizeApiKey(nineRouterKeyDraft);
        body.bifrost_base_url = settings.bifrost_base_url;
        body.bifrost_connect_timeout_seconds = settings.bifrost_connect_timeout_seconds;
        body.bifrost_read_timeout_seconds = settings.bifrost_read_timeout_seconds;
        if (bifrostKeyDraft.trim()) body.bifrost_api_key = normalizeApiKey(bifrostKeyDraft);
      } else if (activeTab === "models") {
        Object.assign(body, {
          asr_model: settings.asr_model,
          call_asr_mode: settings.call_asr_mode,
          call_asr_profile: settings.call_asr_profile,
          call_asr_telephony_threshold: settings.call_asr_telephony_threshold,
          call_asr_fallback_models: settings.call_asr_fallback_models,
          call_asr_model: settings.call_asr_model,
          llm_model: settings.llm_model,
          chat_model: settings.chat_model,
          decision_model: settings.decision_model,
          decision_fallback_model: settings.decision_fallback_model,
          decision_confidence_threshold: settings.decision_confidence_threshold,
          chat_route: settings.chat_route,
          coach_route: settings.coach_route,
          coach_enabled: settings.coach_enabled,
          coach_provider: settings.coach_provider,
          coach_model: settings.coach_model,
          coach_history_limit: settings.coach_history_limit,
          coach_min_duration_seconds: settings.coach_min_duration_seconds,
          ninerouter_coach_model: settings.ninerouter_coach_model,
          ninerouter_direct_coach_prompt: settings.ninerouter_direct_coach_prompt,
          bifrost_coach_model: settings.bifrost_coach_model,
          meeting_route: settings.meeting_route,
          jalase_standalone_enabled: settings.jalase_standalone_enabled,
          jalase_tokens_per_hour: settings.jalase_tokens_per_hour,
          jalase_reward_cap_percent: settings.jalase_reward_cap_percent,
          jalase_invite_tokens: settings.jalase_invite_tokens,
          meeting_provider: settings.meeting_provider,
          meeting_model: settings.meeting_model,
          meeting_block_chars: settings.meeting_block_chars,
          ninerouter_meeting_model: settings.ninerouter_meeting_model,
          ninerouter_direct_meeting_prompt: settings.ninerouter_direct_meeting_prompt,
          bifrost_meeting_model: settings.bifrost_meeting_model,
          asr_ai_provider: settings.asr_ai_provider,
          analysis_provider: settings.analysis_provider,
          assistant_provider: settings.assistant_provider,
          decision_provider: settings.decision_provider,
          embedding_provider: settings.embedding_provider,
          ninerouter_asr_model: settings.ninerouter_asr_model,
          ninerouter_analysis_model: settings.ninerouter_analysis_model,
          ninerouter_assistant_model: settings.ninerouter_assistant_model,
          ninerouter_decision_model: settings.ninerouter_decision_model,
          ninerouter_embedding_model: settings.ninerouter_embedding_model,
          ninerouter_direct_asr_prompt: settings.ninerouter_direct_asr_prompt,
          ninerouter_direct_analysis_prompt: settings.ninerouter_direct_analysis_prompt,
          ninerouter_direct_assistant_prompt: settings.ninerouter_direct_assistant_prompt,
          ninerouter_direct_decision_prompt: settings.ninerouter_direct_decision_prompt,
          bifrost_asr_model: settings.bifrost_asr_model,
          bifrost_analysis_model: settings.bifrost_analysis_model,
          bifrost_assistant_model: settings.bifrost_assistant_model,
          bifrost_decision_model: settings.bifrost_decision_model,
          bifrost_embedding_model: settings.bifrost_embedding_model,
          diarization_provider: settings.diarization_provider,
          diarization_model: settings.diarization_model,
          ninerouter_diarization_model: settings.ninerouter_diarization_model,
          bifrost_diarization_model: settings.bifrost_diarization_model,
          llm_max_tokens: settings.llm_max_tokens,
          analysis_concurrency: settings.analysis_concurrency,
          voice_sentiment_enabled: settings.voice_sentiment_enabled,
          voice_sentiment_model: settings.voice_sentiment_model,
          voice_sentiment_timeout_seconds: settings.voice_sentiment_timeout_seconds,
          voice_sentiment_max_concurrent_jobs: settings.voice_sentiment_max_concurrent_jobs,
        });
        if (settings.embedding_model.trim()) {
          body.embedding_model = settings.embedding_model;
        }
        for (const capability of CHAIN_CAPABILITIES) {
          body[`${capability}_chain`] = chains[capability] ?? parseChain(settings[`${capability}_chain`]);
        }
      } else if (activeTab === "audio") {
        Object.assign(body, {
          audio_preprocessing_enabled: settings.audio_preprocessing_enabled,
          audio_denoiser_model: settings.audio_denoiser_model,
          audio_enhancement_model: settings.audio_enhancement_model,
          audio_target_loudness_lufs: settings.audio_target_loudness_lufs,
          audio_max_gain_db: settings.audio_max_gain_db,
          mono_diarization_enabled: settings.mono_diarization_enabled,
          diarization_model: settings.diarization_model,
          turn_min_seconds: settings.turn_min_seconds,
          turn_padding_seconds: settings.turn_padding_seconds,
          turn_merge_gap_ms: settings.turn_merge_gap_ms,
        });
      } else if (activeTab === "assistant") {
        Object.assign(body, {
          assistant_tool_mode: settings.assistant_tool_mode,
          assistant_max_tool_calls: settings.assistant_max_tool_calls,
          assistant_max_discovery_rounds: settings.assistant_max_discovery_rounds,
          assistant_export_ttl_minutes: settings.assistant_export_ttl_minutes,
          assistant_parallel_tools: settings.assistant_parallel_tools,
          assistant_enabled_tools: settings.assistant_enabled_tools,
        });
      } else if (activeTab === "correction") {
        Object.assign(body, {
          correction_prompt: settings.correction_prompt,
          correction_enabled: settings.correction_enabled,
          correction_mode: settings.correction_mode,
          correction_audio_models: settings.correction_audio_models,
          correction_text_models: settings.correction_text_models,
          correction_strictness: settings.correction_strictness,
          correction_max_uncertain_ratio: settings.correction_max_uncertain_ratio,
          correction_timeout_seconds: settings.correction_timeout_seconds,
          correction_max_retries: settings.correction_max_retries,
          correction_failure_policy: settings.correction_failure_policy,
          correction_provider: settings.correction_provider,
          ninerouter_correction_models: settings.ninerouter_correction_models,
          bifrost_correction_models: settings.bifrost_correction_models,
          ninerouter_direct_correction_prompt: settings.ninerouter_direct_correction_prompt,
        });
      } else if (activeTab === "prompts") {
        body.prompt_version = settings.prompt_version;
        body.extract_prompt = settings.extract_prompt;
        body.correction_prompt = settings.correction_prompt;
        body.assistant_instructions = settings.assistant_instructions;
        body.public_assistant_instructions = settings.public_assistant_instructions;
        body.coach_prompt = settings.coach_prompt;
        body.meeting_prompt = settings.meeting_prompt;
      }
      // Persist only this tab's changed fields, including explicit blank values.
      for (const key of Object.keys(body)) {
        if (savedSettings && JSON.stringify(body[key]) === JSON.stringify(savedSettings[key as keyof PlatformSettings])) {
          delete body[key];
        }
      }
      const saved = await request<PlatformSettings>("/v1/admin/settings", {
        method: "PATCH",
        body,
      });
      const baseline = savedSettings;
      setSavedSettings(saved);
      setSettings((current) => {
        if (!current || !baseline) return saved;
        const next = { ...saved };
        for (const key of Object.keys(current) as Array<keyof PlatformSettings>) {
          if (!(key in body) && JSON.stringify(current[key]) !== JSON.stringify(baseline[key])) {
            Object.assign(next, { [key]: current[key] });
          }
        }
        return next;
      });
      if (activeTab === "connection") {
        setApiKeyDraft("");
        setNineRouterKeyDraft("");
      }
      setNotice("ذخیره شد.");
      if (
        saved.api_key_configured &&
        (activeTab === "connection" || activeTab === "models")
      ) {
        void loadModels();
      }
      if (saved.ninerouter_api_key_configured && (activeTab === "connection" || activeTab === "models")) {
        void loadNineRouterModels(false);
      }
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  async function testCorrection() {
    setTestingCorrection(true);
    setError(null);
    setNotice(null);
    try {
      const result = await request<{ status: string; stages: Array<{ stage: string; status: string }> }>("/v1/admin/settings/test-correction", { method: "POST" });
      const stages = result.stages.map((item) => `${item.stage}: ${item.status}`).join("، ");
      setNotice(`نتیجه آزمایش مسیر: ${result.status} — ${stages}`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setTestingCorrection(false);
    }
  }

  async function retryKnowledge() {
    setRetryingKnowledge(true);
    setError(null);
    try {
      const result = await request<{ processed: number }>("/v1/admin/assistant/knowledge-retry", { method: "POST", body: { failed_only: true } });
      setNotice(`${fmt.int(result.processed)} رکورد دوباره پردازش شد.`);
      await loadKnowledge();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setRetryingKnowledge(false);
    }
  }

  if (!settings) return error ? <ErrorBox message={error} /> : <Loading />;

  return (
    <div className="max-w-6xl space-y-5">
      <div className="card flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-bold text-slate-900">ظاهر برنامه</h2>
          <p className="mt-1 text-sm text-slate-500">روشن، تاریک یا پیروی از تنظیمات مرورگر؛ فقط برای همین دستگاه.</p>
        </div>
        <ThemeSwitch />
      </div>
      <div className="card space-y-4">
        <div>
          <h1 className="text-lg font-bold text-slate-900">تنظیمات سامانه</h1>
          <p className="mt-1 text-sm text-slate-500">اتصال، مدل‌ها، پردازش و امنیت را از بخش مربوط مدیریت کنید.</p>
        </div>
        <div className="flex gap-1 overflow-x-auto border-b border-slate-200" role="tablist" aria-label="بخش‌های تنظیمات">
          {SETTINGS_TABS.map((tab) => (
            <button
              key={tab.id}
              id={`settings-tab-${tab.id}`}
              type="button"
              role="tab"
              aria-selected={activeTab === tab.id}
              aria-controls={`settings-panel-${tab.id}`}
              className={`shrink-0 border-b-2 px-4 py-3 text-sm font-medium transition-colors ${
                activeTab === tab.id
                  ? "border-[var(--primary)] text-[var(--primary)]"
                  : "border-transparent text-slate-500 hover:text-slate-900"
              }`}
              onClick={() => {
                const next = new URLSearchParams(searchParams);
                next.set("tab", tab.id);
                setSearchParams(next, { replace: true });
                setError(null);
                setNotice(null);
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {activeTab === "security" ? (
        <div id="settings-panel-security" role="tabpanel" aria-labelledby="settings-tab-security">
          <TwoFactorSettings />
        </div>
      ) : null}
    {activeTab === "quick-demo" ? <QuickDemoSettings /> : null}
    {activeTab === "sms-templates" ? <SmsTemplateSettings /> : null}
    {activeTab === "site-contact" ? <><SiteContactSettings /><SiteScriptsSettings /></> : null}
    <form
      id={activeTab === "security" ? undefined : `settings-panel-${activeTab}`}
      role="tabpanel"
      aria-labelledby={`settings-tab-${activeTab}`}
      className={`card space-y-5 ${activeTab === "security" || activeTab === "quick-demo" || activeTab === "sms-templates" || activeTab === "site-contact" ? "hidden" : ""}`}
      noValidate
      onSubmit={save}
    >
      <ErrorBox message={error} />
      {notice ? <div className="text-sm text-emerald-700">{notice}</div> : null}

      <section className={`${activeTab === "connection" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">اتصال مستقیم 9Router</h2>
          <ErrorBox message={settings.ninerouter_configuration_error || null} />
          <p className="mt-1 text-xs leading-6 text-slate-500">این اتصال هیچ درخواستی را از AISERVICE عبور نمی‌دهد و فقط برای قابلیت‌هایی استفاده می‌شود که مسیر مستقیم آن‌ها فعال شده باشد.</p>
        </div>
        <div>
          <label className="label" htmlFor="ninerouter-base-url">آدرس پایه 9Router</label>
          <input id="ninerouter-base-url" className="input" dir="ltr" type="url" value={settings.ninerouter_base_url} onChange={(event) => setSettings({ ...settings, ninerouter_base_url: event.target.value })} placeholder="https://router.example.com" />
        </div>
        <div>
          <label className="label" htmlFor="ninerouter-api-key">کلید API مستقیم 9Router</label>
          <input id="ninerouter-api-key" className="input" dir="ltr" type="password" autoComplete="off" value={nineRouterKeyDraft} onChange={(event) => setNineRouterKeyDraft(event.target.value)} placeholder={settings.ninerouter_api_key_configured ? `کلید فعلی: ${settings.ninerouter_api_key_hint || "••••"} (برای تغییر بنویسید)` : "9r_..."} />
          <p className="mt-1 text-xs text-slate-500">کلید با PLATFORM_SECRETS_KEY رمزگذاری می‌شود و مقدار کامل آن هرگز به مرورگر بازگردانده نمی‌شود.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label">مهلت اتصال (ثانیه)</label><input className="input" type="number" min="1" max="60" value={settings.ninerouter_connect_timeout_seconds} onChange={(event) => setSettings({ ...settings, ninerouter_connect_timeout_seconds: Number(event.target.value) })} /></div>
          <div><label className="label">مهلت پاسخ (ثانیه)</label><input className="input" type="number" min="10" max="3600" value={settings.ninerouter_read_timeout_seconds} onChange={(event) => setSettings({ ...settings, ninerouter_read_timeout_seconds: Number(event.target.value) })} /></div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-ghost" disabled={(!settings.ninerouter_api_key_configured && !nineRouterKeyDraft.trim()) || testingNineRouter} onClick={() => void testNineRouter()}>{testingNineRouter ? "در حال آزمایش…" : "آزمایش اتصال مستقیم"}</button>
          <button type="button" className="btn-ghost" disabled={(!settings.ninerouter_api_key_configured && !nineRouterKeyDraft.trim()) || loadingModels} onClick={() => void loadNineRouterModels()}>بازیابی مدل‌های 9Router</button>
        </div>
      </section>

      <section className={`${activeTab === "connection" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">اتصال مستقیم Bifrost</h2>
          <ErrorBox message={settings.bifrost_configuration_error || null} />
          <p className="mt-1 text-xs leading-6 text-slate-500">Bifrost یک گیت‌وی جداگانه است و کلید سرویس‌دهنده‌ها را خودش ندارد؛ پیش از استفاده، پروایدر و کلید آن را داخل Bifrost تنظیم کنید. شناسهٔ مدل در Bifrost باید به شکل provider/model باشد، مانند openai/gpt-4o-mini.</p>
        </div>
        <div>
          <label className="label" htmlFor="bifrost-base-url">آدرس پایه Bifrost</label>
          <input id="bifrost-base-url" className="input" dir="ltr" type="url" value={settings.bifrost_base_url} onChange={(event) => setSettings({ ...settings, bifrost_base_url: event.target.value })} placeholder="http://bifrost:8080" />
        </div>
        <div>
          <label className="label" htmlFor="bifrost-api-key">کلید API Bifrost</label>
          <input id="bifrost-api-key" className="input" dir="ltr" type="password" autoComplete="off" value={bifrostKeyDraft} onChange={(event) => setBifrostKeyDraft(event.target.value)} placeholder={settings.bifrost_api_key_configured ? `کلید فعلی: ${settings.bifrost_api_key_hint || "••••"} (برای تغییر بنویسید)` : "sk-bf-..."} />
          <p className="mt-1 text-xs text-slate-500">کلید با PLATFORM_SECRETS_KEY رمزگذاری می‌شود و مقدار کامل آن هرگز به مرورگر بازگردانده نمی‌شود.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label">مهلت اتصال (ثانیه)</label><input className="input" type="number" min="1" max="60" value={settings.bifrost_connect_timeout_seconds} onChange={(event) => setSettings({ ...settings, bifrost_connect_timeout_seconds: Number(event.target.value) })} /></div>
          <div><label className="label">مهلت پاسخ (ثانیه)</label><input className="input" type="number" min="10" max="3600" value={settings.bifrost_read_timeout_seconds} onChange={(event) => setSettings({ ...settings, bifrost_read_timeout_seconds: Number(event.target.value) })} /></div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-ghost" disabled={(!settings.bifrost_api_key_configured && !bifrostKeyDraft.trim()) || testingBifrost} onClick={() => void testBifrost()}>{testingBifrost ? "در حال آزمایش…" : "آزمایش اتصال Bifrost"}</button>
          <button type="button" className="btn-ghost" disabled={(!settings.bifrost_api_key_configured && !bifrostKeyDraft.trim()) || loadingModels} onClick={() => void loadBifrostModels()}>بازیابی مدل‌های Bifrost</button>
        </div>
      </section>

      <div className={activeTab === "connection" ? "" : "hidden"}>
        <label className="label">کلید API مشترک AISERVICE</label>
        <input
          className="input"
          dir="ltr"
          type="password"
          autoComplete="off"
          placeholder={
            settings.api_key_configured
              ? `کلید فعلی: ${settings.api_key_hint || "••••"} (برای تغییر بنویسید)`
              : "کلید API AISERVICE"
          }
          value={apiKeyDraft}
          onChange={(event) => setApiKeyDraft(event.target.value)}

        />
        <p className="mt-1 text-xs text-slate-500">
          {settings.api_key_configured
            ? "خالی بگذارید تا کلید فعلی حفظ شود. کلید را بدون علامت نقل‌قول وارد کنید."
            : "کلید فقط از همین صفحه ذخیره می‌شود (از فایل .env خوانده نمی‌شود)."}
        </p>
      </div>

      {activeTab === "models" ? (
        <nav aria-label="قابلیت‌های هوش مصنوعی" className="border border-slate-200 p-4">
          <h2 className="font-bold text-slate-900">تنظیمات هر قابلیت</h2>
          <p className="mt-1 text-sm text-slate-600">برای مشاهده مسیر و مدل، قابلیت موردنظر را انتخاب کنید. تغییرات تا زمان ذخیره در صفحه باقی می‌مانند.</p>
          <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {CAPABILITY_LINKS.map(([id, label]) => (
              <button key={id} type="button" className="border border-slate-200 px-3 py-2 text-start text-sm hover:border-[var(--primary)]"
                onClick={() => {
                  const next = new URLSearchParams(searchParams);
                  next.set("capability", id);
                  setSearchParams(next, { replace: true });
                  document.getElementById(`capability-${id}`)?.scrollIntoView({ block: "start", behavior: "smooth" });
                }}>{label}</button>
            ))}
          </div>
          <p className="mt-3 text-sm text-slate-600">تصحیح متن، آماده‌سازی صوت و ابزارهای دستیار در برگه‌های مربوط به خود قرار دارند.</p>
        </nav>
      ) : null}
      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-asr" className="font-bold text-slate-900">سرویس پیاده‌سازی صوت</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            ارائه‌دهنده ASR مستقل از سرویس تحلیل متن انتخاب می‌شود.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="label" htmlFor="call-asr-mode">حالت تبدیل صدای تماس</label>
            <select id="call-asr-mode" className="input rounded-none" value={settings.call_asr_mode}
              onChange={(event) => setSettings({ ...settings, call_asr_mode: event.target.value as PlatformSettings["call_asr_mode"] })}>
              <option value="legacy">مسیر استاندارد</option>
              <option value="vad_segment">قطعه‌بندی گفتار جلسه‌نگار</option>
            </select>
            <p className="mt-1 text-xs text-slate-500">حالت جلسه‌نگار با مدل شنوا در AISERVICE اجرا می‌شود.</p>
          </div>
          <div>
            <label className="label" htmlFor="call-asr-profile">پروفایل تشخیص گفتار</label>
            <select id="call-asr-profile" className="input rounded-none" value={settings.call_asr_profile}
              onChange={(event) => setSettings({ ...settings, call_asr_profile: event.target.value as PlatformSettings["call_asr_profile"] })}>
              <option value="jalase_negar">جلسه‌نگار</option>
              <option value="telephony">تلفنی</option>
            </select>
            <label className="label mt-2" htmlFor="call-asr-threshold">آستانه تشخیص گفتار در پروفایل تلفنی</label>
            <input id="call-asr-threshold" className="input rounded-none" dir="ltr" type="number" step="any"
              placeholder="0.35" value={settings.call_asr_telephony_threshold ?? ""}
              onChange={(event) => setSettings({
                ...settings, call_asr_telephony_threshold: event.target.value === "" ? null : Number(event.target.value),
              })} />
          </div>
        </div>
        {settings.call_asr_mode === "vad_segment" ? (
          <div>
            <ModelSelect id="call-asr-model" label="مدل تبدیل صدای تماس در حالت جلسه‌نگار"
              value={settings.call_asr_model} models={sileroAsrModels}
              onChange={(call_asr_model) => setSettings({ ...settings, call_asr_model })} />
            <p className="mt-1 text-xs leading-5 text-slate-500">
              خالی بماند، همان «مدل ASR» عمومی به‌تنهایی اجرا می‌شود (بدون شنوا و بدون جایگزین پنهان).
              مدل‌های شنوا و Whisper پشتیبانی می‌شوند؛ جایگزین فقط از فهرست زیر می‌آید.
            </p>
          </div>
        ) : null}
        <ModelPriorityList id="call-asr-fallback-models" label="مدل‌های جایگزین تبدیل صدای تماس"
          value={settings.call_asr_fallback_models} models={asrModels} min={0} max={4}
          onChange={(call_asr_fallback_models) => setSettings({ ...settings, call_asr_fallback_models })} />
        <div>
          <label className="label" htmlFor="asr-provider">مسیر اجرای ASR</label>
          <select id="asr-provider" className="input" value={settings.asr_ai_provider}
            onChange={(event) => setSettings({ ...settings, asr_ai_provider: event.target.value as PlatformSettings["asr_ai_provider"] })}>
            {PROVIDER_OPTIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </div>
        <ModelSelect
          id="asr-model"
          label={isDirectProvider(settings.asr_ai_provider) ? "مدل تبدیل صوت روی این پروایدر" : "مدل پیاده‌سازی صوت (ASR)"}
          value={directValue(settings.asr_ai_provider, settings.bifrost_asr_model, settings.ninerouter_asr_model, settings.asr_model)}
          models={directModels(settings.asr_ai_provider, bifrostAsrModels, nineRouterAsrModels, asrModels)}
          sourceLabel={directLabel(settings.asr_ai_provider)}
          onChange={(value) => setSettings({ ...settings, ...directPatch(settings.asr_ai_provider, "bifrost_asr_model", "ninerouter_asr_model", "asr_model", value) })}
        />
        {isDirectProvider(settings.asr_ai_provider) ? (
          <div><label className="label">پرامپت مستقیم ASR</label><textarea className="input min-h-32" value={settings.ninerouter_direct_asr_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_asr_prompt: event.target.value })} /></div>
        ) : null}
        <div className="flex items-center justify-between gap-3">
          <span className="text-xs text-slate-500" dir="ltr">/v1/audio/transcriptions</span>
          <span className="text-xs text-slate-500">
            {isDirectProvider(settings.asr_ai_provider)
              ? `فایل مستقیماً به ${directLabel(settings.asr_ai_provider)} می‌رود.`
              : "روی سرویس هوش مصنوعی (AISERVICE) اجرا می‌شود."}
          </span>
        </div>
      </section>

      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-diarization" className="font-bold text-slate-900">تشخیص گویندگان</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            تحلیل گویندگان صداسنج و بخش «تحلیل گویندگان» اپ جلسه‌نگار هر دو از این یک تنظیم استفاده می‌کنند؛
            هر سه مسیر AISERVICE، 9Router مستقیم و Bifrost مستقیم پشتیبانی می‌شود.
          </p>
        </div>
        <div>
          <label className="label" htmlFor="diarization-provider">مسیر اجرای تشخیص گویندگان</label>
          <select id="diarization-provider" className="input" value={settings.diarization_provider}
            onChange={(event) => setSettings({ ...settings, diarization_provider: event.target.value as PlatformSettings["diarization_provider"] })}>
            {PROVIDER_OPTIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </div>
        <ModelSelect
          id="diarization-model"
          label={isDirectProvider(settings.diarization_provider) ? "مدل تشخیص گوینده روی این پروایدر" : "مدل تشخیص گوینده"}
          value={directValue(settings.diarization_provider, settings.bifrost_diarization_model, settings.ninerouter_diarization_model, settings.diarization_model)}
          models={directModels(settings.diarization_provider, bifrostLlmModels, nineRouterLlmModels, diarizationModels)}
          sourceLabel={directLabel(settings.diarization_provider)}
          onChange={(value) => setSettings({ ...settings, ...directPatch(settings.diarization_provider, "bifrost_diarization_model", "ninerouter_diarization_model", "diarization_model", value) })}
        />
        <div className="flex items-center justify-between gap-3">
          <span className="text-xs text-slate-500" dir="ltr">/v1/audio/diarize</span>
          <span className="text-xs text-slate-500">
            {isDirectProvider(settings.diarization_provider)
              ? `صوت مستقیماً به ${directLabel(settings.diarization_provider)} می‌رود.`
              : "روی سرویس هوش مصنوعی (AISERVICE) اجرا می‌شود."}
          </span>
        </div>
        {isDirectProvider(settings.diarization_provider) && !directValue(settings.diarization_provider, settings.bifrost_diarization_model, settings.ninerouter_diarization_model, settings.diarization_model).trim() ? (
          <p className="text-xs font-medium text-rose-700">
            تا زمانی که مدل این مسیر انتخاب نشود، درخواست تشخیص گوینده با خطا متوقف می‌شود.
          </p>
        ) : null}
      </section>

      <div className={activeTab === "connection" ? "" : "hidden"}>
        <label className="label" htmlFor="voicesanj-base-url">آدرس پایه سرویس هوش مصنوعی</label>
        <input
          id="voicesanj-base-url"
          className="input"
          dir="ltr"
          type="text"
          spellCheck={false}
          placeholder="https://ai.example.com یا http://192.168.1.10:8000"
          value={settings.voicesanj_base_url}
          onChange={(event) => setSettings({ ...settings, voicesanj_base_url: event.target.value })}
          required
        />
        <p className="mt-1 text-xs text-slate-500">
          فقط دامنه یا IP، همراه با http:// یا https:// و پورت اختیاری؛ مسیرهای API را سیستم اضافه می‌کند.
        </p>
      </div>

      <div className={`${activeTab === "connection" || activeTab === "models" ? "flex" : "hidden"} items-center justify-between gap-2`}>
        <div className="text-sm text-slate-600">
          {loadingModels
            ? "در حال دریافت فهرست مدل‌ها…"
            : models.length
              ? `${fmt.int(models.length)} مدل از سرویس دریافت شد`
              : "فهرست مدل‌ها هنوز بارگذاری نشده"}
        </div>
        <button
          type="button"
          className="btn-ghost"
          disabled={loadingModels || !settings.api_key_configured}
          onClick={() => void loadModels()}
        >
          به‌روزرسانی مدل‌ها
        </button>
      </div>
      {(activeTab === "connection" || activeTab === "models") && modelsError ? <ErrorBox message={modelsError} /> : null}
      {(activeTab === "connection" || activeTab === "models") && models.length ? (
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {Object.entries(KIND_LABELS).map(([kind, label]) => (
            <div key={kind} className="border border-slate-200 bg-canvas p-3">
              <div className="text-xs text-slate-500">{label}</div>
              <div className="mt-1 text-lg font-bold text-slate-900">{fmt.int(modelCounts[kind] || 0)}</div>
            </div>
          ))}
        </div>
      ) : null}

      <section className={`${activeTab === "assistant" ? "" : "hidden"} space-y-5 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">عامل ابزارمحور دستیار</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">دسترسی به داده‌ها و ساخت فایل خروجی در سرور کنترل می‌شود؛ ابزارها و مهلت اعتبار فایل را در این بخش مدیریت کنید.</p>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          <div><label className="label">حالت فراخوانی ابزار</label><select className="input" value={settings.assistant_tool_mode} onChange={(event) => setSettings({ ...settings, assistant_tool_mode: event.target.value as PlatformSettings["assistant_tool_mode"] })}><option value="auto">خودکار</option><option value="native">Native</option><option value="structured">Structured JSON</option></select></div>
          <div><label className="label">حداکثر ابزار در هر پیام</label><input className="input" type="number" min="1" max="4" value={settings.assistant_max_tool_calls} onChange={(event) => setSettings({ ...settings, assistant_max_tool_calls: Number(event.target.value) })} /></div>
          <div><label className="label">مراحل جست‌وجوی خودکار ابزار</label><input className="input" type="number" min="0" max="2" value={settings.assistant_max_discovery_rounds} onChange={(event) => setSettings({ ...settings, assistant_max_discovery_rounds: Number(event.target.value) })} /><p className="mt-1 text-xs text-slate-500">صفر: انتخاب مستقیم؛ یک یا دو: امکان جست‌وجو در ابزارهای فعال پیش از انتخاب.</p></div>
          <div><label className="label">حداکثر اجرای هم‌زمان</label><input className="input" type="number" min="1" max="2" value={settings.assistant_parallel_tools} onChange={(event) => setSettings({ ...settings, assistant_parallel_tools: Number(event.target.value) })} /></div>
        </div>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          <div><label className="label">اعتبار فایل خروجی دستیار (دقیقه)</label><input className="input" type="number" min="1" max="1440" value={settings.assistant_export_ttl_minutes} onChange={(event) => setSettings({ ...settings, assistant_export_ttl_minutes: Number(event.target.value) })} /></div>
          {ASSISTANT_TOOLS.map(([id, label]) => <ToggleSwitch key={id} checked={settings.assistant_enabled_tools.includes(id)} onChange={(checked) => setSettings({ ...settings, assistant_enabled_tools: checked ? [...settings.assistant_enabled_tools, id] : settings.assistant_enabled_tools.filter((item) => item !== id) })} label={label} />)}
        </div>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          <div className="border border-slate-200 bg-canvas p-3"><span className="text-xs text-slate-500">آماده</span><strong className="mt-1 block text-lg">{fmt.int(knowledge?.ready || 0)}</strong></div>
          <div className="border border-slate-200 bg-canvas p-3"><span className="text-xs text-slate-500">در انتظار</span><strong className="mt-1 block text-lg">{fmt.int(knowledge?.pending || 0)}</strong></div>
          <div className="border border-slate-200 bg-canvas p-3"><span className="text-xs text-slate-500">ناموفق</span><strong className="mt-1 block text-lg text-rose-700">{fmt.int(knowledge?.failed || 0)}</strong></div>
          <div className="border border-slate-200 bg-canvas p-3"><span className="text-xs text-slate-500">قطعه متن</span><strong className="mt-1 block text-lg">{fmt.int(knowledge?.chunks || 0)}</strong></div>
        </div>
        {knowledge?.latest_error ? <p className="border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">{knowledge.latest_error}</p> : null}
        <button type="button" className="btn-ghost" disabled={retryingKnowledge || !knowledge?.failed} onClick={() => void retryKnowledge()}>{retryingKnowledge ? "در حال تلاش مجدد…" : "تلاش مجدد برای ایندکس‌های ناموفق"}</button>
      </section>

      <section className={`${activeTab === "audio" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="font-bold text-slate-900">آماده‌سازی صوت پیش از تحلیل</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">
              ابتدا هر کانال صوتی حذف نویز و بهبود داده می‌شود؛ سپس همان WAV نهایی با قرارداد
              رسمی سرویس برای مدل ASR ارسال می‌گردد.
            </p>
          </div>
          <ToggleSwitch
            className="shrink-0"
            checked={settings.audio_preprocessing_enabled}
            onChange={(checked) =>
              setSettings({ ...settings, audio_preprocessing_enabled: checked })
            }
            label="فعال"
            labelClassName="text-sm font-medium"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label">مدل حذف نویز</label>
            <select
              className="input"
              dir="ltr"
              disabled={!settings.audio_preprocessing_enabled}
              value={settings.audio_denoiser_model}
              onChange={(event) =>
                setSettings({ ...settings, audio_denoiser_model: event.target.value })
              }
            >
              {settings.audio_denoiser_models.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.label}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs leading-5 text-slate-500">
              {settings.audio_denoiser_models.find(
                (model) => model.id === settings.audio_denoiser_model,
              )?.description ?? ""}
            </p>
          </div>

          <div>
            <label className="label">مدل بهبود کیفیت</label>
            <select
              className="input"
              dir="ltr"
              disabled={!settings.audio_preprocessing_enabled}
              value={settings.audio_enhancement_model}
              onChange={(event) =>
                setSettings({ ...settings, audio_enhancement_model: event.target.value })
              }
            >
              {settings.audio_enhancement_models.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.label}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs leading-5 text-slate-500">
              {settings.audio_enhancement_models.find(
                (model) => model.id === settings.audio_enhancement_model,
              )?.description ?? ""}
            </p>
          </div>

          {settings.audio_enhancement_model === "speech-telephony-adaptive" && (
            <>
              <div>
                <label className="label">بلندی هدف هر کانال (LUFS)</label>
                <input
                  className="input"
                  dir="ltr"
                  type="number"
                  min="-30"
                  max="-12"
                  step="1"
                  disabled={!settings.audio_preprocessing_enabled}
                  value={settings.audio_target_loudness_lufs}
                  onChange={(event) =>
                    setSettings({
                      ...settings,
                      audio_target_loudness_lufs: Number(event.target.value),
                    })
                  }
                />
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  بین ۳۰- و ۱۲-؛ مقدار پیشنهادی ۲۰-. هر دو طرف مکالمه به همین سطح می‌رسند.
                </p>
              </div>
              <div>
                <label className="label">حداکثر تقویت (dB)</label>
                <input
                  className="input"
                  dir="ltr"
                  type="number"
                  min="0"
                  max="40"
                  step="1"
                  disabled={!settings.audio_preprocessing_enabled}
                  value={settings.audio_max_gain_db}
                  onChange={(event) =>
                    setSettings({ ...settings, audio_max_gain_db: Number(event.target.value) })
                  }
                />
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  بین ۰ و ۴۰؛ مقدار پیشنهادی ۳۰. سقف تقویت، جلوی بلند شدن نویز خط را می‌گیرد.
                </p>
              </div>
            </>
          )}
        </div>
        <div className="border-t border-slate-200 pt-4">
          <div className="flex items-start justify-between gap-4">
            <div><h3 className="font-bold text-slate-900">تفکیک نوبت‌ها</h3><p className="mt-1 text-xs leading-6 text-slate-500">برای مدل‌های بدون زمان‌بندی از VAD و برای صوت تک‌کاناله از تفکیک دو گوینده استفاده می‌شود.</p></div>
            <ToggleSwitch checked={settings.mono_diarization_enabled} onChange={(mono_diarization_enabled) => setSettings({ ...settings, mono_diarization_enabled })} label="تفکیک mono" />
          </div>
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            <div><label className="label">حداقل نوبت (ثانیه)</label><input className="input" type="number" min="0.1" max="3" step="0.1" value={settings.turn_min_seconds} onChange={(event) => setSettings({ ...settings, turn_min_seconds: Number(event.target.value) })} /></div>
            <div><label className="label">حاشیه نوبت (ثانیه)</label><input className="input" type="number" min="0" max="1" step="0.05" value={settings.turn_padding_seconds} onChange={(event) => setSettings({ ...settings, turn_padding_seconds: Number(event.target.value) })} /></div>
            <div><label className="label">فاصله ادغام (میلی‌ثانیه)</label><input className="input" type="number" min="0" max="5000" step="100" value={settings.turn_merge_gap_ms} onChange={(event) => setSettings({ ...settings, turn_merge_gap_ms: Number(event.target.value) })} /></div>
          </div>
        </div>
      </section>

      <section className={`${activeTab === "correction" ? "" : "hidden"} space-y-5 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="font-bold text-slate-900">تصحیح هوشمند و نسخه نهایی متن</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">ارائه‌دهنده تصحیح مستقل است و هر نسخه با مسیر و مدل زمان ایجاد خود ادامه پیدا می‌کند.</p>
          </div>
          <ToggleSwitch checked={settings.correction_enabled} onChange={(correction_enabled) => setSettings({ ...settings, correction_enabled })} label="فعال" labelClassName="text-sm font-medium" />
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="label" htmlFor="correction-mode">حالت اجرا</label>
            <select id="correction-mode" className="input" value={settings.correction_mode} onChange={(event) => setSettings({ ...settings, correction_mode: event.target.value as PlatformSettings["correction_mode"] })}>
              <option value="two_stage">دو مرحله‌ای دقیق</option>
              <option value="text_only">فقط تصحیح متن</option>
              <option value="audio_only">فقط خروجی مدل صوتی</option>
            </select>
          </div>
          <div>
            <label className="label" htmlFor="correction-strictness">سطح محافظه‌کاری</label>
            <select id="correction-strictness" className="input" value={settings.correction_strictness} onChange={(event) => setSettings({ ...settings, correction_strictness: event.target.value as PlatformSettings["correction_strictness"] })}>
              <option value="strict">سخت‌گیرانه</option>
              <option value="balanced">متعادل</option>
            </select>
          </div>
        </div>
        <div>
          <label className="label" htmlFor="correction-provider">مسیر تصحیح متن</label>
          <select id="correction-provider" className="input" value={settings.correction_provider} onChange={(event) => setSettings({ ...settings, correction_provider: event.target.value as PlatformSettings["correction_provider"] })}>
            <option value="aiservice">AISERVICE</option>
            <option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option>
          </select>
        </div>
        {isDirectProvider(settings.correction_provider) ? (
          <>
            <ModelPriorityList id="direct-correction-models" label="مدل‌های مستقیم تصحیح به‌ترتیب اولویت" value={isBifrostProvider(settings.correction_provider) ? settings.bifrost_correction_models : settings.ninerouter_correction_models} models={isBifrostProvider(settings.correction_provider) ? bifrostLlmModels : nineRouterLlmModels} onChange={(models) => setSettings(isBifrostProvider(settings.correction_provider) ? { ...settings, bifrost_correction_models: models } : { ...settings, ninerouter_correction_models: models })} />
            <div>
              <label className="label" htmlFor="ninerouter-direct-correction-prompt">پرامپت مستقیم تصحیح</label>
              <textarea id="ninerouter-direct-correction-prompt" className="input min-h-48 resize-y" value={settings.ninerouter_direct_correction_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_correction_prompt: event.target.value })} />
            </div>
          </>
        ) : (
        <div className="grid gap-5 lg:grid-cols-2">
          <ModelPriorityList id="correction-audio-models" label="مدل‌های صوتی به‌ترتیب اولویت" value={settings.correction_audio_models} models={asrModels} onChange={(correction_audio_models) => setSettings({ ...settings, correction_audio_models })} />
          <ModelPriorityList id="correction-text-models" label="مدل‌های متنی به‌ترتیب اولویت" value={settings.correction_text_models} models={llmModels} onChange={(correction_text_models) => setSettings({ ...settings, correction_text_models })} />
        </div>
        )}
        <div className="grid gap-4 md:grid-cols-3">
          <div><label className="label">آستانه هشدار موارد مشکوک</label><input className="input" type="number" min="0" max="1" step="0.01" value={settings.correction_max_uncertain_ratio} onChange={(event) => setSettings({ ...settings, correction_max_uncertain_ratio: Number(event.target.value) })} /></div>
          <div><label className="label">مهلت کل پردازش (ثانیه)</label><input className="input" type="number" min="60" max="3600" value={settings.correction_timeout_seconds} onChange={(event) => setSettings({ ...settings, correction_timeout_seconds: Number(event.target.value) })} /></div>
          <div><label className="label">تعداد تلاش</label><input className="input" type="number" min="1" max="5" value={settings.correction_max_retries} onChange={(event) => setSettings({ ...settings, correction_max_retries: Number(event.target.value) })} /></div>
        </div>
        <div>
          <label className="label" htmlFor="correction-failure-policy">رفتار هنگام شکست همه مدل‌ها</label>
          <select id="correction-failure-policy" className="input" value={settings.correction_failure_policy} onChange={(event) => setSettings({ ...settings, correction_failure_policy: event.target.value as PlatformSettings["correction_failure_policy"] })}>
            <option value="continue_with_source">ادامه با متن خام پیاده‌سازی (پیش‌فرض)؛ تحلیل تماس انجام می‌شود</option>
            <option value="stop">توقف تحلیل و نیاز به بررسی؛ بدون fallback خام</option>
          </select>
          <p className="mt-1 text-xs leading-5 text-slate-500">
            در حالت «ادامه با متن خام»، اگر همه مدل‌های تصحیح شکست بخورند متن اصلی به‌عنوان نسخهٔ نهایی ثبت می‌شود و تحلیل ادامه می‌یابد؛ رخداد کار نشانگر fallback را ثبت می‌کند.
          </p>
        </div>
        <div className="border-t border-slate-200 pt-4">
          <label className="label" htmlFor="correction-prompt-in-settings">پرامپت اصلی تصحیح</label>
          <p className="mb-2 text-sm text-slate-600">این دستور در تصحیح استفاده می‌شود؛ ساختار JSON و شناسه‌ها را سامانه اضافه می‌کند. در مسیر مستقیم، دستور اختصاصی بالا نیز به آن افزوده می‌شود.</p>
          <textarea id="correction-prompt-in-settings" className="input min-h-48 resize-y font-mono text-sm leading-6" dir="rtl" spellCheck={false} value={settings.correction_prompt} onChange={(event) => setSettings({ ...settings, correction_prompt: event.target.value })} />
        </div>
        <p className="text-sm text-slate-600">آزمایش با تنظیمات ذخیره‌شده و مدل اول انجام می‌شود؛ برای آزمایش تغییرات ابتدا آن‌ها را ذخیره کنید.</p>
        <button type="button" className="btn-ghost" disabled={testingCorrection} onClick={() => void testCorrection()}>{testingCorrection ? "در حال آزمایش submit، provider و validation…" : "آزمایش واقعی مسیر تصحیح"}</button>
      </section>

      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-bold text-slate-900">بررسی مسیرهای فعال</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">هر قابلیت با کدام مسیر و مدل اجرا می‌شود، و آیا 9Router آن مدل را می‌شناسد.</p>
          </div>
          <button type="button" className="btn-ghost" disabled={checkingRoutes} onClick={() => void checkRoutes()}>
            {checkingRoutes ? "در حال بررسی…" : "بررسی مسیرها"}
          </button>
        </div>
        {routeCheck ? (
          <>
            {routeCheck.gateways.length ? routeCheck.gateways.map((gateway) => (
              <p key={gateway.provider} className={`text-xs ${gateway.status === "unreachable" ? "text-rose-700" : "text-slate-500"}`}>
                {gateway.status === "connected" ? `${gateway.label} در دسترس است` : null}
                {gateway.status === "unreachable" ? `${gateway.label} در دسترس نیست: ${gateway.message}` : null}
              </p>
            )) : <p className="text-xs text-slate-500">هیچ قابلیتی روی گیت‌وی مستقیم تنظیم نشده است.</p>}
            <ul className="space-y-1 text-sm">
              {routeCheck.capabilities.map((item) => (
                <li key={item.capability} className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="w-32 text-slate-600">{routeCheckLabels[item.capability] ?? item.capability}</span>
                    {item.gateway ? <span className="rounded bg-slate-100 px-1 text-[11px] text-slate-600">{item.gateway}</span> : null}
                    <span className="text-xs text-slate-500" dir="ltr">{item.model || "—"}</span>
                    <span className={`text-xs ${item.status === "error" ? "text-rose-700" : item.status === "unknown" ? "text-amber-700" : item.status === "ok" ? "text-emerald-700" : "text-slate-500"}`}>
                      {item.message || "آماده"}
                    </span>
                  </div>
                  {item.steps.length > 1 ? (
                    <ul className="ms-32 space-y-0.5">
                      {item.steps.map((step, index) => (
                        <li key={`${item.capability}-${step.provider}-${step.model}-${index}`} className="flex flex-wrap items-center gap-2 text-[11px]">
                          <span className="text-slate-400">{index === 0 ? "اصلی" : `پشتیبان ${index}`}</span>
                          <span className="text-slate-600">{step.label}</span>
                          <span className="text-slate-500" dir="ltr">{step.model || "—"}</span>
                          <span
                            className={
                              step.status === "error"
                                ? "text-rose-700"
                                : step.status === "unknown"
                                  ? "text-amber-700"
                                  : step.status === "ok"
                                    ? "text-emerald-700"
                                    : "text-slate-500"
                            }
                          >
                            {step.message || (step.status === "local" ? "اجرای محلی" : "آماده")}
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </li>
              ))}
            </ul>
          </>
        ) : null}
      </section>

      <section className={activeTab === "models" ? "card space-y-4" : "hidden"}>
        <div>
          <h2 className="font-bold text-slate-900">زنجیرهٔ اجرا و مسیرهای پشتیبان</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            ردیف اول مسیر اصلی است. اگر خطای شبکه، محدودیت، احراز، مدل یا پاسخ نامعتبر رخ دهد، ردیف بعدی اجرا می‌شود؛ خطای درخواست نامعتبر (400/422) و پاسخ ناقص باعث تغییر مسیر نمی‌شود. حداکثر سه ردیف.
          </p>
        </div>
        {CHAIN_CAPABILITIES.map((capability) => {
          const steps = chains[capability] ?? parseChain(settings[`${capability}_chain`]);
          const update = (next: ChainStep[]) => setChains({ ...chains, [capability]: next });
          return (
            <div key={capability} className="rounded-none border border-slate-200 p-3">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-sm font-medium text-slate-700">{routeCheckLabels[capability] ?? capability}</span>
                {steps.length < 3 ? (
                  <button
                    type="button"
                    className="btn-ghost text-xs"
                    onClick={() => update([...steps, { provider: settings[providerKeyFor(capability)] as ChainStep["provider"], model: "" }])}
                  >
                    + افزودن مسیر پشتیبان
                  </button>
                ) : null}
              </div>
              {steps.length === 0 ? (
                <p className="text-xs text-slate-500">مسیر فعلی به‌صورت خودکار از انتخاب پروایدر همین قابلیت استفاده می‌شود.</p>
              ) : (
                <div className="space-y-2">
                  {steps.map((step, index) => (
                    <div key={`${capability}-${index}`} className="flex flex-wrap items-center gap-2">
                      <span className={`w-14 text-xs ${index === 0 ? "font-medium text-slate-700" : "text-slate-500"}`}>{index === 0 ? "اصلی" : "پشتیبان"}</span>
                      <select
                        className="input w-44"
                        value={step.provider}
                        onChange={(event) => update(steps.map((item, position) => position === index ? { ...item, provider: event.target.value as ChainStep["provider"] } : item))}
                      >
                        {CHAIN_PROVIDERS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                      </select>
                      <input
                        className="input flex-1"
                        dir="ltr"
                        value={step.model}
                        placeholder={step.provider === "bifrost_direct" ? "openai/gpt-4o-mini" : step.provider === "ninerouter_direct" ? "Claude-free-opencode" : "—"}
                        disabled={step.provider === "aiservice"}
                        onChange={(event) => update(steps.map((item, position) => position === index ? { ...item, model: event.target.value } : item))}
                      />
                      <button type="button" className="btn-ghost text-xs text-rose-700" onClick={() => update(steps.filter((_, position) => position !== index))}>حذف</button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </section>

      <div id="capability-analysis" className={activeTab === "models" ? "" : "hidden"}>
        <h2 className="mb-2 font-bold text-slate-900">تحلیل مکالمات</h2>
        <ModelSelect
          id="analysis-model"
          label="مدل تحلیل مکالمات"
          value={directValue(settings.analysis_provider, settings.bifrost_analysis_model, settings.ninerouter_analysis_model, settings.llm_model)}
          models={directModels(settings.analysis_provider, bifrostLlmModels, nineRouterLlmModels, llmModels)}
          sourceLabel={directLabel(settings.analysis_provider)}
          onChange={(value) => setSettings({ ...settings, ...directPatch(settings.analysis_provider, "bifrost_analysis_model", "ninerouter_analysis_model", "llm_model", value) })}
        />
        {settings.analysis_provider === "aiservice" ? (
          <p className="mt-2 text-xs text-slate-500">تحلیل روی AISERVICE در صف پایدار <span dir="ltr">/v1/chat/tasks</span> اجرا می‌شود؛ در اجرای مستقیم از 9Router، درخواست هم‌زمان به 9Router می‌رود.</p>
        ) : null}
        {isDirectProvider(settings.analysis_provider) ? <div className="mt-3"><label className="label">پرامپت مستقیم تحلیل</label><textarea className="input min-h-40" value={settings.ninerouter_direct_analysis_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_analysis_prompt: event.target.value })} /></div> : null}
      </div>

      <div id="capability-assistant" className={activeTab === "models" ? "" : "hidden"}>
        <h2 className="mb-2 font-bold text-slate-900">دستیار سازمانی</h2>
        <label className="label">مسیر دستیار سازمانی</label><select className="input mb-2" value={settings.assistant_provider} onChange={(event) => setSettings({ ...settings, assistant_provider: event.target.value as PlatformSettings["assistant_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option></select>
        <ModelSelect
          id="assistant-model"
          label="مدل دستیار سازمانی"
          value={directValue(settings.assistant_provider, settings.bifrost_assistant_model, settings.ninerouter_assistant_model, settings.chat_model)}
          models={directModels(settings.assistant_provider, bifrostLlmModels, nineRouterLlmModels, llmModels)}
          sourceLabel={directLabel(settings.assistant_provider)}
          onChange={(value) => setSettings({ ...settings, ...directPatch(settings.assistant_provider, "bifrost_assistant_model", "ninerouter_assistant_model", "chat_model", value) })}
        />
        <label className="label mt-3" htmlFor="assistant-execution">نحوهٔ اجرا روی AISERVICE</label>
        <select id="assistant-execution" className="input" disabled={isDirectProvider(settings.assistant_provider)} value={settings.chat_route} onChange={(event) => setSettings({ ...settings, chat_route: event.target.value as PlatformSettings["chat_route"] })}>
          <option value="durable">صف پایدار — /v1/chat/tasks</option>
          <option value="synchronous">پاسخ هم‌زمان — /v1/chat/completions</option>
        </select>
        {settings.assistant_provider === "aiservice" && settings.chat_route === "synchronous" ? (
          <p className="mt-2 text-xs text-amber-700">
            در مسیر «پاسخ مستقیم»، مدل‌های محلی روی CPU ممکن است از مهلت بیشتر طول بکشند و پاسخ در پنل نرسد. برای مدل‌های محلی مسیر durable پیشنهاد می‌شود.
          </p>
        ) : null}
        {isDirectProvider(settings.assistant_provider) ? <div className="mt-3"><label className="label">پرامپت مستقیم دستیار</label><textarea className="input min-h-40" value={settings.ninerouter_direct_assistant_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_assistant_prompt: event.target.value })} /></div> : null}
      </div>

      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-coach" className="font-bold text-slate-900">مربی ارتباط با مشتری</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">پس از تحلیل هر تماس پاسخ‌داده‌شده، مربی نقاط ضعف دقیق اپراتور را همراه با نقل‌قول و جمله‌های پیشنهادی تولید می‌کند. پرامپت آن در برگهٔ «پرامپت‌ها» ویرایش می‌شود.</p>
        </div>
        <ToggleSwitch checked={settings.coach_enabled} onChange={(coach_enabled) => setSettings({ ...settings, coach_enabled })} label="فعال بودن مربی" />
        <div>
          <label className="label">مسیر مربی</label>
          <select className="input mb-2" value={settings.coach_provider} onChange={(event) => setSettings({ ...settings, coach_provider: event.target.value as PlatformSettings["coach_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option></select>
          <ModelSelect
            id="coach-model"
            label="مدل مربی"
            value={directValue(settings.coach_provider, settings.bifrost_coach_model, settings.ninerouter_coach_model, settings.coach_model)}
            models={directModels(settings.coach_provider, bifrostLlmModels, nineRouterLlmModels, llmModels)}
            sourceLabel={directLabel(settings.coach_provider)}
            onChange={(value) => setSettings({ ...settings, ...directPatch(settings.coach_provider, "bifrost_coach_model", "ninerouter_coach_model", "coach_model", value) })}
          />
          <label className="label mt-3" htmlFor="coach-execution">نحوهٔ اجرا روی AISERVICE</label>
          <select id="coach-execution" className="input" disabled={isDirectProvider(settings.coach_provider)} value={settings.coach_route} onChange={(event) => setSettings({ ...settings, coach_route: event.target.value as PlatformSettings["coach_route"] })}>
            <option value="durable">صف پایدار — /v1/chat/tasks</option>
            <option value="synchronous">پاسخ هم‌زمان — /v1/chat/completions</option>
          </select>
        </div>
        {isDirectProvider(settings.coach_provider) ? <div><label className="label">پرامپت مستقیم مربی</label><textarea className="input min-h-40" value={settings.ninerouter_direct_coach_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_coach_prompt: event.target.value })} /></div> : null}
        <div className="grid gap-3 md:grid-cols-2">
          <div>
            <label className="label" htmlFor="coach-history-limit">تعداد سابقهٔ مربیگری اپراتور برای هر تحلیل</label>
            <input id="coach-history-limit" className="input" type="number" min="0" max="30" value={settings.coach_history_limit} onChange={(event) => setSettings({ ...settings, coach_history_limit: Number(event.target.value) })} />
            <p className="field-hint">۰ یعنی مربی سابقهٔ اپراتور را نبیند. سابقه با شباهت معنایی و آخرین موارد انتخاب می‌شود.</p>
          </div>
          <div>
            <label className="label" htmlFor="coach-min-duration">حداقل مدت تماس برای مربیگری (ثانیه)</label>
            <input id="coach-min-duration" className="input" type="number" min="0" max="3600" value={settings.coach_min_duration_seconds} onChange={(event) => setSettings({ ...settings, coach_min_duration_seconds: Number(event.target.value) })} />
          </div>
        </div>
      </section>

      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-meeting" className="font-bold text-slate-900">صورت‌جلسهٔ جلسات</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">اپ جلسه‌نگار فقط متن جلسه را می‌فرستد و صورت‌جلسهٔ حرفه‌ای از روی همان متن ساخته می‌شود. مسیر و مدل آن را اینجا انتخاب کنید؛ پرامپت در برگهٔ «پرامپت‌ها» ویرایش می‌شود.</p>
        </div>
        <ToggleSwitch checked={settings.jalase_standalone_enabled} onChange={(jalase_standalone_enabled) => setSettings({ ...settings, jalase_standalone_enabled })} label="ثبت‌نام مستقل جلسه‌نگار با شماره موبایل" />
        <div>
          <label className="label">توکن معادل یک ساعت جلسه (برای نمایش «ساعت باقی‌مانده» در اپ)</label>
          <input className="input" inputMode="numeric" dir="ltr" value={settings.jalase_tokens_per_hour} onChange={(event) => setSettings({ ...settings, jalase_tokens_per_hour: Number(fmt.latinDigits(event.target.value).replace(/[^0-9]/g, "")) || 0 })} />
          <p className="mt-1 text-xs text-slate-500">فقط نحوهٔ نمایش را عوض می‌کند، نه مصرف واقعی. پس از چند هفته مصرف واقعی، میانگین توکنِ یک ساعت جلسه را از گزارش مصرف بخوانید و اینجا بگذارید (حداقل ۱٬۰۰۰).</p>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          <div>
            <label className="label">سقف ماهانهٔ توکن هدیهٔ نشان‌ها (درصد سهمیهٔ پلن، ۰ تا ۱۰۰)</label>
            <input className="input" inputMode="numeric" dir="ltr" value={settings.jalase_reward_cap_percent} onChange={(event) => setSettings({ ...settings, jalase_reward_cap_percent: Math.min(100, Number(fmt.latinDigits(event.target.value).replace(/[^0-9]/g, "")) || 0) })} />
            <p className="mt-1 text-xs text-slate-500">۰ یعنی نشان‌ها هدیه نمی‌دهند ولی داده می‌شوند. پیش‌فرض ۲۰ تخمینی است.</p>
          </div>
          <div>
            <label className="label">توکن هدیهٔ دعوت دوستان برای هر طرف (۰ = خاموش)</label>
            <input className="input" inputMode="numeric" dir="ltr" value={settings.jalase_invite_tokens} onChange={(event) => setSettings({ ...settings, jalase_invite_tokens: Number(fmt.latinDigits(event.target.value).replace(/[^0-9]/g, "")) || 0 })} />
            <p className="mt-1 text-xs text-slate-500">هر کد در ماه حداکثر ۱۰ دعوت پاداش‌دار دارد. پیش‌فرض ۲۰٬۰۰۰ تخمینی است.</p>
          </div>
        </div>
        <div>
          <label className="label">مسیر صورت‌جلسه</label>
          <select className="input mb-2" value={settings.meeting_provider} onChange={(event) => setSettings({ ...settings, meeting_provider: event.target.value as PlatformSettings["meeting_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option></select>
          <ModelSelect
            id="meeting-model"
            label="مدل صورت‌جلسه"
            value={directValue(settings.meeting_provider, settings.bifrost_meeting_model, settings.ninerouter_meeting_model, settings.meeting_model)}
            models={directModels(settings.meeting_provider, bifrostLlmModels, nineRouterLlmModels, llmModels)}
            sourceLabel={directLabel(settings.meeting_provider)}
            onChange={(value) => setSettings({ ...settings, ...directPatch(settings.meeting_provider, "bifrost_meeting_model", "ninerouter_meeting_model", "meeting_model", value) })}
          />
          <label className="label mt-3" htmlFor="meeting-execution">نحوهٔ اجرا روی AISERVICE</label>
          <select id="meeting-execution" className="input" disabled={isDirectProvider(settings.meeting_provider)} value={settings.meeting_route} onChange={(event) => setSettings({ ...settings, meeting_route: event.target.value as PlatformSettings["meeting_route"] })}>
            <option value="durable">صف پایدار — /v1/chat/tasks</option>
            <option value="synchronous">پاسخ هم‌زمان — /v1/chat/completions</option>
          </select>
        </div>
        {isDirectProvider(settings.meeting_provider) ? <div><label className="label">پرامپت مستقیم صورت‌جلسه</label><textarea className="input min-h-40" value={settings.ninerouter_direct_meeting_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_meeting_prompt: event.target.value })} /></div> : null}
        <div>
          <label className="label" htmlFor="meeting-block-chars">اندازهٔ هر بلوک متن برای جلسه‌های طولانی (نویسه)</label>
          <input id="meeting-block-chars" className="input" type="number" min="2000" max="60000" step="1000" value={settings.meeting_block_chars} onChange={(event) => setSettings({ ...settings, meeting_block_chars: Number(event.target.value) })} />
          <p className="field-hint">متن کوتاه‌تر از این مقدار یک‌جا پردازش می‌شود؛ متن بلندتر بلوک‌به‌بلوک خلاصه و سپس به صورت‌جلسه تبدیل می‌شود.</p>
        </div>
      </section>

      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-decision" className="font-bold text-slate-900">تصمیم‌گیری محلی AISERVICE</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">مدل اصلی و fallback را از مدل‌های واقعاً قابل دسترس AISERVICE انتخاب کنید.</p>
        </div>
        <div><label className="label">مسیر تصمیم‌گیری</label><select className="input" value={settings.decision_provider} onChange={(event) => setSettings({ ...settings, decision_provider: event.target.value as PlatformSettings["decision_provider"] })}><option value="aiservice">AISERVICE typed decision</option><option value="ninerouter_direct">9Router مستقیم با JSON adapter</option><option value="bifrost_direct">Bifrost مستقیم با JSON adapter</option></select></div>
        {isDirectProvider(settings.decision_provider) ? <ModelSelect id="direct-decision-model" label="مدل مستقیم تصمیم‌گیری" value={directValue(settings.decision_provider, settings.bifrost_decision_model, settings.ninerouter_decision_model, settings.decision_model)} models={directModels(settings.decision_provider, bifrostLlmModels, nineRouterLlmModels, llmModels)} sourceLabel={directLabel(settings.decision_provider)} onChange={(value) => setSettings({ ...settings, ...directPatch(settings.decision_provider, "bifrost_decision_model", "ninerouter_decision_model", "decision_model", value) })} /> : null}
        <div className="grid gap-3 md:grid-cols-2">
          <ModelSelect id="decision-model" label="مدل اصلی" value={settings.decision_model} models={decisionModels} onChange={(decision_model) => setSettings({ ...settings, decision_model })} />
          <ModelSelect id="decision-fallback-model" label="مدل fallback" value={settings.decision_fallback_model} models={decisionModels} onChange={(decision_fallback_model) => setSettings({ ...settings, decision_fallback_model })} />
        </div>
        <div>
          <label className="label" htmlFor="decision-threshold">حداقل اطمینان برای استفاده از مدل اصلی</label>
          <input id="decision-threshold" className="input" type="number" min="0" max="1" step="0.01" value={settings.decision_confidence_threshold} onChange={(event) => setSettings({ ...settings, decision_confidence_threshold: Number(event.target.value) })} />
        </div>
        {isDirectProvider(settings.decision_provider) ? <div><label className="label">پرامپت مستقیم تصمیم‌گیری</label><textarea className="input min-h-40" value={settings.ninerouter_direct_decision_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_decision_prompt: event.target.value })} /></div> : null}
      </section>

      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-embedding" className="font-bold text-slate-900">Embedding و بازیابی برداری</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">فقط مدل‌های embedding اعلام‌شده توسط AISERVICE نمایش داده می‌شوند؛ شناسه فرضی یا نصب‌نشده ذخیره نمی‌شود.</p>
        </div>
        <div><label className="label">مسیر Embedding</label><select className="input" value={settings.embedding_provider} onChange={(event) => setSettings({ ...settings, embedding_provider: event.target.value as PlatformSettings["embedding_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option></select></div>
        <ModelSelect id="embedding-model" label="مدل Embedding" value={directValue(settings.embedding_provider, settings.bifrost_embedding_model, settings.ninerouter_embedding_model, settings.embedding_model)} models={directModels(settings.embedding_provider, bifrostEmbeddingModels, nineRouterEmbeddingModels, embeddingModels)} sourceLabel={directLabel(settings.embedding_provider)} onChange={(value) => setSettings({ ...settings, ...directPatch(settings.embedding_provider, "bifrost_embedding_model", "ninerouter_embedding_model", "embedding_model", value) })} />
      </section>

      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id="capability-sentiment" className="font-bold text-slate-900">تحلیل احساس صدا</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">
              لحن گفتگو از روی بازه‌های گفتار پیاده‌سازی‌شده استخراج می‌شود. با خاموش‌کردن آن، هر تماس بدون تحلیل لحن و مستقیم به تحلیل متن می‌رود.
            </p>
          </div>
          <ToggleSwitch checked={settings.voice_sentiment_enabled} onChange={(voice_sentiment_enabled) => setSettings({ ...settings, voice_sentiment_enabled })} label="فعال" labelClassName="text-sm font-medium" />
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          <ModelSelect id="voice-sentiment-model" label="مدل تحلیل لحن" value={settings.voice_sentiment_model} models={emotionModels} onChange={(voice_sentiment_model) => setSettings({ ...settings, voice_sentiment_model })} />
          <div>
            <label className="label" htmlFor="voice-sentiment-timeout">مهلت هر کار لحن (ثانیه)</label>
            <input id="voice-sentiment-timeout" className="input" dir="ltr" type="number" min="30" max="3600" value={settings.voice_sentiment_timeout_seconds} onChange={(event) => setSettings({ ...settings, voice_sentiment_timeout_seconds: Number(event.target.value) })} />
            <p className="mt-1 text-xs leading-5 text-slate-500">اگر کارهای لحن زیاد «خطای موقت» می‌شوند، ابتدا توان سرویس را بررسی کنید؛ افزایش این مقدار زمان انتظار را طولانی‌تر می‌کند.</p>
          </div>
          <div>
            <label className="label" htmlFor="voice-sentiment-concurrency">تعداد کار لحن هم‌زمان</label>
            <input id="voice-sentiment-concurrency" className="input" dir="ltr" type="number" min="1" max="8" value={settings.voice_sentiment_max_concurrent_jobs} onChange={(event) => setSettings({ ...settings, voice_sentiment_max_concurrent_jobs: Number(event.target.value) })} />
            <p className="mt-1 text-xs leading-5 text-slate-500">فقط با حافظهٔ کافی بالاتر از ۱ بگذارید؛ در غیر این صورت کارها صف می‌شوند.</p>
            <p className="mt-1 text-xs leading-5 text-amber-700">تعداد کار هم‌زمان واقعی worker از متغیر محیطی ASR_MAX_CONCURRENT_EMOTION_JOBS (پیش‌فرض ۱) خوانده می‌شود و با تغییر این فیلد به‌تنهایی عوض نمی‌شود؛ برای تغییر آن worker را با env جدید راه‌اندازی کنید. این فیلد فقط برای ثبت و نمایش است.</p>
          </div>
        </div>
        <p className="text-xs leading-5 text-amber-700">
          تغییر مدل با اولین کار بعدی اعمال می‌شود (بارگذاری تنبل). اگر مهلت انتخابی از سقف worker بیشتر شود، کار به‌صورت کنترل‌شده دوباره تلاش می‌شود؛ مقدار امن معمولاً همان ۹۰۰ ثانیه است.
        </p>
      </section>

      <section className={`${activeTab === "models" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-capacity" className="font-bold text-slate-900">بودجهٔ خروجی و زمان‌بندی</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            محدودیت ارسال به مدل‌های زبانی و ظرفیت تحلیل. ریشهٔ اصلی خطای «پاسخ مدل به‌دلیل محدودیت خروجی کامل نشد» همین‌جاست.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="label" htmlFor="llm-max-tokens">حداکثر توکن خروجی مدل‌های زبانی</label>
            <input id="llm-max-tokens" className="input" dir="ltr" type="number" min="256" max="8192" value={settings.llm_max_tokens} onChange={(event) => setSettings({ ...settings, llm_max_tokens: Number(event.target.value) })} />
            <p className="mt-1 text-xs leading-5 text-slate-500">
              اگر پاسخ مدل‌ها ناقص برمی‌گردد، این مقدار را افزایش دهید؛ ۴۰۹۶ بیشینهٔ مجاز است و زمان پاسخ را طولانی‌تر می‌کند.
            </p>
          </div>
          <div>
            <label className="label" htmlFor="analysis-concurrency">تعداد تحلیل هم‌زمان</label>
            <input
              id="analysis-concurrency"
              className="input"
              type="text"
              inputMode="numeric"
              pattern="[0-9۰-۹]+"
              value={fmt.digits(settings.analysis_concurrency)}
              onChange={(event) => {
                const value = Number(fmt.latinDigits(event.target.value));
                if (Number.isInteger(value) && value >= 1 && value <= 3) {
                  setSettings({ ...settings, analysis_concurrency: value });
                }
              }}
            />
            <p className="mt-1 text-xs text-slate-500">
              فقط ۱ تا ۳ مجاز است. هر ظرفیت تا پایان همه مراحل تحلیل همان تماس محفوظ می‌ماند؛
              تماس بعدی به‌ترتیب در صف می‌ماند تا ظرفیت آزاد شود.
            </p>
          </div>
        </div>
      </section>


      <section className={`${activeTab === "prompts" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">پرامپت اصلی تحلیل</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            هر تحلیل با نسخهٔ پرامپت ذخیره‌شده خودش اجرا می‌شود؛ نسخهٔ فعال برای تحلیل‌های جدید این‌جا انتخاب می‌شود.
          </p>
        </div>
        <div className="max-w-xs">
          <label className="label" htmlFor="prompt-version">نسخهٔ پرامپت تحلیل</label>
          {settings.prompt_versions.length ? (
            <select id="prompt-version" className="input" dir="ltr" value={settings.prompt_version} onChange={(event) => setSettings({ ...settings, prompt_version: event.target.value })}>
              {settings.prompt_versions.map((version) => <option key={version} value={version}>{version}</option>)}
            </select>
          ) : (
            <input className="input" dir="ltr" value={settings.prompt_version} readOnly />
          )}
          <p className="mt-1 text-xs text-slate-500">نسخه‌ها از سرویس خوانده می‌شوند؛ نسخهٔ نامعتبر ذخیره نمی‌شود.</p>
        </div>
        <textarea
          className="input min-h-96 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          value={settings.extract_prompt}
          onChange={(event) => setSettings({ ...settings, extract_prompt: event.target.value })}
          required
        />
      </section>
      <section className={`${activeTab === "prompts" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">پرامپت تصحیح متن</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            دستور تصحیح رونویسی که همراه segmentها برای مدل ارسال می‌شود. قالب خروجی JSON و شناسه segmentها توسط سیستم ثابت اضافه می‌شود و با ویرایش این متن خراب نمی‌شود.
          </p>
        </div>
        <textarea
          id="correction-prompt"
          className="input min-h-48 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          value={settings.correction_prompt}
          onChange={(event) => setSettings({ ...settings, correction_prompt: event.target.value })}
          required
        />
      </section>
      <section className={`${activeTab === "prompts" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">دستورها و اطلاعات دستیار</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            این متن در تمام پیام‌های دستیار همراه با اطلاعات زمینهٔ گفتگو ارسال می‌شود.
          </p>
        </div>
        <textarea
          className="input min-h-56 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          value={settings.assistant_instructions}
          onChange={(event) => setSettings({ ...settings, assistant_instructions: event.target.value })}
        />
      </section>
      <section className={`${activeTab === "prompts" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">پرامپت هوشیار برای صفحات عمومی (خارج از پنل)</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            این متن به هوشیار در ویجت صفحات عمومی (بدون لاگین) داده می‌شود. در این حالت هوشیار به
            هیچ داده سازمانی دسترسی ندارد و فقط باید دربارهٔ صداسنج و جلسه‌نگار پاسخ دهد؛ خالی
            گذاشتن این فیلد، متن پیش‌فرض بسته‌بندی‌شده را دوباره فعال می‌کند.
          </p>
        </div>
        <textarea
          className="input min-h-56 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          value={settings.public_assistant_instructions}
          onChange={(event) => setSettings({ ...settings, public_assistant_instructions: event.target.value })}
        />
      </section>
      <section className={`${activeTab === "prompts" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="font-bold text-slate-900">پرامپت مربی ارتباط با مشتری</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">
              نقش، قواعد و نکاتی که مربی باید بررسی کند. قالب خروجی JSON توسط سیستم ثابت اضافه می‌شود و با ویرایش این متن خراب نمی‌شود. خالی‌کردن متن و ذخیره، پرامپت پیش‌فرض را برمی‌گرداند.
            </p>
          </div>
          <button type="button" className="btn-ghost shrink-0 text-xs" onClick={() => setSettings({ ...settings, coach_prompt: "" })}>بازگردانی پیش‌فرض</button>
        </div>
        <textarea
          className="input min-h-96 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          maxLength={100000}
          value={settings.coach_prompt}
          onChange={(event) => setSettings({ ...settings, coach_prompt: event.target.value })}
        />
      </section>
      <section className={`${activeTab === "prompts" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="font-bold text-slate-900">پرامپت صورت‌جلسهٔ جلسات</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">
              سبک و قواعد نگارش صورت‌جلسه. قالب خروجی JSON توسط سیستم ثابت اضافه می‌شود و با ویرایش این متن خراب نمی‌شود. دستور سفارشی هر سازمان بعد از این متن اضافه می‌شود. خالی‌کردن متن و ذخیره، پرامپت پیش‌فرض را برمی‌گرداند.
            </p>
          </div>
          <button type="button" className="btn-ghost shrink-0 text-xs" onClick={() => setSettings({ ...settings, meeting_prompt: "" })}>بازگردانی پیش‌فرض</button>
        </div>
        <textarea
          className="input min-h-96 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          maxLength={100000}
          value={settings.meeting_prompt}
          onChange={(event) => setSettings({ ...settings, meeting_prompt: event.target.value })}
        />
      </section>
      <button className="btn">
        {saving ? "در حال ذخیره…" : `ذخیره ${SETTINGS_TABS.find((tab) => tab.id === activeTab)?.label}`}
      </button>
    </form>
    </div>
  );
}
