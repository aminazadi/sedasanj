<?php
namespace Engine;

class IssabelSettings
{
    public static function defaults(): array
    {
        $cfg = Config::DEFAULTS;
        $cfg['watcher']['watch_dir'] = '/var/spool/asterisk-recording-uploader/recordings';
        $cfg['archive']['format'] = 'wav';
        return $cfg;
    }

    /**
     * Read or create the installation identity used in X-CBI-PBX-Host and the
     * extension-sync payload. It must stay a lowercase hyphenated UUIDv4 because
     * the server binds it as a UUID.
     */
    public static function hostUuid(string $directory, bool $create = true): string
    {
        $path = rtrim($directory, '/') . '/host_uuid';
        $value = is_file($path) ? trim((string) @file_get_contents($path)) : '';
        if (preg_match('/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/D', $value)) {
            return $value;
        }
        if (!$create) {
            return '';
        }
        $bytes = random_bytes(16);
        $bytes[6] = chr((ord($bytes[6]) & 0x0f) | 0x40);
        $bytes[8] = chr((ord($bytes[8]) & 0x3f) | 0x80);
        $uuid = vsprintf('%s%s-%s-%s-%s-%s%s%s', str_split(bin2hex($bytes), 4));
        self::atomic($path, $uuid, 0640);
        return $uuid;
    }

    public static function write(array $cfg, string $path): void
    {
        try {
            $box = SecretBox::load(true);
        } catch (SecretBoxError $exc) {
            throw new \RuntimeException('SS-CFG-1005', 0, $exc);
        }
        $ini = '';
        foreach ($cfg as $section => $values) {
            if (!isset(Config::DEFAULTS[$section]) || !is_array($values)) {
                throw new \RuntimeException('SS-CFG-1003');
            }
            $ini .= '[' . $section . "]\n";
            foreach ($values as $key => $value) {
                if (substr($key, -4) === '_b64') { continue; }
                if (!array_key_exists($key, Config::DEFAULTS[$section]) || !is_scalar($value)) {
                    throw new \RuntimeException('SS-CFG-1003');
                }
                // Seal strings so a copied config.ini does not reveal the API key, the
                // archive password or local paths; the key lives outside this file.
                if (is_string($value)) {
                    if (strlen($value) > 8192 || strpos($value, "\0") !== false) { throw new \RuntimeException('SS-CFG-1003'); }
                    $ini .= $key . '_b64 = "' . $box->seal($value) . "\"\n";
                } else {
                    $ini .= $key . ' = ' . (is_bool($value) ? ($value ? 'true' : 'false') : (string) $value) . "\n";
                }
            }
        }
        self::atomic($path, $ini, 0640);
    }

    public static function atomic(string $path, string $body, int $mode = 0640): void
    {
        $tmp = tempnam(dirname($path), '.sedasanj-');
        if ($tmp === false) { throw new \RuntimeException('SS-SYS-1007'); }
        try {
            if (file_put_contents($tmp, $body, LOCK_EX) === false || !chmod($tmp, $mode) || !rename($tmp, $path)) {
                throw new \RuntimeException('SS-SYS-1007');
            }
        } finally { if (is_file($tmp)) { unlink($tmp); } }
    }

    /** @return array{0:int,1:int} lower and upper bound for an integer setting */
    private static function intBounds(string $section, string $key): array
    {
        $bounds = [
            'general.timeout_seconds' => [1, 3600],
            'general.immediate_retries' => [0, 10],
            'watcher.min_file_age_seconds' => [0, 86400],
            'queue.max_retries' => [0, 10000],
            'queue.retry_base_seconds' => [0, 86400],
            'queue.retry_max_seconds' => [0, 604800],
            'queue.credit_retry_seconds' => [60, 86400],
            'state.sweep_interval_seconds' => [10, 86400],
            'state.stale_processing_seconds' => [60, 86400],
            'state.retention_days' => [0, 3650],
            'missed_calls.poll_interval_seconds' => [10, 3600],
            'voicemail.sweep_interval_seconds' => [10, 86400],
        ];
        return $bounds[$section . '.' . $key] ?? [0, 31536000];
    }

    private static function validPcre(string $pattern): bool
    {
        return @preg_match('#' . str_replace('#', '\\#', $pattern) . '#', '') !== false;
    }

    private static function validHeaders(string $value): bool
    {
        foreach (explode("\n", $value) as $line) {
            $line = trim($line);
            if ($line !== '' && !preg_match('/^[A-Za-z0-9-]+: [^\r\n]+$/', $line)) {
                return false;
            }
        }
        return true;
    }

    public static function validate(array $input, array $previous): array
    {
        $cfg = $previous;
        foreach ($input as $section => $values) {
            if (!isset($cfg[$section]) || !is_array($values)) { throw new \RuntimeException('SS-CFG-1003'); }
            foreach ($values as $key => $value) {
                if (substr($key, -4) === '_b64') { continue; }
                if (!array_key_exists($key, $cfg[$section]) || !is_scalar($value)) { throw new \RuntimeException('SS-CFG-1003'); }
                if (in_array($key, ['api_key', 'archive_password'], true) && $value === '') { continue; }
                $default = Config::DEFAULTS[$section][$key];
                if (is_bool($default)) {
                    if (!in_array($value, [true, false, 0, 1, '0', '1'], true)) { throw new \RuntimeException('SS-CFG-1003'); }
                    $value = $value === true || $value === 1 || $value === '1';
                } elseif (is_int($default)) {
                    if (filter_var($value, FILTER_VALIDATE_INT) === false) { throw new \RuntimeException('SS-CFG-1003'); }
                    list($min, $max) = self::intBounds($section, $key);
                    if ((int) $value < $min || (int) $value > $max) { throw new \RuntimeException('SS-CFG-1003'); }
                    $value = (int) $value;
                } else {
                    if (!is_string($value)) { $value = (string) $value; }
                }
                $cfg[$section][$key] = $value;
            }
        }
        // Multi-line textareas: normalize CRLF so the stored value is stable.
        $cfg['state']['exclude_patterns'] = str_replace("\r\n", "\n", $cfg['state']['exclude_patterns']);
        $cfg['upload']['extra_headers'] = str_replace("\r\n", "\n", $cfg['upload']['extra_headers']);
        if (!filter_var($cfg['general']['endpoint'], FILTER_VALIDATE_URL)
            || parse_url($cfg['general']['endpoint'], PHP_URL_SCHEME) !== 'https'
            || parse_url($cfg['general']['endpoint'], PHP_URL_USER) !== null
            || substr($cfg['general']['endpoint'], -strlen('/v1/ingest/calls')) !== '/v1/ingest/calls') { throw new \RuntimeException('SS-CFG-1004'); }
        if (!is_string($cfg['general']['voice_presence_contexts'])) { throw new \RuntimeException('SS-CFG-1003'); }
        try { $cfg['general']['voice_presence_contexts'] = AmiPresence::normalizeContexts($cfg['general']['voice_presence_contexts']); }
        catch (\RuntimeException $exception) { throw new \RuntimeException('SS-CFG-1003', 0, $exception); }
        if (!in_array($cfg['upload']['format'], ['wav', 'gzip', 'zip'], true)
            // Only the formats Staging::transcodeArchive() can actually produce:
            // accepting mp3/ogg/opus wrote a config that failed at upload time.
            || !in_array($cfg['archive']['format'], ['wav', 'gsm'], true)
            || !in_array($cfg['logging']['log_level'], ['DEBUG', 'INFO', 'WARNING', 'ERROR'], true)
            || !in_array($cfg['post_upload']['on_success'], ['move', 'delete', 'keep'], true)
            || $cfg['watcher']['watch_dir'] !== self::defaults()['watcher']['watch_dir']
            || $cfg['missed_calls']['poll_interval_seconds'] < 10
            || $cfg['general']['timeout_seconds'] < 1) { throw new \RuntimeException('SS-CFG-1003'); }
        foreach ($cfg as $section => $values) {
            foreach ($values as $key => $value) {
                if (substr($key, -4) === '_b64' || !is_string($value)) { continue; }
                $multiline = ($section === 'state' && $key === 'exclude_patterns')
                    || ($section === 'upload' && $key === 'extra_headers');
                if (strpos($value, "\0") !== false || (!$multiline && preg_match('/[\r\n]/', $value))) { throw new \RuntimeException('SS-CFG-1003'); }
                if (preg_match('/(_dir|_file)$/', $key) && ($value === '' || $value[0] !== '/' || preg_match('~(^|/)\.\.(/|$)~', $value))) { throw new \RuntimeException('SS-CFG-1003'); }
            }
        }
        foreach (preg_split('/\R/', $cfg['state']['exclude_patterns']) ?: [] as $pattern) {
            if ($pattern !== '' && !self::validPcre($pattern)) { throw new \RuntimeException('SS-CFG-1003'); }
        }
        if (!self::validHeaders($cfg['upload']['extra_headers']) || !self::validPcre($cfg['watcher']['filename_pattern'])) { throw new \RuntimeException('SS-CFG-1003'); }
        return $cfg;
    }
}
