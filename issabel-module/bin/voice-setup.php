#!/usr/bin/env php
<?php
/**
 * voice-setup.php - remove the managed loopback voice agent and its PBX blocks.
 *
 * Root only. Called by Issabel provisioning and by
 * /usr/local/sbin/sedasanj-issabel-control voice-remove on uninstall.
 */
if (PHP_SAPI !== 'cli' || !function_exists('posix_geteuid') || posix_geteuid() !== 0) { exit(1); }
require __DIR__ . '/../engine/autoload.php';

$action = $argv[1] ?? '';
if ($argc !== 2 || $action !== 'remove') {
    fwrite(STDERR, "Usage: php voice-setup.php remove\n");
    exit(2);
}
$failed = false;
try {
    if (is_file(Engine\VoiceTrunk::AUTO_CONFIG) || is_file(Engine\VoiceTrunk::AGENT_CONFIG)) {
        Engine\VoiceSetup::change('remove');
    }
} catch (Throwable $error) {
    $failed = true;
}
$python = trim((string) shell_exec('command -v python3 2>/dev/null'));
if ($python !== '' && is_file('/etc/sedasanj-voice/control')) {
    exec(escapeshellarg($python) . ' -I ' . escapeshellarg('/etc/sedasanj-voice/control') . ' remove >/dev/null 2>&1', $output, $exit);
    if ($exit !== 0) { $failed = true; }
}
if ($failed) {
    fwrite(STDERR, "SS-VOICE-0007: Review /etc/sedasanj-voice and the SedaSanj voice blocks in /etc/asterisk, then retry removal.\n");
    exit(1);
}
exit(0);
