<?php
require __DIR__ . '/../engine/autoload.php';
use Engine\IssabelSettings;
$cfg = IssabelSettings::defaults();
$cfg['general']['api_key'] = 'sk_live_fixture';
$cfg['general']['archive_password'] = 'test"${value}';
$file = tempnam(sys_get_temp_dir(), 'sj-settings-');
try {
    IssabelSettings::write($cfg, $file);
    $loaded = Engine\Config::load($file);
    if ($loaded !== $cfg) { throw new Exception('Settings must survive INI roundtrip'); }
    $saved = IssabelSettings::validate(['general' => ['api_key' => '']], $cfg);
    if ($saved['general']['api_key'] !== 'sk_live_fixture') { throw new Exception('Blank secret must retain its value'); }
    foreach ([['general' => ['endpoint' => 'http://example.com/v1/ingest/calls']], ['watcher' => ['watch_dir' => '/etc']], ['queue' => ['max_retries' => -1]], ['evil' => ['key' => 'value']]] as $input) {
        try { IssabelSettings::validate($input, $cfg); throw new Exception('Invalid configuration was accepted'); }
        catch (RuntimeException $exception) { if (strpos($exception->getMessage(), 'SS-CFG-') !== 0) { throw $exception; } }
    }
    // Per-setting bounds from the FreePBX module, not one global range.
    foreach ([['general' => ['timeout_seconds' => 0]], ['state' => ['sweep_interval_seconds' => 5]], ['missed_calls' => ['poll_interval_seconds' => 5]]] as $input) {
        try { IssabelSettings::validate($input, $cfg); throw new Exception('Out-of-range value was accepted'); }
        catch (RuntimeException $exception) { if (strpos($exception->getMessage(), 'SS-CFG-') !== 0) { throw $exception; } }
    }
    $multi = IssabelSettings::validate(['state' => ['exclude_patterns' => "^(recv_|trans_).*$\n^tmp"]], $cfg);
    if ($multi['state']['exclude_patterns'] !== "^(recv_|trans_).*$\n^tmp") { throw new Exception('Multi-line exclude patterns must be accepted'); }
    try { IssabelSettings::validate(['state' => ['exclude_patterns' => "ok\n("]], $cfg); throw new Exception('Invalid PCRE was accepted'); }
    catch (RuntimeException $exception) { if (strpos($exception->getMessage(), 'SS-CFG-') !== 0) { throw $exception; } }
    $presence = IssabelSettings::validate(['general' => ['voice_presence_contexts' => 'ext-local,from-internal']], $cfg);
    if ($presence['general']['voice_presence_contexts'] !== 'ext-local,from-internal') { throw new Exception('Valid presence contexts must be accepted'); }
    foreach (['', 'ext local', 'a,b,c,d,e,f,g,h,i'] as $invalid) {
        try { IssabelSettings::validate(['general' => ['voice_presence_contexts' => $invalid]], $cfg); throw new Exception('Invalid presence contexts were accepted'); }
        catch (RuntimeException $exception) { if (strpos($exception->getMessage(), 'SS-CFG-') !== 0) { throw $exception; } }
    }
    $directory = sys_get_temp_dir() . '/sj-uuid-' . bin2hex(random_bytes(4));
    mkdir($directory);
    try {
        $uuid = IssabelSettings::hostUuid($directory);
        if (!preg_match('/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/', $uuid)
            || IssabelSettings::hostUuid($directory) !== $uuid) {
            throw new Exception('Host UUID must be a stable lowercase UUIDv4');
        }
    } finally { @unlink($directory . '/host_uuid'); @rmdir($directory); }
    $adapter = new Engine\Host\Issabel(['extensions' => [['101', 'Test']]]);
    if ($adapter->extensions()[0][0] !== '101') { throw new Exception('Extension mapping changed'); }
    try { $adapter->cdr(); throw new Exception('Missing credentials accepted'); }
    catch (RuntimeException $exception) { if (strpos($exception->getMessage(), 'SS-CDR-1003') !== 0) { throw $exception; } }
} finally { unlink($file); }
echo "Issabel settings and adapter tests passed\n";
