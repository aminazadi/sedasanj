/**
 * Cross-tab handoff for a pending social sign-in flow.
 *
 * OAuth providers return in the popup or new tab that opened them, and session
 * storage is not shared with that tab, so the pending flow lives in local
 * storage with a short lifetime instead. Entries are removed when the dialog
 * closes, when the flow fails, and by any tab that reads an expired entry.
 */
export const SOCIAL_FLOW_TTL_MS = 20 * 60 * 1000;

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

interface Stored<T> {
  value: T;
  savedAt: number;
}

function remove(storage: StorageLike, key: string) {
  try {
    storage.removeItem(key);
  } catch {
    /* Storage is optional in private windows. */
  }
}

/** Reads a pending flow, discarding corrupt or expired entries. */
export function readPending<T>(storage: StorageLike | null, key: string, now = Date.now()): T | null {
  if (!storage) return null;
  let raw: string | null = null;
  try {
    raw = storage.getItem(key);
  } catch {
    return null;
  }
  if (!raw) return null;
  try {
    const stored = JSON.parse(raw) as Stored<T> | null;
    if (!stored || typeof stored.savedAt !== "number" || now - stored.savedAt > SOCIAL_FLOW_TTL_MS) {
      remove(storage, key);
      return null;
    }
    return stored.value;
  } catch {
    remove(storage, key);
    return null;
  }
}

export function savePending<T>(storage: StorageLike | null, key: string, value: T, now = Date.now()): void {
  if (!storage) return;
  try {
    const stored: Stored<T> = { value, savedAt: now };
    storage.setItem(key, JSON.stringify(stored));
  } catch {
    /* Storage is optional in private windows. */
  }
}

export function clearPending(storage: StorageLike | null, key: string): void {
  if (storage) remove(storage, key);
}

export interface SocialVerification {
  verified: boolean;
  linked: boolean;
  requires_totp: boolean;
}

/** The launch credential travels only in the POST body, never in a link. */
export function submitSocialLaunch(
  doc: Document, url: string, token: string, staff: boolean,
) {
  const form = doc.createElement("form");
  form.method = "post";
  form.action = staff ? "/v1/social-auth/relay" : url;
  const add = (name: string, value: string) => {
    const input = doc.createElement("input");
    input.type = "hidden";
    input.name = name;
    input.value = value;
    form.append(input);
  };
  if (staff) add("state", new URL(url).pathname.split("/").pop()!);
  add("launch_token", token);
  doc.body.append(form);
  try { form.submit(); } finally { form.remove(); }
}

/**
 * A provider-verified, already-linked account with no second factor needs no
 * more input, so the dialog completes the sign-in without another click.
 * Profile links and the disconnect confirmation always stay interactive.
 */
export function canAutoComplete(
  verification: SocialVerification | null,
  options: { accountPath?: boolean; disconnect?: boolean } = {},
): boolean {
  if (options.accountPath || options.disconnect) return false;
  return Boolean(verification?.verified && verification.linked && !verification.requires_totp);
}
