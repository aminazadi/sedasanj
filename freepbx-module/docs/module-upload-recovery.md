# Recovering the admin panel after a module upload

## Symptoms

After uploading `1.4.0` or `1.5.0`, the panel displays `stristr() expects parameter 1 to be string, array given` in `admin/bootstrap.php`. This error screen alone does not prove that Asterisk has stopped.

## Cause

Repeated `phpcomponent` entries in `module.xml` turn the dependency value into an array. The FreePBX 16 bootstrap passes it directly to `stristr()`. Version `1.5.1` has a single entry and checks all required PHP extensions during installation. A missing extension triggers `SS-DEP-1002` with reinstallation instructions.

Official sources: [FreePBX 16 bootstrap](https://github.com/FreePBX/framework/blob/release/16.0/amp_conf/htdocs/admin/bootstrap.php), [dependency checks](https://github.com/FreePBX/framework/blob/release/16.0/amp_conf/htdocs/admin/libraries/modulefunctions.class.php).

## Recovery

1. Place `asterisk-module-1.5.1.zip` in `/tmp` on the PBX server.
2. Run the following commands in a root SSH session. They first back up only the metadata file and verify the backup. No FreePBX core files change. On error, stop and check disk space, the archive path, and permissions.

```bash
bash <<'RECOVERY'
set -euo pipefail
module=/var/www/html/admin/modules/recuploader
work=$(mktemp -d /tmp/sedasanj-metadata.XXXXXX)
trap 'rm -rf "$work"' EXIT
unzip -q /tmp/asterisk-module-1.5.1.zip recuploader/module.xml -d "$work"
test -f "$module/module.xml"
backup=$(mktemp -d /var/backups/sedasanj-metadata.XXXXXX)
chmod 700 "$backup"
cp -p "$module/module.xml" "$backup/module.xml"
cmp "$module/module.xml" "$backup/module.xml"
stage=$(mktemp "$module/.module.xml.XXXXXX")
trap 'rm -rf "$work"; rm -f "${stage:-}"' EXIT
cp -p "$module/module.xml" "$stage"
cat "$work/recuploader/module.xml" > "$stage"
mv -f "$stage" "$module/module.xml"
echo "Verified metadata backup: $backup/module.xml"
RECOVERY
```

3. Reopen the panel and upload and install the full `1.5.1` archive through Module Admin. The previous step replaces only the metadata and does not replace a full upgrade. Full installation uses the module's normal backup procedure.
4. If the same error persists, check the latest error output and module status. Do not edit `bootstrap.php`. For a separate telephony issue, check service status with this read-only command:

```bash
systemctl status asterisk --no-pager
```

## Verification

The login panel should open without the array error. After full installation, both the files and the registered version should be `1.5.1`. Check one inbound and one outbound call and verify that both recordings upload. Recovery matrix on a real PBX: ⚠ needs lab confirmation.

## Prevention

`ModuleXmlTest.php` guards against releasing array-valued dependencies. `RuntimeRequirementsTest.php` checks that removing duplicate entries does not allow missing PHP extensions. If the error page exposed login credentials, change the panel password and do not share the screenshot.

## Voicemail uploads stopped with `SS-SVC-1006`

1. Check disk space and the service user's write access to the state directory.
2. If `voicemail-enabled-at` is corrupt, restore its previous value from backup. If no cutoff was saved before the outage, enable `backfill` to upload messages received during the outage. This also checks older eligible messages.
3. After fixing the problem, run `php /usr/local/bin/asterisk-recording-uploader/bin/sweeper.php --report --voicemail`. Then verify that a test message appears in the panel.

⚠ lab-required — Verify on a real PBX that processing stops when the disk is full and resumes after restart.

## Recording filenames and `SS-HOOK-1002`

The module uses `FILTER()` to restrict each leg's filename and the filename argument to the post-recording command. If this code appears after an upgrade, inspect the managed MixMonitor block and generated dialplan, apply the module settings, and make a test call. Verify that both audio files exist and the final recording is registered. ⚠ lab-required — Verify dialplan reload and actual recording on FreePBX and Issabel.
