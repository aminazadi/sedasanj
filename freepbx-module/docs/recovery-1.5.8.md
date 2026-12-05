# Recovering recordings stuck on `SS-UPL-1004` (module 1.5.8)

Runbook for a PBX that queued nothing because its extensions have IDs the old
endpoint rule rejected (the live box had the ten-digit `9118584020`). Nothing
in here is confirmed on a lab PBX yet — ⚠ needs lab confirmation.

## What 1.5.8 changes

- Endpoint IDs of 1-16 digits now resolve from the CDR (`PJSIP/9118584020-…`,
  `SIP/7-…`, `DAHDI/g1/<number>`).
- `IngestMapper` falls back to the call's own CDR `channel`/`dstchannel` when
  no PJSIP endpoint matches.
- The `SS-UPL-1004` retry runs every `queue.metadata_retry_seconds` (300 s)
  until `queue.metadata_grace_seconds` (30 min), instead of backing off to 1 h.

## Order of steps

1. **Snapshot before anything else** (read-only):

   ```bash
   sudo sqlite3 /var/lib/asterisk-recording-uploader/state.sqlite \
     "select count(*), status, last_error_code from jobs group by status, last_error_code;"
   sudo find /var/spool/asterisk-recording-uploader/failed -name '*.json' | wc -l
   ```

   Keep the output; it is the "before" picture.

2. **Install 1.5.8** (root). Upload `asterisk-module-1.5.8.zip` in Module Admin
   and run the activation command it shows, or:

   ```bash
   sudo ./recuploader/install.sh
   fwconsole ma list | grep recuploader
   ```

   Expect `<version>1.5.8</version>`. The install takes its own backup.

3. **Let the queue drain first.** Jobs still in the queue keep their original
   `metadata_deadline_epoch`; once it has passed they fail permanently into
   `failed/` with `SS-UPL-1004` — where step 4 can pick them up. New calls after
   the install are resolved by the fallback and upload normally.

   ```bash
   sudo tail -f /var/log/asterisk-recording-uploader/uploader.log
   ```

   Run step 4 only after the `SS-UPL-1004` jobs in `state.sqlite` stop being
   retried (the count in step 1 no longer grows).

4. **Preview the recovery** (writes nothing):

   ```bash
   sudo php /usr/local/bin/asterisk-recording-uploader/bin/recover-unresolved.php --dry-run
   ```

   The run reads the CDR once per manifest, so it can take minutes; every
   tenth checked recording prints `checked N failed recordings`. The last line
   is the authoritative `recovered / unresolved / skipped / problems` count.

   - `recovered` — resolvable; `unresolved` — the CDR has no usable party
     (recorded as `SS-SWP-1001`); `skipped` — other error codes (only
     `SS-UPL-0422`/`SS-UPL-1004` are considered).

5. **Recover for real** (same command without `--dry-run`). Each recording is
   moved back to the spool, its sidecar rewritten with the resolved parties,
   and the job re-queued at attempt 0.

6. **Check the result** on the Seda Sanj panel: the calls should appear with the
   correct caller/dialed numbers, `direction` and `pbx_evidence=cdr` in the
   module log.

## Calls that will still not upload

- Internal calls recorded with a `src-` style filename and no `exten-` prefix
  have no `direction`; the CDR fallback needs one. Those stay unresolved until
  the dialplan passes `internal` explicitly (tracked separately; the
  `mix-stereo` argument exists, the FreePBX hook does not yet pass it).
- Calls with no CDR row at all (CDR disabled or purged) cannot be recovered.
