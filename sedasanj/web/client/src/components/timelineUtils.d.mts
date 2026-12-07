import type { MeetingProcessingEvent, ProcessingEvent } from "../types";

type TimelineEvent = ProcessingEvent | MeetingProcessingEvent;
type TimelineState = { label: string; tone: "error" | "warning" | "success" | "pending" | "active" };

export function orderProcessingEvents<T extends TimelineEvent>(events: T[]): T[];
export function processingEventState(event: TimelineEvent): TimelineState;
