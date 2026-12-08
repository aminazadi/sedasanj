<?php
/**
 * Sweeper.php - reconciles Asterisk's recording tree against the state
 * store. Ported from sweeper.py. Only ever looks for merged stereo
 * recordings (stereo_<n>.wav) still sitting in the recording tree - once
 * a call has been staged, its stereo_ file is deleted and the recording
 * lives on only as the staged copy in the pending folder plus the mono
 * archive file. The sweeper never touches archive files.
 */

namespace Engine;

class Sweeper
{
    const STEREO_PREFIX = 'stereo_';
    /** Give up on a recording that cannot be staged after this many sweeps. */
    const MAX_RECOVERY_ATTEMPTS = 8;

    private static function compileExcludes(array $cfg): array
    {
        $patterns = [];
        foreach (preg_split('/\R/', $cfg['state']['exclude_patterns'] ?? '') as $line) {
            $line = trim($line);
            if ($line !== '') {
                $patterns[] = self::toPcre($line);
            }
        }
        return $patterns;
    }

    /** Python re patterns are bare; wrap as a PCRE delimiter for preg_match. */
    private static function toPcre(string $pattern): string
    {
        return '#' . str_replace('#', '\#', $pattern) . '#';
    }

    private static function iterCandidateFiles(array $cfg): \Generator
    {
        $watchDir = $cfg['watcher']['watch_dir'];
        if (!is_dir($watchDir)) {
            return;
        }
        if (!empty($cfg['state']['recursive_scan'])) {
            $it = new \RecursiveIteratorIterator(
                new \RecursiveDirectoryIterator($watchDir, \FilesystemIterator::SKIP_DOTS)
            );
            foreach ($it as $file) {
                if ($file->isFile()) {
                    yield $file->getPathname();
                }
            }
        } else {
            foreach (scandir($watchDir) ?: [] as $name) {
                $full = "{$watchDir}/{$name}";
                if (is_file($full)) {
                    yield $full;
                }
            }
        }
    }

    private static function extractMetadata(string $filepath, string $pattern, array $cached = []): array
    {
        $present = static function ($value) {
            return $value !== null && $value !== '';
        };
        $metadata = array_filter($cached, $present);
        $sidecar = $filepath . '.metadata.json';
        if (is_file($sidecar)) {
            $decoded = json_decode((string) @file_get_contents($sidecar), true);
            if (is_array($decoded)) {
                $metadata += array_filter($decoded, $present);
            }
        }
        $filename = basename($filepath);
        if (preg_match('/^stereo_exten-.+-\d{8}-\d{6}-(([1-9]\d*)\.\d+)\.wav$/iD', $filename, $match) === 1) {
            $metadata += [
                'source_filename' => $filename,
                'direction' => 'internal',
                'uniqueid' => $match[1],
            ];
            if (empty($metadata['started_at']) && empty($metadata['start_time']) && empty($metadata['start'])) {
                $metadata['started_at'] = gmdate(DATE_ATOM, (int) $match[2]);
            }
            if (!isset($metadata['ended_at']) && !isset($metadata['end_time']) && !isset($metadata['end'])
                && !isset($metadata['duration_seconds']) && !isset($metadata['duration'])) {
                try {
                    $duration = Audio\Wav::read($filepath)->durationSeconds();
                    if ($duration > 0) {
                        $metadata['duration_seconds'] = $duration;
                    }
                } catch (Audio\WavError $exc) {
                    // An unreadable recording follows the existing recovery backoff.
                }
            }
            return $metadata;
        }
        $pcre = self::toPcre($pattern);
        if (preg_match($pcre, $filename, $m)) {
            $meta = array_filter($m, fn($k) => is_string($k), ARRAY_FILTER_USE_KEY);
            $meta['source_filename'] = $filename;
            return $metadata + $meta;
        }
        return $metadata + ['source_filename' => $filename];
    }

    private static function jobFileExists(array $cfg, ?string $jobId, QueueInterface $queue): bool
    {
        if (!$jobId) {
            return false;
        }
        return $queue->get($jobId) !== null;
    }

    private static function needsAction(array $cfg, ?array $entry, QueueInterface $queue): bool
    {
        if ($entry === null) {
            return true;
        }
        $status = $entry['status'] ?? null;
        if ($status === 'ignored' || $status === 'uploaded' || $status === 'dead_letter') {
            return false;
        }
        if ($status === 'spooled') {
            return !self::jobFileExists($cfg, $entry['job_id'] ?? null, $queue);
        }
        if (in_array($status, ['uploading', 'discovered'], true)) {
            $age = microtime(true) - ($entry['last_updated_epoch'] ?? 0);
            return $age > $cfg['state']['stale_processing_seconds'];
        }
        // A permanently unreadable recording used to be re-staged and re-archived on
        // every sweep (CPU and disk churn forever). Honour the backoff that
        // retainFailure() records and stop at dead_letter.
        $retryAt = (float) ($entry['retry_after_epoch'] ?? 0);
        if ($retryAt > 0 && microtime(true) < $retryAt) {
            return false;
        }
        // "failed" (and "dead_letter", the pre-merge legacy name): a
        // stereo_ file still in the recording tree means staging/
        // archiving failed, so it's retried.
        return true;
    }

    /** Backoff between recovery attempts: 1m, 2m, 4m ... capped at six hours. */
    private static function recoveryBackoffSeconds(int $attempts): int
    {
        return (int) min(21600, 60 * (2 ** max(0, $attempts - 1)));
    }

    /**
     * Records a failed recovery with an attempt counter and a backoff, and gives up
     * (dead_letter) after MAX_RECOVERY_ATTEMPTS instead of retrying on every sweep.
     */
    private static function retainFailure(array $cfg, string $filepath, ?array $entry, string $status, string $error, array $extra = []): void
    {
        $attempts = (int) ($entry['sweeper_attempts'] ?? 0) + 1;
        $fields = $extra + [
            'source' => 'sweeper',
            'last_error' => $error,
            'sweeper_attempts' => $attempts,
        ];
        if ($attempts >= self::MAX_RECOVERY_ATTEMPTS) {
            $status = 'dead_letter';
            $fields['last_error'] = $error . ' (gave up after ' . $attempts . ' recovery attempts)';
        } else {
            $fields['retry_after_epoch'] = microtime(true) + self::recoveryBackoffSeconds($attempts);
        }
        StateStore::record($cfg, $filepath, $status, $fields);
    }

    private static function attemptRecovery(array $cfg, string $filepath, ?array $entry, Logger $log): string
    {
        $metaPattern = $cfg['watcher']['filename_pattern'];
        $metadata = self::extractMetadata($filepath, $metaPattern, $entry['metadata'] ?? []);
        $metadata['_sidecar_path'] = $filepath . '.metadata.json';

        $mappedMetadata = IngestMapper::toIngestForm($metadata);
        foreach (Config::REQUIRED_INGEST_FIELDS as $requiredField) {
            if (empty($mappedMetadata[$requiredField])) {
                $log->coded('SS-UPL-1004', 'Recording retained; check its metadata sidecar and CDR, then retry recovery.');
                self::retainFailure($cfg, $filepath, $entry, 'orphaned', 'metadata sidecar is missing or incomplete', ['metadata' => $metadata]);
                return 'failed';
            }
        }

        StateStore::record($cfg, $filepath, 'uploading', ['metadata' => $metadata, 'source' => 'sweeper']);

        try {
            [$stagedPath, $archivePath] = Staging::prepareRecording($cfg, $filepath, $log->asClosure('DEBUG'));
        } catch (\Throwable $exc) {
            $log->error("Sweeper: could not stage/archive {$filepath}: {$exc->getMessage()}");
            self::retainFailure($cfg, $filepath, $entry, 'failed', "prepare_recording failed: {$exc->getMessage()}");
            return 'failed';
        }

        $metadata['_state_key'] = $filepath;
        [$outcome, $jobId, $error] = Pipeline::deliverStaged($cfg, $stagedPath, $archivePath, $metadata, true, $log);

        if ($outcome === 'uploaded') {
            $log->info("Sweeper: recovered {$filepath} by uploading it directly");
            StateStore::record($cfg, $filepath, 'uploaded', ['source' => 'sweeper']);
        } elseif ($outcome === 'spooled') {
            $log->warning("Sweeper: recovered {$filepath} by spooling for retry");
            StateStore::record($cfg, $filepath, 'spooled', [
                'source' => 'sweeper', 'job_id' => $jobId, 'last_error' => $error,
            ]);
        } else {
            $log->error("Sweeper: upload of {$filepath} failed for good: {$error}");
            self::retainFailure($cfg, $filepath, $entry, 'failed', $error);
        }
        return $outcome;
    }

    public static function sweepOnce(array $cfg, Logger $log, bool $dryRun = false): array
    {
        if (!$dryRun && is_file(\Engine\Host\Factory::CONFIG)) {
            IssabelRecording::recover($cfg, $log);
        }
        $excludes = self::compileExcludes($cfg);
        $minAge = $cfg['watcher']['min_file_age_seconds'];
        $now = time();
        $store = StateStore::create($cfg);
        $queue = Queue::create($cfg);

        $summary = [
            'ok' => 0, 'ignored' => 0, 'recovered_uploaded' => 0, 'recovered_spooled' => 0,
            'recovered_failed' => 0, 'too_fresh' => 0, 'problems' => [],
        ];

        foreach (self::iterCandidateFiles($cfg) as $filepath) {
            $name = basename($filepath);
            $mtime = @filemtime($filepath);
            if ($mtime === false) {
                continue;
            }
            if ($now - $mtime < $minAge) {
                $summary['too_fresh']++;
                continue;
            }

            // In-progress files of the hook (stereo merge, atomic writes) are never candidates.
            if (preg_match('/\.(part|tmp)(\.\d+)?$/', $name)) {
                continue;
            }

            $excluded = false;
            foreach ($excludes as $pattern) {
                if (@preg_match($pattern, $name) === 1) {
                    $excluded = true;
                    break;
                }
            }
            if ($excluded) {
                if (!$dryRun) {
                    // Reuse the open store and skip files already marked: this loop runs over every
                    // file of the tree on every sweep, and opening a database per file was the cost.
                    $known = $store->get($filepath);
                    if (($known['status'] ?? '') !== 'ignored') {
                        $store->upsert($filepath, ['status' => 'ignored', 'source' => 'sweeper']);
                    }
                }
                $summary['ignored']++;
                continue;
            }

            if (!str_starts_with($name, self::STEREO_PREFIX) || strtolower(pathinfo($name, PATHINFO_EXTENSION)) !== 'wav') {
                continue;
            }

            $entry = $store->get($filepath);
            $actionNeeded = self::needsAction($cfg, $entry, $queue);

            if (!$actionNeeded) {
                $summary['ok']++;
                continue;
            }

            if ($dryRun) {
                $summary['problems'][] = ['file' => $filepath, 'status' => $entry['status'] ?? 'untracked'];
                continue;
            }

            $outcome = self::attemptRecovery($cfg, $filepath, $entry, $log);
            $summary["recovered_{$outcome}"]++;
        }

        if (!$dryRun) {
            $store->setLastSweep((float) $now);
            $removed = $store->pruneOkOlderThan($cfg['state']['retention_days'] * 86400);
            if ($removed) {
                $log->info("Sweeper: pruned {$removed} old resolved state entries");
            }
            $uploadedDir = $cfg['post_upload']['move_dir'] ?? '';
            if (($cfg['post_upload']['on_success'] ?? '') === 'move' && $uploadedDir !== '' && is_dir($uploadedDir)) {
                $cutoff = $now - ((int) $cfg['state']['retention_days'] * 86400);
                $deleted = 0;
                foreach (new \DirectoryIterator($uploadedDir) as $file) {
                    // Only delete files this module moved here (staged names carry
                    // a 16-hex prefix). An admin who points move_dir at an existing
                    // archive must not lose recordings the module never created.
                    if (!$file->isFile() || !preg_match('/^[0-9a-f]{16}-/', $file->getFilename())) {
                        continue;
                    }
                    if ($file->getMTime() < $cutoff && @unlink($file->getPathname())) {
                        $deleted++;
                    }
                }
                if ($deleted) {
                    $log->info("Sweeper: deleted {$deleted} expired uploaded files");
                }
            }
        }

        return $summary;
    }
}
