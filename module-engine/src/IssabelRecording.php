<?php
namespace Engine;

class IssabelRecording
{
    public static function process(array $args, array $cfg, array $host): int
    {
        $directory = realpath((string) ($args[1] ?? ''));
        $root = realpath($host['monitor_dir'] ?? '');
        $name = (string) ($args[2] ?? '');
        if ($directory === false || $root === false || strpos($directory . '/', $root . '/') !== 0
            || !preg_match('/^[0-9A-Za-z*#+_.-]+$/', $name) || strpos($name, '..') !== false) {
            throw new \RuntimeException('SS-HOOK-1002');
        }
        $sourceName = self::sourceName($directory, $name, (string) ($args[3] ?? ''));
        if ($sourceName === null) {
            throw new \RuntimeException('SS-HOOK-1011');
        }
        // Keep the real basename for legacy recordings when it is safe for the uploader.
        if (preg_match('/^[0-9A-Za-z*#+_.-]+$/D', $sourceName) && strpos($sourceName, '..') === false) {
            $name = $sourceName;
        }
        $args[2] = $name;
        $sources = self::recordingSources($directory, $sourceName);
        // Do not copy a recording still opened by another MixMonitor leg after a transfer.
        exec('lsof -t -- ' . escapeshellarg($sources['']) . ' 2>/dev/null', $open, $status);
        if ($status === 0) { return 1; }
        if ($status === 127) {
            throw new \RuntimeException('SS-DEP-1002: Install lsof on the Issabel host and retry.');
        }
        if ($status !== 1) { throw new \RuntimeException('SS-HOOK-1011'); }
        $work = rtrim($cfg['watcher']['watch_dir'], '/') . '/' . hash('sha256', $directory . '/' . $sourceName);
        if (!is_dir($work) && !mkdir($work, 0750, true) && !is_dir($work)) { throw new \RuntimeException('SS-SYS-1007'); }
        $lock = fopen($work . '/recording.lock', 'c');
        if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) { return 0; }
        try {
            if (is_file($work . '/prepared')) { return 0; }
            foreach ($sources as $prefix => $source) {
                self::copyRecording($source, $work . '/' . $prefix . $name . '.wav');
            }
            $args[1] = $work . '/';
            try {
                $rows = CdrSource::connect()->recordingRows((string) ($args[3] ?? ''));
                $row = $rows[0] ?? [];
                $known = [];
                foreach ((array) ($host['extensions'] ?? []) as $extension) { $known[(string) ($extension[0] ?? $extension['extension'] ?? '')] = true; }
                $src = (string) ($row['src'] ?? ''); $dst = (string) ($row['dst'] ?? '');
                $context = (string) ($row['dcontext'] ?? '');
                if ($context !== '') {
                    // The CDR context is authoritative (ext-did/from-trunk is inbound,
                    // from-internal is internal or outbound); the filename is the fallback.
                    $args[9] = $context;
                } elseif (!isset($args[9]) || $args[9] === '') {
                    if ($src !== '' && isset($known[$src])) { $args[9] = isset($known[$dst]) ? 'internal' : 'outbound'; }
                    elseif ($dst !== '' && isset($known[$dst])) { $args[9] = 'inbound'; }
                }
                if (preg_match('/^[0-9A-Za-z*#+_.-]+$/', $src)) { $args[4] = $src; }
                if (RecordingDirection::resolve((string) ($args[9] ?? ''), $name) !== 'inbound'
                    && preg_match('/^[0-9A-Za-z*#+_.-]+$/', $dst)) { $args[5] = $dst; }
            } catch (\Throwable $exception) {
                // Missing or late CDR does not discard the original or block audio delivery.
            }
            // Keep all nine positional arguments: mix-stereo reads $argv[9] and a
            // shorter list would silently shift or drop the context.
            $arguments = [PHP_BINARY, __DIR__ . '/../bin/mix-stereo.php'];
            for ($index = 1; $index <= 9; $index++) {
                $arguments[] = isset($args[$index]) ? (string) $args[$index] : '';
            }
            $command = implode(' ', array_map('escapeshellarg', $arguments));
            passthru($command, $exit);
            // A sidecar or tracked state proves that recovery can finish a failed first attempt.
            $stereo = $work . '/stereo_' . $name . '.wav';
            if ($exit === 0 || is_file($stereo) || StateStore::statusOf($cfg, $stereo) !== null) {
                IssabelSettings::atomic($work . '/prepared', gmdate('c'));
                foreach (['recv_', 'trans_'] as $prefix) {
                    if (isset($sources[$prefix])) {
                        @unlink($sources[$prefix]);
                    }
                }
            }
            return $exit;
        } finally { flock($lock, LOCK_UN); fclose($lock); }
    }

    private static function filterFilename(string $name): string
    {
        return (string) preg_replace('/[^0-9A-Za-z*#+_.-]/', '', $name);
    }

    private static function sourceName(string $directory, string $name, string $uniqueId): ?string
    {
        $path = $directory . '/' . $name . '.wav';
        if (is_file($path) && !is_link($path)) {
            return $name;
        }
        if (!preg_match('/^[0-9]+\.[0-9]+$/D', $uniqueId)) {
            return null;
        }
        $matches = [];
        foreach (glob($directory . '/*-' . $uniqueId . '.wav') ?: [] as $candidate) {
            $stem = basename($candidate, '.wav');
            if (!is_file($candidate) || is_link($candidate)
                || str_starts_with($stem, 'recv_') || str_starts_with($stem, 'trans_')) {
                continue;
            }
            $filtered = self::filterFilename($stem);
            if (str_replace('-', '', $filtered) === str_replace('-', '', $name)) {
                $matches[] = $stem;
            }
        }
        return count($matches) === 1 ? $matches[0] : null;
    }

    private static function recordingSources(string $directory, string $sourceName): array
    {
        $sources = ['' => $directory . '/' . $sourceName . '.wav'];
        $filtered = self::filterFilename($sourceName);
        foreach (['recv_', 'trans_'] as $prefix) {
            foreach ([$filtered, $sourceName] as $stem) {
                $path = $directory . '/' . $prefix . $stem . '.wav';
                if (is_file($path) && !is_link($path)) {
                    $sources[$prefix] = $path;
                    break;
                }
            }
        }
        return $sources;
    }

    private static function copyRecording(string $source, string $destination): void
    {
        $temporary = $destination . '.' . bin2hex(random_bytes(8)) . '.part';
        try {
            if (!@copy($source, $temporary) || !@chmod($temporary, 0640) || !@rename($temporary, $destination)) {
                throw new \RuntimeException('SS-STG-1001: Check the Issabel recording spool permissions and free space.');
            }
        } finally {
            if (is_file($temporary)) {
                @unlink($temporary);
            }
        }
    }

    private static function recoveryArgs(string $path, string $name): ?array
    {
        if (!preg_match('/^(?:in|out|exten|q|internal)-([0-9A-Za-z*#+_.-]+)-[0-9]{8}-[0-9]{6}-([0-9]+\.[0-9]+)$/D', $name, $matches)) {
            return null;
        }
        // With additional hyphens the caller/destination boundary is ambiguous.
        // Leave both empty and let the existing CDR lookup supply the parties.
        $parties = explode('-', $matches[1]);
        [$dialed, $caller] = count($parties) === 2 ? $parties : ['', ''];
        return ['hook', $path, $name, $matches[2], $caller, $dialed, '', $dialed, ''];
    }

    public static function recover(array $cfg, Logger $log): void
    {
        $host = json_decode((string) @file_get_contents(\Engine\Host\Factory::CONFIG), true);
        if (!is_array($host) || !is_dir($host['monitor_dir'] ?? '')) { return; }
        $iterator = new \RecursiveIteratorIterator(new \RecursiveDirectoryIterator($host['monitor_dir'], \FilesystemIterator::SKIP_DOTS));
        foreach ($iterator as $file) {
            if ($file->getMTime() < ($host['activated_at'] ?? 0)) { continue; }
            if (!$file->isFile() || $file->isLink() || $file->getExtension() !== 'wav' || time() - $file->getMTime() < 60) { continue; }
            $name = $file->getBasename('.wav');
            $args = self::recoveryArgs($file->getPath(), $name);
            if ($args === null) {
                continue;
            }
            ob_start();
            try {
                self::process($args, $cfg, $host);
            } catch (\Throwable $exception) {
                $missingDependency = strpos($exception->getMessage(), 'SS-DEP-1002:') === 0;
                $log->coded(
                    $missingDependency ? 'SS-DEP-1002' : 'SS-HOOK-1011',
                    $missingDependency ? 'Install lsof on the Issabel host and retry.'
                        : 'Recording recovery failed; run the Issabel health checks.'
                );
            } finally {
                ob_end_clean();
            }
        }
    }
}
