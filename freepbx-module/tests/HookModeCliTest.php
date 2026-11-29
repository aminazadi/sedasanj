<?php
// hook-mode.php: switching modes must roll the signed callrecording file back through the
// checksum-verified patch helper (never a hand edit) and leave a consistent mode.
// Runs the CLI in a subprocess against the real fixtures and a temporary state dir.
$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };

$root = sys_get_temp_dir() . '/aru-hookcli-' . getmypid();
@mkdir("$root/state", 0755, true);
$moduleDir = dirname(__DIR__);
$fixture = $moduleDir . '/tests/fixtures/callrecording-16.functions.inc.php';
$core = "$root/functions.inc.php";
copy($fixture, $core);
$pristine = hash_file('sha256', $core);

$dialplan = "$root/extensions_additional.conf";
$globals = "$root/globals_custom.conf";
$line = '${MIXMON_DIR}${YEAR}/${MONTH}/${DAY}/${CALLFILENAME}.${MON_FMT}';
file_put_contents($dialplan, "[sub-record-check]\n"
    . 'exten => recordcheck,n(monitorcmd),MixMonitor(' . $line . ',a${EVAL(${MONITOR_REC_OPTION})}i(${LOCAL_MIXMON_ID})${MIXMON_BEEP},${EVAL(${MIXMON_POST})})' . "\n"
    . "[macro-one-touch-record]\n"
    . 'exten => s,n(startrec),MixMonitor(' . $line . ',a${EVAL(${MONITOR_REC_OPTION})}i(LOCAL_MIXMON_ID)${MIXMON_BEEP},${EVAL(${MIXMON_POST})})' . "\n");

$env = 'SEDA_SANJ_STATE_DIR=' . escapeshellarg("$root/state")
    . ' SEDA_SANJ_CORE_FILE=' . escapeshellarg($core)
    . ' SEDA_SANJ_DIALPLAN_FILE=' . escapeshellarg($dialplan)
    . ' SEDA_SANJ_GLOBALS_FILE=' . escapeshellarg($globals)
    . ' SEDA_SANJ_GLOBALS_BLOCK=' . escapeshellarg($moduleDir . '/dialplan/globals-custom-mixmon.conf')
    . ' SEDA_SANJ_FWCONSOLE=' . escapeshellarg('/bin/true')
    . ' SEDA_SANJ_ASTERISK=' . escapeshellarg('/bin/true')
    . ' SEDA_SANJ_FREEPBX_MAJOR=16';

$run = function ($command) use ($env, $moduleDir) {
    $output = array();
    $status = 1;
    exec($env . ' ' . escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg($moduleDir . '/hook-mode.php')
        . ' ' . $command . ' 2>&1', $output, $status);
    return array($status, implode("\n", $output));
};

// 1. Legacy patched install: apply the verified patch directly (what install.sh does today).
$patch = function ($action) use ($env, $moduleDir, $core, $root) {
    $output = array();
    $status = 1;
    exec($env . ' ' . escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg($moduleDir . '/patch-callrecording.php')
        . ' ' . $action . ' ' . escapeshellarg($core) . ' 16 ' . escapeshellarg("$root/state") . ' 2>&1', $output, $status);
    return array($status, implode("\n", $output));
};
list($status, $out) = $patch('apply');
if ($status !== 0) {
    $fail('fixture patch apply failed: ' . $out);
}

// 2. status reports the legacy default and the existing patch state.
list($status, $out) = $run('status');
if ($status !== 0 || strpos($out, "mode=patch\n") === false || strpos($out, 'core_patch=present') === false) {
    $fail('status of a legacy install is wrong: ' . $out);
}

// 3. Switch to dialplan: the signed file goes back to upstream, the patch state disappears,
//    the mode is dialplan and the generated dialplan hook verifies.
list($status, $out) = $run('set dialplan --no-reload');
if ($status !== 0) {
    $fail('set dialplan failed: ' . $out);
}
if (hash_file('sha256', $core) !== $pristine) {
    $fail('switching to dialplan did not restore the signed file byte-identically: ' . $out);
}
if (is_file("$root/state/core-patch.json")) {
    $fail('core-patch.json must be removed after switching to dialplan');
}
if (trim((string) file_get_contents("$root/state/hook-mode")) !== 'dialplan') {
    $fail('hook-mode file is not dialplan after the switch');
}
if (strpos($out, 'core=restored') === false || strpos($out, 'dialplan=ok') === false) {
    $fail('set dialplan did not report the rollback and verification: ' . $out);
}

// 4. A stale/incorrect generated dialplan must make the switch fail and restore the old mode.
file_put_contents($dialplan, "[sub-record-check]\nexten => recordcheck,n,NoOp(nothing)\n");
list($status, $out) = $run('set dialplan --no-reload');
if ($status === 0 || strpos($out, 'SS-HOOK-1005') === false) {
    $fail('a missing dialplan hook must fail with SS-HOOK-1005: ' . $out);
}
if (trim((string) file_get_contents("$root/state/hook-mode")) !== 'dialplan') {
    $fail('a failed switch must keep the previously active mode');
}

// 5. Back to patch: the verified core patch is applied again.
list($status, $out) = $run('set patch --no-reload');
if ($status !== 0 || strpos($out, 'patch=applied') === false) {
    $fail('set patch failed: ' . $out);
}
if (hash_file('sha256', $core) === $pristine) {
    $fail('set patch did not modify the core file');
}
if (!is_file("$root/state/core-patch.json")) {
    $fail('set patch did not record the patch state');
}
list($status, $out) = $run('status');
if ($status !== 0 || strpos($out, 'mode=patch') === false) {
    $fail('status after switching back is wrong: ' . $out);
}
$globalsContent = is_file($globals) ? (string) file_get_contents($globals) : '';
if (strpos($globalsContent, 'MIXMON_POST=') === false || strpos($globalsContent, 'recuploader mixmon globals') === false) {
    $fail('switching back to patch did not restore the MixMonitor globals: ' . $globalsContent);
}

// 5b. off: no hook at all - the signed file is restored and the MixMonitor globals are removed,
//     so callrecording records to disk with its own settings and nothing is uploaded.
list($status, $out) = $run('set off --no-reload');
if ($status !== 0 || strpos($out, 'mode=off') === false) {
    $fail('set off failed: ' . $out);
}
if (hash_file('sha256', $core) !== $pristine) {
    $fail('set off did not restore the signed file');
}
$globalsContent = is_file($globals) ? (string) file_get_contents($globals) : '';
if (strpos($globalsContent, 'MIXMON_POST=') !== false) {
    $fail('set off left the MixMonitor globals in place: ' . $globalsContent);
}
list($status, $out) = $run('status');
if ($status !== 0 || strpos($out, 'globals=missing') === false) {
    $fail('status in off mode should report missing globals: ' . $out);
}

// 5c. off -> patch again (the mode is opt-in and reversible without a hand edit).
list($status, $out) = $run('set patch --no-reload');
if ($status !== 0) {
    $fail('set patch after off failed: ' . $out);
}

// 6. Reserved/unimplemented and unknown values are rejected with exit code 2.
foreach (array('ami', 'community') as $value) {
    list($status, $out) = $run('set ' . $value . ' --no-reload');
    if ($status !== 2) {
        $fail("set {$value} must exit 2, got {$status}: " . $out);
    }
}
if (trim((string) file_get_contents("$root/state/hook-mode")) !== 'patch') {
    $fail('rejected modes must not change the active mode');
}

echo "OK HookModeCliTest\n";
