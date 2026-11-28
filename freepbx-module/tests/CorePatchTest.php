<?php
// CorePatch: the watchdog that turns a silently reverted callrecording patch or
// a missing MixMonitor globals block into SS-HOOK-1005 instead of losing every
// recording with no symptom. Pure unit test, no network.
require __DIR__ . '/../engine/autoload.php';

use Engine\CorePatch;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$root = sys_get_temp_dir() . '/aru-corepatch-' . getmypid();
@mkdir("$root/state", 0755, true);

$cfg = ['state' => ['state_file' => "$root/state/state.json"]];

// 1. Nothing recorded yet (a host that was never provisioned): unknown/missing,
//    reported as not-ok but explicitly distinguishable from drift.
$globals = "$root/globals_custom.conf";
file_put_contents($globals, "[general]\nfoo = bar\n");
$result = CorePatch::check($cfg, $globals);
if ($result['patch'] !== 'unknown' || $result['globals'] !== 'missing') {
	$fail('unprovisioned host should be unknown/missing, got ' . json_encode($result));
}
if ($result['ok']) { $fail('unprovisioned host must not report ok'); }

// 2. A managed block with every required global is ok.
$core = "$root/functions.inc.php";
file_put_contents($core, "<?php // patched\n");
file_put_contents("$root/state/core-patch.json", json_encode([
	'path' => $core,
	'patched_sha256' => hash('sha256', file_get_contents($core)),
]));
file_put_contents($globals, "[general]\n#include globals_custom.conf\n"
	. CorePatch::BEGIN_MARKER . "\nSS=\$\nMIXMON_DIR=/var/spool/asterisk/monitor/\n"
	. 'MONITOR_REC_OPTION=br(${SS}{MIXMON_DIR}x.wav)' . "\n"
	. 'MIXMON_POST=/bin/bash -c true' . "\n" . CorePatch::END_MARKER . "\n");
$result = CorePatch::check($cfg, $globals);
if (!$result['ok'] || $result['patch'] !== 'ok' || $result['globals'] !== 'ok') {
	$fail('provisioned host should be ok, got ' . json_encode($result));
}

// 3. FreePBX rewrote the core file: drift (this is the P0 failure mode).
file_put_contents($core, "<?php // upstream replaced it\n");
$result = CorePatch::check($cfg, $globals);
if ($result['patch'] !== 'drift' || $result['ok']) {
	$fail('a replaced core file should be drift, got ' . json_encode($result));
}

// 4. The block exists but lost a global (an old release's block): outdated.
file_put_contents($core, "<?php // patched\n");
file_put_contents("$root/state/core-patch.json", json_encode([
	'path' => $core,
	'patched_sha256' => hash('sha256', file_get_contents($core)),
]));
file_put_contents($globals, CorePatch::BEGIN_MARKER . "\nMIXMON_DIR=/tmp/\n" . CorePatch::END_MARKER . "\n");
$result = CorePatch::check($cfg, $globals);
if ($result['globals'] !== 'outdated' || $result['ok']) {
	$fail('a block missing MONITOR_REC_OPTION/MIXMON_POST should be outdated, got ' . json_encode($result));
}

// 5. FreePBX adopted the EVAL() wrapping itself: recorded as upstream, so ok.
file_put_contents("$root/state/core-patch.json", json_encode([
	'upstream' => true,
	'patched_sha256' => 'irrelevant',
]));
file_put_contents($globals, CorePatch::BEGIN_MARKER . "\nMIXMON_DIR=/tmp/\nMONITOR_REC_OPTION=b\nMIXMON_POST=true\n" . CorePatch::END_MARKER . "\n");
$result = CorePatch::check($cfg, $globals);
if (!$result['ok'] || $result['patch'] !== 'ok') {
	$fail('upstream patch state should be ok, got ' . json_encode($result));
}

// 6. describe() names every failing side for the log line.
file_put_contents($globals, "nothing here\n");
$text = CorePatch::describe(CorePatch::check($cfg, $globals));
if (strpos($text, 'globals=missing') === false) { $fail('describe() hid the globals failure: ' . $text); }

echo "OK CorePatchTest\n";
