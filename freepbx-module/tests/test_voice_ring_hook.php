<?php
require __DIR__ . '/../lib/VoiceRingHook.php';

use FreePBX\modules\Recuploader\VoiceRingHook;

class ext_setvar
{
    public $var;
    public $value;
    public function __construct($var, $value = '')
    {
        $this->var = $var;
        $this->value = $value;
    }
}
class ext_sethash extends ext_setvar {}
class ext_set extends ext_setvar {}

class FakeVoiceExtensions
{
    protected $_exts = array();
    public $replaced = array();

    public function add($section, $exten, $command)
    {
        $this->_exts[$section][' ' . $exten . ' '][] = array('cmd' => $command);
    }

    public function replace($section, $exten, $priority, $command)
    {
        $this->_exts[$section][' ' . $exten . ' '][$priority - 1]['cmd'] = $command;
        $this->replaced[$section . ',' . $exten . ',' . $priority] = $command;
    }
}

foreach (array(15, 16, 17) as $major) {
    foreach (array('chan_sip', 'pjsip') as $driver) {
        $ext = new FakeVoiceExtensions();
        $init = new ext_set('DSTRING');
        $ext->add('macro-dial-one', 'dstring', $init);
        $ext->add('dialparties-getdialstring', 's', new ext_sethash('HASH(dialparties,DIALSTRING)'));
        $result = VoiceRingHook::apply($ext, $major, $driver);
        if (!$result['ok'] || $init->value !== '' || count($ext->replaced) !== 2) {
            throw new LogicException('Missing or destructive device list hook');
        }
        foreach (array('macro-dial-one,dstring,1' => '${DEXTEN}',
            'dialparties-getdialstring,s,1' => '${HASH(dialparties,workingext)}') as $key => $number) {
            $value = $ext->replaced[$key]->value;
            $filtered = '${FILTER(0-9,' . $number . ')}';
            $target = $driver === 'chan_sip' ? 'SIP/sedasanj-local/' . $filtered : 'PJSIP/' . $filtered . '@sedasanj-local';
            foreach (array('?' . $target . '&:)}', '000|110|112|115|125|911|999', 'DEVICE_STATE(', 'DB_EXISTS(AMPUSER/',
                '!= "${SS_BROWSER_CALLER}"', '^[1-9][0-9]{1,7}$') as $fragment) {
                if (strpos($value, $fragment) === false) { throw new LogicException('Missing hook guard: ' . $fragment); }
            }
        }
        if (strpos($value, 'USE_CONFIRMATION)}" = "FALSE"') === false) {
            throw new LogicException('Group confirmation must not be bypassed');
        }
    }
}
foreach (array(new stdClass(), new ext_set('OTHER'), new ext_set('DSTRING', 'custom')) as $cmd) {
    $ext = new FakeVoiceExtensions();
    $ext->add('macro-dial-one', 'dstring', $cmd);
    $result = VoiceRingHook::apply($ext, 17);
    if ($result['ok'] || $ext->replaced) { throw new LogicException('Unexpected layout overwritten'); }
}
$ext = new FakeVoiceExtensions();
$ext->add('macro-dial-one', 'dstring', new ext_set('DSTRING'));
VoiceRingHook::apply($ext, 16, null);
if (VoiceRingHook::apply($ext, 18)['ok'] || $ext->replaced) { throw new LogicException('Unsafe hook'); }
if (!VoiceRingHook::apply($ext, 16)['ok'] || count($ext->replaced) !== 1) {
    throw new LogicException('Legacy group mode must not block direct calls');
}
echo "OK VoiceRingHookTest\n";
