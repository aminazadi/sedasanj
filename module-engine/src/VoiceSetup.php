<?php
declare(strict_types=1);

namespace Engine;

final class VoiceSetup
{
    private const CONTROL = '/etc/sedasanj-voice/control';
    private const FAILURE = 'SS-VOICE-0007 Check root activation, runtime compatibility, local SIP and port availability. Retry or remove the managed agent.';

    private static function control(string $action, string $input = ''): void
    {
        if (!is_executable(self::CONTROL) || is_link(self::CONTROL) || fileowner(self::CONTROL) !== 0
            || (fileperms(self::CONTROL) & 0022) || !function_exists('proc_open')) {
            throw new \RuntimeException('SS-VOICE-0007 Check PHP proc_open and rerun root activation with the signed runtime for this OS and CPU.');
        }
        $cmd = [self::CONTROL, $action];
        if (!function_exists('posix_geteuid') || posix_geteuid() !== 0) {
            array_unshift($cmd, '/usr/bin/sudo', '-n');
        }
        $process = @proc_open($cmd, [['pipe', 'r'], ['file', '/dev/null', 'w'], ['file', '/dev/null', 'w']], $pipes, '/');
        if (!is_resource($process)) { throw new \RuntimeException(self::FAILURE); }
        if ($input !== '') { @fwrite($pipes[0], $input); }
        fclose($pipes[0]);
        $exit = proc_close($process);
        clearstatcache();
        if ($exit !== 0) {
            $errors = [
                20 => 'Check systemctl status sedasanj-voice-agent.service and retry.',
                21 => 'Check missing managed files and rerun root activation with the signed runtime.',
                22 => 'Check the managed unit, runtime manifest, manual agent and file ownership before retrying.',
                23 => 'Check Python, disk space and managed file permissions, then rerun root activation.',
            ];
            $hint = $errors[$exit] ?? 'Verify sudo -l -U asterisk and rerun root activation with sudo and Python installed.';
            throw new \RuntimeException('SS-VOICE-0007 Voice control ' . $action . ' failed (' . $exit . '). ' . $hint);
        }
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
    }

    private static function sync(array $settings, bool $enable): void
    {
        $sip = $settings['driver'] === 'chan_sip';
        $file = $sip ? VoiceLocalPeer::SIP_FILE : VoiceTrunk::PJSIP_FILE;
        $reload = static function ($command) use ($sip) {
            return VoiceTrunk::cli($sip && $command === 'module reload res_pjsip.so' ? 'module reload chan_sip.so' : $command);
        };
        if ($enable) {
            [$peer, $context] = VoiceLocalPeer::loaded($sip);
            foreach ([$file => $peer, VoiceTrunk::DIALPLAN_FILE => $context] as $path => $loaded) {
                if ($loaded && strpos((string) @file_get_contents($path), VoiceTrunk::BEGIN) === false) {
                    throw new \RuntimeException('SS-VOICE-0007 Resolve the unmanaged local peer or dialplan context before retrying.');
                }
            }
        }
        $changed = VoiceTrunk::localPeer($settings, $enable);
        $pending = is_dir(VoiceTrunk::BACKUP_DIR . '/.reload-pending');
        if (!VoiceTrunk::reloadPending(VoiceTrunk::BACKUP_DIR, $reload)
            || ($enable && !$changed && !$pending && (!$peer || !$context) && !VoiceTrunk::reload($reload))) {
            throw new \RuntimeException('SS-VOICE-0007 Apply FreePBX configuration and check SIP and dialplan reload permissions.');
        }
        if (!$enable || (!$changed && !$pending && $peer && $context)) { return; }
        for ($i = 0; $i < 10; ++$i) {
            if (VoiceLocalPeer::loaded($sip) === [true, true]) { return; }
            usleep(200000);
        }
        throw new \RuntimeException('SS-VOICE-0007 Check Asterisk includes for ' . basename($file) . ' and extensions_custom.conf, then retry Enable calls.');
    }

    public static function change(string $action): void
    {
        $dir = VoiceTrunk::BACKUP_DIR;
        if (is_link($dir) || (!is_dir($dir) && !@mkdir($dir, 0700, true) && !is_dir($dir))) {
            throw new \RuntimeException('SS-VOICE-0007 Allow asterisk to create the private voice-backups directory.');
        }
        $lock = @fopen($dir . '/.agent.lock', 'c');
        if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) {
            throw new \RuntimeException('SS-VOICE-0007 Retry after setup finishes or check voice-backups permissions.');
        }
        try {
            clearstatcache();
            $file = VoiceTrunk::AUTO_CONFIG;
            if (!in_array($action, ['enable', 'disable', 'remove', 'repair'], true)) { throw new \RuntimeException(self::FAILURE); }
            $repair = $action === 'repair';
            if ($repair && !self::enabled()) { return; }
            $enable = $action === 'enable' || $repair;
            if ($enable) {
                if (is_file(VoiceTrunk::AGENT_CONFIG)) {
                    throw new \RuntimeException('SS-VOICE-0007 Resolve the manual agent configuration before automatic setup.');
                }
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
            if (!$settings || ($enable && array_diff_assoc($detected, $settings))) {
                throw new \RuntimeException('SS-VOICE-0007 Check agent.ini against the local SIP listener. Remove and enable calls again after a driver or port change.');
            }
            if (!$enable) { self::control('stop'); }
            self::sync($settings, $enable);
            if ($repair) { return; }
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
        if (@file_get_contents('/etc/sedasanj-voice/digest') !== @file_get_contents('/etc/sedasanj-voice/installed')) {
            return 'SS-VOICE-0007: Runtime update pending. Retry root activation and check the managed runtime manifest.';
        }
        if (!self::enabled()) { return 'Stopped. Enable calls to reconnect or remove the managed agent.'; }
        $settings = @parse_ini_file(VoiceTrunk::AUTO_CONFIG, false, INI_SCANNER_RAW);
        if (!function_exists('proc_open') || !$settings || VoiceLocalPeer::loaded(($settings['driver'] ?? '') === 'chan_sip') !== [true, true]) {
            return 'SS-VOICE-0007: Local peer or dialplan unavailable. Check Asterisk CLI access and custom includes, then retry Enable calls.';
        }
        if (!function_exists('shell_exec') || !file_exists(VoiceAgent::DIR . '/asterisk.ctl')) {
            return 'SS-VOICE-0004: Starting or offline. Check the module key, live connection and runtime dependencies.';
        }
        $result = @shell_exec('/usr/bin/timeout 3 /opt/sedasanj-voice/sbin/asterisk -C /run/sedasanj-voice/asterisk.conf -rx "pjsip show registrations" 2>/dev/null');
        return preg_match('/^\s*sedasanj-voice\/.*\bRegistered\b/m', (string) $result)
            ? 'Gateway registered. Verify two-way audio before rollout.'
            : 'SS-VOICE-0004: Not registered. Check the tunnel lease, UDP 51820 or HTTPS relay access, then retry Enable calls.';
    }
}
