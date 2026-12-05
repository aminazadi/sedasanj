<?php

require __DIR__ . '/../engine/src/CallPartyEvidence.php';

use Engine\CallPartyEvidence;

$answered = [
    'disposition' => 'ANSWERED',
    'channel' => 'PJSIP/provider-000001ab',
    'dstchannel' => 'PJSIP/0101-000001ac',
];
$anotherAgent = array_replace($answered, ['dstchannel' => 'PJSIP/102-000001ad']);
$noAnswer = array_replace($anotherAgent, ['disposition' => 'NO ANSWER']);
if (CallPartyEvidence::fromRows([$answered, $noAnswer], 'inbound') !== [
    'pbx_evidence' => 'cdr', 'dialed_extension' => '0101', 'agent_extension' => '0101',
]) {
    throw new RuntimeException('An unanswered ring group member displaced the answering endpoint');
}
if (CallPartyEvidence::fromRows([$answered, $anotherAgent], 'inbound') !== [
    'pbx_evidence' => 'ambiguous',
]) {
    throw new RuntimeException('A transfer with two plausible answerers was resolved arbitrarily');
}
$outbound = array_replace($answered, ['channel' => 'SIP/0101-000001ab', 'dstchannel' => 'PJSIP/provider-000001ac']);
if ((CallPartyEvidence::fromRows([$outbound], 'outbound')['caller_extension'] ?? null) !== '0101') {
    throw new RuntimeException('Outbound attribution did not use the originating channel');
}
$internal = array_replace($answered, ['channel' => 'PJSIP/102-000001ab']);
$parties = CallPartyEvidence::fromRows([$internal], 'internal');
if (($parties['caller_extension'] ?? null) !== '102' || ($parties['dialed_extension'] ?? null) !== '0101') {
    throw new RuntimeException('An internal recording must retain both endpoints');
}
// Install-defined endpoint IDs: ten digits (seen on a live PBX) and one digit
// are legal; the call detail suffix carries both the 8-hex and 8-digit forms.
$longId = array_replace($answered, [
    'channel' => 'PJSIP/9118584020-000000a1',
    'dstchannel' => 'PJSIP/1002-000000a2',
]);
if (CallPartyEvidence::fromRows([$longId], 'inbound') !== [
    'pbx_evidence' => 'cdr', 'dialed_extension' => '1002', 'agent_extension' => '1002',
]) {
    throw new RuntimeException('A ten-digit endpoint ID was rejected and left the call unresolvable');
}
if (CallPartyEvidence::endpoint('PJSIP/7-00000001') !== '7') {
    throw new RuntimeException('A one-digit extension was rejected');
}
if (CallPartyEvidence::endpoint('PJSIP/provider-000001ab') !== null) {
    throw new RuntimeException('A trunk without a numbered endpoint was accepted as an extension');
}
// The row selection is reusable with another channel-number rule (DAHDI trunks),
// and an empty selection is [] so the upload still waits instead of guessing.
// Inbound needs no origin, so a DAHDI trunk channel on the caller side is fine as is;
// internal calls do need one and take it from the caller's rule.
$dahdi = [['disposition' => 'ANSWERED', 'channel' => 'DAHDI/g1/09121234567', 'dstchannel' => 'PJSIP/0203-000000a3']];
$dahdiRule = static function ($channel) {
    return preg_match('~/([0-9]+)$~', $channel, $m) === 1 ? $m[1] : null;
};
// (The rule below is the real PJSIP/SIP one, so the trunk channel stays unresolved
// there — which is exactly why IngestMapper needs its own channel-number rule.)
if (CallPartyEvidence::rowEndpoints($dahdi, 'internal', $dahdiRule) !== ['09121234567', null]) {
    throw new RuntimeException('The reusable row selection ignored the caller\'s number rule');
}
if (CallPartyEvidence::rowEndpoints($dahdi, 'inbound', $dahdiRule) !== [null, null]) {
    throw new RuntimeException('A trunk channel was taken for an extension by the PJSIP rule');
}
if (CallPartyEvidence::rowEndpoints([$noAnswer], 'outbound', static function ($channel) {
    return CallPartyEvidence::endpoint($channel);
}) !== [null, null]) {
    throw new RuntimeException('An unanswered row produced a party');
}
// A legacy SIP box (from-internal/from-trunk) keeps the parties in the src/dst
// columns: on the answered row dstchannel is empty but dst holds the dialed number,
// and channel is the caller. The channel pass alone finds nothing, so the src/dst
// fallback must supply both sides.
$legacySip = [
    'disposition' => 'ANSWERED',
    'channel' => 'SIP/208-00000001',
    'dstchannel' => '',
    'src' => '208',
    'dst' => '206',
];
if (CallPartyEvidence::fromRows([$legacySip], 'internal') !== [
    'pbx_evidence' => 'cdr', 'caller_extension' => '208', 'dialed_extension' => '206', 'agent_extension' => '206',
]) {
    throw new RuntimeException('The src/dst fallback did not resolve a legacy SIP call');
}
// A dialplan label in dst must never be taken as a number by the fallback.
$labelDst = ['disposition' => 'ANSWERED', 'channel' => '', 'dstchannel' => '', 'src' => '208', 'dst' => 'recordcheck'];
if (CallPartyEvidence::fromRows([$labelDst], 'internal')['dialed_extension'] ?? null !== null) {
    throw new RuntimeException('A dialplan label in dst was taken for a number');
}
echo "Call party evidence passed.\n";
