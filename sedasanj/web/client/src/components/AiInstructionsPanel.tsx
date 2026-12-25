import { useToast } from "@cbi/web-shared/components/Toast";
import { useCallback } from "react";
import AiInstructionsEditor, { type AiInstructions } from "@cbi/web-shared/components/AiInstructionsEditor";
import { request } from "../api";

export default function AiInstructionsPanel() {
  const notify = useToast();
  const load = useCallback(() => request<AiInstructions>("/v1/org/ai-instructions"), []);
  const save = useCallback(
    (changes: Partial<Pick<AiInstructions, "coach" | "meeting" | "contact_summary">>) =>
      request<AiInstructions>("/v1/org/ai-instructions", { method: "PUT", body: changes }),
    [],
  );
  return <AiInstructionsEditor load={load} save={save} audience="organization" onFeedback={notify} />;
}
