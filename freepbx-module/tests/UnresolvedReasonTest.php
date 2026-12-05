<?php
namespace Engine;

// Diagnosis only: these helpers are what the SS-UPL-1004 log line now reports.
class CallPartyEvidence
{
    public static array $calls = [];

    public static function hasRows(string $uniqueId): bool
    {
        self::$calls[] = $uniqueId;
        return $uniqueId === '1793426858.920';
    }

    public static function lookupNumbers(string $uniqueId, string $direction, callable $number): array
    {
        return [];
    }
}
require __DIR__ . '/../engine/src/IngestMapper.php';

$assert = function (bool $condition, string $message): void {
    if (!$condition) {
        throw new \RuntimeException($message);
    }
};

// 1. A "src-" filename with no direction: the CDR fallback was never consulted.
$srcOnly = [
    'uniqueid' => '1793426858.920', 'src' => '10018000152', 'dst' => 's',
    'source_filename' => 'stereo_src-10018000152-20261205-143226-1793426858.920.wav',
];
$assert(IngestMapper::unresolvedReason($srcOnly) === 'no_direction', 'A directionless call was not reported as such');
$assert(CallPartyEvidence::$calls === [], 'The CDR was consulted for a call without a direction');

// 2. An explicit direction and a CDR row that yields no answered party.
$noNumbers = ['uniqueid' => '1793426858.920', 'direction' => 'internal', 'source_filename' => 'x.wav'];
$assert(IngestMapper::unresolvedReason($noNumbers) === 'cdr_has_no_numbers', 'A CDR without numbers was misreported');

// 3. A direction but no CDR row at all (purged call, CDR disabled).
$noRow = ['uniqueid' => '1793426858.921', 'direction' => 'internal'];
$assert(IngestMapper::unresolvedReason($noRow) === 'no_cdr_row', 'A call without a CDR row was misreported');

// 4. The direction may come from the filename: "exten-" means the CDR was consulted.
$fromName = [
    'uniqueid' => '1793426858.920',
    'source_filename' => 'stereo_exten-1002-1001-20261205-143226-1793426858.920.wav',
];
$assert(IngestMapper::unresolvedReason($fromName) === 'cdr_has_no_numbers', 'The filename direction was ignored');

echo "Unresolved reason passed.\n";
