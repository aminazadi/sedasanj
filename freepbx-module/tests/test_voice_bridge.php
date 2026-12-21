<?php
declare(strict_types=1);

use Engine\VoiceBridge;

require_once dirname(__DIR__, 2) . '/module-engine/autoload.php';

$host = '11111111-2222-4333-8444-555555555555';
$id = 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee';
$open = '0{"sid":"abc_-1","pingInterval":25000,"pingTimeout":20000}';
$origin = 'https://example.invalid:8443';
$url = $origin . '/socket.io/?EIO=4&transport=polling';
$connect = '40/pbx,{"host_uuid":"' . $host . '","version":1}';
$probe = '42/pbx,["bridge:probe",{"id":"' . $id . '"}]';
$heartbeat = str_replace('bridge:probe', 'bridge:heartbeat', $probe);
$ok = str_replace('bridge:probe', 'bridge:ok', $probe);
$dir = sys_get_temp_dir() . '/voice-' . bin2hex(random_bytes(6));
mkdir($dir, 0700);
putenv('SEDA_SANJ_CONFIG_KEY=' . $dir . '/key');
$box = Engine\SecretBox::load(true);
$path = $dir . '/voice-trunk.sealed';
file_put_contents($dir . '/host_uuid', $host);
$data = ['domain' => 'voice.sedasanj.ir', 'username' => 't' . bin2hex(random_bytes(16)),
    'password' => bin2hex(random_bytes(32))];
VoiceBridge::stageTrunk(json_encode($data), $host, $path);
$stored = file_get_contents($path);
$decoded = json_decode($box->open($stored), true);
if (strpos($stored, $data['password']) !== false || $decoded['host_uuid'] !== $host
    || $decoded['password'] !== $data['password'] || $decoded['expires_at'] <= time()
    || (fileperms($path) & 0777) !== 0600) { throw new LogicException('Invalid trunk storage'); }
foreach (['domain' => 'invalid.example', 'username' => "bad\n", 'password' => []] as $field => $bad) {
    try {
        VoiceBridge::stageTrunk(json_encode([$field => $bad] + $data), $host, $path);
        throw new LogicException('Accepted invalid trunk');
    } catch (RuntimeException $e) {
        if (file_get_contents($path) !== $stored) { throw new LogicException('Changed trunk'); }
    }
}
$config = Engine\VoiceTrunk::staged($dir);
if (strpos($config, 'verify_server=yes') === false || strpos($config, 'context=sedasanj-voice-in') === false
    || strpos($config, 'match=voice.sedasanj.ir') === false) {
    throw new LogicException('Unsafe trunk configuration');
}
foreach (['host_uuid' => $id, 'expires_at' => time() - 1, 'username' => "bad\n"] as $field => $bad) {
    try {
        Engine\VoiceTrunk::render([$field => $bad] + $decoded, $host, '/etc/ssl/certs/ca-certificates.crt');
        throw new LogicException('Accepted invalid configuration');
    } catch (RuntimeException $e) {
        if (strpos($e->getMessage(), 'SS-CFG-1003') !== 0) { throw $e; }
    }
}
unlink($dir . '/host_uuid');
unlink($path);
unlink($dir . '/key');
rmdir($dir);
putenv('SEDA_SANJ_CONFIG_KEY');
$confirmed = 0;
$run = static function (array $steps, string $failure = '') use ($host, $origin, $url, &$confirmed): void {
    $first = true;
    $keyHeader = $failure === 'SS-UPL-0403';
    $auth = $keyHeader ? 'X-API-Key: fixture' : 'Authorization: Bearer fixture';
    $request = static function ($target, $headers, $post, $timeout) use (&$steps, &$first, $url, $auth): string {
        if (!$steps || $target !== $url . ($first ? '' : '&sid=abc_-1')
            || $headers[0] !== $auth || count($headers) !== 3
            || $timeout <= 0 || $timeout > 45000) {
            throw new LogicException('Unexpected request');
        }
        $first = false;
        [$expected, $response] = array_shift($steps);
        if ($post !== $expected) {
            throw new LogicException('Unexpected outbound packet');
        }
        return $response;
    };
    try {
        VoiceBridge::session($origin, 'fixture', $host, $request, static function () use (&$confirmed): void {
            ++$confirmed;
        }, true, $keyHeader);
        if ($failure !== '') {
            throw new LogicException('Expected failure');
        }
    } catch (RuntimeException $e) {
        if ($failure === '' || strpos($e->getMessage(), $failure) !== 0
            || ($failure === 'SS-UPL-0403' && $e->getCode() !== 3)) {
            throw new LogicException('Wrong bridge error');
        }
    }
    if ($steps) {
        throw new LogicException('Session ended early');
    }
};
$run([
    [null, $open], [$connect, 'OK'],
    [null, implode("\x1e", ['40/pbx,{"sid":"socket"}', '2', $ok,
        str_replace('bridge:probe', 'command', $probe), str_replace($id, 'invalid', $probe), $probe])],
    ['3', 'OK'], [$heartbeat, 'OK'], [null, str_replace($id, $host, $ok)], [null, $ok], ['1', 'OK'],
]);
$run([[null, $open], [$connect, 'OK'], [null, '44/pbx,{"message":"denied"}']], 'SS-UPL-0403');
$run([[null, $open], [$connect, 'OK'], [null, '1']], 'SS-SVC-1003');
$run([[null, '0{}']], 'SS-UPL-0599');
if ($confirmed !== 1) {
    throw new LogicException('Expected one confirmed heartbeat');
}
echo "Voice bridge tests passed\n";
