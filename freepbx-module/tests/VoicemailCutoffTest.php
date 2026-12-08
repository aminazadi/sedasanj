<?php
// Voicemail must never ingest or mark messages ignored without a durable cutoff.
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
$summary = VoicemailSweeper::sweepOnce($cfg, $log);
if (($summary['problems'][0]['code'] ?? '') !== 'SS-SVC-1006'
    || $summary['ignored'] !== 0 || $summary['uploaded'] !== 0 || $summary['spooled'] !== 0) {
    $fail('an invalid cutoff must stop the sweep before changing message status');
}
if (!is_dir("$root/state/voicemail-enabled-at")) { $fail('the fixture did not block the cutoff file'); }

// 2. With a writable state directory the cutoff is persisted and stable, even
//    when a newer message appears afterwards.
rmdir("$root/state/voicemail-enabled-at");
file_put_contents(dirname($stem) . '/msg0001.txt', "[message]\ninvalid=yes\n");
VoicemailSweeper::sweepOnce($cfg, $log, true);
if (file_exists("$root/state/voicemail-enabled-at")) {
    $fail('a dry run persisted a cutoff');
}
$second = (int) $epoch->invoke(null, $cfg, $log, false);
if (abs($second - $old) > 5) { $fail('the first persisted cutoff is not the newest existing message'); }
if (!is_file("$root/state/voicemail-enabled-at")) { $fail('the cutoff was not persisted'); }
file_put_contents($stem . '.txt', "[message]\norigtime=$old\ncallerid=\"Test\" <09121234567>\nduration=12\n");
touch($stem . '.wav', time());
$third = (int) $epoch->invoke(null, $cfg, $log, false);
if ($third !== $second) { $fail('a persisted cutoff changed just because a message got newer'); }


$cfg['watcher']['min_file_age_seconds'] = 300;
$recent = VoicemailSweeper::sweepOnce($cfg, $log, true);
if ($recent['too_fresh'] !== 1) { $fail('both message files must be settled'); }

touch($stem . '.wav', $old);
touch($stem . '.txt', $old);
clearstatcache();
$msg = Engine\Voicemail\VoicemailMessage::fromTextFile($cfg['voicemail']['spool_dir'], $stem . '.txt', ['wav']);
Engine\StateStore::record($cfg, $msg['state_key'], 'ignored', ['source' => 'voicemail_sweeper']);
$cfg['voicemail']['backfill'] = true;
$backfill = VoicemailSweeper::sweepOnce($cfg, $log, true);
if (!in_array($msg['state_key'], array_column($backfill['problems'], 'state_key'), true)) {
    $fail('explicit backfill must reconsider a message ignored by the cutoff');
}

echo "OK VoicemailCutoffTest\n";
