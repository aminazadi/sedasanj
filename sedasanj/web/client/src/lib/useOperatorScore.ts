import { useEffect, useState } from "react";
import { request } from "../api";
import type { CallDetail, OperatorScore } from "../types";

export function useOperatorScore(call?: CallDetail | null) {
  const id = call?.call_type === "answered" && !call.processing
    && call.direction !== "internal" && !call.status.startsWith("failed") && call.status !== "no_speech"
    ? call.id : undefined;
  const updated = call?.updated_at;
  const [result, setResult] = useState<{ id: string; data: OperatorScore | null }>();

  useEffect(() => {
    setResult(undefined);
    if (!id) return;
    const controller = new AbortController();
    const { signal } = controller;
    let timer: number | undefined;
    let retries = 0;

    async function load() {
      if (!id || signal.aborted) return;
      let data: OperatorScore | null;
      try {
        data = await request<OperatorScore | null>(`/v1/calls/${id}/operator-score`, { signal });
      } catch {
        if (!signal.aborted) setResult({ id, data: null });
        return;
      }
      if (signal.aborted) return;
      setResult({ id, data });
      if ((!data || data.status === "running" || data.status === "queued") && retries++ < 36) {
        timer = window.setTimeout(load, 5000);
      }
    }

    void load();
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [id, updated]);

  return { data: result?.id === id ? result?.data ?? null : null, loading: !!id && result?.id !== id };
}
