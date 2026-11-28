<?php
// A call too long to merge in memory used to kill the hook with an uncatchable
// fatal (memory_limit 768M) and the recording was lost. The size guard now
// takes the mono fallback, which still uploads the call.
require __DIR__ . '/../engine/autoload.php';

use Engine\Audio\Wav;
use Engine\Audio\WavFile;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$root = sys_get_temp_dir() . '/aru-memcap-' . getmypid();
foreach (['monitor', 'state', 'pending', 'failed', 'log'] as $d) { @mkdir("$root/$d", 0755, true); }
$dir = "$root/monitor/";
$name = 'out-09351234567-20250101-120000-1700000000.1';
$silence = new WavFile(1, 8000, 16, str_repeat("\0\0", 8000));
Wav::write($dir . $name . '.wav', $silence);
Wav::write($dir . 'recv_' . $name . '.wav', $silence);
Wav::write($dir . 'trans_' . $name . '.wav', $silence);

$ini = "$root/config.ini";
file_put_contents($ini, <<<INI
[general]
endpoint = http://127.0.0.1:9/v1/ingest/calls
api_key = sk_live_testkey123456
verify_tls = false
timeout_seconds = 2
immediate_retries = 0
[upload]
format = wav
[post_upload]
on_success = keep
[queue]
spool_dir = $root/pending
failed_dir = $root/failed
[state]
state_file = $root/state/state.json
[logging]
log_file = $root/log/uploader.log
use_syslog = false
INI);

$cmd = 'SEDA_SANJ_MAX_MERGE_BYTES=1024 ARU_CONFIG=' . escapeshellarg($ini) . ' '
	. escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg(__DIR__ . '/../engine/bin/mix-stereo.php')
	. ' ' . escapeshellarg($dir) . ' ' . escapeshellarg($name)
	. ' 1700000000.1 ' . escapeshellarg('09351234567') . ' ' . escapeshellarg('')
	. ' ' . escapeshellarg('09350000000') . ' ' . escapeshellarg('02123456789');
exec($cmd . ' 2>&1', $out, $code);
$text = implode("\n", $out);
$stereo = "{$dir}stereo_{$name}.wav";
if (!is_file($stereo) && (glob("{$root}/pending/*stereo_*.wav") ?: []) === []) {
	$fail('the over-limit recording was dropped instead of using the mono fallback: ' . $text);
}
if (strpos($text, 'SS-HOOK-1003') === false) {
	$fail('the fallback was not logged with SS-HOOK-1003: ' . $text);
}
$sidecar = $stereo . '.metadata.json';
if (!is_file($sidecar)) { $fail('no metadata sidecar: ' . $text); }
$meta = json_decode((string) file_get_contents($sidecar), true);
if (($meta['channels'] ?? '') !== 'mono') {
	$fail('expected the mono fallback, got channels=' . json_encode($meta['channels'] ?? null));
}
if (empty($meta['ended_at'])) { $fail('the mono fallback lost ended_at'); }

echo "OK MixStereoMemoryCapTest\n";
