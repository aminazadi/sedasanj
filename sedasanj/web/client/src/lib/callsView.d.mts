import type { CallSummary } from "../types";

type CallsView = "playlist" | "table";

export function callsView(params: URLSearchParams): CallsView;
export function withCallsView(params: URLSearchParams, view: CallsView): URLSearchParams;
export function callsFiltersKey(params: URLSearchParams): string;
export function selectedPlaylistIndex(items: CallSummary[], selectedId: string | null): number;
export function canQueueCall(call: CallSummary): boolean;
export function nextPlaylistRecording(items: CallSummary[], index: number): CallSummary | undefined;

export function syncCallsFilterDraft<T extends { q: string }>(draft: T, previous: T, applied: T): T;
