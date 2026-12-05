<?php
// A job waiting for its CDR call numbers (SS-UPL-1004) is retried on the fixed
// metadata cadence until queue.metadata_grace_seconds, then fails for good - the
// exponential backoff must not stretch single waits to the 3600 s cap.
require __DIR__ . '/../engine/autoload.php';

use Engine\Config;
use Engine\Logger;
use Engine\Queue;
use Engine\StateStore;

class MemoryQueue implements Engine\QueueInterface
{
    public array $jobs = [];
    public array $removed = [];
    public function spool(string $filepath, ?string $archivePath, array $metadata, string $errorMessage): string
    {
        return 'job';
    }
    public function dueJobs(): array
    {
        return array_values($this->jobs);
    }
    public function get(string $jobId): ?array
    {
        return $this->jobs[$jobId] ?? null;
    }
    public function save(array $job): void
    {
        $this->jobs[$job['job_id']] = $job;
    }
    public function remove(string $jobId): void
    {
        $this->removed[] = $jobId;
        unset($this->jobs[$jobId]);
    }
}

$root = sys_get_temp_dir() . '/aru-worker-' . getmypid();
foreach (['pending', 'failed', 'state'] as $d) { @mkdir("$root/$d", 0755, true); }
$audio = "$root/pending/stereo_test.wav";
file_put_contents($audio, 'RIFF');
$ini = "$root/config.ini";
file_put_contents($ini, <<<INI
[general]
endpoint = https://example.invalid/v1/ingest/calls
api_key = sk_live_testkey123456
[queue]
spool_dir = $root/pending
failed_dir = $root/failed
metadata_grace_seconds = 1800
metadata_retry_seconds = 300
retry_max_seconds = 3600
[state]
state_file = $root/state/state.json
[logging]
log_file = $root/state/uploader.log
INI);
$cfg = Config::load($ini);
$queue = new MemoryQueue();

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };

// 1. A job that keeps failing on dialed_number keeps the 300 s cadence at any attempt count.
foreach ([1, 5, 40, 159] as $attempts) {
    $job = [
        'job_id' => 'j', 'filepath' => $audio, 'archive_path' => null, 'attempts' => $attempts,
        'metadata' => ['uniqueid' => '1796481146.7042', 'src' => '9118584020', 'direction' => 'inbound',
            'start_time' => '2026-12-05T14:32:26Z', 'duration_seconds' => 0],
        'next_attempt_epoch' => microtime(true), 'created_epoch' => microtime(true),
        'last_error' => null, 'last_error_code' => null, 'metadata_deadline_epoch' => null,
    ];
    $queue->jobs = ['j' => $job];
    $before = microtime(true);
    $outcome = Engine\QueueWorker::processJob($cfg, $job, $queue, new Logger($cfg, 'aru'));
    $saved = $queue->jobs['j'] ?? null;
    if ($outcome !== 'retry' || $saved === null) { $fail("attempt $attempts: unexpected outcome $outcome"); }
    if ($saved['last_error_code'] !== 'SS-UPL-1004') { $fail("attempt $attempts: wrong code " . $saved['last_error_code']); }
    $wait = (float) $saved['next_attempt_epoch'] - $before;
    if ($wait > 320) { $fail("attempt $attempts: a CDR wait was scheduled {$wait}s ahead"); }
    if ((float) $saved['metadata_deadline_epoch'] <= $before) { $fail("attempt $attempts: no deadline was set"); }
}

// 2. Past the deadline the job fails for good and lands in failed/.
$job = $queue->jobs['j'];
$job['attempts'] = 160;
$job['metadata_deadline_epoch'] = microtime(true) - 1;
$queue->jobs = ['j' => $job];
$outcome = Engine\QueueWorker::processJob($cfg, $job, $queue, new Logger($cfg, 'aru'));
if ($outcome !== 'failed') { $fail("past the deadline the job must fail, got $outcome"); }

exec('rm -rf ' . escapeshellarg($root));
echo "Queue metadata retry passed.\n";
