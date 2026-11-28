<?php
// dueJobs() is bounded: without a LIMIT the whole backlog (thousands of rows
// after an outage) was loaded into memory on every five-second tick.
require __DIR__ . '/../engine/autoload.php';

use Engine\Config;
use Engine\Queue;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$root = sys_get_temp_dir() . '/aru-limit-' . getmypid();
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
$queue = Queue::create($cfg);

$wanted = Queue::DUE_JOBS_LIMIT + 5;
for ($i = 0; $i < $wanted; $i++) {
	$file = "$root/pending/stereo_in-$i-20250101-120000-$i.1.wav";
	file_put_contents($file, 'RIFF');
	$id = $queue->spool($file, null, ['uniqueid' => "170000000$i.1", 'src' => '0912', 'dst' => '0935'], 'test');
	$job = $queue->get($id);
	$job['next_attempt_epoch'] = microtime(true) - 1;
	$queue->save($job);
}

$due = $queue->dueJobs();
if (count($due) > Queue::DUE_JOBS_LIMIT) {
	$fail('dueJobs() returned ' . count($due) . ' jobs; the limit is ' . Queue::DUE_JOBS_LIMIT);
}
if (count($due) === 0) { $fail('dueJobs() returned nothing for a due backlog'); }

echo "OK QueueBacklogLimitTest\n";
