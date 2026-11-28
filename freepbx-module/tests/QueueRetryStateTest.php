<?php
// Queue retry state: a re-spool must not reset the attempt counter (which
// defeated max_retries), and the SS-UPL-1004 metadata deadline plus the last
// error code must survive save()/get() instead of being recomputed from "now"
// on every attempt (the call then retried forever).
require __DIR__ . '/../engine/autoload.php';

use Engine\Config;
use Engine\Queue;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$root = sys_get_temp_dir() . '/aru-queue-' . getmypid();
foreach (['pending', 'failed', 'state'] as $d) { @mkdir("$root/$d", 0755, true); }
$ini = "$root/config.ini";
file_put_contents($ini, <<<INI
[general]
endpoint = https://example.invalid/v1/ingest/calls
api_key = sk_live_testkey123456
[queue]
spool_dir = $root/pending
failed_dir = $root/failed
[state]
state_file = $root/state/state.json
[logging]
log_file = $root/state/uploader.log
INI);
$cfg = Config::load($ini);

$audio = "$root/pending/stereo_test.wav";
file_put_contents($audio, 'RIFF');
$queue = Queue::create($cfg);

$id = $queue->spool($audio, null, ['uniqueid' => '1700000000.1', 'src' => '0912', 'dst' => '0935'], 'first try');
$job = $queue->get($id);
if ($job === null) { $fail('spool() did not create a job'); }
if ((int) $job['attempts'] !== 0) { $fail('a new job must start at 0 attempts'); }

$job['attempts'] = 7;
$job['last_error_code'] = 'SS-UPL-0401';
$job['metadata_deadline_epoch'] = 1700001800.0;
$queue->save($job);

// Re-spool the same recording (the hook and the sweeper both do this).
$again = $queue->spool($audio, null, ['uniqueid' => '1700000000.1', 'src' => '0912', 'dst' => '0935'], 'second try');
$job = $queue->get($again);
if ((int) $job['attempts'] !== 7) {
	$fail('re-spool reset attempts to ' . $job['attempts'] . ' (max_retries/backoff is defeated)');
}
if (($job['metadata_deadline_epoch'] ?? null) !== 1700001800.0) { $fail('metadata_deadline_epoch was not persisted'); }
if (($job['last_error_code'] ?? null) !== 'SS-UPL-0401') { $fail('last_error_code was not persisted'); }

// A blocked job keeps its pause across a re-spool: it must not be retried on
// the next tick only because a new file arrived.
$job['status'] = 'blocked_credit';
$job['next_attempt_epoch'] = 1700009999.0;
$queue->save($job);
$queue->spool($audio, null, ['uniqueid' => '1700000000.1', 'src' => '0912', 'dst' => '0935'], 'third try');
$job = $queue->get($again);
if ($job['status'] !== 'blocked_credit' || (float) $job['next_attempt_epoch'] !== 1700009999.0) {
	$fail('re-spool cleared a blocked pause: ' . json_encode([$job['status'], $job['next_attempt_epoch']]));
}

echo "OK QueueRetryStateTest\n";
