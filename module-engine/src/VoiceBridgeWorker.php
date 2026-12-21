<?php
declare(strict_types=1);

namespace Engine;

final class VoiceBridgeWorker
{
    private $process;
    private float $retryAt = 0;

    public function tick(float $now, string $config): bool
    {
        if ($now < $this->retryAt) {
            return true;
        }
        if ($this->process !== null) {
            if (proc_get_status($this->process)['running']) {
                return true;
            }
            proc_close($this->process);
            $this->process = null;
            $this->retryAt = $now + 60;
            return false;
        }
        $this->retryAt = $now + 60;
        foreach (['proc_open', 'proc_get_status', 'proc_terminate', 'proc_close'] as $function) {
            if (!is_callable($function)) {
                return false;
            }
        }
        $process = @proc_open(
            [PHP_BINARY, __DIR__ . '/../bin/voice-bridge.php'],
            [['file', '/dev/null', 'r'], STDOUT, STDERR],
            $pipes, null, ['ARU_CONFIG' => $config] + getenv()
        );
        if (!is_resource($process)) {
            return false;
        }
        $this->process = $process;
        $this->retryAt = 0;
        return true;
    }

    public function stop(): void
    {
        if ($this->process !== null) {
            if (proc_get_status($this->process)['running']) {
                proc_terminate($this->process);
            }
            proc_close($this->process);
            $this->process = null;
        }
    }
}
