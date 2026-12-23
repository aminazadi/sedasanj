<?php
declare(strict_types=1);

namespace Engine;

final class AmiPresence
{
    private const FILE = '/etc/sedasanj-ami.ini';
    private $socket;
    private string $buffer = '';
    private array $states = [];
    private array $contexts = [];
    private bool $ready = false;
    private bool $dirty = false;
    private float $next = 0;
    private float $refresh = 0;
    private float $deadline = 0;
    private float $retry = 0;

    public function __construct(string $contexts = 'ext-local')
    {
        $this->contexts = array_fill_keys(explode(',', self::normalizeContexts($contexts)), true);
    }

    public static function normalizeContexts(string $value): string
    {
        $items = explode(',', $value);
        if (count($items) > 8) {
            throw new \RuntimeException('SS-CFG-1003 Check voice_presence_contexts: use at most 8 contexts.');
        }
        $contexts = [];
        foreach ($items as $item) {
            $context = trim($item);
            if (!preg_match('/^[A-Za-z0-9_-]{1,64}$/D', $context) || in_array($context, $contexts, true)) {
                throw new \RuntimeException('SS-CFG-1003 Check voice_presence_contexts: use unique dialplan context names.');
            }
            $contexts[] = $context;
        }
        return implode(',', $contexts);
    }

    public static function configured(string $contexts = 'ext-local'): ?self
    {
        return is_file(FreePbxAmi::FILE) || is_file(self::FILE) ? new self($contexts) : null;
    }

    private function credentials(): array
    {
        if (is_file(FreePbxAmi::FILE)) {
            return [FreePbxAmi::USER, FreePbxAmi::secret(FreePbxAmi::FILE)];
        }
        clearstatcache(true, self::FILE);
        $mode = @fileperms(self::FILE);
        if (!$mode || ($mode & 0027) || is_link(self::FILE) || @fileowner(self::FILE) !== 0) {
            throw new \RuntimeException();
        }
        $cfg = @parse_ini_file(self::FILE, false, INI_SCANNER_RAW);
        $user = $cfg['username'] ?? '';
        $secret = $cfg['secret'] ?? '';
        if (!is_string($user) || !preg_match('/^[a-zA-Z0-9_-]{1,64}$/D', $user)
            || !is_string($secret) || !preg_match('/^[!-~]{16,128}$/D', $secret)) {
            throw new \RuntimeException();
        }
        return [$user, $secret];
    }

    private function open(): void
    {
        [$user, $secret] = $this->credentials();
        $this->socket = @stream_socket_client('tcp://127.0.0.1:5038', $errno, $error, 0.5);
        if (!$this->socket) {
            throw new \RuntimeException();
        }
        stream_set_timeout($this->socket, 1);
        if (strpos((string) @fgets($this->socket, 128), 'Asterisk Call Manager/') !== 0) {
            throw new \RuntimeException();
        }
        $this->send("Action: Login\r\nUsername: $user\r\nSecret: $secret\r\nEvents: call\r\nActionID: login\r\n\r\n");
        if (!stream_set_blocking($this->socket, false)) {
            throw new \RuntimeException();
        }
    }

    private function send(string $packet): void
    {
        if (@fwrite($this->socket, $packet) !== strlen($packet)) {
            throw new \RuntimeException();
        }
        $this->deadline = hrtime(true) / 1e9 + 5;
    }

    private function frame(string $frame): void
    {
        $fields = [];
        foreach (explode("\r\n", $frame) as $line) {
            $pair = explode(': ', $line, 2);
            if (count($pair) === 2) {
                $fields[strtolower($pair[0])] = $pair[1];
            }
        }
        $action = $fields['actionid'] ?? '';
        if (($fields['response'] ?? '') === 'Error') {
            throw new \RuntimeException();
        }
        if ($action === 'login' && ($fields['response'] ?? '') === 'Success') {
            $this->send("Action: ExtensionStateList\r\nActionID: hints\r\n\r\n");
        } elseif ($action === 'ping' && ($fields['response'] ?? '') === 'Success') {
            $this->deadline = 0;
        } elseif ($action === 'hints' && ($fields['event'] ?? '') === 'ExtensionStateListComplete') {
            // An empty list is a valid snapshot, not a transport failure. Keep the
            // connection alive so a hint created later arrives as a normal event.
            $this->ready = $this->dirty = true;
            $this->deadline = 0;
        } elseif (($fields['event'] ?? '') === 'ExtensionStatus' && isset($this->contexts[$fields['context'] ?? ''])) {
            $ext = $fields['exten'] ?? '';
            $status = $fields['status'] ?? '';
            if (!preg_match('/^[0-9]{1,8}$/D', $ext) || !preg_match('/^(?:-[12]|[0-9]|[12][0-9]|3[01])$/D', $status)) {
                return;
            }
            $value = (int) $status;
            if ($value < 0) {
                // Asterisk uses -1/-2 when the hint/extension left the dialplan.
                if (isset($this->states[$ext])) {
                    unset($this->states[$ext]);
                    $this->dirty = true;
                }
                return;
            }
            if (($this->states[$ext]['status'] ?? null) !== $value) {
                $this->states[$ext] = ['extension' => $ext, 'status' => $value];
                $this->dirty = true;
                if (count($this->states) > 1000) {
                    throw new \RuntimeException();
                }
            }
        }
    }

    public function tick(): ?array
    {
        $now = hrtime(true) / 1e9;
        if ($now < $this->retry) {
            return null;
        }
        try {
            if (!$this->socket) {
                $this->open();
            }
            if (feof($this->socket) || ($this->deadline && $now > $this->deadline)) {
                throw new \RuntimeException();
            }
            for ($i = 0; $i < 32; ++$i) {
                $data = @fread($this->socket, 8192);
                if ($data === false) {
                    throw new \RuntimeException();
                }
                if ($data === '') {
                    break;
                }
                $this->buffer .= $data;
                $frames = explode("\r\n\r\n", $this->buffer);
                $this->buffer = array_pop($frames);
                if (strlen($this->buffer) > 65536) {
                    throw new \RuntimeException();
                }
                foreach ($frames as $frame) {
                    $this->frame($frame);
                }
            }
            if (!$this->ready || $now < $this->next || (!$this->dirty && $now < $this->refresh)) {
                return null;
            }
            if ($now >= $this->refresh) {
                $this->send("Action: Ping\r\nActionID: ping\r\n\r\n");
                $this->refresh = $now + 20;
            }
            $this->dirty = false;
            $this->next = $now + 1.1;
            return array_values($this->states);
        } catch (\Throwable $e) {
            if (is_resource($this->socket)) {
                fclose($this->socket);
            }
            $this->socket = null;
            $this->deadline = $this->refresh = $this->next = 0;
            $this->buffer = '';
            $this->states = [];
            $this->ready = false;
            $this->retry = $now + 60;
            fwrite(STDERR, "SS-AMI-1001 Check local AMI account, permissions and extension hints.\n");
            return [];
        }
    }
}
