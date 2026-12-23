<?php
/*
 * Issabel equivalent of the FreePBX voice ring hook: append the browser
 * softphone leg to the desk-phone dial string while the generated dialplan is
 * being built. Only generated objects are changed; installed core files stay
 * intact. Mirrors freepbx-module/lib/VoiceRingHook.php, but scans the Issabel
 * extensions layout instead of relying on one framework release.
 */
class SedaSanjVoiceRing
{
    /** Read the local SIP driver from a root-owned agent configuration. */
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

    private static function browserLeg($driver, $group)
    {
        $ext = $group ? '${HASH(dialparties,workingext)}' : '${DEXTEN}';
        $number = '${FILTER(0-9,' . $ext . ')}';
        $device = $driver === 'chan_sip' ? 'SIP/sedasanj-local' : 'PJSIP/sedasanj-local';
        $target = $driver === 'chan_sip' ? $device . '/' . $number : 'PJSIP/' . $number . '@sedasanj-local';
        return '${IF($[${REGEX("^[1-9][0-9]{1,7}$" ' . $ext . ')}'
            . ' & !${REGEX("^(000|110|112|115|125|911|999)$" ' . $ext . ')}'
            . ' & "' . $number . '" != "${SS_BROWSER_CALLER}"'
            . ' & ${DB_EXISTS(AMPUSER/' . $number . '/device)}'
            . ($group ? ' & "${HASH(dialparties,USE_CONFIRMATION)}" = "FALSE"' : '')
            . ' & ${REGEX("^(NOT_INUSE|INUSE|RINGING|RINGINUSE|ONHOLD)$" ${DEVICE_STATE(' . $device . ')})}]'
            . '?' . $target . '&:)}';
    }

    /**
     * Exactly one empty setvar per target, so a hand-written value is never
     * overwritten and an unexpected layout is reported instead of guessed.
     */
    private static function find($entries, $section, $variable)
    {
        if (!isset($entries[$section]) || !is_array($entries[$section])) { return array(); }
        $found = array();
        foreach ($entries[$section] as $exten => $commands) {
            if (!is_array($commands)) { continue; }
            foreach ($commands as $priority => $entry) {
                if (!isset($entry['cmd']) || !($entry['cmd'] instanceof ext_setvar)) { continue; }
                $cmd = $entry['cmd'];
                if ($cmd->var === $variable && $cmd->value === '') {
                    $found[] = array(trim((string) $exten), $priority, $cmd);
                }
            }
        }
        return $found;
    }

    public static function apply($ext, $driver = 'pjsip')
    {
        $result = array('ok' => true, 'applied' => array(), 'skipped' => array());
        if (!in_array($driver, array('chan_sip', 'pjsip'), true) || !is_object($ext)
            || !is_callable(array($ext, 'replace')) || !property_exists($ext, '_exts')) {
            $result['ok'] = false;
            $result['skipped'][] = 'Unsupported Issabel dialplan layout; check the framework version.';
            return $result;
        }
        $property = new ReflectionProperty($ext, '_exts');
        $property->setAccessible(true);
        $entries = $property->getValue($ext);
        $targets = array(
            array('macro-dial-one', 'DSTRING', false, true),
            array('dialparties-getdialstring', 'HASH(dialparties,DIALSTRING)', true, false),
        );
        foreach ($targets as $target) {
            list($section, $variable, $group, $required) = $target;
            if (!isset($entries[$section])) {
                if ($required) {
                    $result['ok'] = false;
                    $result['skipped'][] = $section . ': missing dialplan context';
                }
                continue;
            }
            $found = self::find($entries, $section, $variable);
            if (count($found) !== 1) {
                $result['ok'] = false;
                $result['skipped'][] = $section . ': expected one empty ' . $variable . ' setvar, found ' . count($found);
                continue;
            }
            list($exten, $priority, $cmd) = $found[0];
            $set = clone $cmd;
            $set->value = self::browserLeg($driver, $group);
            $ext->replace($section, $exten, $priority, $set);
            $result['applied'][] = $section . ',' . $exten . ',' . $priority;
        }
        return $result;
    }
}
