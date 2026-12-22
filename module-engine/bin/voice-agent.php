<?php
declare(strict_types=1);

use Engine\VoiceAgent;
use Engine\VoiceBridge;
use Engine\VoiceTrunk;

if (PHP_SAPI !== 'cli') { exit(2); }
require dirname(__DIR__) . '/autoload.php';

$child = $tunnel = null;
$hint = 'Check systemd RuntimeDirectory and restart the managed agent.';
try {
    $dir = VoiceAgent::DIR;
    if (getcwd() !== $dir || is_link($dir) || (fileperms($dir) & 0077) !== 0
        || fileowner($dir) === 0 || file_exists($dir . '/asterisk.ctl')) {
        throw new RuntimeException();
    }
    // Asterisk loads its XML documentation from astdatadir/documentation and
    // aborts at startup without it; the runtime keeps the read-only copy.
    $docs = $dir . '/documentation';
    if (!is_dir($docs) && !is_link($docs) && !@symlink('/opt/sedasanj-voice/documentation', $docs)) {
        throw new RuntimeException();
    }
    $hint = 'Check live connection, agent.ini ownership and the local SIP port.';
    [$cfg, $local] = VoiceAgent::configuration();
    $hint = 'Check the signed voice-tunnel runtime and CPU compatibility; rerun root activation.';
    $tunnel = proc_open(['/opt/sedasanj-voice/bin/voice-tunnel'],
        [['pipe', 'r'], ['pipe', 'w'], ['file', '/dev/null', 'w']], $io, null, []);
    if (!is_resource($tunnel)) { throw new RuntimeException(); }
    $read = [$io[1]];
    $write = $except = null;
    if (stream_select($read, $write, $except, 5) !== 1) { throw new RuntimeException(); }
    stream_set_blocking($io[1], false);
    stream_set_blocking($io[0], false);
    $key = VoiceAgent::publicKey(rtrim((string) fgets($io[1], 47), "\r\n"));
    $refresh = static function () use ($cfg, $local, $key, $io): string {
        $grant = VoiceBridge::tunnel($cfg, $key);
        $config = VoiceTrunk::render($grant) . $local;
        $line = VoiceAgent::lease($grant);
        if (@fwrite($io[0], $line) !== strlen($line)) { throw new RuntimeException(); }
        return $config;
    };
    $next = hrtime(true) + 30000000000;
    $hint = 'Check host registration, module key and tunnel lease connectivity.';
    $config = $refresh();
    $hint = 'Check the agent Asterisk runtime, dependencies and loopback ports.';
    $paths = "[directories]\nastmoddir => /opt/sedasanj-voice/lib/asterisk/modules\n";
    foreach (['astetcdir', 'astcachedir', 'astvarlibdir', 'astdbdir', 'astkeydir', 'astdatadir',
        'astagidir', 'astspooldir', 'astrundir', 'astlogdir'] as $key) {
        $paths .= "$key => $dir\n";
    }
    VoiceAgent::publish('asterisk.conf', $paths . "[options]\nverbose=0\n");
    VoiceAgent::publish('pjsip.conf', $config);
    VoiceAgent::publish('rtp.conf', "[general]\nrtpstart=32000\nrtpend=32199\nstrictrtp=yes\n");
    VoiceAgent::publish('logger.conf', "[logfiles]\nconsole => error\n");
    foreach (['modules', 'extensions'] as $file) {
        $source = file_get_contents(__DIR__ . '/../voice-agent/' . $file . '.conf');
        if (!$source) { throw new RuntimeException(); }
        VoiceAgent::publish($file . '.conf', $source);
    }
    $child = proc_open(['/opt/sedasanj-voice/sbin/asterisk', '-f', '-C', $dir . '/asterisk.conf'],
        [['file', '/dev/null', 'r'], ['file', '/dev/null', 'w'], ['file', '/dev/null', 'w']], $pipes, null, []);
    while (is_resource($child) && proc_get_status($child)['running'] && proc_get_status($tunnel)['running']) {
        sleep(1);
        $hint = 'Check live connection and agent configuration.';
        if (VoiceAgent::configuration() !== [$cfg, $local]) { break; }
        $hint = 'Check module authorization and tunnel lease renewal.';
        if (hrtime(true) >= $next) {
            $next = hrtime(true) + 30000000000;
            try {
                if ($refresh() !== $config) { break; }
            } catch (RuntimeException $e) {
                if ($e->getCode() === 3) { break; }
                // Retry within the original lease; only the tunnel can extend its deadline.
                $next = hrtime(true) + 5000000000;
            }
        }
    }
    if (!proc_get_status($tunnel)['running']) {
        $hint = 'Check lease renewal, UDP 51820 or HTTPS relay access and the installed tunnel runtime.';
    } elseif (!is_resource($child) || !proc_get_status($child)['running']) {
        $hint = 'Check the agent Asterisk runtime, dependencies and loopback ports.';
    }
} catch (Throwable $e) {
    // Never print the generated configuration or a parser exception.
} finally {
    if (is_resource($tunnel)) {
        fclose($io[0]);
        fclose($io[1]);
        proc_terminate($tunnel);
        proc_close($tunnel);
    }
    if (is_resource($child)) {
        proc_terminate($child);
        proc_close($child);
    }
}
fwrite(STDERR, "SS-VOICE-0004 $hint Retrying.\n");
exit(1);
