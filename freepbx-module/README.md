# Seda Sanj FreePBX Module 1.5.24

Voice transport requires outbound HTTPS and WebSocket upgrade on TCP 443 to `sedasanj.ir`. The module prefers direct UDP to `voice.sedasanj.ir:51820` when available. Otherwise it carries encrypted WireGuard packets over WSS using a short-lived grant obtained with the existing module key. No inbound customer port, static IP, DNS override or public SIP service is required. Deploy the relay API before upgrading the module.

Includes the optional offline voice runtime for Debian 12 x86_64 (Asterisk 20.19.0 with pjproject 2.16, its XML documentation and the Seda Sanj tunnel). System libraries are still required. Live calls have not been verified.

## Enable private calls from Module Admin

Use the signed updater on an activated installation. A fresh unprivileged GUI install still requires one administrator activation. Root provisioning stages only the runtime matching `/etc/os-release` and CPU; no installations from network URLs. Calling requires PHP 7.4+, Python 3.9+, systemd, compatible libraries and an archive for this exact platform. Do not install over a manual agent.

1. Verify a current backup and schedule a maintenance window. Reserve loopback UDP 15060, TCP 15062–15063 and UDP 30000–32199 outside existing allocations. Confirm the local custom includes and a trusted host.
2. Save the module key and **Live connection**. Click **Enable calls**, then **Apply Config**. No separate customer WireGuard secret is needed. Setup selects a running UDP driver with SRTP and installs the private runtime, service, peer and restricted direct-device context. No outbound routes or forwarding. Existing SIP drivers are reloaded, never installed or switched.
3. Refresh the page for registration status. Registration alone does not verify audio. **Disable calls** stops the managed service and removes managed PBX blocks. **Remove agent** also deletes its isolated runtime, unit and generated secret. Apply Config after either action. The offline installer remains available for reinstallation.

`SS-VOICE-0007`: verify root activation, exact release target, systemd, SRTP, local CLI access, available ports and custom-file permissions. Resolve conflicting peers or retire the previous trunk before retrying. Never remove an unmanaged installation automatically. `SS-VOICE-0004`: check the live key, private runtime dependencies, lease and UDP 51820. Do not expose SIP. ⚠ needs lab confirmation: FreePBX includes, service startup, direct-device mapping, registration, audio and cleanup.

The separate manual provisioning instructions below are for legacy agents only.

## License and rights

This module is distributed under GPLv3+ as declared in `module.xml`; see [RIGHTS.md](RIGHTS.md) for third-party attribution, release-integrity status, and the distinction between code licensing and brand protection. Keep `assets/fonts/OFL.txt` and upstream binary license notices with distributed assets. The bundled release-signing public key is the real key the API signs releases with, so signed automatic updates work when the API holds the matching `MODULE_RELEASE_SIGNING_KEY` seed; automatic updates stay disabled on any PBX whose installed key file holds no valid 32-byte key.

Voicemail upload is disabled by default. Enable it in **Admin > Seda Sanj > Voicemail** after confirming the Asterisk service account can read `/var/spool/asterisk/voicemail`. The sweeper reads message metadata and audio without modifying mailbox files, skips `tmp`, and uploads only complete messages older than the recording settle interval. Existing messages are ignored on first activation unless backfill is explicitly enabled. GSM and wav49 inputs are converted to mono 8 kHz PCM in the private pending spool before upload; original voicemail files are never renamed, moved, or deleted.

Voicemail uses `POST /v1/ingest/voicemails`, shares the recording upload format and retry queue, and consumes no processing credit. To inspect or run one scan manually, use `php /var/lib/asterisk-recording-uploader/bin/sweeper.php --voicemail --once` or add `--report` for a dry run.

Inbound answered-extension attribution reads the completed FreePBX CDR by the recording's exact Asterisk unique ID. Only one unambiguous answered PJSIP/SIP numeric peer is sent as `agent_extension`; otherwise the field stays empty. The CDR may take several seconds to finalize, so the post-processing hook retries briefly. Existing calls already uploaded before this release are not modified.

Supported environments: FreePBX 16/17, PHP 7.4 through PHP 8.x, and Linux x86_64/aarch64.

## Install or upgrade

Supported: FreePBX 15, 16 and 17 with a command-line PHP 7.4 or newer (FreePBX 15 needs PHP 7.4 installed next to its default PHP). Module Admin refuses the install when `<depends>` are not met and lists what is missing; the **Health & Dependencies** tab of the module repeats the check and can install missing FreePBX modules (`callrecording`, `cdr`, `core`, optional `voicemail`) with one click.

### A. From the FreePBX panel (two steps)

1. **Admin > Module Admin > Upload modules**, upload the release ZIP, then install the module. Module Admin runs as the web user, so this step only registers the module and checks the requirements; it never fails for lack of root.
2. Open **Admin > Seda Sanj**. The *Activation required* notice shows the single command that finishes the installation (service, update helper, recording hook). Run it on the PBX as root and reload the page:

```bash
sudo bash /var/www/html/admin/modules/recuploader/activate.sh
```

### B. From SSH (one step)

1. Extract the release ZIP and run `sudo ./recuploader/install.sh`.
2. The installer creates a mandatory backup before its first mutation. It aborts if the backup cannot be completed or verified. The recording spool is not part of this backup.
3. Open **Admin > Seda Sanj > Import Configuration**.
4. Upload `sedasanj-freepbx-config.json`, review the masked preview, and apply it.
5. Place inbound and outbound canary calls and monitor the queue, disk space, and ingest status.

If an upload triggers a `stristr()` error, follow the [recovery guide](docs/module-upload-recovery.md) to restore the admin panel.

### Diagnostics

Every failure carries a stable code such as `SS-UPL-0401`; the module page and logs link it to its help article (`https://sedasanj.ir/help/errors/<CODE>`). On the PBX:

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/doctor.php
```

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/support-bundle.php --out=/tmp/sedasanj-support.tar.gz
```

The bundle contains the doctor report, redacted configuration, recent logs and versions; secrets are removed and phone numbers masked. The same bundle can be downloaded from **Health & Dependencies**.

### Behaviour worth knowing

- HTTP 401/403/404/405 and archive-key mismatches **pause** queued recordings ("Paused: key or account") instead of failing them; fix the key or account and they resume by themselves. Credit exhaustion (402) also pauses. Only per-recording data errors move a recording to `failed/`.
- If the stereo merge of a call fails, the mono mix is delivered instead and `SS-HOOK-1003` is logged.
- Updates refuse any release that is not newer than the installed one.

## Installation backup and restore

Every CLI or `fwconsole` installation creates a timestamped, root-only backup under `/var/backups/sedasanj-recuploader/`. The backup includes the existing module, the verified `callrecording` core file, managed Asterisk dialplan files, systemd and sudoers files, uploader binaries, configuration, state, queue, and logs. It also contains a manifest, present/absent path lists, and SHA-256 checksums.

To create the same backup manually before uploading or extracting a new release:

```bash
sudo ./recuploader/backup-installation.sh
```

Keep the printed backup directory. To verify it:

```bash
sudo sh -c 'cd /var/backups/sedasanj-recuploader/BACKUP_DIRECTORY && sha256sum -c SHA256SUMS'
```

To restore the exact pre-installation state, use the restore helper from the extracted release:

```bash
sudo ./recuploader/restore-installation-backup.sh /var/backups/sedasanj-recuploader/BACKUP_DIRECTORY
```

The restore helper verifies every checksum, rejects paths outside the fixed managed-path allowlist, stops the uploader, restores files and permissions, reloads FreePBX, and returns the service to its previous active/stopped state. Copy the backup off the PBX before production installation if the host itself is not covered by another backup system.

Upgrades from older module releases are supported when `callrecording/functions.inc.php` is already patched but the new rollback state is absent. The installer accepts that state only when a legacy `.orig` or state-directory backup reproduces the installed patched file exactly; it then imports the verified original into the new checksum-protected rollback state. Any mismatch aborts before installation changes.

### Recording hook modes

`hook_mode` selects how the module starts recordings. It lives in `/var/lib/asterisk-recording-uploader/hook-mode` and is inspected or changed with the module CLI on the PBX:

```bash
php /var/www/html/admin/modules/recuploader/hook-mode.php status
```

| Mode | What happens | Signed FreePBX files |
| --- | --- | --- |
| `patch` (default) | Two exact-string replacements in `callrecording/functions.inc.php` wrap the MixMonitor options and `MIXMON_POST` in `${EVAL(...)}` so the post-record command runs. Keeps working on installations that predate the setting. | `callrecording` shows **TAMPERED** in FreePBX and is reverted by module upgrades (the watchdog reports `SS-HOOK-1005`). |
| `dialplan` | The module's own FreePBX dialplan hook (`myDialplanHooks()`/`doDialplanHook()`) replaces the two MixMonitor lines in the *generated* `/etc/asterisk/extensions_additional.conf`. Nothing signed is touched, so `callrecording` stays verified across upgrades and `fwconsole reload` rebuilds the hook. | Byte-identical to upstream; no TAMPERED notice. |
| `off` | No recording hook is installed: the managed MixMonitor globals are removed and `callrecording` records to disk with its own settings only. Nothing is uploaded. | Byte-identical to upstream. |

Switching is opt-in and reversible, and the command does the whole transition atomically (mode file, checksum-verified rollback or re-apply of the core file, globals, `fwconsole reload`, then verification):

```bash
php /var/www/html/admin/modules/recuploader/hook-mode.php set dialplan
php /var/www/html/admin/modules/recuploader/hook-mode.php set patch
```

`set dialplan` restores the signed file through the existing checksum-verified rollback helper (it refuses when the core or backup hash changed) and fails with `SS-HOOK-1005` if the hook did not appear in the generated dialplan; a failed switch keeps the previous mode active. `install.sh` and `activate.sh` honour the stored mode: a `dialplan` install never patches the core file, and an install with the old patch keeps recording during the upgrade. The AMI and AGI designs from the decision memo are not implemented; `set ami` is reserved and rejected with `SS-HOOK-1006`. The patch-free mode is designed and tested against FreePBX 16/17 sources and the generated dialplan format; the full PBX lab matrix (fresh install, upgrade, each call type with stereo output) is listed in `TESTING.md` §7 and must pass before it becomes the default.

The watchdog (`Engine\CorePatch`, reported as `SS-HOOK-1005`) understands the mode: in `dialplan` it requires the generated hook and an unpatched core file, in `patch` it requires the verified patch, in `off` it reports the deliberate disabled state instead of drift. The MixMonitor globals block stays required in `patch`/`dialplan` and is removed in `off`.

The installer sets executable permissions on all bundled encoder directories, including GSM, in both the FreePBX module tree and the deployed runtime tree. Import validation also repairs a missing executable bit when permitted and checks the deployed runtime encoder as a fallback.

SQLite persistence uses legacy-compatible `INSERT OR IGNORE` plus `UPDATE` transactions rather than UPSERT syntax, so FreePBX distributions with older SQLite libraries can record state and queue jobs. Existing stereo recordings that stopped immediately after `Starting upload` remain in the monitor tree and are recovered by the first sweep after upgrade. Metadata for older inbound sidecars is completed from the stable FreePBX recording filename when destination or direction was not recorded.

Free-form configuration strings are stored in Base64 companion fields before PHP parses the INI file. This preserves regular-expression backslashes under `INI_SCANNER_RAW` and prevents parse-back mismatches. Installation verifies that the deployed runtime engine matches the module release before restarting the service.

The importer accepts only schema version 1 profiles targeted at `freepbx-module`. It validates the file, runtime, paths, regular expressions, binaries, API key, transport, and optional ZIP password before offering a ten-minute one-time apply token. Apply uses a parse-checked atomic configuration replacement and rolls back the KV store, file, and service when restart verification fails.

## Automatic updates

From 1.3.0 the module page checks the Seda Sanj API (`GET /v1/ingest/module/updates`, using the configured endpoint and API key) on every visit and shows a banner when a newer release is published. **Update** downloads the release, verifies its SHA-256 and Ed25519 signature, and hands it to the root-owned helper `/usr/local/sbin/sedasanj-recuploader-update` (allowed for the `asterisk` user in `/etc/sudoers.d/asterisk-recording-uploader`). The helper re-verifies the package against `/etc/sedasanj-recuploader-update/release-signing.pub`, takes the standard installation backup, swaps `/var/www/html/admin/modules/recuploader` (the old tree is kept as `.recuploader.prev`), runs `fwconsole ma install recuploader`, `fwconsole chown` and `fwconsole reload`, checks the service and registered version, and reports the result. Any failure after the swap restores the previous tree and backup and re-registers the previous version. Progress and logs are in `/var/lib/sedasanj-recuploader-update/jobs/<job>/`; the last two jobs are kept.

Requirements: the PHP sodium extension (`php-sodium`), and a root install of 1.3.0 (install.sh or `fwconsole ma install`) so the helper, key and sudoers entry exist. Installing only through the Module Admin GUI cannot provision them; the page then explains why automatic update is unavailable.

### Release signing

Releases are signed by the API with a detached Ed25519 signature over the lowercase SHA-256 hex digest of the release zip. Generate the key pair once, on a trusted machine:

```bash
openssl genpkey -algorithm ed25519 -outform DER -out release-signing.der
```

```bash
tail -c 32 release-signing.der | base64
```

```bash
openssl pkey -inform DER -in release-signing.der -pubout -outform DER | tail -c 32 | base64
```

The first base64 value (the 32-byte private seed) goes only into the API's `MODULE_RELEASE_SIGNING_KEY` environment variable; the second (the public key) is the single data line in `assets/release-signing.pub`, which must match that seed. Delete `release-signing.der` once both are stored safely. A file with no valid 32-byte key, or with the `REPLACE_WITH_BASE64_ED25519_PUBLIC_KEY` sentinel, disables automatic updates, and the release build refuses to package that artifact unless `SEDA_SANJ_ALLOW_UNSIGNED=1` is set for a local preview.

The vendored engine binaries (`7zip`, `ffmpeg`, `gsm`) are pinned by SHA-256 in `assets/vendor-binaries.sha256`. `scripts/verify-vendor-binaries.sh` runs inside the release build and refuses to package a file that does not match, so replacing an upstream build requires a reviewed manifest change:

```bash
sha256sum 7zip/7zzs-x86_64 7zip/7zzs-aarch64 ffmpeg/ffmpeg-x86_64 \
  ffmpeg/ffmpeg-aarch64 gsm/gsm-encode-x86_64
```

Line an optional entry with `?` (for example the `aarch64` `gsm` encoder, which older releases omit).

## Transport and local archive

`upload.format` controls the payload accepted by the API key: `gzip`, unencrypted `zip`, or AES-256 `zip` when `general.archive_password` is configured. `archive.format` is separate and controls only the local mono copy; its default is `gsm`.

HTTP 402 responses remain in `blocked_credit`, do not consume an attempt, and retry after `queue.credit_retry_seconds`. Pending and failed recordings are never removed by retention. Only successfully uploaded files in the configured `uploaded` directory are removed after `state.retention_days`.

## Uninstall

Run `sudo ./recuploader/uninstall.sh` to keep config, state, queue, and logs, or add `--purge` to remove them. Purge deletes pending and failed recordings and must only be used after a backup.

### Resolving `SS-UPL-0422` for the `recordcheck` destination

The audio file is ready, but the server returns `422` with `caller_number and dialed_number are required`, and the call moves to `failed`. This can happen when a dialplan label such as `recordcheck` is recorded instead of the destination number.

Since 1.5.6, the module never sends dialplan labels as numbers. It uses numeric `CDR(dnid)`/`CDR(dst)` values and keeps labels only as `dst_label`/`src_label` in the sidecar for troubleshooting. For a nonnumeric destination, it looks up the answering extension or call parties in the CDR. If no CDR exists, it uses the inbound DID as a last resort. If numbers remain unresolved, the call stays queued with `SS-UPL-1004` for up to 30 minutes (`queue.metadata_grace_seconds`) and is then retained in `failed`, not immediately deleted.

For older files, upgrade first and make a call that gets answered. Then preview recovery:

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/recover-unresolved.php --dry-run
```

If the destination can be resolved, back up `failed` before running:

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/recover-unresolved.php
```

The tool recovers only calls whose numbers can be reliably determined from the CDR or DID. Others remain in `failed` with `SS-SWP-1001`. No files are deleted. For periodic checks, schedule the same command with `--dry-run` in cron.

Verify that the destination number and answering extension in the panel match the test call. If the CDR shows multiple distinct answering parties for one call, the module does not guess a number. The call remains in `failed`; check the CDR settings and answering channel. ⚠ The exact dialplan meanings of `CDR(dnid)`/`CDR(dst)`/`FROM_DID` and behavior on FreePBX 16 and 17 need lab confirmation.

## Live module connection

Enable the live connection to SedaSanj in the FreePBX destination settings and save. It is off by default. The uploader runs the connection in a separate process under the same user. No inbound port or additional service is required. Check Telephony Servers in the organization panel. Connected means a valid response was received within the last 40 seconds, not that a voice call is active.

To stop the connection, disable the option and save. For `SS-SVC-1003`, check whether PHP CLI allows `proc_open`, then check the key and host registration. The service retries one minute after the process exits. ⚠ The service lifecycle on FreePBX 16 and 17 needs lab confirmation.

### Extension status via AMI (experimental)

The live connection uses the module's existing API key with `module:sync` permission. Send either `Authorization: Bearer` or `X-API-Key` as configured, never both. Requests with both headers are rejected. When you save the FreePBX settings, the module uses Asterisk Managers to create a local `sedasanj_presence` account with a separate random password. The service's copy is encrypted in `ami.sealed`. Click `Apply Config` after enabling or disabling this feature. Disabling it removes only the module-created account, and only if its settings are unchanged. If the account name is taken or Asterisk Managers is unavailable, check `SS-AMI-1001`. The SedaSanj connection does not depend on this account.

Do not use the FreePBX administrator account. Restrict access to `127.0.0.1` and never expose port `5038` to the internet. Check `read=call` and `write=reporting` for events and the initial list. Reporting permission can grant more than extension status access. The module sends only `Login`, `ExtensionStateList`, and `Ping`. Set `Presence hint contexts` to up to 8 unique comma-separated dialplan contexts; the default is `ext-local`. An empty snapshot is valid and stays connected, while status `-1` or `-2` removes the extension from the published state.

Legacy manual installations only: an existing `/etc/sedasanj-ami.ini` prevents automatic account creation. Set owner `root`, group `asterisk`, and mode `0640`. Enter `username` and `secret` without a section header. Use 16 to 128 printable ASCII characters without spaces for the password. Do not send this file to support. After changing the account, save the module settings to restart the service.

The module sends only the numbers and states of up to 1,000 numeric extensions from the configured presence contexts, never the caller number or AMI password. The admin panel shows only authorized extensions. Extension status does not confirm a logged call or browser phone readiness. For `SS-AMI-1001`, check the account, file permissions, local access, configured contexts and presence of hints. The next attempt after a real failure is in one minute. ⚠ Permission and context compatibility on FreePBX 16 and 17 need lab confirmation.

### Connecting a voice trunk to the SedaSanj gateway (experimental)

⚠ needs lab confirmation. Presence works independently. Calls require an operator-approved isolated agent. No native gateway trunk, public SIP listener or direct fallback. The ring hook adds only a qualified `sedasanj-local` peer alongside the desk phone. Without the agent settings, it adds no leg. Browser dialing accepts only digits with one optional leading `+`; feature codes such as `*21#` and `*97` are disabled until each feature has an explicit authorization policy. The emergency denylist is deployment-specific and is not a worldwide emergency-number registry.

The agent launches `voice-tunnel`, exchanges its ephemeral public key over the module's authenticated HTTPS connection every 30 seconds, and sends only the tunnel parameters to the helper. Lease lifetime: 90 seconds. Private Asterisk binds TCP `127.0.0.1:15062`, uses the loopback proxy on `15063`, and requires SDES-SRTP. Keep the host trusted: local packet capture can expose media keys.

1. Use a lab clone and verify a restorable backup. Disable the live connection, apply the configuration and verify that no previous managed trunk or registration remains. Keep public SIP and WSS closed. Allow outbound HTTPS to the module API and UDP to `voice.sedasanj.ir:51820`. Upgrades do not automatically remove a previous native trunk while enabled.
2. Provision a **separate**, trusted Asterisk 20 installation under `/opt/sedasanj-voice`. Copy the supplied `engine/bin/voice-tunnel/voice-tunnel-x86_64` or `voice-tunnel-aarch64` matching the PBX architecture to `/opt/sedasanj-voice/bin/voice-tunnel` as `root:root` mode `0755`, and verify its SHA-256 against `assets/vendor-binaries.sha256`. Provide `sbin/asterisk`, `lib/asterisk/modules` and the modules listed in `engine/voice-agent/modules.conf`. Do not replace the PBX binary, change `modules.conf` or share production runtime directories. Reserve UDP loopback `15060`, TCP `15062–15063` and UDP media `30000–32199` outside all existing allocations. Block unsolicited inbound signaling. Require a trusted single-host loopback: local SIP uses UDP with digest and SDES-SRTP, not TLS, so privileged local packet capture can expose media keys. Never use the local leg across hosts or on an untrusted machine.
3. In a fresh private working directory outside web roots, run `php /usr/local/bin/asterisk-recording-uploader/bin/voice-agent-prepare.php chan_sip 5160` or use `pjsip 5060`. Substitute the actual existing UDP port. This creates `voice-staging/` with a new random local secret in two private files. Never share these files. Existing settings without `driver` select `chan_sip`.
4. With administrator approval, atomically provision `voice-agent.ini` under `/etc/asterisk-recording-uploader/` as `root:asterisk`, mode `0640`. Review `local-peer.conf` and configure only the unused `sedasanj-local` peer via supported FreePBX custom configuration. Verify the selected driver accepts loopback, uses the intended UDP transport and enforces SRTP. Never change drivers. Restrict the incoming context to approved internal destinations; verify no outbound routes overlap. Example in `extensions_custom.conf`, outside managed blocks:

```ini
[sedasanj-agent-in]
exten => _[+0-9]!,1,GotoIf($[${REGEX("^[+]?[0-9]{1,32}$" ${EXTEN})} = 0]?deny)
same => n,GotoIf($[${REGEX("^[+]?(0+|0*(110|112|115|125|911|999))$" ${EXTEN})}]?deny)
same => n,GotoIf($["${DB(AMPUSER/${EXTEN}/cidname)}" = ""]?deny)
same => n,Goto(from-internal,${EXTEN},1)
same => n(deny),Hangup(21)
```

5. Install the supplied `systemd/sedasanj-voice-agent.service` manually only after checking systemd sandbox support and PHP CLI 7.4+. Enable the live connection, Apply Config and start the optional unit. Check the private instance with `/opt/sedasanj-voice/sbin/asterisk -C /run/sedasanj-voice/asterisk.conf -rx 'pjsip show registrations'` and the PBX with `sip show peer sedasanj-local` or `pjsip show endpoint sedasanj-local`. Never publish raw diagnostics. Test both directions, caller ID, bad credentials, rejected non-extension numbers, SRTP enforcement, NAT audio and desk-phone continuity if the agent stops. Do not roll out until verified.
6. `SS-VOICE-0004`: check permissions, both installations, fresh grants and gateway connectivity. A disabled bridge, expired grant or changed credentials stops the private instance and can interrupt agent calls. For rollback, disable the live connection, stop and disable the optional unit, remove only the dedicated peer, context and agent settings after backup, then Apply Config. Do not restore a direct gateway trunk.

### Manual voice bridge connection test

Open the module page first to register the host. In the organization panel, verify that this host supplies the extensions and that the registered module key has `module:sync` permission. Run as the service user:

```bash
php /usr/local/bin/asterisk-recording-uploader/bin/voice-bridge.php --once
```

`bridge:ok` means the server acknowledged the test response. Without `--once`, the connection stays in the foreground and retries after a random delay on transient errors. Press `Ctrl+C` to stop. This test does not change autostart settings, transfer audio, or execute commands over the bridge.

- Exit `1`: Check HTTPS access and proxy support for `GET` and `POST` on `/socket.io/` at the upload destination's host and port.
- Exit `2`: Check the configuration, `host_uuid` registration, and PHP CLI `curl` extension.
- Exit `3`: Access denied. Correct the module key and host registration, then retry. Never enter the key on the command line.

## Maintaining the VoIP integration

`MIXMON_POST` runs after recording ends. Asterisk expands command variables when recording starts, so the module reads the WAV header for the actual call duration. CDR lookups on FreePBX and Issabel require MariaDB and a database system time zone matching `calldate`.

The [test matrix](../docs/plans/voip-remediation-status.md) tracks queue recording, call rerouting, conferences, and migration to a patch-free hook.
