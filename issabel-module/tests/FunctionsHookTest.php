<?php
define('ISSABELPBX_IS_AUTH', true);
require __DIR__ . '/fixtures/ext_mixmonitor.php';
require __DIR__ . '/../lib/Dialplan.php';
require __DIR__ . '/../functions.inc.php';
class HookExtensions {
    public $_exts = array();
    public $globals = array();
    public function add($context, $extension, $tag, $command) { $this->_exts[$context][' ' . $extension . ' '][] = array('tag' => $tag, 'cmd' => $command); }
    public function replace($context, $extension, $priority, $command) { $this->_exts[$context][' ' . $extension . ' '][$priority]['cmd'] = $command; }
    public function addGlobal($name, $value) { $this->globals[$name] = $value; }
}
$ext = new HookExtensions();
require __DIR__ . '/fixtures/issabel5-recording.php';
$amp_conf = array('MIXMON_DIR' => '', 'ASTSPOOLDIR' => '/var/spool/asterisk', 'MIXMON_POST' => '');
recuploader_apply_hook($ext, $amp_conf);
if (!isset($ext->globals['MIXMON_DIR']) || $ext->globals['MIXMON_DIR'] !== '/var/spool/asterisk/monitor/') {
    throw new Exception('The hook must pin MIXMON_DIR to the monitor directory');
}
$command = $ext->_exts['sub-record-check'][' s '][0]['cmd'];
if (strpos($command->file, '/var/spool/asterisk/monitor/${YEAR}/${MONTH}/${DAY}/') !== 0) {
    throw new Exception('The mono file must use the absolute monitor path');
}
echo "Issabel hook integration passed\n";
