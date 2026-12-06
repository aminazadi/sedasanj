<?php
// DialplanHook: the patch-free replacement of the two callrecording MixMonitor lines.
// Pure unit test with a faithful stub of FreePBX's extensions object (insertion ordered
// _exts array + replace() that keeps tags and subtracts one from a numeric priority).
require __DIR__ . '/../lib/DialplanHook.php';

use FreePBX\modules\Recuploader\DialplanHook;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };

// Minimal stand-in for the framework's ext_mixmonitor command object.
class ext_mixmonitor
{
    public $filename;
    public $options;
    public $command;
    public function __construct($filename, $options, $command)
    {
        $this->filename = $filename;
        $this->options = $options;
        $this->command = $command;
    }
    public function output()
    {
        return 'MixMonitor(' . $this->filename . ',' . $this->options . ',' . $this->command . ')';
    }
}

class FakeExtensions
{
    protected $_exts = array();
    public $replaced = array();

    public function add($section, $exten, $tag, $command)
    {
        $key = ' ' . $exten . ' ';
        $existing = isset($this->_exts[$section][$key]) ? count($this->_exts[$section][$key]) : 0;
        $this->_exts[$section][$key][] = array(
            'basetag' => $existing === 0 ? '1' : 'n',
            'tag' => $tag,
            'addpri' => '',
            'cmd' => $command,
        );
    }

    public function replace($section, $exten, $priority, $command)
    {
        $key = ' ' . $exten . ' ';
        if (!is_numeric($priority)) {
            throw new RuntimeException('DialplanHook must pass a numeric priority, got ' . $priority);
        }
        $index = (int) $priority - 1;
        if (!isset($this->_exts[$section][$key][$index])) {
            throw new RuntimeException('replace() priority out of range: ' . $priority);
        }
        $this->_exts[$section][$key][$index]['cmd'] = $command;
        $this->replaced[] = $section . ',' . $exten . ',' . $priority;
    }

    public function render($section, $exten)
    {
        $out = array();
        foreach ($this->_exts[$section][' ' . $exten . ' '] as $entry) {
            $pri = $entry['basetag'];
            $tag = $entry['tag'] !== '' ? '(' . $entry['tag'] . ')' : '';
            $out[] = 'exten => ' . $exten . ',' . $pri . $tag . ',' . $entry['cmd']->output();
        }
        return implode("\n", $out);
    }

    public function tagCount()
    {
        return count($this->_exts);
    }
}

// 1. Both targets are replaced in place, in the same shape as the legacy patch.
$ext = new FakeExtensions();
$ext->add('sub-record-check', 'recordcheck', 'startrec', new ext_mixmonitor('${MIXMON_DIR}${CALLFILENAME}.${MON_FMT}', 'ai(${LOCAL_MIXMON_ID})', '${MIXMON_POST}'));
$ext->add('sub-record-check', 'recordcheck', 'monitorcmd', new ext_mixmonitor('${MIXMON_DIR}${CALLFILENAME}.${MON_FMT}', 'a${MONITOR_REC_OPTION}i(${LOCAL_MIXMON_ID})', '${MIXMON_POST}'));
$ext->add('sub-record-check', 'recordcheck', '', new ext_mixmonitor('unused', 'x', 'y'));
$ext->add('macro-one-touch-record', 's', 'startrec', new ext_mixmonitor('${MIXMON_DIR}${CALLFILENAME}.${MON_FMT}', 'ai(LOCAL_MIXMON_ID)', '${EVAL(${MIXMON_POST})}'));

$result = DialplanHook::apply($ext, 16);
if (!$result['ok'] || count($result['applied']) !== 2 || $result['skipped'] !== array()) {
    $fail('apply() should report two applied targets: ' . json_encode($result));
}

$recordcheck = $ext->render('sub-record-check', 'recordcheck');
if (strpos($recordcheck, 'n(monitorcmd),MixMonitor(${MIXMON_DIR}${YEAR}/${MONTH}/${DAY}/${CALLFILENAME}.${MON_FMT},a${EVAL(${MONITOR_REC_OPTION})}i(${LOCAL_MIXMON_ID})${MIXMON_BEEP},${EVAL(${MIXMON_POST})})') === false) {
    $fail('monitorcmd line was not replaced with the EVAL-wrapped form: ' . $recordcheck);
}
if (substr_count($recordcheck, 'MixMonitor(') !== 3) {
    $fail('the replaced command must stay in place (no append, no delete): ' . $recordcheck);
}
$onetouch = $ext->render('macro-one-touch-record', 's');
if (strpos($onetouch, '(startrec),MixMonitor(${MIXMON_DIR}${YEAR}/${MONTH}/${DAY}/${CALLFILENAME}.${MON_FMT},a${EVAL(${MONITOR_REC_OPTION})}i(LOCAL_MIXMON_ID)${MIXMON_BEEP},${EVAL(${MIXMON_POST})})') === false) {
    $fail('one-touch startrec line was not replaced: ' . $onetouch);
}

// 2. A missing tag is skipped, never appended: extensions::replace() appends when the tag is
//    not found, which would leave the MixMonitor behind a Return() and look healthy.
$ext2 = new FakeExtensions();
$ext2->add('sub-record-check', 'recordcheck', 'somethingelse', new ext_mixmonitor('x', 'y', 'z'));
$result = DialplanHook::apply($ext2, 17);
if ($result['ok'] || count($result['skipped']) !== 2 || $ext2->replaced !== array()) {
    $fail('missing tags must be reported and must not be appended: ' . json_encode($result));
}
if (strpos($result['skipped'][0], 'tag not found') === false) {
    $fail('skip reason should name the missing tag: ' . json_encode($result['skipped']));
}

$ext2->add('macro-one-touch-record', 's', 'startrec', new ext_mixmonitor('x', 'y', 'z'));
$result = DialplanHook::apply($ext2, 15);
if ($result['ok'] || count($result['skipped']) !== 1 || $ext2->replaced !== array()) {
    $fail('one missing tag must leave both targets alone');
}
$result = DialplanHook::apply($ext, 18);
if ($result['ok'] || count($ext->replaced) !== 2 || strpos($result['skipped'][0], 'Unsupported') === false) {
    $fail('an unsupported major must leave the complete dialplan alone');
}

// 3. verifyGenerated() accepts the patched shape and rejects the upstream (unpatched) one.
$good = "[sub-record-check]\nexten => s,n,Goto(recordcheck)\n"
    . "exten => recordcheck,n(monitorcmd),MixMonitor(\${MIXMON_DIR}x.wav,a\${EVAL(\${MONITOR_REC_OPTION})}i(\${LOCAL_MIXMON_ID})\${MIXMON_BEEP},\${EVAL(\${MIXMON_POST})})\n"
    . "\n[macro-one-touch-record]\n"
    . "exten => s,n(startrec),MixMonitor(\${MIXMON_DIR}x.wav,a\${EVAL(\${MONITOR_REC_OPTION})}i(LOCAL_MIXMON_ID)\${MIXMON_BEEP},\${EVAL(\${MIXMON_POST})})\n";
$check = DialplanHook::verifyGenerated($good);
if (!$check['ok']) {
    $fail('verifyGenerated() rejected the patched dialplan: ' . $check['detail']);
}
$bad = str_replace('a${EVAL(${MONITOR_REC_OPTION})}', 'a${MONITOR_REC_OPTION}', $good);
$check = DialplanHook::verifyGenerated($bad);
if ($check['ok'] || strpos($check['detail'], 'not EVAL-wrapped') === false) {
    $fail('verifyGenerated() accepted the upstream (unpatched) dialplan: ' . json_encode($check));
}
$check = DialplanHook::verifyGenerated("[sub-record-check]\nexten => recordcheck,n,NoOp(nothing)\n");
if ($check['ok'] || strpos($check['detail'], 'not found') === false) {
    $fail('verifyGenerated() accepted dialplan without the hook: ' . json_encode($check));
}
$check = DialplanHook::verifyGenerated('');
if ($check['ok']) {
    $fail('verifyGenerated() accepted empty input');
}

// 4. The replacement line must stay byte-identical to what the legacy patch produced.
$fixture = file_get_contents(__DIR__ . '/fixtures/callrecording-16.functions.inc.php');
$legacyAfter = "'a\${EVAL(\${MONITOR_REC_OPTION})}i(\${LOCAL_MIXMON_ID})\${MIXMON_BEEP}','\${EVAL(\${MIXMON_POST})}'";
if (strpos($fixture, $legacyAfter) !== false) {
    $fail('fixture already contains the patched line; the parity check is meaningless');
}
if (DialplanHook::MONITOR_OPTIONS !== 'a${EVAL(${MONITOR_REC_OPTION})}i(${LOCAL_MIXMON_ID})${MIXMON_BEEP}'
    || DialplanHook::MIXMON_POST !== '${EVAL(${MIXMON_POST})}') {
    $fail('DialplanHook options drifted from the legacy patch after-strings');
}

echo "OK DialplanHookTest\n";
