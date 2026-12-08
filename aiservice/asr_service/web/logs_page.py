"""Standalone administrator page for the AI service log ring buffer.

It is deliberately separate from the single-page dashboard: the console owns its own polling,
pause, copy and clear state, and a full page keeps the dashboard's refresh loop untouched.
"""

from __future__ import annotations

from .password_visibility import password_controls, password_visibility_script

LOGS_PAGE = r"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>لاگ سرویس هوش مصنوعی — صداسنج</title>
<style>
@font-face{font-family:YekanBakh;src:url('/admin/fonts/YekanBakh-Regular.woff2') format('woff2');font-weight:400;font-display:swap}
@font-face{font-family:YekanBakh;src:url('/admin/fonts/YekanBakh-SemiBold.woff2') format('woff2');font-weight:600;font-display:swap}
@font-face{font-family:YekanBakh;src:url('/admin/fonts/YekanBakh-Bold.woff2') format('woff2');font-weight:800;font-display:swap}
:root{--bg:#f6f5fb;--panel:#fff;--ink:#1e1b33;--muted:#6f6a86;--line:#e6e3f2;--p:#6558d3;--ps:#efecff;--danger:#d93b3b;--warn:#b7791f;--ok:#1f9d63;--mono:"SFMono-Regular",Consolas,"Liberation Mono",Menlo,monospace}
*{box-sizing:border-box}html,body{height:100%}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.65 YekanBakh,Arial,Tahoma,sans-serif}
button,input,select{font:inherit}button{cursor:pointer}
.app{display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100vh}
.sidebar{position:fixed;inset:0 0 0 auto;width:248px;height:100vh;padding:24px 18px;background:#17152b;color:#fff;display:flex;flex-direction:column;z-index:20}
.brand{display:flex;align-items:center;gap:10px;margin-bottom:24px}.logo{display:grid;place-items:center;width:42px;height:42px;border-radius:13px;background:linear-gradient(135deg,#8174ef,#5143bd);font-weight:900}
.brand b{font-size:15px}.brand small{display:block;color:#9793ae;font-size:11px}
.nav{display:grid;gap:6px}.nav a{display:flex;align-items:center;gap:12px;border-radius:12px;padding:11px 13px;color:#aaa7c0;text-decoration:none;transition:.2s}
.nav a:hover{background:#24213d;color:#fff}.nav a.active{background:#302b55;color:#fff}.nav a.active:before{content:'';width:3px;height:20px;border-radius:3px;background:#8a7cf2;margin-right:-13px}
.side-foot{margin-top:auto;padding:14px;border:1px solid #312e49;border-radius:14px;background:#201d35;color:#9793ae;font-size:11px}
.main{grid-column:2;padding:24px 30px 40px;max-width:1700px;width:100%;margin:auto}
.header{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;margin-bottom:18px;flex-wrap:wrap}
.header h1{font-size:23px;margin:0 0 3px}.header p{margin:0;color:var(--muted)}
.actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.btn{border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:11px;min-height:38px;padding:7px 13px;font-weight:700;transition:.18s;display:inline-flex;align-items:center;gap:6px}
.btn:hover{border-color:#c9c3ff;transform:translateY(-1px)}.btn.primary{background:var(--p);border-color:var(--p);color:#fff}
.btn.danger{color:var(--danger);border-color:#f1c9c9}.btn.sm{min-height:32px;padding:4px 10px;font-size:12px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;box-shadow:0 1px 2px #1e1b3308}
.stats{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin-bottom:14px}
.stat{padding:12px 14px;border-radius:14px;background:var(--panel);border:1px solid var(--line)}
.stat b{display:block;font-size:20px}.stat span{color:var(--muted);font-size:11px}
.stat.bad b{color:var(--danger)}.stat.warn b{color:var(--warn)}.stat.ok b{color:var(--ok)}
.toolbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:12px;margin-bottom:12px}
.toolbar input[type=search]{flex:1;min-width:220px;min-height:38px;border:1px solid var(--line);border-radius:10px;padding:6px 12px;background:#fbfaff}
.toolbar select{min-height:38px;border:1px solid var(--line);border-radius:10px;padding:4px 8px;background:#fff}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:4px 11px;font-size:12px;font-weight:700;color:var(--muted)}
.chip.on{background:var(--ps);border-color:#c9c3ff;color:var(--p)}
.meter{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:11px}
.meter .bar{width:110px;height:7px;border-radius:99px;background:#ece9f7;overflow:hidden}
.meter .bar i{display:block;height:100%;background:var(--p)}
.logs{max-height:calc(100vh - 320px);min-height:280px;overflow:auto;background:#0b1120;border-top:1px solid #1e293b;color:#cbd5e1}
.line{display:grid;grid-template-columns:158px 56px 190px minmax(0,1fr);gap:10px;padding:4px 12px;font-size:12px;align-items:start;line-height:1.75}
.line:hover{background:#ffffff0a}
.line .time{font-family:var(--mono);direction:ltr;color:#64748b;font-size:11px;white-space:nowrap}
.line .lvl{font-family:var(--mono);direction:ltr;font-weight:800;font-size:10.5px;letter-spacing:.3px;text-transform:uppercase}
.lvl.debug{color:#64748b}.lvl.info{color:#38bdf8}.lvl.warn{color:#fbbf24}.lvl.error{color:#fb7185}
.lvl.fatal{color:#fff;background:#be123c;border-radius:4px;padding:0 5px;justify-self:start}
.line .logger{font-family:var(--mono);direction:ltr;color:#7dd3fc;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:11px}
.line .msg{font-family:var(--mono);direction:ltr;text-align:left;white-space:pre-wrap;word-break:break-word;color:#e2e8f0;font-size:11.5px;min-width:0}
.line .extra{margin-top:2px;font-family:var(--mono);direction:ltr;text-align:left;white-space:pre-wrap;word-break:break-word;font-size:10.5px;color:#94a3b8}
.line .exc{margin:4px 0 0;padding:0 0 0 12px;border-left:2px solid #7f1d1d;font-family:var(--mono);direction:ltr;text-align:left;white-space:pre-wrap;word-break:break-word;font-size:10.5px;color:#fda4af}
.empty{padding:40px 16px;text-align:center;color:var(--muted)}.logs .empty{color:#64748b;font-family:var(--mono)}
.notice{display:none;margin-bottom:12px;padding:10px 14px;border-radius:12px;background:#fff4dd;border:1px solid #eed9a8;color:#7a5510;font-size:13px}
.notice.show{display:block}.notice.error{background:#fdeaea;border-color:#f1c9c9;color:#8f1d1d}
.modal{position:fixed;inset:0;background:#17152bd1;display:none;place-items:center;z-index:50;padding:20px}.modal.show{display:grid}
.modal .card{width:min(440px,100%);background:#fff;border-radius:18px;padding:22px}.modal h2{margin:0 0 6px}.modal p{color:var(--muted);margin:0 0 14px}
.modal input{width:100%;min-height:42px;border:1px solid var(--line);border-radius:10px;padding:8px 12px;direction:ltr;font-family:var(--mono)}
.footer-note{color:var(--muted);font-size:11px;margin-top:10px}
@media(max-width:1050px){.app{grid-template-columns:1fr}.sidebar{position:static;width:auto;height:auto}.nav{grid-template-columns:repeat(2,1fr)}.main{grid-column:1}.stats{grid-template-columns:repeat(2,1fr)}.line{grid-template-columns:128px 52px minmax(0,1fr)}.line .logger{display:none}}
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar">
    <div class="brand"><div class="logo">A</div><div><b>هوش مصنوعی صداسنج</b><small>پنل مدیریت سرویس</small></div></div>
    <nav class="nav">
      <a href="/admin">نمای کلی</a>
      <a href="/admin/models">مدیریت مدل‌ها</a>
      <a href="/admin/history">تاریخچه درخواست‌ها</a>
      <a href="/admin/security-events">رخدادهای ناموفق</a>
      <a href="/admin/keys">کلیدهای API</a>
      <a href="/admin/settings">تنظیمات شبکه</a>
      <a class="active" href="/admin/logs">لاگ سرویس</a>
    </nav>
    <div class="side-foot">این فهرست فقط در حافظه همین پروسه نگه داشته می‌شود و با بازراه‌اندازی سرویس پاک می‌شود.</div>
  </aside>
  <main class="main">
    <header class="header">
      <div><h1>لاگ سرویس هوش مصنوعی</h1><p>خطوط واقعی پردازش، مدل و خطاها — بدون ذخیره روی دیسک</p></div>
      <div class="actions">
        <button class="btn" id="pauseBtn" onclick="togglePause()">توقف به‌روزرسانی</button>
        <button class="btn primary" onclick="refresh(true)">به‌روزرسانی</button>
      </div>
    </header>
    <div class="notice" id="notice"></div>
    <section class="stats">
      <div class="stat"><b id="statTotal">۰</b><span>خط در مرورگر</span></div>
      <div class="stat bad"><b id="statError">۰</b><span>خطا / بحرانی</span></div>
      <div class="stat warn"><b id="statWarn">۰</b><span>هشدار</span></div>
      <div class="stat ok"><b id="statInfo">۰</b><span>اطلاع / اشکال‌زدایی</span></div>
      <div class="stat"><b id="statServer">۰</b><span>در بافر سرویس</span></div>
    </section>
    <section class="panel toolbar">
      <input type="search" id="search" placeholder="جستجو در پیام، ماژول یا استثنا…" oninput="scheduleSearch()">
      <select id="limit" onchange="refresh(true)" title="تعداد خطوط هر درخواست">
        <option value="200">۲۰۰ خط</option><option value="500" selected>۵۰۰ خط</option>
        <option value="1000">۱۰۰۰ خط</option><option value="2000">۲۰۰۰ خط</option>
      </select>
      <select id="interval" onchange="scheduleLive()" title="فاصله به‌روزرسانی خودکار">
        <option value="0">بدون به‌روزرسانی خودکار</option>
        <option value="3000" selected>هر ۳ ثانیه</option>
        <option value="5000">هر ۵ ثانیه</option><option value="10000">هر ۱۰ ثانیه</option>
      </select>
      <button class="chip on" data-level="debug" onclick="toggleLevel(this)">اشکال‌زدایی</button>
      <button class="chip on" data-level="info" onclick="toggleLevel(this)">اطلاع</button>
      <button class="chip on" data-level="warn" onclick="toggleLevel(this)">هشدار</button>
      <button class="chip on" data-level="error" onclick="toggleLevel(this)">خطا</button>
      <button class="chip on" data-level="fatal" onclick="toggleLevel(this)">بحرانی</button>
    </section>
    <section class="panel toolbar">
      <div class="meter"><span id="memText">۰ / ۳۰۰۰</span><div class="bar"><i id="memBar" style="width:0"></i></div></div>
      <div class="meter">بافر سرویس: <b id="serverText">—</b></div>
      <span style="flex:1"></span>
      <button class="btn sm" onclick="copyAll()">کپی همه</button>
      <button class="btn sm" onclick="copyVisible()">کپی نمایش</button>
      <button class="btn sm" onclick="download()">دانلود نمایش (.txt)</button>
      <button class="btn sm" onclick="exportServer()">خروجی کامل (.txt)</button>
      <button class="btn sm" onclick="clearBrowser()">پاک‌کردن مرورگر</button>
      <button class="btn sm danger" onclick="clearServer()">پاک‌کردن بافر سرویس</button>
    </section>
    <section class="panel">
      <div class="logs" id="logs"><div class="empty">هنوز خطی دریافت نشده است.</div></div>
    </section>
    <p class="footer-note">حداکثر ۳۰۰۰ خط در حافظه مرورگر نگه داشته می‌شود؛ قدیمی‌ترها خودکار حذف می‌شوند. رخدادهای حساس پیش از ذخیره در بافر سرویس پاک‌سازی می‌شوند.</p>
  </main>
</div>
<div class="modal" id="keyModal">
  <form class="card" onsubmit="submitKey(event)">
    <h2>کلید مدیریت سرویس</h2>
    <p>برای دیدن لاگ‌ها کلید اصلی ASR_API_KEY را وارد کنید. کلید فقط در همین تب نگه داشته می‌شود.</p>
    <input id="keyInput" type="password" autocomplete="off" placeholder="ASR_API_KEY">
    <div class="actions" style="margin-top:14px"><button class="btn primary" type="submit">ورود</button><a class="btn" href="/admin">بازگشت</a></div>
  </form>
</div>
<script>
const $=id=>document.getElementById(id);
const fa=n=>new Intl.NumberFormat('fa-IR').format(n||0);
const esc=v=>String(v??'').replace(/[&<>'"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
const CAP=3000;
let key=sessionStorage.getItem('asr_admin_key')||'';
let records=[],seen=new Set(),paused=false,timer=null,searchTimer=null,rendered=[];
let levels=new Set(['debug','info','warn','error','fatal']);
let serverMeta=null,busy=false;

function notify(text,isError){const box=$('notice');box.textContent=text;box.className='notice show'+(isError?' error':'');clearTimeout(notify.t);notify.t=setTimeout(()=>box.className='notice',7000)}
function openKey(){ $('keyModal').classList.add('show'); setTimeout(()=>$('keyInput').focus(),50) }
function submitKey(e){e.preventDefault();const v=$('keyInput').value.trim();if(!v)return;key=v;sessionStorage.setItem('asr_admin_key',key);$('keyModal').classList.remove('show');refresh(true)}

async function api(url,opt={}){
  const response=await fetch(url,{...opt,headers:{...opt.headers,Authorization:'Bearer '+key}});
  if(response.status===401){stopLive();sessionStorage.removeItem('asr_admin_key');key='';openKey();throw new Error('کلید مدیریت معتبر نیست؛ دوباره وارد کنید.')}
  if(!response.ok){let detail='خطا در ارتباط با سرویس';try{const body=await response.json();detail=body.detail||detail}catch(_){}throw new Error(detail)}
  return response.status===204?null:response.json();
}

function recordKey(item){return String(item.ts||'')+'|'+String(item.logger||'')+'|'+String(item.message||'')}
function merge(items){
  let added=0;
  for(const item of items){
    const k=recordKey(item);
    if(seen.has(k))continue;
    seen.add(k);records.push(item);added++;
  }
  if(records.length>CAP){const drop=records.length-CAP;records.splice(0,drop);seen=new Set(records.map(recordKey))}
  records.sort((a,b)=>String(a.ts).localeCompare(String(b.ts)));
  return added;
}

async function refresh(manual=false){
  if(!key){openKey();return}
  if(busy)return;busy=true;
  try{
    const limit=$('limit').value, search=$('search').value.trim();
    const query=new URLSearchParams({limit});
    if(levels.size<5&&levels.size>0)query.set('level',[...levels].join(','));
    if(search)query.set('q',search);
    const data=await api('/api/logs?'+query.toString());
    const added=merge(data.items||[]);
    serverMeta=data.meta||null;
    render();
    if(manual)notify(added?`${fa(added)} خط جدید اضافه شد.`:'خط جدیدی نبود.')
  }catch(error){notify(error.message,true)}
  finally{busy=false;scheduleLive()}
}

function scheduleLive(){
  stopLive();
  if(!key||paused)return;
  const ms=Number($('interval').value||0);
  if(ms>0)timer=setTimeout(()=>refresh(false),ms);
}
function stopLive(){if(timer){clearTimeout(timer);timer=null}}
function togglePause(){paused=!paused;$('pauseBtn').textContent=paused?'ادامه به‌روزرسانی':'توقف به‌روزرسانی';if(paused)stopLive();else refresh(false)}

function visibleRecords(){
  const search=$('search').value.trim().toLowerCase();
  return records.filter(item=>{
    if(!levels.has(String(item.level)))return false;
    if(!search)return true;
    return String(item.message||'').toLowerCase().includes(search)||String(item.logger||'').toLowerCase().includes(search)||String(item.exception||'').toLowerCase().includes(search);
  });
}

function render(){
  const box=$('logs');
  const stick=box.scrollHeight-box.scrollTop-box.clientHeight<60;
  const list=visibleRecords();
  const shown=list.slice(-1000);
  rendered=shown;
  if(!shown.length){box.innerHTML='<div class="empty">$ tail -f — خطی با این فیلترها پیدا نشد.</div>';updateStats();return}
  const html=shown.map(item=>{
    const level=esc(item.level||'info');
    const fields=item.fields||{};
    const keys=Object.keys(fields).filter(key=>key!=='logger'&&key!=='exception');
    const extra=keys.length?`<div class="extra">${esc(keys.map(key=>`${key}=${fields[key]}`).join('  '))}</div>`:'';
    const exc=item.exception?`<pre class="exc">${esc(item.exception)}</pre>`:'';
    return `<div class="line"><span class="time">${esc(fmtTime(item.ts))}</span>`+
      `<span class="lvl ${level}">${level}</span>`+
      `<span class="logger">${esc(item.logger||'')}</span>`+
      `<div class="msg">${esc(item.message||'')}${extra}${exc}</div></div>`;
  }).join('');
  box.innerHTML=html+(list.length>shown.length?`<div class="empty">${fa(list.length-shown.length)} خط قدیمی‌تر نمایش داده نشده است؛ برای دیدن آن‌ها بافر مرورگر را پاک نکنید و فیلتر را محدودتر کنید.</div>`:'');
  if(stick)box.scrollTop=box.scrollHeight;
  updateStats();
}

function fmtTime(value){
  if(!value)return '';
  const date=new Date(value);
  if(Number.isNaN(date.getTime()))return String(value);
  const pad=(n,w=2)=>String(n).padStart(w,'0');
  return `${date.getFullYear()}-${pad(date.getMonth()+1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}.${pad(date.getMilliseconds(),3)}`;
}

function updateStats(){
  const counts={debug:0,info:0,warn:0,error:0,fatal:0};
  for(const item of records)if(counts[item.level]!==undefined)counts[item.level]++;
  $('statTotal').textContent=fa(records.length);
  $('statError').textContent=fa(counts.error+counts.fatal);
  $('statWarn').textContent=fa(counts.warn);
  $('statInfo').textContent=fa(counts.info+counts.debug);
  $('statServer').textContent=serverMeta?fa(serverMeta.retained):'—';
  $('memText').textContent=fa(records.length)+' / '+fa(CAP);
  $('memBar').style.width=Math.min(100,records.length/CAP*100)+'%';
  if(serverMeta){
    $('serverText').textContent=fa(serverMeta.retained)+' / '+fa(serverMeta.capacity)+(serverMeta.dropped?` · حذف‌شده ${fa(serverMeta.dropped)}`:'');
    $('serverText').title='حافظه کل بافر سرویس حدود '+Math.round(serverMeta.retained*0.6)+' کیلوبایت';
  }
}

function toggleLevel(button){
  const level=button.dataset.level;
  if(levels.has(level)){levels.delete(level);button.classList.remove('on')}else{levels.add(level);button.classList.add('on')}
  render();refresh(false);
}

function scheduleSearch(){clearTimeout(searchTimer);searchTimer=setTimeout(()=>refresh(false),350)}

function copyText(text,label){
  if(!text){notify('متن قابل کپی وجود ندارد.',true);return}
  const done=()=>notify(label+' کپی شد.');
  if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(text).then(done).catch(()=>fallbackCopy(text,done))}
  else fallbackCopy(text,done);
}
function fallbackCopy(text,done){const area=document.createElement('textarea');area.value=text;area.style.position='fixed';area.style.opacity='0';document.body.appendChild(area);area.select();try{document.execCommand('copy');done()}catch(_){notify('کپی ناموفق بود.',true)}document.body.removeChild(area)}
function asText(items){return items.map(item=>`${item.ts} [${String(item.level).toUpperCase()}] ${item.logger}: ${item.message}${item.exception?'\n'+item.exception:''}`).join('\n')}
function copyAll(){copyText(asText(records),'همه خطوط')}
function copyVisible(){copyText(asText(visibleRecords()),'خطوط نمایش‌داده‌شده')}
function saveBlob(blob,name){
  const link=document.createElement('a');link.href=URL.createObjectURL(blob);
  link.download=name;document.body.appendChild(link);link.click();document.body.removeChild(link);
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}
function download(){
  const blob=new Blob([asText(visibleRecords())],{type:'text/plain;charset=utf-8'});
  saveBlob(blob,'aiservice-logs-'+new Date().toISOString().replace(/[:.]/g,'-')+'.txt');
}
async function exportServer(){
  if(!key){openKey();return}
  const query=new URLSearchParams();
  if(levels.size<5&&levels.size>0)query.set('level',[...levels].join(','));
  const search=$('search').value.trim();if(search)query.set('q',search);
  try{
    const response=await fetch('/api/logs/export?'+query.toString(),{headers:{Authorization:'Bearer '+key}});
    if(response.status===401){stopLive();sessionStorage.removeItem('asr_admin_key');key='';openKey();throw new Error('کلید مدیریت معتبر نیست؛ دوباره وارد کنید.')}
    if(!response.ok)throw new Error('ساخت فایل خروجی ناموفق بود (HTTP '+response.status+').');
    const disposition=response.headers.get('content-disposition')||'';
    const match=/filename="?([^";]+)"?/.exec(disposition);
    saveBlob(await response.blob(),match?match[1]:'aiservice-logs.txt');
    notify('فایل خروجی کامل ساخته شد.');
  }catch(error){notify(error.message,true)}
}

function clearBrowser(){
  if(!confirm('همه خطوط ذخیره‌شده در این تب پاک شود؟ بافر سرویس دست‌نخورده می‌ماند.'))return;
  records=[];seen=new Set();rendered=[];render();notify('بافر مرورگر پاک شد.');
}
async function clearServer(){
  if(!confirm('بافر سرویس هوش مصنوعی روی سرور پاک شود؟ این کار روی فایل‌های لاگ کانتینر اثری ندارد.'))return;
  try{const result=await api('/api/logs',{method:'DELETE'});records=[];seen=new Set();render();notify(`بافر سرویس پاک شد (${fa(result.cleared)} خط).`);refresh(false)}
  catch(error){notify(error.message,true)}
}

window.addEventListener('keydown',event=>{if(event.key==='Escape')$('keyModal').classList.remove('show')});
if(key){refresh(true)}else{openKey()}
</script>
</body>
</html>
"""

LOGS_PAGE = password_visibility_script(password_controls(LOGS_PAGE))
