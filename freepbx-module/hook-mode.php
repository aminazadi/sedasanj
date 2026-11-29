#!/usr/bin/env php
<?php
/**
 * hook-mode.php - inspect or change how the module starts recordings.
 *
 *   hook-mode.php status
 *   hook-mode.php set patch|dialplan|off [--no-reload]
 *
 * `set` leaves the installation in a consistent state:
 *
 *   -> dialplan/off : restore the signed callrecording file through the existing
 *                     checksum-verified patch helper (no hand edit), write the mode, reload
 *                     the dialplan and verify the hook is in extensions_additional.conf.
 *   -> patch        : write the mode, reload (so the dialplan hook disappears), then apply the
 *                     verified core patch.
 *
 * On failure the previous mode is restored and the dialplan reloaded again, so a half-applied
 * switch never leaves the box without a recording hook.
 *
 * Paths can be overridden for tests / non-standard layouts:
 *   SEDA_SANJ_STATE_DIR, SEDA_SANJ_CORE_FILE, SEDA_SANJ_DIALPLAN_FILE,
 *   SEDA_SANJ_FWCONSOLE, SEDA_SANJ_ASTERISK
 */

namespace Engine;

require __DIR__ . '/engine/autoload.php';

$stateDir = rtrim((string) (getenv('SEDA_SANJ_STATE_DIR') ?: '/var/lib/asterisk-recording-uploader'), '/');
$coreFile = (string) (getenv('SEDA_SANJ_CORE_FILE') ?: '/var/www/html/admin/modules/callrecording/functions.inc.php');
$dialplanFile = (string) (getenv('SEDA_SANJ_DIALPLAN_FILE') ?: '/etc/asterisk/extensions_additional.conf');
$globalsFile = (string) (getenv('SEDA_SANJ_GLOBALS_FILE') ?: '/etc/asterisk/globals_custom.conf');
$globalsBlockFile = (string) (getenv('SEDA_SANJ_GLOBALS_BLOCK') ?: __DIR__ . '/dialplan/globals-custom-mixmon.conf');
$fwconsole = (string) (getenv('SEDA_SANJ_FWCONSOLE') ?: 'fwconsole');
$asterisk = (string) (getenv('SEDA_SANJ_ASTERISK') ?: 'asterisk');
$modeFile = $stateDir . '/hook-mode';
$patchHelper = __DIR__ . '/patch-callrecording.php';

const MIXMON_BEGIN = '; BEGIN recuploader mixmon globals - managed by the Recording Uploader module, do not edit by hand';
const MIXMON_END = '; END recuploader mixmon globals';

function hook_mode_usage()
{
    fwrite(STDERR, "usage: hook-mode.php status | set patch|dialplan|off [--no-reload]\n");
}

function hook_mode_run($command)
{
    $output = array();
    $status = 1;
    @exec($command . ' 2>&1', $output, $status);
    return array($status, implode("\n", $output));
}

function hook_mode_cfg($stateDir)
{
    return array('state' => array('sqlite_path' => rtrim($stateDir, '/') . '/state.sqlite'));
}

function hook_mode_read($stateDir, $modeFile)
{
    return HookMode::read(hook_mode_cfg($stateDir), $modeFile);
}

function hook_mode_dialplan_state($dialplanFile)
{
    return CorePatch::dialplanState($dialplanFile);
}

function hook_mode_globals_atomic($path, $content)
{
    $dir = dirname($path);
    if (!is_dir($dir)) {
        throw new \RuntimeException("Could not find {$dir}");
    }
    $tmp = tempnam($dir, '.hook-globals-');
    if ($tmp === false) {
        throw new \RuntimeException("Could not create a temporary file next to {$path}");
    }
    $mode = is_file($path) ? (fileperms($path) & 0777) : 0640;
    if (file_put_contents($tmp, $content, LOCK_EX) === false) {
        @unlink($tmp);
        throw new \RuntimeException("Could not write {$path}");
    }
    @chmod($tmp, $mode);
    if (!@rename($tmp, $path)) {
        @unlink($tmp);
        throw new \RuntimeException("Could not replace {$path}");
    }
}

function hook_mode_globals_strip($content)
{
    $pattern = '/\n?' . preg_quote(MIXMON_BEGIN, '/') . '.*?' . preg_quote(MIXMON_END, '/') . '\n?/s';
    $stripped = preg_replace($pattern, "\n", $content);
    if ($stripped === null) {
        throw new \RuntimeException('Could not rewrite the managed MixMonitor block');
    }
    return $stripped;
}

function hook_mode_globals_has_block($path)
{
    if (!is_file($path)) {
        return false;
    }
    $content = @file_get_contents($path);
    return is_string($content) && strpos($content, MIXMON_BEGIN) !== false;
}

function hook_mode_globals_ensure($path, $blockFile)
{
    $shipped = is_file($blockFile) ? trim((string) file_get_contents($blockFile)) : '';
    if ($shipped === '' || strpos($shipped, MIXMON_BEGIN) !== 0 || strpos($shipped, MIXMON_END) === false) {
        throw new \RuntimeException('The bundled MixMonitor globals block is missing or malformed');
    }
    $existing = is_file($path) ? (string) file_get_contents($path) : '';
    $stripped = hook_mode_globals_strip($existing);
    $updated = rtrim($stripped) . "\n\n" . $shipped . "\n";
    if (is_file($path) && $updated === $existing) {
        return false;
    }
    hook_mode_globals_atomic($path, $updated);
    return true;
}

function hook_mode_globals_remove($path)
{
    if (!is_file($path)) {
        return false;
    }
    $existing = (string) file_get_contents($path);
    if (strpos($existing, MIXMON_BEGIN) === false) {
        return false;
    }
    hook_mode_globals_atomic($path, hook_mode_globals_strip($existing));
    return true;
}

function hook_mode_globals_state($path, $blockFile)
{
    if (!hook_mode_globals_has_block($path)) {
        return 'missing';
    }
    $shipped = is_file($blockFile) ? trim((string) file_get_contents($blockFile)) : '';
    $content = (string) file_get_contents($path);
    return ($shipped !== '' && strpos($content, $shipped) !== false) ? 'ok' : 'outdated';
}

$argv = array_slice($argv, 1);
$command = isset($argv[0]) ? $argv[0] : '';
$noReload = in_array('--no-reload', $argv, true);

if ($command === 'status') {
    $mode = hook_mode_read($stateDir, $modeFile);
    echo 'mode=' . $mode['mode'] . "\n";
    echo 'source=' . $mode['source'] . "\n";
    echo 'valid=' . ($mode['valid'] ? '1' : '0') . "\n";
    if ($mode['mode'] === 'dialplan') {
        $dial = hook_mode_dialplan_state($dialplanFile);
        echo 'dialplan=' . $dial['state'] . "\n";
        echo 'detail=' . $dial['detail'] . "\n";
    }
    echo 'core_patch=' . (is_file($stateDir . '/core-patch.json') ? 'present' : 'absent') . "\n";
    echo 'globals=' . hook_mode_globals_state($globalsFile, $globalsBlockFile) . "\n";
    exit($mode['valid'] ? 0 : 1);
}

if ($command !== 'set') {
    hook_mode_usage();
    exit(1);
}

$requested = isset($argv[1]) ? $argv[1] : '';
try {
    HookMode::assertSupported($requested);
} catch (\InvalidArgumentException $exc) {
    fwrite(STDERR, 'ERROR: ' . $exc->getMessage() . "\n");
    exit(2);
}

$previous = hook_mode_read($stateDir, $modeFile);
$cfg = hook_mode_cfg($stateDir);

$reload = function () use ($noReload, $fwconsole, $asterisk) {
    if ($noReload) {
        return;
    }
    list($status, $output) = hook_mode_run(escapeshellarg($fwconsole) . ' reload');
    if ($status !== 0) {
        // FreePBX may be mid-upgrade; the dialplan only needs Asterisk to reread it.
        hook_mode_run(escapeshellarg($asterisk) . ' -rx ' . escapeshellarg('dialplan reload'));
    }
};

$revert = function ($mode, $reload) use ($cfg, $modeFile) {
    try {
        HookMode::write($cfg, $mode, $modeFile);
    } catch (\RuntimeException $exc) {
        fwrite(STDERR, 'ERROR: could not restore hook mode: ' . $exc->getMessage() . "\n");
        return;
    }
    $reload();
};

$fail = function ($message, $code, $reload, $previous) use ($revert) {
    $revert($previous, $reload);
    fwrite(STDERR, 'ERROR: ' . $message . ' (' . $code . ")\n");
    exit(2);
};

try {
    HookMode::write($cfg, $requested, $modeFile);
} catch (\RuntimeException $exc) {
    fwrite(STDERR, 'ERROR: ' . $exc->getMessage() . "\n");
    exit(2);
}

// The MixMonitor globals decide whether callrecording records through our
// post-processing/upload chain. off removes them; patch/dialplan re-add the
// shipped block, so switching back never needs a hand edit.
try {
    if ($requested === 'off') {
        hook_mode_globals_remove($globalsFile);
    } else {
        hook_mode_globals_ensure($globalsFile, $globalsBlockFile);
    }
} catch (\RuntimeException $exc) {
    $fail('the MixMonitor globals could not be updated: ' . $exc->getMessage(), 'SS-HOOK-1005', $reload, $previous['mode']);
}

if ($requested === 'patch') {
    $reload();
    list($status, $output) = hook_mode_run(escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg($patchHelper)
        . ' apply ' . escapeshellarg($coreFile) . ' ' . escapeshellarg((string) (getenv('SEDA_SANJ_FREEPBX_MAJOR') ?: '17'))
        . ' ' . escapeshellarg($stateDir));
    if ($status !== 0) {
        $fail('the FreePBX core patch could not be applied: ' . trim($output), 'SS-HOOK-1005', $reload, $previous['mode']);
    }
    echo "mode=patch\npatch=applied\n";
    exit(0);
}

// dialplan | off: the signed file must be byte-identical to upstream again.
if (is_file($stateDir . '/core-patch.json')) {
    list($status, $output) = hook_mode_run(escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg($patchHelper)
        . ' restore ' . escapeshellarg($coreFile) . ' 0 ' . escapeshellarg($stateDir));
    if ($status !== 0) {
        $fail('the signed callrecording file could not be restored: ' . trim($output), 'SS-HOOK-1005', $reload, $previous['mode']);
    }
    echo "core=restored\n";
}
@unlink($stateDir . '/dialplan-hook.json');
$reload();

if ($requested === 'dialplan') {
    $dial = hook_mode_dialplan_state($dialplanFile);
    if ($dial['state'] !== 'ok') {
        $fail('the dialplan hook did not appear after the reload: ' . $dial['detail'], 'SS-HOOK-1005', $reload, $previous['mode']);
    }
    echo "mode=dialplan\ndialplan=ok\n";
    exit(0);
}

echo "mode=off\n";
exit(0);
