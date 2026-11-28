<?php
// Voicemail cutoff: when the state directory is not writable the old code
// returned time(), so every pre-existing message was marked "ignored" and lost.
// The cutoff must always come from the newest existing message instead.
require __DIR__ . '/../engine/autoload.php';

use Engine\Config;
use Engine\Logger;
use Engine\VoicemailSweeper;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$root = sys_get_temp_dir() . '/aru-vmcut-' . getmypid();
foreach (['state', 'log', 'vm/default/100/INBOX'] as $d) { @mkdir("$root/$d", 0755, true); }
$old = time() - 3600;
$stem = "$root/vm/default/100/INBOX/msg0000";
file_put_contents($stem . '.txt', "[message]\norigtime=$old\ncallerid=\"Test\" <09121234567>\nduration=12\n");
file_put_contents($stem . '.wav', str_repeat("\0\0", 160));
touch($stem . '.txt', $old);
touch($stem . '.wav', $old);

$ini = "$root/config.ini";
file_put_contents($ini, <<<INI
[general]
endpoint = https://example.invalid/v1/ingest/calls
api_key = sk_live_testkey123456
[voicemail]
enabled = true
spool_dir = $root/vm
folders = INBOX
audio_preference = wav
[state]
state_file = $root/state/state.json
[logging]
log_file = $root/log/uploader.log
use_syslog = false
INI);
$cfg = Config::load($ini);
$log = new Logger($cfg, 'test');

$epoch = new ReflectionMethod(VoicemailSweeper::class, 'enableEpoch');
$epoch->setAccessible(true);

// 1. The cutoff file cannot be written (a directory sits in its place).
@mkdir("$root/state/voicemail-enabled-at", 0755, true);
$first = (int) $epoch->invoke(null, $cfg, $log);
if (abs($first - $old) > 5) {
	$fail('an unwritable cutoff fell back to now (' . $first . ' vs message mtime ' . $old . ') and would ignore every message');
}
if (!is_dir("$root/state/voicemail-enabled-at")) { $fail('the fixture did not block the cutoff file'); }

// 2. With a writable state directory the cutoff is persisted and stable, even
//    when a newer message appears afterwards.
rmdir("$root/state/voicemail-enabled-at");
$second = (int) $epoch->invoke(null, $cfg, $log);
if (abs($second - $old) > 5) { $fail('the first persisted cutoff is not the newest existing message'); }
if (!is_file("$root/state/voicemail-enabled-at")) { $fail('the cutoff was not persisted'); }
file_put_contents($stem . '.txt', "[message]\norigtime=$old\ncallerid=\"Test\" <09121234567>\nduration=12\n");
touch($stem . '.wav', time());
$third = (int) $epoch->invoke(null, $cfg, $log);
if ($third !== $second) { $fail('a persisted cutoff changed just because a message got newer'); }

echo "OK VoicemailCutoffTest\n";
