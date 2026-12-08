<?php
require __DIR__ . '/../engine/autoload.php';

function assertCdr($condition, $message) {
    if (!$condition) {
        throw new RuntimeException($message);
    }
}

$dir = sys_get_temp_dir() . '/sj-cdr-test-' . bin2hex(random_bytes(4));
mkdir($dir);
file_put_contents(
    $dir . '/cdr.conf',
    "[general]\n#include cdr_general_additional.conf\n#include \"cdr_general_custom.conf\"\n"
);
file_put_contents($dir . '/cdr_general_additional.conf', "unanswered=no\ncongestion=no\n");
file_put_contents($dir . '/cdr_general_custom.conf', "unanswered=yes\ncongestion=yes\n");

$settings = Engine\CdrSource::cdrSettings($dir . '/cdr.conf');
assertCdr(($settings['unanswered'] ?? null) === 'yes', 'custom unanswered setting');
assertCdr(($settings['congestion'] ?? null) === 'yes', 'custom congestion setting');

file_put_contents($dir . '/cdr.conf', "[general]\n#include unsupported-syntax\n");
$settings = Engine\CdrSource::cdrSettings($dir . '/cdr.conf');
assertCdr(($settings['unanswered'] ?? null) === 'yes', 'direct FreePBX custom fallback');
assertCdr(($settings['congestion'] ?? null) === 'yes', 'direct FreePBX congestion fallback');

unlink($dir . '/cdr_general_custom.conf');
file_put_contents($dir . '/recursive.conf', "#include recursive.conf\nunanswered=yes\n");
file_put_contents($dir . '/cdr.conf', "[general]\n#tryinclude missing.conf\n#include recursive.conf\n");
$settings = Engine\CdrSource::cdrSettings($dir . '/cdr.conf');
assertCdr(($settings['unanswered'] ?? null) === 'yes', 'recursive include guard');

array_map('unlink', glob($dir . '/*'));
rmdir($dir);

$host = new class implements Engine\Host\Adapter {
    public $db;
    public function cdr(): array {
        return [$this->db, 'asterisk_cdr'];
    }
    public function extensions(): array {
        return [];
    }
};
$host->db = new class {
    public $statements = [];
    public $result = 0;
    public function exec($sql) {
        $this->statements[] = $sql;
        return $this->result;
    }
};
[$connection, $table] = Engine\CdrSource::connection($host);
assertCdr($connection === $host->db && $table === 'asterisk_cdr', 'shared CDR handle');
assertCdr($connection->statements === ["SET time_zone = 'SYSTEM'"], 'explicit session timezone');
$connection->result = false;
try {
    Engine\CdrSource::connection($host);
    throw new RuntimeException('failed timezone initialization was accepted');
} catch (RuntimeException $error) {
    assertCdr(strpos($error->getMessage(), 'SS-CDR-1003') === 0, 'actionable CDR initialization error');
}

$nativeDb = new class {
    public string $sql = '';
    public function query(string $sql) { return $this; }
    public function prepare(string $sql) { $this->sql = $sql; return $this; }
    public function execute(array $params): void
    {
        preg_match_all('/:(\w+)/', $this->sql, $matches);
        assertCdr($matches[1] === array_keys($params), 'native PDO requires distinct bound parameters');
        assertCdr($params['page_after_epoch'] === $params['page_tie_epoch'], 'the page uses one time boundary');
    }
    public function fetchAll(int $mode): array
    {
        return $mode === PDO::FETCH_COLUMN ? ['calldate', 'linkedid'] : [];
    }
};
(new Engine\CdrSource($nativeDb, 'cdr'))->candidates(100, 110, '110.1', 123);

$attempt = [
    'uniqueid' => '123.1', 'disposition' => 'BUSY', 'call_epoch' => 123,
    'duration' => 2, 'src' => '101', 'dst' => '102', 'dcontext' => 'ext-local',
    'channel' => 'PJSIP/101-0000a',
];
$answer = array_replace($attempt, ['uniqueid' => '123.2', 'disposition' => ' answered ']);
$event = Engine\MissedCallPoller::toEvent([$attempt], '123.1');
assertCdr(($event['call_type'] ?? null) === 'busy', 'a genuinely busy call is reported');
assertCdr(Engine\MissedCallPoller::toEvent([$attempt, $answer], '123.1') === null, 'answer wins over busy');
assertCdr(Engine\MissedCallPoller::toEvent([$answer], '123.1') === null, 'answer alone is suppressed');
$connected = array_replace($attempt, ['billsec' => 3]);
assertCdr(Engine\MissedCallPoller::toEvent([$connected], '123.1') === null, 'positive billsec prevents a false busy event');

$extract = new ReflectionMethod(Engine\Sweeper::class, 'extractMetadata');
$extract->setAccessible(true);
$recordingDir = sys_get_temp_dir() . '/sj-internal-' . bin2hex(random_bytes(4));
mkdir($recordingDir);
$recording = $recordingDir . '/stereo_exten-102-101-20261208-121314-1796719394.1.wav';
Engine\Audio\Wav::write($recording, new Engine\Audio\WavFile(1, 8000, 16, str_repeat("\0\0", 16000)));
file_put_contents($recording . '.metadata.json', json_encode(['uniqueid' => '', 'ended_at' => null]));
$metadata = $extract->invoke(null, $recording, '^no-match$', ['source_filename' => '']);
$form = Engine\IngestMapper::toIngestForm($metadata);
foreach (Engine\Config::REQUIRED_INGEST_FIELDS as $field) {
    assertCdr(!empty($form[$field]), 'orphan must pass the actual sweeper gate for ' . $field);
}
assertCdr($form['asterisk_uniqueid'] === '1796719394.1', 'orphan keeps the original channel ID');
assertCdr(strtotime($form['started_at']) === 1796719394, 'orphan uses the same start as the hook');
assertCdr(strtotime($form['ended_at']) === 1796719396, 'orphan end time includes WAV duration');
assertCdr($form['caller_number'] === '101' && $form['dialed_number'] === '102',
    'orphan recovers both internal parties');
assertCdr(($form['direction'] ?? null) === 'internal', 'orphan stays internal');
unlink($recording . '.metadata.json');
unlink($recording);
rmdir($recordingDir);

$spool = sys_get_temp_dir() . '/sj-cdr-queue-' . bin2hex(random_bytes(4));
mkdir($spool);
$path = $spool . '/pending.json';
file_put_contents($path, json_encode($event));
$flush = new ReflectionMethod(Engine\MissedCallPoller::class, 'flushQueue');
$flush->setAccessible(true);
$source = new class(null, 'cdr') extends Engine\CdrSource {
    public array $rows = [];
    public function group(string $linkedid): array
    {
        return $this->rows;
    }
};
$source->rows = [$attempt];
$logger = new Engine\Logger([
    'logging' => ['log_level' => 'DEBUG', 'use_syslog' => false, 'log_file' => $spool . '/test.log'],
], 'test');
assertCdr($flush->invoke(null, [], $source, $spool, $spool, $spool, 124, $logger) === 0, 'unsettled call is held');
assertCdr(is_file($path), 'pending event is kept until the leg settles');
$source->rows[] = array_replace($answer, ['disposition' => 'CONGESTION', 'billsec' => 3]);
assertCdr($flush->invoke(null, [], $source, $spool, $spool, $spool, 126, $logger) === 0, 'later answer is not sent as busy');
assertCdr(!is_file($path), 'stale event is removed from the queue');
rmdir($spool);

echo "CDR settings and missed-call verification passed.\n";
