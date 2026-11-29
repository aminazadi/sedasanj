<?php
/**
 * SecretBox.php - authenticated encryption for values stored in config.ini.
 *
 * config.ini used to store every string as base64 inside a *_b64 key. Base64
 * is an encoding, not encryption: anyone who could read a backup, an emailed
 * config or the support bundle could read the API key and the archive
 * password. Values are now sealed with AES-256-GCM and the key lives outside
 * config.ini (default /var/lib/asterisk-recording-uploader/config.key, 0600).
 *
 * The reader accepts both formats so an upgrade keeps working: a value with
 * the enc:v1: prefix is decrypted, anything else is treated as legacy base64
 * and re-encrypted the next time settings are saved.
 */

namespace Engine;

class SecretBoxError extends \RuntimeException
{
}

class SecretBox
{
    const PREFIX = 'enc:v1:';
    const DEFAULT_KEY_PATH = '/var/lib/asterisk-recording-uploader/config.key';
    const CIPHER = 'aes-256-gcm';
    const KEY_BYTES = 32;
    const NONCE_BYTES = 12;
    const TAG_BYTES = 16;

    /** @var string */
    private $key;

    private function __construct(string $key)
    {
        $this->key = $key;
    }

    /**
     * The key path can be overridden for tests and unusual layouts. It is not
     * read from config.ini: the key must not live next to the data it protects.
     */
    public static function keyPath(): string
    {
        $env = getenv('SEDA_SANJ_CONFIG_KEY');
        if (is_string($env) && $env !== '') {
            return $env;
        }
        return self::DEFAULT_KEY_PATH;
    }

    /**
     * Load the key, optionally creating it first.
     *
     * Creation is only requested by a settings save; a read path must never
     * silently generate a new key, because that would make every sealed value
     * undecryptable and hide a restore problem.
     */
    public static function load(bool $create = false): self
    {
        $path = self::keyPath();
        if (!is_file($path)) {
            if (!$create) {
                throw new SecretBoxError(
                    'SS-CFG-1005 configuration key file is missing: ' . $path
                    . '; restore it from backup or re-save the settings'
                );
            }
            self::create($path);
        }
        $key = @file_get_contents($path);
        if (!is_string($key)) {
            throw new SecretBoxError('SS-CFG-1005 configuration key file is not readable: ' . $path);
        }
        // A raw 32-byte key may contain bytes that trim() strips (0x00, space, tab,
        // CR, LF, VT), so only fall back to trimming for the legacy hex format.
        if (strlen($key) !== self::KEY_BYTES) {
            $trimmed = trim($key);
            if (strlen($trimmed) === self::KEY_BYTES * 2 && ctype_xdigit($trimmed)) {
                $key = (string) hex2bin($trimmed);
            }
        }
        if (strlen($key) !== self::KEY_BYTES) {
            throw new SecretBoxError(
                'SS-CFG-1005 configuration key file must contain 32 raw bytes or 64 hex characters: ' . $path
            );
        }
        return new self($key);
    }

    private static function create(string $path): void
    {
        $directory = dirname($path);
        if (!is_dir($directory) && !@mkdir($directory, 0750, true) && !is_dir($directory)) {
            throw new SecretBoxError('SS-CFG-1005 cannot create the key directory: ' . $directory);
        }
        $key = random_bytes(self::KEY_BYTES);
        $temp = @tempnam($directory, '.config-key-');
        if ($temp === false) {
            throw new SecretBoxError('SS-CFG-1005 cannot write the key file: ' . $path);
        }
        $ok = @file_put_contents($temp, $key, LOCK_EX) !== false
            && @chmod($temp, 0600)
            && @rename($temp, $path);
        if (!$ok) {
            @unlink($temp);
            throw new SecretBoxError('SS-CFG-1005 cannot write the key file: ' . $path);
        }
    }

    public static function isSealed(string $stored): bool
    {
        return strncmp($stored, self::PREFIX, strlen(self::PREFIX)) === 0;
    }

    public function seal(string $plaintext): string
    {
        $nonce = random_bytes(self::NONCE_BYTES);
        $tag = '';
        $ciphertext = openssl_encrypt(
            $plaintext,
            self::CIPHER,
            $this->key,
            OPENSSL_RAW_DATA,
            $nonce,
            $tag,
            '',
            self::TAG_BYTES
        );
        if ($ciphertext === false || strlen($tag) !== self::TAG_BYTES) {
            throw new SecretBoxError('SS-CFG-1005 cannot encrypt a configuration value');
        }
        return self::PREFIX . base64_encode($nonce . $tag . $ciphertext);
    }

    public function open(string $stored): string
    {
        if (!self::isSealed($stored)) {
            throw new SecretBoxError('SS-CFG-1005 value is not encrypted with this format');
        }
        $raw = base64_decode(substr($stored, strlen(self::PREFIX)), true);
        if ($raw === false || strlen($raw) < self::NONCE_BYTES + self::TAG_BYTES) {
            throw new SecretBoxError('SS-CFG-1005 encrypted configuration value is truncated');
        }
        $nonce = substr($raw, 0, self::NONCE_BYTES);
        $tag = substr($raw, self::NONCE_BYTES, self::TAG_BYTES);
        $ciphertext = substr($raw, self::NONCE_BYTES + self::TAG_BYTES);
        $plaintext = openssl_decrypt(
            $ciphertext,
            self::CIPHER,
            $this->key,
            OPENSSL_RAW_DATA,
            $nonce,
            $tag
        );
        if ($plaintext === false) {
            throw new SecretBoxError(
                'SS-CFG-1005 encrypted configuration value could not be opened; the key does not match'
            );
        }
        return $plaintext;
    }

    /**
     * Decode a stored *_b64 value: encrypted with this key, or legacy base64.
     */
    public static function decodeValue(string $stored): string
    {
        if (self::isSealed($stored)) {
            return self::load(false)->open($stored);
        }
        $decoded = base64_decode($stored, true);
        if ($decoded === false) {
            throw new SecretBoxError('SS-CFG-1005 value is not valid base64');
        }
        return $decoded;
    }
}
