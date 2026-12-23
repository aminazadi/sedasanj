<?php
declare(strict_types=1);

namespace Engine;

final class VoiceTrunk
{
    /** Managed block delimiters; every PBX file written by this class uses them. */
    const BEGIN = '; BEGIN SedaSanj voice (managed)';
    const END = '; END SedaSanj voice (managed)';

    /**
     * FreePBX includes both files after its generated configuration
     * (pjsip_custom_post.conf from pjsip.conf, extensions_custom.conf from
     * extensions.conf). ⚠ needs lab confirmation on each supported release.
     */
    const PJSIP_FILE = '/etc/asterisk/pjsip_custom_post.conf';
    const DIALPLAN_FILE = '/etc/asterisk/extensions_custom.conf';
    const BACKUP_DIR = '/var/lib/asterisk-recording-uploader/voice-backups';
    const KEEP_BACKUPS = 10;

    /**
     * Inbound context of the trunk endpoint: a call from the browser enters the
     * PBX as if the operator dialed it from their own extension. FreePBX owns the
     * policy for numeric destinations, while feature codes and the emergency
     * denylist are rejected before routing.
     */
    const DIALPLAN = '[sedasanj-voice-in]' . "\n"
        . 'exten => _[+0-9]!,1,GotoIf(${REGEX("^[+]?(0+|0*(110|112|115|125|911|999))$" ${EXTEN})}?deny)' . "\n"
        . 'same => n,Goto(from-internal,${EXTEN},1)' . "\n"
        . 'same => n(deny),Hangup(21)' . "\n";

    public static function render(array $data): string
    {
        if (($data['domain'] ?? null) !== 'voice.sedasanj.ir'
            || !is_string($data['username'] ?? null) || !preg_match('/^t[a-f0-9]{32}$/D', $data['username'])
            || !is_string($data['password'] ?? null) || !preg_match('/^[a-f0-9]{64}$/D', $data['password'])) {
            throw new \RuntimeException('SS-CFG-1003 Check the tunnel trunk grant.');
        }
        $address = $data['address'] ?? null;
        if (!is_string($address) || !filter_var($address, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4)
            || strpos($address, '10.203.') !== 0) {
            throw new \RuntimeException('SS-CFG-1003 Check the tunnel trunk grant.');
        }
        $user = $data['username'];
        $secret = $data['password'];
        // Signaling reaches the tunnel on loopback, but the gateway is remote:
        // media must advertise the tunnel address or RTP is sent back to the
        // gateway itself instead of crossing to this Asterisk.
        return <<<CONF
; Managed by SedaSanj
[sedasanj-voice-tcp]
type=transport
protocol=tcp
bind=127.0.0.1:15062

[sedasanj-voice-auth]
type=auth
auth_type=userpass
username={$user}
password={$secret}

[sedasanj-voice]
type=aor
contact=sip:127.0.0.1:15063\;transport=tcp
qualify_frequency=30
qualify_timeout=3.0

[sedasanj-voice-identify]
type=identify
endpoint=sedasanj-voice
match=127.0.0.1:15063

[sedasanj-voice]
type=endpoint
transport=sedasanj-voice-tcp
context=sedasanj-voice-in
aors=sedasanj-voice
outbound_proxy=sip:127.0.0.1:15063\;transport=tcp\;lr
rewrite_contact=yes
outbound_auth=sedasanj-voice-auth
from_user={$user}
from_domain=voice.sedasanj.ir
disallow=all
allow=ulaw,alaw
media_encryption=sdes
media_encryption_optimistic=no
direct_media=no
deny=0.0.0.0/0
permit=127.0.0.1/32
media_address={$address}
bind_rtp_to_media_address=no
ice_support=no
rtp_symmetric=yes
force_rport=yes
trust_id_inbound=yes
send_pai=yes
allow_transfer=no
allow_subscribe=no
dtmf_mode=rfc4733

[sedasanj-voice]
type=registration
transport=sedasanj-voice-tcp
outbound_auth=sedasanj-voice-auth
server_uri=sip:127.0.0.1:15063\;transport=tcp
client_uri=sip:{$user}@voice.sedasanj.ir
contact_user={$user}
line=yes
endpoint=sedasanj-voice
expiration=180
retry_interval=30
forbidden_retry_interval=300
max_retries=10

CONF;
    }

    /**
     * New file content with the managed block replaced, or removed when $block is null.
     *
     * Everything outside the markers is preserved byte for byte. A damaged file
     * (BEGIN without END, duplicated blocks) is refused instead of guessed at.
     */
    public static function merge(string $existing, ?string $block): string
    {
        if ($block !== null && (strpos($block, self::BEGIN) !== false || strpos($block, self::END) !== false)) {
            throw new \RuntimeException('SS-CFG-1003 The generated voice block contains its own delimiters.');
        }
        $start = strpos($existing, self::BEGIN);
        $end = strpos($existing, self::END);
        if (($start === false) !== ($end === false) || ($start !== false && $end < $start)
            || ($start !== false && strpos($existing, self::BEGIN, $start + 1) !== false)
            || ($end !== false && strpos($existing, self::END, $end + 1) !== false)) {
            throw new \RuntimeException('SS-CFG-1003 The managed voice block in the PBX configuration is damaged. Restore the backup and retry.');
        }
        $content = $existing;
        if ($start !== false) {
            $after = $end + strlen(self::END);
            if (substr($content, $after, 2) === "\r\n") {
                $after += 2;
            } elseif (substr($content, $after, 1) === "\n") {
                $after += 1;
            }
            $content = substr($content, 0, $start) . substr($content, $after);
        }
        if ($block === null) {
            return $content;
        }
        if ($content !== '' && substr($content, -1) !== "\n") {
            $content .= "\n";
        }
        return $content . self::BEGIN . "\n" . rtrim($block, "\r\n") . "\n" . self::END . "\n";
    }

    /**
     * Reconcile one PBX file with the managed block.
     *
     * @return bool whether the file changed
     */
    public static function applyTo(string $file, ?string $block, string $backupDir = self::BACKUP_DIR): bool
    {
        return self::update([$file => $block], $backupDir);
    }

    private static function update(array $blocks, string $backupDir, bool $local = false): bool
    {
        if (is_link($backupDir) || (!is_dir($backupDir) && !@mkdir($backupDir, 0700, true) && !is_dir($backupDir))) {
            throw new \RuntimeException('SS-SYS-1007 Check the private voice backup directory.');
        }
        $lock = @fopen($backupDir, 'r');
        if (!$lock || !flock($lock, LOCK_EX)) {
            throw new \RuntimeException('SS-SYS-1007 Check voice configuration lock permissions.');
        }
        $staged = $original = $written = [];
        try {
            clearstatcache();
            foreach ($blocks as $file => $block) {
                if (is_link($file) || !is_dir(dirname($file)) || (file_exists($file) && !is_file($file))) {
                    throw new \RuntimeException('SS-CFG-1003 Check Asterisk configuration path: ' . $file);
                }
                $existing = is_file($file) ? @file_get_contents($file) : null;
                if ($existing === false) {
                    throw new \RuntimeException('SS-CFG-1003 Check read permissions: ' . $file);
                }
                if ($local && $block !== null && preg_match('/^\h*\[sedasanj-(?:local(?:-auth)?|agent-in)\]/mi', self::merge($existing ?? '', null))) {
                    throw new \RuntimeException('SS-VOICE-0007 Resolve the existing local peer or context first.');
                }
                $merged = self::merge($existing ?? '', $block);
                $private = in_array($file, [self::PJSIP_FILE, VoiceLocalPeer::SIP_FILE], true) && $block !== null;
                if ($merged === ($existing ?? '') && (!$private || (fileperms($file) & 0007) === 0)) {
                    continue;
                }
                if ($existing !== null && !is_writable($file)) {
                    throw new \RuntimeException('SS-CFG-1003 Check write permissions: ' . $file);
                }
                self::backup($file, $existing ?? '', $backupDir);
                $staged[$file] = self::stage($file, $merged);
                if ($private && !@chmod($staged[$file], fileperms($staged[$file]) & 0770)) {
                    throw new \RuntimeException('SS-SYS-1007 Restrict access to the PJSIP configuration.');
                }
                $original[$file] = $existing === null ? null : self::stage($file, $existing);
            }
            if (!$staged) {
                return false;
            }
            $marker = $backupDir . '/.reload-pending';
            if (!is_dir($marker) && !@mkdir($marker, 0700)) {
                throw new \RuntimeException('SS-SYS-1007 Check voice reload marker permissions.');
            }
            foreach ($staged as $file => $tmp) {
                if (!@rename($tmp, $file)) {
                    throw new \RuntimeException('SS-SYS-1007 Check replacement permissions: ' . $file);
                }
                $written[] = $file;
            }
            return true;
        } catch (\Throwable $error) {
            foreach (array_reverse($written) as $file) {
                $ok = $original[$file] === null ? @unlink($file) : @rename($original[$file], $file);
                if (!$ok) {
                    throw new \RuntimeException('SS-SYS-1007 Restore the voice backup for ' . $file, 0, $error);
                }
            }
            throw $error;
        } finally {
            foreach (array_merge(array_values($staged), array_values($original)) as $tmp) {
                if ($tmp !== null) { @unlink($tmp); }
            }
            fclose($lock);
        }
    }

    /**
     * Write the trunk and the deny context; remove them when $config is null.
     *
     * @return bool whether any file changed
     */
    public static function apply(?string $config, string $pjsip = self::PJSIP_FILE,
        string $dialplan = self::DIALPLAN_FILE, string $backupDir = self::BACKUP_DIR): bool
    {
        return self::update([$pjsip => $config, $dialplan => $config === null ? null : self::DIALPLAN], $backupDir);
    }

    public static function remove(string $pjsip = self::PJSIP_FILE, string $dialplan = self::DIALPLAN_FILE,
        string $backupDir = self::BACKUP_DIR): bool
    {
        return self::apply(null, $pjsip, $dialplan, $backupDir);
    }

    /**
     * Reload PJSIP and the dialplan through the local Asterisk CLI.
     *
     * The service runs as the Asterisk user, so the CLI is reached through the
     * control socket, not through root.
     */
    public static function reloadPending(string $backupDir = self::BACKUP_DIR, $run = null): bool
    {
        $marker = $backupDir . '/.reload-pending';
        $lock = @fopen($backupDir, 'r');
        if (!$lock || !flock($lock, LOCK_EX)) {
            return false;
        }
        try {
            clearstatcache();
            return !is_dir($marker) || (self::reload($run) && @rmdir($marker));
        } finally {
            fclose($lock);
        }
    }

    public static function reload($run = null): bool
    {
        if (!is_callable($run)) {
            $run = array(self::class, 'cli');
        }
        return $run('module reload res_pjsip.so') && $run('dialplan reload');
    }

    public const AGENT_CONFIG = '/etc/asterisk-recording-uploader/voice-agent.ini';
    public const AUTO_CONFIG = '/etc/sedasanj-voice/agent.ini';

    public static function localPeer(array $settings, bool $enabled): bool
    {
        $blocks = VoiceLocalPeer::blocks($settings);
        foreach ($blocks as $file => $block) {
            if (!$enabled) { $blocks[$file] = null; }
        }
        return self::update($blocks, self::BACKUP_DIR, true);
    }

    public static function nativeReady(?string $modules = null): bool
    {
        $modules = $modules ?? self::output('module show');
        foreach (['chan_pjsip', 'res_pjsip', 'res_pjsip_outbound_registration',
            'res_pjsip_outbound_authenticator_digest', 'res_pjsip_endpoint_identifier_ip',
            'res_pjsip_sdp_rtp', 'res_srtp'] as $name) {
            if (!preg_match('/^' . $name . '\.so\s+.*?\s+\d+\s+Running\b/m', $modules)) {
                return false;
            }
        }
        return true;
    }

    public static function cli(string $command): bool
    {
        $output = self::output($command);
        if (in_array($command, ['module reload res_pjsip.so', 'module reload chan_sip.so'], true)) {
            $module = substr($command, strlen('module reload '));
            return strpos($output, "Module '$module' reloaded successfully") !== false;
        }
        return $output !== '' && !preg_match('/failed|error|not found|no such command|unable to/i', $output);
    }

    public static function output(string $command): string
    {
        foreach (array('/usr/sbin/asterisk', '/usr/bin/asterisk', '/sbin/asterisk') as $binary) {
            if (!is_executable($binary)) {
                continue;
            }
            // A working directory the Asterisk CLI cannot read makes it print
            // "Unable to access the running directory", which cli() would
            // mistake for a failed reload. "/" is always readable.
            $process = @proc_open([$binary, '-rx', $command],
                [1 => ['pipe', 'w'], 2 => ['redirect', 1]], $pipes, '/');
            if (!is_resource($process)) {
                return '';
            }
            stream_set_timeout($pipes[1], 3);
            $output = (string) stream_get_contents($pipes[1], 524288);
            if (!feof($pipes[1])) {
                proc_terminate($process, 9);
            }
            fclose($pipes[1]);
            return proc_close($process) === 0 ? $output : '';
        }
        return '';
    }

    private static function backup(string $file, string $content, string $backupDir): void
    {
        $name = $backupDir . '/voice-' . basename($file) . '-' . date('Ymd-His') . '-'
            . bin2hex(random_bytes(8)) . '.bak';
        $tmp = @tempnam($backupDir, '.backup-');
        if (!$tmp || dirname($tmp) !== realpath($backupDir)
            || @file_put_contents($tmp, $content) !== strlen($content) || !@rename($tmp, $name)) {
            if ($tmp) { @unlink($tmp); }
            throw new \RuntimeException('SS-SYS-1007 Cannot write the voice configuration backup.');
        }
        $old = glob($backupDir . '/voice-' . basename($file) . '-*.bak') ?: array();
        rsort($old);
        foreach (array_slice($old, self::KEEP_BACKUPS) as $stale) {
            @unlink($stale);
        }
    }

    private static function stage(string $file, string $content): string
    {
        $dir = dirname($file);
        $tmp = @tempnam($dir, '.voice-');
        $stat = is_file($file) ? @stat($file) : null;
        if (!$tmp || dirname($tmp) !== realpath($dir) || $stat === false
            || @file_put_contents($tmp, $content) !== strlen($content)
            || ($stat && filegroup($tmp) !== $stat['gid'] && !@chgrp($tmp, $stat['gid']))
            || ($stat && fileowner($tmp) !== $stat['uid'] && !@chown($tmp, $stat['uid']))
            || !@chmod($tmp, $stat ? ($stat['mode'] & 0777) : 0640)) {
            if ($tmp) { @unlink($tmp); }
            throw new \RuntimeException('SS-SYS-1007 Check directory permissions and ownership: ' . $file);
        }
        return $tmp;
    }
}
