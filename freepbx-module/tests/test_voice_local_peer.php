<?php
declare(strict_types=1);

use Engine\VoiceLocalPeer;
use Engine\VoiceTrunk;

require_once dirname(__DIR__) . '/engine/autoload.php';

$check = static function (bool $ok, string $message): void {
    if (!$ok) { throw new RuntimeException($message); }
};
$reject = static function (callable $operation) use ($check): void {
    try {
        $operation();
    } catch (RuntimeException $e) {
        $check(strpos($e->getMessage(), 'SS-VOICE-0007 ') === 0, 'Unexpected error code');
        return;
    }
    throw new RuntimeException('Unsafe local peer accepted');
};
$detect = static function (string $sip, string $udp, bool $srtp = true): array {
    $modules = $srtp ? ['res_srtp'] : [];
    if ($sip !== '') { $modules[] = 'chan_sip'; }
    if ($udp !== '') {
        $modules = array_merge($modules, ['chan_pjsip', 'res_pjsip', 'res_pjsip_authenticator_digest',
            'res_pjsip_outbound_authenticator_digest', 'res_pjsip_endpoint_identifier_ip', 'res_pjsip_sdp_rtp']);
    }
    $output = ['module show' => "res_srtp.so  SRTP  0  Not Running  core\n",
        'sip show settings' => "  UDP Bindaddress:   $sip\n  TCP Bindaddress: 0.0.0.0:5060\n",
        'pjsip show transports' => " Transport: tcp tcp 0 0 0.0.0.0:5060\n Transport: main udp 0 0 $udp\n"];
    foreach ($modules as $module) { $output['module show'] .= "$module.so  Description  0  Running  core\n"; }
    return VoiceLocalPeer::detect(static fn(string $command): string => $output[$command]);
};
$sip = ['driver' => 'chan_sip', 'pbx_port' => '5060'];
$pjsip = ['driver' => 'pjsip', 'pbx_port' => '5060'];
$check($detect('0.0.0.0:5060', '127.0.0.1:5160') === $sip, 'chan_sip primary');
$check($detect('0.0.0.0:5160', '0.0.0.0:5060') === $pjsip, 'PJSIP primary');
$check($detect('127.0.0.1:5160', '')['pbx_port'] === '5160', 'chan_sip alternate');
$check($detect('', '0.0.0.0:5070')['pbx_port'] === '5070', 'PJSIP alternate');
$reject(fn() => $detect('0.0.0.0:5060', '', false));
$reject(fn() => $detect('0.0.0.0:5060', '127.0.0.1:5060'));
$reject(fn() => $detect('0.0.0.0:5160', '127.0.0.1:5070'));
$reject(fn() => $detect('', "127.0.0.1:5060\n Transport: other udp 0 0 0.0.0.0:5160"));
$reject(fn() => $detect('192.0.2.1:5060', ''));
$reject(fn() => $detect('', '127.0.0.1:15060'));
$cli = ['sip show peer sedasanj-local' => "  * Name       : sedasanj-local\n",
    'pjsip show endpoint sedasanj-local' => " Endpoint:  sedasanj-local  Not in use\n",
    'dialplan show sedasanj-agent-in' => "[ Context 'sedasanj-agent-in' created by 'pbx_config' ]\n"];
foreach ([true, false] as $legacy) {
    $check(VoiceLocalPeer::loaded($legacy, static fn($cmd) => $cli[$cmd]) === [true, true], 'Loaded peer missed');
    $check(VoiceLocalPeer::loaded($legacy, static fn() => "Peer sedasanj-local not found.\nThere is no existence of 'sedasanj-agent-in' context") === [false, false], 'Missing peer accepted');
}
$settings = $sip + ['local_secret' => str_repeat('a', 64)];
foreach (['0', '15060', '15062', '15063', '65536', "5060\n", 5060] as $port) {
    $reject(fn() => VoiceLocalPeer::blocks(['pbx_port' => $port] + $settings));
}
$reject(fn() => VoiceLocalPeer::blocks(['driver' => 'unknown'] + $settings));
$reject(fn() => VoiceLocalPeer::blocks(['local_secret' => str_repeat('b', 64) . "\n"] + $settings));
foreach (['chan_sip' => '/etc/asterisk/sip_custom.conf', 'pjsip' => VoiceTrunk::PJSIP_FILE] as $driver => $file) {
    $blocks = VoiceLocalPeer::blocks(['driver' => $driver] + $settings);
    $check(count($blocks) === 2 && isset($blocks[$file], $blocks[VoiceTrunk::DIALPLAN_FILE]), 'Unexpected paths');
    $peer = $blocks[$file];
    $plan = $blocks[VoiceTrunk::DIALPLAN_FILE];
    $required = $driver === 'chan_sip' ? ['encryption=yes', 'port=15060', 'allowtransfer=no', 'secret=']
        : ['media_encryption=sdes', 'media_encryption_optimistic=no', 'match=127.0.0.1:15060',
            'allow_transfer=no', 'outbound_auth=sedasanj-local-auth', "\nauth=sedasanj-local-auth"];
    foreach (array_merge($required, ['[sedasanj-local]', 'permit=127.0.0.1/', 'context=sedasanj-agent-in']) as $term) {
        $check(strpos($peer, $term) !== false, 'Missing peer guard: ' . $term);
    }
    foreach (['[sedasanj-agent-in]', '_[0-9+*#]!', '110|112|115|125|911', 'DB_EXISTS(AMPUSER/${CALLERID(num)}/device)',
        'DIALPLAN_EXISTS(from-internal,${EXTEN},1)', 'Set(__SS_BROWSER_CALLER=${CALLERID(num)})',
        'Goto(from-internal,${EXTEN},1)', 'Hangup(21)'] as $term) {
        $check(strpos($plan, $term) !== false, 'Missing local dial guard: ' . $term);
    }
    $check(!preg_match('/include\s*=>|Local\/|Dial\(/i', $plan), 'FreePBX policy bypass');
    $check(strpos($plan . $peer, VoiceTrunk::BEGIN) === false, 'Unexpected managed marker');
}
echo "voice local peer OK\n";
