<?php
// Sweeper recovery backoff: a permanently unreadable recording used to be
// re-staged (and re-archived) on every sweep forever. Failed/orphaned entries
// now carry a retry_after_epoch that grows 1m,2m,4m..., and after
// MAX_RECOVERY_ATTEMPTS the entry becomes dead_letter and is left alone.
require __DIR__ . '/../engine/autoload.php';

use Engine\Config;
use Engine\Logger;
use Engine\Queue;
use Engine\QueueInterface;
use Engine\StateStore;
use Engine\Sweeper;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$root = sys_get_temp_dir() . '/aru-sweep-' . getmypid();
foreach (['pending', 'failed', 'state', 'log', 'monitor'] as $d) { @mkdir("$root/$d", 0755, true); }
$ini = "$root/config.ini";
file_put_contents($ini, <<<INI
[general]
endpoint = https://example.invalid/v1/ingest/calls
api_key = sk_live_testkey123456
[watcher]
watch_dir = $root/monitor
[queue]
spool_dir = $root/pending
failed_dir = $root/failed
[state]
state_file = $root/state/state.json
[logging]
log_file = $root/log/uploader.log
use_syslog = false
INI);
$cfg = Config::load($ini);
$log = new Logger($cfg, 'test');

$queue = new class implements QueueInterface {
	public function spool(string $filepath, ?string $archivePath, array $metadata, string $errorMessage): string { return 'x'; }
	public function dueJobs(): array { return []; }
	public function get(string $jobId): ?array { return null; }
	public function save(array $job): void {}
	public function remove(string $jobId): void {}
};

$needsAction = new ReflectionMethod(Sweeper::class, 'needsAction');
$needsAction->setAccessible(true);
$retain = new ReflectionMethod(Sweeper::class, 'retainFailure');
$retain->setAccessible(true);

$file = "$root/monitor/stereo_in-1-20250101-120000-1.1.wav";
file_put_contents($file, 'RIFF');

// A backed-off failure is skipped until its retry time.
$entry = ['status' => 'failed', 'sweeper_attempts' => 1, 'retry_after_epoch' => microtime(true) + 300];
if ($needsAction->invoke(null, $cfg, $entry, $queue) !== false) { $fail('a backed-off failure was retried immediately'); }

// Once the time has passed it is retried once more.
$entry['retry_after_epoch'] = microtime(true) - 1;
if ($needsAction->invoke(null, $cfg, $entry, $queue) !== true) { $fail('an expired backoff was not retried'); }

// dead_letter is terminal: no more staging/archiving churn.
if ($needsAction->invoke(null, $cfg, ['status' => 'dead_letter'], $queue) !== false) { $fail('dead_letter was retried'); }

// retainFailure records the attempt and a growing backoff, then gives up.
$retain->invoke(null, $cfg, $file, ['status' => 'failed'], 'failed', 'boom');
$stored = StateStore::create($cfg)->get($file);
if (($stored['sweeper_attempts'] ?? 0) !== 1) { $fail('retainFailure did not count the attempt: ' . json_encode($stored)); }
if ((float) ($stored['retry_after_epoch'] ?? 0) <= microtime(true)) { $fail('retainFailure did not set a future retry time'); }

$entry = ['status' => 'failed', 'sweeper_attempts' => Sweeper::MAX_RECOVERY_ATTEMPTS - 1];
$retain->invoke(null, $cfg, $file, $entry, 'failed', 'still broken');
$stored = StateStore::create($cfg)->get($file);
if (($stored['status'] ?? '') !== 'dead_letter') {
	$fail('giving up should mark dead_letter, got ' . ($stored['status'] ?? 'null'));
}
if (strpos((string) ($stored['last_error'] ?? ''), 'gave up after') === false) {
	$fail('the deadline message did not explain the give-up');
}

echo "OK SweeperBackoffTest\n";
