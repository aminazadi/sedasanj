import { Icon } from "@iconify/react";
import checkCircleIcon from "@iconify-icons/lucide/circle-check";
import xCircleIcon from "@iconify-icons/lucide/circle-x";
import alertTriangleIcon from "@iconify-icons/lucide/alert-triangle";
import infoIcon from "@iconify-icons/lucide/info";
import circleIcon from "@iconify-icons/lucide/circle";
import { MEETING_STATUS_LABELS } from "../api";

const TONES: Record<string, string> = {
  receiving: "info",
  processing: "info",
  complete: "success",
  failed_retryable: "orange",
  failed_terminal: "danger",
  canceled: "neutral",
};

function toneIcon(tone: string) {
  switch (tone) {
    case "success": return checkCircleIcon;
    case "danger": return xCircleIcon;
    case "warning":
    case "orange": return alertTriangleIcon;
    case "info": return infoIcon;
    default: return circleIcon;
  }
}

export default function MeetingStatusBadge({ status }: { status: string }) {
  const tone = TONES[status] ?? "neutral";
  return <span className={`badge badge-${tone}`}><Icon icon={toneIcon(tone)} className="h-3 w-3" aria-hidden="true" />{MEETING_STATUS_LABELS[status] ?? status}</span>;
}
