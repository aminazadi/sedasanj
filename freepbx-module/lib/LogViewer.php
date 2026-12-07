<?php

namespace FreePBX\modules;

use Engine\Logger;

final class LogViewer
{
    const LEVELS = array('DEBUG' => 10, 'INFO' => 20, 'WARNING' => 30, 'ERROR' => 40);
    const MAX_BYTES = 2097152;
    const DEFAULT_LINES = 200;
    const MAX_LINES = 2000;
    const UNAVAILABLE = 'SS-SYS-1008';

    public static function read(array $query, $moduleFile, $asteriskDir, array $secrets)
    {
        $paths = array(
            'module' => $moduleFile,
            'asterisk' => $asteriskDir . '/full',
            'messages' => $asteriskDir . '/messages',
            'security' => $asteriskDir . '/security',
            'queue' => $asteriskDir . '/queue_log',
        );
        $source = isset($query['log_source']) && is_string($query['log_source'])
            && isset($paths[$query['log_source']]) ? $query['log_source'] : 'module';
        $level = isset($query['log_min_level']) && is_string($query['log_min_level'])
            && array_key_exists($query['log_min_level'], self::LEVELS) ? $query['log_min_level'] : 'ALL';
        if ($source === 'queue') {
            $level = 'ALL';
        }
        $limit = isset($query['log_max_lines']) && is_scalar($query['log_max_lines'])
            ? max(10, min(self::MAX_LINES, (int) $query['log_max_lines']))
            : self::DEFAULT_LINES;
        $path = $paths[$source];
        $snapshot = self::tail($path);
        $lines = $snapshot === false ? array() : self::matchingLines($snapshot, $source, $level);
        $lines = array_slice($lines, -$limit);
        if ($source === 'module' || $source === 'queue') {
            $lines = array_reverse($lines);
        }
        foreach ($lines as &$line) {
            // SIP traces can contain Digest credentials and channel configuration assignments.
            $line = preg_replace(
                '/(\b(?:(?:proxy-)?authorization|x-api-key|x-cbi-archive-password|md5secret|secret|password|passwd|api[_-]?key|token|archive[_-]password)\s*["\']?\s*(?::|=>|=)).*$/i',
                '$1 [REDACTED]',
                $line
            );
            $line = Logger::maskPhones(Logger::redact($line, $secrets));
            if (!preg_match('//u', $line)) {
                $line = htmlspecialchars_decode(htmlspecialchars($line, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'), ENT_QUOTES);
            }
        }
        unset($line);
        return array(
            'status' => true,
            'source' => $source,
            'path' => $path,
            'min_level' => $level,
            'max_lines' => $limit,
            'lines' => $lines,
            'count' => count($lines),
            'code' => $snapshot === false ? self::UNAVAILABLE : '',
        );
    }

    private static function tail($path)
    {
        if (!is_file($path) || !is_readable($path)) {
            return false;
        }
        $file = @fopen($path, 'rb');
        if ($file === false) {
            return false;
        }
        try {
            $stat = fstat($file);
            if ($stat === false) {
                return false;
            }
            if ($stat['size'] === 0) {
                return '';
            }
            $offset = max(0, $stat['size'] - self::MAX_BYTES);
            if ($offset > 0) {
                if (fseek($file, $offset - 1) !== 0) {
                    return false;
                }
                if (fgetc($file) !== "\n") {
                    $partial = fgets($file, self::MAX_BYTES + 1);
                    if ($partial === false || substr($partial, -1) !== "\n") {
                        return '';
                    }
                    $offset += strlen($partial);
                }
            }
            $length = $stat['size'] - $offset;
            return $length > 0 ? stream_get_contents($file, $length) : '';
        } finally {
            fclose($file);
        }
    }

    private static function matchingLines($snapshot, $source, $level)
    {
        $lines = explode("\n", rtrim($snapshot, "\r\n"));
        $matched = array();
        $severity = 0;
        foreach ($lines as $line) {
            if ($source === 'module') {
                $severity = preg_match('/^\S+\s+\S+\s+\[\d+\]\s+(DEBUG|INFO|WARNING|ERROR)\s/', $line, $match)
                    ? self::LEVELS[$match[1]] : 0;
            } elseif (preg_match('/^\[[^\]]+\]\s+([A-Z]+)(?=\[|\s|:)/', $line, $match)) {
                $severity = array_key_exists($match[1], self::LEVELS) ? self::LEVELS[$match[1]] : self::LEVELS['INFO'];
            } elseif (isset($line[0]) && $line[0] === '{') {
                $record = json_decode($line, true);
                if (isset($record['level']) && is_string($record['level'])) {
                    $recordLevel = strtoupper($record['level']);
                    $severity = array_key_exists($recordLevel, self::LEVELS) ? self::LEVELS[$recordLevel] : self::LEVELS['INFO'];
                }
            }
            if ($line !== '' && ($level === 'ALL' || $severity >= self::LEVELS[$level])) {
                $matched[] = rtrim($line, "\r");
            }
        }
        return $matched;
    }
}
