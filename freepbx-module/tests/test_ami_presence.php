<?php
declare(strict_types=1);

use Engine\AmiPresence;

require_once dirname(__DIR__, 2) . '/module-engine/autoload.php';

[$local, $pbx] = stream_socket_pair(STREAM_PF_UNIX, STREAM_SOCK_STREAM, 0);
stream_set_blocking($local, false);
stream_set_timeout($pbx, 1);
$presence = new AmiPresence('ext-local,custom-hints');
$socket = new ReflectionProperty(AmiPresence::class, 'socket');
$socket->setAccessible(true);
$socket->setValue($presence, $local);
fwrite($pbx, "Response: Success\r\nActionID: login\r\n\r\n");
if ($presence->tick() !== null || fread($pbx, 1024) !== "Action: ExtensionStateList\r\nActionID: hints\r\n\r\n") {
    throw new LogicException('Expected hint request after login');
}
$event = "Event: ExtensionStatus\r\nContext: ext-local\r\nExten: 001\r\nStatus: 9\r\nCallerIDNum: private\r\n\r\n";
fwrite($pbx, str_replace(['ext-local', '001'], ['other', '102'], $event) . str_replace('001', '*99', $event) . substr($event, 0, 30));
if ($presence->tick() !== null) {
    throw new LogicException('Partial list must never be published');
}
fwrite($pbx, substr($event, 30) . "Event: ExtensionStateListComplete\r\nActionID: hints\r\n\r\n");
if ($presence->tick() !== [['extension' => '001', 'status' => 9]] || strpos(fread($pbx, 1024), 'Action: Ping') !== 0) {
    throw new LogicException('Wrong snapshot, extra fields or missing ping');
}
fwrite($pbx, "Response: Success\r\nActionID: ping\r\nPing: Pong\r\n\r\n" . str_replace('Status: 9', 'Status: 0', $event));
if ($presence->tick() !== null) {
    throw new LogicException('Expected throttling');
}
$next = new ReflectionProperty(AmiPresence::class, 'next');
$next->setAccessible(true);
$next->setValue($presence, 0.0);
if ($presence->tick() !== [['extension' => '001', 'status' => 0]]) {
    throw new LogicException('Live event was lost');
}
$custom = str_replace(['ext-local', '001'], ['custom-hints', '102'], $event);
fwrite($pbx, $custom);
$next->setValue($presence, 0.0);
if ($presence->tick() !== [['extension' => '001', 'status' => 0], ['extension' => '102', 'status' => 9]]) {
    throw new LogicException('Configured hint context was lost');
}
fwrite($pbx, str_replace('Status: 9', 'Status: -2', $custom));
$next->setValue($presence, 0.0);
if ($presence->tick() !== [['extension' => '001', 'status' => 0]]) {
    throw new LogicException('Removed extension stayed in presence');
}
// Exercise a presence POST while the Engine.IO GET remains outstanding.
$server = stream_socket_server('tcp://127.0.0.1:0');
$address = stream_socket_get_name($server, false);
$fixture = <<<'PHP'
$server = fopen('php://fd/3', 'r+');
$get = stream_socket_accept($server, 3);
$post = stream_socket_accept($server, 3);
stream_set_timeout($post, 2);
$length = 0;
while (($line = fgets($post)) && $line !== "\r\n") {
    if (stripos($line, 'Content-Length:') === 0) $length = (int) substr($line, 15);
}
if (!$length || fread($post, $length) !== '42/pbx,["bridge:presence",{"states":[{"extension":"001","status":8}]}]') exit(1);
fwrite($post, "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK");
fwrite($get, "HTTP/1.1 200 OK\r\nContent-Length: 1\r\n\r\n2");
PHP;
$child = proc_open([PHP_BINARY, '-r', $fixture], [3 => $server], $pipes);
fwrite($pbx, str_replace('Status: 9', 'Status: 8', $event));
$next->setValue($presence, 0.0);
$request = new ReflectionMethod(Engine\VoiceBridge::class, 'request');
$request->setAccessible(true);
if ($request->invoke(null, 'http://' . $address, [], null, 6000, $presence) !== '2' || proc_close($child) !== 0) {
    throw new LogicException('Concurrent presence failed');
}
fclose($server);
fclose($pbx);
if ($presence->tick() !== [] || $presence->tick() !== null) {
    throw new LogicException('Disconnect must clear states and back off');
}
if (AmiPresence::normalizeContexts(' ext-local, custom-hints ') !== 'ext-local,custom-hints') {
    throw new LogicException('Context normalization failed');
}
foreach (['', 'ext-local,ext-local', 'bad context', 'a,b,c,d,e,f,g,h,i'] as $invalid) {
    try {
        AmiPresence::normalizeContexts($invalid);
        throw new LogicException('Invalid contexts accepted');
    } catch (RuntimeException $e) {
        if (strpos($e->getMessage(), 'SS-CFG-1003') !== 0) { throw $e; }
    }
}
[$emptyLocal, $emptyPbx] = stream_socket_pair(STREAM_PF_UNIX, STREAM_SOCK_STREAM, 0);
stream_set_blocking($emptyLocal, false);
stream_set_timeout($emptyPbx, 1);
$empty = new AmiPresence();
$socket->setValue($empty, $emptyLocal);
fwrite($emptyPbx, "Response: Success\r\nActionID: login\r\n\r\n");
$empty->tick();
fwrite($emptyPbx, "Event: ExtensionStateListComplete\r\nActionID: hints\r\n\r\n");
if ($empty->tick() !== [] || $empty->tick() !== null) {
    throw new LogicException('Empty snapshot must be valid and must not reconnect');
}
fclose($emptyPbx);
$empty->tick();
echo "AMI presence tests passed\n";
