<?php
/**
 * HookMode.php - which mechanism starts recordings and runs the post-recording hook.
 *
 * Three supported mechanisms exist:
 *
 *   patch     - the legacy: patch the signed callrecording module so it wraps
 *               ${MONITOR_REC_OPTION} and ${MIXMON_POST} in ${EVAL(...)}. Keeps the
 *               callrecording UI policy but makes FreePBX report the module as
 *               altered, and every callrecording upgrade/re-sign reverts it.
 *   dialplan  - patch-free: the module's own FreePBX dialplan hook replaces the two
 *               MixMonitor lines in the *generated* dialplan (never a signed file),
 *               so a callrecording upgrade is healed by the next fwconsole reload.
 *   off       - no recording hook at all (recordings stay on disk, nothing uploads).
 *
 * "ami" is evaluated in docs/plans/phase5-decision.md and deliberately not implemented;
 * it is recognised so an operator gets an actionable error instead of a silent fallback.
 *
 * The mode lives in its own file next to core-patch.json so reading it never depends on the
 * engine's config.ini parser and writing it can be atomic without rewriting user comments.
 */

namespace Engine;

class HookMode
{
    const DEFAULT_MODE = 'patch';
    const MODES = ['patch', 'dialplan', 'off'];
    const UNIMPLEMENTED_MODES = ['ami'];

    /** @return string absolute path of the mode file for this installation */
    public static function path(array $cfg): string
    {
        return dirname(Config::sqlitePath($cfg)) . '/hook-mode';
    }

    /**
     * Read the configured mode.
     *
     * A missing file means a pre-hook_mode installation: patch is the honest default because
     * that is what those boxes run today. An unreadable or unknown value also falls back to
     * patch (today's behaviour) but is flagged so diagnostics can raise SS-HOOK-1006.
     *
     * @return array{mode: string, source: string, valid: bool}
     */
    public static function read(array $cfg, ?string $file = null): array
    {
        $file = $file ?? self::path($cfg);
        if (!is_file($file)) {
            return ['mode' => self::DEFAULT_MODE, 'source' => 'default', 'valid' => true];
        }
        $raw = trim((string) @file_get_contents($file));
        if (in_array($raw, self::MODES, true)) {
            return ['mode' => $raw, 'source' => 'file', 'valid' => true];
        }
        $source = $raw === '' ? 'invalid-empty' : 'invalid:' . substr($raw, 0, 32);
        return ['mode' => self::DEFAULT_MODE, 'source' => $source, 'valid' => false];
    }

    /**
     * Validate a requested mode and write it atomically.
     *
     * @throws \InvalidArgumentException for an unknown or unimplemented mode
     * @throws \RuntimeException when the file cannot be replaced
     */
    public static function write(array $cfg, string $mode, ?string $file = null): void
    {
        self::assertSupported($mode);
        $file = $file ?? self::path($cfg);
        $dir = dirname($file);
        if (!is_dir($dir) && !@mkdir($dir, 0755, true) && !is_dir($dir)) {
            throw new \RuntimeException('cannot create ' . $dir);
        }
        $tmp = @tempnam($dir, '.hook-mode.');
        if ($tmp === false) {
            throw new \RuntimeException('cannot create a temporary file in ' . $dir);
        }
        $ok = @file_put_contents($tmp, $mode . "\n", LOCK_EX) !== false;
        if ($ok) {
            @chmod($tmp, 0644);
            $ok = @rename($tmp, $file);
        }
        if (!$ok) {
            @unlink($tmp);
            throw new \RuntimeException('cannot write ' . $file);
        }
    }

    /** @throws \InvalidArgumentException */
    public static function assertSupported(string $mode): void
    {
        if (in_array($mode, self::MODES, true)) {
            return;
        }
        if (in_array($mode, self::UNIMPLEMENTED_MODES, true)) {
            throw new \InvalidArgumentException(
                "hook mode '{$mode}' is not implemented; use 'dialplan' or 'patch'"
            );
        }
        throw new \InvalidArgumentException(
            "unknown hook mode '{$mode}'; expected one of " . implode(', ', self::MODES)
        );
    }
}
