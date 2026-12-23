<?php
/* The adapter changes generated objects only; installed core files remain intact. */
class SedaSanjDialplan
{
    public static function apply($ext, $enabled, $monitorDir, &$drift = null)
    {
        $drift = null;
        if (!$enabled) {
            return true;
        }
        if (!is_string($monitorDir) || !preg_match('~^/[A-Za-z0-9_./-]+$~D', $monitorDir)
            || in_array('..', explode('/', $monitorDir), true)) {
            $drift = 'invalid monitor directory';
            return false;
        }
        if (!is_object($ext) || !is_callable(array($ext, 'replace')) || !isset($ext->_exts['sub-record-check'])) {
            $drift = 'missing sub-record-check dialplan';
            return false;
        }

        $base = rtrim($monitorDir, '/') . '/${YEAR}/${MONTH}/${DAY}/';
        $filename = '${FILTER(0-9A-Za-z*#+_.\x2d,${CALLFILENAME})}';
        // Keep the mono mix and both legs in the same absolute directory. On a
        // stock Issabel MIXMON_DIR is empty, so the core MixMonitor file would
        // otherwise be relative to the Asterisk spool while the legs are not,
        // and the post-recording hook could not find the original file.
        $targetFile = $base . $filename . '.wav';
        $legs = 'r(' . $base . 'recv_' . $filename . '.wav)t(' . $base . 'trans_' . $filename . '.wav)';
        $post = '/usr/local/sbin/sedasanj-recording-hook "' . $base . '" "' . $filename . '" "${FILTER(0-9.,${UNIQUEID})}" "${FILTER(0-9A-Za-z*#+_.\\x2d,${CALLERID(num)})}" "${FILTER(0-9A-Za-z*#+_.\\x2d,${CDR(dnid)})}" "${FILTER(0-9.,${CDR(duration)})}" "${FILTER(0-9A-Za-z*#+_.\\x2d,${CDR(dst)})}" "${FILTER(0-9A-Za-z*#+_.\\x2d,${FROM_DID})}" "${FILTER(0-9A-Za-z_\\x2d,${CDR(dcontext)})}"';
        $files = array(
            '${MIXMON_DIR}${YEAR}/${MONTH}/${DAY}/${CALLFILENAME}.${MIXMON_FORMAT}',
            '${MONITOR_FILENAME}.${MIXMON_FORMAT}'
        );
        $targets = array();
        foreach (array('s', 'record', 'recq') as $extension) {
            $key = ' ' . $extension . ' ';
            $commands = isset($ext->_exts['sub-record-check'][$key])
                ? $ext->_exts['sub-record-check'][$key] : array();
            $count = 0;
            foreach ($commands as $priority => $entry) {
                if (!isset($entry['cmd']) || !($entry['cmd'] instanceof ext_mixmonitor)) {
                    continue;
                }
                $count++;
                $vars = get_object_vars($entry['cmd']);
                $label = 'sub-record-check/' . $extension . ' priority ' . $priority;
                if (!isset($vars['file'], $vars['options'], $vars['postcommand'])
                    || !is_string($vars['options'])
                    || ($vars['file'] !== $targetFile && !in_array($vars['file'], $files, true))) {
                    $drift = $label . ': unexpected MixMonitor filename or option fields';
                    return false;
                }
                if ($vars['postcommand'] === $post && substr($vars['options'], -strlen($legs)) === $legs) {
                    continue;
                }
                if ($vars['postcommand'] !== '${MIXMON_POST}'
                    || strpos($vars['options'], 'r(') !== false || strpos($vars['options'], 't(') !== false) {
                    $drift = $label . ': conflicting MixMonitor post command or recording legs';
                    return false;
                }
                $targets[] = array($extension, $priority, $vars['options'] . $legs);
            }
            if ($count !== 1) {
                $drift = 'sub-record-check/' . $extension . ': expected one MixMonitor, found ' . $count;
                return false;
            }
        }
        foreach ($targets as $target) {
            list($extension, $priority, $options) = $target;
            $ext->replace('sub-record-check', $extension, $priority, new ext_mixmonitor($targetFile, $options, $post));
        }
        return true;
    }
}
