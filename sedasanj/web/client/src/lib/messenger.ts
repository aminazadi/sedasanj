import { request } from "../api";

export type MessengerPlatform = {
  platform: string;
  label: string;
  token_help: string;
  documented_webhook_secret: boolean;
  max_text_chars: number;
  max_file_bytes: number;
};

export type MessengerBot = {
  id: string;
  platform: string;
  label: string | null;
  token_hint: string | null;
  external_id: string;
  status: "active" | "disabled";
  webhook_registered: boolean;
};

export type MessengerLink = {
  id: string;
  platform: string;
  // The bot behind this link. `chat_id` is intentionally not part of the panel's view — the server
  // resolves it from the link row when a test is sent.
  bot_id: string;
  bot_label: string | null;
  title?: string | null;
  user_display_name?: string | null;
  chat_id_masked: string;
  chat_type: string;
  status: string;
  linked_at: string | null;
};

export function messengerLinkLabel(link: MessengerLink, platformLabel: string): string {
  const userName = link.user_display_name?.trim();
  const title = link.title?.trim();
  return [userName, title === userName ? null : title, platformLabel, link.bot_label, link.chat_id_masked]
    .filter(Boolean)
    .join(" · ");
}

export type PairingCode = {
  code: string;
  expires_at: string;
  ttl_minutes: number;
  instructions: string;
  help_url: string;
};

export function listPlatforms() {
  return request<MessengerPlatform[]>("/v1/messenger/platforms");
}

export function listBots() {
  return request<MessengerBot[]>("/v1/messenger/bots");
}

export function createBot(input: { platform: string; token: string; label?: string | null }) {
  return request<MessengerBot>("/v1/messenger/bots", { method: "POST", body: input });
}

export function updateBot(
  id: string,
  input: { label?: string | null; token?: string; status?: "active" | "disabled" },
) {
  return request<MessengerBot>(`/v1/messenger/bots/${id}`, { method: "PATCH", body: input });
}

export function deleteBot(id: string) {
  return request<MessengerBot>(`/v1/messenger/bots/${id}`, { method: "DELETE" });
}

export function setWebhook(id: string) {
  return request<{ ok: boolean; path: string }>(`/v1/messenger/bots/${id}/set-webhook`, {
    method: "POST",
  });
}

export function createPairingCode(input: { platform: string; bot_id?: string | null }) {
  return request<PairingCode>("/v1/messenger/pairing-codes", { method: "POST", body: input });
}

export function listLinks() {
  return request<MessengerLink[]>("/v1/messenger/links");
}

export function unlinkChat(id: string) {
  return request<MessengerLink>(`/v1/messenger/links/${id}`, { method: "DELETE" });
}

/** Send one test message to a linked chat. The destination comes from the link, not from here. */
export function sendTest(linkId: string, text?: string) {
  return request<{ ok: boolean; message_id: string | null }>(
    `/v1/messenger/links/${linkId}/test`,
    { method: "POST", body: { text: text ?? null } },
  );
}

/** Human-readable byte size, for the platform capability line. */
export function formatBytes(bytes: number): string {
  if (!bytes) return "—";
  const mb = bytes / (1024 * 1024);
  return mb >= 1 ? `${mb.toFixed(0)} مگابایت` : `${Math.round(bytes / 1024)} کیلوبایت`;
}
