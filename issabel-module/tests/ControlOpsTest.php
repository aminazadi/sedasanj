<?php
require __DIR__ . '/../bin/control.php';

$failure = sj_failure(new RuntimeException('SS-EXT-1002'));
if ($failure['ok'] !== false || $failure['code'] !== 'SS-EXT-1002'
    || strpos($failure['help'], 'SS-EXT-1002') === false || $failure['message'] === '') {
    throw new Exception('Failure payload must carry code, action and help URL');
}
if (strpos(sj_action('SS-CDR-1002'), 'unanswered') === false) {
    throw new Exception('CDR action must name the fix');
}
$parsed = array(
    'endpoint' => 'https://api.example.com/v1/ingest/calls', 'api_key' => 'sk_live_x',
    'auth_header' => 'Authorization', 'auth_scheme' => 'Bearer', 'archive_password' => '', 'verify_tls' => '1',
    'timeout_seconds' => '30', 'immediate_retries' => '2', 'upload_format' => 'gzip',
    'on_success' => 'move', 'move_dir' => '/var/spool/asterisk-recording-uploader/uploaded',
    'archive_format' => 'wav', 'filename_pattern' => '^x$', 'exclude_patterns' => '^recv_',
    'min_file_age_seconds' => '3', 'max_retries' => '100', 'retry_base_seconds' => '30',
    'retry_max_seconds' => '3600', 'credit_retry_seconds' => '3600', 'sweep_interval_seconds' => '300',
    'stale_processing_seconds' => '600', 'retention_days' => '90', 'missed_calls_enabled' => '0',
    'missed_calls_poll_interval_seconds' => '30', 'voicemail_enabled' => '0',
    'voicemail_spool_dir' => '/var/spool/asterisk/voicemail', 'voicemail_folders' => 'INBOX',
    'voicemail_mailbox_filter' => '', 'voicemail_backfill' => '0',
    'voicemail_sweep_interval_seconds' => '60', 'voicemail_audio_preference' => 'wav', 'log_level' => 'INFO',
);
$settings = sj_settings_from_profile($parsed);
if ($settings['general']['verify_tls'] !== true
    || $settings['state']['exclude_patterns'] !== '^recv_'
    || $settings['watcher']['watch_dir'] !== Engine\IssabelSettings::defaults()['watcher']['watch_dir']) {
    throw new Exception('Profile mapping failed');
}
echo "Issabel control helpers passed\n";
