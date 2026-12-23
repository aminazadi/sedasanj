<?php
declare(strict_types=1);

namespace Engine;

use LogicException;
use RuntimeException;

function rename($from, $to): bool
{
    if ($to === ($GLOBALS['failRename'] ?? null)) {
        return false;
    }
    return \rename($from, $to);
}

require_once dirname(__DIR__, 2) . '/module-engine/autoload.php';

function check($condition, string $message): void
{
    if (!$condition) {
        throw new LogicException($message);
    }
}

function refused(callable $action, string $message): void
{
    try {
        $action();
    } catch (RuntimeException $e) {
        return;
    }
    throw new LogicException($message);
}

$root = sys_get_temp_dir() . '/voice-trunk-' . bin2hex(random_bytes(6));
$asterisk = $root . '/asterisk';
$backup = $root . '/backup';
mkdir($asterisk, 0700, true);
$pjsip = $asterisk . '/pjsip_custom_post.conf';
$dialplan = $asterisk . '/extensions_custom.conf';
$block = "[sedasanj-voice]\ntype=aor\n";
$before = "[general]\nfoo=bar\n";
$other = "[other]\nexten => 1,1,NoOp\n";
file_put_contents($pjsip, $before);
file_put_contents($dialplan, $other);

check(VoiceTrunk::merge('', null) === '', 'Empty file gained content');
$merged = VoiceTrunk::merge($before, $block);
check(strpos($merged, $before) === 0 && strpos($merged, VoiceTrunk::BEGIN) !== false
    && strpos($merged, $block) !== false, 'Block was not appended');
check(VoiceTrunk::merge($merged, $block) === $merged, 'Merge is not idempotent');
$replaced = VoiceTrunk::merge($merged, "[x]\n");
check(substr_count($replaced, VoiceTrunk::BEGIN) === 1 && strpos($replaced, "[x]") !== false
    && strpos($replaced, 'type=aor') === false, 'Block was not replaced');
check(VoiceTrunk::merge($replaced, null) === $before, 'Removal did not restore the original content');
refused(static function () use ($before): void {
    VoiceTrunk::merge($before . VoiceTrunk::BEGIN . "\nbroken\n", 'x');
}, 'Accepted BEGIN without END');
refused(static function () use ($merged): void {
    VoiceTrunk::merge($merged . $merged, 'x');
}, 'Accepted duplicated blocks');
refused(static function () use ($block): void {
    VoiceTrunk::merge('', $block . VoiceTrunk::BEGIN);
}, 'Accepted a block with its own delimiter');

check(VoiceTrunk::applyTo($pjsip, $block, $backup), 'First apply did not change the file');
check(!VoiceTrunk::applyTo($pjsip, $block, $backup), 'Second apply changed the file again');
$backups = glob($backup . '/voice-pjsip_custom_post.conf-*.bak') ?: array();
check(count($backups) === 1, 'Expected exactly one backup');
check(file_get_contents($backups[0]) === $before, 'Backup does not hold the previous content');
check((fileperms($backups[0]) & 0777) === 0600, 'Backup is not private');
check((fileperms($pjsip) & 0777) === 0644, 'File permissions were not preserved');

file_put_contents($pjsip, $before);
file_put_contents($dialplan, VoiceTrunk::BEGIN);
refused(static function () use ($block, $pjsip, $dialplan, $backup): void {
    VoiceTrunk::apply($block, $pjsip, $dialplan, $backup);
}, 'Accepted damaged second file');
check(file_get_contents($pjsip) === $before && !glob($asterisk . '/.voice-*'), 'Partial update or temporary files left behind');
file_put_contents($dialplan, $other);
if (function_exists('posix_geteuid') && posix_geteuid() === 0) {
    chown($pjsip, 33);
    chgrp($pjsip, 33);
}
$failRename = $dialplan;
refused(static function () use ($block, $pjsip, $dialplan, $backup): void {
    VoiceTrunk::apply($block, $pjsip, $dialplan, $backup);
}, 'Second rename failed without raising an error');
unset($failRename);
check(file_get_contents($pjsip) === $before && file_get_contents($dialplan) === $other,
    'First rename was not rolled back');
$owner = fileowner($pjsip);
$group = filegroup($pjsip);
check(VoiceTrunk::apply($block, $pjsip, $dialplan, $backup), 'Apply reported no change');
clearstatcache();
check(fileowner($pjsip) === $owner && filegroup($pjsip) === $group, 'Ownership changed');
check(!VoiceTrunk::reloadPending($backup, static fn() => false), 'Reload failure was lost');
check(!VoiceTrunk::apply($block, $pjsip, $dialplan, $backup), 'Retry changed files');
$calls = 0;
$run = static function () use (&$calls) { ++$calls; return true; };
check(VoiceTrunk::reloadPending($backup, $run) && $calls === 2, 'Pending reload not retried');
check(VoiceTrunk::reloadPending($backup, $run) && $calls === 2, 'Successful reload repeated');
check(strpos((string) file_get_contents($dialplan), 'sedasanj-voice-in') !== false, 'Routing context missing');
check(strpos((string) file_get_contents($dialplan), '_[+0-9]!') !== false, 'Numeric destination pattern missing');
check(strpos((string) file_get_contents($dialplan), 'Goto(from-internal,${EXTEN},1)') !== false, 'Routing not limited to the PBX dialplan');
check(strpos((string) file_get_contents($dialplan), '110|112|115|125|911|999') !== false, 'Emergency guard missing');
check(strpos((string) file_get_contents($dialplan), 'Hangup(21)') !== false, 'Emergency reject missing');
check(VoiceTrunk::remove($pjsip, $dialplan, $backup), 'Remove reported no change');
check(file_get_contents($pjsip) === $before, 'PJSIP file was not restored');
check(file_get_contents($dialplan) === $other, 'Dialplan file was not restored');

@symlink($pjsip, $asterisk . '/link.conf');
refused(static function () use ($asterisk, $block, $backup): void {
    VoiceTrunk::applyTo($asterisk . '/link.conf', $block, $backup);
}, 'Wrote through a symlink');

$calls = array();
$ok = VoiceTrunk::reload(static function (string $command) use (&$calls): bool {
    $calls[] = $command;
    return true;
});
check($ok && $calls === array('module reload res_pjsip.so', 'dialplan reload'), 'Reload order is wrong');
$calls = array();
check(!VoiceTrunk::reload(static function (string $command) use (&$calls): bool {
    $calls[] = $command;
    return false;
}), 'Reload ignored a failure');
check(count($calls) === 1, 'Reload continued after a failure');

foreach (glob($root . '/*/*') ?: array() as $file) {
    @unlink($file);
}
foreach (array($pjsip, $dialplan, $asterisk . '/link.conf') as $file) {
    @unlink($file);
}
@rmdir($backup . '/.reload-pending');
@rmdir($asterisk);
@rmdir($backup);
@rmdir($root);
echo "test_voice_trunk: ok\n";
