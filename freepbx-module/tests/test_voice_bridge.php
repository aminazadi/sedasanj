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
file_put_contents($dir . '/host_uuid', $host);
$client = base64_encode(random_bytes(32));
$lease = ['address' => '10.203.2.3', 'gateway' => '10.203.0.1', 'endpoint' => 'voice.sedasanj.ir:51820',
    'public_key' => base64_encode(random_bytes(32)), 'expires_in' => 90];
$data = $lease + ['domain' => 'voice.sedasanj.ir', 'username' => 't' . bin2hex(random_bytes(16)),
    'password' => bin2hex(random_bytes(32)), 'extra' => 'never forward'];
$cfg = ['general' => ['endpoint' => $origin . '/upload', 'api_key' => 'fixture', 'auth_header' => 'X-API-Key'],
    'state' => ['state_file' => $dir . '/state']];
$grant = VoiceBridge::tunnel($cfg, $client, static function ($target, $headers, $body) use ($origin, $host, $client, $data) {
    if ($target !== $origin . '/v1/ingest/module/voice/' . $host . '/tunnel'
        || $headers[0] !== 'X-API-Key: fixture' || $headers[1] !== 'Content-Type: application/json'
        || json_decode($body, true) !== ['public_key' => $client]) { throw new LogicException('Bad tunnel request'); }
    return json_encode($data);
});
if (Engine\VoiceAgent::lease($grant) !== json_encode($lease) . "\n") { throw new LogicException('Unsafe tunnel stdin'); }
foreach ([str_repeat('a', 64), str_repeat('b', 64)] as $token) {
    $renewal = $grant + ['relay_token' => $token];
    if (Engine\VoiceAgent::lease($renewal) !== json_encode($lease + ['relay_token' => $token]) . "\n"
        || Engine\VoiceTrunk::render($renewal) !== Engine\VoiceTrunk::render($grant)) {
        throw new LogicException('Relay rotation changed SIP configuration or leaked grant fields');
    }
}
foreach ([null, [], 1, '', str_repeat('A', 64), str_repeat('a', 63), $token . "\n"] as $bad) {
    try {
        Engine\VoiceAgent::lease($grant + ['relay_token' => $bad]);
        throw new LogicException('Invalid relay token accepted');
    } catch (RuntimeException $e) {
        if (strpos($e->getMessage(), 'SS-VOICE-0004') !== 0) { throw $e; }
    }
}
foreach (['address' => '10.203.0.1', 'gateway' => '127.0.0.1', 'endpoint' => 'bad', 'public_key' => 'bad', 'expires_in' => 0] as $field => $bad) {
    try {
        Engine\VoiceAgent::lease([$field => $bad] + $data);
        throw new LogicException('Accepted invalid tunnel grant');
    } catch (RuntimeException $e) {
        if (strpos($e->getMessage(), 'SS-VOICE-0004') !== 0) { throw $e; }
    }
}
foreach (['domain' => 'invalid.example', 'username' => "bad\n", 'password' => []] as $field => $bad) {
    try {
        Engine\VoiceTrunk::render([$field => $bad] + $data);
        throw new LogicException('Accepted invalid configuration');
    } catch (RuntimeException $e) {
        if (strpos($e->getMessage(), 'SS-CFG-1003') !== 0) { throw $e; }
    }
}
$modules = '';
foreach (['chan_pjsip', 'res_pjsip', 'res_pjsip_outbound_registration',
    'res_pjsip_outbound_authenticator_digest', 'res_pjsip_endpoint_identifier_ip',
    'res_pjsip_sdp_rtp', 'res_srtp'] as $module) {
    $modules .= "$module.so  Example module  0  Running  core\n";
}
if (!Engine\VoiceTrunk::nativeReady($modules) || Engine\VoiceTrunk::nativeReady('chan_sip.so SIP 0 Running')
    || Engine\VoiceTrunk::nativeReady(str_replace('Running', 'Not Running', $modules))) {
    throw new LogicException('Incorrect live driver detection');
}
$agent = Engine\VoiceTrunk::render($grant);
$local = Engine\VoiceAgent::local(['local_secret' => str_repeat('a', 64), 'pbx_port' => '5160']);
if (strpos($agent, 'bind=127.0.0.1:15062') === false || strpos($agent, 'protocol=tcp') === false
    || substr_count($agent, 'sip:127.0.0.1:15063\;transport=tcp') !== 3 || strpos($agent, ':5061') !== false
    || strpos($agent, 'media_address=127.0.0.1') === false || strpos($agent, 'bind_rtp_to_media_address=yes') === false
    || strpos($agent, '10.203.2.3') !== false
    || strpos($agent, "\nretry_interval=10\nforbidden_retry_interval=60\nmax_retries=30") === false
    || strpos($agent, 'media_encryption=sdes') === false || strpos($agent, 'media_encryption_optimistic=no') === false
    || strpos($local, 'bind=127.0.0.1:15060') === false || strpos($local, 'contact=sip:127.0.0.1:5160') === false
    || strpos($local, 'media_encryption=sdes') === false || strpos($local, 'outbound_auth=sedasanj-local-auth') === false
    || strpos($local, "\nauth=sedasanj-local-auth\n") === false || strpos($local, 'permit=127.0.0.1/32') === false
    || strpos($local, 'trust_id_inbound=yes') === false || strpos($local, 'send_pai=yes') === false) {
    throw new LogicException('Unsafe local agent configuration');
}
foreach (['15060', '70000', "5060\nallow=all"] as $port) {
    try {
        Engine\VoiceAgent::local(['local_secret' => str_repeat('a', 64), 'pbx_port' => $port]);
        throw new LogicException('Unsafe port accepted');
    } catch (RuntimeException $e) {
        if (strpos($e->getMessage(), 'SS-CFG-1003') !== 0) { throw $e; }
    }
}
unlink($dir . '/host_uuid');
foreach (['chan_sip' => 'type=peer', 'pjsip' => 'type=endpoint'] as $driver => $type) {
    $process = proc_open([PHP_BINARY, dirname(__DIR__, 2) . '/module-engine/bin/voice-agent-prepare.php', $driver, '5160'],
        [1 => ['pipe', 'w']], $pipes, $dir);
    $output = stream_get_contents($pipes[1]);
    fclose($pipes[1]);
    if (proc_close($process) !== 0 || $output !== '') { throw new LogicException('Staging failed'); }
    $stage = $dir . '/voice-staging';
    $ini = parse_ini_file($stage . '/voice-agent.ini', false, INI_SCANNER_RAW);
    $peer = file_get_contents($stage . '/local-peer.conf');
    if ($ini['driver'] !== $driver || $ini['pbx_port'] !== '5160' || strpos($peer, $type) === false
        || !preg_match('/^[a-f0-9]{64}$/D', $ini['local_secret']) || strpos($peer, $ini['local_secret']) === false
        || (fileperms($stage . '/voice-agent.ini') & 0077) || (fileperms($stage . '/local-peer.conf') & 0077)) {
        throw new LogicException('Invalid local peer staging');
    }
    unlink($stage . '/voice-agent.ini');
    unlink($stage . '/local-peer.conf');
    rmdir($stage);
}
rmdir($dir);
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
