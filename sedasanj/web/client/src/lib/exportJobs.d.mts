export function rangeValues(
  selection: { range: string; from?: string; to?: string }, now?: number,
): { from: string; to: string };
export function jobState(job: {
  status: string;
  can_cancel: boolean;
  can_download: boolean;
  can_retry: boolean;
  error_code: string | null;
}): { label: string; hint?: string; cancelPending?: boolean };
export const EXPORT_STATUS_LABELS: Record<string, string>;
export function statusLabel(status: string): string;
export function isActive(job: { status: string }): boolean;
export function progressPercent(job: {
  status: string;
  progress_done: number;
  progress_total: number;
}): number;
export function formatBytes(bytes: number | null | undefined): string;
export function expiryLabel(expiresAt: string | null | undefined, now?: Date): string;
export function downloadName(
  job: { filename?: string | null } | null | undefined,
  kind: string,
): string;
export function downloadPercent(loaded: number, total: number | null): number | null;
