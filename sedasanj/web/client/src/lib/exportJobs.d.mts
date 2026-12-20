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
