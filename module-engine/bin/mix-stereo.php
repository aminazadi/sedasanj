#!/usr/bin/env php
<?php
/**
 * bin/mix-stereo.php - MIXMON_POST post-processing hook, replacing
 * scripts/mix-stereo.sh. Same positional-argument contract as the bash
 * version (see dialplan/globals-custom-mixmon.conf):
 *
 *   $1  recording directory (with trailing slash)
 *   $2  ${CALLFILENAME}
 *   $3  Asterisk ${UNIQUEID}     (epoch.sequence)
 *   $4  ${CALLERID(num)}
 *   $5  ${CDR(dnid)}
 *   $6  ${CDR(duration)}         usually EMPTY here - see note below.
 *   $7  ${CDR(dst)}              fallback destination.
 *   $8  ${FROM_DID}              preferred inbound DID.
 *
 * Steps:
 *   1. Merge MixMonitor's per-leg recv_/trans_ files into one stereo WAV
 *      (stereo_<name>.wav) in-process via Engine\Audio\Wav::mergeStereo()
 *      (replaces `sox -M`), then delete the legs and the raw file.
 *   2. Read the merged file's own duration directly from its data chunk
 *      (replaces `soxi -D` / `ffprobe`) - this is exact, and doesn't
 *      depend on ${CDR(duration)}, which is not yet finalized at hangup
 *      and is usually empty when this script runs.
 *   3. Hand off to uploader.php (same process model as before: this
 *      script does the audio work, uploader.php does staging/upload).
 */

require __DIR__ . '/../autoload.php';

use Engine\Audio\Wav;
use Engine\Audio\WavError;
use Engine\AnsweredExtension;

/**
 * Logs a coded message to the module log (when the config can be loaded) and always to STDERR,
 * which is the only channel that reaches Asterisk's console. Never throws.
 */
function mixstereo_number(string $value): bool
{
    // Dialplan labels such as "recordcheck" or "ivr2" are not destinations, even when
    // they contain a digit; a number is made only of digits and dialing symbols.
    return preg_match('/^[0-9*#+]+$/', $value) === 1
        && preg_match('/[0-9]/', $value) === 1;
}

function mixstereo_say(string $code, string $message, array $ctx = []): void
{
    fwrite(STDERR, "mix-stereo.php: {$message} [{$code}]\n");
    try {
        static $log = false;
        if ($log === false) {
            $log = new Engine\Logger(Engine\Config::load(getenv('ARU_CONFIG') ?: null), 'aru.hook');
        }
        $log->coded($code, $message, $ctx);
    } catch (\Throwable $exc) {
        // no readable config yet: STDERR above is all we have
    }
}

function mixstereo_main(array $argv): int
{
    // Long calls are merged in memory (two legs + the interleaved result).
    @ini_set('memory_limit', '768M');
    $dir = $argv[1] ?? '';
    $name = $argv[2] ?? '';
    $uniqueId = $argv[3] ?? '';
    $caller = $argv[4] ?? '';
    $dialed = $argv[5] ?? '';
    $cdrDuration = $argv[6] ?? '';
    $cdrDestination = $argv[7] ?? '';
    $fromDid = $argv[8] ?? '';
    // Defence in depth behind the dialplan FILTER(): shell metacharacters are
    // rejected outright, while benign punctuation in the metadata arguments
    // (a SIP-URI caller ID such as sip:100@host) is scrubbed instead of
    // aborting the hook, which used to cost the recording: no stereo file was
    // merged and the sweeper ignored the per-leg files forever.
    $scrub = static function (string $value): string {
        return (string) preg_replace('/[^0-9A-Za-z*#+_.\-]/', '', $value);
    };
    // Shell metacharacters are still a hard reject (defence in depth behind the
    // dialplan FILTER()); everything else is scrubbed so a SIP-URI caller ID
    // does not cost the recording.
    $dangerous = '/[\$`;|&<>()\\\\\'"\x00-\x20]/';
    foreach (['name' => $name, 'caller' => $caller, 'dialed' => $dialed, 'dst' => $cdrDestination, 'did' => $fromDid] as $label => $value) {
        if (preg_match($dangerous, $value) === 1) {
            mixstereo_say('SS-HOOK-1002', "rejected unsafe {$label} argument");
            return 1;
        }
    }
    if (strpos($name, '..') !== false) {
        mixstereo_say('SS-HOOK-1002', 'rejected unsafe name argument');
        return 1;
    }
    $name = $scrub($name);
    $caller = $scrub($caller);
    $dialed = $scrub($dialed);
    $cdrDestination = $scrub($cdrDestination);
    $fromDid = $scrub($fromDid);
    if (!preg_match('#^/[A-Za-z0-9/_.\-]+/$#', $dir) || strpos($dir, '..') !== false
        || ($uniqueId !== '' && !preg_match('/^\d+(\.\d+)?$/', $uniqueId))
        || ($cdrDuration !== '' && !preg_match('/^[0-9.]+$/', $cdrDuration))) {
        mixstereo_say('SS-HOOK-1002', 'rejected unsafe directory, uniqueid or duration argument');
        return 1;
    }
    // FreePBX names extension-to-extension recordings with the "exten-" prefix.
    $direction = str_starts_with($name, 'in-') ? 'inbound'
        : (str_starts_with($name, 'out-') ? 'outbound'
        : (strncmp($name, 'exten-', 6) === 0 ? 'internal' : ''));

    if ($dir === '' || $name === '') {
        mixstereo_say('SS-HOOK-1001', 'missing required arguments (recording dir, CALLFILENAME)');
        return 1;
    }

    $resolveFile = static function (string $expected) use ($dir, $uniqueId, $scrub): string {
        if (is_file($dir . $expected)) {
            return $dir . $expected;
        }
        // Asterisk used the raw CALLFILENAME while the hook only receives the
        // FILTER()ed value, so compare the scrubbed forms of both paths.
        $normalized = $scrub($expected);
        foreach (glob($dir . '*.wav') ?: [] as $candidate) {
            if ($scrub(basename($candidate)) === $normalized) {
                return $candidate;
            }
        }
        // Last resort: a recording always carries the channel uniqueid.
        if ($uniqueId !== '') {
            $prefix = strncmp($expected, 'recv_', 5) === 0 ? 'recv_'
                : (strncmp($expected, 'trans_', 6) === 0 ? 'trans_' : '');
            foreach (glob($dir . $prefix . '*-' . $uniqueId . '.wav') ?: [] as $candidate) {
                // The base file must not borrow one of the per-leg files.
                if ($prefix === '') {
                    $base = basename($candidate);
                    if (strncmp($base, 'recv_', 5) === 0 || strncmp($base, 'trans_', 6) === 0) {
                        continue;
                    }
                }
                return $candidate;
            }
        }
        return $dir . $expected;
    };
    $base = $resolveFile("{$name}.wav");
    // Some Asterisk/FreePBX paths normalize punctuation in the MixMonitor
    // post-record arguments differently from the filenames already created.
    // Resolve only exact normalized basenames, never a loose prefix match.
    $in = $resolveFile("recv_{$name}.wav");
    $out = $resolveFile("trans_{$name}.wav");
    // Recover punctuation from the actual recording before deriving direction/metadata.
    if (is_file($in)) {
        $name = substr(pathinfo($in, PATHINFO_FILENAME), strlen('recv_'));
    } elseif (is_file($base)) {
        $name = pathinfo($base, PATHINFO_FILENAME);
    }
    // FreePBX names extension-to-extension recordings with the "exten-" prefix.
    $direction = str_starts_with($name, 'in-') ? 'inbound'
        : (str_starts_with($name, 'out-') ? 'outbound'
        : (strncmp($name, 'exten-', 6) === 0 ? 'internal' : ''));
    // $9: direction code from the dialplan (optional for older globals blocks):
    // CDR(dcontext) filtered to i/o/x, or a full direction name. A call recorded on the
    // FROM-EXTEN channel ("from-internal-1002-...") has an "in-" prefix and would be
    // classified inbound although it is internal; the CDR fallback at upload time needs
    // the real direction, so an explicit one wins over the filename.
    $directionCodes = ['i' => 'inbound', 'o' => 'outbound', 'x' => 'internal'];
    $explicitDirection = $directionCodes[$argv[9] ?? ''] ?? ($argv[9] ?? '');
    if (in_array($explicitDirection, ['inbound', 'outbound', 'internal'], true)) { $direction = $explicitDirection; }

    // MIXMON_POST often yields a dialplan label (for example FreePBX's
    // callrecording "recordcheck" context) instead of a destination number.
    // Keep labels for diagnosis, never send them as src/dst.
    $dialedNumber = '';
    $dialedLabel = '';
    foreach ([$dialed, $cdrDestination] as $candidate) {
        if ($candidate === '') {
            continue;
        }
        if (mixstereo_number($candidate)) {
            $dialedNumber = $dialedNumber === '' ? $candidate : $dialedNumber;
        } elseif ($dialedLabel === '') {
            $dialedLabel = $candidate;
        }
    }
    $fromDidNumber = mixstereo_number($fromDid) ? $fromDid : '';
    $callerNumber = mixstereo_number($caller) ? $caller : '';
    $callerLabel = ($caller !== '' && $callerNumber === '') ? $caller : '';
    $pbxEvidence = '';
    if ($dialedNumber === '' && $direction === 'inbound' && $fromDidNumber !== '') {
        // The DID is the only trustworthy destination left; the CDR resolver at
        // upload time still prefers the answered extension when it becomes available.
        $dialedNumber = $fromDidNumber;
        $pbxEvidence = 'direct';
    }
    $destination = "{$dir}stereo_{$name}.wav";

    // The merged file is built as <name>.part and renamed into place only after the metadata
    // sidecar exists, so the sweeper never sees a half-written or metadata-less stereo file.
    $part = $destination . '.part';
    $mergedFrom = 'stereo';
    $trace = ['uniqueid' => $uniqueId, 'file' => basename($destination)];
    try {
        // Wav::read() loads each leg and copies its data chunk, and the merge
        // builds the interleaved result: past roughly 128 MiB of legs the 768M
        // limit is reached and the hook dies with an uncatchable fatal, losing
        // the call. Fall through to the mono mix below instead.
        $maxMergeBytes = (int) (getenv('SEDA_SANJ_MAX_MERGE_BYTES') ?: 134217728);
        $legBytes = (int) @filesize($in) + (int) @filesize($out);
        if ($maxMergeBytes > 0 && $legBytes > $maxMergeBytes) {
            throw new RuntimeException(sprintf(
                'legs are %d bytes, over the %d byte in-memory merge limit',
                $legBytes,
                $maxMergeBytes
            ));
        }
        $left = Wav::read($in);
        $right = Wav::read($out);
        // Streams to disk: memory stays near the size of the two legs even for very long calls.
        Wav::mergeStereoToFile($left, $right, $part);
        unset($left, $right);
    } catch (\Throwable $exc) {
        @unlink($part);
        mixstereo_say('SS-HOOK-1003', "could not merge legs ({$exc->getMessage()})", $trace);
        // Preserve delivery when a leg is unavailable or invalid by using MixMonitor's
        // mono mix. The base filename is resolved with the same exact normalization
        // rules as the channel legs above.
        if (is_file($base) && filesize($base) > 44 && @copy($base, $part)) {
            $mergedFrom = 'mono';
            mixstereo_say('SS-HOOK-1003', 'delivering the mono mix instead of the stereo merge', $trace);
        } else {
            return 1;
        }
    }

    if ($mergedFrom === 'stereo') {
        @unlink($in);
        @unlink($out);
    }
    @unlink($base);

    // Duration: read directly from the merged file (exact); CDR duration
    // is the last-resort fallback, same rationale as the old bash script.
    $durationFile = null;
    if (is_file($part)) {
        try {
            $durationFile = Wav::read($part)->durationSeconds();
        } catch (WavError $exc) {
            // fall through to CDR fallback below
        }
    }
    if ($durationFile === null && $cdrDuration !== '') {
        $durationFile = $cdrDuration;
    }

    // started_at = UNIQUEID's epoch component (Asterisk channel creation
    // time, which is what the ingest API treats as call start).
    $startIso = null;
    $startEpochStr = strtok($uniqueId, '.');
    if ($startEpochStr !== false && ctype_digit($startEpochStr) && (int) $startEpochStr > 0) {
        $startIso = gmdate('Y-m-d\TH:i:s\Z', (int) $startEpochStr);
    }
    // Last-resort fallback for started_at: the stereo file's own mtime.
    if ($startIso === null && is_file($part)) {
        $mtime = filemtime($part);
        if ($mtime !== false) {
            $startIso = gmdate('Y-m-d\TH:i:s\Z', $mtime);
        }
    }

    // ended_at is a required ingest field. Deriving it here keeps a recording
    // whose WAV header is unreadable and whose CDR(duration) is still empty
    // (normal at MIXMON_POST time) from being rejected with a 422 and moved to
    // failed/, which used to lose the call permanently.
    $endedIso = null;
    if ($startIso !== null) {
        $startEpoch = strtotime($startIso);
        if ($startEpoch !== false) {
            $durationSeconds = is_numeric($durationFile) ? max(0.0, (float) $durationFile) : 0.0;
            $endedIso = gmdate('Y-m-d\TH:i:s\Z', $startEpoch + (int) round($durationSeconds));
        }
    }

    $args = ['--file', $destination];
    if ($uniqueId !== '') {
        $args = array_merge($args, ['--uniqueid', $uniqueId]);
    }
    if ($callerNumber !== '') {
        $args = array_merge($args, ['--src', $callerNumber]);
    }
    if ($dialedNumber !== '') {
        $args = array_merge($args, ['--dst', $dialedNumber]);
    }
    foreach (['from_did' => $fromDidNumber, 'dst_label' => $dialedLabel, 'src_label' => $callerLabel] as $key => $value) {
        if ($value !== '') {
            $args = array_merge($args, ['--extra', "{$key}={$value}"]);
        }
    }
    if ($pbxEvidence !== '') {
        $args = array_merge($args, ['--extra', "pbx_evidence={$pbxEvidence}"]);
    }
    if ($startIso !== null) {
        $args = array_merge($args, ['--start', $startIso]);
    }
    if ($durationFile !== null && $durationFile !== '') {
        $args = array_merge($args, ['--duration', (string) $durationFile]);
    }
    if ($direction !== '') {
        $args = array_merge($args, ['--direction', $direction]);
    }

    $metadata = array_filter([
        'uniqueid' => $uniqueId,
        'src' => $callerNumber,
        'dst' => $dialedNumber,
        'from_did' => $fromDidNumber,
        'src_label' => $callerLabel,
        'dst_label' => $dialedLabel,
        'pbx_evidence' => $pbxEvidence,
        'start_time' => $startIso,
        'ended_at' => $endedIso,
        'duration_seconds' => $durationFile,
        'direction' => $direction,
        'source_filename' => basename($destination),
        'channels' => $mergedFrom === 'mono' ? 'mono' : '',
    ], function ($value) {
        return $value !== null && $value !== '';
    });
    $sidecar = $destination . '.metadata.json';
    $temporarySidecar = $sidecar . '.tmp.' . getmypid();
    $encoded = json_encode($metadata, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    if ($encoded === false || file_put_contents($temporarySidecar, $encoded, LOCK_EX) === false || !@rename($temporarySidecar, $sidecar)) {
        @unlink($temporarySidecar);
        @unlink($part);
        mixstereo_say('SS-HOOK-1004', "could not atomically create metadata sidecar {$sidecar}", $trace);
        return 1;
    }

    if ($direction === 'inbound' && $uniqueId !== '') {
        for ($attempt = 0; $attempt < 8; $attempt++) {
            $agentExtension = AnsweredExtension::lookup($uniqueId);
            if ($agentExtension !== null) {
                $metadata['agent_extension'] = $agentExtension;
                $updated = json_encode($metadata, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
                if ($updated !== false && file_put_contents($temporarySidecar, $updated, LOCK_EX) !== false
                    && @rename($temporarySidecar, $sidecar)) {
                    $args = array_merge($args, ['--agent-extension', $agentExtension]);
                } else {
                    @unlink($temporarySidecar);
                }
                break;
            }
            if ($attempt < 7) {
                sleep(1);
            }
        }
    }

    if (!@rename($part, $destination)) {
        mixstereo_say('SS-HOOK-1004', "could not move {$part} into place", $trace);
        return 1;
    }

    $php = PHP_BINARY ?: 'php';
    $uploaderScript = __DIR__ . '/uploader.php';
    $cmd = escapeshellarg($php) . ' ' . escapeshellarg($uploaderScript);
    foreach ($args as $a) {
        $cmd .= ' ' . escapeshellarg($a);
    }

    passthru($cmd, $exitCode);
    return $exitCode;
}

exit(mixstereo_main($argv));
