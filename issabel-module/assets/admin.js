(function () {
  'use strict';
  var root = document.getElementById('sj-issabel');
  if (!root) { return; }
  var content = document.getElementById('sj-content');
  var message = document.getElementById('sj-message');
  var csrf = root.dataset.csrf;
  var ajaxUrl = root.dataset.ajax;
  var tabs = {settings: 'تنظیمات', models: 'اتصال و کلید', health: 'سلامت', live: 'تماس زنده', queue: 'صف ارسال', extensions: 'داخلی‌ها', logs: 'لاگ', updates: 'به‌روزرسانی', support: 'پشتیبانی'};
  var labels = {general: 'اتصال', upload: 'ارسال', post_upload: 'پس از ارسال', archive: 'آرشیو', watcher: 'بازیابی ضبط', missed_calls: 'تماس ازدست‌رفته', voicemail: 'پیام صوتی', queue: 'صف', state: 'نگهداری', logging: 'لاگ'};
  var fields = {endpoint: 'نشانی ارسال', api_key: 'کلید API؛ خالی برای حفظ مقدار قبلی', archive_password: 'رمز آرشیو؛ خالی برای حفظ مقدار قبلی', verify_tls: 'بررسی گواهی TLS', timeout_seconds: 'مهلت اتصال (ثانیه)', immediate_retries: 'تلاش فوری', format: 'قالب فایل', extra_headers: 'هدرهای اضافی (هر خط Name: value)', on_success: 'عملیات پس از ارسال', move_dir: 'پوشه آرشیو', filename_pattern: 'الگوی نام فایل', min_file_age_seconds: 'حداقل عمر فایل (ثانیه)', enabled: 'فعال', poll_interval_seconds: 'فاصله بررسی (ثانیه)', spool_dir: 'پوشه فایل‌ها', folders: 'پوشه‌های پیام صوتی', mailbox_filter: 'فیلتر صندوق', backfill: 'بازیابی پیام‌های قبلی', sweep_interval_seconds: 'فاصله بازیابی (ثانیه)', audio_preference: 'اولویت قالب صوتی', max_retries: 'حداکثر تلاش', retry_base_seconds: 'فاصله اولیه تلاش', retry_max_seconds: 'حداکثر فاصله تلاش', credit_retry_seconds: 'فاصله تلاش پس از اتمام اعتبار', exclude_patterns: 'الگوهای مستثنی (هر خط یک regex)', retention_days: 'نگهداری آرشیو (روز)', stale_processing_seconds: 'مهلت پردازش معطل', log_level: 'سطح لاگ', mask_numbers: 'پوشاندن شماره‌ها'};
  var allowed = {general: ['endpoint', 'api_key', 'archive_password', 'verify_tls', 'timeout_seconds', 'immediate_retries'], upload: ['format', 'extra_headers'], post_upload: ['on_success', 'move_dir'], archive: ['format'], watcher: ['filename_pattern', 'min_file_age_seconds'], missed_calls: ['enabled', 'poll_interval_seconds'], voicemail: ['enabled', 'spool_dir', 'folders', 'mailbox_filter', 'backfill', 'sweep_interval_seconds', 'audio_preference'], queue: ['max_retries', 'retry_base_seconds', 'retry_max_seconds', 'credit_retry_seconds'], state: ['exclude_patterns', 'sweep_interval_seconds', 'stale_processing_seconds', 'retention_days'], logging: ['log_level', 'mask_numbers']};
  var busyStates = ['queued', 'verify', 'extract', 'install', 'started'];
  var stateLabels = {idle: 'بی‌کار', queued: 'در صف نصب', verify: 'بررسی امضا', extract: 'استخراج بسته', install: 'نصب', started: 'در حال اجرا', succeeded: 'نصب شد', failed: 'ناموفق'};
  var pollTimer = null;

  function el(tag, text) { var node = document.createElement(tag); if (text !== undefined) { node.textContent = text; } return node; }
  function button(label, action) { var b = el('button', label); b.type = 'button'; b.onclick = action; return b; }
  function card(title, body) { var box = el('section'); box.className = 'sj-card'; if (title) { box.appendChild(el('h3', title)); } if (body) { box.appendChild(body); } return box; }
  function badge(ok, text) { var span = el('span', text || (ok ? 'سالم' : 'مشکل')); span.className = 'sj-badge ' + (ok ? 'sj-ok' : 'sj-fail'); return span; }
  function pre(value) { var p = el('pre', typeof value === 'string' ? value : JSON.stringify(value, null, 2)); p.dir = 'ltr'; return p; }
  function table(headers, rows) {
    var t = el('table'), head = el('tr');
    headers.forEach(function (h) { head.appendChild(el('th', h)); });
    t.appendChild(head);
    rows.forEach(function (row) {
      var tr = el('tr');
      row.forEach(function (cell) { var td = el('td', cell); tr.appendChild(td); });
      t.appendChild(tr);
    });
    return t;
  }
  function call(op, extra) {
    message.textContent = 'در حال بررسی…';
    var request = Object.assign({op: op}, extra || {});
    return fetch(ajaxUrl, {method: 'POST', credentials: 'same-origin', headers: {'Content-Type': 'application/x-www-form-urlencoded'}, body: 'csrf=' + encodeURIComponent(csrf) + '&payload=' + encodeURIComponent(JSON.stringify(request))})
      .then(function (response) {
        return response.text().then(function (text) {
          var data;
          try { data = JSON.parse(text); } catch (e) { throw new Error('پاسخ نامعتبر از سرور؛ لاگ سرویس را بررسی کنید.'); }
          if (!response.ok || !data.ok) { throw new Error((data.code || 'SS-SYS-1011') + ' — ' + (data.message || 'راهنمای خطا را باز کنید.')); }
          return data.data;
        });
      })
      .then(function (data) { message.textContent = ''; return data; })
      .catch(function (error) { message.textContent = error.message; throw error; });
  }
  function clear() { content.textContent = ''; }
  function add(node) { content.appendChild(node); return node; }

  function settingsForm() {
    call('settings').then(function (cfg) {
      clear();
      var form = el('form');
      Object.keys(allowed).forEach(function (section) {
        var box = el('fieldset'); box.appendChild(el('legend', labels[section] || section));
        allowed[section].forEach(function (key) {
          var label = el('label', fields[key] || key); var value = cfg[section][key]; var input;
          if (key === 'exclude_patterns' || key === 'extra_headers') { input = el('textarea'); }
          else { input = el('input'); }
          input.type = typeof value === 'boolean' ? 'checkbox' : typeof value === 'number' ? 'number' : (key === 'api_key' || key === 'archive_password') ? 'password' : 'text';
          input.dir = 'ltr'; input.name = section + '.' + key; input.dataset.kind = typeof value;
          if (typeof value === 'boolean') { input.checked = value; } else { input.value = value; }
          input.autocomplete = 'off';
          if (input.type === 'password') {
            input.id = 'sj-setting-' + section + '-' + key; label.htmlFor = input.id;
            var toggle = button('نمایش رمز', function () { var shown = input.type === 'password'; input.type = shown ? 'text' : 'password'; toggle.textContent = shown ? 'پنهان‌سازی رمز' : 'نمایش رمز'; });
            toggle.setAttribute('aria-controls', input.id);
            var row = el('div'); row.className = 'sj-secret-field'; row.appendChild(input); row.appendChild(toggle);
            box.appendChild(label); box.appendChild(row);
          } else { label.appendChild(input); box.appendChild(label); }
        });
        form.appendChild(box);
      });
      var actions = el('div'); actions.className = 'sj-actions';
      actions.appendChild(button('ذخیره و راه‌اندازی مجدد', function () {
        var result = {};
        form.querySelectorAll('input,textarea').forEach(function (input) {
          var names = input.name.split('.'); if (!result[names[0]]) { result[names[0]] = {}; }
          result[names[0]][names[1]] = input.dataset.kind === 'boolean' ? input.checked : input.dataset.kind === 'number' ? Number(input.value) : input.value;
        });
        call('save', {settings: result}).then(function () { message.textContent = 'تنظیمات ذخیره شد.'; });
      }));
      form.appendChild(actions);
      add(form);

      var profile = el('textarea'); profile.placeholder = 'محتوای فایل تنظیمات (ایزابل یا FreePBX)'; profile.dir = 'ltr';
      add(card('ورود تنظیمات', profile));
      add(button('بررسی و پیش‌نمایش تنظیمات', function () {
        call('import', {profile: profile.value}).then(function (data) {
          var details = el('details'); details.appendChild(el('summary', 'پیش‌نمایش ماسک‌شده')); details.appendChild(pre(data));
          add(details);
          add(button('اعمال تنظیمات تأییدشده', function () { call('applyimport').then(settingsForm); }));
        });
      }));

      var runtime = el('input'); runtime.dir = 'ltr'; runtime.placeholder = '/opt/remi/php74/root/usr/bin/php';
      add(node_muted('تغییر PHP موتور پس از اعتبارسنجی در فعال‌سازی مدیر سیستم اعمال می‌شود.'));
      add(runtime);
      add(button('نمایش فرمان فعال‌سازی', function () {
        if (!/^\/[A-Za-z0-9_./-]+$/.test(runtime.value) || runtime.value.indexOf('..') !== -1) { return; }
        var path = window.location.pathname.replace(/\/admin\/config\.php$/, '/admin/modules/recuploader/activate.sh');
        add(pre('bash ' + path + ' ' + runtime.value));
      }));
    });
  }
  function node_muted(text) { var p = el('p', text); p.className = 'sj-muted'; return p; }

  function renderHealth() {
    call('health').then(function (data) {
      clear();
      var checks = el('div');
      Object.keys(data.checks || {}).forEach(function (name) {
        var check = data.checks[name]; var ok = check === true || (check && check.ok);
        var row = el('div'); row.className = 'sj-row'; row.appendChild(badge(ok, name));
        if (check && check.error_code) { row.appendChild(el('span', 'کد: ' + check.error_code)); }
        checks.appendChild(row);
      });
      add(card('بررسی‌ها', checks));
      if (data.cdr) { add(card('CDR', pre(data.cdr))); }
      if (data.system) { add(card('سامانه', pre(data.system))); }
      var actions = el('div'); actions.className = 'sj-actions';
      [['start', 'شروع سرویس'], ['stop', 'توقف سرویس'], ['restart', 'راه‌اندازی مجدد']].forEach(function (pair) {
        actions.appendChild(button(pair[1], function () { call('service', {action: pair[0]}).then(renderHealth); }));
      });
      add(actions);
      if (data.action) { add(node_muted(data.action)); }
    });
  }

  function renderModels() {
    call('models').then(function (data) {
      clear();
      var rows = [];
      Object.keys(data).forEach(function (key) { if (key !== 'note' && data[key] !== null && data[key] !== '') { rows.push([key, String(data[key])]); } });
      add(card('وضعیت کلید API', table(['کلید', 'مقدار'], rows)));
      if (data.note) { add(node_muted(data.note)); }
    });
  }

  function renderQueue() {
    call('queue').then(function (data) {
      clear();
      var actions = el('div'); actions.className = 'sj-actions';
      actions.appendChild(button('تلاش مجدد ارسال‌های ناموفق', function () {
        call('requeue').then(function (result) {
          message.textContent = result.text || 'انجام شد.';
          if (result.partial) { message.textContent += ' (برخی موارد نیازمند بررسی‌اند)'; }
        });
      }));
      add(actions);
      add(card('خلاصه', table(['در صف آماده', 'ناموفق', 'وضعیت‌های ثبت‌شده'], [[String(data.due), String(data.failed_manifests), JSON.stringify(data.state || {})]])));
      if (data.jobs && data.jobs.length) {
        add(card('کارهای آماده ارسال', table(['شناسه', 'تلاش', 'زمان بعدی'], data.jobs.map(function (job) { return [job.job_id, String(job.attempts), String(job.next_attempt || '')]; }))));
      }
    });
  }

  function renderExtensions() {
    call('extensions').then(function (data) {
      clear();
      var actions = el('div'); actions.className = 'sj-actions';
      actions.appendChild(button('همگام‌سازی داخلی‌ها', function () {
        call('sync').then(function (result) {
          message.textContent = 'همگام‌سازی انجام شد: ' + JSON.stringify(result.result || {});
          renderExtensions();
        });
      }));
      add(actions);
      add(node_muted('شناسه میزبان: ' + (data.host_uuid || 'هنوز ساخته نشده') + ' — تعداد داخلی‌ها: ' + data.count));
      var rows = (data.extensions || []).map(function (item) { return [item.extension, item.name || '']; });
      add(card('داخلی‌های PBX', table(['داخلی', 'نام'], rows)));
    });
  }

  function renderLogs(level) {
    call('logs', {level: level}).then(function (data) {
      clear();
      var select = el('select');
      ['ALL', 'DEBUG', 'INFO', 'WARNING', 'ERROR'].forEach(function (name) { var option = el('option', name); option.value = name; select.appendChild(option); });
      select.value = level;
      select.onchange = function () { renderLogs(select.value); };
      add(select); add(pre(data.text));
    });
  }

  function renderUpdates() {
    clear();
    var actions = el('div'); actions.className = 'sj-actions';
    actions.appendChild(button('بررسی نسخه', function () {
      call('checkupdate').then(function (data) {
        var latest = data.latest;
        add(card('نتیجه بررسی', latest
          ? table(['نسخه جدید', 'عنوان', 'حجم'], [[latest.version, latest.title || '', String(latest.size || '')]])
          : node_muted('نسخه جدیدی موجود نیست.')));
        if (latest) { actions.appendChild(button('دریافت و نصب نسخه سازگار', function () { if (window.confirm('نسخه سازگار نصب و سرویس دوباره راه‌اندازی شود؟')) { call('update').then(function () { pollStatus(); }); } })); }
      });
    }));
    add(actions);
    add(el('div')).id = 'sj-update-status';
    pollStatus();
  }
  function pollStatus() {
    if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
    call('updatestatus').then(function (data) {
      var box = document.getElementById('sj-update-status');
      if (!box) { return; }
      box.textContent = '';
      box.appendChild(table(['وضعیت', 'کد', 'شناسه کار'], [[stateLabels[data.state] || data.state, data.code || '', data.job_id || '']]));
      if (busyStates.indexOf(data.state) !== -1) { pollTimer = setTimeout(pollStatus, 3000); }
    }).catch(function () {});
  }

  function renderSupport() {
    call('support').then(function (data) {
      clear();
      var rows = (data.checks || []).map(function (check) { return [check.label || check.id, check.status || '', check.code || '', check.detail || '']; });
      add(card('بررسی پشتیبانی', table(['مورد', 'وضعیت', 'کد', 'توضیح'], rows)));
      var details = el('details'); details.appendChild(el('summary', 'گزارش کامل')); details.appendChild(pre(data));
      add(details);
    });
  }

  function renderLive() {
    call('voice').then(function (data) {
      clear();
      var ami = data.ami || {};
      var agent = data.agent || {};
      var amiState = ami.error ? 'قابل بررسی نیست' : ami.conflict ? 'تعارض دارد' : ami.present ? 'آماده' : 'ساخته نشده';
      add(card('وضعیت', table(['مورد', 'وضعیت'], [
        ['اتصال زنده', data.enabled ? 'فعال' : 'غیرفعال'],
        ['حساب AMI محلی', amiState],
        ['سرویس ارسال', data.service && data.service.active ? 'در حال اجرا' : 'متوقف'],
        ['عامل تماس مرورگر', agent.available ? String(agent.status || 'بررسی نشده') : 'نصب نشده (نیازمند فعال‌سازی ریشه)'],
        ['کانتکست داخلی‌ها', String(data.presence_contexts || '')],
        ['شناسه میزبان', String(data.host_uuid || 'هنوز ساخته نشده')]
      ])));
      if (data.code) { add(node_muted(data.code + ' — ' + (data.message || ''))); }

      var form = el('form');
      var enabled = el('input'); enabled.type = 'checkbox'; enabled.checked = !!data.enabled;
      var enabledLabel = el('label', 'اتصال زنده به صداسنج'); enabledLabel.appendChild(enabled);
      var contexts = el('input'); contexts.dir = 'ltr'; contexts.value = data.presence_contexts || 'ext-local'; contexts.placeholder = 'ext-local';
      var contextsLabel = el('label', 'کانتکست‌های Presence (با کاما، حداکثر ۸)'); contextsLabel.appendChild(contexts);
      form.appendChild(enabledLabel); form.appendChild(contextsLabel);
      var actions = el('div'); actions.className = 'sj-actions';
      actions.appendChild(button('ذخیره و اعمال', function () {
        call('save', {settings: {general: {voice_bridge_enabled: enabled.checked, voice_presence_contexts: contexts.value}}}).then(renderLive);
      }));
      form.appendChild(actions);
      add(card('تنظیمات تماس زنده', form));
      if (agent.available) {
        var agentActions = el('div'); agentActions.className = 'sj-actions';
        var agentStatus = String(agent.status || '');
        if (!agent.configured || !agent.enabled || agentStatus.indexOf('Gateway registered') !== 0) {
          agentActions.appendChild(button(agent.configured ? 'اتصال مجدد تماس‌ها' : 'فعال کردن تماس‌ها', function () {
            if (!window.confirm('پیش از ادامه بکاپ تأییدشده بگیرید. درایور SIP محلی و dialplan دوباره بارگذاری می‌شوند. ادامه می‌دهید؟')) { return; }
            call(agent.configured ? 'voicereconnect' : 'voiceenable').then(renderLive).catch(function () {});
          }));
        }
        if (agent.configured) {
          agentActions.appendChild(button('توقف تماس‌ها', function () {
            if (!window.confirm('عامل متوقف و تماس مرورگر قطع شود؟')) { return; }
            call('voicedisable').then(renderLive).catch(function () {});
          }));
          agentActions.appendChild(button('حذف عامل', function () {
            if (!window.confirm('عامل مدیریت‌شده، secret محلی و peer حذف شوند؟ بکاپ تأییدشده بگیرید. ادامه می‌دهید؟')) { return; }
            call('voiceremove').then(renderLive).catch(function () {});
          }));
        }
        add(card('عامل تماس مرورگر', agentActions));
      } else {
        add(node_muted('عامل تماس نصب نشده است؛ فعال‌سازی ریشه با runtime امضاشدهٔ این سیستم‌عامل لازم است.'));
      }
      add(node_muted('وضعیت «متصل» یعنی پاسخ معتبر در ۴۰ ثانیه اخیر دریافت شده است؛ وضعیت نهایی را در پنل صداسنج، بخش سرورهای تلفنی بررسی کنید. روشن کردن تنظیم تنها تماس صوتی را فعال نمی‌کند.'));
    });
  }

  function load() {
    var url = new URL(window.location.href);
    var tab = url.searchParams.get('sj_tab') || 'settings';
    if (!tabs[tab]) { tab = 'settings'; }
    if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
    content.textContent = '';
    document.querySelectorAll('#sj-tabs a').forEach(function (a) { a.className = a.dataset.tab === tab ? 'active' : ''; });
    if (tab === 'settings') { settingsForm(); return; }
    if (tab === 'models') { renderModels(); return; }
    if (tab === 'health') { renderHealth(); return; }
    if (tab === 'live') { renderLive(); return; }
    if (tab === 'queue') { renderQueue(); return; }
    if (tab === 'extensions') { renderExtensions(); return; }
    if (tab === 'logs') { renderLogs('ALL'); return; }
    if (tab === 'updates') { renderUpdates(); return; }
    if (tab === 'support') { renderSupport(); }
  }

  Object.keys(tabs).forEach(function (key) {
    var a = el('a', tabs[key]); var url = new URL(window.location.href);
    url.searchParams.set('sj_tab', key); a.href = url.toString(); a.dataset.tab = key;
    a.onclick = function (event) { event.preventDefault(); history.pushState(null, '', a.href); load(); };
    document.getElementById('sj-tabs').appendChild(a);
  });
  window.addEventListener('popstate', load);
  load();
}());
