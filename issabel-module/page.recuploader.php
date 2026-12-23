<?php
require_once __DIR__ . '/lib/Web.php';
SedaSanjWeb::authorize();
$csrf = SedaSanjWeb::token();
$active = is_file('/etc/sedasanj-recuploader-update/issabel-active');
$webroot = isset($amp_conf['AMPWEBROOT']) && $amp_conf['AMPWEBROOT'] !== '' ? rtrim($amp_conf['AMPWEBROOT'], '/') : '/var/www/html';
$adminUrl = htmlspecialchars($webroot . '/admin', ENT_QUOTES, 'UTF-8');
$ajaxUrl = htmlspecialchars(dirname($_SERVER['PHP_SELF']) . '/config.php?handler=file&module=recuploader&file=ajax.php', ENT_QUOTES, 'UTF-8');
?>
<link rel="stylesheet" href="<?php echo $adminUrl; ?>/modules/recuploader/assets/admin.css">
<div id="sj-issabel" dir="rtl" data-csrf="<?php echo htmlspecialchars($csrf, ENT_QUOTES, 'UTF-8'); ?>" data-ajax="<?php echo $ajaxUrl; ?>">
  <h2>صداسنج</h2>
  <p>مدیریت ضبط و ارسال تماس‌های ایزابل</p>
  <?php if (!$active): ?>
  <div class="sj-notice">فعال‌سازی مدیر سیستم لازم است. PHP وب ایزابل را تغییر ندهید؛ مسیر PHP مستقل موتور را در فرمان زیر وارد کنید.</div>
  <pre dir="ltr">bash <?php echo $adminUrl; ?>/modules/recuploader/activate.sh /opt/remi/php74/root/usr/bin/php</pre>
  <?php endif; ?>
  <nav id="sj-tabs"></nav>
  <div id="sj-message" role="status"></div>
  <div id="sj-content"></div>
</div>
<script src="<?php echo $adminUrl; ?>/modules/recuploader/assets/admin.js" defer></script>
