<?php
namespace Engine;

// Isolate CDR access while exercising mapping of real legacy failed-job metadata.
class AnsweredExtension
{
    public static function lookup(string $uniqueId): ?string
    {
        return $uniqueId === '1793426858.840' ? '219' : null;
    }
}

class CallPartyEvidence
{
    /** CDR rows the fallback row selection works on, keyed by uniqueid. */
    public static array $cdrRows = [
        // J: ten-digit endpoint ID (9118584020) — the 8-digit PJSIP rule used to reject it.
        '1793426858.910' => [['disposition' => 'ANSWERED', 'channel' => 'PJSIP/10018000152-00000001', 'dstchannel' => 'PJSIP/10018000164-00000002', 'uniqueid' => '1793426858.910']],
        // K: DAHDI trunk channels carry the number after the last slash.
        '1793426858.911' => [['disposition' => 'ANSWERED', 'channel' => 'DAHDI/g1/09121234567', 'dstchannel' => 'PJSIP/10018000099-00000003', 'uniqueid' => '1793426858.911']],
        // M: internal call, caller chose sub-1002, the CDR answered on the long extension.
        '1793426858.913' => [['disposition' => 'ANSWERED', 'channel' => 'PJSIP/1002-00000007', 'dstchannel' => 'PJSIP/9118584020-00000008', 'uniqueid' => '1793426858.913']],
        // L: two different answerers — nothing may be guessed from this.
        '1793426858.912' => [
            ['disposition' => 'ANSWERED', 'channel' => 'PJSIP/10018000099-00000004', 'dstchannel' => 'PJSIP/0101-00000005', 'uniqueid' => '1793426858.912'],
            ['disposition' => 'ANSWERED', 'channel' => 'PJSIP/10018000099-00000004', 'dstchannel' => 'PJSIP/0102-00000006', 'uniqueid' => '1793426858.912'],
        ],
    ];

    public static array $asked = [];

    /** The real class implements rowEndpoints/partiesFromRows; the fallback calls lookupNumbers(). */
    public static function lookupNumbers(string $uniqueId, string $direction, callable $number): array
    {
        self::$asked[] = $uniqueId;
        return self::parties(self::$cdrRows[$uniqueId] ?? [], $direction);
    }

    /** Copy of the real fromRows() so this test exercises the caller's number rule. */
    public static function parties(array $rows, string $direction): array
    {
        $origins = [];
        $destinations = [];
        foreach ($rows as $row) {
            if (strtoupper($row['disposition']) !== 'ANSWERED') {
                continue;
            }
            $origin = self::digits($row['channel']);
            $destination = self::digits($row['dstchannel']);
            if ($origin !== null) { $origins[$origin] = true; }
            if ($destination !== null) { $destinations[$destination] = true; }
        }
        $needsOrigin = $direction !== 'inbound';
        $needsDestination = $direction !== 'outbound';
        if (count($origins) > 1 || count($destinations) > 1) {
            return ['pbx_evidence' => 'ambiguous'];
        }
        $origin = $needsOrigin && $origins ? (string) array_key_first($origins) : null;
        $destination = $needsDestination && $destinations ? (string) array_key_first($destinations) : null;
        if ($origin === null && $destination === null) {
            return [];
        }
        return array_filter([
            'pbx_evidence' => 'cdr',
            'caller_extension' => $origin,
            'dialed_extension' => $destination,
            'agent_extension' => $direction === 'outbound' ? $origin : $destination,
        ], fn($v) => $v !== null);
    }

    public static function digits(string $channel): ?string
    {
        return preg_match('~(?:^|/)([0-9]{1,16})(?:-[A-Za-z0-9]+)?$~', $channel, $m) === 1 ? $m[1] : null;
    }

    public static function lookup(string $uniqueId, string $filename, string $direction, ?int $started): array
    {
        if ($uniqueId === '1793426858.900') {
            return [
                'pbx_evidence' => 'cdr',
                'caller_extension' => '0101',
                'dialed_extension' => '0203',
                'agent_extension' => '0203',
            ];
        }
        if ($uniqueId === '1793426858.901') {
            return ['pbx_evidence' => 'ambiguous'];
        }
        return [];
    }
}
require __DIR__ . '/../engine/src/IngestMapper.php';

$assert = function (bool $condition, string $message): void {
    if (!$condition) {
        throw new \RuntimeException($message);
    }
};

// A. Legacy inbound job: the dialplan label is replaced by the answered extension.
$metadata = [
    'uniqueid' => '1793426858.840', 'src' => '1001', 'dst' => 'recordcheck',
    'source_filename' => 'stereo_ins1001202610310937381793426858.840.wav',
];
$form = IngestMapper::toIngestForm($metadata);
$assert($form['dialed_number'] === '219', 'Legacy inbound job did not recover the answered destination');
$assert($form['agent_extension'] === '219', 'Legacy inbound job lost the answered extension');
$assert($form['direction'] === 'inbound', 'Legacy inbound job lost its direction');

// B. A numeric destination is never overwritten.
$metadata['dst'] = '1002';
$assert(IngestMapper::toIngestForm($metadata)['dialed_number'] === '1002', 'A valid destination was overwritten');

// C. An outbound label must not invent an inbound agent.
$metadata['dst'] = 'recordcheck';
$metadata['source_filename'] = 'stereo_out1001202610310937381793426858.840.wav';
$outbound = IngestMapper::toIngestForm($metadata);
$assert(!isset($outbound['agent_extension']), 'Outbound destination was inferred from an inbound channel');
$assert(!isset($outbound['dialed_number']), 'An outbound dialplan label was forwarded as a number');

// D. Extension-to-extension recordings keep both parties.
$internal = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.841', 'src' => '1001', 'dst' => '1002',
    'source_filename' => 'stereo_exten-1002-1001-20261031-093738-1793426858.841.wav',
]);
$assert(($internal['direction'] ?? '') === 'internal', 'Internal recording was not marked internal');
$assert($internal['dialed_number'] === '1002', 'Internal dialed extension was lost');
$assert($internal['caller_number'] === '1001', 'Internal caller extension was lost');

// E. A non-numeric label is resolved from CDR evidence, including the caller.
$fromCdr = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.900', 'src' => '09351234567', 'dst' => 'recordcheck',
    'direction' => 'inbound',
    'source_filename' => 'stereo_ins09351234567202611251200001793426858.900.wav',
]);
$assert($fromCdr['caller_number'] === '09351234567', 'The external caller number was replaced by an extension');
$assert($fromCdr['caller_extension'] === '0101', 'CDR caller extension was not used');
$assert($fromCdr['dialed_number'] === '0203', 'CDR dialed extension was not used');
$assert($fromCdr['agent_extension'] === '0203', 'CDR agent extension was not used');
$assert($fromCdr['pbx_evidence'] === 'cdr', 'CDR evidence was not labelled');

// F. Ambiguous CDR answers must not be guessed.
$ambiguous = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.901', 'src' => '09351234567', 'dst' => 'recordcheck',
    'direction' => 'inbound',
    'source_filename' => 'stereo_ins09351234567202611251200001793426858.901.wav',
]);
$assert(!isset($ambiguous['dialed_number']), 'An ambiguous CDR answer was guessed');
$assert($ambiguous['pbx_evidence'] === 'ambiguous', 'Ambiguity was not surfaced');

// G. Inbound calls fall back to the DID when the CDR has nothing.
$fromDid = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.902', 'src' => '09351234567', 'dst' => 'recordcheck',
    'from_did' => '02112345678', 'direction' => 'inbound',
    'source_filename' => 'stereo_ins09351234567202611251200001793426858.902.wav',
]);
$assert($fromDid['dialed_number'] === '02112345678', 'The inbound DID fallback was not used');
$assert($fromDid['pbx_evidence'] === 'direct', 'The DID fallback was not labelled direct');

// H. A non-numeric caller label is never forwarded as a phone number.
$labelCaller = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.903', 'src' => 'anonymous', 'dst' => '1002', 'direction' => 'inbound',
]);
$assert(!isset($labelCaller['caller_number']), 'A caller label was forwarded as a number');

// I. An unknown direction is dropped instead of being sent for a guaranteed 422.
$badDirection = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.904', 'src' => '1001', 'dst' => '1002', 'direction' => 'sideways',
]);
$assert(!isset($badDirection['direction']), 'An invalid direction was forwarded');

// J. A ten-digit endpoint ID (9118584020) is resolved from the CDR instead of
// waiting forever for a dialed number. Real shape of the stuck jobs.
$longId = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.910', 'src' => '10018000152', 'dst' => 'recordcheck',
    'direction' => 'inbound',
    'source_filename' => 'stereo_in-s-10018000152-20261205-143226-1793426858.910.wav',
]);
$assert($longId['dialed_number'] === '10018000164', 'A long endpoint ID was not resolved as the dialed party');
$assert($longId['caller_number'] === '10018000152', 'The captured caller was replaced');
$assert($longId['pbx_evidence'] === 'cdr', 'The CDR fallback was not labelled');

// K. A non-PJSIP channel (DAHDI trunk) still yields its number.
$dahdi = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.911', 'src' => '09121234567', 'dst' => 'recordcheck',
    'direction' => 'inbound',
]);
$assert($dahdi['dialed_number'] === '10018000099', 'A DAHDI-originated service call was not resolved');

// L. Two answerers: the CDR fallback must not pick one, so the call still waits.
$askedBefore = count(CallPartyEvidence::$asked);
$ambiguousCdr = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.912', 'src' => '09121234567', 'dst' => 'recordcheck',
    'direction' => 'inbound',
]);
$assert(count(CallPartyEvidence::$asked) > $askedBefore, 'The CDR fallback was not consulted');
$assert(!isset($ambiguousCdr['dialed_number']), 'An ambiguous CDR answer was guessed by the fallback');

// M. An internal call: the caller chooses sub-1002 and the CDR answers 9118584020.
// Only the CDR knows the answered internal, so the fallback must supply the dialed
// party for internal calls as well as for inbound.
$internalCdr = IngestMapper::toIngestForm([
    'uniqueid' => '1793426858.913', 'src' => '1002', 'dst' => 's',
    'direction' => 'internal',
    'source_filename' => 'stereo_in-s-1002-20261205-143226-1793426858.913.wav',
]);
$assert(($internalCdr['dialed_number'] ?? '') === '9118584020', 'An internal call was not resolved from the CDR');
$assert(($internalCdr['pbx_evidence'] ?? '') === 'cdr', 'The internal CDR fallback was not labelled');

echo "Ingest destination recovery passed.\n";
