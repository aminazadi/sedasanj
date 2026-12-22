<?php
// VoiceRingHook: append the browser softphone leg to the extension Dial().
// Pure unit test with a stub of FreePBX's extensions object (_exts + replace()).
require __DIR__ . '/../lib/DialplanHook.php';
require __DIR__ . '/../lib/VoiceRingHook.php';

use FreePBX\modules\Recuploader\VoiceRingHook;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };

class ext_dial
{
    public $number;
    public $options;
    public function __construct($number, $options = 'tr')
    {
        $this->number = $number;
        $this->options = $options;
    }
    public function output()
    {
        return 'Dial(' . $this->number . ',' . $this->options . ')';
    }
}

class ext_noop
{
    public function output()
    {
        return 'NoOp(x)';
    }
}

class FakeVoiceExtensions
{
    protected $_exts = array();
    public $replaced = array();

    public function add($section, $exten, $tag, $command)
    {
        $key = ' ' . $exten . ' ';
        $this->_exts[$section][$key][] = array('tag' => $tag, 'cmd' => $command);
    }

    public function replace($section, $exten, $priority, $command)
    {
        $key = ' ' . $exten . ' ';
        if (!is_numeric($priority)) {
            throw new RuntimeException('VoiceRingHook must pass a numeric priority, got ' . $priority);
        }
        $index = (int) $priority - 1;
        if (!isset($this->_exts[$section][$key][$index])) {
            throw new RuntimeException('replace() priority out of range: ' . $priority);
        }
        $this->_exts[$section][$key][$index]['cmd'] = $command;
        $this->replaced[] = $section . ',' . $exten . ',' . $priority;
    }

    public function command($section, $exten, $index)
    {
        return $this->_exts[$section][' ' . $exten . ' '][$index]['cmd'];
    }
}

$core = new ext_dial('${DSTRING}', '${ARG1},${D_OPTIONS}${CWRING}b(func-apply-sipheaders^s^1)');
$leg = '${IF($[${REGEX("^[1-9][0-9]{1,7}$" ${DEXTEN})}'
    . ' & !${REGEX("^(110|112|115|125|911)$" ${DEXTEN})}'
    . ' & ${REGEX("^(NOT_INUSE|INUSE|RINGING|RINGINUSE|ONHOLD)$" ${DEVICE_STATE(PJSIP/sedasanj-local)})}]'
    . '?&PJSIP/${FILTER(0-9,${DEXTEN})}@sedasanj-local:)}';

foreach (array(15, 16) as $major) {
    $ext = new FakeVoiceExtensions();
    $ext->add('macro-dial-one', 's', '', new ext_noop());
    $ext->add('macro-dial-one', 's', 'godial', new ext_noop());
    $ext->add('macro-dial-one', 's', 'dial', clone $core);
    $result = VoiceRingHook::apply($ext, $major);
    if (!$result['ok'] || $ext->replaced !== array('macro-dial-one,s,3')) {
        $fail($major . ': expected replacement at priority 3: ' . json_encode($result));
    }
    $dial = $ext->command('macro-dial-one', 's', 2);
    if ($dial->number !== $core->number . $leg || $dial->options !== $core->options) {
        $fail($major . ': replacement data is wrong: ' . $dial->output());
    }
}

$legacy = new FakeVoiceExtensions();
$legacy->add('macro-dial-one', 's', 'dial', clone $core);
$result = VoiceRingHook::apply($legacy, 16, null);
if ($legacy->replaced) { $fail('Missing agent must not add a voice leg'); }
$result = VoiceRingHook::apply($legacy, 16, 'chan_sip');
$legacyDial = $legacy->command('macro-dial-one', 's', 0);
if (!$result['ok'] || strpos($legacyDial->number, '&SIP/sedasanj-local/${FILTER(0-9,${DEXTEN})}') === false
    || strpos($legacyDial->number, 'DEVICE_STATE(SIP/sedasanj-local)') === false || $legacyDial->options !== $core->options) {
    $fail('Local agent must preserve the original dial options and use only the loopback peer');
}

// 2. Missing tag: report, never append behind the original Dial().
$ext2 = new FakeVoiceExtensions();
$ext2->add('macro-dial-one', 's', 'nddialapp', clone $core);
$result = VoiceRingHook::apply($ext2, 16);
if ($result['ok'] || $ext2->replaced !== array() || strpos($result['skipped'][0], 'Dial() not found') === false) {
    $fail('missing tag must be reported and left untouched: ' . json_encode($result));
}

// 3. Tag exists but the command is not a Dial(): refuse instead of replacing blindly.
$ext3 = new FakeVoiceExtensions();
$ext3->add('macro-dial-one', 's', 'dial', new ext_noop());
$result = VoiceRingHook::apply($ext3, 16);
if ($result['ok'] || $ext3->replaced !== array()) {
    $fail('a non-Dial command must not be replaced: ' . json_encode($result));
}

// 4. FreePBX 17: leave ring groups alone and preserve per-pattern customizations.
$ext4 = new FakeVoiceExtensions();
foreach (array('_X.', '_X') as $pattern) {
    $ext4->add('dial-with-exten', $pattern, '', new ext_dial('${ds}${CWRING}b(func-apply-sipheaders^s^1)', ''));
}
$originals = array('_[+-X].' => $core, '_X' => new ext_dial('${DSTRING}&PJSIP/123', '${ARG1},tT'));
foreach ($originals as $pattern => $original) {
    $ext4->add('dialOne-with-exten', $pattern, '', clone $original);
}
$result = VoiceRingHook::apply($ext4, 17);
if (!$result['ok'] || $ext4->replaced !== array('dialOne-with-exten,_[+-X].,1', 'dialOne-with-exten,_X,1')) {
    $fail('17: wrong targets: ' . json_encode($result));
}
foreach ($originals as $pattern => $original) {
    $dial = $ext4->command('dialOne-with-exten', $pattern, 0);
    if ($dial->number !== $original->number . $leg || $dial->options !== $original->options) {
        $fail('17: unexpected Dial arguments: ' . $dial->output());
    }
}

// 5. Partial match on 17: nothing is replaced unless every target is found.
$ext5 = new FakeVoiceExtensions();
$ext5->add('dialOne-with-exten', '_[+-X].', '', clone $core);
$result = VoiceRingHook::apply($ext5, 17);
if ($result['ok'] || $ext5->replaced !== array()) {
    $fail('17: a missing pattern must leave both alone: ' . json_encode($result));
}

// 6. Unsupported major and missing extension library fail closed.
$ext6 = new FakeVoiceExtensions();
$result = VoiceRingHook::apply($ext6, 18);
if ($result['ok'] || strpos($result['skipped'][0], 'Unsupported') === false) {
    $fail('unsupported major must be reported: ' . json_encode($result));
}

echo "OK VoiceRingHookTest\n";
