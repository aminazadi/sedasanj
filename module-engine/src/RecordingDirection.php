<?php

namespace Engine;

final class RecordingDirection
{
    public static function resolve(string $context, string $filename): string
    {
        $parts = explode('-', $filename, 2);
        $prefix = isset($parts[1]) ? $parts[0] : '';
        $filenameDirection = ['in' => 'inbound', 'out' => 'outbound', 'exten' => 'internal'][$prefix] ?? '';
        $contextDirection = [
            'i' => 'inbound',
            'o' => 'outbound',
            'x' => 'internal',
            'inbound' => 'inbound',
            'outbound' => 'outbound',
            'internal' => 'internal',
            'from-trunk' => 'inbound',
            'from-did' => 'inbound',
            'ext-did' => 'inbound',
            'ext-local' => 'internal',
        ][$context] ?? '';

        if ($context === 'from-internal') {
            // Outbound routes also originate in from-internal.
            return $filenameDirection === 'outbound' ? 'outbound' : 'internal';
        }
        // Queue contexts alone cannot distinguish an external caller from an extension.
        return $contextDirection !== '' ? $contextDirection : $filenameDirection;
    }
}
