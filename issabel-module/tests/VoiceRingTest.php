<?php
require __DIR__ . '/../lib/VoiceRing.php';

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
    public $_exts = array();
    public $replaced = array();

    public function add($section, $exten, $command)
    {
        $this->_exts[$section][' ' . $exten . ' '][] = array('cmd' => $command);
    }

    public function replace($section, $exten, $priority, $command)
    {
        $this->_exts[$section][' ' . $exten . ' '][$priority]['cmd'] = $command;
        $this->replaced[$section . ',' . $exten . ',' . $priority] = $command;
    }
}

function voice_assert($condition, $message)
{
    if (!$condition) { throw new LogicException($message); }
}

foreach (array('chan_sip', 'pjsip') as $driver) {
    $ext = new FakeVoiceExtensions();
    $init = new ext_set('DSTRING');
    $ext->add('macro-dial-one', 'dstring', $init);
    $ext->add('dialparties-getdialstring', 's', new ext_sethash('HASH(dialparties,DIALSTRING)'));
    $result = SedaSanjVoiceRing::apply($ext, $driver);
    voice_assert($result['ok'] && $init->value === '' && count($ext->replaced) === 2, 'Missing or destructive device list hook');
    foreach (array('macro-dial-one,dstring,0' => '${DEXTEN}',
        'dialparties-getdialstring,s,0' => '${HASH(dialparties,workingext)}') as $key => $number) {
        $value = $ext->replaced[$key]->value;
        $filtered = '${FILTER(0-9,' . $number . ')}';
        $target = $driver === 'chan_sip' ? 'SIP/sedasanj-local/' . $filtered : 'PJSIP/' . $filtered . '@sedasanj-local';
        foreach (array('?' . $target . '&:)}', '000|110|112|115|125|911|999', 'DEVICE_STATE(', 'DB_EXISTS(AMPUSER/',
            '!= "${SS_BROWSER_CALLER}"', '^[1-9][0-9]{1,7}$') as $fragment) {
            voice_assert(strpos($value, $fragment) !== false, 'Missing hook guard: ' . $fragment);
        }
    }
    voice_assert(strpos($value, 'USE_CONFIRMATION)}" = "FALSE"') !== false, 'Group confirmation must not be bypassed');
}

foreach (array(new stdClass(), new ext_set('OTHER'), new ext_set('DSTRING', 'custom')) as $cmd) {
    $ext = new FakeVoiceExtensions();
    $ext->add('macro-dial-one', 'dstring', $cmd);
    $result = SedaSanjVoiceRing::apply($ext, 'pjsip');
    voice_assert(!$result['ok'] && !$ext->replaced, 'Unexpected layout overwritten');
}
$ext = new FakeVoiceExtensions();
$ext->add('macro-dial-one', 'dstring', new ext_set('DSTRING'));
voice_assert(!SedaSanjVoiceRing::apply($ext, null)['ok'] && !$ext->replaced, 'Unsafe driver accepted');
voice_assert(SedaSanjVoiceRing::apply($ext, 'chan_sip')['ok'] && count($ext->replaced) === 1, 'Legacy group mode must not block direct calls');
$ext = new FakeVoiceExtensions();
$ext->add('macro-dial-one', 'dstring', new ext_set('DSTRING'));
$ext->add('macro-dial-one', 'other', new ext_set('DSTRING'));
voice_assert(!SedaSanjVoiceRing::apply($ext, 'pjsip')['ok'], 'Ambiguous device list must be refused');

if (function_exists('posix_geteuid') && posix_geteuid() === 0) {
    $file = tempnam(sys_get_temp_dir(), 'sj-voice-');
    file_put_contents($file, "driver=pjsip\npbx_port=5060\n");
    chmod($file, 0640);
    voice_assert(SedaSanjVoiceRing::driver($file) === 'pjsip', 'Root-owned agent driver must be read');
    file_put_contents($file, "driver=evil\n");
    voice_assert(SedaSanjVoiceRing::driver($file) === null, 'Unknown driver must be refused');
    chmod($file, 0666);
    voice_assert(SedaSanjVoiceRing::driver($file) === null, 'Writable agent file must be refused');
    unlink($file);
}
echo "Issabel voice ring hook passed\n";
