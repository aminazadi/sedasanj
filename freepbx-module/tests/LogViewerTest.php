<?php

require_once __DIR__ . '/../engine/autoload.php';
require_once __DIR__ . '/../lib/LogViewer.php';

use Engine\ErrorCatalog;
use FreePBX\modules\LogViewer;

function assertLogView($condition, $message)
{
    if (!$condition) {
        throw new RuntimeException($message);
    }
}

$directory = sys_get_temp_dir() . '/sedasanj-log-viewer-' . bin2hex(random_bytes(6));
mkdir($directory, 0700);
$module = $directory . '/uploader.log';
$secrets = array('example-custom-credential', 'example-archive-password');
$read = static function (array $query) use ($module, $directory, $secrets) {
    return LogViewer::read($query, $module, $directory, $secrets);
};

try {
    file_put_contents($module, "2026-12-07 06:25:00+0000 [10] DEBUG aru: First line\n"
        . "2026-12-07 06:25:01+0000 [10] WARNING aru: example-custom-credential\n");
    file_put_contents($directory . '/full', "[Dec 7 09:54:15] VERBOSE[11][C-00001] pbx.c: Dial(SIP/208)\n"
        . "[Dec 7 09:54:47] DEBUG[11][C-00001] pbx.c: Answered\n"
        . "[Dec 7 09:55:06] WARNING[11][C-00001] app_mixmonitor.c: Recording ended\n"
        . "Authorization: Digest username=\"test\", response=\"example-response\"\n"
        . "Proxy-Authorization: Digest response=\"example-proxy-response\"\n"
        . "md5secret => example-sip-credential\n"
        . "Contact: <sip:09120000000@example.invalid>\n");
    file_put_contents($directory . '/messages', '{"level":"ERROR","message":"Example"}' . "\n");
    file_put_contents($directory . '/queue_log', "1796624655|call-id|example-queue|219|CONNECT\n");
    touch($directory . '/security');

    $moduleView = $read(array());
    assertLogView($moduleView['count'] === 2, 'The default includes every module level');
    assertLogView(strpos($moduleView['lines'][0], '[REDACTED]') !== false, 'Configured secrets are masked');
    assertLogView(strpos($moduleView['lines'][1], 'DEBUG') !== false, 'Module log stays newest first');

    $full = $read(array('log_source' => 'asterisk', 'log_min_level' => 'ALL'));
    assertLogView($full['count'] === 7 && strpos($full['lines'][0], 'Dial(SIP/208)') !== false, 'Asterisk trace stays chronological');
    $filtered = $read(array('log_source' => 'asterisk', 'log_min_level' => 'WARNING'));
    assertLogView($filtered['count'] === 5, 'Continuation lines retain their entry severity');
    assertLogView(strpos(implode("\n", $filtered['lines']), 'example-') === false, 'SIP credentials are masked');
    assertLogView(strpos(implode("\n", $filtered['lines']), '09120000000') === false, 'Full mobile numbers are masked');
    assertLogView($read(array('log_source' => 'messages', 'log_min_level' => 'ERROR'))['count'] === 1, 'JSON severity is supported');
    assertLogView($read(array('log_source' => 'queue', 'log_min_level' => 'ERROR'))['count'] === 1, 'Queue events have no severity filter');
    assertLogView($read(array('log_source' => 'security'))['code'] === '', 'An empty log is readable');
    unlink($directory . '/security');
    $unavailable = $read(array('log_source' => 'security'));
    assertLogView($unavailable['code'] === LogViewer::UNAVAILABLE && ErrorCatalog::exists($unavailable['code']), 'Unavailable sources report a catalog code');
    assertLogView($read(array('log_source' => '../full', 'log_min_level' => array('ERROR')))['source'] === 'module', 'Source paths cannot be supplied by the request');

    $oversizedLine = str_repeat('x', LogViewer::MAX_BYTES + 50);
    file_put_contents($directory . '/full', $oversizedLine . "\nrecent line\n");
    $tail = $read(array('log_source' => 'asterisk', 'log_max_lines' => 9999));
    assertLogView($tail['lines'] === array('recent line') && $tail['max_lines'] === 2000, 'Reads are byte- and line-bounded');

    $boundaryLine = "exact boundary\n";
    file_put_contents($directory . '/full', "previous\n" . $boundaryLine
        . str_repeat('x', LogViewer::MAX_BYTES - strlen($boundaryLine)));
    $tail = $read(array('log_source' => 'asterisk'));
    assertLogView($tail['lines'][0] === 'exact boundary', 'A complete line at the byte boundary is kept');
} finally {
    foreach (glob($directory . '/*') as $path) {
        unlink($path);
    }
    rmdir($directory);
}

echo "LogViewerTest passed\n";
