# Messenger bots — setup and the facts that are still unverified

Four platforms are wired: **Telegram**, **Bale**, **Rubika** and **Soroush Plus**. Eitaa is not, and
cannot be until it grows an inbound API — see the note at the end.

Each platform can host two things:

1. **Scheduled report delivery** — a finished report (PDF, plain-text summary or Excel) sent to a
   linked chat, on every run or only on failures.
2. **The read-only assistant** — a linked user asks a question in a chat and gets the same answer
   the panel would give, from the same org knowledge, against the same monthly quota.

Nothing is reachable until a chat is **linked**, and linking requires a code issued from an
authenticated panel session. An unlinked chat gets one line telling it how to link; no data, no
tool call, no quota.

## Order of work for an operator

1. **Choose the bot model.** Either the platform-default bot an admin registers under
   *Messenger default bots*, or a token the tenant registers itself under *Messenger bots*. A
   tenant-owned bot can also be used for groups; the default bot is private chats only.
2. **Register the token.** The panel calls `getMe` **before** storing anything, so a token the
   platform rejects leaves no row behind claiming a working bot. Only the last four characters are
   ever shown again.
3. **Register the webhook.** *Set webhook* points the platform at
   `{public_base_url}/v1/messenger/webhook/{platform}/{external_id}` and mints a fresh secret. The
   webhook path is dot-free because the web server 404s any path with an extension.
4. **Link a chat.** *Create pairing code* returns an 8-character code once. Send `/start ABC12345`
   (or `کد ABC12345`) to the bot from the chat that should receive reports. The code lives 15
   minutes, is stored only as a hash, and is burned on first use — even on the wrong platform.
5. **Test it.** *Send test* goes to a linked chat only; the panel never holds a raw chat id, so the
   server reads the destination from the link row.
6. **Configure delivery per report.** In the report form, the *ارسال به پیام‌رسان* block: channels
   (linked chats or roles), formats, whether to send on success, on failure or both, and whether a
   failure digest is wanted.

## Egress: the one thing that can silently sink this

Most Iranian messenger APIs answer only from an **Iranian IP**, and Telegram is the opposite — from
Iran it needs a proxy. That is why the proxy setting is **per route**, never global:

| Route | Platforms | Default |
|---|---|---|
| `telegram` | Telegram | direct unless set |
| `iran` | Bale, Rubika, Soroush | direct unless set |

Both use `socks5://` by default, not `socks5h://`: socks5 resolves the name **at the proxy**, which
is what a censored egress needs. Use the *Test connection* button per route; it dials the platform's
own host through the route and distinguishes three outcomes — the host answered, the proxy refused,
or a timeout.

## What is verified, and what is not

**Verified in this repository:** the adapter contract against documented JSON, the envelope parsing,
the chunker, the retry policy, the dedupe key, and every refusal path. **None of the following has
been dialled against a live platform from the development machine**, which cannot reach any of these
APIs.

| Platform | Confirmed | Still ⚠ |
|---|---|---|
| Telegram | Bot API shape, `setWebhook` + `X-Telegram-Bot-Api-Secret-Token`, 50 MB document cap | — |
| Bale | Telegram-compatible shape, ports 443/88; `setWebhook` takes only `url` and sends no secret header, so the secret is carried in `?s=` | the `sendDocument` field name |
| Rubika | native envelope, three-step upload | text cap, `requestSendFile` multipart field and size cap, how `updateBotEndpoints` carries the secret |
| Soroush Plus | Telegram-compatible shape per the maintained `aiosplus` client | `setWebhook` and `sendDocument` with a real `splus.ir/botfather` token |

Rubika ships **off** (`MESSENGER_RUBIKA_ENABLED=false`). Flipping it on before a lab run ships a
guess: no tenant can register a Rubika token, no webhook answers, and any delivery naming it reports
`messenger_platform_unsupported`.

## Auto-disable

Three consecutive `messenger_bot_token_invalid` outcomes disable the bot, revoke the chats it
routes, and write a `messenger.bot.disabled` audit row. A successful send clears the counter, so the
three must be *consecutive*. Only authentication failures count — a chat the bot was kicked from or a
provider outage says nothing about the token. A disabled bot must be re-enabled by pasting a new
token; it does not come back on its own.

## Delivery semantics

- **One row per `(run, platform, chat, format)`**, unique in the database. The insert *is* the claim,
  so a worker retry or a double-stage cannot send the same report twice.
- **Retry only when the platform definitely did not accept the message.** `messenger_send_timeout`
  is recorded `failed` and never retried: neither Telegram nor Bale offers a client idempotency key,
  and a retry after an unknown outcome can deliver the report twice.
- **Backoff** is 5, 15 and 45 minutes; after three attempts the row ends `failed`.
- **Rubika** caches the `file_id` from a successful upload, so a retry after a failed `sendFile`
  re-sends without pushing the bytes again. Telegram and Bale upload inside the send request and
  have nothing to cache.

## Why Eitaa is out

There is no official Eitaa bot API that receives messages — only **eitaayar.ir**, a paid relay that
sends to a channel where the bot is an admin. It cannot host the assistant, and delivery-only was
judged not worth a paid per-tenant subscription plus a manual "add as admin" step. Its value stays
in the database check constraint and the API literal, so re-adding it later is an adapter class plus
one registry entry — not a migration.

## Alerts and the runbook

`MessengerBotAuthFailures`, `MessengerDeliveryBacklog`, `MessengerWebhookSecretFailures` and
`MessengerAssistantFailures` all point at `docs/runbook.md#messenger`. Metrics are low-cardinality by
design — platform and outcome only, never a tenant or a chat id:

| Metric | Type | Labels |
|---|---|---|
| `cbi_messenger_delivery_total` | counter | platform, format, result |
| `cbi_messenger_delivery_seconds` | histogram | platform, kind (text/document) |
| `cbi_messenger_assistant_turns_total` | counter | platform, result |
| `cbi_messenger_updates_total` | counter | platform, result |
| `cbi_messenger_pending` | gauge | platform |
| `cbi_messenger_bot_disabled_total` | counter | platform |
