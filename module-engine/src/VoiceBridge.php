<?php
declare(strict_types=1);

namespace Engine;

use RuntimeException;

final class VoiceBridge
{
    private const UUID = '/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/iD';
    private const INVALID = 'SS-UPL-0599 Check Socket.IO polling and bridge version.';
    private const DENIED = 'SS-UPL-0403 Check module key and host registration.';
    private const TIMEOUT = 'SS-UPL-2004 Check bridge connectivity and proxy timeouts.';

    private static function credentials(array $cfg): array
    {
        $url = $cfg['general']['endpoint'];
        $parts = parse_url($url);
        if (!filter_var($url, FILTER_VALIDATE_URL) || ($parts['scheme'] ?? '') !== 'https'
            || isset($parts['user']) || empty($parts['host'])) {
            throw new RuntimeException('SS-CFG-1004 Set a valid HTTPS ingest endpoint.', 2);
        }
        $host = trim((string) @file_get_contents(dirname(Config::sqlitePath($cfg)) . '/host_uuid'));
        $key = $cfg['general']['api_key'];
        if (!preg_match(self::UUID, $host) || !preg_match('/^[!-~]+$/D', $key)) {
            throw new RuntimeException('SS-CFG-1003 Register this host and save the module API key.', 2);
        }
        $origin = 'https://' . $parts['host'] . (isset($parts['port']) ? ':' . $parts['port'] : '');
        return [$origin, $key, $host, strcasecmp($cfg['general']['auth_header'] ?? '', 'X-API-Key') === 0];
    }

    public static function connect(array $cfg, callable $confirmed, bool $once): void
    {
        [$origin, $key, $host, $useKeyHeader] = self::credentials($cfg);
        $presence = null;
        $ready = static function () use (&$presence, $confirmed, $once): void {
            $confirmed();
            if (!$once && !$presence) {
                $presence = AmiPresence::configured($cfg['general']['voice_presence_contexts'] ?? 'ext-local');
            }
        };
        $transport = static function ($url, $headers, $post, $timeout) use (&$presence): string {
            return self::request($url, $headers, $post, $timeout, $post === null ? $presence : null);
        };
        self::session($origin, $key, $host, $transport, $ready, $once, $useKeyHeader);
    }

    public static function tunnel(array $cfg, string $publicKey, ?callable $request = null): array
    {
        [$origin, $key, $host, $useKeyHeader] = self::credentials($cfg);
        $auth = ($useKeyHeader ? 'X-API-Key: ' : 'Authorization: Bearer ') . $key;
        $request = $request ?? [self::class, 'request'];
        $body = $request($origin . '/v1/ingest/module/voice/' . $host . '/tunnel',
            [$auth, 'Content-Type: application/json', 'Cache-Control: no-store'],
            json_encode(['public_key' => $publicKey], JSON_THROW_ON_ERROR), 8000, null, true);
        return json_decode($body, true, 4, JSON_THROW_ON_ERROR);
    }

    private static function request(string $url, array $headers, ?string $post, int $timeout,
        ?AmiPresence $presence = null, bool $json = false): string
    {
        $ch = curl_init($url);
        $body = '';
        $options = [
            CURLOPT_HTTPHEADER => $headers,
            CURLOPT_CONNECTTIMEOUT => 10,
            CURLOPT_TIMEOUT_MS => $timeout,
            CURLOPT_WRITEFUNCTION => static function ($ch, string $chunk) use (&$body): int {
                if (strlen($body) + strlen($chunk) > 65536) {
                    return 0;
                }
                $body .= $chunk;
                return strlen($chunk);
            },
        ];
        if ($post !== null) {
            $options[CURLOPT_POSTFIELDS] = $post;
        }
        $ok = curl_setopt_array($ch, $options);
        if ($ok && $presence !== null) {
            // Keep the single Engine.IO GET open while AMI events arrive locally.
            $multi = curl_multi_init();
            try {
                curl_multi_add_handle($multi, $ch);
                do {
                    if (curl_multi_exec($multi, $running) !== CURLM_OK) {
                        throw new RuntimeException(self::INVALID);
                    }
                    if (!$running) {
                        break;
                    }
                    $states = $presence->tick();
                    if ($states !== null) {
                        $event = json_encode(['bridge:presence', ['states' => $states]]);
                        self::request($url, $headers, '42/pbx,' . $event, 5000);
                    }
                    if (curl_multi_select($multi, 0.25) < 0) {
                        usleep(10000);
                    }
                } while ($running);
                $ok = (curl_multi_info_read($multi)['result'] ?? -1) === CURLE_OK;
            } finally {
                curl_multi_remove_handle($multi, $ch);
                curl_multi_close($multi);
            }
        } elseif ($ok) {
            $ok = curl_exec($ch);
        }
        $status = curl_getinfo($ch, CURLINFO_HTTP_CODE);
        $errno = curl_errno($ch);
        curl_close($ch);
        if ($status === 401 || $status === 403) {
            throw new RuntimeException($status === 401 ? 'SS-UPL-0401 Check module API key.' : self::DENIED, 3);
        }
        if (!$ok) {
            throw new RuntimeException(ErrorCatalog::forCurlErrno($errno) . ' Check HTTPS connectivity.');
        }
        if ($status !== 200 || (!$json && $post !== null && trim($body) !== 'OK' && trim($body) !== 'ok')) {
            throw new RuntimeException(self::INVALID);
        }
        return $body;
    }

    public static function session(string $origin, string $key, string $host, callable $request,
        callable $confirmed, bool $once, bool $useKeyHeader = false): void
    {
        $url = $origin . '/socket.io/?EIO=4&transport=polling';
        $auth = ($useKeyHeader ? 'X-API-Key: ' : 'Authorization: Bearer ') . $key;
        $headers = [$auth, 'Content-Type: text/plain;charset=UTF-8', 'Cache-Control: no-store'];
        $first = explode("\x1e", $request($url, $headers, null, 15000));
        $packet = array_shift($first);
        $open = json_decode((string) substr($packet, 1), false, 8);
        if (($packet[0] ?? '') !== '0' || !is_string($open->sid ?? null)
            || !preg_match('/^[a-zA-Z0-9_-]{1,256}$/D', $open->sid)
            || !is_int($open->pingInterval ?? null) || !is_int($open->pingTimeout ?? null)
            || $open->pingInterval <= 0 || $open->pingTimeout <= 0) {
            throw new RuntimeException(self::INVALID);
        }
        $url .= '&sid=' . $open->sid;
        $window = min(120000, $open->pingInterval + $open->pingTimeout);
        $now = static fn() => hrtime(true) / 1000000;
        $pingDeadline = $now() + $window;
        $deadline = $now() + 15000;
        $auth = json_encode(['host_uuid' => $host, 'version' => 1]);
        $request($url, $headers, '40/pbx,' . $auth, 10000);
        $pending = null;
        $packets = $first;
        while (true) {
            foreach ($packets as $packet) {
                if ($packet === '2') {
                    $pingDeadline = $now() + $window;
                    $request($url, $headers, '3', 10000);
                } elseif ($packet === '1' || $packet === '41/pbx,') {
                    throw new RuntimeException('SS-SVC-1003 Bridge closed; check server availability.');
                } elseif (strpos($packet, '44/pbx,') === 0) {
                    throw new RuntimeException(self::DENIED, 3);
                } elseif (strpos($packet, '42/pbx,') === 0) {
                    $event = json_decode(substr($packet, 7), false, 8);
                    if (!is_array($event) || count($event) !== 2 || !is_object($event[1])
                        || count((array) $event[1]) !== 1 || !is_string($event[1]->id ?? null)
                        || !preg_match(self::UUID, $event[1]->id)) {
                        continue;
                    }
                    $id = $event[1]->id;
                    if ($event[0] === 'bridge:probe' && $pending === null) {
                        $pending = $id;
                        $deadline = $now() + 15000;
                        $reply = json_encode(['bridge:heartbeat', ['id' => $id]]);
                        $request($url, $headers, '42/pbx,' . $reply, 10000);
                    } elseif ($event[0] === 'bridge:ok' && $id === $pending) {
                        $confirmed();
                        if ($once) {
                            try {
                                $request($url, $headers, '1', 2000);
                            } catch (RuntimeException $e) {
                                // Best-effort transport close after confirmed heartbeat.
                            }
                            return;
                        }
                        $pending = null;
                        // Transport pings alone do not prove the namespace is still healthy.
                        $deadline = $now() + 60000;
                    }
                } elseif ($packet !== '6' && strpos($packet, '40/pbx,') !== 0) {
                    throw new RuntimeException(self::INVALID);
                }
            }
            $remaining = (int) (min($pingDeadline, $deadline) - $now());
            if ($remaining <= 0) {
                throw new RuntimeException(self::TIMEOUT);
            }
            $packets = explode("\x1e", $request($url, $headers, null, $remaining));
        }
    }
}
