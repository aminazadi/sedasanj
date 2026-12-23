<?php
if (!defined('ISSABELPBX_IS_AUTH')) { die('No direct script access allowed'); }
require_once __DIR__ . '/lib/Dialplan.php';
require_once __DIR__ . '/lib/VoiceRing.php';

function recuploader_get_config($engine) {
    global $ext, $amp_conf;
    if ($engine !== 'asterisk' || !is_file('/etc/sedasanj-recuploader-update/issabel-active')) { return; }
    recuploader_apply_hook($ext, $amp_conf);
    recuploader_apply_voice_ring($ext);
}

function recuploader_apply_voice_ring($ext) {
    $agent = is_file('/etc/sedasanj-voice/agent.ini') ? '/etc/sedasanj-voice/agent.ini' : '/etc/asterisk-recording-uploader/voice-agent.ini';
    $driver = SedaSanjVoiceRing::driver($agent);
    if ($driver === null) { return; }
    $result = SedaSanjVoiceRing::apply($ext, $driver);
    $dir = '/var/lib/asterisk-recording-uploader';
    if ($result['ok']) { @unlink($dir . '/issabel-voice-hook-error'); return; }
    error_log('SS-HOOK-1005: Issabel voice ring hook incomplete: ' . implode('; ', $result['skipped']));
    $temp = @tempnam($dir, '.voice-hook-');
    if ($temp !== false && dirname($temp) === $dir) {
        if (@file_put_contents($temp, 'SS-HOOK-1005') === false || !@chmod($temp, 0640) || !@rename($temp, $dir . '/issabel-voice-hook-error')) { @unlink($temp); }
    } elseif ($temp !== false) {
        @unlink($temp);
    }
}

function recuploader_apply_hook($ext, $amp_conf) {
    $post = isset($amp_conf['MIXMON_POST']) ? trim($amp_conf['MIXMON_POST']) : '';
    $spool = isset($amp_conf['ASTSPOOLDIR']) && $amp_conf['ASTSPOOLDIR'] !== '' ? $amp_conf['ASTSPOOLDIR'] : '/var/spool/asterisk';
    $monitorDir = isset($amp_conf['MIXMON_DIR']) && $amp_conf['MIXMON_DIR'] !== '' ? $amp_conf['MIXMON_DIR'] : rtrim($spool, '/') . '/monitor';
    $drift = 'existing MIXMON_POST configuration';
    $applied = $post === '' && SedaSanjDialplan::apply($ext, true, $monitorDir, $drift);
    if ($applied && is_object($ext) && is_callable(array($ext, 'addGlobal'))) {
        // core adds MIXMON_DIR with a trailing slash. Pin the same absolute
        // directory so on-demand (*1) and conference recordings do not fall
        // back to a spool-relative path when the Issabel default is empty.
        $ext->addGlobal('MIXMON_DIR', rtrim($monitorDir, '/') . '/');
    }
    if (!$applied) {
        error_log('SS-HOOK-1010: Issabel recording layout conflict (' . $drift . '); run Seda Sanj health checks.');
        $dir = '/var/lib/asterisk-recording-uploader';
        $temp = @tempnam($dir, '.hook-');
        if ($temp !== false && dirname($temp) === $dir) {
            if (@file_put_contents($temp, 'SS-HOOK-1010') === false || !@chmod($temp, 0640) || !@rename($temp, $dir . '/issabel-hook-error')) { @unlink($temp); }
        } elseif ($temp !== false) {
            @unlink($temp);
        }
    } else {
        @unlink('/var/lib/asterisk-recording-uploader/issabel-hook-error');
    }
}
