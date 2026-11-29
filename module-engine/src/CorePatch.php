<?php
/**
 * CorePatch.php - watchdog for the recording hook.
 *
 * The upload path depends on two things that live outside this engine:
 *
 *   1. the FreePBX callrecording hook, which is either the signed-module patch recorded in
 *      `<state dir>/core-patch.json` (hook_mode=patch) or the module's own dialplan hook in
 *      /etc/asterisk/extensions_additional.conf (hook_mode=dialplan), and
 *   2. the managed MixMonitor block in /etc/asterisk/globals_custom.conf.
 *
 * Both are silently reverted by a FreePBX module upgrade or distro update. When that happens
 * recordings stop reaching the hook or stop being stereo and nothing in the log says so, so
 * this check runs at service start and on every diagnostics cycle and is reported as
 * SS-HOOK-1005.
 *
 * The mode comes from Engine\HookMode (<state dir>/hook-mode, default patch for installations
 * that predate the setting). "off" means the operator deliberately disabled the hook; the
 * globals block still has to exist for the patches' rollback path, so it is reported as-is.
 */

namespace Engine;

class CorePatch
{
    const GLOBALS_FILE = '/etc/asterisk/globals_custom.conf';
    const DEFAULT_CORE_FILE = '/var/www/html/admin/modules/callrecording/functions.inc.php';
    const DIALPLAN_FILE = '/etc/asterisk/extensions_additional.conf';
    const BEGIN_MARKER = '; BEGIN recuploader mixmon globals';
    const END_MARKER = '; END recuploader mixmon globals';

    /**
     * @param string|null $mode Override for tests; by default read from Engine\HookMode.
     * @return array{patch:string,patch_detail:string,dialplan:string,dialplan_detail:string,
     *               globals:string,globals_detail:string,mode:string,ok:bool}
     *   patch/dialplan: ok | drift | unknown | disabled
     *   globals:        ok | missing | outdated
     */
    public static function check(array $cfg, ?string $globalsFile = null, ?string $extensionsFile = null, ?string $mode = null): array
    {
        if ($mode === null) {
            $mode = HookMode::read($cfg)['mode'];
        }
        $globals = self::globalsState($globalsFile);
        $dialplan = ['state' => 'unknown', 'detail' => 'not checked in ' . $mode . ' mode'];

        if ($mode === 'dialplan') {
            $patch = self::expectUnpatched($cfg);
            $dialplan = self::dialplanState($extensionsFile);
        } elseif ($mode === 'off') {
            $patch = ['state' => 'disabled', 'detail' => 'recording hook is disabled (hook_mode=off)'];
            $dialplan = ['state' => 'disabled', 'detail' => 'recording hook is disabled (hook_mode=off)'];
        } elseif ($mode === 'patch') {
            $patch = self::patchState($cfg);
        } else {
            // Unknown/unimplemented value: HookMode::read() already fails closed to patch.
            $patch = ['state' => 'unknown', 'detail' => 'hook mode ' . $mode . ' is not supported'];
        }

        $active = $mode === 'off' ? false : ($mode === 'dialplan'
            ? ($patch['state'] === 'ok' && $dialplan['state'] === 'ok')
            : $patch['state'] === 'ok');

        return [
            'mode' => $mode,
            'patch' => $patch['state'],
            'patch_detail' => $patch['detail'],
            'dialplan' => $dialplan['state'],
            'dialplan_detail' => $dialplan['detail'],
            'globals' => $globals['state'],
            'globals_detail' => $globals['detail'],
            'ok' => $active && $globals['state'] === 'ok',
        ];
    }

    /** Short human readable summary used in log messages and diagnostics. */
    public static function describe(array $result): string
    {
        $mode = isset($result['mode']) ? (string) $result['mode'] : 'patch';
        $parts = [];
        if ($mode === 'dialplan') {
            if ($result['dialplan'] !== 'ok') {
                $parts[] = 'dialplan=' . $result['dialplan'] . ' (' . $result['dialplan_detail'] . ')';
            }
            if ($result['patch'] !== 'ok') {
                $parts[] = 'core=' . $result['patch'] . ' (' . $result['patch_detail'] . ')';
            }
        } elseif ($mode === 'off') {
            $parts[] = 'hook disabled (hook_mode=off)';
        } elseif ($result['patch'] !== 'ok') {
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

    /**
     * In dialplan mode the signed core file must NOT be patched. A leftover
     * core-patch.json means the switch did not complete, which is drift.
     *
     * @return array{state: string, detail: string}
     */
    private static function expectUnpatched(array $cfg): array
    {
        $stateFile = dirname(Config::sqlitePath($cfg)) . '/core-patch.json';
        if (is_file($stateFile)) {
            return ['state' => 'drift', 'detail' => 'core file is still patched (' . $stateFile . ')'];
        }
        return ['state' => 'ok', 'detail' => 'core callrecording is unmodified'];
    }

    /** @return array{state: string, detail: string} */
    public static function dialplanState(?string $file = null): array
    {
        $file = $file ?? self::DIALPLAN_FILE;
        $content = @file_get_contents($file);
        if ($content === false) {
            return ['state' => 'unknown', 'detail' => 'cannot read ' . $file];
        }
        $missing = [];
        foreach (self::dialplanTargets() as $target) {
            $label = $target['section'] . ',' . $target['exten'] . '(' . $target['tag'] . ')';
            $line = self::findMixmonitorLine($content, $target['section'], $target['exten'], $target['tag']);
            if ($line === null) {
                $missing[] = $label . ' is missing (not found)';
                continue;
            }
            if (strpos($line, 'a${EVAL(${MONITOR_REC_OPTION})}i(') === false) {
                $missing[] = $label . ' is not EVAL-wrapped';
                continue;
            }
            if (strpos($line, ',${EVAL(${MIXMON_POST})})') === false) {
                $missing[] = $label . ' has no EVAL-wrapped post command';
            }
        }
        if ($missing !== []) {
            return ['state' => 'drift', 'detail' => implode('; ', $missing)];
        }
        return ['state' => 'ok', 'detail' => 'dialplan hook present'];
    }

    /** Mirrors FreePBX\modules\Recuploader\DialplanHook::targets() on the deployed dialplan. */
    private static function dialplanTargets(): array
    {
        return [
            ['section' => 'sub-record-check', 'exten' => 'recordcheck', 'tag' => 'monitorcmd'],
            ['section' => 'macro-one-touch-record', 'exten' => 's', 'tag' => 'startrec'],
        ];
    }

    private static function findMixmonitorLine(string $dialplan, string $section, string $exten, string $tag): ?string
    {
        $inSection = false;
        foreach (explode("\n", $dialplan) as $line) {
            $trimmed = trim($line);
            if ($trimmed === '[' . $section . ']') {
                $inSection = true;
                continue;
            }
            if ($inSection && $trimmed !== '' && $trimmed[0] === '[') {
                break;
            }
            if (!$inSection || strpos($trimmed, 'exten => ' . $exten . ',') !== 0) {
                continue;
            }
            if (strpos($trimmed, 'MixMonitor(') === false) {
                continue;
            }
            if (strpos($trimmed, '(' . $tag . ')') !== false) {
                return $trimmed;
            }
        }
        return null;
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
