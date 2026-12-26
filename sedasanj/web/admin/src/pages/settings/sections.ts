import type { PlatformSettings } from "../../types";

export const SETTINGS_GROUPS = [
  { label: "پردازش صوت و تماس", sections: [
    ["asr", "تبدیل صوت"], ["contact_summary", "خلاصهٔ مخاطب تماس ورودی"], ["audio", "آماده‌سازی صوت"], ["diarization", "تشخیص گویندگان"],
    ["correction", "تصحیح متن"], ["analysis", "تحلیل مکالمه"], ["sentiment", "تحلیل لحن"],
    ["coach", "مربی ارتباط با مشتری"],
  ] },
  { label: "دستیار و دانش", sections: [
    ["assistant", "دستیار سازمانی"], ["public", "هوشیار عمومی"], ["decision", "تصمیم‌گیری"],
    ["embedding", "بازیابی برداری"],
  ] },
  { label: "جلسه‌نگار", sections: [
    ["meeting", "صورت‌جلسه"], ["jalase", "ثبت‌نام و اعتبار"],
  ] },
  { label: "سرویس‌های هوش مصنوعی", sections: [
    ["connection", "AISERVICE"], ["ninerouter", "9Router"], ["bifrost", "Bifrost"],
    ["openai", "OpenAI"], ["deepseek", "DeepSeek"],
    ["capacity", "ظرفیت پردازش"], ["routes", "بررسی مسیرها"],
  ] },
  { label: "سامانه و سایت", sections: [
    ["security", "امنیت"], ["social-auth", "ورود اجتماعی"], ["quick-demo", "تست سریع و پیامک"], ["sms-templates", "قالب‌های پیامک"],
    ["site-contact", "محتوای سایت"], ["site-scripts", "اسکریپت‌های سایت"], ["appearance", "ظاهر برنامه"],
    ["storage-gifts", "فضای هدیه"],
    ["storage-plans", "پلن‌های ذخیره‌سازی"],
  ] },
] as const;

export type SettingsSection = typeof SETTINGS_GROUPS[number]["sections"][number][0];

const FIELDS: Partial<Record<SettingsSection, readonly (keyof PlatformSettings)[]>> = {
  connection: ["voicesanj_base_url"],
  ninerouter: ["ninerouter_base_url", "ninerouter_connect_timeout_seconds", "ninerouter_read_timeout_seconds"],
  bifrost: ["bifrost_base_url", "bifrost_connect_timeout_seconds", "bifrost_read_timeout_seconds"],
  openai: ["openai_base_url", "openai_connect_timeout_seconds", "openai_read_timeout_seconds"],
  deepseek: ["deepseek_base_url", "deepseek_connect_timeout_seconds", "deepseek_read_timeout_seconds"],
  asr: [
    "asr_ai_provider", "asr_model", "ninerouter_asr_model", "bifrost_asr_model", "openai_asr_model", "deepseek_asr_model", "ninerouter_direct_asr_prompt",
    "call_asr_mode", "call_asr_profile", "call_asr_telephony_threshold", "call_asr_fallback_models",
    "call_asr_model", "asr_chain",
  ],
  audio: [
    "audio_preprocessing_enabled", "audio_denoiser_model", "audio_enhancement_model",
    "audio_target_loudness_lufs", "audio_max_gain_db", "mono_diarization_enabled",
    "turn_min_seconds", "turn_padding_seconds", "turn_merge_gap_ms",
  ],
  diarization: ["diarization_provider", "diarization_model", "ninerouter_diarization_model", "bifrost_diarization_model", "openai_diarization_model", "deepseek_diarization_model"],
  correction: [
    "correction_enabled", "correction_mode", "correction_audio_models", "correction_text_models",
    "correction_strictness", "correction_max_uncertain_ratio", "correction_timeout_seconds",
    "correction_max_retries", "correction_failure_policy", "correction_provider", "correction_prompt",
    "ninerouter_correction_models", "bifrost_correction_models", "openai_correction_models", "deepseek_correction_models", "ninerouter_direct_correction_prompt",
  ],
  analysis: [
    "analysis_provider", "llm_model", "ninerouter_analysis_model", "bifrost_analysis_model",
    "openai_analysis_model", "deepseek_analysis_model",
    "ninerouter_direct_analysis_prompt", "analysis_chain", "prompt_version", "extract_prompt",
  ],
  assistant: [
    "assistant_provider", "chat_model", "ninerouter_assistant_model", "bifrost_assistant_model",
    "openai_assistant_model", "deepseek_assistant_model",
    "ninerouter_direct_assistant_prompt", "chat_route", "assistant_instructions", "assistant_tool_mode",
    "assistant_max_tool_calls", "assistant_max_discovery_rounds", "assistant_export_ttl_minutes",
    "assistant_parallel_tools", "assistant_enabled_tools",
  ],
  public: ["public_assistant_instructions"],
  coach: [
    "coach_enabled", "coach_provider", "coach_model", "ninerouter_coach_model", "bifrost_coach_model",
    "openai_coach_model", "deepseek_coach_model",
    "ninerouter_direct_coach_prompt", "coach_route", "coach_history_limit", "coach_min_duration_seconds", "coach_prompt",
  ],
  meeting: [
    "meeting_provider", "meeting_model", "ninerouter_meeting_model", "bifrost_meeting_model",
    "openai_meeting_model", "deepseek_meeting_model",
    "ninerouter_direct_meeting_prompt", "meeting_route", "meeting_block_chars", "meeting_prompt",
  ],
  contact_summary: [
    "contact_summary_context_chars", "contact_summary_include_notes", "contact_summary_include_crm",
    "contact_summary_enabled", "contact_summary_provider", "contact_summary_model",
    "ninerouter_contact_summary_model", "bifrost_contact_summary_model",
    "openai_contact_summary_model", "deepseek_contact_summary_model",
    "ninerouter_direct_contact_summary_prompt", "contact_summary_route",
    "contact_summary_history_limit", "contact_summary_chain", "contact_summary_prompt",
  ],
  jalase: ["jalase_standalone_enabled", "jalase_tokens_per_hour", "jalase_reward_cap_percent", "jalase_invite_tokens"],
  decision: [
    "decision_provider", "decision_model", "decision_fallback_model", "decision_confidence_threshold",
    "ninerouter_decision_model", "bifrost_decision_model", "openai_decision_model", "deepseek_decision_model", "ninerouter_direct_decision_prompt",
  ],
  embedding: ["embedding_provider", "embedding_model", "ninerouter_embedding_model", "bifrost_embedding_model", "openai_embedding_model", "deepseek_embedding_model"],
  sentiment: [
    "voice_sentiment_enabled", "voice_sentiment_model", "voice_sentiment_timeout_seconds", "voice_sentiment_max_concurrent_jobs",
  ],
  capacity: ["llm_max_tokens", "analysis_concurrency"],
};

const sectionIds = new Set<string>(SETTINGS_GROUPS.flatMap((group) => group.sections.map(([id]) => id)));
const legacyModelSections = new Set([
  "asr", "contact_summary", "diarization", "analysis", "assistant", "coach", "meeting", "decision", "embedding", "sentiment", "capacity",
]);

export function resolveSettingsSection(params: URLSearchParams): SettingsSection {
  const tab = params.get("tab");
  if (tab === "models") {
    const capability = params.get("capability");
    return capability && legacyModelSections.has(capability) ? capability as SettingsSection : "asr";
  }
  if (tab === "prompts") return "analysis";
  return tab && sectionIds.has(tab) ? tab as SettingsSection : "connection";
}

export function hasSettingsForm(section: SettingsSection) {
  return section === "routes" || section in FIELDS;
}

function chainValue(value: unknown): unknown[] {
  if (typeof value !== "string") return [];
  try {
    const parsed: unknown = JSON.parse(value);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function settingsValue(settings: PlatformSettings | null, key: keyof PlatformSettings) {
  const value = settings?.[key];
  return key === "asr_chain" || key === "analysis_chain" || key === "contact_summary_chain" ? chainValue(value) : value;
}

function sameValue(a: unknown, b: unknown) {
  return JSON.stringify(a) === JSON.stringify(b);
}

export function settingsPatch(section: SettingsSection, draft: PlatformSettings, baseline: PlatformSettings | null) {
  const patch: Record<string, unknown> = {};
  for (const key of FIELDS[section] ?? []) {
    const value = settingsValue(draft, key);
    if (!sameValue(value, settingsValue(baseline, key))) patch[key] = value;
  }
  return patch;
}

export function mergeSettingsDraft(
  current: PlatformSettings,
  submitted: PlatformSettings,
  baseline: PlatformSettings | null,
  saved: PlatformSettings,
  patch: Record<string, unknown>,
) {
  const next = { ...saved };
  for (const key of Object.keys(current) as (keyof PlatformSettings)[]) {
    const reference = Object.hasOwn(patch, key) ? submitted : baseline;
    if (reference && !sameValue(settingsValue(current, key), settingsValue(reference, key))) {
      Object.assign(next, { [key]: current[key] });
    }
  }
  return next;
}
