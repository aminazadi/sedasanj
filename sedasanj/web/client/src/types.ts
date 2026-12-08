export type Sentiment = "angry" | "sad" | "neutral" | "satisfied" | "happy";
export type SentimentTrajectory = "improved" | "worsened" | "stable";

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface CallSummary {
  id: string;
  asterisk_uniqueid: string;
  caller_number: string | null;
  dialed_number: string | null;
  caller_name?: string | null;
  dialed_name?: string | null;
  direction: string | null;
  agent_extension: string | null;
  caller_extension?: string | null;
  dialed_extension?: string | null;
  pbx_evidence?: string | null;
  started_at: string;
  ended_at: string;
  updated_at: string;
  duration_ms: number;
  call_type: "answered" | "no_answer" | "busy" | "congestion" | "failed" | "canceled" | "voicemail";
  voicemail_context: string | null;
  voicemail_folder: string | null;
  voicemail_message_id: string | null;
  billed_seconds: number | null;
  status: string;
  error_code: string | null;
  progress_pct: number;
  progress_detail: string | null;
  processing: boolean;
  recovery_pending: boolean;
  summary: string | null;
  sentiment: Sentiment | null;
  sentiment_trajectory: SentimentTrajectory | null;
  intent: string | null;
}

export interface CallPage {
  items: CallSummary[];
  next_cursor: string | null;
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Page<T> {
  items: T[];
  next_cursor: string | null;
  total: number;
}

export interface Utterance {
  channel: number;
  t_start_ms: number;
  t_end_ms: number;
  text: string;
  source_text?: string | null;
  uncertain?: boolean;
}

export interface CorrectionStatus {
  id: string;
  status: "queued" | "running" | "validating" | "succeeded" | "failed";
  trigger: "automatic" | "manual";
  mode: "text_only" | "audio_only" | "two_stage";
  audio_models: string[];
  text_models: string[];
  provider_model: string | null;
  error_code: string | null;
  error_detail: string | null;
  uncertain_items: Array<Record<string, unknown>>;
  uncertain_count: number;
  uncertain_ratio: number;
  queued_at: string;
  started_at: string | null;
  provider_submitted_at: string | null;
  completed_at: string | null;
}

export interface AsrTranscriptRevision {
  id: string;
  status: "queued" | "running" | "succeeded" | "failed";
  trigger: "initial" | "manual";
  full_text: string | null;
  asr_model: string | null;
  asr_version: string | null;
  asr_identity: string | null;
  speaker_mode: string | null;
  timestamp_source: string | null;
  error_code: string | null;
  error_detail: string | null;
  created_at: string;
  completed_at: string | null;
  activated_at: string | null;
  active: boolean;
  correction_status: CorrectionStatus["status"] | null;
  utterances: Utterance[];
  corrected_utterances: Utterance[];
}

export interface SentimentPoint {
  label: Sentiment;
  score: number;
}

export interface PartySentiment {
  start: SentimentPoint;
  end: SentimentPoint;
  overall: SentimentPoint;
  delta: number;
  trajectory: SentimentTrajectory;
  timeline: SentimentWindow[];
}

export interface SentimentWindow {
  t_start_ms: number;
  t_end_ms: number;
  label: Sentiment;
  score: number;
  valence: number;
}

export interface DualPartySentiment {
  caller: PartySentiment;
  agent: PartySentiment | null;
}

export interface SentimentProfile {
  text: DualPartySentiment | null;
  voice: DualPartySentiment | null;
  voice_model: string | null;
}

export interface Insights {
  summary: string | null;
  keywords: string[] | null;
  sentiment: Sentiment | null;
  sentiment_score: number | null;
  sentiment_profile: SentimentProfile | null;
  intent: string | null;
  topics: string[] | null;
  ner: Record<string, string[]> | null;
  action_items: string[] | null;
}

export interface CallDetail extends CallSummary {
  audio_available: boolean;
  can_retry_transcription: boolean;
  transcript: string | null;
  corrected_transcript: string | null;
  corrected_transcript_at: string | null;
  asr_model: string | null;
  active_asr_revision_id: string | null;
  speaker_mode: string | null;
  utterances: Utterance[];
  raw_utterances: Utterance[];
  speaker_labels: Record<number, string>;
  correction: CorrectionStatus | null;
  insights: Insights | null;
  sales: {
    funnel_stage: string;
    outcome: string;
    certainty: string;
    confidence: number;
    product: string | null;
    objections: string[];
    win_loss_reason: string | null;
    next_action: string | null;
    next_action_due_at: string | null;
    evidence: Array<{ text: string; t_start_ms: number | null; t_end_ms: number | null }>;
  } | null;
  tasks: FollowUpTask[];
  analysis_run_id: string | null;
  prompt_version: string | null;
  llm_model: string | null;
  memory_sha256: string | null;
  memory_versions: Array<{ id: string; logical_key: string; version: number; category: string }>;
  error_detail: string | null;
  processing_events: ProcessingEvent[];
}

export interface ScoreCriterion {
  title: string;
  description: string;
  weight: number;
}

export interface ScoreRubric {
  id: string;
  version: number;
  criteria: ScoreCriterion[];
  active: boolean;
  created_at: string;
}

export interface OperatorScore {
  id: string;
  call_id: string;
  operator_id: string | null;
  operator_label: string;
  status: string;
  total_score: number | null;
  criteria_scores: Array<{ title: string; score: number; evidence?: string; t_start_ms?: number }> | null;
  created_at: string;
  completed_at: string | null;
}

export type CoachSeverity = "high" | "medium" | "low";
export type CoachPattern = "new" | "recurring" | "improving";

export interface CoachDimension {
  key: string;
  label_fa: string;
  score: number | null;
  verdict: string;
}

export interface CoachIssue {
  severity: CoachSeverity;
  title: string;
  evidence_quote: string;
  turn_ref: string;
  why_it_hurts: string;
  better_phrase: string;
  pattern: CoachPattern;
  pattern_note: string;
  dimension: string;
  evidence_verified: boolean | null;
}

export interface CoachResult {
  insufficient_evidence: boolean;
  insufficient_reason: string;
  headline: string;
  narrative: string;
  dimensions: CoachDimension[];
  issues: CoachIssue[];
  strengths: Array<{ title: string; evidence_quote: string }>;
  missed_opportunities: string[];
  next_call_drills: string[];
  confidence: "low" | "medium" | "high";
}

export interface OperatorCoach {
  id: string;
  call_id: string;
  operator_id: string | null;
  operator_label: string;
  status: "queued" | "running" | "succeeded" | "failed" | "skipped";
  model: string;
  provider: string;
  result: CoachResult | null;
  skip_reason: string | null;
  error_code: string | null;
  error_detail: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface OperatorScoreReport {
  from_date: string | null;
  to_date: string | null;
  ranking_visible: boolean;
  items: Array<{ operator_id: string | null; operator_label: string; average_score: number | null; scored_calls: number; rank: number | null }>;
  total: number;
}

export interface ChatConversation {
  id: string;
  call_id: string | null;
  mode: "normal" | "training";
  title: string | null;
  archived_at: string | null;
  pinned_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  status: string;
  model: string | null;
  sources: AssistantCallSource[] | null;
  attachments?: AssistantMessageAttachments | null;
  tool_runs: AssistantToolRun[];
  memory_drafts?: OrganizationMemory[];
  created_at: string;
}

export interface OrganizationMemory {
  id: string;
  logical_key: string;
  version: number;
  supersedes_id: string | null;
  category: "organization_profile" | "products_services" | "terminology" | "policies" | "analysis_rules" | "freeform";
  title: string;
  content: string;
  structured_payload: Record<string, unknown>;
  tags: string[];
  applies_to: Array<"assistant" | "correction" | "analysis" | "scoring">;
  status: "draft" | "active" | "rejected" | "superseded" | "archived";
  lock_version: number;
  conflicts: string[];
  created_at: string;
  updated_at: string;
  approved_at: string | null;
}

export interface AssistantContextOptions {
  operators: Array<{ id: string; label: string; extension: string | null }>;
  conversations: Array<{ id: string; label: string; updated_at: string; archived: boolean }>;
  tools: Array<{ name: string; title: string; description: string }>;
}

export interface AssistantMessageAttachments {
  operator_id: string | null;
  conversation_ids: string[];
  from_date: string | null;
  to_date: string | null;
  tool_names: string[];
}

export interface AssistantCallSource {
  call_id: string;
  started_at: string | null;
  ended_at?: string | null;
  caller_number?: string | null;
  dialed_number?: string | null;
  direction?: string | null;
  agent_extension?: string | null;
  duration_ms?: number | null;
  status?: string | null;
  summary: string | null;
  intent?: string | null;
  sentiment?: Sentiment | null;
}

export interface AssistantExportFile {
  export_id: string;
  name: string;
  format: "csv" | "json" | "xlsx" | "pdf" | "md" | "txt";
  size: number;
  rows: number;
  expires_at: string;
  expires_in_minutes: number;
}

export interface AssistantToolRun {
  tool_call_id: string;
  name: string;
  title: string;
  status: "running" | "succeeded" | "failed";
  duration_ms: number | null;
  summary: string | null;
  error_code: string | null;
  charts?: AssistantChart[];
  files?: AssistantExportFile[];
}

export interface AssistantChart {
  id: string;
  title: string;
  type: "bar" | "horizontal_bar" | "line" | "area" | "pie" | "donut" | "radar" | "radial_bar" | "scatter" | "composed" | "treemap" | "funnel";
  size: "half" | "full";
  value_label: string;
  secondary_value_label?: string | null;
  data: Array<{ label: string; value: number; secondary_value?: number }>;
}

export interface ProcessingEvent {
  id: string;
  kind: "pipeline" | "asr" | "emotion" | "correction" | "llm" | "notify";
  level: "info" | "success" | "warning" | "error";
  status: string | null;
  progress_pct: number | null;
  message: string;
  error_code: string | null;
  error_detail: string | null;
  step_key: string | null;
  created_at: string;
}

export interface MeetingProcessingEvent {
  id: string;
  step_key: string;
  kind: string;
  status: string;
  detail: string | null;
  created_at: string;
}

export interface AnalyticsBucket {
  key: string;
  count: number;
}

export interface AnalyticsTrendPoint {
  date: string;
  missed_calls: number;
  voicemail_calls: number;
  call_types: Record<string, number>;
  angry: number;
  sad: number;
  neutral: number;
  satisfied: number;
  happy: number;
}

export interface AnalyticsSummary {
  from_date: string;
  to_date: string;
  total_calls: number;
  answered_calls: number;
  missed_calls: number;
  voicemail_calls: number;
  voicemail_duration_ms: number;
  voicemail_transcribed: number;
  voicemail_transcription_rate: number;
  call_types: AnalyticsBucket[];
  total_minutes: number;
  intents: AnalyticsBucket[];
  sentiments: AnalyticsBucket[];
  caller_trajectories: AnalyticsBucket[];
  agent_sentiments: AnalyticsBucket[];
  agent_trajectories: AnalyticsBucket[];
  trend: AnalyticsTrendPoint[];
}

export interface RateMetric {
  value: number | null;
  numerator: number;
  denominator: number;
  previous_value?: number | null;
  change?: number | null;
}

export interface KpiDashboard {
  from_date: string;
  to_date: string;
  role: string;
  settings: {
    minimum_sample_size: number;
    operator_team_comparison_visible: boolean;
  };
  internal_calls?: { total: number; answered: number; avg_duration_seconds: number; included_in_kpi: boolean };
  dashboard_widgets: string[];
  trend: Array<{
    date: string;
    calls: number;
    answered_calls: number;
    missed_calls: number;
    voicemail_calls: number;
    call_types: Record<string, number>;
    effective_calls: number;
    opportunities: number;
    wins: number;
    quality_score: number | null;
    positive_sentiments: number;
    sentiment_known: number;
  }>;
  sentiments: AnalyticsBucket[];
  cards: {
    total_calls: number;
    missed_calls: number;
    voicemail_calls: number;
    previous_voicemail_calls: number;
    voicemail_total_duration_ms: number;
    voicemail_average_duration_ms: number;
    voicemail_transcribed_calls: number;
    voicemail_transcription_rate: number;
    previous_total_calls: number;
    previous_missed_calls: number;
    effective_calls: number;
    opportunities: number;
    explicit_wins: number;
    previous_explicit_wins: number;
    previous_opportunities: number;
    answer_rate: RateMetric;
    satisfaction_rate: RateMetric;
    previous_quality_score: number | null;
    previous_revenue: number;
    probable_opportunities: number;
    probable_opportunity_rate: RateMetric;
    unknown_outcomes: number;
    ai_win_rate: RateMetric;
    crm_conversion_rate: RateMetric;
    outcome_coverage: RateMetric;
    revenue: number;
    pipeline_value: number;
    currency: string | null;
    quality_score: number | null;
    follow_up_sla_rate: RateMetric;
    sentiment_improvement: RateMetric;
    hot_unassigned: number;
    talk_balance: {
      agent_percent: number | null;
      caller_percent: number | null;
    };
    task_summary: {
      open: number;
      done: number;
      overdue: number;
      completion_rate: RateMetric;
    };
    goal_achievement: Array<{ metric: string; actual: number | null; target: number; achievement: number | null; valid_from: string; valid_to: string }>;
  };
  call_types: AnalyticsBucket[];
  voicemail_mailboxes: Array<{ mailbox: string; count: number }>;
  funnel: Array<{ key: string; count: number; pass_rate: number | null; drop_rate: number | null; previous_count?: number; change_percent?: number | null }>;
  funnel_views: {
    engagement: Array<{ key: string; count: number; pass_rate: number | null; drop_rate: number | null }>;
    sales: Array<{ key: string; count: number; pass_rate: number | null; drop_rate: number | null }>;
  };
  breakdowns: {
    topics: Array<[string, number]>;
    objections: Array<[string, number]>;
    products: Array<[string, number]>;
    win_loss_reasons: Array<[string, number]>;
    campaigns: Array<{ key: string; calls: number; opportunities: number; wins: number; conversion: RateMetric }>;
    campaigns_total: number;
  };
  operators: Array<{
    operator_id: string;
    operator_label: string;
    calls: number;
    missed_calls: number;
    wins: number;
    opportunities: number;
    conversion: RateMetric;
    quality_score: number | null;
    sample_sufficient: boolean;
    agent_talk_ratio: number | null;
    previous_quality_score: number | null;
  }>;
  operators_total: number;
  actions: Array<{ type: string; severity: string; call_id: string | null; title: string; due_at: string | null; meta?: Record<string, string | number> }>;
  coaching: {
    strengths: Array<{ title: string; average: number; call_id: string; evidence: string | null }>;
    improvements: Array<{ title: string; average: number; call_id: string; evidence: string | null }>;
  };
  filters: {
    directions: string[];
    campaigns: string[];
    sources: string[];
    intents: string[];
    certainties: string[];
    teams: Array<{ id: string; name: string }>;
    operators: Array<{ id: string; name: string }>;
  };
}

export interface Balance {
  seconds: number;
  minutes: number;
  toman: number;
  price_per_minute_toman: number;
  expiring_seconds: number;
  purchased_seconds: number;
  next_expiration_at: string | null;
}

export interface PublicPlan {
  code: string;
  is_trial: boolean;
  sellable: boolean;
  featured: boolean;
  monthly_included_minutes: number;
  name: string;
  version: number;
  annual_price_toman: number | null;
  base_operators: number;
  intro_minutes: number;
  overage_price_per_minute_toman: number;
  assistant_tier: string;
  assistant_monthly_messages: number;
  assistant_source_limit: number;
  allows_extra_operators: boolean;
  extra_operator_annual_toman: number | null;
  trial_days: number | null;
}

export interface ScheduledChange {
  id: string;
  kind: "upgrade" | "downgrade";
  status: string;
  target_plan_code: string | null;
  target_plan_name: string | null;
  extra_operators: number;
  effective_at: string | null;
  order_id: string | null;
}

export interface SubscriptionInfo {
  status: string;
  plan_code: string | null;
  plan_name: string | null;
  billing_period: string | null;
  cancel_at_period_end: boolean;
  extra_operators: number;
  max_operators: number;
  assistant_monthly_messages: number;
  assistant_messages_used: number;
  assistant_messages_remaining: number;
  llm_tokens_unlimited?: boolean;
  llm_tokens_limit?: number | null;
  llm_tokens_used?: number;
  llm_tokens_plan_remaining?: number | null;
  llm_tokens_topup_remaining?: number;
  llm_tokens_remaining?: number | null;
  llm_tokens_unavailable_events?: number;
  assistant_quota_period_start: string | null;
  plan_monthly_minutes: number;
  period_end: string | null;
  grace_ends_at: string | null;
  scheduled_change: ScheduledChange | null;
}

export interface LedgerEntry {
  id: string;
  call_id: string | null;
  kind: string;
  seconds_delta: number;
  toman_delta: number;
  created_at: string;
}

export interface Package {
  id: string;
  name: string;
  minutes: number;
  price_toman: number;
}

export interface ApiKey {
  id: string;
  key_prefix: string;
  label: string | null;
  archive_format: "wav" | "gzip" | "zip";
  archive_password_configured: boolean;
  scopes: string[];
  expires_at: string | null;
  allowed_cidrs: string[];
  last_used_at: string | null;
  last_used_ip: string | null;
  revoked_at: string | null;
  created_at: string;
}

export interface ApiKeyCreated extends ApiKey {
  secret: string;
}

export interface Webhook {
  id: string;
  url: string;
  events: string[];
  active: boolean;
  description: string | null;
  consecutive_failures: number;
  disabled_at: string | null;
  disabled_reason: string | null;
  secret_rotated_at: string | null;
  created_at: string | null;
}

export interface WebhookDelivery {
  id: string;
  delivery_id: string | null;
  event: string;
  call_id: string | null;
  attempt: number;
  status_code: number | null;
  error: string | null;
  latency_ms: number | null;
  next_retry_at: string | null;
  created_at: string;
}

export interface WebhookTestResult {
  delivery: WebhookDelivery;
  ok: boolean;
}

export interface WebhookCreated extends Webhook {
  secret: string;
}

export interface User {
  id: string;
  email: string;
  role: string;
  is_primary_admin?: boolean;
  panel_permissions?: string[] | null;
  effective_panel_permissions?: string[];
  mobile_number: string | null;
  extension: string | null;
  display_name: string | null;
  profile_context: string | null;
  created_at: string;
}

export interface AccountInfo {
  tenant: {
    id: string;
    name: string;
    max_operators: number;
  };
  user: User;
}

export type TaskStatus = "open" | "in_progress" | "done";
export type TaskPriority = "low" | "normal" | "high";

export interface TaskPerson { id: string; name: string }
export interface TaskPage {
  items: FollowUpTask[]; total: number; limit: number; offset: number;
  counts: Record<string, number>; today: string;
}
export interface TaskEvent {
  id: string; actor_id: string | null; actor_name: string | null;
  kind: string; changes: Record<string, { before: unknown; after: unknown }>;
  note: string | null; created_at: string;
}
export interface TaskHistoryPage { items: TaskEvent[]; total: number; limit: number; offset: number }

export interface FollowUpTask {
  assignee_id: string | null;
  assignee_name: string | null;
  is_overdue: boolean;
  assignee_access_valid: boolean;
  origin: "analysis" | "manual";
  version: number;
  id: string;
  call_id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: TaskPriority | null;
  due_date: string | null;
  source_phone: string | null;
  caller_number: string | null;
  dialed_number: string | null;
  agent_extension: string | null;
  created_at: string;
  completed_at: string | null;
  updated_at: string;
}

export interface TaskDay {
  date: string;
  items: FollowUpTask[];
}

export interface TaskBoard {
  today: FollowUpTask[];
  upcoming: TaskDay[];
  completed: FollowUpTask[];
  open_count: number;
  today_count: number;
  upcoming_count: number;
  completed_count: number;
}

export interface Contact {
  id: string;
  name: string;
  phone_number: string;
  company: string | null;
  email: string | null;
  province: string | null;
  city: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ContactPage {
  items: Contact[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface ContactImportReport {
  accepted_numbers: string[];
  dry_run: boolean;
  mode: "skip" | "update";
  total_rows: number;
  created: number;
  updated: number;
  skipped: number;
  error_count: number;
  errors: Array<{ row: number; message: string }>;
}

export interface IranGeo {
  provinces: Array<{ name: string; cities: string[] }>;
}

export interface PbxExtension {
  id: string;
  extension: string;
  pbx_name: string | null;
  active: boolean;
  contact_id: string | null;
  contact_name: string | null;
  user_id: string | null;
  user_name: string | null;
  owner_conflict?: boolean;
  synced_at: string;
}

export type MeetingStatus = "receiving" | "processing" | "complete" | "failed_retryable" | "failed_terminal" | "canceled";

export interface MeetingListItem {
  id: string;
  title: string | null;
  status: MeetingStatus;
  owner_id: string;
  owner_name: string | null;
  started_at: string;
  ended_at: string | null;
  duration_ms: number | null;
  speaker_count: number;
  summary: string | null;
  progress_pct: number;
  /** "text": the app sent only the on-device transcript, never audio. */
  input_kind?: "audio" | "text";
  /** True while the meeting is still being received or analysed. */
  processing: boolean;
}

export interface MeetingPage {
  items: MeetingListItem[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface MeetingSegment {
  speaker_idx: number;
  t_start_ms: number;
  t_end_ms: number;
  text: string;
}

export interface MeetingSpeaker {
  speaker_idx: number;
  label: string;
  user_id: string | null;
}

export interface MeetingAttendee {
  profile_client_id: string;
  name: string;
}

export interface MeetingActionItem {
  text: string;
  assignee: string | null;
  due: string | null;
}

export interface MeetingMinutes {
  version: number;
  /** Full rendered minutes (markdown); older minutes may have only the flat fields below. */
  content_md?: string;
  model?: string | null;
  provider?: string | null;
  summary: string;
  decisions: string[];
  action_items: MeetingActionItem[];
  created_at: string;
}

export interface MeetingDetail extends MeetingListItem {
  output_type_code: string | null;
  progress_detail: string | null;
  error_code: string | null;
  audio_available: boolean;
  segments: MeetingSegment[];
  speakers: MeetingSpeaker[];
  attendees?: MeetingAttendee[];
  minutes: MeetingMinutes | null;
  processing_events: MeetingProcessingEvent[];
}

export interface MeetingPairingCode {
  pairing_code: string;
  expires_at: string;
  server_url: string;
}

export interface MeetingDevice {
  id: string;
  label: string;
  token_prefix: string;
  last_used_at: string | null;
  created_at: string;
  revoked_at: string | null;
}
