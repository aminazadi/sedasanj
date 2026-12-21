<?php

namespace Engine;

final class FreePbxAmi
{
    const USER = 'sedasanj_presence';
    const FILE = '/var/lib/asterisk-recording-uploader/ami.sealed';
    const DENY = '0.0.0.0/0.0.0.0';
    const PERMIT = '127.0.0.1/255.255.255.255';

    public static function secret($path)
    {
        $sealed = @file_get_contents($path);
        if (!$sealed || is_link($path)) {
            throw new \RuntimeException('Check the local AMI credential file.');
        }
        $secret = SecretBox::load()->open($sealed);
        if (!preg_match('/^[a-f0-9]{48}$/D', $secret)) {
            throw new \RuntimeException('Check the local AMI credential format.');
        }
        return $secret;
    }

    public static function sync($manager, $enabled, $path, $write)
    {
        $lock = @fopen($path . '.lock', 'c');
        if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) {
            throw new \RuntimeException('Retry after the current AMI update.');
        }
        try {
            clearstatcache(true, $path);
            $exists = $manager->isExist_manager(self::USER, true);
            if (!is_file($path)) {
                if (!$enabled) {
                    return false;
                }
                if ($exists || is_link($path)) {
                    throw new \RuntimeException('Check the existing AMI account.');
                }
                $sealed = SecretBox::load()->seal(bin2hex(random_bytes(24)));
                if (!$write($path, $sealed)) {
                    throw new \RuntimeException('Check the module state directory.');
                }
            }
            $secret = self::secret($path);
            if ($exists) {
                $row = $manager->get_manager(self::USER, true);
                if (!hash_equals($secret, (string) $row['secret']) || $row['name'] !== self::USER
                    || $row['deny'] !== self::DENY || $row['permit'] !== self::PERMIT
                    || $row['read'] !== 'call' || $row['write'] !== 'reporting') {
                    throw new \RuntimeException('Review the conflicting AMI account.');
                }
                if (!$enabled) {
                    $manager->del_manager($row['manager_id']);
                    @unlink($path);
                    return true;
                }
            } elseif ($enabled) {
                return $manager->add_manager(self::USER, $secret, self::DENY, self::PERMIT, 'call', 'reporting');
            }
            return false;
        } finally {
            fclose($lock);
        }
    }
}
