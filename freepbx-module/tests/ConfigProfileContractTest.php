<?php
require __DIR__ . '/../engine/autoload.php';

$fixture = file_get_contents(__DIR__ . '/fixtures/freepbx-config.v1.json');
$settings = Engine\ConfigProfile::parse($fixture);
if (($settings['missed_calls_enabled'] ?? null) !== '0' || ($settings['missed_calls_poll_interval_seconds'] ?? null) !== '30') {
    throw new RuntimeException('Missed-call fixture settings were not parsed correctly.');
}

if (array_key_exists('voice_bridge_enabled', $settings)) {
    throw new RuntimeException('Legacy imports must preserve the local voice setting.');
}
$profile = json_decode($fixture, true);
foreach ([true, false, null, 'false', 1] as $value) {
    $profile['settings']['general']['voice_bridge_enabled'] = $value;
    try {
        $parsed = Engine\ConfigProfile::parse(json_encode($profile));
        if (!is_bool($value) || $parsed['voice_bridge_enabled'] !== ($value ? '1' : '0')) {
            throw new RuntimeException('Invalid voice profile handling.');
        }
    } catch (Engine\ConfigProfileError $e) {
        if (is_bool($value)) { throw $e; }
    }
}
$profile['settings']['general']['voice_bridge_enabled'] = true;
$profile['settings']['general']['voice_presence_contexts'] = 'ext-local, custom-hints';
$parsed = Engine\ConfigProfile::parse(json_encode($profile));
if ($parsed['voice_presence_contexts'] !== 'ext-local,custom-hints') {
    throw new RuntimeException('Presence contexts did not survive import.');
}
$profile['settings']['general']['voice_presence_contexts'] = 'ext-local,ext-local';
try {
    Engine\ConfigProfile::parse(json_encode($profile));
    throw new RuntimeException('Duplicate presence contexts accepted.');
} catch (Engine\ConfigProfileError $e) {
}

$legacy = json_decode($fixture, true);
unset($legacy['settings']['missed_calls']);
$legacySettings = Engine\ConfigProfile::parse(json_encode($legacy));
if (($legacySettings['missed_calls_enabled'] ?? null) !== '0') {
    throw new RuntimeException('Configuration without missed_calls did not receive the disabled default.');
}

$ini = tempnam(sys_get_temp_dir(), 'sj-config-');
$voicemailSpool = '/var/spool/asterisk/voicemail';
$voicemailFolders = 'INBOX,Old,Urgent';
file_put_contents($ini, "[voicemail]\nspool_dir=\"\"\nspool_dir_b64=\"" . base64_encode($voicemailSpool)
    . "\"\nfolders=\"\"\nfolders_b64=\"" . base64_encode($voicemailFolders) . "\"\n");
$runtime = Engine\Config::load($ini);
unlink($ini);
if ($runtime['voicemail']['spool_dir'] !== $voicemailSpool
    || $runtime['voicemail']['folders'] !== $voicemailFolders) {
    throw new RuntimeException('Base64 voicemail settings did not survive parse-back.');
}

echo "FreePBX configuration contract passed.\n";
