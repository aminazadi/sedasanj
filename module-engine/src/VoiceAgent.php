<?php
declare(strict_types=1);

namespace Engine;

final class VoiceAgent
{
    public const DIR = '/run/sedasanj-voice';

    public static function local(array $settings): string
    {
        $secret = $settings['local_secret'] ?? '';
        $port = $settings['pbx_port'] ?? '5060';
        if (!is_string($secret) || !preg_match('/^[a-f0-9]{64}$/D', $secret)
            || !is_string($port) || !preg_match('/^[1-9][0-9]{0,4}$/D', $port)
            || (int) $port > 65535 || in_array($port, ['15060', '15062', '15063'], true)) {
            throw new \RuntimeException('SS-CFG-1003 Check the agent loopback port and local secret.');
        }
        return <<<CONF

[loopback]
type=transport
protocol=udp
bind=127.0.0.1:15060

[sedasanj-local-auth]
type=auth
auth_type=userpass
username=sedasanj-local
password={$secret}

[sedasanj-local]
type=aor
contact=sip:127.0.0.1:{$port}

[sedasanj-local]
type=identify
endpoint=sedasanj-local
match=127.0.0.1:{$port}

[sedasanj-local]
type=endpoint
context=from-local
transport=loopback
aors=sedasanj-local
auth=sedasanj-local-auth
outbound_auth=sedasanj-local-auth
from_user=sedasanj-local
trust_id_inbound=yes
send_pai=yes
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
    }

    public static function publicKey(string $key): string
    {
        $bytes = base64_decode($key, true);
        if ($bytes === false || strlen($bytes) !== 32 || base64_encode($bytes) !== $key
            || $bytes === str_repeat("\0", 32)) {
            throw new \RuntimeException('SS-VOICE-0004 Check the tunnel public key.');
        }
        return $key;
    }

    public static function lease(array $grant): string
    {
        $address = $grant['address'] ?? null;
        if (!is_string($address) || !filter_var($address, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4)
            || strpos($address, '10.203.') !== 0 || in_array($address, ['10.203.0.0', '10.203.0.1', '10.203.255.255'], true)
            || ($grant['gateway'] ?? null) !== '10.203.0.1'
            || ($grant['endpoint'] ?? null) !== 'voice.sedasanj.ir:51820'
            || ($grant['expires_in'] ?? null) !== 90 || !is_string($grant['public_key'] ?? null)) {
            throw new \RuntimeException('SS-VOICE-0004 Check the gateway and tunnel lease.');
        }
        $lease = ['address' => $address, 'gateway' => $grant['gateway'], 'endpoint' => $grant['endpoint'],
            'public_key' => self::publicKey($grant['public_key']), 'expires_in' => $grant['expires_in']];
        if (array_key_exists('relay_token', $grant)) {
            if (!is_string($grant['relay_token']) || !preg_match('/^[a-f0-9]{64}$/D', $grant['relay_token'])) {
                throw new \RuntimeException('SS-VOICE-0004 Request a new tunnel lease with a valid relay token.');
            }
            $lease['relay_token'] = $grant['relay_token'];
        }
        return json_encode($lease, JSON_THROW_ON_ERROR) . "\n";
    }

    public static function configuration(): array
    {
        clearstatcache();
        $file = is_file(VoiceTrunk::AUTO_CONFIG) ? VoiceTrunk::AUTO_CONFIG : VoiceTrunk::AGENT_CONFIG;
        $cfg = Config::load();
        if (empty($cfg['general']['voice_bridge_enabled']) || !is_file($file) || is_link($file)
            || fileowner($file) !== 0 || (fileperms($file) & 0037) !== 0) {
            throw new \RuntimeException('SS-CFG-1003 Check live connection and agent file permissions.');
        }
        $settings = @parse_ini_file($file, false, INI_SCANNER_RAW);
        if (!in_array($settings['driver'] ?? 'chan_sip', ['chan_sip', 'pjsip'], true)) {
            throw new \RuntimeException('SS-CFG-1003 Select chan_sip or pjsip for the local peer.');
        }
        return [$cfg, self::local($settings ?: [])];
    }

    public static function publish(string $name, string $content): void
    {
        $tmp = tempnam(self::DIR, '.new-');
        if (!$tmp || dirname($tmp) !== self::DIR || !chmod($tmp, 0600)
            || file_put_contents($tmp, $content) !== strlen($content) || !rename($tmp, self::DIR . '/' . $name)) {
            if ($tmp) { @unlink($tmp); }
            throw new \RuntimeException('SS-SYS-1007 Check the private agent runtime directory.');
        }
    }
}
