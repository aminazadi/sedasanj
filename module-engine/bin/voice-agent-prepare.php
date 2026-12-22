<?php
declare(strict_types=1);

use Engine\VoiceAgent;

if (PHP_SAPI !== 'cli') { exit(2); }
require dirname(__DIR__) . '/autoload.php';

$driver = $argv[1] ?? '';
$port = $argv[2] ?? '';
if ($argc !== 3 || !in_array($driver, ['chan_sip', 'pjsip'], true)) {
    fwrite(STDERR, "SS-CFG-1003 Use voice-agent-prepare.php chan_sip|pjsip PBX_UDP_PORT in a private staging directory.\n");
    exit(2);
}
umask(0077);
try {
    $secret = bin2hex(random_bytes(32));
    VoiceAgent::local(['local_secret' => $secret, 'pbx_port' => $port]);
    $ini = "driver=$driver\npbx_port=$port\nlocal_secret=$secret\n";
    $peer = $driver === 'chan_sip' ? <<<CONF
[sedasanj-local]
type=peer
host=127.0.0.1
port=15060
transport=udp
defaultuser=sedasanj-local
fromuser=sedasanj-local
secret=$secret
context=sedasanj-agent-in
deny=0.0.0.0/0.0.0.0
permit=127.0.0.1/255.255.255.255
qualify=yes
directmedia=no
encryption=yes
disallow=all
allow=ulaw,alaw
trustrpid=yes
sendrpid=pai
allowtransfer=no
CONF
    : <<<CONF
[sedasanj-local-auth]
type=auth
auth_type=userpass
username=sedasanj-local
password=$secret

[sedasanj-local]
type=aor
contact=sip:127.0.0.1:15060
qualify_frequency=30

[sedasanj-local]
type=identify
endpoint=sedasanj-local
match=127.0.0.1:15060

[sedasanj-local]
type=endpoint
context=sedasanj-agent-in
aors=sedasanj-local
auth=sedasanj-local-auth
outbound_auth=sedasanj-local-auth
from_user=sedasanj-local
send_pai=yes
trust_id_inbound=yes
deny=0.0.0.0/0
permit=127.0.0.1/32
media_address=127.0.0.1
bind_rtp_to_media_address=yes
direct_media=no
allow_transfer=no
allow_subscribe=no
disallow=all
allow=ulaw,alaw
media_encryption=sdes
media_encryption_optimistic=no
CONF;
    if (!mkdir('voice-staging', 0700)) { throw new RuntimeException(); }
    foreach (['voice-agent.ini' => $ini, 'local-peer.conf' => $peer . "\n"] as $name => $content) {
        $tmp = 'voice-staging/.' . $name;
        if (file_put_contents($tmp, $content) !== strlen($content) || !rename($tmp, 'voice-staging/' . $name)) {
            throw new RuntimeException();
        }
    }
} catch (Throwable $e) {
    fwrite(STDERR, "SS-CFG-1003 Check the port and use a fresh private directory. Do not use partial output.\n");
    exit(1);
}
