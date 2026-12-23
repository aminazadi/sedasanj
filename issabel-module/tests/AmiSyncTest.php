<?php
require __DIR__ . '/../engine/autoload.php';

use Engine\SecretBox;

$root = sys_get_temp_dir() . '/sj-ami-' . bin2hex(random_bytes(4));
mkdir($root, 0700, true);
$manager = $root . '/manager.conf';
$custom = $root . '/manager_custom.conf';
$sealed = $root . '/ami.sealed';
$state = $root . '/ami-state.json';
$backups = $root . '/ami-backups';
$key = $root . '/config.key';
putenv('SEDA_SANJ_CONFIG_KEY=' . $key);
file_put_contents($manager, "[general]\nenabled = yes\nport = 5038\nbindaddr = 127.0.0.1\n");
file_put_contents($sealed, SecretBox::load(true)->seal(bin2hex(random_bytes(24))));

function ami_run(string $action, array $env, int &$code): string
{
    $script = realpath(__DIR__ . '/../bin/ami-sync.php');
    $command = '';
    foreach ($env as $name => $value) { $command .= $name . '=' . escapeshellarg($value) . ' '; }
    $command .= escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg($script) . ' ' . escapeshellarg($action) . ' 2>&1';
    $output = array();
    exec($command, $output, $code);
    return implode("\n", $output);
}

$env = array(
    'SEDA_SANJ_CONFIG_KEY' => $key,
    'SJ_AMI_MANAGER' => $manager,
    'SJ_AMI_CUSTOM' => $custom,
    'SJ_AMI_SEALED' => $sealed,
    'SJ_AMI_STATE' => $state,
    'SJ_AMI_BACKUP_DIR' => $backups,
    'SJ_AMI_SKIP_RELOAD' => '1',
    'SJ_AMI_SKIP_LOGIN' => '1',
);

try {
    $code = 0;
    $output = ami_run('sync', $env, $code);
    $text = (string) file_get_contents($manager);
    if ($code !== 0) { throw new Exception('AMI sync failed: ' . $output); }
    foreach (array('[sedasanj_presence]', 'deny = 0.0.0.0/0.0.0.0', 'permit = 127.0.0.1/255.255.255.255', 'read = call', 'write = reporting', 'secret = ') as $needle) {
        if (strpos($text, $needle) === false) { throw new Exception('AMI block is missing ' . $needle); }
    }
    $secret = SecretBox::load()->open((string) file_get_contents($sealed));
    if (strpos($text, 'secret = ' . $secret . "\n") === false) { throw new Exception('AMI block must contain the sealed secret'); }
    if (!is_file($state)) { throw new Exception('AMI state file was not written'); }

    // Idempotent: a second sync must not duplicate the block.
    ami_run('sync', $env, $code);
    if ($code !== 0 || substr_count((string) file_get_contents($manager), '; BEGIN SedaSanj presence') !== 1) {
        throw new Exception('AMI sync must be idempotent');
    }

    $status = ami_run('status', $env, $code);
    $parsed = json_decode(trim($status), true);
    if ($code !== 0 || !is_array($parsed) || empty($parsed['present']) || !empty($parsed['conflict'])) {
        throw new Exception('AMI status must report the managed account');
    }

    // A manual edit must not be overwritten or removed silently.
    $edited = str_replace('read = call', 'read = call,reporting', (string) file_get_contents($manager));
    file_put_contents($manager, $edited);
    ami_run('sync', $env, $code);
    if ($code === 0) { throw new Exception('AMI sync accepted an edited managed block'); }
    ami_run('remove', $env, $code);
    if ($code === 0) { throw new Exception('AMI remove accepted an edited managed block'); }
    file_put_contents($manager, $text);

    $output = ami_run('remove', $env, $code);
    clearstatcache(true, $state);
    $blockLeft = strpos((string) file_get_contents($manager), '[sedasanj_presence]') !== false;
    if ($code !== 0 || $blockLeft || is_file($state)) {
        throw new Exception('AMI remove must delete only the managed block and its state: exit=' . $code . ' block=' . var_export($blockLeft, true) . ' state=' . var_export(is_file($state), true) . ' ' . $output);
    }

    // A conflicting hand-written account must block sync.
    file_put_contents($manager, "[general]\nenabled = yes\n[sedasanj_presence]\nsecret = foreign\n");
    ami_run('sync', $env, $code);
    if ($code === 0) { throw new Exception('AMI sync accepted a conflicting account'); }
    file_put_contents($manager, "[general]\nenabled = yes\n");

    // Duplicate markers must be refused.
    file_put_contents($manager, "[general]\nenabled = yes\n; BEGIN SedaSanj presence (managed)\n; END SedaSanj presence (managed)\n; BEGIN SedaSanj presence (managed)\n; END SedaSanj presence (managed)\n");
    ami_run('sync', $env, $code);
    if ($code === 0) { throw new Exception('AMI sync accepted duplicate markers'); }

    // manager_custom.conf is preferred only when manager.conf includes it.
    file_put_contents($manager, "[general]\nenabled = yes\n#include manager_custom.conf\n");
    file_put_contents($custom, "[general]\n");
    ami_run('sync', $env, $code);
    if ($code !== 0 || strpos((string) file_get_contents($custom), '[sedasanj_presence]') === false
        || strpos((string) file_get_contents($manager), '[sedasanj_presence]') !== false) {
        throw new Exception('AMI sync must use the included manager_custom.conf');
    }
    ami_run('remove', $env, $code);
    if ($code !== 0) { throw new Exception('AMI remove failed for manager_custom.conf'); }

    // A missing sealed credential must fail before touching any file.
    unlink($sealed);
    $before = (string) file_get_contents($manager);
    ami_run('sync', $env, $code);
    if ($code === 0 || (string) file_get_contents($manager) !== $before) { throw new Exception('AMI sync must require the sealed credential'); }
} finally {
    foreach (array($manager, $custom, $sealed, $state, $key) as $file) { @unlink($file); }
    foreach (glob($backups . '/*') ?: array() as $file) { @unlink($file); }
    @rmdir($backups);
    @unlink($root . '/ami.lock');
    @rmdir($root);
}
