<?php

require __DIR__ . '/../engine/autoload.php';

use Engine\RecordingDirection;

foreach ([
    ['from-internal', 'in-100-1.1', 'internal'],
    ['from-internal', 'out-100-1.1', 'outbound'],
    ['from-trunk', 'out-100-1.1', 'inbound'],
    ['from-did', 'src-100-1.1', 'inbound'],
    ['ext-local', 'in-100-1.1', 'internal'],
    ['ext-queues', 'q-100-1.1', ''],
    ['from-queue', 'in-100-1.1', 'inbound'],
    ['custom', 'out-100-1.1', 'outbound'],
    ['', 'exten-100-1.1', 'internal'],
    ['x', 'in-100-1.1', 'internal'],
] as [$context, $filename, $expected]) {
    if (RecordingDirection::resolve($context, $filename) !== $expected) {
        throw new RuntimeException("Unexpected direction for {$context}: {$filename}");
    }
}

echo "Recording direction passed.\n";
