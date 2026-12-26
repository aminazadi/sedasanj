## 1.8.2 — 2026-12-26 — AMINAZADI

- Released RTP and RTCP sockets after canceled or rejected early calls, preserved active audio on rejected re-INVITEs and shortened private trunk registration retries.

## 1.8.1 — 2026-12-26 — AMINAZADI

- Updated the private voice tunnel to forward media datagrams unchanged and disabled strict RTP source validation in the isolated Asterisk agent.

## 1.8.0 — 2026-12-23 — AMINAZADI

- Added browser-softphone calling to the Issabel module: the optional loopback Asterisk agent (`sedasanj-voice-agent.service`), the managed local SIP peer with the `sedasanj-agent-in` context, and the browser ring leg in `macro-dial-one`.
- Added `bin/voice-control.py` and the agent systemd unit; root activation stages the signed runtime for this OS/CPU and grants only the fixed control commands (prepare/start/stop/remove) through sudoers.
- Added voice actions to the live tab: enable or reconnect, disable and remove the agent, with agent status from the shared engine.
- The ring hook reports drift as `SS-HOOK-1005` and never overwrites a non-empty or ambiguous dial string.
- Without a signed runtime for the installed OS/CPU, calls stay unavailable while recording and upload keep working; activation prints `SS-VOICE-0007`.
- Added `VoiceRingTest.php`; the Issabel suite passes on PHP 5.6, 7.4 and 8.2. Live PBX verification pending (⚠ needs lab confirmation).

## 1.7.0 — 2026-12-23 — AMINAZADI

- Added the first live-call phase for Issabel: a `voice` control operation and a Persian «تماس زنده» tab showing the bridge setting, presence contexts, local AMI account, service state and host identity.
- Added `bin/ami-sync.php` and root-helper subcommands (`ami-sync`, `ami-remove`, `ami-status`) that manage a `sedasanj_presence` AMI account (127.0.0.1 only, `read = call`, `write = reporting`) in a marked block of `manager.conf` or an included `manager_custom.conf`, with verified backups, rollback when the AMI login fails, and refusal to overwrite hand-edited blocks.
- Sealed the AMI secret with the module key at `/var/lib/asterisk-recording-uploader/ami.sealed`; it is never sent to the browser or written to logs.
- Validated `voice_presence_contexts` on Issabel with the shared context rules (max 8, unique, safe).
- Re-activation is required to install the new root-helper commands; uninstall removes the managed AMI account.
- Added `AmiSyncTest.php`; all Issabel tests pass on PHP 7.4 and 8.2. Live PBX verification pending (⚠ needs lab confirmation).

## 1.6.4 — 2026-12-23 — AMINAZADI

- Added visibility controls to the API key and archive password fields.
- Moved the management AJAX call to the official `config.php?handler=file&module=recuploader&file=ajax.php` URL, because Issabel's `/admin/.htaccess` blocks direct module PHP files.
- Kept the mono mix and both stereo legs in one absolute recording directory and passed the CDR context to the post-recording hook, so a stock Issabel with an empty `MIXMON_DIR` still yields a complete stereo recording.
- Created a lowercase UUIDv4 host identity, sent it as `X-CBI-PBX-Host` on API calls and included it in extension sync.
- Accepted the native `AMP_user` section check and an administrator-group fallback for the Issabel ACL, so the page is not locked out before the module privilege cache refreshes.
- Validated imported profiles through the shared parser, accepted both Issabel and FreePBX profile formats, expired stale previews, and restarted the service after a failed-restart rollback.
- Applied per-setting bounds, multi-line exclude patterns, header validation and proper `..` path checks when saving settings.
- Replaced raw JSON dumps with Persian tables and cards for connection, health, queue, extensions, updates and support; the support report shows the Issabel hook instead of FreePBX core-patch warnings.
- Verified update downloads by digest and size before the root helper runs, and sanitized the update status.
- Made GUI uninstall stop and disable the service and remove the activation marker through the root helper.
- Fixed the recording-recovery test path and ran it (plus control-helper tests) in the Docker test matrix; PHP 5.6, 7.4 and 8.2 pass.
- Pinned `MIXMON_DIR` to the monitor directory from the hook so on-demand `*1` and conference recordings keep an absolute path; on-demand recordings are recovered as mono, not stereo.

## 1.6.3 — 2026-12-07 — AMINAZADI

- Updated the shared engine to recheck pending missed-call events and retain valid recordings when the server only acknowledges a missed-call event.
- Fixed missed-call polling with Issabel's native PDO prepares.

## 1.6.2 — 2026-12-06 — AMINAZADI

- Matched filtered recording legs to the original MixMonitor file.
- Filtered filenames in both MixMonitor audio leg options.
- Fixed repeated dialplan application and reported the location of a conflicting MixMonitor entry.

- Made recovery copies atomic and reported missing lsof with installation guidance.

## 1.6.1 — 2026-11-26 — AMINAZADI

- Added installation guards: a mismatched Issabel bootstrap or framework version is rejected before anything is written.
- Moved the management-page JavaScript to `assets/admin.js` and kept the CSRF token in an escaped data attribute.
- Switched the admin stylesheet to the bundled Yekan Bakh fonts.
- Updated the shared engine: call-party resolution (answered extension versus dialed number, installation identity in extension sync), internal-call direction for `exten-*` recordings, dialplan labels never uploaded as call numbers, `SS-UPL-1004` CDR grace and `recover-unresolved.php`.
- Live PBX certification remains pending (⚠ needs lab confirmation).

## 1.6.0 — 2026-10-31 — AMINAZADI

- Added explicit Issabel bootstrap/framework guards and a standalone management UI asset.
- Added the Issabel 4/5 frontend with a PHP 5.4-compatible web gateway and an independent PHP 7.4+ engine.
- Added generated-dialplan integration, original recording preservation, CDR adapters, health checks and signed beta updates.
- Added mandatory verified installation backups and rollback; live PBX certification remains pending.
