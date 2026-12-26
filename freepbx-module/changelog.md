# Changelog

## 1.5.25 — 2026-12-26 — AMINAZADI

- Released RTP and RTCP sockets after canceled or rejected early calls, preserved active audio on rejected re-INVITEs and shortened private trunk registration retries.

## 1.5.24 — 2026-12-26 — AMINAZADI

- Updated the private voice tunnel to forward media datagrams unchanged and disabled strict RTP source validation in the isolated Asterisk agent.

## 1.5.23 — 2026-12-24

- Fix browser calls dropping as soon as they connect by advertising the loopback media address (`127.0.0.1`) on the private agent trunk, so `voice-tunnel` accepts the SDP and rewrites it to the tunnel address for the gateway.

## 1.5.22 — 2026-12-23

- Add up to eight configurable AMI presence hint contexts, keep valid empty snapshots connected, and remove extensions when Asterisk reports status `-1` or `-2`.
- Disable browser feature-code dialing until per-feature authorization is defined and enforce the expanded deployment emergency denylist through the local agent.
- Show only the voice actions that fit the current state (enable, reconnect, disable or remove) instead of offering every button at once.
- Make Disable calls stop an upgraded agent even when `/etc/sedasanj-voice/unit` is missing, and name the failing exception class when the control command is run manually.
- Keep a failing voice or dialplan hook from aborting `fwconsole reload` with “Unknown Error”: the failure is logged as `SS-HOOK-1005` and recorded in the hook state instead.

## 1.5.21 — 2026-12-23

- Harden voice activation: validate the sudoers policy for the exact panel commands, stage the signed runtime with actionable `SS-VOICE-0007` failures, and fail provisioning unless the uploader service is enabled and running.
- Keep the browser phone registered while minimized so incoming calls ring in the panel, with distinct tones per call state and support for feature codes and every number FreePBX allows.
- Route browser calls through FreePBX policy and trust caller identity only from the loopback PBX peer.
- Hand browser calls straight to `from-internal` instead of pre-checking the dialplan, so FreePBX feature codes such as `*43` no longer fail with 404.
- Advertise the tunnel address as media address for the agent trunk, so RTP crosses the tunnel instead of being sent back to the gateway; show the talk timer and keep the dialpad available during a call.

## 1.5.20 — 2026-12-23 — AMINAZADI

- Let the browser phone reach any number FreePBX allows: the voice trunk hands calls to FreePBX routing instead of rejecting non-extension numbers with 603. Live PBX verification pending.

## 1.5.19 — 2026-12-22 — AMINAZADI

- Fall back to an authenticated outbound WebSocket on TCP 443 when direct WireGuard is unavailable. Repair managed agent upgrades and local peer setup. Live PBX verification pending.

## 1.5.18 — 2026-12-22 — AMINAZADI

- Ship the Asterisk XML documentation inside the offline voice runtime; without it the local Asterisk aborts with "Stasis initialization failed". Live PBX verification pending.

## 1.5.17 — 2026-12-22 — AMINAZADI

- Bundle the Debian 12 x86_64 offline voice runtime (Asterisk 20.19.0, pjproject 2.16 and voice-tunnel). Live PBX verification pending.

## 1.5.16 — 2026-12-22 — AMINAZADI

- Added opt-in voice installation from a matching offline runtime, SIP driver detection, registration status and managed removal. Requires root activation and a verified backup. Live PBX verification pending.

## 1.5.15 — 2026-12-22 — AMINAZADI

- Replaced direct voice provisioning with renewable WireGuard leases, a loopback-only private trunk and operator-staged chan_sip or PJSIP local peers. Lab verification pending.

## 1.5.14 — 2026-12-22 — AMINAZADI

- Unified the English interface, branding, error messages and documentation.
- Check running PJSIP and SRTP modules before native provisioning and restrict trunk file access.
- Added an optional, separately provisioned loopback agent for chan_sip. Live PBX verification pending.

## 1.5.13 — 2026-12-21 — AMINAZADI

- Added an opt-in live bridge to Seda Sanj, optional loopback AMI extension status, and a managed PJSIP voice trunk that rings the operator's browser softphone together with the desk phone.

- Fixed extension ring targets and the trunk TLS destination, preserved native Dial options, and isolated voice deployment backups with reload retries and rollback on partial deployment.

- Changed the FreePBX log viewer interface and status messages to English.

- Added visibility controls to the API key and ZIP archive password fields.

- Kept recordings queued during a cloud storage quota pause and showed the cause in diagnostics.

## 1.5.12 — 2026-12-08 — AMINAZADI

- Fixed internal recording recovery deriving the required end time from WAV duration when the sidecar is incomplete.

- Fixed internal recording recovery, false missed calls with connected time, and explicit voicemail backfill.

- Removed the automatic dark theme from the FreePBX module and used light surfaces for its log panels.

- Added Asterisk and queue logs with URL-based filters, a compact scrolling viewer, and one-click copying of all loaded rows.

## 1.5.11 — 2026-12-07 — AMINAZADI

- Rechecked pending missed-call events against the CDR before transmission.
- Fixed missed-call polling with native PDO prepares.
- Recovered the original mix when both recording legs are empty and kept recordings when the server only acknowledges a missed-call event.

## 1.5.10 — 2026-12-06 — AMINAZADI

- Filtered filenames in both MixMonitor audio leg options.
- Fixed CDR context handling for recording direction and verified the WAV duration fallback.
- Stopped voicemail sweeps when the cutoff cannot be saved and made voicemail reports leave the cutoff and message status alone.
- Rejected unsupported FreePBX framework versions and partial recording-hook replacements.
- Applied the same MariaDB session time zone to all CDR lookups.

## 1.5.9 — AMINAZADI

- Fixed internal calls being uploaded as inbound: FreePBX records many extension-to-extension calls on the FROM-EXTEN channel, whose `CALLFILENAME` starts with `in-` (`from-internal-1002-...`), so the hook reported them as inbound and the CDR fallback looked in the wrong place. The dialplan now passes `FILTER(iox,${CDR(dcontext)})` as the ninth argument, `mix-stereo.php` maps `i`/`o`/`x` to inbound/outbound/internal, and an explicit direction wins over the filename; an older globals block without the argument keeps the filename rule. ⚠ The `CDR(dcontext)` value seen at `MIXMON_POST` time still needs lab confirmation.
- Fixed call parties still not resolving on a legacy SIP box: FreePBX keeps the parties in the CDR's own `src`/`dst` columns (for `from-internal`/`from-trunk`) while the answered row's `dstchannel` is empty, and the channel-only rule found nothing. `CallPartyEvidence::rowEndpoints()` now falls back to a numeric `src`/`dst` value when the channel pass yields no origin or destination, so an internal or outbound call with an empty `dstchannel` resolves its dialed number; a dialplan label in `dst` is still refused.

## 1.5.8 — AMINAZADI

- Fixed calls waiting forever on `SS-UPL-1004` when the parties could not be resolved. `CallPartyEvidence::endpoint()` and `AnsweredExtension::fromCdrRows()` only accepted `PJSIP|SIP/<1-8 digits>-<suffix>` channel names, so a PBX whose extensions have longer IDs (a live box had a 10-digit one, `9118584020`) never matched a CDR row, no answered extension was ever found, and every recording was re-spooled indefinitely. The ID rule now accepts 1-16 digits and any channel suffix.
- Added a last-resort CDR fallback in `IngestMapper::resolveParties()`: it reads the call's `channel`/`dstchannel` rows with its own channel-number rule (so `DAHDI/g1/<number>`, `PJSIP/<number>-<suffix>` and plain digit values all resolve), fills a still-missing caller/dialed/agent and labels the result `pbx_evidence=cdr`. An ambiguous CDR answer still resolves nothing, and a dialplan label (`recordcheck`) is still refused, so the recording waits for the CDR exactly as before instead of uploading a wrong number.
- Fixed the `SS-UPL-1004` wait stretching to the 3600 s backoff cap: `QueueWorker` now retries on the fixed `queue.metadata_retry_seconds` cadence (default 300 s) until `queue.metadata_grace_seconds` (default 30 minutes) expires. Jobs stuck in the queue on the old cadence resume and expire normally.
- `recover-unresolved.php` prints one progress line per checked recording, so a long run over thousands of failed manifests reports what it is doing instead of appearing to hang.
- The `SS-UPL-1004` log line now carries `reason=` (`no_direction`, `no_cdr_row`, `cdr_has_no_numbers`), so a recording that can never resolve (recorded with a `src-` filename, no CDR row) is told apart from one still waiting for the CDR (`UnresolvedReasonTest.php`). It is part of the 1.5.9 build; the published 1.5.8 build does not have it.
- Tests: `CallPartyEvidenceTest.php` (long/one-digit IDs, reusable row selection), `IngestDestinationTest.php` (ten-digit ID, DAHDI source, ambiguous CDR) and the new `QueueWorkerMetadataRetryTest.php` (fixed cadence at any attempt count, permanent failure past the deadline).

## 1.5.7 — AMINAZADI

- Added a patch-free recording hook: `hook_mode` (`patch`, `dialplan`, `off`; default `patch`) selects between the existing callrecording patch and a BMO dialplan hook that replaces the two recording `MixMonitor` lines in the generated dialplan, so the signed `callrecording` module stays unmodified and is no longer reported as TAMPERED. Switching modes uses `hook-mode.php` and the existing checksum-verified rollback; `ami` is rejected as not implemented.
- `hook-mode.php status|set` reads and writes the mode atomically, keeps the managed MixMonitor globals block in step (removed in `off`), and verifies the generated dialplan after a reload (`SS-HOOK-1005` on a half-applied switch).
- The watchdog, diagnostics, `doctor` and the service start/hourly check now follow the active mode, and an unknown or `ami` mode is reported with the new `SS-HOOK-1006` instead of silently falling back. Persian help articles cover `SS-HOOK-1005` and `SS-HOOK-1006`.
- `install.sh` reads the mode before changing anything, applies or restores the patch accordingly, keeps the globals block in sync and verifies the hook after the reload; `uninstall.sh` still restores the original `functions.inc.php` and removes the globals block.
- Fixed the flaky `SecretBoxTest.php` tamper case (it could change only base64 padding bits) and `SecretBox::load()` trimming a raw key whose first or last byte was whitespace or NUL, which made a valid key fail with `SS-CFG-1005`; raw 32-byte keys are now used verbatim.

## 1.5.6 — AMINAZADI

- Added installation identity to extension sync and separated answered CDR endpoints from dialed numbers.
- Fixed inbound calls being rejected with `422 caller_number and dialed_number are required` when FreePBX supplied a dialplan label (for example `recordcheck`) as `CDR(dnid)`/`CDR(dst)` instead of a number. The hook now forwards only numeric values, keeps labels as `dst_label`/`src_label` for diagnosis, and falls back to the inbound DID. At upload time the mapper resolves the answered extension or both CDR parties; an ambiguous CDR answer is reported instead of guessed.
- Added `SS-UPL-1004`: unresolved call numbers are retried for `queue.metadata_grace_seconds` (default 30 minutes) while the CDR finalizes, then kept in `failed/` instead of being dropped immediately.
- Added `recover-unresolved.php` to re-queue `failed/` recordings whose numbers can now be resolved with confidence; the rest stay in `failed/` with `SS-SWP-1001`. It shares the manifest handling with `requeue-failed.php`.
- Added a Persian help article for `SS-UPL-1001`/`SS-UPL-1004` and clarified the API's missing-number messages.

## 1.5.5 — AMINAZADI

- Packaged internal-call direction mapping for exten-* recordings. PBX lab validation remains pending.

## 1.5.4 — AMINAZADI

- Fixed horizontal overflow in the log viewer and added an ALL minimum-level filter.

## 1.5.3 — AMINAZADI

- Fixed escaped hyphens in MixMonitor filters and restored recording direction from actual filenames so inbound answered-extension lookup runs.
- Fixed invalid dialplan destinations in old failed jobs by resolving the answered CDR extension again before upload.

## 1.5.2 — AMINAZADI

- Documented the GPLv3+ license, third-party notices, signing-key requirement, and compatible source-protection practices.
- Fixed answered-call uploads when Asterisk removes hyphens from the filename passed to the MixMonitor post-record hook while preserving them in the recorded channel filenames.
- Added end-to-end coverage for resolving the exact normalized channel filenames before stereo merge.

## 1.5.1 — AMINAZADI

- Fixed the FreePBX bootstrap crash after module upload by declaring only one PHP component in module.xml; all required web PHP extensions remain enforced during installation with SS-DEP-1002.
- Added regression coverage for scalar dependency metadata and a backup-first panel recovery procedure without changing signed FreePBX files or restarting Asterisk.

## 1.5.0 — AMINAZADI

- Added the "Sync extensions to Seda Sanj" button (Endpoint tab) that sends the FreePBX extension list to `POST /v1/ingest/extensions/sync`, with error codes `SS-EXT-1001`..`1003`.

## 1.4.0 — AMINAZADI

- Installation from FreePBX Module Admin now succeeds without root: it registers the module and shows an "Activation required" notice with the single root command (`activate.sh`) that creates the service, update helper and recording hook. `install.sh` and `fwconsole ma install` as root still provision everything in one step.
- Declared `<depends>` (PHP 7.4+, curl/zlib/json/simplexml, core, callrecording, cdr) and `<supported>` FreePBX 15, 16 and 17 in `module.xml`, and replaced the file-name `<changelog>` with inline text. FreePBX version detection now reads the first version number only (15.0.17 is no longer mistaken for 17).
- Added stable error codes (`SS-<AREA>-<NNNN>`, `ErrorCatalog`) and a structured, redacting logger: secrets, bearer tokens and configured passwords are removed, control characters cannot forge log lines, phone-like fields are masked, rotation is locked and new log files are mode 0640.
- Upload failures are classified once: HTTP 401/403/404/405 and archive/key errors now pause the recording and its queue (shown as "Paused: key or account") instead of moving every queued recording to `failed/`; credit pauses are unchanged; per-recording data errors still fail permanently; proxy and unknown errors are retried. A tick stops early when the endpoint is down, uploads time out relative to file size, and the server request ID is logged.
- A failed local archive copy (GSM encoder, ffmpeg, wideband audio) no longer blocks delivery. A failed stereo merge now logs `SS-HOOK-1003` and delivers the mono mix instead of leaving the call stranded. The merged file is created as `.part` and renamed only after its metadata sidecar exists.
- Voicemail messages that fail are retried at most every six hours instead of every sweep. Queue jobs and the recording hook now share one state record per call.
- `callrecording` patching now supports FreePBX 15, tolerates a core file that already contains the patch (upstream adoption) and is verified against the real 15, 16 and 17 sources.
- Installation backups no longer archive the recording spool. Helper classes (`UploadError`, `StagingError`, `WavFile`, ...) are autoloadable.
- Fixed the Failed counter counting metadata sidecars; added end-to-end tests that run the hook and uploader against a stub server on PHP 7.4 to 8.3 (`scripts/test-freepbx-module.sh`).

- Automatic updates now require a signed, expiring release manifest bound to the exact download (version, digest, size); older or replayed releases are refused and up to three public keys are trusted at once for key rotation.
- Added `requeue-failed.php` (put recordings from `failed/` back into the queue), hourly diagnostics reports to the Seda Sanj API, a single-instance lock for the service, and `Retry-After` handling for HTTP 429.

## 1.3.9 — AMINAZADI

- Security: every caller-controlled value in the MixMonitor post-recording command (`CALLFILENAME`, `UNIQUEID`, `CALLERID(num)`, `CDR(dnid)`, `CDR(duration)`, `CDR(dst)`, `FROM_DID`) is now passed through Asterisk `FILTER()` and revalidated by `mix-stereo.php`, closing a shell-injection path from crafted SIP user parts. The globals block is installed from the single shipped `dialplan/globals-custom-mixmon.conf` and replaced on upgrade when it differs.
- Security: saving settings, importing a configuration and starting an update now require a POST request with a per-session security token (CSRF protection); the former GET-driven save is rejected.
- Added server-side validation of the manual settings form (https endpoint, numeric ranges, enumerations, regular expressions, absolute paths, no line breaks) before anything is stored or written to config.ini.

## 1.3.8 — AMINAZADI

- Fell back to the attributed agent extension when FreePBX supplies a nonnumeric dialplan label as the call destination, preventing valid recordings from being rejected by ingest validation.

## 1.3.7 — AMINAZADI

- Fixed CDR lookups overwriting the FreePBX global database handle and breaking administration page rendering.

## 1.3.6 — AMINAZADI

- Preserved FreePBX bootstrap globals when connecting to CDR from the background poller and answered-extension lookup.

## 1.3.5 — AMINAZADI

- Fixed parse-back validation for Base64-encoded voicemail spool and folder settings.
- Persisted the active administration tab in the URL across validation, save, reload, and update actions.

## 1.3.4 — AMINAZADI

- Changed the update-check and release-history error messages to English.

## 1.3.3 — AMINAZADI

- Changed the release-history tab title to English.

## 1.3.2 — AMINAZADI

- Added a direct FreePBX custom-CDR fallback so readiness validation honors `cdr_general_custom.conf` even when include parsing is unavailable.

## 1.3.1 — AMINAZADI

- Fixed missed-call readiness validation to resolve Asterisk CDR include files, including FreePBX-managed `cdr_general_custom.conf` overrides.

## 1.3.0 — AMINAZADI

- Added in-page update checks: every visit to Admin > Seda Sanj asks the Seda Sanj API for newer releases and shows a banner with the release notes.
- Added one-click automatic updates: the release is downloaded, checked against its SHA-256 and Ed25519 signature, backed up, installed and health-checked by a root-owned helper, with automatic rollback on failure and live step-by-step progress.
- Added a release history tab.
- The installer now provisions `/usr/local/sbin/sedasanj-recuploader-update`, the release signing key and the matching sudoers entry. Automatic updates require the PHP sodium extension.
- This release must be installed manually once (install.sh or `fwconsole ma install`); later releases can be applied from the page.

## 1.2.1 — AMINAZADI

- Completed the opt-in missed-call CDR poller, JSON ingest, retry spool, service scheduling, settings, and readiness checks.
- Added forward-compatible parsing for the optional missed_calls profile section and specific unknown/missing section diagnostics.
- Standardized CDR epoch handling through the MySQL session timezone and fixed pagination placeholders for native PDO prepares.
- Added a shared web/PHP configuration contract fixture.


## 1.2.0 — AMINAZADI

- Added an opt-in voicemail sweeper with stable message deduplication, source-preserving staging, transcoding, retry, and folder/mailbox filters.
- Added FreePBX settings, status counters, CLI scanning, and backward-compatible configuration profile support for voicemail uploads.
- Routed voicemail audio to the Seda Sanj voicemail ingest endpoint without changing mailbox contents.

## 1.1.7 — AMINAZADI

- Added read-only CDR lookup for unambiguous inbound answered-extension attribution.
- Kept the extension unset when CDR evidence is missing or ambiguous.
- Prevented metadata sidecars from being consumed or migrated as JSON queue jobs.

## 1.1.6 — AMINAZADI

- Excluded metadata sidecars from sweeper audio candidates.
- Reported empty WAV recordings before invoking the GSM encoder, while preserving the source for diagnosis.

## 1.1.5 — AMINAZADI

- Fixed import rollback caused by regular-expression backslashes under `INI_SCANNER_RAW`.
- Added Base64-safe storage for endpoints, paths, secrets, and regular-expression settings.
- Changed parse-back validation to load the generated file through the production configuration codec.
- Added deployed-engine checksum verification to prevent an old runtime from restarting after upgrade.

## 1.1.4 — AMINAZADI

- Replaced modern SQLite UPSERT syntax with transactions compatible with older FreePBX SQLite libraries.
- Fixed uploads stopping immediately after the `Starting upload` log entry.
- Added destination and direction recovery for existing inbound recording sidecars.
- Added `CDR(dst)` and `FROM_DID` capture for future inbound recordings.

## 1.1.3 — AMINAZADI

- Fixed missing GSM encoder executable permissions in the FreePBX lifecycle installation path.
- Added import-time permission repair and deployed-runtime GSM encoder validation.

## 1.1.2 — AMINAZADI

- Added fail-safe migration for an already-patched FreePBX core when a verified legacy rollback backup exists.
- Kept unknown, partial, or mismatched core states fail-closed before installation mutation.

## 1.1.1 — AMINAZADI

- Added mandatory, verified pre-installation backups for CLI and FreePBX lifecycle installs.
- Added a checksum-verified restore helper with a fixed managed-path allowlist.
- Documented manual backup, verification, and rollback procedures.

## 1.1.0 — AMINAZADI

- Added versioned JSON import with masked preview, online validation, atomic apply, and rollback.
- Added explicit GZIP, ZIP, and AES-256 ZIP transports with backward-compatible defaults.
- Added durable credit blocking, collision-safe queue identifiers, metadata sidecars, dead-letter manifests, and uploaded-only retention.
- Added PHP 7.4 polyfills, dependency checks, secret-safe configuration encoding, queue status visibility, and pinned binary release verification.
