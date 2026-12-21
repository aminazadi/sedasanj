<?php
// VoiceRingHook: append the browser softphone leg to the extension Dial().
// Pure unit test with a stub of FreePBX's extensions object (_exts + replace()).
require __DIR__ . '/../lib/DialplanHook.php';
require __DIR__ . '/../lib/VoiceRingHook.php';

use FreePBX\modules\Recuploader\VoiceRingHook;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };

class ext_dial
{
    public $data;
    public $options;
    public function __construct($data, $options = '')
    {
        $this->data = $data;
        $this->options = $options;
    }
    public function output()
    {
        return 'Dial(' . $this->data . ',' . $this->options . ')';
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

function voice16Dial()
{
    return new ext_dial('${ds}${CWRING}', 'b(func-apply-sipheaders^s^1)');
}

// 1. FreePBX 15/16: the tagged nddialapp Dial() is rewritten in place.
$ext = new FakeVoiceExtensions();
$ext->add('macro-dial-one', 's', '', new ext_noop());
$ext->add('macro-dial-one', 's', 'normdial', new ext_noop());
$ext->add('macro-dial-one', 's', 'nddialapp', voice16Dial());
$result = VoiceRingHook::apply($ext, 16);
if (!$result['ok'] || count($result['applied']) !== 1 || $ext->replaced !== array('macro-dial-one,s,3')) {
    $fail('16: expected one in-place replacement at priority 3: ' . json_encode($result) . ' ' . json_encode($ext->replaced));
}
$dial = $ext->command('macro-dial-one', 's', 2);
if (!($dial instanceof ext_dial) || strpos($dial->data, '${ds}${CWRING}') !== 0
    || strpos($dial->data, 'PJSIP/${MACRO_EXTEN}@sedasanj-voice') === false
    || strpos($dial->data, 'PJSIP_DIAL_CONTACTS(sedasanj-voice)') === false
    || $dial->options !== 'b(func-apply-sipheaders^s^1)') {
    $fail('16: replacement data is wrong: ' . $dial->output());
}

// 2. Missing tag: report, never append behind the original Dial().
$ext2 = new FakeVoiceExtensions();
$ext2->add('macro-dial-one', 's', 'somethingelse', voice16Dial());
$result = VoiceRingHook::apply($ext2, 16);
if ($result['ok'] || $ext2->replaced !== array() || strpos($result['skipped'][0], 'Dial() not found') === false) {
    $fail('missing tag must be reported and left untouched: ' . json_encode($result));
}

// 3. Tag exists but the command is not a Dial(): refuse instead of replacing blindly.
$ext3 = new FakeVoiceExtensions();
$ext3->add('macro-dial-one', 's', 'nddialapp', new ext_noop());
$result = VoiceRingHook::apply($ext3, 16);
if ($result['ok'] || $ext3->replaced !== array()) {
    $fail('a non-Dial command must not be replaced: ' . json_encode($result));
}

// 4. FreePBX 17: dial-with-exten/_X. and _X priority 1 use ${ARG1}.
$ext4 = new FakeVoiceExtensions();
$ext4->add('dial-with-exten', '_X.', '', new ext_dial('${ds}${CWRING}', 'b(func-apply-sipheaders^s^1)'));
$ext4->add('dial-with-exten', '_X.', '', new ext_noop());
$ext4->add('dial-with-exten', '_X', '', new ext_dial('${ds}${CWRING}', 'b(func-apply-sipheaders^s^1)'));
$ext4->add('dial-with-exten', '_X', '', new ext_noop());
$result = VoiceRingHook::apply($ext4, 17);
if (!$result['ok'] || count($result['applied']) !== 2) {
    $fail('17: both dial-with-exten patterns should be rewritten: ' . json_encode($result));
}
foreach (array('_X.', '_X') as $pattern) {
    $dial = $ext4->command('dial-with-exten', $pattern, 0);
    if (strpos($dial->data, 'PJSIP/${ARG1}@sedasanj-voice') === false || strpos($dial->data, 'MACRO_EXTEN') !== false) {
        $fail('17: ' . $pattern . ' must use ARG1: ' . $dial->output());
    }
}

// 5. Partial match on 17: nothing is replaced unless every target is found.
$ext5 = new FakeVoiceExtensions();
$ext5->add('dial-with-exten', '_X.', '', new ext_dial('${ds}', ''));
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
