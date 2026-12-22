<?php
declare(strict_types=1);

namespace Engine;

final class VoiceLocalPeer
{
    public const SIP_FILE = '/etc/asterisk/sip_custom.conf';

    // Dial the user's own device directly; every other number follows FreePBX
    // routing so outbound routes and permissions stay the authority. Emergency
    // numbers are refused here because a browser cannot report a location.
    private const DIALPLAN = <<<'CONF'
[sedasanj-agent-in]
exten => _X!,1,Set(SS_DEST=${FILTER(0-9,${EXTEN})})
same => n,GotoIf($[${LEN(${EXTEN})} != ${LEN(${SS_DEST})}]?deny)
same => n,GotoIf(${REGEX("^(110|112|115|125|911)$" ${SS_DEST})}?deny)
same => n,GotoIf(${DB_EXISTS(AMPUSER/${SS_DEST}/device)}?:pbx)
same => n,GotoIf(${DIALPLAN_EXISTS(ext-local,${SS_DEST},1)}?:pbx)
same => n,GotoIf($["u${DB(DEVICE/${SS_DEST}/user)}" != "u${SS_DEST}"]?pbx)
same => n,Set(SS_DIAL=${DB(DEVICE/${SS_DEST}/dial)})
same => n,GotoIf($["${SS_DIAL}" = "PJSIP/${SS_DEST}"]?pjsip)
same => n,GotoIf($["${SS_DIAL}" != "SIP/${SS_DEST}"]?pbx)
same => n,Dial(SIP/${SS_DEST},30,i)
same => n,Hangup()
same => n(pjsip),Dial(PJSIP/${SS_DEST},30,i)
same => n,Hangup()
same => n(pbx),Goto(from-internal,${SS_DEST},1)
same => n(deny),Hangup(21)
CONF;

    private static function validPort($port): bool
    {
        return is_string($port) && preg_match('/^[1-9][0-9]{0,4}$/D', $port)
            && (int) $port <= 65535 && !in_array($port, ['15060', '15062', '15063'], true);
    }

    public static function detect(?callable $run = null): array
    {
        $run = $run ?? [VoiceTrunk::class, 'output'];
        if (!is_callable($run)) {
            throw new \RuntimeException('SS-VOICE-0007 Check the installed Asterisk CLI adapter.');
        }
        $modules = $run('module show');
        preg_match_all('/^\h*(\w+)\.so\h+.*?\h+\d+\h+Running\b/m', $modules, $matches);
        $running = $matches[1];
        if (!in_array('res_srtp', $running, true)) {
            throw new \RuntimeException('SS-VOICE-0007 Check Asterisk CLI access and enable res_srtp.');
        }
        $ports = [];
        if (in_array('chan_sip', $running, true)) {
            preg_match_all('/^\h*UDP Bindaddress:\h*(\S+)\h*$/mi', $run('sip show settings'), $sip);
            if (count($sip[1]) === 1 && preg_match('/^(?:0\.0\.0\.0|127\.0\.0\.1):(\d+)$/D', $sip[1][0], $bind)
                && self::validPort($bind[1])) {
                $ports['chan_sip'] = $bind[1];
            }
        }
        $required = ['chan_pjsip', 'res_pjsip', 'res_pjsip_authenticator_digest',
            'res_pjsip_outbound_authenticator_digest', 'res_pjsip_endpoint_identifier_ip', 'res_pjsip_sdp_rtp'];
        if (!array_diff($required, $running)) {
            // Without an explicit transport PJSIP picks the first matching UDP transport.
            preg_match_all('/^\h*Transport:\h+\S+\h+udp\h+(.+)$/mi', $run('pjsip show transports'), $udp);
            if (count($udp[1]) === 1 && preg_match('/^\d+\h+\d+\h+(?:0\.0\.0\.0|127\.0\.0\.1):(\d+)\h*$/D', $udp[1][0], $bind)
                && self::validPort($bind[1])) {
                $ports['pjsip'] = $bind[1];
            }
        }
        if (!$ports || count(array_unique($ports)) !== count($ports)
            || (count($ports) > 1 && !in_array('5060', $ports, true))) {
            throw new \RuntimeException('SS-VOICE-0007 Check for one unambiguous loopback SIP UDP listener or use port 5060.');
        }
        $driver = array_search('5060', $ports, true) ?: array_key_first($ports);
        return ['driver' => $driver, 'pbx_port' => $ports[$driver]];
    }

    public static function loaded(bool $sip, ?callable $run = null): array
    {
        $run = $run ?? [VoiceTrunk::class, 'output'];
        $peer = $sip ? preg_match('/^\h*\*\h+Name\h*:\h*sedasanj-local\h*$/mi', $run('sip show peer sedasanj-local'))
            : preg_match('/^\h*Endpoint:\h+sedasanj-local(?:\/|\s|$)/mi', $run('pjsip show endpoint sedasanj-local'));
        $context = preg_match("/^\\h*\\[ Context 'sedasanj-agent-in' /m", $run('dialplan show sedasanj-agent-in'));
        return [(bool) $peer, (bool) $context];
    }

    public static function blocks(array $settings): array
    {
        $secret = $settings['local_secret'] ?? null;
        $driver = $settings['driver'] ?? null;
        if (!is_string($secret) || !preg_match('/^[a-f0-9]{64}$/D', $secret)
            || !self::validPort($settings['pbx_port'] ?? null) || !in_array($driver, ['chan_sip', 'pjsip'], true)) {
            throw new \RuntimeException('SS-VOICE-0007 Check local peer driver, UDP port and secret.');
        }
        $sip = $driver === 'chan_sip';
        $peer = $sip ? <<<CONF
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
allowsubscribe=no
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
        return [($sip ? self::SIP_FILE : VoiceTrunk::PJSIP_FILE) => $peer . "\n",
            VoiceTrunk::DIALPLAN_FILE => self::DIALPLAN . "\n"];
    }
}
