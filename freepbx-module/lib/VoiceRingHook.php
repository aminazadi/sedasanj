<?php

namespace FreePBX\modules\Recuploader;

class VoiceRingHook
{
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

    public static function apply($ext, $major, $driver = 'pjsip')
    {
        $result = array('ok' => true, 'applied' => array(), 'skipped' => array());
        if (!in_array($driver, array('chan_sip', 'pjsip'), true)) {
            return $result;
        }
        if (!in_array($major, self::SUPPORTED_MAJORS, true) || !is_object($ext)
            || !is_callable(array($ext, 'replace')) || !property_exists($ext, '_exts')) {
            $result['ok'] = false;
            $result['skipped'][] = 'Unsupported FreePBX dialplan layout; check the framework version.';
            return $result;
        }
        $property = new \ReflectionProperty($ext, '_exts');
        $property->setAccessible(true);
        $entries = $property->getValue($ext);
        // Seed the device list before FreePBX skips an empty desk contact list.
        // Core appends each device with '&' and trims the last separator itself.
        $targets = array(
            array('macro-dial-one', 'dstring', 'DSTRING'),
            array('dialparties-getdialstring', 's', 'HASH(dialparties,DIALSTRING)'),
        );
        foreach ($targets as $target) {
            list($section, $exten, $variable) = $target;
            $group = $exten === 's';
            if ($group && !isset($entries[$section])) { continue; } // Legacy dialparties.agi
            $label = $section . ',' . $exten . ',1';
            $entry = isset($entries[$section][' ' . $exten . ' '][0]) ? $entries[$section][' ' . $exten . ' '][0] : null;
            if (!isset($entry['cmd']) || !($entry['cmd'] instanceof \ext_setvar)
                || $entry['cmd']->var !== $variable || $entry['cmd']->value !== '') {
                $result['ok'] = false;
                $result['skipped'][] = $label . ': check the FreePBX device list initializer';
                continue;
            }
            $set = clone $entry['cmd'];
            $set->value = self::browserLeg($driver, $group);
            $ext->replace($section, $exten, 1, $set);
            $result['applied'][] = $label;
        }
        return $result;
    }
}
