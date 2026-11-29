<?php
// HookMode: the persisted hook_mode (patch|dialplan|off) with fail-closed defaults and
// atomic writes, plus the reserved-but-unimplemented "ami" value.
require __DIR__ . '/../engine/autoload.php';

use Engine\HookMode;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };

$root = sys_get_temp_dir() . '/aru-hookmode-' . getmypid();
@mkdir("$root/state", 0755, true);
$cfg = array('state' => array('state_file' => "$root/state/state.json"));
$modeFile = HookMode::path($cfg);
if ($modeFile !== "$root/state/hook-mode") {
    $fail('mode file must live next to core-patch.json, got ' . $modeFile);
}

// 1. A pre-hook_mode installation (no file) is patch, and that is a valid state.
$read = HookMode::read($cfg);
if ($read['mode'] !== 'patch' || !$read['valid'] || $read['source'] !== 'default') {
    $fail('missing mode file must default to patch: ' . json_encode($read));
}

// 2. Every supported mode round-trips through the file.
foreach (array('dialplan', 'off', 'patch') as $mode) {
    HookMode::write($cfg, $mode);
    $read = HookMode::read($cfg);
    if ($read['mode'] !== $mode || !$read['valid'] || $read['source'] !== 'file') {
        $fail("round-trip failed for {$mode}: " . json_encode($read));
    }
    if (trim((string) file_get_contents($modeFile)) !== $mode) {
        $fail("mode file content is not exactly {$mode}");
    }
}
// No temp files may be left behind by the atomic write.
if (glob("$root/state/.hook-mode.*") !== array()) {
    $fail('atomic write left temporary files behind');
}

// 3. "ami" is evaluated but not implemented: an actionable error, never a silent fallback.
try {
    HookMode::write($cfg, 'ami');
    $fail('writing hook_mode=ami must fail');
} catch (InvalidArgumentException $exc) {
    if (strpos($exc->getMessage(), 'not implemented') === false) {
        $fail('ami error should say it is not implemented: ' . $exc->getMessage());
    }
}
try {
    HookMode::write($cfg, 'bogus');
    $fail('writing an unknown mode must fail');
} catch (InvalidArgumentException $exc) {
    if (strpos($exc->getMessage(), 'unknown hook mode') === false) {
        $fail('unknown-mode error should be actionable: ' . $exc->getMessage());
    }
}
if (HookMode::read($cfg)['mode'] !== 'patch') {
    $fail('a rejected write must not change the mode file');
}

// 4. A hand-edited/garbage file fails closed to patch but is flagged for SS-HOOK-1006.
file_put_contents($modeFile, "dialplan,off\n");
$read = HookMode::read($cfg);
if ($read['mode'] !== 'patch' || $read['valid'] !== false || strpos($read['source'], 'invalid:') !== 0) {
    $fail('invalid file must be flagged and fall back to patch: ' . json_encode($read));
}
file_put_contents($modeFile, "ami\n");
$read = HookMode::read($cfg);
if ($read['mode'] !== 'patch' || $read['valid'] !== false) {
    $fail('reserved ami in the file must be flagged, not activated: ' . json_encode($read));
}
file_put_contents($modeFile, '');
$read = HookMode::read($cfg);
if ($read['mode'] !== 'patch' || $read['valid'] !== false || $read['source'] !== 'invalid-empty') {
    $fail('empty mode file must be flagged: ' . json_encode($read));
}

// 5. A missing state directory is created by the writer.
$cfg2 = array('state' => array('state_file' => "$root/deep/state/state.json"));
HookMode::write($cfg2, 'dialplan');
if (HookMode::read($cfg2)['mode'] !== 'dialplan') {
    $fail('writer must create the state directory');
}

echo "OK HookModeTest\n";
