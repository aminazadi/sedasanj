<?php
// SecretBox + config.ini encryption: round trip, tamper/wrong-key detection, legacy base64,
// key file creation and the SS-CFG-1005 failure when the key is missing.
require __DIR__ . '/../engine/autoload.php';

use Engine\Config;
use Engine\ConfigError;
use Engine\IssabelSettings;
use Engine\SecretBox;
use Engine\SecretBoxError;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$dir = sys_get_temp_dir() . '/aru-secretbox-' . getmypid();
@mkdir($dir);
$oldKeyEnv = getenv('SEDA_SANJ_CONFIG_KEY');

$keyPath = "$dir/config.key";
putenv('SEDA_SANJ_CONFIG_KEY=' . $keyPath);
$box = SecretBox::load(true);
if (!is_file($keyPath)) { $fail('key file was not created'); }
if ((fileperms($keyPath) & 0777) !== 0600) { $fail('key file mode is not 0600'); }
if (filesize($keyPath) !== SecretBox::KEY_BYTES) { $fail('key file is not 32 bytes'); }

$sealed = $box->seal('sk_live_supersecret');
if (!SecretBox::isSealed($sealed)) { $fail('sealed value has no prefix'); }
if (strpos($sealed, 'sk_live_supersecret') !== false) { $fail('plaintext leaked into the sealed value'); }
if ($box->open($sealed) !== 'sk_live_supersecret') { $fail('round trip failed'); }
if ($box->seal('sk_live_supersecret') === $sealed) { $fail('nonce is not random'); }

// Any changed byte must fail the GCM tag instead of returning different plaintext.
$tampered = substr($sealed, 0, -2) . (substr($sealed, -2, 1) === 'A' ? 'B' : 'A') . substr($sealed, -1);
try {
    $box->open($tampered);
    $fail('tampered value was accepted');
} catch (SecretBoxError $exc) {
    if (strpos($exc->getMessage(), 'SS-CFG-1005') === false) { $fail('tamper error has no code'); }
}

$otherKey = "$dir/other.key";
putenv('SEDA_SANJ_CONFIG_KEY=' . $otherKey);
$other = SecretBox::load(true);
try {
    $other->open($sealed);
    $fail('a different key opened the value');
} catch (SecretBoxError $exc) {
    // expected
}

putenv('SEDA_SANJ_CONFIG_KEY=' . $keyPath);
if (SecretBox::decodeValue(base64_encode('legacy value')) !== 'legacy value') {
    $fail('legacy base64 values no longer decode');
}
try {
    SecretBox::decodeValue('%%not-base64%%');
    $fail('invalid legacy base64 was accepted');
} catch (SecretBoxError $exc) {
    // expected
}

// Writing settings must encrypt every string and read back through the same key.
$cfg = IssabelSettings::defaults();
$cfg['general']['api_key'] = 'sk_live_supersecret';
$cfg['general']['archive_password'] = 'archive-pass';
$ini = "$dir/config.ini";
IssabelSettings::write($cfg, $ini);
$body = (string) file_get_contents($ini);
if (strpos($body, 'sk_live_supersecret') !== false || strpos($body, 'archive-pass') !== false) {
    $fail('settings were written in clear text');
}
if (substr_count($body, 'enc:v1:') < 5) { $fail('string settings were not sealed'); }
$loaded = Config::load($ini);
if ($loaded['general']['api_key'] !== 'sk_live_supersecret'
    || $loaded['general']['archive_password'] !== 'archive-pass') {
    $fail('sealed settings did not round trip through Config::load');
}

// A missing key must stop the read with the documented code, not silently return empty values.
putenv('SEDA_SANJ_CONFIG_KEY=' . "$dir/missing.key");
try {
    Config::load($ini);
    $fail('a missing key was ignored');
} catch (ConfigError $exc) {
    if (strpos($exc->getMessage(), 'SS-CFG-1005') === false) { $fail('missing-key error has no code'); }
}

if ($oldKeyEnv !== false) { putenv('SEDA_SANJ_CONFIG_KEY=' . $oldKeyEnv); } else { putenv('SEDA_SANJ_CONFIG_KEY'); }
foreach ([$keyPath, $otherKey, $ini] as $file) { @unlink($file); }
@rmdir($dir);
echo "SecretBox encryption passed.\n";
