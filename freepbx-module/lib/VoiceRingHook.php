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
 * The trunk leg is only appended while the voice trunk is registered
 * (PJSIP_DIAL_CONTACTS), so a disabled or unreachable gateway never delays a normal call.
 *
 * FreePBX 15/16 dial directly in macro-dial-one,s(nddialapp); FreePBX 17 moved the Dial() into
 * the dial-with-exten context, where the requested extension is ${ARG1} instead of
 * ${MACRO_EXTEN}. Both layouts are mapped here and verified against the command actually found
 * in the dialplan under construction.
 */

namespace FreePBX\modules\Recuploader;

class VoiceRingHook
{
    /** FreePBX majors whose dialplan layout is covered by targets(). */
    const SUPPORTED_MAJORS = array(15, 16, 17);

    /** PJSIP endpoint of the SedaSanj voice trunk on the PBX. */
    const TRUNK = 'sedasanj-voice';

    /** Dial() options kept from the original FreePBX command. */
    const DIAL_OPTIONS = 'b(func-apply-sipheaders^s^1)';

    /**
     * The priorities to rewrite for a FreePBX major.
     *
     * @param int $major
     * @return array<int, array{section: string, exten: string, tag: ?string, priority: ?int, exten_var: string}>
     */
    public static function targets($major)
    {
        if ($major === 17) {
            // Dial-with-exten is entered by Gosub from macro-dial-one with the target
            // extension as the first argument.
            return array(
                array('section' => 'dial-with-exten', 'exten' => '_X.', 'tag' => null, 'priority' => 1, 'exten_var' => 'ARG1'),
                array('section' => 'dial-with-exten', 'exten' => '_X', 'tag' => null, 'priority' => 1, 'exten_var' => 'ARG1'),
            );
        }
        return array(
            array('section' => 'macro-dial-one', 'exten' => 's', 'tag' => 'nddialapp', 'priority' => null, 'exten_var' => 'MACRO_EXTEN'),
        );
    }

    /**
     * Dial() data with the browser leg appended when the trunk has a registered contact.
     *
     * @param string $extenVar dialplan variable holding the requested extension
     * @return string
     */
    public static function dialData($extenVar)
    {
        return '${ds}${CWRING}${IF($["${PJSIP_DIAL_CONTACTS(' . self::TRUNK . ')}" != ""]?&PJSIP/${'
            . $extenVar . '}@' . self::TRUNK . ':)}';
    }

    /**
     * Rewrite the Dial() priorities in the dialplan under construction.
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
            $replacements[] = array($target, $label, $priority);
        }
        if (!$result['ok']) {
            // Never append a second Dial() after the original one: the call would already have
            // been handled by the time the appended priority runs.
            return $result;
        }
        foreach ($replacements as $replacement) {
            list($target, $label, $priority) = $replacement;
            $ext->replace(
                $target['section'],
                $target['exten'],
                $priority,
                new \ext_dial(self::dialData($target['exten_var']), self::DIAL_OPTIONS)
            );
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
