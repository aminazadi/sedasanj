<?php
/**
 * CorePatch.php - watchdog for the FreePBX callrecording hook.
 *
 * The upload path depends on two things that live outside this engine:
 *
 *   1. the callrecording patch recorded in `<state dir>/core-patch.json`, and
 *   2. the managed MixMonitor block in /etc/asterisk/globals_custom.conf.
 *
 * Both are silently reverted by a FreePBX module upgrade or distro update.
 * When that happens recordings stop reaching the hook and nothing in the log
 * says so, so this check is run at service start and on every diagnostics
 * cycle and reported as SS-HOOK-1005.
 */

namespace Engine;

class CorePatch
{
    const GLOBALS_FILE = '/etc/asterisk/globals_custom.conf';
    const DEFAULT_CORE_FILE = '/var/www/html/admin/modules/callrecording/functions.inc.php';
    const BEGIN_MARKER = '; BEGIN recuploader mixmon globals';
    const END_MARKER = '; END recuploader mixmon globals';

    /**
     * @return array{patch: string, patch_detail: string, globals: string, globals_detail: string, ok: bool}
     *   patch:   ok | drift | unknown
     *   globals: ok | missing | outdated
     */
    public static function check(array $cfg, ?string $globalsFile = null): array
    {
        $patch = self::patchState($cfg);
        $globals = self::globalsState($globalsFile);

        return [
            'patch' => $patch['state'],
            'patch_detail' => $patch['detail'],
            'globals' => $globals['state'],
            'globals_detail' => $globals['detail'],
            'ok' => $patch['state'] === 'ok' && $globals['state'] === 'ok',
        ];
    }

    /** Short human readable summary used in log messages and diagnostics. */
    public static function describe(array $result): string
    {
        $parts = [];
        if ($result['patch'] !== 'ok') {
            $parts[] = 'callrecording=' . $result['patch'] . ' (' . $result['patch_detail'] . ')';
        }
        if ($result['globals'] !== 'ok') {
            $parts[] = 'globals=' . $result['globals'] . ' (' . $result['globals_detail'] . ')';
        }
        return $parts === [] ? 'hook is active' : implode('; ', $parts);
    }

    /** @return array{state: string, detail: string} */
    private static function patchState(array $cfg): array
    {
        $stateFile = dirname(Config::sqlitePath($cfg)) . '/core-patch.json';
        if (!is_file($stateFile)) {
            return ['state' => 'unknown', 'detail' => 'no patch state at ' . $stateFile];
        }
        $state = json_decode((string) @file_get_contents($stateFile), true);
        if (!is_array($state)) {
            return ['state' => 'unknown', 'detail' => 'unreadable patch state at ' . $stateFile];
        }
        if (!empty($state['upstream'])) {
            // FreePBX adopted the EVAL() wrapping itself; nothing to restore.
            return ['state' => 'ok', 'detail' => 'provided by upstream callrecording'];
        }
        $path = isset($state['path']) && is_string($state['path']) ? $state['path'] : self::DEFAULT_CORE_FILE;
        $expected = isset($state['patched_sha256']) ? (string) $state['patched_sha256'] : '';
        if ($expected === '' || !is_file($path)) {
            return ['state' => 'unknown', 'detail' => 'missing hash or core file (' . $path . ')'];
        }
        $actual = @hash_file('sha256', $path);
        if ($actual === false) {
            return ['state' => 'unknown', 'detail' => 'cannot read ' . $path];
        }
        if (!hash_equals($expected, $actual)) {
            return ['state' => 'drift', 'detail' => 'callrecording was replaced after patching (' . $path . ')'];
        }
        return ['state' => 'ok', 'detail' => 'patch matches ' . $path];
    }

    /** @return array{state: string, detail: string} */
    private static function globalsState(?string $file = null): array
    {
        $file = $file ?? self::GLOBALS_FILE;
        $content = @file_get_contents($file);
        if ($content === false) {
            return ['state' => 'missing', 'detail' => $file . ' is missing or unreadable'];
        }
        $begin = strpos($content, self::BEGIN_MARKER);
        $end = strpos($content, self::END_MARKER);
        if ($begin === false || $end === false || $end < $begin) {
            return ['state' => 'missing', 'detail' => 'managed MixMonitor block is not in ' . $file];
        }
        $block = substr($content, $begin, $end - $begin);
        $missing = [];
        foreach (['MONITOR_REC_OPTION=', 'MIXMON_POST=', 'MIXMON_DIR='] as $key) {
            if (strpos($block, $key) === false) {
                $missing[] = rtrim($key, '=');
            }
        }
        if ($missing !== []) {
            return ['state' => 'outdated', 'detail' => 'managed block lacks ' . implode(', ', $missing)];
        }
        return ['state' => 'ok', 'detail' => 'managed block present'];
    }
}
