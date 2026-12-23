<?php
if (!defined('ISSABELPBX_IS_AUTH')) { die('No direct script access allowed'); }
// Stop delivery and disarm the recording hook when the administrator uninstalls
// from the GUI. The root helper performs the privileged part (stop + disable +
// remove the activation marker); no file is deleted by the web process.
if (is_file('/etc/sedasanj-recuploader-update/issabel-active')) {
    require_once __DIR__ . '/lib/Process.php';
    try { SedaSanjProcess::run(array('sudo', '-n', '/usr/local/sbin/sedasanj-issabel-control', 'deactivate'), '', 30); }
    catch (Exception $error) { error_log('SS-SYS-1004: Run uninstall.sh as root to finish removal.'); return false; }
    try { SedaSanjProcess::run(array('sudo', '-n', '/usr/local/sbin/sedasanj-issabel-control', 'voice-remove'), '', 60); }
    catch (Exception $error) { error_log('SS-VOICE-0007: Voice agent removal failed; run uninstall.sh as root to finish.'); }
}
// Data and queue are retained. Root cleanup is performed by uninstall.sh.
return true;
