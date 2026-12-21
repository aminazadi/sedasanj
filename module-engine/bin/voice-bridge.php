<?php
declare(strict_types=1);

use Engine\Config;
use Engine\VoiceBridge;

if (PHP_SAPI !== 'cli') {
    exit(2);
}
require_once dirname(__DIR__) . '/autoload.php';

if ($argc > 2 || ($argc === 2 && $argv[1] !== '--once')) {
    fwrite(STDERR, "Usage: php voice-bridge.php [--once]\n");
    exit(2);
}
if (!function_exists('curl_init')) {
    fwrite(STDERR, "SS-DEP-1002 Install PHP cURL for CLI.\n");
    exit(2);
}
try {
    $cfg = @Config::load();
} catch (Throwable $e) {
    fwrite(STDERR, "SS-SVC-1001 Check module configuration and file permissions.\n");
    exit(2);
}

$once = $argc === 2;
$delay = 1;
while (true) {
    $ready = false;
    try {
        VoiceBridge::connect($cfg, static function () use (&$ready, &$delay): void {
            if (!$ready) {
                fwrite(STDOUT, "bridge:ok\n");
                $ready = true;
                $delay = 1;
            }
        }, $once);
        exit(0);
    } catch (RuntimeException $e) {
        fwrite(STDERR, $e->getMessage() . "\n");
        if ($once || $e->getCode() !== 0) {
            exit($e->getCode() ?: 1);
        }
        usleep(random_int(500000, 1000000) * $delay);
        $delay = min(60, $delay * 2);
    } catch (Throwable $e) {
        fwrite(STDERR, "SS-SVC-1003 Check PHP dependencies and module configuration.\n");
        exit(1);
    }
}
