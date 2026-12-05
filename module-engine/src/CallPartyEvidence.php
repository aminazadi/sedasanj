<?php

namespace Engine;

class CallPartyEvidence
{
    public static function endpoint(string $channel): ?string
    {
        // Endpoint IDs are install-defined: besides classic 2-4 digit extensions,
        // rows here carried a 10-digit one (9118584020). A cap of 8 digits made
        // every row of such a call "unresolvable" and the upload wait forever
        // with SS-UPL-1004.
        return preg_match('~^(?:PJSIP|SIP)/([0-9]{1,16})-[A-Za-z0-9]+$~i', $channel, $match)
            ? $match[1] : null;
    }

    public static function fromRows(array $rows, string $direction): array
    {
        return self::partiesFromRows($rows, $direction, static function (string $channel) {
            return self::endpoint($channel);
        });
    }

    /**
     * The numbered parties the CDR picked, or 'ambiguous' when the answer cannot be
     * pinned to one party on a side that matters for the direction.
     *
     * @return array{0:?string,1:?string} [origin, destination]; a side may be 'ambiguous'
     */
    public static function answeredEndpoints(array $rows, string $direction): array
    {
        return self::rowEndpoints($rows, $direction, static function (string $channel) {
            return self::endpoint($channel);
        });
    }

    /**
     * Same selection as answeredEndpoints(), with the caller's own endpoint rule, so
     * callers outside the PJSIP/SIP naming (DAHDI, Local, dialplan values) can still
     * resolve the numbered parties.
     *
     * @param callable(string):?string $number
     * @return array{0:?string,1:?string}
     */
    public static function rowEndpoints(array $rows, string $direction, callable $number): array
    {
        $origins = [];
        $destinations = [];
        foreach ($rows as $row) {
            if (strtoupper((string) ($row['disposition'] ?? '')) !== 'ANSWERED') {
                continue;
            }
            $origin = $number((string) ($row['channel'] ?? ''));
            $destination = $number((string) ($row['dstchannel'] ?? ''));
            if ($origin !== null) {
                $origins[$origin] = true;
            }
            if ($destination !== null) {
                $destinations[$destination] = true;
            }
        }

        $needsOrigin = $direction !== 'inbound';
        $needsDestination = $direction !== 'outbound';
        if (($needsOrigin && count($origins) > 1) || ($needsDestination && count($destinations) > 1)) {
            return ['ambiguous', 'ambiguous'];
        }
        // FreePBX's own src/dst columns are the authoritative parties for the
        // "from-internal" and "from-trunk" contexts this hook feeds. On a legacy
        // box the answered row keeps the destination in dst (SIP/206) while dstchannel
        // is empty, so the channel pass above finds nothing and the call waits forever.
        if ($needsOrigin && !$origins) {
            foreach ($rows as $row) {
                $candidate = self::number((string) ($row['src'] ?? ''));
                if ($candidate !== null) {
                    $origins[$candidate] = true;
                }
            }
        }
        if ($needsDestination && !$destinations) {
            foreach ($rows as $row) {
                $candidate = self::number((string) ($row['dst'] ?? ''));
                if ($candidate !== null) {
                    $destinations[$candidate] = true;
                }
            }
        }
        if (($needsOrigin && count($origins) > 1) || ($needsDestination && count($destinations) > 1)) {
            return ['ambiguous', 'ambiguous'];
        }
        return [
            $needsOrigin && $origins ? (string) array_key_first($origins) : null,
            $needsDestination && $destinations ? (string) array_key_first($destinations) : null,
        ];
    }

    /** Whether a value is a callable number (digits and dialing symbols with at least one digit). */
    private static function number($value): ?string
    {
        $text = trim((string) $value, "\"'");
        return preg_match('/^[0-9*#+]+$/', $text) === 1 && preg_match('/[0-9]/', $text) === 1
            ? $text
            : null;
    }

    /** Caller/dialed/agent numbers from the CDR rows of one call, or [] when nothing is certain. */
    public static function partiesFromRows(array $rows, string $direction, ?callable $number = null): array
    {
        $endpoints = $number === null
            ? self::answeredEndpoints($rows, $direction)
            : self::rowEndpoints($rows, $direction, $number);
        if (in_array('ambiguous', $endpoints, true)) {
            return ['pbx_evidence' => 'ambiguous'];
        }
        [$origin, $destination] = $endpoints;
        if ($origin === null && $destination === null) {
            return [];
        }
        return array_filter([
            'pbx_evidence' => 'cdr',
            'caller_extension' => $origin,
            'dialed_extension' => $destination,
            'agent_extension' => $direction === 'outbound' ? $origin : $destination,
        ], static function ($value) {
            return $value !== null;
        });
    }

    /**
     * The same row selection as lookup(), but every non-uniqueid row of the call is
     * accepted (no recording-file/stem match) and the caller decides what a party
     * number is. Used as the last resort of party resolution: a channel naming such
     * as DAHDI/g1/9121234567 or a plain dialplan value is still evidence.
     *
     * @param callable(string):?string $number
     */
    public static function lookupNumbers(string $uniqueId, string $direction, callable $number): array
    {
        if ($uniqueId === '' || !in_array($direction, ['inbound', 'outbound', 'internal'], true)) {
            return [];
        }
        try {
            [$db, $table] = Host\Factory::create()->cdr();
            if (!preg_match('/^[A-Za-z_][A-Za-z0-9_]*$/', $table)) {
                return [];
            }
            $statement = $db->prepare(
                'SELECT disposition, channel, dstchannel, src, dst, uniqueid FROM `' . $table
                . ' WHERE uniqueid = :uniqueid ORDER BY calldate LIMIT 51'
            );
            $statement->execute(['uniqueid' => $uniqueId]);
            $rows = $statement->fetchAll(\PDO::FETCH_ASSOC);
            if (count($rows) > 50) {
                return ['pbx_evidence' => 'ambiguous'];
            }
            return self::partiesFromRows($rows, $direction, $number);
        } catch (\Throwable $exc) {
            return [];
        }
    }

    /** True when the CDR has at least one row for the call. Diagnosis only. */
    public static function hasRows(string $uniqueId): bool
    {
        if ($uniqueId === '') {
            return false;
        }
        try {
            [$db, $table] = Host\Factory::create()->cdr();
            if (!preg_match('/^[A-Za-z_][A-Za-z0-9_]*$/', $table)) {
                return false;
            }
            $statement = $db->prepare('SELECT 1 FROM `' . $table . '` WHERE uniqueid = :uniqueid LIMIT 1');
            $statement->execute(['uniqueid' => $uniqueId]);
            return $statement->fetchColumn() !== false;
        } catch (\Throwable $exc) {
            return false;
        }
    }

    public static function lookup(string $uniqueId, string $filename, string $direction, ?int $started): array
    {
        if ($uniqueId === '' || !in_array($direction, ['inbound', 'outbound', 'internal'], true)) {
            return [];
        }
        try {
            [$db, $table] = Host\Factory::create()->cdr();
            if (!preg_match('/^[A-Za-z_][A-Za-z0-9_]*$/', $table)) {
                return [];
            }
            $filename = preg_replace('/^stereo_/', '', basename($filename));
            $stem = pathinfo($filename, PATHINFO_FILENAME);
            $root = $db->prepare('SELECT DISTINCT linkedid FROM `' . $table . '` WHERE uniqueid = :id LIMIT 2');
            $statement = $db->prepare(
                'SELECT disposition, channel, dstchannel, uniqueid, recordingfile, '
                . 'UNIX_TIMESTAMP(calldate) AS call_epoch FROM `' . $table
                . '` WHERE uniqueid = :uniqueid OR linkedid = :linkedid LIMIT 101'
            );
            for ($attempt = 0; $attempt < 3; $attempt++) {
                $root->execute(['id' => $uniqueId]);
                $linkedIds = array_values(array_filter($root->fetchAll(\PDO::FETCH_COLUMN)));
                if (count($linkedIds) > 1) {
                    return ['pbx_evidence' => 'ambiguous'];
                }
                $statement->execute(['uniqueid' => $uniqueId, 'linkedid' => $linkedIds[0] ?? $uniqueId]);
                $rows = $statement->fetchAll(\PDO::FETCH_ASSOC);
                if (count($rows) > 100) {
                    return ['pbx_evidence' => 'ambiguous'];
                }
                $matching = array_filter($rows, static function (array $row) use ($stem, $started, $uniqueId): bool {
                    $recordingStem = pathinfo(basename((string) $row['recordingfile']), PATHINFO_FILENAME);
                    $withinWindow = $started !== null && isset($row['call_epoch'])
                        && abs((int) $row['call_epoch'] - $started) <= 120;
                    return $stem !== '' && $recordingStem === $stem
                        && ($row['uniqueid'] === $uniqueId || $withinWindow);
                });
                if (!$matching) {
                    $matching = array_filter($rows, static function (array $row) use ($uniqueId): bool {
                        return $row['uniqueid'] === $uniqueId;
                    });
                }
                $evidence = self::fromRows($matching, $direction);
                if ($evidence) {
                    return $evidence;
                }
                if ($attempt < 2) {
                    usleep(250000);
                }
            }
        } catch (\Throwable $exc) {
            return [];
        }
        return [];
    }
}
