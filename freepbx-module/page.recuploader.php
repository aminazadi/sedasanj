<?php
/**
 * Seda Sanj - admin settings page (sedasanj.ir).
 * Loaded by the FreePBX framework when the user visits
 * Admin > Seda Sanj (display=recuploader).
 */

if (!defined('FREEPBX_IS_AUTH')) {
	die('No direct script access allowed');
}

$recuploader = \FreePBX::Recuploader();
$s           = $recuploader->getSettings();
$saved       = isset($_REQUEST['recuploader_save']);
$saveError   = $saved ? $recuploader->getLastSaveError() : null;
$importPreview = $recuploader->getImportPreview();
$importMessage = $recuploader->getImportMessage();
$queueSummary = $recuploader->getQueueSummary();
$voicemailSummary = $recuploader->getVoicemailSummary();
$missedCallSummary = $recuploader->getMissedCallSummary();
$pageError = $recuploader->getLastSaveError();
$serviceStatus = $recuploader->getServiceStatus();
$moduleVersion = $recuploader->getModuleVersion();
$logoSvg = @file_get_contents(__DIR__ . '/assets/images/sedasanj-logo.svg');

$logLevels = array_merge(array('ALL'), array_keys(\FreePBX\modules\LogViewer::LEVELS));
$logSources = array(
	'module' => 'SedaSanj uploader',
	'asterisk' => 'Asterisk (full)',
	'messages' => 'Asterisk messages (messages)',
	'security' => 'Asterisk security (security)',
	'queue' => 'Asterisk queue events (queue_log)',
);
$logView = $recuploader->getLogView($_GET, $s);
$logUnavailable = 'Log file unavailable. Check that logging is enabled and FreePBX can read the file.';
$logEmpty = 'No lines matched this filter in the loaded log.';

/**
 * Renders a FreePBX-style inline help popover icon.
 * The popover itself is initialised in the page's <script> block at the
 * bottom (see the "Initialize help popovers" section) - FreePBX's admin
 * chrome does not reliably auto-init popovers for custom modules.
 */
$helpIcon = function ($title, $content) {
	return '<i class="fa fa-question-circle fpbx-help-icon"'
		. ' data-toggle="popover" data-trigger="hover" data-placement="top"'
		. ' data-html="true"'
		. ' data-content="' . htmlspecialchars($content, ENT_QUOTES, 'UTF-8') . '"'
		. ' data-original-title="' . htmlspecialchars($title, ENT_QUOTES, 'UTF-8') . '"></i>';
};
?>
<style>
	/* Mirrors the Seda Sanj client panel (sedasanj/web/client/src/index.css):
	 * square corners, no shadows, dotted green chrome, beige-bordered cards. */
	/* Yekan Bakh fonts are considered a proprietary software. To gain information about the laws regarding the use of these fonts, please visit www.fontiran.com — license code: (.....) */
	@font-face { font-family: "SedaSanj YekanBakh"; src: url("modules/recuploader/assets/fonts/YekanBakh-Regular.woff2") format("woff2"); font-weight: 400; font-style: normal; font-display: swap; }
	@font-face { font-family: "SedaSanj YekanBakh"; src: url("modules/recuploader/assets/fonts/YekanBakh-SemiBold.woff2") format("woff2"); font-weight: 600; font-style: normal; font-display: swap; }
	@font-face { font-family: "SedaSanj YekanBakh"; src: url("modules/recuploader/assets/fonts/YekanBakh-Bold.woff2") format("woff2"); font-weight: 700; font-style: normal; font-display: swap; }
	.sedasanj-panel { --sj-primary: #563d5c; --sj-primary-emphasis: #47304d; --sj-border: rgba(161, 107, 120, 0.25); --sj-canvas: #f7f4f1; --sj-neutral: #716671; --sj-label: #625565; --sj-ink: #29242b; --sj-surface: #fff; --sj-solid: #563d5c; --sj-solid-hover: #47304d; --sj-on-solid: #f7f4f1; --sj-on-solid-muted: #e6c0ca; --sj-selected: #eee3ef; --sj-success: #176b34; --sj-success-bg: #e4f4e9; --sj-warning: #8a5a00; --sj-warning-bg: #fff3d1; --sj-danger: #b42318; --sj-danger-bg: #fdebea; color-scheme: only light; --sj-dots-light: radial-gradient(circle, rgb(247 244 241 / 0.1) 0 1px, transparent 1.15px) 0 0 / 7px 7px; --sj-dots-grey: radial-gradient(circle, rgb(113 102 113 / 0.14) 0 1px, transparent 1.15px) 0 0 / 7px 7px; margin: 0 -15px; padding: 24px 24px 32px; min-height: 100vh; background: var(--sj-canvas); color: var(--sj-neutral); font-family: "SedaSanj YekanBakh", YekanBakh, system-ui, -apple-system, "Segoe UI", sans-serif; }
	.sedasanj-panel *, .sedasanj-panel *::before, .sedasanj-panel *::after { border-radius: 0 !important; box-shadow: none !important; }
	.sedasanj-panel h1, .sedasanj-panel h3, .sedasanj-panel h4 { font-family: inherit; color: var(--sj-ink); }
	.sedasanj-panel a { color: var(--sj-primary); }

	/* ---- Brand header (the panel sidebar's dotted brand surface) ---- */
	.sedasanj-panel .sj-hero { display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap; margin-bottom: 16px; padding: 22px 28px; background: var(--sj-solid) var(--sj-dots-light); border: 1px solid var(--sj-primary); color: var(--sj-on-solid); }
	.sedasanj-panel .sj-brand { display: flex; align-items: center; gap: 24px; }
	.sedasanj-panel .sj-logo { display: block; width: 144px; color: var(--sj-on-solid); line-height: 0; }
	.sedasanj-panel .sj-logo svg { width: 100%; height: auto; }
	.sedasanj-panel .sj-brand-text { padding-left: 24px; border-left: 1px solid var(--sj-border); }
	.sedasanj-panel .sj-brand-text h1 { margin: 0; font-size: 20px; font-weight: 900; color: var(--sj-on-solid); }
	.sedasanj-panel .sj-brand-text p { margin: 4px 0 0; color: var(--sj-on-solid-muted); font-size: 13px; }
	.sedasanj-panel .sj-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
	.sedasanj-panel .sj-pill { display: inline-flex; align-items: center; gap: 10px; padding: 7px 14px; font-size: 12px; line-height: 1.4; font-weight: 700; border: 1px solid var(--sj-border); background: var(--sj-canvas); color: var(--sj-ink); }
	.sedasanj-panel .sj-pill.sj-version { background: var(--sj-selected); }
	.sedasanj-panel .sj-dot { position: relative; flex: 0 0 auto; width: 10px; height: 10px; background: var(--sj-neutral); }
	.sedasanj-panel .sj-dot::after { position: absolute; inset: -2px; border: 1px solid currentColor; content: ""; opacity: 0; pointer-events: none; animation: sj-dot-pulse 1.9s ease-out infinite; }
	.sedasanj-panel .sj-pill.is-running .sj-dot { background: var(--sj-primary); color: var(--sj-primary); }
	.sedasanj-panel .sj-pill.is-stopped .sj-dot { color: #dc2626; }
	@keyframes sj-dot-pulse { 0% { opacity: .9; transform: scale(1); } 100% { opacity: 0; transform: scale(2.2); } }
	@media (prefers-reduced-motion: reduce) { .sedasanj-panel .sj-dot::after { animation: none; } }
	.sedasanj-panel .sj-pill.is-stopped { color: var(--sj-danger); }
	.sedasanj-panel .sj-pill.is-stopped .sj-dot { background: #dc2626; }

	/* ---- Main card ---- */
	.sedasanj-panel .sj-card { background: var(--sj-canvas); border: 1px solid var(--sj-border); }
	.sedasanj-panel .sj-card > .nav-tabs { display: flex; flex-wrap: wrap; gap: 4px; margin: 0; padding: 10px 12px; background: var(--sj-solid) var(--sj-dots-light); border-bottom: 1px solid var(--sj-border); }
	.sedasanj-panel .sj-card > .nav-tabs > li { float: none; margin: 0; }
	.sedasanj-panel .sj-card > .nav-tabs > li > a { display: flex; align-items: center; gap: 8px; margin: 0; padding: 9px 12px; border: 0; color: var(--sj-on-solid); font-size: 13px; background: transparent; transition: background-color .2s, color .2s; }
	.sedasanj-panel .sj-card > .nav-tabs > li > a .fa { color: var(--sj-on-solid-muted); font-size: 15px; transition: color .2s; }
	.sedasanj-panel .sj-card > .nav-tabs > li > a:hover,
	.sedasanj-panel .sj-card > .nav-tabs > li.active > a,
	.sedasanj-panel .sj-card > .nav-tabs > li.active > a:hover,
	.sedasanj-panel .sj-card > .nav-tabs > li.active > a:focus { border: 0; background: var(--sj-canvas); color: var(--sj-primary); }
	.sedasanj-panel .sj-card > .nav-tabs > li.active > a { font-weight: 700; }
	.sedasanj-panel .sj-card > .nav-tabs > li > a:hover .fa,
	.sedasanj-panel .sj-card > .nav-tabs > li.active > a .fa { color: var(--sj-primary); }
	.sedasanj-panel .sj-card > .nav-tabs > li > a:focus { outline: none; }
	.sedasanj-panel .sj-card > .nav-tabs > li > a:focus-visible { outline: 2px solid var(--sj-border); outline-offset: -2px; }
	.sedasanj-panel .sj-card > .tab-content { padding: 28px 24px 8px; background: var(--sj-surface); }

	/* ---- Forms ---- */
	.sedasanj-panel .control-label { color: var(--sj-label); font-weight: 500; font-size: 13px; }
	.sedasanj-panel .form-control { height: 38px; border: 1px solid var(--sj-border); background-color: var(--sj-canvas); color: var(--sj-ink); font-family: inherit; transition: border-color .15s; }
	.sedasanj-panel .form-control:focus { border-color: var(--sj-primary); outline: none; }
	.sedasanj-panel .form-control::placeholder { color: var(--sj-neutral); }
	.sedasanj-panel select.form-control { appearance: none; -webkit-appearance: none; padding-right: 36px; background-image: linear-gradient(45deg, transparent 50%, var(--sj-neutral) 50% 68%, transparent 68%), linear-gradient(135deg, transparent 32%, var(--sj-neutral) 32% 50%, transparent 50%); background-repeat: no-repeat; background-position: right 15px center, right 10px center; background-size: 5px 5px; }
	.sedasanj-panel .sj-log-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 12px 24px; margin-bottom: 16px; }
	.sedasanj-panel .sj-log-field { display: flex; align-items: center; gap: 10px; }
	.sedasanj-panel .sj-log-field label { margin: 0; color: var(--sj-label); font-size: 13px; font-weight: 500; white-space: nowrap; }
	.sedasanj-panel #log_min_level { width: 140px; }
	.sedasanj-panel #log_max_lines { width: 110px; }
	.sedasanj-panel input[type="file"].form-control { height: auto; padding: 7px 10px; }
	.sedasanj-panel .help-block { color: var(--sj-label); font-size: 12px; }
	.sedasanj-panel .fpbx-help-icon { color: var(--sj-border); }
	.sedasanj-panel .switch input:checked + .slider { background-color: var(--sj-primary); }
	.sedasanj-panel .btn { border: 1px solid var(--sj-neutral); background: transparent; color: var(--sj-primary); font-family: inherit; font-weight: 500; transition: background-color .15s; }
	.sedasanj-panel .btn:hover, .sedasanj-panel .btn:focus { background: var(--sj-selected); color: var(--sj-primary); }
	.sedasanj-panel .btn-primary, .sedasanj-panel .btn-sj { border-color: var(--sj-primary); background: var(--sj-solid); color: var(--sj-on-solid); }
	.sedasanj-panel .btn-primary:hover, .sedasanj-panel .btn-primary:focus, .sedasanj-panel .btn-sj:hover, .sedasanj-panel .btn-sj:focus { border-color: var(--sj-primary-emphasis); background: var(--sj-solid-hover); color: var(--sj-on-solid); }
	.sedasanj-panel .btn-sj { padding: 9px 22px; font-weight: 700; }
	.sedasanj-panel .sj-actions { margin: 0; padding: 16px 24px; background: var(--sj-canvas) var(--sj-dots-grey); border-top: 1px solid var(--sj-border); }
	.sedasanj-panel hr { border-top-color: var(--sj-border); }

	/* ---- Alerts ---- */
	.sedasanj-panel .alert { border: 1px solid var(--sj-border); background: var(--sj-canvas); color: var(--sj-ink); }
	.sedasanj-panel .alert-info { border-inline-start: 3px solid var(--sj-border); }
	.sedasanj-panel .alert-success { border-color: #b7c9b5; border-inline-start: 3px solid var(--sj-success); background: var(--sj-success-bg); color: var(--sj-success); }
	.sedasanj-panel .alert-warning { border-color: #e2d6a8; border-inline-start: 3px solid #b8932f; background: var(--sj-warning-bg); color: var(--sj-warning); }
	.sedasanj-panel .alert-danger { border-color: #efc9c9; border-inline-start: 3px solid #dc2626; background: var(--sj-danger-bg); color: var(--sj-danger); }

	/* ---- Stat cards (panel-stat-card) ---- */
	.sedasanj-panel .sj-stats { margin: 0 -8px 18px; }
	.sedasanj-panel .sj-stats > [class*="col-"] { padding: 0 8px; }
	.sedasanj-panel .sj-stat { position: relative; margin-bottom: 12px; padding: 14px 16px; border: 1px solid var(--sj-border); background: radial-gradient(circle at 2.75rem 2.75rem, var(--sj-canvas) 0 2.5rem, rgb(247 244 241 / 0.94) 3rem, rgb(247 244 241 / 0.78) 4rem, rgb(247 244 241 / 0.52) 5rem, rgb(247 244 241 / 0.24) 6rem, transparent 7rem), var(--sj-dots-grey), var(--sj-canvas); transition: border-color .15s; }
	.sedasanj-panel .sj-stat:hover { border-color: var(--sj-neutral); }
	.sedasanj-panel .sj-stat span { display: block; margin-bottom: 4px; color: var(--sj-label); font-size: 13px; font-weight: 500; }
	.sedasanj-panel .sj-stat strong { display: block; color: var(--sj-ink); font-size: 24px; font-weight: 800; line-height: 1.3; letter-spacing: -.02em; }

	/* ---- Tables, code, logs ---- */
	.sedasanj-panel .table > tbody > tr > th, .sedasanj-panel .table > tbody > tr > td { border-top-color: var(--sj-border); }
	.sedasanj-panel .table-striped > tbody > tr:nth-of-type(odd) { background: rgb(247 244 241 / 0.6); }
	.sedasanj-panel code { border: 1px solid rgb(161 107 120 / 0.75); background: var(--sj-canvas); padding: 1px 5px; color: var(--sj-ink); font-size: .85em; }
	.sedasanj-panel .sj-log { display: block; box-sizing: border-box; width: 100%; max-width: 100%; max-height: 500px; overflow: auto; margin: 0 0 10px; padding: 12px; border: 1px solid var(--sj-border); background: var(--sj-surface); color: var(--sj-ink); font-size: 12px; line-height: 1.6; white-space: pre; overflow-wrap: normal; }
	.sedasanj-panel #log-viewer-results { min-width: 0; max-width: 100%; }
	.sedasanj-panel #log-viewer-text { max-height: 280px; max-height: min(280px, 32vh); overscroll-behavior: contain; border-radius: 0; text-align: left; }
	.sedasanj-panel #log-viewer-text[hidden] { display: none; }
	.sedasanj-panel #log-viewer-results code { overflow-wrap: anywhere; }

	/* ---- Service information & footer ---- */
	.sedasanj-panel .sj-info { margin-top: 20px; }
	.sedasanj-panel .sj-info .panel-heading { padding: 12px 16px; background: var(--sj-canvas) var(--sj-dots-grey); border-bottom: 1px solid var(--sj-border); }
	.sedasanj-panel .sj-info .panel-title { color: var(--sj-ink); font-size: 14px; font-weight: 700; }
	.sedasanj-panel .sj-info .panel-title .fa { color: var(--sj-primary); }
	.sedasanj-panel .sj-info .panel-body { background: var(--sj-surface); }
	.sedasanj-panel .sj-info dt { color: var(--sj-label); font-weight: 500; }
	.sedasanj-panel .sj-footer { display: flex; align-items: center; justify-content: center; gap: 10px; margin-top: 24px; color: var(--sj-neutral); font-size: 12px; }
	.sedasanj-panel .sj-footer .sj-logo { width: 54px; color: var(--sj-neutral); }

	/* ---- Self-update banner, progress, changelog (Persian, RTL) ---- */
	.sedasanj-panel .sj-rtl { direction: rtl; text-align: right; }
	.sedasanj-panel .sj-update-card { margin-bottom: 16px; padding: 18px 22px; border: 1px solid var(--sj-border); border-right: 4px solid var(--sj-primary); background: var(--sj-surface); color: var(--sj-ink); }
	.sedasanj-panel .sj-update-card.sev-critical, .sedasanj-panel .sj-update-card.sev-security { border-right-color: #dc2626; }
	.sedasanj-panel .sj-update-card h4 { margin: 0; font-size: 16px; font-weight: 800; }
	.sedasanj-panel .sj-update-head { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
	.sedasanj-panel .sj-update-sub { margin: 8px 0 0; color: var(--sj-label); font-size: 13px; }
	.sedasanj-panel .sj-update-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
	.sedasanj-panel .sj-badge { display: inline-block; padding: 2px 8px; border: 1px solid var(--sj-border); background: var(--sj-canvas); color: var(--sj-ink); font-size: 11px; font-weight: 700; line-height: 1.6; border-radius: 6px; }
	.sedasanj-panel .label { border-radius: 6px !important; }
	.sedasanj-panel [class*="badge"], .sedasanj-panel [class*="label"] { border-radius: 6px !important; }
	.sedasanj-panel .sj-badge.sev-recommended { border-color: #e2d6a8; background: var(--sj-warning-bg); color: var(--sj-warning); }
	.sedasanj-panel .sj-badge.sev-critical, .sedasanj-panel .sj-badge.sev-security { border-color: #efc9c9; background: var(--sj-danger-bg); color: var(--sj-danger); }
	.sedasanj-panel .sj-badge.is-current { border-color: var(--sj-primary); background: var(--sj-success-bg); color: var(--sj-success); }
	.sedasanj-panel .sj-progress { height: 8px; margin: 14px 0 6px; border: 1px solid var(--sj-border); background: var(--sj-canvas); }
	.sedasanj-panel .sj-progress > span { display: block; height: 100%; width: 0; background: var(--sj-primary); transition: width .4s; }
	.sedasanj-panel .sj-steps { margin: 10px 0 0; padding: 0; list-style: none; }
	.sedasanj-panel .sj-steps li { display: flex; align-items: center; gap: 10px; padding: 7px 0; border-bottom: 1px dashed var(--sj-border); color: var(--sj-neutral); font-size: 13px; }
	.sedasanj-panel .sj-steps li .fa { width: 16px; text-align: center; }
	.sedasanj-panel .sj-steps li .sj-loader { width: 14px; height: 14px; margin: 0 1px; }
	.sedasanj-panel .sj-loader { display: inline-grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 2px; width: 1em; height: 1em; min-width: 14px; min-height: 14px; vertical-align: middle; flex: 0 0 auto; }
	.sedasanj-panel .sj-loader > span { display: block; min-width: 0; min-height: 0; background: var(--sj-border); animation: sj-loader 1.1s cubic-bezier(.4, 0, .2, 1) infinite; }
	.sedasanj-panel .sj-loader > span:nth-child(2) { background: var(--sj-solid-hover); animation-delay: -.82s; }
	.sedasanj-panel .sj-loader > span:nth-child(3) { background: var(--sj-on-solid-muted); animation-delay: -.55s; }
	.sedasanj-panel .sj-loader > span:nth-child(4) { background: var(--sj-primary); animation-delay: -.27s; }
	.sedasanj-panel .sj-update-head .sj-loader { width: 18px; height: 18px; }
	@keyframes sj-loader { 0%, 100% { opacity: .28; transform: scale(.56); } 38% { opacity: 1; transform: scale(1); } 64% { opacity: .72; transform: scale(.8); } }
	@media (prefers-reduced-motion: reduce) { .sedasanj-panel .sj-loader > span { animation: none; opacity: 1; transform: none; } }
	.sedasanj-panel .sj-steps li.is-running { color: var(--sj-ink); font-weight: 700; }
	.sedasanj-panel .sj-steps li.is-done { color: var(--sj-label); }
	.sedasanj-panel .sj-steps li.is-done .fa { color: var(--sj-primary); }
	.sedasanj-panel .sj-steps li.is-failed { color: var(--sj-danger); }
	.sedasanj-panel .sj-update-card details { margin-top: 12px; }
	.sedasanj-panel .sj-update-card summary { cursor: pointer; color: var(--sj-label); font-size: 12px; }
	.sedasanj-panel .sj-update-card .sj-log { direction: ltr; text-align: left; max-height: 260px; margin-top: 8px; }
	.sedasanj-panel .sj-modal { position: fixed; inset: 0; z-index: 2000; display: none; align-items: flex-start; justify-content: center; padding: 6vh 16px; background: rgb(15 23 42 / 0.55); overflow: auto; }
	.sedasanj-panel .sj-modal.is-open { display: flex; }
	.sedasanj-panel .sj-modal-box { width: 100%; max-width: 760px; border: 1px solid var(--sj-border); background: var(--sj-surface); }
	.sedasanj-panel .sj-modal-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 18px; background: var(--sj-solid) var(--sj-dots-light); color: var(--sj-on-solid); }
	.sedasanj-panel .sj-modal-head h4 { margin: 0; color: var(--sj-on-solid); font-size: 15px; font-weight: 700; }
	.sedasanj-panel .sj-modal-head button { border: 0; background: transparent; color: var(--sj-on-solid); font-size: 22px; line-height: 1; }
	.sedasanj-panel .sj-modal-body { max-height: 72vh; padding: 18px 22px; overflow: auto; }
	.sedasanj-panel .sj-timeline { margin: 0; padding: 0 22px 0 0; list-style: none; border-right: 2px solid var(--sj-border); }
	.sedasanj-panel .sj-timeline > li { position: relative; margin-bottom: 24px; }
	.sedasanj-panel .sj-timeline > li::before { position: absolute; top: 6px; right: -30px; width: 14px; height: 14px; border: 2px solid var(--sj-primary); background: var(--sj-canvas); content: ""; }
	.sedasanj-panel .sj-timeline > li.sev-critical::before, .sedasanj-panel .sj-timeline > li.sev-security::before { border-color: #dc2626; }
	.sedasanj-panel .sj-release-head { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 6px; }
	.sedasanj-panel .sj-release-head strong { color: var(--sj-ink); font-size: 15px; }
	.sedasanj-panel .sj-release-date { color: var(--sj-neutral); font-size: 12px; }
	.sedasanj-panel .sj-release-html { color: var(--sj-ink); font-size: 13px; line-height: 1.9; }
	.sedasanj-panel .sj-release-html h2, .sedasanj-panel .sj-release-html h3, .sedasanj-panel .sj-release-html h4 { margin: 12px 0 6px; font-size: 14px; font-weight: 700; }
	.sedasanj-panel .sj-release-html ul, .sedasanj-panel .sj-release-html ol { padding-right: 20px; padding-left: 0; }
	.sedasanj-panel .sj-release-html pre { direction: ltr; text-align: left; }
	.sedasanj-panel .sj-release-html table { margin: 8px 0; border-collapse: collapse; }
	.sedasanj-panel .sj-release-html th, .sedasanj-panel .sj-release-html td { padding: 4px 8px; border: 1px solid var(--sj-border); }

	@media (max-width: 767px) {
		.sedasanj-panel { padding: 16px; }
		.sedasanj-panel .sj-hero { padding: 18px; }
		.sedasanj-panel .sj-brand { flex-direction: column; align-items: flex-start; gap: 12px; }
		.sedasanj-panel .sj-brand-text { padding-left: 0; border-left: 0; }
	}
</style>

<div class="container-fluid sedasanj-panel">

	<header class="sj-hero">
		<div class="sj-brand">
			<?php if ($logoSvg !== false): ?>
				<a class="sj-logo" href="https://sedasanj.ir" target="_blank" rel="noopener" title="sedasanj.ir"><?php echo $logoSvg; ?></a>
			<?php endif; ?>
			<div class="sj-brand-text">
				<h1><?php echo _("Seda Sanj"); ?></h1>
				<p><?php echo _("Call recording uploader &amp; AI transcription for FreePBX"); ?></p>
			</div>
		</div>
		<div class="sj-meta">
			<span class="sj-pill <?php echo $serviceStatus === 'running' ? 'is-running' : 'is-stopped'; ?>">
				<span class="sj-dot"></span>
				<?php echo $serviceStatus === 'running' ? _("Service running") : _("Service stopped"); ?>
			</span>
			<?php if ($moduleVersion['files'] !== ''): ?>
				<span class="sj-pill sj-version" title="<?php echo htmlspecialchars($moduleVersion['installed'] !== '' && $moduleVersion['installed'] !== $moduleVersion['files'] ? sprintf(_('Files are v%1$s, FreePBX has v%2$s registered - run fwconsole ma install recuploader'), $moduleVersion['files'], $moduleVersion['installed']) : _('Installed module version'), ENT_QUOTES, 'UTF-8'); ?>">v<?php echo htmlspecialchars($moduleVersion['files'], ENT_QUOTES, 'UTF-8'); ?><?php if ($moduleVersion['installed'] !== '' && $moduleVersion['installed'] !== $moduleVersion['files']): ?> <i class="fa fa-exclamation-triangle"></i><?php endif; ?></span>
			<?php endif; ?>
		</div>
	</header>

	<!-- Filled by the checkupdate AJAX call (see the self-update script below). -->
	<div id="sj-update-banner" class="sj-rtl" dir="rtl"></div>

	<?php if ($saved && $saveError === null): ?>
		<div class="alert alert-success alert-dismissible" role="alert">
			<button type="button" class="close" data-dismiss="alert" aria-label="<?php echo htmlspecialchars(_('Close'), ENT_QUOTES, 'UTF-8'); ?>">
				<span aria-hidden="true">&times;</span>
			</button>
			<strong><?php echo _("Settings saved."); ?></strong>
			<?php echo _("The configuration file was regenerated and the uploader service was restarted."); ?>
		</div>
	<?php elseif ($saved && $saveError !== null): ?>
		<div class="alert alert-danger alert-dismissible" role="alert">
			<button type="button" class="close" data-dismiss="alert" aria-label="<?php echo htmlspecialchars(_('Close'), ENT_QUOTES, 'UTF-8'); ?>">
				<span aria-hidden="true">&times;</span>
			</button>
			<strong><?php echo _("Settings NOT saved."); ?></strong>
			<?php echo $recuploader->linkifyErrorCodes($saveError); ?>
			<?php echo _(" The service was left running on its previous configuration."); ?>
		</div>
	<?php endif; ?>
	<?php if ($importMessage !== null): ?>
		<div class="alert alert-success"><?php echo htmlspecialchars($importMessage, ENT_QUOTES, 'UTF-8'); ?></div>
	<?php elseif (!$saved && $pageError !== null): ?>
		<div class="alert alert-danger"><?php echo $recuploader->linkifyErrorCodes($pageError); ?></div>
	<?php endif; ?>

	<?php $activation = $recuploader->getActivationStatus(); ?>
	<?php if ($activation['state'] !== 'ok'): ?>
		<div class="alert alert-warning" id="sj-activation" role="alert">
			<strong><i class="fa fa-exclamation-triangle"></i> <?php echo $activation['state'] === 'failed' ? _("Activation failed") : _("Activation required"); ?></strong>
			<span class="sj-code">[<?php echo htmlspecialchars($activation['code'], ENT_QUOTES, 'UTF-8'); ?>]</span>
			<p style="margin: 8px 0;"><?php echo _("The module files are installed, but the background service, update helper and recording hook need one step as root (Module Admin cannot do this for you). Run this command on the PBX, then reload this page:"); ?></p>
			<div class="input-group" style="max-width: 760px; direction: ltr;">
				<input type="text" readonly class="form-control" id="sj-activation-cmd" value="<?php echo htmlspecialchars($activation['command'], ENT_QUOTES, 'UTF-8'); ?>">
				<span class="input-group-btn"><button type="button" class="btn btn-default" id="sj-activation-copy"><i class="fa fa-clipboard"></i> <?php echo _("Copy"); ?></button></span>
			</div>
			<?php if ($activation['message'] !== ''): ?><p style="margin: 8px 0 0;"><small><?php echo htmlspecialchars($activation['message'], ENT_QUOTES, 'UTF-8'); ?></small></p><?php endif; ?>
			<p style="margin: 8px 0 0;"><small><a href="<?php echo htmlspecialchars(\Engine\ErrorCatalog::helpUrl($activation['code']), ENT_QUOTES, 'UTF-8'); ?>" target="_blank" rel="noopener"><?php echo _("Help for this step"); ?></a></small></p>
		</div>
	<?php endif; ?>

	<form method="post" action="config.php?display=recuploader" id="recuploader-form" class="form-horizontal" enctype="multipart/form-data">
		<input type="hidden" name="display" value="recuploader">
		<input type="hidden" name="sj_csrf" value="<?php echo htmlspecialchars($recuploader->csrfToken(), ENT_QUOTES, 'UTF-8'); ?>">

		<div class="sj-card">
		<!-- ================= Tab navigation ================= -->
		<ul class="nav nav-tabs" role="tablist">
			<li role="presentation" class="active">
				<a href="#tab-endpoint" aria-controls="tab-endpoint" role="tab" data-toggle="tab">
					<i class="fa fa-cloud-upload"></i> <?php echo _("Upload Endpoint"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-import" aria-controls="tab-import" role="tab" data-toggle="tab">
					<i class="fa fa-upload"></i> <?php echo _("Import Configuration"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-watcher" aria-controls="tab-watcher" role="tab" data-toggle="tab">
					<i class="fa fa-eye"></i> <?php echo _("Recording Watcher"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-missed-calls" aria-controls="tab-missed-calls" role="tab" data-toggle="tab">
					<i class="fa fa-phone"></i> <?php echo _("Missed Calls"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-voicemail" aria-controls="tab-voicemail" role="tab" data-toggle="tab">
					<i class="fa fa-envelope"></i> <?php echo _("Voicemail"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-post" aria-controls="tab-post" role="tab" data-toggle="tab">
					<i class="fa fa-check-circle"></i> <?php echo _("Post-Upload &amp; Archive"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-retry" aria-controls="tab-retry" role="tab" data-toggle="tab">
					<i class="fa fa-refresh"></i> <?php echo _("Retry Queue &amp; Sweeper"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-logging" aria-controls="tab-logging" role="tab" data-toggle="tab">
					<i class="fa fa-list-alt"></i> <?php echo _("Logging"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-health" aria-controls="tab-health" role="tab" data-toggle="tab">
					<i class="fa fa-heartbeat"></i> <?php echo _("Health &amp; Dependencies"); ?>
				</a>
			</li>
			<li role="presentation">
				<a href="#tab-changelog" aria-controls="tab-changelog" role="tab" data-toggle="tab">
					<i class="fa fa-history"></i> Release History
				</a>
			</li>
		</ul>

		<div class="tab-content">
			<div role="tabpanel" class="tab-pane" id="tab-import">
				<div class="alert alert-info"><?php echo _("Upload the versioned sedasanj-freepbx-config.json file. The file is validated locally and online before a masked preview is shown. Applying a preview replaces all supported settings and rolls back if the service cannot restart."); ?></div>
				<div class="form-group">
					<label class="col-sm-3 control-label" for="config_profile"><?php echo _("Configuration JSON"); ?></label>
					<div class="col-sm-6">
						<input type="hidden" name="MAX_FILE_SIZE" value="65536">
						<input type="file" class="form-control" id="config_profile" name="config_profile" accept="application/json,.json">
						<span class="help-block"><?php echo _("Maximum size: 64 KiB. Secrets are never rendered back into this page."); ?></span>
						<button type="submit" name="recuploader_import_preview" value="1" class="btn btn-default"><i class="fa fa-search"></i> <?php echo _("Validate & Preview"); ?></button>
					</div>
				</div>
				<?php if (is_array($importPreview)): ?>
					<hr>
					<h4><?php echo _("Validated Preview"); ?></h4>
					<div class="table-responsive"><table class="table table-striped table-condensed"><tbody>
					<?php foreach ($importPreview['settings'] as $key => $value): ?>
						<tr><th><?php echo htmlspecialchars($key, ENT_QUOTES, 'UTF-8'); ?></th><td><code><?php echo htmlspecialchars((string) $value, ENT_QUOTES, 'UTF-8'); ?></code></td></tr>
					<?php endforeach; ?>
					</tbody></table></div>
					<p><?php echo _("Tenant"); ?>: <strong><?php echo htmlspecialchars($importPreview['remote']['tenant'], ENT_QUOTES, 'UTF-8'); ?></strong> &middot; <?php echo _("Transport"); ?>: <strong><?php echo htmlspecialchars($importPreview['remote']['archive_format'], ENT_QUOTES, 'UTF-8'); ?></strong></p>
					<input type="hidden" name="import_token" value="<?php echo htmlspecialchars($importPreview['token'], ENT_QUOTES, 'UTF-8'); ?>">
					<button type="submit" name="recuploader_import_apply" value="1" class="btn btn-primary"><i class="fa fa-check"></i> <?php echo _("Apply Configuration"); ?></button>
				<?php endif; ?>
			</div>

			<!-- ================= Upload Endpoint ================= -->
			<div role="tabpanel" class="tab-pane active" id="tab-endpoint">

				<div class="form-group">
					<label class="col-sm-3 control-label" for="endpoint"><?php echo _("Endpoint URL"); ?></label>
					<div class="col-sm-6">
						<input type="text" class="form-control" id="endpoint" name="endpoint"
							value="<?php echo htmlspecialchars($s['endpoint']); ?>"
							placeholder="https://api.sedasanj.ir/v1/ingest/calls">
						<span class="help-block"><?php echo _("Full ingest endpoint URL. Must use HTTPS."); ?></span>
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="api_key"><?php echo _("API Key"); ?></label>
					<div class="col-sm-6">
						<input type="password" class="form-control" id="api_key" name="api_key"
							value="" placeholder="<?php echo $s['api_key'] !== '' ? htmlspecialchars(_('Configured - leave blank to keep'), ENT_QUOTES, 'UTF-8') : ''; ?>"
							autocomplete="new-password">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="auth_header">
						<?php echo _("Authentication"); ?>
						<?php echo $helpIcon(
							_('Authentication'),
							_("Header name and scheme used to send the API key. The ingest endpoint accepts either 'Authorization: Bearer &lt;api-key&gt;' (the default) or 'X-API-Key: &lt;api-key&gt;'. Leave the scheme blank when using the X-API-Key header form.")
						); ?>
					</label>
					<div class="col-sm-3">
						<input type="text" class="form-control" id="auth_header" name="auth_header"
							value="<?php echo htmlspecialchars($s['auth_header']); ?>"
							placeholder="<?php echo htmlspecialchars(_('Header name'), ENT_QUOTES, 'UTF-8'); ?>">
					</div>
					<div class="col-sm-3">
						<input type="text" class="form-control" id="auth_scheme" name="auth_scheme"
							value="<?php echo htmlspecialchars($s['auth_scheme']); ?>"
							placeholder="<?php echo htmlspecialchars(_('Scheme (e.g. Bearer)'), ENT_QUOTES, 'UTF-8'); ?>">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="archive_password">
						<?php echo _("ZIP Archive Password"); ?>
						<?php echo $helpIcon(
							_('ZIP Archive Password'),
							_("Only needed for password-protected AES-256 ZIP uploads. Sent as the X-CBI-Archive-Password header; the password is never placed in a URL or query string. Leave blank for normal (WAV / GZIP / unencrypted ZIP) uploads. Requires the vendored 7zzs binary for this box's architecture (x86_64/aarch64) - if it's missing, saving with a password set will fail at upload time with a clear error rather than silently.")
						); ?>
					</label>
					<div class="col-sm-6">
						<input type="password" class="form-control" id="archive_password" name="archive_password"
							value="" placeholder="<?php echo $s['archive_password'] !== '' ? htmlspecialchars(_('Configured - leave blank to keep'), ENT_QUOTES, 'UTF-8') : ''; ?>"
							autocomplete="new-password">
						<?php if ($s['archive_password'] !== ''): ?><label class="checkbox-inline"><input type="checkbox" name="clear_archive_password" value="1"> <?php echo _("Remove the current ZIP password"); ?></label><?php endif; ?>
						<span class="help-block"><?php echo _("Sent as the X-CBI-Archive-Password header; only used with AES-256 ZIP archives."); ?></span>
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="verify_tls"><?php echo _("Verify TLS Certificate"); ?></label>
					<div class="col-sm-6">
						<label class="switch">
							<input type="checkbox" id="verify_tls" name="verify_tls" value="1" <?php echo ($s['verify_tls'] === '1' ? 'checked' : ''); ?>>
							<span class="slider round"></span>
						</label>
						<span class="help-block"><?php echo _("Leave enabled unless you have a specific reason (e.g. a self-signed cert on an internal endpoint)."); ?></span>
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="voice_bridge_enabled">ارتباط زنده با صداسنج</label>
					<div class="col-sm-6">
						<label class="switch">
							<input type="checkbox" id="voice_bridge_enabled" name="voice_bridge_enabled" value="1" <?php echo ($s['voice_bridge_enabled'] === '1' ? 'checked' : ''); ?>>
							<span class="slider round"></span>
						</label>
						<span class="help-block">اتصال با همان کلید API ماژول انجام می‌شود. برای نمایش وضعیت داخلی‌ها، حساب محلی AMI خودکار ساخته می‌شود. پس از تغییر، Apply Config را بزنید. وضعیت اتصال در «سرورهای تلفنی» سازمان دیده می‌شود. این گزینه به‌تنهایی تماس صوتی را فعال نمی‌کند.</span>
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="timeout_seconds"><?php echo _("Timeout (seconds)"); ?></label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="timeout_seconds" name="timeout_seconds"
							value="<?php echo htmlspecialchars($s['timeout_seconds']); ?>" min="1">
					</div>
					<label class="col-sm-2 control-label" for="immediate_retries"><?php echo _("Immediate Retries"); ?></label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="immediate_retries" name="immediate_retries"
							value="<?php echo htmlspecialchars($s['immediate_retries']); ?>" min="0">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="upload_format">
						<?php echo _("Upload Transport"); ?>
						<?php echo $helpIcon(
							_('Upload Transport'),
							_("Must match the API key: GZIP, unencrypted ZIP, or AES-256 ZIP when an archive password is configured. This does not change the local mono archive format.")
						); ?>
					</label>
					<div class="col-sm-6">
						<select class="form-control" id="upload_format" name="upload_format">
							<option value="gzip" <?php echo ($s['upload_format'] === 'gzip' ? 'selected' : ''); ?>>GZIP</option>
							<option value="zip" <?php echo ($s['upload_format'] === 'zip' ? 'selected' : ''); ?>>ZIP</option>
							<option value="wav" <?php echo ($s['upload_format'] === 'wav' ? 'selected' : ''); ?>>WAV (legacy)</option>
						</select>
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label"><?php echo _("Extensions"); ?></label>
					<div class="col-sm-6">
						<button type="button" class="btn btn-default" id="sj-sync-extensions"><i class="fa fa-refresh"></i> <?php echo _("Sync extensions to Seda Sanj"); ?></button>
						<div id="sj-sync-extensions-result" class="help-block" role="status" aria-live="polite"></div>
						<span class="help-block"><?php echo _("Sends the FreePBX extension list so internal calls are recognised and each extension can be linked to a phonebook contact or an operator in the Seda Sanj panel. Save the settings first."); ?></span>
					</div>
				</div>

			</div><!-- /tab-endpoint -->

			<!-- ================= Recording Watcher ================= -->
			<div role="tabpanel" class="tab-pane" id="tab-watcher">

				<div class="form-group">
					<label class="col-sm-3 control-label" for="watch_dir"><?php echo _("Watch Directory"); ?></label>
					<div class="col-sm-6">
						<input type="text" class="form-control" id="watch_dir" name="watch_dir"
							value="<?php echo htmlspecialchars($s['watch_dir']); ?>">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="filename_pattern"><?php echo _("Filename Pattern (regex)"); ?></label>
					<div class="col-sm-8">
						<input type="text" class="form-control" id="filename_pattern" name="filename_pattern"
							value="<?php echo htmlspecialchars($s['filename_pattern']); ?>">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="exclude_patterns">
						<?php echo _("Exclude Pattern (regex)"); ?>
						<?php echo $helpIcon(
							_('Exclude Pattern'),
							_("Files matching this are ignored by the sweeper. Only needs to exclude the raw per-leg recv_*/trans_* files. The sweeper only ever recovers stereo_*.wav recordings that are still in the recording tree - it never uploads the local archive file.")
						); ?>
					</label>
					<div class="col-sm-8">
						<input type="text" class="form-control" id="exclude_patterns" name="exclude_patterns"
							value="<?php echo htmlspecialchars($s['exclude_patterns']); ?>">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="min_file_age_seconds"><?php echo _("Minimum File Age (seconds)"); ?></label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="min_file_age_seconds" name="min_file_age_seconds"
							value="<?php echo htmlspecialchars($s['min_file_age_seconds']); ?>" min="0">
					</div>
				</div>

			</div><!-- /tab-watcher -->

			<div role="tabpanel" class="tab-pane" id="tab-missed-calls">
				<div class="alert alert-info"><?php echo _("Missed calls are read from the Asterisk CDR table and uploaded without audio. Enable unanswered=yes in cdr.conf and reload CDR before turning this on."); ?></div>
				<div class="alert <?php echo ($missedCallSummary['cdr_available'] && $missedCallSummary['unanswered_ready']) ? 'alert-success' : 'alert-warning'; ?>">
					<?php echo $missedCallSummary['cdr_available'] ? _("CDR table is available.") : _("CDR table is unavailable."); ?>
					<?php echo $missedCallSummary['unanswered_ready'] ? _("Unanswered CDR recording is enabled.") : _("unanswered=yes is not enabled in cdr.conf."); ?>
				</div>
				<div class="row sj-stats">
					<div class="col-sm-4"><div class="sj-stat"><span><?php echo _("Queued"); ?></span><strong><?php echo (int) $missedCallSummary['queued']; ?></strong></div></div>
					<div class="col-sm-4"><div class="sj-stat"><span><?php echo _("Delivered markers"); ?></span><strong><?php echo (int) $missedCallSummary['delivered']; ?></strong></div></div>
					<div class="col-sm-4"><div class="sj-stat"><span><?php echo _("Failed"); ?></span><strong><?php echo (int) $missedCallSummary['failed']; ?></strong></div></div>
				</div>
				<div class="form-group"><label class="col-sm-3 control-label" for="missed_calls_enabled"><?php echo _("Enable Missed Calls"); ?></label><div class="col-sm-6"><label class="switch"><input type="checkbox" id="missed_calls_enabled" name="missed_calls_enabled" value="1" <?php echo ($s['missed_calls_enabled'] === '1' ? 'checked' : ''); ?>><span class="slider round"></span></label></div></div>
				<div class="form-group"><label class="col-sm-3 control-label" for="missed_calls_poll_interval_seconds"><?php echo _("Poll Interval (seconds)"); ?></label><div class="col-sm-3"><input type="number" class="form-control" id="missed_calls_poll_interval_seconds" name="missed_calls_poll_interval_seconds" min="10" max="3600" value="<?php echo htmlspecialchars($s['missed_calls_poll_interval_seconds']); ?>"></div></div>
			</div>

			<div role="tabpanel" class="tab-pane" id="tab-voicemail">
				<div class="alert alert-info"><?php echo _("Voicemail messages are copied and uploaded without changing, moving, or deleting anything in the mailbox. Each message is transcribed and analyzed without consuming call-processing credit. The first scan ignores existing messages unless backfill is enabled."); ?></div>
				<div class="row sj-stats">
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Uploaded"); ?></span><strong><?php echo (int) $voicemailSummary['uploaded']; ?></strong></div></div>
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Ignored existing messages"); ?></span><strong><?php echo (int) $voicemailSummary['ignored']; ?></strong></div></div>
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Awaiting retry"); ?></span><strong><?php echo (int) $voicemailSummary['spooled']; ?></strong></div></div>
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Failed"); ?></span><strong><?php echo (int) $voicemailSummary['failed']; ?></strong></div></div>
				</div>
				<div class="form-group">
					<label class="col-sm-3 control-label" for="voicemail_enabled"><?php echo _("Enable Voicemail Upload"); ?></label>
					<div class="col-sm-6"><label class="switch"><input type="checkbox" id="voicemail_enabled" name="voicemail_enabled" value="1" <?php echo ($s['voicemail_enabled'] === '1' ? 'checked' : ''); ?>><span class="slider round"></span></label></div>
				</div>
				<div class="form-group">
					<label class="col-sm-3 control-label" for="voicemail_spool_dir"><?php echo _("Voicemail Spool Directory"); ?></label>
					<div class="col-sm-6"><input class="form-control" id="voicemail_spool_dir" name="voicemail_spool_dir" value="<?php echo htmlspecialchars($s['voicemail_spool_dir']); ?>"></div>
				</div>
				<div class="form-group">
					<label class="col-sm-3 control-label" for="voicemail_folders"><?php echo _("Folders"); ?></label>
					<div class="col-sm-6"><input class="form-control" id="voicemail_folders" name="voicemail_folders" value="<?php echo htmlspecialchars($s['voicemail_folders']); ?>"><span class="help-block"><?php echo _("Comma-separated folder names. The temporary folder is always excluded."); ?></span></div>
				</div>
				<div class="form-group">
					<label class="col-sm-3 control-label" for="voicemail_mailbox_filter"><?php echo _("Mailbox Filter"); ?></label>
					<div class="col-sm-6"><input class="form-control" id="voicemail_mailbox_filter" name="voicemail_mailbox_filter" value="<?php echo htmlspecialchars($s['voicemail_mailbox_filter']); ?>" placeholder="1001,1002"><span class="help-block"><?php echo _("Leave blank to scan every mailbox."); ?></span></div>
				</div>
				<div class="form-group">
					<label class="col-sm-3 control-label" for="voicemail_backfill"><?php echo _("Upload Existing Messages"); ?></label>
					<div class="col-sm-6"><label class="switch"><input type="checkbox" id="voicemail_backfill" name="voicemail_backfill" value="1" <?php echo ($s['voicemail_backfill'] === '1' ? 'checked' : ''); ?>><span class="slider round"></span></label><span class="help-block"><?php echo _("Disabled by default. When enabled, all complete messages in selected folders are uploaded."); ?></span></div>
				</div>
				<div class="form-group">
					<label class="col-sm-3 control-label" for="voicemail_sweep_interval_seconds"><?php echo _("Scan Interval (seconds)"); ?></label>
					<div class="col-sm-3"><input type="number" class="form-control" id="voicemail_sweep_interval_seconds" name="voicemail_sweep_interval_seconds" min="10" max="86400" value="<?php echo htmlspecialchars($s['voicemail_sweep_interval_seconds']); ?>"></div>
				</div>
				<div class="form-group">
					<label class="col-sm-3 control-label" for="voicemail_audio_preference"><?php echo _("Audio Format Preference"); ?></label>
					<div class="col-sm-6"><input class="form-control" id="voicemail_audio_preference" name="voicemail_audio_preference" value="<?php echo htmlspecialchars($s['voicemail_audio_preference']); ?>"><span class="help-block"><?php echo _("Comma-separated source formats in priority order."); ?></span></div>
				</div>
			</div>

			<!-- ================= Post-Upload & Archive ================= -->
			<div role="tabpanel" class="tab-pane" id="tab-post">

				<div class="form-group">
					<label class="col-sm-3 control-label" for="on_success"><?php echo _("After a Successful Upload"); ?></label>
					<div class="col-sm-3">
						<select class="form-control" id="on_success" name="on_success">
							<?php foreach (array(
								'keep'   => _('Keep in place'),
								'delete' => _('Delete local file'),
								'move'   => _('Move to another directory'),
							) as $val => $label): ?>
								<option value="<?php echo $val; ?>" <?php echo ($s['on_success'] === $val ? 'selected' : ''); ?>><?php echo $label; ?></option>
							<?php endforeach; ?>
						</select>
					</div>
					<label class="col-sm-2 control-label" for="move_dir"><?php echo _("Move-to Directory"); ?></label>
					<div class="col-sm-3">
						<input type="text" class="form-control" id="move_dir" name="move_dir"
							value="<?php echo htmlspecialchars($s['move_dir']); ?>">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="archive_format">
						<?php echo _("Archive Format"); ?>
						<?php echo $helpIcon(
							_('Archive Format'),
							_("Format for the local mono copy kept alongside the original recording, encoded with the system ffmpeg binary. 'gsm' is the default; any format ffmpeg supports (mp3, ogg, opus, wav, ...) can be used instead - just set this to the desired file extension. Does not affect what's uploaded - that's always the original stereo recording.")
						); ?>
					</label>
					<div class="col-sm-3">
						<input type="text" class="form-control" id="archive_format" name="archive_format"
							value="<?php echo htmlspecialchars($s['archive_format']); ?>">
						<span class="help-block"><?php echo _("Mono copy kept alongside the original recording."); ?></span>
					</div>
				</div>

			</div><!-- /tab-post -->

			<!-- ================= Retry Queue & Sweeper ================= -->
			<div role="tabpanel" class="tab-pane" id="tab-retry">
				<div class="row sj-stats">
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Pending"); ?></span><strong><?php echo (int) $queueSummary['pending']; ?></strong></div></div>
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Blocked by credit"); ?></span><strong><?php echo (int) $queueSummary['blocked_credit']; ?></strong></div></div>
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Paused: key or account"); ?></span><strong><?php echo (int) $queueSummary['blocked_config']; ?></strong></div></div>
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Blocked by cloud storage"); ?></span><strong><?php echo (int) $queueSummary['blocked_storage']; ?></strong></div></div>
					<div class="col-sm-3"><div class="sj-stat"><span><?php echo _("Failed"); ?></span><strong><?php echo (int) $queueSummary['failed']; ?></strong></div></div>
				</div>
				<?php if ($queueSummary['last_error'] !== ''): ?><div class="alert alert-warning"><strong><?php echo _("Last error"); ?>:</strong> <?php echo $recuploader->linkifyErrorCodes($queueSummary['last_error']); ?></div><?php endif; ?>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="max_retries"><?php echo _("Max Retries"); ?></label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="max_retries" name="max_retries"
							value="<?php echo htmlspecialchars($s['max_retries']); ?>" min="0">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="credit_retry_seconds"><?php echo _("Credit Retry (s)"); ?></label>
					<div class="col-sm-3"><input type="number" class="form-control" id="credit_retry_seconds" name="credit_retry_seconds" value="<?php echo htmlspecialchars($s['credit_retry_seconds']); ?>" min="60"></div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="retry_base_seconds">
						<?php echo _("Retry Base (s)"); ?>
						<?php echo $helpIcon(_('Retry Base'), _('Initial delay before the first retry attempt.')); ?>
					</label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="retry_base_seconds" name="retry_base_seconds"
							value="<?php echo htmlspecialchars($s['retry_base_seconds']); ?>" min="0">
					</div>
					<label class="col-sm-2 control-label" for="retry_max_seconds">
						<?php echo _("Retry Cap (s)"); ?>
						<?php echo $helpIcon(_('Retry Cap'), _('Maximum delay between retry attempts, after backoff.')); ?>
					</label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="retry_max_seconds" name="retry_max_seconds"
							value="<?php echo htmlspecialchars($s['retry_max_seconds']); ?>" min="0">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="sweep_interval_seconds"><?php echo _("Sweep Interval (s)"); ?></label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="sweep_interval_seconds" name="sweep_interval_seconds"
							value="<?php echo htmlspecialchars($s['sweep_interval_seconds']); ?>" min="0">
					</div>
					<label class="col-sm-2 control-label" for="stale_processing_seconds">
						<?php echo _("Stale After (s)"); ?>
						<?php echo $helpIcon(
							_('Stale After'),
							_("How long an item can sit in 'processing' before the sweeper considers it stale and requeues it.")
						); ?>
					</label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="stale_processing_seconds" name="stale_processing_seconds"
							value="<?php echo htmlspecialchars($s['stale_processing_seconds']); ?>" min="0">
					</div>
				</div>

				<div class="form-group">
					<label class="col-sm-3 control-label" for="retention_days"><?php echo _("Retention (days)"); ?></label>
					<div class="col-sm-3">
						<input type="number" class="form-control" id="retention_days" name="retention_days"
							value="<?php echo htmlspecialchars($s['retention_days']); ?>" min="0">
					</div>
				</div>

			</div><!-- /tab-retry -->

			<!-- ================= Logging ================= -->
			<div role="tabpanel" class="tab-pane" id="tab-logging">

				<!-- Log viewer: separate GET form. Inputs use form="log-viewer-form"
				     so they submit to the standalone <form> rendered after the
				     main settings form (nested <form> elements are invalid HTML). -->

				<div class="sj-log-controls">
					<input form="log-viewer-form" type="hidden" name="display" value="recuploader">
					<input form="log-viewer-form" type="hidden" name="tab" value="logging">

					<div class="sj-log-field">
						<label for="log_source">Log source</label>
						<select form="log-viewer-form" class="form-control" id="log_source" name="log_source">
							<?php foreach ($logSources as $source => $label): ?>
								<option value="<?php echo $source; ?>" <?php echo ($logView['source'] === $source ? 'selected' : ''); ?>><?php echo $label; ?></option>
							<?php endforeach; ?>
						</select>
					</div>

					<div class="sj-log-field">
						<label for="log_min_level">Minimum level</label>
						<select form="log-viewer-form" class="form-control" id="log_min_level" name="log_min_level" dir="ltr"
							<?php echo ($logView['source'] === 'queue' ? 'disabled' : ''); ?>>
							<?php foreach ($logLevels as $lvl): ?>
								<option value="<?php echo $lvl; ?>" <?php echo ($logView['min_level'] === $lvl ? 'selected' : ''); ?>><?php echo $lvl === 'ALL' ? 'All' : $lvl; ?></option>
							<?php endforeach; ?>
						</select>
					</div>

					<div class="sj-log-field">
						<label for="log_max_lines">Line count</label>
						<input form="log-viewer-form" type="number" class="form-control" id="log_max_lines" name="log_max_lines"
							value="<?php echo $logView['max_lines']; ?>" min="10" max="<?php echo \FreePBX\modules\LogViewer::MAX_LINES; ?>" required>
					</div>

					<button id="log-refresh-btn" form="log-viewer-form" type="submit" class="btn btn-default">
						<i class="fa fa-refresh" aria-hidden="true"></i> Refresh
					</button>
					<button id="log-copy-btn" type="button" class="btn btn-default" <?php echo ($logView['count'] === 0 ? 'disabled' : ''); ?>>
						<i class="fa fa-clipboard" aria-hidden="true"></i> Copy all log lines
					</button>
				</div>

				<div id="log-viewer-results">
					<pre class="sj-log" id="log-viewer-text" dir="ltr" tabindex="0" aria-label="Log text" <?php echo ($logView['count'] === 0 ? 'hidden' : ''); ?>><?php
						echo htmlspecialchars(implode("\n", $logView['lines']), ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
					?></pre>
					<p class="text-muted">
						<code id="log-viewer-path" dir="ltr"><?php echo htmlspecialchars($logView['path'], ENT_QUOTES, 'UTF-8'); ?></code>
						<span id="log-viewer-summary"><?php
							if ($logView['code'] !== '') {
								echo $logUnavailable . ' (' . $logView['code'] . ')';
							} elseif ($logView['count'] === 0) {
								echo $logEmpty;
							} else {
								echo $logView['count'] . ' lines';
							}
						?></span>
					</p>
					<div id="log-viewer-status" role="status"></div>
				</div>

			</div><!-- /tab-logging -->

			<!-- ================= Changelog (loaded on first open) ================= -->
			<div role="tabpanel" class="tab-pane" id="tab-health">
				<p class="help-block"><?php echo _("Everything the module needs on this PBX. Required items must be green for recordings to flow; yellow items only disable an optional feature."); ?></p>
				<div class="alert alert-info" id="sj-health-summary" style="display:none;"></div>
				<p>
					<button type="button" class="btn btn-default" id="sj-health-refresh"><i class="fa fa-refresh"></i> <?php echo _("Re-check"); ?></button>
					<button type="submit" name="recuploader_bundle" value="1" class="btn btn-default" title="<?php echo htmlspecialchars(_("Secrets and phone numbers are removed. Attach it to your support request."), ENT_QUOTES, 'UTF-8'); ?>"><i class="fa fa-download"></i> <?php echo _("Download support bundle"); ?></button>
				</p>
				<div id="sj-health-install" class="alert alert-info" style="display:none;"><pre style="max-height: 220px; overflow: auto; margin: 0;"></pre></div>
				<div class="table-responsive"><table class="table table-striped table-condensed" id="sj-health-table">
					<thead><tr><th><?php echo _("Group"); ?></th><th><?php echo _("Item"); ?></th><th><?php echo _("Status"); ?></th><th><?php echo _("Details"); ?></th><th></th></tr></thead>
					<tbody><tr><td colspan="5"><?php echo _("Loading..."); ?></td></tr></tbody>
				</table></div>
			</div><!-- /tab-health -->

			<div role="tabpanel" class="tab-pane sj-rtl" id="tab-changelog" dir="rtl">
				<div id="sj-update-check-note" class="alert alert-warning" style="display: none;"></div>
				<div id="sj-changelog"><p class="text-muted"><span class="sj-loader" role="status" aria-label="در حال پردازش"><span></span><span></span><span></span><span></span></span> در حال دریافت تاریخچهٔ نسخه‌ها...</p></div>
			</div><!-- /tab-changelog -->

		</div><!-- /tab-content -->

		<div class="form-group sj-actions">
			<div class="col-sm-offset-3 col-sm-9">
				<button type="submit" name="recuploader_save" value="1" class="btn btn-sj">
					<i class="fa fa-save"></i> <?php echo _("Save &amp; Restart Service"); ?>
				</button>
			</div>
		</div>
		</div><!-- /sj-card -->

	</form>

	<!-- Standalone GET form referenced by the log-viewer controls via the
	     HTML5 form="log-viewer-form" attribute (see #tab-logging). -->
	<form id="log-viewer-form" method="get" action="config.php"></form>

	<!-- ================= Service Information ================= -->
	<div class="panel panel-default sj-card sj-info">
		<div class="panel-heading">
			<h3 class="panel-title"><i class="fa fa-info-circle"></i> <?php echo _("Service Information"); ?></h3>
		</div>
		<div class="panel-body">
			<dl class="dl-horizontal" style="margin-bottom: 0;">
				<dt><?php echo _("Service"); ?></dt>
				<dd><code>asterisk-recording-uploader.service</code></dd>

				<dt><?php echo _("Config file"); ?></dt>
				<dd><code>/etc/asterisk-recording-uploader/config.ini</code></dd>

				<dt><?php echo _("Log file"); ?></dt>
				<dd><code>/var/log/asterisk-recording-uploader/uploader.log</code></dd>

				<dt><?php echo _("Journal"); ?></dt>
				<dd><code>journalctl -u asterisk-recording-uploader.service</code></dd>
			</dl>
		</div>
	</div>

	<footer class="sj-footer">
		<?php if ($logoSvg !== false): ?><span class="sj-logo"><?php echo $logoSvg; ?></span>&middot;<?php endif; ?>
		<a href="https://sedasanj.ir" target="_blank" rel="noopener">sedasanj.ir</a>
	</footer>

	<div id="sj-changelog-modal" class="sj-modal sj-rtl" dir="rtl" role="dialog" aria-modal="true" aria-labelledby="sj-changelog-modal-title">
		<div class="sj-modal-box">
			<div class="sj-modal-head">
				<h4 id="sj-changelog-modal-title">تغییرات نسخهٔ جدید</h4>
				<button type="button" class="sj-modal-close" aria-label="بستن">&times;</button>
			</div>
			<div class="sj-modal-body"></div>
		</div>
	</div>

</div>

<script>
	$(function () {
		$('#api_key, #archive_password').each(function () {
			var input = this;
			var showLabel = 'نمایش رمز';
			var hideLabel = 'پنهان‌سازی رمز';
			var toggle = $('<button type="button" class="btn btn-default"></button>')
				.attr('aria-controls', input.id)
				.text(showLabel)
				.on('click', function () {
					var show = input.type === 'password';
					input.type = show ? 'text' : 'password';
					$(this).text(show ? hideLabel : showLabel);
				});
			$(input).wrap('<div class="input-group"></div>');
			$(input).after($('<span class="input-group-btn"></span>').append(toggle));
		});

		var sjTabNames = [
			'endpoint', 'import', 'watcher', 'missed-calls', 'voicemail',
			'post', 'retry', 'health', 'logging', 'changelog'
		];

		function sjTabNameFromHref(href) {
			var name = String(href || '').replace(/^#tab-/, '');
			return $.inArray(name, sjTabNames) === -1 ? 'endpoint' : name;
		}

		function sjPersistActiveTab(name) {
			var url = new URL(window.location.href);
			url.searchParams.set('display', 'recuploader');
			url.searchParams.set('tab', name);
			window.history.replaceState({}, '', url.toString());
			$('#recuploader-form').attr('action', 'config.php?' + url.searchParams.toString());
		}

		var requestedTab = new URL(window.location.href).searchParams.get('tab') || 'endpoint';
		if ($.inArray(requestedTab, sjTabNames) === -1) { requestedTab = 'endpoint'; }
		$('.sedasanj-panel a[data-toggle="tab"]').on('shown.bs.tab', function (event) {
			sjPersistActiveTab(sjTabNameFromHref($(event.target).attr('href')));
		});
		$('#recuploader-form').on('submit', function () {
			var href = $('.sedasanj-panel .nav-tabs li.active a[data-toggle="tab"]').attr('href');
			sjPersistActiveTab(sjTabNameFromHref(href));
		});

		/* ---- Initialize help popovers -----------------------------------
		 * FreePBX's admin chrome does not auto-init popovers for custom
		 * modules, so we do it explicitly here. container: 'body' keeps the
		 * popover from being clipped by the tab pane; html: true lets us
		 * render the (already-escaped) data-content / data-original-title
		 * values correctly. */
		$('[data-toggle="popover"]').each(function () {
			var $el = $(this);
			$el.popover({
				trigger:   'hover',
				placement: $el.data('placement') || 'top',
				container: 'body',
				html:      true,
				title:     $el.attr('data-original-title') || '',
				content:   $el.attr('data-content') || ''
			});
		});

		/* ---- Gzip confirmation -----------------------------------------
		 * Toggling gzip (either direction) changes what the endpoint
		 * receives, so ask first. Cancel reverts the checkbox; OK leaves it
		 * toggled (the page's Save button is still needed to persist it). */
		$('select[name="upload_format"]').on('change', function () {
			var $select = $(this);
			var previous = $select.data('previous') || 'gzip';
			var msg = <?php echo json_encode(_("Turning gzip on/off changes what your endpoint receives. Make sure your endpoint is updated to match before saving. Continue?")); ?>;
			if (!confirm(msg)) {
				$select.val(previous);
			} else {
				$select.data('previous', $select.val());
			}
		}).data('previous', $('select[name="upload_format"]').val());

		function aruEscapeHtml(str) {
			return $('<div>').text(String(str)).html();
		}

		var $logText = $('#log-viewer-text');
		var $logStatus = $('#log-viewer-status');
		var $logCopy = $('#log-copy-btn');
		var $logRefresh = $('#log-refresh-btn');
		var $logSource = $('#log_source');
		var $logLevel = $('#log_min_level');
		var $logLimit = $('#log_max_lines');
		var logRequest;
		var logUnavailable = <?php echo json_encode($logUnavailable); ?>;
		var logEmpty = <?php echo json_encode($logEmpty); ?>;

		function renderLog(data) {
			$logText.text(data.lines.join('\n')).prop('hidden', data.count === 0);
			$logText.scrollTop(0).scrollLeft(0);
			$logCopy.prop('disabled', data.count === 0);
			$('#log-viewer-path').text(data.path);
			$('#log-viewer-summary').text(data.code ? logUnavailable + ' (' + data.code + ')'
				: (data.count ? data.count + ' lines' : logEmpty));

			$logSource.val(data.source);
			$logLevel.val(data.min_level).prop('disabled', data.source === 'queue');
			$logLimit.val(data.max_lines);
			var url = new URL(window.location.href);
			url.searchParams.set('log_source', data.source);
			url.searchParams.set('log_min_level', data.min_level);
			url.searchParams.set('log_max_lines', data.max_lines);
			window.history.replaceState({}, '', url.toString());
		}

		$('#log-viewer-form').on('submit', function (event) {
			event.preventDefault();
			if (logRequest) {
				logRequest.abort();
			}
			$logRefresh.prop('disabled', true);
			$logStatus.text('');
			$('#log-viewer-results').attr('aria-busy', 'true');
			logRequest = $.ajax({
				url: (window.FreePBX && FreePBX.ajaxurl) ? FreePBX.ajaxurl : 'ajax.php',
				method: 'POST',
				dataType: 'json',
				data: {
					module: 'recuploader',
					command: 'getlogs',
					sj_csrf: sjCsrf,
					log_source: $logSource.val(),
					log_min_level: $logLevel.val(),
					log_max_lines: $logLimit.val()
				}
			}).done(function (data) {
				if (data && data.status === true) {
					renderLog(data);
				} else {
					$logStatus.text('Could not load the log. Try refreshing again.');
				}
			}).fail(function (xhr, status) {
				if (status !== 'abort') {
					$logStatus.text('Could not load the log. Try refreshing again.');
				}
			}).always(function () {
				logRequest = null;
				$logRefresh.prop('disabled', false);
				$('#log-viewer-results').attr('aria-busy', 'false');
			});
		});

		$logSource.on('change', function () {
			$logLevel.prop('disabled', $logSource.val() === 'queue');
			$('#log-viewer-form').triggerHandler('submit');
		});

		$logCopy.on('click', function () {
			var value = $logText.text();
			if (!value) {
				return;
			}
			function copied() {
				$logStatus.text('All displayed log lines copied.');
			}
			function copySelection() {
				$logText.focus();
				var selection = window.getSelection();
				var range = document.createRange();
				range.selectNodeContents($logText[0]);
				selection.removeAllRanges();
				selection.addRange(range);
				try {
					if (document.execCommand('copy')) {
						selection.removeAllRanges();
						$logCopy.focus();
						copied();
						return;
					}
				} catch (error) {
					// Keep the selection available for the browser's copy shortcut.
				}
				$logStatus.text('Log text selected. Press Ctrl+C or Command+C to copy.');
			}
			if (navigator.clipboard && navigator.clipboard.writeText) {
				navigator.clipboard.writeText(value).then(copied, copySelection);
			} else {
				copySelection();
			}
		});

		/* ---- Self-update ------------------------------------------------
		 * checkupdate runs on every load. It shows the banner when a newer
		 * release exists, or jumps straight back into the progress view if
		 * an update job is still running (e.g. the page was reloaded
		 * mid-update). startupdate returns a job id at once; the root helper
		 * then reports progress through updatestatus, polled every 1.5s.
		 * While `fwconsole ma install` replaces this module, ajax.php can
		 * briefly fail, so poll errors are tolerated rather than fatal. */
		var sjAjaxUrl = (window.FreePBX && FreePBX.ajaxurl) ? FreePBX.ajaxurl : 'ajax.php';
		var sjSeverity = { normal: 'عادی', recommended: 'توصیه‌شده', critical: 'بحرانی', security: 'امنیتی' };
		var sjSteps = [
			['verify', 'بررسی امضا و یکپارچگی بسته'],
			['extract', 'استخراج و اعتبارسنجی بسته'],
			['backup', 'پشتیبان‌گیری از نصب فعلی'],
			['swap', 'جایگزینی فایل‌های ماژول'],
			['install', 'نصب ماژول (fwconsole ma install)'],
			['activate', 'فعال‌سازی سرویس و هوک ضبط (root)'],
			['reload', 'اعمال تنظیمات FreePBX'],
			['health', 'بررسی سلامت سرویس'],
			['report', 'ارسال گزارش به سرور']
		];
		var sjReasons = {
			sodium: 'افزونهٔ PHP sodium روی این سرور نصب نیست (برای نمونه php-sodium را نصب کنید).',
			helper: 'ابزار بروزرسانی روی سرور نصب نشده است؛ یک‌بار install.sh را با دسترسی root اجرا کنید.',
			signing_key: 'کلید امضای نسخه‌ها روی این سرور پیکربندی نشده است.',
			exec: 'تابع exec در PHP غیرفعال است.'
		};
		var sjCurrentVersion = <?php echo json_encode($moduleVersion['files']); ?>;
		var sjPollErrors = 0;
		var sjCsrf = <?php echo json_encode($recuploader->csrfToken()); ?>;
		$('#sj-activation-copy').on('click', function () {
			var field = document.getElementById('sj-activation-cmd');
			field.select();
			try { document.execCommand('copy'); } catch (e) {}
		});

		function sjCall(command, data, method) {
			return $.ajax({
				url: sjAjaxUrl,
				method: method || 'GET',
				dataType: 'json',
				timeout: command === 'startupdate' ? 330000 : 20000,
				headers: { 'X-SJ-CSRF': sjCsrf },
				data: $.extend({ module: 'recuploader', command: command }, data || {})
			});
		}

		$('#sj-sync-extensions').on('click', function () {
			var $btn = $(this).prop('disabled', true);
			var $out = $('#sj-sync-extensions-result').removeClass('text-danger text-success').text(<?php echo json_encode(_("Syncing...")); ?>);
			sjCall('syncextensions', { sj_csrf: sjCsrf }, 'POST').done(function (r) {
				if (r && r.status) {
					$out.addClass('text-success').text(<?php echo json_encode(_("Synced")); ?> + ': ' + r.total + ' | +' + r.created + ' / ~' + r.updated + ' / -' + r.deactivated);
				} else {
					var msg = (r && r.message) ? r.message : <?php echo json_encode(_("Sync failed.")); ?>;
					$out.addClass('text-danger').text(msg + (r && r.code ? ' [' + r.code + ']' : ''));
				}
			}).fail(function () {
				$out.addClass('text-danger').text(<?php echo json_encode(_("The request failed. Check the connection and try again.")); ?>);
			}).always(function () { $btn.prop('disabled', false); });
		});

		/* Health & Dependencies tab */
		var sjHealthLoaded = false;
		function sjHealthRender(r) {
			var $body = $('#sj-health-table tbody').empty();
			var badge = { ok: 'label-success', warn: 'label-warning', fail: 'label-danger' };
			var text = { ok: <?php echo json_encode(_("OK")); ?>, warn: <?php echo json_encode(_("Optional")); ?>, fail: <?php echo json_encode(_("Fix needed")); ?> };
			$.each(r.rows, function (_, row) {
				var $tr = $('<tr>');
				$tr.append($('<td>').text(row.group)).append($('<td>').text(row.label + (row.required ? '' : ' (optional)')));
				$tr.append($('<td>').append($('<span class="label">').addClass(badge[row.status] || 'label-default').text(text[row.status] || row.status)));
				var $detail = $('<td>').text(row.detail);
				if (row.status !== 'ok' && row.action) { $detail.append($('<div class="text-muted">').append($('<small>').text(row.action))); }
				if (row.status !== 'ok' && row.code) {
					$detail.append(' ').append($('<small>').append($('<a target="_blank" rel="noopener">').attr('href', 'https://sedasanj.ir/help/errors/' + encodeURIComponent(row.code)).text('[' + row.code + ']')));
				}
				$tr.append($detail);
				var $action = $('<td>');
				if (row.status !== 'ok' && row.install_module) {
					$action.append($('<button type="button" class="btn btn-xs btn-primary sj-dep-install">').attr('data-module', row.install_module).text(<?php echo json_encode(_("Install")); ?>));
				}
				$body.append($tr.append($action));
			});
			$('#sj-health-summary').removeClass('alert-info alert-success alert-danger alert-warning')
				.addClass(r.ok ? (r.warnings ? 'alert-warning' : 'alert-success') : 'alert-danger')
				.text(r.ok ? <?php echo json_encode(_("All required items are in place.")); ?> + (r.warnings ? ' (' + r.warnings + ' optional)' : '')
					: r.blocking + ' ' + <?php echo json_encode(_("required item(s) need attention.")); ?>).show();
		}
		function sjHealthLoad() {
			$('#sj-health-table tbody').html('<tr><td colspan="5">' + <?php echo json_encode(_("Checking...")); ?> + '</td></tr>');
			sjCall('deps').done(function (r) {
				if (r && r.rows) { sjHealthRender(r); sjHealthLoaded = true; }
				else { $('#sj-health-table tbody').html('<tr><td colspan="5" class="text-danger">' + <?php echo json_encode(_("The check failed. Reload the page.")); ?> + '</td></tr>'); }
			}).fail(function () {
				$('#sj-health-table tbody').html('<tr><td colspan="5" class="text-danger">' + <?php echo json_encode(_("The check could not be run (connection error).")); ?> + '</td></tr>');
			});
		}
		function sjDepPoll(job) {
			sjCall('depstatus', { job: job }).done(function (r) {
				var $box = $('#sj-health-install').show();
				$box.find('pre').text(r.log_tail || '');
				if (r.state === 'running') { setTimeout(function () { sjDepPoll(job); }, 2000); }
				else { sjHealthLoad(); }
			});
		}
		$(document).on('click', '.sj-dep-install', function () {
			var module = $(this).attr('data-module');
			if (!window.confirm(<?php echo json_encode(_("Download and install this FreePBX module from the Sangoma repository now?")); ?> + '\n' + module)) { return; }
			$(this).prop('disabled', true);
			sjCall('installdep', { module: module }, 'POST').done(function (r) {
				if (r && r.status) { $('#sj-health-install').show().find('pre').text(<?php echo json_encode(_("Installing...")); ?>); sjDepPoll(r.job); }
				else { window.alert((r && r.message) || <?php echo json_encode(_("Could not start the installation.")); ?>); sjHealthLoad(); }
			});
		});
		$('#sj-health-refresh').on('click', sjHealthLoad);
		$('a[href="#tab-health"]').on('shown.bs.tab', function () { if (!sjHealthLoaded) { sjHealthLoad(); } });

		function sjSevBadge(sev) {
			sev = sjSeverity[sev] ? sev : 'normal';
			return '<span class="sj-badge sev-' + sev + '">' + sjSeverity[sev] + '</span>';
		}

		function sjDate(iso) {
			var d = iso ? new Date(iso) : null;
			if (!d || isNaN(d.getTime())) { return ''; }
			try { return d.toLocaleDateString('fa-IR', { year: 'numeric', month: 'long', day: 'numeric' }); } catch (e) { return d.toISOString().slice(0, 10); }
		}

		// Item HTML is already reduced to a tag allowlist server-side
		// (Recuploader::sanitizeChangelogHtml()); everything else is escaped.
		function sjTimeline(items) {
			if (!items || !items.length) { return '<p class="text-muted">هنوز تغییری ثبت نشده است.</p>'; }
			var html = '<ul class="sj-timeline">';
			$.each(items, function (i, item) {
				var sev = sjSeverity[item.severity] ? item.severity : 'normal';
				html += '<li class="sev-' + sev + '"><div class="sj-release-head">'
					+ '<strong>نسخهٔ ' + aruEscapeHtml(item.version) + '</strong>' + sjSevBadge(sev)
					+ (item.version === sjCurrentVersion ? '<span class="sj-badge is-current">نسخهٔ فعلی</span>' : '')
					+ '<span class="sj-release-date">' + aruEscapeHtml(sjDate(item.published_at)) + '</span></div>'
					+ (item.title ? '<div><strong>' + aruEscapeHtml(item.title) + '</strong></div>' : '')
					+ '<div class="sj-release-html">' + (item.html || '') + '</div></li>';
			});
			return html + '</ul>';
		}

		function sjOpenModal(title, bodyHtml) {
			var $m = $('#sj-changelog-modal');
			$m.find('#sj-changelog-modal-title').text(title);
			$m.find('.sj-modal-body').html(bodyHtml);
			$m.addClass('is-open');
		}
		$('#sj-changelog-modal').on('click', function (e) {
			if (e.target === this || $(e.target).closest('.sj-modal-close').length) { $(this).removeClass('is-open'); }
		});
		$(document).on('keydown', function (e) {
			if (e.key === 'Escape') { $('#sj-changelog-modal').removeClass('is-open'); }
		});

		function sjRenderBanner(d) {
			var latest = d.latest;
			var sev = sjSeverity[latest.severity] ? latest.severity : 'normal';
			var html = '<div class="sj-update-card sev-' + sev + '">'
				+ '<div class="sj-update-head"><i class="fa fa-arrow-circle-up" style="color: var(--sj-primary); font-size: 20px;"></i>'
				+ '<h4>نسخهٔ ' + aruEscapeHtml(latest.version) + ' ماژول صداسنج منتشر شد</h4>' + sjSevBadge(sev) + '</div>'
				+ '<p class="sj-update-sub">' + (latest.title ? aruEscapeHtml(latest.title) + ' &middot; ' : '')
				+ 'نسخهٔ فعلی شما ' + aruEscapeHtml(d.current) + ' است.'
				+ (latest.published_at ? ' تاریخ انتشار: ' + aruEscapeHtml(sjDate(latest.published_at)) : '') + '</p>'
				+ '<div class="sj-update-actions">'
				+ '<button type="button" class="btn btn-default" id="sj-show-changes"><i class="fa fa-list-ul"></i> مشاهدهٔ تغییرات</button>';
			if (d.capability && d.capability.auto) {
				html += '<button type="button" class="btn btn-sj" id="sj-start-update"><i class="fa fa-download"></i> بروزرسانی به نسخهٔ ' + aruEscapeHtml(latest.version) + '</button>';
			}
			html += '</div>';
			if (!d.capability || !d.capability.auto) {
				var reasons = $.map((d.capability && d.capability.reasons) || [], function (r) { return '<li>' + aruEscapeHtml(sjReasons[r] || r) + '</li>'; });
				html += '<div class="alert alert-warning" style="margin: 14px 0 0;"><strong>بروزرسانی خودکار روی این سرور در دسترس نیست.</strong>'
					+ ' بستهٔ نسخهٔ جدید را از پنل صداسنج یا پشتیبانی دریافت و دستی نصب کنید.<ul style="margin: 6px 0 0;">' + reasons.join('') + '</ul></div>';
			}
			html += '<div id="sj-update-error"></div></div>';
			$('#sj-update-banner').html(html);
			$('#sj-show-changes').on('click', function () {
				sjOpenModal('تغییرات تا نسخهٔ ' + latest.version, sjTimeline(d.changelog));
			});
			$('#sj-start-update').on('click', function () {
				if (!confirm('ماژول به نسخهٔ ' + latest.version + ' بروزرسانی شود؟ پیش از نصب از وضعیت فعلی پشتیبان گرفته می‌شود و در صورت خطا نسخهٔ فعلی بازگردانده می‌شود.')) { return; }
				sjStartUpdate(latest.id, latest.version, $(this));
			});
		}

		function sjStartUpdate(releaseId, version, $btn) {
			if ($btn) { $btn.prop('disabled', true).html(sjLoader + ' در حال دانلود و بررسی بسته...'); }
			sjCall('startupdate', { release_id: releaseId }, 'POST').done(function (r) {
				if (r && r.status && r.job) {
					sjShowProgress(r.job, version);
				} else {
					sjBannerError((r && r.message) || 'شروع بروزرسانی ناموفق بود.', $btn, version);
				}
			}).fail(function () {
				sjBannerError('ارتباط با سرور برای شروع بروزرسانی برقرار نشد.', $btn, version);
			});
		}

		function sjBannerError(message, $btn, version) {
			var $target = $('#sj-update-error').length ? $('#sj-update-error') : $('#sj-update-result');
			$target.html('<div class="alert alert-danger" style="margin: 14px 0 0;">' + aruEscapeHtml(message) + '</div>');
			if ($btn) { $btn.prop('disabled', false).html('<i class="fa fa-download"></i> بروزرسانی به نسخهٔ ' + aruEscapeHtml(version)); }
		}

		var sjLoader = '<span class="sj-loader" role="status" aria-label="در حال پردازش"><span></span><span></span><span></span><span></span></span>';

		function sjShowProgress(job, version) {
			var steps = $.map(sjSteps, function (s) {
				return '<li data-step="' + s[0] + '"><i class="fa fa-circle-o"></i><span>' + s[1] + '</span></li>';
			}).join('');
			$('#sj-update-banner').html('<div class="sj-update-card" id="sj-update-progress">'
				+ '<div class="sj-update-head">'+ sjLoader +''
				+ '<h4>در حال بروزرسانی' + (version ? ' به نسخهٔ ' + aruEscapeHtml(version) : '') + '</h4></div>'
				+ '<p class="sj-update-sub" id="sj-update-note">لطفاً تا پایان کار این صفحه را نبندید؛ در صورت بستن، با بازکردن دوباره پیشرفت نمایش داده می‌شود.</p>'
				+ '<div class="sj-progress"><span></span></div>'
				+ '<ul class="sj-steps">' + steps + '</ul>'
				+ '<div id="sj-update-result"></div>'
				+ '<details><summary>جزئیات فنی</summary><pre class="sj-log" id="sj-update-log"></pre></details></div>');
			sjPollErrors = 0;
			sjPoll(job, version);
		}

		function sjPoll(job, version) {
			sjCall('updatestatus', { job: job }).done(function (s) {
				if (!s || !s.status) {
					sjPollErrors++;
					if (sjPollErrors > 20) { return sjFinish({ state: 'failed', message: (s && s.message) || 'وضعیت بروزرسانی پیدا نشد.' }, job, version); }
				} else {
					sjPollErrors = 0;
					sjRenderStatus(s);
					if (s.state === 'succeeded' || s.state === 'failed' || s.state === 'rolled_back') { return sjFinish(s, job, version || s.to_version); }
				}
				setTimeout(function () { sjPoll(job, version); }, 1500);
			}).fail(function () {
				// Expected for a few seconds while the module itself is being reinstalled.
				sjPollErrors++;
				$('#sj-update-note').text(sjPollErrors > 8
					? 'پاسخی از سرور دریافت نشد؛ بروزرسانی در پس‌زمینه ادامه دارد و دوباره تلاش می‌شود...'
					: 'لطفاً تا پایان کار این صفحه را نبندید؛ در صورت بستن، با بازکردن دوباره پیشرفت نمایش داده می‌شود.');
				setTimeout(function () { sjPoll(job, version); }, sjPollErrors > 8 ? 4000 : 1500);
			});
		}

		function sjRenderStatus(s) {
			var states = {};
			$.each(s.steps || [], function (i, st) { states[st.id] = st.state; });
			var icons = { pending: 'fa-circle-o', done: 'fa-check', failed: 'fa-times', skipped: 'fa-minus' };
			$('#sj-update-progress .sj-steps li').each(function () {
				var st = states[$(this).data('step')] || 'pending';
				$(this).attr('class', 'is-' + st).children('.fa, .sj-loader').first()
					.replaceWith(st === 'running' ? sjLoader : '<i class="fa ' + (icons[st] || icons.pending) + '"></i>');
			});
			$('#sj-update-progress .sj-progress > span').css('width', Math.max(0, Math.min(100, s.percent || 0)) + '%');
			$('#sj-update-log').text(s.log_tail || '');
		}

		function sjFinish(s, job, version) {
			var $head = $('<i class="fa" style="color: var(--sj-primary); font-size: 18px;"></i>');
			$('#sj-update-progress .sj-update-head').children('.fa, .sj-loader').first().replaceWith($head);
			if (s.state === 'succeeded') {
				$head.attr('class', 'fa fa-check-circle');
				$('#sj-update-result').html('<div class="alert alert-success" style="margin: 14px 0 0;">بروزرسانی به نسخهٔ ' + aruEscapeHtml(version || '') + ' با موفقیت انجام شد. صفحه تا چند لحظهٔ دیگر بارگذاری می‌شود...</div>');
				setTimeout(function () { location.reload(); }, 3000);
				return;
			}
			$head.attr('class', 'fa fa-exclamation-triangle').css('color', '#dc2626');
			$('#sj-update-progress').addClass('sev-critical');
			var msg = s.state === 'rolled_back'
				? 'بروزرسانی ناموفق بود و نسخهٔ قبلی بازگردانده شد.'
				: 'بروزرسانی ناموفق بود.';
			$('#sj-update-note').text('');
			$('#sj-update-result').html('<div class="alert alert-danger" style="margin: 14px 0 0;"><strong>' + msg + '</strong>'
				+ (s.message ? '<div dir="ltr" style="text-align: left; margin-top: 6px;">' + aruEscapeHtml(s.message) + '</div>' : '')
				+ '<div style="margin-top: 10px;"><button type="button" class="btn btn-sj" id="sj-update-retry"><i class="fa fa-repeat"></i> تلاش مجدد</button></div></div>');
			$('#sj-update-progress details').attr('open', 'open');
			$('#sj-update-retry').on('click', function () {
				var $btn = $(this).prop('disabled', true);
				sjCall('checkupdate', { force: 1 }).done(function (d) {
					if (d && d.update_available && d.latest && d.capability && d.capability.auto) {
						sjStartUpdate(d.latest.id, d.latest.version, null);
					} else {
						location.reload();
					}
				}).fail(function () { $btn.prop('disabled', false); });
			});
		}

		sjCall('checkupdate').done(function (d) {
			if (!d || !d.status) { return; }
			if (d.active_job) {
				sjShowProgress(d.active_job.job, d.active_job.to_version);
			} else if (d.update_available && d.latest) {
				sjRenderBanner(d);
			}
			if (d.current_revoked) {
				$('<div class="alert alert-danger" role="alert">').text(<?php echo json_encode(_("The installed module version was withdrawn by Seda Sanj (it has a known problem). Update as soon as a newer version is offered, or contact support.")); ?>).insertBefore('#recuploader-form');
			}
			if (d.check_error) {
				$('#sj-update-check-note').text('New version check failed: ' + d.check_error).show();
			}
		}).fail(function () {
			$('#sj-update-check-note').text('New version check failed.').show();
		});

		var sjChangelogLoaded = false;
		$('a[href="#tab-changelog"]').on('shown.bs.tab click', function () {
			if (sjChangelogLoaded) { return; }
			sjChangelogLoaded = true;
			sjCall('releases').done(function (r) {
				if (r && r.status) {
					$('#sj-changelog').html(sjTimeline(r.items));
				} else {
					sjChangelogLoaded = false;
					$('#sj-changelog').html('<div class="alert alert-warning">Failed to load release history' + (r && r.message ? ': <span dir="ltr">' + aruEscapeHtml(r.message) + '</span>' : '.') + '</div>');
				}
			}).fail(function () {
				sjChangelogLoaded = false;
				$('#sj-changelog').html('<div class="alert alert-warning">Failed to load release history.</div>');
			});
		});

		$('a[href="#tab-' + requestedTab + '"]').tab('show');
		if (requestedTab === 'health' && !sjHealthLoaded) { sjHealthLoad(); }
		sjPersistActiveTab(requestedTab);

	});
</script>
