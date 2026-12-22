<?php

define('FREEPBX_IS_AUTH', true);
class FreePBX_Helpers {}
interface BMO {}
require dirname(__DIR__) . '/Recuploader.class.php';

class VoiceLifecycleModule extends FreePBX\modules\Recuploader
{
    public $events = [];
    public $success = false;
    public $active = true;
    public function __construct() {}
    public function csrfToken() { return ''; }
    protected function csrfValid() { return true; }
    public function validateManualSettings(array $request) {}
    public function getSettings() { return ['voice_bridge_enabled' => '0']; }
    protected function saveSettingsFromRequest() {}
    protected function validateMissedCallSetting(array $settings) {}
    protected function writeConfigIni(array $s) { return true; }
    public function setConfig($key, $value) {}
    protected function serviceControl($action) { $this->events[] = $action; return $this->success; }
    protected function serviceIsActive() { return $this->active; }
    protected function syncVoiceManager($enabled) { $this->events[] = 'manager'; }
    protected function syncVoiceTrunk($enabled) { $this->events[] = 'trunk'; }
    protected function patchCallRecording($action, $major) { throw new LogicException('stop test'); }
}

$_REQUEST['recuploader_save'] = '1';
foreach ([false, true] as $success) {
    $module = new VoiceLifecycleModule();
    $module->success = $success;
    $module->doConfigPageInit('recuploader');
    if ($module->events !== ($success ? ['restart', 'manager', 'trunk'] : ['restart'])
        || (bool) $module->getLastSaveError() === $success) {
        throw new LogicException('Unsafe cleanup after restart');
    }
    foreach ([true, false] as $active) {
        $module = new VoiceLifecycleModule();
        $module->success = $success;
        $module->active = $active;
        try {
            $module->uninstall();
        } catch (RuntimeException | LogicException $e) {
            if ($module->events !== ($success && !$active ? ['stop', 'manager', 'trunk'] : ['stop'])) {
                throw new LogicException('Unsafe uninstall cleanup');
            }
        }
    }
}
foreach (['enable', 'stage', ['remove']] as $action) {
    $_POST['voice_action'] = $action;
    $module = new VoiceLifecycleModule();
    $module->doConfigPageInit('recuploader');
    if ($module->events || strpos((string) $module->getLastSaveError(), 'SS-VOICE-0007') !== 0) {
        throw new LogicException('Voice setup bypassed live connection or action checks');
    }
}
unset($_POST['voice_action']);
echo "Voice lifecycle tests passed\n";
