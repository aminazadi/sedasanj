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
    const BACKUP_DIR = '/var/backups/sedasanj-recuploader';
    const KEEP_BACKUPS = 10;

    /**
     * Inbound context of the trunk endpoint: a call from the browser enters the
     * PBX as if the operator dialed it from their own extension. Only existing
     * FreePBX users (AMPUSER) are accepted, so the trunk can never reach
     * outbound routes or feature codes.
     */
    const DIALPLAN = '[sedasanj-voice-in]' . "\n"
        . 'exten => _X!,1,GotoIf($["${DB(AMPUSER/${EXTEN}/cidname)}" = ""]?deny)' . "\n"
        . 'exten => _X!,n,Goto(from-internal,${EXTEN},1)' . "\n"
        . 'exten => _X!,n(deny),Hangup(21)' . "\n";

    public static function staged(string $dir): string
    {
        $host = trim((string) @file_get_contents($dir . '/host_uuid'));
        $sealed = (string) @file_get_contents($dir . '/voice-trunk.sealed');
        if (!$host || !SecretBox::isSealed($sealed)) {
            throw new \RuntimeException('SS-CFG-1003 Check module registration and staged trunk.');
        }
        $data = json_decode(SecretBox::load()->open($sealed), true, 4);
        foreach (['/etc/ssl/certs/ca-certificates.crt', '/etc/pki/tls/certs/ca-bundle.crt'] as $ca) {
            if (is_array($data) && is_readable($ca)) {
                return self::render($data, $host, $ca);
            }
        }
        throw new \RuntimeException('SS-CFG-1003 Check staged trunk and system CA bundle.');
    }

    public static function render(array $data, string $host, string $ca): string
    {
        if (($data['host_uuid'] ?? null) !== $host || ($data['domain'] ?? null) !== 'voice.sedasanj.ir'
            || !is_int($data['expires_at'] ?? null) || $data['expires_at'] <= time()
            || $data['expires_at'] > time() + 150
            || !is_string($data['username'] ?? null) || !preg_match('/^t[a-f0-9]{32}$/D', $data['username'])
            || !is_string($data['password'] ?? null) || !preg_match('/^[a-f0-9]{64}$/D', $data['password'])
            || !in_array($ca, ['/etc/ssl/certs/ca-certificates.crt', '/etc/pki/tls/certs/ca-bundle.crt'], true)) {
            throw new \RuntimeException('SS-CFG-1003 Check trunk binding, expiry and trust store.');
        }
        $user = $data['username'];
        $secret = $data['password'];
        return <<<CONF
; Managed by SedaSanj
[sedasanj-voice-tls]
type=transport
protocol=tls
bind=0.0.0.0:15061
method=tlsv1_2
verify_server=yes
ca_list_file={$ca}

[sedasanj-voice-auth]
type=auth
auth_type=userpass
username={$user}
password={$secret}

[sedasanj-voice]
type=aor
max_contacts=1
remove_existing=yes

[sedasanj-voice-identify]
type=identify
endpoint=sedasanj-voice
match=voice.sedasanj.ir

[sedasanj-voice]
type=endpoint
transport=sedasanj-voice-tls
context=sedasanj-voice-in
aors=sedasanj-voice
outbound_auth=sedasanj-voice-auth
from_user={$user}
from_domain=voice.sedasanj.ir
disallow=all
allow=ulaw,alaw
media_encryption=sdes
media_encryption_optimistic=no
direct_media=no
rtp_symmetric=yes
force_rport=yes
trust_id_inbound=yes
send_pai=yes
allow_transfer=no
allow_subscribe=no
dtmf_mode=rfc4733

[sedasanj-voice]
type=registration
transport=sedasanj-voice-tls
outbound_auth=sedasanj-voice-auth
server_uri=sip:voice.sedasanj.ir:5061\;transport=tls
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
        if (is_link($file)) {
            throw new \RuntimeException('SS-CFG-1003 Refusing to write through a symlink: ' . $file);
        }
        $dir = dirname($file);
        if (!is_dir($dir)) {
            throw new \RuntimeException('SS-CFG-1003 Asterisk configuration directory is missing: ' . $dir);
        }
        if (!is_dir($backupDir) && !@mkdir($backupDir, 0700, true) && !is_dir($backupDir)) {
            throw new \RuntimeException('SS-SYS-1007 Cannot create the voice backup directory.');
        }
        $lock = @fopen($backupDir . '/.voice-trunk.lock', 'c');
        if ($lock === false || !flock($lock, LOCK_EX)) {
            throw new \RuntimeException('SS-SYS-1007 Cannot lock the voice trunk configuration.');
        }
        try {
            $existing = '';
            if (is_file($file)) {
                $existing = @file_get_contents($file);
                if ($existing === false) {
                    throw new \RuntimeException('SS-CFG-1003 Cannot read ' . $file);
                }
            }
            $merged = self::merge($existing, $block);
            if ($merged === $existing) {
                return false;
            }
            if (!(is_file($file) ? is_writable($file) : is_writable($dir))) {
                throw new \RuntimeException('SS-CFG-1003 Asterisk configuration is not writable: ' . $file);
            }
            self::backup($file, $existing, $backupDir);
            self::replace($file, $merged);
            return true;
        } finally {
            flock($lock, LOCK_UN);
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
        $changed = self::applyTo($pjsip, $config, $backupDir);
        return self::applyTo($dialplan, $config === null ? null : self::DIALPLAN, $backupDir) || $changed;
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
    public static function reload($run = null): bool
    {
        if (!is_callable($run)) {
            $run = array(self::class, 'cli');
        }
        return $run('module reload res_pjsip.so') && $run('dialplan reload');
    }

    /** Run one Asterisk CLI command; false when the binary or the socket is unavailable. */
    public static function cli(string $command): bool
    {
        foreach (array('/usr/sbin/asterisk', '/usr/bin/asterisk', '/sbin/asterisk') as $binary) {
            if (!is_executable($binary)) {
                continue;
            }
            $process = @proc_open(escapeshellarg($binary) . ' -rx ' . escapeshellarg($command),
                array(1 => array('pipe', 'w'), 2 => array('pipe', 'w')), $pipes);
            if (!is_resource($process)) {
                return false;
            }
            $output = (string) stream_get_contents($pipes[1]) . (string) stream_get_contents($pipes[2]);
            fclose($pipes[1]);
            fclose($pipes[2]);
            $status = proc_close($process);
            return $status === 0 && stripos($output, 'No such command') === false
                && stripos($output, 'Unable to connect') === false;
        }
        return false;
    }

    private static function backup(string $file, string $content, string $backupDir): void
    {
        $name = $backupDir . '/voice-' . basename($file) . '-' . date('Ymd-His') . '-'
            . substr(hash('sha256', $content), 0, 8) . '.bak';
        if (@file_put_contents($name, $content, LOCK_EX) !== strlen($content) || !@chmod($name, 0600)) {
            throw new \RuntimeException('SS-SYS-1007 Cannot write the voice configuration backup.');
        }
        $old = glob($backupDir . '/voice-' . basename($file) . '-*.bak') ?: array();
        rsort($old);
        foreach (array_slice($old, self::KEEP_BACKUPS) as $stale) {
            @unlink($stale);
        }
    }

    private static function replace(string $file, string $content): void
    {
        $dir = dirname($file);
        $tmp = @tempnam($dir, '.voice-');
        if ($tmp === false) {
            throw new \RuntimeException('SS-SYS-1007 Cannot create a temporary voice configuration.');
        }
        try {
            $perms = is_file($file) ? (fileperms($file) & 0777) : 0640;
            if (@file_put_contents($tmp, $content) !== strlen($content) || !@chmod($tmp, $perms)
                || !@rename($tmp, $file)) {
                throw new \RuntimeException('SS-SYS-1007 Cannot replace ' . $file);
            }
        } finally {
            if (is_file($tmp)) {
                @unlink($tmp);
            }
        }
    }
}
