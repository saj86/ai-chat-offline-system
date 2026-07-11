/**
 * widget.js — گجت چت هوشمند با SSO خودکار
 *
 * نصب در هر سیستم وب:
 * <script src="http://your-server:8000/static/widget.js"
 *         data-api="http://your-server:8000"
 *         data-color="#1a6b5c"
 *         data-token="JWT_TOKEN_HERE"    ← اختیاری
 *         data-apikey="API_KEY_HERE">    ← اختیاری
 * </script>
 */

(function () {
  'use strict';

  // ── خواندن تنظیمات از script tag ──
  const script  = document.currentScript || document.querySelector('script[data-api]');
  const API     = (script?.dataset?.api     || 'http://localhost:8000').replace(/\/$/, '');
  const COLOR   = script?.dataset?.color    || '#1a6b5c';
  const EXT_TOKEN = script?.dataset?.token  || '';
  const API_KEY   = script?.dataset?.apikey || '';
  const POSITION  = script?.dataset?.position || 'left'; // left | right

  let chatToken = sessionStorage.getItem('ai_chat_token') || '';
  let isOpen    = false;
  let isAuthing = false;

  // ════════════════════════════════════
  //  CSS inject
  // ════════════════════════════════════
  const css = `
    #ai-widget-fab {
      position:fixed; bottom:22px; ${POSITION}:22px;
      width:52px; height:52px; border-radius:50%;
      background:${COLOR}; border:none; cursor:pointer;
      box-shadow:0 4px 18px rgba(0,0,0,.25);
      display:flex; align-items:center; justify-content:center;
      font-size:22px; z-index:99999; transition:transform .2s;
      font-family:Tahoma,sans-serif;
    }
    #ai-widget-fab:hover { transform:scale(1.1); }
    #ai-widget-fab .w-badge {
      position:absolute; top:-3px; ${POSITION==='left'?'right':'left'}:-3px;
      width:18px; height:18px; background:#f0a500; border-radius:50%;
      font-size:9px; font-weight:700; color:white;
      display:flex; align-items:center; justify-content:center;
    }
    #ai-widget-pop {
      position:fixed; bottom:84px; ${POSITION}:22px;
      width:340px; height:480px; background:#fff;
      border:1px solid #e2e6ea; border-radius:18px;
      box-shadow:0 8px 32px rgba(0,0,0,.15);
      display:none; flex-direction:column;
      overflow:hidden; z-index:99998;
      font-family:'Vazirmatn',Tahoma,sans-serif;
      direction:rtl;
      animation:wSlideUp .22s ease;
    }
    #ai-widget-pop.open { display:flex; }
    @keyframes wSlideUp {
      from { opacity:0; transform:translateY(16px); }
      to   { opacity:1; transform:translateY(0); }
    }
    .w-hdr {
      background:${COLOR}; padding:12px 14px;
      display:flex; align-items:center; justify-content:space-between;
      flex-shrink:0;
    }
    .w-hdr-left { display:flex; align-items:center; gap:8px; }
    .w-hdot { width:8px; height:8px; background:#4ade80; border-radius:50%; }
    .w-htit { font-size:14px; font-weight:700; color:white; }
    .w-huser { font-size:11px; color:rgba(255,255,255,.75); margin-top:1px; }
    .w-cls {
      background:rgba(255,255,255,.15); border:none;
      width:26px; height:26px; border-radius:7px;
      color:white; cursor:pointer; font-size:14px;
    }
    .w-msgs {
      flex:1; overflow-y:auto; padding:10px;
      display:flex; flex-direction:column; gap:8px;
      background:#f7f8fa;
    }
    .w-msgs::-webkit-scrollbar { width:3px; }
    .w-msgs::-webkit-scrollbar-thumb { background:#e2e6ea; }
    .wm { display:flex; gap:5px; align-items:flex-end; }
    .wm.u { flex-direction:row-reverse; }
    .wm-av {
      width:26px; height:26px; border-radius:50%;
      font-size:12px; display:flex; align-items:center;
      justify-content:center; flex-shrink:0;
      background:${COLOR}; color:white;
    }
    .wm-av.u { background:#f0a500; }
    .wm-bub {
      max-width:80%; padding:9px 11px;
      border-radius:14px; font-size:12.5px; line-height:1.6;
    }
    .wm-bub.ai {
      background:white; border:1px solid #e2e6ea;
      border-bottom-right-radius:3px;
    }
    .wm-bub.u {
      background:${COLOR}; color:white;
      border-bottom-left-radius:3px;
    }
    .w-auth {
      flex:1; display:flex; flex-direction:column;
      align-items:center; justify-content:center;
      padding:20px; gap:12px; background:#f7f8fa;
    }
    .w-auth-icon { font-size:36px; }
    .w-auth-title { font-size:14px; font-weight:700; color:#1a202c; }
    .w-auth-sub { font-size:12px; color:#6b7a8d; text-align:center; line-height:1.6; }
    .w-auth-form { width:100%; display:flex; flex-direction:column; gap:7px; }
    .w-inp {
      width:100%; border:1.5px solid #e2e6ea; border-radius:9px;
      padding:9px 11px; font-family:Tahoma,sans-serif;
      font-size:13px; direction:rtl; outline:none;
    }
    .w-inp:focus { border-color:${COLOR}; }
    .w-login-btn {
      width:100%; background:${COLOR}; color:white;
      border:none; border-radius:9px; padding:10px;
      font-size:13px; font-weight:700; cursor:pointer;
      font-family:Tahoma,sans-serif;
    }
    .w-login-btn:hover { opacity:.9; }
    .w-login-btn:disabled { opacity:.6; cursor:not-allowed; }
    .w-err { font-size:12px; color:#dc2626; text-align:center; }
    .w-inp-row {
      padding:9px; background:white;
      border-top:1px solid #e2e6ea;
      display:flex; gap:6px; align-items:flex-end;
      flex-shrink:0;
    }
    .w-text-inp {
      flex:1; border:1px solid #e2e6ea; border-radius:9px;
      padding:7px 10px; font-family:Tahoma,sans-serif;
      font-size:12px; direction:rtl; outline:none;
      resize:none; line-height:1.4; max-height:70px;
      background:#f7f8fa;
    }
    .w-text-inp:focus { border-color:${COLOR}; }
    .w-send-btn {
      width:30px; height:30px; background:${COLOR};
      border:none; border-radius:7px; cursor:pointer;
      display:flex; align-items:center; justify-content:center;
    }
    .w-send-btn svg { width:13px; height:13px; fill:white; }
    .w-typing {
      display:flex; gap:4px; padding:9px 11px;
      background:white; border:1px solid #e2e6ea;
      border-radius:14px; border-bottom-right-radius:3px;
      width:fit-content;
    }
    .w-tdot {
      width:5px; height:5px; background:#6b7a8d;
      border-radius:50%; animation:wTyp 1.2s infinite;
    }
    .w-tdot:nth-child(2) { animation-delay:.2s; }
    .w-tdot:nth-child(3) { animation-delay:.4s; }
    @keyframes wTyp {
      0%,100% { opacity:.3; transform:translateY(0); }
      50%     { opacity:1;  transform:translateY(-3px); }
    }
    .w-open-full {
      display:block; width:100%; padding:8px; text-align:center;
      font-size:12px; color:${COLOR}; background:none; border:none;
      border-top:1px solid #e2e6ea; cursor:pointer;
      font-family:Tahoma,sans-serif; text-decoration:none;
    }
    .w-open-full:hover { background:#f7f8fa; }
  `;
  const styleEl = document.createElement('style');
  styleEl.textContent = css;
  document.head.appendChild(styleEl);

  // ════════════════════════════════════
  //  HTML ساخت widget
  // ════════════════════════════════════
  const fab = document.createElement('button');
  fab.id = 'ai-widget-fab';
  fab.innerHTML = `💬<span class="w-badge">AI</span>`;
  fab.onclick = toggleWidget;

  const pop = document.createElement('div');
  pop.id = 'ai-widget-pop';
  pop.innerHTML = `
    <div class="w-hdr">
      <div class="w-hdr-left">
        <div class="w-hdot"></div>
        <div>
          <div class="w-htit">دستیار هوشمند داده</div>
          <div class="w-huser" id="w-username">در حال شناسایی...</div>
        </div>
      </div>
      <button class="w-cls" onclick="document.getElementById('ai-widget-pop').classList.remove('open')">✕</button>
    </div>
    <div id="w-body" style="flex:1;display:flex;flex-direction:column;overflow:hidden">
      <!-- محتوا اینجا بارگذاری می‌شود -->
    </div>
    <a class="w-open-full" id="w-open-full" href="#" onclick="openFull();return false">
      🔗 باز کردن در صفحه کامل ←
    </a>
  `;

  document.body.appendChild(fab);
  document.body.appendChild(pop);

  // ════════════════════════════════════
  //  توابع SSO
  // ════════════════════════════════════
  async function tryAutoAuth() {
    // ۱. توکن از data attribute (سیستم اصلی inject کرده)
    if (EXT_TOKEN) {
      try {
        const res = await fetch(`${API}/api/sso/jwt-exchange`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ external_token: EXT_TOKEN })
        });
        if (res.ok) {
          const d = await res.json();
          chatToken = d.access_token;
          sessionStorage.setItem('ai_chat_token', chatToken);
          return true;
        }
      } catch(e) {}
    }

    // ۲. API Key از data attribute
    if (API_KEY) {
      try {
        const userInfo = window._AI_WIDGET_USER || {};
        const res = await fetch(`${API}/api/sso/apikey`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-API-Key': API_KEY },
          body: JSON.stringify({
            username: userInfo.username || document.body.dataset.user || 'unknown',
            name: userInfo.name || '',
            department: userInfo.department || '',
            title: userInfo.title || ''
          })
        });
        if (res.ok) {
          const d = await res.json();
          chatToken = d.access_token;
          sessionStorage.setItem('ai_chat_token', chatToken);
          return true;
        }
      } catch(e) {}
    }

    // ۳. Session/Cookie خودکار
    try {
      const res = await fetch(`${API}/api/sso/auto`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      });
      if (res.ok) {
        const d = await res.json();
        chatToken = d.access_token;
        sessionStorage.setItem('ai_chat_token', chatToken);
        return true;
      }
    } catch(e) {}

    // ۴. توکن ذخیره‌شده قبلی
    if (chatToken) {
      try {
        const res = await fetch(`${API}/api/config`, {
          headers: { Authorization: `Bearer ${chatToken}` }
        });
        if (res.ok) return true;
        chatToken = '';
        sessionStorage.removeItem('ai_chat_token');
      } catch(e) {}
    }

    return false;
  }

  async function getConfig() {
    const res = await fetch(`${API}/api/config`, {
      headers: { Authorization: `Bearer ${chatToken}` }
    });
    if (!res.ok) throw new Error('unauthorized');
    return res.json();
  }

  // ════════════════════════════════════
  //  نمایش فرم لاگین (fallback)
  // ════════════════════════════════════
  function showLoginForm() {
    const body = document.getElementById('w-body');
    body.innerHTML = `
      <div class="w-auth">
        <div class="w-auth-icon">🔐</div>
        <div class="w-auth-title">ورود به دستیار داده</div>
        <div class="w-auth-sub">احراز هویت خودکار ممکن نبود.<br>با اطلاعات سازمانی وارد شوید.</div>
        <div class="w-auth-form">
          <input class="w-inp" id="w-lu" type="text" placeholder="نام کاربری" onkeydown="if(event.key==='Enter')window._wLogin()">
          <input class="w-inp" id="w-lp" type="password" placeholder="رمز عبور" onkeydown="if(event.key==='Enter')window._wLogin()">
          <button class="w-login-btn" id="w-lbtn" onclick="window._wLogin()">ورود</button>
          <div class="w-err" id="w-lerr" style="display:none"></div>
        </div>
      </div>`;

    document.getElementById('w-username').textContent = 'لطفاً وارد شوید';

    window._wLogin = async function() {
      const u = document.getElementById('w-lu').value.trim();
      const p = document.getElementById('w-lp').value;
      const btn = document.getElementById('w-lbtn');
      const err = document.getElementById('w-lerr');
      if (!u || !p) { err.textContent='همه فیلدها الزامی‌اند'; err.style.display='block'; return; }
      btn.disabled = true; btn.textContent = 'در حال ورود...'; err.style.display='none';
      try {
        const fd = new FormData(); fd.append('username', u); fd.append('password', p);
        const res = await fetch(`${API}/api/auth/login`, { method: 'POST', body: fd });
        if (!res.ok) { const d=await res.json(); throw new Error(d.detail||'خطا'); }
        const d = await res.json();
        chatToken = d.access_token;
        sessionStorage.setItem('ai_chat_token', chatToken);
        showChat();
      } catch(e) {
        err.textContent = e.message; err.style.display='block';
        btn.disabled=false; btn.textContent='ورود';
      }
    };
  }

  // ════════════════════════════════════
  //  نمایش چت
  // ════════════════════════════════════
  let widgetUser = null;
  async function showChat() {
    try {
      const config = await getConfig();
      widgetUser = config.user;
      document.getElementById('w-username').textContent =
        `${config.user.avatar} ${config.user.name} · ${config.user.title || ''}`;
      renderChatUI(config);
    } catch(e) {
      showLoginForm();
    }
  }

  function renderChatUI(config) {
    const body = document.getElementById('w-body');
    const allowedMods = config.modules.filter(m =>
      config.permissions.some(p => p.module_id === m.id)
    );

    body.innerHTML = `
      <div class="w-msgs" id="w-msgs">
        <div class="wm">
          <div class="wm-av">🤖</div>
          <div class="wm-bub ai">سلام ${config.user.name}! چه سوالی دارید؟<br>
            <small style="color:#6b7a8d;font-size:11px">دسترسی به ${allowedMods.length} ماژول</small>
          </div>
        </div>
      </div>
      <div class="w-inp-row">
        <textarea class="w-text-inp" id="w-tinp" rows="1" placeholder="سوال بپرسید..."
          onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();window._wSend()}"
          oninput="this.style.height='auto';this.style.height=Math.min(this.scrollHeight,70)+'px'"></textarea>
        <button class="w-send-btn" onclick="window._wSend()">
          <svg viewBox="0 0 24 24"><path d="M2 21l21-9L2 3v7l15 2-15 2v7z"/></svg>
        </button>
      </div>`;

    window._wSend = async function() {
      const inp = document.getElementById('w-tinp');
      const text = inp.value.trim(); if (!text) return;
      const msgs = document.getElementById('w-msgs');

      // user bubble
      const um = document.createElement('div'); um.className = 'wm u';
      um.innerHTML = `<div class="wm-av u">${config.user.avatar}</div><div class="wm-bub u">${text}</div>`;
      msgs.appendChild(um); inp.value=''; inp.style.height='auto';

      // typing
      const tm = document.createElement('div'); tm.className='wm'; tm.id='w-typ';
      tm.innerHTML=`<div class="wm-av">🤖</div><div class="w-typing"><div class="w-tdot"></div><div class="w-tdot"></div><div class="w-tdot"></div></div>`;
      msgs.appendChild(tm); msgs.scrollTop=msgs.scrollHeight;

      // API call
      try {
        const res = await fetch(`${API}/api/query`, {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${chatToken}`, 'Content-Type': 'application/json' },
          body: JSON.stringify({ question: text })
        });
        document.getElementById('w-typ')?.remove();
        const data = res.ok ? await res.json() : { answer: 'برای نتیجه کامل به صفحه اصلی بروید.' };
        const am = document.createElement('div'); am.className='wm';
        am.innerHTML=`<div class="wm-av">🤖</div><div class="wm-bub ai">${data.answer||'پاسخ آماده شد.'}</div>`;
        msgs.appendChild(am);
      } catch(e) {
        document.getElementById('w-typ')?.remove();
        const am = document.createElement('div'); am.className='wm';
        am.innerHTML=`<div class="wm-av">🤖</div><div class="wm-bub ai">📊 برای نتیجه کامل روی «باز کردن در صفحه کامل» کلیک کنید.</div>`;
        msgs.appendChild(am);
      }
      msgs.scrollTop = msgs.scrollHeight;
    };
  }

  // ════════════════════════════════════
  //  toggle و init
  // ════════════════════════════════════
  async function toggleWidget() {
    isOpen = !isOpen;
    pop.classList.toggle('open', isOpen);
    if (isOpen && !isAuthing && !widgetUser) {
      isAuthing = true;
      document.getElementById('w-body').innerHTML =
        `<div style="flex:1;display:flex;align-items:center;justify-content:center;background:#f7f8fa;font-size:13px;color:#6b7a8d">در حال شناسایی هویت...</div>`;
      const ok = await tryAutoAuth();
      isAuthing = false;
      if (ok) { await showChat(); }
      else     { showLoginForm(); }
    }
  }

  function openFull() {
    const url = `${API.replace(':8000','').replace('8000','')}/chat?token=${chatToken}`;
    window.open(url, '_blank');
  }

  // init passive — اگه توکن داشت اطلاعات کاربر را بگیرد
  if (chatToken || EXT_TOKEN || API_KEY) {
    tryAutoAuth().then(ok => {
      if (ok) getConfig().then(c => {
        widgetUser = c.user;
        document.getElementById('w-username').textContent =
          `${c.user.avatar} ${c.user.name}`;
      }).catch(()=>{});
    });
  }

})();
