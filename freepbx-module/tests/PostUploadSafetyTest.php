<?php
// Post-upload safety: moving a recording into move_dir must never overwrite an
// existing file, and the retention sweep must only delete files this module put
// there (a wrong move_dir used to wipe an admin's own archive by mtime).
require __DIR__ . '/../engine/autoload.php';

use Engine\Config;
use Engine\Logger;
use Engine\Pipeline;
use Engine\Sweeper;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$root = sys_get_temp_dir() . '/aru-post-' . getmypid();
foreach (['pending', 'failed', 'uploaded', 'state', 'log', 'monitor'] as $d) { @mkdir("$root/$d", 0755, true); }
$ini = "$root/config.ini";
file_put_contents($ini, <<<INI
[general]
endpoint = https://example.invalid/v1/ingest/calls
api_key = sk_live_testkey123456
[post_upload]
on_success = move
move_dir = $root/uploaded
[queue]
spool_dir = $root/pending
failed_dir = $root/failed
[watcher]
watch_dir = $root/monitor
[state]
state_file = $root/state/state.json
retention_days = 1
[logging]
log_file = $root/log/uploader.log
log_level = INFO
use_syslog = false
INI);
$cfg = Config::load($ini);
$log = new Logger($cfg, 'test');

// 1. An existing destination is preserved; the new file gets a suffix.
$name = '0123456789abcdef-stereo_in-100-1.1.wav';
file_put_contents("$root/uploaded/$name", 'previous-recording');
file_put_contents("$root/pending/$name", 'new-recording');
Pipeline::handlePostUpload($cfg, "$root/pending/$name", $log);
if (file_get_contents("$root/uploaded/$name") !== 'previous-recording') {
	$fail('handlePostUpload overwrote the existing recording');
}
$suffixed = array_values(array_filter(glob("$root/uploaded/{$name}.*") ?: [], 'is_file'));
if (count($suffixed) !== 1 || file_get_contents($suffixed[0]) !== 'new-recording') {
	$fail('the new recording was not kept under a suffixed name: ' . json_encode($suffixed));
}

// 2. Retention deletes our expired uploads but leaves foreign files alone.
$old = time() - 2 * 86400;
file_put_contents("$root/uploaded/0123456789abcdef-old-call.wav", 'ours');
touch("$root/uploaded/0123456789abcdef-old-call.wav", $old);
file_put_contents("$root/uploaded/customer-archive.wav", 'not ours');
touch("$root/uploaded/customer-archive.wav", $old);
Sweeper::sweepOnce($cfg, $log, false);
if (is_file("$root/uploaded/0123456789abcdef-old-call.wav")) {
	$fail('the expired upload was not pruned');
}
if (!is_file("$root/uploaded/customer-archive.wav")) {
	$fail('the retention sweep deleted a file the module did not create');
}

echo "OK PostUploadSafetyTest\n";
