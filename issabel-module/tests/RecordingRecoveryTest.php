<?php

require __DIR__ . '/../../module-engine/autoload.php';

use Engine\IssabelRecording;

$recover = new ReflectionMethod(IssabelRecording::class, 'recoveryArgs');
$recover->setAccessible(true);
$ordinary = $recover->invoke(null, '/monitor', 'out-100-200-20261206-090000-123.4');
if (array_slice($ordinary, 3, 3) !== ['123.4', '200', '100']) {
    throw new RuntimeException('Expected caller and dialed party for an unambiguous filename');
}
$ambiguous = $recover->invoke(null, '/monitor', 'in-route-1-200-20261206-090000-123.5');
if (array_slice($ambiguous, 3, 3) !== ['123.5', '', '']) {
    throw new RuntimeException('Ambiguous parties must be resolved by CDR');
}
if ($recover->invoke(null, '/monitor', 'in-100-200-20261206-090000-123...5') !== null) {
    throw new RuntimeException('Malformed unique ID was accepted');
}

$copy = new ReflectionMethod(IssabelRecording::class, 'copyRecording');
$copy->setAccessible(true);
$directory = sys_get_temp_dir() . '/sj-recovery-' . bin2hex(random_bytes(8));
mkdir($directory);
try {
    $sourceName = new ReflectionMethod(IssabelRecording::class, 'sourceName');
    $sourceName->setAccessible(true);
    $sources = new ReflectionMethod(IssabelRecording::class, 'recordingSources');
    $sources->setAccessible(true);
    $raw = 'in-name@host-123.4';
    $filtered = 'in-namehost-123.4';
    $recordings = [
        '' => $directory . '/' . $raw . '.wav',
        'recv_' => $directory . '/recv_' . $filtered . '.wav',
        'trans_' => $directory . '/trans_' . $raw . '.wav',
    ];
    try {
        foreach ($recordings as $recording) {
            file_put_contents($recording, 'fixture');
        }
        if ($sourceName->invoke(null, $directory, $filtered, '123.4') !== $raw
            || $sources->invoke(null, $directory, $raw) !== $recordings) {
            throw new RuntimeException('The original mix and filtered or legacy legs must be matched together');
        }
    } finally {
        foreach ($recordings as $recording) {
            unlink($recording);
        }
    }

    $source = $directory . '/original.wav';
    $destination = $directory . '/staged.wav';
    file_put_contents($source, 'fixture');
    $copy->invoke(null, $source, $destination);
    if (file_get_contents($destination) !== 'fixture' || !is_file($source)) {
        throw new RuntimeException('Copy did not preserve the source and staged bytes');
    }
    unlink($destination);
    mkdir($destination);
    try {
        $copy->invoke(null, $source, $destination);
        throw new RuntimeException('Expected the blocked destination to fail');
    } catch (RuntimeException $error) {
        if (strpos($error->getMessage(), 'SS-STG-1001:') !== 0
            || file_get_contents($source) !== 'fixture' || glob($directory . '/*.part')) {
            throw $error;
        }
    }
} finally {
    @rmdir($destination);
    if (is_file($destination)) {
        unlink($destination);
    }
    unlink($source);
    rmdir($directory);
}

echo "Issabel recovery tests passed.\n";
