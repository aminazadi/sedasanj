<?php
/**
 * DialplanHook.php - the patch-free recording hook.
 *
 * `freepbx-module/patch-callrecording.php` edits the signed
 * callrecording/functions.inc.php so that two MixMonitor calls read
 *
 *   'a${EVAL(${MONITOR_REC_OPTION})}i(${LOCAL_MIXMON_ID})${MIXMON_BEEP}', '${EVAL(${MIXMON_POST})}'
 *
 * instead of the unevaluated forms. Asterisk substitutes an application's data exactly once and
 * never re-scans a variable's value, so without EVAL the globals defined in
 * globals_custom.conf (whose values contain ${CALLFILENAME} and FILTER(...)) reach MixMonitor
 * as literal text.
 *
 * The same two lines can be produced without touching a signed file: FreePBX regenerates
 * extensions_additional.conf on every reload, and its BMO dialplan hooks let a module replace
 * an existing tagged priority (`extensions::replace()`). This class owns that replacement and
 * its verification, so it is also usable from unit tests without a FreePBX bootstrap.
 *
 * Design and evidence: docs/plans/phase5-decision.md.
 */

namespace FreePBX\modules\Recuploader;

class DialplanHook
{
    /**
     * FreePBX callrecording majors whose dialplan is covered by the fixtures in
     * freepbx-module/tests/fixtures. A future FreePBX may rename the tags; the version gate and
     * the generated-dialplan verifier are what keep that from failing silently.
     */
    const SUPPORTED_MAJORS = array(15, 16, 17);

    /** MixMonitor filename, identical to callrecording (all values expand at app execution). */
    const MONITOR_FILE = '${MIXMON_DIR}${YEAR}/${MONTH}/${DAY}/${CALLFILENAME}.${MON_FMT}';

    /** Options for sub-record-check (callrecording already adds 'a' itself, and expects it). */
    const MONITOR_OPTIONS = 'a${EVAL(${MONITOR_REC_OPTION})}i(${LOCAL_MIXMON_ID})${MIXMON_BEEP}';

    /** Options for macro-one-touch-record; upstream hardcodes the literal LOCAL_MIXMON_ID token. */
    const ONE_TOUCH_OPTIONS = 'a${EVAL(${MONITOR_REC_OPTION})}i(LOCAL_MIXMON_ID)${MIXMON_BEEP}';

    /** Post-recording command, evaluated a second time so the globals' FILTER()s run. */
    const MIXMON_POST = '${EVAL(${MIXMON_POST})}';

    const GENERATED_FILE = '/etc/asterisk/extensions_additional.conf';

    /**
     * The exact targets of the legacy patch, in the same order.
     *
     * @return array<int, array{section: string, exten: string, tag: string, options: string}>
     */
    public static function targets()
    {
        return array(
            array(
                'section' => 'sub-record-check',
                'exten' => 'recordcheck',
                'tag' => 'monitorcmd',
                'options' => self::MONITOR_OPTIONS,
            ),
            array(
                'section' => 'macro-one-touch-record',
                'exten' => 's',
                'tag' => 'startrec',
                'options' => self::ONE_TOUCH_OPTIONS,
            ),
        );
    }

    /**
     * Replace the callrecording MixMonitor priorities in the dialplan under construction.
     *
     * Only tagged priorities are touched, and only when the tag exists: extensions::replace()
     * appends the command to the end of the extension when the tag is missing, which would
     * leave dead dialplan behind a Return() and make a silent "no hook" state look healthy.
     *
     * @param object $ext FreePBX extensions object
     * @param int $major FreePBX framework major
     * @return array{ok: bool, applied: array<int, string>, skipped: array<int, string>}
     */
    public static function apply($ext, $major)
    {
        $result = array('ok' => true, 'applied' => array(), 'skipped' => array());
        if (!in_array($major, self::SUPPORTED_MAJORS, true)) {
            return array(
                'ok' => false,
                'applied' => array(),
                'skipped' => array('Unsupported or unknown FreePBX framework version; check the supported versions.'),
            );
        }
        if (!is_object($ext) || !is_callable(array($ext, 'replace'))) {
            $result['ok'] = false;
            $result['skipped'][] = 'dialplan object does not expose replace()';
            return $result;
        }
        if (!class_exists('ext_mixmonitor')) {
            $result['ok'] = false;
            $result['skipped'][] = 'FreePBX extensions library is not loaded (ext_mixmonitor)';
            return $result;
        }
        $replacements = array();
        foreach (self::targets() as $target) {
            $label = $target['section'] . ',' . $target['exten'] . '(' . $target['tag'] . ')';
            $priority = self::tagPriority($ext, $target['section'], $target['exten'], $target['tag']);
            if ($priority === null) {
                $result['ok'] = false;
                $result['skipped'][] = $label . ': tag not found';
                continue;
            }
            $replacements[] = array($target, $label, $priority);
        }
        if (!$result['ok']) {
            return $result;
        }
        foreach ($replacements as $replacement) {
            list($target, $label, $priority) = $replacement;
            $class = 'ext_mixmonitor';
            $ext->replace(
                $target['section'],
                $target['exten'],
                $priority,
                new $class(self::MONITOR_FILE, $target['options'], self::MIXMON_POST)
            );
            $result['applied'][] = $label;
        }
        return $result;
    }

    /**
     * 1-based priority of $tag in $section/$exten, or null when it is not there.
     *
     * Framework's `_exts` array is insertion ordered (0-based) and replace() subtracts one from
     * a numeric priority, so the index has to be translated. Reflection is the only way to read
     * it: the property is protected and there is no getter in the supported API.
     *
     * @return int|null
     */
    public static function tagPriority($ext, $section, $exten, $tag)
    {
        try {
            $property = new \ReflectionProperty($ext, '_exts');
            $property->setAccessible(true);
            $exts = $property->getValue($ext);
        } catch (\Throwable $exc) {
            return null;
        }
        $key = ' ' . $exten . ' ';
        if (!isset($exts[$section][$key]) || !is_array($exts[$section][$key])) {
            return null;
        }
        $index = 0;
        foreach ($exts[$section][$key] as $entry) {
            if (isset($entry['tag']) && $entry['tag'] === $tag) {
                return $index + 1;
            }
            $index++;
        }
        return null;
    }

    /**
     * Check a generated extensions_additional.conf for the hook.
     *
     * Both MixMonitor lines must exist, carry the EVAL-wrapped options and the EVAL-wrapped post
     * command. Anything else means the hook did not land (callrecording tag renamed, module
     * disabled, reload not run), which is exactly what SS-HOOK-1005 is for.
     *
     * @return array{ok: bool, detail: string}
     */
    public static function verifyGenerated($dialplan)
    {
        if (!is_string($dialplan) || $dialplan === '') {
            return array('ok' => false, 'detail' => 'generated dialplan is empty or unreadable');
        }
        $missing = array();
        foreach (self::targets() as $target) {
            $line = self::findExtenLine($dialplan, $target['section'], $target['exten'], $target['tag']);
            $label = $target['section'] . ',' . $target['exten'] . '(' . $target['tag'] . ')';
            if ($line === null) {
                $missing[] = $label . ': MixMonitor line not found';
                continue;
            }
            if (strpos($line, 'a${EVAL(${MONITOR_REC_OPTION})}i(') === false) {
                $missing[] = $label . ': options are not EVAL-wrapped';
                continue;
            }
            if (strpos($line, ',' . self::MIXMON_POST . ')') === false) {
                $missing[] = $label . ': post command is not EVAL-wrapped';
            }
        }
        if ($missing !== array()) {
            return array('ok' => false, 'detail' => implode('; ', $missing));
        }
        return array('ok' => true, 'detail' => 'dialplan hook present');
    }

    /**
     * The `exten => <exten>,...,MixMonitor(...)` line of a section.
     *
     * @return string|null
     */
    private static function findExtenLine($dialplan, $section, $exten, $tag)
    {
        $inSection = false;
        foreach (explode("\n", $dialplan) as $line) {
            $trimmed = trim($line);
            if ($trimmed === '[' . $section . ']') {
                $inSection = true;
                continue;
            }
            if ($inSection && isset($trimmed[0]) && $trimmed[0] === '[') {
                break;
            }
            if (!$inSection) {
                continue;
            }
            if (strpos($trimmed, 'exten => ' . $exten . ',') !== 0) {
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
}
