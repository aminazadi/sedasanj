<?php
declare(strict_types=1);

namespace Engine;

final class VoiceSetup
{
    private const CONTROL = '/etc/sedasanj-voice/control';
    private const FAILURE = 'SS-VOICE-0007 Check root activation, runtime compatibility, local SIP and port availability. Retry or remove the managed agent.';

    private static function control(string $action, string $input = ''): void
    {
        $cmd = [self::CONTROL, $action];
        if (!function_exists('posix_geteuid') || posix_geteuid() !== 0) {
            array_unshift($cmd, '/usr/bin/sudo', '-n');
        }
        $process = @proc_open($cmd, [['pipe', 'r'], ['file', '/dev/null', 'w'], ['file', '/dev/null', 'w']], $pipes);
        if (!is_resource($process)) { throw new \RuntimeException(self::FAILURE); }
        fwrite($pipes[0], $input);
        fclose($pipes[0]);
        if (proc_close($process) !== 0) { throw new \RuntimeException(self::FAILURE); }
        clearstatcache();
    }

    private static function preflight(): void
    {
        foreach (['udp', 'udp6', 'tcp', 'tcp6'] as $type) {
            $lines = @file('/proc/net/' . $type);
            if (!$lines && substr($type, -1) !== '6') { throw new \RuntimeException(self::FAILURE); }
            foreach ($lines ?: [] as $line) {
                if (!preg_match('/^\s*\d+:\s+[a-f0-9]+:([a-f0-9]{4})\s/i', $line, $match)) { continue; }
                $port = hexdec($match[1]);
                if (substr($type, 0, 3) === 'udp' ? ($port === 15060 || ($port >= 30000 && $port <= 32199))
                    : in_array($port, [15062, 15063], true)) { throw new \RuntimeException(self::FAILURE); }
            }
        }
        foreach ([VoiceLocalPeer::SIP_FILE, VoiceTrunk::PJSIP_FILE, VoiceTrunk::DIALPLAN_FILE] as $path) {
            if (is_link($path) || (is_file($path) && strpos((string) file_get_contents($path), VoiceTrunk::BEGIN) !== false)) {
                throw new \RuntimeException('SS-VOICE-0007 Disable the previous managed trunk and apply configuration first.');
            }
        }
        foreach (['sip show peer sedasanj-local', 'pjsip show endpoint sedasanj-local', 'dialplan show sedasanj-agent-in'] as $cmd) {
            if (preg_match('/(?:Peername\s*:|\* Name\s*:|Endpoint:\s+sedasanj-local|Context .sedasanj-agent-in)/i', VoiceTrunk::output($cmd))) {
                throw new \RuntimeException('SS-VOICE-0007 Resolve the existing peer or dialplan context first.');
            }
        }
    }

    public static function change(string $action): void
    {
        $lock = @fopen(VoiceTrunk::BACKUP_DIR . '/.agent.lock', 'c');
        if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) { throw new \RuntimeException(self::FAILURE); }
        try {
            clearstatcache();
            $file = VoiceTrunk::AUTO_CONFIG;
            if (!in_array($action, ['enable', 'disable', 'remove'], true)) { throw new \RuntimeException(self::FAILURE); }
            $enable = $action === 'enable';
            if ($enable) {
                $detected = VoiceLocalPeer::detect();
                if (!is_file($file)) {
                    self::preflight();
                    self::control('prepare', $detected['driver'] . ' ' . $detected['pbx_port'] . "\n");
                }
            }
            if (!is_file($file) || is_link($file) || fileowner($file) !== 0 || (fileperms($file) & 0037)) {
                throw new \RuntimeException(self::FAILURE);
            }
            $settings = @parse_ini_file($file, false, INI_SCANNER_RAW);
            if (!$settings || ($enable && array_diff_assoc($detected, $settings))) { throw new \RuntimeException(self::FAILURE); }
            if (!$enable) { self::control('stop'); }
            VoiceTrunk::localPeer($settings, $enable);
            $sip = $settings['driver'] === 'chan_sip';
            if (!VoiceTrunk::reloadPending(VoiceTrunk::BACKUP_DIR, static function ($command) use ($sip) {
                return VoiceTrunk::cli($sip && $command === 'module reload res_pjsip.so' ? 'module reload chan_sip.so' : $command);
            })) { throw new \RuntimeException(self::FAILURE); }
            if ($enable) {
                self::control('start');
            } elseif ($action === 'remove') {
                self::control('remove');
            }
        } finally {
            fclose($lock);
        }
    }

    public static function enabled(): bool
    {
        return is_file(VoiceTrunk::AUTO_CONFIG) && is_link('/etc/systemd/system/multi-user.target.wants/sedasanj-voice-agent.service');
    }

    public static function status(): string
    {
        if (is_file(VoiceTrunk::AGENT_CONFIG)) { return 'Manual agent detected. Manage it separately; automatic setup will not replace it.'; }
        if (!is_executable(self::CONTROL)) { return 'SS-VOICE-0007: Install the signed release for this OS and CPU using root activation.'; }
        if (!is_file(VoiceTrunk::AUTO_CONFIG)) { return 'Not installed. Save the live connection settings, then enable calls.'; }
        if (!self::enabled()) { return 'Stopped. Enable calls to reconnect or remove the managed agent.'; }
        if (!function_exists('shell_exec') || !file_exists(VoiceAgent::DIR . '/asterisk.ctl')) {
            return 'SS-VOICE-0004: Starting or offline. Check the module key, live connection and runtime dependencies.';
        }
        $result = @shell_exec('/usr/bin/timeout 3 /opt/sedasanj-voice/sbin/asterisk -C /run/sedasanj-voice/asterisk.conf -rx "pjsip show registrations" 2>/dev/null');
        return preg_match('/^\s*sedasanj-voice\/.*\bRegistered\b/m', (string) $result)
            ? 'Gateway registered. Verify two-way audio before rollout.'
            : 'SS-VOICE-0004: Not registered. Check the tunnel lease and UDP 51820 connectivity.';
    }
}
