<?php
declare(strict_types=1);

use Engine\Config;
use Engine\VoiceBridgeWorker;

require_once dirname(__DIR__, 2) . '/module-engine/autoload.php';

$file = tempnam(sys_get_temp_dir(), 'bridge-test-');
$worker = new VoiceBridgeWorker();
try {
    foreach (['' => false, 'voice_bridge_enabled = true' => true, 'voice_bridge_enabled = false' => false] as $line => $expected) {
        file_put_contents($file, "[general]\n{$line}\n");
        if (Config::load($file)['general']['voice_bridge_enabled'] !== $expected) {
            throw new LogicException('Unexpected bridge opt-in');
        }
    }
    // Missing test key must exit before any network request.
    if (!$worker->tick(1, $file)) {
        throw new LogicException('Could not launch bridge');
    }
    $process = new ReflectionProperty(VoiceBridgeWorker::class, 'process');
    $process->setAccessible(true);
    $first = $process->getValue($worker);
    $end = microtime(true) + 3;
    while (proc_get_status($first)['running'] && microtime(true) < $end) {
        usleep(10000);
    }
    if ($worker->tick(2, $file) || !$worker->tick(61, $file) || $process->getValue($worker) !== null) {
        throw new LogicException('Exited worker did not enter backoff');
    }
    if (!$worker->tick(62, $file) || !is_resource($process->getValue($worker))) {
        throw new LogicException('Expected restart after backoff');
    }
    $worker->stop();
    if ($process->getValue($worker) !== null) {
        throw new LogicException('Bridge not closed');
    }
} finally {
    $worker->stop();
    unlink($file);
}
echo "Voice worker tests passed\n";
