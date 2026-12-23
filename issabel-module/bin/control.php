#!/usr/bin/env php
<?php
require __DIR__ . '/../engine/autoload.php';
require __DIR__ . '/../lib/Process.php';

use Engine\CdrSource;
use Engine\Config;
use Engine\ConfigProfile;
use Engine\ConfigProfileError;
use Engine\ErrorCatalog;
use Engine\ExtensionSync;
use Engine\FreePbxAmi;
use Engine\IssabelSettings;
use Engine\Logger;
use Engine\ModuleUpdate;
use Engine\Queue;
use Engine\SecretBox;
use Engine\StateStore;
use Engine\VoiceSetup;
use Engine\VoiceTrunk;

const SJ_STATE_DIR = '/var/lib/asterisk-recording-uploader';
const SJ_PUBLIC_DIR = '/etc/sedasanj-recuploader-update';
const SJ_PREVIEW_FILE = SJ_STATE_DIR . '/import-preview.json';
const SJ_PREVIEW_TTL = 600;
const SJ_HELPER = '/usr/local/sbin/sedasanj-issabel-control';
const SJ_HOOK = '/usr/local/sbin/sedasanj-recording-hook';
const SJ_UPDATE_STATUS = SJ_STATE_DIR . '/update-status.json';

function sj_host_uuid(bool $create = true, string $directory = SJ_STATE_DIR): string
{
    return IssabelSettings::hostUuid($directory, $create);
}

/** Redact every secret the module knows about before text reaches the browser. */
function sj_redact(string $text, array $cfg): string
{
    return Logger::redact($text, array_values(array_filter([
        (string) ($cfg['general']['api_key'] ?? ''),
        (string) ($cfg['general']['archive_password'] ?? ''),
    ], static function ($value) { return $value !== ''; })));
}

/** Persian next step for a code; never echo raw server or exception text. */
function sj_action(string $code): string
{
    $actions = [
        'SS-CFG-1001' => 'تنظیمات را از صفحه ماژول ذخیره کنید یا ماژول را دوباره نصب کنید.',
        'SS-CFG-1003' => 'مقادیر تنظیمات را بررسی و دوباره ذخیره کنید.',
        'SS-CFG-1004' => 'نشانی ارسال HTTPS را در تنظیمات وارد کنید.',
        'SS-CFG-1005' => 'کلید تنظیمات را از بکاپ بازگردانید یا تنظیمات را دوباره ذخیره کنید و رمزها را دوباره وارد کنید.',
        'SS-AMI-1001' => 'فعال‌سازی مدیر سیستم را دوباره اجرا کنید و تنظیمات تماس زنده را ذخیره کنید؛ manager.conf و فایل اعتبارنامه AMI را بررسی کنید.',
        'SS-VOICE-0004' => 'اتصال زنده، کلید ماژول، اجاره تونل و دسترسی UDP 51820 یا رله HTTPS را بررسی کنید.',
        'SS-VOICE-0007' => 'فعال‌سازی مجدد را با root اجرا کنید و وضعیت systemd، فایل‌های سفارشی Asterisk و درایور SIP محلی را بررسی کنید.',
        'SS-CDR-1002' => 'ستون‌های CDR را بررسی کنید و unanswered=yes را در cdr.conf فعال و ماژول را دوباره بارگذاری کنید.',
        'SS-CDR-1003' => 'اتصال MariaDB و تنظیمات CDR را بررسی کنید.',
        'SS-EXT-1001' => 'خروجی داخلی‌های IssabelPBX را بررسی و دوباره همگام‌سازی کنید.',
        'SS-EXT-1002' => 'داخلی‌های PBX را بسازید و دوباره همگام‌سازی کنید.',
        'SS-EXT-1003' => 'فهرست داخلی‌ها را بررسی کنید؛ اتصال این PBX به سامانه دیگر را از بین ببرید یا شناسه میزبان را مطابقت دهید.',
        'SS-SVC-1001' => 'سرویس را در بخش سلامت بررسی و لاگ را باز کنید.',
        'SS-SYS-1004' => 'فعال‌سازی را با دسترسی root اجرا کنید.',
        'SS-SYS-1011' => 'فعال‌سازی و مسیر PHP موتور را بررسی کنید.',
        'SS-UPD-1002' => 'نسخه منتشرشده را نصب نکنید؛ با پشتیبانی تماس بگیرید.',
        'SS-UPD-1003' => 'اتصال و فضای دیسک را بررسی و دوباره تلاش کنید.',
        'SS-UPD-1010' => 'وضعیت به‌روزرسانی و بررسی سلامت را باز کنید.',
        'SS-UPL-0401' => 'کلید API را در تنظیمات بررسی کنید.',
        'SS-UPL-0403' => 'دسترسی کلید API را در پنل صداسنج بررسی کنید.',
        'SS-UPL-0404' => 'نشانی ارسال را بررسی کنید.',
        'SS-UPL-0422' => 'تنظیمات را بررسی و دوباره ذخیره کنید.',
        'SS-UPL-2001' => 'اتصال شبکه و کلید API را بررسی کنید.',
        'SS-UPL-2002' => 'DNS و دسترسی شبکه به صداسنج را بررسی کنید.',
    ];
    return $actions[$code] ?? 'بررسی سلامت را باز کنید، مورد ناموفق را اصلاح و دوباره تلاش کنید.';
}

function sj_failure(Throwable $exception): array
{
    $code = preg_match('/SS-[A-Z]+-[0-9]{4}/', $exception->getMessage(), $match) ? $match[0] : 'SS-SYS-1011';
    return ['ok' => false, 'code' => $code, 'message' => sj_action($code), 'help' => 'https://sedasanj.ir/help/errors/' . $code];
}

/**
 * Signed HTTPS call to Seda Sanj. $body null = GET, [] = POST with an empty
 * body (the /config/validate contract), otherwise a JSON object.
 */
function sj_http(array $cfg, string $url, ?array $body = null, bool $withArchivePassword = false): array
{
    if (parse_url($url, PHP_URL_SCHEME) !== 'https') { throw new RuntimeException('SS-CFG-1004'); }
    $general = $cfg['general'];
    $header = trim((string) $general['auth_header']) !== '' ? (string) $general['auth_header'] : 'Authorization';
    $scheme = trim((string) $general['auth_scheme']);
    $headers = [$header . ': ' . ($scheme !== '' ? $scheme . ' ' : '') . $general['api_key'], 'Accept: application/json'];
    if ($body !== null) { $headers[] = 'Content-Type: application/json'; }
    if ($withArchivePassword && (string) $general['archive_password'] !== '') {
        $headers[] = 'X-CBI-Archive-Password: ' . $general['archive_password'];
    }
    $hostUuid = sj_host_uuid(false);
    if ($hostUuid !== '') { $headers[] = 'X-CBI-PBX-Host: ' . $hostUuid; }
    $timeout = max(5, min(120, (int) $general['timeout_seconds']));
    $verify = !empty($general['verify_tls']);
    $response = '';
    $curl = curl_init($url);
    curl_setopt_array($curl, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_CONNECTTIMEOUT => 5,
        CURLOPT_TIMEOUT => $timeout,
        CURLOPT_PROTOCOLS => CURLPROTO_HTTPS,
        CURLOPT_SSL_VERIFYPEER => $verify,
        CURLOPT_SSL_VERIFYHOST => $verify ? 2 : 0,
        CURLOPT_HTTPHEADER => $headers,
        CURLOPT_WRITEFUNCTION => static function ($ch, $chunk) use (&$response) {
            $response .= $chunk;
            return strlen($response) <= 1048576 ? strlen($chunk) : 0;
        },
    ]);
    if ($body !== null) {
        curl_setopt($curl, CURLOPT_POST, true);
        curl_setopt($curl, CURLOPT_POSTFIELDS, $body === [] ? '' : (string) json_encode($body));
    }
    $result = curl_exec($curl);
    $status = (int) curl_getinfo($curl, CURLINFO_HTTP_CODE);
    $errno = curl_errno($curl);
    curl_close($curl);
    if ($result === false) {
        $code = ErrorCatalog::forCurlErrno($errno);
        throw new RuntimeException($code !== '' ? $code : 'SS-UPL-2001');
    }
    if ($status < 200 || $status >= 300) {
        $error = json_decode($response, true);
        $serverCode = is_array($error) ? (string) ($error['error']['code'] ?? '') : '';
        $known = [
            'archive_password_invalid' => 'SS-CFG-1003',
            'archive_password_required' => 'SS-CFG-1003',
            'invalid_api_key' => 'SS-UPL-0401',
            'unauthorized' => 'SS-UPL-0401',
            'pbx_source_conflict' => 'SS-EXT-1003',
        ];
        throw new RuntimeException($known[$serverCode] ?? ErrorCatalog::forHttpStatus($status));
    }
    $decoded = json_decode($response, true);
    if (!is_array($decoded)) { throw new RuntimeException('SS-UPL-2001'); }
    return $decoded;
}

/** Settings as returned to the browser: secrets are never echoed back. */
function sj_public_settings(array $cfg): array
{
    $cfg['general']['api_key'] = '';
    $cfg['general']['api_key_b64'] = '';
    $cfg['general']['archive_password'] = '';
    $cfg['general']['archive_password_b64'] = '';
    return $cfg;
}

/** Map a ConfigProfile flat document onto the sectioned settings input. */
function sj_settings_from_profile(array $parsed): array
{
    $watchDir = IssabelSettings::defaults()['watcher']['watch_dir'];
    return [
        'general' => [
            'endpoint' => $parsed['endpoint'], 'api_key' => $parsed['api_key'],
            'auth_header' => $parsed['auth_header'], 'auth_scheme' => $parsed['auth_scheme'],
            'archive_password' => $parsed['archive_password'], 'verify_tls' => $parsed['verify_tls'] === '1',
            'timeout_seconds' => (int) $parsed['timeout_seconds'], 'immediate_retries' => (int) $parsed['immediate_retries'],
        ],
        'upload' => ['format' => $parsed['upload_format']],
        'post_upload' => ['on_success' => $parsed['on_success'], 'move_dir' => $parsed['move_dir']],
        'archive' => ['format' => $parsed['archive_format']],
        'watcher' => ['watch_dir' => $watchDir, 'filename_pattern' => $parsed['filename_pattern'], 'min_file_age_seconds' => (int) $parsed['min_file_age_seconds']],
        'state' => [
            'exclude_patterns' => $parsed['exclude_patterns'], 'sweep_interval_seconds' => (int) $parsed['sweep_interval_seconds'],
            'stale_processing_seconds' => (int) $parsed['stale_processing_seconds'], 'retention_days' => (int) $parsed['retention_days'],
        ],
        'queue' => [
            'max_retries' => (int) $parsed['max_retries'], 'retry_base_seconds' => (int) $parsed['retry_base_seconds'],
            'retry_max_seconds' => (int) $parsed['retry_max_seconds'], 'credit_retry_seconds' => (int) $parsed['credit_retry_seconds'],
        ],
        'missed_calls' => ['enabled' => $parsed['missed_calls_enabled'] === '1', 'poll_interval_seconds' => (int) $parsed['missed_calls_poll_interval_seconds']],
        'voicemail' => [
            'enabled' => $parsed['voicemail_enabled'] === '1', 'spool_dir' => $parsed['voicemail_spool_dir'],
            'folders' => $parsed['voicemail_folders'], 'mailbox_filter' => $parsed['voicemail_mailbox_filter'],
            'backfill' => $parsed['voicemail_backfill'] === '1', 'sweep_interval_seconds' => (int) $parsed['voicemail_sweep_interval_seconds'],
            'audio_preference' => $parsed['voicemail_audio_preference'],
        ],
        'logging' => ['log_level' => $parsed['log_level']],
    ];
}

/** Persist settings and restart; a failed restart restores the old file AND service. */
function sj_apply_settings(array $cfg): void
{
    $path = Config::DEFAULT_CONFIG_PATH;
    $old = @file_get_contents($path);
    IssabelSettings::write($cfg, $path);
    try {
        SedaSanjProcess::run(['sudo', '-n', SJ_HELPER, 'restart'], '', 20);
    } catch (Throwable $exception) {
        if (is_string($old) && $old !== '') {
            IssabelSettings::atomic($path, $old, 0640);
            try { SedaSanjProcess::run(['sudo', '-n', SJ_HELPER, 'restart'], '', 20); } catch (Throwable $ignored) {}
        }
        throw new RuntimeException('SS-SVC-1001', 0, $exception);
    }
}

/** Run the root AMI helper; status returns its JSON document. */
function sj_ami_helper(string $action): array
{
    $exit = 0;
    $output = SedaSanjProcess::run(['sudo', '-n', SJ_HELPER, 'ami-' . $action], '', 30, $exit);
    if ($exit !== 0) { throw new RuntimeException('SS-AMI-1001'); }
    if ($action !== 'status') { return []; }
    $status = json_decode(trim($output), true);
    if (!is_array($status)) { throw new RuntimeException('SS-AMI-1001'); }
    return $status;
}

/** Keep the sealed credential and the Asterisk manager account in step with the live setting. */
function sj_ami_prepare(bool $enabled): void
{
    $sealed = FreePbxAmi::FILE;
    if ($enabled) {
        if (is_link($sealed)) { throw new RuntimeException('SS-AMI-1001'); }
        if (!is_file($sealed)) {
            try { $credential = SecretBox::load(true)->seal(bin2hex(random_bytes(24))); }
            catch (Throwable $exception) { throw new RuntimeException('SS-CFG-1005', 0, $exception); }
            IssabelSettings::atomic($sealed, $credential, 0600);
        }
        sj_ami_helper('sync');
        return;
    }
    if (!is_file($sealed) && !is_file(SJ_STATE_DIR . '/ami-state.json')) { return; }
    sj_ami_helper('remove');
    if (is_file($sealed) && !is_link($sealed)) { @unlink($sealed); }
}

/** Persist settings, restart, and keep the AMI account consistent with the new value. */
function sj_save_settings(array $cfg, bool $wasVoice): void
{
    $voice = !empty($cfg['general']['voice_bridge_enabled']);
    if ($voice) { sj_ami_prepare(true); }
    try {
        sj_apply_settings($cfg);
    } catch (Throwable $exception) {
        if ($voice && !$wasVoice) {
            try { sj_ami_prepare(false); } catch (Throwable $ignored) {}
        }
        throw $exception;
    }
    if (!$voice) {
        if ($wasVoice && is_file(VoiceTrunk::AUTO_CONFIG)) {
            try { VoiceSetup::change('disable'); }
            catch (Throwable $exception) { error_log('SS-VOICE-0007: Live connection disabled but the voice agent could not be stopped.'); }
        }
        sj_ami_prepare(false);
    }
}

function sj_require_cdr(): void
{
    $diagnostics = CdrSource::connect()->diagnostics();
    if (empty($diagnostics['available']) || empty($diagnostics['unanswered_ready'])) {
        throw new RuntimeException('SS-CDR-1002');
    }
}

function sj_update_query(array $host): array
{
    return [
        'product' => 'issabel-recuploader', 'current' => $host['version'], 'host_uuid' => sj_host_uuid(),
        'issabel' => $host['issabel_version'], 'framework' => $host['framework_version'], 'php_web' => $host['php_web'] ?? PHP_VERSION,
        'php' => PHP_VERSION, 'hostname' => gethostname(), 'channel' => 'beta',
    ];
}

function sj_health(array $cfg, array $host): array
{
    $checks = [];
    foreach (['curl', 'json', 'zlib', 'pdo_mysql', 'pdo_sqlite', 'simplexml', 'ctype'] as $extension) {
        $checks['php_' . $extension] = ['ok' => extension_loaded($extension)];
    }
    $checks['sodium'] = ['ok' => extension_loaded('sodium'), 'optional' => true];
    $checks['pcntl'] = ['ok' => extension_loaded('pcntl'), 'optional' => true];
    $hookError = is_file(SJ_STATE_DIR . '/issabel-hook-error')
        ? trim((string) @file_get_contents(SJ_STATE_DIR . '/issabel-hook-error')) : '';
    $checks['activation'] = ['ok' => is_file(SJ_PUBLIC_DIR . '/issabel-active')];
    $checks['recording_hook'] = ['ok' => is_executable(SJ_HOOK) && $hookError === '', 'error_code' => $hookError];
    $systemctl = is_executable('/usr/bin/systemctl') ? '/usr/bin/systemctl' : 'systemctl';
    try {
        $exit = 0;
        $state = trim(SedaSanjProcess::run([$systemctl, 'is-active', 'asterisk-recording-uploader.service'], '', 5, $exit));
        $checks['service_active'] = ['ok' => $exit === 0 && $state === 'active', 'detail' => $state];
        $exit = 0;
        $enabled = trim(SedaSanjProcess::run([$systemctl, 'is-enabled', 'asterisk-recording-uploader.service'], '', 5, $exit));
        $checks['service_enabled'] = ['ok' => $exit === 0 && $enabled === 'enabled', 'detail' => $enabled];
    } catch (Throwable $exception) {
        $checks['service'] = ['ok' => false];
    }
    $cdr = ['available' => false, 'code' => 'SS-CDR-1003'];
    try {
        $diag = CdrSource::connect()->diagnostics();
        $cdr = [
            'available' => (bool) ($diag['available'] ?? false),
            'table' => (string) ($diag['table'] ?? ''),
            'missing_columns' => array_values((array) ($diag['missing_columns'] ?? [])),
            'unanswered_ready' => (bool) ($diag['unanswered_ready'] ?? false),
            'cancel_disposition_enabled' => (bool) ($diag['cancel_disposition_enabled'] ?? false),
            'congestion_ready' => (bool) ($diag['congestion_ready'] ?? false),
        ];
        if (!$cdr['available']) { $cdr['code'] = 'SS-CDR-1002'; }
    } catch (Throwable $exception) {
        $cdr = ['available' => false, 'code' => 'SS-CDR-1003'];
    }
    $free = @disk_free_space('/var');
    $system = [
        'version' => (string) ($host['version'] ?? ''),
        'product' => (string) ($host['product'] ?? ''),
        'issabel_version' => (string) ($host['issabel_version'] ?? ''),
        'framework_version' => (string) ($host['framework_version'] ?? ''),
        'monitor_dir' => (string) ($host['monitor_dir'] ?? ''),
        'php_cli' => PHP_VERSION,
        'php_web' => (string) ($host['php_web'] ?? ''),
        'selinux' => is_executable('/usr/sbin/getenforce') ? trim((string) @shell_exec('/usr/sbin/getenforce 2>/dev/null')) : '',
        'disk_free_mb' => $free === false ? null : (int) ($free / 1048576),
    ];
    return ['checks' => $checks, 'cdr' => $cdr, 'system' => $system,
        'action' => 'پس از رفع موارد ناموفق، فعال‌سازی را اجرا و یک تماس آزمایشی ثبت کنید.'];
}

function sj_support(array $cfg): array
{
    // doctor.php starts with a shebang; including it must not leak that line
    // into the JSON response.
    ob_start();
    require_once __DIR__ . '/../engine/bin/doctor.php';
    ob_end_clean();
    $report = doctor_run($cfg, false);
    $checks = [];
    foreach ((array) ($report['checks'] ?? []) as $check) {
        $id = (string) ($check['id'] ?? '');
        // FreePBX-only core patch checks do not apply to the Issabel hook.
        if ($id === 'core_patch' || $id === 'mixmon_globals') { continue; }
        $checks[] = $check;
    }
    $hookError = is_file(SJ_STATE_DIR . '/issabel-hook-error');
    $wrapper = is_executable(SJ_HOOK);
    $ok = !$hookError && $wrapper;
    $checks[] = [
        'id' => 'issabel_hook', 'label' => 'Issabel MixMonitor hook', 'status' => $ok ? 'ok' : 'fail',
        'detail' => $hookError ? 'hook error marker present' : ($wrapper ? 'installed' : 'hook wrapper missing'),
        'code' => $ok ? '' : 'SS-HOOK-1010', 'action' => $ok ? '' : sj_action('SS-HOOK-1010'),
        'help_url' => $ok ? '' : 'https://sedasanj.ir/help/errors/SS-HOOK-1010',
    ];
    $failed = 0;
    foreach ($checks as $check) { $failed += ($check['status'] ?? '') === 'fail' ? 1 : 0; }
    $report['checks'] = $checks;
    $report['failed'] = $failed;
    $report['ok'] = $failed === 0;
    return $report;
}

function sj_main(): void
{
    if (PHP_SAPI !== 'cli') { exit(2); }
    $json = (string) stream_get_contents(STDIN, 65537);
    $request = json_decode($json, true);
    if (strlen($json) > 65536 || !is_array($request)) {
        echo json_encode(sj_failure(new RuntimeException('SS-CFG-1003')), JSON_UNESCAPED_UNICODE);
        return;
    }
    $op = (string) ($request['op'] ?? '');
    try {
        $cfg = is_file(Config::DEFAULT_CONFIG_PATH) ? Config::load() : IssabelSettings::defaults();
        $host = json_decode((string) @file_get_contents(SJ_PUBLIC_DIR . '/host.json'), true) ?: [];
        if (isset($request['php_web']) && preg_match('/^[0-9]+\.[0-9]+\.[0-9]+/', (string) $request['php_web'])) {
            $host['php_web'] = (string) $request['php_web'];
        }
        switch ($op) {
            case 'settings':
                if ($cfg['general']['api_key'] !== '' && isset($host['version'])) {
                    try { sj_http($cfg, ModuleUpdate::updatesUrl($cfg['general']['endpoint'], sj_update_query($host))); } catch (Throwable $exception) {}
                }
                $data = sj_public_settings($cfg);
                break;
            case 'save':
                $wasVoice = !empty($cfg['general']['voice_bridge_enabled']);
                $cfg = IssabelSettings::validate((array) ($request['settings'] ?? []), $cfg);
                if ($cfg['missed_calls']['enabled']) { sj_require_cdr(); }
                sj_save_settings($cfg, $wasVoice);
                $data = sj_public_settings($cfg);
                break;
            case 'import':
                $doc = json_decode((string) ($request['profile'] ?? ''), true);
                if (!is_array($doc)) { throw new RuntimeException('SS-CFG-1003'); }
                if (($doc['schema'] ?? '') === 'sedasanj.issabel.recuploader.config' && ($doc['target'] ?? '') === 'issabel-module') {
                    // Legacy Issabel profile: the shared parser validates the same settings.
                    $doc['schema'] = ConfigProfile::SCHEMA;
                    $doc['target'] = 'freepbx-module';
                }
                try { $parsed = ConfigProfile::parse((string) json_encode($doc)); }
                catch (ConfigProfileError $error) { throw new RuntimeException('SS-CFG-1003', 0, $error); }
                $cfg = IssabelSettings::validate(sj_settings_from_profile($parsed), $cfg);
                $data = sj_public_settings($cfg);
                // Keep the preview server-side; a second explicit apply action persists it.
                IssabelSettings::atomic(SJ_PREVIEW_FILE, (string) json_encode(['created_at' => time(), 'settings' => $cfg]), 0600);
                break;
            case 'applyimport':
                $preview = json_decode((string) @file_get_contents(SJ_PREVIEW_FILE), true);
                if (!is_array($preview) || !isset($preview['settings']) || time() - (int) ($preview['created_at'] ?? 0) > SJ_PREVIEW_TTL) {
                    @unlink(SJ_PREVIEW_FILE);
                    throw new RuntimeException('SS-CFG-1003');
                }
                $wasVoice = !empty($cfg['general']['voice_bridge_enabled']);
                $cfg = IssabelSettings::validate((array) $preview['settings'], $cfg);
                $validation = sj_http($cfg, ModuleUpdate::endpointFor($cfg['general']['endpoint'], '/config/validate'), [], true);
                if (($validation['archive_format'] ?? '') !== $cfg['upload']['format'] || empty($validation['archive_password_valid'])) {
                    throw new RuntimeException('SS-CFG-1003');
                }
                if ($cfg['missed_calls']['enabled']) { sj_require_cdr(); }
                sj_save_settings($cfg, $wasVoice);
                @unlink(SJ_PREVIEW_FILE);
                $data = sj_public_settings($cfg);
                break;
            case 'voice':
                $enabled = !empty($cfg['general']['voice_bridge_enabled']);
                $ami = ['present' => false, 'conflict' => false, 'sealed' => is_file(FreePbxAmi::FILE)];
                try { $ami = array_merge($ami, sj_ami_helper('status')); }
                catch (Throwable $exception) { $ami['error'] = true; }
                $exit = 0;
                $active = trim(SedaSanjProcess::run(['systemctl', 'is-active', 'asterisk-recording-uploader.service'], '', 10, $exit)) === 'active';
                $hostUuid = sj_host_uuid(false);
                $configured = $hostUuid !== '' && $cfg['general']['api_key'] !== '' && stripos($cfg['general']['endpoint'], 'https://') === 0;
                $code = null;
                if ($enabled && empty($ami['present'])) { $code = 'SS-AMI-1001'; }
                elseif ($enabled && !$active) { $code = 'SS-SVC-1003'; }
                elseif ($enabled && !$configured) { $code = 'SS-CFG-1004'; }
                $agent = ['available' => is_executable('/etc/sedasanj-voice/control'),
                    'configured' => is_file(VoiceTrunk::AUTO_CONFIG), 'manual' => is_file(VoiceTrunk::AGENT_CONFIG),
                    'enabled' => false, 'status' => ''];
                try {
                    $agent['enabled'] = VoiceSetup::enabled();
                    $agent['status'] = VoiceSetup::status();
                } catch (Throwable $exception) { $agent['status'] = 'SS-VOICE-0007'; }
                $data = [
                    'enabled' => $enabled,
                    'presence_contexts' => $cfg['general']['voice_presence_contexts'],
                    'ami' => $ami,
                    'agent' => $agent,
                    'service' => ['active' => $active],
                    'host_uuid' => $hostUuid,
                    'bridge_configured' => $configured,
                    'code' => $code,
                    'message' => $code === null ? null : sj_action($code),
                ];
                break;
            case 'voiceenable':
            case 'voicereconnect':
            case 'voicedisable':
            case 'voiceremove':
                if (in_array($op, ['voiceenable', 'voicereconnect'], true) && empty($cfg['general']['voice_bridge_enabled'])) {
                    throw new RuntimeException('SS-CFG-1003');
                }
                $voiceActions = ['voiceenable' => 'enable', 'voicereconnect' => 'repair', 'voicedisable' => 'disable', 'voiceremove' => 'remove'];
                VoiceSetup::change($voiceActions[$op]);
                $data = ['action' => $voiceActions[$op]];
                break;
            case 'health':
                $data = sj_health($cfg, $host);
                break;
            case 'logs':
                $path = (string) $cfg['logging']['log_file'];
                $size = @filesize($path);
                $text = '';
                $handle = @fopen($path, 'rb');
                if ($handle) {
                    $offset = $size === false ? 0 : max(0, $size - 65536);
                    if ($offset > 0) { fseek($handle, $offset); }
                    $text = (string) stream_get_contents($handle);
                    fclose($handle);
                    if ($offset > 0) { $cut = strpos($text, "\n"); $text = $cut === false ? '' : substr($text, $cut + 1); }
                }
                $level = (string) ($request['level'] ?? 'ALL');
                $ranks = ['ALL' => 0, 'DEBUG' => 10, 'INFO' => 20, 'WARNING' => 30, 'ERROR' => 40];
                if (!isset($ranks[$level])) { throw new RuntimeException('SS-CFG-1003'); }
                $lines = array_filter(explode("\n", $text), static function ($line) use ($ranks, $level) {
                    return $level === 'ALL' || (preg_match('/\]\s+(DEBUG|INFO|WARNING|ERROR)\s/', $line, $match) && $ranks[$match[1]] >= $ranks[$level]);
                });
                $data = ['text' => sj_redact(implode("\n", array_slice($lines, -150)), $cfg)];
                break;
            case 'queue':
                $due = Queue::create($cfg)->dueJobs();
                $jobs = [];
                foreach (array_slice($due, 0, 100) as $job) {
                    $jobs[] = ['job_id' => $job['job_id'], 'attempts' => (int) ($job['attempts'] ?? 0), 'next_attempt' => $job['next_attempt_epoch'] ?? null, 'last_error_code' => $job['last_error_code'] ?? null];
                }
                $failed = 0;
                foreach (glob(rtrim((string) $cfg['queue']['failed_dir'], '/') . '/*.json') ?: [] as $manifest) {
                    if (preg_match('/^[0-9a-f]{64}\.json$/', basename($manifest))) { $failed++; }
                }
                $states = [];
                foreach (StateStore::create($cfg)->allEntries() as $entry) {
                    $status = (string) (is_array($entry) ? ($entry['status'] ?? 'unknown') : 'unknown');
                    $states[$status] = ($states[$status] ?? 0) + 1;
                }
                $data = ['due' => count($due), 'failed_manifests' => $failed, 'state' => $states, 'jobs' => $jobs];
                break;
            case 'requeue':
                $exit = 0;
                $text = SedaSanjProcess::run([PHP_BINARY, __DIR__ . '/../engine/bin/requeue-failed.php'], '', 60, $exit);
                $data = ['text' => sj_redact($text, $cfg), 'partial' => $exit !== 0];
                break;
            case 'extensions':
            case 'sync':
                $systemPhp = (string) ($host['system_php'] ?? '/usr/bin/php');
                if (!is_executable($systemPhp)) { throw new RuntimeException('SS-EXT-1001'); }
                $rows = json_decode(SedaSanjProcess::run([$systemPhp, __DIR__ . '/../lib/bridge.php', 'extensions'], '', 20), true);
                if (!is_array($rows)) { throw new RuntimeException('SS-EXT-1001'); }
                if (count($rows) > ExtensionSync::MAX_EXTENSIONS) { throw new RuntimeException('SS-EXT-1003'); }
                $payload = ExtensionSync::buildPayload($rows);
                if ($payload['extensions'] === []) { throw new RuntimeException('SS-EXT-1002'); }
                if ($op === 'sync') {
                    $payload['host_uuid'] = sj_host_uuid();
                    $result = sj_http($cfg, ModuleUpdate::extensionsSyncUrl($cfg['general']['endpoint']), $payload);
                    $data = ['sent' => count($payload['extensions']), 'result' => $result];
                } else {
                    $data = ['count' => count($payload['extensions']), 'host_uuid' => sj_host_uuid(false), 'extensions' => array_slice($payload['extensions'], 0, 200)];
                }
                break;
            case 'models':
                $validation = sj_http($cfg, ModuleUpdate::endpointFor($cfg['general']['endpoint'], '/config/validate'), [], true);
                $data = [
                    'tenant' => $validation['tenant'] ?? null,
                    'archive_format' => $validation['archive_format'] ?? null,
                    'archive_password_configured' => (bool) ($validation['archive_password_configured'] ?? false),
                    'balance_minutes' => $validation['balance_minutes'] ?? null,
                    'balance_seconds' => $validation['balance_seconds'] ?? null,
                    'server_time' => $validation['server_time'] ?? null,
                    'upload_format' => $cfg['upload']['format'],
                    'note' => 'انتخاب مدل از تنظیمات کلید API در پنل صداسنج انجام می‌شود.',
                ];
                break;
            case 'checkupdate':
                $data = sj_http($cfg, ModuleUpdate::updatesUrl($cfg['general']['endpoint'], sj_update_query($host)));
                break;
            case 'update':
                $check = sj_http($cfg, ModuleUpdate::updatesUrl($cfg['general']['endpoint'], sj_update_query($host)));
                $offer = $check['latest'] ?? null;
                if (!is_array($offer) || !ModuleUpdate::isReleaseId((string) ($offer['id'] ?? ''))) { throw new RuntimeException('SS-UPD-1010'); }
                $job = bin2hex(random_bytes(16));
                $dir = '/var/spool/asterisk-recording-uploader/updates/' . $job;
                if (!is_dir($dir) && !mkdir($dir, 0750, true) && !is_dir($dir)) { throw new RuntimeException('SS-SYS-1007'); }
                IssabelSettings::atomic($dir . '/job.json', (string) json_encode($offer), 0640);
                $file = fopen($dir . '/release.tgz', 'xb');
                if (!$file) { throw new RuntimeException('SS-SYS-1007'); }
                $bytes = 0;
                $url = ModuleUpdate::downloadUrl($cfg['general']['endpoint'], (string) $offer['id']) . '?product=issabel-recuploader';
                $verify = !empty($cfg['general']['verify_tls']);
                $curl = curl_init($url);
                curl_setopt_array($curl, [
                    CURLOPT_FOLLOWLOCATION => false, CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_TIMEOUT => 300,
                    CURLOPT_PROTOCOLS => CURLPROTO_HTTPS, CURLOPT_SSL_VERIFYPEER => $verify, CURLOPT_SSL_VERIFYHOST => $verify ? 2 : 0,
                    CURLOPT_HTTPHEADER => [$cfg['general']['auth_header'] . ': ' . ($cfg['general']['auth_scheme'] !== '' ? $cfg['general']['auth_scheme'] . ' ' : '') . $cfg['general']['api_key']],
                    CURLOPT_WRITEFUNCTION => static function ($ch, $chunk) use ($file, &$bytes) {
                        $bytes += strlen($chunk);
                        if ($bytes > ModuleUpdate::MAX_ARTIFACT_BYTES) { return 0; }
                        $written = fwrite($file, $chunk);
                        return $written === false ? 0 : $written;
                    },
                ]);
                $result = curl_exec($curl);
                $status = (int) curl_getinfo($curl, CURLINFO_HTTP_CODE);
                curl_close($curl);
                fclose($file);
                if ($result === false || $status !== 200) {
                    @unlink($dir . '/release.tgz');
                    @unlink($dir . '/job.json');
                    @rmdir($dir);
                    throw new RuntimeException($result === false ? 'SS-UPD-1003' : ErrorCatalog::forHttpStatus($status));
                }
                $digest = (string) hash_file('sha256', $dir . '/release.tgz');
                $sizeOk = !isset($offer['size']) || (int) $offer['size'] === filesize($dir . '/release.tgz');
                if (!hash_equals((string) ($offer['sha256'] ?? ''), $digest) || !$sizeOk) {
                    @unlink($dir . '/release.tgz');
                    @unlink($dir . '/job.json');
                    @rmdir($dir);
                    throw new RuntimeException('SS-UPD-1002');
                }
                IssabelSettings::atomic(SJ_UPDATE_STATUS, (string) json_encode(['state' => 'queued', 'job_id' => $job]), 0644);
                SedaSanjProcess::run(['sudo', '-n', SJ_HELPER, 'update', $job], '', 15);
                $data = ['job_id' => $job];
                break;
            case 'updatestatus':
                $status = json_decode((string) @file_get_contents(SJ_UPDATE_STATUS), true);
                $data = is_array($status) ? [
                    'state' => (string) ($status['state'] ?? 'idle'),
                    'job_id' => isset($status['job_id']) && preg_match('/^[a-f0-9]{32}$/', (string) $status['job_id']) ? (string) $status['job_id'] : null,
                    'code' => isset($status['code']) && preg_match('/^SS-[A-Z]+-[0-9]{4}$/', (string) $status['code']) ? (string) $status['code'] : null,
                ] : ['state' => 'idle', 'job_id' => null, 'code' => null];
                break;
            case 'service':
                $action = (string) ($request['action'] ?? '');
                if (!in_array($action, ['start', 'stop', 'restart'], true)) { throw new RuntimeException('SS-CFG-1003'); }
                SedaSanjProcess::run(['sudo', '-n', SJ_HELPER, $action], '', 20);
                $data = ['done' => true];
                break;
            case 'support':
                $data = sj_support($cfg);
                break;
            default:
                throw new RuntimeException('SS-CFG-1003');
        }
        echo json_encode(['ok' => true, 'data' => $data], JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE);
    } catch (Throwable $exception) {
        echo json_encode(sj_failure($exception), JSON_UNESCAPED_UNICODE);
    }
}

if (PHP_SAPI === 'cli' && isset($_SERVER['SCRIPT_FILENAME']) && realpath($_SERVER['SCRIPT_FILENAME']) === realpath(__FILE__)) {
    sj_main();
}
