import type { AssistantChart } from "../types";

export type DeliveryPlatform = "telegram" | "bale" | "rubika" | "soroush";
export type DeliveryFormat = "pdf" | "markdown" | "xlsx";
export type SendOn = "success" | "error" | "both";
/**
 * A channel names a **link id**, never a chat id: `GET /v1/messenger/links` only ever ships
 * `chat_id_masked`, so the panel has no raw id to send and the server resolves the chat itself.
 * A revoked link then simply resolves to no destination, with nobody having to edit the report.
 */
export type DeliveryChannel =
  | { kind: "link"; link_id: string; label?: string | null }
  | { kind: "role"; platform: DeliveryPlatform; role: "org_admin" | "operator" | "viewer" };
/** Mirrors `services/report_delivery_config.py` exactly; `send_hour` applies to the error digest only. */
export type DeliveryConfig = { channels: DeliveryChannel[]; formats: DeliveryFormat[]; send_on: SendOn; send_hour: number | null; digest_on_failure: boolean; sms_to_admins: boolean };
export const EMPTY_DELIVERY: DeliveryConfig = { channels: [], formats: [], send_on: "both", send_hour: null, digest_on_failure: true, sms_to_admins: false };
/** Mirrors `scheduled_report_deliveries`; `delivery.config` may be null for a run whose report is gone. */
export type ReportDelivery = { id: string; platform: string; format: DeliveryFormat; recipient_label: string | null; chat_id_masked: string; chat_type: string; status: "pending" | "sending" | "sent" | "failed" | "skipped"; attempts: number; next_attempt_at: string | null; error_code: string | null; error_detail: string | null; sent_at: string | null };
export type RunDeliveries = { config: DeliveryConfig | null; items: ReportDelivery[] };
export type ReportInput = { name: string; instructions: string; enabled: boolean; schedule_mode: "interval" | "fixed"; interval_hours: number | null; fixed_hours: number[]; max_retries: number; retry_base_minutes: number; delivery: DeliveryConfig };
export type Report = ReportInput & { id: string; next_run_at: string | null; archived_at: string | null };
export type Run = { id: string; report_id: string; name: string; title?: string | null; instructions: string; trigger: string; status: string; from_date: string; to_date: string; timezone: string; content: string | null; charts?: AssistantChart[]; error_detail: string | null; created_at: string; sources: {call_id: string}[]; model: string | null; attempt_count: number; max_retries: number; next_attempt_at: string | null; coverage: Record<string, unknown> };
export type RunSummary = Pick<Run, "id" | "report_id" | "name" | "title" | "trigger" | "status" | "from_date" | "to_date" | "created_at" | "error_detail" | "attempt_count" | "max_retries" | "next_attempt_at" | "coverage">;
export type SharedReport = Pick<Run, "name" | "title" | "instructions" | "from_date" | "to_date" | "timezone" | "content" | "charts" | "coverage"> & { source_count: number };
