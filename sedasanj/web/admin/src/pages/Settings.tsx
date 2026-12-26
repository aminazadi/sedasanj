import SocialAuth from "@cbi/web-shared/components/SocialAuth";
import SocialAuthSettings from "../components/SocialAuthSettings";
import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import SiteScriptsSettings from "../components/SiteScriptsSettings";
import StorageGiftSettings from "../components/StorageGiftSettings";
import StoragePlanSettings from "../components/StoragePlanSettings";
import { ErrorToast, useToast } from "../components/Toast";
import TwoFactorSettings from "../components/TwoFactorSettings";
import QuickDemoSettings from "../components/QuickDemoSettings";
import SiteContactSettings from "../components/SiteContactSettings";
import SmsTemplateSettings from "../components/SmsTemplateSettings";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import ThemeSwitch from "@cbi/web-shared/components/ThemeSwitch";
import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { fmt, request } from "../api";
import { hasSettingsForm, mergeSettingsDraft, resolveSettingsSection, settingsPatch, SETTINGS_GROUPS, type SettingsSection } from "./settings/sections";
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
// AISERVICE architectures that can decode Silero-VAD speech spans (TinyASR ships its own VAD).
const SILERO_ARCHITECTURES = new Set(["nemoCtc", "transducer", "fasterWhisper", "tinyasr"]);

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

const PINNED_TINYASR = "tinyasr-en-fa-v1";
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
        <div className="flex flex-wrap items-center gap-2 sm:flex-nowrap">
          <input
            id={id}
            className="input"
            dir="ltr"
            value={value}
            maxLength={200}
            placeholder="شناسه مدل (model-id)"
            onChange={(event) => onChange(event.target.value.trim())}
            required={required}
            pattern={String.raw`[^\s]+`}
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
          این مدل در فهرست بارگذاری‌شده از {sourceLabel} تأیید نشده است. پس از ذخیره، تنظیمات سرویس و شناسه مدل را بررسی کنید.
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
      {value.length === 0 && <p className="field-hint">مدلی در این فهرست انتخاب نشده است.</p>}
      <ol className="space-y-2">
        {value.map((modelId, index) => (
          <li key={modelId} className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-2 border border-slate-200 bg-canvas p-2 sm:flex">
            <span className="w-6 text-center text-xs text-slate-500">{fmt.int(index + 1)}</span>
            <span className="min-w-0 flex-1 text-sm">
              <span className="block break-all" dir="ltr">{modelId}</span>
              <span className="block text-xs text-slate-600">
                {index === 0 ? (min === 0 ? "پشتیبان اول" : "مدل اصلی") : `پشتیبان ${fmt.int(min === 0 ? index + 1 : index)}`}
                {!models.some((model) => model.id === modelId) ? " · تأییدنشده در کاتالوگ" : ""}
              </span>
            </span>
            <div className="col-span-2 flex flex-wrap justify-end gap-2">
              <button type="button" className="btn-ghost px-2" disabled={index === 0} onClick={() => move(index, -1)} aria-label={`انتقال ${modelId} به بالا`}>↑</button>
              <button type="button" className="btn-ghost px-2" disabled={index === value.length - 1} onClick={() => move(index, 1)} aria-label={`انتقال ${modelId} به پایین`}>↓</button>
              <button type="button" className="btn-ghost px-2 text-rose-700" disabled={value.length <= min} onClick={() => onChange(value.filter((item) => item !== modelId))} aria-label={`حذف ${modelId}`}>حذف</button>
            </div>
          </li>
        ))}
      </ol>
      <select id={id} className="input" value="" disabled={value.length >= max} onChange={(event) => event.target.value && onChange([...value, event.target.value])}>
        <option value="">افزودن مدل</option>
        {available.map((model) => <option key={model.id} value={model.id}>{modelOptionLabel(model)}</option>)}
      </select>
      <div className="flex flex-wrap items-center gap-2 sm:flex-nowrap">
        <input
          className="input min-w-0 sm:flex-1"
          aria-label="شناسه مدل سفارشی"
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
  return provider === "ninerouter_direct" || isBifrostProvider(provider) || provider === "openai_direct" || provider === "deepseek_direct";
}

function directValue(
  provider: string,
  bifrostValue: string,
  nineRouterValue: string,
  openaiValue: string,
  deepseekValue: string,
  localValue: string,
): string {
  if (provider === "bifrost_direct") return bifrostValue;
  if (provider === "ninerouter_direct") return nineRouterValue;
  if (provider === "openai_direct") return openaiValue;
  if (provider === "deepseek_direct") return deepseekValue;
  return localValue;
}

function directModels(
  provider: string,
  bifrostList: ProviderModel[],
  nineRouterList: ProviderModel[],
  openaiList: ProviderModel[],
  deepseekList: ProviderModel[],
  localList: ProviderModel[],
): ProviderModel[] {
  if (provider === "bifrost_direct") return bifrostList;
  if (provider === "ninerouter_direct") return nineRouterList;
  if (provider === "openai_direct") return openaiList;
  if (provider === "deepseek_direct") return deepseekList;
  return localList;
}

function directLabel(provider: string): string {
  if (provider === "bifrost_direct") return "Bifrost";
  if (provider === "ninerouter_direct") return "9Router";
  if (provider === "openai_direct") return "OpenAI";
  if (provider === "deepseek_direct") return "DeepSeek";
  return "AISERVICE";
}

function directPatch(
  provider: string,
  bifrostKey: string,
  nineRouterKey: string,
  openaiKey: string,
  deepseekKey: string,
  localKey: string,
  value: string,
): Partial<PlatformSettings> {
  const key =
    provider === "bifrost_direct" ? bifrostKey
    : provider === "ninerouter_direct" ? nineRouterKey
    : provider === "openai_direct" ? openaiKey
    : provider === "deepseek_direct" ? deepseekKey
    : localKey;
  return { [key]: value } as Partial<PlatformSettings>;
}

const routeCheckLabels: Record<string, string> = {
  contact_summary: "خلاصهٔ مخاطب تماس ورودی",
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

function routeStatusLabel(status: RouteCheckResult["capabilities"][number]["status"]) {
  return {
    ok: "مدل شناخته شد",
    local: "اجرای AISERVICE",
    unknown: "وضعیت مدل تأیید نشد",
    error: "خطا در مسیر؛ اتصال و شناسه مدل را بررسی کنید",
  }[status];
}

// The three provider destinations every model-backed capability can run on.
const PROVIDER_OPTIONS: Array<[PlatformSettings["analysis_provider"], string]> = [
  ["aiservice", "AISERVICE"],
  ["ninerouter_direct", "9Router مستقیم"],
  ["bifrost_direct", "Bifrost مستقیم"],
  ["openai_direct", "OpenAI مستقیم"],
  ["deepseek_direct", "DeepSeek مستقیم"],
];

const CHAIN_CAPABILITIES = ["asr", "analysis", "contact_summary"] as const;
type ChainCapability = (typeof CHAIN_CAPABILITIES)[number];

// ASR stores its provider under a different key than the chat capabilities.
const providerKeyFor = (capability: ChainCapability): keyof PlatformSettings =>
  capability === "asr" ? "asr_ai_provider" : (`${capability}_provider` as keyof PlatformSettings);

const CHAIN_PROVIDERS: Array<[ChainStep["provider"], string]> = [
  ["aiservice", "AISERVICE"],
  ["ninerouter_direct", "9Router مستقیم"],
  ["bifrost_direct", "Bifrost مستقیم"],
  ["openai_direct", "OpenAI مستقیم"],
  ["deepseek_direct", "DeepSeek مستقیم"],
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
  const notify = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = resolveSettingsSection(searchParams);
  const activeGroup = SETTINGS_GROUPS.find((group) => group.sections.some(([id]) => id === activeTab))!;
  const sectionLabel = activeGroup.sections.find(([id]) => id === activeTab)?.[1];
  function sectionParams(section: SettingsSection) {
    const next = new URLSearchParams(searchParams);
    next.set("tab", section);
    next.delete("capability");
    return next;
  }
  function openSection(section: SettingsSection) {
    setSearchParams(sectionParams(section));
  }
  useEffect(() => {
    if (window.scrollY > 0) window.scrollTo(0, 0);
  }, [activeTab]);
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
  const [openaiKeyDraft, setOpenaiKeyDraft] = useState("");
  const [openaiModels, setOpenaiModels] = useState<ProviderModel[]>([]);
  const [testingOpenai, setTestingOpenai] = useState(false);
  const [loadingOpenaiModels, setLoadingOpenaiModels] = useState(false);
  const [openaiCatalogueError, setOpenaiCatalogueError] = useState<string | null>(null);
  const [deepseekKeyDraft, setDeepseekKeyDraft] = useState("");
  const [deepseekModels, setDeepseekModels] = useState<ProviderModel[]>([]);
  const [testingDeepseek, setTestingDeepseek] = useState(false);
  const [loadingDeepseekModels, setLoadingDeepseekModels] = useState(false);
  const [deepseekCatalogueError, setDeepseekCatalogueError] = useState<string | null>(null);
  const [testingNineRouter, setTestingNineRouter] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loadingModels, setLoadingModels] = useState(false);
  const [loadingNineRouterModels, setLoadingNineRouterModels] = useState(false);
  const [loadingBifrostModels, setLoadingBifrostModels] = useState(false);
  const [nineRouterCatalogueError, setNineRouterCatalogueError] = useState<string | null>(null);
  const [bifrostCatalogueError, setBifrostCatalogueError] = useState<string | null>(null);
  const [testingCorrection, setTestingCorrection] = useState(false);
  const [knowledge, setKnowledge] = useState<AssistantKnowledgeStatus | null>(null);
  const [routeCheck, setRouteCheck] = useState<RouteCheckResult | null>(null);
  const [checkingRoutes, setCheckingRoutes] = useState(false);
  const [retryingKnowledge, setRetryingKnowledge] = useState(false);

  async function loadKnowledge() {
    try {
      setKnowledge(await request<AssistantKnowledgeStatus>("/v1/admin/assistant/knowledge-status"));
    } catch (err) {
      notify((err as Error).message, "error");
    }
  }

  async function checkRoutes() {
    setCheckingRoutes(true);
    try {
      setRouteCheck(await request<RouteCheckResult>("/v1/admin/route-check", { method: "POST" }));
      notify("بررسی مسیرها انجام شد. نتیجه را در جدول ببینید.", "info");
    } catch (err) {
      notify((err as Error).message, "error");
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
    setLoadingNineRouterModels(true);
    setNineRouterCatalogueError(null);
    try {
      const kinds = ["chat", "stt", "embedding"];
      const results = await Promise.allSettled(kinds.map((kind) =>
        request<ProviderModel[]>(`/v1/admin/ninerouter/models?kind=${kind}`, useDraft
          ? { method: "POST", body: connectionDraft() } : undefined),
      ));
      const received = results.flatMap((result) => result.status === "fulfilled" ? result.value : []);
      if (!useDraft) setNineRouterModels(received);
      else notify(`${fmt.int(received.length)} مدل با تنظیمات فعلی فرم دریافت شد. انتخاب‌گرهای مدل از اتصال ذخیره‌شده استفاده می‌کنند.`);
      const failures = results.flatMap((result, index) => result.status === "rejected"
        ? [`${kinds[index]}: ${(result.reason as Error).message}`] : []);
      if (failures.length) setNineRouterCatalogueError(failures.join("؛ "));
    } finally {
      setLoadingNineRouterModels(false);
    }
  }

  async function testNineRouter() {
    setTestingNineRouter(true);
    try {
      await request("/v1/admin/ninerouter/test", { method: "POST", body: connectionDraft() });
      notify("اتصال مستقیم 9Router با موفقیت بررسی شد.");
    } catch (err) {
      notify((err as Error).message, "error");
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
    setLoadingBifrostModels(true);
    setBifrostCatalogueError(null);
    try {
      const kinds = ["chat", "stt", "embedding"];
      const results = await Promise.allSettled(kinds.map((kind) =>
        request<ProviderModel[]>(`/v1/admin/bifrost/models?kind=${kind}`, useDraft
          ? { method: "POST", body: bifrostDraft() } : undefined),
      ));
      const received = results.flatMap((result) => result.status === "fulfilled" ? result.value : []);
      if (!useDraft) setBifrostModels(received);
      else notify(`${fmt.int(received.length)} مدل با تنظیمات فعلی فرم دریافت شد. انتخاب‌گرهای مدل از اتصال ذخیره‌شده استفاده می‌کنند.`);
      const failures = results.flatMap((result, index) => result.status === "rejected"
        ? [`bifrost ${kinds[index]}: ${(result.reason as Error).message}`] : []);
      if (failures.length) setBifrostCatalogueError(failures.join("؛ "));
    } finally {
      setLoadingBifrostModels(false);
    }
  }

  async function testBifrost() {
    setTestingBifrost(true);
    try {
      await request("/v1/admin/bifrost/test", { method: "POST", body: bifrostDraft() });
      notify("اتصال Bifrost با موفقیت بررسی شد.");
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setTestingBifrost(false);
    }
  }

  function openaiDraft() {
    return {
      openai_base_url: settings?.openai_base_url,
      openai_connect_timeout_seconds: settings?.openai_connect_timeout_seconds,
      openai_read_timeout_seconds: settings?.openai_read_timeout_seconds,
      ...(openaiKeyDraft.trim() ? { openai_api_key: normalizeApiKey(openaiKeyDraft) } : {}),
    };
  }

  async function loadOpenaiModels(useDraft = true) {
    setLoadingOpenaiModels(true);
    setOpenaiCatalogueError(null);
    try {
      const kinds = ["chat", "stt", "embedding"];
      const results = await Promise.allSettled(kinds.map((kind) =>
        request<ProviderModel[]>(`/v1/admin/openai/models?kind=${kind}`, useDraft
          ? { method: "POST", body: openaiDraft() } : undefined),
      ));
      const received = results.flatMap((result) => result.status === "fulfilled" ? result.value : []);
      if (!useDraft) setOpenaiModels(received);
      else notify(`${fmt.int(received.length)} مدل با تنظیمات فعلی فرم دریافت شد. انتخاب‌گرهای مدل از اتصال ذخیره‌شده استفاده می‌کنند.`);
      const failures = results.flatMap((result, index) => result.status === "rejected"
        ? [`openai ${kinds[index]}: ${(result.reason as Error).message}`] : []);
      if (failures.length) setOpenaiCatalogueError(failures.join("؛ "));
    } finally {
      setLoadingOpenaiModels(false);
    }
  }

  async function testOpenai() {
    setTestingOpenai(true);
    try {
      await request("/v1/admin/openai/test", { method: "POST", body: openaiDraft() });
      notify("اتصال OpenAI با موفقیت بررسی شد.");
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setTestingOpenai(false);
    }
  }

  function deepseekDraft() {
    return {
      deepseek_base_url: settings?.deepseek_base_url,
      deepseek_connect_timeout_seconds: settings?.deepseek_connect_timeout_seconds,
      deepseek_read_timeout_seconds: settings?.deepseek_read_timeout_seconds,
      ...(deepseekKeyDraft.trim() ? { deepseek_api_key: normalizeApiKey(deepseekKeyDraft) } : {}),
    };
  }

  async function loadDeepseekModels(useDraft = true) {
    setLoadingDeepseekModels(true);
    setDeepseekCatalogueError(null);
    try {
      const kinds = ["chat", "stt", "embedding"];
      const results = await Promise.allSettled(kinds.map((kind) =>
        request<ProviderModel[]>(`/v1/admin/deepseek/models?kind=${kind}`, useDraft
          ? { method: "POST", body: deepseekDraft() } : undefined),
      ));
      const received = results.flatMap((result) => result.status === "fulfilled" ? result.value : []);
      if (!useDraft) setDeepseekModels(received);
      else notify(`${fmt.int(received.length)} مدل با تنظیمات فعلی فرم دریافت شد. انتخاب‌گرهای مدل از اتصال ذخیره‌شده استفاده می‌کنند.`);
      const failures = results.flatMap((result, index) => result.status === "rejected"
        ? [`deepseek ${kinds[index]}: ${(result.reason as Error).message}`] : []);
      if (failures.length) setDeepseekCatalogueError(failures.join("؛ "));
    } finally {
      setLoadingDeepseekModels(false);
    }
  }

  async function testDeepseek() {
    setTestingDeepseek(true);
    try {
      await request("/v1/admin/deepseek/test", { method: "POST", body: deepseekDraft() });
      notify("اتصال DeepSeek با موفقیت بررسی شد.");
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setTestingDeepseek(false);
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
        if (data.openai_api_key_configured) void loadOpenaiModels(false);
        if (data.deepseek_api_key_configured) void loadDeepseekModels(false);
      })
      .catch((err) => setLoadError(err.message));
  }, []);
  useEffect(() => { if (activeTab === "assistant") void loadKnowledge(); }, [activeTab]);

  const asrModels = useMemo(
    () => models.filter((model) => model.kind === "asr"),
    [models],
  );
  const localAsrModels = useMemo(() => {
    // The remote catalog's installation status says nothing about the CPU worker.
    const catalog = new Map(asrModels
      .filter(model => model.id.toLowerCase().includes("tinyasr"))
      .map(model => [model.id, model.display_name || model.id] as const));
    if (!catalog.has(PINNED_TINYASR)) catalog.set(PINNED_TINYASR, PINNED_TINYASR);
    return catalog;
  }, [asrModels]);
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
  // Silero-VAD spans can be decoded by sherpa (Shenava), faster-whisper and TinyASR models.
  const sileroAsrModels = useMemo(
    () => asrModels.filter((model) => model.architecture !== null && SILERO_ARCHITECTURES.has(model.architecture)),
    [asrModels],
  );
  const nineRouterAsrModels = useMemo(() => nineRouterModels.filter((model) => model.kind === "asr"), [nineRouterModels]);
  const bifrostAsrModels = useMemo(() => bifrostModels.filter((model) => model.kind === "asr"), [bifrostModels]);
  const bifrostEmbeddingModels = useMemo(() => bifrostModels.filter((model) => model.kind === "embedding"), [bifrostModels]);
  const nineRouterLlmModels = useMemo(() => nineRouterModels.filter((model) => LLM_KINDS.has(model.kind)), [nineRouterModels]);
  const bifrostLlmModels = useMemo(() => bifrostModels.filter((model) => LLM_KINDS.has(model.kind)), [bifrostModels]);
  const openaiAsrModels = useMemo(() => openaiModels.filter((model) => model.kind === "asr"), [openaiModels]);
  const openaiEmbeddingModels = useMemo(() => openaiModels.filter((model) => model.kind === "embedding"), [openaiModels]);
  const openaiLlmModels = useMemo(() => openaiModels.filter((model) => LLM_KINDS.has(model.kind)), [openaiModels]);
  const deepseekAsrModels = useMemo(() => deepseekModels.filter((model) => model.kind === "asr"), [deepseekModels]);
  const deepseekEmbeddingModels = useMemo(() => deepseekModels.filter((model) => model.kind === "embedding"), [deepseekModels]);
  const deepseekLlmModels = useMemo(() => deepseekModels.filter((model) => LLM_KINDS.has(model.kind)), [deepseekModels]);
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
    if (saving) return;
    // Hidden tab fields must not block the active tab's submission.
    const invalidField = Array.from(event.currentTarget.elements).find((element) =>
      (element instanceof HTMLInputElement || element instanceof HTMLSelectElement || element instanceof HTMLTextAreaElement)
      && element.getClientRects().length > 0 && !element.checkValidity(),
    ) as HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement | undefined;
    if (invalidField) {
      notify(invalidField.validationMessage || "مقدار واردشده معتبر نیست. مقدار فیلد را بررسی کنید و دوباره ذخیره کنید.", "error");
      invalidField.focus();
      return;
    }
    try {
      setSaving(true);
      const body = settingsPatch(activeTab, settings, savedSettings);
      if (activeTab === "connection" && apiKeyDraft.trim()) body.api_key = normalizeApiKey(apiKeyDraft);
      if (activeTab === "ninerouter" && nineRouterKeyDraft.trim()) body.ninerouter_api_key = normalizeApiKey(nineRouterKeyDraft);
      if (activeTab === "bifrost" && bifrostKeyDraft.trim()) body.bifrost_api_key = normalizeApiKey(bifrostKeyDraft);
      if (activeTab === "openai" && openaiKeyDraft.trim()) body.openai_api_key = normalizeApiKey(openaiKeyDraft);
      if (activeTab === "deepseek" && deepseekKeyDraft.trim()) body.deepseek_api_key = normalizeApiKey(deepseekKeyDraft);
      if (Object.hasOwn(body, "extract_prompt") && settings.prompt_version !== "extract-fa-v3") {
        notify("برای ذخیره پرامپت ویرایش‌شده، نسخه extract-fa-v3 را انتخاب کنید یا متن را به مقدار ذخیره‌شده برگردانید.", "error");
        return;
      }
      const chainKey = activeTab === "asr" ? "asr_chain" : activeTab === "analysis" ? "analysis_chain" : activeTab === "contact_summary" ? "contact_summary_chain" : null;
      if (chainKey && Object.hasOwn(body, chainKey)) {
        const steps = parseChain(settings[chainKey]);
        const unique = new Set(steps.map(({ provider, model }) => JSON.stringify([provider, model.trim()])));
        if (unique.size < steps.length) {
          notify("مسیر تکراری در زنجیره وجود دارد. مدل یا سرویس مسیر را تغییر دهید.", "error");
          return;
        }
      }
      if (Object.hasOwn(body, "call_asr_telephony_threshold")) {
        const threshold = settings.call_asr_telephony_threshold;
        if (threshold !== null && !(threshold > 0 && threshold < 1)) {
          notify("برای آستانه تلفنی عددی بزرگ‌تر از صفر و کوچک‌تر از یک وارد کنید یا فیلد را برای استفاده از پیش‌فرض خالی بگذارید.", "error");
          return;
        }
      }
      if (!Object.keys(body).length) {
        notify("تغییری برای ذخیره وجود ندارد.", "info");
        return;
      }
      const saved = await request<PlatformSettings>("/v1/admin/settings", {
        method: "PATCH",
        body,
      });
      setSavedSettings(saved);
      setSettings((current) => current ? mergeSettingsDraft(current, settings, savedSettings, saved, body) : saved);
      if (activeTab === "connection") {
        setApiKeyDraft((current) => current === apiKeyDraft ? "" : current);
        if (saved.api_key_configured) void loadModels();
      } else if (activeTab === "ninerouter") {
        setNineRouterKeyDraft((current) => current === nineRouterKeyDraft ? "" : current);
        if (saved.ninerouter_api_key_configured) void loadNineRouterModels(false);
      } else if (activeTab === "bifrost") {
        setBifrostKeyDraft((current) => current === bifrostKeyDraft ? "" : current);
        if (saved.bifrost_api_key_configured) void loadBifrostModels(false);
      } else if (activeTab === "openai") {
        setOpenaiKeyDraft((current) => current === openaiKeyDraft ? "" : current);
        if (saved.openai_api_key_configured) void loadOpenaiModels(false);
      } else if (activeTab === "deepseek") {
        setDeepseekKeyDraft((current) => current === deepseekKeyDraft ? "" : current);
        if (saved.deepseek_api_key_configured) void loadDeepseekModels(false);
      }
      setRouteCheck(null);
      notify("ذخیره شد.");
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setSaving(false);
    }
  }

  async function testCorrection() {
    setTestingCorrection(true);
    try {
      const result = await request<{ status: string; stages: Array<{ stage: string; status: string }> }>("/v1/admin/settings/test-correction", { method: "POST" });
      const stageLabels: Record<string, string> = { submit: "ارسال درخواست", provider: "پاسخ مدل", validation: "اعتبارسنجی پاسخ" };
      const statusLabels: Record<string, string> = {
        succeeded: "موفق", partially_succeeded: "موفقیت جزئی", running: "در حال پردازش",
        pending: "در انتظار", queued: "در صف", failed: "ناموفق", cancelled: "لغوشده",
      };
      const stages = result.stages.map(({ stage, status }) => `${stageLabels[stage] ?? stage} (${statusLabels[status] ?? status})`);
      const summary = result.status === "running"
        ? "آزمون هنوز در سرویس در حال اجراست. وضعیت کار را در سرویس بررسی کنید."
        : `نتیجه آزمون: ${statusLabels[result.status] ?? result.status}`;
      const tone = result.status === "succeeded" ? "success"
        : result.status === "failed" ? "error" : "warning";
      notify([summary, ...stages].join(" · "), tone);
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setTestingCorrection(false);
    }
  }

  async function retryKnowledge() {
    setRetryingKnowledge(true);
    try {
      const result = await request<{ processed: number }>("/v1/admin/assistant/knowledge-retry", { method: "POST", body: { failed_only: true } });
      notify(`${fmt.int(result.processed)} رکورد دوباره پردازش شد.`);
      await loadKnowledge();
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setRetryingKnowledge(false);
    }
  }

  if (!settings) return loadError ? <ErrorBox message={loadError} /> : <Loading />;
  const secretDrafts: Partial<Record<SettingsSection, string>> = {
    connection: apiKeyDraft, ninerouter: nineRouterKeyDraft, bifrost: bifrostKeyDraft,
  };
  const sectionIsDirty = (id: SettingsSection) =>
    Boolean(secretDrafts[id]?.trim()) || Object.keys(settingsPatch(id, settings, savedSettings)).length > 0;
  const dirty = sectionIsDirty(activeTab);
  return (
    <div className="w-full min-w-0 space-y-5">
      <header>
        <h1 className="text-2xl font-bold">تنظیمات سامانه</h1>
      </header>
      <div className="card space-y-4">
        <div className="space-y-3 sm:hidden">
          <div>
            <label className="label" htmlFor="mobile-settings-group">گروه تنظیمات</label>
            <select id="mobile-settings-group" className="input" value={activeGroup.sections[0][0]}
              onChange={(event) => openSection(event.target.value as SettingsSection)}>
              {SETTINGS_GROUPS.map((group) => (
                <option key={group.label} value={group.sections[0][0]}>{group.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="mobile-settings-section">بخش تنظیمات</label>
            <select id="mobile-settings-section" className="input" value={activeTab}
              onChange={(event) => openSection(event.target.value as SettingsSection)}>
              {activeGroup.sections.map(([id, label]) => (
                <option key={id} value={id}>{label}{sectionIsDirty(id) ? " · ذخیره‌نشده" : ""}</option>
              ))}
            </select>
          </div>
        </div>
        <nav aria-label="گروه‌های تنظیمات" className="hidden gap-2 border-b border-slate-200 pb-4 sm:grid sm:grid-cols-3 xl:grid-cols-5">
          {SETTINGS_GROUPS.map((group) => (
            <Link key={group.label} to={{ search: `?${sectionParams(group.sections[0][0])}` }}
              aria-current={group === activeGroup ? "true" : undefined}
              className="settings-nav-link border border-slate-200 text-sm font-medium hover:border-[var(--color-primary)]">
              {group.label}
            </Link>
          ))}
        </nav>
        <nav aria-label="بخش‌های تنظیمات" className="hidden flex-wrap gap-1 sm:flex">
          {activeGroup.sections.map(([id, label]) => (
            <Link key={id} to={{ search: `?${sectionParams(id)}` }}
              aria-current={id === activeTab ? "page" : undefined}
              className="settings-nav-link gap-2 text-sm hover:underline">
              {label}
              {sectionIsDirty(id) && (
                <span aria-label="تغییرات ذخیره‌نشده" role="img" className="size-2 bg-amber-500" />
              )}
            </Link>
          ))}
        </nav>
      </div>

      {activeTab === "appearance" && (
      <div className="card flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-bold text-slate-900">ظاهر برنامه</h2>
          <p className="mt-1 text-sm text-slate-500">روشن، تاریک یا پیروی از تنظیمات مرورگر؛ فقط برای همین دستگاه.</p>
        </div>
        <ThemeSwitch />
      </div>
      )}
    {activeTab === "security" ? <>
      <TwoFactorSettings />
      <SocialAuth request={request} surface="staff" accountPath="/v1/admin/auth/social-links" />
    </> : null}
    {activeTab === "social-auth" ? <SocialAuthSettings /> : null}
    {activeTab === "quick-demo" ? <QuickDemoSettings /> : null}
    {activeTab === "sms-templates" ? <SmsTemplateSettings /> : null}
    {activeTab === "site-contact" ? <SiteContactSettings /> : null}
    {activeTab === "site-scripts" ? <SiteScriptsSettings /> : null}
    {activeTab === "storage-gifts" ? <StorageGiftSettings /> : null}
    {activeTab === "storage-plans" ? <StoragePlanSettings /> : null}
    <form aria-label={sectionLabel} className={hasSettingsForm(activeTab) ? "card space-y-5" : "hidden"}
      noValidate onSubmit={save}>

      <div className={activeTab === "connection" ? "" : "hidden"}>
        <h2 className="mb-3 font-bold">اتصال AISERVICE</h2>
        <label className="label" htmlFor="aiservice-api-key">کلید API مشترک AISERVICE</label>
        <PasswordInput id="aiservice-api-key"
          className="input"
          dir="ltr"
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

      <div className={`${activeTab === "connection" ? "flex" : "hidden"} items-center justify-between gap-2`}>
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
      <ErrorToast message={modelsError} />
      {(activeTab === "connection") && models.length ? (
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {Object.entries(KIND_LABELS).map(([kind, label]) => (
            <div key={kind} className="border border-slate-200 bg-canvas p-3">
              <div className="text-xs text-slate-500">{label}</div>
              <div className="mt-1 text-lg font-bold text-slate-900">{fmt.int(modelCounts[kind] || 0)}</div>
            </div>
          ))}
        </div>
      ) : null}

      <section className={`${activeTab === "ninerouter" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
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
          <PasswordInput id="ninerouter-api-key" className="input" dir="ltr" autoComplete="off" value={nineRouterKeyDraft} onChange={(event) => setNineRouterKeyDraft(event.target.value)} placeholder={settings.ninerouter_api_key_configured ? `کلید فعلی: ${settings.ninerouter_api_key_hint || "••••"} (برای تغییر بنویسید)` : "9r_..."} />
          <p className="mt-1 text-xs text-slate-500">کلید با PLATFORM_SECRETS_KEY رمزگذاری می‌شود و مقدار کامل آن هرگز به مرورگر بازگردانده نمی‌شود.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label" htmlFor="ninerouter-connect-timeout-seconds">مهلت اتصال (ثانیه)</label><input id="ninerouter-connect-timeout-seconds" className="input" type="number" min="1" max="60" value={settings.ninerouter_connect_timeout_seconds} onChange={(event) => setSettings({ ...settings, ninerouter_connect_timeout_seconds: Number(event.target.value) })} /></div>
          <div><label className="label" htmlFor="ninerouter-read-timeout-seconds">مهلت پاسخ (ثانیه)</label><input id="ninerouter-read-timeout-seconds" className="input" type="number" min="10" max="3600" value={settings.ninerouter_read_timeout_seconds} onChange={(event) => setSettings({ ...settings, ninerouter_read_timeout_seconds: Number(event.target.value) })} /></div>
        </div>
        <p className="field-hint">آزمایش و بازیابی مدل با مقادیر فعلی همین فرم انجام می‌شوند.</p>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-ghost" disabled={(!settings.ninerouter_api_key_configured && !nineRouterKeyDraft.trim()) || testingNineRouter} onClick={() => void testNineRouter()}>{testingNineRouter ? "در حال آزمایش…" : "آزمایش اتصال مستقیم"}</button>
          <button type="button" className="btn-ghost" disabled={(!settings.ninerouter_api_key_configured && !nineRouterKeyDraft.trim()) || loadingNineRouterModels} onClick={() => void loadNineRouterModels()}>بازیابی مدل‌های 9Router</button>
        </div>
        <ErrorToast message={nineRouterCatalogueError} />
        <p className="field-hint">{fmt.int(nineRouterModels.length)} مدل از اتصال ذخیره‌شده 9Router دریافت شده است.</p>
      </section>

      <section className={`${activeTab === "bifrost" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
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
          <PasswordInput id="bifrost-api-key" className="input" dir="ltr" autoComplete="off" value={bifrostKeyDraft} onChange={(event) => setBifrostKeyDraft(event.target.value)} placeholder={settings.bifrost_api_key_configured ? `کلید فعلی: ${settings.bifrost_api_key_hint || "••••"} (برای تغییر بنویسید)` : "sk-bf-..."} />
          <p className="mt-1 text-xs text-slate-500">کلید با PLATFORM_SECRETS_KEY رمزگذاری می‌شود و مقدار کامل آن هرگز به مرورگر بازگردانده نمی‌شود.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label" htmlFor="bifrost-connect-timeout-seconds">مهلت اتصال (ثانیه)</label><input id="bifrost-connect-timeout-seconds" className="input" type="number" min="1" max="60" value={settings.bifrost_connect_timeout_seconds} onChange={(event) => setSettings({ ...settings, bifrost_connect_timeout_seconds: Number(event.target.value) })} /></div>
          <div><label className="label" htmlFor="bifrost-read-timeout-seconds">مهلت پاسخ (ثانیه)</label><input id="bifrost-read-timeout-seconds" className="input" type="number" min="10" max="3600" value={settings.bifrost_read_timeout_seconds} onChange={(event) => setSettings({ ...settings, bifrost_read_timeout_seconds: Number(event.target.value) })} /></div>
        </div>
        <p className="field-hint">آزمایش و بازیابی مدل با مقادیر فعلی همین فرم انجام می‌شوند.</p>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-ghost" disabled={(!settings.bifrost_api_key_configured && !bifrostKeyDraft.trim()) || testingBifrost} onClick={() => void testBifrost()}>{testingBifrost ? "در حال آزمایش…" : "آزمایش اتصال Bifrost"}</button>
          <button type="button" className="btn-ghost" disabled={(!settings.bifrost_api_key_configured && !bifrostKeyDraft.trim()) || loadingBifrostModels} onClick={() => void loadBifrostModels()}>بازیابی مدل‌های Bifrost</button>
        </div>
        <ErrorToast message={bifrostCatalogueError} />
        <p className="field-hint">{fmt.int(bifrostModels.length)} مدل از اتصال ذخیره‌شده Bifrost دریافت شده است.</p>
      </section>

      <section className={`${activeTab === "openai" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">اتصال مستقیم OpenAI</h2>
          <ErrorBox message={settings.openai_configuration_error || null} />
          <p className="mt-1 text-xs leading-6 text-slate-500">OpenAI یک گیت‌وی مستقیم است و کلید سرویس‌دهنده را خودش دارد.</p>
        </div>
        <div>
          <label className="label" htmlFor="openai-base-url">آدرس پایه OpenAI</label>
          <input id="openai-base-url" className="input" dir="ltr" type="url" value={settings.openai_base_url} onChange={(event) => setSettings({ ...settings, openai_base_url: event.target.value })} placeholder="https://api.openai.com" />
        </div>
        <div>
          <label className="label" htmlFor="openai-api-key">کلید API OpenAI</label>
          <PasswordInput id="openai-api-key" className="input" dir="ltr" autoComplete="off" value={openaiKeyDraft} onChange={(event) => setOpenaiKeyDraft(event.target.value)} placeholder={settings.openai_api_key_configured ? `کلید فعلی: ${settings.openai_api_key_hint || "••••"} (برای تغییر بنویسید)` : "sk-..."} />
          <p className="mt-1 text-xs text-slate-500">کلید با PLATFORM_SECRETS_KEY رمزگذاری می‌شود و مقدار کامل آن هرگز به مرورگر بازگردانده نمی‌شود.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label" htmlFor="openai-connect-timeout-seconds">مهلت اتصال (ثانیه)</label><input id="openai-connect-timeout-seconds" className="input" type="number" min="1" max="60" value={settings.openai_connect_timeout_seconds} onChange={(event) => setSettings({ ...settings, openai_connect_timeout_seconds: Number(event.target.value) })} /></div>
          <div><label className="label" htmlFor="openai-read-timeout-seconds">مهلت پاسخ (ثانیه)</label><input id="openai-read-timeout-seconds" className="input" type="number" min="10" max="3600" value={settings.openai_read_timeout_seconds} onChange={(event) => setSettings({ ...settings, openai_read_timeout_seconds: Number(event.target.value) })} /></div>
        </div>
        <p className="field-hint">آزمایش و بازیابی مدل با مقادیر فعلی همین فرم انجام می‌شوند.</p>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-ghost" disabled={(!settings.openai_api_key_configured && !openaiKeyDraft.trim()) || testingOpenai} onClick={() => void testOpenai()}>{testingOpenai ? "در حال آزمایش…" : "آزمایش اتصال OpenAI"}</button>
          <button type="button" className="btn-ghost" disabled={(!settings.openai_api_key_configured && !openaiKeyDraft.trim()) || loadingOpenaiModels} onClick={() => void loadOpenaiModels()}>بازیابی مدل‌های OpenAI</button>
        </div>
        <ErrorToast message={openaiCatalogueError} />
        <p className="field-hint">{fmt.int(openaiModels.length)} مدل از اتصال ذخیره‌شده OpenAI دریافت شده است.</p>
      </section>

      <section className={`${activeTab === "deepseek" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 className="font-bold text-slate-900">اتصال مستقیم DeepSeek</h2>
          <ErrorBox message={settings.deepseek_configuration_error || null} />
          <p className="mt-1 text-xs leading-6 text-slate-500">DeepSeek یک گیت‌وی مستقیم است و کلید سرویس‌دهنده را خودش دارد.</p>
        </div>
        <div>
          <label className="label" htmlFor="deepseek-base-url">آدرس پایه DeepSeek</label>
          <input id="deepseek-base-url" className="input" dir="ltr" type="url" value={settings.deepseek_base_url} onChange={(event) => setSettings({ ...settings, deepseek_base_url: event.target.value })} placeholder="https://api.deepseek.com" />
        </div>
        <div>
          <label className="label" htmlFor="deepseek-api-key">کلید API DeepSeek</label>
          <PasswordInput id="deepseek-api-key" className="input" dir="ltr" autoComplete="off" value={deepseekKeyDraft} onChange={(event) => setDeepseekKeyDraft(event.target.value)} placeholder={settings.deepseek_api_key_configured ? `کلید فعلی: ${settings.deepseek_api_key_hint || "••••"} (برای تغییر بنویسید)` : "sk-..."} />
          <p className="mt-1 text-xs text-slate-500">کلید با PLATFORM_SECRETS_KEY رمزگذاری می‌شود و مقدار کامل آن هرگز به مرورگر بازگردانده نمی‌شود.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label" htmlFor="deepseek-connect-timeout-seconds">مهلت اتصال (ثانیه)</label><input id="deepseek-connect-timeout-seconds" className="input" type="number" min="1" max="60" value={settings.deepseek_connect_timeout_seconds} onChange={(event) => setSettings({ ...settings, deepseek_connect_timeout_seconds: Number(event.target.value) })} /></div>
          <div><label className="label" htmlFor="deepseek-read-timeout-seconds">مهلت پاسخ (ثانیه)</label><input id="deepseek-read-timeout-seconds" className="input" type="number" min="10" max="3600" value={settings.deepseek_read_timeout_seconds} onChange={(event) => setSettings({ ...settings, deepseek_read_timeout_seconds: Number(event.target.value) })} /></div>
        </div>
        <p className="field-hint">آزمایش و بازیابی مدل با مقادیر فعلی همین فرم انجام می‌شوند.</p>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-ghost" disabled={(!settings.deepseek_api_key_configured && !deepseekKeyDraft.trim()) || testingDeepseek} onClick={() => void testDeepseek()}>{testingDeepseek ? "در حال آزمایش…" : "آزمایش اتصال DeepSeek"}</button>
          <button type="button" className="btn-ghost" disabled={(!settings.deepseek_api_key_configured && !deepseekKeyDraft.trim()) || loadingDeepseekModels} onClick={() => void loadDeepseekModels()}>بازیابی مدل‌های DeepSeek</button>
        </div>
        <ErrorToast message={deepseekCatalogueError} />
        <p className="field-hint">{fmt.int(deepseekModels.length)} مدل از اتصال ذخیره‌شده DeepSeek دریافت شده است.</p>
      </section>

      <section className={`${activeTab === "asr" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-asr" className="font-bold text-slate-900">سرویس پیاده‌سازی صوت</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            ارائه‌دهنده ASR مستقل از سرویس تحلیل متن انتخاب می‌شود.
          </p>
        </div>
        <div>
          <label className="label" htmlFor="asr-provider">مسیر اجرای ASR</label>
          <select id="asr-provider" className="input" value={settings.asr_ai_provider}
            onChange={(event) => {
              const provider = event.target.value as PlatformSettings["asr_ai_provider"];
              setSettings({ ...settings, asr_ai_provider: provider,
                asr_model: provider === "local" && !settings.asr_model.toLowerCase().includes("tinyasr")
                  ? PINNED_TINYASR : settings.asr_model });
            }}>
            <option value="local" disabled={!settings.local_asr_available}
              title={settings.local_asr_available ? undefined : "اجرای محلی روی این سرور در دسترس نیست"}>محلی (TinyASR)</option>
            {PROVIDER_OPTIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </div>
        {settings.asr_ai_provider === "local" ? (
          <div className="space-y-2 border-s-2 border-current ps-4">
            <label htmlFor="local-asr-model" className="label">مدل محلی TinyASR</label>
            <select id="local-asr-model" className="input" dir="ltr" required value={settings.asr_model}
              onChange={event => setSettings({ ...settings, asr_model: event.target.value })}>
              {!localAsrModels.has(settings.asr_model) && <option value={settings.asr_model}>{settings.asr_model}</option>}
              {Array.from(localAsrModels, ([id, label]) => <option key={id} value={id}>{label}</option>)}
            </select>
            <p className="text-xs leading-6">تبدیل گفتار روی CPU محلی با نسخهٔ تثبیت‌شدهٔ مدل TinyASR اجرا می‌شود. مدل باید روی پردازشگر نصب باشد. مسیرهای جایگزین شبکه در این حالت غیرفعال‌اند.</p>
            {!settings.local_asr_available && <p role="alert">اجرای محلی در دسترس نیست. موتور محلی را روی سرور فعال کنید یا مسیر دیگری انتخاب کنید.</p>}
          </div>
        ) : <>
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
              disabled={settings.call_asr_mode !== "vad_segment"}
              onChange={(event) => setSettings({ ...settings, call_asr_profile: event.target.value as PlatformSettings["call_asr_profile"] })}>
              <option value="jalase_negar">جلسه‌نگار</option>
              <option value="telephony">تلفنی</option>
            </select>
            <label className="label mt-2" htmlFor="call-asr-threshold">آستانه تشخیص گفتار در پروفایل تلفنی</label>
            <input id="call-asr-threshold" className="input rounded-none" dir="ltr" type="number" step="any"
              placeholder="0.35" value={settings.call_asr_telephony_threshold ?? ""}
              disabled={settings.call_asr_mode !== "vad_segment" || settings.call_asr_profile !== "telephony"}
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
        <ModelSelect
          id="asr-model"
          label={isDirectProvider(settings.asr_ai_provider) ? "مدل تبدیل صوت روی این پروایدر" : "مدل پیاده‌سازی صوت (ASR)"}
          value={directValue(settings.asr_ai_provider, settings.bifrost_asr_model, settings.ninerouter_asr_model, settings.openai_asr_model, settings.deepseek_asr_model, settings.asr_model)}
          models={directModels(settings.asr_ai_provider, bifrostAsrModels, nineRouterAsrModels, openaiAsrModels, deepseekAsrModels, asrModels)}
          sourceLabel={directLabel(settings.asr_ai_provider)}
          onChange={(value) => setSettings({ ...settings, ...directPatch(settings.asr_ai_provider, "bifrost_asr_model", "ninerouter_asr_model", "openai_asr_model", "deepseek_asr_model", "asr_model", value) })}
        />
        {isDirectProvider(settings.asr_ai_provider) ? (
          <div><label className="label" htmlFor="ninerouter-direct-asr-prompt">پرامپت مستقیم ASR</label><textarea id="ninerouter-direct-asr-prompt" className="input min-h-32 resize-y" maxLength={20000} value={settings.ninerouter_direct_asr_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_asr_prompt: event.target.value })} /></div>
        ) : null}
        <div className="flex items-center justify-between gap-3">
          <span className="text-xs text-slate-500" dir="ltr">/v1/audio/transcriptions</span>
          <span className="text-xs text-slate-500">
            {isDirectProvider(settings.asr_ai_provider)
              ? `فایل مستقیماً به ${directLabel(settings.asr_ai_provider)} می‌رود.`
              : "روی سرویس هوش مصنوعی (AISERVICE) اجرا می‌شود."}
          </span>
        </div>
        </>}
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
            <label className="label" htmlFor="audio-denoiser-model">مدل حذف نویز</label>
            <select id="audio-denoiser-model"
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
            <label className="label" htmlFor="audio-enhancement-model">مدل بهبود کیفیت</label>
            <select id="audio-enhancement-model"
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
                <label className="label" htmlFor="audio-target-loudness-lufs">بلندی هدف هر کانال (LUFS)</label>
                <input id="audio-target-loudness-lufs"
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
                <label className="label" htmlFor="audio-max-gain-db">حداکثر تقویت (dB)</label>
                <input id="audio-max-gain-db"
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
            <div><label className="label" htmlFor="turn-min-seconds">حداقل نوبت (ثانیه)</label><input id="turn-min-seconds" className="input" type="number" min="0.1" max="3" step="any" value={settings.turn_min_seconds} onChange={(event) => setSettings({ ...settings, turn_min_seconds: Number(event.target.value) })} /></div>
            <div><label className="label" htmlFor="turn-padding-seconds">حاشیه نوبت (ثانیه)</label><input id="turn-padding-seconds" className="input" type="number" min="0" max="1" step="any" value={settings.turn_padding_seconds} onChange={(event) => setSettings({ ...settings, turn_padding_seconds: Number(event.target.value) })} /></div>
            <div><label className="label" htmlFor="turn-merge-gap-ms">فاصله ادغام (میلی‌ثانیه)</label><input id="turn-merge-gap-ms" className="input" type="number" min="0" max="5000" step="1" value={settings.turn_merge_gap_ms} onChange={(event) => setSettings({ ...settings, turn_merge_gap_ms: Number(event.target.value) })} /></div>
          </div>
        </div>
      </section>

      <section className={`${activeTab === "diarization" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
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
          value={directValue(settings.diarization_provider, settings.bifrost_diarization_model, settings.ninerouter_diarization_model, settings.openai_diarization_model, settings.deepseek_diarization_model, settings.diarization_model)}
          models={directModels(settings.diarization_provider, bifrostLlmModels, nineRouterLlmModels, openaiLlmModels, deepseekLlmModels, diarizationModels)}
          sourceLabel={directLabel(settings.diarization_provider)}
          onChange={(value) => setSettings({ ...settings, ...directPatch(settings.diarization_provider, "bifrost_diarization_model", "ninerouter_diarization_model", "openai_diarization_model", "deepseek_diarization_model", "diarization_model", value) })}
        />
        <div className="flex items-center justify-between gap-3">
          <span className="text-xs text-slate-500" dir="ltr">/v1/audio/diarize</span>
          <span className="text-xs text-slate-500">
            {isDirectProvider(settings.diarization_provider)
              ? `صوت مستقیماً به ${directLabel(settings.diarization_provider)} می‌رود.`
              : "روی سرویس هوش مصنوعی (AISERVICE) اجرا می‌شود."}
          </span>
        </div>
        {isDirectProvider(settings.diarization_provider) && !directValue(settings.diarization_provider, settings.bifrost_diarization_model, settings.ninerouter_diarization_model, settings.openai_diarization_model, settings.deepseek_diarization_model, settings.diarization_model).trim() ? (
          <p className="text-xs font-medium text-rose-700">
            تا زمانی که مدل این مسیر انتخاب نشود، درخواست تشخیص گوینده با خطا متوقف می‌شود.
          </p>
        ) : null}
      </section>

      <div id="capability-analysis" className={activeTab === "analysis" ? "" : "hidden"}>
        <h2 className="mb-2 font-bold text-slate-900">تحلیل مکالمات</h2>
        <label className="label" htmlFor="analysis-provider">مسیر تحلیل مکالمات</label>
        <select id="analysis-provider" className="input mb-3" value={settings.analysis_provider}
          onChange={(event) => setSettings({ ...settings, analysis_provider: event.target.value as PlatformSettings["analysis_provider"] })}>
          {PROVIDER_OPTIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        <ModelSelect
          id="analysis-model"
          label="مدل تحلیل مکالمات"
          value={directValue(settings.analysis_provider, settings.bifrost_analysis_model, settings.ninerouter_analysis_model, settings.openai_analysis_model, settings.deepseek_analysis_model, settings.llm_model)}
          models={directModels(settings.analysis_provider, bifrostLlmModels, nineRouterLlmModels, openaiLlmModels, deepseekLlmModels, llmModels)}
          sourceLabel={directLabel(settings.analysis_provider)}
          onChange={(value) => setSettings({ ...settings, ...directPatch(settings.analysis_provider, "bifrost_analysis_model", "ninerouter_analysis_model", "openai_analysis_model", "deepseek_analysis_model", "llm_model", value) })}
        />
        {settings.analysis_provider === "aiservice" ? (
          <p className="mt-2 text-xs text-slate-500">تحلیل روی AISERVICE در صف پایدار <span dir="ltr">/v1/chat/tasks</span> اجرا می‌شود؛ در اجرای مستقیم از 9Router، درخواست هم‌زمان به 9Router می‌رود.</p>
        ) : null}
        {isDirectProvider(settings.analysis_provider) ? <div className="mt-3"><label className="label" htmlFor="ninerouter-direct-analysis-prompt">پرامپت مستقیم تحلیل</label><textarea id="ninerouter-direct-analysis-prompt" className="input min-h-40 resize-y" maxLength={20000} value={settings.ninerouter_direct_analysis_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_analysis_prompt: event.target.value })} /></div> : null}
      </div>

      <section className={`${activeTab === "analysis" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="extract-prompt-heading" className="font-bold text-slate-900">پرامپت اصلی تحلیل</h2>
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
        <textarea aria-labelledby="extract-prompt-heading"
          className="input min-h-96 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          value={settings.extract_prompt}
          onChange={(event) => setSettings({ ...settings, extract_prompt: event.target.value })}
          readOnly={settings.prompt_version !== "extract-fa-v3"}
          maxLength={100000}
          required
        />
        <p className="field-hint">ویرایش متن در نسخه <bdi>extract-fa-v3</bdi> در دسترس است.</p>
        {settings.prompt_version !== "extract-fa-v3" && settings.extract_prompt !== savedSettings?.extract_prompt ? (
          <button type="button" className="btn-ghost" onClick={() => setSettings({ ...settings, extract_prompt: savedSettings?.extract_prompt ?? "" })}>
            بازگردانی متن ذخیره‌شده
          </button>
        ) : null}
      </section>

      <details className={((activeTab === "asr" && settings.asr_ai_provider !== "local") || activeTab === "analysis" || activeTab === "contact_summary") ? "card space-y-4" : "hidden"}><summary className="cursor-pointer font-bold">پیشرفته: مسیرهای جایگزین</summary>
        <div>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            با تعریف زنجیره، ردیف اول مسیر اصلی می‌شود. در خطاهای قابل انتقال مانند قطعی شبکه یا محدودیت سرویس، ردیف بعدی اجرا می‌شود. درخواست نامعتبر (400/422) به مسیر بعدی نمی‌رود. حداکثر سه ردیف.
          </p>
        </div>
        {CHAIN_CAPABILITIES.filter((capability) => capability === activeTab).map((capability) => {
          const steps = parseChain(settings[`${capability}_chain`]);
          const update = (next: ChainStep[]) => setSettings({ ...settings, [`${capability}_chain`]: JSON.stringify(next) });
          const defaultProvider = settings[providerKeyFor(capability)] as ChainStep["provider"];
          const configuredModel = (provider: ChainStep["provider"]) => provider === "aiservice" ? "" :
            capability === "asr"
              ? directValue(provider, settings.bifrost_asr_model, settings.ninerouter_asr_model, settings.openai_asr_model, settings.deepseek_asr_model, "")
              : capability === "contact_summary"
                ? directValue(provider, settings.bifrost_contact_summary_model, settings.ninerouter_contact_summary_model, settings.openai_contact_summary_model, settings.deepseek_contact_summary_model, "")
              : directValue(provider, settings.bifrost_analysis_model, settings.ninerouter_analysis_model, settings.openai_analysis_model, settings.deepseek_analysis_model, "");
          function moveStep(from: number, to: number) {
            const next = [...steps];
            [next[from], next[to]] = [next[to], next[from]];
            update(next);
          }
          return (
            <div key={capability} className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-medium text-slate-700">{routeCheckLabels[capability] ?? capability}</span>
                {steps.length < 3 ? (
                  <button
                    type="button"
                    className="btn-ghost text-xs"
                    onClick={() => {
                      const provider = steps.length ? CHAIN_PROVIDERS.find(([candidate]) => !steps.some((step) => step.provider === candidate))?.[0] ?? defaultProvider : defaultProvider;
                      update([...steps, { provider, model: configuredModel(provider) }]);
                    }}
                  >
                    {steps.length ? "+ افزودن مسیر پشتیبان" : "+ تعریف مسیر اصلی"}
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
                        className="input sm:w-44"
                        aria-label={`سرویس مسیر ${fmt.int(index + 1)}`}
                        value={step.provider}
                        onChange={(event) => {
                          const provider = event.target.value as ChainStep["provider"];
                          update(steps.map((item, position) => position === index ? { provider, model: configuredModel(provider) } : item));
                        }}
                      >
                        {CHAIN_PROVIDERS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                      </select>
                      <input
                        className="input min-w-0 sm:flex-1"
                        aria-label={`مدل مسیر ${fmt.int(index + 1)}`}
                        dir="ltr"
                        maxLength={200}
                        value={step.model}
                        placeholder={step.provider === "bifrost_direct" ? "openai/gpt-4o-mini" : step.provider === "ninerouter_direct" ? "Claude-free-opencode" : "—"}
                        disabled={step.provider === "aiservice"}
                        onChange={(event) => update(steps.map((item, position) => position === index ? { ...item, model: event.target.value } : item))}
                      />
                      <div className="flex gap-2">
                        <button type="button" className="btn-ghost px-2" disabled={index === 0}
                          aria-label={`انتقال مسیر ${fmt.int(index + 1)} به بالا`} onClick={() => moveStep(index, index - 1)}>↑</button>
                        <button type="button" className="btn-ghost px-2" disabled={index === steps.length - 1}
                          aria-label={`انتقال مسیر ${fmt.int(index + 1)} به پایین`} onClick={() => moveStep(index, index + 1)}>↓</button>
                        <button type="button" className="btn-ghost text-xs text-rose-700"
                          aria-label={`حذف مسیر ${fmt.int(index + 1)}`} onClick={() => update(steps.filter((_, position) => position !== index))}>حذف</button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </details>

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
            <option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option><option value="openai_direct">OpenAI مستقیم</option><option value="deepseek_direct">DeepSeek مستقیم</option>
          </select>
        </div>
        {isDirectProvider(settings.correction_provider) ? (
          <>
            <ModelPriorityList id="direct-correction-models" label="مدل‌های مستقیم تصحیح به‌ترتیب اولویت" value={settings.correction_provider === "bifrost_direct" ? settings.bifrost_correction_models : settings.correction_provider === "openai_direct" ? settings.openai_correction_models : settings.correction_provider === "deepseek_direct" ? settings.deepseek_correction_models : settings.ninerouter_correction_models} models={settings.correction_provider === "bifrost_direct" ? bifrostLlmModels : settings.correction_provider === "openai_direct" ? openaiLlmModels : settings.correction_provider === "deepseek_direct" ? deepseekLlmModels : nineRouterLlmModels} onChange={(models) => setSettings(settings.correction_provider === "bifrost_direct" ? { ...settings, bifrost_correction_models: models } : settings.correction_provider === "openai_direct" ? { ...settings, openai_correction_models: models } : settings.correction_provider === "deepseek_direct" ? { ...settings, deepseek_correction_models: models } : { ...settings, ninerouter_correction_models: models })} />
            <div>
              <label className="label" htmlFor="ninerouter-direct-correction-prompt">پرامپت مستقیم تصحیح</label>
              <textarea id="ninerouter-direct-correction-prompt" className="input min-h-48 resize-y" maxLength={20000} value={settings.ninerouter_direct_correction_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_correction_prompt: event.target.value })} />
            </div>
          </>
        ) : (
        <div className="grid gap-5 lg:grid-cols-2">
          <ModelPriorityList id="correction-audio-models" label="مدل‌های صوتی به‌ترتیب اولویت" value={settings.correction_audio_models} models={asrModels} onChange={(correction_audio_models) => setSettings({ ...settings, correction_audio_models })} />
          <ModelPriorityList id="correction-text-models" label="مدل‌های متنی به‌ترتیب اولویت" value={settings.correction_text_models} models={llmModels} onChange={(correction_text_models) => setSettings({ ...settings, correction_text_models })} />
        </div>
        )}
        <div className="grid gap-4 md:grid-cols-3">
          <div><label className="label" htmlFor="correction-max-uncertain-ratio">آستانه هشدار موارد مشکوک</label><input id="correction-max-uncertain-ratio" className="input" type="number" min="0" max="1" step="any" value={settings.correction_max_uncertain_ratio} onChange={(event) => setSettings({ ...settings, correction_max_uncertain_ratio: Number(event.target.value) })} /></div>
          <div><label className="label" htmlFor="correction-timeout-seconds">مهلت کل پردازش (ثانیه)</label><input id="correction-timeout-seconds" className="input" type="number" min="60" max="3600" value={settings.correction_timeout_seconds} onChange={(event) => setSettings({ ...settings, correction_timeout_seconds: Number(event.target.value) })} /></div>
          <div><label className="label" htmlFor="correction-max-retries">تعداد تلاش</label><input id="correction-max-retries" className="input" type="number" min="1" max="5" value={settings.correction_max_retries} onChange={(event) => setSettings({ ...settings, correction_max_retries: Number(event.target.value) })} /></div>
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
          <textarea id="correction-prompt-in-settings" className="input min-h-48 resize-y font-mono text-sm leading-6" dir="rtl" spellCheck={false} minLength={20} maxLength={20000} required value={settings.correction_prompt} onChange={(event) => setSettings({ ...settings, correction_prompt: event.target.value })} />
        </div>
        <p className={dirty ? "text-sm text-amber-700" : "text-sm text-slate-600"}>
          آزمایش با تنظیمات ذخیره‌شده، نمونه متنی و مدل اول انجام می‌شود. {dirty ? "برای آزمایش تغییرات فعلی، ابتدا آن‌ها را ذخیره کنید." : ""}
        </p>
        <button type="button" className="btn-ghost" disabled={testingCorrection} onClick={() => void testCorrection()}>{testingCorrection ? "در حال ارسال نمونه و بررسی پاسخ…" : "آزمایش واقعی مسیر تصحیح"}</button>
      </section>

      <div id="capability-assistant" className={activeTab === "assistant" ? "" : "hidden"}>
        <h2 className="mb-2 font-bold text-slate-900">دستیار سازمانی</h2>
        <label className="label" htmlFor="assistant-provider">مسیر دستیار سازمانی</label><select id="assistant-provider" className="input mb-2" value={settings.assistant_provider} onChange={(event) => setSettings({ ...settings, assistant_provider: event.target.value as PlatformSettings["assistant_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option><option value="openai_direct">OpenAI مستقیم</option><option value="deepseek_direct">DeepSeek مستقیم</option></select>
        <ModelSelect
          id="assistant-model"
          label="مدل دستیار سازمانی"
          value={directValue(settings.assistant_provider, settings.bifrost_assistant_model, settings.ninerouter_assistant_model, settings.openai_assistant_model, settings.deepseek_assistant_model, settings.chat_model)}
          models={directModels(settings.assistant_provider, bifrostLlmModels, nineRouterLlmModels, openaiLlmModels, deepseekLlmModels, llmModels)}
          sourceLabel={directLabel(settings.assistant_provider)}
          onChange={(value) => setSettings({ ...settings, ...directPatch(settings.assistant_provider, "bifrost_assistant_model", "ninerouter_assistant_model", "openai_assistant_model", "deepseek_assistant_model", "chat_model", value) })}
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
        {isDirectProvider(settings.assistant_provider) ? <div className="mt-3"><label className="label" htmlFor="ninerouter-direct-assistant-prompt">پرامپت مستقیم دستیار</label><textarea id="ninerouter-direct-assistant-prompt" className="input min-h-40 resize-y" maxLength={20000} value={settings.ninerouter_direct_assistant_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_assistant_prompt: event.target.value })} /></div> : null}
      </div>

      <section className={`${activeTab === "assistant" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="assistant-instructions-heading" className="font-bold text-slate-900">دستورها و اطلاعات دستیار</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            این متن در تمام پیام‌های دستیار همراه با اطلاعات زمینهٔ گفتگو ارسال می‌شود.
          </p>
        </div>
        <textarea aria-labelledby="assistant-instructions-heading" maxLength={100000}
          className="input min-h-56 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          value={settings.assistant_instructions}
          onChange={(event) => setSettings({ ...settings, assistant_instructions: event.target.value })}
        />
      </section>

      <details className={`${activeTab === "assistant" ? "" : "hidden"} space-y-5 rounded-none border border-slate-200 bg-slate-50 p-4`}><summary className="cursor-pointer font-bold">پیشرفته: ابزارهای دستیار</summary>
        <div>
          <p className="mt-1 text-xs leading-6 text-slate-500">دسترسی به داده‌ها و ساخت فایل خروجی در سرور کنترل می‌شود؛ ابزارها و مهلت اعتبار فایل را در این بخش مدیریت کنید.</p>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          <div><label className="label" htmlFor="assistant-tool-mode">حالت فراخوانی ابزار</label><select id="assistant-tool-mode" className="input" value={settings.assistant_tool_mode} onChange={(event) => setSettings({ ...settings, assistant_tool_mode: event.target.value as PlatformSettings["assistant_tool_mode"] })}><option value="auto">خودکار</option><option value="native">Native</option><option value="structured">Structured JSON</option></select></div>
          <div><label className="label" htmlFor="assistant-max-tool-calls">حداکثر ابزار در هر پیام</label><input id="assistant-max-tool-calls" className="input" type="number" min="1" max="4" value={settings.assistant_max_tool_calls} onChange={(event) => setSettings({ ...settings, assistant_max_tool_calls: Number(event.target.value) })} /></div>
          <div><label className="label" htmlFor="assistant-max-discovery-rounds">مراحل جست‌وجوی خودکار ابزار</label><input id="assistant-max-discovery-rounds" className="input" type="number" min="0" max="2" value={settings.assistant_max_discovery_rounds} onChange={(event) => setSettings({ ...settings, assistant_max_discovery_rounds: Number(event.target.value) })} /><p className="mt-1 text-xs text-slate-500">صفر: انتخاب مستقیم؛ یک یا دو: امکان جست‌وجو در ابزارهای فعال پیش از انتخاب.</p></div>
          <div><label className="label" htmlFor="assistant-parallel-tools">حداکثر اجرای هم‌زمان</label><input id="assistant-parallel-tools" className="input" type="number" min="1" max="2" value={settings.assistant_parallel_tools} onChange={(event) => setSettings({ ...settings, assistant_parallel_tools: Number(event.target.value) })} /></div>
        </div>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          <div><label className="label" htmlFor="assistant-export-ttl-minutes">اعتبار فایل خروجی دستیار (دقیقه)</label><input id="assistant-export-ttl-minutes" className="input" type="number" min="1" max="1440" value={settings.assistant_export_ttl_minutes} onChange={(event) => setSettings({ ...settings, assistant_export_ttl_minutes: Number(event.target.value) })} /></div>
          {ASSISTANT_TOOLS.map(([id, label]) => {
            const enabled = settings.assistant_enabled_tools.includes(id);
            return (
              <ToggleSwitch key={id} checked={enabled} label={label}
                disabled={enabled && settings.assistant_enabled_tools.length === 1}
                onChange={(checked) => setSettings({
                  ...settings,
                  assistant_enabled_tools: checked
                    ? [...settings.assistant_enabled_tools, id]
                    : settings.assistant_enabled_tools.filter((item) => item !== id),
                })} />
            );
          })}
        </div>
        <p className="field-hint">حداقل یک ابزار باید فعال باشد. برای غیرفعال‌کردن آخرین ابزار، ابتدا ابزار دیگری را فعال کنید.</p>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          <div className="border border-slate-200 bg-canvas p-3"><span className="text-xs text-slate-500">آماده</span><strong className="mt-1 block text-lg">{fmt.int(knowledge?.ready || 0)}</strong></div>
          <div className="border border-slate-200 bg-canvas p-3"><span className="text-xs text-slate-500">در انتظار</span><strong className="mt-1 block text-lg">{fmt.int(knowledge?.pending || 0)}</strong></div>
          <div className="border border-slate-200 bg-canvas p-3"><span className="text-xs text-slate-500">ناموفق</span><strong className="mt-1 block text-lg text-rose-700">{fmt.int(knowledge?.failed || 0)}</strong></div>
          <div className="border border-slate-200 bg-canvas p-3"><span className="text-xs text-slate-500">قطعه متن</span><strong className="mt-1 block text-lg">{fmt.int(knowledge?.chunks || 0)}</strong></div>
        </div>
        {knowledge?.latest_error ? <p className="border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">{knowledge.latest_error}</p> : null}
        <button type="button" className="btn-ghost" disabled={retryingKnowledge || !knowledge?.failed} onClick={() => void retryKnowledge()}>{retryingKnowledge ? "در حال تلاش مجدد…" : "تلاش مجدد برای ایندکس‌های ناموفق"}</button>
      </details>

      <section className={`${activeTab === "public" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="public-assistant-instructions-heading" className="font-bold text-slate-900">پرامپت هوشیار برای صفحات عمومی (خارج از پنل)</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">
            این متن به هوشیار در ویجت صفحات عمومی (بدون لاگین) داده می‌شود. در این حالت هوشیار به
            هیچ داده سازمانی دسترسی ندارد و فقط باید دربارهٔ صداسنج و جلسه‌نگار پاسخ دهد؛ خالی
            گذاشتن این فیلد، متن پیش‌فرض بسته‌بندی‌شده را دوباره فعال می‌کند.
          </p>
          <p className="field-hint">
            مدل و مسیر از تنظیمات دستیار سازمانی خوانده می‌شوند.
            <button type="button" className="btn-ghost px-2" onClick={() => openSection("assistant")}>مدل و مسیر مشترک</button>
          </p>
        </div>
        <textarea aria-labelledby="public-assistant-instructions-heading" maxLength={100000}
          className="input min-h-56 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          value={settings.public_assistant_instructions}
          onChange={(event) => setSettings({ ...settings, public_assistant_instructions: event.target.value })}
        />
      </section>

      <section className={`${activeTab === "coach" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-coach" className="font-bold text-slate-900">مربی ارتباط با مشتری</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">پس از تحلیل هر تماس پاسخ‌داده‌شده، مربی نقاط ضعف دقیق اپراتور را همراه با نقل‌قول و جمله‌های پیشنهادی تولید می‌کند.</p>
        </div>
        <ToggleSwitch checked={settings.coach_enabled} onChange={(coach_enabled) => setSettings({ ...settings, coach_enabled })} label="فعال بودن مربی" />
        <div>
          <label className="label" htmlFor="coach-provider">مسیر مربی</label>
          <select id="coach-provider" className="input mb-2" value={settings.coach_provider} onChange={(event) => setSettings({ ...settings, coach_provider: event.target.value as PlatformSettings["coach_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option><option value="openai_direct">OpenAI مستقیم</option><option value="deepseek_direct">DeepSeek مستقیم</option></select>
          <ModelSelect
            id="coach-model"
            label="مدل مربی"
            value={directValue(settings.coach_provider, settings.bifrost_coach_model, settings.ninerouter_coach_model, settings.openai_coach_model, settings.deepseek_coach_model, settings.coach_model)}
            models={directModels(settings.coach_provider, bifrostLlmModels, nineRouterLlmModels, openaiLlmModels, deepseekLlmModels, llmModels)}
            sourceLabel={directLabel(settings.coach_provider)}
            onChange={(value) => setSettings({ ...settings, ...directPatch(settings.coach_provider, "bifrost_coach_model", "ninerouter_coach_model", "openai_coach_model", "deepseek_coach_model", "coach_model", value) })}
          />
          <label className="label mt-3" htmlFor="coach-execution">نحوهٔ اجرا روی AISERVICE</label>
          <select id="coach-execution" className="input" disabled={isDirectProvider(settings.coach_provider)} value={settings.coach_route} onChange={(event) => setSettings({ ...settings, coach_route: event.target.value as PlatformSettings["coach_route"] })}>
            <option value="durable">صف پایدار — /v1/chat/tasks</option>
            <option value="synchronous">پاسخ هم‌زمان — /v1/chat/completions</option>
          </select>
        </div>
        {isDirectProvider(settings.coach_provider) ? <div><label className="label" htmlFor="ninerouter-direct-coach-prompt">پرامپت مستقیم مربی</label><textarea id="ninerouter-direct-coach-prompt" className="input min-h-40 resize-y" maxLength={20000} value={settings.ninerouter_direct_coach_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_coach_prompt: event.target.value })} /></div> : null}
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

      <section className={`${activeTab === "coach" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="coach-prompt-heading" className="font-bold text-slate-900">پرامپت مربی ارتباط با مشتری</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">
              نقش، قواعد و نکاتی که مربی باید بررسی کند. قالب خروجی JSON توسط سیستم ثابت اضافه می‌شود و با ویرایش این متن خراب نمی‌شود. خالی‌کردن متن و ذخیره، پرامپت پیش‌فرض را برمی‌گرداند.
            </p>
          </div>
          <button type="button" className="btn-ghost shrink-0 text-xs" onClick={() => setSettings({ ...settings, coach_prompt: "" })}>بازگردانی پیش‌فرض</button>
        </div>
        <textarea aria-labelledby="coach-prompt-heading"
          className="input min-h-96 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          maxLength={100000}
          value={settings.coach_prompt}
          onChange={(event) => setSettings({ ...settings, coach_prompt: event.target.value })}
        />
      </section>

      <section className={`${activeTab === "meeting" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-meeting" className="font-bold text-slate-900">صورت‌جلسهٔ جلسات</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">اپ جلسه‌نگار فقط متن جلسه را می‌فرستد و صورت‌جلسهٔ حرفه‌ای از روی همان متن ساخته می‌شود. مسیر و مدل آن را اینجا انتخاب کنید.</p>
        </div>
        <div>
          <label className="label" htmlFor="meeting-provider">مسیر صورت‌جلسه</label>
          <select id="meeting-provider" className="input mb-2" value={settings.meeting_provider} onChange={(event) => setSettings({ ...settings, meeting_provider: event.target.value as PlatformSettings["meeting_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option><option value="openai_direct">OpenAI مستقیم</option><option value="deepseek_direct">DeepSeek مستقیم</option></select>
          <ModelSelect
            id="meeting-model"
            label="مدل صورت‌جلسه"
            value={directValue(settings.meeting_provider, settings.bifrost_meeting_model, settings.ninerouter_meeting_model, settings.openai_meeting_model, settings.deepseek_meeting_model, settings.meeting_model)}
            models={directModels(settings.meeting_provider, bifrostLlmModels, nineRouterLlmModels, openaiLlmModels, deepseekLlmModels, llmModels)}
            sourceLabel={directLabel(settings.meeting_provider)}
            onChange={(value) => setSettings({ ...settings, ...directPatch(settings.meeting_provider, "bifrost_meeting_model", "ninerouter_meeting_model", "openai_meeting_model", "deepseek_meeting_model", "meeting_model", value) })}
          />
          <label className="label mt-3" htmlFor="meeting-execution">نحوهٔ اجرا روی AISERVICE</label>
          <select id="meeting-execution" className="input" disabled={isDirectProvider(settings.meeting_provider)} value={settings.meeting_route} onChange={(event) => setSettings({ ...settings, meeting_route: event.target.value as PlatformSettings["meeting_route"] })}>
            <option value="durable">صف پایدار — /v1/chat/tasks</option>
            <option value="synchronous">پاسخ هم‌زمان — /v1/chat/completions</option>
          </select>
        </div>
        {isDirectProvider(settings.meeting_provider) ? <div><label className="label" htmlFor="ninerouter-direct-meeting-prompt">پرامپت مستقیم صورت‌جلسه</label><textarea id="ninerouter-direct-meeting-prompt" className="input min-h-40 resize-y" maxLength={20000} value={settings.ninerouter_direct_meeting_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_meeting_prompt: event.target.value })} /></div> : null}
        <div>
          <label className="label" htmlFor="meeting-block-chars">اندازهٔ هر بلوک متن برای جلسه‌های طولانی (نویسه)</label>
          <input id="meeting-block-chars" className="input" type="number" min="2000" max="60000" step="1" value={settings.meeting_block_chars} onChange={(event) => setSettings({ ...settings, meeting_block_chars: Number(event.target.value) })} />
          <p className="field-hint">متن کوتاه‌تر از این مقدار یک‌جا پردازش می‌شود؛ متن بلندتر بلوک‌به‌بلوک خلاصه و سپس به صورت‌جلسه تبدیل می‌شود.</p>
        </div>
      </section>

      <section className={`${activeTab === "meeting" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="meeting-prompt-heading" className="font-bold text-slate-900">پرامپت صورت‌جلسهٔ جلسات</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">
              سبک و قواعد نگارش صورت‌جلسه. قالب خروجی JSON توسط سیستم ثابت اضافه می‌شود و با ویرایش این متن خراب نمی‌شود. دستور سفارشی هر سازمان بعد از این متن اضافه می‌شود. خالی‌کردن متن و ذخیره، پرامپت پیش‌فرض را برمی‌گرداند.
            </p>
          </div>
          <button type="button" className="btn-ghost shrink-0 text-xs" onClick={() => setSettings({ ...settings, meeting_prompt: "" })}>بازگردانی پیش‌فرض</button>
        </div>
        <textarea aria-labelledby="meeting-prompt-heading"
          className="input min-h-96 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          maxLength={100000}
          value={settings.meeting_prompt}
          onChange={(event) => setSettings({ ...settings, meeting_prompt: event.target.value })}
        />
      </section>

      <section className={`${activeTab === "contact_summary" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-contact-summary" className="font-bold text-slate-900">خلاصهٔ مخاطب تماس ورودی</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">هنگام دریافت تماس ورودی، AI بر اساس تاریخچهٔ تماس‌های قبلی آن شماره، خلاصه‌ای کوتاه (تاریخچه، رویکرد برخورد، حساسیت‌ها) تولید می‌کند.</p>
        </div>
        <ToggleSwitch checked={settings.contact_summary_enabled} onChange={(contact_summary_enabled) => setSettings({ ...settings, contact_summary_enabled })} label="فعال بودن خلاصهٔ مخاطب" />
        <div>
          <label className="label" htmlFor="contact-summary-provider">مسیر خلاصهٔ مخاطب</label>
          <select id="contact-summary-provider" className="input mb-2" value={settings.contact_summary_provider} onChange={(event) => setSettings({ ...settings, contact_summary_provider: event.target.value as PlatformSettings["contact_summary_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option><option value="openai_direct">OpenAI مستقیم</option><option value="deepseek_direct">DeepSeek مستقیم</option></select>
          <ModelSelect
            id="contact-summary-model"
            label="مدل خلاصهٔ مخاطب"
            value={directValue(settings.contact_summary_provider, settings.bifrost_contact_summary_model, settings.ninerouter_contact_summary_model, settings.openai_contact_summary_model, settings.deepseek_contact_summary_model, settings.contact_summary_model)}
            models={directModels(settings.contact_summary_provider, bifrostLlmModels, nineRouterLlmModels, openaiLlmModels, deepseekLlmModels, llmModels)}
            sourceLabel={directLabel(settings.contact_summary_provider)}
            onChange={(value) => setSettings({ ...settings, ...directPatch(settings.contact_summary_provider, "bifrost_contact_summary_model", "ninerouter_contact_summary_model", "openai_contact_summary_model", "deepseek_contact_summary_model", "contact_summary_model", value) })}
          />
          <label className="label mt-3" htmlFor="contact-summary-execution">نحوهٔ اجرا روی AISERVICE</label>
          <select id="contact-summary-execution" className="input" disabled={isDirectProvider(settings.contact_summary_provider)} value={settings.contact_summary_route} onChange={(event) => setSettings({ ...settings, contact_summary_route: event.target.value as PlatformSettings["contact_summary_route"] })}>
            <option value="durable">صف پایدار — /v1/chat/tasks</option>
            <option value="synchronous">پاسخ هم‌زمان — /v1/chat/completions</option>
          </select>
        </div>
        {isDirectProvider(settings.contact_summary_provider) ? <div><label className="label" htmlFor="ninerouter-direct-contact-summary-prompt">پرامپت مستقیم خلاصهٔ مخاطب</label><textarea id="ninerouter-direct-contact-summary-prompt" className="input min-h-40 resize-y" maxLength={20000} value={settings.ninerouter_direct_contact_summary_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_contact_summary_prompt: event.target.value })} /></div> : null}
        <div>
          <label className="label" htmlFor="contact-summary-history-limit">تعداد تماس‌های اخیر برای خلاصه</label>
          <input id="contact-summary-history-limit" className="input" type="number" min="0" max="100" value={settings.contact_summary_history_limit} onChange={(event) => setSettings({ ...settings, contact_summary_history_limit: Number(event.target.value) })} />
          <p className="mt-1 text-xs leading-6">حداکثر ۱۰۰ تماس اخیر بررسی می‌شود. مقدار صفر به معنی استفاده از پیش‌فرض ۲۰ تماس است.</p>
          <label className="label mt-3" htmlFor="contact-summary-context">سقف نویسه‌های اطلاعات ارسالی به مدل</label>
          <input className="input" id="contact-summary-context" type="number" min={500} max={50000} value={settings.contact_summary_context_chars}
            onChange={event => setSettings({ ...settings, contact_summary_context_chars: Number(event.target.value) })} />
        </div>
        <ToggleSwitch label="استفاده از یادداشت‌های دفتر تلفن" checked={settings.contact_summary_include_notes}
          onChange={contact_summary_include_notes => setSettings({ ...settings, contact_summary_include_notes })} />
        <ToggleSwitch label="استفاده از وضعیت و نتیجهٔ پیگیری‌های CRM" checked={settings.contact_summary_include_crm}
          onChange={contact_summary_include_crm => setSettings({ ...settings, contact_summary_include_crm })} />
        <p className="text-xs leading-6">اطلاعات انتخابی همراه نام، شرکت، شماره و تحلیل تماس‌ها به مدل فرستاده می‌شود. دستور شخصی اپراتور بر دستور سازمان اولویت دارد.</p>
      </section>

      <section className={`${activeTab === "contact_summary" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="contact-summary-prompt-heading" className="font-bold text-slate-900">پرامپت خلاصهٔ مخاطب تماس ورودی</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">
              نقش، قواعد و نکاتی که AI هنگام تولید خلاصه باید رعایت کند. خالی‌کردن متن و ذخیره، پرامپت پیش‌فرض را برمی‌گرداند.
            </p>
          </div>
          <button type="button" className="btn-ghost shrink-0 text-xs" onClick={() => setSettings({ ...settings, contact_summary_prompt: "" })}>بازگردانی پیش‌فرض</button>
        </div>
        <textarea aria-labelledby="contact-summary-prompt-heading"
          className="input min-h-96 resize-y font-mono text-sm leading-6"
          dir="rtl"
          spellCheck={false}
          maxLength={100000}
          value={settings.contact_summary_prompt}
          onChange={(event) => setSettings({ ...settings, contact_summary_prompt: event.target.value })}
        />
      </section>

      <section className={`${activeTab === "decision" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-decision" className="font-bold text-slate-900">تصمیم‌گیری برای ارزیابی عملکرد</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">مدل اصلی و fallback را از مدل‌های واقعاً قابل دسترس AISERVICE انتخاب کنید.</p>
        </div>
        <div><label className="label" htmlFor="decision-provider">مسیر تصمیم‌گیری</label><select id="decision-provider" className="input" value={settings.decision_provider} onChange={(event) => setSettings({ ...settings, decision_provider: event.target.value as PlatformSettings["decision_provider"] })}><option value="aiservice">AISERVICE typed decision</option><option value="ninerouter_direct">9Router مستقیم با JSON adapter</option><option value="bifrost_direct">Bifrost مستقیم با JSON adapter</option><option value="openai_direct">OpenAI مستقیم با JSON adapter</option><option value="deepseek_direct">DeepSeek مستقیم با JSON adapter</option></select></div>
        {isDirectProvider(settings.decision_provider) ? <ModelSelect id="direct-decision-model" label="مدل مستقیم تصمیم‌گیری" value={directValue(settings.decision_provider, settings.bifrost_decision_model, settings.ninerouter_decision_model, settings.openai_decision_model, settings.deepseek_decision_model, settings.decision_model)} models={directModels(settings.decision_provider, bifrostLlmModels, nineRouterLlmModels, openaiLlmModels, deepseekLlmModels, llmModels)} sourceLabel={directLabel(settings.decision_provider)} onChange={(value) => setSettings({ ...settings, ...directPatch(settings.decision_provider, "bifrost_decision_model", "ninerouter_decision_model", "openai_decision_model", "deepseek_decision_model", "decision_model", value) })} /> : null}
        {!isDirectProvider(settings.decision_provider) && (
          <>
        <div className="grid gap-3 md:grid-cols-2">
          <ModelSelect id="decision-model" label="مدل اصلی" value={settings.decision_model} models={decisionModels} onChange={(decision_model) => setSettings({ ...settings, decision_model })} />
          <ModelSelect id="decision-fallback-model" label="مدل پشتیبان" value={settings.decision_fallback_model} models={decisionModels} onChange={(decision_fallback_model) => setSettings({ ...settings, decision_fallback_model })} />
        </div>
        <div>
          <label className="label" htmlFor="decision-threshold">حداقل اطمینان برای استفاده از مدل اصلی</label>
          <input id="decision-threshold" className="input" type="number" min="0" max="1" step="any" value={settings.decision_confidence_threshold} onChange={(event) => setSettings({ ...settings, decision_confidence_threshold: Number(event.target.value) })} />
        </div>
          </>
        )}
        {isDirectProvider(settings.decision_provider) ? <div><label className="label" htmlFor="ninerouter-direct-decision-prompt">پرامپت مستقیم تصمیم‌گیری</label><textarea id="ninerouter-direct-decision-prompt" className="input min-h-40 resize-y" maxLength={20000} value={settings.ninerouter_direct_decision_prompt} onChange={(event) => setSettings({ ...settings, ninerouter_direct_decision_prompt: event.target.value })} /></div> : null}
      </section>

      <section className={`${activeTab === "embedding" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div>
          <h2 id="capability-embedding" className="font-bold text-slate-900">Embedding و بازیابی برداری</h2>
          <p className="mt-1 text-xs leading-6 text-slate-500">برای بازیابی برداری، مدل سازگار با مسیر انتخاب‌شده را از فهرست همان سرویس انتخاب کنید. تغییر مدل می‌تواند نتیجه بازیابی از ایندکس‌های موجود را تحت تأثیر قرار دهد.</p>
        </div>
        <div><label className="label" htmlFor="embedding-provider">مسیر Embedding</label><select id="embedding-provider" className="input" value={settings.embedding_provider} onChange={(event) => setSettings({ ...settings, embedding_provider: event.target.value as PlatformSettings["embedding_provider"] })}><option value="aiservice">AISERVICE</option><option value="ninerouter_direct">9Router مستقیم</option><option value="bifrost_direct">Bifrost مستقیم</option><option value="openai_direct">OpenAI مستقیم</option><option value="deepseek_direct">DeepSeek مستقیم</option></select></div>
        <ModelSelect id="embedding-model" label="مدل Embedding" value={directValue(settings.embedding_provider, settings.bifrost_embedding_model, settings.ninerouter_embedding_model, settings.openai_embedding_model, settings.deepseek_embedding_model, settings.embedding_model)} models={directModels(settings.embedding_provider, bifrostEmbeddingModels, nineRouterEmbeddingModels, openaiEmbeddingModels, deepseekEmbeddingModels, embeddingModels)} sourceLabel={directLabel(settings.embedding_provider)} onChange={(value) => setSettings({ ...settings, ...directPatch(settings.embedding_provider, "bifrost_embedding_model", "ninerouter_embedding_model", "openai_embedding_model", "deepseek_embedding_model", "embedding_model", value) })} />
      </section>

      <section className={`${activeTab === "sentiment" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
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
            <input id="voice-sentiment-timeout" className="input" dir="ltr" type="number" min="30" max="3600" step="any" value={settings.voice_sentiment_timeout_seconds} onChange={(event) => setSettings({ ...settings, voice_sentiment_timeout_seconds: Number(event.target.value) })} />
            <p className="mt-1 text-xs leading-5 text-slate-500">اگر کارهای لحن زیاد «خطای موقت» می‌شوند، ابتدا توان سرویس را بررسی کنید؛ مهلت بیشتر می‌تواند زمان انتظار را طولانی‌تر کند.</p>
          </div>
          <div>
            <label className="label" htmlFor="voice-sentiment-concurrency">تعداد ثبت‌شده کارهای هم‌زمان لحن</label>
            <input id="voice-sentiment-concurrency" className="input" dir="ltr" type="number" min="1" max="8" value={settings.voice_sentiment_max_concurrent_jobs} onChange={(event) => setSettings({ ...settings, voice_sentiment_max_concurrent_jobs: Number(event.target.value) })} />
            <p className="mt-1 text-xs leading-5 text-amber-700">تعداد کار هم‌زمان واقعی worker از متغیر محیطی ASR_MAX_CONCURRENT_EMOTION_JOBS (پیش‌فرض ۱) خوانده می‌شود و با تغییر این فیلد به‌تنهایی عوض نمی‌شود؛ برای تغییر آن worker را با env جدید راه‌اندازی کنید. این فیلد فقط برای ثبت و نمایش است.</p>
          </div>
        </div>
        <p className="text-xs leading-5 text-amber-700">
          تغییر مدل با اولین کار بعدی اعمال می‌شود (بارگذاری تنبل). اگر مهلت انتخابی از سقف worker بیشتر شود، کار به‌صورت کنترل‌شده دوباره تلاش می‌شود؛ مقدار امن معمولاً همان ۹۰۰ ثانیه است.
        </p>
      </section>

      <section className={`${activeTab === "capacity" ? "" : "hidden"} space-y-4 rounded-none border border-slate-200 bg-slate-50 p-4`}>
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
              اگر پاسخ مدل‌ها ناقص برمی‌گردد، این مقدار را افزایش دهید؛ ۸۱۹۲ بیشینهٔ مجاز است و زمان پاسخ را طولانی‌تر می‌کند.
            </p>
          </div>
          <div>
            <label className="label" htmlFor="analysis-concurrency">تعداد تحلیل هم‌زمان</label>
            <select id="analysis-concurrency" className="input" value={settings.analysis_concurrency}
              onChange={(event) => setSettings({ ...settings, analysis_concurrency: Number(event.target.value) })}>
              {[1, 2, 3].map((count) => <option key={count} value={count}>{fmt.int(count)}</option>)}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              فقط ۱ تا ۳ مجاز است. هر ظرفیت تا پایان همه مراحل تحلیل همان تماس محفوظ می‌ماند؛
              تماس بعدی به‌ترتیب در صف می‌ماند تا ظرفیت آزاد شود.
            </p>
          </div>
        </div>
      </section>

      <section className={`${activeTab === "routes" ? "" : "hidden"} space-y-3 rounded-none border border-slate-200 bg-slate-50 p-4`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-bold text-slate-900">بررسی مسیرهای فعال</h2>
            <p className="mt-1 text-xs leading-6 text-slate-500">هر قابلیت با کدام مسیر و مدل اجرا می‌شود، و آیا مدل در کاتالوگ مسیر شناخته می‌شود. بررسی با تنظیمات ذخیره‌شده انجام می‌شود.</p>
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
                      {item.message || routeStatusLabel(item.status)}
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
                            {step.message || routeStatusLabel(step.status)}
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

      <section className={activeTab === "jalase" ? "space-y-4" : "hidden"}>
        <h2 className="font-bold">ثبت‌نام و اعتبار جلسه‌نگار</h2>
        <ToggleSwitch checked={settings.jalase_standalone_enabled} onChange={(jalase_standalone_enabled) => setSettings({ ...settings, jalase_standalone_enabled })} label="ثبت‌نام مستقل جلسه‌نگار با شماره موبایل" />
        <div>
          <label className="label" htmlFor="jalase-tokens-per-hour">توکن معادل یک ساعت جلسه (برای نمایش «ساعت باقی‌مانده» در اپ)</label>
          <input id="jalase-tokens-per-hour" className="input" inputMode="numeric" dir="ltr" value={settings.jalase_tokens_per_hour} onChange={(event) => setSettings({ ...settings, jalase_tokens_per_hour: Number(fmt.latinDigits(event.target.value).replace(/[^0-9]/g, "")) || 0 })} />
          <p className="mt-1 text-xs text-slate-500">فقط نحوهٔ نمایش را عوض می‌کند، نه مصرف واقعی. پس از چند هفته مصرف واقعی، میانگین توکنِ یک ساعت جلسه را از گزارش مصرف بخوانید و اینجا بگذارید (حداقل ۱٬۰۰۰).</p>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          <div>
            <label className="label" htmlFor="jalase-reward-cap-percent">سقف ماهانهٔ توکن هدیهٔ نشان‌ها (درصد سهمیهٔ پلن، ۰ تا ۱۰۰)</label>
            <input id="jalase-reward-cap-percent" className="input" inputMode="numeric" dir="ltr" value={settings.jalase_reward_cap_percent} onChange={(event) => setSettings({ ...settings, jalase_reward_cap_percent: Math.min(100, Number(fmt.latinDigits(event.target.value).replace(/[^0-9]/g, "")) || 0) })} />
            <p className="mt-1 text-xs text-slate-500">۰ یعنی نشان‌ها هدیه نمی‌دهند ولی داده می‌شوند. پیش‌فرض ۲۰ تخمینی است.</p>
          </div>
          <div>
            <label className="label" htmlFor="jalase-invite-tokens">توکن هدیهٔ دعوت دوستان برای هر طرف (۰ = خاموش)</label>
            <input id="jalase-invite-tokens" className="input" inputMode="numeric" dir="ltr" value={settings.jalase_invite_tokens} onChange={(event) => setSettings({ ...settings, jalase_invite_tokens: Number(fmt.latinDigits(event.target.value).replace(/[^0-9]/g, "")) || 0 })} />
            <p className="mt-1 text-xs text-slate-500">هر کد در ماه حداکثر ۱۰ دعوت پاداش‌دار دارد. پیش‌فرض ۲۰٬۰۰۰ تخمینی است.</p>
          </div>
        </div>
      </section>

      {activeTab !== "routes" && (
        <div className={`settings-save-bar z-10 space-y-2 border-t border-slate-200 pt-3 ${dirty || saving ? "sticky bottom-0" : ""}`}>
          <div className="flex flex-wrap items-center gap-3">
            <button className="btn rounded-none" disabled={saving || !dirty}>
              {saving ? "در حال ذخیره…" : `ذخیره ${sectionLabel}`}
            </button>
            {dirty && <span className="text-sm text-amber-700">تغییرات ذخیره‌نشده</span>}
          </div>
        </div>
      )}
    </form>
    </div>
  );
}
