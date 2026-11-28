<?php
// Issabel settings: only the archive formats the engine can produce (wav, gsm)
// may be accepted; mp3/ogg/opus used to pass validation and then fail every
// upload at runtime.
require __DIR__ . '/../engine/autoload.php';

use Engine\IssabelSettings;

$fail = function ($m) { fwrite(STDERR, "FAIL: $m\n"); exit(1); };
$defaults = IssabelSettings::defaults();

$cfg = IssabelSettings::validate(['archive' => ['format' => 'gsm']], $defaults);
if ($cfg['archive']['format'] !== 'gsm') { $fail('gsm should be accepted'); }

foreach (['mp3', 'ogg', 'opus'] as $format) {
	try {
		IssabelSettings::validate(['archive' => ['format' => $format]], $defaults);
	} catch (RuntimeException $exc) {
		if ($exc->getMessage() !== 'SS-CFG-1003') { $fail("{$format} raised the wrong code: " . $exc->getMessage()); }
		continue;
	}
	$fail("{$format} was accepted but transcodeArchive() cannot produce it");
}

echo "OK IssabelArchiveFormatTest\n";
