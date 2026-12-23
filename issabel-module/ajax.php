<?php
/*
 * Authenticated management endpoint. On Issabel it is reached through the
 * official handler URL /admin/config.php?handler=file&module=recuploader&file=ajax.php
 * because /admin/.htaccess only serves allow-listed file types. The legacy
 * direct path still works on hosts without that restriction.
 */
ob_start();
$admin = dirname(dirname(__DIR__)); $root = dirname($admin);
require_once __DIR__ . '/lib/IssabelAuth.php';
if (!defined('ISSABELPBX_IS_AUTH')) {
    if (SedaSanjIssabelAuth::integrated($root)) { SedaSanjIssabelAuth::session($admin); }
    chdir($admin);
    $bootstrap = is_file('/etc/issabelpbx.conf') ? '/etc/issabelpbx.conf' : '/etc/asterisk/issabelpbx.conf';
    if (!is_file($bootstrap)) { ob_end_clean(); header('HTTP/1.1 500 Internal Server Error'); exit; }
    $bootstrap_settings['issabelpbx_auth'] = false;
    require $bootstrap;
}
require_once __DIR__ . '/lib/Web.php';
ob_end_clean();
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
SedaSanjWeb::authorize();
if ($_SERVER['REQUEST_METHOD'] !== 'POST' || !SedaSanjWeb::valid(isset($_POST['csrf']) ? $_POST['csrf'] : '')) {
    header('HTTP/1.1 403 Forbidden'); echo json_encode(array('ok' => false, 'code' => 'SS-CFG-1003')); exit;
}
$payload = isset($_POST['payload']) ? $_POST['payload'] : '';
if (!is_string($payload) || strlen($payload) > 65536) { header('HTTP/1.1 400 Bad Request'); exit; }
$request = json_decode($payload, true);
if (!is_array($request)) { header('HTTP/1.1 400 Bad Request'); exit; }
try {
    $result = SedaSanjWeb::call($request);
    echo $result !== '' ? $result : json_encode(array('ok' => false, 'code' => 'SS-SYS-1011', 'message' => 'فعال‌سازی و مسیر PHP موتور را بررسی کنید.'));
} catch (Exception $error) {
    echo json_encode(array('ok' => false, 'code' => 'SS-SYS-1011', 'message' => 'فعال‌سازی و مسیر PHP موتور را بررسی کنید.'));
}
