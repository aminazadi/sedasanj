#!/usr/bin/env php
<?php
/**
 * ami-sync.php - create or remove the local Asterisk Manager account used for
 * live extension presence, and verify it can log in.
 *
 * Runs as root from /usr/local/sbin/sedasanj-issabel-control (see
 * provision.php), because /etc/asterisk is not writable by the web user on
 * every Issabel install. The secret never travels on the command line or in
 * the environment: it stays sealed in /var/lib/asterisk-recording-uploader/
 * ami.sealed and is opened here with the module key.
 *
 * Usage: php ami-sync.php sync|remove|status
 */
if (PHP_SAPI !== 'cli') { exit(2); }
require __DIR__ . '/../engine/autoload.php';

use Engine\FreePbxAmi;
use Engine\SecretBox;

const SJ_AMI_BEGIN = '; BEGIN SedaSanj presence (managed)';
const SJ_AMI_END = '; END SedaSanj presence (managed)';

function sj_ami_path(string $name, string $fallback): string
{
    $value = getenv($name);
    return is_string($value) && $value !== '' ? $value : $fallback;
}

function sj_ami_manager(): string { return sj_ami_path('SJ_AMI_MANAGER', '/etc/asterisk/manager.conf'); }
function sj_ami_custom(): string { return sj_ami_path('SJ_AMI_CUSTOM', '/etc/asterisk/manager_custom.conf'); }
function sj_ami_sealed(): string { return sj_ami_path('SJ_AMI_SEALED', FreePbxAmi::FILE); }
function sj_ami_state(): string { return sj_ami_path('SJ_AMI_STATE', '/var/lib/asterisk-recording-uploader/ami-state.json'); }
function sj_ami_backups(): string { return sj_ami_path('SJ_AMI_BACKUP_DIR', '/var/lib/asterisk-recording-uploader/ami-backups'); }

function sj_ami_fail(string $detail = ''): void
{
    fwrite(STDERR, 'SS-AMI-1001: ' . ($detail !== '' ? $detail : 'Check the local AMI account, permissions and extension hints.') . "\n");
    exit(1);
}

/** Prefer manager_custom.conf only when manager.conf actually includes it. */
function sj_ami_target(string $manager, string $custom): string
{
    if (!is_file($manager) || is_link($manager) || !is_readable($manager)) { sj_ami_fail('manager.conf is missing or unreadable.'); }
    $text = (string) @file_get_contents($manager);
    if (is_file($custom) && !is_link($custom) && is_readable($custom)
        && preg_match('/^\s*#(?:try)?include\s+"?' . preg_quote(basename($custom), '/') . '"?\s*$/m', $text)) {
        return $custom;
    }
    return $manager;
}

/** @return array{0:int,1:int}|null byte offsets of the managed block, null when absent */
function sj_ami_block(string $text): ?array
{
    $starts = array();
    $ends = array();
    $offset = 0;
    foreach (preg_split('/(?<=\n)/', $text) as $line) {
        $trimmed = rtrim($line, "\r\n");
        if ($trimmed === SJ_AMI_BEGIN) { $starts[] = $offset; }
        if ($trimmed === SJ_AMI_END) { $ends[] = $offset + strlen($line); }
        $offset += strlen($line);
    }
    if ($starts === array() && $ends === array()) { return null; }
    if (count($starts) !== 1 || count($ends) !== 1 || $starts[0] > $ends[0]) {
        sj_ami_fail('The managed AMI block is duplicated or damaged; review manager.conf by hand.');
    }
    return array($starts[0], $ends[0]);
}

function sj_ami_section(string $text, ?array $block): bool
{
    $outside = $block === null ? $text : substr($text, 0, $block[0]) . substr($text, $block[1]);
    return (bool) preg_match('/^\s*\[' . preg_quote(FreePbxAmi::USER, '/') . '\]\s*$/m', $outside);
}

function sj_ami_state_read(): array
{
    $raw = @file_get_contents(sj_ami_state());
    $state = is_string($raw) ? json_decode($raw, true) : null;
    return is_array($state) ? $state : array();
}

function sj_ami_atomic(string $path, string $body): void
{
    $dir = dirname($path);
    $tmp = tempnam($dir, '.sedasanj-ami-');
    if ($tmp === false) { sj_ami_fail('Cannot stage the AMI configuration.'); }
    try {
        $stat = @stat($path);
        $mode = $stat ? ($stat['mode'] & 0777) : 0640;
        if (@file_put_contents($tmp, $body, LOCK_EX) === false || !@chmod($tmp, $mode)) {
            sj_ami_fail('Cannot stage the AMI configuration.');
        }
        if ($stat && function_exists('posix_geteuid') && posix_geteuid() === 0) {
            @chown($tmp, $stat['uid']);
            @chgrp($tmp, $stat['gid']);
        }
        if (!@rename($tmp, $path)) { sj_ami_fail('Cannot replace the AMI configuration.'); }
    } finally {
        if (is_file($tmp)) { @unlink($tmp); }
    }
}

function sj_ami_backup(string $path, string $body): void
{
    $dir = sj_ami_backups();
    if (!is_dir($dir) && !@mkdir($dir, 0700, true) && !is_dir($dir)) { sj_ami_fail('Cannot create the AMI backup directory.'); }
    $file = $dir . '/' . basename($path) . '-' . gmdate('Ymd-His') . '-' . bin2hex(random_bytes(4));
    if (@file_put_contents($file, $body, LOCK_EX) === false || !@chmod($file, 0600)
        || !hash_equals(hash('sha256', $body), (string) hash_file('sha256', $file))) {
        sj_ami_fail('Cannot write a verified AMI backup.');
    }
}

function sj_ami_binary(): string
{
    $configured = getenv('SJ_ASTERISK');
    if (is_string($configured) && $configured !== '') { return $configured; }
    foreach (array('/usr/sbin/asterisk', '/usr/bin/asterisk', '/sbin/asterisk') as $path) {
        if (is_executable($path)) { return $path; }
    }
    return '';
}

function sj_ami_reload(): bool
{
    if (getenv('SJ_AMI_SKIP_RELOAD') === '1') { return true; }
    $binary = sj_ami_binary();
    if ($binary === '') { return false; }
    exec(escapeshellarg($binary) . ' -rx ' . escapeshellarg('manager reload') . ' 2>&1', $output, $exit);
    return $exit === 0;
}

/** Confirm the account really authenticates; a written file is not a working AMI login. */
function sj_ami_login(string $secret): bool
{
    if (getenv('SJ_AMI_SKIP_LOGIN') === '1') { return true; }
    $socket = @stream_socket_client('tcp://127.0.0.1:5038', $errno, $error, 2);
    if (!$socket) { return false; }
    stream_set_timeout($socket, 2);
    if (strpos((string) @fgets($socket, 128), 'Asterisk Call Manager/') !== 0) { fclose($socket); return false; }
    $packet = "Action: Login\r\nUsername: " . FreePbxAmi::USER . "\r\nSecret: {$secret}\r\nEvents: off\r\n\r\n";
    if (@fwrite($socket, $packet) !== strlen($packet)) { fclose($socket); return false; }
    $response = '';
    while (($line = fgets($socket)) !== false) {
        $response .= $line;
        if (rtrim($line) === '') { break; }
    }
    fclose($socket);
    return strpos($response, 'Response: Success') !== false;
}

function sj_ami_block_body(string $secret): string
{
    return SJ_AMI_BEGIN . "\n"
        . '[' . FreePbxAmi::USER . "]\n"
        . 'secret = ' . $secret . "\n"
        . 'deny = ' . FreePbxAmi::DENY . "\n"
        . 'permit = ' . FreePbxAmi::PERMIT . "\n"
        . "read = call\n"
        . "write = reporting\n"
        . SJ_AMI_END . "\n";
}

function sj_ami_sync(): void
{
    $manager = sj_ami_manager();
    $target = sj_ami_target($manager, sj_ami_custom());
    $sealed = sj_ami_sealed();
    if (!is_file($sealed) || is_link($sealed)) { sj_ami_fail('The sealed AMI credential is missing; save the Live connection settings again.'); }
    try { $secret = FreePbxAmi::secret($sealed); } catch (Throwable $e) { sj_ami_fail('The sealed AMI credential cannot be opened.'); }

    $lock = @fopen(dirname(sj_ami_state()) . '/ami.lock', 'c');
    if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) { sj_ami_fail('Retry after the current AMI update.'); }
    try {
        $original = (string) @file_get_contents($target);
        if ($original === '' && !is_file($target)) { sj_ami_fail('The AMI configuration target is unreadable.'); }
        $block = sj_ami_block($original);
        $state = sj_ami_state_read();
        $body = sj_ami_block_body($secret);
        if (sj_ami_section($original, $block)) { sj_ami_fail('A conflicting ' . FreePbxAmi::USER . ' account already exists; review manager.conf.'); }
        if ($block !== null) {
            $existing = substr($original, $block[0], $block[1] - $block[0]);
            $hash = hash('sha256', $existing);
            if (($state['hash'] ?? '') !== $hash && $existing !== $body) {
                sj_ami_fail('The managed AMI block was edited; review manager.conf and remove it by hand.');
            }
            $updated = substr($original, 0, $block[0]) . $body . substr($original, $block[1]);
        } else {
            if ($state !== array()) { sj_ami_fail('The managed AMI block is missing but its state file exists; review manager.conf.'); }
            $updated = rtrim($original, "\r\n") . ($original === '' ? '' : "\n\n") . $body;
        }
        if ($updated === $original && ($state['hash'] ?? '') === hash('sha256', $body)) { return; }
        sj_ami_backup($target, $original);
        sj_ami_atomic($target, $updated);
        if (!sj_ami_reload() || !sj_ami_login($secret)) {
            sj_ami_atomic($target, $original);
            sj_ami_reload();
            sj_ami_fail('Asterisk did not accept the AMI login; check manager.conf [general] enabled/port/bindaddr.');
        }
        $state = array('target' => $target, 'hash' => hash('sha256', $body), 'updated_at' => time());
        sj_ami_atomic(sj_ami_state(), (string) json_encode($state));
    } finally {
        flock($lock, LOCK_UN);
        fclose($lock);
    }
}

function sj_ami_remove(): void
{
    $manager = sj_ami_manager();
    $target = sj_ami_target($manager, sj_ami_custom());
    $lock = @fopen(dirname(sj_ami_state()) . '/ami.lock', 'c');
    if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) { sj_ami_fail('Retry after the current AMI update.'); }
    try {
        $original = (string) @file_get_contents($target);
        $block = sj_ami_block($original);
        if ($block === null) { @unlink(sj_ami_state()); return; }
        $state = sj_ami_state_read();
        $existing = substr($original, $block[0], $block[1] - $block[0]);
        if (($state['hash'] ?? '') === '' || !hash_equals((string) $state['hash'], hash('sha256', $existing)) || ($state['target'] ?? '') !== $target) {
            sj_ami_fail('The managed AMI block does not match its recorded state; review manager.conf and remove it by hand.');
        }
        sj_ami_backup($target, $original);
        sj_ami_atomic($target, substr($original, 0, $block[0]) . substr($original, $block[1]));
        if (!sj_ami_reload()) { sj_ami_atomic($target, $original); sj_ami_fail('Asterisk manager reload failed; the AMI configuration was restored.'); }
        @unlink(sj_ami_state());
    } finally {
        flock($lock, LOCK_UN);
        fclose($lock);
    }
}

function sj_ami_status(): void
{
    $manager = sj_ami_manager();
    $target = sj_ami_target($manager, sj_ami_custom());
    $text = (string) @file_get_contents($target);
    $block = sj_ami_block($text);
    echo json_encode(array(
        'present' => $block !== null,
        'conflict' => sj_ami_section($text, $block),
        'target' => $target,
        'sealed' => is_file(sj_ami_sealed()),
    )) . "\n";
}

$action = $argv[1] ?? '';
if ($argc !== 2 || !in_array($action, array('sync', 'remove', 'status'), true)) {
    fwrite(STDERR, "Usage: php ami-sync.php sync|remove|status\n");
    exit(2);
}
try {
    if ($action === 'sync') { sj_ami_sync(); }
    elseif ($action === 'remove') { sj_ami_remove(); }
    else { sj_ami_status(); }
} catch (Throwable $e) {
    $message = $e->getMessage();
    if (preg_match('/^SS-[A-Z]+-[0-9]{4}/', $message)) { fwrite(STDERR, $message . "\n"); exit(1); }
    sj_ami_fail();
}
