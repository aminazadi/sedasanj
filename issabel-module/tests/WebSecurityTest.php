<?php
require __DIR__ . '/../lib/Web.php';
$_SESSION = array();
$token = SedaSanjWeb::token();
if (strlen($token) !== 64 || !SedaSanjWeb::valid($token) || SedaSanjWeb::valid('') || SedaSanjWeb::valid(str_repeat('a', 64))) { throw new Exception('CSRF validation failed'); }
require_once __DIR__ . '/../lib/Process.php';
$output = SedaSanjProcess::run(array(PHP_BINARY, '-r', 'echo stream_get_contents(STDIN);'), 'input with $() and quotes', 3);
if ($output !== 'input with $() and quotes') { throw new Exception('stdin must be literal'); }
$exit = 0;
$output = SedaSanjProcess::run(array(PHP_BINARY, '-r', 'echo "partial"; exit(1);'), '', 3, $exit);
if ($output !== 'partial' || $exit !== 1) { throw new Exception('Non-zero exit must be captured when requested'); }
// Issabel's /admin/.htaccess blocks direct module PHP: the page must hand the
// official config.php handler URL to the browser.
$page = file_get_contents(__DIR__ . '/../page.recuploader.php');
if (strpos($page, 'handler=file') === false || strpos($page, 'data-ajax') === false) {
    throw new Exception('Management AJAX must use the config.php handler URL');
}
try { SedaSanjProcess::run(array(PHP_BINARY, '-r', 'sleep(3);'), '', 0.1); throw new Exception('timeout was not enforced'); }
catch (Exception $exception) { if ($exception->getMessage() !== 'SS-SYS-1011') { throw $exception; } }
echo "Legacy bridge and CSRF passed\n";
