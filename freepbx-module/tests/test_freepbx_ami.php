<?php
require_once __DIR__ . '/../../module-engine/autoload.php';

use Engine\FreePbxAmi;
use Engine\SecretBox;

$dir = sys_get_temp_dir() . '/ami-' . bin2hex(random_bytes(6));
mkdir($dir, 0700);
putenv('SEDA_SANJ_CONFIG_KEY=' . $dir . '/config.key');
SecretBox::load(true);
$path = $dir . '/ami.sealed';
$manager = new class {
    public $row;
    function isExist_manager($name, $byName) { return $this->row !== null; }
    function get_manager($name, $byName) { return $this->row; }
    function add_manager($name, $secret, $deny, $permit, $read, $write) {
        $this->row = compact('name', 'secret', 'deny', 'permit', 'read', 'write') + ['manager_id' => 17];
        return true;
    }
    function del_manager($id) {
        if ($id !== 17) { throw new Exception('wrong manager'); }
        $this->row = null;
        return true;
    }
};
$sync = function ($enabled) use ($manager, $path) {
    return FreePbxAmi::sync($manager, $enabled, $path, 'file_put_contents');
};
try {
    if ($sync(false) || !$sync(true) || $sync(true)
        || $manager->row['permit'] !== '127.0.0.1/255.255.255.255'
        || $manager->row['deny'] !== '0.0.0.0/0.0.0.0'
        || $manager->row['read'] !== 'call' || $manager->row['write'] !== 'reporting'
        || $manager->row['secret'] !== FreePbxAmi::secret($path)
        || !SecretBox::isSealed(file_get_contents($path))) {
        throw new Exception('provisioning failed');
    }
    $original = $manager->row;
    $manager->row['write'] = 'all';
    foreach ([false, true] as $enabled) {
        try { $sync($enabled); throw new Exception('accepted changed permissions'); }
        catch (RuntimeException $expected) {}
    }
    $manager->row = $original;
    if (!$sync(false) || $manager->row || file_exists($path)) { throw new Exception('cleanup failed'); }
    $manager->row = $original;
    try { $sync(true); throw new Exception('adopted unmanaged account'); }
    catch (RuntimeException $expected) {}
    echo "FreePBX AMI lifecycle OK\n";
} finally {
    foreach (glob($dir . '/*') as $file) { unlink($file); }
    rmdir($dir);
}
