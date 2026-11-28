<?php
// mix-stereo: a SIP-URI caller ID and an '@' in the raw CALLFILENAME used to
// abort the hook (exit 1), after which the sweeper ignored the per-leg files
// and the call was lost with only a log line. The merge must still happen and
// the sidecar must always carry ended_at (the ingest API rejects a recording
// without it, and the module then moved it to failed/).
require __DIR__ . '/../engine/autoload.php';

use Engine\Audio\Wav;
use Engine\Audio\WavFile;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$root = sys_get_temp_dir() . '/aru-mix-' . getmypid();
foreach (['monitor', 'state', 'pending', 'failed', 'log'] as $d) { @mkdir("$root/$d", 0755, true); }
$dir = "$root/monitor/";

$silence = new WavFile(1, 8000, 16, str_repeat("\0\0", 8000)); // one second
// Asterisk names the files from the raw CALLFILENAME; the hook only receives
// the FILTER()ed value, so the '@' is missing from the argument on purpose.
$raw = 'in-100@host-1700000000.1';
$arg = 'in-100host-1700000000.1';
Wav::write("$dir{$raw}.wav", $silence);
Wav::write("{$dir}recv_{$raw}.wav", $silence);
Wav::write("{$dir}trans_{$raw}.wav", $silence);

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

$cmd = escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg(__DIR__ . '/../engine/bin/mix-stereo.php')
	. ' ' . escapeshellarg($dir) . ' ' . escapeshellarg($arg)
	. ' ' . escapeshellarg('1700000000.1') . ' ' . escapeshellarg('sip:0912@pbx')
	. ' ' . escapeshellarg('09351234567') . ' ' . escapeshellarg('') . ' ' . escapeshellarg('09351234567')
	. ' ' . escapeshellarg('02123456789');
$env = 'ARU_CONFIG=' . escapeshellarg($ini) . ' ';
exec($env . $cmd . ' 2>&1', $out, $code);
// The hook hands the merged file to uploader.php, which stages it (and removes
// the original) before uploading; exit code 2 means "spooled for retry".
$stereo = "{$dir}stereo_{$raw}.wav";
$staged = glob("{$root}/pending/*stereo_*.wav") ?: [];
if (!is_file($stereo) && $staged === []) {
	$fail('the stereo file was neither merged nor staged from a raw CALLFILENAME: ' . implode("\n", $out));
}
$sidecar = $stereo . '.metadata.json';
if (!is_file($sidecar)) { $fail('no metadata sidecar: ' . implode("\n", $out)); }
$meta = json_decode((string) file_get_contents($sidecar), true);
if (!is_array($meta)) { $fail('sidecar is not JSON'); }
if (empty($meta['ended_at'])) {
	$fail('sidecar has no ended_at (the ingest API would reject it with 422)');
}
if (($meta['start_time'] ?? '') === '') { $fail('sidecar lost start_time'); }
if (strtotime((string) $meta['ended_at']) < strtotime((string) $meta['start_time'])) {
	$fail('ended_at is before start_time');
}
if (is_file($stereo) && Wav::read($stereo)->durationSeconds() <= 0.5) {
	$fail('merged file is empty');
}

echo "OK MixStereoRecoveryTest\n";
