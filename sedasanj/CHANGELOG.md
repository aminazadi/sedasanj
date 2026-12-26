## 2026-12-26 — AMINAZADI

- Fixed incoming calls across registered devices, used a stable SIP domain for browser requests and returned an unavailable response when all devices are offline.
- Refreshed stale SIP registration after account rotation or a suspended tab without interrupting an active call. Discarded overdue ICE preloads on wake so redial can fetch fresh credentials immediately.
- Added a distinct SS-VOICE-0009 message and help article when a tunneled browser call cannot obtain a TURN relay candidate.

- Added standalone client panel installation with a user-triggered prompt, device-specific guidance and installation recovery help.

- Fixed browser phone setup delays by refreshing temporary ICE credentials in the owning tab and gathering TURN candidates only for the actual call.
- Fixed tunneled voice routing by advertising the private relay address to the gateway and requiring relay candidates for tunnel calls.
- Added bounded call cleanup, audio playback recovery and two-way RTP diagnostics with SS-VOICE-0008 help for incoming and outgoing browser calls.

- Enabled organisation admins and operators with phonebook access to add contacts from the phonebook, call table, playlist and call details, with number prefill and audited creation.

- Fixed scoring for answered calls with a known extension but no assigned operator, kept extension-only scores out of personal rankings, and added a tenant-scoped recovery tool.
- Retried unresolved criteria once and refreshed pending scores in call details and the playlist.

- Added chronological transcript display and export with estimated phrase boundaries around interruptions while preserving caller alignment and original speech metrics.

- Fixed caller-first transcript ordering and bubble alignment for inbound, outbound and internal calls across revisions and text downloads.

- Refined browser phone tabs and added contact loading placeholders and full-name hover labels.

- Added a searchable, paginated phonebook tab to the browser phone with contact selection for dialing.

- Fixed tenant database contention in temporary assistant chats, queued provider usage for idempotent retry during temporary database outages, and made assistant dispatch and meeting billing resume on the next sweep.

- Fixed ASR-TINYASR-0001 by building a dedicated call worker with the local inference package, pinned CPU decoder and verified Persian-English model and Silero VAD, with an offline load check before deployment.

- Updated Jalase-Negar live captions to animate only corrected words and late sound labels while keeping the caret steady across revisions.

- Requested notification permission when the operator phone loads and added the incoming number and matching organization phonebook name to desktop alerts.

- Made Jalase-Negar's live transcript panel stop flickering on in-place corrections: `LiveTranscriptState` is now value-equal, preview revisions no longer re-type the whole line (only the changed tail morphs with a spring/fade), and delayed sound marks morph in place instead of re-rendering the whole line.

- Added opt-in system notifications for incoming browser calls that focus the original ringing tab and dismiss when ringing stops.

- Removed manual OAuth code transfer across customer and staff sign-in and account linking, using one-time POST credentials and a same-tab fallback for blocked popups. Kept the legacy handoff available to older clients during rollout.

- Fixed hybrid search tests to use the application principal and kept the panel access audit focused on HTTP routes, including incoming contact summaries.

- Added server-gated local TinyASR selection with catalog models and isolated CPU execution, made incoming-call summary settings accessible under call processing with persisted provider fallbacks, and fixed summary readability and loading across call phases in both themes.

- Enabled TinyASR provisioning by default in the jalase-negar-models-init service (JALASE_NEGAR_PROVISION_TINYASR defaults to 1), so all catalog language packs are downloaded and placed on the SedaSanj mirror like the retired Shenava model; downloads keep preferring sedasanj.ir.

- Added a fully local, CPU-only call-transcription path to the ASR worker: `asr_engine = \"tinyasr\"` runs the same Silero-VAD-segmented TinyASR pipeline as Jalase Negar in-process via the aiservice bindings, applies the Persian auto-correction pass, and needs no network; selected through the existing `asr_engine`/`asr_model_name` settings while the Shenava/Whisper/VoiceSanj paths remain unchanged. Tests: `tests/test_asr_engine.py`.

## 2026-12-25 — AMINAZADI

- Preloaded ICE/TURN servers before incoming calls so SIP.js has them when the INVITE arrives, and normalized Iranian mobile caller IDs missing a leading zero.

- Disabled strict RTP source validation on the voice gateway (`strictrtp=no`) and made the gateway keep forwarding media so Asterisk handles RTP/RTCP and NAT traversal natively.

- Added an AI incoming-call contact summary path: when a call is received, the softphone dialog requests `POST /v1/contacts/summary`, which assembles the caller's contact record and recent call history and generates a short Persian summary (recent conversation history, recommended handling approach, caller sensitivities) using the new `contact_summary` platform capability and the `contact_summary` tenant AI instruction scope. Admin panel gained a full settings section (provider/model/route/enabled/history limit/prompt) mirroring coach/meeting; org managers can edit the instruction via the AI instructions editor. Operator-level instructions (the operator's profile context) now take precedence over organization-level instructions.

- Fixed assistant retry in the quick chat widget (ویدجت) and the panel: retry now reconciles persisted message ids and skips the server tail-delete for unpersisted (draft) messages instead of failing on a non-UUID id, so retrying a failed Hooshyar reply works instead of silently doing nothing.
- Fixed `GET /v1/assistant/memories` returning 500: `_tenant_id` in `organization_memories` router recursed into itself instead of reading `principal.tenant_id`.
- Made the landing-page story panel («ویدئوی صفحه اصلی») support nested content: intro video can now be split into up to 8 ordered steps (each with its own video and optional title), and each question can carry follow-up questions up to three levels deep; answered questions reveal their children instead of only a flat list. Backend `LandingVideoContent`/`StoryQuestion` gained `intro_steps` and `children` (with depth/count validation), the admin editor renders them through its now-recursive object fields, and the client panel plays steps and nested questions. Docs: `docs/landing-video-story.md`. Tests: `tests/test_site_pages.py`.

## 2026-12-24 — AMINAZADI

- Added a fourth direct OpenAI-compatible provider (`openai_direct`) alongside 9Router and Bifrost: configurable base URL (default `https://api.openai.com/v1`), API key, timeouts, model catalogue and per-capability model selection for ASR, analysis, assistant, correction, decision, embedding, coach, meeting and diarization; migration `0225_openai_direct_provider_checks` extends the provider CHECK constraints.
- Added a fifth direct provider (`deepseek_direct`) for the DeepSeek API (base URL default `https://api.deepseek.com`) with the same per-capability model selection and connection settings; migration `0226_deepseek_direct_provider_checks` extends the provider CHECK constraints.
- Contacts page action buttons (add/import/export) are now icon buttons with hidden labels on mobile and accessible labels/titles.
- Calls playlist audio container padding increased to px-4 py-3 in desktop and mobile drawer.
- Assistant page: conversations toggle (with text + new icon) moved to mobile header; memory toggle also moved to mobile header in training mode; overlay buttons hidden on mobile.
- Assistant page: mobile chat is now full-bleed below the header (no border/padding, composer sticks to bottom); memory panel opens via the "مموری‌ها" button (header on mobile, overlay on desktop) and is closed by default instead of auto-opening on the training tab; skeleton mirrors the loaded layout including the removed in-body mobile header bar.
- AccountSettings: shortened the "تنظیم گزارش‌های زمان‌بندی‌شده" action button label to "تنظیم گزارش‌ها".
- CallsPlaylist: mobile details dialog audio player now has a top border and bottom spacing (safe-area + 0.75rem) instead of sitting flush against the bottom edge.
- CallDetail/CallsPlaylistDetails: small metric cards now render in two columns on mobile instead of full-width single column (metrics grids, identity cards).
- CallDetail tasks section: action buttons («همه کارها», «ثبت کار جدید») are full-width on mobile and inline on desktop for consistent touch targets; «ثبت کار جدید» now has a + icon.
- FollowUpTaskCard: replaced the wide status <select> with a compact cycle button (open → in progress → done) to save horizontal space.
- OperatorCoachSection: overall score ring (and its skeleton) is centered on mobile.
- CallDetail hero: moved the action button row above the title/meta block and refreshed spacing/accent for a cleaner header.
- CallDetail: on mobile, action buttons are portalled to the sticky header — primary actions (play audio, voice call, ask assistant) stay accessible and the rest (back, reanalyze, delete) move into a «بیشتر» overflow menu.
- DateRangePicker is now a compact select on mobile across all usages.
- On mobile, the in-body page hero/title is no longer duplicated (the title already lives in the sticky header); page actions, filters and toolbars are portalled into that header as icon buttons. Filter-bar funnel button label is hidden on small screens so it reads as an icon button.
- Added a private-network TURN fallback to browser ICE responses (`VOICE_TURN_INTERNAL_HOST`, defaulting to coturn's `VOICE_PRIVATE_IP` in `voice/turn.yml`) and a client-side TURN reachability probe, so calls from VPN/LAN clients exchange audio even when the public TURN ports are not forwarded; documented the required public NAT forwarding for external clients.
- Added the shared bordered square action-button style to the call button in the call detail header.
- Moved the floating call launcher from the center to the right edge of the workspace (after the desktop menu, with edge spacing on mobile) and turned it into a standard 48px icon-only button without the text label.
- Added phone-like keypad audio to the browser phone: every key plays its own DTMF tone, the entered digits replay in order when the call starts after a short opening beep, and the ringback follows until the call connects; an incoming call also tries to unlock audio and vibrates where supported.
- Standardized the browser phone dialpad to fill the panel width with equal spacing and restored rounded button corners, because the global radius reset was squaring every control.
- The browser phone now explains a call that the PBX cut before the answer instead of silently returning to idle.
- CallDetail mobile «بیشتر» overflow menu items now show icons; the reanalyze action uses the retry/rerun icon (with spinner while busy) on both desktop and mobile.
- CallDetail and document headers no longer use black borders for action buttons on mobile; they use the light line border to match the overflow menu.
- CallDetail header redesigned with a gradient accent bar, larger icon, party row with direction arrow, and metadata chips for a richer layout.
- Report detail and meeting detail headers now portal their actions into the mobile sticky header, consistent with other pages.

## 2026-12-23 — AMINAZADI

- Added a fail-closed `VOICE_ENABLED=false` voice gate, separate bridge/routes/trunk readiness fields, and `Cache-Control: no-store` on live voice status endpoints; disabled sync clears Asterisk configuration without a restart loop.
- Changed browser dialing to numeric destinations only, blocking feature codes until each has an explicit policy and enforcing the expanded deployment emergency denylist in the browser, gateway and agent.
- Hardened live voice against false readiness: the PBX bridge no longer confirms without Redis, malformed presence snapshots return an empty state instead of failing, and relay media access follows the voice gate.
- Fixed competing browser registrations: one tab owns the phone per browser and waiting tabs take over automatically, while up to five browser devices register on the shared extension AOR instead of replacing each other.
- The voice gateway forwards every number an operator dials to the PBX, so FreePBX outbound routes and permissions decide which calls are allowed instead of the gateway dropping external numbers.
- The browser phone now preloads when the voice account is ready and offers a retry when its code chunk fails to load, instead of an endless loading box after a deploy.
- The browser phone now says which setup step failed (panel request, server connection or registration) instead of one generic error, keeps its panel inside the viewport with a valid `max-height` rule, and outlines the dialpad keys.
- The browser phone stays registered while minimized so incoming calls ring in the panel, unlocks audio on the first gesture, plays distinct tones per call state, and accepts feature codes and every destination FreePBX allows while still blocking emergency numbers.
- The voice gateway dials the real trunk name instead of a literal `@trunk`, rejects unsafe destinations before building the PJSIP dialplan, and the gateway Asterisk module list now includes `func_strings.so` for `REGEX` and `FILTER`.
- Operators see calls that carry their PBX extension on any leg even when no ownership row was recorded (for example after assigning the extension later), and opening such a call uses the same rule as the list.

## 2026-12-22 — AMINAZADI

- Added a lease-authenticated WebSocket relay for encrypted PBX traffic and operator diagnostics for unavailable voice accounts.

- Fixed the voice gateway startup deadlock: it now allows 180 seconds for the first `voice-sync` heartbeat instead of exiting after 20, so a freshly recreated `voice-sync` can start after the gateway becomes healthy. Also clear the stale Asterisk console socket and pid file left by a killed process, which stopped every restart from booting, and report the error type in `SS-VOICE-0003`.
- Added a download progress dialog with the shared processing indicator while export files download, and named call audio entries in export bundles with deduplicated caller/dialed numbers plus the unique call ID.
- Added opt-in private WireGuard voice transport, module-key leases, isolated gateway firewall and per-installation SIP access controls.

- Fixed coturn 4.7.0 startup (exit 126) by retaining only NET_BIND_SERVICE for its non-root executable.
- Fixed the floating call button radius under the global CSS reset and added a visible Persian call label.
- Restricted voice container diagnostics to operational events for Loki and MCP, suppressing raw SIP, TURN and HTTP request output.
- Added optional HTTP-01 issuance and renewal via NPM for separate Asterisk and coturn certificates, retaining manual TLS mounts when disabled.

- Added opt-in NAT-aware Asterisk, voice sync and coturn deployment with a gateway heartbeat watchdog.
- Centered the operator phone launcher and dialer below the workspace and styled the unavailable notice for dark mode.

## 2026-12-21 — AMINAZADI

- Redesigned the organization ID and API credit panels on the integrations tab: the ID is shown as a monospace code with an icon-only copy action, and API usage is summarized as metric tiles with a status chip and a help link.
- Isolated voice inventory failures by organization, batched live installations and bound SIP trunks to module key IDs without clearing routes during normal updates.
- Fixed browser call cancellation, stale SIP events, connection cleanup and access refresh.
- Fixed export retention for unreferenced archives, text-only meeting estimates and query cancellation classification.
- Preserved names with Persian digits in admin searches and fixed signed-in public links and malformed fragments.
- Synchronized the module error catalog and corrected help, timeline, staff policy and PostgreSQL test coverage.
- Added the public **جلسه‌نگار** landing at `/jalase-negar` (`web/client/src/pages/JalaseNegar.tsx`, `JalaseNegar.css`): a hero with the landing page's interactive handset demo (extracted to `web/client/src/components/JalasePhoneDemo.tsx` and now shared by `/` and the new page; the demo itself now mirrors the app shell more closely — badges and documents tabs, account and settings in the header, meeting search and filter, status rows, and flat app styling), six capability cards, a three-step flow, live-transcript and document previews, a privacy band, a download section fed by `GET /v1/jalase-negar/downloads` (Android/Windows/macOS version, size, SHA-256 with copy, store links, and loading/error/empty states), the QR pairing explanation with a clearly labelled sample code, install steps, FAQ and a final CTA. Registered in `SEO_ROUTES` as an `app` route with its own `SoftwareApplication` JSON-LD node, linked from both public headers, included in the signed-in public-marketing paths, and covered by `tests/jalaseNegarPage.test.mjs` plus the updated `panelAccess` and `landingPhoneFit` cases. `npm run build` passes; the SEO, panel-access, phone-fit and page tests pass (264 client tests overall); the page was checked in the browser at 1000px, not on a phone. No API, error code or help article change; the page links to the existing `jalase-negar-android-install` article.

- Normalized Persian and Arabic-Indic digits to ASCII wherever phone numbers, extensions, or number searches are entered or ingested: panel inputs and search boxes convert digits as you type, user, contact, missed-call and extension payloads are normalized by the API, and operator scope matching converts stored identifiers so calls are no longer missed because of Persian/Arabic digits. Admin customer, user and lead searches plus the assistant call search fold digits the same way.

- Hardened export jobs so every outcome is explicit: cancellation is honored at claim, progress, upload and finalize (a canceled export can no longer finish as `export_empty`), retries and stale-job recovery re-check the request, listing queries run under `statement_timeout` and fail as `worker_timeout` with an actionable message, failure details are Persian and retry hints are shown, and the worker logs sanitized stage, attempt and build/upload timings. The export pages now show empty results as the standard panel empty state, distinguish retry-queued, cancel-pending and stale jobs, and keep the history range from hiding newly created exports.

- Added an opt-in gateway account reconciler and gated SIP credentials on live module presence, operator assignment, gateway configuration and trunk registration.

- Added isolated Asterisk 20 gateway templates and tenant-bound PJSIP routing generation with internal-only dialing by default and an opt-in Docker configuration test.

- Added gated, per-call TURN REST credentials for browser audio and a deny-by-default coturn deployment template. SIP gateway readiness is still required.

- Added live, short-lived PBX extension states for organization admins, restricted to active voice-enabled assignments.

- Restyled the caller, destination, time and duration fields in the call playlist details as metric cards matching the analysis cards below.

- Added a dedicated landing page section for messenger bots with floating 3D Telegram, Bale and Rubika SVG icons and reduced-motion support.

- Added permission-gated browser phone controls, local call tones and click-to-dial from contacts, calls, details and playlists. Calling stays disabled until a voice gateway is provisioned.

- Moved playlist playback beside the left-side actions, matching their borderless, transparent style.
- Hid the player footer when the call or voicemail playlist is empty.
- Compacted call and voicemail playlist rows with sticky Persian dates, inline status indicators and an animated playback control.
- Fixed low contrast in the public Hooshyar header in dark mode.
- Added a one-time public and panel loading animation that guides users from a larger Hooshyar icon above the logo to its bottom-left button without a tooltip, respecting reduced motion.
- Fixed undated follow-ups staying in Today indefinitely. Manual and automatic tasks now default to their creation day in the organization’s time zone unless rescheduled.
- Replaced inline custom date inputs across the panel with a single Jalali range calendar in a dialog. Only confirmed ranges update the page.
- Preserved original colors of public footer trust badges in light and dark themes.
- Added live title search and multi-selection of ready report runs, compacted export dialogs and added shadows to export creation cards.
- Separated export history filters (request date and status) from the new export dialog for calls, meetings and reports. History counts and pages now use the same Tehran date boundaries.
- Fixed trust seals in the public footer staying blank: they rendered inside a sandboxed `srcdoc` iframe that sends no Referer, and e-namad answers 400 without one. The footer now renders the seal HTML inline after DOMPurify (links and images only), so the logo loads and the seal link opens.

## 2026-12-20 — AMINAZADI

- Calls whose recording has no speech now end in a dedicated `no_speech` status («بدون گفتار») instead of `failed_terminal`, so operators and managers no longer see them as errors; the ASR job still records `asr_no_speech`, the credit hold is released, no `call.failed` webhook is sent, and retrying transcription stays available from the call detail. Migration `0216_no_speech_call_status` updates the status constraint and the `asr_no_speech` help article, with tests for the pipeline, progress and the retry endpoint.
- Added the «استخراج اطلاعات» export center to the organization panel: durable background jobs (queue `q:export`, outbox delivery, retries, expiry) that bundle call audio and transcripts, meeting transcripts/minutes/documents with optional audio, and scheduled report runs as streaming ZIP archives; the API exposes estimate, create, list, download, cancel, retry and delete endpoints with per-section access (reports remain organization-admin only), and migration `0215_export_jobs` adds the RLS-protected `export_jobs` table. Call audio is read under `protect_tenant_media` so retention cannot delete a recording mid-export, missing audio is reported in `issues.csv` instead of failing the job, and artifacts expire after seven days. Help articles for the new `export_*` error codes ship in `0218_export_center_help`.

## 2026-12-18 — AMINAZADI

- Made production deploys reuse work instead of repeating it: `deploy/Dockerfile.api` now installs the Python dependencies before copying application sources, so a code change no longer repeats the apt, PyTorch and pip installs, and pip, apt and torch-wheel caches are BuildKit cache mounts that survive between builds (mirror configuration is untouched). `scripts/deploy.sh` enables BuildKit Bake when buildx is available (shared base built once, targets in parallel) and starts with `--pull never` (override with `DEPLOY_PULL_POLICY`), so `up` never tries to download images; `docs/deployment.md` now deploys with the script instead of `docker compose up --build`. Verified with the new `tests/test_deploy_script.py` and `tests/test_install_project_dependencies.py`; no full image build was run on this Mac.

## 2026-12-16 — AMINAZADI

- Added global and organization API rates, prepaid balance charges, exemptions and usage guidance.
- Add separate CRM scopes for streaming call audio and reading transcripts.

## 2026-12-16 — AMINAZADI

- Return the authenticated organization ID in CRM call responses so integrations can verify their API key and webhook organization during setup.
- Added the organization ID and a copy action to the organization settings connections tab.

## 2026-12-15 — AMINAZADI

- Added call deletion from the playlist for organization administrators, using the existing confirmation and permissions.
- Added a Persian technical guide for organization-scoped CRM integration.

## 2026-12-14 — AMINAZADI

- Meeting transcript blocks now cancel their siblings when one block fails instead of leaving provider calls running against a client the caller closes, and reduce progress bands stay monotonic past the last round.
- Every TinyASR call model (not only `tinyasr-en-fa-v1`) runs without the provider fallback list, and TinyASR is selectable in the admin Silero model picker.
- Added a help migration explaining that TinyASR call models run without the fallback list.

## 2026-12-13 — AMINAZADI

- Added opt-in `tinyasr-en-fa-v1` call transcription through the internal ASR service, without adding fallback models to that provider's request.
- Added opt-in provisioning for the pinned Jalase-Negar TinyASR model bundle; publish both compressed files together only after SHA-256 verification.
- Meeting minutes and documents now process transcript blocks a few at a time instead of one by one, and their reduce-round progress bands no longer rewind. Long meetings reach their result faster and the progress bar keeps moving instead of sitting near 70% while the job is still working.
- Added opt-in automatic ASR shadow scheduling at call ingest, with private audio staging and durable WSS receipt/result recovery for one lab tenant. Active transcription and billing are unchanged.
- Persisted ASR shadow submissions, remote receipts, and recovered results in the tenant database. The lab worker resumes unfinished jobs after restart without publishing transcript revisions or writing transcript text to Redis.
- Added opt-in ASR worker lab jobs that reuse a WSS connection and retry interrupted requests. An explicit tenant-scoped call shadow job binds a pre-staged upload to the stored audio checksum and channel count without changing call routing, publishing a revision, or storing transcript text in Redis.
- Diagnose now reports when the messenger webhook's last error happened (`last_error_date`), and re-registering a Telegram webhook drops the undelivered queue (`drop_pending_updates`) so a webhook that was unreachable starts clean instead of redelivering stale updates.
- Social sign-in no longer repeats the launch link and browser code once the provider window opened with them: the dialog shows a waiting state while it polls, and keeps the link and code only as the fallback for blocked popups.
- Redesigned the API-served social OAuth pages (launch code prompt, return redirect, success and failure) to match the panels: brand mark, cream canvas with the dot pattern, bordered card, four-square loader, dark-mode support, and a way back to sign-in when the callback fails without a return address.
- The API-served social sign-in pages now use the SedaSanj logo and the Yekan Bakh font served by the API itself (light and dark logo variants follow the device theme), instead of a text wordmark in a system font.
- Aligned the API-served social sign-in form with the panels: standard label, input and button metrics (the code field is no longer centered or letter-spaced), and the same subtle dot pattern in light and dark mode.
- Moved the SedaSanj logo above the card on the API-served social sign-in pages so it sits outside the form box, as in the panels.
- Signing in no longer shows the full-screen brand loader after a successful login: the session is accepted from the signed token and the panel opens right away, while the role and permissions refresh in the background.
- Replaced the plan call-to-action buttons on the public landing pricing cards with a compact rounded icon button on the left of the action row, keeping the plan name and trial label as its accessible title.

## 2026-12-12 — AMINAZADI

- Fixed messenger turns failing silently when the tenant database pool is busy: the worker now settles the update as `failed` and tells the chat in Persian instead of raising into an ARQ retry. A turn holds one tenant connection and quota reservation opens a second, so `TENANT_DATABASE_POOL_SIZE=2` in the workers can run out when two turns, or a turn and a call analysis, overlap.
- Fixed the messenger assistant never answering in deployments with per-tenant databases: the webhook staged the `run_messenger_assistant` job in the control database while the dispatcher scans a ready tenant's own database and deliberately skips control rows for it, so the job was never delivered and the Telegram bot stayed silent even with a working proxy and webhook. The job is now staged in the tenant database after the control commit, and a staging failure settles the update as `failed` and tells the chat in Persian instead of leaving it without an answer.

- Fixed social sign-in returning to the login page without resuming: the pending flow is now shared across tabs through `localStorage` (20-minute TTL, cleared on close or error) instead of the opener tab's `sessionStorage`, a duplicate dialog closes when the flow is cleared elsewhere, and a provider return without a pending flow shows a clear message to start again.
- Redesigned the social sign-in dialog on the shared main dialog shell (`DialogShell`, also used by the client `FormDialog`): artwork for each stage (provider approval, account confirmation, organization sign-up, linked accounts), a close action and a sticky action bar like the other dialogs.
- Linked social accounts without a second factor now finish signing in automatically: the dialog shows the panel loading mark with «در حال ورود به حساب ، لطفا منتظر باشید ...» and the app redirects to the panel without another click.
- Fixed Telegram social sign-in and Bale bot polling timing out on Iranian deployments: both now dial through an outbound proxy client, and Bale polling failures are logged instead of being swallowed.
- Social sign-in now has its own proxy routes (`social.proxy.*`, Telegram and Bale) with an admin form and connection test, independent of the messenger bot proxy so changing one never re-routes the other; the Telegram test dials the OAuth host.

## 2026-12-11 — AMINAZADI

- Messenger bots now show one status message that is rewritten as the assistant works (analysing, searching, composing) instead of staying silent until the answer; a newer message from the same chat cancels the previous answer at its next checkpoint rather than queueing behind it, and the ledger records the turn as `cancelled`.
- Fixed messenger turns settling `succeeded`/`refused` on a ledger column that only allowed `processing`/`answered`/`ignored`/`failed`, which made every delivered bot answer fail after delivery and could resend it on ARQ's retry.

- Fixed social sign-in failing when Google's certificate host is unreachable: id_token verification now falls back to Google's tokeninfo endpoint, which is served from the same host as the token exchange.
- Social provider buttons are hidden and starting the flow returns a clear `social_auth_unavailable` message when the provider has no client secret, instead of opening a broken authorization URL.
- New accounts whose email was already verified by the provider (Google, GitHub) no longer receive a second email code; the sign-up form collects organization and manager directly.
- Social callback rejections (invalid request, unknown flow, browser mismatch, provider failure) are now logged with the provider and reason so production failures are diagnosable.
- Fixed scheduled call-trend reports failing on Postgres with `column "started_at" must appear in the GROUP BY clause`: the day expression is built once so SELECT, GROUP BY and ORDER BY share the same bind parameter.
- Raised the worker-meeting control pool to 5 (`MEETING_CONTROL_DATABASE_POOL_SIZE`): its 4 concurrent jobs each hold a control connection during audio assembly, which exhausted the shared default pool of 3 and made the fourth job fail with a QueuePool timeout.
- Made web image builds resilient to npm registry connection resets: `npm ci` now retries with backoff and reuses a BuildKit cache mount, and the registry is configurable through `NPM_REGISTRY` (default `https://registry.npmjs.org`) so a mirror or proxy can be used.

## 2026-12-10 — AMINAZADI

- Redesigned the social sign-in dialog and provider buttons: borderless controls, full-color brand icons (opting out of the theme grayscale filter), a provider header with a close action, a prominent provider link, and clearer primary/secondary actions.
- Added per-stage API latency metrics (auth, rate limit, tenant slot wait, engine resolve, transaction setup) and a read-path load generator (`scripts/loadgen_reads.py`) for profiling GET endpoints.
- Reduced per-request database round trips: the RLS context is set in a single statement, and the tenant status check reuses the authentication transaction instead of opening its own session.
- Raised the API-only connection pool defaults in compose (`API_CONTROL_DATABASE_POOL_SIZE=8`, `API_CONTROL_DATABASE_POOL_OVERFLOW=4`, `API_TENANT_DATABASE_POOL_SIZE=6`) so concurrent panel requests no longer queue behind the shared worker defaults.
- Tenant engines now keep a small real connection pool (`TENANT_DATABASE_ENGINE_POOL_SIZE`, default 2) instead of reconnecting to Postgres on every request, engine creation is single-flight per tenant, LRU eviction skips pools with checked-out connections, and a per-tenant slot cap keeps one busy tenant from starving the rest of the fleet.
- Streaming downloads (call and meeting audio, assistant exports, help media, ML models, admin release downloads) now read their metadata in a short session and release the database connection before the file is streamed.
- Sped up the calls list: the transcript join runs only when searching, the total count fetches just the primary key, and keyset pagination uses a row comparison the `(tenant_id, started_at DESC)` index can serve.
- Panels stop polling in hidden tabs: the client session refresh and the admin dashboard stats skip their interval ticks while the browser tab is hidden (the focus refresh still updates immediately on return).
- Fixed social sign-in getting stuck on the API callback page: the browser now shows a loading screen and returns to the app page that started the flow with the result, the pending flow is restored there, and its status is checked automatically (the Jalase-Negar app keeps the manual return page).
- Updated the client panel favicon from the old green to the SedaSanj primary plum `#563D5C`, matching the recolored Jalase-Negar app icon (same artwork).
- Added Bazaar («ورود با بازار») as a social sign-in provider: the Bazaar OAuth web flow on the API (redirect_url authorization, server-side token exchange, userinfo account_id), Bazaar branding in the web login buttons, and admin settings that show the callback URL to register in the Bazaar developer panel.
- Kept the homepage awareness illustration, pricing plan artwork, avatars and article thumbnails in their original colors instead of the theme grayscale filter.

## 2026-12-09 — AMINAZADI

- Fixed task list views so overdue tasks no longer appear in the Today tab; Today now shows only tasks due today (plus undated tasks), while overdue tasks appear only under Overdue.
- Fixed Jalase-Negar speaker analysis progress bar rewinding to 0 mid-run by ignoring out-of-order/zero progress messages and keeping a monotonic high-water mark.

- Rounded switches in web panels and Jalase Negar app, with smooth sliding-thumb motion.

- Made the tool-usage block in Hooshyar assistant messages compact instead of full width.

- Rounded status badges across admin and client panels, applied status-based colors and replaced square dot markers with related icons.
## 2026-12-08 — AMINAZADI

- Rounded sidebar highlights and floating menus in both web panels.

- Rounded shared and page-specific loading skeletons across the web interface.

- Rounded the use-case diagram and clipped article images to their card corners.

- Fixed the trust badge frame background in dark mode.

- Rounded the contact information panel and its icon frames.

- Fixed the hero video preview to retain its original colors in all themes.

- Rounded remaining public content cards, solution sections, and quick-demo controls.

- Added subtle rounding to public-page cards, forms, and buttons.

- Fixed primary document display for older meetings without a saved output selection or minutes.
- Rounded call analysis cards and action links, including back buttons, and refined panel tabs and connected button groups.

- Rounded bordered content boxes and native dialogs across both web panels.

- Added subtle corner rounding to common controls and cards in both web panels.

- Fixed meeting details to show the selected output as the primary document and keep other documents in accordions.
- Persisted the selected meeting output for recovery and retries, and enabled owners to reopen failed personal processing.
- Added independent audio repair and corrected credit reservation for long, text-only organization meetings.
- Prevented deleted personal recordings from being recreated by late uploads and guided obsolete audio-only clients to update.
- Added configurable Google, GitHub, Telegram, and Bale sign-in, verified organization signup, and profile account linking across the customer panel, quick demo, staff panel, and Jalase-Negar.
- Added TorobPay installments with encrypted merchant settings, checkout verification, settlement, and full refunds.
- Fixed SMS setup validation and isolated invalid scheduled-report references during delivery.
- Added Negin Rayaneh template and free-text SMS for verification and event notifications.
- Integrated opt-in BazaarPay web checkout with order fulfillment, settlement recovery, and wallet refunds.
- Fixed BazaarPay checkout URL handling and prevented testing stale merchant credentials.
- Added encrypted BazaarPay configuration and a read-only access test to admin payment gateways.
- Added a server-side BazaarPay checkout client for initiation, tracing, commit, and wallet refunds.

- Fixed selected credit top-up button text contrast in dark mode.

- Fixed the sidebar storage progress bar to display used capacity.
- Fixed quick assistant header text contrast in dark mode.
- Positioned panel toast notifications at the bottom center of the screen.

- Improved toast contrast, prominence, and stacking across both web panels.

## 2026-12-09 — AMINAZADI

- Aligned corner radii on the public shared report page with the rest of the app.

- Added a login/dashboard button next to the logo on the public shared report page.

- Turned call IDs mentioned in report text into links to the call detail page.

- Fixed the dashboard/login button on the public report page to use a full-page navigation.

- Made links clickable inside the report document editor.

## 2026-12-08 — AMINAZADI

- Fixed loading connected messenger chats when chat titles are present.
- Added storage plan purchases and labeled storage orders on the organization billing page.
- Linked the entire sidebar storage indicator to storage management for authorized users.
- Replaced the sidebar storage management link text with an accessible arrow icon.
- Replaced technical binary storage unit labels with familiar Persian labels across storage screens.
- Added password visibility controls across the client and admin panels.

- Fixed the call playlist details border rendering and removed duplicate recovery guidance.
- Paused pending audio deletion by policy and aligned the rotation preview with the effective gift.
- Kept call and meeting uploads running at capacity, added oldest-first audio rotation, and displayed remaining space in the organization menu.
- Added audited storage inventory reconciliation and detected same-size replacements in retention previews.
- Displayed pending storage deletions and allowed staff to restore a still-present recording before purge.
- Added versioned storage plans, direct checkout, per-account pilot controls, upload capacity reservations, and a separate scheduled media cleanup queue.
- Added storage checkout through Cafe Bazaar and Myket with immutable purchase recovery.
- Added per-product gift retention, scheduled gift changes, and storage usage and renewal notices.
- Resumed abandoned Jalase-Negar uploads without discarding local audio and queued audio cleanup for closed personal accounts.
- Protected paid storage history from stale tenant database restores.

## 2026-12-07 — AMINAZADI

- Guarded platform backup capture during tenant database recovery and reused the sealed deployment configuration for isolated restores.

- Preserved completed transcription and voice sentiment when automatic correction requires provider configuration.

- Matched the playlist call metadata border color to the surrounding cards.

- Fixed call transcription so every configured fallback can run and the transcript records the model that responded.
- Fixed direct gateway model selection for execution chains and meeting document types with explicit routes.
- Fixed Bifrost chat, streaming, and tool calls to report the correct configuration error and validate model identifiers before sending requests.
- Fixed call processing to skip disabled correction settings and record configuration failures from the correction worker.

- Added matching spacing around playlist row controls and loading skeletons.

- Improved call processing error presentation with clear guidance and expandable technical details.

- Positioned playlist playback and details controls on opposite sides of each row and matched the loading skeleton.

- Prevented call and voicemail playlists from playing audio on initial page load.

- Redesigned call and meeting processing reports as chronological timelines with stage details.

- Removed the status marker beside processing stepper headings.

- Fixed direct 9Router call analysis by building the client from the admin settings resolved for each execution.

- Restored subtle visibility to dotted backgrounds across the client panel.

- Hardened tenant database routing, migration retries, restore recovery, and retention of the latest verified tenant backup.

- Added scheduled platform disaster-recovery backups with FTP, FTPS, and SFTP, offsite checksum verification, and restore drill tracking.

- Strengthened processing stepper connectors through the reached stage.

- Integrated processing progress into the call and meeting steppers and colored reached stages.

- Changed accent-colored call identifiers and follow-up labels to use white text.

- Displayed storage gift, remaining audio capacity, and overage in organization and staff storage reports.

- Added observation-only storage reports and audited gift settings for SedaSanj organizations and personal Jalase-Negar accounts.

- Added borders to both sides of the playlist call metadata.

- Added matching loading skeletons for playlist rows, call details, coaching, and the compact audio player.

- Kept playlist scrolling inside its panels and added the shared loading indicator to pagination.

- Saved the playlist autoplay-next setting across reloads and identified recordings removed from SedaSanj storage.

- Changed the compact call audio player's options icon to use vertical dots.

- Fixed call ingest so valid audio can replace an earlier missed-call status on the same record and concurrent retries wait for storage to finish.

- Fixed bot message formatting for Persian text, ordered lists, tables, and links, with one chat message and access to the full answer or report when it exceeds the message limit.

- Added linked users' display names to messenger bot settings and the delivery picker when creating or editing scheduled reports.

- Moved audio and video player loading indicators into their play controls using the shared processing animation.

- Softened playlist status borders in light mode while keeping status text readable.

- Fixed playlist status borders being overridden by row separators.

- Refined playlist row layout and marked call status with a colored right border.

- Added a tooltip to the playlist automatic next playback switch.

- Simplified the compact playlist player into one row with secondary controls in a menu.

- Added playback and waveform loading states and rounded waveform bars to client and admin audio players.

## 2026-12-06 — AMINAZADI

- Moved the compact playlist player below the list, prepared it automatically, and added an icon switch for automatic next playback in the header.

- Matched the playlist details heading to other section titles and removed its accent mark.

- Simplified the playlist call details header with a subtle geometric accent.

- Improved playlist call metadata with prominent numbers and a compact, unified layout.

- Fixed rich editor toolbar SVG icons retaining the light skin’s dark fill in night mode.

- Removed the background from playlist empty states.

- Refined playlist call details with clearer typography, icons, and geometric accents.

- Aligned empty playlist summaries and follow-up tasks with call detail illustrations.

- Redesigned the dashboard performance summary with separate period changes, readable metrics, and a shortcut to the highest-priority follow-up.

- Added the `--remote-api` development script option to run both panels against api.sedasanj.ir.

- Reduced the contrast of dotted background patterns across the public site, client panel, and admin panel.

- Fixed dark-mode contrast for rich editor toolbars, menus, and dialogs in the client and admin panels.

- Added connected chat titles to the messenger destination picker when creating or editing scheduled reports.

- Improved mobile public reports with touch-sized controls, visible tabs, wrapping metadata, and independently scrolling wide tables.

- Fixed the public report logo overlapping the header on narrow and wide screens.

- Fixed public report surfaces and document control contrast in dark mode.

- Removed the transcript section from playlist details.

- Replaced the credit balance gradient with a flat plum-toned surface that adapts to light and dark themes.

- Moved Messenger Bots into Account Settings, preserved existing links, and made its setup tabs reloadable.

- Replaced the Jalase Negar demo arrows with a large angled pointing emoji and a continuous button pulse during the preview.

- Added a launcher pulse timed to the demo arrow and softened the preview content behind the button.

- Centered the Jalase Negar demo launcher and animated a looping arrow toward its center.

- Moved Extensions to Account and Settings in the customer sidebar and updated the guided tour.

- Matched dashboard empty states, panel forms, and sign-in illustrations to the plum and rose palette in light and dark themes.

- Replaced WebP line illustrations in the web panels, forms, sign-in, payments, and public use cases with SVG artwork in the existing style, including dedicated illustrations for empty KPI teams and goals.

- Refined the demo pointer with a short motion cue, increased the phone overlay contrast, and softened the launcher’s dot pattern.

- Added a visible in-phone launcher for the Jalase Negar interactive demo, with a subtle overlay and pointer, inline controls, and reloadable demo tabs.

- Fixed MCP log queries and diagnostics returning HTTP 401 with a valid internal service token.

- Added public read-only scheduled report links to messenger deliveries and opt-in SMS, with panel-style text, charts, and PDF actions.

- Added shared toast notifications for operation results across the customer web panels.

- Changed the admin panel to use shared toast notifications for operation results, including feedback inside dialogs.

- Started playback automatically when selecting a playlist row with audio.

- Tinted playlist rows using the matching call status badge colors.

- Aligned playlist headers, added call analysis and participant details, and moved the player to the bottom with a waveform decoded from the recording.

- Added a playlist-specific illustration to the empty playback sidebar.

- Preserved draft call filters while live search updates and included the latest search when applying filters.

- Matched the empty playlist sidebar to the details empty state and replaced the autoplay checkbox with the shared switch.

- Further softened Hooshyar borders in the full page and both chat widgets in light and dark themes.

- Opened playlist details on demand in a mobile dialog and added a playback skeleton to the playlist.

- Centered the empty playlist details artwork and corrected its Persian prompt.

- Added conversation artwork and a selection prompt to the empty playlist details pane.

- Replaced playlist pagination with cursor-based infinite scrolling for calls and voicemail.

- Preserved the two-pane calls and voicemail playlist layout while loading and when empty.

- Added icons to the calls and voicemail view selector.

- Added a default playlist view for calls and voicemail with streaming playback, a details pane, and shareable view and selection.

- Enabled progressive call audio playback and seeking without downloading the entire recording first.

- Restored theme filtering for the built-in help article fallback image while keeping uploaded article covers in their original colors.

- Applied the shared light and dark image filters to dialog artwork and CSS background illustrations across the client and admin panels.

- Aligned public page hero layouts and background illustrations with the homepage.

- Linked panel images to shared light and dark grayscale theme filters while preserving help article media in original color.

- Softened Hooshyar conversation, sidebar, composer, context selector, and message borders in both themes.

- Aligned legacy neutral and accent borders in panel sections with the softer theme palette.

- Softened shared border colors in light and dark themes across the web panels and public pages.

- Matched call illustrations, the assistant mascot, file icons, and public artwork to the plum palette in light and dark mode while preserving status colors and animations.

- Fixed a stylesheet compilation failure in both web panels when a running development server still has the previous Tailwind palette loaded.

- Moved admin creation forms out of list views into modal dialogs while preserving existing dedicated creation pages.
- Simplified admin navigation, organization and commerce sections, messenger and payment setup, advanced AI controls, and processing summaries.
- Expanded admin pages to use the full available panel width, including commerce settings, payment gateways, and messenger settings.

- Fixed MCP log authentication by passing the shared internal token to the API and routed `/mcp` through the existing panel hosts without a custom Nginx Proxy Manager location.
- Split admin settings into capability and provider sections with independent saves, preserved drafts, and URL navigation. Moved prompts to their owning features and separated Jalase-Negar registration and credit from minutes generation.
- Improved settings navigation on narrow screens, kept save controls within reach, added accessible field labels and dropdown indicators, and prevented disabling the last assistant tool.
- Expanded admin settings to the full panel content width and aligned its page header with the shared admin layout.
- Audited admin settings by tab, aligned numeric inputs with API limits, and added route ordering and duplicate checks for speech and analysis.
- Fixed Persian two-factor code entry and preserved SMS template drafts while delivery logs refresh. Improved test SMS, footer, and site scripts save feedback.

- Added capability navigation to AI model settings and placed the shared correction prompt beside correction controls, with a clear explanation of which saved settings the correction test uses.

- Fixed call-analysis admission so an older undeliverable or deferred job cannot reserve the next available slot, and enforced the analysis limit across tenant databases. Routed durable dispatches directly to their tenant databases and replaced the dispatcher cron with independently scheduled, bounded loops.
- Persisted the next analysis action with each provider result, rejected stale poll deliveries, retained completed steps during recovery, and continued through configured fallback routes after asynchronous provider failures.
- Preserved failed call status after an unsuccessful recovery, identified provider-credit failures separately from organization credit, and stopped automatic retries of terminal credit failures.
- Added dispatcher freshness monitoring, tenant-database coverage, an opt-in worker for analysis continuations, and lightweight call-version polling.
- Added `sedasanj/mcp/log_server/`, a read-only MCP server that exposes the admin log console (`logs_meta`, `query_logs`, `recent_errors`, `diagnostics`) to AI agents over stdio, so an agent can pull real container logs and the queue/DB diagnostics snapshot while debugging. It authenticates with a super-admin JWT (`SEDASANJ_ADMIN_TOKEN`) against `SEDASANJ_API_BASE_URL` and performs no writes, restarts or code changes; remediation still requires human review.

## 2026-12-05 — AMINAZADI

- Fixed saving a scheduled report that sends to a messenger chat. The `delivery` document went to the JSONB column with `link_id` still a `UUID` object — `ReportInput.delivery.model_dump()` does not convert it — and psycopg's JSON serializer rejects it, so every `POST`/`PUT /v1/scheduled-reports` naming a linked chat answered `500` (`Object of type UUID is not JSON serializable`) and the panel showed an internal server error. Both save paths now store `delivery.model_dump(mode="json")`, the same shape `DeliveryConfig.parse` reads back before a run. Tests: `tests/test_scheduled_reports.py` (create and edit persist a JSON-serializable delivery and re-parse it).

- Stopped emotion jobs from dying in their timeouts on a model that was never kept. Production showed 89 calls queued in `q:emotion`, each emotion job cancelled at its 900-second timeout (`emotion_timeout`, attempt 3) and none reaching inference, while every cancellation left a model load that continued for ~17 minutes in a background thread — 16m55 of it spent in funasr's Hugging Face hub resolution before `trust_remote_code` — and the result was thrown away. The engine now loads the model in a task of its own and caches it inside that task, so a cancelled job no longer discards the load and the next job finds it loaded; waiters are shielded from the cancelling job. `worker-emotion` preloads the model in `on_startup` (before ARQ takes jobs; a failed warm-up is logged and the first job retries it) and cancels the warm-up on shutdown, and the startup engine is tagged with its env model so jobs do not rebuild it. `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` are set for `worker-emotion` in `compose.yml`, because the model belongs in the `models/emotion-cache` volume: offline mode reads that cache and skips the hub instead of stalling on it, and a missing model fails fast instead of hanging. `VOICE_SENTIMENT_MAX_WINDOWS` is now the cap for the whole call: previously each channel was limited separately, so a stereo call could run twice the windows and twice the inference time of a mono one; the caller's track is kept whole first and the agent track gets the rest. Added the `OldestEmotionJobDelayed` alert (`cbi_oldest_job_seconds{kind="emotion"} > 600`, warning) and a runbook section `emotion-queue-stalls`. Tests: `tests/test_voice_sentiment.py` (deadline does not discard or duplicate the load, concurrent waiters share it, failed load retried, stereo total-window cap).

- Fixed messenger bots: the successful pairing reply no longer repeats the welcome greeting; a bot turn now sends a «در حال بررسی درخواست» notice before running the assistant; and scheduled reports can be saved with a selected messenger chat link, because link ids from `/v1/messenger/links` (control-plane ids) are now matched against the tenant link rows by `control_link_id` instead of the tenant row's own id.

## 2026-12-04 — AMINAZADI

- Made the first message a chat receives readable, and made the pairing code work however it is sent. The `/start` reply (and the refusal for an unlinked chat) is now the two-line welcome «سلام، هوشیار هستم و در خدمت شما.» plus the instruction to send the connection code, with an optional «راهنمای اتصال» line taken from a new deployment-wide `messenger.start.tutorial_url` setting (`GET`/`PUT /v1/admin/messenger/onboarding`, validated as an absolute http/https URL); when the setting is empty the tutorial line is omitted entirely. Command parsing no longer requires `/start` to be the first token: the command is found anywhere in the message, `@BotName` suffixes are stripped, invisible bidi/zero-width marks are removed, Persian and Arabic-Indic digits map to Latin, and an unlinked chat that consists only of a code-shaped token redeems it. A code sent before `/start`, pasted with direction marks, or typed with Persian digits now connects instead of being silently ignored. The admin «ربات‌های پیام‌رسان» page now lists Rubika even when the server has it switched off (`MESSENGER_RUBIKA_ENABLED`, wired into `compose.yml`, default `false`) with the reason shown, and each default bot gets a «بررسی وضعیت» action (`POST /v1/admin/messenger/default-bots/{id}/diagnose`) that reports the platform switch, token validity and `getWebhookInfo` (registered URL, pending updates, provider's last error) without returning the token, webhook secret or full URL. Help article `messenger-chat-pairing` (migration `0187_messenger_pairing_help`) covers the code cases and the silent-bot case. Tests: `tests/test_messenger_webhook.py`, `tests/test_messenger_onboarding.py`, `tests/test_messenger_default_bots.py`, `tests/test_admin_messenger_proxy.py`, `tests/test_messenger_pairing_help_content.py`.

- Fixed Bale/Rubika/Soroush webhook registration: `bot_service.set_webhook` now embeds the secret in the registered URL's `?s=` query string for platforms whose `setWebhook` documents no `secret_token`, and stops sending that unsupported field. Bale was calling the webhook without a header, so every update was rejected with `401 messenger_webhook_secret_invalid` and `/start` got no reply. The formatter also redacts the query secret from uvicorn access lines before they reach stdout or Loki, and the runbook no longer claims Bale sends the Telegram header. Tests: `tests/test_messenger_webhook.py` (URL per platform, log redaction).

- Stopped long transcript corrections from ending as terminal failures and re-drive terminal calls automatically. On the direct 9Router path `retry_json_chat` doubled the output budget only once, so a correction answer longer than 2400 tokens (the default `llm_max_tokens` is 1200) was cut with `stop_reason=length` and the model list was exhausted — production showed six fresh `failed_terminal` calls with «پاسخ مدل به‌دلیل محدودیت خروجی کامل نشد». The retry now widens repeatedly up to `TRUNCATION_RETRY_CAP` (8192), and `CorrectionClient.complete_direct` bisects the segment list whenever the estimated answer cannot fit the budget, merging the parts; a single segment still over the ceiling keeps its ASR text flagged uncertain instead of failing the call. Separately, the reconciler now also sweeps `failed_terminal` calls (`call_recovery.recover_terminal_calls`, run from `_reconcile_tenant`): a call whose latest analysis succeeded (or that is already billed) is repaired to `complete` without another charge, and a call with a transcript whose analysis failed is re-queued as a re-analysis (never re-billed). Attempts back off 15 minutes then 6 hours and stop at two; calls without a transcript get a timeline entry pointing to «پردازش مجدد صوت» because a new ASR pass needs a fresh credit hold. Migration `0186_call_recovery` adds `calls.recovery_attempts`/`calls.last_recovery_at`; `CALL_RECOVERY_ENABLED` and `CALL_RECOVERY_WINDOW_DAYS` (default 30) bound the sweep. Tests: `tests/test_ninerouter_direct.py` (widen-until-fits, stop-at-cap), `tests/test_correction_batching.py`, `tests/test_call_recovery.py`.

- Collapsed the LLM deferral storm that kept `q:llm` ~2,600 deep after the first deploy. `analyze_call` read its own delivery row from ARQ's job context (`outbox:<uuid>`) and now refuses to stage a new deferral unless it is the job's newest outbox row (`outbox.stage_deferral`); duplicate deliveries of older rows return `superseded` instead. Previously every refused duplicate spawned its own deferral chain — one waiting call ran 82 executions in four minutes while the queue waited ~25 minutes, and each extra chain lengthened the queue that produced it. `OUTBOX_DELIVERY_GRACE` widened from 90 s to 40 minutes (= the worker's own timeout), so the reconciler no longer mistakes a delivery merely waiting in the queue for a lost one and re-stages it on every sweep. Migration `0185_job_outbox_job_index` adds `(job_id, created_at DESC, id DESC)` — built `CONCURRENTLY` — because the newest-delivery check and the reconciler's per-call recovery both looked up `job_outbox.job_id`, which had no index (18–29 s per reconciler pass over 3.5 M rows). Tests: `tests/test_outbox_dispatch_fixes.py` (stale delivery stages nothing, direct callers still defer, grace outlasts the queue) and `tests/test_pipeline_hardening.py::test_reconciler_rearms_a_retry_whose_delivery_was_lost` now uses a delivery older than the grace.

- Stopped a meeting that never held credit from blocking its tenant's whole billing sweep, and stopped a truncated coaching answer from failing the coaching outright. `maintenance.settle_stuck_meetings` now runs every meeting inside its own savepoint and try/except, naming the meeting in the log and continuing, instead of aborting the tenant's batch on the first error (production logged `stuck meeting billing sweep failed` every minute for one meeting while later meetings stayed unbilled). `meeting_ingest.settle_meeting` treats billing's `not_found` — no held reservation and no settlement entry — as settled-with-nothing-charged (`billed_seconds = 0`), so minutes and documents stop warning on every retry. `operator_coaching._complete` retries once with a compact-output instruction when the provider cuts the answer at the output ceiling (`stop_reason=length`), where the client's own budget doubling can no longer fire at `TRUNCATION_RETRY_CAP` (8192). Tests: `tests/test_meeting_billing.py::test_sweep_settles_a_meeting_that_never_held_credit` and two `tests/test_operator_coaching.py` cases (length retried compactly, other provider errors not retried).

- Closed the remaining ways one outbox row could freeze the whole analysis queue. `dispatch_one` now locks with `FOR UPDATE OF job_outbox SKIP LOCKED` instead of locking the joined tenant row too, so a delivery racing `concurrency_slot_free` — which holds that tenant row — is no longer silently skipped (observed in production as the same row returning `False`, then `True`, a second later). The reconciler's `_pending_outbox` now judges only the job's newest row by age: a delivery dispatched within 90 s, or staged and undispatched within 10 minutes, is treated as in flight, while a fossil undispatched row is recognised as a delivery that never happened and the sweep re-stages it — previously any undispatched row, however old, made the sweep skip the job forever (the head job's only row sat undispatched for 8 h behind the backlog while 45 calls looped on the admission gate). Recovery also carries the job's `defer_count` from its newest payload instead of resetting the deferral ladder to 5 s. Tests: `tests/test_outbox_dispatch_fixes.py` (new lock-scope, in-flight-window and backoff tests) and `tests/test_pipeline_hardening.py::test_recovery_replaces_a_fossil_delivery_and_keeps_its_backoff`.

- Fixed the outbox dispatch backlog that could freeze every deferred job behind one slow scheduler. `dispatch_tick` now runs under a fixed ARQ `job_id`, so a tick slower than the one-second cron drops later fires instead of queueing a day of `q:dispatch` jobs (the `delayed=86399s` seen in production); `dispatch_one` hands a future-dated row to ARQ with its remaining delay instead of refusing it, so retries and `analyze_call` deferrals no longer wait for the dispatcher; the two outbox gauges moved from a full scan of every undispatched row on each one-second tick to a `count`/`min` aggregate in the 15-second `metrics_tick`; and LLM admission deferrals now back off 5s/10s/20s/30s instead of re-staging every 5 seconds. Tests: `tests/test_outbox_dispatch_fixes.py`, `tests/test_queue_blocked_metric.py`, `tests/test_fleet_sweep_isolation.py`, `tests/test_outbox_request_id.py`, `tests/test_queue_depth_refresh.py`.

## 2026-12-03 — AMINAZADI

- Reworked the super-admin `/logs` console into a real terminal view instead of a table: a dark `tail -f` pane with local millisecond timestamps, level colors, inline fields and indented exceptions, and auto-scroll that stops following when the operator scrolls up. Added `GET /v1/admin/logs/export`, which downloads the complete selected window as a `.txt` attachment with a generated-at/window/source/level header. The API no longer writes access lines for `/v1/admin/logs` (`_SkipSelfAccessFilter`), and stored lines matching the console's own paths are dropped during normalization, so polling no longer appears as log traffic. Tests: `tests/test_logs_console.py` (17 passed).

- Added a super-admin log console at `/logs` that reads real container output instead of a synthetic view. The API queries Loki (`LOKI_URL`, default `http://loki:3100`) for the platform containers and proxies the AI service's in-process ring buffer through the existing provider settings, so no Docker socket is mounted. The page supports source/container/level filters, search, pause and live tail, a 3,000-line browser ring buffer with a capped rendered slice, copy/copy-visible/download/clear, and a `/v1/admin/logs/diagnostics` snapshot that combines Loki error counts, per-container last-seen and DB group counts (jobs, calls, analysis runs, meeting documents, analysis/meeting steps, outbox) into ranked findings and a copyable Markdown report. New error codes `logs_source_unavailable`, `logs_source_invalid`, `logs_query_invalid`, `aiservice_logs_unconfigured`, `aiservice_logs_unauthorized`, `aiservice_logs_unsupported` and `aiservice_logs_unavailable` each have a help article (migration `0184_logs_console_help`). Tests: `tests/test_logs_console.py` (13 passed).

- Raised the truncation retry ceiling and made a cut answer fall through the provider chain. `TRUNCATION_RETRY_CAP` was 4096 in both `worker_llm/client.py` and `apps/api/app/services/ninerouter.py`, exactly equal to the admin `llm_max_tokens` max, so the once-with-doubled-tokens retry never fired when the operator had already raised the budget to 4096; the cap is now 8192 and the admin schema/UI max follows it (256..8192). `should_fallback` also treated `finish_reason=length` as non-fallback, so a truncated answer died on the first provider even when a chain was configured; length now falls through (content_filter still does not), with the docstring and `test_llm_chain` matrix updated accordingly.

- Let the admin output budget actually reach the AISERVICE durable path. `CorrectionClient.submit` never sent `max_tokens`, and `process_messages` in `aiservice/asr_service/services/text_processing.py` hardcoded 4096 for correction, so raising `llm_max_tokens` in the panel had no effect on queued correction jobs. The submit body now carries `max_tokens`, the AISERVICE task queue forwards `args.get("max_tokens")`, and `process_messages`/`process` accept a `max_tokens` argument (default 4096 for correction, 2048 for minutes, capped at 4096) so the operator's budget is honoured end to end.

- Closed the AISERVICE submit branch's policy gap. In `worker_llm/correction.py`, the non-direct (AISERVICE) path called `current_correction_model(revision)` inline inside `client.submit(...)` without a policy guard, so an exhausted model list raised `correction_provider_failed` terminally even with `continue_with_source` selected. The model lookup is now wrapped like the direct loop, routing exhaustion into `_keep_source_text` with the same Persian reason and `correction_fallback="source_text"` metric.

- Made failed correction revisions re-runnable from the jobs screen. `requeue_job` only accepted revisions in `queued/running/validating`, so a job whose revision had reached `failed` could never be requeued (the operator got «نسخه تصحیح متن برای این کار پیدا نشد…»). The lookup now also accepts `failed` revisions and reopens them (status→queued, provider task cleared, model index and failure list reset) before staging the job. `transcript_revisions` has no `text_model_index` column — it lives in `metrics` — so the reset writes through `metrics` instead of a non-existent attribute.

- Stopped direct-gateway correction from silently sending AISERVICE model ids. When a direct gateway was selected for correction with an empty model list, `resolve_provider_settings` left `correction_text_models` untouched, so the worker submitted the AISERVICE model ids (`dorna-8b-q4_k_m`, …) to 9Router/Bifrost, where every one failed. An empty direct correction list now raises `{prefix}_model_missing` («برای اجرای مستقیم از …، انتخاب مدل تصحیح الزامی است.») instead of falling through, matching the chat-model behaviour.

- Made the voice-sentiment timeout honest about its worker cap. `voice_sentiment_max_concurrent_jobs` is stored and shown but the ARQ `max_jobs` is read from env at import time, so changing it in the panel had no effect; the field is now documented in the UI as env-controlled (`ASR_MAX_CONCURRENT_EMOTION_JOBS`, default 1) with a note that worker restart is required, and `voice_sentiment_timeout_seconds` is clamped in `resolve_provider_settings` to `min(admin value, env cap)` so a panel value above the worker's own job timeout can no longer cancel the job and surface as a spurious retry.

- Verification: `ruff check` + `ruff format --check` clean on all changed files; `mypy apps` clean over 427 files; `pytest tests/test_llm_chain.py tests/test_llm_truncation.py tests/test_transcript_corrections.py tests/test_audit_fixes.py tests/test_settings_overrides_consistency.py` 67 passed; PostgreSQL suites `tests/test_pipeline_hardening.py tests/test_jalase_links_postgres.py` 24 passed against the disposable project-image database; `npm run build` (tsc -b + vite build) succeeded in `web/admin`. AISERVICE `text_processing.py` compiles. The lab matrix (FreePBX/AISERVICE on real hardware) was not exercised on this Mac.


- Stopped the emotion worker from surfacing a raw English implementation sentence on the admin jobs screen. When a transcript had no usable voice-sentiment window, `worker_emotion` raised a bare `RuntimeError('transcript contains no usable voice sentiment windows')`, which `classify_failure` rendered to the operator as `emotion_failed` with the untranslated text. A new `ensure_sentiment_windows` check now raises the terminal, Persian, next-step-naming `emotion_no_windows` instead («در متن پیاده‌سازی این تماس بازهٔ گفتار قابل تحلیلی برای لحن وجود ندارد؛ تحلیل لحن انجام نشد و پردازش با تحلیل متن ادامه می‌یابد.»), so the call continues to text analysis instead of dying on a wording bug. Tests: `tests/test_voice_sentiment.py` gained `test_audio_windows_skip_zero_length_utterances` and `test_empty_windows_fail_fast_with_terminal_persian_error`.

- Fixed a starvation bug in the reconciler's job-driven sweep that left queued rows waiting for days behind an unclaimed backlog. `_reconcile_tenant`'s job pass read up to 200 rows with no `ORDER BY`, so Postgres could return an arbitrary slice — a single old unclaimable row could be returned every sweep while newer claimable jobs behind it were never visited. The pass is now `with_for_update(skip_locked=True).order_by(Job.queued_at).limit(500)`: oldest first, widened to 500, so a large backlog cannot starve newer rows within the cap. Test: `tests/test_pipeline_hardening.py::test_reconciler_job_pass_recovers_the_oldest_queued_row_first` (two failed_retryable calls with queued llm jobs 10 and 3 minutes old; both staged and dispatched, older strictly first).

- Clamped zero-length meeting segments before they reach the AISERVICE correction request. `jalase_links.import_meetings` copied `MeetingSegment` rows verbatim, and a segment with `t_start_ms == t_end_ms` produced the production 422 `segments[0].t_end_ms Input should be greater than 0` seen on the jobs screen (AISERVICE request schemas require `t_end_ms > t_start_ms ≥ 0`). The copy now writes `t_end_ms = max(t_end_ms, t_start_ms + 1)`, the same clamp `transcript_corrections` already applies. Test: `tests/test_jalase_links_postgres.py::test_import_copies_finished_meetings_once_and_refuses_purged` now imports a zero-length span and asserts the copied rows are `(0, 900, "سلام")` and `(900, 901, "پایان")`.

- Normalized `bifrost_base_url` in `PATCH /v1/admin/settings`. The URL normalization loop covered the AISERVICE, ASR, embedding and 9Router base URLs but silently stored whatever string the Bifrost box carried; Bifrost now goes through the same `normalize_provider_base_url` + host check. Also updated the `call_asr_model` whitespace rejection to Persian that names the new custom-model path: «شناسه مدل تبدیل صدای تماس (از فهرست AISERVICE یا مدل سفارشی) نباید فاصله داشته باشد.»

- Added a «مدل سفارشی…» path to every admin model dropdown so any provider can run a model the catalog does not list. `ModelSelect` in the admin panel offered only fetched catalog rows and, for a stored id outside the list, a dead-end «در فهرست … نیست» warning that forced a re-pick; it now offers a custom-entry option with a free-text id input (LTR, 200-char cap, whitespace rejected) and shows a stored off-catalog value as «مدل سفارشی: {value}» with an amber note pointing at «بررسی مسیر» for validation. `ModelPriorityList` gained the matching «افزودن مدل سفارشی» entry for fallback chains and correction model lists. `tsc -b` + `vite build` clean.

- Ended raw English on the jobs screen for good. `ERROR_CODES` in `web/admin/src/api.ts` was missing every code the pipeline actually raises around call-state and provider-task failures (`job_call_state_mismatch`, `job_superseded`, `job_cancelled`, `llm_provider_task_failed`, `llm_provider_response`, `emotion_failed`, `correction_provider_failed`, `processing_timeout`, the `{kind}_timeout`/`no_speech`/`no_windows` families …), so `formatJobError` fell through to the raw detail, and the operator read strings like «call state no longer accepts this job» and «provider task ended as failed». All are now mapped to Persian, next-step messages; unknown codes are wrapped in a Persian frame («خطای پردازش کار در سرویس هوش مصنوعی؛ جزئیات فنی برای عیب‌یابی: …») that still shows the technical detail for debugging, and the dead `llm_provider_first_token_timeout`/`llm_provider_stream_timeout` entries (no producer in the codebase) were removed.

- Verification: `ruff check` + `ruff format --check` on every changed file pass (the full-repo ruff still reports 14 pre-existing `E501`s in `scripts/seed_help_articles.py` and one `SIM117` in `scripts/upload_hamcall_audios.py`, untouched here); `mypy apps` clean over 427 files; targeted `pytest tests/test_voice_sentiment.py tests/test_provider_errors.py` 27 passed; the PostgreSQL suites `tests/test_pipeline_hardening.py tests/test_jalase_links_postgres.py` 24 passed against a disposable database built from the project's own `deploy/Dockerfile.postgres` image (pgvector + Apache AGE), running all 18 previously-skipped DSN-gated tests. No image build was run for the API itself and the lab matrix (FreePBX/AISERVICE on real hardware) was not exercised on this Mac.

- Made text-correction exhaustion a recoverable step instead of a call-killer, per the operator's chosen default. When every configured correction model failed, `worker_llm/correction.py` raised `correction_provider_failed` (terminal) and the call died before analysis. `correction_failure_policy` is now a real admin setting with two values: `continue_with_source` (the new default) routes all three exhaustion points — the direct loop's model list running dry, the last model failing mid-loop, and the durable poll reporting `failed` — into the existing `_keep_source_text` path, which keeps the original ASR text, flags every segment uncertain, records `correction_fallback="source_text"` plus the reason in revision metrics, marks the job succeeded and stages analysis so the call completes; `stop` preserves the old terminal failure. `bifrost_correction_models` also joined the PATCH cleanup that deduplicates and blank-allows the correction model lists (it was skipped, so Bifrost lists were stored unnormalized).

- Promoted the LLM output budget to an admin setting so the «پاسخ مدل به‌دلیل محدودیت خروجی کامل نشد» flood can be fixed from the panel. `llm_max_tokens` was env-only (`config.py`, default 1200), and every job hitting a longer answer failed terminally; it is now an `OVERRIDE_KEYS`/`SettingsUpdate`/`settings_public_view` field (256..4096) resolved through `effective_models`, so raising it to 4096 needs no redeploy.

- Gave voice-sentiment analysis the same admin control as every other capability. The emotion worker read model, timeout and concurrency straight from env (`voice_sentiment_*`, timeout 900s, concurrency 1) with no way to disable it from the panel, so a saturated GPU box kept timing out jobs that nothing could stop. New admin keys `voice_sentiment_enabled`, `voice_sentiment_model`, `voice_sentiment_timeout_seconds` and `voice_sentiment_max_concurrent_jobs` flow through `effective_models`/`settings_public_view`/`resolve_provider_settings`; when disabled the worker closes the job succeeded with a Persian skipped event («تحلیل لحن در تنظیمات غیرفعال است؛ پردازش با تحلیل متن ادامه یافت») and stages text analysis, the engine is rebuilt lazily when the model id changes (no restart), and `worker_asr` consults the same runtime flag when deciding whether to queue emotion at all.

- Added `POST /v1/admin/jobs/requeue-bulk` (SuperAdmin, 202) so a stuck backlog no longer has to be requeued row by row. It accepts status (default `failed_retryable`), optional kind/tenant and a limit (≤200), matches jobs oldest-first via the same per-tenant sessions, requeues through the refactored `_requeue_one` core the single-row endpoint uses (call status restored, audit, outbox staged, dispatched after the loop), and reports counts: `matched`, per-job `requeued`, `skipped` (with the Persian reason — including «تنانت غیرفعال است؛ ابتدا وضعیت تنانت را فعال کنید.» for suspended tenants, which are matched but never requeued since their outbox is never dispatched) and `errors`. The audit trail records `job.requeue_bulk` with the counts.

- Made the jobs screen explain why rows idle. `GET /v1/admin/jobs` now attaches `tenant_status` and `queued_age_hours` to every row (the suspended-tenant queue is visible but never dispatched, and ages were invisible before), so the admin UI can badge suspended tenants and show how long a row has waited.

- Locked the settings surface against drift and exposed the prompt catalogue. `tests/test_settings_overrides_consistency.py` now pins three invariants: every `OVERRIDE_KEYS` entry is a `SettingsUpdate` field (so every stored knob is patchable), every override key is rendered by `settings_public_view` (secrets only as `*_configured` flags), and every schema `*_model`/`*_models` field is an override key — the exact gaps through which half-configured knobs previously appeared. `settings_public_view` also returns `prompt_versions` (`sorted(available_prompt_versions())`) so the panel can offer a dropdown instead of a read-only string. Verified pre-change: zero drift in all three directions.

- Phase-2 verification: `ruff check` + `ruff format` on the seven changed backend files and three new test files pass; `mypy apps` clean over 427 files; new tests `test_settings_overrides_consistency.py`, `test_correction_failure_policy.py` (direct and poll exhaustion, both policies, `_keep_source_text` metrics), `test_jobs_bulk_requeue.py` (active requeue + suspended skip + prepare-failure reporting + unknown kind + jobs-list badges) — 14 passed; related suites `test_audit_fixes.py test_dual_channel_asr.py test_provider_errors.py test_transcript_corrections.py test_staff_rbac.py test_voice_sentiment.py` 81 passed; PostgreSQL suites `test_pipeline_hardening.py test_jalase_links_postgres.py` still 24 passed on the disposable DSN database. `npm run build` for the admin panel was not rerun (no frontend change in this phase); the lab matrix was not exercised on this Mac.

- Rebuilt the admin «مدل‌ها و مسیرها» tab around the new runtime knobs (F3/F4). A new «تحلیل احساس صدا» section exposes `voice_sentiment_enabled` (toggle), `voice_sentiment_model` (catalog + custom entry — emotion models usually load from the HF hub and are absent from the AISERVICE catalogue, so the custom path is the primary way to set one), the per-job timeout (30..3600 s) and worker concurrency (1..8), with a note that a model change applies lazily with the next job and a timeout above the worker's own cap self-heals as a controlled retry. A new «بودجهٔ خروجی و زمان‌بندی» section moves `llm_max_tokens` (256..4096, with the Persian hint tying it to the «پاسخ مدل کامل نشد» error) and `analysis_concurrency` out of the audio tab, so the two knobs that govern the analysis backlog live next to the model settings that produce it; the audio-tab save body no longer sends `analysis_concurrency` and the models-tab body does.

- Made the correction failure policy a real control instead of a disabled dropdown. The correction tab showed a single locked option «توقف تحلیل…» because the frontend type pinned `correction_failure_policy: "stop"`; the type now carries `"stop" | "continue_with_source"` and the select offers both with a Persian explanation of what the source-text fallback records in job events, matching the backend default chosen by the operator.

- Aligned the assistant tools grid with the backend. `SettingsUpdate` accepts ten tool ids but the panel listed only eight — `search_knowledge` («جست‌وجوی دانش سازمانی») and `export_data` («خروجی گرفتن داده‌ها») had no toggle, so they could never be enabled or disabled from the UI; both are now in `ASSISTANT_TOOLS` in the backend's order.

- Gave the prompts tab a working prompt-version selector. The active analysis prompt version was display-only text («پرامپت فعال extract-fa-v3 …») even though `PATCH /settings` validates `prompt_version` against `available_prompt_versions()`; the tab now renders a dropdown fed by the new `prompt_versions` field (read-only fallback if the list is empty) and includes `prompt_version` in the prompts-tab save body.

- Upgraded the jobs screen to the new backend visibility (F7). The kind filter gained «تصحیح متن» (`correction` was missing while the backend dispatches it) and every kind now shows its Persian label instead of the raw id; a new «سن در صف» column shows how long each row has waited (`queued_age_hours`); rows belonging to a suspended tenant carry a red «تنانت معلق» badge explaining that their jobs will not be dispatched until the tenant is reactivated; and a «اجرای مجدد گروهی» button (visible for the خطای موقت/خطای نهایی/در صف filters, SuperAdmin-gated server-side) posts `requeue-bulk` with the current status/kind filters, oldest-first and capped at 200, then reports the matched/requeued/skipped/error counts in a Persian notice. Job rows and `Job` in `types.ts` carry `tenant_status` and `queued_age_hours`.

- Phase-3 verification: `npm run build` (tsc -b + vite) clean — the only warnings are the pre-existing RichTextEditor chunk-size notice; `npm run test:unit` 5/5. No backend file changed in this phase, so `ruff`/`mypy`/`pytest` were not rerun. The lab matrix was not exercised on this Mac.
- Seeded three help-center articles for the new operator-facing behaviour via `scripts/seed_help_articles.py` (the platform's article seeding mechanism — embedded `ARTICLES` list, idempotent, drafts for admin review): `custom-model-selection` (models) explains the «مدل سفارشی…» dropdown path, the 200-char/no-whitespace id rule, Bifrost's `provider/model` format and validating with «بررسی مسیرهای فعال», linked to `bifrost_model_format`/`gateway_model_missing`/`ninerouter_model_missing`; `correction-source-fallback` (troubleshooting) explains the `continue_with_source` policy — all correction models failing no longer kills the call, the original ASR text is kept with `correction_fallback="source_text"` in revision metrics — and how to switch the policy in the correction tab, linked to `correction_provider_failed`; `jobs-troubleshooting` (troubleshooting) explains reading the jobs screen (سن در صف, the «تنانت معلق» badge and why suspended tenants' jobs are never dispatched), single and bulk requeue semantics (oldest-first, 200 cap), «بازیابی تماس‌های گیرکرده» and the common timeout/provider/no-speech/call-state errors, linked to `processing_timeout`/`job_call_state_mismatch`/`job_superseded`/`emotion_no_windows`. Verified: seeding against the disposable scratch database created exactly the 3 new drafts (the 20 existing rows untouched — the script never overwrites), `pytest tests/test_assistant_exports.py tests/test_assistant_tool_discovery.py` 88 passed (both consume `seed.ARTICLES`), `ruff format --check` clean and `ruff check` still reports only the 14 pre-existing E501s. Production seeding (`DATABASE_URL=… uv run python scripts/seed_help_articles.py`) awaits operator approval.

## 2026-12-02 — AMINAZADI

- Stopped raw pydantic wording from reaching a Persian screen. Every 422 was built from `item["msg"]`, so the admin panel showed `t_end_ms: Input should be a valid integer` — an English implementation sentence, and one that names no action. `_validation_message` now maps the rule behind each error to a Persian reason (`الزامی است`, `باید عدد صحیح باشد`, `باید بزرگ‌تر یا مساوی مقدار مجاز باشد`, …), keeps the field path so the operator knows which box to fix, joins several faults with `؛`, and falls back to `مقدار درستی ندارد`; the submitted value is still never echoed, so a secret in a rejected body cannot leak through it. Test `tests/test_api_hardening_fixes.py::test_validation_errors_speak_persian_and_name_the_field` pins the `t_end_ms` case from the job logs.

- Made speaker diarization a real capability instead of a hardcoded AISERVICE call, so the operator's choice in admin Settings actually applies. `diarization_proxy` read its base URL and key from the process environment and never sent the model the panel picked, and no route could use a gateway at all — `POST /v1/audio/diarize` always went to AISERVICE. It now resolves `capability="diarization"` per request, so a change applies without a restart, and it branches: AISERVICE keeps the durable task at `runtime.aiservice_diarization_path` with `model` (when set) and `num_speakers`, while `ninerouter_direct`/`bifrost_direct` post to the gateway's `/v1/audio/diarize` through the new `GatewayClient.diarize`. Both the SedaSanj ASR side and the Jalase-Negar app's speaker analysis use the same setting: `diarization_provider`, `diarization_model`, `ninerouter_diarization_model` and `bifrost_diarization_model` are new `SettingsUpdate` fields, new `OVERRIDE_KEYS`, new `effective_models` defaults, resolved by the generic `{capability}_provider` path in `resolve_provider_settings`, and returned by `settings_public_view`. A gateway picked with no model for *that* gateway refuses before spending a request (`meeting_diarization_failed`, Persian next step) instead of silently sending the local bundle id, and a `ProviderError` from the gateway is converted to the same code with the gateway named, since `provider_errors` codes have no help page of their own. In the admin panel the model picker moved out of «تفکیک نوبت‌ها» in the audio tab into its own «تشخیص گویندگان» section in «مدل‌ها و مسیرها» with a provider select, a model select and the `/v1/audio/diarize` row, and the ASR block there became provider-aware: the model list is now the selected gateway's own (`ninerouter_asr_model`/`bifrost_asr_model`/`asr_model`) instead of one provider-blind picker, and the duplicated «مسیر تحلیل مکالمات» row was removed. Tests: `tests/test_jalase_diarization_upload.py` (9: canonical filename and status prefix, temp-file cleanup on failure, the org prefix, segment merge, cross-meeting rejection, the AISERVICE model actually sent, the gateway route, a gateway without a model refusing, a synchronous gateway answer not marked pending), `tests/test_direct_provider_guards.py` (4 new diarization tests) and `tests/test_diarization_provider_help.py` (7: the runtime guard, the gateway label, the article). The existing `meeting_diarization_failed` article gets the provider section appended by migration `0183_diarization_provider_help` rather than a second article the `/help/errors/<code>` deep link would never show, and its row is corrected from "the text is still usable" (`warning`) to `error` with the settings step, because analysis now stops instead of falling back to unattributed text. Also fixed a stale scope-audit (`tests/test_meetings_api.py` did not list the two new org diarize routes). ruff, `ruff format --check` on the touched files, `mypy apps` (427 files) and the four focused suites pass. Not run: no real call to AISERVICE, 9Router or Bifrost, so the gateway's diarization contract is still an assumption (⚠ needs lab confirmation), and no migration was applied to a database.

- Fixed both image builds' package sources, which pointed at a mirror that no longer serves PyPI: `mirror.novin.cloud` exposes no PyPI repository at all (its Artifactory catalogue lists only YUM, Alpine, Docker, NPM, Debian and Generic repos, and every `/artifactory/api/pypi/...` path returns 404), so `PIP_INDEX_URL` now defaults to the Iranian Liara mirror (`https://package-mirror.liara.ir/repository/pypi/simple/`), which serves the full PyPI index with every dependency this project needs. The CPU-only PyTorch wheel is a separate problem: no general PyPI mirror carries the `+cpu` build, and the plain PyPI Linux wheel pulls about 2 GB of unused NVIDIA CUDA packages into the CPU image, so `TORCH_INDEX_URL` became the ordered list `TORCH_INDEX_URLS` (default: the SJTU `pytorch-wheels/cpu` index, then `download.pytorch.org/whl/cpu`), tried in turn by the emotion stage of `deploy/Dockerfile.api` and by `aiservice/Dockerfile`, and failing the build with `SS-DEP-0001` when none of them answers. Verified on this network with real downloads: the Liara index installs `requests`, `fastapi`, `asyncpg`, `pydantic` and `numpy`, and the SJTU index resolved and downloaded the exact 196 MB `torch-2.14.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl` for the emotion pin and resolved the aiservice `torch==2.7.1+cpu` pin for cp311. New tests in `tests/test_install_project_dependencies.py` pin the Dockerfile defaults and the ordered torch retry so a dead mirror fails there instead of at build time. No image build was run on this Mac, and the aiservice tests were not run.

- Stopped Hooshiar from claiming it is already thinking the moment a message is sent, and rebuilt its waiting row. The default label was «در حال فکر کردن و دریافت نتیجه ...» and it was shown before any server phase arrived; it is now «در حال بررسی درخواست», the same wording the API sends for its first phase, so the row never names a step that has not started. The four-square processing mark now leads the row and the three dots are drawn at the end of the sentence as its own animated element instead of being typed into the label, so dots stay at the end when the label wraps and the server's phase labels (which had no dots at all) get them too. The landing page's typing labels lost their literal `...` for the same reason and reuse the shared default. One place implements this — `TypingIndicator` in `Assistant.tsx` — and the full assistant, the quick assistant widget, the public widget and the landing demo all render through it. New test `tests/assistantTypingIndicator.test.mjs` pins the order, the three dots, the wording and the reduced-motion fallback. `tsc --noEmit` clean, `npm run test:unit` 198/198, and the row was checked in the browser pane (mark first, label second, three 4 px dots with `assistant-thinking-dot` running).
- Shrank the Jalase-Negar handset on desktop from 448 px to 396 px without touching anything inside it. Every inner measurement is a multiple of `--dp`, which is derived from the panel's own width (`100cqw / 384`), so scaling the frame alone keeps the app's type, spacing, icons and dock exactly as they were — only the physical size changes. The 860 px breakpoint keeps its original 360 px, so narrow layouts are unaffected. Verified at 1440×1100: the frame renders 396 × 844 px with the panel at 384 px and `tsc --noEmit` plus the 194 unit tests still pass.
- Made the Jalase-Negar handset fit one laptop view at the app's real proportions. A 396 px handset is 844 px tall, so under the sticky header it never fitted whole; instead of re-laying the frame out at a narrower width (which re-flows the shell), `AppDownload` measures what the section spends around the phone — the sticky header, the section's own padding, the pickup row and its gaps — and writes `--ph-scale`, applied as one `transform: scale()` on the frame with a matching negative `margin-block-end` so the layout gives back the height the transform frees and the pickup row stays right under it. Everything inside scales as a picture, so type, icons and the dock keep their ratios. Below the two-column breakpoint the phone stays at 1:1, and `offsetHeight` ignores the transform, so the fit cannot feed back into itself. Rebuilt the meeting player inside the mockup from the app's current widget as well: `AudioWaveformPlayer` at `412964e0` is one 38 dp row — the filled square play button, the tappable waveform the painter draws (84 slots, bars `(slot − 2).clamp(1, 4)` wide and `peak × 32` tall with a 3 dp floor, centred on a faint accent line under a 2 dp primary cursor), and the ⋮ menu — with the position / total now living in the editor's status row above it, which the mockup also now shows (word and line count, times, save state, the way `_statusRow(showTime: true)` lays it out). That replaces the two-band player left over from an older reading. The attendee picker's rows put the name first and the checkbox trailing (the flex-growing rule had targeted the checkbox). `tsc --noEmit` clean, `npm run test:unit` 204/204, and checked in the browser pane at 1440×900 and 800×1000 in the light theme. New test `tests/landingPhoneFit.test.mjs` pins the transform fit (the frame's width stays 396 px, the freed height is given back by the compensating margin, the fit effect reads `offsetHeight` / the section and pickup boxes / `visualViewport`), the player's single-row order with the times in the status row, and the attendee row's first-child flex.

- Made the Jalase-Negar handset on the public landing page a prototype visitors can browse, not just watch. The pickup control under the phone is now one row — a ring with a play/pause glyph and the page's own title («جلسه‌های من»، «ضبط جلسه»، «جلسهٔ هفتگی تیم محصول»…) that becomes «تلفن در اختیار شماست» once taken: the ring's arc is filled over the same `PH_DWELL` value that drives the auto-walk, so the fill is the screen's real remaining time, and hovering or focusing it stops the walk so a click can start. Taken apart, every tab and screen is reachable — the four shell tabs (جلسه‌های من، افراد و صدا، تنظیمات، حساب من), the setup screen with both picker sheets (`SsPickerSheet`: «حاضران جلسه» with checkbox rows, «نمونهٔ صدا ثبت نشده» subtitles and a «تأیید (۳ نفر)» footer; «نوع خروجی درخواستی» with radio cards and a full-width confirm), the live recording, and the saved meeting's four tabs. Every contested shape was re-read from the Flutter source instead of approximated: the app bar is `SsAppBar`'s 64 dp leading slot (16 dp inset + 48 dp button, title on its own row), the setup page padding moved off the page onto its body so the heading has no extra inset, the Settings strip is `TabBar(isScrollable: true, tabAlignment: start)` with 16 dp list padding, the switch cards are `SsCard` (36 dp title strip with a bottom rule, 16 dp body) around `SsSwitch`'s square 40×22 track with a 3 dp inset and a 14 dp square thumb, the attendee rows put their chevron at the trailing end as `_AttendeesTab` does, and the recordings' title/date rows lost the extra margin so they sit as tight as `_Meta` draws them. The record diamond became a real button covering its whole surface (`z-index` over the dock row, since the row starts 0.8 dp above the diamond's centre), the red start button carries a moving sheen, the nav silhouette lost its shadow, the transcript shows the stored `نام: متن` paragraphs with the speaker in the brand colour, the recording captions are long realistic sentences kept under the 88 dp band's 3 × 15 dp × 1.9, and the setup rows sit 16 dp apart. `tsc --noEmit` clean, `npm run test:unit` 194/194, and the prototype was walked end to end in the browser pane at 1440×1100 in the app's light theme.
- Rebuilt the Jalase-Negar section's handset as a working sample of the app instead of one static screen: the panel now walks itself through the meeting list, the pre-recording setup, the live recording with its running timer and caption, and the full meeting detail, cycling every 5–11 seconds and pausing while the handset is scrolled out of view (`IntersectionObserver`, so nothing animates off screen). Each screen is redrawn from the Flutter source rather than approximated — the app bar reuses `BrandLogo` through the same 104 dp wordmark, the meetings list runs the real `_CreditStrip`, `_MeetingTile` and `_GroupHeaderDelegate` geometry (12/16/4/14 padding, 13 dp/1.65 preview at two lines, the 38 dp group pill) and keeps scrolling behind the bar the way `extendBody: true` does (negative bottom margin plus a mask), the dock is the `_BarPainter` polygon generated by a JS port of `_roundedPolyline` (viewBox 0 0 384 132, notch centre 318 dp, fillet 12, half-width 54, record diamond centred at 60.8 dp), the setup screen shows `meeting-recording.svg` above the two setup rows and a pulsing green `SsDiamondButton`, and the detail screen has the TabBar strip with its 2 dp primary indicator, the 14 dp/1.9 transcript, the word/section status row and the 84-bar waveform player. The headline is now «راحت‌تر و هر زمان خروجی حرفه‌ای از جلسات داشته باشید». The illustration ships as `meeting-recording.webp` with a 480 w variant instead of a static SVG, because a still SVG breaks the animated-artwork rule the image tests enforce: it was rendered from the app's own `meeting-recording.svg` by headless Chrome at 2× (1920 × 1360, transparent background) and encoded with `cwebp`, it is listed in `web/image-assets.json` with both sizes, and `srcSetFor` serves the 480 w variant to the ~310 px box. Sample texts include long two-line previews and an eight-paragraph transcript. Verified with `tsc --noEmit`, `npm run test:unit` (194 pass) and in the browser pane at 1200 px and at the 375 px preset in both themes, where `scrollWidth` stays at the viewport width; ESLint did not run, since the repo's `.eslintrc` cannot be read by the locally installed ESLint 9.
- Made the Jalase-Negar phone mockup on the public landing page scale like a real phone instead of a picture at fixed pixels, squared the frame off, and let the panel follow the app's night theme. Every inner measurement is now written in the app's own dp — the bezel is a container query and the screen defines `--dp: calc(100cqw / 384)`, since the panel is a 384 × 832 dp S24 Ultra — so the app bar's 56 dp height, the 17 dp title, the 24 dp icons, the timer pill, the 15 dp caption, the `VoiceOrb` (300 dp, bars at the painter's 0.115 width / 0.06 gap / 0.70 max height, weights 55/100/100/55), the dock's 132 dp row and `SsDiamondButton` at `half: 27` (a 38.2 dp rotated square, 21.6 dp glyph) keep their real ratios at any frame width, and the gesture handle, punch-hole and 28 dp status row scale with them. The body, bezel and screen lost their corner radii entirely: rail, bezel and panel are square, and the screen carries the panel's own 384:832 aspect ratio rather than the body's mm ratio, so vertical proportions are no longer compressed. The panel now keeps the app's palette rather than the site's: its brand and rgb tokens are scoped to the mockup, and in night mode it swaps to `SsColors.dark` token for token (`#1a1917` canvas, `#edebe6` ink, `#5fa05a` primary, `#ff6b85` danger) while the handset itself turns white as before, so the screenshot and the running app agree. The battery outline, gesture handle and diamond borders stopped being fixed light hexes and take the theme's `ink`, `primary` and `danger`. Verified by `tsc --noEmit` and a CSS brace check; not checked in a browser, since the dev server was not started.

## 2026-12-01 — AMINAZADI

- Fixed the four P0 defects in the AI path found by the end-to-end audit. **ASR never ran the first configured chain step:** `_engine_for_job` built the primary engine from the job's `ai_provider` snapshot, so a chain whose first row was a gateway started on the local engine *labelled* as that gateway and `ChainedAsrEngine` skipped straight to the second row. It now takes `steps[0]` from `ordered_steps(effective_models(...), "asr", resume_from=…)` — the same rule the analysis worker already used — and passes `steps[1:]` as fallbacks, so a retranscription resumes at the direct provider it was queued for instead of a stale snapshot pinning the whole chain; `_step_model` keeps a gateway row on its own configured model (never the AISERVICE snapshot) and keeps the legacy `call_asr_model` override to the AISERVICE row. **Correction snapshotted the wrong provider:** `correct_call_transcript` (`routers/calls.py`) and the emotion worker's `_stage_llm` both resolved settings without `capability="correction"`, so a per-capability direct gateway was ignored and the `TranscriptRevision` and `Job` the worker then read named the global provider. **`/readyz` ignored direct gateways:** `_check_llm` read env `llm_client` and probed only the AISERVICE address, staying green while the analysis gateway was down; it now resolves `capability="analysis"`, probes `direct_client(runtime).health()` for a direct provider (503, unreachable and an unsafe 9Router version all fail), treats a `ProviderError` from resolution as not-ready, and keeps the `/v1/models` probe for the AISERVICE path. No new error code — the existing `llm_chain_exhausted`, `gateway_unreachable`, `ninerouter_unsafe_version` and gateway-configuration codes had no help row at all, so migration `0182_ai_chain_help` (slug `ai-execution-chain`) adds one article and eight `help_error_codes` rows that send the operator to «بررسی مسیرها» and «تست اتصال». Tests: `tests/test_asr_chain.py` (the first configured step runs first, a retranscription resumes at its pinned provider, a stale AISERVICE snapshot no longer pins the chain, a gateway step never inherits the AISERVICE model), `tests/test_readyz_llm.py` (7: healthy, unreachable, 503, unsafe version, missing credentials, unusable selection, AISERVICE probe path), `tests/test_call_asr_rollout.py` (the manual correction and the emotion hand-off each resolve `correction`) and `tests/test_ai_chain_help.py` (7: head, codes actually raised, sanitizer, upgrade/downgrade). ruff, `ruff format --check` on the touched files and `mypy apps` (426 files) clean; the focused suites pass (71). The full run is `1 failed, 2089 passed, 325 skipped, 1 error` — `tests/test_meetings_api.py::test_app_routes_need_the_meetings_scope_and_a_mobile_token` and `tests/test_jalase_output_types.py::test_create_draft_publish_new_version_and_archive` (needs `TEST_DSN`) fail identically at `HEAD` in a clean worktree. Not run: nothing against a live 9Router, Bifrost or AISERVICE, so which gateway `/readyz` reports for a real deployment is unconfirmed.

- Made the Bazaar and Myket builds pay only through their own store. `POST /v1/jalase-negar/orders/{order_id}/pay` now refuses a request whose `X-Client-Channel` header is `bazaar` or `myket` with the new `payment_store_only` (422) before the account or the order is read, so a stale screen or an older store build can never open a bank gateway the store forbids; no header (older builds) and `direct` keep the old path. The refusal is documented in migration `0181_jalase_store_only_help` — a paragraph plus `help_error_codes` row on the existing `jalase-negar-store-purchase` article, whose next step is «پلن و مصرف». Also corrected Myket's purchase validation to the documented contract: `POST /partners/applications/{pkg}/purchases/products/{sku}/verify` with `X-Access-Token` and `{"tokenId": …}`, instead of the old `GET …/tokens/{token}` route that put the token in a URL; 400/404 is a refused purchase, anything else is an outage, and only Myket's `messageCode` label is logged, never the token. Tests: `tests/test_jalase_store_only_pay.py` (the guard runs before `_personal`, proven by a sentinel, for `bazaar`/`myket`/`BAZAAR`/` Myket ` and stays out of the way for no header/`direct`/`desktop`/`sibapp`), `tests/test_jalase_store_only_help.py` (the migration's code, status, article paragraph and single-child chain), and `tests/test_jalase_store_billing.py` now asserts the method, path, header and `tokenId` body while checking the token is absent from the URL. ruff, `ruff format --check` and `pytest` for the two new files pass; `test_jalase_store_billing.py` was skipped (no `PAYMENT_TEST_DSN`), and ⚠ the live Myket `verify` response is unconfirmed against the real API.

- Rebuilt the Jalase-Negar phone mockup on the public landing page to match the app's real recording screen instead of an invented one. It showed a scrolling transcript over a red waveform strip, neither of which the app has. The mockup now follows `recording_screen.dart` and `live_voice_stage.dart`: `SsAppBar` («ضبط جلسه», the live timer pill with Persian digits, the help button) over the dotted bar band, the aurora-washed stage with the `VoiceOrb` — four rounded equaliser bars, no disc — showing only the newest sentence as `Name: text` written out character by character, and the four-column control dock (صاحب سخن، سکوت، توقف موقت، پایان و ذخیره) drawn as `SsDiamondButton` diamonds with the app's fixed green and red gradients. The frame is a matte-black Galaxy S24 Ultra (404 px, 19.5:9): a flat slab with an even 22 px corner radius, a slim titanium rail as thin as the real bezel, a centre punch-hole and the keys on the start edge; the screen inside is pinned to the app's light canvas (`--site-canvas`/`--site-text` scoped to the mockup) so it stays white in the site's dark mode and the app icon that hung off its corner is removed; the phone grew from 236 px and the control labels shrank to the dock's `compact` type. Each control column is now wide enough for a 30 px diamond to sit clear of its neighbour instead of touching it. The stage no longer stops after the last sample line; it holds the finished sentence for two seconds and starts the loop again. The orb was filling the stage at this frame size and is back to roughly two-fifths of it, with all four bars breathing on their own periods instead of only the middle two. The `rec-empty`, `rec-bar`, `rec-monitor`, `rec-wave`, `rec-mute`, `rec-owner`, `phone-app-icon` and `RecClock` rules are gone. Verified by `tsc --noEmit` and the client unit suite (194/194); not checked in a browser, since the dev server was not started.

- Added server-side diarization for organization meetings at `POST /v1/meetings/{meeting_id}/diarize/audio` and `GET /v1/meetings/{meeting_id}/diarize/{task_id}`, guarded by the organization meeting key and `apply_meeting_scope` so only the owner (or an org admin) can diarize a meeting. The forwarding logic moved to `app/services/diarization_proxy.py` and the stand-alone Jalase-Negar routes use the same service. Covered by `tests/test_jalase_diarization_upload.py`.

- Added `POST /v1/jalase-negar/meetings/{meeting_id}/diarize/audio`, which accepts the WAV a device recorded, spools it to a temporary file in 1 MiB chunks, and forwards it to the free aiservice diarizer with the meeting-bound filename `jalase-{meeting_id}.wav`; this lets the app diarize right after recording, before its chunk upload finishes. The existing storage-backed `POST …/diarize` now shares the same forwarding helper, and the status route is `GET …/diarize/{task_id}`. Covered by `tests/test_jalase_diarization_upload.py`.

- Fixed the assistant replacing a long answer with an error banner, and call analysis stuck before «در حال تحلیل». Both had one root: an answer the provider cut at the output cap (`finish_reason=length`) was raised as an unfixable error, `llm_chain` correctly refused to fall back on it, the call went `failed_terminal` on the first attempt, and «تحلیل مجدد» was then refused by a 409 guard that counted a *waiting* retry as active queue work — so the only recovery was blocked by the very row the failure had left behind. Now the client retries a cut answer once with a doubled `max_tokens` (`TRUNCATION_RETRY_CAP = 4096`, `cbi_llm_truncated_total{cap=low|exhausted}`), the widened retry is granted a round-robin slot of its own so a single configured server can escalate too, and `ProviderError.partial` keeps the text that did arrive: `_assistant_error` shows it with a short notice instead of the error, and `_complete_synchronous` raises with the partial body on exhaustion. In `routers/calls.py`, `_analysis_is_active` only counts a `queued`/`failed_retryable` row whose `run_after` has passed, and superseded waiting rows are closed as `job_superseded` before the new job is inserted (the `jobs_active_per_call_kind` partial unique index would otherwise reject it); the 409 message is now Persian and names the wait. `maintenance.MAX_RETRY_WAIT` is derived from `pipeline.longest_policy_wait()` rather than guessed: the first cut of this guard hardcoded 10 minutes, while `notify` legitimately waits ~27 minutes at eight attempts, so it would have re-armed healthy notify retries on every 30-second sweep. Also registered the three error codes the new Jalase-Negar diarize route raised but never declared (`aiservice_unavailable`, `aiservice_diarize_failed`, `meeting_audio_missing`), which `test_every_literal_api_error_code_is_registered` caught, with their help row and article in migration `0180_meeting_diarize_help` (slug `meetings-server-diarization`); `test_meeting_help_content.py` now reads that migration too, since it is the second check that caught the missing rows. Tests: `tests/test_llm_truncation.py` (9: escalation on the plain, tool-plan, single-server and VoiceSanj paths, the partial text on both cut paths, `_assistant_error`, and the policy-wait invariant), `tests/test_pipeline_hardening.py` (2 DB-backed: a waiting llm retry is left alone, an impossible schedule is clamped), `tests/test_audit_fixes.py` (the guard). ruff, `ruff format --check` and `uv run mypy apps` (422 files) clean; `tests/test_pipeline_hardening.py` 16 passed against a migrated scratch database. Not run: nothing on production; the suite still has 18 pre-existing failures in `tests/test_meetings_api.py` and `tests/test_speaker_profiles_api.py` (a 402 `token_quota_exceeded` where the tests expect a meeting, identical at `HEAD` in a clean worktree, so unrelated to this change).

- Fixed the `q:dispatch` backlog that starved scheduled reports on production (`queued=86246`, `j_failed=67218`, ticks logged `delayed=86399s`). Two defects together: `dispatch_tick` refreshed the queue/failure gauges every 15 s, which reads *every* operational tenant's database, so against `max_jobs=2`/`job_timeout=30` a tick took 17–24 s and the one-a-second cron (60 jobs a minute) outran the worker; and the tick's throttle keys (`ctx["last_dispatch"]`, `last_reports`, `last_metrics`) were written to the per-job copy of the worker context ARQ builds (`ctx = {**self.ctx, **job_ctx}`), so they never survived to the next job and every tick ran the whole body. The gauges moved to their own `metrics_tick` cron at four samples a minute, `job_timeout` is 60 s so a slow sample finishes rather than being killed mid-dispatch, and all gate state lives in one dict placed in the context at startup (`STATE`). `schedule_due_reports` and the APK sweep are now wrapped so a failure is retried a minute later instead of raising out of the tick. Because `refresh_queue_depth` and `refresh_failure_gauge` no longer sit inside the dispatcher, their own per-tenant reads were hardened too (below). Tests: `tests/test_fleet_sweep_isolation.py` (`test_dispatch_tick_does_no_fleet_wide_read`, `test_dispatch_state_survives_between_jobs` with a fresh `ctx` per call the way ARQ makes it — it fails against the old code — and `test_metrics_tick_contains_a_gauge_failure`). An operator section `dispatch-backlog` — `docs/runbook.md#dispatch-backlog`, «ازدحام `q:dispatch`» — covers reading the gauge, when the metric rather than the delivery is stale, and how to drain the queue by hand, and `RetryableBacklog` and `DurableOutboxDelayed` now point their `runbook` annotation at it. No new error code or help article: nothing new can fail for a user, a worker stopped failing. Not run: nothing on production; the backlog itself still has to be drained by hand, and the fix only stops the queue growing.

- Fixed fleet-wide sweeps aborting on one tenant whose database is unavailable. `app/db.py` raised a bare `RuntimeError` for a registry that is not `ready`, an identity mismatch and a schema-revision mismatch; `requeue_stale_minutes` (and its audio and document siblings) held the whole tenant loop in one `try`, so a single tenant between migrations meant **no tenant** got its stale meetings requeued, `reconciler_cron` returned `failed`, and meetings sat in `processing` indefinitely. The three raises are now `TenantDatabaseUnavailable(tenant_id, reason)`, and `_requeue_per_tenant` isolates each tenant: an unavailable one is skipped and named in one log line, an unexpected error is logged with its traceback, and a control-database or queue failure still propagates so a real outage stays loud. The reconciler also takes one `cutoff` per tick so every tenant is judged at the same instant, and iterates `select(Tenant.id)` (all tenants) as before — suspended and deleted tenants' leftover jobs still need finishing. `refresh_queue_depth` gained `return_exceptions=True` with per-tenant attribution (a rejected gather used to blank *every* queue gauge), `refresh_failure_gauge` skips and names its unavailable tenants like `reconcile_stuck_calls` already does, and `assistant_exports.purge_expired` (which walks every tenant, deleted ones included, and used to raise and turn `assistant_exports_cron` red every ten minutes) now logs and skips them while still raising for a genuine storage or query failure. Tests: `tests/test_fleet_sweep_isolation.py` (5: export skip, reconciler stills works for the healthy tenant, reconciler still raises on a control-DB error, both gauges ignore an unavailable tenant). The pre-existing `test_cleanup_visits_tenant_databases` was making its point through a real control-database connection it never mocked, so it passed alone and failed whenever another module had created the app's engine on an earlier event loop; it now stubs the media-cleanup lock like its sibling test already did. ruff, `ruff format --check` on the touched files and `uv run mypy apps` (422 files) clean. Not run: nothing deployed and no tenant database was made unavailable to watch the skip in a live run; the behaviour is asserted against fakes only.

- Extended `scripts/collect-diagnostics.sh` with the third symptom it was missing: a scheduled report that never finishes building. The new section 07 follows the run from the scheduler to the messenger. It reads `zcard q:llm` against the `q:llm` and `q:dispatch` health sentinels first (a flat queue with a fresh heartbeat means `worker-llm` is idle and the job never got there, not that it is slow), then the control DB's tenants-with-reports by `tenant_status` and the due-now counts — `schedule_due_reports` skips a tenant that is not `active` silently, so "never ran" and "ran and failed" look identical in the panel. Per ready tenant DB it groups `scheduled_report_runs` by status and `error_code`, lists the last eight runs with `attempt_count/max_retries`, detail and next attempt, any `generate_scheduled_report`/`deliver_report_message` row still undispatched in `job_outbox`, `scheduled_report_deliveries` by platform/format/status, the latest `subscriptions` row and `assistant_usage` by status, because `quota_exceeded` and `subscription_inactive` are retried and therefore look stuck rather than failed. Log digests cover `worker-dispatch` (dispatch and scheduler errors), `worker-llm` (generation and retrieval failures) and `worker-notify` (delivery crashed/finished, no linked chat, render and digest failures). Section 06 gained the per-tenant `meeting_documents` still queued or running with no version yet (a lost job the meeting itself no longer shows), sections were renumbered 08–12, and the metrics snapshot now greps `cbi_scheduled_report_*` and `cbi_messenger_*` alongside the queue and outbox gauges. It remains read-only and leaks no secrets. Tests: `bash -n`, and a full run against a local shim harness with fake secrets in `.env` (eleven section files produced, real `psql`/`redis-cli` reached the `cbi-local` Postgres and Redis, the new section read live health sentinels and tenant subscription rows, and a grep of all output for every fake secret returned nothing). Not run: the script has not run on the production host, and `docker compose logs --since` is exercised only by the shim's canned output.

- Fixed the desktop task-detail panel (`/tasks`, the "جزئیات و پیگیری" aside) staying white in dark mode. It drew its frame with `lg:card`, which compiles to `background-color: rgb(255 255 255)`. The panel only ever carries that responsive variant, never a bare `.card`, so the `.panel-shell .card` rule in `index.css` — the one that retints card surfaces to `--color-canvas` — never applied, while `.panel-shell` still flipped its text to the light ink: light text on a white fill. The frame is now `lg:border lg:border-[color:var(--line)]` over the themed canvas fill the aside already set for both layouts. Tests: `tests/taskDetailsPanelTheme.test.mjs` (3: no responsive `card` utility on the panel, the token border and canvas fill are present, and `.panel-shell .card` still resolves to `--color-canvas`); `tsc --noEmit` and `vite build` pass, and the client unit suite passes apart from the three pre-existing `image-assets`/`tablePagination` failures. Verified with the freshly built stylesheet in the browser at 1440px: the panel computes to `rgb(26,25,23)` fill, `rgb(237,235,230)` text and an `rgba(201,194,154,.5)` border in dark, and `rgb(242,240,239)` / `rgb(17,17,17)` in light. ⚠ The signed-in `/tasks` page itself was not opened (the dev API has no seeded session here), so the fix was checked against a stand-in page using the same class list and built CSS.

- Changed the unselected rows of the Hooshyar chat list (`/assistant`) from the 90%-opacity brand green to `color:var(--ink)`, so an idle conversation reads as body text and only the open conversation and the hovered row stay green (`text[var(--color-primary-dark)]`, `is-active`). Both hover rules in `index.css` stay `!important` (the idle `--ink` utility is on the same element and outranks them otherwise), so the hover cue is unchanged, as are the hover background and the icon's green. Tests: `tests/assistantSidebarItemTheme.test.mjs` (3: idle uses `--ink` and no longer the 0.9 primary, the selected treatment is intact, both hover rules keep `!important`); `tsc --noEmit`, `vite build` and the client unit suite pass (the three pre-existing `image-assets`/`tablePagination` failures remain). Verified with the built stylesheet in the browser instead of the signed-in panel (the dev API is down here): the real utility classes compute to `rgb(17,17,17)` idle / `rgb(62,92,59)` selected in light and `rgb(237,235,230)` idle / `rgb(191,226,185)` selected in dark. ⚠ The hover colour was not checked visually against a live assistant page.

- `GET /v1/jalase-negar/meetings/{id}/minutes` now reports whether the meeting is still being processed. It sent only `status` and `markdown`, so the app's minutes tab could not tell a meeting the pipeline was still working through from one that had stopped: a `processing` meeting and a `failed_terminal` one both returned `markdown: null` and got the same "check back later" message. The route now also sends `processing` (true only for `receiving`/`processing`), `progress_pct`, `progress_detail` and `error_code` from the meeting row, through a new `_minutes_state` beside the route (`routers/jalase_negar_app.py`); the app shows the stage and percent and re-checks while processing, and shows the error code with the panel retry when it stopped. No new error code or help article: nothing new can fail, a distinction the app could not see is now visible. Test: `tests/test_jalase_app_flow_postgres.py::test_the_minutes_route_says_whether_the_meeting_is_still_processing` seeds a processing, a complete and a failed meeting and asserts all four fields for each (42 pass across the three Jalase suites against a migrated scratch database at head `0179_jalase_org_tab_help`); ruff and `uv run mypy apps` clean (422 files). Not run: nothing on production; the route was exercised through its function, not over HTTP.

- Added `scripts/collect-diagnostics.sh`, a read-only collector that gathers one text file per subsystem plus a tarball, to diagnose two production symptoms that leave no single error line: a Jalase-Negar meeting that never finishes processing after a mobile/OTP sign-in, and call transcript analysis that never completes. It adds nothing to the app — its whole value is asking the right questions in the right order. Sign-in: per-endpoint request/status counts, the `phone_otps` lifecycle (`created→verified→grant→consumed`) by age, `sms_deliveries`, and whether `jalase_standalone_enabled` and the `quick_demo.*` SMS key/template are actually set, because `_require_open` and a half-configured SMS sender both refuse before a tenant exists. Minutes: `zcard q:meeting` against the worker's `:health-check` heartbeat, then per ready tenant DB the meetings in `processing`, their `meeting_events` and `meeting_analysis_steps`, the `meeting minutes failed` lines with their error code, and the API's `meeting minutes enqueue failed`. Call analysis: `q:asr`/`q:llm`/`q:dispatch` depth and heartbeat, `jobs` by kind/status with their error codes, undispatched `job_outbox` rows (a tenant left `active` or a registry row not `ready` silently stops dispatch), and `calls` stuck in `transcribing`/`analyzing`. Section 08 covers provisioning (`tenant_provisioning_jobs`, `tenant_data_migrations`) because a personal sign-in whose tenant DB never provisioned writes to the control DB instead, which looks exactly like "it never reaches the account". It also captures `docker ps/inspect` restart reasons, `readyz`, the app's metrics, and error-level logs from every service, in a time window (`--since`, default 24h). Secrets are read from `.env` only to print set/empty: no password, API key, master key or token is ever written to the report. Tests: `bash -n`, and a full run against a local shim harness with fake secrets in `.env` (all ten sections produced, real `psql`/`redis-cli` reached the local `cbi-local` Postgres and Redis, and a grep of the output for every fake secret returned nothing). Not run: the script has not run on the production host; `docker compose logs --since` and the production container names are exercised only by the shim's canned output.

- Added the help-centre article «اتصال جلسه‌نگار به سازمان و سوییچ ارسال» (`jalase-org-connection`) through migration `0179_jalase_org_tab_help` (one head after `0178_messenger_bot_disable_help`). The app's settings gained an «اتصال به سازمان» tab with three connection states and a send switch, each with its own privacy consequence, so the article covers the three states, how to connect with a QR / config file / pairing code, what the switch does to the backlog, what happens when a personal sign-in follows an organization-only device (the people list is re-keyed, the server copy stays), and how to disconnect. No error code: the states reuse the existing pairing endpoint. Test: `tests/test_jalase_org_tab_help.py` (4, asserting the head, one insert with no `;`, the article removed again on downgrade, and the prose covering the states and switch); ruff and ruff format clean. Not applied to a database or deployed.

- Fixed `GET /v1/jalase-negar/subscription`, `cancel`, `resume` and plan-change sending a perpetual plan's year-9999 sentinel `period_end` to the app, which then threw `DateException: Gregorian date is out of computable range` while rendering the account screen for a freshly signed-in person (the whole hub came up red until the next sign-in). A new `_renewable_end()` in `routers/jalase_negar_app.py` returns `None` for `period_end` at or past `commerce.PERMANENT_YEAR` and is used by the subscription view, the cancel/resume replies, `next_plan.effective_at` and the plan-change reply; the subscription view also carries `perpetual: true` so the app does not read a null end as "no plan", and `_plan_view` (the `/me` plan) now reuses the shared `PERMANENT_YEAR` constant instead of its own `>= 9999` test. The free plan's row keeps its sentinel, so nothing about expiry changed. Test: `tests/test_jalase_app_flow_postgres.py::test_the_free_plan_reports_no_end_date` checks the free plan's view and `/me` both omit the date while the stored row is still year 9999 (15 pass in that file and 36 in `test_jalase_accounts_postgres.py`, `test_jalase_billing_postgres.py` and `test_jalase_store_billing.py`, all against a migrated scratch database); ruff and mypy pass. No new error code or help article: no failure mode was added, a bad value stopped reaching the client. Not deployed.
- Fixed the Postgres image build failing with `E: Unable to locate package postgresql-server-dev-16`: the pgvector base image hard-codes PGDG to `apt.postgresql.org`, which the Debian mirror rewrite never touches and which is unreachable from Iran, so the AGE build had no server headers to compile against. `deploy/apt-debian-mirrors.sh` now takes `APT_EXTRA_SOURCES` (apt sources files to rewrite) with `APT_EXTRA_MIRRORS` (hosts to rewrite them to, one per `APT_DEBIAN_MIRRORS` entry, tried in the same order) and `APT_EXTRA_ORIGIN` (name for its log line); the extras are put back before each attempt and after a failure, and an https extra falls back to http in an image without a CA bundle like the Debian mirror does. `Dockerfile.postgres` and `Dockerfile.postgres.local` point PGDG at `mirrors.aliyun.com/postgresql/repos/apt` (verified to serve `postgresql-server-dev-16`) first and `apt.postgresql.org` second. Tests: `scripts/tests/apt-debian-mirrors.test.sh` (7 cases, stub `apt-get`: plain, extra rewrite, no-CA http fallback, per-entry fallback, a short list refused with exit 2, extras restored on total failure, missing file skipped). A real build of `Dockerfile.postgres` against the cached pgvector base succeeded end to end (`PGDG mirror in use: http://mirrors.aliyun.com/postgresql/repos/apt`, AGE 1.6.0 built and installed: `age.so` and `age.control` present, `postgresql-server-dev-16` purged afterwards). The pinned base-image digest itself could not be pulled here (Docker Hub answers 403), so the build used the local `pg16` tag. Not deployed. No API, error code or help article change.

- Fixed the client sidebar highlighting «صورت‌جلسات عمومی» on every Jalase-Negar category page, and the page header always reading «جلسات». Three separate causes, all in `web/client`. First, `NavLink`'s `isActive` matches on `pathname` only (React Router 7 ignores the query), so every `/meetings?output_type=…` item was "active" and the first one painted itself; the new `lib/panelNav.mjs` picks **one** active target per menu from path and query together and each item compares its own `to` against it. Typed items (`to` carries a query) match when their parameters are a subset of the current URL, so the order of the query and view-only parameters (`page`, `page_size`, `tab` — written into the URL by `useTablePageSize`) do not move the highlight, while a real filter (`?q=`, `?status=`) or a category that no longer exists leaves the general list unmarked. Second, the highlight pill was measured in an effect keyed on `location.pathname`, and the category items themselves arrive from `/v1/jalase/org-menu` after the first render, so the pill stayed on whichever item was active at page load: it is now keyed on the resolved target. Third, `Meetings.tsx` hard-coded `title="جلسات"`; it now names the open category from the menu's `title_fa`, the mobile header does the same, and the page gained a «دسته» filter whose select moves to that category's URL. The menu list moved out of `Sidebar` into `lib/jalaseMenu.ts` (tenant-keyed cache shared by the sidebar and the page) because the two are not in the same subtree, and `JalaseNegarMenuSettings` invalidates it after an admin hides a category. Tests: `tests/panelNav.test.mjs` (6) and `tests/sidebarActiveItem.test.mjs` (5, one pinning the pill's dependencies); `tsc --noEmit` clean. Verified in a browser harness rendering the real `Layout` at 1120px with a stubbed menu: clicking the four items in turn moves both `aria-current` and the pill to `186 / 228 / 270 / 186`, one active item every time. Not verified against a live API (the harness stubs `/v1/jalase/org-menu`), and the client unit suite keeps its three pre-existing `image-assets`/`tablePagination` failures.

- Turned «ارسال به پیام‌رسان» in the scheduled-report form from a `<details>` accordion into a switch row. The disclosure summary (a chevron plus «خاموش»/«N مقصد») made the block look like a collapsible text section and gave no obvious way to turn delivery off; the row now carries the same `ToggleSwitch` as the rest of the panel, the status sits under the label (`خاموش` / `هیچ مقصدی انتخاب نشده` / `N مقصد`), and the picker opens under it when the switch is on. Switching it off clears `channels` (the persisted state that makes a delivery active) while keeping the chosen `formats` for the next time it is switched on, so an off report cannot keep sending in the background. The body, handlers and copy are unchanged. Also dropped the `demo-field` class from the wrapper: like `panel-card` on the messenger page it was never defined in `index.css`. Verified in the signed-in client: the dialog's accessibility tree exposes one `switch` named «ارسال به پیام‌رسان», off shows the closed row, on expands the recipient/format pickers and updates the status; `tsc --noEmit` and `vite build` pass.

- Rebuilt the `/messenger-bots` page on the panel's own primitives. Every tab body used `panel-card`, a class that does not exist in `index.css`, so the three sections rendered as bare text on the canvas with the fields floating against the background; they are now `<section className="card">` with the standard dotted `<h2>` band (`افزودن ربات`, `رباتهای متصل`, `ساخت کد اتصال`, `گفتگوهای متصل`), a `section-hint` under the title, `label`/`input`/`field-hint`/`form-actions` for the form, and `badge badge-success|warning|neutral` for the bot/webhook status instead of hand-rolled emerald/amber pills. The three tab buttons now stretch across the row like the four-tab rows on `/setup` and `/account-settings` (new `.panel-tabs-fill` modifier next to `.panel-tabs`: same `10rem` basis and scroll-at-narrow, no `15rem` cap, so a three-tab row no longer ends halfway across the page). The success notice uses `form-success`, `btn` is the primary button (there is no `.btn-primary`), `btn-danger` replaces `btn btn-ghost text-rose-600`, and the pairing-code box paints with `--color-primary`/`--color-selected` instead of `brand/30`. No behaviour changed: same handlers, same tab order, same copy. Verified in the signed-in client at 1512px: the three tabs measure 307px each and fill the 937px track, and all four tab bodies render as bordered cards with the heading band; `tsc --noEmit` and `vite build` pass. Not verified at mobile width in the browser (the modifier keeps the same scroll behaviour as the other tab rows).

- Removed the panel's content padding from the public marketing pages (`/about`, `/contact`, `/solutions`, `/terms`, `/privacy`, `/cancellation`) when the user is signed in. Those routes live inside `Layout`, so the panel's `<main>` added `px-4 py-5 sm:px-6 sm:py-7 lg:px-8 lg:py-8` around a page that already brings its own frame and gutters (`PublicPageFrame` + `.site-container`), and the billing/module-update banners were rendered above the marketing hero. The new `isPublicMarketingPath()` in `lib/panelAccess.ts` makes the wrapper use `w-full` with no padding and drop both banners for those routes, while the panel sidebar, mobile header and the in-panel `/help` knowledge center keep their current chrome. Tests: a new `panelAccess` case pins the matched paths and the near-misses (`/help`, `/contact-us`, `/setup`); `tsc --noEmit` passes and `tests/panelAccess.test.mjs` is 7/7. The client unit suite still has the three pre-existing `image-assets`/`tablePagination` failures. Verified in the signed-in client at 1512px: `<main>` is `w-full` with `0px` padding on all four sides on all six routes (`/about`, `/contact`, `/solutions`, `/terms`, `/privacy`, `/cancellation`), and the sidebar stays where it was.

- Stopped the public pages from stretching to the viewport height. `.public-site { min-height: 100vh }` with `.page-main { flex: 1 }` and `.site-footer { margin-top: auto }` pinned the footer to the bottom of the screen and turned every pixel of leftover height into a blank band under the last section — on `/terms` at 1512×1300 that was a 274px cream gap between the hero and the green contact band, which is what «فاصلههای اضافه» looks like once the panel padding is gone. `.public-site:has(.page-main) { min-height: 0 }` in `PublicPages.css` keeps the stretch for frames that have no `.page-main` (the auth/simple shells) and lets about, contact, solutions, legal and the framed help page end with their content. Verified by measuring a 1512×1300 same-origin frame: `.page-main` bottom and `.site-footer` top now coincide (`gap: 0`) on `/terms`, `/about` and `/contact`; `tsc -b && vite build` passes.

- Merged the setup, phone-server and module-changelog pages into one tabbed page at `/setup` and added the API docs as a fourth tab: `pages/Setup.tsx` owns the tab row (the same `.panel-tabs` pattern as account settings), the old pages render embedded, and `/install`, `/freepbx-servers`, `/module-changelog` and `/api-docs` now redirect to `/setup?tab=…` so every existing link and bookmark still lands on the right tab (the redirect keeps `product=issabel-recuploader`). Each tab keeps its own permission because the four sections are still separate in `panel_access.py`: `panelAccess.ts` maps `setup`/`servers`/`releases`/`docs` through a new `SETUP_TABS` table, the page shows only the tabs the session may open, an unknown or forbidden deep link falls back to the first permitted tab, and `panelHome` now points at `/setup` — an operator whose only grant is `api_docs` still reaches the docs (the sidebar item is labelled «مستندات API» in that case). The setup tab was rebuilt rather than copied: the three static config samples (FreePBX JSON, `extensions.conf` dialplan, agent TOML) are gone because `ApiKeyManager` generates and downloads the real files per key, the dead «بارگذاری مجدد وضعیت حساب» button is gone, the seven-step prose list and the error/retry table became two collapsed `<details>` under «راهنمای تکمیلی», and the page now leads with a three-step quick start plus the agent test while the installation form stays only for org admins (installation requests are `OrgAdminDep`; the old unconditional fetch logged a 403 in the console for supervisors and viewers). The form also stopped being free text where the API has fixed values: kind, PBX type and connection method are selects, and the request history table gained داخلی and تاریخ ثبت. Styling: new `.setup-step*` and `.setup-details` rules use the theme tokens (`--line`, `--color-selected`, `--ink`), the release card and severity dot in `ReleaseTimeline` now paint `bg-canvas`/`ring-canvas` instead of `bg-white`/`ring-white` so the timeline is not a white card in dark mode, and the guide tour, module-update banner and SEO private-path list follow the new route (design wiki 4.17–4.20 rewritten as one tabbed page). Tests: a new `panelAccess` case pins the four-tab permission map and the operator docs-only path (6 pass); `tsc --noEmit` and `npm run build` in `web/client` pass, and the client unit suite is 168/171 with the same three pre-existing `image-assets`/`tablePagination` failures. Not run: the page was not opened in a browser against a live API (this session is logged out), so tab layout in both themes and the release deep-link scroll are ⚠ until a panel check.

- Made the messenger work observable and self-limiting, and gave a failed run a way to say so. Six low-cardinality metrics (`cbi_messenger_delivery_total{platform,format,result}`, `cbi_messenger_delivery_seconds{platform,kind}`, `cbi_messenger_assistant_turns_total{platform,result}`, `cbi_messenger_updates_total{platform,result}`, `cbi_messenger_pending{platform}`, `cbi_messenger_bot_disabled_total{platform}` — never a tenant or a chat id in a label) back four alerts, `MessengerBotAuthFailures`, `MessengerDeliveryBacklog`, `MessengerWebhookSecretFailures` and `MessengerAssistantFailures`, each linking `docs/runbook.md#messenger`, so a backlog is a page and not a silence. A bot the platform has stopped accepting is now switched off on its own: three **consecutive** `messenger_bot_token_invalid` sends disable it, revoke the chats it routed and write a `messenger.bot.disabled` audit row, while a successful send clears the streak — only authentication failures count, because a chat the bot was kicked from or a provider outage says nothing about the token, and disabling a healthy bot would be the worse failure. The counter had to be a column, not process memory: the API and both workers each send, so three failures per process would mean nine before anyone noticed and three before a restart forgot them; `messenger_bots.auth_failures` is the one number all three agree on. `messenger_health.record_send` books an outcome in its own control transaction and swallows its own errors, because a counter is never worth failing a delivery over, and it reuses `ingress.send_reply`, which now returns `(sent, reason)` instead of a bare bool so a rejected reply is booked against the token too. A run that could not produce its report now stages a **failure digest** — one Persian text per resolving destination naming the window, the error code, one action, the destination that no longer exists and the panel link — through the existing `scheduled_report_deliveries` ledger at `format='markdown'` with `destination.kind='digest'`, so it reuses the retry budget and collides with no real delivery row in the dedupe index, and needs no CHECK change. Migration `0178_messenger_bot_disable_help` adds the `auth_failures` column and a Persian article for the auto-disabled state (`messenger-bot-disabled`, symptoms → cause → fix → verify → prevention); the twelve codes themselves and their articles already shipped in `0177`, so this adds no error code. `worker_notify` refreshes the pending gauge at the top of its cron. Tests: `test_messenger_health.py` (5) and `test_messenger_ops_migration.py` (4) are new, and `test_report_delivery.py` grew to 27 with four digest cases, including that a digest is sent as text and not uploaded as a document. Not run: `promtool check rules` (promtool is not installed here — `deploy/prometheus/alerts.yml` was parsed with PyYAML instead: 4 groups, 39 rules), and no messenger API was dialled, since this machine cannot reach any of them.

## 2026-11-29 — AMINAZADI

- Finished the Rubika half of the messenger work: it ships **off** behind `messenger_rubika_enabled = False`, and a retry now reuses the `file_id` an earlier successful upload left on the delivery row. The flag is a structural gate, not a UI hint: `registry.is_enabled(platform)` is read by `build_bot` and `capabilities_for` (which must refuse together, or a caller could hold a capability set for an adapter it cannot build), by `enabled_platforms()`, by both platform listings, and by `ingress.open_chat_by_link` — so a disabled Rubika cannot be registered from a token, cannot receive a webhook, does not appear in any listing, and a delivery row staged while it was on reports `messenger_platform_unsupported` at send time instead of failing somewhere nobody can diagnose. Only Rubika is conditional; the other three are unconditional, because the setting is about one platform's unverified wire facts and a typo in the env var must not take Telegram down. `caches_file_uploads` on the `MessengerBot` protocol is what makes the reuse honest: `RubikaBot` returns `True` and takes `file_id` as a keyword on `send_document`, skipping `requestSendFile` and the bytes with it, while `TelegramBot` returns `False` and drops the parameter — its upload happens *inside* `sendDocument`, so a "cached" id there would be a fiction, and `ingress.deliver_file` and `report_delivery._deliver_one` thread the value through unchanged for both. Tests: `test_messenger_adapters.py` grew to 46, pinning that the flag defaults off and that `build_bot`/`capabilities_for` return `None` with `enabled_platforms()` omitting Rubika while Telegram, Bale and Soroush stay served, that flipping it on restores Rubika in `PLATFORM_ORDER`, that a `send_document(..., file_id=...)` hits `sendFile` **only** (asserted on the recorded request URLs, so a stray upload fails the test), and that only Rubika claims to cache uploads. The four pre-existing adapter tests that build a Rubika bot now take a `rubika_lab` fixture that opts in explicitly, so they test the adapter rather than whatever the environment happens to set. Still ⚠, and unchanged by this work: every Rubika wire fact — the text cap, the `requestSendFile` multipart field and size cap, and how `updateBotEndpoints` carries the secret — is unverified, no upload or send has been dialled against the real service, and flipping the flag before a lab run would ship a guess.

- Added report delivery to messenger chats: `services/report_delivery.py`, `services/report_export.py`, the `deliver_report_message` job on `q:notify`, a per-minute retry sweep, `ReportInput.delivery`, the «ارسال به پیام‌رسان» block in the report form and the deliveries ledger on the report page. Five decisions carry the feature. **A channel names a link id, never a chat id**: `links.link_view` deliberately ships only `chat_id_masked`, so the server resolves platform, chat and title at staging time — which also gives the right revocation semantics, since a revoked link simply produces no destination and the report keeps running. **Staging happens inside the transaction that writes the terminal status** (`generate_scheduled_report` under the run row's lock, and the giving-up branch of `_record_failure`), so a crash cannot separate "the report succeeded" from "nobody was told", and a retryable failure stages nothing — otherwise a report that finally succeeds has already sent three failure notices; `stage_for_run` swallows and logs, because a delivery bug must not turn a finished report into a retried run. **The insert is the claim**: `on_conflict_do_nothing` on `(run_id, platform, chat_id, format)` makes re-staging a no-op and two racing workers cannot both send. **A retry only happens when the platform definitely did not accept the message**: `messenger_send_timeout` is recorded `failed` and never retried, because neither Telegram nor Bale has a client idempotency key; the sweep claims with `FOR UPDATE SKIP LOCKED` so a 120-second upload cannot stall every row behind it. **Rendering is once per `(run, format)`**, cached in object storage under `messenger/{tenant}/{run}/{format}`, because `document_pdf.render` holds a process-wide lock — twenty recipients must not mean twenty renders; `report_export.document_for` is now the one `Document` both the panel's PDF button and the delivery build, so the two cannot drift. Formats: `pdf` (the panel's document), `xlsx` (a new RTL sheet in `report_export`, since the existing xlsx renderer renders datasets, not prose) and `markdown` (plain text plus «متن کامل در پنل», never a `.md` attachment a phone cannot open). `send_hour` applies to the failure digest only — honouring it on a success would delay every finished report by up to a day. Tests: `test_report_delivery.py` (21 — the retry policy, the claim, and three renderer cases asserting the xlsx sheet is RTL with the report's table as real cells, the markdown form carries no pipes or heading markers, and a filename contains nothing a platform rejects) and two new cases in `test_scheduled_reports.py` for the config round-trip and the cross-tenant link 422. Gates: ruff, `ruff format --check` and `uv run mypy apps` clean (419 files); full suite 2021 passed, 321 skipped, with the one pre-existing `test_jalase_output_types` error that needs a scratch PostgreSQL DSN; 82 tests in the two modules; `npm run build` (which runs `tsc -b`) in `web/client`; the client unit suite is 167/170 with its three pre-existing `image-assets`/`tablePagination` failures, and `tests/scheduledReportDetail.test.mjs` gained an explicit `useCallback` pass-through so its positional state harness still maps each `useState` to a value. Still ⚠: no report has been sent to a real messenger, the xlsx sheet has not been opened in Excel, and the failure-digest send (`send_on=error`) is staged but not exercised end to end.

- Added the assistant over a messenger bot: the `run_messenger_assistant` job on `q:llm`, `services/messenger/assistant.py`, and the worker half of `ingress` (`open_chat`, `deliver`, `settle`). The webhook's 200 happens before this job runs, so **every path here ends in a settled ledger row and a Persian reply, never a raised exception** — ARQ would retry a raise and the user would receive the same answer twice, because neither Telegram nor Bale offers an idempotency key. **The payload is a hint, not an identity**: `tenant_id`, `user_id`, `bot_id` and `chat_id` were read from the control link when the webhook arrived and are re-read here, so a chat unlinked while the job sat in the queue is answered with nothing, and a forwarded message cannot act as the user it names. The `Principal` is built from the reloaded `User` row only. **Four deltas from the panel's turn, each deliberate**: history is requested with `cross_conversation=False`, since blending the manager's other panel threads would read them aloud in a group; the tool set is `enabled_tools ∩ BOT_TOOLS`, because `enabled_tools` widens to *every* tool when the admin's saved list is empty and `ALWAYS_ENABLED` re-adds `export_data` — both correct for the panel and wrong for a public surface, and `visualize_statistics` is excluded because a chart payload cannot be drawn in a chat; quota is reserved through `assistant_quota.reserve_message` in its own short transaction, making true the promise in its docstring that both transports go through it; and the answer is flattened and split by `chunking.to_parts` against the platform's real cap. Refusals that a user can act on — exhausted quota, inactive subscription, 6/minute rate limit — are Persian text naming a next step, while anything else fails the turn with a generic line rather than being mistaken for one of them. One conversation per `(platform, bot_id, chat_id)` is bound under a per-chat advisory lock, so two messages arriving together cannot create two threads, and it is written to `chat_conversations.messenger_channel` so the panel can badge it. Attachments are exported files read from storage at send time, never a JWT-gated panel link a bot recipient cannot open; `export_data` stays out of `BOT_TOOLS` until that path is proven. Tests: `test_messenger_assistant.py` (11) pins the tool narrowing in both directions, the `cross_conversation=False` call, and each refusal; `test_messenger_assistant_job.py` (4) pins that an unlinked chat is settled `ignored` and never answered and that a failed send settles `failed`. Gates: ruff, `ruff format --check` and `uv run mypy apps` clean (416 files); full suite 1992 passed, 321 skipped, with the same pre-existing `test_jalase_output_types` error needing a scratch PostgreSQL DSN. Still ⚠ unverified: no live platform has received one of these replies, Rubika's `sendFile` path has never run against the real service, and the assistant turn itself was exercised against fakes rather than a real model.

- Added the inbound messenger webhook: `POST /v1/messenger/webhook/{platform}/{bot_key}` (not in the public schema, no auth dependency — the platform is the caller) backed by `services/messenger/ingress.py`, plus control-plane pruning for the dedupe ledger in `maintenance.run_retention`. The route is the only unauthenticated surface in the platform, so every decision in it is about refusal. **Bad secret → 401, everything else → 200**: Telegram and Bale redeliver any non-2xx, so a 404 for an unknown bot or a 4xx for a malformed update would become a retry loop that never ends, and only a rejected secret deserves to be loud (repeated failures make Telegram disable the webhook, which is what should happen during a misconfiguration). **The secret is compared before the body is read**, constant-time, from `X-Telegram-Bot-Api-Secret-Token` where the platform documents one and from `?s=` only for the platforms that cannot send a header — reading the query form for Telegram too would suggest the header is optional, and a bot with no stored secret refuses everything because only our own registration proves the caller. **Dedupe is an insert, not a comparison**: `ON CONFLICT DO NOTHING` on `(platform, bot_key, update_id)`, so a redelivery finds the row and stages nothing, while message text is never the key an edited or forwarded message could defeat. Commands are answered in the request (`/start <code>`, `کد <code>`, `/help`, `/unlink`); only text from a linked chat is staged to `q:llm` as `run_messenger_assistant`, and an unlinked chat gets one Persian line with the `/start` instruction — no tenant session, no tool call. Two ordering rules the tests pin: replies are sent **after** the control transaction commits (a platform call must not hold a row lock, and a failed reply must not roll back a link that was genuinely created), and the tenant mirror is written in its own transaction whose failure is logged and swallowed (the control link is what routes; the mirror is recoverable by pairing again). A group chat is refused a link, since one person per chat is what keeps assistant history isolated, and a platform-default bot is silent until an admin switches its platform on. `maintenance.purge_messenger_updates` drops settled ledger rows after 7 days and keeps `processing` ones regardless of age — a `processing` row is a worker that never finished, and deleting it would let a redelivery run the same turn twice. Tests: `test_messenger_webhook.py` (15) drives `ingress.receive` with fake sessions and the **real** `TelegramBot`, so the wire shape in the fixtures is Telegram's own `Update` rather than a hand-built `InboundUpdate`, and `send_text` is the only stubbed method. Gates: ruff, `ruff format --check` and `uv run mypy apps` clean (415 files); full suite 1977 passed, 321 skipped, with the same pre-existing `test_jalase_output_types` error that needs a scratch PostgreSQL DSN. Nothing here has been dialled against a live platform — this Mac cannot reach any messenger API, so secret-header behaviour on Bale and Soroush, Rubika's `?s=` fallback and a real webhook round-trip stay ⚠ until a lab run.

- Fixed the panel painting its own content for a moment before the brand loading overlay appeared. After a successful login (and on logout) `SiteScripts` saw the site-script scope change from `public` to `customer` and called `window.location.reload()`, so the freshly rendered dashboard was shown for a frame and then the next document started over at the boot splash; the reload only fired once the previous manifest had finished loading, which is why it looked intermittent rather than constant. The component now swaps the tags in place: the new `dropForeignSiteScripts` removes the `script[data-site-script-scope]` tags of the other scope and the manifest of the new scope is appended once, guarded by a `runId`/`appliedScope` pair so React StrictMode's effect replay still applies it exactly once and a switch that lands mid-load cannot append twice. Measured in Chrome against the production build with a mock `/v1` API: before the fix a login produced a `reload` navigation and a second splash (the panel was visible at 6.6s and the overlay returned at 6.7s); after it, one `navigate` entry, no overlay after login and exactly one `customer` tag in the DOM. `tests/siteScripts.test.mjs` covers the removal and now fails if the component calls `location.reload` again (5 pass). `tsc --noEmit` and `npm run build` pass in `web/client`; the three pre-existing `image-assets`/`tablePagination` test failures are unchanged.

- Fixed the Jalali date picker in dark mode: the trigger and the calendar panel carried a hard-coded light cream (`#F2F0EF`) with dark-green text (`#4B6E48`, `#898989`), so opening the picker dropped a bright card into a dark panel. The shared `JalaliDatePicker` now paints with the theme tokens — `bg-canvas` for the trigger, panel, header, time row and dismiss button, `text-primary-dark` for the month title, day numbers and labels, `text-neutral-400` for weekday headers and muted copy, `bg-brand-500`/`text-canvas` for the selected day and the تأیید button, `border-brand-500` for today and `outline-brand-500` for focus rings — all of which flip through `theme-vars.css` in light, dark and system modes. One trap worth recording: a bare `bg-primary`/`text-primary` is not a valid class in this Tailwind config (only `brand`, `primary-dark` and `primary-light` are top-level colors; `primary` exists only inside the `brand` scale), so the accent uses `brand-500` — the first attempt used `bg-primary` and silently rendered transparent buttons, which the computed-style check in Chrome caught. `tests/jalaliDatePickerTheme.test.mjs` (3 pass) rejects the hard-coded light hex and the invalid class, and pins `data-date-picker-panel`. `tsc --noEmit` passes in `web/client` and `web/admin`, `npm run build` passes in `web/client`, and the client unit suite is 163/166 with the same three pre-existing `image-assets`/`tablePagination` failures. Both themes were checked in Chrome against the client's dev stylesheet with the picker markup (light keeps the cream card with green text, dark renders `#1a1917` with light-green text and green selection), not inside the authenticated panel because this session is logged out.

- Fixed the same dark-mode breakage in every dropdown menu: the page-size menu (`PageSizeSelect`), the filters menu (`FilterBar`), `SearchSelect` and `OverflowMenu` painted `bg-[#F2F0EF]`/`bg-[#B2AC88]` panels with `text-slate-700` items and `hover:bg-white` highlights, so in dark mode a cream card with unreadable-on-highlight text dropped over the page. They now use `bg-canvas`, `text-ink-soft`, `border-[color:var(--line)]` and `bg-selected` for hover plus the active row, `bg-brand-500`/`text-canvas` for the filter-count badge, `bg-brand-500` and `bg-[var(--color-accent)]` for the filter switch tracks, and `text-neutral-400` for secondary copy. `SearchSelect`'s active row was `bg-slate-100` (light text on a near-white row in dark) and is now `bg-selected`. `accent` is not a top-level Tailwind color either — it is only exposed as the `amber`/`yellow`/`orange` scales — so the unchecked switch track uses `bg-[var(--color-accent)]`. `tests/menuTheme.test.mjs` (4 pass) rejects the hard-coded light hex, `text-slate-700` and any non-themed menu surface across the four components; `tsc --noEmit` and `npm run build` still pass and the client suite is 167/170 with the same three pre-existing failures. Dark and light were re-checked in Chrome with the real compiled utilities (dark: `#1a1917` panel, `#b9b6ae` items, `#223027` active row; light: cream panel, `#e7ecdd` active row).

- Added the tenant-facing side of the messenger bots: `routers/messenger.py` (`/v1/messenger`, org-admin only) with bot registration, webhook setup, pairing codes, linked chats, unlinking and a test send, plus `services/messenger/{bots,links}.py` underneath and the `/messenger-bots` page in the client panel. Three rules are what the code is actually built around. **A token is proven before it is stored**: `register` calls `getMe` first and refuses an identity with no `external_id`, because that id is what every later webhook is keyed on, so a rejected token leaves no row that would make the panel claim a working bot. **A pairing code is redeemed exactly once**: a conditional `UPDATE … SET used_at=now() WHERE code_hash=… AND used_at IS NULL AND expires_at>now()` returning the row, so two webhook workers cannot both win; the code is stored only as `sha256` (salting with the existing `API_KEY_PEPPER`), is 8 characters from an alphabet without `0OI1`, is normalized so `/start ab-cd 12` still redeems, and is **burned even when tried on the wrong platform**, because a code used on Bale is not left live for Telegram. **A test send can only reach a linked chat**, which is why there are two routes: the panel's view of a link deliberately omits `chat_id` and ships only a masked tail, so the visible «ارسال آزمایشی» button calls `POST /links/{id}/test` and the server reads the destination from the link row — the constraint is structural rather than a comparison an endpoint could forget. `/test` remains for API callers that do hold a chat id and still checks the link. A tenant can no longer claim (or an admin promote) a bot belonging to someone else, including the platform default. The admin side has `MessengerDefaultBots.tsx` at `/messenger-default-bots`: one card per platform with a write-only token field, a `configured`/webhook badge and an independent enable toggle, since "enabled with no bot" and "disabled with a live bot" are both real states. Codes `messenger_bot_token_invalid`, `messenger_not_linked`, `messenger_pairing_invalid`, `messenger_chat_unreachable`, `messenger_file_too_large`, `messenger_rate_limited`, `messenger_provider_unreachable`, `messenger_send_timeout`, `messenger_send_failed`, `messenger_update_invalid`, `messenger_webhook_secret_invalid` and `messenger_platform_unsupported` are registered with the Persian article `0177_messenger_bots_help.py` (the timeout explained as *unknown*, not failed, so nobody retries into a duplicate). Tests: `test_messenger_pairing.py` (15) and `test_messenger_default_bots.py` (8) cover the refusals and ordering, and `test_messenger_help_content.py` (10) fails if a new `messenger_*` code ships undocumented. ruff, `ruff format --check` and `uv run mypy apps` clean (414 files); `npm run build` (which runs `tsc -b`) passes in `web/client` and `web/admin`. `test_panel_access.py` also caught that the new routes were unmapped in `panel_access.request_sections`, which would have refused `/v1/messenger` for every non-super-admin even though the handlers allow any org admin; `/v1/messenger` now maps to the `integrations` section, matching the other connection settings. The client unit suite still has its pre-existing `image-assets` and `tablePagination` failures, unchanged by this work. Nothing has been dialled against a live bot — this Mac cannot reach any of these APIs, so `getMe`, webhook registration and a real send stay ⚠ until a lab run.

- Fixed the Account Settings → Data tab in dark mode: `.org-data-card` read `var(--surface, #f2f0ef)` and `--surface` was never defined, so the backup, restore and danger cards stayed light-cream while the inputs inside them were themed dark, and muted copy (`#526052`), headings (`#4b6e48`), storage boxes (`#e7ecdd`/`#345331`), run status chips, the plain-FTP warning and focus rings were hard-coded light colors. `organization-data.css` now paints the cards with `var(--color-canvas)` and uses `--ink-soft`, `--color-primary`, `--color-primary-dark`, `--color-selected`, the badge success/danger/warning tokens and `--color-primary-rgb` throughout; light mode looks the same apart from slightly darker muted text. `tests/organizationDataTheme.test.mjs` (3 pass) rejects any hard-coded hex and pins the themed properties; `tsc --noEmit` and the 8 assistant/data tests pass. Both themes were checked in Chrome against the real stylesheet and representative markup; the authenticated panel itself was not opened because the browser session is logged out.

- Fixed the table pager (page-size select and pager arrows) sitting on the card frame: a table inside a card's `.overflow-x-auto` wrapper was shifting instead of widening (the global `max-width: 100%` cancelled its negative inline margins), so the page-size select touched the card border; the wrapper now gets an explicit `calc(100% + 2rem)` width, the pager keeps a 1rem inline inset with vertical breathing room, and a trailing wrapper that also holds a pager no longer loses the card's bottom padding. Applied to both `web/client` and `web/admin`; `npm run build` passes in both and the layout was checked in Chrome on a stand-in card.

- Made the help center fill the container it is rendered in and gave its loading states real skeletons. On the public site, `/help`, `/help/:slug` and `/help/errors/:code` now use the whole `.site-container` width instead of a 1120px cap; inside the authenticated panel the same routes drop the public 1180px width and padding and fill the layout content area like every other panel page. `Help.tsx` gained `HelpCategoriesSkeleton`, `ArticleCardSkeleton`, `HelpListSkeleton` (12 cards, matching the page size) and `HelpArticleSkeleton` (title, date, error-code chips and prose lines, with no cover because no current article has a thumbnail), wired into the categories, list, article and error-detail loading branches. Error-code chips were unreadable in dark mode because `.help-code` hard-coded `#f1f5f9`; it now uses `var(--color-selected)` and `var(--color-primary-dark)`, so the dark chip is `#223027` on light-green text with ~10:1 contrast. `npx tsc --noEmit` and `npm run build` pass in `web/client`; the public home, article and error pages were checked in Chrome in both themes (skeletons forced by delaying the help API), while the authenticated panel could not be opened because the browser session is logged out. The unit suite still has its three unrelated pre-existing failures in `image-assets.test.mjs` and `tablePagination.test.mjs`.

- Reworked both corner assistant launchers (`QuickAssistantWidget` and `PublicAssistantWidget`) onto one `AssistantCornerTrigger`: after 5.2s without interaction the robot lies down (`rotate(90deg)` on an inner wrapper) and slides most of its body behind the bottom-left edge (`translate(-60%, 6%) scale(.94)`), leaving its head and antenna out. Pointer enter or keyboard focus first slides it out horizontally and only then stands it upright — a 90° elbow — with a brand-green halo and a small «هوشیار» tag that fades in once it is upright; leaving lies it down and then slides it back in after 2.4s, and a 13s keyframe cycle makes it lean out twice while idle. While hidden it also lifts its head upright for 2.2s every 14s, like a cat checking around the wall, then lies back down (skipped on touch and with reduced motion). Opening the panel still fades the launcher (`opacity: 0`, `tabIndex: -1`, `aria-expanded`), and `aria-haspopup="dialog"` stays set. `index.css` forces `border-radius: 0 !important` and strips box-shadows globally, so the halo is a `clip-path: circle(50%)` gradient and the tag is square to match the panel. Touch screens (`hover: none`) keep the robot upright and almost fully on screen, and `prefers-reduced-motion` cuts transitions to 1ms and stops the idle lean. Tests: `tests/assistantCornerPeek.test.mjs` (5 pass) and `tsc --noEmit` clean; the full client suite is 154/157 with the 3 pre-existing image-asset and tablePagination failures untouched. Verified in Chrome at `127.0.0.1:5173` in light and dark at desktop width and in a 390px touch emulation; the authenticated panel itself was not opened.

- Removed the dotted texture behind the panel sidebars in both `web/client` and `web/admin` (the rails now use only their brand gradient), and made every remaining dot pattern fade in dark mode: the new `--pattern-opacity` token in `shared/styles/theme-vars.css` is `1` in light and `0.45` in both dark blocks, and the panel, card, hero, stat-card, public-site, auth and demo backgrounds scale their dot alpha with it. The هوشیار conversation sidebar (`.assistant-sidebar`) now sits on a flat `--color-canvas` with neither dots nor the bottom green gradient. Light-mode appearance is otherwise unchanged. `npm run build` passes in `web/client` and `web/admin`; the dark result was checked only by computed style in Chrome, not in the authenticated panels.

- Extracted the transport-independent half of the assistant into `services/assistant_core.py` so a messenger bot can share it without duplicating prompts: the four prompt constants moved **verbatim** (the training prompt's `<memory_drafts>` block is parsed by `_persist_training_drafts`, so rewording it would silently stop draft creation), plus `enabled_tools`, `system_prompt`, `chat_history`, `conversation`, `execute_plan`, `execute_planned_tool`, `planned_tool_batches` and `run_tool_batch`. `routers/assistant.py` keeps thin delegations on every name the tests patch, and `_run_tool_batch` stays local on purpose — both it and `_execute_planned_tool` are patched by `test_assistant_title_jobs`, so delegating would bypass the second patch. The SSE loop is untouched: it needs a materially different shape and merging the two would have been the more expensive mistake. Pure refactor otherwise, with two exceptions. The first is a **new `cross_conversation` flag on `chat_history`**, defaulting to `True` so the panel's continuity behaviour is unchanged; a messenger bot will pass `False`, because the blended read pulls a user's *other* conversations into the prompt and in a group chat that would quote what the same person asked privately in the panel. `tests/test_assistant_history_scope.py` covers both settings, the rejected ownership case (asserting no message is read before the `not_found`), and the tool-batch grouping rules (5 pass). The second is a **regression this refactor introduced and the new test caught**: when the lateral subquery became a helper, the call site left the original `select_from` chain on its return value, and a `Lateral` has no `select_from` — every panel turn with blended history would have raised `AttributeError`. The query is rebuilt in its original shape and, being built once now, emits one subquery instead of two. `run_turn` and the quota move to inside it are deliberately **not** part of this change: they arrive in the phase that gives `run_turn` its first real caller. Gates: ruff, `ruff format --check` and `uv run mypy apps` clean (410 files); full suite 1929 passed, 321 skipped, with the one pre-existing `test_jalase_output_types` error that needs a scratch PostgreSQL DSN. Not deployed.

- Added the messenger adapter layer and the text chunker. `services/messenger/` now has a `MessengerBot` protocol, one `TelegramBot` class serving Telegram, Bale and Soroush Plus (they share the Bot API envelope; only the base URL differs, supplied by `registry.py` as a fixed constant, so no tenant-supplied host exists and the SSRF class is removed rather than validated around), and a native `RubikaBot` using `requestSendFile` → upload → `sendFile` with its own envelope. Eitaa ships no adapter at all — it has no inbound API — though its value stays in the DB constraint and the Pydantic literal so re-adding it later needs no migration. Two deliberate safety properties: a read timeout is reported as `messenger_send_timeout` and marked **not retryable**, because neither API has a client idempotency key and a retry after an unknown outcome can deliver a report twice; and every adapter `detail` is a fixed sentence, never a provider body, since a body can echo the request URL and therefore the bot token. `chunking.to_parts` renders markdown with `markdown-it-py` (tables enabled, images dropped, links flattened for Rubika), then splits paragraph → line → sentence → hard cut, never inside a word or a URL and never trailing on a ZWNJ, adding a `(۱/۳)` marker only when the text actually splits and never letting that marker push a part past the cap. Writing the tests found three real defects that reading had not: `get_me` was reading `message_id` (a `sendMessage` field), so every bot registration would have stored an empty `external_id` even though the webhook path is keyed on it; Rubika was putting a numeric `sender_id` into `username` as if it were a handle; and `_classify` carried an unreachable `accepted_error_codes` map. Tests: `test_messenger_adapters.py` (42, replaying documented JSON through `httpx.MockTransport` and patching `client_for` rather than the database) and `test_messenger_chunking.py` (25, asserting invariants such as every source token surviving in order rather than exact strings). No route, no DB and no UI are wired to this yet, and nothing has been dialled against a live bot — this Mac cannot reach any of these APIs, so every wire fact marked ⚠ in the module docstrings stays ⚠ until a lab run.

- Removed the "ظاهر برنامه" theme card from the client panel's profile page (`web/client/src/pages/Profile.tsx`), together with its now-unused `ThemeSwitch` import; the three-way روشن/تاریک/سیستم switch is still reachable from the layout's theme control, and admin's Settings page keeps its own card. `tsc --noEmit` in `web/client` passes; no test referenced the removed card.

- Reworked the client panel's tab strips so they are one horizontal scroll track at every breakpoint instead of a grid that squeezed, wrapped or clipped: `.panel-tabs` now uses a flex row with fixed-basis cards, scroll snap and a visible thin scrollbar (the old `xl` grid override and `.panel-tabs-scroll` opt-in are gone), accounts-settings cards gained a brand-green start edge plus hover/focus states, and the active card uses a plain selected surface without the dotted texture or the index badge. Labels and descriptions wrap to at most two lines, and `AccountSettings` scrolls the active tab into view when a deep link opens on a hidden tab. The task queue tabs, solid `DocumentTabs`, quiet sub-tabs and assistant context tabs now scroll instead of overflowing. `tsc --noEmit` and the tab/settings tests pass (10); verified visually with a throwaway static fixture at wide and 420px widths (not opened in the authenticated panel).

- Added a per-route SOCKS5 proxy for the messenger platforms: Telegram usually needs a proxy from Iran while Bale/Rubika/Soroush share a separate `iran` route, and a single global proxy would break whichever side it is the wrong way round for. `socks5://` is the default (the proxy resolves the name, which is what a censored egress needs); the password is Fernet-sealed and never returned — the admin API exposes `has_password` and a host:port `hint` only. `POST /v1/admin/messenger/proxy/{route}/test` dials the platform's own host through the route and distinguishes "host answered" (route good, any HTTP status) from "proxy refused" from "timeout", because each needs a different fix. New codes `messenger_proxy_invalid` (422) and `messenger_proxy_unreachable` (502); neither is retried. `tests/test_messenger_proxy.py` and `tests/test_admin_messenger_proxy.py` cover URL building, credential masking, validation, the route/platform mismatch and both probe outcomes (30 pass); ruff, `ruff format` and mypy (402 files) pass, `npm run build` in `web/admin` passes. The admin page is at `/messenger-settings`. No adapter ships yet, so nothing dials through this proxy; the live probe itself was not run against a real proxy from this Mac.

- Started the messenger feature with its schema (`0175_messenger_tables`): seven tables — four control-plane (`messenger_bots`, `messenger_links`, `messenger_pair_codes`, `messenger_updates`) because an inbound webhook resolves the tenant before any tenant session exists, and three tenant-plane with row-level security (`messenger_bot_registrations`, `messenger_chat_links`, `scheduled_report_deliveries`). `scheduled_report_deliveries` carries `UNIQUE (run_id, platform, chat_id, format)` so the insert itself is the send-once claim, and `scheduled_reports` gains a `delivery` jsonb column. `platform` accepts all five values including `eitaa` so re-adding it later needs no migration, while no adapter, route or UI option exists for it. `alembic heads` reports the single head `0175_messenger_tables`; ruff, mypy (402 files) and 1849 tests pass. Not deployed, and the upgrade/downgrade was not run against the lab database.

- Moved the client panel's billing banner icon to the top of the banner: `.billing-banner__icon` is now `align-self: flex-start` with a 2px optical offset, so the warning triangle sits next to the first message instead of floating beside the middle line when the banner stacks two or three messages; the action link stays vertically centred. Verified in the running client at `127.0.0.1:5173` with a three-message banner. CSS only, no test change. Not deployed.

- Counted recording-hook drift: every module doctor report now increments `cbi_module_patch_drift_total{check,status}` when the `core_patch` or `mixmon_globals` check is `warn`/`fail`, so an installation that silently lost the stereo hook is visible without opening each report. `test_patch_drift_metric.py` covers the two hook checks and ignores unrelated failures (18 pass with the diagnostics suite); ruff and mypy pass. Not deployed.

- Exposed two domain signals from plan item 32: `cbi_upload_latency_seconds` (histogram labelled `accepted`, `replay`, `storage_error`, `metadata_error`, measured from ingest start so the upload SLO is visible without per-route timers) and `cbi_queue_blocked_total` (outbox deliveries that could not reach Redis, labelled by queue, so a broker outage is distinct from slow workers). `test_metric_labels.py` and `test_queue_blocked_metric.py` cover the labels and both enqueue outcomes (4 pass); `test_durable_pipeline.py` and `test_pipeline_retry.py` still pass; ruff and mypy pass. Not deployed.

- Allowed provider hosts that do not resolve yet: saving a VoiceSanj/ASR/embedding/9Router URL no longer fails when split-horizon DNS only answers from the deployment network; names that do resolve are still checked and metadata/link-local answers are still refused. Tests: `test_voicesanj_clients.py` adds the unresolvable-name case (all pass), and the tenant-pricing test now patches the async hasher. Not deployed.

- Finished typing the API and workers: typed the organization-memory, help, calls and assistant-tool routers and services, added `CorrectionStatus`/`CorrectionTrigger`/`CorrectionMode`/`AsrRevisionStatus`/`AsrRevisionTrigger` aliases so ORM strings cast at the response boundary, guarded optional tenant/subscription values, and fixed the `provider_chat` stream parser so a `None` response body is rejected instead of raising `AttributeError`. `uv run mypy apps` is now clean (0 errors, 399 files). Tests: `test_scheduled_reports.py`, `test_calls_listing.py`, `test_commerce_math.py`, `test_assistant_tool_discovery.py`, `test_llm_chain.py` and the help-content suites pass (125).

- Typed the assistant socket handlers and told mypy that python-socketio has no stubs: `socketio.*`/`engineio.*` are now in the missing-import overrides, the untyped decorators are allowed only in `assistant_socket`, session values are converted with `UUID(str(...))`, the Redis client call is annotated, and the ephemeral payload is built with `model_validate` so attachments are checked; `test_assistant_socket_lifecycle.py` and `test_assistant_message_branches.py` pass (16).

- Typed the scheduled-report surface: helpers and handlers declare `AsyncSession`/`Principal` and their return types, `principal.tenant_id` goes through `_tenant_id()` so a detached account fails with `forbidden` instead of passing `None` into a query, a missing tenant raises `not_found` via `_tenant_or_404`, and queue payloads no longer format an optional schedule; mypy is clean on both files and `test_scheduled_reports.py` passes (53).

- Verified the Bifrost adapter against a live gateway: the image was pulled from `ghcr.io` (Docker Hub still answers 403 here), started on port 8080, and every assumption the client makes was checked. `GET /health` returns `{"status":"ok","components":{"db_pings":"ok"}}` with no version field, so the 9Router version gate correctly does not apply; `/api/version` returns `"v2.7.0"` but nothing depends on it; `GET /v1/models` answers `{"data":[],"extra_fields":{…}}` and stays a 200 with an empty catalog when no provider is configured; `/v1/models/stt` rejects the call with `provider is required`, confirming the single-catalog design; a bare model id is rejected with "could not auto resolve a provider", which our `bifrost_model_format` check now catches before the request; and `/v1/audio/transcriptions` (with `response_format=verbose_json`), `/v1/embeddings`, `/v1/responses`, `/v1/decisions` and `/v1/completions` all accept the documented bodies. `/v1/search` and `/v1/messages` answer with the HTML dashboard, not JSON, which is another reason the platform no longer proxies them. Provider-authenticated paths (real segments, `json_object` passthrough) still need a provider key, so those two stay unverified. Not deployed.

- Made the route check walk the whole chain: `POST /v1/admin/route-check` now reports a `steps` list per capability and evaluates every fallback on its own (local engine, unreachable gateway, malformed or missing model), so the panel shows a dead fallback before an outage rather than during it. The analysis loop moved into the testable `_run_chain` helper (durable hand-over, fallback order, no second provider for a rejected request, last error preserved). Tests: `test_route_check.py` (2 new), `test_analysis_chain.py` (5 new); the full suite is 1808 passed with the four known failures and the known Jalase error. Not deployed.

- Cleared the first block of mypy debt without changing behaviour: the ten frozen help-content migrations annotate their data blocks as `list[Any]`, `services.queue` explicitly re-exports `job_serializer`/`job_deserializer` for the workers, `mypy apps` drops from 146 to 119 errors; ruff is clean on the touched files. Not deployed.

- Extended the fallback chains to speech-to-text: ASR now reads the same `<capability>_chain` shape as the text capabilities under the new `asr_chain` key, and the transcribe worker wraps the built engine in `ChainedAsrEngine`, so a call that cannot reach 9Router is retried on Bifrost (or the local AISERVICE model) instead of failing. Each step builds its own runtime in a fresh staff session, so a fallback can cross the local/remote boundary without preloading the other engine, and a recording with no speech (`asr_no_speech`) or a rejected request stops the chain rather than spending a second provider. Chain steps are resolved after the audio-preprocessing config is validated so a broken denoiser still fails fast; the models tab shows the «تبدیل صوت» panel next to the six text capabilities. Tests: `test_asr_chain.py` (6 new, covering primary success, gateway failover, the no-speech stop, an all-steps failure and the attempts trail); the ASR, dual-channel, rollout and chain suites pass (64) apart from the pre-existing `test_batch_stage_reuses_campaign_and_blocks_busy_call`. Not deployed.

- Added fallback chains: each text capability (`analysis`, `assistant`, `correction`, `coach`, `meeting`, `decision`) can now name up to three execution steps, the first being the primary, stored as JSON under `<capability>_chain` in `platform_settings`. `app/services/llm_chain.py` parses and validates the steps, decides when the next one may run, and splits the remaining time across them; the analysis worker resolves one runtime per step, records every failure in the new `jobs.ai_attempts` column (migration `0174_jobs_ai_attempts`) and writes the winning provider/model back to the run, so a 9Router outage no longer fails the call while a healthy Bifrost route exists. Authentication, network, timeout, quota, missing-model and unusable-answer failures move to the next step; a 400/422, a truncated answer (`stop_reason=length`) or an exhausted deadline does not, and a chain whose every step fails ends with `llm_chain_exhausted` naming each attempt. A one-step chain never wraps the original error, so a single misconfigured provider keeps its precise code. `ProviderError` gained `stop_reason` so truncation is distinguishable from an empty answer. The models tab gained a «زنجیرهٔ اجرا و مسیرهای پشتیبان» card with the six capabilities and inline add/remove, and the provider selects stay as the short way to set the primary. Embedding stays single-provider on purpose: vectors from two models are not comparable. Tests: `test_llm_chain.py` (20 new, covering parsing, dedupe, the fallback matrix, budgeting and resuming); the routing, bifrost, knowledge and meeting suites still pass (94). Bifrost itself is still unreachable from this machine (Docker Hub 403), so the chain was exercised with mocked transports and the 9Router/Bifrost clients; not deployed.

- Added Bifrost as a second direct AI gateway next to 9Router. The two clients now share one implementation in `app/services/ai_gateways.py` (`GatewayClient` plus a `GatewayFlavor` record describing health path, default port, catalog shape and whether model ids need a `provider/` prefix), `app/services/ninerouter.py` became a compatibility shim over it, and every `== "ninerouter_direct"` comparison was replaced by `is_direct()`/`direct_client()` across the API, both workers and the knowledge/correction/decision/report paths. Settings gained `bifrost_base_url`, `bifrost_api_key` (encrypted with `PLATFORM_SECRETS_KEY`, masked on read), the two timeouts and a model key per capability, the eight provider literals accept `bifrost_direct`, admin gained `GET/POST /v1/admin/bifrost/models` and `POST /v1/admin/bifrost/test`, and `POST /v1/admin/route-check` now opens one client per direct provider and reports every gateway separately. Responses record the gateway that actually ran (`bifrost_direct`, origin `bifrost`), so the usage ledger and the admin now distinguish 9Router from Bifrost instead of collapsing both into the local engine. Bifrost ids are validated as `provider/model` (`bifrost_model_format`) before any request, its catalog comes from the single `/v1/models` filtered per capability, and its health check uses `/health` without the 9Router version gate. Migration `0173_bifrost_provider_checks` widens the `ai_provider`/`decision_provider`/`embedding_provider` check constraints to accept `bifrost_direct` (downgrade maps those rows back to `aiservice`). The plan's separate `provider_connections` table was deliberately not created: connection settings stay in `platform_settings` so the existing secret encryption and backup path keep working. Tests: `test_bifrost_client.py` (7 new), `test_route_check.py` (updated, 6 pass), `test_config.py` (2 new), `test_staff_rbac.py` and `test_ninerouter_regressions.py` updated; `tsc --noEmit` and `npm run lint` clean. Bifrost was never reachable from this machine (Docker Hub answers 403 through every configured registry mirror), so the adapter is covered only by mocked transport; not deployed.

- Cleared the ruff findings: the remaining nine non-length hits are gone (merged guards in `admin.py` and `aiservice_decision.py`, `dict(...)` over `session.execute(...)` in `commerce.py`, a duplicate `call_type` key in `assistant_tools.py`, `raise ... from None` in `platform.py`, plus two test cleanups), and the 112 long lines were removed by splitting SQL/prompt-adjacent code or, for the eleven frozen migrations, `assistant.py` and `worker_llm/prompts.py`, with a file-level `E501` exemption because those lines are historical SQL and Persian prompt text that must not be reflowed. `ruff check apps tests --select E501,C416,SIM102,B904,C408,F601,F841` is clean; the two `F401` hits left in `admin.py` belong to the in-progress routing work. Targeted tests (assistant tools, exports, commerce, prompts, uploads, events): 94 passed. Not deployed.

- Removed the duplicate "route" axis that made the panel ambiguous: each capability now has exactly one provider choice (`aiservice` or `ninerouter_direct`), the AISERVICE proxy paths (`/v1/ninerouter/*`) are gone from the platform, and `chat_route`/`coach_route`/`meeting_route` survive only as the real execution mode (`durable` queue vs `synchronous` answer) under the new label «نحوهٔ اجرا». `asr_route`, `analysis_route`, `decision_route`, `embedding_route` and the six `ninerouter_*_prompt` fields are deleted, so the ASR switch that pointed at two identical URLs and the disabled "provider" selects are gone too. The UI also stopped sending parameters nobody read. Migration `0172_drop_proxy_routes` backs up every affected `platform_settings` row into `_routing_migration_0172`, flips capabilities that pointed at the proxy to `ninerouter_direct` (creating the provider row when it was missing), merges the proxy prompts into the `ninerouter_direct_*` ones, normalises the execution routes and restores everything in `downgrade()`. New `POST /v1/admin/route-check` reports, per capability, the effective provider and model plus `gateway_unreachable`, `gateway_model_missing` or `ninerouter_model_missing`, and the models tab shows it behind «بررسی مسیرها». While removing the proxy the synchronous chat path stopped requesting `response_format` (it was gated on the proxy prefix), which would have degraded every JSON answer; it now asks unconditionally and retries without it on 400. Tests: `test_route_check.py` (6 new), the 10 related suites (145 pass, the single failure is the pre-existing `test_batch_stage_reuses_campaign_and_blocks_busy_call`), `ruff`/`mypy` with only pre-existing findings, `tsc --noEmit` clean, and the migration exercised against a scratch schema on the local PostgreSQL. Part of the approved provider-routing plan; not deployed.

- Stopped the panel from running AI work on the wrong provider: a direct 9Router route no longer silently downgrades to AISERVICE for VAD-segmented calls, an empty direct model now fails with `ninerouter_model_missing` instead of reusing the local model id, and a direct run only writes the runtime fields of its own capability (the analysis model used to leak into `decision_model`, `embedding_model` and `whisper_model`). Gateway models also stay selectable: `voicesanj.list_models` recognises every gateway tag instead of the literal `9router`, AISERVICE builds picker availability from the cached catalog rather than the execution toggles, and the admin model picker no longer disables unavailable rows (it warns instead). Tests: `test_direct_provider_guards.py` (3 pass) and the updated `test_call_asr_rollout.py` case pin the new behaviour; the 9Router, knowledge, meeting and dual-channel suites pass (71). Pre-existing and not caused here: `test_batch_stage_reuses_campaign_and_blocks_busy_call` fails on `call_retranscription.stage` accessing `tenant_id` on an untyped stub, and repo-wide ruff/mypy keep their existing findings. Part of the approved provider-routing plan; not deployed.

- Counted dead letters: `pipeline.handle_failure` increments the new `cbi_dead_letter_total{kind}` counter whenever a job goes terminal (retries exhausted or non-retryable), so the failure dashboard can alert on work that will never run again without scraping individual rows. Tests: `test_pipeline_retry.py` covers the terminal and retryable paths (29 pass); ruff and mypy pass. Not deployed.

- Carried the API request id on every staged job: `outbox.stage_job` now writes `request_id` into the payload for `llm`, `emotion`, `notify` and `correction` jobs as well as `asr`, and falls back to the call id when the context has none, so a worker log line can be traced back to the request that staged it. Tests: `test_outbox_request_id.py` covers all five kinds and the fallback (6 pass); `test_durable_pipeline.py` still passes; ruff and mypy pass. Not deployed.

- Refreshed per-tenant queue depth with a bounded fan-out: `refresh_queue_depth` now queries tenants concurrently (at most `QUEUE_DEPTH_CONCURRENCY = 8` in flight) instead of one by one, so a fleet with many tenant databases no longer turns each refresh into an O(tenants) string of sequential round trips; the results still fold into the global `oldest_job_seconds` and `provider_tasks` gauges. Tests: `test_queue_depth_refresh.py` checks the fan-out, the semaphore bound, the folded metrics and the empty fleet, and the retention tests still pass on PostgreSQL (5 pass); ruff and mypy pass. Not deployed.

- Stopped buffering large uploads in memory: manual call uploads now stream to a temporary file in 1 MiB chunks (`_spool_upload`) and the ingest path stores it with `put_path`, so a 512 MB upload no longer sits in the API process; contact CSV imports read in chunks and refuse anything above the new `max_contacts_import_bytes` (10 MiB) with `request_too_large` instead of buffering the multipart part. Tests: `test_manual_upload.py` (spooling and the early limit) and the oversized-CSV case in `test_contacts.py` pass (52 in the two files); ruff clean except the pre-existing E501, mypy only the pre-existing Literal errors in `calls.py`. Not deployed.

- Fixed the Jalase-Negar customer page answering 404 in production: `admin_jalase_customers` was never included in `app/main.py`, so both `/v1/admin/jalase/customers` routes existed only in tests. The router is mounted again and `tests/test_jalase_admin_routes.py` now asserts both paths are in the OpenAPI schema. Not deployed.

- Removed tenant ids from the ingest counters: `cbi_ingest_total` now carries only a `result` label and `cbi_credit_rejects_total` carries none, so tenant identifiers no longer multiply time series or appear in dashboards. Test: `test_metric_labels.py` pins the label set; the upload suites pass; ruff and mypy pass. Not deployed.

- Let managers delete and re-analyse archived scheduled reports. The archive table gained row selection and a bulk bar with «تحلیل مجدد» and «حذف» (delete asks for confirmation through a new `deleteConfirm` prop on `BulkActions`), and the report page gained re-run and delete actions. `POST /v1/scheduled-reports/runs/{id}/reanalyze` queues a fresh `manual` run over the source run's window with the report's current criteria and active memory (`create_run` now takes `from_date`), while `DELETE /v1/scheduled-reports/runs/{id}` permanently removes a run. Runs that are still `queued`/`running` are refused with `conflict` so a reserved AI-quota row is never orphaned; both endpoints audit (`scheduled_report.run.reanalyze|delete`). Help article `delete-and-reanalyze-reports` ships from migration `0171_scheduled_report_run_actions`. Tests: `tests/test_scheduled_reports.py` (53 pass, including the new reanalyze/delete/from_date cases and the RBAC matrix), `npm run lint` in `web/client`, ruff and mypy (mypy keeps the file's pre-existing untyped-call findings). Not run against a live worker; not deployed.

- Refused provider endpoints that resolve to the instance metadata or other link-local/reserved ranges: `platform.assert_provider_host_public` resolves the configured VoiceSanj/ASR/embedding/9Router host (off the event loop) when a super admin saves it and rejects link-local, multicast, unspecified and reserved answers, so a name like `metadata.google.internal` can no longer slip past the syntax check; loopback and RFC1918 stay allowed because on-prem installs run the model server beside the API. Tests: three new cases in `test_voicesanj_clients.py` (42 pass); ruff and mypy pass with only pre-existing findings. Not deployed.

- Kept phone numbers and credentials out of diagnostics: `Logger::redact`/`formatContext` now masks Iranian mobile numbers embedded in free text and treats `phone`, `mobile`, `msisdn`, `callerid`, `ani` and `dnis` as number keys; `Recuploader::safeError` also redacts `sk_test_` keys, bearer tokens, auth headers and query secrets before a message reaches the admin page; `processing_events.sanitize_detail` masks mobile numbers before a pipeline event is stored. Tests: `LoggerTest.php` and `PageContractTest.php` pass with the whole module suite on PHP 7.4 and 8.2, `test_processing_events.py` passes (6); ruff and mypy pass. Not run on a FreePBX 15/16/17 install; not deployed.

- Pinned tenant webhook deliveries to the address that was validated: `urlguard.pinned_target` resolves the callback host once, rejects credentials, private/loopback/link-local results, and returns the URL rewritten to that address plus the original `Host` header and TLS SNI. The shared transport connects to the pinned address, so the DNS-rebinding window between the check and the POST is gone; failures are still reported as `ConnectError` without the URL. Tests: `test_urlguard.py` covers pinning, IPv4 preference and credentials, `test_webhook_management.py` asserts the transport dials the address while keeping the virtual host (19 pass). ruff and mypy pass. Not deployed.

- Added a global request-body ceiling: a new pure-ASGI `BodyLimitMiddleware` (`app/body_limit.py`) refuses bodies above `max_json_body_bytes` (8 MiB default) for JSON, form and text requests — from `Content-Length` and, for chunked bodies, while counting the stream — and above `max_request_bytes` (640 MiB default) for multipart and binary uploads, which keep their per-handler limits. A refusal returns 413 `request_too_large`, with a help article from migration `0170_request_too_large_help` (slug `request-too-large`). Tests: `test_body_limit.py` (declared JSON, chunked JSON, multipart under/over the ceiling, text, middleware installation) passes; `test_api_hardening_fixes.py`, `test_manual_upload.py` and `test_module_releases.py` pass (51); ruff and mypy pass (mypy keeps the pre-existing untyped `socketio` import). Migration applied to the review database only. Not deployed.

- Assistant socket messages now pass the same guardrails as the HTTP transport: `send_message` enforces the shared `assistant:{user}` limit (20/min) and reserves an `AssistantUsage` row against the subscription window and token budget before creating the run, so a client cannot bypass the monthly quota by keeping a socket open; ephemeral socket messages already run through `stream_ephemeral_message`, which reserves the same way. Tests: `test_assistant_socket_lifecycle.py` (shared rate-limit bucket, quota reservation before the run) plus `test_assistant_message_branches.py` and `test_api_hardening_fixes.py` pass (32); ruff and mypy pass on the changed files (mypy still reports the file's pre-existing untyped-decorator findings). Not deployed.

- Primary-key lookups in operator coaching, operator scoring and call retranscription now re-check `tenant_id` before using the row, so a wrong-tenant id can never be scored or retranscribed even if RLS is disabled (RLS already filtered these at runtime, which is why no new database test can exercise the branch; `test_operator_coaching.py` and `test_operator_scope.py` pass, 30). ruff and mypy pass. Not deployed.

- The release signing public key and the module/APK release download endpoints now require the `super_admin` staff role instead of any staff role (`ReleaseAdminDep`), matching publish and delete; support staff can still read the release list but no longer pull build artifacts. Test: `test_release_artifacts_require_super_admin` in `test_staff_rbac.py` (8 pass); ruff and mypy pass. Not deployed.

- Module doctor reports are now rate-limited by the stored installation id instead of the sender-supplied `host_uuid`, and only after the host is resolved, so rotating the uuid no longer resets the 12-per-hour bucket. Test: `test_module_diagnostics_limits_by_installation_not_host_uuid` in `test_api_hardening_fixes.py` (16 pass); ruff and mypy pass. Not deployed.

- Release uploads now bound a module zip before reading it: `inspect_zip` refuses a `module.xml` larger than 64 KiB (the tgz path already did) and rejects archives whose uncompressed size exceeds 100x the upload, alongside the existing 1 GiB total cap. Test: `test_inspect_zip_rejects_an_oversized_module_xml` and `test_inspect_zip_rejects_a_compression_bomb` in `test_module_releases.py` (23 pass); ruff passes. Not deployed.

- Capped every public password field at 256 characters (`LoginRequest`, `CustomerLoginRequest`, `TotpDisable`, user create/update and the staff admin password) so an oversized password cannot turn Argon2 into a CPU denial of service; Argon2 hashing and verification now run in the thread pool on the login, signup, staff-login and password-change paths instead of blocking the event loop (`security.hash_password_async` / `verify_password_async`, with `asyncio.to_thread` where a sync helper was already used). Tests: `test_public_login_passwords_are_length_capped` and `test_argon2_hashing_runs_through_the_thread_pool` in `test_api_hardening_fixes.py`; `test_staff_rbac.py` and `test_auth_cookies.py` pass on PostgreSQL (15). ruff and mypy report only pre-existing findings in the touched files. Not deployed.

- Bounded the per-call pipeline history: the nightly retention cron now also purges settled `jobs` (90 days), `processing_events` (90 days), terminal `analysis_steps` (180 days) and `ai_usage_events` (730 days, above the annual plan window so token quota stays fully countable), in bounded batches per tenant; retryable or in-flight jobs and queued steps are never touched. The horizons are settings (`pipeline_job_retention_days`, `processing_event_retention_days`, `analysis_step_retention_days`, `ai_usage_event_retention_days`). Tests: `test_retention_postgres.py` (old settled rows go, retryable/queued/fresh stay, nightly cron wiring) passes on PostgreSQL; `test_webhook_claim_postgres.py` and `test_asyncpg_migrations.py` pass (40); ruff and mypy pass. Not deployed.

- Personal Jalase-Negar accounts can now choose a different plan for the next term without losing days already paid for: `POST /v1/jalase-negar/subscription/change` stores `Subscription.next_plan_version_id` (the monthly renewal sweep already picks it up), `POST /v1/jalase-negar/subscription/change/cancel` forgets it, and `GET /subscription` returns `next_plan {code, name, effective_at}`. The current term, its hours and its price are untouched; there is no proration, and since renewal is manual a user who does not renew still expires. Test: `test_a_plan_change_is_scheduled_for_the_next_term` (scheduled, same-plan `change_conflict`, cancel clears; 14 pass in the flow file); ruff and mypy pass. The app UI for this endpoint is not built yet. Not deployed.

- Made webhook delivery at-most-once per `(webhook, event, call)`: `worker_notify` now inserts the attempt row as an in-flight claim before POSTing, guarded by the partial unique index `uq_webhook_deliveries_inflight` (migration `0169_webhook_inflight_claim`) and a per-delivery advisory lock; the row is filled with the result afterwards, failed or stale claims (older than 5 minutes) are retried, and an accepted delivery is never posted again. Tests: `test_webhook_claim_postgres.py` (one in-flight claim, failure reopens, 2xx blocks, stale takeover) passes on PostgreSQL; `test_webhook_management.py` and `test_asyncpg_migrations.py` pass (45). ruff passes; mypy on the worker reports only the two pre-existing `queue.job_serializer` attribute errors. Migration not applied outside the scratch database; not deployed.

- Deleting a personal account now also purges its extra-credit ledger and provider usage events, so no spend history or token counts survive the deletion; orders and invoices remain for accounting, as before. Test: `test_a_deleted_account_leaves_no_active_key` now seeds a grant, a usage event and a ledger row and asserts all three are gone (13 pass in the flow file); ruff and mypy pass. Not deployed.

- Split monthly plan-credit granting into a control-plane snapshot and a tenant write: `plan_credit.current_plan_term` returns an immutable `PlanTerm` (subscription window, minutes, overage price) and `ensure_term_credit` performs the idempotent grant inside the caller's tenant transaction. Uploads now read the term before opening the tenant transaction, so the control connection is released before the upload write instead of being held across it; meetings use the same two steps. Test: `test_current_plan_term_snapshots_the_live_subscription`; `test_plan_credit.py` and `test_meeting_billing.py` pass on PostgreSQL (21 pass), ruff and mypy pass. The 17 `test_meetings_api.py` failures come from its subscription-less workspaces and reproduce on the base commit. Not deployed.

- Added an append-only extra-credit ledger (`jalase_credit_ledger`, migration `0168_jalase_credit_ledger`, tenant FK cascade): every purchased, gift, invite, refund and spent top-up token is one immutable row with `delta_tokens`, `balance_after`, source and an optional idempotency key, written under a per-tenant advisory lock by `services/jalase_ledger.py`. Purchases, rewards/invites, overflow usage and refunds all record through it, and `GET /v1/jalase-negar/credit/ledger` returns the newest rows plus the current top-up balance. The plan's monthly allowance stays a computed quota, not a grant. Tests: `test_credit_ledger_appends_once_and_follows_the_grants`; the flow, billing and token-quota files pass (34 pass); ruff and mypy pass. Not deployed.

- Personal accounts can list and revoke their signed-in phones: `GET /v1/jalase-negar/me/sessions` returns each mobile key with its label, prefix, creation and last-use time and whether it is the caller, and `DELETE /v1/jalase-negar/me/sessions/{id}` revokes another phone of the same user (404 for an unknown or already revoked one). Test: the flow file's session test (12 pass); ruff and mypy pass. Not deployed.

- Added migration `0167_pipeline_retention_indexes`: `idx_jobs_call_kind_created` on `jobs (call_id, kind, created_at DESC)`. `_latest_job`/`mark_job`/`handle_failure` resolve the newest job of a kind per call, and the only existing call_id+kind index was partial on `queued`/`failed_retryable`, so every lookup for a finished call scanned that tenant's terminal jobs — up to 200 calls per 30 s reconciliation sweep. Schema-only; not applied to a database here.

- Personal accounts can stop the next manual renewal without losing the paid term: `POST /v1/jalase-negar/subscription/cancel` sets `cancel_at_period_end`, `/subscription/resume` clears it, and `GET /subscription` already reports the flag. Test: `test_canceling_stops_the_next_renewal_but_keeps_the_term` (11 pass in the flow file); ruff and mypy pass. Not deployed.
- Personal Jalase-Negar accounts can list every document they made: `GET /v1/jalase-negar/documents?q=&offset=&limit=` joins each document with its meeting title, newest first, and returns the total. Test: `test_the_document_library_lists_documents_with_their_meeting` (10 pass in the flow file); ruff and mypy pass. Not deployed.

## 2026-11-28 — AMINAZADI

- Added `GET /v1/jalase-negar/credit/grants`: the open bought/gifted/invited token grants of a personal account with their remaining amount and expiry, plus the total still open (`routers/jalase_negar_app.py`). The app adds «اعتبار اضافه» under the account hub, so a shrinking balance shows which bundle it came from and when a gift expires. Test in `tests/test_jalase_app_flow_postgres.py` (9 pass). Not deployed.
- Added a staff «مشتریان جلسه‌نگار» page and its read-only API: `GET /v1/admin/jalase/customers` searches personal accounts by name/mobile and `GET /v1/admin/jalase/customers/{tenant_id}` returns the plan and period, effective usage, open token grants with expiry, recent orders with invoice ids, recent payment attempts and the 30-day usage summary (`routers/admin_jalase_customers.py`, `web/admin/src/pages/JalaseCustomers.tsx`). Every financial screen for one account is now reachable in one place, which is the starting point for «پول گرفته شد ولی ساعت اضافه نشد». Test in `tests/test_jalase_app_flow_postgres.py` (8 pass overall); `tsc --noEmit` passes for the admin panel. Not deployed.
- Added `GET /v1/jalase-negar/usage/history?days=30` (1–90): provider-reported tokens grouped by Tehran calendar day, including empty days, with the token-per-hour rate, totals and per-day hours (`services/jalase_billing.history`, `routers/jalase_negar_app.py`). The app shows it as «تاریخچهٔ مصرف» so a person can see which days used the allowance. Test: `tests/test_jalase_billing_postgres.py` (Tehran day grouping, empty day, totals); ruff and mypy pass. Not deployed.
- Added the buyer's invoice as a private Persian PDF: `GET /v1/jalase-negar/invoices/{id}/pdf` (personal key, rate-limited, `no-store`) renders the stored invoice lines, net amount, VAT and total with the bundled font through `document_pdf`, and only for a paid/refunded order of the same account (`services/invoice_pdf.py`, `routers/jalase_negar_app.py`). Test in `tests/test_jalase_app_flow_postgres.py` (PDF bytes and a 404 for an unknown invoice); the billing, quota and store suites still pass (27). Not deployed.
- Added the `SS-SVC-1006` help entry (warning, not retryable) for a voicemail cutoff that could not be persisted, so the module's «راهنما» link explains the condition and the fix instead of returning a missing-code page. The entry is exported from `Engine\ErrorCatalog` and stored in `app/data/module_error_codes.json`; `tests/test_help_center.py` passes (36 tests).

- Added the personal-account billing reads the app needs: `GET /v1/jalase-negar/payment-methods?amount_toman=` (enabled gateways with min/max, availability and sandbox, personal accounts only), `GET /subscription` (effective status, plan, period end, days left, cancel-at-period-end, manual renewal price, monthly hours), `GET /orders` (paged, with invoice id) and a full receipt on `GET /orders/{id}` (line items, tax, invoice, verified/most-recent payment with gateway label, reference and card PAN). `POST /orders/{id}/pay` now also returns `redirect:{method,url,fields}` for POST-form gateways while keeping `redirect_url` for older app builds (`routers/jalase_negar_app.py`, `services/payments.gateway_label`). `PATCH /me` now writes the tenant's own user row, the same row `GET /me` reads, so a display-name edit survives tenant databases. Tests: `tests/test_jalase_app_flow_postgres.py` (6 pass, including the order list/receipt and subscription view); ruff and mypy pass. Not deployed.
- Fixed money paths in Jalase-Negar billing. A canceled, expired or unpaid subscription no longer keeps its plan token allowance: `token_quota.budget` reports zero plan tokens, `consume_overflow` spends only bought grants, and a test pins that a canceled subscription with a future period end still has no plan hours. Rebuilding minutes after a transcript edit now calls `require_ai_work` (it was free AI work), the monthly renewal sweep uses the subscription's own billing period (always asking for the annual price broke every `jn_*` plan), and refunding an older term no longer cancels a later paid period. Store verification claims the purchase row (`state='granting'`, five-minute TTL) before calling the store, so two concurrent verifications cannot both grant: a live claim answers `store_purchase_processing`, a failed grant releases the claim and a stale claim is taken over. Abandoned `pending_payment` orders expire after `payment_window_days` unless a payment is verified or awaiting verification, and their bank pages are expired with `order_expired`; manual reconcile refuses a bank reference already used by another payment (`bank_reference_reused`). `GET /me` no longer grants monthly credit or reads the unrelated minute ledger, and `usage` counts hours past the plan cap and omits the free plan's 9999 reset date. Migration `0166_jalase_store_claim` adds the claim state/columns and its help article and error code. Tests: `tests/test_jalase_billing_postgres.py` (13), `tests/test_token_quota.py` (7), `tests/test_jalase_store_billing.py` (11, including live and stale claims), all against the migrated scratch database (migration upgrade and downgrade both checked); ruff and mypy pass. Not deployed.
- Fixed three silent-failure paths in the call-ingest seam. An unhandled 500 now logs its traceback (`app/errors.py` had no logger at all, so Starlette's catch-all handler answered `internal/retryable` and left nothing to debug with). Module update checks moved to their own rate-limit bucket (`key-module:{id}`, the read budget) instead of sharing the 30/min `ingest:write` bucket: every module page load polls `/v1/ingest/module/updates`, so a busy admin could throttle the PBX's call uploads and slow the drain of its outage backlog; `ended_at` is now optional on `POST /v1/ingest/calls` and derived from the probed duration in `resolve_window`, because the post-record hook cannot always know the duration and the former required-field 422 sent a valid recording to `failed/`. The replay path already retired a `failed_terminal` call with no stored audio instead of answering 200, so the module cannot delete its only copy; no change was needed there. Tests: `tests/test_api_hardening_fixes.py` (bucket separation, optional `ended_at`); `tests/test_help_center.py` passes with the regenerated `SS-HOOK-1005` help text.

- Fixed upload requests starving the tenant database pool. `POST /v1/ingest/calls` and `POST /v1/ingest/voicemails` declared a tenant session they never read from, so every upload held two of the three pooled connections (`tenant_database_pool_size=3`, `max_overflow=0`) while a third was opened for the plan-credit check; the handlers no longer take that session. A starved pool also had no acquire timeout, so the request hung until the client gave up: the tenant and control engines now set `pool_timeout` (new `tenant_database_pool_timeout_seconds`, default 10 s), and a pool timeout surfaces as `503 database_unavailable` with `Retry-After: 30` and `retryable=true` so the FreePBX module backs off and retries instead of losing the recording. Tests: `tests/test_api_hardening_fixes.py` (no unused session on either upload route, the 503 mapping); `test_api_key_scopes`, `test_ingest_config_validation` and `test_help_center` pass.

- Added ±20 % jitter to the pipeline retry ladder (`backoff_for`). A provider outage parks every in-flight job on the same schedule, so recovery previously arrived as a single retry wave against the provider; the delays now spread while staying exponential (contract test `test_pipeline_retry.py` asserts the 0.8×–1.2× range and that two calls differ).

## 2026-11-25 — AMINAZADI


- Fixed calls freezing in «پیاده‌سازی شد» (`calls.status = transcribed`): the analysis admission gate admitted only the single oldest queued LLM job, so one orphaned or duplicated job row blocked every analysis fleet-wide. The gate now ignores rows whose call is not in a claimable state, the worker closes unclaimable/duplicate queued rows (`job_call_state_mismatch`, `job_superseded`) instead of leaving them, and worker cancellation (`job_cancelled`) is recorded instead of leaking a `running` job that held an admission slot. Added the `correcting`/`correction` stage to the reconciler, restartable correction recovery after a succeeded revision, a per-poll heartbeat so a long durable analysis is not mistaken for a dead worker, a pending-outbox check so the reconciler stops re-dispatching a deliberately delayed notify, a job-driven sweep for queued rows whose call already moved on, and a last-resort watchdog (`processing_timeout`, default 72 h) that stops a non-terminal call and releases its hold, and an abandoned-upload sweep that now also closes a `received` call whose audio never arrived. A second review pass closed the remaining races: the durable-poll heartbeat now updates the `Job` row before the `Call` row (the order every worker and the reconciler use, so no deadlock), a repeated correction recovery delivery no longer starts a second analysis (`_stage_analysis` refuses while an llm job is queued or running and leaves the call state alone), a cancelled correction keeps its manual-reanalysis context, the reconciler re-checks for a pending outbox under the job row lock so two overlapping sweeps cannot stage two deliveries, and `_recover_call` now reports a separate anomaly flag so re-dispatching a healthy job into a saturated queue no longer counts in `cbi_calls_stuck` or its alert. The reconciler also now replays a retry whose ARQ delivery was lost after the outbox marked it sent: such a job sat in `failed_retryable` with no undispatched row and nothing swept it, so the call waited for the 72 h watchdog instead of retrying. It clones the original payload from the job's last outbox row into a new one (ARQ dedupes on the job id, so re-arming the same row is a no-op), and closes a `failed_retryable` row superseded by a newer attempt (`job_superseded`) or stranded on a call that no longer accepts it (`job_call_state_mismatch`); `pipeline.close_unclaimable_queued_job` became `close_unclaimable_job` with a `statuses` parameter for that. A stage that ended `failed_terminal` or `canceled` used to be re-dispatched by the reconciler every 30 s (an endless retry loop, worst for notify), and a permanently undeliverable `call.complete` webhook left the analysed call in `billed` until the watchdog; the reconciler now settles the call instead — a terminal notify is best-effort and the call becomes `complete`, any other terminal stage stops the call with the job's own error code — and `handle_failure` completes the call in the same transaction so the window never opens. New indexes (migration `0164_call_pipeline_indexes`), help article migration `0165_pipeline_stuck_help`, `cbi_calls_stuck` metric with `LlmQueueJammed`/`StuckCallsRecovered` alerts, `ANALYSIS_CONCURRENCY`/`CALL_STUCK_TIMEOUT_HOURS` compose defaults, an on-demand `POST /v1/admin/operations/reconcile` (a «بازیابی تماس‌های گیرکرده» button on the admin Jobs page), and admin requeue support for correction jobs and reanalysis context. The client badge for `transcribed` now reads «در صف تحلیل متن» instead of «پیاده‌سازی شد», which read as a finished state; the design-state table was updated. The admin build, client build and both unit-test suites pass; the label and button were not checked in a browser. Tests: `tests/test_pipeline_hardening.py` (14, including eight Postgres cases against a migrated scratch database — a deleted call making `mark_job` return `None`, the anomaly flag separating a saturation re-dispatch from a real mismatch, a lost retry being re-armed from its recorded payload, and a call whose notification gave up being completed), `tests/test_call_asr_rollout.py` (the correction hand-off guard stages nothing while an llm job is active), plus `test_pipeline_retry`, `test_transcript_corrections`, `test_durable_pipeline`, `test_progress` and `test_staff_rbac` pass; the full suite is 1923 passed, 84 skipped with `PYTHONPATH`-based Postgres tests enabled against a migrated scratch database. One stale assertion in `tests/test_jalase_output_types.py` was updated to the label migration `0159` actually writes («صورت‌جلسات عمومی»). Alertmanager still has no receiver configured; deploy, PHP and lab tests were not run.

- Fixed the Debian mirror script failing with "Certificate verification failed" on the Postgres image, which ships no CA certificates: an `https` mirror entry now falls back to `http` for that image (apt still verifies package signatures, as with Debian's own default sources) and stays HTTPS where a CA bundle exists. The CA path is overridable with `APT_DEBIAN_CA_BUNDLE`. Tested locally with a stub `apt-get` for both the missing-CA and CA-present cases and an explicit https security list; no full image build was run.
- Changed the API and Postgres image builds to take their Debian apt mirror from `.env` (`APT_DEBIAN_MIRRORS`, plus optional `APT_DEBIAN_SECURITY_MIRRORS`) through the new `deploy/apt-debian-mirrors.sh`, which rewrites `debian.sources`, tries each listed mirror in order and installs the requested packages from the first that works; the default is the Arvan mirror (`https://mirror.arvancloud.ir/debian`) with the official Debian mirror as fallback, and the security mirror is derived per entry. `deploy.sh` now hashes the new script into `API_TAG` and `POSTGRES_TAG`. Verified locally with a sample `debian.sources` and a stub `apt-get` (default mirror, fallback, explicit security list, no packages, missing file, all-fail) and the Arvan Release plus `Packages.xz` for `bookworm`, `bookworm-updates` and `bookworm-security` fetch successfully; no full image build was run on this Mac. No API, error code or help article change.
- Added the public **«راهکارهای سازمانی»** page at `/solutions` (`web/client/src/pages/Solutions.tsx`, `Solutions.css`), built from the organizational proposal: the two products, value path, roles, capabilities, industries, quality/deployment/access control, a clearly labelled "roadmap, not shipped yet" section, cooperation model and the start-of-cooperation steps. It is linked from both public headers (`components/PublicPageFrame.tsx` and the landing header in `pages/Landing.tsx`) and registered in `SEO_ROUTES` with its own schema kind, so the build prerenders `dist/solutions/index.html` and adds it to `sitemap.xml`. Content is static in code, not editable from the admin CMS. `npm run test:unit` passes the SEO suite and adds no new failures (three pre-existing failures remain in `image-assets` and `tablePagination`); `npm run build` passes. No API, error code or help article change.
- Added an admin-chosen menu icon per Jalase-Negar category: new `jalase_output_types.icon` column (migration `0160_jalase_output_type_icon`, default `sparkles`), validated against an allowlist of 16 icons (new error code `output_type_icon_invalid`), returned by the admin type API, `GET /v1/jalase/org-menu` and the public catalogue; the admin category page opens a dialog showing the icon library (`web/admin/src/components/MenuIconPicker.tsx`) and the panel sidebar renders the chosen icon (`Layout.tsx`), replacing the fixed sparkles icon from earlier today. Tests in `tests/test_jalase_output_types.py` (the allowlist test ran; Postgres tests skipped, no `TEST_DSN`). Not checked in a browser; migration not applied; help article for the admin page not yet updated.
- Changed the icon of the Jalase-Negar category items in the sidebar to the sparkles (AI processing) icon; "صورت‌جلسات عمومی" keeps the notebook icon (`web/client/src/components/Layout.tsx`). Not checked in a browser.
- Fixed a hidden category in the Jalase-Negar menu settings jumping to the end of the list and showing its raw code: `GET /v1/jalase/org-menu` now also returns `categories` (all published categories in catalogue order, each with its label and `hidden` flag) and the settings card renders from it (`routers/jalase_org_menu.py`, `JalaseNegarMenuSettings.tsx`). Not checked in a browser; Postgres test not run.
- Fixed hiding or showing a category in the Jalase-Negar menu settings failing with "Input should be a valid dictionary": the page JSON-encoded the body twice (`request` already does), so the API got a string (`web/client/src/components/JalaseNegarMenuSettings.tsx`). Not checked in a browser.
- Fixed the "مخفی کردن" / "نمایش دوباره" buttons in the Jalase-Negar menu settings: they used `btn btn-ghost` together (solid green with dark text) and now use the standard compact `btn-ghost` like other row buttons, and the hint text says all categories are listed (`web/client/src/components/JalaseNegarMenuSettings.tsx`). Not checked in a browser.
- Changed the panel's "جلسه‌نگار" menu (`GET /v1/jalase/org-menu`) to list every published category instead of only those the organization already has a document in; org admins can still hide any of them. Tests in `tests/test_jalase_links_postgres.py` updated (Postgres tests were skipped locally: no database). Help article text about the menu not yet updated.
- Fixed the empty-state link "اپ جلسه‌نگار را متصل کنید" on the panel Meetings page: it opened account settings on the integrations tab and now opens the Jalase-Negar tab (`?tab=jalase`, where pairing lives) (`web/client/src/pages/Meetings.tsx`). No API, error code or help article change.
- Added public, sign-in-free Jalase-Negar catalogue endpoints `GET /v1/jalase-negar/catalog/output-types`, `/catalog/plans` and `/catalog/token-packages`, with a strong ETag and `Cache-Control: public, max-age=300` (304 on a matching `If-None-Match`), rate-limited per IP (`routers/jalase_catalog.py`). Categories, plans and token packs no longer need a personal token to load; the personal `/output-types`, `/plans` and `/token-packages` routes stay for older app builds. Tests in `tests/test_jalase_catalog.py`; the panel-access test now also checks every Jalase-Negar route is own-account access. Not yet deployed.

## 2026-11-24 — AMINAZADI

- Added a footer strip above the copyright line on the public site: the eShare logo, in a light-mode and a dark-mode version (`web/client/src/assets/eshare-logo-light.svg` and `eshare-logo-dark.svg`, both based on `eshare.ir/brand/eshare.svg`), switched by the site's theme and linking to `https://eshare.ir/`, and the text "محصولی از گروه مهندسی نرم افزار اشاره شرق" with the group name linked to eshare.ir for SEO (`web/client/src/components/SiteFooter.tsx`, `web/client/src/pages/Landing.css`). The text is static, not editable from the admin footer settings. No API, error code or help article change.

## 2026-11-23 — AMINAZADI

- Fixed every personal Jalase-Negar route (`/v1/jalase-negar/me`, `usage`, `plans`, `token-packages`, `output-types`, `auth/logout`, documents) answering 403 `panel_access_denied` to the app: personal mobile tokens carry organization panel sections, and `panel_access.request_sections` had no rule for `/v1/jalase-negar/*`, so the paths counted as unclassified and were refused. They are now own-account routes (`services/panel_access.py`); data stays scoped by `_personal()`. This is why the app showed no hours, no plans and no categories. Regression test in `tests/test_panel_access.py` (fails before, passes after); the fix is not live until the API image is redeployed. No new error code (existing `panel_access_denied`); no help article change.

## 2026-11-22 — AMINAZADI

- Fixed the public-page Hooshyar widget showing nothing when the provider could not answer: `build_client(...)` in `POST /v1/public-assistant/messages/stream` ran outside the `try`, so a missing admin-panel provider key/base URL killed the stream after the 200 with no `replace`/`done`. The client is now built inside the `try`, an empty model answer is treated as a failure, the visitor always gets a Persian message plus `done`, and an early `phase` event is sent. The widget also shows a Persian message for 429/422/incomplete streams instead of a blank bubble or an English API message (`app/routers/public_assistant.py`, `web/client/src/components/PublicAssistantWidget.tsx`). Tests in `tests/test_public_assistant.py` pass; not run against a live provider. No new API error code or help article (the failure is an in-stream message, not an API error). The root cause on production is unconfirmed until the API log/provider settings are checked.

- Added spacing around the call-volume chart in the landing-page Hooshyar demo: the chart now keeps 16px from the bubble's right edge and 16px from its bottom, instead of touching them (`web/client/src/pages/Landing.css`).

- Changed the Jalase-Negar pitch on the landing page to say the Persian text keeps exact speaker attribution, and widened its column (`max-width` 30em → 36em, `text-wrap: pretty`) so the sentence no longer breaks into short lines; the highlights are unchanged (`web/client/src/pages/Landing.tsx`, `web/client/src/pages/Landing.css`).

- Replaced the generic placeholder image on article cards with a line-art illustration in the site's own palette (`web/client/src/assets/article-default.svg`, used by `web/client/src/components/ArticleThumbnail.tsx`); the old `article-default.webp` was removed.

- Removed the three-item feature strip («ضبط جلسه با یک لمس», «تفکیک گوینده‌ها», «اتصال به صداسنج») from the Jalase-Negar section of the landing page; the list's data array and JSX were removed from `web/client/src/pages/Landing.tsx`. Its now-unused `.site-app-features` rules remain in `Landing.css`.

- Fixed the landing-page Hooshyar demo chart data so the two busiest days match the reply text: شنبه is now 88 (was 62), so شنبه and چهارشنبه are the top two days (`web/client/src/pages/Landing.tsx`).

- Fixed two server gaps in the Jalase-Negar document flow. A meeting whose chosen category is not the builtin minutes (finish enqueues only that document, no minutes job) used to stay in `processing` for ever, so the app polled it endlessly and its billing hold was never settled; now the chosen category's document ends it: `complete` with the hold settled on success, `failed_terminal` with the hold released and `error_code = document_generation_failed` on a final failure (`app/services/meeting_documents.py`). Creating and regenerating documents (`POST /v1/jalase-negar/meetings/{id}/documents`, `POST /v1/jalase-negar/documents/{id}/regenerate`) now refuse with `token_quota_exceeded` and a Persian message naming «پلن و مصرف» once the plan hours are used up, instead of relying on the app to hide them (`app/routers/jalase_negar_app.py`). Tests in `tests/test_meeting_documents_postgres.py`; ruff clean on the changed files; those tests are Postgres-only and were SKIPPED here (no disposable PostgreSQL), so they have not run, and no help article was added because both codes already have one.

- On phones, the landing-page Hooshyar demo chat hides the message avatars and the bubble tails, and bubbles use the full row width (`web/client/src/pages/Landing.css`).

- Removed the pulsing border ring around the quick assistant launcher (the `::after` on `.quick-assistant-trigger` and its `quick-assistant-border-pulse` keyframes) (`web/client/src/index.css`).

- Removed the hand-drawn green arrow that sat beside every landing-page section heading (the `::after` on `.site-section > .site-container > h2`) (`web/client/src/pages/Landing.css`).

- Fixed extra spacing between the sign-in card and its footer links: the footer sits 12px below the card (was 24px) (`web/client/src/pages/PublicPages.css`).

- Fixed the theme toggle on public pages: the border is removed from the sign-in page toggle (`.auth-theme-switch`) and the header toggle on the landing and public pages (`.site-theme-toggle`) (`web/client/src/pages/PublicPages.css`, `web/client/src/pages/Landing.css`).

- Fixed extra spacing on the web panel sign-in page: the gap between the phone-login button and the terms line is 12px (was 18px), and the gap before the "ورود با گذرواژه" / "ورود با کد پیامکی" switch line is 16px (was 24px) (`web/client/src/pages/PublicPages.css`).

- Landing page plan cards: removed the bold formatting from the feature list values (operators, assistant messages, free minutes, overage price, extra operator price) (`pages/Landing.tsx`).

- Landing page هوشیار demo: the chat card's column is wider on desktop (grid `1fr 1.6fr`, 56px gap); chat height is unchanged (`pages/Landing.css`).

- Landing page هوشیار demo: the chart's right-side gap is removed. `AssistantCharts` gets a `compact` prop that narrows the line chart's Y-axis reserve (used only by the demo), and the chart block extends 16px into its bubble's right padding (the message text keeps its padding), so the Y-axis labels sit about 15px from the bubble edge (`components/AssistantCharts.tsx`, `pages/Landing.tsx`, `pages/Landing.css`).

- Landing page هوشیار demo: the chart's bottom padding and Recharts' reserved strip under the x-axis labels are removed, so the labels sit at the bubble's normal 12px bottom padding (`pages/Landing.css`).

- Landing page هوشیار demo: chart cards no longer draw their own border inside the assistant bubble (`pages/Landing.css`).

- Landing page هوشیار section: the assistant avatar now uses the same framed box as the user's avatar, the green demo header bar is removed, assistant bubbles stretch to the chat's far edge, and the call-results table drops operator/direction/duration/status columns on phones (they remain in the expanded row) so it no longer forces a wide horizontal scroll (`pages/Landing.tsx`, `pages/Landing.css`).

- Fixed the landing page's mobile launch rocket overlapping the هوشیار chat card: the rocket in `.awareness-launch-edge` rises about 40px above the awareness section, so the assistant section now reserves matching bottom padding on mobile (`.site-assistant` in `pages/Landing.css`). The rocket is also tilted 12° clockwise (nose toward the right) in `pages/Landing.tsx`.

- Two more `AssistantShowcase` fixes found while comparing the demo send button against the real composer's: the real submit button is `disabled:bg-[var(--color-accent)]` (tan) whenever its input is empty and only turns `bg-[var(--color-primary)]` (green) once there is text to send — the tan state is actually what most people see, since the composer is idle/empty most of the time. The demo's send button was hard-coded green, so it never matched that idle look; it now defaults to `var(--color-accent)` and only switches to `var(--site-primary)` while `userTyped` has characters (an `.is-enabled` class), mirroring the real disabled/enabled behavior instead of one fixed color. Also replaced the single generic `TypingIndicator` label with a `TYPING_LABELS` map keyed by turn kind ("در حال آماده‌سازی نمودار...", "در حال بررسی تماس‌ها...", "در حال تولید فایل...", falling back to the normal "در حال فکر کردن..." for plain text turns) so the thinking state reads as if Hooshyar is actually doing that specific thing, not a generic wait. Also removed the small static `AssistantMark` from the demo card's own green header bar per feedback that it was redundant next to the large animated mark now sitting above the section's heading — the header just shows the "هوشیار" name/subtitle text now. Re-verified in the dev server: send button computes to the accent tan by default and the brand green while a user turn is mid-type, and the per-turn typing captions were confirmed during a full playback (chart/table/file turns each showed their own caption before revealing).

- Added هوشیار (the AI assistant) to the public, unauthenticated marketing/help pages (`/`,
  `/help`, `/about`, `/contact`, `/terms`, `/privacy`, `/cancellation`, `/signup`, `/login`),
  as a separate, much more restricted surface from the panel's own `/v1/assistant` chat:
  `app/routers/public_assistant.py` is a new unauthenticated router
  (`POST /v1/public-assistant/messages/stream`, `include_in_schema=False`, outside the
  `/v1/assistant` prefix so `tests/test_assistant_isolation.py`'s "every /v1/assistant route
  needs a tenant user" rule still holds) with no tenant/user principal and, critically, no
  tool access at all — it never touches `assistant_tools`/tenant data, only a fixed
  immutable guardrail prompt (never discuss any organization's data, refuse anything not
  about SedaSanj/Jalase-Negar) plus a new admin-editable `public-assistant-instructions`
  platform setting (admin panel → تنظیمات → پرامپت‌ها → «پرامپت هوشیار برای صفحات عمومی»),
  which falls back to a packaged seed description of SedaSanj and Jalase-Negar
  (`apps/worker_llm/prompts/public-assistant/public-assistant-seed-fa-v1.txt`,
  `platform.effective_public_assistant_instructions`) when left blank. Conversations are
  never persisted server-side (the client resends its own short history each request,
  `PublicAssistantMessageCreate`); the endpoint is rate-limited per IP
  (`rate_limit_public_assistant_per_minute`, default 8/min, via the existing
  `services/ratelimit.enforce`). Frontend: a new standalone `PublicAssistantWidget.tsx`
  (no session/auth dependency, unlike `QuickAssistantWidget.tsx`) mounted once in `App.tsx`'s
  unauthenticated route block. Tests: `tests/test_public_assistant.py` (route wiring, hidden
  from the customer OpenAPI schema, prompt assembly/fallback) plus the existing assistant
  isolation/openapi-contract suites, all passing. Not run against a live LLM/browser session
  in this sandbox (no Postgres/Redis/browser login available here); the admin UI field and
  the end-to-end chat flow need a manual check in a real environment before relying on them.
- Redesigned the organization/operator dashboard's executive-summary hero (`ExecutiveSummary.tsx`) for the true empty state (no calls at all in the selected period): it previously reused the exact same green, diagonal-striped "good period" hero band and three-pill stat row as a genuinely good period, just with dashes (`—`) and a `۰` in place of real numbers — reading as a celebratory banner for a period with nothing to show. `dashboardInsights.mjs`'s `summarize()` now distinguishes this case from `tone: "unknown"` (some calls exist but no comparable previous period) with its own `tone: "empty"`, and `ExecutiveSummary` renders it as the dashboard's existing shared `PanelEmpty` illustration pattern (used elsewhere for `AttentionPanel`/`TrendPanel`/etc.) inside a neutral dashed-border card (`.exec-hero--empty` in `index.css`) instead of the colored hero band, dropping the now-meaningless stat pills entirely. Updated `dashboardInsights.test.mjs` to assert the new `"empty"` tone. Tests: `node --test tests/dashboardInsights.test.mjs` (7/7 pass). Not opened in the authenticated dashboard (no login session available here); reviewed the new CSS against the existing `.panel-empty`/dark-mode rules it reuses.
- Added a هوشیار introduction section to the public landing page (`Landing.tsx`'s new `AssistantShowcase`, right after the features grid), modelled on wiraf.ir's "سؤال از شما، پاسخ از هوش مالی ویراف" section but built from the panel's own components/colors instead of copying wiraf's look. After feedback that the first pass (a flat, square-cornered custom mock-up) didn't match either the rest of the landing page's section layout or the real panel chat's look, reworked it twice: (1) the section now follows the same centered-heading/squiggle-underline/centered-subtitle pattern as the other plain sections (features/security/satisfaction) instead of a one-off two-column layout; (2) the demo conversation card now reuses the actual `ConversationBubble` component with `aiAvatar` (the real rounded bubbles, square Hooshyar avatar, panel colors), with a small scoped CSS override (`.marketing-site .site-assistant-demo .rounded-2xl`/`.shadow-sm`) undoing the public site's flat/square-corner reset just for this card so the reused Tailwind classes render as they do in the panel. CTA button copy is "از هوشیار بپرس", and it programmatically clicks the existing `PublicAssistantWidget` trigger (now `id="public-assistant-trigger"`) to open the real chat. The demo conversation fades in on scroll (`IntersectionObserver`, respects `prefers-reduced-motion`). Also, per a mid-task request: every real Hooshyar chat avatar (panel assistant page, the panel's `QuickAssistantWidget`, and the public `PublicAssistantWidget`, including their typing-indicator states) now shows the actual هوشیار mark instead of the old generic robot-outline SVG — `AssistantMark.tsx` gained an `animated` prop (default `true`) that strips every SMIL `<animate>`/`<animateTransform>` and the pointer-follow-eyes effect when `false`, and `ConversationBubble.tsx` gained an opt-in `aiAvatar` prop that swaps in `<AssistantMark animated={false}>` for the assistant-side avatar; deliberately NOT applied to `CallDetail.tsx`'s reuse of `ConversationBubble` for call transcripts, where the "assistant" side is a human call participant, not Hooshyar. Verified in the client dev server (`npm --prefix sedasanj/web/client run dev`): the landing section renders and is responsive down to mobile width (matching the features section above it), the CTA opens the real widget, and a live chat message shows the static mark next to the typing indicator. `tsc --noEmit` passes; not run against a live LLM backend in this sandbox, and the authenticated panel chat pages were not opened (no login session available here) — only verified by shared-code inspection (same `ConversationBubble`/`aiAvatar` path).
- Expanded `AssistantShowcase` (the هوشیار landing section above) into a fuller "complete simulation" per follow-up feedback asking for a longer demo, more exchanged messages, a chart, a call table, and a file download, that only starts playing once the visitor scrolls to the section. The scripted conversation (`ASSISTANT_DEMO`, a 9-turn `DemoTurn[]`) now reaches a text reply, a line chart (reusing the real `AssistantCharts` with mock weekly call-volume data), a call table (reusing the real `CallSources` from `pages/Assistant.tsx`, with 3 mock `AssistantCallSource` rows and working expand/collapse), a file-download chip (`DemoFileDownload`, styled like the real `ExportFileLink` via `FileTypeIcon` but — since there is no real export behind a landing-page demo — generates and downloads an actual client-side CSV `Blob` of the same 3 mock rows rather than hitting the authenticated export endpoint and failing), and a closing reply. Turns reveal one at a time with a `TypingIndicator` pause before each assistant turn (longer pause before chart/table/file turns), driven entirely by the existing `IntersectionObserver` (now gating the reveal sequence itself, not just a fade-in) with an auto-scroll of the card body to the latest turn; `prefers-reduced-motion` still shows everything at once. The card grew to `max-width:720px` with a scrollable `max-height` body to hold the longer conversation. Added small scoped overrides (`.marketing-site .site-assistant-demo .badge`) to restore the panel's pill-shaped sentiment/status badges inside `CallSources`, on top of the earlier bubble-radius/shadow override. Follow-up polish from the same round: fixed the heading/subtitle block actually rendering flush to one side instead of centered — the public site's blanket `.marketing-site p{margin:0}` reset (specificity `(0,1,1)`) was beating `.site-assistant-sub`'s single-class centering margin (`(0,1,0)`), fixed by qualifying the selector as `.marketing-site .site-assistant-sub`; and, per a request to drop the section's shared squiggle-underline decoration in favour of the animated هوشیار mark itself sitting above the heading, added a per-section `h2::after{content:none}` override and a large (132px) `<AssistantMark/>` (animated, unlike the static avatars elsewhere) centered above the title. Re-verified in the dev server after each change (download chip triggers a real CSV save with no console errors; heading block now measures equal left/right gaps from the container edges in both light and dark theme).
- Further `AssistantShowcase` follow-ups from the same round: (1) per feedback that user turns shouldn't type themselves out inside the message bubble, moved the per-character typewriter effect (reusing the existing `uc-caret` blinking-caret pattern) into the demo's own composer bar instead — a user turn now visibly "types" into `.site-assistant-demo-input`, the bar then briefly shows the finished text before the turn "sends" and appears instantly as a normal bubble; assistant turns are unaffected (still just a `TypingIndicator` pause, no per-character reveal). (2) changed `.site-assistant-demo-body` from `min-height`/`max-height` to a fixed `height` (32rem desktop, 26rem mobile) so the card's box never grows as turns are revealed — avoids layout shift (CLS) during the scripted playback. (3) Restyled the demo's send control to actually match the real composer's submit button (`bg-[var(--color-primary)] text-white`, icon+"ارسال" label, `h-9 px-4` proportions) instead of a bare muted send icon; while doing this, found and fixed a real bug — the composer's placeholder/typed-text span and the new send button are siblings, and an existing `.site-assistant-demo-input > span` rule (specificity from the child-combinator + `span` type selector) was unintentionally also matching the send button's own `<span>` wrapper and overriding its text color to the muted gray meant only for the placeholder, making "ارسال" nearly illegible; fixed by giving the placeholder/typed-text span its own class (`.site-assistant-demo-input-text`) instead of relying on a bare `> span` selector, and hard-coding the send button's text to `#fff` (matching the real button's literal `text-white`) rather than `var(--site-canvas)`. (4) Reworked the section from a single centered column into the site's existing two-column `.site-split` pattern (same grid already used by the app-download section) per a request to put the copy on the right and the demo card on the left on desktop, collapsing back to a single centered column on mobile (`max-width: 760px`, matching where `.site-split` itself collapses) — this needed the copy block's heading/subtitle/button alignment flipped from centered to `text-align: start`, and hit a second specificity bug along the way: `.site-assistant-copy h2 { text-align: start }` and the base `.marketing-site h2 { text-align: center }` rule have equal specificity, so the later-declared base rule was winning regardless of my rule's intent; fixed by qualifying the selector as `.marketing-site .site-assistant-copy h2`. Re-verified in the dev server after each fix (computed styles checked directly via devtools-style JS calls, not just screenshots): send button now computes to the real brand green background with pure white text, the heading computes `text-align: start`, and the two-column/one-column breakpoint matches the rest of the site in both themes and at mobile width.
- Reordered the public landing page's sections (`Landing.tsx`) for a more deliberate B2B trust-building funnel, per a request for a more "professional" and market-aware order. Old order: hero, features, هوشیار showcase, "awareness"(۷٪ stat), workflow, use-cases, satisfaction, PBX integration banner, security, app-download, pricing, articles. New order: hero, PBX integration banner (FreePBX/Issabel — the target market's own search term, moved to the top), features, use-cases, workflow, هوشیار showcase, awareness stat, satisfaction, security (moved to sit right before pricing — call-recording privacy is the main objection an organizational buyer has before paying), pricing, app-download (moved after pricing — a secondary CTA, not the primary B2B ask), articles. No component logic changed, only the order of the existing `<section>`/component calls inside `<main>`. Verified: `tsc --noEmit` passes; checked live in the client dev server (new order renders correctly, no new console errors — only a pre-existing unrelated `fetchPriority` DOM-attribute warning on the hero `<img>`).

## 2026-11-21 — AMINAZADI

- Added an animated robot head to the floating quick assistant widget, its empty state and the assistant page; it blinks and smiles, with both eye pupils aligned.
- Finished an in-progress refactor that split the client panel's "جلسه‌نگار" settings out of the merged "اتصال‌ها" tab (left half-done on disk: the sidebar nav group, `/jalase-negar-install` route, `/jalase-menu` → `/account-settings?tab=jalase` redirect, `JalaseNegarMenuSettings.tsx`, `JalaseNegarInstall.tsx` and the new `jalaseNegarMenuRelocation.test.mjs` were all already written, but `AccountSettings.tsx` itself was never updated to add the tab, so the panel still showed the old merged "اتصال‌ها" tab with no way to reach the category-visibility settings). Added the `jalase` entry back to `AccountSettings.tsx`'s `TABS` (`"منوی دسته‌ها، اتصال اپ و دستگاه‌ها"`), moved `JalaseNegarPairing` off the `integrations` tab and onto it alongside `JalaseNegarMenuSettings` (admin-only), reverted `integrations`'s description to just `"کلید API و وب‌هوک"`, and switched the non-admin tab filter from `"integrations"` to `"jalase"` (operators only ever saw the pairing/device UI, which now lives there). Also deleted the now-dead standalone `pages/JalaseMenu.tsx`, superseded by the redirect. Tests: `tests/jalaseNegarMenuRelocation.test.mjs` (6/6, was 5/6 before the `JalaseMenu.tsx` deletion), `tests/profileDevicesContract.test.mjs` (updated by the same unfinished refactor to expect the `jalase` tab's exact markup, now passing). Full client suite: 148/151 pass; the remaining 3 (an animated-SVG regex, a missing-asset check, and `tablePagination.test.mjs`'s esbuild SVG-loader gap) are pre-existing and unrelated, reproducing before this change too.
- Clarified, per the maintainer's question, that the org-level AI-instructions text (admin Settings → "دستورهای هوش مصنوعی") applies unconditionally to every Jalase-Negar output-type category and every call, not a subset: `tenant_ai_instructions` is keyed only by `(tenant_id, scope)` with no category/team column, and `meeting_documents.py`/`meeting_minutes.py`/`operator_coaching.py` all fetch and append it regardless of `output_type_code` or call type. Retitled the two fields in `web/shared/components/AiInstructionsEditor.tsx` to say so explicitly — "صورت‌جلسهٔ جلسات (همهٔ دسته‌ها)" and "مربی ارتباط با مشتری (همهٔ تماس‌ها)" — and added a line to each hint.
- Fixed the client panel's Account Settings tab row (`AccountSettings.tsx`) silently overflowing its container on narrow/medium widths (a screenshot showed the rightmost tabs, e.g. "اتصال‌ها", cut off at the window edge with no way to reach the hidden ones): `.panel-tabs` had `sm:grid-cols-2`/`xl:grid-cols-6` Tailwind breakpoints with no column count defined in between, so at in-between widths the grid fell back to its implicit single-column auto-sizing while the fixed-width tabs still tried to lay out in a row, overflowing invisibly (no `overflow` set on the container). Added a new opt-in `.panel-tabs-scroll` class (`index.css`) — kept separate from the shared `.panel-tabs` base so `Tasks.tsx`'s own wrapping grid usage is unaffected — that lays the tabs out as a horizontally scrollable row (`grid-auto-flow: column`, `overflow-x: auto`, `scroll-snap-type: x proximity`) below the `xl` breakpoint, with an always-visible thin scrollbar (`scrollbar-width: thin` plus a styled `::-webkit-scrollbar` thumb, matching the existing `.sidebar-scroll` pattern) so the row visibly indicates it scrolls instead of just clipping. Verified with a temporary static HTML fixture served through the client dev server, loading the real `index.css`: screenshotted the row showing the scrollbar thumb, then scrolled it and confirmed the thumb moves and previously hidden tabs become reachable; not opened in the real authenticated panel (no login session available in this sandbox).
- Fixed modal dialogs (sign-in, quick-demo OTP, and the checkout/subscription dialog) rendering with no background in dark mode: `src/components/quick-demo.css`'s `.demo-dialog`/`.demo-card`/`.demo-page`/`.quick-demo-*` rules read `--site-canvas`/`--site-border`/`--site-muted`/`--site-text`, but those custom properties are only ever declared inside `.marketing-site` (`Landing.css`) and `.panel-help` (`PublicPages.css`); outside those two scopes — which is where every dialog actually mounts — the variables were undefined, so `background: var(--site-canvas)` resolved to nothing and the dialog surface stayed fully transparent over the dimmed backdrop. Repointed that file at the global reactive tokens directly (`--color-canvas`, `--line`, `--color-neutral`, `--ink`) instead of the page-scoped aliases. While investigating, also found and fixed the same class of bug (literal light-only hex instead of the dark-mode-reactive tokens) in `src/index.css`'s assistant-composer context panel/tool-option/date-preset/context-tabs block and the payment-method/credit-top-up block (`.pay-method`, `.pay-badge`, `.pay-empty`, `.topup-package`, `.topup-total`, `.pay-receipt`), and in `.related-articles-controls button` and `src/components/otp-digits.css`'s OTP digit boxes. Verified the sign-in/quick-demo dialog fix live in the browser (forced dark mode); the checkout dialog's payment-method picker and the OTP step were fixed by the same code-level reasoning but not opened live (no auth session / avoided triggering a real SMS). Also fixed the same hardcoded-light-hex bug in the account subscription panel's stat tiles (`.sub-stat`, `.sub-stat__icon`, `.sub-chip.is-ok`/`.is-bad`) and the "subscription not active" alert (`.billing-banner`), which stayed a flat mid-gray and low-contrast gray text in dark mode instead of using the dark-reactive tokens; in the exec dashboard's KPI tiles, whose big value number (`.exec-kpi__value`) was a literal `#23281f` — invisible on the dark card background, leaving what looked like an empty gap in each card; and in `web/shared/styles/rich-content.css`'s `.prose-help` (the published/panel help-article typography, shared by the admin editor's preview and the client's real article page), whose body text, inline `code`/`pre` background, table borders and figure captions were all hardcoded light-only hex, making article text unreadable (near-invisible dark-olive-on-near-black) and inline code render as a stray white box. Verified with standalone static HTML fixtures loading the real CSS through the client dev server, since these pages need an authenticated session.
- Fixed two Jalase-Negar dashboard empty-state illustrations (`all-clear.webp`, `trend-empty.webp`, used by `AttentionPanel`/`TrendPanel`) that showed a visibly mismatched rectangular box behind them in dark mode, unlike every other illustration in the app: they were lossy WebP with no alpha channel (opaque pure-white background baked in), so the existing dark-mode `invert(1) hue-rotate(180deg)` trick on `.panel-empty__art` turned their white canvas into flat `#000`, which doesn't match the page's actual `--color-canvas` (`#1a1917`) — a visible seam. Keyed the pure-white background out to real transparency (a small Node script using the already-installed `fast-png`, decoding via the system `dwebp`/re-encoding via `cwebp`; the classic "min(R,G,B) as whiteness" color-to-alpha formula with a narrow feather band for anti-aliased edges), leaving the illustrations' own off-white "card" fill and drop-shadow untouched so the existing invert filter still gives them a sensible dark-mode tone. Confirmed every other illustration asset in both panels already carries alpha — these two (added 2026-11-01) were the only ones missing it. Verified both files round-trip with `alpha=0` at the former background and `alpha=255` on content, and visually in the browser in both themes.
- Fixed button/icon text using `var(--color-canvas)` as a stand-in for "white on a colored button", the same bug already fixed in Jalase-Negar's `SsDiamondButton` (2026-11-19): it worked by accident in light mode (canvas is near-white) but reads as near-black text on the primary/danger button color once canvas itself goes dark — exactly the muddy, hard-to-read icons and text the user pointed out in several screenshots (a green "+"/robot floating button, chat tabs, the billing banner's "رفتن به حساب" hover state). Swept every occurrence that sits on a `--color-primary`/`--color-danger` background to literal white: `.panel-shell .btn` in both panels' `index.css`, `.billing-banner__action:hover`, and the inline Tailwind instances in `Assistant.tsx` (chat tabs, new-chat and ephemeral-chat buttons, send button, tooltip), `QuickAssistantWidget.tsx` (header, trigger button, send button), `ConversationBubble.tsx` (user's own message bubble and the assistant avatar), `AudioWaveformPlayer.tsx`, `DocumentTabs.tsx`, `FollowUpTaskCard.tsx`, `TwoFactorSettings.tsx`, `CallDetail.tsx` and `Profile.tsx`. Verified several live in the browser (forced dark mode), including hovering the billing banner's action link to confirm the reported screenshot.
- Fixed three more illustrations with a visible box behind them in dark mode (`two-factor.webp`, `password-change.svg`, `scheduled-report.webp`, shown on the profile page's security cards) — a different root cause than the two fixed above: these three already have a real transparent background (confirmed via `fast-png`: `alpha=0` outside the artwork), but are rendered with a bare `mix-blend-multiply` Tailwind class and no dark-mode override, unlike `.panel-hero__art`/`.panel-empty__art`. `multiply` is a no-op over a light canvas (anything × white ≈ itself) but darkens every opaque shape toward black once the canvas goes dark, which is exactly the box the user saw. Added a shared `.art-illustration` class (`index.css`) that drops the blend mode to `normal` in dark mode — no color inversion needed, since the artwork's own colors already read fine on dark — and applied it alongside the existing class on all three `<img>` tags. Verified in the browser in both themes via a temporary static fixture loading the real assets (removed afterward).

- Fixed three issues in the client panel's sidebar guide tour (added yesterday, see below) that the user found via another session: the spotlight ring around the highlighted sidebar item used `var(--color-primary)`, a green close to the sidebar's own always-dark-green background, so it barely showed; a step whose target sits inside a collapsed accordion group ("گزارش و ارزیابی", "حساب و تنظیمات") pointed at an item the user couldn't actually see, since the group never opened; and an off-screen target inside the sidebar's own scroll area never scrolled into view. `GuideTour.tsx`'s `findVisibleTarget` now checks `offsetParent !== null` (which still treats a `visibility:hidden` collapsed-accordion item as a valid candidate, unlike the old zero-rect check, while still correctly rejecting the real `display:none` desktop-vs-mobile sidebar duplicate) and a new `revealTarget` opens the item's `.sidebar-group-panel` (by clicking its existing toggle button, only when `data-open="false"`, reusing Sidebar's own accordion state rather than adding a prop) and calls `scrollIntoView` before the step is shown resolved; the spotlight's ring is now a `--color-canvas` line plus a soft glow layered into the same dimming `box-shadow`, visible against both a light page and the sidebar's own dark chrome. Verified live in the built-in browser against a stand-in sidebar carrying the real `.sidebar-group-panel`/`.sidebar-group-toggle` markup and CSS: the closed group opened and the container scrolled (confirmed via `scrollTop`) when the tour reached `/operator-scores` through `/install`, and the ring's new box-shadow is clearly visible over the dark sidebar in a screenshot. Mobile was reasoned through (the same `offsetParent` check distinguishes the mobile drawer from the desktop aside) but not opened in a real mobile viewport.

## 2026-11-20 — AMINAZADI

- Added a real dark theme to both the admin and client web panels, matching the same three-way روشن/تاریک/سیستم switch and brand palette just added to Jalase-Negar (same hex values, kept in sync by hand across the Flutter and web code). `web/shared/styles/theme-vars.css` is a new shared stylesheet with every brand token as a CSS custom property (a plain hex `--color-x` for direct use, an `--color-x-rgb` sibling for Tailwind's `rgb(var(..) / <alpha-value>)` opacity-modifier pattern), redeclared under `:root[data-theme="dark"]` and under `@media (prefers-color-scheme: dark)` for "system"; `web/shared/theme.js`'s `palette`/`brand`/`neutral`/`accent` now point at those vars instead of literal hex, so every `bg-slate-*`/`text-brand-*`/etc. Tailwind class in both panels repaints automatically — no per-component theme prop needed for ordinary surface/text colors. `white`/`black` stopped being remapped to the brand canvas/black (a leftover that made `bg-white`/`text-white` secretly mean "canvas"); they're literal again, which turned out to be exactly right: anywhere `text-white` sat on a colored button it now needs no change, and every remaining `bg-white`/`border-white` surface use was swept to the new `bg-canvas` class. `web/shared/lib/theme.tsx` adds `ThemeProvider`/`useTheme()` (persists to `localStorage`, sets/clears `data-theme` on `<html>`) and `useChartColors()` (`chartLight`/`chartDark` in theme.js, for the handful of pages that pass literal colors to Recharts/hand-rolled SVG charts); `web/shared/components/ThemeSwitch.tsx` is the switch itself, added to admin's Settings page and to client's "پروفایل من". Both `index.html`s gained a small inline script that applies a saved explicit choice before first paint (no script needed for "system" — the CSS media query alone handles that case). Deliberately left theme-fixed: each panel's green sidebar rail (a colored nav chrome, not page content), the QR pairing code's fixed black-on-white contrast, the TinyMCE editor's content preview background (previews the published page, which isn't themed), exported/printed documents, and the client public marketing site (`.landing`‑scoped CSS, its own disjoint blue/cyan palette, confirmed untouched and unaffected even when `data-theme` is forced). Also caught and fixed, on top of the mechanical hex/class sweep, several spots where a literal near-black or dark-green text color was left sitting on a background that does go dark (`CallDetail.tsx`, `AudioWaveformPlayer.tsx`, `ProcessingTimeline.tsx`, `OperatorCoachSection.tsx`'s hand-rolled score-ring/radar SVG charts, `ModuleUpdateBanner.tsx`, `Toast.tsx`, `AssistantExportFiles.tsx`, `Overview.tsx`'s task-status colors, `ScheduledReports.tsx`'s dotted-pattern background, several spots in `Assistant.tsx`) — the kind of bug that only shows up as invisible text once you actually flip to dark, so each was fixed to the matching reactive token (mostly `var(--ink)`/`var(--ink-soft)`/`var(--color-primary-dark)`, the last being the "light-mint-on-dark-container" counterpart designed for exactly this). `tsc --noEmit` and the unit-test suite pass in both panels (three pre-existing `client` test failures — an animated-SVG regex, an unrelated missing-asset check, and an esbuild SVG-loader config gap in `tablePagination.test.mjs` — are confirmed unrelated, reproducing identically on the clean tree). Verified in the browser: both panels' Login page (admin has no public page besides it) and the client's public landing page render correctly in light, in forced dark, and with the OS in dark mode; the authenticated `.panel-shell` dashboards in both panels were reviewed in code only — no login credentials were available to check them visually.
- Changed the correction-prompt textarea (`correction_prompt`) in admin Settings from the "تصحیح متن" tab to the "پرامپت‌ها" tab, alongside the other configurable prompts; the per-tab save handler now PATCHes `correction_prompt` from the Prompts tab instead of silently dropping it there.
- Meetings now carry the output-type category chosen before recording (migration 0159, `meetings.output_type_code`/`output_type_input_values`; also renames the builtin `minutes` type's title to "صورت جلسه عمومی"). `POST /v1/meetings/sessions` validates and stores it (`output_type`/`output_type_input_values`, reusing `output_type_not_found`/`document_input_invalid`); `finish_meeting` still runs the dedicated minutes pipeline when the meeting is on the builtin category (or left unset, for backward compatibility), but for any other category it now auto-generates a `MeetingDocument` through the existing output-types engine (`meeting_documents.create_and_enqueue`/`enqueue_document`, shared with the manual `POST /meetings/{id}/documents` and `regenerate` endpoints, which no longer duplicate that logic). Tests: `tests/test_meetings_api.py`.
- Added a first-run guided tour of the client panel's sidebar for `org_admin` and `operator`, plus a permanent "راهنما" replay button next to the existing sidebar sound/collapse toggles (`web/client/src/components/GuideTour.tsx`, `src/lib/guideTourSteps.ts`, `src/lib/guideTourState.mjs`). Every step spotlights a persistent `Sidebar` element (nav links via a new `data-tour-target` attribute, the role badge, the replay button itself), so the walkthrough works unchanged from any page and needs no per-page wiring; a step whose target is not rendered for the session's role/permissions is skipped automatically instead of being hardcoded per role. Completion is tracked only in `localStorage` (`sedasanj.client.tour.v1.<role>`, no migration, no backend change), so it is per-browser and degrades silently if storage is blocked. While active it temporarily expands a collapsed desktop sidebar and opens the mobile drawer (without touching the user's saved collapse preference), and blocks clicks on the rest of the page so the user cannot navigate away mid-tour; Escape, "رد کردن راهنما" and the final "پایان" all mark the tour done. No new error code (no failure state is user-visible) and no help article yet — a short Help Center article about the tour and its replay button is still to be written and published through the admin Help Articles editor. Tests: `tests/guideTourState.test.mjs` (storage key/role filtering, including a storage-blocked case); `tsc --noEmit` and `npm run build` pass. The `GuideTour` component itself (the real compiled module, not a mock) was driven in the built-in browser against a stand-in sidebar DOM: full step order and titles for `org_admin`, correct skipping of the `org_admin`-only steps for `operator`, auto-skip of a step whose target element is missing, Next/Back/disabled-on-first-step, Escape and the "رد کردن راهنما"/"پایان" buttons all mark the tour done in `localStorage`, and the card reads correctly in forced dark mode. NOT verified live: `Layout.tsx`'s own wiring (auto-start after a real login, the mobile-drawer auto-open, the temporary desktop-sidebar expand, the new replay button, and the existing digit-localization observer picking up the step counter) — that needs a real authenticated session, which was not set up to avoid touching the shared dev database while another session was using it; that part was checked by reading the code only.

## 2026-11-15 — AMINAZADI

- Added the super-admin page «محصولات مارکت جلسه‌نگار» and API `/v1/admin/jalase/store-skus` (list, create, activate/deactivate; audited): maps a Bazaar or Myket product id to a Jalase-Negar plan or token pack, so no SQL is needed any more. Errors reuse `plan_not_found` and the existing codes. Test in `tests/test_jalase_store_billing.py` (1864 backend tests pass); admin build passes; NOT tried in a browser.
- Added Cafe Bazaar and Myket purchases for Jalase-Negar (migration 0158): `GET /v1/jalase-negar/store/skus?store=` and `POST /v1/jalase-negar/store/verify {store, sku, purchase_token}`. The server asks the store's developer API (Bazaar: OAuth2 refresh-token flow then `…/devapi/v2/api/validate/<package>/inapp/<sku>/purchases/<token>/`; Myket: `GET developer.myket.ir/api/applications/<package>/purchases/products/<sku>/tokens/<token>` with `X-Access-Token`), requires `purchaseState` 0 and a developer payload equal to the account id, then fulfils a normal order through `payments.fulfill_order`, so plan month, token pack and invoice behave like a bank payment. Plans are one-time monthly products because Myket has no subscriptions; the unique token hash (`store_purchases`) stops a purchase being granted twice or to another account. Product map in the new control table `store_skus`; keys come from the environment (`BAZAAR_CLIENT_ID`, `BAZAAR_CLIENT_SECRET`, `BAZAAR_REFRESH_TOKEN`, `MYKET_ACCESS_TOKEN`, `JALASE_ANDROID_PACKAGE`) and are never logged. Error codes `store_purchase_invalid`, `store_purchase_already_used`, `store_verify_unavailable`, `plan_not_found` with help article `jalase-negar-store-purchase`. Tests: `tests/test_jalase_store_billing.py` (mocked store responses). ⚠ needs lab confirmation: real responses of both stores and what `consumptionState` means (the stores document it differently, so it is not used). NOT done: an admin page for `store_skus` (insert rows by SQL for now), Bazaar subscriptions, store revenue is booked at list price.
- Added the other Jalase-Negar leftovers of this day: Jalase documents in the client panel meeting page (`GET /v1/jalase/org-menu/meetings/{id}/documents`); account deletion `DELETE /v1/jalase-negar/me` with an SMS code for the account's own number (migration 0157, `account_delete_mismatch`; content is deleted at once, no refund); at most 3 rewarded invites per sign-up IP per month; welcome SMS event `jalase_welcome` (create its template in the SMS settings, skipped when missing); admin bulk actions `change_plan` and `push` in the Users page; bank return page `GET /v1/payments/jalase-return` that opens `jalasenegar://payment/result`. Tests added for each; the full backend suite was run at the end of the day.
- Added linking a personal Jalase-Negar account to a SedaSanj organization (migrations 0154, 0155): `POST /v1/jalase-negar/link` swaps the organization's pairing code for an organization device key (returned once; the pairing code is kept if linking fails), `GET /v1/jalase-negar/link` lists links, `DELETE /v1/jalase-negar/link/{id}` revokes the key (data already sent stays in the organization). Only SedaSanj organizations can be linked (`link_invalid_target`), once per organization (`link_already_exists`). New table `jalase_account_links` (control plane) and `jalase_menu_hidden` (per organization, row-level security). The client panel menu now lists each Jalase-Negar category the organization has documents in (`GET /v1/jalase/org-menu`, shown as `/meetings?output_type=<code>`; the built-in minutes category keeps the old item), the meetings list takes an `output_type` filter, and org admins can hide or show a category on the new page «منوی جلسه‌نگار» (`PUT /v1/jalase/org-menu/{code}/hidden`). Help article `jalase-negar-link-organization` with the three new error codes. Tests: `tests/test_jalase_links_postgres.py`; `npm run build` passes for the client panel; NOT tried in a browser. Also added `POST /v1/jalase-negar/link/{id}/import` (migration 0156, error `import_document_purged`): copies chosen finished personal meetings with their text and finished documents into the organization, originals stay, a second import of the same meeting is reported as already imported, and one purged meeting refuses the whole request before anything is written; and the `linked` filter in the admin Users page (also for bulk actions). Not done: viewing the documents themselves in the panel meeting page (the menu item opens the meetings list filtered by category).
- Added Jalase-Negar gamification (migrations 0152, 0153): levels and XP derived from the user's meetings (10 XP) and finished documents (5 XP), admin-managed badges (`jalase_achievements`, eight seeded: first meeting, five and twenty meetings, first and ten documents, three categories, two and four week streaks) that pay gift tokens as `token_grants` with source `reward` (60-day expiry) limited per month to `jalase_reward_cap_percent` of the plan allowance (default 20, 0 turns gifts off but keeps badges), and friend invites (`GET /v1/jalase-negar/invite`, `POST /v1/jalase-negar/invite/redeem`; both sides get `jalase_invite_tokens`, default 20,000, only within 7 days of sign-up, once per account, at most 10 rewarded invites per code per month). App routes `GET /v1/jalase-negar/progress` (also awards badges just reached); admin routes `/v1/admin/jalase/achievements` and the page «نشان‌های جلسه‌نگار»; the two settings are in Settings → Models. New error codes `invite_invalid`, `invite_not_allowed`, `invite_disabled` with a help article. SedaSanj plan versions keep their annual-only contract: Jalase-Negar plan versions have their own `POST /v1/admin/commerce/plans/{code}/jalase-versions` with a required monthly price. The badge rewards, the 20% cap and the invite amount are starting guesses; invite abuse beyond the per-account and per-code limits (for example many phones) is NOT prevented. Tests: `tests/test_jalase_rewards_postgres.py`; NOT tried on a phone.
- Added Jalase-Negar paid plans and usage shown as hours (migrations 0150, 0151): monthly plans `jn_bronze` 280,000, `jn_silver` 480,000 and `jn_gold` 680,000 toman (editable in the admin Plans page, which now has a product filter, a product field and a monthly price), a real monthly token allowance on every plan including `jn_free` (it was unlimited by mistake), product-scoped token packs (`token_packages.product`, editable in the admin), and app routes `GET /v1/jalase-negar/plans|usage|token-packages`, `POST /v1/jalase-negar/orders|token-orders|orders/{id}/pay`, `GET /v1/jalase-negar/orders/{id}`. Usage is the existing provider-reported token budget (plan allowance first, then bought tokens) converted to hours with the new platform setting `jalase_tokens_per_hour`; monthly terms are sold only for Jalase-Negar, the free plan is replaced in place by the first paid plan, and a lapsed paid month returns the account to the free plan. The allowances (0.8M, 1.6M and 3.2M tokens per month, 120k on the free plan), pack sizes and the 40,000 tokens-per-hour factor are starting guesses to calibrate from real usage. Tests: `tests/test_jalase_billing_postgres.py`, `tests/test_jalase_plans_help_content.py`; NOT tried against a real payment gateway or a live LLM.
- Added PDF and Word export of Jalase-Negar documents (`GET /v1/jalase-negar/documents/{id}/export?format=pdf|docx`, selected version only, private and never cached): the PDF uses the existing Persian renderer; the Word file is a minimal right-to-left `.docx` written in code (no new dependency, all text XML-escaped). Also applied the per-category provider and model: a type's own `llm_model` (and `llm_provider`, only `aiservice` or `ninerouter_direct`) now reaches the model client, with fields in the admin editor. ⚠ The model override sets the same runtime fields the direct-provider route uses and was not tried against a live provider; the Word file was not opened in Word, and the PDF layout was not looked at.
- Added the admin page "دسته‌های تبدیل جلسه‌نگار" (super admin): list of categories with thumbnails, create, edit title/description/menu label/order, choose or upload the thumbnail through the help media library, edit the draft prompt (mode, block instruction, main prompt, up to 8 input fields), publish, archive and version history. The built-in minutes category is shown read-only for its prompt. Not checked in a browser yet.
- Added documents of Jalase-Negar output types (phase 2 engine): tables `meeting_documents` and `meeting_document_versions` with row-level security (migration 0149), generation in the meeting worker (`generate_meeting_document` job and a reconciler for lost jobs) and app routes `POST/GET /v1/jalase-negar/meetings/{id}/documents`, `GET/PATCH/DELETE /documents/{id}`, `POST /documents/{id}/regenerate` and `/versions/{v}/select` (personal accounts only). A `summarize` type condenses long text block by block and renders a fixed layout (title, summary, sections) from the model's JSON, with one repair attempt; a `transform` type rewrites every block and joins them. Form values and the user's note reach the prompt only as a quoted USER DATA block; a document stays on the type version it was queued with; block summaries are shared between types with the same instruction. Edits and regenerations are new versions, a failed document never changes the meeting. Error codes `document_input_invalid`, `document_not_found`, `document_generation_failed` and a help article. Not done: admin page, app screens, PDF/Word export, per-type model override (`llm_provider`/`llm_model` are stored but not applied yet), usage limits per plan, and the "no retention" option.
- Added admin-managed Jalase-Negar output types (conversion categories, phase 2 catalog): tables `jalase_output_types` and `jalase_output_type_versions` (migration 0147), super-admin API `/v1/admin/jalase/output-types` (create, update title/description/menu label/thumbnail from the help media library, save draft, publish, archive; a published version is never edited, a change is a new draft) and `GET /v1/jalase-negar/output-types` for the app (published types with thumbnail URL and input fields). The built-in `minutes` type is published and locked; eight categories (counseling, hawza lecture, university notes, clean text, action list, interview, talk summary, flashcards) are seeded as drafts for review. Help article and error codes `output_type_*` (migration 0148). Not done yet: running documents of these types (generation engine, `meeting_documents`), the admin page, the app category picker, and the "no retention" option.
- Added stand-alone Jalase-Negar accounts (Phase 1, behind `jalase_standalone_enabled`): phone-number sign-up and login under `/v1/jalase-negar/auth/*` creates a personal single-user tenant (`product=jalase_negar`, `signup_channel=jalase_app`) on the permanent free plan `jn_free` (60 minutes per month, not public or sellable), issues a mobile device key (least-recently-used keys are revoked past the device limit), and serves `/me`, `/meetings` and `/meetings/{id}/minutes`. SedaSanj sign-in, plan lists and demo claims ignore Jalase-Negar accounts and plans. New admin page "کاربران" (`/v1/admin/users`) with product/channel/plan/status/date filters, CSV/Excel export, and super-admin bulk actions (suspend, unsuspend, grant credit, SMS from an approved template) restricted to Jalase-Negar tenants with dry-run and a 500-user cap. Migrations 0145 (product and signup-channel columns, `jn_free`) and 0146 (help articles and error codes `jalase_signup_disabled`, `bulk_action_too_large`, `sms_template_missing`). Not done yet: account deletion, bulk plan change and push, `last_active` and `linked` filters, signup-channel backfill of old rows, welcome SMS for personal accounts.
- Added the super-admin setting `jalase_standalone_enabled` (off by default, audited, toggle in Settings → Models) as the release flag for stand-alone Jalase-Negar sign-up; nothing reads it yet, so behaviour is unchanged. Also corrected the latest-migration note in AGENTS.md to `0144_site_scripts_help`.
- Fixed smart text correction failing the whole call with `correction_validation_failed`: a single invalid segment (changed number, empty text, repetition) now keeps its original text and is flagged uncertain; the call fails only when most segments are invalid, and the error now lists each model's reason.
- Changed smart text correction so that when every model returns invalid output the call keeps the original ASR text (all segments flagged uncertain, reason stored in revision metrics `correction_fallback_reason`) and continues to analysis instead of stopping with `correction_validation_failed`.
- Added a strict `json_schema` response format (fixed segment count, ids and field names) to direct 9Router text correction; if the model or provider rejects it, the request is repeated once with plain `json_object`. The AISERVICE 9Router client does the same fallback on HTTP 400/422.

## 2026-11-14 — AMINAZADI

- Changed production deploys to build each image once: compose services now carry content-hash image tags and the new `scripts/deploy.sh` builds only the images that are missing (unchanged code builds nothing, changed code gets a new tag), then starts with `--no-build`. The client and admin build stages now run on `node:24-alpine`; the API, workers, emotion worker and Postgres stay on Debian because torch, aapt2/apksigner and the existing database collation do not work on Alpine/musl.

- Added super-admin settings for separate public-site and customer-panel head/body scripts, with password and two-factor verification, metadata-only auditing, validated script tags, CSP-compatible same-origin delivery for inline code, and document reloads when crossing scopes.

- Changed the public quick-demo button to a transparent background with red text, only a moving red perimeter segment and a subtle hover tint.

- Standardized public dialog close controls with 24px icons and 44px click targets, replacing font-dependent close characters.

- Added a Jalase-Negar download dialog on the landing page: the button opens a dialog listing the Android APK, Windows and macOS installers and store links (Bazaar, Myket, Google Play, App Store, Anardoni, SibApp); when only the Android APK exists the button downloads it directly. New public `GET /v1/jalase-negar/downloads` and `GET /v1/jalase-negar/desktop/{id}/download`, super-admin `store-links` and `desktop-builds` endpoints, an admin page "دانلود جلسه‌نگار", migration 0143 (table `jalase_negar_desktop_builds`, help article `jalase-negar-download-dialog`).

- Changed the public navigation app label to "جلسه‌نگار".

- Redesigned the follow-up tasks page: compact two-line rows (empty fields are hidden, priority as a coloured edge), a one-click "done" checkbox, one toolbar with search, filters and refresh, and pagination shown only when there is more than one page.

- Added the admin setting "مدل تبدیل صدای تماس در حالت جلسه‌نگار" (`call_asr_model`): the Silero-VAD call transcription (Jalase-Negar flow) now runs the model the admin selects, Shenava or Whisper (Whisper Persian v4, BuzzASR, Whisper Large v3), instead of the hard-coded `shenava-koochik-v1-5-rnnt`. Empty means the general admin ASR model runs alone; the hidden Shenava primary and the implicit fallback are gone, so only `call_asr_fallback_models` adds models (organizations in Jalase-Negar mode whose general model is not Shenava now run that model). Help article `call-asr-silero` and the `call_asr_settings_invalid` article were updated (migration 0142). ⚠ Whisper speed and WER on real calls are not measured yet.

- Redesigned the account billing page: a flat red subscription alert banner, the subscription card with a status chip and a five-cell usage grid (icons and usage bars), the plan purchase moved into a dialog on the account page (plan cards with images, buyer details, payment method and order summary in one step; `/plans` now redirects to `/checkout`), and the credit ledger moved to its own page at `/account/transactions` (button in the page header).

- Made the dotted background pattern lighter across the panel (sidebar, card headers, processing cards and loading backdrop); public pages are unchanged.

- Fixed the API documentation page staying blank in production (the panel's CSP `frame-src` blocked the same-origin docs iframe) and limited the published customer API spec to an allowlist of integration routes (ingest, integration, CRM, webhooks, API keys, login/refresh, error help), so panel-only routes such as billing, signup, tasks and account data are no longer documented. The docs page now serves the ReDoc 2.5.1 bundle and favicon from the API itself (no jsDelivr or Google Fonts), so it works on networks that block third-party hosts.

- Renamed the sidebar item "جلسات" to "صورت‌جلسات" and fixed its keyboard focus ring being clipped to two lines by the accordion panel (the ring is now drawn inside the item).

- Changed the API key expiry field to the Jalali (Shamsi) date picker, blocked past dates, split the webhook list and the new-webhook form into separate cards (step form with event tiles, compact empty state), and hid pagination when everything fits on one page.

- Redesigned the integrations settings page: a 3-step guide and device list for the Jalase-negar pairing, a compact empty state instead of the large illustration for API keys, and a step-by-step new-key form with access tiles, optional limits and a summary footer (behaviour unchanged).

- Fixed the credit top-up slider flooding the API (rate limit exceeded while dragging): quote requests are now debounced and cached, the payment-method list follows the amount only after it settles, and the duplicate settings request was removed.

- Changed ready credit packages to be priced only by the organization's plan per-minute price (minutes × plan rate, plus tax) instead of a separate stored package price, so packages and custom minutes always agree; the panel and the order API use the same calculation.

- Changed the sidebar groups so "مدیریت تماس‌ها" is open by default and groups open and close independently (the group of the current page still opens on navigation).

- Redesigned the credit section of "اعتبار و اشتراک": a balance hero with a segmented plan/prepaid usage bar and percentages, a stepper, logarithmic slider and chips for custom minutes, a live price summary, and a gateway-unavailable state with support and retry actions; added an "AI tokens" tab next to the speech-minutes top-up (token packs embedded in the same card, token balance in the balance card, a clear state when no pack is defined), fixed the slider being hidden by the global panel input background, and replaced the blue focus ring and accents on checkout fields with the panel green.

- Fixed the sidebar hover/active highlight being shifted sideways in minimal mode when the menu list scrolls (right-to-left left-side scrollbar), and kept the single-item overview group outside the accordion.

- Added musical hover sounds for the sidebar highlight: each menu item plays a soft note of a pentatonic scale (kalimba, marimba or celesta timbre, light reverb), selectable by clicking the sound button next to the collapse button, which also cycles to "silent"; the choice is stored in the browser and sound starts after the first click or key press on the page.

- Changed the panel sidebar groups into an accordion: one group is open at a time, the group of the current page opens automatically, and in minimal (icon-only) mode all groups stay visible.

- Added a sliding hover highlight to the panel sidebar: one rectangle now glides between menu items on hover and keyboard focus (instant first appearance, disabled for touch, shortened under reduced-motion), with a gradient fill, an edge marker, a slight overshoot and a small inward nudge of the hovered item; the active-route marker now glides to the new item on navigation.

- Fixed extra empty space at the bottom of the bulk-selection bar: the status line is now rendered only while an action is running or has a result.

- Fixed clicking the selection-checkbox cell (including the space around the checkbox) opening the call or meeting; clicks and key presses in that cell no longer trigger the row link.

- Fixed horizontal scrolling on the contact page: the hidden spam-trap field was positioned 10000px off-screen to the left, which extends the scrollable area in right-to-left layouts; it is now clipped in place.

- Changed the landing use-case node labels to "سازمان‌های دولتی", "تیم فروش" and "مرکز درمانی".

- Fixed hover pausing the typing animation on the landing use-cases section and the login/signup aside: hovering now only prevents moving to the next slide or message, while text already being typed finishes.

- Fixed the organization dashboard flashing skeletons every minute: the session refresh no longer replaces an unchanged session, the dashboard request depends on a stable permission key, and a refetch keeps the previous result on screen (dimmed) instead of showing skeletons again.

- Fixed emotion image builds failing on incomplete package mirrors by applying ordered index fallback to pinned build tools and local PyTorch wheel dependencies, with actionable `SS-DEP-0001` diagnostics.

- Added Persian help articles for all 22 `TENANT_DB_*`, `TENANT_BACKUP_*` and `TENANT_RESTORE_*` error codes (migration 0141), Prometheus metrics and six alerts for failed or stuck tenant database migrations, backups and restores, and a runbook section.

- Added restoring an organization database from the admin panel: pick a verified backup, stage and verify it in a scratch database, then confirm to swap it in with automatic swap-back on failure (migration 0139, `TENANT_RESTORE_*` codes, password and two-factor confirmation).

- Completed the plan/payment/usage hardening: retranscribe, transcript correction, call and meeting reanalysis and coach regeneration now require an active subscription and tokens; a sweep settles finished meetings whose billing failed and frees holds of dead meetings; provider usage is recorded even when the answer is unusable; the assistant quota lock is held only for the check; negative credit balances are forbidden by a database check; purchasable LLM token packs (customer purchase, taxed order, refund that takes back only unused tokens, admin package page and manual token grants with a per-organization token meter); a billing banner for expired, grace, low-credit and no-token states; tax-inclusive package prices in the credit checkout; a plan chooser for trial and expired organizations; and the change-plan page no longer keeps a stale order (migrations 0136–0138, 0140; help articles `payment-failure-codes`, `token-packs`).

- Fixed customer and admin panel gaps: expired, canceled and grace organizations now get a renew/buy action and a plain next step, pending-payment organizations are pointed at the order to pay, the payment result page ends with a clear message when the bank confirmation stalls, the pay button cannot be double-submitted and shows mapped Persian errors, the admin organization page shows a load error instead of spinning forever, and the dashboard monthly revenue is net of refunds completed that month.

- Added event SMS notifications through admin-managed SMS.ir service templates: welcome after signup, payment success, renewal due, trial ending, grace and expiry, plus 80% / 95% / exhausted alerts for plan minutes and LLM tokens, each sent once per quota window with an idempotent delivery log, a timeout never retried, and an admin tab "قالب‌های پیامک" with test-send and delivery list (migrations 0133, 0135; error code `sms_provider_error`; help article `sms-notifications`). Not run against the real SMS.ir service.

- Fixed restored tenant databases failing every Apache AGE graph query (`graph with oid N does not exist`) by re-linking graph ids after pg_restore, in the staging restore tool and in `restore.sh` / `restore_tenant.sh`; restore now also verifies the graph.

- Added on-demand tenant database backups (admin button, worker picks requested backups first) and stable `TENANT_BACKUP_*` error codes with the real pg_dump reason shown on the organization databases page (migration 0134).

- Added a real-PostgreSQL backup round-trip test (dump, seal, unseal, restore, vectors and graph) that runs when `TENANT_BACKUP_TEST_URL` is set.

- Added a per-plan monthly LLM token budget (`llm_monthly_tokens`, empty = unlimited) measured only from provider-reported usage; tokens above the plan allowance are taken from token grants, new AI work is refused with `token_quota_exceeded` once both are used up (migrations 0131 and 0132).

- Added the token meter to the customer subscription panel and the token limit to the admin plan form, plus a super-admin endpoint to grant tokens to an organization.

- Fixed refunds of taxed credit orders taking the gross amount back from the toman balance; only the net share credited at purchase is now revoked.

- Fixed a stale subscription order being able to silently downgrade a plan bought after it; it is now left unapplied and flagged `needs_attention` for staff.

- Fixed plan upgrades granting the new plan's full minutes on top of the upgrade difference on the first later call; the window's base credit is now issued first.

- Added an admin filter and badge for payments the bank accepted but the platform could not apply (`needs_attention`).

- Added a sweep that returns credit held by calls whose upload never finished (6 hours, `ingest_abandoned`).

- Fixed knowledge-base embeddings through aiservice not being recorded in the AI usage ledger.

- Fixed a replayed bank reference (`RefNum`) being able to pay a second order; the second attempt now fails with `bank_reference_reused` and a unique index (migration 0129) backs it.

- Fixed paid orders that failed to apply being lost: the attempt now stays `pending_verification` with `fulfill_failed:<error>` and is retried by the payment sweeper instead of rolling back silently.

- Fixed plan minutes only appearing after the next call; they are now granted the moment a subscription payment is fulfilled.

- Fixed permanent (legacy) subscriptions crashing renewal payments; a new purchase is refused up front and the term math no longer overflows year 9999.

- Fixed paid plan upgrades that could not be applied showing "activated"; the receipt now says the change was not applied, flagged `needs_attention`.

- Fixed orders cancelled during payment still being fulfilled by a late bank callback, and made stopping a subscription now end its unused plan minutes while keeping prepaid credit.

- Fixed deleting a call or all tenant data destroying held credit; held reservations are released first.

- Fixed voicemail ingest running with no subscription check.

- Fixed AI token usage being dropped for durable analysis steps, transcript correction, scoring, coaching, assistant and scheduled-report jobs by setting the tenant context, and streamed chat now requests provider usage (`include_usage`).

- Fixed organization database migrations failing with `plans_code_key` by reconciling seeded plans with the control database before copying, in both the cutover copy and the global reference sync.

- Added a preflight to organization database provisioning that checks the encryption key, worker/schema head match, database reachability and the vector and age extensions before touching any database.

- Replaced raw SQL error dumps on the organization databases page with stable `TENANT_DB_*` codes, a Persian message and next action; stored details no longer contain SQL, parameters or DSNs (migration 0130).

- Made organization database retry reset the attempt budget and error, and added a retry-all-failed action.

- Added page-scoped multi-selection and permission-aware bulk deletion, reanalysis and processing retries for calls, voicemail and meetings, with confirmation, progress and per-item failure reporting.

- Added an articles and tutorials sidebar entry for every client-panel role and adapted the existing searchable help center and article pages to the panel layout.

- Right-aligned the logo in the expanded panel sidebar header.

- Reduced mobile landing spacing, removed inherited app-section padding, and made app features, app actions, feature cards, security cards and article cards horizontally scrollable.

- Swapped the Jalase-Negar download copy and phone illustration on desktop while preserving the mobile layout.

- Refreshed the trial, bronze, silver and gold plan artwork with refined transparent illustrations and optimized WebP assets.

- Added dynamic help-center categories, a Persian-month archive (`GET /v1/help/archive`, `month` filter), numbered pagination and uniform article cards with category and date to the public help center.

- Simplified the default article thumbnail to a minimal transparent missing-image symbol.

- Replaced the default article thumbnail with transparent office artwork matching the existing site illustrations.

- Simplified article cards to solid borders and compact padding, refreshed default artwork, and converted related articles to a responsive RTL carousel with navigation controls.

- Enlarged article-card border dashes and added an illustrated fallback for missing or unavailable article thumbnails in public cards and lists.

- Fixed ambiguous asyncpg parameter types when seeding the article thumbnail guide in migration 0127.

- Added optional image-library thumbnails to article editing and public article cards, lists and pages, with image validation and deletion protection.
- Changed landing article card borders to dashed.

- Redesigned the landing use-cases section as an auto-rotating, typed, layout-stable panel (no height shift between industries) with a progress ring around the active node, a labelled hub with two-way signal pulses on the active branch, and a clearer active node; renamed it to «چرا به صداسنج نیاز دارید؟», removed the source lines, and retitled the satisfaction section.

- Added a hand-drawn down arrow beside section headings, enlarged heading sizes, centered the mobile hero and footer credit, moved the mobile menu icon beside the logo, and restyled the quick-demo button like the hero button with the label «تست صداسنج در کمتر از ۶۰ ثانیه».

- Removed the extra yellow line beneath the awareness rocket while preserving its flame.

- Reduced the hero trial button size and pointed the features link arrow downward.

- Updated the hero trial button label to a 60-second SedaSanj trial, removed its play icon and applied a red background with white text and a matching animated border, including on hover.

- Restyled the hero features action as a simple link and enlarged the free trial button with a 3px SVG perimeter highlight moving at uniform speed once per second, a single soft highlight trail and reduced motion support.

- Illustrated the awareness section edges with matching flowing smoke trails, a rocket above and a mirrored trail without a rocket below, with responsive spacing around its content.

- Redesigned public pricing cards with compact artwork, inline annual pricing, readable feature lists, featured plan badges and a distinct free trial action.

- Reduced the landing hero height to a bounded responsive section instead of filling the viewport, with content-driven height on mobile.

- Added icons to public navigation links and redesigned the panel entry button with a solid green background and a directional arrow.

- Added a sticky public navigation header that hides on downward scrolling and returns on upward scrolling, while keeping open menus and keyboard navigation visible.

- Replaced Markazi Text with locally hosted Vazirmatn throughout public headings, help content and the admin editor; normalized responsive heading sizes and fixed hero title specificity.

- Added help articles and error rows for `asr_provider_unreachable` and `llm_provider_unreachable` (migration `0126_provider_unreachable_help`).
- Added `ASR_WORKER_MAX_JOBS` (`asr_worker_max_jobs`, default 4) so the number of concurrent ASR jobs per worker is configurable instead of fixed in code.
- Added feature labels (`assistant`, `meeting`, `coach`, `scheduled_report`, `analysis`) to the AI token ledger entry points.

- Changed job retry so a provider outage or rate limit (`*_provider_unreachable`, `*_provider_rate`) parks the job and retries every 60 seconds without using an attempt, for up to 24 hours from the job's creation; after that the normal retry policy applies. A long aiservice outage no longer fails calls that are already in processing.

- Changed the ASR client to reattach to an existing aiservice task after a lost poll: the idempotency key is now derived from the audio hash and options instead of a random value, polling survives transient errors (network, 429/5xx with `Retry-After`) for up to `VOICESANJ_POLL_OUTAGE_TOLERANCE_SECONDS` (default 300) before failing with the retryable `asr_provider_unreachable`, and time spent queued at aiservice (`VOICESANJ_QUEUE_WAIT_TIMEOUT_SECONDS`, default 21600) no longer counts against the processing timeout. A failed task left behind a reused key is replaced by a fresh submission.

- Added an exact AI token ledger (`ai_usage_events`, migration `0125_ai_usage_events`, tenant RLS): input/output tokens reported by aiservice and 9Router are recorded for chat, tools, streaming, ASR, correction, decision and embedding calls; ASR also stores audio seconds. Missing provider usage is stored as `unavailable`, never estimated, and retries are deduplicated per provider task.

## 2026-11-11 — AMINAZADI

- Fixed the admin tenant list returning 500 (`tenant database is not ready`) when any one tenant database is not in the `ready` state; that tenant now shows the platform default price and a `tenant_list_database_not_ready` warning is logged.
- Fixed tenant database provisioning failing with `duplicate key value violates unique constraint "plans_code_key"`: plans and plan versions seeded in the new tenant database under other ids are removed before the control-plane plans are copied in. Retry the migration from the admin panel for tenants stuck in `migration_failed`.

## 2026-11-08 — AMINAZADI

- Fixed assistant answers from local AISERVICE models never reaching the panel: the synchronous chat route now waits up to `VOICESANJ_SYNC_READ_TIMEOUT_SECONDS` (default 120 s, was 30 s), native tool calls report `llm_provider_timeout` instead of a raw `ReadTimeout`, and a timeout is no longer retried through a second slow call.
- Fixed `ValueError` shown to users when a small local model answers in plain text instead of JSON; plain prose is now accepted as the answer.
- Added error `assistant_model_no_tools`: a file request answered with prose and no export tool call is rejected instead of showing a made-up "file is ready" reply. Added Persian help articles `assistant-model-no-tools` and `ai-local-model-timeout` (migration 0124) and an admin hint that recommends the durable route for local models.

## 2026-11-07 — AMINAZADI

- Added an admin-managed address to the public footer (Settings → Site settings → footer content); empty hides it. Added the Persian help article `footer-address` (migration 0123).

## 2026-11-06 — AMINAZADI

- Added admin-managed Eitaa, Bale, Telegram, Instagram, Aparat, and YouTube links with local brand icons beneath the public footer description.

- Simplified the Jalase-Negar landing section by removing the Android subtitle and release details, revising the description, and aligning the app icon with the phone preview corner.
- Fixed the Jalase-Negar APK upload showing the wrong-password message when the admin session had expired; it now asks the admin to sign in again.
- Added super-admin settings (Content → «معرفی صداسنج در جلسه‌نگار») for the Jalase-Negar "meet SedaSanj" drawer: text, optional https video, button label and link (default https://sedasanj.ir), delay in days; public read at `/v1/jalase-negar/android/sedasanj-intro`.
- Added the Persian help article `jalase-negar-sound-events` (migration 0121) for bracketed sounds in Jalase-Negar transcripts.

- Added super-admin Jalase-Negar push campaigns with audience targeting, scheduling, Firebase settings, and delivery history.

- Removed the title above the public footer logo and its editor field.
- Expanded the public footer copyright and added a linked ROBOLINK credit on the left.
- Added authenticated gzip organization archives with legacy import, attendee data, integrity checks, and verified FTPS transfers.
- Added independently scheduled tenant database backups with verified downloads and isolated restore.
- Added signed gzip disaster-recovery generations with deduplicated encrypted objects and isolated full restore.
- Improved assistant responsiveness with a dedicated interactive queue, indexed lookups, shared query embeddings, batched indexing, deferred chat titles, and bounded event retention.
- Added the Seda Sanj logo and `sedasanj.ir` to the footer of every printed or downloaded PDF document (browser print, client PDF download, server report/meeting PDFs and assistant PDF exports) and removed the border around the document body in print and PDF.
- Added speaker names to the live transcript in the Jalase-Negar landing page preview.
- Fixed the six SMS/two-factor code boxes (password change, phone sign-in) rendering without a border; each digit box now has a visible border and focus ring.
- Added ASR benchmark tooling for Jalase-Negar: `asr_eval.py` now reports substitutions/deletions/insertions, hallucination on non-speech clips, cpWER for speaker-labelled references, RTF/latency from an optional sidecar, and separate `compare` gates for `clean` (no regression) and `noisy`/`overlap`; the new `asr_augment.py` builds seeded noisy (SNR 20/10/5/0), reverberant and overlapped (0/10/20/40%) clips with a matching manifest.
- Added paired-bootstrap confidence intervals to `asr_eval.py compare` (`--bootstrap`, `--require-better`, `--clean-max-ci-upper`) so a change is accepted only when its 95% interval is wholly better, and an `identical` command that passes only when the normalized text matches on every clip, for speed-only changes.
- Added quiet copies (`--quiet`, default 20 and 30 dB down), a noise-only clip that counts hallucinated words (`--noise-only`) and `--keep-originals` to `asr_augment.py`, plus the `quiet-N` and `noise-only` tags in `asr_eval.py`.
- Added tenant storage reports with registered usage, pending audio cleanup, and staff-only database and object-store measurements.
- Fixed concurrent meeting audio assembly and deferred physical audio deletion until the database transaction commits and active backup reads finish.
- Fixed Jalase-Negar APK inspection in Docker deployments by installing `aapt2` and `apksigner` in the API image.

## 2026-11-05 — AMINAZADI

- Added meeting attendees: `POST /v1/meetings/sessions` accepts an optional `attendees` list (`profile_client_id`, `name`), stored in the new tenant table `meeting_attendees` (migration 0116) and returned by `GET /v1/meetings/{id}`. The minutes prompt lists them as the confirmed attendees, the web panel shows them on the meeting page, and the Persian help article `jalase-negar-meeting-attendees` (migration 0117) explains the flow and `JN-REC-0005`.
- Added a Jalase-Negar download section to the landing page that mirrors the app's recording screen, fed by the new public `GET /v1/jalase-negar/android/latest` endpoint (newest published, fully rolled-out stable APK), plus the Persian install help article `jalase-negar-android-install` (migration 0115).
- Added per-user panel section switches with server-side request enforcement, URL-aware page and settings-tab guards, live permission refresh, delegated-access limits, and role-preserving defaults.
- Protected the original organization administrator against deletion and role or access changes in the UI, API, and PostgreSQL, with persistent ownership and migrations 0113–0114.
- Blocked every edit of the primary organization administrator by other members (profile fields, password reset), not only role, access and deletion.
- Fixed horizontal overflow in member dialogs, including long account emails and permission controls, and reused the project switches in responsive member creation and editing.

- Added the missing nullable user panel-permissions migration to prevent OTP verification and identity projection failures after upgrading the user model, while preserving existing role defaults.

- Fixed the oversized OTP step title in the phone sign-in dialog on the landing page (the marketing heading rule overrode the dialog heading size).

- Changed password updates to verify the shared six-digit OTP input before displaying new-password fields, with automatic verification, retry handling, and preserved two-factor checks.

- Fixed the password verification countdown ring rendering as a square under the panel's zero-radius styles by drawing its track and progress with SVG circles.

- Added audited role editing for admin staff with password/TOTP verification and self-change protection, organization-member role selection with quota checks, and synced PBX extension dropdowns with custom values in member creation and editing.

- Matched the password-change card header, content spacing, and responsive illustration layout to the two-factor authentication card.

- Fixed minimal sidebar navigation to dismiss tooltips on activation and route changes, ignore touch hover, and preserve keyboard-only focus hints.

- Matched credit top-up tabs to the shared right-aligned, square green panel tabs while preserving URL selection and keyboard navigation.

- Removed the PBX connection and historical call review section from the extensions page, including its unused client component and requests.

- Added an illustration and a live resend countdown ring to the profile password-change card; the resend button re-enables when the timer ends.

- Moved report runs into standalone document pages with meeting-style icon actions, URL-backed detail tabs, isolated polling, legacy-link redirects, and preserved archive filters.

- Unified rich text editor typography with published help, release notes, and document rendering; matched editor toolbars and dialogs to the panel and loaded local fonts inside editing frames.

- Aligned scheduled report archive and scheduling tabs to the right while preserving URL selection.

- Fixed API startup with an empty or whitespace-only `ML_PUBLISHER_TENANT_ID`; publishing remains disabled with `ml_publish_forbidden` until a valid tenant is configured.

- Moved meeting audio playback into the header alongside accessible icon buttons for navigation, PDF download, printing and sharing; aligned meeting tabs to the right while preserving URL selection.

- Integrated speaker sync, automatic Android updates, and the ML registry with main; sequenced migrations 0106–0111 while preserving deployment security settings.
- Added server-side speaker profiles for Jalase-Negar: people and encrypted voiceprints with owner/organisation visibility, consent records, optimistic versions, tombstones and a commit-ordered change feed for cross-device sync.
- Added overlap and speaker-confidence fields to meeting segments and speaker-to-profile links on meeting speakers, keeping existing transcript hashes unchanged.
- Added the speaker error codes and Persian help articles, and the `VOICEPRINT_ENCRYPTION_KEY` setting.
- Added staged rollout (`rollout_percent`), a forced minimum build (`min_supported_version_code`) and a stable/beta channel to Jalase-Negar releases, with a deterministic bucket from the app's anonymous install id and the matching admin fields.
- Added an anonymous, rate-limited install-result report endpoint, the `cbi_jalase_negar_update_install_total` counter, the `update_checksum_mismatch`, `update_downgrade_rejected` and `update_install_blocked` codes and their Persian help articles; integrated migrations follow the existing main schema.
- Added an ML model registry in the main MinIO (`ml-models/`): GPU servers publish ONNX models with an `ml:publish` integration key (platform tenant, IP allowlist, rate limit, server-checked SHA-256, idempotent per kind and version), the `latest` channel keeps one copy, the `champion` channel keeps the previous version for `ML_MODEL_PREV_RETENTION_HOURS` unless pinned, and staff download models from the admin panel with Range support and audit.
- Added super-admin promote, rollout, pin, revoke and delete actions for models, the `ml_model_*` and `ml_publish_forbidden` error codes with Persian help, an orphan sweeper, and `scripts/create_ml_publisher_key.py`.
- Replaced assistant export cards with inline file links and type icons in full and quick chats; moved expiry feedback to click-triggered toasts and removed mandatory expiry notices.
- Matched meeting and report document headers to call details, centered single-line meeting tabs, hid completed processing timelines, and replaced transcript chat bubbles with readable speaker sections.
- Added Persian rich text editing for minutes and report runs, fixed bottom save actions, optimistic conflict protection, role checks, and audited saves.
- Matched browser print and downloadable PDF document styles, including local fonts, tables, live edits, and original charts; added PDF file sharing with a download fallback.
- Added document editing, sharing, and concurrent-edit recovery help content in migration 0105.
- Added expiring email verification and password reset links for organization members.
- Added an organization user editor for display names, mobile numbers, and extensions, with a URL-backed member selection.
- Restricted platform-shaping staff actions (staff management, tenants, plans, gateways, refunds, settings) to `super_admin`, read the staff role from the database on every request, and added a test that fails when a mutating admin route lacks a role check.
- Fixed signup verification codes so failed attempts are committed and capped, added rate limits, and made a verified code single use.
- Required the current password and an SMS-verified new number to change the profile mobile number.
- Made production refuse to start without a valid `PLATFORM_SECRETS_KEY` or when `JWT_SECRET` equals `API_KEY_PEPPER`, and limited debug verification codes to explicit local runs (`ALLOW_INSECURE_DEV`).
- Switched arq job serialization from pickle to JSON for the API and every worker, and put a password on Redis in `deploy/compose.yml` (new required `REDIS_PASSWORD`; drain the queues before deploying).
- Added CSP, HSTS, framing, nosniff, referrer and permissions headers to the web server, plus a header connection limit and sitemap escaping.
- Stopped organization import uploads from holding a database connection while streaming, and added stall and total-time limits.
- Verified SMTP certificates and refused to send SMTP credentials without TLS.
- Blocked the carrier-grade NAT range in the webhook URL guard, and validated `X-Request-ID` and bounded the metrics path label.
- Stopped echoing token parser details in authentication errors.
- Moved the browser panels' refresh token into an HttpOnly, SameSite=Strict, path-scoped cookie (opt-in with `X-Auth-Transport: cookie`; the body token still works for the mobile app), kept the access token in memory only, and migrated existing localStorage sessions on first refresh.

- Moved organization backup and restore history to a dedicated page with URL-backed filters, downloads, and links to resume restores.
- Matched organization data section headings to the panel's dotted title bands.
- Moved Jalase Negar pairing and device management from the profile to Account Settings for all user roles.
- Added profile password changes verified by SMS and the account's configured second factor.
- Enabled password sign-in with a mobile number or email address.
- Added encrypted organization archive downloads and additive cross-organization import with relationship remapping, member review, and media recovery.
- Added daily and weekly organization backups with FTP and FTPS delivery, connection testing, and persistent run history.
- Redesigned the organization data tab with responsive backup, import, and history panels.
- Displayed the next automatic backup in the organization time zone and refreshed it after the scheduled time.

## 2026-11-04 — AMINAZADI

- Fixed organization archive help article slugs and their error-code links so migration 0102 satisfies the help-center slug constraint.
- Added run-specific Persian titles and database-backed charts to the scheduled-report archive, with all twelve supported chart types available in report criteria.
- Added private A4 PDF downloads and print layouts for scheduled reports and selected meeting minutes, with the bundled Persian font and SedaSanj branding.
- Fixed Quick Demo microphone requests on QR and same-device paths, added browser permission diagnostics and recovery guidance, and deferred one-time QR sign-in until the recording is sent.
- Added manual recording when guide playback is blocked and byte-range support for the guide audio on iOS.
- Preserved the Quick Demo recording device across authentication changes so QR uploads keep their result handoff.
- Added opt-in Silero call transcription with tenant overrides, a telephony threshold, independent ASR failover and per-revision engine identity.
- Preserved speaker roles and timestamps in raw and corrected call transcripts, including outbound and mono recordings.
- Added a terminal no-speech error with Persian help, rollout metrics and alerts.
- Aligned the default archive upload limit with the module and Compose at 512 MiB.
- Added a tenant-scoped, paced retranscription command with dry-run and repeatable campaign IDs.
- Changed `PUT /v1/meetings/{id}/transcript` to accept an edited text for a completed text meeting: different text replaces the stored `device_asr` segments, queues a new minutes version without billing again and audits `meeting.transcript_edit`; identical text is still a replay, and a meeting that is processing or closed answers `meeting_closed` (409). Extracted `_begin_minutes_rebuild`, shared with `POST /reanalyze`.
- Added a download button next to the Meetings filters that streams the latest published Jalase-Negar Android APK from the admin release catalog.
- Added text-only meetings: migrations `0095_meeting_text_ingest` (`meetings.input_kind` / `transcript_sha256` / `transcript_received_at` / `asr_identity`, `device_asr` segment source, `meeting_minutes.provider` / `prompt_sha256`, RLS table `tenant_ai_instructions`) and `0096_meeting_text_help_content` (help articles `meetings-send-transcript`, `meetings-custom-instructions` and pages for the three new error codes). `POST /v1/meetings/sessions` accepts `input_kind`, `PUT /v1/meetings/{id}/transcript` stores the app's transcript idempotently by SHA-256, `finish` on a text meeting clamps the duration (`meeting_max_duration_ms`, 12 h), queues the minutes and, when the app uploaded audio chunks, requires all of them. Text meetings still accept audio chunks for playback only: they are stored but never queued for transcription. New error codes `meeting_transcript_missing` (409), `meeting_transcript_invalid` (422), `tenant_instructions_too_long` (422).
- Added the `worker-meeting` service (arq queue `q:meeting`): `reanalyze_meeting_minutes` builds professional Persian minutes from the transcript (map-reduce over long transcripts with idempotent `meeting_analysis_steps`, one JSON repair, deterministic Markdown rendering, billing settled on the meeting duration and released on terminal failure) and a 5-minute reconciler requeues stuck meetings. `transcribe_meeting_chunk` is a logged no-op: audio meetings from older app versions are deprecated and are not processed. Wired into compose, the API image, Prometheus, `dev.sh` and the backup writer list.
- Added the `assemble_meeting_audio` worker job (`services/meeting_audio.py`): after `finish` it joins a text meeting's uploaded chunks into one WAV (`full.wav`, attached as `meetings.audio_id`, the file the panel streams with `Range`) and deletes the chunk copies; the 5-minute reconciler requeues meetings whose chunks were never joined.
- Added the `meeting` capability to platform settings: choose AISERVICE or 9Router direct, route, model name, block size and the main minutes prompt (`meeting_prompt`, restorable to the packaged default) in the admin Settings page.
- Added custom AI instructions for the coach and for meetings: `GET/PUT /v1/org/ai-instructions` (org admin) and `GET/PUT /v1/admin/tenants/{id}/ai-instructions` (staff), up to 8000 characters per scope, appended to the base prompt inside an untrusted-context boundary so the JSON output contract stays in code; the coach's `prompt_hash` now covers the organisation text. UI: new "دستورهای هوش مصنوعی" tab in the org panel account settings and a card on the admin tenant page.
- Changed the org panel meeting detail to render the server-built minutes (`content_md`) and to show "preparing minutes" for text meetings; `MeetingMinutesOut` gained `provider` and flat `summary` / `decisions` / `action_items`.

## 2026-11-03 — AMINAZADI

- Fixed the profile page crashing when loading the meeting app device list.

## 2026-11-01 — AMINAZADI

- Added the Meetings backend (plan steps S1–S3): migration `0093_meetings` (tables `meetings`, `meeting_chunks`, `meeting_segments`, `meeting_chunk_speakers`, `meeting_speakers`, `meeting_analysis_steps`, `meeting_minutes`, `meeting_events`, control-database `meeting_pairing_codes`; `api_keys.user_id`/`kind`; `meeting_id` on `credit_reservations` and `ledger_entries`; `credit_reservations.call_id` now nullable) and the `/v1/meetings` API: one-time pairing codes swapped for a personal `meetings:write` token (`kind='mobile'`, at most 5 active devices, hash-only storage, revocable), idempotent sessions by `client_meeting_id`, chunk `PUT` idempotent by `(meeting_id, seq)` and SHA-256 with WAV PCM16/16 kHz/mono validation and the tenant's `audio_retention_days`, status, finish (lists `missing_seqs`), cancel, and the panel list/detail/audio (`Range`)/PATCH/DELETE/reanalyze/retry/minutes routes visible to the owner and `org_admin`. Credit is reserved in 1800 s blocks (`billing.reserve/settle/release` accept `meeting_id`) and settled once on the recorded length. Added the 11 `meeting_*` error codes (`ApiError` can now carry extra body fields), rate limits `rate_limit_meeting_chunks_per_minute` and `rate_limit_meeting_pairing_per_minute`, the `meetings:write` scope (kept out of integration keys, which also no longer list or modify mobile tokens) and the chunk metrics. Migration `0094_meetings_help_content` seeds the help articles (`meetings-overview`, `meetings-connect-app`, `meetings-processing-states`) and one article plus `help_error_codes` row per `meeting_*` code. Workers (S4–S6) and alerts are not part of this change.

- Added the Meetings pages to the org panel (plan step S7): `/meetings` list (filters `q`, `status`, `owner_id`, `from`, `to`, `page`, `page_size` in the URL, 3-second polling while a meeting is receiving or processing, refresh slot, delete confirmation) and `/meetings/:meetingId` detail with `?tab=minutes|transcript|speakers`, processing card and timeline, speaker turns via `ConversationBubble` (accent colour per speaker for more than two speakers), click-to-seek on the audio player, speaker rename and title edit dialogs, minutes with decisions and action items, text downloads and an overflow menu (reanalyze, retry, delete); added the "جلسات" navigation item and the "اتصال اپ جلسه‌نگار" profile card (one-time pairing code, QR, downloadable `sedasanj.jalase-negar.config` file, device list and revoke). Coded against the `/v1/meetings` contract before the backend landed. `OverflowMenu` and `ProcessingTimeline` moved out of `CallDetail` into shared components; `ProcessingCard`, `AudioWaveformPlayer` and `ConversationBubble` gained optional props with unchanged defaults. Helpers in `lib/meetingsHelpers.mjs` with unit tests.

- Added an illustrated empty state (new trend illustration) to the dashboard daily-trend panel when the selected metric has fewer than two days of data, instead of an empty axis grid with a single dot.

- Changed the empty states of the dashboard "needs your attention" and "goal progress" panels to the shared illustrated empty state (`PanelEmpty`): a new matching all-clear illustration (completed checklist) for no pending items and the existing goal illustration (bars and target) for no goals, replacing the plain check box and dashed box; `DashboardEmpty` now reuses the same component.

- Fixed the microphone permission prompt not appearing in the quick demo recorder and the Persian speech button: `getUserMedia` is now the first call inside the tap (no automatic start without a user gesture, no pre-awaited audio setup), a plain `{ audio: true }` fallback covers constraint failures, the 15-second hard timeout was replaced by a retry hint, in-app browsers get a copy-link notice, and denied/missing/busy/insecure/unsupported cases show distinct Persian messages; speech recognition errors are surfaced instead of failing silently. Shared helpers live in `lib/microphone.mjs` with unit tests.

- Added a voicemail messages page (`/voicemails`) reusing the calls list pinned to `call_type = voicemail`, with its own menu item and without the upload form and status filter.

- Aligned dashboard panel rows: every split row now uses equal columns and stretches its cards to the same height instead of the wide 1.35/1 ratio with top-aligned, uneven cards.

- Added a collapsible minimal client sidebar (icon-only navigation, rotated vertical logo, persisted preference, hover tooltips) and made the assistant page always use the minimal sidebar, removing its menu toggle button.

- Reordered call details so the metric cards sit above a two-column row (smart summary first, follow-up tasks second) on desktop, and removed the conversation rhythm chart.

- Removed per-minute contact CSV import throttling and the 60-second browser retry countdown so validation and import batches proceed consecutively; updated the Persian help guide.

- Hidden the analysis progress card and processing execution report on completed call details while retaining them for ongoing, failed and canceled processing.

- Moved call task creation beside the all-tasks link and grouped the shared task status selector with card header actions.

- Added Persian deployment recovery steps for migration 0091 parameter type conflicts, including rebuild commands and successful migration checks.

- Fixed migration 0091 failing with asyncpg AmbiguousParameterError by binding the task help article title, summary and plain text independently; corrected the PostgreSQL regression fixture to use the deployed VARCHAR/TEXT column types.

- Replaced dropdown arrows across client and admin native selects, searchable selects and table page-size controls with the shared Lucide chevron-down icon at a consistent 20px size.

- Replaced task call selection with the shared searchable dropdown, including server-side search and pagination, retained selection, retry feedback and native-dialog-safe menu rendering without a duplicated selection prompt.

- Fixed the table row-count dropdown with an explicit clickable trigger and a portalled, keyboard-accessible menu that stays visible above clipped tables and near the bottom of the viewport.

- Added a task follow-up workspace for organization administrators and operators with server-side filtering, sorting, counts and pagination; shared headers, filters, tables and an illustrated task-creation dialog with URL-persisted views, filters and selected tasks.
- Added manual tasks on accessible customer calls, administrator-managed assignees constrained by current call access, an in-progress workflow, immutable follow-up notes, paginated activity history and version-based concurrent edit protection.
- Updated task summaries, overdue alerts, call details and assistant exports for the expanded workflow and organization timezone; added tenant-isolated activity storage and Persian help for task conflicts and assignment errors.

- Moved the calls refresh action beside export in the search toolbar and made it an accessible icon-only button while keeping refresh state inside the table section.

- Added a calls-table refresh button that refetches the current page with its applied filters, updates only the table section, and prevents repeat clicks while loading.

- Fixed supplementary dashboard analyses with independent cards, consistent executive headers and metric tiles, contained table scrolling, balanced chart sizing and compact empty states.

- Added shared 10/25/50/100/200-row selectors to customer and admin data tables, with URL-backed pagination, saved per-screen browser preferences, first-page resets that preserve filters, matching API limits and a Persian help article.

- Removed contact CSV file-size and row-count caps and added sequential, bounded browser uploads with separate validation/import percentages, automatic rate-limit pauses, cross-batch duplicate tracking, partial-failure guidance and a Persian help article.

# Changelog

## 2026-10-31 — AMINAZADI

- Fixed Persian speech input in the assistant repeating text and repeatedly cutting out on mobile (Chrome/Android with Google speech): on mobile it now captures one utterance per tap instead of a continuous auto-restart loop, and cumulative final results re-emitted by the engine are merged instead of appended. Desktop behaviour is unchanged. Added `speechResults.test.mjs`.

- Fixed the quick-demo phone recorder hanging on "waiting for microphone access": after a QR scan the recorder no longer auto-starts (mobile browsers need a tap to show the microphone prompt and to play audio), it asks the user to tap and allow the microphone, unlocks guide playback inside that tap, and shows an actionable message if the permission prompt never appears within 15 seconds (e.g. QR opened in an in-app scanner browser). After sending, the phone shows a confirmation and the desktop page that displayed the QR continues to the call; the same-device flow is unchanged.

- Added admin management of public footer descriptions, headings, copyright and ordered navigation/legal links alongside trust badges, with shared rendering across public pages, validated HTTP/site-path destinations, audit tracking and a help article.

- Fixed the quick-demo QR link failing with "internal server error" when opened on a phone: `POST /v1/quick-demo/recording/login` read a non-existent `User.disabled_at` attribute (only `StaffUser` has it), so every first-time login from a QR scan raised `AttributeError`; the same-device flow never hit it because the user was already signed in. The organization status is still checked by `recording_session`. Added `test_qr_link_logs_in_a_phone_once`. Also reworded the same-device option on the quick-demo page in plain Persian ("همین گوشی یا کامپیوتر" instead of "دیوایس").

- Replaced every rotating spinner in the client app (demo account creation and organization sign-in, demo recording upload, quick-demo QR and same-device test, assistant socket reconnect, indeterminate call-audio loading) with the assistant's four-square `ProcessingIndicator`, now available in `sm`/`md`/`lg` sizes; removed the unused `.demo-spinner` styles.

- Rebuilt the published customer OpenAPI document from the real route table (`app/route_inspection.py`): each operation's security is derived from its dependencies (API key, user token or public) instead of its path prefix, key operations carry `x-required-scope`, 401/403/429 responses use a documented `Error` schema, and the description covers authentication, scopes, errors, pagination, idempotency and webhooks. Rate-limited responses now send `Retry-After` (also exposed to browsers through CORS). Tests in `tests/test_customer_openapi_contract.py`.

- Completed webhook management: `GET /v1/webhooks/{id}`, `PATCH` (url, events, active, description; re-enabling clears the failure counter), `POST /{id}/rotate-secret` (the old secret also signs `X-CBI-Signature-Previous` for 24 hours), `POST /{id}/test` (signed `webhook.ping`), `GET /{id}/deliveries` (status, error class, latency; `failed_only`), `POST /deliveries/{id}/redeliver` and `GET /events` (event catalog and signature recipe). Deliveries now carry `X-CBI-Delivery` (stable per webhook, event and call) and `X-CBI-Attempt`, payloads have `version: 1`, a retried notify job skips webhooks that already accepted the event, and ten consecutive failures disable the webhook and email the organization admins. Secrets are stored encrypted with `PLATFORM_SECRETS_KEY` (legacy plaintext values still work), secrets must be at least 16 characters, at most 10 webhooks per tenant, https only in production, management endpoints rate-limited, delivery log kept 30 days. Migrations `0084_webhook_management` and `0085_webhook_help_content`; the account page and a new delivery-log component expose test, log, rotate and enable/disable. Tests in `tests/test_webhook_management.py`.

- Added the integration read API for scoped API keys: `GET /v1/integration/calls` (cursor pagination; filters `from`, `to`, `number`, `external_reference`, `campaign_id`, `source`, `status`), `GET /v1/integration/calls/{id}`, `GET /v1/integration/calls/by-external/{reference}` and `GET /v1/integration/contacts/lookup?phone=`, guarded by new scopes `calls:read` and `contacts:read` with a separate read rate-limit bucket. `POST /v1/crm/outcomes` now has a typed response, optional `metadata` (20 simple keys) and `strict_match`; added `POST /v1/crm/outcomes/bulk` (up to 500, per-item results) and `GET /v1/crm/outcomes`. Ingest with an `Idempotency-Key` now answers `409 conflict_idempotency` when the same unique ID is resent with different caller or dialed numbers. Help article and error page via migration `0083_integration_api_help_content`. Tests in `tests/test_integration_api.py`; route-level isolation tests now use `tests/plan_routes.py` because FastAPI 0.141 hides route paths behind `_IncludedRouter` (the earlier assistant isolation checks had been vacuous).

- Added the `speech-telephony-adaptive` audio enhancement model so a faint caller leg is no longer lost next to a strong operator leg: each channel is measured on its own (ffmpeg `loudnorm` analysis), lifted to a target loudness with a static gain (new admin settings `audio_target_loudness_lufs`, default -20, and `audio_max_gain_db`, default 30), and peak-limited; a channel quieter than -55 LUFS is treated as silent and never amplified, so line noise is not turned into hallucinated text. The ASR worker logs `asr channel level matched` with `measured_lufs`, `gain_db` and `silent` per channel, and the ASR version identity records the target and cap. Audio preparation stays off by default and the other models are unchanged. Help article via migration `0082_audio_levels_help_content`. Tests in `tests/test_audio_validation.py`, `tests/test_dual_channel_asr.py` and `tests/test_config.py`.

- Made internal (extension-to-extension) calls first-class: a call between two active synced extensions is classified `internal` at ingest, on manual upload, and retroactively for the last 30 days after every extension sync; migration `0087_internal_calls` backfills existing calls, adds the `calls_direction_check` constraint and a help article. Internal calls are now left out of customer KPIs, `/analytics/summary`, assistant analytics/operator performance and CRM/sales knowledge by default (new KPI setting `include_internal_calls`, explicit `direction=internal` filters still work; the dashboard gains an `internal_calls` summary and an «داخلی» filter option). The operator coach labels the speakers as colleagues, receives the caller/callee extensions and names, uses a collaboration prompt and rubric (request clarity, responsiveness, tone, hand-off), and keeps history separate from customer calls; call summaries get an internal-call notice, and customer follow-up tasks and operator scores are skipped. Tests in `tests/test_internal_calls.py`.

- Added API key scopes (`ingest:write`, `crm:write`, `module:sync`; there is no assistant scope), optional expiry and source-address allowlist, key rotation with a 24-hour overlap (`POST /v1/auth/api-keys/{id}/rotate`), revoked keys in the key list (`include_revoked`), a throttled `last_used_at` write plus `last_used_ip`, and audit events for denied key requests. New error codes `api_key_scope_denied`, `api_key_expired` and `ip_not_allowed`. Existing keys keep their previous access; new keys default to `ingest:write` and `module:sync`. Migrations `0080_api_key_scopes` and `0081_api_key_help_content`; key manager UI updated. Tests in `tests/test_api_key_scopes.py`.

- Sealed the assistant from outside access: disabled the default `/docs`, `/redoc` and `/openapi.json`, filtered every assistant, internal and admin operation out of the public customer OpenAPI document by tag, applied the configured `CORS_ORIGINS` to the assistant socket (an empty list had disabled origin checks), made the tool gateway re-load the caller from the database and reject unknown, foreign-tenant or wrongly-roled users, scoped `graph_context` to calls the tenant session can see, and added `PUT` and `X-Request-ID` to CORS. Tests in `tests/test_assistant_isolation.py` and `tests/test_tool_gateway.py`.

- Aligned the KPI and teams settings tab with real behavior: the "show team goal to operator" switch now actually hides team-scoped goals from operator dashboards, funnel stages are chosen with switches (required stages locked) instead of free text, `taxonomy_version` is bumped automatically when stages or objections change, thresholds and goal targets are range-checked in the UI and API (`hot_opportunity_threshold` >= `probable_confidence_threshold`, goal target 1-100), and each threshold and dashboard widget has a short explanation. Help article via migration `0086_kpi_settings_help_content`. Tests in `tests/test_sales_kpi.py`.

- Made the assistant's vector index cover organization data. Calls without a summary now get transcript chunks, chunk sets are embedded before the previous set is replaced, the chunk cap is 10000, and a new `org_knowledge_chunks` table (migration `0076_org_knowledge_chunks`) indexes organization memories, sales insights, CRM outcomes, follow-up tasks, KPI goals, teams, contacts and scheduled reports with `tenant`/`call`/`admin` access levels. New assistant tool `search_knowledge`; `search_transcripts` now always combines exact-word, transcript-vector and summary-vector hits and returns `semantic_search: "unavailable"` instead of silently dropping vector failures. The backfill tick runs vector indexing before the graph so failing graph rows no longer starve it; admin knowledge coverage now reports `org_sources`. Help article via migration `0077_assistant_knowledge_help_content`. Tests in `tests/test_org_knowledge.py` and `tests/test_knowledge_chunks.py`.

- Combined prompt-defined coach dimensions with the active organization operator-scoring rubric (titles, descriptions, weights and level descriptions), shared the scoring defaults when no rubric exists, and preserved omitted rubric dimensions without fabricated scores. Existing reports require coach regeneration.

- Moved the smart summary and its keywords above the operator coach section on the call detail page, preserving summary loading and empty states.

- Removed the background color and geometric pattern from operator coach summaries in the call detail section and full report dialog.

- Redesigned the call-detail operator coach section as a graphic summary: overall score ring, a radar of the scored dimensions, the most important issue, and count tiles for issues, strengths, missed opportunities and drills. The full report (narrative, dimension bars, issues with quotes and better phrases, strength/opportunity/drill lists) moved into a modal opened with "مشاهدهٔ تفصیل تحلیل"; its open state lives in the URL as `?coach=detail`.
- Rebuilt the client dashboard (`/`) as an executive view: a plain-language verdict for the period with sales, conversion and customer satisfaction; six headline KPIs (calls, answer rate, opportunities, conversation quality, on-time follow-up, sales value) each with its change against the previous equal-length period and a daily sparkline; "needs your attention" grouped by urgency and business priority with expandable items; goal progress; one daily trend chart with a calls/sales/quality/satisfaction switch; a horizontal funnel that marks the stage with the biggest drop; a team leaderboard with quality change; and a voice-of-customer panel (sentiment mix, top objections and topics). Filters moved next to the date range, and the remaining analyses (CRM metrics, tasks, unanswered call types, talk balance, voicemail, breakdowns, operator and campaign tables, recent calls) stay in the collapsible "extra analyses" section. Chart metric, funnel view, expanded attention group and details state live in the URL. `GET /v1/kpi/dashboard` now also returns `answer_rate`, `satisfaction_rate`, previous-period wins, opportunities, quality and revenue, per-day quality and satisfaction counts, per-operator previous quality, goal validity windows, and three new action types: `operator_quality_drop` (quality fell 10+ points with a sufficient sample), `missed_peak` (weekday/hour slot with 10+ calls and 20%+ unanswered, managers only) and `angry_customer` (angry caller without a follow-up task). Daily trend buckets now use the organization's timezone instead of UTC. Migration `0074_executive_dashboard_help_content` adds the dashboard help article. Added tests in `tests/test_sales_kpi.py` and `web/client/tests/dashboardInsights.test.mjs`.
- Fixed the assistant answering "no data" for requests like "what happened today": it planned only `get_current_time` and never queried calls. The system prompt now carries the organization's current time with ready-made today/yesterday ranges, `get_current_time` returns the organization timezone with day boundaries, a plan made only of the time tool is replanned once toward a data tool, and an enabled-tools list without any valid data tool now falls back to all tools. Added tests in `tests/test_assistant_agent_tools.py`.
- Fixed searchable contact and operator menus appearing behind sticky extension-table cells or being clipped by scrolling containers; menus now track their triggers and fit above or below them within the viewport.
- Moved the extensions table out of the phonebook page into its own `/extensions` page ("داخلی‌ها") with a navigation entry, and replaced the contact/operator assignment selects with a new reusable `SearchSelect` dropdown that has a search box (matches name, phone number or email, folds Arabic letters) and keyboard support. The operator picker in the KPI team-assignment dialog uses the same `SearchSelect`.
- Added separate Issabel TGZ release inspection and signing, product-aware update and fleet APIs, compatibility metadata, error help pages, and Issabel filters/configuration exports in both panels.
- Added the AI operator coach: after each answered call is analysed, a new worker job (`coach_operator_call`) produces evidence-backed feedback (headline, narrative, nine scored dimensions, ranked issues with verbatim quotes, ready-to-say replacement phrases, strengths, missed opportunities and next-call drills). Quotes that cannot be found in the transcript are dropped. The model also receives the same operator's earlier coaching, retrieved by pgvector similarity plus the most recent items, so issues are marked new, recurring or improving. Migration `0072_operator_call_coachings` stores results and embeddings (tenant RLS), `0073_operator_coach_help_content` adds the help guide and the `coach_unavailable` error article, and `GET /v1/calls/{id}/operator-coach` plus `POST …/regenerate` expose it (operators see only their own calls, organization managers see all). The call detail page shows a new section after the follow-up tasks. Admin settings gained a coach block (enable switch, AISERVICE or 9Router provider, model, route, history size, minimum duration) and an editable coach prompt with a packaged Persian default; the JSON contract stays code-owned. Added `tests/test_operator_coaching.py`.
- Sped up the calls search: migration `0070_calls_search_trgm_indexes` adds trigram GIN indexes for dialed number, call summary and contact name/company; queries fold Arabic letters and Persian/Arabic digits and escape `%`/`_`; the search box debounce dropped from 400 ms to 200 ms. Added `tests/test_calls_search_fold.py`.
- Added a visible call search box (transcript, summary, numbers, phonebook contact name or company) applied from the URL `q` parameter, and a calls export dialog with selectable columns and XLSX or CSV output backed by `GET /v1/calls/export` (same filters and operator scope as the list, Jalali Tehran dates, formula-safe cells, billing column hidden from operators, 20,000-row cap with `export_too_large`, rate limit and `calls.export` audit event). Added `tests/test_call_export.py` and the `calls-export.svg` dialog artwork.

## 2026-10-30 — AMINAZADI

- Fixed the animated operator-awareness illustration flattened by WebP conversion by restoring its original SVG, removing static responsive replacements, and protecting animated SVG delivery with asset regression checks.

- Converted static site and panel images, payment artwork, public logos, social preview and favicon to WebP, preserved existing raster pixels and transparency, added responsive image variants and density-aware dialog backgrounds, prioritized the landing hero, and documented image delivery with asset integrity checks.

- Seeded the help center with five plan and billing articles and one article plus `help_error_codes` row for each billing API error code (migration `0069_billing_help_content`), added `docs/plans-and-subscriptions.md` (plan and subscription lifecycle, quotas, notices, settings), documented the API error codes in the error-code skill, and updated the latest-migration pointer in `AGENTS.md`. Added `tests/test_billing_help_content.py`.

- Made the staff `stop_now` action also clear a scheduled downgrade and cancel open plan changes (it only changed the status before), and added `tests/test_subscription_actions.py` (stop, extend, extend trial, customer cancel and resume). CI now runs the admin panel's unit tests.

- Reworked the admin plan pages to match the new catalog API: the plan list shows plans without a version (so a new plan can get its first version), the new-version form starts from the plan's latest version and validates numbers before sending, publish/retire/visibility/sale-stop ask for a reason in a dialog (a forced retirement of the only live version needs a second confirmation), plan flags `sellable` and `is_trial` can be set, and the subscription count links to the filtered subscription list. Plan, subscription and package lists keep their filters and paging in the URL, subscription actions validate the day count (1..3660), packages are edited inline with a reason, the tenant page shows tables instead of raw JSON, and the commerce settings page gained grace days, payment window, order expiry, order cap, credit limits and presets, renewal price policy, featured plan and the default per-minute rate.
- Added `npm run test:unit` and a first test for the admin panel.

- Added the customer subscription controls to the client panel: `SubscriptionPanel` on the billing page (plan, state, grace deadline, scheduled change, cancel at period end, resume, cancel a scheduled change) and a new change-plan page `/billing/change-plan` (upgrade is paid with a stable idempotency key, downgrade is scheduled for renewal). Billing order lists keep their paging in the URL (`ledger`, `orders`) and the prepaid-credit mode in `topup`.
- Made checkout, sign-up, landing and credit top-up data-driven: plan codes are no longer a fixed union, `GET /v1/plans` also returns `featured`, `is_trial`, `sellable` and `monthly_included_minutes`, an unknown or unsellable plan shows a message instead of silently falling back to the demo/bronze plan, the landing page shows trial days and a contact link for plans without a price, and the credit limits and presets come from `GET /v1/billing/credit-settings`. Checkout reuses one idempotency key per distinct purchase, shows the tax line, links the terms, and no longer puts a label above its heading.
- Added `src/lib/billingErrors.mjs` (error code to Persian text with the next step) with unit tests.

- Added subscription notices by email (`services/subscription_notices.py`, run from the worker's reconciler cron): renewal due at 7 and 1 days, trial ending at 2 days, grace started and subscription expired, sent to the organization admins. A `notification_log` table (migration `0068_notification_log`) makes each notice go out once per subscription period, retries a failed send up to 3 times, and skips unpaid sign-ups that lapsed. SMS delivery is not included: it needs admin-managed SMS.ir template IDs per notice. Added `tests/test_subscription_notices.py`.

- Added the plan flags `is_trial` and `sellable` (migration `0067_plan_flags_grant_check`) and replaced every `code == "demo"` check with them, so a plan created in the admin can be a trial or be withdrawn from sale without code changes; sign-up now rejects a plan that is not sellable (`plan_not_sellable`).
- Hardened the plan catalog: publishing needs a price above zero for a sellable plan and `trial_days` for a trial plan, rejects a past `effective_at`, and retires the previous live version; retiring the only live version of an active plan needs `force` (`plan_in_use`, 409); plan updates need a `reason`, cannot deactivate `demo`/`legacy_custom`, and audit the number of live subscriptions; a duplicate plan code returns `plan_code_exists` (409). `GET /v1/admin/commerce/plans` now lists plans that have no version yet.
- Replaced the per-tenant walks in the admin plan and subscription lists with single SQL queries (filter, count and page in the database) when tenant databases are off; added a `plan_code` filter to the subscription list.
- Split the 402 for an inactive subscription (`subscription_inactive`) from `quota_exceeded`/`insufficient_credit`; the agent still sees HTTP 402. Package updates now require a super admin, take an optional `reason`, and reject a name used by another active package. Added a CHECK on `credit_grants.source`.
- Added `tests/test_plan_catalog.py`.

- Made plan minutes one grant per quota window for every code path (`services/plan_credit.py`, key `plan-credit:{subscription}:{window}`): demo sign-up and the first upload can no longer both grant the trial, a mid-window upgrade grants the pro-rated extra minutes (and a refund takes the unused part back), and lapsed monthly grants are expired before a hold is checked so expired minutes never allow a call. Retried calls now spend plan minutes before charging the balance.
- Unified the assistant message quota with the plan-minute window (the subscription anniversary month instead of the Tehran calendar month, counting reserved and succeeded messages) and enforced `assistant_source_limit` on cited sources.
- Replaced the hard-coded 7 000 toman demo rate and the `trial_days or 7` fallback: the default overage price is the admin setting `commerce.default_price_per_minute_toman`, and a demo plan without `trial_days` now fails sign-up with `plan_not_sellable`. Added `tests/test_plan_credit.py`.

- Applied the admin `tax_percent` to subscription, renewal, upgrade, prepaid-credit and installation orders as a separate `tax` line (rounded half up), exposed `net_toman`/`tax_percent`/`tax_toman`/`total_toman` on the checkout and credit quotes, and stored net, tax, percent and line items on invoices (migration `0066_invoice_tax_breakdown`). Prepaid credit balance now excludes tax. The default stays 0, so prices do not change until an admin sets it.
- Added `GET /v1/billing/credit-settings` and made the prepaid-credit limits (`credit_min_minutes`, `credit_max_minutes`) and the order cap (`max_order_toman`, error `order_amount_too_large`) admin settings instead of constants; the credit line unit price is rounded and the line total is authoritative.
- Made order creation race-safe (a concurrent request with the same idempotency key now replays the order instead of failing with a database error), wrote an audit event and the invoice breakdown when an order is fulfilled, and serialized operator-quota checks per tenant with an advisory lock.
- Reworked refunds: a replay of a finished refund returns the original refund, refunding an upgrade restores the previous plan and operators, refunding an early renewal removes only the added year, and refunding a first purchase cancels the subscription and revokes unused plan minutes.
- Added `tests/test_commerce_money.py` and moved the shared PostgreSQL fixtures to `tests/plan_helpers.py`.

- Added a single owner for subscription status changes (`services/subscription_state.py`): a derived `grace` state (`commerce.grace_days`, default 3) keeps a paid plan working while its renewal order stays payable, lapsed unpaid sign-ups expire after `commerce.payment_window_days` (default 7), expiry now also covers suspended tenants and cancels open scheduled changes, and stale never-attempted draft orders are canceled after `commerce.order_ttl_days`.
- Changed entitlement selection to prefer `active`, then `trialing`, `pending_payment`, `expired`, `canceled` (instead of the newest row), so an unpaid sign-up row can no longer shadow a paid plan.
- Rejected buying a different plan while a paid plan is running (`subscription_exists`, 409): plan switches go through `POST /v1/subscription/change`. Early renewal of the same plan now extends the term and keeps the anniversary instead of moving `period_start` into the future; any other purchase starts a fresh term; proration uses the paid year containing today.
- Reworked `POST /v1/subscription/change`: the idempotency key is checked first and bound to the request (`conflict_idempotency` on reuse with another payload), a new request cancels earlier open changes, no-op and ended-period requests are rejected (`change_conflict`), the demo plan is not selectable (`plan_not_sellable`), and `POST /v1/subscription/changes/{id}/cancel` cancels a scheduled downgrade or unpaid upgrade. `GET /v1/subscription` now returns `scheduled_change` and `grace_ends_at`. Paid upgrades re-check the subscription and plan version, record the previous plan, cancel a pending downgrade, and mark the change `failed` (audited) instead of mutating a lapsed row. Resume now accepts trialing subscriptions.
- Added commerce settings `grace_days`, `payment_window_days`, `order_ttl_days`, `renewal_price_policy` (`keep`/`latest`), `max_order_toman`, credit limits and presets, and `featured_plan_code`; renewal orders skip inactive plans and can follow the latest published price. Migration `0065_sub_change_idempotency` adds idempotency and previous-plan columns to `subscription_changes`. Plan-code regexes in sign-up, checkout and change requests were relaxed to any valid code, validated against the database.
- Added `tests/test_subscription_lifecycle.py` (purchase guard, early renewal, idempotent and cancelable downgrade, prorated upgrade, failed upgrade, grace and expiry, pending sign-up shadowing, proration window).

- Added an SVG favicon (`web/client/public/favicon.svg`): a square waveform of five equal-width bars in the site palette (green `#4b6e48` ground, sand `#b2ac88` side bars, canvas `#f2f0ef` center bar), no rounded corners, linked from `index.html`.
- Fixed admin plan-version creation failing with a NOT NULL violation: the retired `monthly_price_toman` column now defaults to 0 (migration `0063_plan_monthly_default`, model synced and the model check constraint now includes the monthly price).
- Fixed the admin subscriptions list returning only the last subscription per tenant, ignoring the search filter and raising `UnboundLocalError` for a tenant without subscriptions (`admin_subscriptions` appended outside its row loop).
- Widened order, order-item, invoice, refund, ledger, reservation, balance-cache and subscription-extra money columns to `bigint` so a maximum prepaid credit order (1,000,000 minutes) no longer overflows 32 bits, and added `amount_toman >= 0` checks on orders and invoices (migration `0064_money_bigint`; the checks are `NOT VALID`, so legacy rows are not scanned).
- Narrowed the entitlement row lock to the tenant's subscription (`FOR UPDATE OF subscriptions`) so assistant requests no longer lock shared plan and plan-version rows, and stopped `entitlements.effective` from writing `expired` on a read; expiry is now written only by the reconciler.
- Isolated failures per tenant in subscription expiry and renewal-order preparation (the worker logs and continues), added an explicit `tenant_id` filter to both queries instead of relying on RLS alone, and wrapped both sweeps in `reconciler_cron`.
- Added `tests/test_plans_regression.py` (PostgreSQL scratch database via `PAYMENT_TEST_DSN`) covering plan-version creation, the subscriptions list, 64-bit order amounts, the lock scope, read-only entitlements and per-tenant renewal isolation.

- Added hard-coded technical SEO for all public pages: per-route Persian title, description, keywords, canonical, hreflang, Open Graph/Twitter cards and JSON-LD (Organization, WebSite, SoftwareApplication, WebPage subtypes, BreadcrumbList, TechArticle for help articles) in `web/client/src/seo/siteSeo.ts`; the build prerenders the head into `dist/<route>/index.html`, the web server serves `robots.txt`, a live `sitemap.xml` (static routes + published help articles), help-article metadata, `noindex` headers for the logged-in app and a 301 for trailing slashes. Added `SITE_URL` build arg, admin `robots.txt` (`Disallow: /`), `docs/seo.md` and `tests/seo.test.mjs`.
- Gave each public page hero (about, contact, help, legal) its own illustration file (`page-hero-<page>.webp`) via `HeroArt page=…`; the files now hold page-specific illustrations (team room, reception, knowledge base, legal meeting), converted to 1500×750 transparent WebP. Added `docs/page-illustrations.md` with per-page style-matched image prompts.
- Made the striped end cap of the floating «چرا صداسنج؟» button red (`#c62828`) instead of green.
- Fixed the sign-up card header: the title no longer inherits the landing hero `h1` size (now 24px), the plan image is smaller, the plan name moved into the step line instead of a label above the title, and the «have an account» link has more space below the button.
- Applied the same right-to-left shimmer to «بهتر کار می‌کنند» in the awareness section.
- Replaced the animated wavy underline under «همه را بشنوید.» in the homepage hero with a light shimmer that sweeps over the red text (CSS gradient clipped to the text; static under reduced motion).
- Added space between the description and the button in the homepage quick-demo section (36px, forced over the marketing `p` margin reset).
- Redesigned the empty state of the help-center article list: existing `empty-state.svg` illustration on the dot pattern with a square-cornered card, a distinct message for search vs. no articles, and a «show all articles» button that clears the search.
- Stopped the hero section of inner public pages (about, contact, legal, help) from stretching to the full viewport height; only the homepage hero keeps `min-height: calc(100svh - header)`.
- Redesigned the decorative panel of the sign-in/sign-up pages: it now uses the panel-sidebar green gradient and dot pattern with geometric square outlines, types admin-managed messages with a caret (type, hold, erase, next), shows a per-message CTA button after typing, and has step bars; reduced-motion shows plain text swaps and hover/focus pauses rotation. New `auth_aside` page type (messages with optional CTA text+link, `type_speed_ms`, `hold_seconds`) in `site_pages` service/router, an admin editor under «صفحه‌های سایت → پنل صفحه ورود و ثبت‌نام» (new `number` field kind), `AuthAside` component, tests in `tests/test_site_pages.py` and docs in `docs/auth-aside.md`.
- Rewrote the homepage hero copy around the main customer concern (managers hear only a few calls out of thousands): headline «شما فقط چند تماس از هزاران تماس را می‌شنوید. / بقیه‌اش چه؟ / همه را بشنوید.» and a new description; the small lead line may now wrap.
- On mobile (≤760px) the hero video play button now sits above the headline instead of below the buttons (`order: -1`); the scroll-hint clearance moved to the text block.
- Recoloured the floating «چرا صداسنج؟» button from black/yellow to the project's palette (cream bar with dark-green text, green border, hard green shadow, olive avatar frame and a green/cream striped end cap, so it stays visible on both light and dark sections), keeping the square shape.
- Added an admin-editable caption (`play_caption`, default «نیاز به راهنمایی دارین؟», empty hides it) directly under the play triangle inside the homepage hero play box: bold light Persian text with a dark shadow over the darkened avatar, no letter-spacing/uppercase so the script stays joined; the button keeps its aria-label.
- Removed the caption under the homepage hero video play button; the button keeps its Persian aria-label.
- Added icons to the buttons on the public pages (landing, about, contact, help, login, signup, quick demo, video story CTA) using the shared `SiteIcon` set (new: back, copy, download, key, login, play, refresh, search, send, userPlus); leading icons sit at the RTL start and forward arrows point left.
- Made the hero video button caption readable over the photo without a background box: bold dark-green text with a soft cream halo (`text-shadow`) instead of thin primary-colour text.
- Gave the story panel's top bar (progress, countdown, close) a solid dark-green 58px background so it covers the black letterbox band baked into the top of the uploaded intro video instead of showing as a stray black strip.
- Documented the landing video story panel (admin fields, behaviour, errors) in `docs/landing-video-story.md` and the media `Range` support in `docs/help-center.md`.
- Added `Range` support (206/416, `Accept-Ranges`) to the public help-media endpoint and `Storage.iter_chunks(byte_range=…)` so uploaded videos seek and play in Safari/iOS; tests in `tests/test_help_center.py`.
- Replaced the landing video lightbox with a Websima-style story panel in the project's natural dark-green/olive/cream palette with square corners (the floating button keeps its black/yellow look): a bottom-corner modal with progress bar and countdown, tap-to-pause, the assistant's four-square processing mark as the loader (now the shared `ProcessingIndicator` component), clickable question buttons that each play their own answer video (answered questions drop off the list), a home button back to the intro video, replay, and a closing call to action (button + phone) after the last answer. Everything is admin-editable in «صفحه‌های سایت → ویدئوی صفحه اصلی»: button label, GIF avatar, intro video, autoplay, panel side, up to 8 question/video pairs and the CTA texts/link/phone. Backend: `LandingVideoContent` gained `autoplay`, `panel_position`, `questions`, `cta_*` (all defaulted, so stored content stays valid); each question needs text and a video, and every video id is checked to be an uploaded video on save The panel defaults to the right-hand corner (admin can switch it to the left) and its icons are natural-sized (34px close button with a 16px bold X, 56px play/replay button with a 28px glyph, 38px home button with a 20px glyph). (`site_pages` service/router, tests in `tests/test_site_pages.py`). Admin: the editor is now fully schema-driven (new `image`/`video`/`checkbox` field kinds, media pickers inside repeated rows).
- Made the hero video button's play triangle transparent (thin white outline, faint fill) and lightened the avatar behind it so the GIF shows through the icon.
- Styled the hero video button caption like the scroll-down hint: small uppercase light text with wide letter-spacing in the primary colour that widens on hover.
- Changed the hero video button caption to English («Click to watch the intro video», LTR) and removed its background box.
- Showed the admin-managed GIF avatar behind the play icon of the homepage hero video button (`WhyVideoPlay`), darkened so the white triangle stays readable; falls back to the plain box when there is no avatar or it fails to load.
- Restyled the floating «چرا صداسنج؟» button from a red pill to a black square-cornered bar with yellow text, a yellow-framed square avatar, a hard yellow offset shadow that lifts on hover, and a yellow/black diagonal-stripe end cap (`.why-video-button` in `Landing.css`).
- Replaced the invented placeholder payment gateway icons (client and admin `assets/payments/{saman,behpardakht,zarinpal,zibal}.svg`) with the real brand marks: Saman/SEP symbol from sep.ir, Bank Mellat emblem from Wikimedia Commons (`Bank_Mellat_Logo2.svg`, cropped to the emblem), ZarinPal mark from zarinpal.com (64px raster embedded, no vector source found) and the Zibal diamonds from zibal.ir; each sits on a plain white square.
- Added extension-aware file icons to the assistant's downloadable export cards: a reusable `FileTypeIcon` component (`components/FileTypeIcon.tsx`) picks the icon, colour and badge from the file name extension (falling back to the export format) for xlsx/csv, pdf, json, md, txt, plus doc, slides, archive, image and audio, with a generic icon for unknown types; `ExportFileCard` now shows it beside the file name.
- Added a large square play button with a pulsing border to the homepage hero (opposite the headline) with the caption «برای دیدن ویدئوی معرفی کلیک کنید» (part of the same button) that opens the admin-managed landing video in the lightbox; it stays hidden until a video is uploaded. The video state and lightbox are now shared (`useWhyVideo`, `WhyVideoDialog`, `WhyVideoPlay` in `WhyVideoButton.tsx`), and the floating «چرا صداسنج؟» button only appears after the hero scrolls out of view so it no longer overlaps the scroll hint.
- Added a scroll-down hint at the bottom of the homepage hero: a Latin «SCROLL DOWN» label above a square mouse icon whose wheel dot slides down in a loop; click smooth-scrolls to the features section (instant under `prefers-reduced-motion`, which also stops the animation) with the Persian aria-label «رفتن به بخش بعدی».
- Faded the hero illustration further behind the headline and subtitle (stronger canvas overlay on the text side, on desktop and mobile) so the text stands out from the picture.
- Made the homepage hero fill the first screen: its minimum height is the viewport height (`100svh`) minus the header, with the content vertically centred.
- Replaced the homepage hero background with the new office illustration (`assets/hero-office.webp`), mirrored horizontally in CSS (`.site-hero::before` with `scaleX(-1)`) and covered by the existing left-fading canvas gradient (`.site-hero::after`) so the headline stays readable on desktop and mobile.
- Changed the header «ورود به پنل» button on the landing and public pages to the outline style so it no longer competes with the primary «تست رایگان» button.
- Changed the homepage hero headline to target the manager's blind spot («بدون شنیدن حتی یک تماس، بدانید در فروش‌تان واقعاً چه می‌گذرد.», second line in red) and rewrote the hero subtitle to say that the platform listens to every call and surfaces only the important opportunities and risks with a clear action, laid out as three lines (small black lead line, black «بدانید در فروش‌تان», red «واقعاً چه می‌گذرد.» with the wavy underline) on desktop and mobile, plus a wider subtitle without orphan words.
- Removed the small label above headings on the about, contact and legal pages (fields dropped from the page schema; stored legacy fields are ignored instead of rejected), keeping square corners throughout.
- Added admin-editable public pages: "درباره ما", "تماس با ما" and the three legal pages (terms, privacy, cancellation) are now stored as plain-text JSON in `platform_settings` (`site_page_<slug>`), served by `GET /v1/site/pages/{slug}` and edited from the new admin "صفحه‌های سایت" page (`/v1/admin/site-pages`, audited, with reset-to-default, link-scheme validation and no HTML), so no migration is needed.
- Redesigned the about, contact, legal, help-center, sign-in and sign-up pages in the landing page's olive/sand square style with a shared header and footer (`PublicPageFrame`, `AuthShell`) and removed the old blue public-page CSS; legal pages ship with the previous placeholder text until the business enters the real terms.
- Added a floating "چرا صداسنج؟" button to the landing page whose label, GIF/image avatar and video are managed from the admin "صفحه‌های سایت" page (new `landing_video` site page, media uploaded through the help media library); clicking it plays the video in a lightbox, and the button stays hidden until a video is uploaded.
- Added a "مقالات و آموزش‌ها" section to the landing page that shows the three latest published help articles linking to their single pages, a `kind` filter and newest-first ordering on `GET /v1/help/articles`, and a publish date, page title and "more articles" list on the single article page.
- Added a "use cases" section to the landing page: an interactive voice tree with six sectors (government with dedicated install, finance, healthcare, sales, support, e-commerce) with a hub showing an animated heartbeat trace, a signal travelling along the active branch, hover/focus/keyboard selection and a square borderless transparent panel with a concrete manager scenario per sector with sourced figures where available (Inspection Organization, Central Insurance, a Tehran outpatient no-show study, HBR lead-response study), a faded dot pattern and a large faded sector illustration in its corner, square hub and nodes with project-style green line-art SVG illustrations per sector, plus a "کاربردها" nav link.
- Changed the admin login page to match the client login: dotted background, centered logo above a square card, and the title "ورود به پنل مدیریت".
- Added a "preview of your customers' satisfaction" section to the landing page after the use cases: the five sentiment emojis from the manager dashboard with illustrative counts and shares that count up and down with a different leading emoji on every tick (stops under `prefers-reduced-motion`).
- Added Zibal, SEP (Saman) and Behpardakht Mellat payment gateways next to ZarinPal, with encrypted per-gateway credentials, an admin "Payment gateways" page with connection test, and a client payment-method picker that lists only enabled gateways (migration `0062_payment_gateways`).
- Changed payments so every bank return is validated (token, attempt, order reference, amount), verified server-to-server, persisted before fulfilment and recovered by a per-minute reconciler (pending verification, Mellat settle, expiry); duplicate payments are superseded and gateway reversal is used for refunds where the bank supports it.
- Added credit top-up by minutes at the organization's per-minute tariff with a live server quote, pay buttons for unpaid orders and installation fees, and payment result illustrations with receipt and automatic pending-status refresh.
- Fixed bank callbacks answering the buyer with a JSON error: they now always redirect to the payment result page, and ZarinPal requests use the current `payment.zarinpal.com` endpoint.
- Fixed payment-callback edge cases: mismatching or replayed bank returns no longer fail or downgrade a real payment, superseded attempts are reversed best-effort, stale redirects now expire after many checks, undecryptable gateway credentials disable only that gateway, malformed phone numbers and terminal numbers are no longer sent to banks, and the receipt shows the attempt that paid the order.
- Fixed credit top-up creating a new draft order on every click and a stale price flashing while the minutes field changes.

- Standardized vertical spacing between marketing landing page sections to 72px (48px on mobile) and made the awareness illustration cards tilted and scattered, including mid-canvas positions, with the magnifier following them.
- Swapped the order of the pricing and security sections on the marketing landing page so security now comes before pricing.
- Added a slow periodic gloss sweep, a smooth hover scale with a refined glowing border, and a lighter hero backdrop to the solid buttons and hero on the marketing landing page.
- Replaced the homepage hero backdrop with a call-center illustration showing operators on calls (`hero-call-center.webp`), blended into the page canvas with multiply so its white background matches.

- Added an animated hand-drawn wavy underline (draw, hold, erase on a 6.5s interval) under the red hero headline.

- Added a compact dark-green homepage "operator awareness" section: a yellow-highlighted headline, a sourced statistic in the subtitle (Pierce, Snow and McAfee, Management Science 2015: about 7% higher revenue after employee monitoring across 392 restaurants; the source line names the restaurant setting) and an dotted background that fades out behind the text, and an animated illustration with eight right-aligned call cards that change one at a time (position and tick/cross/warning status) while a black magnifier (1.9x zoom) inspects them and the rings rotate; animation is disabled under prefers-reduced-motion.

- Changed the homepage hero headline to the hidden-pain wording «مشتری‌هایتان در مکالمات حرف می‌زنند؛ شما می‌شنوید؟» with balanced line breaks and the second sentence in red.

- Fixed assistant export downloads hanging on "در حال دریافت": object-store streaming used a body API that failed mid-response; it now streams with `iter_chunks`. The server expiry notice is no longer appended when the reply already states the expiry.

- Changed assistant tools to run through a signed internal webhook (`POST /v1/internal/tools/{name}`, HMAC with timestamp, nonce and per-call idempotency, in-process fallback) and removed manual tool selection from the assistant UI so the assistant always chooses tools by itself.

- Fixed the assistant answering file requests with a CSV pasted in chat: file export is now always enabled (no longer dependent on the saved tool list), accepts a newest-first `limit` such as "last 10 calls", and a file request that skips `export_data` is re-planned once before answering.

- Added bounded, administrator-configurable assistant tool discovery with Persian/English catalog search and automatic selection of multiple allowed tools; repaired incomplete export plans, supported JSON fallback for incompatible native tool schemas, hid disabled tools from context choices, preserved actionable API errors, and identified missing export migrations or storage failures with dedicated codes.

- Fixed production dialog illustrations and the admin login background by quoting CSS asset URLs, including SVG data URLs generated by Vite.

- Redesigned the assistant tool and date dropdowns with shared selection cards, explicit date fields and inset removable context chips in both full and quick chat; preserved calendar interaction outside the composer and kept quick-chat context tabs in the URL.
- Redesigned the assistant date-range tab with quick presets (today, last 7/30/90 days), a single range card with a from → to arrow that highlights when set or invalid, and a status hint with a tone marker.
- Made the assistant context panel compact and consistent with the rest of the client: shorter panel, flat list-style tool rows with the solid green selected state, per-tab selection counts, select-all for tools, a footer count of selected items and kind-labelled attachment chips.

- Fixed the assistant stop button and loading state never clearing after a finished reply: the LLM worker's final run update waited on a row lock held by its own still-open stream transaction, so `message:completed` was never published; the bookkeeping now runs after that transaction commits, and terminal socket events are no longer held back while a conversation join is pending on the client.
- Added scoped assistant exports for calls and analysis, contacts, follow-up tasks and transcripts in CSV, JSON, XLSX, PDF, Markdown and TXT, with authenticated owner/admin downloads, enforced expiry, tenant-aware cleanup, audited access, Persian expiry cards and administrator controls (migration `0061_assistant_exports`); restored file cards after socket reconnection, preserved expiry notices when answer generation fails, and compensated uploaded objects when their database commit fails.

- Fixed Persian voice typing getting garbled in long dictation and never stopping: text finalised before the browser restarts recognition is now kept (earlier words no longer vanish or repeat), an interim phrase that only echoes the last final phrase is dropped, routine `no-speech`/`aborted` errors no longer end the session, and listening stops by itself after 2.5 s of silence once the user has spoken (7 s if they never start).
- Restyled the client panel sidebar: the active item is now a rounded translucent pill with an accent bar instead of a full-width white block (the stray square marker is gone), items have a soft hover, icons and group titles use consistent colours and contrast, dividers are subtle, the background has a gentle vertical gradient, and the user card at the bottom has a rounded gradient avatar and a ghost logout button.
- Added province and city to phonebook contacts: the contact form has dependent province → city drop-downs for all 31 provinces and about 1,300 cities of Iran (dataset vendored from the MIT-licensed `iran-cities-json` npm package into `app/data/iran_geo.json`, rebuilt with `scripts/build_iran_geo.py`, served by `GET /v1/contacts/geo`). CSV import and export gained «استان» and «شهر» columns; imported names are matched to the list (Arabic ي/ك, "استان" prefix and spacing are tolerated) and rows with unknown names are reported per line, and updating an existing contact with a new province resets its old city. Search also covers province and city. Added migration `0059_contact_geo`.
- Added the staff-only `GET /v1/admin/assistant/knowledge-coverage` endpoint (optional `tenant_id`): per tenant and in total it reports how many call summaries and transcripts the assistant can retrieve with the current embedding model (ready, failed, pending, missing, wrong-model, partial, stale, possibly truncated, blocked by a missing summary) and the row counts of data that is never embedded (sales insights, CRM outcomes, operator scores, follow-up tasks, KPI goals, teams, contacts, organisation memories, scheduled report runs, chat messages). It is read-only and gives the baseline for the assistant-coverage work.
- Added a phonebook (دفترچه تلفن): organisation admins can add, edit, delete, search, import (CSV with a dry-run preview, skip or update of existing numbers, row-level error report) and export contacts; operators can view it. The contact's title is now shown above the number in the calls table and the call detail header (and the call text export). Numbers are matched after normalisation, so `+98…`, `0098…`, `09…` and Persian digits find the same contact. Added migration `0057_contacts` (tenant table with RLS) and `GET/POST/PATCH/DELETE /v1/contacts`, `POST /v1/contacts/import`, `GET /v1/contacts/export|template`; the user guide is in `docs/contacts-phonebook.md`.
- Fixed assistant transcript indexing: each transcript chunk is now inserted inside its own savepoint, so one bad embedding (for example a different vector dimension) no longer aborts the surrounding analysis transaction; the 100-chunk cap (about the first 100,000 characters) was raised to 2,000 chunks; a call with failed chunks is now backed off with exponential delay instead of being retried on every backfill tick; and the knowledge backfill now re-indexes calls with partial, failed, wrong-model or stale (`source_revision_id` differs from the active transcript revision) chunks instead of treating one ready chunk as complete. Migration `0058_transcript_chunks_any_dimension` removes the fixed 384 dimension from `transcript_chunks.embedding`.
- Added state illustrations to the call-detail sections (sentiment trend, speaker share, transcript, smart summary, extracted entities, follow-up tasks) and to the empty states of the full-page and quick assistant (chat, training, temporary chat). They are drawn in the same layered-card, pedestal and circuit-line style as the landing artwork (`CallStateArt`), with three states — empty (dashed ghost), processing (animated, none under reduced motion) and failed (red break and badge) — and state-specific Persian messages that name the next action (e.g. re-transcribe).
- Added a customer-satisfaction quick-stats section to the client dashboard for organisation admins and operators: the five sentiments as large emoji (😄 🙂 😐 😢 😡) with the call count, label and share below each, following the dashboard "sentiment" widget switch. Moved the KPI team, assignment and goal forms and the add-user form into landing-style dialogs with their own artwork (action bar pinned to the bottom, date pickers rendered inside the dialog).
- Changed the client panel status chips (call status, sentiment, sales outcome, trend, FreePBX server and update state) to explicit state colours (green, red, amber, blue, violet, orange, grey) instead of the olive-mapped theme palette, so different states are distinguishable; customer sentiment now shows an emoji (😡 😢 😐 🙂 😄). Also darkened panel text, made tables flush with their cards, and removed the doubled row highlight on hover.
- Changed panel borders in the client and admin panels to a softer, semi-transparent olive line (`--line`, `--line-strong`) for cards, fields, buttons, tabs and tables. Fixed cards that hold form fields (KPI settings, teams, goals, score rubric): they now keep their frame and padding, so section title bands no longer overhang the card and a frame no longer appears only on hover; the score rubric header now gets the same title band, and destructive buttons use a lighter red outline.
- Changed the client panel's account pages (profile, credit and subscription, account settings, setup, FreePBX servers, module changelog, API docs) to one consistent design: sidebar icons now come from the same Lucide set as the rest of the panel instead of hand-drawn paths (settings, setup and version-history icons were mismatched); buttons and ghost buttons share one height and size, destructive actions use a shared `btn-danger` style, status chips use shared `badge-*` tones, and forms use visible labels with shared hint and success styles. Page spacing and widths are unified, the setup page lost its duplicate header and now matches its menu name, the account-settings shortcut moved into the page header, and loading and empty states use the shared components. Order, subscription, installation and KPI-goal values that were shown as raw English codes are now Persian.

## 2026-10-29 — AMINAZADI

- Changed loading in the client and admin panels: changing a filter, page or range now reloads only the data region (the table or dashboard sections) instead of the whole page, keeping the header, filter bar and range picker mounted; the previous data stays until the new response arrives and stale or out-of-order responses are dropped (`useResource`, with abortable `request()`). While data loads, a shared skeleton built from the real table markup, headers and card chrome is shown instead of the animated logo, with no animation under reduced motion. The logo loader now appears only on first load and hard refresh. Done for Calls, Operator scores, the dashboard, the assistant (switching a conversation reloads only the message pane and switching a tab only the conversation list) and the admin audit log, subscriptions, jobs, help articles and tenants; other pages show a generic skeleton until they get their own.
- Changed every table filter area in the client and admin panels (calls, dashboard analysis, subscriptions, jobs, audit log, help articles) to one shared `FilterBar` component: one multi-select dropdown (switches) chooses which filters are shown, each can also be removed with its trash icon, and an icon-only clear button appears only while something is filtered. It replaces `TableFilters`.
- Added a consistent arrow indicator to every dropdown in the client and admin interfaces.
- Changed the client and admin panels to use the landing page artwork: every panel page now has an illustrated header banner chosen by route, empty states show an illustration instead of a plain icon, and the three pages without a header (credit and subscription, FreePBX servers, module changelog) got one. Section titles inside cards now sit on a dotted band separated from the content by a line. Dropdowns always show an arrow, and cards that hold form fields or other cards become plain sections without frame, fill or padding so borders are never nested. Section titles wrapped next to a description or action get the same band. Every data table with no rows now shows the empty-state illustration.
- Fixed upload replay so a call whose audio storage or metadata step failed is no longer acknowledged as a successful replay; the failed attempt is retired and the FreePBX module's retry ingests the recording again instead of deleting the audio.
- Changed API client IP resolution to use the connection address resolved by uvicorn proxy headers instead of trusting the first client-supplied X-Forwarded-For value.
- Registered the `conflict` and `worker_timeout` API error codes, replaced the unregistered `validation_error` with `invalid_request`, and added a test that checks every literal API error code against the registry.
- Rebuilt backup and restore: tenant databases, a host-side audio mirror and an encrypted secrets bundle (`.env` keys, database roles, release signing seed) are now backed up with `pg_restore --list` verification, SHA-256 checksums, atomic temp-then-rename writes, keep-last-N pruning and an optional off-host rsync target; restore now stops every writer, takes a pre-restore snapshot, restores into fresh databases swapped in by rename with `--exit-on-error --single-transaction`, re-applies role grants, requires confirmation (`--yes` to skip), and a new `restore_tenant.sh` restores a single tenant. Documented a monthly restore drill.
- Fixed missed-call ingestion idempotency to target the tenant/unique-ID columns directly, avoiding reliance on a PostgreSQL constraint name that differs in the deployed database.
- Fixed FreePBX global database handle corruption during CDR lookups in module 1.3.7.
- Fixed background FreePBX CDR bootstrap variable scope in module 1.3.6.
- Released FreePBX module 1.3.5 with voicemail parse-back repair and URL-persisted administration tabs.

## 2026-10-28 — AMINAZADI

- Released FreePBX module 1.3.4 with English update-check and release-history error messages.
- Released FreePBX module 1.3.3 with an English release-history tab title.
- Released FreePBX module 1.3.2 with direct recognition of effective settings in `cdr_general_custom.conf`.
- Fixed FreePBX missed-call validation to honor effective CDR settings from included configuration files and released module 1.3.1.
- Repaired organization database provisioning by accepting stable master secrets through deterministic Fernet-key derivation, added regression coverage, documented key stability, and persisted admin database pagination in the URL.
- Reversed module-release back-link arrows to match the right-to-left navigation direction.
- Added automatic persistent Ed25519 release-key generation, backup and restore support, and embedded the matching public key into uploaded FreePBX module archives before signing.
- Added a pre-start Redis AOF integrity check with timestamped backup and automatic repair for truncated append-only files, and pinned the Redis image version.
- Documented the required host memory-overcommit setting for reliable Redis persistence.
- Changed Python dependency mirror handling from simultaneous index merging to isolated sequential fallback, preventing malformed mirror responses from aborting Docker builds.
- Persisted local inference and emotion model caches in the project-root `models` directory so redeployments reuse existing downloads.
- Added one-time migration from the legacy Docker emotion-model volume and excluded project-root model artifacts from Git and Docker build contexts.

## 2026-10-22 — AMINAZADI

- پایدارسازی اجرای دستیار سوکتی با وضعیت مستقل گفتگو، ادغام رویدادها بر اساس توالی، بازیابی پاسخ‌ها و مدیریت قطع اتصال، توقف و اجرای گیرکرده.
- جلوگیری از ویرایش یا حذف گفتگوی دارای اجرای فعال و رفع رقابت میان لغو اجرا و ذخیره پاسخ.
- افزودن تلاش مجدد قابل تنظیم برای گزارش زمان‌بندی‌شده با حفظ بازه تا موفقیت، جلوگیری از اجرای تکراری، نمایش جزئیات تلاش و هشدارهای عملیاتی.
- محافظت صفحه گزارش‌ها در برابر پاسخ‌های polling دیررس و افزودن آزمون‌های گذار فرانت و بک‌اند.
- جلوگیری از اجرای هم‌زمان job تکراری دستیار و بازنویسی نتیجهٔ نهایی با رویداد یا تلاش دیررس؛ رفع رقابت تلاش‌های گزارش و اجرای تکراری ساعت ثابت در تغییر ساعت فصلی.
- پایدارسازی لینک گفتگوی موقت، بازیابی پیام‌های در حال ارسال هنگام snapshot و حفظ متن گفتگوی موقت پس از قطع اتصال در گفتگوی دیگر.

## 2026-10-19 — AMINAZADI

- Fixed a Socket.IO conversation-join race that could miss a completed reply and restore stale processing state in existing chats.

## 2026-10-17 — AMINAZADI

- کوتاه‌کردن متن ورودی‌های تاریخ فیلتر تماس‌ها برای جلوگیری از شکست دوخطی و تکرار برچسب شروع و پایان.

## 2026-10-17 — AMINAZADI

- بازطراحی بازنشانی رمز کاربران ادمین با فرم اختصاصی، تأیید تکرار رمز و پیام‌های خطای قابل‌فهم.
- نمایش هشدار ابطال نشست‌های فعال و بازخورد موفقیت پس از تغییر رمز.

## 2026-10-17 — AMINAZADI

- ساده‌سازی ورود پنل ادمین به نام کاربری و رمز عبور و حذف مرحله کد دومرحله‌ای از صفحه ورود.

## 2026-10-17 — AMINAZADI

- تماس‌های پیام‌گیر صوتی و تست سریع را با متن و شاخص‌های مخصوص پیام نمایش می‌دهد و نمودارها و امتیازهای دوطرفه را فقط برای تماس پاسخ‌داده‌شده نگه می‌دارد.
- برای تماس‌های بی‌پاسخ و ناموفق جزئیات رخداد متناسب نمایش می‌دهد و بخش‌های خالی پردازش و پیگیری را حذف می‌کند.

## 2026-10-17 — AMINAZADI

- محدودیت خرید اشتراک به دوره سالانه تغییر کرد و قیمت پلن‌های برنز، نقره‌ای و طلایی و تعرفه پردازش هر دقیقه به‌روزرسانی شد.
- سهمیه دقیقه رایگان بر اساس پلن، در دوره‌های ماهانه اشتراک تخصیص می‌یابد و پیام‌های دستیار نیز ماهانه بر مبنای تقویم تهران محاسبه می‌شوند.
- تعرفه و سهمیه دقیقه قابل تنظیم سازمانی از پنل و API حذف شد و قیمت تماس هنگام رزرو برای تسویه ثابت می‌ماند.

## 2026-10-17 — AMINAZADI

- Added shared organization-manager scheduled assistant reports with hourly intervals, local fixed hours, pause/resume, manual execution, and immutable report archives.
- Added durable tenant-scoped scheduling and worker execution with RLS, outbox delivery, duplicate prevention, quota accounting, memory snapshots, and visible failures without automatic generation retries.
- Combined all active organization memories, time-bounded vector evidence, and exact analytics; reports disclose incomplete indexing and sampled evidence coverage.
- Added an independent reports page and settings entry with URL-backed archive filters, pagination, and direct report links.

## 2026-10-17 — AMINAZADI

- Added a module download link to the VoIP configuration files panel after API key creation.

## 2026-10-17 — AMINAZADI

- Made the VoIP setup and module download buttons equal in size and shortened the API key button label.

## 2026-10-17 — AMINAZADI

- Added a GitHub module download button to the quick demo VoIP setup screen.

## 2026-10-17 — AMINAZADI

- Overlapped the cloud phone integration copy with the artwork and added a soft fading halo behind the text.

## 2026-10-17 — AMINAZADI

- Added cloud phone integration copy and a GitHub module download link below the landing page integration artwork.

## 2026-10-17 — AMINAZADI

- Added the supplied recording review illustration and cropped its transparent margins to tighten spacing above the review text.

## 2026-10-17 — AMINAZADI

- Added the supplied FreePBX and Issabel integration illustration, shortened the VoIP setup description, fixed the clipped card bottom, and tightened the gap below the artwork.

## 2026-10-17 — AMINAZADI

- Added the supplied organization profile illustration to the organization name entry step in the quick demo dialog.

## 2026-10-17 — AMINAZADI

- Sized the quick demo phone entry illustration using its full aspect ratio and tightened the gap before the phone field again.

## 2026-10-17 — AMINAZADI

- Added one-click API key creation to the VoIP quick demo with copyable credentials and downloadable FreePBX and Python Agent configuration files.

## 2026-10-17 — AMINAZADI

- Balanced mobile integration banner spacing by reducing its upward shift and applying a smaller negative bottom margin.

## 2026-10-17 — AMINAZADI

- Restored spacing below the mobile integration banner while keeping its top whitespace reduced.

## 2026-10-17 — AMINAZADI

- Removed excess top whitespace from the mobile integration banner artwork.

## 2026-10-17 — AMINAZADI

- Replaced the mobile integration banner with the latest supplied portrait artwork.

## 2026-10-17 — AMINAZADI

- Increased the vertical spacing above and below the integration banner.

## 2026-10-17 — AMINAZADI

- Increased the top and bottom padding of the security section on desktop and mobile.

## 2026-10-17 — AMINAZADI

- Matched the security items to the feature cards with desktop dividers and mobile separators.

## 2026-10-17 — AMINAZADI

- Increased the integration banner image transparency slightly.

## 2026-10-17 — AMINAZADI

- Slightly reduced the desktop and tablet integration banner width.

## 2026-10-17 — AMINAZADI

- Replaced the desktop and tablet integration banner with the latest supplied artwork.

## 2026-10-17 — AMINAZADI

- Removed the workflow timeline's bottom margin to bring the integration banner closer to the content above it.

## 2026-10-17 — AMINAZADI

- Expanded the integration banner width and minimized surrounding vertical spacing.

## 2026-10-17 — AMINAZADI

- Reduced top and bottom spacing around the integration banner on desktop and mobile.

## 2026-10-17 — AMINAZADI

- Removed excess vertical spacing around the integration banner and increased its transparency.

## 2026-10-17 — AMINAZADI

- Reduced the centered integration banner width and increased its transparency.

## 2026-10-17 — AMINAZADI

- Centered the integration banner at its natural aspect ratio and applied slight transparency.

## 2026-10-17 — AMINAZADI

- Replaced the desktop and tablet telephony integration banner with the supplied wide artwork while preserving the mobile portrait image.

## 2026-10-17 — AMINAZADI

- Added the supplied portrait integration artwork as the mobile version of the landing page banner.

## 2026-10-16 — AMINAZADI

- Added a full-width telephony integration banner section above the pricing plans.

## 2026-10-16 — AMINAZADI

- Tightened oversized landing page spacing in the feature grid, workflow, and security section.

## 2026-10-16 — AMINAZADI

- Reduced vertical padding between landing page sections on desktop and mobile.

## 2026-10-16 — AMINAZADI

- Changed the landing hero action to «تست رایگان» and wired it to open the quick demo dialog.

## 2026-10-16 — AMINAZADI

- Replaced the three start tones with one 1.5-second beep and added a square pause or resume control during recording with the equalizer hidden.

- Removed the square recorder button shell, reduced the centered equalizer to 20 bars, and kept each bar square-cornered.

- Moved the square recorder equalizer into the button center, replacing the speaker and stop icons with a shared waveform component.

- Increased the recorder equalizer to 120 bars and removed bar corner rounding.

- Replaced the radial recorder rays with compact equalizer bars along the square edges and extended each of the three start tones to 600 ms.

- Removed the quick demo recorder header copy, enlarged its square audio button, and positioned the animated equalizer around its edge.

- Added the dotted brand background to the quick demo recording page.

- Added the supplied welcome audio to the quick demo, followed it with three beeps and automatic recording, and added a square equalizer control with send and rerecord actions.

- Applied the quick demo QR login migration to the local database to resolve the server error during phone QR login.

- Replaced the route selection prompt with the selected route title after advancing to the next stage.

## 2026-10-16 — AMINAZADI

- Moved the quick demo back icon beside «آماده‌اید؟» in the route selection header.

## 2026-10-16 — AMINAZADI

- Right-aligned the quick demo flow, moved back navigation into an icon button beside the stage title, and replaced the path symbols with phone and VoIP handset icons.

## 2026-10-16 — AMINAZADI

- Changed the VoIP path description to «اتصال به صداسنج از طریق سامانه تلفنی».

## 2026-10-16 — AMINAZADI

- Rotated quick demo QR sessions after a test completes or its call is deleted, preserving plan-based usage for repeated tests.

## 2026-10-16 — AMINAZADI

- Enabled one-time QR login on the recording device and navigated to call details as soon as upload acceptance returns the call ID.

## 2026-10-16 — AMINAZADI

- Reordered the quick demo choices and renamed the VoIP option to «نصب در VOIP».

## 2026-10-16 — AMINAZADI

- Added a same-device recording route that opens the recorder with a temporary session link and reminds users to check their microphone.

## 2026-10-16 — AMINAZADI

- Moved the phone scan instruction below the QR and refined the QR frame with brand colors and scan-safe contrast.

## 2026-10-16 — AMINAZADI

- Removed the numbered scan and recording steps beneath the quick demo QR.

## 2026-10-16 — AMINAZADI

- Removed the trailing radio indicator and enlarged the mobile and VoIP icons on the quick demo path choices.

## 2026-10-16 — AMINAZADI

- Replaced quick demo tabs with a URL-persisted route question and radio choices, with a back action from either route.

## 2026-10-16 — AMINAZADI

- Moved «آماده‌اید؟» above the quick demo tabs and added the route selection prompt beneath it.

## 2026-10-16 — AMINAZADI

- Added URL-persisted «تست موبایل» and «نصب VoIP» tabs to the quick demo page, keeping the QR flow in the first tab and the second panel empty.

## 2026-10-16 — AMINAZADI

- Removed the QR center logo and the «تست سریع صداسنج» heading from the quick demo screen.

## 2026-10-16 — AMINAZADI

- Styled the automatically generated demo QR with a branded frame, centered logo, and concise scan instructions.

## 2026-10-16 — AMINAZADI

- Automatically creates and displays the quick demo QR after login without requiring a button click, including when reopening with a stale session query.

## 2026-10-16 — AMINAZADI

- Simplified the quick demo connection screen to a QR code and made its short-lived recording link work without a configured audio prompt.

## 2026-10-16 — AMINAZADI

- Rendered quick demo as a standalone page outside the authenticated dashboard layout and matched its connection state to the main login shell.

## 2026-10-16 — AMINAZADI

- Matched the quick demo phone login screen to the main login page layout.

## 2026-10-16 — AMINAZADI

- Updated the pricing section heading to «پلن مناسب سازمان شما».

## 2026-10-16 — AMINAZADI

- Reduced the billing period controls and animated plan prices when switching between monthly and annual billing.

## 2026-10-16 — AMINAZADI

- Lowered the ingot silhouettes and increased spacing between the gold ingot and its star.

## 2026-10-16 — AMINAZADI

- Added a small gold star beside the gold plan ingot.

## 2026-10-16 — AMINAZADI

- Updated the bronze, silver, and gold icons to match the reference ingot silhouette with a beveled rectangular body.

## 2026-10-16 — AMINAZADI

- Reshaped the bronze, silver, and gold icons into ingots with a broad top face and tapered sides.

## 2026-10-16 — AMINAZADI

- Unified bronze, silver, and gold plan artwork as matching ingot icons in tier-specific colors.

## 2026-10-16 — AMINAZADI

- Refined the bronze and silver plan artwork with clearer trophy and faceted-gem silhouettes.

## 2026-10-16 — AMINAZADI

- Replaced the bronze and silver pricing icons with distinct tier-specific symbols.

## 2026-10-16 — AMINAZADI

- Removed the extra bottom strokes from the gold and silver pricing icons.

## 2026-10-16 — AMINAZADI

- Changed the silver plan icon to a silver-gray color and removed the highlight strokes from plan artwork.

## 2026-10-16 — AMINAZADI

- Removed shadows from pricing plan artwork.

## 2026-10-16 — AMINAZADI

- Matched pricing artwork colors to each plan tier and aligned the offset shadow and highlight strokes with each icon's paths.

## 2026-10-16 — AMINAZADI

- Added editable layered 3D-style SVG artwork above each pricing plan title and removed the plan subtitle text.

## 2026-10-16 — AMINAZADI

- Added subtle dotted backgrounds to pricing plan cards and primary-colored dots to the featured plan.

## 2026-10-16 — AMINAZADI

- Reduced desktop and mobile landing header heights and adjusted logo and action sizing to match.

## 2026-10-16 — AMINAZADI

- Fixed mobile feature separators by overriding the more specific desktop column borders and row rules.

## 2026-10-16 — AMINAZADI

- Changed mobile separators in the landing feature list to single horizontal rules beneath each feature, with no extra gaps.

## 2026-10-16 — AMINAZADI

- Added single-line separators beneath timeline stages on mobile layouts.

## 2026-10-16 — AMINAZADI

- Updated the homepage hero headline to «بدون صداسنج هیچ مرکز تماسی موثر نیست».

## 2026-10-16 — AMINAZADI

- Updated the workflow section heading to «از مکالمه تا اقدام همه زیر ذره‌بین».

## 2026-10-16 — AMINAZADI

- Removed the workflow report table and step labels, enlarged timeline icons and titles, and clarified the right-to-left animated curved path for desktop and mobile layouts.

## 2026-10-16 — AMINAZADI

- Removed the workflow sample report and step labels, enlarged stage titles, and clarified timeline direction with animated arrow markers.

## 2026-10-16 — AMINAZADI

- Reworked the landing workflow into an animated five-stage timeline with a responsive path and detailed organization call report preview.

## 2026-10-16 — AMINAZADI

- Redesigned the landing workflow as a responsive three-step process above a wider, action-oriented call report preview.

## 2026-10-16 — AMINAZADI

- Replaced the dotted landing hero background with the provided transparent office illustration and removed the separate hero photo.

## 2026-10-16 — AMINAZADI

- Increased Markazi Text heading sizes by approximately 20% and tightened their line heights on the landing page.

## 2026-10-16 — AMINAZADI

- Added the locally hosted Google Fonts Markazi Text Arabic subset for all landing page headings while keeping body text in Vazirmatn.

## 2026-10-16 — AMINAZADI

- Explicitly applied the locally bundled Vazirmatn font to landing page headings and verified the client uses no remote font imports.

## 2026-10-16 — AMINAZADI

- Rewrote the landing hero headline and supporting copy to make the organizational cost of unobserved customer calls clear and motivate action.

## 2026-10-16 — AMINAZADI

- Added thin dividers between the six landing features, adapting to horizontal separators on mobile.
- Expanded the landing page features to six manager-focused capabilities: reporting, operator evaluation, searchable transcripts, conversation analysis, follow-up management, and the organization assistant.

## 2026-10-16 — AMINAZADI

- Removed rounded corners and box shadows across all client and admin interface elements.

## 2026-10-16 — AMINAZADI

- Reduced login card padding, added a visible border, and removed its rounded corners.

## 2026-10-16 — AMINAZADI

- Linked the centered client login logo to the home page.

## 2026-10-16 — AMINAZADI

- Moved the client login logo above the form card, increased its size, and limited its animation to a single autoplay.

## 2026-10-16 — AMINAZADI

- Added an assistant tool that returns the current UTC date, time, ISO datetime, and Unix timestamp, and made it available by default and configurable in admin assistant settings.

## 2026-10-16 — AMINAZADI

- Redesigned the public landing page with the panel’s forest-green and warm neutral palette, square corners, flat surfaces, and spacious responsive sections.
- Removed heading overlines and promotional decorations, simplified feature and workflow previews, and retained live administrator-managed pricing.
- Persisted the billing period in the URL and added pricing loading, empty, error, and retry states.

## 2026-10-16 — AMINAZADI

- Replaced the client login screen background image and overlay with a full-screen dotted background.
- Simplified the client login page by removing the promotional panel and centering the logo above the form.

## 2026-10-16 — AMINAZADI

- Added interrupt controls to the assistant composer and quick-chat widget, with socket cancellation for persistent and ephemeral replies.
- Resolved assistant stream completions after navigating to another conversation so training and other chat requests do not remain stuck waiting for a completion event.
- Prevented completed assistant runs with a persisted reply from being restored as active, clearing stale chat processing indicators and allowing follow-up messages.

## 2026-10-16 — AMINAZADI

- Added opt-in FreePBX voicemail scanning and a dedicated upload endpoint with idempotent, zero-credit audio transcription and analysis.
- Added voicemail call metadata, playback and transcript visibility, separate dashboard metrics, and tenant-scoped assistant search and statistics.

## 2026-10-16 — AMINAZADI

- Expanded metadata-only call ingestion to distinguish no-answer, busy, congestion, failed, and canceled Asterisk dispositions and added the matching FreePBX module release.
- Added linkedid-based read-only CDR polling, persistent cursor and retry spool, admin configuration and CDR readiness guidance, and backward-compatible module profiles.
- Added call-type visibility to assistant search results and updated the calls filter and dashboard distribution.

## 2026-10-16 — AMINAZADI

- Fixed call detail requests failing when `call_type` was passed twice to the response schema.

## 2026-10-16 — AMINAZADI

- Moved assistant socket connection status from the composer to the chat toolbar, showing a loading indicator only while connecting.
- Released the assistant composer when completion, cancellation, or restored conversation state has no active run, and synchronized generated conversation titles after replies.

## 2026-10-16 — AMINAZADI

- Added metadata-only missed-call ingestion, tenant-scoped listing and details, assistant statistics, and dashboard trends without entering audio processing or billing.

## 2026-10-14 — AMINAZADI

- Aligned Persian speech input callbacks across both assistant composers so the client TypeScript and Docker builds complete successfully.

## 2026-10-14 — AMINAZADI

- Fixed assistant archive-tab navigation by deriving the selected conversation view from the URL and preventing stale conversation loads from restoring the chat view.
- Replaced the dashboard's frequent-topic bars with a responsive word cloud that scales labels by frequency and shows each count in a badge.

## 2026-10-14 — AMINAZADI

- Changed the quick assistant button's fading outline animation to the primary color.

## 2026-10-14 — AMINAZADI

- Reorganized the client navigation with a dedicated account settings workspace for operator scoring, KPI configuration, users, integrations, and organization data.
- Matched the operator-score page heading and empty result state to the KPI dashboard, while keeping the selected period and pagination in the URL.
- Reused the dashboard’s date-range control for operator scores, including its URL-persistent custom Jalali range.
- Standardized customer-panel page headers for dashboards, calls, tasks, profile, account settings, KPI settings, API documentation, and installation requests.
- Moved two-factor authentication into the redesigned personal profile and kept billing and subscription activity on a focused account page.
- Preserved account settings tabs, KPI goal pagination, and operator score date filters in URL query parameters; redirected the former KPI settings route.

## 2026-10-14 — AMINAZADI

- Rebuilt the primary dashboard as a role-scoped KPI workspace with URL-persistent Jalali date ranges, daily performance trends, sales funnel, customer sentiment, operator comparison, talk balance, coaching, urgent actions, and period-scoped recent calls.
- Extended the KPI dashboard contract with daily trend, sentiment, talk-balance, and organization-managed widget visibility data while preserving tenant and operator data isolation.
- Added manager controls for organization-wide KPI dashboard widgets through the existing versioned and audited KPI settings workflow.
- Replaced the sales-funnel bars with a stage-shaped visual funnel and added task completion, open-task, and overdue-task dashboard charts.
- Split dashboard funnel reporting into nested contact-to-opportunity and sales-progression funnels, excluding losses from both funnel bodies and removing artificial widths for empty stages.
- Standardized both funnel cards with the dashboard card heading style and made every stage render in a fixed wide-to-narrow sequence, including zero-value stages.
- Rebuilt both dashboard funnels as continuous SVG funnels with centered in-stage labels and counts, removing the detached stage-detail text.
- Put each funnel stage label and value on a single aligned line, widened the lower funnel and outlet, and applied a progressive warm color scale.
- Added in-stage count badges, compacted the funnel body, widened its lower outlet, and placed stage conversion details in an aligned side panel.
- Centered both funnel diagrams at a fixed standard width to preserve balanced card spacing.
- Centered dashboard empty states with bordered contextual icons and replaced range-selector shadows with clear border-based states.
- Refined the responsive RTL daily performance chart and added detailed customer-sentiment donut, distribution, counts, and share visualizations.
- Strengthened empty-state icon containers with explicit two-pixel borders for clear visual separation.
- Moved detailed analytics filters, breakdowns, operator performance, and campaign reports into the dashboard and removed the standalone analytics page.
- Updated empty-state icon borders to a thin line that inherits the primary icon color.
- Fixed responsive RTL chart sizing and axis layout, removed card shadows, and separated detailed analytics sections with divider lines.
- Replaced overlapping sentiment chart labels with spaced distribution meters, added full dividers between analytics panels, and widened funnel lower stages and outlets.
- Increased the taper of both dashboard funnels while keeping their stage labels and counts centered.

## 2026-10-14 — AMINAZADI

- Compacted and aligned assistant cited-call table columns, moving call summaries into the expandable detail row.

## 2026-10-14 — AMINAZADI

- Included archived assistant-training conversations in the manager archive tab.

## 2026-10-14 — AMINAZADI

- Removed internal call identifiers from assistant source cards and expanded their ordered table with caller and recipient numbers, operator extension, direction, duration, status, and summary.
- Supplied the assistant call-search and call-detail tools with complete permitted call metadata, analysis fields, and the latest available transcript.

## 2026-10-14 — AMINAZADI

- Enforced Persian digits for all visible panel text, including asynchronously rendered content, while preserving editable and machine-readable fields.

## 2026-10-14 — AMINAZADI

- Replaced the memory filter control with the primary funnel icon and closed memory popovers on outside click or Escape.

## 2026-10-14 — AMINAZADI

- Replaced the organization-memory panel's persistent description and filter fields with compact accessible icon controls beside its close action.

## 2026-10-14 — AMINAZADI

- Standardized visible panel counts, timers, and playback rates on Persian digits while keeping machine-readable form input values intact.

- Applied a lighter typography scale across the authenticated panel while preserving hierarchy for headings, labels, controls, and emphasis.

## 2026-10-14 — AMINAZADI

- Hid call-tool and date-range controls from the organization-memory training composer.

## 2026-10-14 — AMINAZADI

- Positioned the organization-memory panel divider between the inspector and the training conversation.

## 2026-10-14 — AMINAZADI

- Added Chrome Persian speech-to-text controls to both full and quick assistant prompt composers.
- Added active-listening styling and an animated voice waveform to assistant prompt composers.
- Kept Chrome speech recognition active across pauses and rendered interim Persian transcription in the composer as the user speaks.
- Automatically stop active speech recognition as soon as an assistant message is sent.

## 2026-10-14 — AMINAZADI

- Moved organization memories from the training transcript into a responsive side inspector with URL-persistent visibility, filters, selection, and mobile overlay behavior.

## 2026-10-13 — AMINAZADI

- Ensured the launcher’s square border pulse remains visible when reduced-motion browser preferences are enabled.

## 2026-10-13 — AMINAZADI

- Changed the quick assistant launcher animation to an expanding, fading square border pulse.

## 2026-10-13 — AMINAZADI

- Consolidated the assistant sidebar navigation into URL-persistent Chats, Archives, and manager-only Training tabs.

## 2026-10-13 — AMINAZADI

- Standardized assistant visual entry points with the AI bot icon across the sidebar, assistant workspace, and quick-chat launcher.

## 2026-10-13 — AMINAZADI

- Replaced the quick assistant launcher glyph with a standard chat icon and refined the launcher motion into a direct border-pulse effect.

## 2026-10-13 — AMINAZADI

- Added manager-only interactive assistant training with tenant-isolated, reviewable, versioned organization memories and conflict-aware approval workflows.
- Applied approved organization memory to manager/operator assistant chats, transcript correction, single- and multi-stage call analysis, and operator scoring with immutable per-run snapshots.
- Added organization-memory administration, exports, audit events, optimistic concurrency, idempotent publishing, URL-persistent training views, filters, and conversation selection.
- Added migration `0043_organization_memory`, tenant provisioning coverage, role/RLS protections, regression tests, and manager-only analysis snapshot visibility.

## 2026-10-13 — AMINAZADI

- Simplified the floating assistant launcher to a standard icon-only button and moved its motion-safe pulse and float animation onto the button itself.

## 2026-10-13 — AMINAZADI

- Reduced dashboard statistic-card height by tightening their vertical spacing and scaling their icons to match the compact layout.

## 2026-10-13 — AMINAZADI

- Preserved each in-flight assistant reply independently while switching conversations, so returning to a conversation restores its live typing and tool-progress indicator instead of appearing idle.
- Replaced tool-backed call IDs in assistant responses with clean internal call links that navigate within the panel.
- Localized the assistant's `Internal Server Error` alert to Persian.
- Applied the pending assistant chat migrations through `0042_chat_message_ordinal`, restoring streamed-message persistence for databases that were still at revision `0040_asr_transcript_revisions`.
- Enlarged the assistant context-tag removal controls and used a consistent close icon for operator, conversation, date-range, and tool attachments.

## 2026-10-13 — AMINAZADI

- Moved assistant error alerts into the chat header opposite the temporary-chat and transcript-download controls, making server errors immediately visible without displacing the composer.

## 2026-10-13 — AMINAZADI

- Made assistant chat message order deterministic with a persisted database ordinal, covering message display, context construction, retries, edits, and tail deletion even when PostgreSQL assigns identical transaction timestamps.

## 2026-10-13 — AMINAZADI

- Added a role-scoped floating assistant widget for organization managers and operators outside the full assistant workspace.
- Added URL-persistent quick-chat visibility, accessible close behavior, new-conversation startup, shared assistant response rendering, context selection, message actions, citations, charts, and tool progress.
- Closed assistant context popovers when users click outside the composer in both the full workspace and quick-chat widget.
- Moved quick-chat range and tool controls into the composer surface and matched the send action height to the text area.
- Replaced the quick-chat trigger with the large outlined conversation icon, removed the duplicate header icon, and animated the panel from the trigger on open and close.
- Restored the existing quick-chat trigger layout while retaining the larger outlined conversation icon.

## 2026-10-13 — AMINAZADI

- Limited each assistant message's call table to the tool-backed calls explicitly used in its final answer, excluding broad search and background rows.
- Replaced the active conversation's sidebar chat icon with its processing marker while a response is streaming.
- Reworked the assistant processing marker as a smaller, shadow-free four-cell pulse aligned with the original sidebar treatment.
- Refined the shared assistant processing marker into a shadow-free rotating multicolor square ring.
- Removed the assistant response-loading state from the message bubble so it renders without a border, padding, avatar, or bubble tail.
- Added a motion-safe, palette-matched animated square processing marker to the exact assistant conversation sidebar item receiving a streamed response.
- Added the dotted surface treatment to the assistant conversation sidebar for visual consistency with the main panel navigation.
- Automatically collapse the main desktop navigation on the assistant workspace, preserving the assistant conversation sidebar and placing its single motion-safe menu toggle beside the conversation and archive tabs.
- Replaced the client-panel brand asset with the refined Sedasanj SVG and introduced a motion-safe animated logo across hard-load, SPA route transitions, inline page loading states, and the panel sidebar.
- Rebuilt the logo motion with a coordinated 1.6-second GSAP pen timeline, isolated filled-letter and dot masks, and an independent Canvas particle emitter with outward drift, damping, and fade; autoplay runs once with hover replay, reduced-motion support, resize handling, and animation cleanup.
- Refined the "ص" glyph with an eased continuous bowl gesture and a synchronized connected tail, keeping particles on the drawing path.
- Unified the "ص" bowl and tail into one uninterrupted pen path and timeline to eliminate the stop and acceleration jump at their join; selected dot masks by stroke identity.
- Corrected the "س" pen coverage and completed its exact silhouette within its own drawing interval instead of the final logo reveal.
- Softened SPA route loading with a translucent backdrop, progressive blur, opacity fade, and a restrained logo entrance to prevent the loading background from flashing between pages.
- Converted the route-loading overlay to a near-transparent glass surface with a stronger backdrop blur while retaining its fade transition.
- Delayed mounting each target route until its loading animation completes, then revealed the target content through the overlay fade.
- Limited the branded glass loading overlay to initial application boot so SPA navigation remains immediate.
- Kept the initial loader mounted until its full animation completes, even when authentication resolves sooner.
- Added a center-cleared, radially faded dot pattern behind the initial loading logo.

## 2026-10-09 — AMINAZADI

- Enabled upstream streaming exclusively for direct 9Router chat calls; normalized Chat Completions and Responses text/tool streams, retained JSON compatibility, and excluded reasoning from displayed answers.
- Hardened assistant SSE framing and cleanup, bounded optional title generation, and added safe error codes without logging conversation content.
- Fixed silent settings submission caused by invalid hidden-tab fields, removed unrelated AISERVICE-key dependencies, retained unsaved tab drafts, and added visible save feedback.
- Added non-persisting 9Router connection/model previews, independent model discovery results, effective provider/model validation, and recoverable encrypted-secret configuration errors.
- Audited direct ASR, analysis, assistant, correction, decision, and embedding routing; fixed ASR model metadata, correction prompt/deadline handling, and AISERVICE-independent decisions with confidence-threshold enforcement.
- Validated malformed/truncated chat and embedding responses, rejected non-finite vectors, redacted direct-provider credentials, and prevented replay after partial assistant streams.
- Documented deployment prerequisites and added provider/settings regression coverage. Live-provider and deployment verification remain pending.

## 2026-10-09 — AMINAZADI

- Isolated PyTorch wheel downloads from dependency resolution so all transitive Python packages are installed through the configured Iranian PyPI mirror instead of `files.pythonhosted.org`.
- Switched deployment Python package installation to the free Novin Cloud PyPI mirror hosted in Iran while preserving explicit overrides and the dedicated PyTorch wheel index.

## 2026-10-05 — AMINAZADI

- Added an encrypted, admin-managed direct 9Router integration with independent ASR, analysis, assistant, correction, decision, and embedding routing while preserving all existing AISERVICE paths.

## 2026-10-04 — AMINAZADI

- Added a fully Persian customer presentation document covering active Sedasanj capabilities, customer value, architecture, security, resilience, onboarding, and the near-term assistant training and scheduled reporting roadmap.

## 2026-10-03 — AMINAZADI

- Made per-minute analysis pricing tenant-specific across admin creation, active subscriptions, tenant settings, and billing consumption.
- Added tenant-scoped manual transcription recovery for terminal ASR failures, including fresh auditable jobs, durable dispatch, retry-safe credit holds, and a call-detail recovery action.
- Displayed calls semantically from caller to recipient with a directional arrow and translated call-direction values into Persian.
- Preserved timestamped conversational turns for 9Router OpenAI-compatible transcription responses and repaired invalid zero-length segment timestamps before transcript correction.
- Added timestamp-safe VAD and two-speaker diarization across ASR providers, immutable transcript revision history with no-charge retranscription and rollback, version-aware conversation metrics and exports, and warning-only correction uncertainty with structural model failover.
- Added a safe text-format fallback and compatible response normalization for empty 9Router transcription JSON responses, while preventing deterministic empty transcripts from entering the retry loop.
- Recovered empty remote ASR responses through VAD window decoding and allowed a silent stereo channel to be skipped without discarding the speaking channel.
- Accepted correction JSON embedded in prose or Markdown and safely resegmented monolithic correction text against immutable source segment identities with explicit uncertainty provenance.
- Normalized caller and dialed numbers from Asterisk and manual uploads to English digits and the canonical Iranian local format while preserving internal extensions.
- Added distinct, accessible color badges for call processing statuses, sentiments, and sales outcomes across call lists and details.
- Highlighted a newly selected Jalali date with the primary color before confirming date-time values.
- Changed transcript-correction model priority to submit one AISERVICE task at a time and advance to the next text model only after the current model ends in technical failure.
- Fixed route-aware AI model settings so inactive optional 9Router prompts no longer block saving, and exposed safe rejected-model details for ASR failures.
- Installed backend runtime and emotion dependencies directly from `pyproject.toml` without building the local project package, preserving binary-only installation for core services while allowing FunASR's source-only transitive dependencies to use an explicitly bootstrapped build backend.
- Removed the privileged PostgreSQL settings lookup from Apache AGE readiness checks so the backend can start with its restricted runtime role while still verifying extensions, graph initialization, and live Cypher execution.
- Unified operator scoring with canonical call assignments, allowed previously ineligible calls to recover after an operator mapping is added, prevented AMI destination extensions from being misidentified as answering operators, and added database support for scores requiring manual review.

## 2026-10-02 — AMINAZADI

- Added an automatic native AISERVICE fallback when the configured 9Router embedding endpoint rejects an indexing request with HTTP 422.
- Added independent admin-managed 9Router prompts for ASR, analysis, assistant chat, and typed decisions, with conditional controls and route-scoped request injection.

## 2026-10-02 — AMINAZADI

- Synchronized tenant schema verification with the live Alembic migration head and executed tenant upgrades through the worker's active Python environment to prevent false runtime revision mismatches.
- Preloaded Apache AGE for every PostgreSQL connection, pinned local PostgreSQL 17 to its matching AGE release, initialized fixed graph labels under the database owner for safe non-superuser writes, added full graph readiness checks and repair migrations, centralized Cypher execution, and restored local-only retries for graph failures without resending content to the embedding provider.

## 2026-10-02 — AMINAZADI

- Ensured manual transcript-correction requests always run the configured text model instead of silently copying the existing transcript when automatic correction is set to audio-only mode.

- Added each transcript message's call-relative date and time beneath its bubble with an accessible copy action.

- Aligned conversation avatars with their corresponding message bubble arrows.

- Removed the border, rounding, and padding around each operator score criterion row for a cleaner compact layout.

## 2026-10-02 — AMINAZADI

- Updated the assistant composer guidance to explain searchable operator and previous-conversation mentions plus the dedicated date-range and tool buttons.

## 2026-10-02 — AMINAZADI

- Generated concise Persian conversation titles with the assistant after the first successful response and applied the resulting title immediately to the conversation list.

## 2026-10-02 — AMINAZADI

- Removed the typed at-mention query from the composer after selection, leaving only the structured attachment badge on the sent message.

## 2026-10-02 — AMINAZADI

- Persisted selected assistant context on user messages and displayed operator, conversation, date-range, and tool attachments inside the sent message with accessible high-contrast colors.

## 2026-10-02 — AMINAZADI

- Rendered the shared Jalali date picker through a viewport-positioned high-z-index portal so calendars no longer expand or scroll parent layouts, and compacted the assistant context buttons with matching icons.

## 2026-10-02 — AMINAZADI

- Displayed the assistant date-range and tool selectors as distinct outlined buttons opposite the rotating composer guide.

## 2026-10-02 — AMINAZADI

- Added inline searchable at-mentions for organization operators and previous conversations, with date-range and multi-tool selectors placed beside the assistant composer guide.

## 2026-10-02 — AMINAZADI

- Added structured assistant attachments for organization-admin operator mentions, multiple previous conversations, Jalali date ranges, and multiple explicitly selected read-only tools, with server-enforced tenant, owner, role, date, and tool restrictions.

## 2026-10-02 — AMINAZADI

- Removed the scroll-to-end button shadow and increased its spacing above the assistant prompt.

## 2026-10-02 — AMINAZADI

- Changed assistant-message text to black for stronger readability.

## 2026-10-02 — AMINAZADI

- Added a centered fixed scroll-to-end control above the assistant prompt while a response is streaming and the user has scrolled away from the latest message.

## 2026-10-02 — AMINAZADI

- Added self-service profile completion for organization managers and operators, including personal introduction and preferred communication style, and supplied this read-only identity and organization context to the assistant for warm name-based personalization.
- Explicitly restricted the assistant from wallet charges, payments, settings changes, and every other organization mutation while preserving authorized read-only analysis.

## 2026-10-02 — AMINAZADI

- Compacted the desktop calls-table filters into a minimal single-row layout while retaining responsive multi-row and mobile accordion behavior.
- Restored table filter controls inside their desktop cards while preserving the collapsed mobile accordion behavior across the customer and admin panels.
- Expanded the assistant visualization tool to support bar, horizontal bar, line, area, pie, donut, radar, radial bar, scatter, composed, treemap, and funnel charts with exact status, daily trend, and operator-performance datasets.

## 2026-10-02 — AMINAZADI

- Positioned message times opposite their action icons and aligned each avatar with the message-bubble pointer instead of the action row.

## 2026-10-02 — AMINAZADI

- Displayed each assistant-chat message time in Tehran time beneath its bubble alongside the compact message actions.

## 2026-10-02 — AMINAZADI

- Improved edit-mode action contrast with an outlined light cancel button and a warm-white primary submit button on user-message bubbles.

## 2026-10-02 — AMINAZADI

- Added compact edit and copy actions below user messages, copy and retry actions below assistant messages, and branch-safe regeneration for failed or edited assistant conversations.
- Added explicit confirmation before editing an earlier user message, with tenant-scoped deletion of every later stored message before generating the replacement response.

## 2026-10-02 — AMINAZADI

- Repaired the processing-event database constraint so voice-emotion and transcript-correction jobs can persist lifecycle and retry events without failing the worker transaction.

## 2026-10-02 — AMINAZADI

- Allowed the assistant tool migration chain to complete on PostgreSQL installations without Apache AGE, while retaining graph initialization wherever the extension is available.
- Restored assistant conversation message loading by ensuring the durable assistant tool-run table can be created independently of the optional graph extension.

## 2026-10-02 — AMINAZADI

- Migrated legacy assistant embedding routing from the obsolete 9Router default to AISERVICE native embeddings and repeated Apache AGE graph initialization during the same repair upgrade.
- Added a tenant-scoped statistical visualization tool to assistant chat with responsive bar and donut charts, automatically using two columns for compatible charts and a full-width column when needed while retaining the textual answer.
- Replaced every Fluent Emoji 3D icon in the customer and admin panels with locally bundled Lucide line icons from the project's Iconify integration, including shared statistic cards and call-detail metrics.
- Fixed assistant knowledge health and retry handling so graph failures are counted, displayed, and retried alongside vector failures, and added an idempotent Apache AGE repair migration for databases that missed graph initialization.
- Replaced assistant call-source cards with a compact responsive table whose rows expand as URL-persistent accordions for full metadata, summaries, classifications, and call navigation.
- Replaced the assistant's compact call-source links with responsive detail cards and persisted tenant-scoped call metadata including numbers, direction, duration, status, extension, intent, sentiment, and summary for each cited call.
- Rebuilt the calls list around URL-persistent status, direction, intent, sentiment, number, text, and Tehran-aware date filters with deterministic backend offset pagination, accurate totals, and direct reloadable page navigation.
- Rendered Markdown safely in both user and assistant chat messages, including lists, tables, links, quotes, and code, and required assistant responses to present dates in the Persian Jalali calendar with Persian digits.
- Restored desktop and tablet table filters, added palette-aligned alternating row highlights across both panels, and pinned each row's trailing action controls during horizontal scrolling.
- Replaced the inactive call-audio action icon with an accessible circular progress indicator that reports download progress and remains active through waveform extraction.
- Fixed multi-model ASR multipart uploads so HTTPX `AsyncClient` receives an asynchronous request stream instead of failing before the AISERVICE request is sent.
- Fixed first-run organization database provisioning when the unflushed job attempt counter has not yet received its database default, allowing migration, schema version, and backup stages to proceed.
- Made transcript-correction actions immediately observable beside the control, including queued, running, validating, accepted, and API-error feedback, while preventing an active automatic correction from appearing as an inert enabled action.
- Added Apache AGE to the PostgreSQL 17 local-development image, initialized the shared knowledge graph through an idempotent migration, granted graph schema runtime privileges, and aligned isolated-tenant schema verification with the current migration head.
- Rebuilt the organizational assistant as a scoped tool-driven agent with six read-only call, transcript, analytics, analysis, and operator-performance tools; live SSE execution timelines; persistent tool-run history; safe tenant/operator enforcement; structured planning fallback; and differentiated provider, indexing, and empty-result failures.
- Activated hybrid transcript retrieval with revision-aware overlapping chunks, vector/full-text lookup, retry metadata and backoff, independent graph/vector health, admin knowledge diagnostics, and audited retry controls.
- Extended AISERVICE chat request contracts for OpenAI-compatible assistant/tool messages, tool definitions, and tool-choice forwarding while preserving existing requests without tools.
- Added URL-persistent assistant settings for tool mode, execution limits, enabled tools, and live knowledge-index health without exposing provider secrets.
- Rebuilt transcript correction as a durable asynchronous pipeline with immutable raw transcripts, revision history, segment-level validation, deterministic idempotency, provider task tracking, retries, timeouts, and strict failure handling before downstream analysis.
- Added the admin `?tab=correction` settings surface for automatic execution, two-stage mode, ordered local/9Router audio and text model fallbacks, correction prompt, validation limits, retries, timeout, failure policy, and a live staged path test.
- Extended AISERVICE text processing with backward-compatible segment input, strict structured correction output, uncertain-item preservation, actual model and usage metadata, and mixed local/9Router ordered fallback lists.
- Standardized all speech transcription through `/v1/audio/transcriptions`, removed fixed 30-second client-side audio slicing, and retained AISERVICE VAD processing for complete per-channel tracks.
- Changed the call correction endpoint to return `202` with a durable correction run, exposed reload-safe correction state and errors, and made successful corrected revisions the official source for analysis, summaries, KPIs, and operator scoring without re-billing manual reruns.
- Replaced the detached corrected-text panel with final transcript bubbles, added a URL-persistent raw/final selector, highlighted uncertain segments, and derived speaker labels only from a valid call direction with neutral channel labels otherwise.
- Restricted assistant grounding to summaries retrieved from the vector index, removing full-transcript, lexical-search, graph, and aggregate-statistics fallbacks from model context.
- Added accessible hover and keyboard-focus tooltips to the assistant export and temporary-chat controls.
- Added UTF-8 text export to call details with speaker-separated transcript turns, timestamps, call metadata, and the corrected transcript when available.
- Added UTF-8 text export for completed messages in persistent, archived, and temporary assistant conversations.
- Shortened the overview credit unit from «تومان» to «ت» and replaced the credit-card purse artwork with a credit card across customer and admin statistic cards.
- Matched each chat bubble tail background to its parent bubble surface.
- Enabled the admin-selectable 9Router route for conversation analysis and carried it through persisted settings into the analysis worker's synchronous AISERVICE proxy call.
- Recognized AISERVICE models explicitly sourced from 9Router as remotely available even when their upstream owner is OpenAI, Codex, or another provider.
- Added selectable native AISERVICE and 9Router routes for typed decisions and embeddings, defaulted new embedding configuration to the native `/v1/embeddings` endpoint, and persisted the active settings tab in the URL query.
- Organized the admin settings page into accessible, responsive tabs for AISERVICE connection, models and routes, audio processing, prompts, and security, with independent per-tab saves.
- Rebuilt the admin AI settings surface around explicit ASR, analysis, assistant, decision, fallback, and embedding workloads, with route controls, live capability counts, availability warnings, and model selection sourced from AISERVICE.
- Replaced the fabricated embedding default and hard-coded model suggestions with the authenticated AISERVICE `kind=all` catalog so unavailable model identifiers can no longer be newly selected from the admin UI.
- Removed transcript content from desktop grid-row sizing so the insight sidebar alone defines the matched panel height and long conversations scroll internally instead of expanding the page.
- Removed the transcript panel's intermediate grid wrapper so the card directly inherits the insight sidebar row height and its internal chat scroller fills that matched height.
- Made the desktop transcript scroller flex to the full remaining height of the sidebar-aligned conversation panel, eliminating the unused blank area below short conversations.
- Increased the desktop conversation viewport to a 680–820 pixel height so more transcript messages remain visible before internal scrolling.
- Matched the conversation transcript panel height to its adjacent insight sidebar on desktop, including the loading-state layout, while preserving the stacked mobile flow and transcript scrolling.
- Replaced the money-bag glyph on credit statistic cards with a Fluent Emoji 3D purse in both customer and admin panels while retaining the money bag for sales value and revenue.
- Replaced the shared chart palette across overview, call-detail, and analytics visualizations with project-aligned green, olive, and neutral tones, removing purple, yellow, orange, blue, and saturated default colors.
- Added context-specific Fluent Emoji 3D icons to every shared statistic card and reproduced the reference card's soft texture fade beneath each icon in both customer and admin panels.
- Increased the completed-step checkmark size in the call-analysis pipeline without changing its marker dimensions or layout spacing.
- Matched every shared customer and admin statistic card to the call-metric visual language with a warm surface, olive border, fine dotted texture, square corners, and no shadow while leaving non-statistic panels plain.
- Unified customer and admin cards through the shared card component, including sales KPI statistics, two-factor settings, API documentation, and call-detail surfaces, without applying the dotted texture globally.
- Restored the original customer and admin card surfaces and limited the dotted texture to the existing intentionally textured components.
- Bound every Jalali date-picker surface, border, neutral, primary, hover, selected, and focus state to the project's exact palette tokens and removed the browser's blue focus outline.
- Aligned the Jalali date picker with the project's standard surface and neutral border tokens while reserving the primary color for navigation, hover, focus, today, and selected states.
- Smoothed the single-call metric-card dot fade with a longer multi-step opacity transition around each icon.
- Removed all Jalali date-picker shadows and enforced a bordered primary-color treatment for its container, navigation, focus, today, and selected-date states.
- Extended the dotted texture farther across single-call metric cards while preserving a clear area around each icon.
- Restyled the shared Jalali date picker across the customer and admin panels with the project green, beige, and warm-white palette, responsive sizing, polished navigation, and distinct selected, today, hover, and keyboard-focus states.

- Replaced the outlined phone symbol in the single-call header with a larger border-free Fluent Emoji 3D telephone icon.
- Made follow-up task cards denser and replaced the labeled edit action with a compact accessible icon button.
- Replaced the single-call metric glyphs with locally bundled Fluent Emoji 3D icons and softly faded the dotted texture around their background-free top-left placement.
- Moved call follow-up tasks directly below the processing report on the single-call page.
- Corrected the secure Asterisk setup list's RTL indentation and spacing so its text and numbering keep a consistent distance from the right edge.
- Reduced and balanced the top spacing above the assistant conversation and archive tabs.
- Added an explicit cancel action to assistant conversation title editing and reset the temporary title on button or Escape cancellation.
- Replaced the malformed conversation-pin glyph with a standard upright pushpin, hid row actions until hover or keyboard focus, and let chat titles use the full available width before truncating around visible actions.
- Replaced native browser confirmations with one accessible, responsive project confirmation dialog across call deletion, assistant conversation actions, and complete account-data deletion.
- Added centered, section-specific illustrated empty states to call sentiment, speaker share, transcript, follow-up tasks, smart summary, and extracted entities panels.
- Added persistent assistant conversation pinning with unpin controls, tenant-safe API state, audit metadata, and a dedicated pinned section above regular chats.
- Added explicit confirmation dialogs before assistant conversation deletion and archiving, and moved archived conversations into their own dedicated sidebar view.
- Replaced the temporary-chat lock symbol with a conversation-and-clock icon and pinned its launcher to the top-left corner of the chat workspace.
- Moved the assistant composer guidance inside the prompt field and added a rotating typewriter sequence for the send shortcut, AI fallibility notice, and future `@` mention guidance without changing the composer footprint.
- Added privacy-first temporary assistant chats whose messages and conversation history remain only in the current browser page and are never persisted as chat records.
- Added tenant-safe assistant conversation archiving, restore controls, a dedicated archived section, audit metadata, and exclusion of archived conversations from active cross-chat context.

## 2026-10-01 — AMINAZADI

- Matched the transcript correction control height and vertical alignment to its adjacent model-information icon button.
- Replaced the call action menu and labeled back control with standalone icon buttons and accessible tooltips for navigation, audio, assistant, reanalysis, and deletion.
- Aligned transcript correction opposite the conversation heading and moved the ASR model name into an accessible information-button tooltip.
- Added consistent spacing between legend icons and labels across every customer-panel chart.
- Unified transcript turns with the assistant chat's shared directional bubbles, avatars, tails, spacing, colors, and responsive sizing.
- Added a deliberate task-list exception that uses a polished square primary checkbox for completion while retaining switches everywhere else.
- Removed the divider from the call-detail hero and tightened its vertical padding, header spacing, content gap, title spacing, and metadata wrapping.
- Added the call-analysis fine-dot texture to the full navigation sidebar in both the customer and admin panels.
- Removed the circular clipping from the assistant new-conversation action so it follows the panel's square, radius-free design language.
- Localized customer webhook event switch labels into Persian while preserving their existing API event identifiers.
- Stabilized animated toggle alignment with explicit track and thumb geometry so utility generation and RTL inheritance cannot shift the control during transitions.
- Added direction-aware animated thumb movement and track-color transitions to every shared admin and customer toggle.
- Reworked toggle thumb placement with direction-aware flex alignment so RTL states use the correct logical side and the thumb remains evenly inset inside the track.
- Vertically centered the shared toggle thumb and enforced the primary green track color independently of RTL direction and generated utility availability.
- Fixed shared toggle thumb positioning in RTL layouts by isolating its movement from inherited text direction and containing it within the track.
- Replaced every checkbox in the admin and customer panels with one shared accessible toggle-switch component, including settings, plans, checkout consent, webhook events, protected exports, and follow-up completion.
- Stretched the assistant send button to the full composer height, including the keyboard-shortcut hint row.
- Corrected the follow-up tasks palette with a high-contrast green active filter, beige inactive filters, distinct open and completed status treatments, and palette-aligned task cards.
- Added a fast queued typewriter effect for streamed assistant responses and prevented the completed message from skipping unfinished animation frames.
- Added `Ctrl + Enter` message submission to the assistant composer with an inline shortcut hint while preserving plain Enter for new lines.
- Added distinct square user and assistant avatars beside every chat message with clear spacing from the directional bubble tails.
- Added compact bottom-aligned directional tails to user and assistant message bubbles with seamless rotated fills that preserve each bubble border without hollow or detached outlines.
- Replaced the assistant's three-dot typing indicator with an animated shimmer treatment for the Persian thinking-and-result status text.
- Added an accessible animated three-dot typing indicator while the assistant is waiting to stream its first response content.
- Unified the desktop assistant conversation list and chat area into one bordered panel separated by a single divider.
- Replaced blue assistant chat accents with the shared green, beige, and warm-white palette, fixed the prompt composer at the bottom of the visible chat panel, and removed its floating shadowed container so the full footer is the prompt area.
- Added a palette-matched chat icon to the assistant empty state when no messages exist.
- Made customer and admin dialogs vertically scrollable on mobile viewports so all fields and actions remain reachable.
- Converted table filter panels in the customer, organization, operator, and admin interfaces into collapsed mobile accordions while preserving their expanded desktop layout.
- Contained every customer and admin table's horizontal overflow within its own card or scroll wrapper on mobile, preventing tables and grid children from widening the page.
- Removed the outer border from the assistant conversation drawer on mobile while retaining the desktop panel border.
- Added route-aware page titles beside the mobile hamburger menu across dashboard, call, assistant, reporting, account, setup, payment, and informational pages.
- Removed the Sedasanj logo beside the customer panel title in the mobile header while preserving the logo inside the navigation drawer.
- Added a responsive assistant conversation drawer on mobile with a compact trigger, backdrop, Escape handling, and automatic close after selection.
- Switched the assistant conversation sidebar to a light surface while preserving the main sidebar's navigation structure, spacing, active states, and interactions.
- Replaced the assistant sidebar's gray surface with a dark forest treatment and converted the new-conversation action into an accessible floating button.
- Fixed the assistant conversation sidebar to the desktop viewport with full-page height and independent internal scrolling.
- Matched the assistant conversation panel exactly to the main sidebar structure and navigation states while retaining a distinct neutral background.
- Removed the filled background from both sidebar account cards and adjusted the logout control for the green sidebar surface.
- Restyled the assistant conversation list to match the main panel sidebar, including grouped navigation, full-width chat items, active-state treatment, action controls, and bounded scrolling.
- Changed role and identifier text in both sidebar account cards to warm white for consistent contrast.
- Replaced blue across the in-progress call pipeline and primary chart palette with vivid system-aligned greens.
- Unified customer and admin sidebar hover styling with the active-item green and warm-white color treatment, removing the third gray navigation state.
- Replaced muted chart colors with a vivid accessible categorical palette across sentiment, trajectory, speaker, trend, and sales-funnel visualizations.
- Added a distinct neutral-gray hover state with warm-white text and icons to every customer and admin sidebar item, including the active route.
- Further softened the processing-card dot texture for a more understated appearance.
- Reduced the processing-card dot opacity for a softer background texture.
- Increased the processing-card dot contrast and applied the pattern through an override-safe background declaration.
- Added a subtle fine-dot background pattern to the call analysis pipeline card.
- Persisted the selected call-audio playback speed in browser storage and automatically restored it for subsequent recordings.
- Refined the call waveform with left-to-right seeking, a clearer progress indicator, uniform controls, playback-speed cycling, and authenticated audio download.
- Replaced the compact native call audio control with a responsive waveform player featuring playback, seeking, elapsed time, duration, and mute controls in the call header.
- Increased processing-timeline status icon size and adjusted adjacent spacing for clearer scanning.
- Replaced the processing-report text arrow with a larger outlined SVG chevron and retained the open-state rotation.
- Replaced the call-detail telephone emoji and heavy filled tile with a crisp outlined phone icon on a light, palette-matched surface.
- Changed all call-detail header typography, numbers, controls, and icons to black for maximum clarity.
- Removed green typography and icons from the call-detail header, retaining green only as the top accent rule.
- Replaced green in the call-header badges with light warm-white and beige surfaces plus neutral gray text.
- Reworked the call-detail header with the exact shared palette, replacing the blue gradient, blue icon treatment, red status, and mismatched action-menu colors.
- Standardized RTL select controls in both panels with a palette-matched chevron and consistent spacing from the left edge.
- Removed gray from both sidebars and established explicit states: green base, warm-white active navigation, beige hover/account surfaces, and green active indicators.
- Applied the exact four supplied palette values directly in both panel stylesheets: green navigation/actions, warm-white canvas/cards/inputs, beige borders, and gray secondary content; removed all corner radii from authenticated customer and admin surfaces, including charts and tooltips.
- Unified the customer and admin panel color systems around the shared `#4B6E48`, `#B2AC88`, `#898989`, and `#F2F0EF` palette, including navigation, controls, states, and data visualizations.
- Applied the grouped desktop sidebar, responsive right-side drawer, standalone white logo, and role-aware navigation to the customer panel.
- Fixed the sidebar logo filter so the source image background blends into the dark sidebar instead of rendering as a white rectangle.
- Simplified the admin sidebar header to the standalone white Sedasanj logo on its dark background.
- Redesigned the admin navigation as a grouped desktop sidebar and an accessible right-side drawer with a hamburger trigger on tablet and mobile layouts.
- Pinned all production database, cache, object-storage, model-cache, and observability volumes to stable, configurable Docker volume names so repository directory changes cannot create empty replacement data stores.

## 2026-09-30 — AMINAZADI

- Ensured idempotent seed runs provision the legacy active subscription required by assistant entitlements, including repair of tenants created after commerce migrations.
- Added configurable external DNS resolvers to AI-facing application containers and classified provider DNS/network failures as retryable instead of terminal generic ASR failures.
- Fixed native AISERVICE ASR requests being rejected when the upstream service also has an independently configured 9Router speech model.
- Added a complete local environment template and corrected development commands to run Alembic, seeding, and Uvicorn through the project-managed Python environment with the local Docker ports.
- Switched the local PostgreSQL image to PostgreSQL 17 with pgvector so the full local migration chain can run without rebuilding or deleting existing local data.
- Restricted every AI workload to the single admin-managed AISERVICE connection, added explicit per-model endpoint routing for ASR, durable analysis, assistant chat, typed decisions, and embeddings, and made AISERVICE ASR uploads always use documented gzip multipart transport.
- Unified every admin and customer date input on the shared Jalali date-time picker, including KPI goal windows and customer/admin installation scheduling.
- Added an admin-managed LLM provider switch shared by call analysis and the intelligent assistant, ensuring AISERVICE routing no longer depends on the deployment environment default.
- Normalized object-shaped top-level LLM sentiment output before extraction validation so valid analyses no longer fail after JSON repair.
- Repaired legacy tenant balance-cache nulls, added runtime normalization for billing and payment mutations, and enforced zero defaults to prevent admin top-up failures.
- Fixed tenant control-plane migration compatibility with asyncpg by executing each PostgreSQL command separately.
- Fixed asyncpg compatibility across identity projection, tenant backup, hybrid knowledge, and sales KPI migrations by preventing multi-command prepared statements and added migration regression coverage.

## 2026-09-29 — AMINAZADI

- Hardened the sales KPI center after review: enforced operator-scoped CRM metrics and private filter data, corrected AI opportunity denominators and cumulative funnel math, added prior-period deltas and anomaly actions, applied the configured SLA and confidence thresholds, activated versioned sales taxonomies in prompts and stored results, made CRM ingestion concurrency-safe, and sequenced completion webhooks after operator scoring.
- Added regression coverage for KPI ratios, cumulative funnel behavior, opportunity eligibility, and taxonomy validation.

## 2026-09-29 — AMINAZADI

- Added a tenant-safe sales KPI center with AI/CRM outcome separation, conversion coverage, sales funnel, campaign/source analysis, operator coaching, action center, team and time-bound membership management, versioned KPI settings, dated goals, and responsive manager/operator dashboards.
- Added structured sales extraction with evidence, confidence, funnel stage, objections, product, win/loss reason, and next action; added CRM-authoritative idempotent outcome ingestion and signed `sales.insight` webhook delivery.
- Extended VoIP ingest with campaign, source, and external reference metadata while preserving unknown attribution when metadata is absent.
- Added automated database-per-organization provisioning, encrypted tenant connection registry, lazy tenant routing, isolated PostgreSQL roles, pgvector/Apache AGE database bootstrap, resumable legacy-tenant migration, validation, rollback windows, provisioning worker, and admin migration monitoring.
- Added canonical call-to-operator assignments, strict self-only operator retrieval, operator access to the call assistant, immutable privacy instructions, and deterministic polite refusal for cross-tenant and cross-operator requests.
- Added the pinned PostgreSQL 16 image build with pgvector and Apache AGE plus tenant migration configuration and security tests.
- Added a central identity source of truth with durable, idempotent operator projection, bounded provisioning retries, sequential fleet schema upgrades, encrypted per-tenant dumps, retention cleanup, checksums, and backup visibility in the admin panel.
- Added AISERVICE typed-decision settings, scoped credentials, GLiNER2.5 primary scoring, Laya fallback, confidence-aware operator score review states, and bounded 30-second remote-ASR chunks for long calls.
- Added opportunistic gzip multipart encoding for AISERVICE ASR uploads using its documented `audio_encoding` contract.
- Added five-level decision rubrics and removed LLM-generated JSON from operator scoring.
- Added tenant-aware durable outbox dispatch, worker database resolution, payment callback routing, maintenance fan-out, canonical operator-call authorization, and stale identity-projection rejection.
- Added resumable destructive-safe tenant copying with maintenance-first draining, zero-row validation, canonical content digests, guarded rollback, and automatic vector/AGE knowledge backfill.
- Added admin-managed embedding provider settings and hybrid assistant retrieval with model-scoped vectors and tenant-local Apache AGE graph context.
- Hardened tenant cutover and fleet upgrades against stale-source fallback, preserved pre-migration tenant states, added runtime identity/schema/extension/graph verification, and removed pooled session-level RLS privilege leakage.
- Routed platform operations and commerce administration across tenant databases, added tenant-safe financial mutations and global plan-reference synchronization, and fixed job draining under forced RLS.
- Paused outbox delivery for non-active tenants, prevented stale-source outbox resolution after cutover, and re-armed copied queued jobs to avoid loss during the maintenance boundary.

## 2026-09-27 — AMINAZADI

- Added an admin-selectable, independently credentialed OpenAI-compatible ASR provider for 9Router.
- Changed the AI provider default and saved legacy VoiceSanj URL normalization to HTTPS, with a clear redirect error.
- Released FreePBX module 1.1.7 with read-only answered-extension lookup from exact-uniqueid CDR records and sidecar-safe JSON queue handling.
- Released FreePBX module 1.1.6 with sidecar-aware sweep filtering and explicit empty-recording diagnosis.
- Released FreePBX module 1.1.5 with lossless INI configuration encoding and deployed-runtime verification.
- Released FreePBX module 1.1.4 with legacy SQLite compatibility and recovery of inbound metadata after pre-upload state failures.
- Released FreePBX module 1.1.3 with GSM executable permission repair and runtime-aware import validation.
- Released FreePBX module 1.1.2 with verified migration from legacy core-patch backups and fail-closed handling for mismatched states.
- Released FreePBX module 1.1.1 with mandatory pre-installation backups, checksum verification, and a controlled restore helper.
- Added authenticated ingest configuration validation for API keys, transport, and optional ZIP passwords.
- Marked insufficient-credit and quota responses as retryable without losing queued calls.
- Added separate browser-generated FreePBX JSON and Python Agent TOML downloads.
- Added local re-entry and validation for exporting existing API-key configuration without storing the secret.
- Added Python Agent credit-blocked scheduling and durable dead-letter metadata.
- Added the standalone FreePBX module 1.1.0 release with PHP 7.4 compatibility, versioned import, atomic apply and rollback, explicit transports, durable queue states, retention cleanup, and pinned binary checks.
# Unreleased

- AMINAZADI: Redesigned plan-specific signup pages to match the login page layout and display the official artwork for the selected plan.
- AMINAZADI: Display OTP destination numbers in local Iranian format without the +98 country prefix.
- AMINAZADI: Log phone OTP codes only in development when SMS.ir credentials or its verification template are not configured; production still rejects the request.
- AMINAZADI: Centered the OTP delivery hint showing the destination mobile number.
- AMINAZADI: Moved the OTP expiry countdown into a clock button, revealed resend after expiry, and removed link underlines in phone auth.
- AMINAZADI: Replaced single OTP fields with six digit inputs supporting paste and keyboard navigation, and disabled browser validation tooltips in phone authentication.
- AMINAZADI: Slightly reduced the close icon size and weight.
- AMINAZADI: Fixed close icon sizing by increasing selector specificity so inherited button typography no longer overrides it.
- AMINAZADI: Increased only the quick demo dialog close icon size while keeping its button dimensions unchanged.
- AMINAZADI: Enlarged the quick demo dialog close control and removed the SMS delivery helper text from phone entry.
- AMINAZADI: Restored a stronger top-only mobile glow, increased section height, and positioned copy above the agent's head.
- AMINAZADI: Limited the mobile hero-style gradient to the top edge, moved the copy higher, and cleared the image around the agent.
- AMINAZADI: Raised the mobile quick demo content, sized its button to fit, and spaced the arrow icon from its label.
- AMINAZADI: Centered the mobile quick demo copy at the top of the section.
- AMINAZADI: Applied the hero's canvas-tinted gradient treatment to the quick demo background, mirrored behind the left-side copy.
- AMINAZADI: Removed the section-wide tint and confined a subtle transparent glow to the copy area.
- AMINAZADI: Reframed the quick demo background to show more of the lower image area across screen sizes.
- AMINAZADI: Reduced the quick demo section height and copy side glow, and shifted the desktop background image to move the agent away from the text.
- AMINAZADI: Matched the quick demo section's translucent halo to the hero and reduced excess top space by reframing the background.
- AMINAZADI: Removed the solid light background from the quick demo section and limited the white glow to the copy area.
- AMINAZADI: Changed the quick demo section heading to «همین حالا امتحان کنید».
- AMINAZADI: Placed the quick demo heading directly above its copy and removed the copy panel background.
- AMINAZADI: Refined quick demo section layout, image framing, white glow, and copy placement across desktop, tablet, and mobile widths.
- AMINAZADI: Removed the kicker text above the quick demo heading.
- AMINAZADI: Centered the quick demo heading above the background image and moved its supporting copy and action to the left.
- AMINAZADI: Set the quick demo section image as its full-width background and added responsive white glow treatment behind the copy.
- AMINAZADI: Removed the quick demo section background and added the provided call center image.
- AMINAZADI: Added authenticated Socket.IO assistant delivery with durable queued conversation runs, ordered resumable event storage, Redis fan-out, ephemeral live socket replies, and WebSocket proxy support.
