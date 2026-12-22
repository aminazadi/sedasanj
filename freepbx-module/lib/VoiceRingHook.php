<?php
/**
 * VoiceRingHook.php - ring the operator's browser softphone together with the desk phone.
 *
 * FreePBX dials an extension's devices in macro-dial-one. This hook appends the SedaSanj voice
 * trunk as one more destination of that Dial(), so the browser rings simultaneously with the
 * desk phone and the first answer wins. No FreePBX module settings are changed: the generated
 * dialplan is rebuilt from upstream sources on every reload and the hook is simply not applied
 * when voice is disabled.
 *
 * FreePBX 15/16 dial in macro-dial-one,s(dial); 17 delegates to dialOne-with-exten.
 * Both use DEXTEN for the destination and ARG1 for the timeout.
 */

namespace FreePBX\modules\Recuploader;

class VoiceRingHook
{
    /** FreePBX majors whose dialplan layout is covered by targets(). */
    const SUPPORTED_MAJORS = array(15, 16, 17);

    public static function driver($file)
    {
        if (!is_file($file) || is_link($file) || fileowner($file) !== 0 || (fileperms($file) & 0037) !== 0) {
            return null;
        }
        $ini = @parse_ini_file($file, false, INI_SCANNER_RAW);
        if (!$ini) { return null; }
        $driver = isset($ini['driver']) ? $ini['driver'] : 'chan_sip';
        return in_array($driver, array('chan_sip', 'pjsip'), true) ? $driver : null;
    }

    public static function targets($major)
    {
        if ($major === 17) {
            return array(
                array('section' => 'dialOne-with-exten', 'exten' => '_[+-X].', 'tag' => null, 'priority' => 1),
                array('section' => 'dialOne-with-exten', 'exten' => '_X', 'tag' => null, 'priority' => 1),
            );
        }
        return array(
            array('section' => 'macro-dial-one', 'exten' => 's', 'tag' => 'dial', 'priority' => null),
        );
    }

    private static function browserLeg($driver)
    {
        $device = $driver === 'chan_sip' ? 'SIP/sedasanj-local' : 'PJSIP/sedasanj-local';
        $target = $driver === 'chan_sip' ? $device . '/${FILTER(0-9,${DEXTEN})}' : 'PJSIP/${FILTER(0-9,${DEXTEN})}@sedasanj-local';
        // Match voice_gateway.py. A qualified static contact may already carry other calls.
        return '${IF($[${REGEX("^[1-9][0-9]{1,7}$" ${DEXTEN})}'
            . ' & !${REGEX("^(110|112|115|125|911)$" ${DEXTEN})}'
            . ' & ${REGEX("^(NOT_INUSE|INUSE|RINGING|RINGINUSE|ONHOLD)$" ${DEVICE_STATE(' . $device . ')})}]'
            . '?&' . $target . ':)}';
    }

    /**
     * Rewrite the Dial() priorities in the dialplan under construction.
     *
     * @param object $ext FreePBX extensions object
     * @param int $major FreePBX framework major
     * @return array{ok: bool, applied: array<int, string>, skipped: array<int, string>}
     */
    public static function apply($ext, $major, $driver = 'pjsip')
    {
        $result = array('ok' => true, 'applied' => array(), 'skipped' => array());
        if (!in_array($driver, array('chan_sip', 'pjsip'), true)) {
            return $result;
        }
        if (!in_array($major, self::SUPPORTED_MAJORS, true)) {
            return array(
                'ok' => false,
                'applied' => array(),
                'skipped' => array('Unsupported or unknown FreePBX framework version; voice ring hook not applied.'),
            );
        }
        if (!is_object($ext) || !is_callable(array($ext, 'replace'))) {
            $result['ok'] = false;
            $result['skipped'][] = 'dialplan object does not expose replace()';
            return $result;
        }
        if (!class_exists('ext_dial')) {
            $result['ok'] = false;
            $result['skipped'][] = 'FreePBX extensions library is not loaded (ext_dial)';
            return $result;
        }
        $replacements = array();
        foreach (self::targets($major) as $target) {
            $label = $target['section'] . ',' . $target['exten'] . '('
                . ($target['tag'] !== null ? $target['tag'] : 'priority ' . $target['priority']) . ')';
            $priority = $target['tag'] !== null
                ? DialplanHook::tagPriority($ext, $target['section'], $target['exten'], $target['tag'])
                : $target['priority'];
            $command = $priority === null ? null : self::commandAt($ext, $target['section'], $target['exten'], $priority);
            if (!($command instanceof \ext_dial)) {
                $result['ok'] = false;
                $result['skipped'][] = $label . ': Dial() not found';
                continue;
            }
            if (!is_string($command->number) || $command->number === '' || !is_string($command->options)) {
                $result['ok'] = false;
                $result['skipped'][] = $label . ': unexpected Dial() arguments; check core dialplan';
                continue;
            }
            $dial = clone $command;
            $dial->number .= self::browserLeg($driver);
            $replacements[] = array($target, $label, $priority, $dial);
        }
        if (!$result['ok']) {
            // Never append a second Dial() after the original one: the call would already have
            // been handled by the time the appended priority runs.
            return $result;
        }
        foreach ($replacements as $replacement) {
            list($target, $label, $priority, $dial) = $replacement;
            $ext->replace($target['section'], $target['exten'], $priority, $dial);
            $result['applied'][] = $label;
        }
        return $result;
    }

    /**
     * The command object at a 1-based priority, or null.
     *
     * @return object|null
     */
    public static function commandAt($ext, $section, $exten, $priority)
    {
        try {
            $property = new \ReflectionProperty($ext, '_exts');
            $property->setAccessible(true);
            $exts = $property->getValue($ext);
        } catch (\Throwable $exc) {
            return null;
        }
        $key = ' ' . $exten . ' ';
        if (!isset($exts[$section][$key][$priority - 1])) {
            return null;
        }
        $entry = $exts[$section][$key][$priority - 1];
        return (is_array($entry) && isset($entry['cmd'])) ? $entry['cmd'] : null;
    }
}
