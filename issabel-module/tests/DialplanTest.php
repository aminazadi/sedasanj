<?php
require __DIR__ . '/fixtures/ext_mixmonitor.php';
require __DIR__ . '/../lib/Dialplan.php';
function sj_assert($condition, $message) { if (!$condition) { throw new Exception($message); } }
class TestExtensions {
    public $_exts = array();
    public function add($context, $extension, $tag, $command) { $this->_exts[$context][' ' . $extension . ' '][] = array('tag' => $tag, 'cmd' => $command); }
    public function replace($context, $extension, $priority, $command) { $this->_exts[$context][' ' . $extension . ' '][$priority]['cmd'] = $command; }
}
foreach (array('4', '5') as $version) {
    $ext = new TestExtensions(); require __DIR__ . '/fixtures/issabel' . $version . '-recording.php';
    $before = serialize($ext);
    sj_assert(SedaSanjDialplan::apply($ext, false, '/var/spool/asterisk/monitor'), 'Disabled adapter must succeed');
    sj_assert(serialize($ext) === $before, 'Disabled adapter must not change the PBX');
    sj_assert(SedaSanjDialplan::apply($ext, true, '/var/spool/asterisk/monitor'), 'Official fixture must be recognised');
    foreach ($ext->_exts['sub-record-check'] as $commands) {
        $command = $commands[0]['cmd'];
        sj_assert(strpos($command->options, 'r(') !== false && strpos($command->options, 't(') !== false, 'Stereo legs required');
        foreach (array('recv_', 'trans_') as $leg) {
            sj_assert(strpos($command->options, $leg . '${FILTER(0-9A-Za-z*#+_.\x2d,${CALLFILENAME})}.wav') !== false, 'Both leg paths must use the filtered filename');
        }
        sj_assert(strpos($command->postcommand, 'FILTER(') !== false, 'Caller input must be filtered');
        sj_assert(strpos($command->postcommand, 'sedasanj-recording-hook') !== false, 'Use the installed runtime launcher');
        sj_assert(strpos($command->file, '/var/spool/asterisk/monitor/${YEAR}/${MONTH}/${DAY}/') === 0, 'Mono mix must land in the absolute monitor directory');
        sj_assert(strpos($command->postcommand, '${CDR(dcontext)}') !== false, 'Context must be passed to the hook');
    }
    $applied = serialize($ext);
    sj_assert(SedaSanjDialplan::apply($ext, true, '/var/spool/asterisk/monitor'), 'A second apply must succeed');
    sj_assert(serialize($ext) === $applied, 'A second apply must leave existing legs alone');

    // A stock MixMonitor file (relative because MIXMON_DIR is empty) is upgraded in place.
    $ext = new TestExtensions(); require __DIR__ . '/fixtures/issabel' . $version . '-recording.php';
    $ext->_exts['sub-record-check'][' s '][0]['cmd']->file = '${MIXMON_DIR}${YEAR}/${MONTH}/${DAY}/${CALLFILENAME}.${MIXMON_FORMAT}';
    sj_assert(SedaSanjDialplan::apply($ext, true, '/var/spool/asterisk/monitor'), 'Legacy MixMonitor file must be upgraded');
    sj_assert(strpos($ext->_exts['sub-record-check'][' s '][0]['cmd']->file, '/var/spool/asterisk/monitor/${YEAR}/${MONTH}/${DAY}/') === 0, 'Upgraded MixMonitor must use the absolute monitor path');

    $ext = new TestExtensions(); require __DIR__ . '/fixtures/issabel' . $version . '-recording.php';
    $ext->_exts['sub-record-check'][' recq '][0]['cmd']->postcommand = 'custom-hook';
    $before = serialize($ext);
    sj_assert(!SedaSanjDialplan::apply($ext, true, '/var/spool/asterisk/monitor', $drift), 'Unknown post command must fail closed');
    sj_assert(strpos($drift, 'sub-record-check/recq priority') === 0, 'Report which extension drifted');
    sj_assert(serialize($ext) === $before, 'All target checks must happen before any mutation');
}
echo "Issabel dialplan fixtures passed\n";

$xml = simplexml_load_file(__DIR__ . '/../module.xml');
sj_assert((string) $xml->product === 'issabel-recuploader', 'Package identity must be explicit');
sj_assert((string) $xml->depends->file === '/etc/issabel-release', 'Reject other PBX distributions');
sj_assert(in_array('framework le 2.12.99', array_map('strval', iterator_to_array($xml->depends->module, false)), true), 'Reject modern FreePBX framework versions');
