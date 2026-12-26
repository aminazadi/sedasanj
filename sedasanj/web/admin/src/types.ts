export interface Kpis {
  tenants_active: number;
  calls_today: number;
  calls_failed_today: number;
  minutes_today: number;
  queue_depth: Record<string, number>;
  jobs_failed_retryable: number;
}

export type CallAsrMode = "legacy" | "vad_segment";
export type CallAsrProfile = "jalase_negar" | "telephony";

export interface Tenant {
  call_asr_mode: CallAsrMode | "inherit";
  call_asr_profile: CallAsrProfile | "inherit";
  id: string;
  name: string;
  status: string;
  timezone: string;
  price_per_minute_toman: number;
  plan_monthly_minutes?: number;
  max_concurrent_jobs: number;
  audio_retention_days: number;
  max_operators: number;
  created_at: string;
}

export interface TenantUser {
  id: string;
  email: string;
  role: string;
  mobile_number: string | null;
  extension: string | null;
  created_at: string;
}

export interface TenantDetail extends Tenant {
  balance_seconds: number;
  balance_toman: number;
  calls_total: number;
  users: TenantUser[];
}

export interface TenantDatabaseStatus {
  tenant_id: string;
  tenant_name: string;
  tenant_status: string;
  database_name: string | null;
  database_status: string;
  schema_revision: string | null;
  last_health_at: string | null;
  last_healthy_backup_at: string | null;
  migration_status: string | null;
  migration_phase: string | null;
  migration_error: string | null;
  migration_error_info: { code: string; message: string; action: string } | null;
  cutover_at: string | null;
  rollback_until: string | null;
  backup_status: string | null;
  backup_completed_at: string | null;
  backup_checksum: string | null;
  backup_id: string | null;
  backup_restore_verified_at: string | null;
  backup_error_info: { code: string; message: string; action: string; detail: string } | null;
}

export interface Job {
  id: string;
  tenant_id: string;
  call_id: string;
  kind: string;
  status: string;
  attempt: number;
  run_after: string;
  error_code: string | null;
  error_detail: string | null;
  tenant_status: string | null;
  queued_age_hours: number | null;
}

export interface Package {
  id: string;
  name: string;
  minutes: number;
  price_toman: number;
  active: boolean;
}

export interface AuditEvent {
  id: string;
  actor_type: string;
  actor_id: string | null;
  tenant_id: string | null;
  action: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface LedgerEntry {
  id: string;
  call_id: string | null;
  kind: string;
  seconds_delta: number;
  toman_delta: number;
  created_at: string;
}

export interface ChainStep {
  provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  model: string;
}

export interface PlatformSettings {
  asr_model: string;
  llm_provider: "local" | "voicesanj";
  llm_model: string;
  chat_model: string;
  prompt_version: string;
  prompt_versions: string[];
  extract_prompt: string;
  assistant_instructions: string;
  public_assistant_instructions: string;
  coach_prompt: string;
  meeting_prompt: string;
  api_key_configured: boolean;
  api_key_hint: string;
  voicesanj_base_url: string;
  asr_provider: "local" | "voicesanj" | "openai_compatible";
  asr_base_url: string;
  asr_api_key_configured: boolean;
  asr_api_key_hint: string;
  local_asr_available: boolean;
  audio_preprocessing_enabled: boolean;
  audio_denoiser_model: string;
  audio_enhancement_model: string;
  audio_target_loudness_lufs: number;
  audio_max_gain_db: number;
  analysis_concurrency: number;
  decision_model: string;
  decision_fallback_model: string;
  decision_confidence_threshold: number;
  decision_api_key_configured: boolean;
  decision_api_key_hint: string;
  embedding_base_url: string;
  embedding_model: string;
  embedding_api_key_configured: boolean;
  embedding_api_key_hint: string;
  audio_denoiser_models: AudioProcessingModel[];
  audio_enhancement_models: AudioProcessingModel[];
  mono_diarization_enabled: boolean;
  diarization_model: string;
  diarization_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  ninerouter_diarization_model: string;
  bifrost_diarization_model: string;
  turn_min_seconds: number;
  turn_padding_seconds: number;
  turn_merge_gap_ms: number;
  chat_route: "durable" | "synchronous";
  coach_route: "durable" | "synchronous";
  meeting_route: "durable" | "synchronous";
  assistant_tool_mode: "auto" | "native" | "structured";
  assistant_max_tool_calls: number;
  assistant_max_discovery_rounds: number;
  assistant_export_ttl_minutes: number;
  assistant_parallel_tools: number;
  assistant_enabled_tools: string[];
  correction_enabled: boolean;
  correction_mode: "text_only" | "audio_only" | "two_stage";
  call_asr_mode: CallAsrMode;
  call_asr_profile: CallAsrProfile;
  call_asr_telephony_threshold: number | null;
  call_asr_fallback_models: string[];
  call_asr_model: string;
  correction_audio_models: string[];
  correction_text_models: string[];
  correction_prompt: string;
  correction_strictness: "strict" | "balanced";
  correction_max_uncertain_ratio: number;
  correction_timeout_seconds: number;
  correction_max_retries: number;
  correction_failure_policy: "stop" | "continue_with_source";
  llm_max_tokens: number;
  voice_sentiment_enabled: boolean;
  voice_sentiment_model: string;
  voice_sentiment_timeout_seconds: number;
  voice_sentiment_max_concurrent_jobs: number;
  contact_summary_include_notes: boolean;
  contact_summary_include_crm: boolean;
  contact_summary_context_chars: number;
  asr_ai_provider: "local" | "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  analysis_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  assistant_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  coach_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  coach_enabled: boolean;
  coach_model: string;
  coach_history_limit: number;
  coach_min_duration_seconds: number;
  ninerouter_coach_model: string;
  ninerouter_direct_coach_prompt: string;
  contact_summary_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  contact_summary_enabled: boolean;
  contact_summary_model: string;
  contact_summary_history_limit: number;
  ninerouter_contact_summary_model: string;
  ninerouter_direct_contact_summary_prompt: string;
  jalase_standalone_enabled: boolean;
  jalase_tokens_per_hour: number;
  jalase_reward_cap_percent: number;
  jalase_invite_tokens: number;
  meeting_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  meeting_model: string;
  meeting_block_chars: number;
  ninerouter_meeting_model: string;
  ninerouter_direct_meeting_prompt: string;
  contact_summary_route: "durable" | "synchronous";
  contact_summary_prompt: string;
  asr_chain: string;
  analysis_chain: string;
  assistant_chain: string;
  coach_chain: string;
  meeting_chain: string;
  contact_summary_chain: string;
  correction_chain: string;
  decision_chain: string;
  correction_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  decision_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  embedding_provider: "aiservice" | "ninerouter_direct" | "bifrost_direct" | "openai_direct" | "deepseek_direct";
  ninerouter_base_url: string;
  ninerouter_configuration_error?: string;
  ninerouter_api_key_configured: boolean;
  ninerouter_api_key_hint: string;
  ninerouter_connect_timeout_seconds: number;
  ninerouter_read_timeout_seconds: number;
  bifrost_base_url: string;
  bifrost_configuration_error?: string;
  bifrost_api_key_configured: boolean;
  bifrost_api_key_hint: string;
  bifrost_connect_timeout_seconds: number;
  bifrost_read_timeout_seconds: number;
  bifrost_asr_model: string;
  bifrost_analysis_model: string;
  bifrost_assistant_model: string;
  bifrost_correction_models: string[];
  bifrost_decision_model: string;
  bifrost_embedding_model: string;
  bifrost_coach_model: string;
  bifrost_meeting_model: string;
  bifrost_contact_summary_model: string;
  openai_base_url: string;
  openai_configuration_error?: string;
  openai_api_key_configured: boolean;
  openai_api_key_hint: string;
  openai_connect_timeout_seconds: number;
  openai_read_timeout_seconds: number;
  openai_asr_model: string;
  openai_analysis_model: string;
  openai_assistant_model: string;
  openai_correction_models: string[];
  openai_decision_model: string;
  openai_embedding_model: string;
  openai_coach_model: string;
  openai_meeting_model: string;
  openai_contact_summary_model: string;
  openai_diarization_model: string;
  deepseek_base_url: string;
  deepseek_configuration_error?: string;
  deepseek_api_key_configured: boolean;
  deepseek_api_key_hint: string;
  deepseek_connect_timeout_seconds: number;
  deepseek_read_timeout_seconds: number;
  deepseek_asr_model: string;
  deepseek_analysis_model: string;
  deepseek_assistant_model: string;
  deepseek_correction_models: string[];
  deepseek_decision_model: string;
  deepseek_embedding_model: string;
  deepseek_coach_model: string;
  deepseek_meeting_model: string;
  deepseek_contact_summary_model: string;
  deepseek_diarization_model: string;
  ninerouter_asr_model: string;
  ninerouter_analysis_model: string;
  ninerouter_assistant_model: string;
  ninerouter_correction_models: string[];
  ninerouter_decision_model: string;
  ninerouter_embedding_model: string;
  ninerouter_direct_asr_prompt: string;
  ninerouter_direct_analysis_prompt: string;
  ninerouter_direct_assistant_prompt: string;
  ninerouter_direct_correction_prompt: string;
  ninerouter_direct_decision_prompt: string;
}

export interface AssistantKnowledgeStatus {
  embedding_model: string;
  embedding_provider: string;
  embedding_configured: boolean;
  ready: number;
  pending: number;
  failed: number;
  chunks: number;
  latest_error: string | null;
}

export interface AudioProcessingModel {
  id: string;
  label: string;
  description: string;
}

export interface ProviderModel {
  id: string;
  kind: string;
  display_name: string;
  description: string;
  recommended: boolean;
  available: boolean | null;
  status: string | null;
  language: string | null;
  model_id: string | null;
  architecture: string | null;
  license: string | null;
}

export interface UserAdmin {
  id: string;
  tenant_id: string;
  name: string | null;
  mobile: string | null;
  email: string;
  role: string;
  product: "sedasanj" | "jalase_negar";
  signup_channel: string | null;
  tenant_name: string;
  tenant_status: string;
  plan_code: string | null;
  plan_name: string | null;
  subscription_status: string | null;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  next_cursor: string | null;
  total: number;
}

export interface PlanVersion {
  /** Version id; null for a plan that has no version yet. */
  id: string | null;
  plan_id: string;
  code: string;
  name: string;
  active: boolean;
  public: boolean;
  is_trial: boolean;
  sellable: boolean;
  sort_order: number;
  version?: number;
  status?: "draft" | "published" | "retired";
  effective_at?: string | null;
  annual_price_toman?: number | null;
  monthly_price_toman?: number;
  product?: "sedasanj" | "jalase_negar";
  base_operators?: number;
  intro_minutes?: number;
  overage_price_per_minute_toman?: number;
  assistant_tier?: string;
  assistant_monthly_messages?: number;
  assistant_source_limit?: number;
  assistant_model?: string | null;
  llm_monthly_tokens?: number | null;
  allows_extra_operators?: boolean;
  extra_operator_annual_toman?: number | null;
  trial_days?: number | null;
  subscription_count: number;
}

export interface SubscriptionAdmin {
  id: string;
  tenant_id: string;
  tenant_name: string;
  plan_code: string;
  plan_name: string;
  plan_version: number;
  status: string;
  billing_period: "annual" | "legacy_monthly" | "trial" | "legacy";
  period_start: string;
  period_end: string;
  cancel_at_period_end: boolean;
  base_operators: number;
  extra_operators: number;
  assistant_monthly_messages: number;
  llm_monthly_tokens?: number | null;
  next_plan_version_id?: string | null;
}

export type ModuleSeverity = "normal" | "recommended" | "critical" | "security";
export type ModuleReleaseStatus = "draft" | "published" | "revoked";

export interface ModuleRelease {
  archive_format?: "zip" | "tgz";
  lab_verified?: boolean;
  lab_evidence?: string | null;
  min_issabel_major?: number | null;
  max_issabel_major?: number | null;
  id: string;
  product: string;
  version: string;
  title: string;
  changelog_html: string;
  severity: ModuleSeverity;
  channel: "stable" | "beta";
  min_freepbx_major: number | null;
  max_freepbx_major?: number | null;
  min_php_version?: string | null;
  min_from_version: string | null;
  artifact_sha256: string;
  artifact_size: number;
  status: ModuleReleaseStatus;
  published_at: string | null;
  created_at: string;
  updated_at: string;
  installations: number;
}

export type JalaseNegarReleaseStatus = "draft" | "published" | "revoked";

export type JalaseNegarReleaseChannel = "stable" | "beta";

export interface JalaseNegarRelease {
  id: string;
  package_name: string;
  version_name: string;
  version_code: number;
  min_sdk: number;
  abis: string[];
  title: string;
  changelog_html: string;
  changelog_plain: string;
  artifact_sha256: string;
  artifact_size: number;
  signing_cert_sha256: string;
  status: JalaseNegarReleaseStatus;
  rollout_percent: number;
  min_supported_version_code: number;
  channel: JalaseNegarReleaseChannel;
  published_at: string | null;
  revoked_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface JalaseNegarReleasePage extends Page<JalaseNegarRelease> {
  latest_published_code: number | null;
}

export type MlModelChannel = "latest" | "champion";
export type MlModelStatus = "uploading" | "ready" | "revoked" | "deleted";

export interface MlModelRelease {
  id: string;
  kind: string;
  version: string;
  channel: MlModelChannel;
  status: MlModelStatus;
  sha256: string;
  size_bytes: number;
  dim: number | null;
  sample_rate: number | null;
  metrics: Record<string, unknown>;
  dataset_manifest_hash: string | null;
  training_run_id: string | null;
  signature: string | null;
  rollout_percent: number;
  pinned: boolean;
  created_at: string;
  ready_at: string | null;
  promoted_at: string | null;
  superseded_at: string | null;
  revoked_at: string | null;
  deleted_at: string | null;
}

export interface MlModelReleasePage extends Page<MlModelRelease> {
  kinds: string[];
  prev_retention_hours: number;
}

export interface ModuleZipInspection {
  rawname: string;
  version: string;
  sha256: string;
  size: number;
  latest_published: string | null;
  already_exists: boolean;
}

export interface ModuleInstallation {
  product?: string;
  issabel_version?: string | null;
  framework_version?: string | null;
  id: string;
  tenant_id: string;
  tenant_name: string | null;
  host_uuid: string;
  hostname: string | null;
  freepbx_version: string | null;
  php_version: string | null;
  module_version: string;
  service_status: string | null;
  last_seen_at: string;
  last_update_status: "started" | "succeeded" | "failed" | "rolled_back" | null;
  last_update_error: string | null;
  last_update_at: string | null;
  update_available: boolean;
  latest_version: string | null;
}

export interface ModuleInstallationStats {
  versions: Array<{ version: string; count: number }>;
  total: number;
  latest_version: string | null;
  failed_updates: number;
}

// --- help center ---
export type HelpKind = "article" | "error" | "faq";
export type HelpStatus = "draft" | "published";
export type HelpSeverity = "info" | "warning" | "error" | "critical";

export interface HelpCategory {
  id: string;
  slug: string;
  title: string;
  description: string;
  position: number;
  article_count: number;
}

export interface HelpArticleSummary {
  thumbnail_id: string | null;
  thumbnail_url: string | null;
  id: string;
  slug: string;
  title: string;
  summary: string;
  kind: HelpKind;
  category_id: string | null;
  status: HelpStatus;
  position: number;
  published_at: string | null;
  updated_at: string;
}

export interface HelpArticle extends HelpArticleSummary {
  body_html: string;
  error_codes: string[];
}

export interface HelpErrorCode {
  code: string;
  source: "module" | "api" | "worker";
  severity: HelpSeverity;
  title: string;
  quick_action: string;
  article_slug: string | null;
  article_title: string | null;
  article_published: boolean;
}

export interface HelpMedia {
  id: string;
  kind: "image" | "video";
  filename: string;
  content_type: string;
  size_bytes: number;
  alt: string;
  created_at: string;
  url: string;
}

export interface RouteCheckStep {
  provider: string;
  label: string;
  model: string;
  mode: "sync" | "durable";
  status: "ok" | "local" | "unknown" | "error";
  code: string | null;
  message: string;
}

export interface RouteCheckItem {
  capability: string;
  provider: string;
  gateway: string | null;
  model: string;
  status: "ok" | "local" | "unknown" | "error";
  code: string | null;
  message: string;
  steps: RouteCheckStep[];
}

export interface RouteCheckGateway {
  provider: string;
  label: string;
  status: string;
  url: string;
  version: string | null;
  message: string;
}

export interface RouteCheckResult {
  gateways: RouteCheckGateway[];
  gateway: RouteCheckGateway | null;
  capabilities: RouteCheckItem[];
  ok: boolean;
}
