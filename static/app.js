/* 珈途 · LuojiaPath · 真实培养方案版 */
'use strict';

function brandLogoHTML(size = 38) {
  return `<svg class="brand-logo" width="${size}" height="${size}" viewBox="0 0 48 48" fill="none" role="img" aria-label="珈途 LuojiaPath 徽标">
    <rect x="2" y="2" width="44" height="44" rx="12" fill="#11463f"/>
    <path d="M14 2 H34 A12 12 0 0 1 46 14 V18 C32 14 16 14 2 18 V14 A12 12 0 0 1 14 2 Z" fill="#21786c" fill-opacity="0.58"/>
    <rect x="2" y="2" width="44" height="44" rx="12" stroke="#dfc084" stroke-opacity="0.40" stroke-width="1"/>
    <rect x="5.5" y="5.5" width="37" height="37" rx="8.5" stroke="#dfc084" stroke-opacity="0.45" stroke-width="0.9"/>
    <path d="M13.5 18.2 Q19.2 15.8 24 11.4 Q28.8 15.8 34.5 18.2 Q29.2 19.3 24 19.3 Q18.8 19.3 13.5 18.2 Z" fill="#63d3c4"/>
    <path d="M8.5 24.4 Q16.6 21.8 24 17.8 Q31.4 21.8 39.5 24.4 Q31.8 25.6 24 25.6 Q16.2 25.6 8.5 24.4 Z" fill="#f7f3e9"/>
    <rect x="15.4" y="26.8" width="2" height="4.8" rx="0.9" fill="#f7f3e9" fill-opacity="0.88"/>
    <rect x="23" y="26.6" width="2" height="5" rx="0.9" fill="#f7f3e9"/>
    <rect x="30.6" y="26.8" width="2" height="4.8" rx="0.9" fill="#f7f3e9" fill-opacity="0.88"/>
    <path d="M10.5 35.8 Q22.5 31.2 35.5 35.2" stroke="#e5c384" stroke-width="1.9" stroke-linecap="round"/>
    <path d="M35 10.2 L36 12.6 L38.4 13.6 L36 14.6 L35 17 L34 14.6 L31.6 13.6 L34 12.6 Z" fill="#e5c384"/>
  </svg>`;
}

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const app = $('#app');

function themeSwitch() {
  const dark = document.documentElement.dataset.theme === 'dark';
  const label = dark ? '切换到日间' : '切换到夜间';
  return `<button type="button" class="utility-button theme-toggle" data-theme-toggle aria-label="${label}" title="${label}">
    ${icon('sun', 'theme-sun')}${icon('moon', 'theme-moon')}
  </button>`;
}

const state = {
  token: localStorage.getItem('luojia_token') || '',
  csrf: localStorage.getItem('luojia_csrf') || '',
  user: JSON.parse(localStorage.getItem('luojia_user') || 'null'),
  meta: null,
  curricula: [],
  curriculum: null,
  plan: null,
  view: 'dashboard',
  loginRole: 'student',
  planMode: 'gap',
  targetSemester: 6,
  budget: 24,
  excludeEarly: true,
  excludeEvening: false,
  excludedDays: [],
  lockedCourseIds: [],
  excludedCourseIds: [],
  addedCourseIds: [],
  savedPlans: [],
  showAllCandidates: false,
  showDoneCategories: false,
  dashTab: 'overview',
  showDoneVizCats: false,
  simulateOtherMajor: false,
  planExceptions: [],
  adminCourses: [],
  adminCurricula: [],
  courseQuery: '',
  courseStatus: 'all',
  courseType: 'all',
  reviewQuery: '',
  reviewRating: 'all',
  adminCourseQuery: '',
  adminCollege: '',
  adminCoursePage: 1,
  adminCoursePageSize: 40,
  loading: false,
  aiBusy: false,
  aiAbort: null,
  aiHistory: [],
  aiLogItems: [],
  aiTrigger: null,
};

const ICONS = {
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19m0-14-1.4 1.4M6.4 17.6 5 19"/>',
  moon: '<path d="M20.8 14.2A9 9 0 0 1 9.8 3.2a9 9 0 1 0 11 11Z"/>',
  user: '<circle cx="12" cy="8" r="3.5"/><path d="M5 20v-1a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v1"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
  book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
  chart: '<path d="M3 3v18h18"/><path d="M7 15l4-5 3 3 5-7"/>',
  message: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5"/><path d="M21 12H9"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M7 10l5 5 5-5"/><path d="M12 15V3"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  trash: '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
  alert: '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
  check: '<path d="M20 6L9 17l-5-5"/>',
  x: '<path d="M18 6L6 18M6 6l12 12"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
  users: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  layers: '<path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/>',
  calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3H10a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9V10a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.7 12.3L21 2"/><path d="M17 6l3 3M15 8l3 3"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  flag: '<path d="M4 22V4"/><path d="M4 4h13l-2 4 2 4H4"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13"/><path d="M3 6h.01M3 12h.01M3 18h.01"/>',
  home: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M9 20v-6h6v6"/>',
  spark: '<path d="M12 2l1.8 6.2L20 10l-6.2 1.8L12 18l-1.8-6.2L4 10l6.2-1.8z"/><path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
  send: '<path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4z"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.4 9.3a2.7 2.7 0 0 1 5.1 1c0 1.8-2.5 2.2-2.5 3.7"/><path d="M12 17.5h.01"/>',
};

function icon(name, cls = '', size = 16) {
  return `<svg class="ic ${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${ICONS[name] || ''}</svg>`;
}
function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}
function fmt(n) {
  const v = Number(n) || 0;
  return Number.isInteger(v) ? String(v) : v.toFixed(1).replace(/\.0$/, '');
}
function pct(a, b) { return b ? Math.max(0, Math.min(100, Math.round(a / b * 100))) : 0; }
function semesterText(arr) {
  if (!arr || !arr.length) return '—';
  if (arr.length === 1) return `第 ${arr[0]} 学期`;
  const s = [...arr].sort((a, b) => a - b);
  // 连续区间
  const runs = [];
  let start = s[0], prev = s[0];
  for (let i = 1; i < s.length; i++) {
    if (s[i] === prev + 1) { prev = s[i]; continue; }
    runs.push([start, prev]); start = prev = s[i];
  }
  runs.push([start, prev]);
  return runs.map(([a, b]) => a === b ? `第 ${a} 学期` : `第 ${a}–${b} 学期`).join('、');
}
function toast(msg, isErr = false) {
  const wrap = $('#toast-wrap');
  const el = document.createElement('div');
  el.className = 'toast' + (isErr ? ' err' : '');
  el.textContent = msg;
  wrap.appendChild(el);
  setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .3s'; setTimeout(() => el.remove(), 320); }, 3200);
}
function handleUnauthorized() {
  if (!state.token) return;
  closeOnboardingTour({ markSeen: false });
  clearSession();
  renderLogin();
  toast('登录已过期，请重新登录', true);
}

async function api(path, opts = {}) {
  const headers = Object.assign({}, opts.headers || {});
  const method = String(opts.method || 'GET').toUpperCase();
  if (opts.body && typeof opts.body !== 'string') {
    headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(opts.body);
  }
  if (state.token) headers['Authorization'] = `Bearer ${state.token}`;
  if (state.csrf && method !== 'GET' && method !== 'HEAD') headers['X-CSRF-Token'] = state.csrf;
  const res = await fetch(path, { ...opts, headers });
  const ct = res.headers.get('content-type') || '';
  if (!res.ok) {
    let msg = '请求失败';
    try { const j = await res.json(); msg = j.error || msg; } catch (_) { }
    if (res.status === 401 && !path.startsWith('/api/auth/login')) handleUnauthorized();
    throw new Error(msg);
  }
  if (ct.includes('application/json')) return res.json();
  return res;
}
function setSession(token, user, csrf = '') {
  state.token = token; state.user = user;
  if (csrf) {
    state.csrf = csrf;
    localStorage.setItem('luojia_csrf', csrf);
  }
  localStorage.setItem('luojia_token', token);
  localStorage.setItem('luojia_user', JSON.stringify(user));
}
function clearSession() {
  state.token = ''; state.csrf = ''; state.user = null;
  state.aiAbort?.abort();
  state.aiAbort = null;
  state.aiHistory = [];
  state.aiLogItems = [];
  state.aiBusy = false;
  state.aiTrigger = null;
  state.plan = null;
  state.savedPlans = [];
  state.lockedCourseIds = [];
  state.excludedCourseIds = [];
  state.addedCourseIds = [];
  state.officialSections = null;
  document.body.classList.remove('ai-open');
  localStorage.removeItem('luojia_token');
  localStorage.removeItem('luojia_csrf');
  localStorage.removeItem('luojia_user');
  if (location.hash) history.replaceState(null, '', location.pathname + location.search);
}
function loadingHTML(text = '正在读取官方培养方案…') {
  return `<div class="loading-card glass-light" style="margin-top:24px">
    <div style="display:flex;align-items:center;gap:10px;position:relative;z-index:1"><span class="spinner"></span>${esc(text)}</div></div>`;
}
function errorHTML(err) {
  return `<div class="card flat" style="margin-top:24px"><div class="empty">${icon('alert')}<p>${esc(err.message || err)}</p><button class="btn ghost small" data-action="reload-page" style="margin-top:12px">重新加载</button></div></div>`;
}

/* ---------------------------------------------------------------- boot */
let metaRequest;

async function fetchMeta() {
  for (const delay of [0, 1200, 2500, 4000]) {
    if (delay) await new Promise(resolve => setTimeout(resolve, delay));
    try {
      state.meta = await api('/api/meta');
      return;
    } catch (e) {
      if (delay === 4000) throw e;
    }
  }
}

function ensureMeta() {
  if (state.meta) return Promise.resolve();
  metaRequest ??= fetchMeta().finally(() => { metaRequest = null; });
  return metaRequest;
}

async function boot() {
  if (!(state.token && state.user)) {
    renderLogin();
    ensureMeta().catch(() => {});
    return;
  }
  try {
    await ensureMeta();
  } catch (_) {
    const isLocal = ['127.0.0.1', 'localhost'].includes(location.hostname);
    app.innerHTML = isLocal
      ? `<div class="app-loading">无法连接服务端，请确认 python3 server.py 已启动。</div>`
      : `<div class="app-loading" style="display:grid;gap:12px;justify-items:center;text-align:center;padding:24px"><p>暂时无法连接云端服务，可能是网络切换波动，请点击下方按钮重试。</p><button class="btn small" data-action="reload-page">重新连接</button></div>`;
    return;
  }
  if (state.token && state.user) {
    try {
      const me = await api('/api/auth/me');
      state.user = me.user;
      if (me.csrf) {
        state.csrf = me.csrf;
        localStorage.setItem('luojia_csrf', me.csrf);
      }
      localStorage.setItem('luojia_user', JSON.stringify(me.user));
      if (me.user.role === 'admin') await enterAdmin(); else await enterStudent({ animateLogin: true });
      return;
    } catch (_) {
      clearSession();
    }
  }
  renderLogin();
}
document.addEventListener('click', (event) => {
  const actionEl = event.target.closest('[data-action]');
  if (!actionEl) return;
  if (actionEl.dataset.action === 'reload-page') location.reload();
  if (actionEl.dataset.action === 'own-curriculum') loadStudentCurriculum('sim-imis-2024');
});
window.addEventListener('DOMContentLoaded', boot);

/* ---------------------------------------------------------------- login */
function renderLogin() {
  const publicDemo = state.meta?.public_demo ?? (document.documentElement.dataset.publicDemo !== '0');
  const role = publicDemo ? 'student' : state.loginRole;
  app.innerHTML = `
  <section class="login login-scene login-immersive">
    ${themeSwitch()}
    <div class="login-left-stage">
      <div class="login-topline">
        <div class="login-brand">
          <div class="brand-seal">${brandLogoHTML(44)}</div>
          <div class="brand-wordmark"><strong class="brand-art">珈途</strong><span>LUOJIAPATH · WHU</span></div>
        </div>
      </div>
      <div class="login-stage-body">
        <div class="login-hero">
          <div class="login-kicker-line">武汉大学培养方案核对 · 智能排课</div>
          <h1>把下一学期排进课表</h1>
          <p>查清毕业学分缺口，将真实教学班无冲突排进下学期。</p>
        </div>
        <div class="login-card">
          ${publicDemo ? '' : `
          <div class="login-role-switch" role="tablist" aria-label="选择登录身份">
            <button type="button" class="login-role-tab ${role === 'student' ? 'active' : ''}" data-role-tab="student" role="tab" aria-selected="${role === 'student'}">
              ${icon('user')}<span>学生工作台</span>
            </button>
            <button type="button" class="login-role-tab ${role === 'admin' ? 'active' : ''}" data-role-tab="admin" role="tab" aria-selected="${role === 'admin'}">
              ${icon('shield')}<span>教务管理员</span>
            </button>
          </div>`}
          <div class="login-card-head">
            <h2>${role === 'admin' ? '管理员登录' : '登录珈途'}</h2>
            <p class="lead">${role === 'admin' ? '管理课程库、培养方案与 AI 运行状态' : '使用学号进入个人学业工作台'}</p>
          </div>
          <form id="login-form" autocomplete="on">
            <div class="field">
              <label for="login-user">${role === 'admin' ? '管理员账号' : '学号'}</label>
              <input id="login-user" name="username" required autocomplete="username" placeholder="${role === 'admin' ? '输入管理员账号' : '输入学号'}">
            </div>
            <div class="field">
              <label for="login-pass">密码</label>
              <input id="login-pass" name="password" type="password" required autocomplete="current-password" placeholder="输入密码">
            </div>
            <button class="btn ai block login-submit" type="submit" id="login-btn">${icon('arrow')}${role === 'admin' ? '进入管理控制台' : '登录'}</button>
          </form>
          <div class="login-demo-strip">
            <div class="login-demo-label"><span>评审一键免密体验</span></div>
            <div class="login-demo-grid${publicDemo ? ' single' : ''}">
              <button class="login-demo-entry is-student" type="button" id="enter-demo">${icon('user')}<span>体验学生端</span></button>
              ${publicDemo ? '' : `<button class="login-demo-entry is-admin" type="button" id="enter-admin-demo">${icon('shield')}<span>体验管理后台</span></button>`}
            </div>
          </div>
          <div class="login-utilities">
            <button type="button" id="fill-demo">填入演示账号</button>
            ${publicDemo ? '' : `<button type="button" class="login-role" data-role="${role === 'student' ? 'admin' : 'student'}">${role === 'student' ? '管理员登录' : '返回学生登录'}</button>`}
          </div>
        </div>
      </div>
      <div class="login-footer">武汉大学数智马拉松参赛作品</div>
    </div>
  </section>`;
  $$('.login-role-tab[data-role-tab]').forEach(b => b.addEventListener('click', () => {
    state.loginRole = b.dataset.roleTab;
    renderLogin();
  }));
  $$('.login-utilities [data-role]').forEach(b => b.addEventListener('click', () => {
    state.loginRole = b.dataset.role;
    renderLogin();
  }));
  $('#fill-demo').addEventListener('click', () => {
    $('#login-user').value = role === 'admin' ? 'admin' : '2024302111001';
    $('#login-pass').value = role === 'admin' ? 'admin123' : 'demo123';
    $('#login-pass').focus();
  });
  async function quickLogin(targetRole, triggerBtn) {
    const origHTML = triggerBtn.innerHTML;
    triggerBtn.disabled = true;
    triggerBtn.innerHTML = '<span class="spinner"></span>正在进入';
    try {
      await ensureMeta();
      const creds = targetRole === 'admin'
        ? { username: 'admin', password: 'admin123', role: 'admin' }
        : { username: '2024302111001', password: 'demo123', role: 'student' };
      const out = await api('/api/auth/login', { method: 'POST', body: creds });
      setSession(out.token, out.user, out.csrf || '');
      state.loginRole = targetRole;
      if (out.user.role === 'admin') await enterAdmin(); else await enterStudent({ animateLogin: true });
    } catch (err) {
      toast(err.message, true);
      triggerBtn.disabled = false;
      triggerBtn.innerHTML = origHTML;
    }
  }
  $('#enter-demo')?.addEventListener('click', (e) => quickLogin('student', e.currentTarget));
  $('#enter-admin-demo')?.addEventListener('click', (e) => quickLogin('admin', e.currentTarget));
  $('#login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = $('#login-btn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>正在登录';
    try {
      const username = $('#login-user').value.trim();
      const password = $('#login-pass').value;
      await ensureMeta();
      const out = await api('/api/auth/login', { method: 'POST', body: { username, password, role } });
      setSession(out.token, out.user, out.csrf || '');
      if (out.user.role === 'admin') await enterAdmin(); else await enterStudent({ animateLogin: true });
    } catch (err) {
      toast(err.message, true);
      btn.disabled = false;
      btn.innerHTML = `${icon('arrow')}${role === 'admin' ? '进入管理控制台' : '登录'}`;
    }
  });
}

/* ---------------------------------------------------------------- shell */
const STUDENT_NAV = [
  ['dashboard', '学业工作台', 'grid'],
  ['curriculum', '培养方案', 'book'],
  ['grades', '我的成绩', 'chart'],
  ['reviews', '课程口碑', 'message'],
  ['sources', '来源与说明', 'link'],
];
const ADMIN_NAV = [
  ['overview', '概览', 'home'],
  ['courses', '课程库', 'layers'],
  ['plans', '培养方案', 'book'],
  ['reviews', '口碑审核', 'message'],
  ['users', '用户与权限', 'users'],
  ['ai', 'AI 运行', 'spark'],
  ['audit', '审计日志', 'shield'],
];
const TITLES = {
  student: {
    dashboard: ['学业工作台', '武大培养方案核对 · 智能排课'],
    curriculum: ['培养方案', '官方分类、学分要求与 PDF 原文溯源'],
    grades: ['我的成绩', '修读记录与武汉大学官方重修口径'],
    reviews: ['课程口碑', '选课参考评价与教学反馈'],
    sources: ['来源与说明', '每一条结论都能回到官方原文'],
  },
  admin: {
    overview: ['管理概览', '课程库、方案版本与审核状态'],
    courses: ['课程库', '增删改查课程记录'],
    plans: ['培养方案版本', '标记核对状态，保留官方口径差异'],
    reviews: ['口碑审核', '通过、驳回或保持待审'],
    users: ['用户与权限', '演示账号与角色边界'],
    ai: ['AI 运行', '模型状态、工具轨迹、评测与开关'],
    audit: ['审计日志', '管理员操作留痕'],
  },
};

function pageTitle(role, view) {
  const r = role === 'admin' ? 'admin' : 'student';
  return (TITLES[r] && TITLES[r][view]) || ['珈途 · LuojiaPath', ''];
}

function parseHashRoute(role) {
  const valid = new Set((role === 'admin' ? ADMIN_NAV : STUDENT_NAV).map(x => x[0]));
  const raw = location.hash.replace(/^#/, '');
  const parts = raw.split('/');
  const v = parts[0] === role ? parts[1] : parts[0];
  return valid.has(v) ? v : (role === 'admin' ? 'overview' : 'dashboard');
}

function syncHashRoute(role, view) {
  const next = `#${role}/${view}`;
  if (location.hash !== next) history.replaceState(null, '', next);
}

window.addEventListener('hashchange', () => {
  if (!state.user) return;
  const role = state.user.role === 'admin' ? 'admin' : 'student';
  const target = parseHashRoute(role);
  if (target !== state.view) navigate(target, role, false);
});

async function enterStudent({ animateLogin = false } = {}) {
  if (animateLogin) clearTourSeen();
  const out = await api('/api/student/curricula');
  state.curricula = out.curricula;
  state.view = parseHashRoute('student');
  syncHashRoute('student', state.view);
  renderShell('student');
  if (animateLogin && state.view === 'dashboard') state.dashTab = 'overview';
  await loadStudentCurriculum(state.user.curriculum_id || 'sim-imis-2024');
  if (animateLogin) {
    playLoginCreditRing(() => scheduleAutoTour({ force: true }));
  } else if (state.view === 'dashboard') {
    scheduleAutoTour();
  }
}
async function enterAdmin() {
  state.view = parseHashRoute('admin');
  syncHashRoute('admin', state.view);
  renderShell('admin');
  await renderAdminView();
}
function sidebarMiddleHTML() {
  const ai = (state.meta && state.meta.ai) || {};
  return `
  <div class="sidebar-middle">
    <div class="sidebar-progress" id="sidebar-progress" hidden></div>
    <div class="sidebar-ai-card">
      <div class="sidebar-ai-head">
        <span class="sidebar-ai-title">${icon('spark', '', 14)}<strong>珈小狐 · AI 顾问</strong></span>
        <span class="sidebar-ai-status ${ai.configured ? 'online' : ''}"><i></i>${esc(ai.configured ? (ai.model || '在线模型') : '本地 Agent')}</span>
      </div>
      <button type="button" class="sidebar-mascot" id="ai-fab" aria-label="打开珈小狐 AI 自由问答" aria-expanded="false" title="点击向珈小狐提问">
        <div class="sidebar-mascot-art">
          <img src="/static/mascot-fox.jpg" alt="珈小狐 · 珞珈选课小伴侣" loading="lazy">
        </div>
        <div class="sidebar-mascot-cta">
          <span>向珈小狐提问</span>
          ${icon('arrow', '', 13)}
        </div>
      </button>
      <div class="sidebar-ai-prompts">
        <button type="button" data-sidebar-ai-q="我还差哪些官方分类学分？">我还差哪些学分？</button>
        <button type="button" data-sidebar-ai-q="帮我排第 6 学期，上限 20 学分，不要早八">排第 6 学期课表</button>
      </div>
    </div>
  </div>`;
}

function updateSidebarProgress() {
  const el = $('#sidebar-progress');
  const cur = state.curriculum;
  if (!el || !cur) return;
  const own = cur.id === (state.user?.curriculum_id || 'sim-imis-2024');
  const bound = own && cur.bound !== false;
  const total = Math.max(1, Number(cur.total_credits) || 1);
  const earned = bound ? Math.max(0, Number(cur.totals.earned) || 0) : 0;
  const prog = bound ? Math.max(0, Number(cur.totals.in_progress) || 0) : 0;
  const rem = bound ? Math.max(0, Number(cur.totals.remaining) || 0) : 0;
  const pE = +(earned / total * 100).toFixed(1);
  const pP = +(prog / total * 100).toFixed(1);
  el.hidden = false;
  el.innerHTML = `
    <div class="sp-top">
      <span class="sp-major" title="${esc(cur.major)}">${cur.year}级 · ${esc(cur.major)}</span>
      <strong class="sp-pct">${bound ? Math.round(pE) + '%' : '对照'}</strong>
    </div>
    <div class="sp-bar">
      ${pE > 0 ? `<i class="sp-ok" style="width:${pE}%"></i>` : ''}
      ${pP > 0 ? `<i class="sp-prog" style="width:${pP}%"></i>` : ''}
    </div>
    <div class="sp-foot">${bound ? `已获 ${fmt(earned)}/${fmt(total)} · 待补 <b>${fmt(rem)}</b> 分` : `方案共 ${fmt(total)} 学分 · 未绑定个人成绩`}</div>`;
}

function sidebarAdminHTML() {
  const ai = (state.meta && state.meta.ai) || {};
  const programs = (state.meta && state.meta.program_count) || 11;
  const courses = (state.meta && state.meta.course_count) || 661;
  return `
  <div class="sidebar-middle">
    <div class="sidebar-admin-card">
      <div class="sidebar-ai-head">
        <span class="sidebar-ai-title">${icon('shield', '', 14)}<strong>系统运行状态</strong></span>
        <span class="sidebar-ai-status online"><i></i>服务正常</span>
      </div>
      <div class="sa-rows">
        <div><span>结构化范围</span><b>${programs} 方案 · ${courses} 门课</b></div>
        <div><span>当前 AI</span><b>${esc(ai.configured ? (ai.model || '在线模型') : '本地规则 Agent')}</b></div>
      </div>
      <button type="button" class="btn ghost small sa-jump" data-admin-jump="ai">${icon('spark', '', 13)}打开 AI 运行台 →</button>
    </div>
  </div>`;
}

function renderShell(role) {
  const nav = role === 'admin' ? ADMIN_NAV : STUDENT_NAV;
  const user = state.user || {};
  const year = user.year || (user.role === 'student' && /^20\d{2}/.test(user.id) ? user.id.slice(0, 4) : '');
  const metaText = role === 'admin' ? '系统管理员' : [year && `${year} 级`, user.major === '信息管理与信息系统' ? '信管' : user.major].filter(Boolean).join(' · ');
  app.innerHTML = `
  <div class="app account-layout ${role === 'student' ? 'student-app' : ''}" data-view="${esc(state.view)}">
    <aside class="sidebar">
      <div class="sidebar-brand">
        <div class="brand-seal">${brandLogoHTML(34)}</div>
        <div class="brand-wordmark"><strong class="brand-art">珈途</strong><span>${role === 'admin' ? '管理控制台' : 'LuojiaPath'}</span></div>
      </div>
      <nav class="nav-group" aria-label="主导航">
        ${nav.map(([id, label, ic]) => `<button class="nav-item ${state.view === id ? 'active' : ''}" data-nav="${id}" ${state.view === id ? 'aria-current="page"' : ''}>${icon(ic)}<span>${label}</span>${id === 'reviews' && role === 'admin' ? '<span class="count" id="pending-count">·</span>' : ''}</button>`).join('')}
      </nav>
      ${role === 'student' ? sidebarMiddleHTML() : sidebarAdminHTML()}
      <div class="sidebar-foot">
        <div class="user-card">
          <button type="button" class="account-profile" id="sidebar-profile" aria-label="查看个人资料">
            <span class="avatar">${icon('user')}</span>
            <span class="account-text">
              <span class="name">${esc(user.name || (role === 'admin' ? '管理员' : '同学'))}</span>
              <span class="meta">${esc(metaText)}</span>
            </span>
          </button>
          <button class="logout-btn" id="logout" title="退出登录" aria-label="退出登录">${icon('logout')}</button>
        </div>
      </div>
    </aside>
    <main class="main">
      <header class="topbar">
        <div class="topbar-title-block">
          <div class="eyebrow" id="top-eyebrow">${role === 'admin' ? '管理控制台 · 运行环境' : esc(pageTitle(role, state.view)[1] || '武汉大学本科培养方案核对')}</div>
          <h1 id="page-title">${pageTitle(role, state.view)[0]}</h1>
        </div>
        <div class="top-actions">
          ${role === 'student' ? `<button type="button" class="top-import-btn" id="top-import-xls" title="载入或上传武大教务 .xls / .xlsx 课表">${icon('download', '', 15)}<span>导入教务课表</span></button>` : ''}
          ${role === 'student' ? `<button type="button" class="top-tour-btn" id="top-tour-btn" aria-label="新手功能导览" title="珈小狐 15 秒功能导览">${icon('help', '', 15)}<span>导览</span></button>` : ''}
          ${themeSwitch()}
          ${role === 'student' ? `<button type="button" class="utility-button top-ai" id="top-ai" aria-label="打开珈小狐 AI 自由问答" aria-expanded="false" title="向珈小狐提问"><img class="fox-avatar-img" src="/static/mascot-fox.jpg" alt="珈小狐 AI"></button>` : ''}
          <button type="button" class="utility-button top-profile" id="top-profile" aria-label="查看个人资料">${icon('user')}</button>
        </div>
      </header>
      <section id="view"></section>
    </main>
    ${role === 'student' ? aiDockHTML() : ''}
    ${role === 'student' ? '<dialog class="schedule-dialog" id="schedule-dialog" aria-labelledby="schedule-title"></dialog>' : ''}
  </div>`;
  $$('.nav-item').forEach(b => b.addEventListener('click', () => navigate(b.dataset.nav, role)));
  $$('[data-admin-jump]').forEach(b => b.addEventListener('click', () => navigate(b.dataset.adminJump, 'admin')));
  const doLogout = async () => {
    closeOnboardingTour({ markSeen: false });
    clearTourSeen();
    try { await api('/api/auth/logout', { method: 'POST' }); } catch (_) { }
    clearSession(); renderLogin();
  };
  $('#logout').addEventListener('click', doLogout);
  function showProfile(event) {
    const trigger = event.currentTarget;
    openModal(`
      <h3 id="profile-title">个人资料</h3>
      <dl class="data-legend">
        <dt>姓名</dt><dd>${esc(user.name || '—')}</dd>
        <dt>${role === 'student' ? '学号' : '账号'}</dt><dd>${esc(user.id || '—')}</dd>
        ${user.major ? `<dt>专业</dt><dd>${esc(user.major)}</dd>` : ''}
      </dl>
      <div class="profile-actions">
        ${role === 'student' ? '<button type="button" class="btn ghost small" id="profile-tour">新手功能导览</button>' : ''}
        <button type="button" class="btn ghost small" id="profile-logout">退出登录</button>
        <button type="button" class="btn small" data-close>关闭</button>
      </div>`, { labelId: 'profile-title', returnFocus: trigger });
    $('#profile-tour')?.addEventListener('click', () => {
      closeModal();
      if (state.view !== 'dashboard') navigate('dashboard', 'student');
      setTimeout(() => startOnboardingTour({ auto: false }), 140);
    });
    $('#profile-logout').addEventListener('click', () => { closeModal(); doLogout(); });
    $('[data-close]', $('#modal-root')).focus({ preventScroll: true });
  }
  $('#sidebar-profile').addEventListener('click', showProfile);
  $('#top-profile').addEventListener('click', showProfile);
  $('#top-ai')?.addEventListener('click', () => openAI());
  $('#top-tour-btn')?.addEventListener('click', () => {
    if (state.view !== 'dashboard') {
      navigate('dashboard', 'student');
      setTimeout(() => startOnboardingTour({ auto: false }), 140);
    } else {
      startOnboardingTour({ auto: false });
    }
  });
  $('#top-import-xls')?.addEventListener('click', () => {
    const jump = () => {
      switchDashTab('planner');
      const box = $('#official-timetable-box') || $('#plan-card');
      box?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      const btn = $('#load-official-xls') || $('#upload-official-xls');
      btn?.focus({ preventScroll: true });
    };
    if (state.view !== 'dashboard') {
      navigate('dashboard', 'student');
      setTimeout(jump, 160);
    } else {
      jump();
    }
  });
  if (role === 'student') {
    bindAIDock();
    $('#schedule-dialog').addEventListener('close', event => {
      if (event.currentTarget.open) return;
      clearScheduleDownload(event.currentTarget);
      if ($('#ai-layer.open')) $('#ai-input').focus();
    });
  }
}
function navigate(view, role, pushHash = true) {
  closeOnboardingTour({ markSeen: false });
  const openSch = $('#schedule-dialog');
  if (openSch?.open) openSch.close();
  state.view = view;
  if (pushHash) {
    const next = `#${role}/${view}`;
    if (location.hash !== next) history.pushState(null, '', next);
  }
  $('.app').dataset.view = view;
  $$('.nav-item').forEach(b => {
    const active = b.dataset.nav === view;
    b.classList.toggle('active', active);
    if (active) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  });
  $('#page-title').textContent = pageTitle(role, view)[0];
  const eyebrow = $('#top-eyebrow');
  if (eyebrow) {
    eyebrow.textContent = role === 'admin'
      ? (pageTitle(role, view)[1] || '') + ' · 管理控制台'
      : (pageTitle(role, view)[1] || '武汉大学本科培养方案核对');
  }
  if (role === 'admin') renderAdminView(); else renderStudentView();
}
function showDataBoundary() {
  const cur = state.user?.role === 'admin' ? null : state.curriculum;
  const sim = cur?.id === 'sim-imis-2024' && cur.status !== 'verified';
  const notes = (cur?.notes || []).filter(note => note.level === 'warn');
  openModal(`
    <div id="verify-notes">
      <h3>数据说明</h3>
      <dl class="data-legend">
        <dt>培养方案</dt><dd>课程、学分与建议学期来自武汉大学各学院发布的培养方案。</dd>
        <dt>课表时间</dt><dd>第 14 节 21:00 开始，结束时间待核对。录入教学班后按其时段与周次排课，模拟课表用于试算。</dd>
        <dt>演示数据</dt><dd>演示账号使用样例成绩单和课程口碑。</dd>
      </dl>
      ${sim ? `<details class="data-curriculum-notes"><summary>专业教育学分口径</summary>
        <p>PDF p.6 的汇总写 81 学分，p.5 分类相加为 70 学分。工作台按 p.5 毕业表计算。差异涉及专业教育合计，专业核心 37、专业选修 13 学分均按分类表计算。</p>
        <p>${checkSourceLink({ pdf: cur.source.pdf, page: 5 })} · ${checkSourceLink({ pdf: cur.source.pdf, page: 6 })}</p>
      </details>` : notes.length ? `<details class="data-curriculum-notes"><summary>培养方案核对记录</summary>
        <ul>${notes.map(note => `<li>${esc(note.text)}</li>`).join('')}</ul>
      </details>` : ''}
    </div>
    <div class="modal-actions"><button class="btn" data-close>知道了</button></div>`);
}

/* ---------------------------------------------------------------- student views */
async function loadStudentCurriculum(cid, simulate = state.simulateOtherMajor) {
  const view = $('#view');
  if (view) view.innerHTML = loadingHTML();
  const ownId = state.user?.curriculum_id || 'sim-imis-2024';
  const useSim = Boolean(simulate && cid !== ownId);
  if (cid === ownId) state.simulateOtherMajor = false;
  else state.simulateOtherMajor = useSim;
  try {
    const qs = useSim ? '?simulate=1' : '';
    state.curriculum = await api('/api/student/curriculum/' + encodeURIComponent(cid) + qs);
    state.plan = null;
    restorePlanner();
    updateSidebarProgress();
    renderStudentView();
  } catch (err) {
    if (view) view.innerHTML = errorHTML(err);
  }
}
function renderStudentView() {
  const view = $('#view');
  if (!view) return;
  if (!state.curriculum) { view.innerHTML = loadingHTML(); return; }
  if (state.view === 'dashboard') renderDashboard();
  else if (state.view === 'curriculum') renderCurriculumPage();
  else if (state.view === 'grades') renderGrades();
  else if (state.view === 'reviews') renderReviews();
  else if (state.view === 'sources') renderSources();
}

function selectorHTML() {
  const colleges = [...new Set(state.curricula.map(c => c.college))];
  const cur = state.curriculum;
  const majors = state.curricula.filter(c => c.college === cur.college);
  return `<div class="selector-row">
    <div class="select-mini"><label>学院</label><select id="sel-college">${colleges.map(c => `<option ${c === cur.college ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select></div>
    <div class="select-mini"><label>专业</label><select id="sel-major">${majors.map(c => `<option value="${c.id}" ${c.id === cur.id ? 'selected' : ''}>${esc(c.major)}（${c.year}）</option>`).join('')}</select></div>
    <div class="select-mini"><label>年级</label><select id="sel-year"><option>${cur.year} 级</option></select></div>
  </div>`;
}
function bindSelectors() {
  const col = $('#sel-college'), maj = $('#sel-major');
  if (col) col.addEventListener('change', () => {
    const first = state.curricula.find(c => c.college === col.value);
    if (first) loadStudentCurriculum(first.id);
  });
  if (maj) maj.addEventListener('change', () => loadStudentCurriculum(maj.value));
}

function isPracticeCourse(c) {
  return Boolean(c && (c.schedule_type === 'practice' || /毕业实习|毕业论文|毕业设计|专业实习/.test(c.name || '')));
}

function courseCandidatePools(cur, categoryId) {
  const norm = v => String(v || '').replace(/\s+/g, '');
  const records = (cur.transcript && cur.transcript.bound !== false && Array.isArray(cur.transcript.records))
    ? cur.transcript.records : [];
  const takenIds = new Set(records.filter(r => r.status === 'passed' || r.status === 'in_progress').map(r => r.course_id).filter(Boolean));
  const takenNames = new Set(records.filter(r => r.status === 'passed' || r.status === 'in_progress').map(r => norm(r.name)).filter(Boolean));
  const allPool = cur.courses.filter(c => !c.bucket && c.category_id === categoryId);
  const regularPool = allPool.filter(c => !isPracticeCourse(c));
  const pool = regularPool.length ? regularPool : allPool;
  const untaken = pool.filter(c => !takenIds.has(c.id) && !takenNames.has(norm(c.name)));
  return {
    items: untaken.length ? untaken : pool,
    hiddenPractice: regularPool.length ? allPool.length - regularPool.length : 0,
  };
}

function courseCandidatesFor(cur, categoryId) {
  return courseCandidatePools(cur, categoryId).items;
}

function renderCourseCheck(cur) {
  const maxGap = [...cur.categories].sort((a, b) => b.remaining - a.remaining)[0];
  const selected = maxGap && maxGap.remaining > 0 ? maxGap.id : cur.categories.find(c => c.remaining > 0)?.id || cur.categories[0]?.id;
  const selectedCat = cur.categories.find(c => c.id === selected);
  const hasCandidates = cur.courses.some(c => !c.bucket);
  return `<section class="course-check card glass-light" id="course-check" aria-labelledby="course-check-title">
    <div class="card-head">
      <div><h3 id="course-check-title">试选一门课</h3><p>已按当前最大缺口预选类别并优先过滤已修/在修课；点下方候选课可直接填入。</p></div>
      <div class="course-check-head-actions">
        ${selectedCat && selectedCat.remaining > 0 ? `<span class="badge gold">最大缺口 · ${esc(selectedCat.name)} 差 ${fmt(selectedCat.remaining)}</span>` : ''}
        ${hasCandidates ? '<button class="btn ghost small" type="button" id="course-check-example">按此类别填入示例</button>' : ''}
      </div>
    </div>
    <form id="course-check-form" class="course-check-form">
      <div class="field"><label for="check-category">想补的学分</label>
        <select id="check-category" name="category">
          ${cur.categories.map(c => `<option value="${esc(c.id)}" ${c.id === selected ? 'selected' : ''}>${esc(c.name)}${c.remaining > 0 ? `（差 ${fmt(c.remaining)}）` : '（已满足）'}</option>`).join('')}
        </select>
      </div>
      <div class="field"><label for="check-primary-course">候选课 A</label>
        <input id="check-primary-course" name="primary" list="course-check-names" required maxlength="160" placeholder="点选候选课，或输入课程名">
      </div>
      <div class="field"><label for="check-secondary-course">候选课 B（可选）</label>
        <input id="check-secondary-course" name="secondary" list="course-check-names" maxlength="80" placeholder="换一门对比">
      </div>
      <datalist id="course-check-names">
        ${[...new Set(cur.courses.filter(c => !c.bucket).map(c => c.name))].map(name => `<option value="${esc(name)}"></option>`).join('')}
      </datalist>
      <button class="btn" type="submit">试算学分</button>
    </form>
    <div class="course-chip-block">
      <div class="course-chip-label"><span>候选课</span><small id="course-chip-note"></small></div>
      <div class="course-chip-row" id="course-chip-row"></div>
    </div>
    <div id="course-check-result" role="status" aria-live="polite"></div>
  </section>`;
}

function checkSourceLink(source) {
  const page = source.page ? `#page=${encodeURIComponent(source.page)}` : '';
  const label = source.page ? `PDF 第 ${source.page} 页` : '打开培养方案 PDF';
  return `<a href="/api/source/pdf/${encodeURIComponent(source.pdf)}${page}" target="_blank" rel="noopener">${esc(label)}</a>`;
}

function renderCourseCheckResult(out) {
  const { category, baseline, results } = out;
  return `<div class="course-check-baseline">
      <strong>${esc(category.name)} · 要求 ${fmt(category.required)} 学分</strong>
      <span>已获 ${fmt(baseline.earned)} · 当前缺 ${fmt(baseline.earned_gap)} · 在修 ${fmt(baseline.in_progress)} ［在修均通过后缺 ${fmt(baseline.baseline_gap)}］</span>
      ${out.rule_excerpt ? `<span>${esc(out.rule_excerpt)} ${checkSourceLink(out.category_source)}</span>` : ''}
    </div>
    ${out.ignored || out.adjusted ? `<p class="course-check-note">试算按培养方案核对成绩记录。${out.ignored ? ` ${out.ignored} 条无法确认归类或状态，未计入。` : ''}${out.adjusted ? ` ${out.adjusted} 条重复或与方案不同，按方案归类去重。` : ''}</p>` : ''}
    <div class="course-check-options">
      ${results.map((item, index) => {
        const known = item.status === 'known';
        const status = known ? (item.record_status === 'passed' ? '已获得' : item.record_status === 'in_progress' ? '已计入在修' : item.matches_target ? '可计入此类' : '计入其他类别') : '待确认';
        return `<article class="course-check-option">
          <div class="course-check-option-head"><h4>${index === 0 ? 'A' : 'B'} · ${esc(item.name || item.query)}</h4>
            <span class="badge ${known ? 'blue' : 'warn'}">${status}</span></div>
          ${known ? `<p>${esc(item.category)} · ${fmt(item.credits)} 学分</p>
            <div class="course-check-impact"><span>${esc(category.name)}缺口</span><strong>${fmt(baseline.baseline_gap)} → ${fmt(item.target_after)}</strong><span>学分</span></div>
            ${!item.matches_target ? `<p>${esc(item.category)}缺口 ${fmt(item.actual_before)} → ${fmt(item.actual_after)} 学分。</p>` : ''}
            ${item.record_status ? '<p>这门课已在试算基线内，再选一次不会减少缺口。</p>' : ''}
          ` : `<p>${esc(item.reason)}</p>
            ${item.options ? `<p>校验编号 ${item.options.map(o => `${esc(o.id)}（${esc(o.name)}）`).join('、')}</p>` : ''}
            <div class="course-check-question"><strong>可向学院核实</strong><p>${esc(item.question)}</p></div>`}
          ${item.source ? `<details><summary>查看培养方案出处</summary>
            ${item.source.excerpt ? `<blockquote>${esc(item.source.excerpt)}</blockquote>` : ''}
            ${checkSourceLink(item.source)}</details>` : ''}
          ${known && !item.record_status && item.course_id ? `<button class="btn ghost small trial-add" type="button"
            data-trial-course="${esc(item.course_id)}">加入本学期方案</button>` : ''}
        </article>`;
      }).join('')}
    </div>
    <p class="course-check-note">每门课独立试算，假设当前在修课程与候选课均通过。</p>`;
}

function bindCourseCheck(cur = state.curriculum) {
  const form = $('#course-check-form');
  if (!form) return;
  const box = $('#course-check-result');
  const { category, primary, secondary } = form.elements;
  const submit = form.querySelector('[type="submit"]');
  const chipRow = $('#course-chip-row');
  const chipNote = $('#course-chip-note');
  let revision = 0;
  box.addEventListener('click', event => {
    const button = event.target.closest('[data-trial-course]');
    if (!button) return;
    const id = button.dataset.trialCourse;
    addCourseToPlanner(id);
    button.disabled = true;
    button.textContent = '已加入，查看排课条件';
    updatePlanGate();
    switchDashTab('planner');
    $('#plan-card')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    $('#plan-generate')?.focus({ preventScroll: true });
  });

  const fillCourse = name => {
    if (!primary.value.trim()) primary.value = name;
    else if (!secondary.value.trim()) secondary.value = name;
    else { primary.value = name; secondary.value = ''; }
    form.dispatchEvent(new Event('input', { bubbles: true }));
    primary.focus();
  };

  const refreshChips = () => {
    const cat = cur.categories.find(c => c.id === category.value);
    const { items, hiddenPractice } = courseCandidatePools(cur, category.value);
    const limit = state.showAllCandidates ? items.length : 10;
    const shown = items.slice(0, limit);
    if (chipNote) {
      chipNote.textContent = cat
        ? `${cat.name}${cat.remaining > 0 ? ` · 还差 ${fmt(cat.remaining)} 学分` : ' · 已满足'} · 未修候选 ${items.length} 门${hiddenPractice > 0 ? ` · 已隐藏 ${hiddenPractice} 项集中实践/毕设` : ''}`
        : '';
    }
    if (!chipRow) return;
    chipRow.innerHTML = items.length
      ? shown.map(c => `<button type="button" class="course-chip" data-chip-course="${esc(c.name)}">${esc(c.name)}<span>${fmt(c.credits)} 学分</span></button>`).join('')
        + (items.length > limit ? `<button type="button" class="course-chip more" id="course-chip-more">展开全部 ${items.length} 门</button>` : (state.showAllCandidates && items.length > 10 ? `<button type="button" class="course-chip more" id="course-chip-less">收起部分</button>` : ''))
      : '<span class="course-chip-empty">该类别官方只给出模块/类别要求，暂无具体课程可试算；可在教务系统选定后手动输入。</span>';
    $$('[data-chip-course]', chipRow).forEach(button => button.addEventListener('click', () => fillCourse(button.dataset.chipCourse)));
    $('#course-chip-more')?.addEventListener('click', () => { state.showAllCandidates = true; refreshChips(); });
    $('#course-chip-less')?.addEventListener('click', () => { state.showAllCandidates = false; refreshChips(); });
  };

  form.addEventListener('input', () => {
    delete form.dataset.tourExample;
    revision++;
    submit.disabled = false;
    if (box.childElementCount) box.innerHTML = '<p class="course-check-note">条件已更改，请重新试算。</p>';
  });
  category.addEventListener('change', () => { state.showAllCandidates = false; refreshChips(); });

  $('#course-check-example')?.addEventListener('click', () => {
    const items = courseCandidatesFor(cur, category.value);
    if (!items.length) { toast('该类别没有可试算的具体课程，请先选择有课程库的类别。'); return; }
    primary.value = items[0].name;
    secondary.value = items[1]?.name || '';
    form.requestSubmit();
  });

  form.addEventListener('submit', async event => {
    event.preventDefault();
    const request = ++revision;
    const titles = [...primary.value.matchAll(/《([^《》]+)》/g)].map(match => match[1].trim()).filter(Boolean);
    if (titles.length > (secondary.value.trim() ? 1 : 2)) {
      submit.disabled = false;
      box.innerHTML = '<p class="course-check-note">一次最多试算两门课，请确认候选课 A 和 B。</p>';
      return;
    }
    if (titles.length) {
      primary.value = titles[0];
      if (titles[1]) secondary.value = titles[1];
    }
    const candidates = [primary.value.trim(), secondary.value.trim()].filter(Boolean);
    submit.disabled = true;
    box.innerHTML = loadingHTML('正在核对成绩记录与培养方案…');
    try {
      const out = await api('/api/student/course-check', {
        method: 'POST', body: { curriculum_id: cur.id, simulate: !!cur.simulated, category_id: category.value, candidates },
      });
      if (request === revision) {
        box.innerHTML = renderCourseCheckResult(out);
        if (form.dataset.tourExample && box.isConnected && !box.closest('[hidden]')) {
          box.insertAdjacentHTML('afterbegin', '<p class="course-check-note tour-course-note">这次只试算学分。你的课表和成绩都没有改动。</p>');
          box.scrollIntoView({ behavior: 'auto', block: 'nearest' });
        }
      }
    } catch (error) {
      if (request === revision) box.innerHTML = `<div class="alert danger">${esc(error.message)}</div>`;
    } finally {
      if (request === revision) submit.disabled = false;
    }
  });
  refreshChips();
}

function gapCategories(cur) {
  return cur.categories.filter(c => c.remaining > 0).sort((a, b) => b.remaining - a.remaining);
}

function planModeLabel() {
  return (state.meta && state.meta.modes && state.meta.modes[state.planMode]) || state.planMode;
}

function planExcludedSlots() {
  const slots = [...(state.extraExcludedSlots || [])];
  if (state.excludeEarly) slots.push(0);
  if (state.excludeEvening) slots.push(10, 11, 12, 13);
  return slots;
}

function teachingRowsFor(semester = state.targetSemester) {
  const key = JSON.stringify([state.user?.id, state.curriculum?.id, Number(semester)]);
  return { key: `luojia_teaching_sections:${key}`, rows: localStorage.getItem(`luojia_teaching_sections:${key}`) || '' };
}

function teachingSectionsKey(cid = state.curriculum?.id) {
  return `luojia_whu_sections:${state.user?.id}:${cid}`;
}
function teachingSectionsFor(cid = state.curriculum?.id) {
  if (!state.user || !cid) return null;
  try { return JSON.parse(localStorage.getItem(teachingSectionsKey(cid)) || 'null'); } catch (_) { return null; }
}
function saveTeachingSections(payload, cid = state.curriculum?.id) {
  if (!state.user || !cid) return;
  state.officialSections = payload;
  try { localStorage.setItem(teachingSectionsKey(cid), JSON.stringify(payload)); } catch (_) { }
}
function clearTeachingSections(cid = state.curriculum?.id) {
  state.officialSections = null;
  if (!state.user || !cid) return;
  try { localStorage.removeItem(teachingSectionsKey(cid)); } catch (_) { }
}

function planSummaryLine() {
  const prefs = [];
  if (state.excludeEarly) prefs.push('排除第 1 节（08:00 开始）');
  if (state.excludeEvening) prefs.push('排除晚课（第 11–14 节）');
  if (state.excludedDays.length) prefs.push('排除' + state.excludedDays.join('、'));
  for (const [day, slots] of Object.entries(state.planDaySlots || {})) {
    prefs.push(`${day}禁排第 ${slots.map(n => n + 1).join('、')} 节`);
  }
  if (state.extraExcludedSlots?.length) prefs.push(`禁排第 ${state.extraExcludedSlots.map(n => n + 1).join('、')} 节`);
  if (state.preferredSlots?.length) {
    if (state.preferredSlots.length === 13 && !state.preferredSlots.includes(0)) prefs.push('尽量避开第 1 节（早八）');
    else prefs.push(`优先第 ${state.preferredSlots.map(n => n + 1).join('、')} 节`);
  }
  if (!prefs.length) prefs.push('不排除早八与晚课');
  if (state.lockedCourseIds.length) prefs.push(`锁定 ${state.lockedCourseIds.length} 门`);
  if (state.addedCourseIds.length) prefs.push(`已加入 ${state.addedCourseIds.length} 门候选课`);
  if (state.excludedCourseIds.length) prefs.push(`剔除 ${state.excludedCourseIds.length} 门`);
  return `第 ${state.targetSemester} 学期 · 上限 ${state.budget} 学分 · ${planModeLabel()} · ${prefs.join(' · ')}`;
}

function renderCreditStackHTML(cur, bound) {
  if (!bound) return '';
  const total = Math.max(1, Number(cur.total_credits) || 1);
  const earned = Math.max(0, Number(cur.totals.earned) || 0);
  const prog = Math.max(0, Number(cur.totals.in_progress) || 0);
  const rem = Math.max(0, Number(cur.totals.remaining) || 0);
  const pE = +(earned / total * 100).toFixed(1);
  const pP = +(prog / total * 100).toFixed(1);
  const pR = Math.max(0, +(100 - pE - pP).toFixed(1));
  return `<div class="credit-stack-wrap" aria-label="毕业总学分构成条">
    <div class="credit-stack-head">
      <span>毕业总学分构成（${fmt(cur.total_credits)} 学分）</span>
      <div class="credit-legend">
        <span class="leg"><i class="dot-ok"></i>已获 <b>${fmt(earned)}</b> (${Math.round(pE)}%)</span>
        <span class="leg"><i class="dot-prog"></i>在修 <b>${fmt(prog)}</b> (${Math.round(pP)}%)</span>
        <span class="leg"><i class="dot-gap"></i>待补 <b>${fmt(rem)}</b> (${Math.round(pR)}%)</span>
      </div>
    </div>
    <div class="credit-stack-bar">
      ${pE > 0 ? `<div class="seg-ok" style="width:${pE}%" title="已获学分 ${fmt(earned)}"></div>` : ''}
      ${pP > 0 ? `<div class="seg-prog" style="width:${pP}%" title="在修学分 ${fmt(prog)}"></div>` : ''}
      ${pR > 0 ? `<div class="seg-gap" style="width:${pR}%" title="在修全部通过后仍缺 ${fmt(rem)}"></div>` : ''}
    </div>
  </div>`;
}

function renderCategoryChartHTML(cur, bound) {
  const allCats = [...cur.categories].sort((a, b) => bound ? (b.remaining - a.remaining || b.required - a.required) : (b.required - a.required));
  const gapCats = bound ? allCats.filter(c => (Number(c.remaining) || 0) > 0) : allCats;
  const doneCats = bound ? allCats.filter(c => (Number(c.remaining) || 0) <= 0) : [];
  const doneCount = doneCats.length;
  const doneCredits = doneCats.reduce((sum, c) => sum + (Number(c.required) || 0), 0);
  const cats = bound && !state.showDoneVizCats && gapCats.length ? gapCats : allCats;
  const maxReq = Math.max(1, ...cats.map(c => Number(c.required) || 0));
  return `<article class="viz-card card glass-light">
    <div class="viz-head">
      <div>
        <h3>${bound && !state.showDoneVizCats && gapCats.length ? `待补学分类别（${gapCats.length} 项）` : '各类别学分构成'}</h3>
      </div>
      <div class="viz-head-right">
        <div class="viz-legend">
          <span><i class="dot-ok"></i>已获</span>
          <span><i class="dot-prog"></i>在修</span>
          <span><i class="dot-gap"></i>缺口</span>
        </div>
        ${doneCount > 0 ? `<button type="button" class="viz-toggle-btn" id="toggle-viz-done">${state.showDoneVizCats ? '只看缺口' : `已达标 ${doneCount} 项 ▾`}</button>` : ''}
      </div>
    </div>
    <div class="viz-cat-list">
      ${cats.map(c => {
        const req = Math.max(0, Number(c.required) || 0);
        const earned = bound ? Math.min(req, Number(c.earned) || 0) : 0;
        const prog = bound ? Math.min(Math.max(0, req - earned), Number(c.in_progress) || 0) : 0;
        const rem = bound ? Math.max(0, Number(c.remaining) || 0) : req;
        const widthPct = +(req / maxReq * 100).toFixed(1);
        const wE = req ? +(earned / req * 100).toFixed(1) : 0;
        const wP = req ? +(prog / req * 100).toFixed(1) : 0;
        const wR = Math.max(0, +(100 - wE - wP).toFixed(1));
        const clickable = bound && rem > 0;
        const tag = clickable ? `button type="button" class="viz-cat-row clickable" data-try-category="${esc(c.id)}" title="点击去试选「${esc(c.name)}」"` : `div class="viz-cat-row"`;
        const endTag = clickable ? 'button' : 'div';
        return `<${tag}>
          <div class="viz-cat-name" title="${esc(c.name)}">${esc(c.name)}</div>
          <div class="viz-cat-track-wrap">
            <div class="viz-cat-track" style="width:${widthPct}%">
              ${wE > 0 ? `<i class="seg-ok" style="width:${wE}%"></i>` : ''}
              ${wP > 0 ? `<i class="seg-prog" style="width:${wP}%"></i>` : ''}
              ${wR > 0 ? `<i class="${bound ? 'seg-gap' : 'seg-muted'}" style="width:${wR}%"></i>` : ''}
            </div>
          </div>
          <div class="viz-cat-val">
            ${bound
              ? (rem > 0 ? `<span class="gap-num">差 ${fmt(rem)}</span><small>/${fmt(req)}</small>` : `<span class="ok-num">✓ ${fmt(req)}</span>`)
              : `<span>${fmt(req)}</span><small>学分</small>`}
          </div>
        </${endTag}>`;
      }).join('')}
    </div>
    ${bound && !state.showDoneVizCats && doneCount > 0 ? `<div class="viz-done-hint"><span>✓ 其余 ${doneCount} 个官方类别已达标（共 ${fmt(doneCredits)} 学分）</span><small>点击上方缺口条可直接试选</small></div>` : ''}
  </article>`;
}

function renderSemesterChartHTML(cur, bound) {
  const roadmap = Array.isArray(cur.roadmap) && cur.roadmap.length ? cur.roadmap : [];
  if (!roadmap.length) {
    return `<article class="viz-card card glass-light">
      <div class="viz-head"><div><h3>8 学期建议学分负荷</h3></div></div>
      <div class="empty" style="padding:36px 12px"><p>当前培养方案暂无逐学期分布数据。</p></div>
    </article>`;
  }
  const refCredits = Number(state.budget) || 24;
  const maxTotal = Math.max(refCredits, ...roadmap.map(r => Number(r.total_credits) || 0));
  const yMax = Math.ceil(maxTotal / 6) * 6;
  const W = 460, H = 186, padL = 30, padR = 12, padT = 22, padB = 28;
  const chartW = W - padL - padR;
  const chartH = H - padT - padB;
  const colW = chartW / roadmap.length;
  const barW = Math.min(28, colW * 0.56);
  const yTicks = [0, Math.round(yMax / 2), yMax];
  const refY = +(padT + chartH * (1 - refCredits / yMax)).toFixed(1);

  const svgBars = roadmap.map((sem, idx) => {
    const cx = padL + idx * colW + colW / 2;
    const x = +(cx - barW / 2).toFixed(1);
    const total = Number(sem.total_credits) || 0;
    const passed = bound ? (Number(sem.passed_credits) || 0) : 0;
    const inProg = bound ? (Number(sem.in_progress_credits) || 0) : 0;
    const todo = bound ? (Number(sem.todo_credits) || 0) : total;

    const hP = passed / yMax * chartH;
    const hI = inProg / yMax * chartH;
    const hT = todo / yMax * chartH;
    const hAll = total / yMax * chartH;

    const yBase = padT + chartH;
    const yT = yBase - hP - hI - hT;
    const yI = yBase - hP - hI;
    const yP = yBase - hP;
    const isTarget = Number(sem.semester) === Number(state.targetSemester);
    const tip = bound
      ? `第 ${sem.semester} 学期：共 ${fmt(total)} 学分（已获 ${fmt(passed)} · 在修 ${fmt(inProg)} · 待修 ${fmt(todo)}）`
      : `第 ${sem.semester} 学期：方案建议 ${fmt(total)} 学分（${(sem.courses || []).length} 门）`;

    return `<g class="sem-bar-col ${isTarget ? 'is-target' : ''}" role="button" tabindex="0" data-viz-sem="${sem.semester}" aria-label="${esc(tip)}" aria-expanded="false">
      <rect class="sem-hit-area" x="${(cx - colW / 2).toFixed(1)}" y="0" width="${colW.toFixed(1)}" height="${H}" rx="6"/>
      <title>${esc(tip)}</title>
      ${isTarget ? `<rect x="${(cx - colW * 0.44).toFixed(1)}" y="${padT - 8}" width="${(colW * 0.88).toFixed(1)}" height="${chartH + 14}" rx="9" class="sem-target-bg"/>` : ''}
      ${hAll > 0 ? `<rect x="${x}" y="${(yBase - hAll).toFixed(1)}" width="${barW}" height="${hAll.toFixed(1)}" rx="5" class="sem-bar-track"/>` : ''}
      ${hP > 0 ? `<rect x="${x}" y="${yP.toFixed(1)}" width="${barW}" height="${hP.toFixed(1)}" rx="3" class="sem-seg-ok"/>` : ''}
      ${hI > 0 ? `<rect x="${x}" y="${yI.toFixed(1)}" width="${barW}" height="${hI.toFixed(1)}" rx="3" class="sem-seg-prog"/>` : ''}
      ${hT > 0 ? `<rect x="${x}" y="${yT.toFixed(1)}" width="${barW}" height="${hT.toFixed(1)}" rx="3" class="${bound ? 'sem-seg-gap' : 'sem-seg-plan'}"/>` : ''}
      ${total > 0 ? `<text x="${cx.toFixed(1)}" y="${Math.max(11, yBase - hAll - 5).toFixed(1)}" text-anchor="middle" class="sem-val-label">${fmt(total)}</text>` : ''}
      <text x="${cx.toFixed(1)}" y="${H - 8}" text-anchor="middle" class="sem-x-label ${isTarget ? 'active' : ''}">第${sem.semester}</text>
    </g>`;
  }).join('');

  const peakSem = [...roadmap].sort((a, b) => b.total_credits - a.total_credits)[0];
  const targetSemObj = roadmap.find(r => Number(r.semester) === Number(state.targetSemester));

  return `<article class="viz-card card glass-light">
    <div class="viz-head">
      <div><h3>8 学期建议学分负荷</h3></div>
      <button type="button" class="btn ghost small" id="viz-open-roadmap">完整路线图 ${icon('arrow', '', 13)}</button>
    </div>
    <div class="viz-svg-wrap">
      <svg viewBox="0 0 ${W} ${H}" class="sem-chart-svg" role="group" aria-label="学期学分负荷，点柱子查看课程">
        ${yTicks.map(t => {
          const y = +(padT + chartH * (1 - t / yMax)).toFixed(1);
          return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" class="sem-gridline"/><text x="${padL - 6}" y="${y + 3}" text-anchor="end" class="sem-y-label">${t}</text>`;
        }).join('')}
        ${refCredits <= yMax ? `<line x1="${padL}" y1="${refY}" x2="${W - padR}" y2="${refY}" class="sem-refline"/><text x="${W - padR}" y="${refY - 4}" text-anchor="end" class="sem-ref-text">我的排课上限 ${fmt(refCredits)}</text>` : ''}
        ${svgBars}
      </svg>
    </div>
    <div class="viz-sem-detail" hidden></div>
    <div class="viz-foot viz-foot-row">
      <span>当前：<b>第 ${state.targetSemester} 学期</b>${targetSemObj ? `（建议 ${fmt(targetSemObj.total_credits)} 分${bound ? ` · 待修 ${fmt(targetSemObj.todo_credits)} 分` : ''}）` : ''}</span>
      ${peakSem ? `<span>峰值：第 ${peakSem.semester} 学期 ${fmt(peakSem.total_credits)} 分</span>` : ''}
    </div>
  </article>`;
}

function renderDashboardVizHTML(cur, bound) {
  return `<section class="dash-viz-grid" id="dash-viz" aria-label="学分可视化分析">
    ${renderCategoryChartHTML(cur, bound)}
    ${renderSemesterChartHTML(cur, bound)}
  </section>`;
}

const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

function creditArcSegment(startFrac, endFrac, cx = 60, cy = 60, r = 45.5) {
  const s = Math.max(0, Math.min(1, Number(startFrac) || 0));
  const e = Math.max(0, Math.min(1, Number(endFrac) || 0));
  const span = e - s;
  if (span <= 0.002) return '';
  const pt = f => {
    const a = f * 2 * Math.PI;
    return [cx + r * Math.sin(a), cy - r * Math.cos(a)];
  };
  if (span >= 0.999) {
    const [x1, y1] = pt(s);
    const [xm, ym] = pt(s + 0.5);
    return `M ${x1.toFixed(2)} ${y1.toFixed(2)} A ${r} ${r} 0 1 1 ${xm.toFixed(2)} ${ym.toFixed(2)} A ${r} ${r} 0 1 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
  }
  const [x1, y1] = pt(s);
  const [x2, y2] = pt(e);
  return `M ${x1.toFixed(2)} ${y1.toFixed(2)} A ${r} ${r} 0 ${span > 0.5 ? 1 : 0} 1 ${x2.toFixed(2)} ${y2.toFixed(2)}`;
}

function creditArc(fraction) {
  return creditArcSegment(0, fraction, 60, 60, 45.5);
}

function dialArcPoint(fraction, cx = 60, cy = 60, r = 45.5) {
  const a = Math.max(0, Math.min(1, Number(fraction) || 0)) * 2 * Math.PI;
  return { x: +(cx + r * Math.sin(a)).toFixed(2), y: +(cy - r * Math.cos(a)).toFixed(2) };
}

let finishLoginRing;

function playLoginCreditRing(onComplete) {
  const view = $('#view');
  const ring = $('.hero-ring.slim-ring', view || document);
  if (!ring || ring.closest('[hidden]') || reducedMotion.matches || !ring.animate) {
    if (typeof onComplete === 'function') setTimeout(onComplete, 180);
    return;
  }
  for (let ancestor = ring.parentElement; ancestor && ancestor !== app; ancestor = ancestor.parentElement) {
    for (const animation of ancestor.getAnimations()) {
      if (['cardIn', 'riseIn'].includes(animation.animationName)) animation.finish();
    }
  }
  const bounds = ring.getBoundingClientRect();
  if (!bounds.width || bounds.top >= innerHeight || bounds.bottom <= 0) {
    if (typeof onComplete === 'function') setTimeout(onComplete, 180);
    return;
  }
  finishLoginRing?.();

  const size = Math.min(236, innerWidth * .54, innerHeight * .40);
  const scale = bounds.width / size;
  const stage = document.createElement('div');
  stage.className = 'credit-ring-stage';
  stage.setAttribute('aria-hidden', 'true');

  const orbit = document.createElement('div');
  orbit.className = 'credit-stage-orbit';
  orbit.style.setProperty('--intro-ring-size', `${size}px`);

  const ringCopy = ring.cloneNode(true);
  const grad = $('linearGradient', ringCopy);
  const arc = $('.hero-progress-value', ringCopy);
  const doingArc = $('.hero-progress-doing', ringCopy);
  const tip = $('.dial-tip', ringCopy);
  const numEl = $('.ring-num', ringCopy);
  if (grad) grad.id = 'luojia-dial-grad-stage';
  if (arc) arc.setAttribute('stroke', 'url(#luojia-dial-grad-stage)');

  const finalNumText = numEl ? numEl.textContent : '';
  const targetPct = parseFloat(finalNumText);
  if (numEl && Number.isFinite(targetPct)) numEl.textContent = '0';

  const arcLen = arc ? arc.getTotalLength() : 0;
  if (arc) {
    arc.style.strokeDasharray = '100 102';
    arc.style.strokeDashoffset = '100';
    arc.style.opacity = '0';
  }
  if (doingArc) {
    doingArc.style.strokeDasharray = '100 102';
    doingArc.style.strokeDashoffset = '100';
    doingArc.style.opacity = '0';
  }
  if (tip) tip.setAttribute('opacity', '0');

  ringCopy.removeAttribute('role');
  ringCopy.removeAttribute('aria-label');
  ringCopy.classList.add('stage-ring');
  ringCopy.style.setProperty('--intro-ring-size', `${size}px`);
  const numFont = parseFloat(getComputedStyle($('.hero-ring-inner strong', ring)).fontSize);
  const capFont = parseFloat(getComputedStyle($('.hero-ring-inner > span:last-child', ring)).fontSize);
  const unitEl = $('.ring-unit', ring);
  const unitFont = unitEl ? parseFloat(getComputedStyle(unitEl).fontSize) : numFont * 0.46;
  ringCopy.style.setProperty('--intro-number-size', `${numFont / scale}px`);
  ringCopy.style.setProperty('--intro-unit-size', `${unitFont / scale}px`);
  ringCopy.style.setProperty('--intro-caption-size', `${capFont / scale}px`);

  const caption = document.createElement('div');
  caption.className = 'credit-stage-caption';
  caption.innerHTML = `<strong>${esc(state.curriculum?.major || '珈途学业总账')}</strong><span>毕业学分核对</span>`;

  const hub = document.createElement('div');
  hub.className = 'credit-stage-hub';
  hub.append(orbit, ringCopy);
  stage.append(hub, caption);
  document.body.append(stage);

  const center = ringCopy.getBoundingClientRect();
  const deltaX = bounds.left + bounds.width / 2 - center.left - center.width / 2;
  const deltaY = bounds.top + bounds.height / 2 - center.top - center.height / 2;
  ring.classList.add('credit-ring-docking');

  const fillDuration = 760;
  const dockStart = 880;
  const duration = 1420;
  const dockOffset = dockStart / duration;

  const flight = ringCopy.animate([
    { transform: 'scale(.92)', opacity: .2, offset: 0, easing: 'cubic-bezier(.22, 1, .36, 1)' },
    { transform: 'scale(1)', opacity: 1, offset: .14 },
    { transform: 'scale(1)', opacity: 1, offset: dockOffset, easing: 'cubic-bezier(.22, 1, .36, 1)' },
    { transform: `translate(${deltaX}px, ${deltaY}px) scale(${scale})`, opacity: 1, offset: 1 },
  ], { duration, fill: 'both' });

  stage.animate([
    { opacity: 0, offset: 0 },
    { opacity: 1, offset: .10 },
    { opacity: 1, offset: dockOffset, easing: 'ease-out' },
    { opacity: 0, offset: .96 },
    { opacity: 0, offset: 1 },
  ], { duration, fill: 'both' });

  orbit.animate([
    { opacity: 0, transform: 'translate(-50%, -50%) scale(.92)', offset: 0 },
    { opacity: 1, transform: 'translate(-50%, -50%) scale(1)', offset: .16 },
    { opacity: 1, transform: 'translate(-50%, -50%) scale(1)', offset: dockOffset * 0.92 },
    { opacity: 0, transform: 'translate(-50%, -50%) scale(.88)', offset: dockOffset },
  ], { duration, fill: 'both' });

  caption.animate([
    { opacity: 0, transform: 'translateY(6px)', offset: 0 },
    { opacity: 1, transform: 'translateY(0)', offset: .18 },
    { opacity: 1, transform: 'translateY(0)', offset: dockOffset * 0.88 },
    { opacity: 0, transform: 'translateY(-4px)', offset: dockOffset },
  ], { duration, fill: 'both' });

  const easeOutQuart = t => 1 - Math.pow(1 - t, 4);
  let frame = 0;
  let haloDone = false;

  const updateFill = () => {
    const elapsed = Number(flight.currentTime || 0);
    const t = Math.max(0, Math.min(1, elapsed / fillDuration));
    const progress = easeOutQuart(t);

    if (arc) {
      arc.style.strokeDashoffset = String(100 * (1 - progress));
      arc.style.opacity = t > 0 ? '1' : '0';
      if (tip && arcLen > 0) {
        const pt = arc.getPointAtLength(arcLen * progress);
        tip.setAttribute('transform', `translate(${pt.x.toFixed(2)} ${pt.y.toFixed(2)})`);
        tip.setAttribute('opacity', String(Math.min(1, t * 6)));
        if (t >= 1 && !haloDone) {
          haloDone = true;
          $('.dial-tip-halo', tip)?.animate([
            { transform: 'scale(.7)', opacity: .85 },
            { transform: 'scale(1.8)', opacity: 0 },
          ], { duration: 280, easing: 'ease-out', fill: 'forwards' });
        }
      }
    }
    if (doingArc) {
      const t2 = Math.max(0, Math.min(1, (elapsed - 180) / (fillDuration - 180)));
      doingArc.style.strokeDashoffset = String(100 * (1 - easeOutQuart(t2)));
      doingArc.style.opacity = t2 > 0 ? '0.84' : '0';
    }
    if (numEl && Number.isFinite(targetPct)) {
      const label = t >= 1 ? finalNumText : String(Math.round(targetPct * progress));
      if (numEl.textContent !== label) numEl.textContent = label;
    }
    if (t < 1) frame = requestAnimationFrame(updateFill);
  };
  frame = requestAnimationFrame(updateFill);

  const stop = new AbortController();
  let interrupted = false;
  let completed = false;
  finishLoginRing = () => {
    if (completed) return;
    completed = true;
    stop.abort();
    cancelAnimationFrame(frame);
    ring.classList.remove('credit-ring-docking');
    stage.remove();
    finishLoginRing = null;
    if (!interrupted && typeof onComplete === 'function') {
      setTimeout(onComplete, 260);
    }
  };
  const interruptRing = () => {
    interrupted = true;
    finishLoginRing?.();
  };
  const initialWidth = innerWidth;
  window.addEventListener('resize', () => {
    if (innerWidth !== initialWidth) finishLoginRing?.();
  }, { signal: stop.signal });
  for (const eventName of ['pointerdown', 'wheel', 'touchmove', 'keydown']) {
    window.addEventListener(eventName, interruptRing, { capture: true, passive: true, signal: stop.signal });
  }
  flight.finished.then(finishLoginRing, finishLoginRing);
}

function positionDashboardTab() {
  const tabs = $('.dash-tabs');
  const active = tabs && $('.dash-tab.active', tabs);
  const indicator = tabs && $('.dash-tab-indicator', tabs);
  if (!active?.offsetWidth || !indicator) return;
  indicator.style.width = `${active.offsetWidth}px`;
  indicator.style.height = `${active.offsetHeight}px`;
  indicator.style.transform = `translate(${active.offsetLeft}px, ${active.offsetTop}px)`;
  tabs.classList.add('has-indicator');
}
window.addEventListener('resize', positionDashboardTab);
reducedMotion.addEventListener('change', event => {
  if (event.matches) finishLoginRing?.();
});

function switchDashTab(tab) {
  finishLoginRing?.();
  state.dashTab = ['overview', 'planner', 'check'].includes(tab) ? tab : 'overview';
  $$('[data-dash-tab]').forEach(btn => {
    const active = btn.dataset.dashTab === state.dashTab;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-selected', String(active));
    btn.tabIndex = active ? 0 : -1;
  });
  $$('[data-dash-panel]').forEach(panel => {
    panel.hidden = panel.dataset.dashPanel !== state.dashTab;
  });
  positionDashboardTab();

}

function planAdvSummaryText() {
  const parts = [planModeLabel()];
  if (state.excludeEarly) parts.push('排除早八');
  if (state.excludeEvening) parts.push('排除晚课');
  if (state.excludedDays.length) parts.push('屏蔽' + state.excludedDays.join('、'));
  if (Object.keys(state.planDaySlots || {}).length) parts.push('含分日时段限制');
  if (state.lockedCourseIds.length) parts.push(`锁定${state.lockedCourseIds.length}门`);
  if (state.excludedCourseIds.length) parts.push(`剔除${state.excludedCourseIds.length}门`);
  return parts.join(' · ');
}

function renderCategoryCardHTML(c, bound) {
  const used = bound ? c.earned + c.in_progress : 0;
  const r = pct(used, c.required);
  return `<article class="cat-card glass-light ${bound ? c.state : 'neutral'}">
    <div class="cat-top"><span class="cat-group">${esc(c.group || '官方类别')}</span><span class="badge ${!bound ? 'gray' : c.state === 'done' ? 'green' : c.state === 'in_progress' ? 'blue' : 'warn'}">${!bound ? '方案要求' : c.state === 'done' ? '已满足' : c.state === 'in_progress' ? '在修中' : '有缺口'}</span></div>
    <h4>${esc(c.name)}</h4>
    <div class="cat-nums"><b>${fmt(c.required)}</b><span>要求学分</span></div>
    <div class="cat-bar"><i style="width:${r}%"></i></div>
    <div class="cat-foot"><span>${bound ? `已获 ${fmt(c.earned)} · 在修 ${fmt(c.in_progress)}` : '未绑定成绩单'}</span><b class="${bound && c.remaining > 0 ? 'gap-num' : 'ok-num'}">${bound ? (c.remaining > 0 ? '缺 ' + fmt(c.remaining) : '已满足') : '—'}</b></div>
    <div class="cat-sub">${c.course_count || 0} 门课程记录${bound && c.remaining > 0 ? `<button type="button" class="cat-try" data-try-category="${esc(c.id)}">试选这类 →</button>` : ''}</div>
  </article>`;
}

function renderDashboard() {
  const cur = state.curriculum;
  const totals = cur.totals;
  const own = cur.id === (state.user.curriculum_id || 'sim-imis-2024');
  const bound = cur.bound !== false;
  if (!bound && state.planMode === 'gap') state.planMode = 'curriculum';
  const earnedFraction = bound && cur.total_credits
    ? Math.max(0, Math.min(1, totals.earned / cur.total_credits)) : 0;
  const doingFraction = bound && cur.total_credits
    ? Math.max(0, Math.min(1 - earnedFraction, totals.in_progress / cur.total_credits)) : 0;
  const earnedPath = creditArcSegment(0, earnedFraction);
  const doingPath = doingFraction > 0
    ? creditArcSegment(earnedFraction, Math.min(0.996, earnedFraction + doingFraction), 60, 60, 39.5)
    : '';
  const tipPt = dialArcPoint(earnedFraction);
  const ratio = fmt(earnedFraction * 100);
  const showNum = value => bound ? fmt(value) : '—';
  const gaps = bound ? gapCategories(cur) : [];
  const priorityCats = bound ? cur.categories.filter(c => c.state !== 'done') : cur.categories;
  const doneCats = bound ? cur.categories.filter(c => c.state === 'done') : [];
  const offSec = teachingSectionsFor(cur.id);
  const scheduleSource = plannerScheduleSource(offSec);
  const canQuickOfficial = cur.id.startsWith('sim-');
  const activeTab = ['overview', 'planner', 'check'].includes(state.dashTab) ? state.dashTab : 'overview';
  const hasAdvPinned = Boolean(state.lockedCourseIds.length || state.excludedCourseIds.length || (teachingRowsFor().rows && !offSec));
  const formulaTip = bound
    ? `${fmt(totals.remaining)} = ${fmt(cur.total_credits)} − ${fmt(totals.earned)} − ${fmt(totals.in_progress)}（假设在修 ${fmt(totals.in_progress)} 学分全部通过）`
    : '';
  const view = $('#view');
  view.innerHTML = `
  <div class="dashboard-toolbar">
    <div class="toolbar-left">
      <details class="dashboard-program">
        <summary>
          <span class="program-desktop"><strong>${esc(cur.major)}</strong><span class="program-year-tag">${cur.year} 级 · ${esc(cur.college)}</span><span class="program-switch-pill">切换专业 ▾</span></span>
          <span class="program-mobile"><strong>${esc(cur.major)}</strong><span class="program-switch-pill">切换 ▾</span></span>
        </summary>
        <div class="plan-bar glass-light">${selectorHTML()}</div>
      </details>
      ${!own ? `<button type="button" class="btn small ${cur.simulated ? 'ghost' : 'ai'} sim-toggle-btn" id="toggle-sim-major">${icon('spark', '', 14)}${cur.simulated ? '退出模拟成绩' : '一键体验模拟成绩'}</button>` : ''}
      ${cur.simulated ? '<span class="badge blue">模拟体验</span>' : ''}
    </div>
    <div class="dash-tabs" role="tablist" aria-label="工作台视图切换">
      <span class="dash-tab-indicator" aria-hidden="true"></span>
      <button type="button" class="dash-tab ${activeTab === 'overview' ? 'active' : ''}" data-dash-tab="overview" role="tab" tabindex="${activeTab === 'overview' ? '0' : '-1'}" aria-selected="${activeTab === 'overview'}">毕业总账</button>
      <button type="button" class="dash-tab ${activeTab === 'planner' ? 'active' : ''}" data-dash-tab="planner" role="tab" tabindex="${activeTab === 'planner' ? '0' : '-1'}" aria-selected="${activeTab === 'planner'}">智能排课${offSec ? '<span class="dash-tab-dot" title="已接入真实教务课表"></span>' : ''}</button>
      <button type="button" class="dash-tab ${activeTab === 'check' ? 'active' : ''}" data-dash-tab="check" role="tab" tabindex="${activeTab === 'check' ? '0' : '-1'}" aria-selected="${activeTab === 'check'}">单课试选</button>
    </div>
  </div>

  <div class="dash-panel" data-dash-panel="overview" ${activeTab === 'overview' ? '' : 'hidden'}>
    <section class="dash-hero slim-hero dossier glass" aria-label="学分概览">
      <div class="slim-hero-main">
        <div class="slim-hero-top">
          <div class="credit-ring-stack">
          <div class="hero-ring slim-ring" role="img" aria-label="${bound ? `已获 ${fmt(totals.earned)} 学分，在修 ${fmt(totals.in_progress)} 学分，占要求 ${fmt(cur.total_credits)} 学分的 ${ratio}%` : '未绑定成绩单'}">
            <svg class="hero-progress-arc" viewBox="0 0 120 120" aria-hidden="true">
              <defs>
                <linearGradient id="luojia-dial-grad" x1="12%" y1="8%" x2="88%" y2="92%">
                  <stop offset="0%" stop-color="var(--dial-grad-a)"/>
                  <stop offset="58%" stop-color="var(--dial-grad-b)"/>
                  <stop offset="100%" stop-color="var(--dial-grad-c)"/>
                </linearGradient>
              </defs>
              <circle class="dial-outer-rim" cx="60" cy="60" r="56.5"/>
              <circle class="dial-ticks" cx="60" cy="60" r="52.5"/>
              <circle class="dial-inner-plate" cx="60" cy="60" r="34.5"/>
              <circle class="hero-progress-track" cx="60" cy="60" r="45.5"/>
              ${doingPath ? `<path class="hero-progress-doing" d="${doingPath}" pathLength="100"/>` : ''}
              ${earnedPath ? `<path class="hero-progress-value" d="${earnedPath}" stroke="url(#luojia-dial-grad)" pathLength="100"/>` : ''}
              ${earnedPath ? `<g class="dial-tip" transform="translate(${tipPt.x} ${tipPt.y})"><circle class="dial-tip-halo" r="5.5"/><circle class="dial-tip-core" r="2.2"/></g>` : ''}
            </svg>
            <span class="hero-ring-inner"><strong><span class="ring-num">${bound ? ratio : '—'}</span>${bound ? '<sup class="ring-unit">%</sup>' : ''}</strong><span>${bound ? '已获占比' : '方案结构'}</span></span>
          </div>
          ${bound ? `<div class="credit-ring-legend"><span>已获 ${ratio}%</span><span>在修 ${fmt(totals.in_progress)} 学分</span></div>` : ''}
          </div>
          <div class="slim-kpis">
            <div class="slim-kpi-row">
              <div class="slim-kpi ok"><span>已获学分</span><strong>${showNum(totals.earned)}</strong></div>
              <div class="slim-kpi prog"><span>在修学分</span><strong>${showNum(totals.in_progress)}</strong></div>
              <div class="slim-kpi accent" title="${esc(formulaTip)}"><span>在修通过后还差</span><strong>${showNum(totals.remaining)}</strong></div>
            </div>
            <p class="slim-hero-meta">${bound ? `已获 ${fmt(totals.earned)} / 要求 ${fmt(cur.total_credits)} 学分 · ${gaps.length ? `还差 ${gaps.length} 类` : '各类已达标'}${cur.simulated ? ' · 模拟成绩体验' : ''}` : `共要求 ${fmt(cur.total_credits)} 学分 · ${cur.categories.length} 个官方分类 · 点击上方“一键体验模拟成绩”可试算个人缺口`}</p>
          </div>
        </div>
        <div class="slim-hero-actions">
          <button type="button" class="btn small ai" data-jump="#plan-card">${icon('calendar')}去排第 ${state.targetSemester} 学期课表</button>
          <a class="btn ghost small pdf-link" href="/api/source/pdf/${encodeURIComponent(cur.source.pdf)}" target="_blank" rel="noopener">${icon('file')}培养方案 PDF</a>
          <button type="button" class="btn ghost small" id="hero-go-grades">${icon('chart', '', 14)}维护成绩单</button>
        </div>
      </div>
      <div class="slim-hero-gaps">
        ${bound && gaps.length
          ? `<div class="slim-gap-head"><span>优先补这 ${gaps.length} 类学分</span><small>点击直接试选</small></div>
             <div class="hero-gap-list compact">${gaps.slice(0, 4).map(g => `<button type="button" data-try-category="${esc(g.id)}">
               <span>${esc(g.name)}</span><b>差 ${fmt(g.remaining)} 学分</b>${icon('arrow', '', 12)}</button>`).join('')}</div>`
          : bound
            ? `<div class="slim-gap-done">${icon('shield', '', 18)}<div><strong>各类别学分已全部达标</strong><small>可切换「智能排课」或「单课试选」进一步核对</small></div></div>`
            : `<div class="slim-gap-head"><span>培养方案学分结构</span><small>${cur.categories.length} 类</small></div>
               <div class="hero-gap-list compact">${cur.categories.slice(0, 4).map(c => `<div class="slim-struct-row"><span>${esc(c.name)}</span><b>${fmt(c.required)} 学分</b></div>`).join('')}</div>`}
      </div>
    </section>

    <details class="dashboard-viz-fold" ${!matchMedia('(max-width: 720px)').matches ? 'open' : ''}>
      <summary>查看学分构成与学期负荷</summary>
      <div id="dash-viz-host">${renderDashboardVizHTML(cur, bound)}</div>
    </details>

    <details class="workspace-credit-details glass-light">
      <summary>${icon('list')}展开全部官方学分分类与逐类明细表（${cur.categories.length} 类 · ${cur.total_credits} 学分）</summary>
      <section class="section cat-section" id="cat-section" style="margin-top:14px">
        <div class="section-head">
          <div><h2>${bound && doneCats.length ? `优先关注类别（${priorityCats.length} 项） · 共 ${cur.categories.length} 个官方分类` : `${cur.categories.length} 个官方学分分类`}</h2>
            <p>名称与要求学分严格采用官方表头；点“试选这类”可直接跳到单课试选。</p></div>
        </div>
        <div class="cat-grid ${bound ? 'cat-priority' : ''}">
          ${(priorityCats.length ? priorityCats : cur.categories).map(c => renderCategoryCardHTML(c, bound)).join('')}
        </div>
        ${bound && doneCats.length ? `
        <div class="cat-done-strip">
          <div class="cat-done-head">
            <span class="cat-done-label">${icon('shield', '', 14)}已达标类别（${doneCats.length} 项）</span>
            <div class="cat-done-pills">
              ${doneCats.map(c => `<span class="done-pill">✓ ${esc(c.name)} <b>${fmt(c.earned)}/${fmt(c.required)}</b></span>`).join('')}
            </div>
            <button type="button" class="btn ghost small" id="toggle-done-cats" aria-expanded="${state.showDoneCategories}">${state.showDoneCategories ? '收起详情' : `展开详情 (${doneCats.length})`}</button>
          </div>
          <div class="cat-grid cat-done-grid" id="cat-done-grid" ${state.showDoneCategories ? '' : 'hidden'}>
            ${doneCats.map(c => renderCategoryCardHTML(c, bound)).join('')}
          </div>
        </div>` : ''}
      </section>
      <div class="table-wrap ledger-wrap" style="margin-top:14px">
        <table class="data ledger-table">
          <thead><tr><th>官方课程类别</th><th class="num">要求</th><th class="num">已获</th><th class="num">在修</th><th class="num">缺口</th><th>进度</th><th>官方备注</th></tr></thead>
          <tbody>${cur.categories.map(c => {
            const used = bound ? c.earned + c.in_progress : 0;
            const r = pct(used, c.required);
            const cls = !bound ? 'gap' : c.state === 'done' ? 'ok' : c.state === 'in_progress' ? 'doing' : 'gap';
            return `<tr>
              <td><div class="course-name">${esc(c.name)}</div><div class="sub">${esc(c.group || '')} · ${c.course_count || 0} 门</div></td>
              <td class="num">${fmt(c.required)}</td>
              <td class="num">${showNum(c.earned)}</td>
              <td class="num">${showNum(c.in_progress)}</td>
              <td class="num ${bound && c.remaining > 0 ? 'gap-num' : ''}">${showNum(c.remaining)}</td>
              <td><div class="mini-bar ${cls}"><i style="width:${r}%"></i><span>${bound ? r + '%' : '—'}</span></div></td>
              <td class="sub">${esc(c.note || '—')}</td>
            </tr>`;
          }).join('')}</tbody>
        </table>
      </div>
    </details>

    <div class="source-note glass-light">
      <span>${icon('file')} 来源：<a href="${esc(cur.source.url)}" target="_blank" rel="noopener">${esc(cur.source.title)}</a> · ${esc(cur.source.pages)}</span>
      <a class="pdf-link" href="/api/source/pdf/${encodeURIComponent(cur.source.pdf)}" target="_blank" rel="noopener">打开官方 PDF</a>
    </div>
  </div>

  <div class="dash-panel" data-dash-panel="planner" ${activeTab === 'planner' ? '' : 'hidden'}>
    <section class="plan-card card glass-light" id="plan-card">
      <div class="plan-controls">
        <div class="card-head">
          <div><h3>${bound ? `第 ${state.targetSemester} 学期智能排课` : '预览学期课程'}</h3>
            <p>${offSec ? `已接入 ${esc(offSec.source_label)}（真实教师、教室与多段周次）` : '选好学期与学分上限即可一键排课；也可随时载入教务 .xls 真课表'}</p></div>
          <span class="badge ${offSec ? 'green' : 'blue'}">${offSec ? '真课表已就绪' : '模拟试算'}</span>
        </div>
        <div class="official-timetable-box compact" id="official-timetable-box">
          <div class="ot-row">
            <div class="ot-head-title">${icon('calendar', '', 15)}<span>教务课表</span></div>
            <div class="ot-actions">
              ${canQuickOfficial ? `<button type="button" class="btn small ai" id="load-official-xls">${icon('spark', '', 14)}载入信管教务总表</button>` : ''}
              <button type="button" class="btn ghost small" id="upload-official-xls">${icon('download', '', 14)}上传教务表</button>
              ${offSec ? '<button type="button" class="btn ghost small" id="clear-official-xls">切回模拟</button>' : ''}
              <input type="file" id="official-xls-file" accept=".xls,.xlsx,.csv,.tsv" hidden>
            </div>
          </div>
          <div id="ot-status-wrap">${officialTimetableStatusHTML(offSec)}</div>
        </div>
        <div class="plan-primary-bar">
          <label class="plan-field">目标学期
            <select id="plan-semester">${[1, 2, 3, 4, 5, 6, 7, 8].map(x => `<option value="${x}" ${x === state.targetSemester ? 'selected' : ''}>第 ${x} 学期</option>`).join('')}</select>
          </label>
          <label class="plan-field">学分上限
            <input id="plan-budget" type="number" min="6" max="30" step="1" value="${state.budget}">
          </label>
          <div class="plan-launch">
            <span id="plan-source-label">${esc(scheduleSource.label)}</span>
            <button class="btn ai plan-go-btn" id="plan-generate">${icon('target')}${scheduleSource.button}</button>
          </div>
        </div>
        <details class="plan-advanced" open>
          <summary>
            <span class="plan-adv-title">排课策略、时间偏好与一句话设条件</span>
            <span class="plan-adv-summary" id="plan-adv-summary">${esc(planAdvSummaryText())}</span>
          </summary>
          <div class="plan-advanced-body">
            <div class="plan-config" style="margin-top:0">
              <div class="plan-field plan-field-wide">策略
                <div class="seg" id="mode-seg" role="group" aria-label="排课策略">
                  ${Object.entries(state.meta.modes).filter(([k]) => bound || k !== 'gap').map(([k, v]) => `<button type="button" class="${state.planMode === k ? 'active' : ''}" data-mode="${esc(k)}" aria-pressed="${state.planMode === k}">${esc(v)}</button>`).join('')}
                </div>
              </div>
              <label class="plan-switch"><input type="checkbox" id="plan-exclude-early" ${state.excludeEarly ? 'checked' : ''}> 排除第 1 节（08:00 开始）</label>
            </div>
            <div class="plan-extra">
              <label class="plan-switch compact"><input type="checkbox" id="plan-exclude-evening" ${state.excludeEvening ? 'checked' : ''}> 排除晚课（第 11–14 节）</label>
              <div class="plan-day-group" role="group" aria-label="屏蔽上课日">
                <span class="plan-day-label">屏蔽星期</span>
                ${['周一', '周二', '周三', '周四', '周五', '周六', '周日'].map(d => `<button type="button" class="day-chip ${state.excludedDays.includes(d) ? 'active' : ''}" data-exclude-day="${d}" aria-pressed="${state.excludedDays.includes(d)}">${d}</button>`).join('')}
              </div>
              <div class="plan-pin-bar" id="plan-pin-bar"></div>
            </div>
            <div class="planner-assist">
              <label for="plan-language">用一句话设置时间</label>
              <div class="planner-assist-row"><input id="plan-language" maxlength="280" placeholder="周三下午留空，尽量别早八">
              <button type="button" class="btn ghost small" id="plan-interpret">识别条件</button></div>
              <div id="plan-interpreted" role="status"></div>
            </div>
            <details class="ot-tsv-fold" ${teachingRowsFor().rows && !offSec ? 'open' : ''}>
              <summary>高阶：手动粘贴或导入制表符教学班（TSV）</summary>
              <p style="margin:6px 0 4px">从表格复制以下列，列之间用制表符隔开：课程名 · 教学班 · 星期 · 节次 · 周次 · 教室（选填）。</p>
              <textarea id="plan-teaching-rows" rows="4" maxlength="24000" placeholder="课程名&#9;01 班&#9;周二&#9;2–5&#9;6–17&#9;教室">${esc(teachingRowsFor().rows)}</textarea>
              <div class="teaching-actions">
                <button type="button" class="btn ghost small" id="teaching-template">下载模板</button>
                <button type="button" class="btn ghost small" id="teaching-file-button">打开 TSV</button>
                ${own && cur.id === 'sim-imis-2024' ? '<button type="button" class="btn ghost small" id="teaching-example">填入示例</button>' : ''}
                <button type="button" class="btn ghost small" id="teaching-verify">预览导入内容</button>
                <input type="file" id="teaching-file" accept=".tsv,.txt,text/plain,text/tab-separated-values" hidden>
              </div>
              <p id="teaching-import-status" role="status"></p>
            </details>
          </div>
        </details>
      </div>
      <div class="plan-body" id="plan-result">
        <div class="empty plan-empty">${icon('calendar')}<p>确认学期与上限后，点击“${esc(scheduleSource.button)}”即可查看周课表。</p></div>
      </div>
    </section>
  </div>

  <div class="dash-panel" data-dash-panel="check" ${activeTab === 'check' ? '' : 'hidden'}>
    ${bound
      ? renderCourseCheck(cur)
      : `<div class="card glass-light" style="padding:28px;text-align:center">
           <p style="color:var(--p-muted);margin-bottom:12px">当前为培养方案结构对照模式，开启模拟成绩体验即可按真实学分口径进行单课试选与核对。</p>
           <button type="button" class="btn small ai" id="check-enable-sim">${icon('spark', '', 14)}一键体验本专业模拟成绩</button>
         </div>`}
  </div>`;

  bindSelectors();
  bindPlanControls();
  if (bound) bindCourseCheck();
  $('#toggle-sim-major')?.addEventListener('click', () => loadStudentCurriculum(cur.id, !cur.simulated));
  $('#check-enable-sim')?.addEventListener('click', () => loadStudentCurriculum(cur.id, true));
  $('#hero-go-grades')?.addEventListener('click', () => navigate('grades', 'student'));
  const tabs = $$('[data-dash-tab]', view);
  tabs.forEach(btn => btn.addEventListener('click', () => switchDashTab(btn.dataset.dashTab)));
  $('.dash-tabs', view)?.addEventListener('keydown', event => {
    const index = tabs.indexOf(event.target);
    const next = { ArrowRight: (index + 1) % tabs.length, ArrowLeft: (index + tabs.length - 1) % tabs.length,
      Home: 0, End: tabs.length - 1 }[event.key];
    if (index < 0 || next === undefined) return;
    event.preventDefault();
    switchDashTab(tabs[next].dataset.dashTab);
    tabs[next].focus({ preventScroll: true });
  });
  if (state.plan) renderPlanResult(state.plan);
  $$('[data-jump]', view).forEach(btn => btn.addEventListener('click', () => {
    if (btn.dataset.jump === '#plan-card') {
      switchDashTab('planner');
      setTimeout(() => $('#plan-generate')?.focus({ preventScroll: true }), 80);
    } else if (btn.dataset.jump === '#course-check') {
      switchDashTab('check');
      setTimeout(() => $('#check-primary-course')?.focus({ preventScroll: true }), 80);
    } else {
      $(btn.dataset.jump)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }));
  $$('[data-open-ai]', view).forEach(btn => btn.addEventListener('click', () => openAI()));
  const bindCategoryTry = root => {
    $$('[data-try-category]', root).forEach(button => button.addEventListener('click', () => {
      switchDashTab('check');
      const category = $('#check-category');
      if (!category) return;
      category.value = button.dataset.tryCategory;
      category.dispatchEvent(new Event('change', { bubbles: true }));
      setTimeout(() => $('#check-primary-course')?.focus({ preventScroll: true }), 80);
    }));
  };
  const chartHost = $('#dash-viz-host');
  let displayedChartBudget = state.budget;
  let displayedChartSemester = state.targetSemester;
  const bindVizEvents = () => {
    const host = $('#dash-viz-host');
    if (!host) return;
    $('#viz-open-roadmap', host)?.addEventListener('click', () => {
      navigate('curriculum', 'student');
      setTimeout(() => $('#roadmap-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 180);
    });
    $('#toggle-viz-done', host)?.addEventListener('click', () => {
      state.showDoneVizCats = !state.showDoneVizCats;
      host.innerHTML = renderDashboardVizHTML(cur, bound);
      bindVizEvents();
      bindCategoryTry(host);
    });
    const chart = $('.sem-chart-svg', host);
    const selectSemester = event => {
      const bar = event.target.closest('[data-viz-sem]');
      if (!bar || (event.type === 'keydown' && !['Enter', ' '].includes(event.key))) return;
      event.preventDefault();
      const sem = cur.roadmap.find(r => Number(r.semester) === Number(bar.dataset.vizSem));
      if (!sem) return;
      const detail = $('.viz-sem-detail', host);
      const isOpen = bar.getAttribute('aria-expanded') === 'true';
      $$('[data-viz-sem]', chart).forEach(item => item.setAttribute('aria-expanded', 'false'));
      bar.setAttribute('aria-expanded', String(!isOpen));
      detail.hidden = isOpen;
      if (isOpen) return;
      detail.innerHTML = `<strong>第 ${sem.semester} 学期 · 建议 ${fmt(sem.total_credits)} 学分</strong>
        ${sem.courses.length ? `<ul>${sem.courses.map(c => `<li><span>${esc(c.name)}</span><span>${fmt(c.credits)} 学分</span></li>`).join('')}</ul>` : '<p>暂无计划内固定课。</p>'}`;
      if (!reducedMotion.matches) {
        detail.getAnimations().forEach(animation => animation.cancel());
        detail.animate([{ opacity: .5, transform: 'translateY(-5px)' }, { opacity: 1, transform: 'none' }],
          { duration: 190, easing: 'ease-out' });
      }
    };
    chart?.addEventListener('click', selectSemester);
    chart?.addEventListener('keydown', selectSemester);
  };
  bindVizEvents();
  bindCategoryTry(view);
  chartHost?.addEventListener('planner-parameters-change', () => {
    if (displayedChartBudget === state.budget && displayedChartSemester === state.targetSemester) return;
    displayedChartBudget = state.budget;
    displayedChartSemester = state.targetSemester;
    chartHost.innerHTML = renderDashboardVizHTML(cur, bound);
    bindVizEvents();
    bindCategoryTry(chartHost);
  });
  positionDashboardTab();
  const toggleDone = $('#toggle-done-cats');
  toggleDone?.addEventListener('click', () => {
    state.showDoneCategories = !state.showDoneCategories;
    const grid = $('#cat-done-grid');
    if (grid) grid.hidden = !state.showDoneCategories;
    toggleDone.setAttribute('aria-expanded', String(state.showDoneCategories));
    toggleDone.textContent = state.showDoneCategories ? '收起详情' : `展开详情 (${doneCats.length})`;
  });
}

function renderPlanPins() {
  const bar = $('#plan-pin-bar');
  if (!bar) return;
  const names = new Map(state.curriculum.courses.map(course => [course.id, course.name]));
  bar.innerHTML = state.lockedCourseIds.map(id =>
    `<span class="pin-chip lock">锁定：${esc(names.get(id) || id)}<button type="button" data-unpin-lock="${esc(id)}" aria-label="取消锁定">×</button></span>`
  ).concat(state.excludedCourseIds.map(id =>
    `<span class="pin-chip skip">剔除：${esc(names.get(id) || id)}<button type="button" data-unpin-skip="${esc(id)}" aria-label="恢复课程">×</button></span>`
  )).join('');
}

function addCourseToPlanner(id) {
  state.addedCourseIds = [...new Set([...state.addedCourseIds, id])];
  state.lockedCourseIds = [...new Set([...state.lockedCourseIds, id])];
  state.excludedCourseIds = state.excludedCourseIds.filter(course => course !== id);
  renderPlanPins();
}

function withCourseLock(plan, id, locked) {
  const ids = (plan.locked_course_ids || []).filter(course => course !== id);
  if (locked) ids.push(id);
  return { ...plan, locked_course_ids: ids,
    sessions: plan.sessions.map(session => session.course_id === id ? { ...session, locked } : session) };
}

function officialTimetableStatusHTML(offSec) {
  if (!offSec) return '';
  const s = offSec.summary || {};
  const weeks = Array.isArray(s.weeks) && s.weeks.length ? `第 ${s.weeks[0]}–${s.weeks.at(-1)} 周` : '教学周已解析';
  const sem = Number(state.targetSemester);
  const secIds = new Set(Object.keys(offSec.sections || {}));
  const semMatched = (state.curriculum?.courses || []).filter(c =>
    secIds.has(c.id) && (c.semesters || []).includes(sem) && !isPracticeCourse(c)
  ).length;
  const label = offSec.source_label || '';
  const isSpring = /第\s*2\s*学期|春季|[-_]2\b/.test(label);
  const isAutumn = /第\s*1\s*学期|秋季|[-_]1\b/.test(label);
  let termWarn = '';
  if (isSpring && sem % 2 === 1) {
    termWarn = `<div class="ot-term-warn" style="margin-top:6px;font-size:12px;color:#eab308">当前载入的是春季（第 2 学期）课表，仅匹配偶数学期开课；查看第 ${sem} 学期建议切回模拟试算或上传对应学期教务课表。</div>`;
  } else if (isAutumn && sem % 2 === 0) {
    termWarn = `<div class="ot-term-warn" style="margin-top:6px;font-size:12px;color:#eab308">当前载入的是秋季（第 1 学期）课表，仅匹配奇数学期开课；查看第 ${sem} 学期建议切回模拟试算或上传对应学期教务课表。</div>`;
  }
  return `<div class="ot-status is-active">
    <span><strong>${esc(label)}</strong> · 第 ${sem} 学期可排 ${semMatched} 门（全表共匹配 ${s.matched_courses || 0} 门 / ${s.matched_sections || 0} 个教学班 / ${s.teachers || 0} 位教师，${weeks}）</span>
    ${termWarn}
  </div>`;
}

function planIsStale(plan) {
  if (!plan || !state.curriculum || plan.curriculum_id !== state.curriculum.id) return false;
  if (Number(plan.target_semester) !== Number(state.targetSemester)) return true;
  if (Number(plan.budget) !== Number(state.budget)) return true;
  if (plan.mode !== state.planMode) return true;
  const curExcl = JSON.stringify([...new Set(planExcludedSlots())].sort((a, b) => a - b));
  const oldExcl = JSON.stringify([...(plan.excluded_slots || [])].sort((a, b) => a - b));
  if (curExcl !== oldExcl) return true;
  const curDays = JSON.stringify([...(state.excludedDays || [])].sort());
  const oldDays = JSON.stringify([...(plan.excluded_days || [])].sort());
  if (curDays !== oldDays) return true;
  return false;
}

function refreshStaleBanner() {
  const resultBox = $('#plan-result');
  if (!resultBox || !state.plan) return;
  const existing = $('#plan-stale-banner', resultBox);
  if (planIsStale(state.plan)) {
    const html = `<div class="plan-stale-banner" id="plan-stale-banner">
      <span>当前显示第 ${state.plan.target_semester} 学期旧方案，排课条件已变（新设置：第 ${state.targetSemester} 学期 · 上限 ${state.budget} · ${esc(planModeLabel())}）。</span>
      <button type="button" class="btn small ai" id="stale-regen-btn">立即按新条件重排</button>
    </div>`;
    if (existing) existing.outerHTML = html;
    else resultBox.insertAdjacentHTML('afterbegin', html);
    $('#stale-regen-btn', resultBox)?.addEventListener('click', () => generatePlan(false));
  } else if (existing) {
    existing.remove();
  }
}

function plannerScheduleSource(offSec = state.officialSections) {
  if (offSec || teachingRowsFor().rows.trim()) {
    return { label: offSec?.source_label || '手动录入的教学班', button: '按教学班生成课表' };
  }
  return { label: '模拟时段', button: '生成模拟课表' };
}

function updatePlanGate() {
    const gate = $('#plan-gate');
    if (gate) gate.innerHTML = `${icon('info')}<span>将按：<b>${esc(planSummaryLine())}</b> 生成，并直接打开周课表。</span>`;
    const advSum = $('#plan-adv-summary');
    if (advSum) advSum.textContent = planAdvSummaryText();
    const cardHeadTitle = $('#plan-card .card-head h3');
    const bound = state.curriculum && state.curriculum.bound !== false;
    if (cardHeadTitle && bound) cardHeadTitle.textContent = `第 ${state.targetSemester} 学期智能排课`;
    const scheduleSource = plannerScheduleSource();
    const go = $('#plan-generate');
    if (go) go.innerHTML = `${icon('target')}${scheduleSource.button}`;
    const source = $('#plan-source-label');
    if (source) source.textContent = scheduleSource.label;
    const emptyNote = $('#plan-result .plan-empty p');
    if (emptyNote) emptyNote.textContent = `确认学期与上限后，点击“${scheduleSource.button}”即可查看周课表。`;
    $('#dash-viz-host')?.dispatchEvent(new Event('planner-parameters-change'));
    const statusWrap = $('#ot-status-wrap');
    if (statusWrap) statusWrap.innerHTML = officialTimetableStatusHTML(state.officialSections);
    refreshStaleBanner();
}

function setPlannerTime(params) {
  const slots = new Set(params.excluded_slots || []);
  state.excludeEarly = slots.has(0);
  state.excludeEvening = [10, 11, 12, 13].every(slot => slots.has(slot));
  state.extraExcludedSlots = [...slots].filter(slot => slot !== 0 && (!state.excludeEvening || slot < 10));
  state.planDaySlots = params.day_slots || {};
  state.preferredSlots = params.preferred_slots || [];
  state.excludedDays = params.excluded_days || [];
  state.planExceptions = [];
}

function bindPlanControls() {
  const teachingInput = $('#plan-teaching-rows');
  const preview = $('#teaching-import-status');
  const language = $('#plan-language');
  const interpreted = $('#plan-interpreted');
  const interpretButton = $('#plan-interpret');
  const syncGate = updatePlanGate;
  let revision = 0;
  language?.addEventListener('input', () => { revision++; interpreted.replaceChildren(); });
  interpretButton?.addEventListener('click', async () => {
    const version = ++revision;
    interpretButton.disabled = true;
    try {
      const conditions = await api('/api/student/plan/preferences', { method: 'POST', body: { text: language.value } });
      if (version !== revision) return;
      const labels = [
        conditions.excluded_days.length && `禁排 ${conditions.excluded_days.join('、')}`,
        conditions.excluded_slots.length && `禁排第 ${conditions.excluded_slots.map(n => n + 1).join('、')} 节`,
        ...Object.entries(conditions.day_slots).map(([day, slots]) => `${day}禁排第 ${slots.map(n => n + 1).join('、')} 节`),
        conditions.preferred_slots.length && (conditions.preferred_slots.length === 13 && !conditions.preferred_slots.includes(0)
          ? '尽量避开早八' : `优先第 ${conditions.preferred_slots.map(n => n + 1).join('、')} 节`),
      ].filter(Boolean);
      interpreted.innerHTML = `<span>${esc(labels.join(' · '))}</span><button type="button" class="btn small" id="plan-accept-conditions">应用这些条件</button>`;
      $('#plan-accept-conditions', interpreted).addEventListener('click', event => {
        setPlannerTime(conditions);
        $('#plan-exclude-early').checked = state.excludeEarly;
        $('#plan-exclude-evening').checked = state.excludeEvening;
        $$('[data-exclude-day]').forEach(button => {
          const excluded = state.excludedDays.includes(button.dataset.excludeDay);
          button.classList.toggle('active', excluded);
          button.setAttribute('aria-pressed', String(excluded));
        });
        event.currentTarget.disabled = true;
        event.currentTarget.textContent = '已应用';
        updatePlanGate();
      });
    } catch (error) {
      if (version === revision) interpreted.textContent = error.message;
    } finally {
      interpretButton.disabled = false;
    }
  });
  teachingInput?.addEventListener('input', () => {
    localStorage.setItem(teachingRowsFor().key, teachingInput.value);
    updatePlanGate();
    if (preview) preview.textContent = '';
    state.planExceptions = [];
  });
  const verify = async () => {
    const content = teachingInput.value;
    const key = teachingRowsFor().key;
    try {
      const result = await api('/api/student/teaching-sections/preview', { method: 'POST',
        body: { text: content, curriculum_id: state.curriculum.id } });
      if (teachingInput.value !== content || teachingRowsFor().key !== key) return;
      preview.textContent = `${result.courses} 门课 · ${result.sections} 个教学班 · ${result.meetings} 段上课安排 · 第 ${result.weeks[0]}–${result.weeks.at(-1)} 周`;
    } catch (error) {
      if (teachingInput.value === content && teachingRowsFor().key === key) preview.textContent = error.message;
    }
  };
  const template = '课程\t教学班\t星期\t节次\t周次\t教室';
  $('#teaching-template')?.addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob([template + '\n'], { type: 'text/tab-separated-values;charset=utf-8' }));
    const anchor = Object.assign(document.createElement('a'), { href: url, download: '珈途-教学班模板.tsv' });
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  const fillTeachingRows = text => {
    teachingInput.value = text;
    teachingInput.dispatchEvent(new Event('input'));
    verify();
  };
  const file = $('#teaching-file');
  $('#teaching-file-button')?.addEventListener('click', () => file.click());
  file?.addEventListener('change', async () => {
    const selected = file.files[0];
    file.value = '';
    if (!selected) return;
    if (selected.size > 96000) { preview.textContent = '文件过大，请拆分后导入。'; return; }
    try { fillTeachingRows((await selected.text()).replace(/^\uFEFF/, '')); }
    catch (_) { preview.textContent = '读取文件失败，请保存为 UTF-8 的 TSV 后重试。'; }
  });
  $('#teaching-verify')?.addEventListener('click', verify);
  const otWrap = $('#official-timetable-box');
  const applyOfficialSections = async payload => {
    saveTeachingSections({ source_label: payload.source_label, sections: payload.sections, summary: payload.summary });
    state.dashTab = 'planner';
    toast(`已载入真课表：匹配 ${payload.summary.matched_courses} 门课、${payload.summary.matched_sections} 个教学班`);
    renderDashboard();
  };
  $('#load-official-xls', otWrap)?.addEventListener('click', async () => {
    const btn = $('#load-official-xls', otWrap);
    btn.disabled = true;
    btn.textContent = '正在解析 374 行官方课表…';
    try {
      const out = await api('/api/student/official-timetable?curriculum_id=' + encodeURIComponent(state.curriculum.id));
      if (!out.available) { toast(out.message || '暂未内置该学院课表，请上传 .xls 文件', true); return; }
      await applyOfficialSections(out);
    } catch (err) {
      toast(err.message, true);
    } finally {
      if (btn.isConnected) {
        btn.disabled = false;
        btn.innerHTML = `${icon('spark', '', 14)}一键载入 2026-2027-2 官方真课表`;
      }
    }
  });
  const xlsFile = $('#official-xls-file', otWrap);
  $('#upload-official-xls', otWrap)?.addEventListener('click', () => xlsFile?.click());
  xlsFile?.addEventListener('change', async () => {
    const f = xlsFile.files[0];
    xlsFile.value = '';
    if (!f) return;
    if (f.size > 4_200_000) { toast('课表文件超过 4MB，请筛选本学院或本学期导出后重试', true); return; }
    try {
      const buf = await f.arrayBuffer();
      const bytes = new Uint8Array(buf);
      let bin = '';
      for (let i = 0; i < bytes.length; i += 8192) bin += String.fromCharCode(...bytes.subarray(i, i + 8192));
      const out = await api('/api/student/teaching-sections/import-xls', {
        method: 'POST',
        body: { curriculum_id: state.curriculum.id, filename: f.name, content_base64: btoa(bin) },
      });
      await applyOfficialSections(out);
    } catch (err) {
      toast(err.message, true);
    }
  });
  $('#clear-official-xls', otWrap)?.addEventListener('click', () => {
    clearTeachingSections();
    toast('已清空真课表，切回模拟排课试算');
    renderDashboard();
  });
  $('#teaching-example')?.addEventListener('click', () => fillTeachingRows([
    template,
    '应用机器学习（理论）\t01 班\t周二\t2-3\t1-16\t计 102',
    '应用机器学习（理论）\t02 班\t周四\t2-3\t1-16\t计 102',
    '应用机器学习（实验）\t01 班\t周二\t2-3\t9-16\t计 103',
    '数据伦理与治理\t01 班\t周二\t2-3\t1-8\t教三 302',
    '数据分析与处理（R）\t01 班\t周二\t2-3\t1-8\t信管 202',
    '信息管理课程设计\t01 班\t周三\t6-8\t1-12\t信管 305',
    '智能信息系统\t01 班\t周一\t2-3\t1-16\t教五 204',
    '信息计量学\t01 班\t周五\t6-7\t1-16\t教五 108',
  ].join('\n')));
  $$('#mode-seg button').forEach(button => button.addEventListener('click', () => {
    state.planMode = button.dataset.mode;
    state.planExceptions = [];
    $$('#mode-seg button').forEach(x => {
      const on = x === button;
      x.classList.toggle('active', on);
      x.setAttribute('aria-pressed', String(on));
    });
    syncGate();
  }));
  const sem = $('#plan-semester');
  sem?.addEventListener('change', () => {
    state.targetSemester = Number(sem.value) || state.targetSemester;
    if (teachingInput) teachingInput.value = teachingRowsFor().rows;
    state.planExceptions = [];
    syncGate();
  });
  const budget = $('#plan-budget');
  budget?.addEventListener('change', () => {
    const value = Math.max(6, Math.min(30, Number(budget.value) || state.budget));
    state.budget = value;
    budget.value = String(value);
    state.planExceptions = [];
    syncGate();
  });
  const early = $('#plan-exclude-early');
  early?.addEventListener('change', () => {
    state.excludeEarly = early.checked;
    state.planExceptions = [];
    syncGate();
  });
  const evening = $('#plan-exclude-evening');
  evening?.addEventListener('change', () => {
    state.excludeEvening = evening.checked;
    state.planExceptions = [];
    syncGate();
  });
  $$('[data-exclude-day]').forEach(btn => btn.addEventListener('click', () => {
    const day = btn.dataset.excludeDay;
    if (state.excludedDays.includes(day)) state.excludedDays = state.excludedDays.filter(x => x !== day);
    else state.excludedDays = [...state.excludedDays, day];
    btn.classList.toggle('active', state.excludedDays.includes(day));
    btn.setAttribute('aria-pressed', String(state.excludedDays.includes(day)));
    state.planExceptions = [];
    syncGate();
  }));
  renderPlanPins();
  $('#plan-pin-bar')?.addEventListener('click', event => {
    const unlock = event.target.closest('[data-unpin-lock]');
    const restore = event.target.closest('[data-unpin-skip]');
    if (unlock) {
      const id = unlock.dataset.unpinLock;
      state.lockedCourseIds = state.lockedCourseIds.filter(course => course !== id);
      if (state.plan) {
        state.plan = withCourseLock(state.plan, id, false);
        persistPlanner();
        renderPlanResult(state.plan);
      }
      toast('已取消锁定，当前课表的课程和时间保留。');
    } else if (restore) {
      state.excludedCourseIds = state.excludedCourseIds.filter(id => id !== restore.dataset.unpinSkip);
    }
    renderPlanPins();
    syncGate();
  });
  $('#plan-generate')?.addEventListener('click', () => generatePlan(true));
}

async function generatePlan(openAfter = false) {
  if (!state.curriculum) return;
  const box = $('#plan-result');
  const buttons = $$('#plan-generate');
  buttons.forEach(b => { b.disabled = true; });
  if (box) box.innerHTML = loadingHTML('正在核对缺口、预算与教务开课表…');
  const teachingRows = teachingRowsFor().rows.trim();
  const offSec = teachingSectionsFor();
  try {
    const plan = await api('/api/student/plan', { method: 'POST', body: {
      curriculum_id: state.curriculum.id, simulate: !!state.curriculum.simulated, mode: state.planMode,
      target_semester: state.targetSemester, budget: state.budget,
      excluded_slots: planExcludedSlots(),
      excluded_days: state.excludedDays,
      day_slots: state.planDaySlots,
      preferred_slots: state.preferredSlots,
      teaching_rows: offSec ? '' : teachingRows,
      teaching_sections_data: offSec?.sections || null,
      timetable_label: offSec?.source_label || '',
      locked_course_ids: state.lockedCourseIds,
      excluded_course_ids: state.excludedCourseIds,
      added_course_ids: state.addedCourseIds,
      allow_exception_course_ids: state.planExceptions,
    }});
    plan.teachingRows = offSec ? '' : teachingRows;
    rememberSchedule(plan);
    if (openAfter) openSchedule(plan);
    return plan;
  } catch (err) {
    if (box) box.innerHTML = `<div class="alert danger">${icon('alert')}<div>${esc(err.message)}</div></div>`;
  } finally {
    buttons.forEach(b => { b.disabled = false; });
  }
}

function planAfterMap(plan) {
  return new Map((plan.coverage || []).map(row => [row.category_id, row.remaining_after]));
}

function exceptionBlockHTML(plan) {
  const list = plan.exceptions || [];
  if (!list.length) return '';
  return `<div class="plan-exceptions">
    <div class="plan-block-head"><h4>必修课需要你逐门决定</h4><span class="badge warn">${list.length} 门待确认</span></div>
    <p class="plan-exception-lead">这些必修课在你的时间偏好下没有可行替代，已暂停排入，不会静默放回被排除节次。</p>
    ${list.map(item => `<article class="exception-card">
      <div><b>${esc(item.name)}</b><span>${esc(item.category_name)} · ${fmt(item.credits)} 学分 · 必修</span>
        <p>${esc(item.reason)}</p>
        ${item.fallback ? `<small>可例外时段：${esc(item.fallback.day)} 第 ${item.fallback.slot + 1}–${item.fallback.end_slot + 1} 节 · ${esc(item.fallback.time)}</small>` : ''}</div>
      <div class="exception-actions">
        <button type="button" class="btn small" data-allow-course="${esc(item.course_id)}">允许这门课例外</button>
        <button type="button" class="btn ghost small" data-skip-course="${esc(item.course_id)}">这学期不排</button>
      </div>
    </article>`).join('')}
  </div>`;
}

function planBudgetExplainHTML(plan, { inSchedule = false } = {}) {
  const budget = Number(plan?.budget) || 0;
  const courseCredits = Number(plan?.course_credits) || 0;
  if (!(budget > 0 && courseCredits < budget)) return '';
  const scheduledCount = (plan.courses || []).filter(c => c.scheduled).length;
  const unused = Math.max(0, +(budget - courseCredits).toFixed(2));
  const reasons = [];
  if (Number(plan.pending_credits || 0) > 0) {
    reasons.push(`另有 ${fmt(plan.pending_credits)} 学分为跨学院通识/模块待选`);
  }
  if (plan.practice_items?.length) {
    reasons.push(`${plan.practice_items.length} 项集中实践不占常规节次`);
  }
  if (plan.missing_sections?.length) {
    reasons.push(`${plan.missing_sections.length} 门必修暂未收录于当前表格`);
  }
  if (plan.unplaced_courses?.length) {
    reasons.push(`${plan.unplaced_courses.length} 门因时间冲突或屏蔽条件未排入`);
  }
  if (!reasons.length) {
    reasons.push('其余缺口属于其他学期开课或本表未含的跨学院选修');
  }
  const tail = inSchedule
    ? '；可点「手动加课」补充本专业课程。'
    : '；可打开周课表「手动加课」或切换学期/上传全校课表补充。';
  const msg = `本学期周课表共排入 ${scheduledCount} 门（${fmt(courseCredits)} / ${fmt(budget)} 学分上限），余下 ${fmt(unused)} 学分空间：${reasons.join('、')}${tail}`;
  return `<div class="plan-budget-explain" role="note">${icon('info', '', 14)}<span>${esc(msg)}</span></div>`;
}

function renderPlanResult(plan) {
  const box = $('#plan-result');
  if (!box) return;
  const after = planAfterMap(plan);
  const coverage = plan.coverage || [];
  const pending = plan.pending_modules || [];
  const practice = plan.practice_items || [];
  const scheduled = (plan.courses || []).filter(c => c.scheduled);
  const byCourseSess = new Map();
  for (const s of plan.sessions || []) {
    if (!byCourseSess.has(s.course_id)) byCourseSess.set(s.course_id, []);
    byCourseSess.get(s.course_id).push(s);
  }
  box.innerHTML = `
    <div class="plan-summary">
      <div class="item"><strong>${fmt(plan.selected_credits)}</strong><span>合计 / 上限 ${fmt(plan.budget)}</span></div>
      <div class="item"><strong>${fmt(plan.course_credits)}</strong><span>已排课程学分</span></div>
      <div class="item gold"><strong>${fmt(plan.pending_credits)}</strong><span>待选模块学分</span></div>
      <div class="item"><strong>${scheduled.length}</strong><span>门已排入课表</span></div>
      <div class="item"><strong class="item-text">${esc(plan.mode_label)}</strong><span>第 ${plan.target_semester} 学期${plan.timetable_label ? ' · ' + esc(plan.timetable_label) : ''}</span></div>
    </div>
    ${planBudgetExplainHTML(plan)}
    ${plan.time_preference ? `<div class="plan-time-chip">${icon('clock')}已应用：${esc(plan.time_preference)}；课表中不会出现被排除节次。</div>` : ''}
    ${exceptionBlockHTML(plan)}
    ${coverage.length ? `<details class="coverage-fold"><summary>查看各官方类别覆盖明细（${coverage.length} 类）</summary><div class="coverage-table">
      <table>
        <thead><tr><th>官方类别</th><th class="num">缺口</th><th class="num">已排课程</th><th class="num">待选模块</th><th class="num">修完后还差</th></tr></thead>
        <tbody>${coverage.map(c => `<tr class="${c.state === 'partial' ? 'partial' : ''}">
          <td>${esc(c.name)}<span class="badge ${c.state === 'done' ? 'green' : c.state === 'covered' ? 'blue' : 'warn'}" style="margin-left:6px">${c.state === 'done' ? '已满足' : c.state === 'covered' ? '已覆盖' : '未覆盖'}</span></td>
          <td class="num">${fmt(c.gap)}</td><td class="num">${fmt(c.planned_course)}</td>
          <td class="num">${fmt(c.planned_module)}</td><td class="num ${c.remaining_after > 0 ? 'gap-num' : 'ok-num'}">${fmt(c.remaining_after)}</td>
        </tr>`).join('')}</tbody>
      </table>
    </div></details>` : ''}
    <div class="plan-block-head" style="margin-top:16px"><div><h4>每门课补哪类、修完还差多少</h4><p class="tiny">${esc(plan.timetable_label || plan.demo_notice || '类别与学分严格采用培养方案原文。')}</p></div><span class="badge blue">${(plan.courses || []).length} 门</span></div>
    <div class="course-list">
      ${(plan.courses || []).length ? plan.courses.map((c, i) => {
        const s0 = (byCourseSess.get(c.id) || [])[0];
        const realMeta = s0?.teacher ? ` · ${s0.teacher}${s0.room ? ' · ' + s0.room : ''}` : '';
        return `<div class="course-row" style="animation-delay:${Math.min(i * 28, 280)}ms">
          <div class="cred">${fmt(c.credits)}</div>
          <div class="name">${esc(c.name)}<small>${esc(c.category_name)} · ${c.scheduled ? '已排入课表' : '未排入'}${esc(realMeta)}${after.has(c.category_id) ? ` · 该类修完后还差 ${fmt(after.get(c.category_id))} 学分` : ''}${c.source_page ? ' · PDF p.' + c.source_page : ''}</small></div>
          <span class="badge ${c.required ? 'green' : 'gray'} tag">${c.required ? '必修' : '选修'}</span>
        </div>`;
      }).join('') : `<div class="empty">${icon('info')}<p>当前条件下没有需要占用常规周课表的课程。</p></div>`}
    </div>
    ${practice.length ? `<div class="plan-block-head" style="margin-top:16px"><div><h4>集中实践 / 第三学期环节</h4><p class="tiny">属于实践或暑期第三学期安排，不占用周一至周日常规课堂节次。</p></div><span class="badge gold">${practice.length} 项</span></div>
      <div class="practice-card-list">
        ${practice.map(p => `<div class="practice-item">
          <div><strong>${esc(p.name)}（${fmt(p.credits)} 学分）</strong><small>${esc(p.category_name)} · ${esc(p.practice_notice)}${p.note ? ' · ' + esc(p.note) : ''}${p.source_page ? ' · PDF p.' + p.source_page : ''}</small></div>
          <span class="badge warn">集中实践</span>
        </div>`).join('')}
      </div>` : ''}
    ${pending.length ? `<div class="plan-block-head" style="margin-top:16px"><div><h4>待选模块 · 为什么没有具体课名</h4><p class="tiny dark-reason">${esc(pending[0].deferred_reason || pending[0].reason || '')}</p></div><span class="badge gold">${fmt(plan.pending_credits)} 学分</span></div>
      <div class="pending-modules">
        ${pending.map(p => `<div class="module-item"><div class="cred">${fmt(p.credits)}</div><div class="name"><b>${esc(p.name)}</b><small>${esc(p.category_name)} · ${p.options && p.options.length ? '可选方向：' + esc(p.options.slice(0, 3).join('、')) : '按官方模块要求选修'}</small></div><span class="badge gold">待选</span></div>`).join('')}
      </div>` : ''}
    ${plan.module_gaps && plan.module_gaps.length ? `<div class="alert warn" style="margin-top:12px">${icon('alert')}<div><b>${plan.transcript_bound === false ? '方案要求（未绑定成绩单，非个人缺口）：' : '本方案后仍有缺口：'}</b>${plan.module_gaps.map(g => `${esc(g.name)} ${fmt(g.remaining)} 学分`).join('；')}。${plan.transcript_bound === false ? '仅作方案结构对照。' : '可在预算或学期允许时再补。'}</div></div>` : ''}
    <div class="plan-actions" style="margin-top:14px">
      <button type="button" class="btn small ai" id="plan-open-schedule">${icon('calendar')}打开周课表</button>
      ${plan.sessions && plan.sessions.length ? `<button type="button" class="btn ghost small" id="plan-open-ics">${icon('download')}导出 ICS 日历</button>` : ''}
      <button type="button" class="btn ghost small" id="plan-save-compare">${icon('layers')}保存为对比方案</button>
      <button type="button" class="btn ghost small" id="plan-replan">${icon('target')}重新生成</button>
    </div>
    ${state.savedPlans.length ? `<div class="plan-compare-bar" id="plan-compare-bar">
      <span class="plan-compare-title">已保存对比（${state.savedPlans.length}/3）</span>
      ${state.savedPlans.map((sp, idx) => `<button type="button" class="compare-chip ${sp.key === planCompareKey(plan) ? 'active' : ''}" data-load-compare="${idx}">
        <b>方案 ${String.fromCharCode(65 + idx)}</b>
        <small>${esc(sp.label)}</small>
      </button>`).join('')}
      ${state.savedPlans.length >= 2 ? '<button type="button" class="btn small" id="plan-view-compare">并排比较</button>' : ''}
      <button type="button" class="btn ghost small" id="plan-clear-compare">清空</button>
    </div>` : ''}
    <details class="plan-tools"><summary>本次求解依据与节次口径</summary>
      <p>计算顺序：读取官方类别缺口 → 排除集中实践占课 → 生成或匹配教学班无冲突排课 → 核对培养方案 PDF 页码。</p>
      <p>节次与时间按武大本科教务课表（第 1–14 节，第 14 节 21:00 开始）。</p>
    </details>`;
  $('#plan-open-schedule')?.addEventListener('click', () => openSchedule(plan));
  $('#plan-open-ics')?.addEventListener('click', () => openSchedule(plan, { openExport: true }));
  $('#plan-replan')?.addEventListener('click', () => generatePlan(false));
  $('#plan-save-compare')?.addEventListener('click', () => savePlanForCompare(plan));
  $('#plan-view-compare')?.addEventListener('click', openPlanComparison);
  $('#plan-clear-compare')?.addEventListener('click', () => { state.savedPlans = []; persistPlanner(); renderPlanResult(plan); });
  $$('[data-load-compare]').forEach(btn => btn.addEventListener('click', () => {
    const entry = state.savedPlans[Number(btn.dataset.loadCompare)];
    if (!entry) return;
    state.plan = entry.plan;
    persistPlanner();
    renderPlanResult(entry.plan);
  }));
  bindExceptionButtons(plan, false);
  refreshStaleBanner();
}

function planCompareKey(plan) {
  const meetings = (plan.sessions || []).map(s => JSON.stringify(
    [s.course_id, s.section, s.day, s.slot, s.end_slot, s.weeks, s.room]
  )).sort();
  return JSON.stringify([plan.curriculum_id, plan.target_semester, plan.schedule_source, plan.budget,
    plan.mode, plan.selected_credits, (plan.courses || []).map(c => c.id).sort(), meetings,
    plan.excluded_slots, plan.excluded_days, plan.day_slots, plan.preferred_slots]);
}

function plannerStorageKey() {
  return `luojia_planner:${state.user?.id}:${state.curriculum?.id}`;
}

function persistPlanner() {
  if (!state.user || !state.curriculum || (state.plan && state.plan.curriculum_id !== state.curriculum.id)) return;
  try {
    localStorage.setItem(plannerStorageKey(), JSON.stringify({ plan: state.plan, saved: state.savedPlans }));
  } catch (_) { }
}

function restorePlanner() {
  let draft;
  try { draft = JSON.parse(localStorage.getItem(plannerStorageKey()) || 'null'); } catch (_) { }
  state.plan = draft?.plan?.curriculum_id === state.curriculum.id ? draft.plan : null;
  state.savedPlans = Array.isArray(draft?.saved) ? draft.saved.slice(-3) : [];
  state.officialSections = teachingSectionsFor();
  const plan = state.plan;
  state.targetSemester = plan?.target_semester || 6;
  state.budget = plan?.budget || 24;
  state.planMode = plan?.mode || 'gap';
  setPlannerTime(plan || {});
  state.lockedCourseIds = plan?.locked_course_ids || [];
  state.excludedCourseIds = plan?.excluded_course_ids || [];
  state.addedCourseIds = plan?.added_course_ids || [];
  state.planExceptions = (plan?.exceptions_used || []).map(entry => entry.course_id);
}

function openPlanComparison() {
  const entries = state.savedPlans;
  if (entries.length < 2) return;
  openModal(`<h3>比较排课方案</h3>
    <div class="comparison-controls">${['左侧方案', '右侧方案'].map((label, index) =>
      `<label>${label} <select data-compare-side>${entries.map((_, i) =>
        `<option value="${i}" ${i === index ? 'selected' : ''}>方案 ${String.fromCharCode(65 + i)}</option>`).join('')}</select></label>`).join('')}
    </div><div id="comparison-result"></div>
    <div class="modal-actions"><button class="btn" data-close>关闭</button></div>`, { wide: true });
  const selects = $$('[data-compare-side]');
  const byCourse = plan => {
    const map = new Map();
    for (const s of plan.sessions || []) {
      if (!map.has(s.name)) map.set(s.name, []);
      map.get(s.name).push(`${s.section ? s.section + ' · ' : ''}${s.day} ${s.slot + 1}–${s.end_slot + 1} 节${s.week_label ? ` · ${s.week_label} 周` : ''}${s.room ? ' · ' + s.room : ''}`);
    }
    return map;
  };
  const render = () => {
    const pair = selects.map(select => entries[Number(select.value)].plan);
    const [left, right] = pair.map(byCourse);
    const changed = [...new Set([...left.keys(), ...right.keys()])]
      .filter(name => JSON.stringify(left.get(name)?.sort()) !== JSON.stringify(right.get(name)?.sort()));
    const metrics = [
      ['已排 / 待选学分', plan => `${fmt(plan.course_credits)} / ${fmt(plan.pending_credits)}`],
      ['早八时段数', plan => (plan.sessions || []).filter(s => s.slot === 0).length],
      ['空闲工作日', plan => ['周一', '周二', '周三', '周四', '周五']
        .filter(day => !plan.sessions.some(s => s.day === day)).join('、') || '—'],
      ['规划后仍缺', plan => `${fmt((plan.module_gaps || []).reduce((sum, gap) => sum + gap.remaining, 0))} 学分`],
    ];
    $('#comparison-result').innerHTML = `<div class="table-wrap"><table class="data comparison-table">
      <thead><tr><th>比较项</th>${selects.map(select => `<th>${esc(select.selectedOptions[0].textContent)}</th>`).join('')}</tr></thead>
      <tbody>${metrics.map(([label, read]) => `<tr><th>${label}</th>${pair.map(plan => `<td>${esc(read(plan))}</td>`).join('')}</tr>`).join('')}
      ${changed.map(name => `<tr><th>${esc(name)}</th><td>${esc(left.get(name)?.join('；') || '未排')}</td><td>${esc(right.get(name)?.join('；') || '未排')}</td></tr>`).join('')}
      </tbody></table></div>${changed.length ? '' : '<p class="comparison-note">两份方案的课程时段相同。</p>'}`;
  };
  selects.forEach(select => select.addEventListener('change', render));
  render();
}

function savePlanForCompare(plan) {
  if (!plan) return;
  const key = planCompareKey(plan);
  if (state.savedPlans.some(x => x.key === key)) {
    toast('当前方案已在对比列表中');
    return;
  }
  const remain = (plan.module_gaps || []).reduce((s, g) => s + Number(g.remaining || 0), 0);
  const label = `第${plan.target_semester}学期 · ${plan.mode_label} · ${fmt(plan.selected_credits)}学分 · ${(plan.courses || []).filter(c => c.scheduled).length}门${remain ? ` · 仍缺${fmt(remain)}` : ' · 无缺口'}`;
  state.savedPlans = [...state.savedPlans.slice(-2), { key, label, plan }];
  persistPlanner();
  toast(`已保存为对比方案（${state.savedPlans.length}/3）`);
  renderPlanResult(plan);
}

function rememberSchedule(plan) {
  if (!plan) return;
  state.plan = plan;
  persistPlanner();
  if (state.view === 'dashboard' && $('#plan-result')) renderPlanResult(plan);
}

function useScheduleCourseChoices(plan) {
  state.lockedCourseIds = plan.locked_course_ids || [];
  state.addedCourseIds = plan.added_course_ids || [];
  state.excludedCourseIds = plan.excluded_course_ids || [];
  rememberSchedule(plan);
  renderPlanPins();
  updatePlanGate();
}

function bindExceptionButtons(plan, insideDialog) {
  $$('[data-allow-course]').forEach(button => button.addEventListener('click', () => {
    allowException(plan, button.dataset.allowCourse, insideDialog);
  }));
  $$('[data-skip-course]').forEach(button => button.addEventListener('click', () => {
    skipException(plan, button.dataset.skipCourse, insideDialog);
  }));
}

async function allowException(plan, courseId, insideDialog) {
  const course = (plan.exceptions || []).find(item => item.course_id === courseId);
  if (!course) return;
  state.planExceptions = [...new Set([...(state.planExceptions || []), courseId])];
  const box = $('#plan-result');
  try {
    const next = await api('/api/student/plan', { method: 'POST', body: {
      curriculum_id: plan.curriculum_id, simulate: !!state.curriculum?.simulated, mode: plan.mode, target_semester: plan.target_semester,
      budget: plan.budget, excluded_slots: plan.excluded_slots || [],
      excluded_days: plan.excluded_days, day_slots: plan.day_slots, preferred_slots: plan.preferred_slots,
      teaching_rows: plan.teachingRows || '',
      teaching_sections_data: plan.teaching_sections_data || null,
      timetable_label: plan.timetable_label || '',
      locked_course_ids: plan.locked_course_ids, excluded_course_ids: plan.excluded_course_ids,
      added_course_ids: plan.added_course_ids,
      allow_exception_course_ids: state.planExceptions,
    }});
    next.teachingRows = plan.teachingRows;
    if (plan.teaching_sections_data && !next.teaching_sections_data) next.teaching_sections_data = plan.teaching_sections_data;
    if (plan.timetable_label && !next.timetable_label) next.timetable_label = plan.timetable_label;
    state.plan = next;
    persistPlanner();
    toast(`已允许《${course.name}》例外，并重新生成课表。`);
    if (box) renderPlanResult(next);
    openSchedule(next);
  } catch (err) {
    toast(err.message, true);
  }
}

function skipException(plan, courseId, insideDialog) {
  const course = (plan.exceptions || []).find(item => item.course_id === courseId);
  if (!course) return;
  plan.exceptions = (plan.exceptions || []).filter(item => item.course_id !== courseId);
  plan.unplaced_courses = [...new Set([...(plan.unplaced_courses || []), course.name])];
  toast(`《${course.name}》这学期不排入课表。`);
  if (insideDialog || $('#schedule-dialog')?.open) openSchedule(plan);
  else renderPlanResult(plan);
}

function meetingPosition(session) {
  return JSON.stringify([session.course_id, session.day, session.slot, session.end_slot, session.section, session.weeks]);
}

function scheduleDiff(before, after) {
  const oldKeys = new Set(before.sessions.map(meetingPosition));
  const newKeys = new Set(after.sessions.map(meetingPosition));
  return {
    removed: before.sessions.filter(item => !newKeys.has(meetingPosition(item))),
    added: new Set(after.sessions.filter(item => !oldKeys.has(meetingPosition(item))).map(meetingPosition)),
    colors: new Map(before.courses.map((course, index) => [course.id, index % 4])),
  };
}

function scheduleHTML(plan, week = 1, firstMonday = '', diff = null, preview = false, animate = false) {
  const actual = plan.schedule_source === 'teaching_sections';
  const orderedDays = plan.days || ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
  const visibleThisWeek = session => !actual || session.weeks.includes(week);
  const meetings = plan.sessions.map((session, index) => ({ session, index, removed: false }))
    .filter(({ session }) => visibleThisWeek(session));
  const labelForDay = day => {
    if (!actual || !firstMonday) return day;
    const date = new Date(firstMonday + 'T00:00:00Z');
    if (!Number.isFinite(date.getTime()) || date.getUTCDay() !== 1) return day;
    date.setUTCDate(date.getUTCDate() + (week - 1) * 7 + orderedDays.indexOf(day));
    return `${day} ${date.getUTCMonth() + 1}/${date.getUTCDate()}`;
  };
  const cellMeta = session => actual
    ? `${session.section ? esc(session.section) + ' · ' : ''}第 ${esc(session.week_label)} 周${session.room ? ' · ' + esc(session.room) : ''}`
    : `${fmt(session.credits)} 学分 · ${session.required ? '必修' : '选修'}`;
  const cellTeacher = session => session.teacher
    ? `<span class="cell-teacher">${esc(session.teacher)}${session.teacher_title ? '（' + esc(session.teacher_title) + '）' : ''}${session.capacity ? ' · ' + esc(session.capacity) : ''}</span>`
    : '';
  const cells = new Map();
  const fillCells = item => {
    const { session } = item;
    cells.set(session.day + '-' + session.slot, item);
    for (let slot = session.slot + 1; slot <= session.end_slot; slot++) {
      cells.set(session.day + '-' + slot, false);
    }
  };
  meetings.forEach(fillCells);
  for (const session of (preview || animate ? diff?.removed || [] : [])) {
    if (!visibleThisWeek(session)) continue;
    const span = Array.from({ length: session.end_slot - session.slot + 1 },
      (_, offset) => session.day + '-' + (session.slot + offset));
    if (span.some(key => cells.has(key))) continue;
    const item = { session, removed: true };
    meetings.push(item);
    fillCells(item);
  }
  if (!meetings.length && actual) return '<p class="schedule-empty">本教学周没有已排课程。</p>';
  const colors = diff?.colors || new Map(plan.courses.map((course, idx) => [course.id, idx % 4]));
  const courseBlock = ({ session, index, removed }, isMobile) => {
    const added = diff?.added.has(meetingPosition(session));
    const mark = removed ? 'out' : added ? 'in' : '';
    const label = mark ? (removed ? (preview ? '拟移出' : '已移出') : (preview ? '拟加入' : '已调整')) : '';
    const interactive = !preview && !removed;
    const attrs = interactive ? `type="button" data-session="${index}" aria-pressed="false"` : '';
    const tag = interactive ? 'button' : 'div';
    const style = `cell course-color-${colors.get(session.course_id) ?? 0}${mark ? ' schedule-change-' + mark : ''}${animate && mark ? ' play-change' : ''}`;
    return `<${tag} class="${style}" ${attrs}>
      <span class="cname">${esc(session.name)}${session.locked && !label ? ' · 已锁' : ''}${session.exception ? ' · 例外' : ''}</span>
      ${label ? `<span class="schedule-change-label">${label}</span>` : ''}
      <small>${isMobile ? `第 ${session.slot + 1}–${session.end_slot + 1} 节 · ` : ''}${esc(session.time)}</small>
      ${cellTeacher(session)}<span class="cell-meta">${cellMeta(session)}</span></${tag}>`;
  };
  const mobile = orderedDays.map(day => {
    const items = meetings.filter(({ session }) => session.day === day)
      .sort((a, b) => a.session.slot - b.session.slot);
    return items.length ? `<section class="schedule-day"><h4>${esc(labelForDay(day))}</h4><ul>${items.map(item =>
      `<li>${courseBlock(item, true)}</li>`).join('')}</ul></section>` : '';
  }).join('');
  return `<div class="schedule-mobile">${mobile || '<p class="schedule-empty">当前条件下没有可排课程。</p>'}</div>
  <div class="schedule-wrap" tabindex="0" role="region" aria-label="周课表，可横向滚动"><table class="schedule">
    <thead><tr><th scope="col">时段</th>${orderedDays.map(day => `<th scope="col">${esc(labelForDay(day))}</th>`).join('')}</tr></thead>
    <tbody>${plan.slots.map((time, index) => `<tr${index === 5 || index === 10 ? ' class="period-break"' : ''}>
      <th scope="row" class="slot-label"><strong>第 ${index + 1} 节</strong><span>${esc(time.split('–')[0])}${index === 13 ? ' 起' : ''}</span></th>
      ${orderedDays.map(day => {
        const cell = cells.get(day + '-' + index);
        if (cell === false) return '';
        if (!cell) return '<td></td>';
        const { session } = cell;
        return `<td rowspan="${session.end_slot - session.slot + 1}">${courseBlock(cell, false)}</td>`;
      }).join('')}
    </tr>`).join('')}</tbody>
  </table></div>`;
}

function clearScheduleDownload(dialog) {
  const link = $('.schedule-export-file[href]', dialog);
  if (!link) return;
  URL.revokeObjectURL(link.href);
  link.removeAttribute('href');
  link.hidden = true;
}

function nextScheduleMonday(date) {
  const monday = new Date(date);
  monday.setDate(monday.getDate() + (8 - monday.getDay()) % 7);
  return [monday.getFullYear(), monday.getMonth() + 1, monday.getDate()]
    .map(part => String(part).padStart(2, '0')).join('-');
}

async function downloadSchedule(plan, form) {
  const dateInput = form.elements.week_start;
  const button = $('#ics-btn', form);
  const status = $('.schedule-export-status', form);
  const fileLink = $('.schedule-export-file', form);
  const actual = plan.schedule_source === 'teaching_sections';
  const monday = nextScheduleMonday(new Date(`${dateInput.value}T12:00:00`));
  let dateNote = '';
  if (dateInput.value !== monday) {
    if (actual) {
      status.textContent = '所选日期不是周一。请按校历选第 1 周的周一，再下载。';
      dateInput.focus();
      return;
    }
    dateInput.value = monday;
    dateNote = `起始日期已顺延至周一 ${monday}。`;
  }
  const values = new FormData(form);
  button.disabled = true;
  button.textContent = '正在生成…';
  status.textContent = dateNote;
  if (fileLink.hasAttribute('href')) URL.revokeObjectURL(fileLink.href);
  fileLink.removeAttribute('href');
  fileLink.hidden = true;
  const headers = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${state.token}` };
  if (state.csrf) headers['X-CSRF-Token'] = state.csrf;
  try {
    const res = await fetch('/api/student/plan/ics', {
      method: 'POST',
      headers,
      body: JSON.stringify({ curriculum_id: plan.curriculum_id, mode: plan.mode, target_semester: plan.target_semester,
        budget: plan.budget, week_start: values.get('week_start'), weeks: Number(values.get('weeks')),
        exact_plan: { sessions: plan.sessions, schedule_source: plan.schedule_source },
        excluded_slots: plan.excluded_slots || [],
        excluded_days: plan.excluded_days || [],
        day_slots: plan.day_slots, preferred_slots: plan.preferred_slots, teaching_rows: plan.teachingRows || '',
        locked_course_ids: plan.locked_course_ids || state.lockedCourseIds || [],
        excluded_course_ids: plan.excluded_course_ids || state.excludedCourseIds || [],
        added_course_ids: plan.added_course_ids || state.addedCourseIds || [],
        allow_exception_course_ids: (plan.exceptions_used || []).map(x => x.course_id) }),
    });
    if (!res.ok) {
      const detail = await res.json().catch(() => ({}));
      throw new Error(detail.error || '课表下载失败，请重试。');
    }
    const file = await res.blob();
    if (!form.isConnected || !form.closest('dialog')?.open) return;
    fileLink.href = URL.createObjectURL(file);
    fileLink.download = actual ? '珈途-教学班课表.ics' : '珈途-演示课表.ics';
    fileLink.hidden = false;
    status.textContent = `${dateNote}ICS 已生成。如果没有自动下载，请点「手动下载 ICS」。`;
    fileLink.click();
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
    button.textContent = '下载 ICS';
  }
}

function replacementMeetingLine(meeting) {
  const start = meeting.slot + 1;
  const end = meeting.end_slot + 1;
  const periods = start === end ? `${start}` : `${start}–${end}`;
  const teacher = meeting.teacher ? `${meeting.teacher}${meeting.teacher_title ? `(${meeting.teacher_title})` : ''}` : '';
  return [meeting.day, `第 ${periods} 节`, meeting.week_label && `${meeting.week_label} 周`, teacher, meeting.room, meeting.section]
    .filter(Boolean).join(' · ');
}

function applyScheduleReplacement(option, previous) {
  const next = option.plan;
  state.planExceptions = next.exceptions_used.map(e => e.course_id);
  useScheduleCourseChoices(next);
  openSchedule(next, { previous, retain: true, diff: scheduleDiff(previous, next) });
  toast(`已将「${option.course.name}」加入课表`);
}

function renderReplacementPanel(panel, result, pdf, { plan, allowMove = false, inChat = false, onRelax = null } = {}) {
  const { options, reasons } = result;
  const explanations = [
    reasons?.conflict && `${reasons.conflict} 门与已排课程冲突`,
    reasons?.no_section && `${reasons.no_section} 门未收录教学班`,
    reasons?.no_time && `${reasons.no_time} 门不满足时间条件`,
    reasons?.credits && `${reasons.credits} 门超出类别剩余学分或总学分上限`,
  ].filter(Boolean);
  panel.hidden = false;
  if (result.required_course) {
    panel.innerHTML = `<p class="replacement-empty">「${esc(result.removed)}」是必修课。没选上时，可以到教务系统看看其他教学班，或以后再修这门课。</p>`;
    return explanations;
  }
  panel.innerHTML = `<div class="replacement-head">
      <div><h3>替补「${esc(result.removed)}」</h3>
        <p>${esc(result.category)} · ${result.actual ? '按真实教学班核对，余量以教务为准' : '模拟时段，供选课试算'}</p></div>
      ${inChat ? '' : '<button type="button" class="btn ghost small" data-close-replacement>收起</button>'}
    </div>
    ${result.required_removed ? '<p class="replacement-note">原课为必修。替补可补同类学分，原课程的必修要求仍需完成。</p>' : ''}
    ${options.length ? `<ol class="replacement-list">${options.map((option, i) => `<li>
      <div><strong>${esc(option.course.name)}</strong>
        <span>${fmt(option.course.credits)} 学分 · ${option.move ? '调整 1 门，其余 ' + option.plan.local_replacement.unchanged + ' 门不变' : '其余 ' + option.plan.local_replacement.unchanged + ' 门课不变'}</span></div>
      <p>${option.meetings.map(m => esc(replacementMeetingLine(m))).join('；')}</p>
      <div class="replacement-credit-delta"><span>${esc(result.category)}缺口</span><strong>${fmt(option.gap_before)} → ${fmt(option.gap_after)}</strong><span>学分</span></div>
      ${option.move ? `<p class="replacement-note">${esc(option.move.before[0].name)}\n从 ${option.move.before.map(m => esc(replacementMeetingLine(m))).join('；')}\n调到 ${option.move.after.map(m => esc(replacementMeetingLine(m))).join('；')}</p>` : ''}
      <div class="replacement-actions">
        ${pdf && option.course.source_page ? `<details class="replacement-proof"><summary>查看依据</summary>${checkSourceLink({ pdf, page: option.course.source_page })}</details>` : ''}
        <button type="button" class="btn ghost small" data-preview-replacement="${i}">预览课表</button>
        <button type="button" class="btn small" data-adopt-replacement="${i}">采用替补</button>
      </div>
    </li>`).join('')}</ol>` : `<p class="replacement-empty">${allowMove ? '允许调整一门课后仍未找到符合条件的替补。' : '固定原课表后，暂无符合条件的替补。'}${explanations.length ? ` ${esc(explanations.join('；'))}。` : ''}</p>`}
    ${!options.length && result.conflicts?.length ? `<ul class="replacement-conflicts">${result.conflicts.map(item =>
      `<li>${esc(item.course)}与${item.blocks.map(name => `「${esc(name)}」`).join('、')}的时段冲突</li>`).join('')}</ul>` : ''}
    ${!allowMove && !options.length && reasons?.conflict && onRelax ? '<button type="button" class="btn ghost small" data-relax-replacement>看看允许调整一门时的方案</button>' : ''}`;
  $('[data-close-replacement]', panel)?.addEventListener('click', () => {
    panel.hidden = true;
    $('#sch-find-replacement', panel.parentElement)?.focus();
  });
  if (onRelax) $('[data-relax-replacement]', panel)?.addEventListener('click', onRelax);
  $$('[data-preview-replacement]', panel).forEach(button => button.addEventListener('click', () => {
    if (state.plan !== plan && inChat) {
      toast('当前课表已变更，请重新找替补', true);
      return;
    }
    if (inChat) closeAI();
    openSchedule(plan, { preview: options[Number(button.dataset.previewReplacement)], retain: true });
  }));
  $$('[data-adopt-replacement]', panel).forEach(button => button.addEventListener('click', () => {
    if (inChat && state.plan !== plan) {
      toast('当前课表已变更，请基于最新课表再找替补', true);
      return;
    }
    if (inChat) {
      $$('[data-adopt-replacement]', panel).forEach(item => { item.disabled = true; });
      button.textContent = '已采用';
      closeAI();
    }
    applyScheduleReplacement(options[Number(button.dataset.adoptReplacement)], plan);
  }));
  return explanations;
}

async function previewScheduleReplacement(plan, courseId, pdf, panel, settings = {}) {
  const { allowMove = false, inChat = false, onResult } = settings;
  const checkCurrentPlan = () => {
    if (!inChat || state.plan === plan) return true;
    panel.innerHTML = '<p role="status">课表已更新。请按当前课表重新找替补。</p>';
    return false;
  };
  if (!checkCurrentPlan()) return;
  panel.hidden = false;
  panel.innerHTML = '<p role="status">正在核对空档和同类学分…</p>';
  try {
    const result = await api('/api/student/plan/replacements', { method: 'POST', body: {
      plan, course_id: courseId, allow_move: allowMove, simulate: !!state.curriculum?.simulated,
    }});
    if (!panel.isConnected || panel.hidden || !checkCurrentPlan()) return;
    const explanations = renderReplacementPanel(panel, result, pdf, {
      plan, allowMove, inChat,
      onRelax: () => previewScheduleReplacement(plan, courseId, pdf, panel, { ...settings, allowMove: true }),
    });
    onResult?.(result, explanations);
  } catch (error) {
    if (panel.isConnected) panel.innerHTML = `<p role="status">${esc(error.message)}</p>`;
  }
}

function openSchedule(plan, { previous = null, replacementId = null, openExport = false, preview = null, retain = false, diff = null } = {}) {
  closeOnboardingTour({ markSeen: false });
  const dialog = $('#schedule-dialog');
  if (!dialog) return;
  const stayingOpen = dialog.open && retain;
  const scrollTop = stayingOpen ? $('.schedule-content', dialog)?.scrollTop : 0;
  const chosenWeek = stayingOpen ? Number($('#schedule-week', dialog)?.value) : 0;
  const monday = stayingOpen ? $('#schedule-first-monday', dialog)?.value || '' : '';
  const wideGrid = stayingOpen ? $('#schedule-grid', dialog)?.classList.contains('show-week-grid') : true;
  const oldTableScroll = stayingOpen ? $('.schedule-wrap', dialog)?.scrollLeft : 0;
  if (dialog.open && !stayingOpen) dialog.close();
  clearScheduleDownload(dialog);
  const shown = preview?.plan || plan;
  const changes = preview ? scheduleDiff(plan, shown) : diff;
  const pending = plan.pending_modules || [];
  const actual = plan.schedule_source === 'teaching_sections';
  const finalWeek = Math.max(20, ...shown.sessions.flatMap(session => session.weeks || []));
  const firstScheduledWeek = Math.min(...shown.sessions.flatMap(s => s.weeks || []).concat(finalWeek));
  const initialWeek = actual ? (chosenWeek || preview?.meetings[0]?.weeks?.[0] || firstScheduledWeek) : 1;
  const gaps = plan.module_gaps || [];
  const pdf = state.curricula.find(c => c.id === plan.curriculum_id)?.source?.pdf
    || (plan.curriculum_id === state.curriculum?.id ? state.curriculum.source.pdf : '');
  const after = planAfterMap(plan);
  const scheduled = (plan.courses || []).filter(c => c.scheduled);
  const electives = scheduled.filter(course => !course.required);
  const scheduledIds = new Set((plan.courses || []).map(c => c.id));
  const addableCourses = (state.curriculum && state.curriculum.id === plan.curriculum_id ? state.curriculum.courses : [])
    .filter(c => !c.bucket && c.status === 'todo' && !scheduledIds.has(c.id))
    .filter(c => !isPracticeCourse(c))
    .filter(c => !actual || plan.section_course_ids.includes(c.id))
    .filter(c => {
      const cat = state.curriculum.categories.find(x => x.id === c.category_id);
      return cat && cat.remaining > 0;
    })
    .sort((a, b) => {
      const aHit = (a.semesters || []).includes(plan.target_semester) ? 0 : 1;
      const bHit = (b.semesters || []).includes(plan.target_semester) ? 0 : 1;
      return aHit - bHit;
    });
  dialog.innerHTML = `
    <header class="schedule-heading">
      <div>
        <h2 id="schedule-title">第 ${fmt(plan.target_semester)} 学期课表</h2>
        <p>${esc(plan.mode_label)} · 上限 ${fmt(plan.budget)} 学分 · ${preview ? '预览后 ' : '已排 ' }${fmt(shown.course_credits)} 学分${plan.pending_credits ? ` · 待选 ${fmt(plan.pending_credits)} 学分` : ''}</p>
        <div class="schedule-badges">
          <span class="badge ${actual ? 'green' : 'blue'}">${esc(plan.timetable_label || (actual ? '按教务教学班安排' : '模拟时段试算'))}</span>
          ${plan.time_preference ? `<span class="badge blue">已${esc(plan.time_preference)}</span>` : ''}
        </div>
      </div>
      <form method="dialog"><button class="schedule-close" aria-label="关闭课表" autofocus>${icon('x', '', 21)}</button></form>
    </header>
    <div class="schedule-content">
      <div class="schedule-grid-heading">
        <span>${(preview ? shown.courses.filter(course => course.scheduled).length : scheduled.length)} 门课 · ${fmt(shown.course_credits)} 学分</span>
        <span>${(() => {
          const eve = [...new Set((shown.sessions || []).filter(s => Number(s.slot) >= 10).map(s => s.name))];
          return eve.length ? `含 ${eve.length} 门晚课（第 11–14 节：${esc(eve.join('、'))}），向下滚动查看 · 第 14 节 21:00` : '第 14 节 21:00 开始';
        })()}</span>
      </div>
      ${!preview ? planBudgetExplainHTML(plan, { inSchedule: true }) : ''}
      ${!preview && electives.length ? `<form class="schedule-replacement-picker" id="schedule-replacement-picker">
        <label for="schedule-replacement-course">想换掉哪门选修课？</label>
        <select id="schedule-replacement-course" required>
          <option value="">请选择一门选修课</option>
          ${electives.map(course => `<option value="${esc(course.id)}">${esc(course.name)}</option>`).join('')}
        </select>
        <button type="submit" class="btn small ai">找同类选修课</button>
      </form>` : ''}
      ${!preview && scheduled.length && !electives.length ? '<p class="schedule-beginner-note">这份课表目前排的都是必修课。点课程块可以查看上课时间和教学班。</p>' : ''}
      ${(shown.sessions.length || actual || addableCourses.length) ? `<div class="schedule-top-bar">
        <div class="schedule-week-controls">
          ${actual ? `<label>教学周 <select id="schedule-week">${Array.from({ length: finalWeek }, (_, i) => `<option value="${i + 1}" ${i + 1 === initialWeek ? 'selected' : ''}>第 ${i + 1} 周</option>`).join('')}</select></label>
          <label>第 1 周的周一 <input type="date" id="schedule-first-monday"></label>` : ''}
          ${shown.sessions.length ? `<button type="button" class="btn ghost small schedule-view-toggle" aria-pressed="${wideGrid ? 'true' : 'false'}">${wideGrid ? '切换每日列表' : '显示周视图'}</button>` : ''}
        </div>
        ${!preview && addableCourses.length ? `<details class="schedule-add-fold"><summary>手动加课</summary><div class="schedule-add-bar">
          <select id="sch-add-select" aria-label="手动加一门本专业课程">
            <option value="">+ 手动加一门课（${addableCourses.length} 门可选）…</option>
            ${addableCourses.map(c => {
              const sTag = (c.semesters || []).includes(plan.target_semester) ? '' : ` · 建议第${(c.semesters || [])[0] || ''}学期`;
              return `<option value="${esc(c.id)}">${esc(c.name)}（${fmt(c.credits)} 学分 · ${esc(c.category_name)}${sTag}）</option>`;
            }).join('')}
          </select>
          <button type="button" class="btn ghost small" id="sch-add-btn">加入并重排</button>
        </div></details>` : ''}
      </div>` : ''}
      ${preview ? `<section class="schedule-preview-summary" aria-labelledby="schedule-preview-title">
        <h3 id="schedule-preview-title" tabindex="-1">替补预览</h3>
        <div class="schedule-preview-pair">
          <div><span>拟移出</span><strong>${esc(preview.plan.local_replacement.removed)}</strong><small>${changes.removed.filter(item => item.course_id !== preview.move?.id).map(m => esc(replacementMeetingLine(m))).join('；')}</small></div>
          <div><span>拟加入</span><strong>${esc(preview.course.name)}</strong><small>${preview.meetings.map(m => esc(replacementMeetingLine(m))).join('；')}</small></div>
        </div>
        ${preview.move ? `<p>${esc(preview.move.before[0].name)}从 ${preview.move.before.map(m => esc(replacementMeetingLine(m))).join('；')} 调到 ${preview.move.after.map(m => esc(replacementMeetingLine(m))).join('；')}</p>` : ''}
        <div class="schedule-preview-footer">
          <span>${esc(preview.course.category_name)}缺口 <strong>${fmt(preview.gap_before)} → ${fmt(preview.gap_after)} 学分</strong> · 其余 ${preview.plan.local_replacement.unchanged} 门不变</span>
          <div><button type="button" class="btn ghost small" id="cancel-replacement-preview">取消预览</button>
          <button type="button" class="btn ai small" id="confirm-replacement-preview">采用替补</button></div>
        </div>
      </section>` : ''}
      ${!preview && plan.local_replacement ? `<div class="schedule-replacement-summary" role="status"><span>已用「${esc(plan.local_replacement.added)}」替补「${esc(plan.local_replacement.removed)}」 · 其余 ${plan.local_replacement.unchanged} 门课不变${plan.local_replacement.required_removed ? ' · 原必修仍需修读' : ''}</span>
        ${previous ? '<button type="button" class="btn ghost small" id="undo-replacement">撤回替补</button>' : ''}</div>` : ''}
      <div class="schedule-selection" aria-live="polite" hidden></div>
      ${preview ? '' : exceptionBlockHTML(plan)}
      <div id="schedule-grid" class="${wideGrid ? 'show-week-grid' : ''}">${shown.sessions.length ? scheduleHTML(shown, initialWeek, monday, changes, !!preview, !preview && !!diff) : '<p class="schedule-empty">当前条件下没有可排课程。</p>'}</div>
      <div class="schedule-details" ${preview ? 'hidden' : ''}>
        ${plan.practice_items?.length ? `<div class="schedule-detail"><h3>集中实践 / 第三学期环节（不占常规周课表节次）</h3><p>${plan.practice_items.map(p => `${esc(p.name)}（${fmt(p.credits)} 学分）`).join('、')}</p></div>` : ''}
        ${plan.missing_sections?.length ? `<div class="schedule-detail"><h3>当前课表未收录的必修课</h3><p>${plan.missing_sections.map(esc).join('、')}</p></div>` : ''}
        ${plan.unplaced_courses?.length ? `<div class="schedule-detail"><h3>未排入课表</h3><p>${plan.unplaced_courses.map(esc).join('、')}</p></div>` : ''}
        ${pending.length ? `<div class="schedule-detail"><h3>待选 ${fmt(plan.pending_credits)} 学分</h3><p>${pending.map(item => `${esc(item.category_name)} ${fmt(item.credits)} 学分`).join('、')}</p><p class="tiny">${esc(pending[0].deferred_reason || '')}</p></div>` : ''}
        ${gaps.length ? `<div class="schedule-detail"><h3>${plan.transcript_bound === false ? '方案要求的类别（未绑定成绩单，非个人缺口）' : '本方案后仍有缺口'}</h3><p>${gaps.map(item => `${esc(item.name)} ${fmt(item.remaining)} 学分`).join('、')}</p></div>` : ''}
        ${plan.coverage?.length ? `<details class="schedule-detail"><summary>查看学分覆盖（每类修完后还差多少）</summary>
          <ul>${plan.coverage.filter(row => row.gap > 0).map(row => `<li><strong>${esc(row.name)}</strong><span>原缺 ${fmt(row.gap)} · 排入 ${fmt(row.planned_course)}${row.planned_module ? ` · 待选 ${fmt(row.planned_module)}` : ''} · 仍缺 ${fmt(row.remaining_after)}</span></li>`).join('')}</ul></details>` : ''}
        ${plan.courses.length ? `<details class="schedule-detail"><summary>课程清单与培养方案出处</summary>
          <ul>${plan.courses.map(c => `<li><span>${esc(c.name)}</span><span>${fmt(c.credits)} 学分 · ${c.scheduled ? '已排入' : '未排入'}${after.has(c.category_id) ? ` · 该类还差 ${fmt(after.get(c.category_id))}` : ''}</span>${pdf && c.source_page ? checkSourceLink({ pdf, page: c.source_page }) : ''}</li>`).join('')}</ul></details>` : ''}
      </div>
    </div>
    <footer class="schedule-footer">
      ${!preview && plan.sessions.length ? `<details class="schedule-export" ${openExport ? 'open' : ''}><summary>${icon('download', '', 15)}${actual ? '导出教学班课表到日历 (.ics)' : '导出课表到日历 (.ics)'}</summary>
        <form id="schedule-export-form">
          <label>${actual ? '第 1 周的周一' : '起始周的周一'} <input type="date" name="week_start" value="${actual ? nextScheduleMonday(new Date()) : nextScheduleMonday(new Date())}" required></label>
          ${actual ? '<input type="hidden" name="weeks" value="1">' : '<label>周数 <input type="number" name="weeks" value="1" min="1" max="30" required></label>'}
          <button type="submit" class="btn small" id="ics-btn">下载 ICS</button>
          <div class="schedule-export-feedback">
            <span class="schedule-export-status" role="status"></span>
            <a class="schedule-export-file" hidden>手动下载 ICS</a>
          </div>
        </form></details>` : ''}
    </footer>`;
  const exportForm = $('#schedule-export-form', dialog);
  exportForm?.addEventListener('submit', event => {
    event.preventDefault();
    downloadSchedule(plan, exportForm);
  });
  $('#undo-replacement', dialog)?.addEventListener('click', () => {
    state.planExceptions = (previous.exceptions_used || []).map(e => e.course_id);
    useScheduleCourseChoices(previous);
    openSchedule(previous, { retain: true, diff: scheduleDiff(plan, previous) });
  });
  $('#confirm-replacement-preview', dialog)?.addEventListener('click', () => applyScheduleReplacement(preview, plan));
  $('#cancel-replacement-preview', dialog)?.addEventListener('click', () => openSchedule(plan, { retain: true }));
  const selection = $('.schedule-selection', dialog);
  const grid = $('#schedule-grid', dialog);
  const weekSelect = $('#schedule-week', dialog);
  const firstMonday = $('#schedule-first-monday', dialog);
  const viewToggle = $('.schedule-view-toggle', dialog);
  if (firstMonday) firstMonday.value = monday;
  if (exportForm && monday) exportForm.elements.week_start.value = monday;
  if (viewToggle) {
    viewToggle.setAttribute('aria-pressed', String(!!wideGrid));
    viewToggle.textContent = wideGrid ? '切换每日列表' : '显示周视图';
  }
  viewToggle?.addEventListener('click', () => {
    const active = grid.classList.toggle('show-week-grid');
    viewToggle.setAttribute('aria-pressed', String(active));
    viewToggle.textContent = active ? '切换每日列表' : '显示周视图';
  });
  const refreshWeek = () => {
    grid.innerHTML = scheduleHTML(shown, Number(weekSelect.value), firstMonday.value, changes, !!preview);
    selection.hidden = true;
    selection.replaceChildren();
  };
  weekSelect?.addEventListener('change', refreshWeek);
  firstMonday?.addEventListener('change', () => {
    refreshWeek();
    if (exportForm) exportForm.elements.week_start.value = firstMonday.value;
  });
  const replacementCourse = $('#schedule-replacement-course', dialog);
  $('#schedule-replacement-picker', dialog)?.addEventListener('submit', event => {
    event.preventDefault();
    startReplacement(replacementCourse.value);
  });
  grid.addEventListener('click', event => {
    const button = event.target.closest('[data-session]');
    if (!button) return;
    const session = plan.sessions[Number(button.dataset.session)];
    if (replacementCourse) replacementCourse.value = session.required ? '' : session.course_id;
    const course = plan.courses.find(c => c.id === session.course_id);
    const wasSelected = button.getAttribute('aria-pressed') === 'true';
    $$('[data-session]', grid).forEach(item => item.setAttribute('aria-pressed', String(!wasSelected && item === button)));
    selection.hidden = wasSelected;
    if (wasSelected) {
      selection.innerHTML = '';
      return;
    }
    const isLocked = (plan.locked_course_ids || []).includes(session.course_id);
    const teacherBadge = session.teacher ? `<span class="schedule-sel-tag">任课：${esc(session.teacher)}${session.teacher_title ? `（${esc(session.teacher_title)}）` : ''}</span>` : '';
    const capBadge = session.capacity ? `<span class="schedule-sel-tag">${esc(session.capacity)}</span>` : '';
    const codeBadge = session.course_code ? `<span class="schedule-sel-tag">课程号 ${esc(session.course_code)}</span>` : '';
    const remarkBadge = session.remark ? `<span class="schedule-sel-tag">备注：${esc(session.remark)}</span>` : '';
    selection.innerHTML = `<div class="schedule-sel-main">
        <strong>${esc(session.name)}</strong>
        <span>${esc(session.day)} · 第 ${session.slot + 1}–${session.end_slot + 1} 节 · ${esc(session.time)}</span>
        ${actual ? `<span>${esc(session.section)} · 第 ${esc(session.week_label)} 周${session.room ? ' · ' + esc(session.room) : ''}</span>` : ''}
        <span>${esc(session.category_name)} · ${fmt(session.credits)} 学分 · ${session.required ? '必修' : '选修'}${after.has(session.category_id) ? ` · 该类还差 ${fmt(after.get(session.category_id))}` : ''}</span>
        ${pdf && course?.source_page ? checkSourceLink({ pdf, page: course.source_page }) : ''}
        ${(teacherBadge || capBadge || codeBadge || remarkBadge) ? `<div class="schedule-sel-tags">${teacherBadge}${capBadge}${codeBadge}${remarkBadge}</div>` : ''}
      </div>
      ${session.required ? '<p class="schedule-beginner-note">这门课是必修。没选上时，可以到教务系统看看其他教学班，或以后再修这门课。</p>' : ''}
      <div class="schedule-sel-actions">
        ${session.required ? '' : '<button type="button" class="btn small ai" id="sch-find-replacement">找同类选修课</button>'}
        <details class="schedule-more-actions">
          <summary>更多排课选项</summary>
          <p>优先保留只影响下一次排课。暂不安排会把这门课移出本次课表，并重新排其他课。</p>
          <div>
            <button type="button" class="btn ghost small" id="sch-toggle-lock">${isLocked ? '取消优先保留' : '下次排课优先保留'}</button>
            <button type="button" class="btn ghost small" id="sch-skip-course">这次先不排这门课</button>
          </div>
        </details>
      </div>
      ${session.required ? '' : '<section class="schedule-replacements" aria-label="同类选修课" hidden></section>'}`;
    $('#sch-find-replacement', selection)?.addEventListener('click', () =>
      previewScheduleReplacement(plan, session.course_id, pdf, $('.schedule-replacements', selection)));
    $('#sch-toggle-lock', selection)?.addEventListener('click', () => {
      const index = button.dataset.session;
      plan = withCourseLock(plan, session.course_id, !isLocked);
      useScheduleCourseChoices(plan);
      grid.innerHTML = scheduleHTML(plan, weekSelect ? Number(weekSelect.value) : 1, firstMonday?.value);
      const matches = $$(`[data-session="${index}"]`, grid);
      (matches.find(cell => cell.getClientRects().length) || matches[0])?.click();
      $('.schedule-more-actions', selection).open = true;
      $('#sch-toggle-lock', selection)?.focus({ preventScroll: true });
      toast(isLocked ? '已取消优先保留，当前课表保持原样。' : '下次重新排课时会优先保留这门课。');
    });
    $('#sch-skip-course', selection)?.addEventListener('click', async () => {
      state.excludedCourseIds = [...new Set([...state.excludedCourseIds, session.course_id])];
      state.lockedCourseIds = state.lockedCourseIds.filter(id => id !== session.course_id);
      state.addedCourseIds = state.addedCourseIds.filter(id => id !== session.course_id);
      await replanFromDialog(plan);
    });
  });
  $('#sch-add-btn', dialog)?.addEventListener('click', async () => {
    const sel = $('#sch-add-select', dialog);
    const cid = sel?.value;
    if (!cid) { toast('请先选择一门要加入的课程'); return; }
    addCourseToPlanner(cid);
    await replanFromDialog(plan);
  });
  function startReplacement(courseId) {
    const index = plan.sessions.findIndex(session => session.course_id === courseId);
    if (index < 0 || plan.sessions[index].required) return;
    const weeks = plan.sessions[index].weeks || [];
    if (weekSelect && weeks.length && !weeks.includes(Number(weekSelect.value))) {
      weekSelect.value = weeks[0];
      refreshWeek();
    }
    const cell = `[data-session="${index}"]`;
    const matches = $$(cell, grid);
    if (!matches.some(item => item.getAttribute('aria-pressed') === 'true')) {
      (matches.find(item => item.getClientRects().length) || matches[0])?.click();
    }
    const trigger = $('#sch-find-replacement', selection);
    trigger?.click();
    trigger?.focus({ preventScroll: true });
    selection.scrollIntoView({ block: 'nearest' });
  }
  if (!preview) bindExceptionButtons(plan, true);
  if (!stayingOpen) dialog.showModal();
  dialog.scrollLeft = 0;
  const contentEl = $('.schedule-content', dialog);
  if (contentEl) contentEl.scrollLeft = 0;
  if (stayingOpen) {
    $('.schedule-content', dialog).scrollTop = scrollTop;
    const table = $('.schedule-wrap', dialog);
    if (table) table.scrollLeft = oldTableScroll;
  }
  if (preview) {
    const heading = $('#schedule-preview-title', dialog);
    heading.focus({ preventScroll: true });
    heading.scrollIntoView({ block: 'nearest' });
  }
  if (diff && !preview) {
    const focusTarget = $('#undo-replacement', dialog) || $('#schedule-replacement-course', dialog);
    focusTarget?.focus({ preventScroll: true });
    const exit = $$('.schedule-change-out.play-change', dialog);
    setTimeout(() => exit.forEach(cell => cell.classList.add('change-finished')), 260);
  }
  if (replacementId) startReplacement(replacementId);
  if (openExport && exportForm) {
    setTimeout(() => {
      exportForm.scrollIntoView({ behavior: 'smooth', block: 'end' });
      exportForm.elements.week_start?.focus();
    }, 80);
  }
}

async function replanFromDialog(plan) {
  try {
    const next = await api('/api/student/plan', { method: 'POST', body: {
      curriculum_id: plan.curriculum_id, simulate: !!state.curriculum?.simulated, mode: plan.mode, target_semester: plan.target_semester,
      budget: plan.budget, excluded_slots: plan.excluded_slots || [],
      excluded_days: plan.excluded_days || [],
      teaching_rows: plan.teachingRows || '',
      teaching_sections_data: plan.teaching_sections_data || null,
      timetable_label: plan.timetable_label || '',
      day_slots: plan.day_slots, preferred_slots: plan.preferred_slots,
      locked_course_ids: state.lockedCourseIds,
      excluded_course_ids: state.excludedCourseIds,
      added_course_ids: state.addedCourseIds,
      allow_exception_course_ids: state.planExceptions,
    }});
    next.teachingRows = plan.teachingRows;
    if (plan.teaching_sections_data && !next.teaching_sections_data) next.teaching_sections_data = plan.teaching_sections_data;
    if (plan.timetable_label && !next.timetable_label) next.timetable_label = plan.timetable_label;
    rememberSchedule(next);
    openSchedule(next);
    toast('已按最新锁定/剔除条件重排课表');
  } catch (err) {
    toast(err.message, true);
  }
}

/* ---------------------------------------------------------------- curriculum page */
function renderCurriculumPage() {
  const cur = state.curriculum;
  const view = $('#view');
  view.innerHTML = `
  <div class="plan-hero">
    <div>
      <div class="eyebrow" style="font-size:10px;letter-spacing:.16em;color:var(--muted);margin-bottom:6px">${esc(cur.college)} · ${cur.year} 级</div>
      <h2>${esc(cur.major)}</h2>
      <div class="meta">
        <span>${esc(cur.degree)}</span><span>毕业总学分 ${cur.total_credits}</span>
        <span>${cur.categories.length} 个官方课程类别</span><span>${cur.courses.filter(c => !c.bucket).length} 门课程记录</span>
      </div>
    </div>
    <div class="actions">
      <a class="btn ghost small" href="${esc(cur.source.url)}" target="_blank" rel="noopener">${icon('link')}官方页面</a>
      <a class="btn small" href="/api/source/pdf/${encodeURIComponent(cur.source.pdf)}" target="_blank" rel="noopener">${icon('file')}官方 PDF</a>
      ${selectorHTML()}
    </div>
  </div>
  ${cur.notes.length ? `<details class="data-curriculum-notes"><summary>培养方案核对记录</summary>
    <ul>${cur.notes.map(note => `<li>${esc(note.text)}</li>`).join('')}</ul>
    ${cur.id === 'sim-imis-2024' ? `<p>${checkSourceLink({ pdf: cur.source.pdf, page: 5 })} · ${checkSourceLink({ pdf: cur.source.pdf, page: 6 })}</p>` : ''}
  </details>` : ''}
  ${Array.isArray(cur.roadmap) && cur.roadmap.length ? `<section class="section" id="roadmap-section">
    <div class="section-head"><div><h2>多学期毕业路线图（第 1–8 学期）</h2><p>按官方建议学期分布展示已修、在修与待修学分；点击课程可查看详情与 PDF 页码。</p></div><span class="badge blue">8 学期规划视图</span></div>
    <div class="roadmap-grid">
      ${cur.roadmap.map(sem => {
        const isCurrent = cur.bound !== false && cur.transcript?.current_semester === sem.semester;
        const allDone = sem.total_credits > 0 && sem.todo_credits === 0 && sem.in_progress_credits === 0;
        return `<article class="roadmap-col glass-light ${isCurrent ? 'current' : ''} ${allDone ? 'done' : ''}">
          <div class="roadmap-head"><strong>第 ${sem.semester} 学期</strong><span class="badge ${allDone ? 'green' : isCurrent ? 'blue' : 'gray'}">${allDone ? '已修完' : isCurrent ? '当前学期' : `${fmt(sem.total_credits)} 学分`}</span></div>
          <div class="roadmap-sub">已修 ${fmt(sem.passed_credits)} · 在修 ${fmt(sem.in_progress_credits)} · 待修 ${fmt(sem.todo_credits)}</div>
          <div class="roadmap-courses">${sem.courses.length ? sem.courses.slice(0, 6).map(c => `<button type="button" class="roadmap-pill ${esc(c.status)}" data-roadmap-course="${esc(c.id)}"><span>${esc(c.name)}</span>${isPracticeCourse(c) ? '<em class="rm-practice-tag">实践</em>' : ''}<em>${fmt(c.credits)}</em></button>`).join('') + (sem.courses.length > 6 ? `<small class="roadmap-more">另有 ${sem.courses.length - 6} 门见下方清单</small>` : '') : '<span class="roadmap-empty">本学期无计划内固定课（可安排模块/实习）</span>'}</div>
        </article>`;
      }).join('')}
    </div>
  </section>` : ''}
  <section class="section">
    <div class="section-head"><div><h2>官方学分分类</h2></div><span class="badge gray">来源 ${esc(cur.source.pages)}</span></div>
    <div class="table-wrap">
      <table class="data">
        <thead><tr><th>官方课程类别</th><th>归属分组</th><th>要求学分</th><th>已获</th><th>在修</th><th>缺口</th><th>课程数</th><th>状态</th><th>官方备注</th></tr></thead>
        <tbody>${cur.categories.map(c => `<tr>
          <td><div class="course-name">${esc(c.name)}</div></td><td><span class="chip">${esc(c.group || '官方')}</span></td><td class="num">${fmt(c.required)}</td>
          <td class="num">${fmt(c.earned)}</td><td class="num">${fmt(c.in_progress)}</td><td class="num ${c.remaining > 0 ? 'gap-num' : ''}">${fmt(c.remaining)}</td><td class="num">${c.course_count || 0}</td>
          <td><span class="badge ${c.state === 'done' ? 'green' : c.state === 'in_progress' ? 'blue' : 'gold'}">${c.state === 'done' ? '已完成' : c.state === 'in_progress' ? '在修中' : '有缺口'}</span></td>
          <td class="sub">${esc(c.note || '—')}</td></tr>`).join('')}</tbody>
      </table>
    </div>
  </section>
  <section class="section">
    <div class="section-head"><div><h2>课程清单</h2></div><span class="badge gray" id="course-count-badge"></span></div>
    <div class="table-toolbar">
      <div class="search">${icon('search')}<input id="course-search" placeholder="搜索课程名、类别…" value="${esc(state.courseQuery)}"></div>
      <select class="toolbar-select" id="filter-status">
        <option value="all">全部状态</option><option value="todo" ${state.courseStatus === 'todo' ? 'selected' : ''}>待修</option>
        <option value="in_progress" ${state.courseStatus === 'in_progress' ? 'selected' : ''}>在修</option>
        <option value="passed" ${state.courseStatus === 'passed' ? 'selected' : ''}>已修</option>
      </select>
      <select class="toolbar-select" id="filter-type">
        <option value="all">全部类型</option><option value="required" ${state.courseType === 'required' ? 'selected' : ''}>必修</option>
        <option value="elective" ${state.courseType === 'elective' ? 'selected' : ''}>选修 / 模块</option>
      </select>
      <span class="table-count" id="course-table-count"></span>
    </div>
    <div class="table-wrap slim"><table class="data">
      <thead><tr><th>课程名称</th><th>官方类别</th><th>学分</th><th>学时</th><th>建议学期</th><th>状态</th><th>来源</th><th></th></tr></thead>
      <tbody id="course-tbody"></tbody>
    </table></div>
  </section>`;
  bindSelectors();
  bindCourseFilters();
  renderCourseRows();
  $$('[data-roadmap-course]', view).forEach(btn => btn.addEventListener('click', () => {
    const c = cur.courses.find(x => x.id === btn.dataset.roadmapCourse);
    if (c) showCourseDetail(c);
  }));
}
function bindCourseFilters() {
  const q = $('#course-search');
  q.addEventListener('input', () => { state.courseQuery = q.value.trim(); renderCourseRows(); });
  $('#filter-status').addEventListener('change', e => { state.courseStatus = e.target.value; renderCourseRows(); });
  $('#filter-type').addEventListener('change', e => { state.courseType = e.target.value; renderCourseRows(); });
}
function renderCourseRows() {
  const cur = state.curriculum;
  const q = state.courseQuery.toLowerCase();
  let rows = cur.courses.filter(c => {
    if (q && !(c.name.toLowerCase().includes(q) || c.category_name.toLowerCase().includes(q))) return false;
    if (state.courseStatus !== 'all' && c.status !== state.courseStatus) return false;
    if (state.courseType === 'required' && !c.required) return false;
    if (state.courseType === 'elective' && c.required) return false;
    return true;
  });
  const tbody = $('#course-tbody');
  if (!tbody) return;
  tbody.innerHTML = rows.length ? rows.map(c => {
    const st = c.bucket ? ['gray', '学分模块'] : c.status === 'passed' ? ['green', '已修'] : c.status === 'in_progress' ? ['blue', '在修'] : ['gray', '待修'];
    return `<tr data-course="${esc(c.id)}" style="cursor:pointer">
      <td><div class="course-name">${esc(c.name)}</div>${c.choice ? `<div class="sub">${esc(c.choice)}</div>` : ''}</td>
      <td>${esc(c.category_name)}</td>
      <td class="num">${fmt(c.credits)}</td>
      <td class="num">${fmt(c.hours)}</td>
      <td>${semesterText(c.semesters)}</td>
      <td><span class="badge ${st[0]}">${st[1]}</span></td>
      <td class="sub">${c.source_page ? 'PDF p.' + c.source_page : '—'}</td>
      <td>${icon('arrow')}</td>
    </tr>`;
  }).join('') : `<tr><td colspan="8"><div class="empty">${icon('search')}<p>没有匹配的课程</p></div></td></tr>`;
  $('#course-table-count').textContent = `显示 ${rows.length} / ${cur.courses.length} 条`;
  $$('#course-tbody tr[data-course]').forEach(tr => tr.addEventListener('click', () => {
    const c = cur.courses.find(x => x.id === tr.dataset.course);
    if (c) showCourseDetail(c);
  }));
}
function showCourseDetail(c) {
  const cur = state.curriculum;
  const st = c.bucket ? '学分模块' : c.status === 'passed' ? '已修' : c.status === 'in_progress' ? '在修' : '待修';
  openModal(`
    <h3>${esc(c.name)}</h3>
    <p class="sub">${esc(cur.college)} · ${esc(cur.major)} · ${esc(c.category_name)}</p>
    <div class="form-grid">
      <div class="stat"><div class="label">学分</div><strong>${fmt(c.credits)}</strong><small>理论 ${fmt(c.theory_credits)} / 实践 ${fmt(c.practice_credits)}</small></div>
      <div class="stat"><div class="label">学时</div><strong>${fmt(c.hours)}</strong><small>${semesterText(c.semesters)}</small></div>
      <div class="stat"><div class="label">课程属性</div><strong style="font-size:18px">${c.required ? '必修' : '选修'}</strong><small>${c.choice ? esc(c.choice) : st}</small></div>
      <div class="stat"><div class="label">来源</div><strong style="font-size:18px">PDF p.${c.source_page || '—'}</strong><small>${esc(cur.source.pages)}</small></div>
    </div>
    ${c.note ? `<div class="alert info" style="margin-top:12px">${icon('info')}<div>${esc(c.note)}</div></div>` : ''}
    <div class="alert" style="margin-top:12px;background:var(--paper-3);color:var(--muted)">${icon('shield')}<div>系统内部 ID：<span class="mono">${esc(c.id)}</span>。这不是武汉大学教务系统课程号，不能用于真实选课。</div></div>
    <div class="modal-actions">
      <a class="btn ghost small" href="/api/source/pdf/${encodeURIComponent(cur.source.pdf)}" target="_blank" rel="noopener">${icon('file')}打开来源 PDF</a>
      <button class="btn small" data-close>关闭</button>
    </div>`);
}

/* ---------------------------------------------------------------- grades */
function renderGrades() {
  const cur = state.curriculum;
  const ownId = state.user?.curriculum_id || 'sim-imis-2024';
  const own = cur.id === ownId;
  const editable = own && !cur.simulated && !state.meta?.public_demo;
  const recs = [...cur.transcript.records].sort((a, b) => (b.semester || 0) - (a.semester || 0) || String(a.name).localeCompare(String(b.name), 'zh'));
  const passed = recs.filter(r => r.status === 'passed');
  const doing = recs.filter(r => r.status === 'in_progress');
  const catName = id => (cur.categories.find(c => c.id === id) || {}).name || id;
  const view = $('#view');
  view.innerHTML = `
  <section class="policy-hero glass">
    <div><h2>修读记录与学分试算账本</h2><p>查看已通过和在修课程，支持单门增删或从教务/Excel 批量导入更新。</p></div>
    <span class="badge blue">${cur.simulated ? '模拟体验成绩' : own ? '样例修读账本' : '外专业方案对照'}</span>
  </section>
  ${!own ? `<div class="alert warn" style="margin-top:14px">${icon('alert')}<div><span>当前工作台正在对照「${esc(cur.major)}」${cur.simulated ? '（模拟体验成绩只读，不支持删改）' : '（未绑定该专业个人成绩单）'}；如需查看或维护个人成绩，请切回本专业。</span><button type="button" class="btn ghost small" id="grades-back-own" style="margin-left:10px">切回本专业成绩单</button></div></div>` : ''}
  <div class="stat-row">
    <div class="stat"><div class="label">已获学分</div><strong>${fmt(cur.totals.earned)}</strong><small>已通过课程</small></div>
    <div class="stat"><div class="label">在修学分</div><strong>${fmt(cur.totals.in_progress)}</strong><small>${doing.length} 门进行中</small></div>
    <div class="stat"><div class="label">已修课程</div><strong>${passed.length}</strong><small>门（含模块课程）</small></div>
    <div class="stat"><div class="label">方案剩余学分</div><strong>${fmt(cur.totals.remaining)}</strong><small>按官方毕业总学分计算</small></div>
  </div>
  <section class="section">
    <div class="section-head">
      <div><h2>成绩明细</h2><p>按学期查看已通过和在修课程。</p></div>
      ${editable ? `<div class="grade-actions">
        <button class="btn small" id="grade-add">${icon('plus')}录入已修课程</button>
        <button class="btn ghost small" id="grade-import">${icon('download')}批量导入</button>
      </div>` : ''}
    </div>
    <div class="table-wrap slim"><table class="data">
      <thead><tr><th>学期</th><th>课程</th><th>官方类别</th><th>学分</th><th>成绩</th><th>状态</th>${editable ? '<th>操作</th>' : ''}</tr></thead>
      <tbody>${recs.length ? recs.map(r => `<tr>
        <td>第 ${r.semester || '—'} 学期</td><td class="course-name">${esc(r.name)}</td><td class="sub">${esc(catName(r.category_id))}</td>
        <td class="num">${fmt(r.credits)}</td><td class="num">${r.grade == null ? '—' : r.grade}</td>
        <td><span class="badge ${r.status === 'passed' ? 'green' : 'blue'}">${r.status === 'passed' ? '已通过' : '在修'}</span></td>
        ${editable ? `<td><button class="btn ghost small" data-grade-del="${esc(r.id || '')}" title="删除记录">${icon('trash')}</button></td>` : ''}
      </tr>`).join('') : `<tr><td colspan="${editable ? 7 : 6}"><div class="empty">${icon('chart')}<p>${own ? '暂无成绩记录。' : '当前对照专业未开启模拟成绩，暂无展示记录。'}</p></div></td></tr>`}</tbody>
    </table></div>
  </section>
  <section class="section" id="policy-box">${loadingHTML('正在读取武汉大学重修政策…')}</section>`;
  $('#grades-back-own')?.addEventListener('click', () => loadStudentCurriculum(ownId, false));
  $('#grade-add')?.addEventListener('click', openTranscriptEntry);
  $('#grade-import')?.addEventListener('click', openTranscriptImport);
  $$('[data-grade-del]', view).forEach(b => b.addEventListener('click', () => confirmDeleteGrade(b.dataset.gradeDel, recs.find(r => r.id === b.dataset.gradeDel))));
  loadPolicyCard($('#policy-box'));
}
function officialCoursesForGrade() {
  const cur = state.curriculum;
  const order = Object.fromEntries(cur.categories.map((c, i) => [c.id, i]));
  return cur.courses.filter(c => !c.bucket).sort((a, b) => (order[a.category_id] ?? 99) - (order[b.category_id] ?? 99) || String(a.name).localeCompare(String(b.name), 'zh'));
}
function openTranscriptEntry() {
  const cur = state.curriculum;
  const courses = officialCoursesForGrade();
  openModal(`
    <h3>录入成绩记录</h3>
    <p class="sub">选择课程并添加到当前演示成绩单。</p>
    <form id="grade-form">
      <div class="form-grid">
        <div class="field full"><label>官方课程</label><select id="gf-course" required>${courses.map(c => `<option value="${esc(c.id)}" data-cat="${esc(c.category_id)}" data-name="${esc(c.name)}" data-credits="${c.credits}">${esc(c.category_name)} · ${esc(c.name)}（${fmt(c.credits)} 学分）</option>`).join('')}</select></div>
        <div class="field"><label>官方类别</label><select id="gf-category">${cur.categories.map(c => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select></div>
        <div class="field"><label>学分</label><input id="gf-credits" type="number" min="0.5" max="10" step="0.5" required></div>
        <div class="field"><label>学期</label><select id="gf-semester">${[1,2,3,4,5,6,7,8].map(x => `<option value="${x}" ${x === 6 ? 'selected' : ''}>第 ${x} 学期</option>`).join('')}</select></div>
        <div class="field"><label>成绩（可留空）</label><input id="gf-grade" type="number" min="0" max="100" step="0.1" placeholder="仅演示，不参与绩点计算"></div>
        <div class="field full"><label>状态</label><select id="gf-status"><option value="passed">已通过</option><option value="in_progress">在修</option></select></div>
      </div>
      <div class="modal-actions"><button type="button" class="btn ghost" data-close>取消</button><button type="submit" class="btn" id="gf-submit">${icon('check')}保存记录</button></div>
    </form>`);
  const sel = $('#gf-course');
  const sync = () => {
    const opt = sel.options[sel.selectedIndex];
    if (!opt) return;
    $('#gf-category').value = opt.dataset.cat;
    $('#gf-credits').value = opt.dataset.credits;
  };
  sel.addEventListener('change', sync);
  sync();
  $('#grade-form').addEventListener('submit', async e => {
    e.preventDefault();
    const btn = $('#gf-submit');
    btn.disabled = true;
    const opt = sel.options[sel.selectedIndex];
    try {
      await api('/api/student/transcript/entry', { method: 'POST', body: {
        course_id: sel.value, name: opt.dataset.name, category_id: $('#gf-category').value,
        credits: Number($('#gf-credits').value), semester: Number($('#gf-semester').value),
        grade: $('#gf-grade').value === '' ? null : Number($('#gf-grade').value), status: $('#gf-status').value,
      }});
      closeModal();
      toast('成绩记录已保存，进度与方案已刷新');
      await loadStudentCurriculum(cur.id);
    } catch (err) { toast(err.message, true); btn.disabled = false; }
  });
}
function parseTranscriptText(text) {
  const raw = (text || '').trim();
  if (!raw) throw new Error('导入内容为空');
  if (raw.startsWith('[')) {
    const arr = JSON.parse(raw);
    if (!Array.isArray(arr)) throw new Error('JSON 必须是数组');
    return arr.map(normalizeTranscriptRow);
  }
  const lines = raw.split(/\r?\n/).map(x => x.trim()).filter(Boolean);
  if (!lines.length) throw new Error('导入内容为空');
  const hasTab = lines.some(l => l.includes('\t'));
  const split = line => {
    if (hasTab) return line.split('\t').map(x => x.trim().replace(/^"|"$/g, ''));
    if (line.includes(',')) return line.split(',').map(x => x.trim().replace(/^"|"$/g, ''));
    return line.split(/\s{2,}/).map(x => x.trim());
  };
  let headers = null;
  const first = split(lines[0]).map(x => x.toLowerCase());
  const headerKeys = ['course_id', '课程id', '课程编号', 'name', '课程名', '课程名称', 'credits', '学分', '开课学期', '学期', '成绩', '状态', '课程性质'];
  if (first.some(x => headerKeys.includes(x))) headers = first;
  const alias = {
    '课程id': 'course_id', '课程编号': 'course_id', '课程号': 'course_id',
    '课程名': 'name', '课程名称': 'name', '课程': 'name',
    '学分': 'credits', '学期': 'semester', '开课学期': 'semester', '修读学期': 'semester',
    '成绩': 'grade', '总评成绩': 'grade', '状态': 'status', '修读状态': 'status', '类别id': 'category_id',
  };
  const rows = (headers ? lines.slice(1) : lines).map(line => {
    const cells = split(line);
    if (!headers) {
      if (cells.length >= 2 && cells.length <= 5 && Number.isFinite(Number(cells[1]))) {
        return normalizeTranscriptRow({ name: cells[0], credits: cells[1], semester: cells[2], grade: cells[3], status: cells[4] });
      }
      return normalizeTranscriptRow({ course_id: cells[0], name: cells[1], credits: cells[2], semester: cells[3], grade: cells[4], status: cells[5] });
    }
    const obj = {};
    headers.forEach((h, i) => { obj[alias[h] || h] = cells[i]; });
    return normalizeTranscriptRow(obj);
  });
  if (!rows.length) throw new Error('没有可导入的记录');
  return rows;
}
function normalizeTranscriptRow(r) {
  const status = String(r.status || 'passed').trim();
  return {
    course_id: String(r.course_id || '').trim() || undefined,
    name: String(r.name || '').trim() || undefined,
    category_id: String(r.category_id || '').trim() || undefined,
    credits: r.credits === '' || r.credits == null ? undefined : Number(r.credits),
    semester: r.semester === '' || r.semester == null ? undefined : Number(String(r.semester).replace(/[^\d]/g, '')),
    grade: r.grade === '' || r.grade == null || isNaN(Number(r.grade)) ? null : Number(r.grade),
    status: ({ '已通过':'passed', '通过':'passed', '及格':'passed', '在修':'in_progress', '进行中':'in_progress', '未结课':'in_progress' })[status] || status,
  };
}
function openTranscriptImport() {
  const cur = state.curriculum;
  const sampleCourse = officialCoursesForGrade()[0];
  const example = 'course_id,name,credits,semester,grade,status\n' +
    (sampleCourse ? `${sampleCourse.id},${sampleCourse.name},${sampleCourse.credits},5,88,passed` : 'imis-c01,信息组织,3,5,88,passed');
  const tsvExample = '课程名称\t学分\t学期\t成绩\t状态\n' +
    (sampleCourse ? `${sampleCourse.name}\t${sampleCourse.credits}\t5\t88\t已通过` : '信息组织\t3\t5\t88\t已通过');
  openModal(`
    <h3>批量导入演示成绩</h3>
    <p class="sub">支持直接粘贴教务/Excel 复制的表格（TSV/多空格）、CSV 或 JSON 数组；只写入本机演示成绩单。</p>
    <form id="import-form">
      <div class="field"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"><label style="margin:0">记录内容</label><button type="button" class="btn ghost small" id="import-fill-tsv">填入教务表格粘贴示例</button></div><textarea id="import-text" rows="8" spellcheck="false" style="font-family:var(--mono);font-size:11px" placeholder="${esc(example)}"></textarea></div>
      <label style="display:flex;align-items:center;gap:7px;font-size:11px;margin-top:8px"><input type="checkbox" id="import-replace" style="width:auto"> 覆盖现有成绩单（默认追加 / 同课程同学期更新）</label>
      <div class="import-help">支持列：<code>课程名称 / 学分 / 学期 / 成绩 / 状态</code> 或 <code>course_id,name,credits,semester,grade,status</code>。状态支持：<code>passed / 已通过</code>、<code>in_progress / 在修</code>。</div>
      <div class="modal-actions"><button type="button" class="btn ghost" data-close>取消</button><button type="submit" class="btn" id="import-submit">${icon('download')}开始导入</button></div>
    </form>`);
  $('#import-fill-tsv')?.addEventListener('click', () => { $('#import-text').value = tsvExample; });
  $('#import-form').addEventListener('submit', async e => {
    e.preventDefault();
    const btn = $('#import-submit');
    btn.disabled = true;
    try {
      const entries = parseTranscriptText($('#import-text').value);
      const out = await api('/api/student/transcript/import', { method: 'POST', body: { entries, replace: $('#import-replace').checked } });
      closeModal();
      toast(`已写入 ${out.added} 条演示记录`);
      await loadStudentCurriculum(cur.id);
    } catch (err) { toast(err.message || '导入失败', true); btn.disabled = false; }
  });
}
function confirmDeleteGrade(id, rec) {
  if (!id) { toast('演示记录缺少 ID，无法删除', true); return; }
  openModal(`
    <h3>删除成绩记录？</h3>
    <p class="sub">${esc(rec ? `${rec.name} · 第 ${rec.semester || '—'} 学期` : id)}</p>
    <div class="alert warn">${icon('alert')}<div>只会删除本机演示成绩单中的这条记录，不影响官方培养方案与 PDF。</div></div>
    <div class="modal-actions"><button class="btn ghost" data-close>取消</button><button class="btn danger" id="grade-del-confirm">${icon('trash')}确认删除</button></div>`);
  $('#grade-del-confirm').addEventListener('click', async () => {
    try {
      await api('/api/student/transcript/entry/' + encodeURIComponent(id), { method: 'DELETE' });
      closeModal();
      toast('成绩记录已删除');
      await loadStudentCurriculum(state.curriculum.id);
    } catch (e) { toast(e.message, true); }
  });
}
async function loadPolicyCard(box) {
  if (!box) return;
  try {
    const p = await api('/api/source/policy');
    box.innerHTML = `<div class="section-head"><div><h2>武汉大学官方成绩与重修规则</h2><p>成绩与毕业学分口径以学校正式规定为准。</p></div><a class="btn ghost small" href="${esc(p.url)}" target="_blank" rel="noopener">${icon('link')}本科生院原文</a></div>
      <div class="policy">
        <div class="badge warn">官方规则</div>
        <blockquote>${esc(p.quote)}</blockquote>
        <p><b>系统边界：</b>${esc(p.implication)}</p>
        <p style="margin-top:6px">选课建议只使用“方案优先 / 缺口优先 / 负荷均衡 / 先修优先”四种排课策略；系统不预测成绩，也不做成绩替换。</p>
      </div>`;
  } catch (e) { box.innerHTML = errorHTML(e); }
}

/* ---------------------------------------------------------------- reviews */
async function renderReviews() {
  const view = $('#view');
  view.innerHTML = loadingHTML('正在读取演示口碑…');
  try {
    const out = await api('/api/student/reviews');
    const allReviews = out.reviews || [];
    const filterRows = () => {
      const q = (state.reviewQuery || '').toLowerCase();
      const rating = state.reviewRating || 'all';
      return allReviews.filter(r => {
        if (q && !(String(r.course).toLowerCase().includes(q) || String(r.content).toLowerCase().includes(q))) return false;
        if (rating !== 'all' && Number(r.rating) !== Number(rating)) return false;
        return true;
      });
    };
    view.innerHTML = `
      <div class="section-head compact-page-head"><div><h2>浏览课程口碑</h2><p>按课程名或星级筛选，协助对比同类别选修课。</p></div><span class="badge gray" title="${esc(out.notice)}">样例参考</span></div>
      <div class="table-toolbar" style="margin-top:14px">
        <div class="search">${icon('search')}<input id="review-search" placeholder="搜索课程名或评价关键词…" value="${esc(state.reviewQuery || '')}"></div>
        <select class="toolbar-select" id="review-rating-filter">
          <option value="all" ${state.reviewRating === 'all' ? 'selected' : ''}>全部星级</option>
          ${[5, 4, 3, 2, 1].map(n => `<option value="${n}" ${String(state.reviewRating) === String(n) ? 'selected' : ''}>${n} 星</option>`).join('')}
        </select>
        ${state.meta?.public_demo ? '' : `<button class="btn small" id="review-add-btn">${icon('plus')}发布口碑</button>`}
      </div>
      <div class="review-grid" id="review-grid" style="margin-top:14px"></div>`;
    const paint = () => {
      const rows = filterRows();
      $('#review-grid').innerHTML = rows.length ? rows.map(r => `<article class="review-card">
        <div class="top"><h4>${esc(r.course)}</h4><span class="stars">${'★'.repeat(r.rating)}${'☆'.repeat(5 - r.rating)}</span></div>
        <p class="body">${esc(r.content)}</p>
        <div class="foot"><span>${esc(r.author)}</span><span>${esc(r.created)}</span></div>
      </article>`).join('') : `<div class="empty"><p>没有匹配的口碑。</p><button type="button" class="btn ghost small" id="review-clear">清除筛选</button></div>`;
      $('#review-clear')?.addEventListener('click', () => {
        state.reviewQuery = '';
        state.reviewRating = 'all';
        $('#review-search').value = '';
        $('#review-rating-filter').value = 'all';
        paint();
        $('#review-search').focus();
      });
    };
    paint();
    $('#review-search').addEventListener('input', e => { state.reviewQuery = e.target.value.trim(); paint(); });
    $('#review-rating-filter').addEventListener('change', e => { state.reviewRating = e.target.value; paint(); });
    $('#review-add-btn')?.addEventListener('click', openReviewEditor);
  } catch (e) { view.innerHTML = errorHTML(e); }
}

function openReviewEditor() {
  const courses = state.curriculum ? [...new Set(state.curriculum.courses.filter(c => !c.bucket).map(c => c.name))] : [];
  openModal(`
    <h3>发布课程口碑（演示）</h3>
    <p class="sub">分享课程体验，仅写入本机演示数据并记录审计日志。</p>
    <form id="review-form">
      <div class="form-grid">
        <div class="field full"><label for="rv-course">课程名称</label><input id="rv-course" list="rv-course-list" required maxlength="60" placeholder="选择或输入课程名"></div>
        <datalist id="rv-course-list">${courses.map(n => `<option value="${esc(n)}"></option>`).join('')}</datalist>
        <div class="field full"><label for="rv-rating">推荐星级</label><select id="rv-rating">
          <option value="5">★★★★★（5 分 · 强烈推荐）</option>
          <option value="4">★★★★☆（4 分 · 值得选修）</option>
          <option value="3">★★★☆☆（3 分 · 中规中矩）</option>
          <option value="2">★★☆☆☆（2 分 · 谨慎选择）</option>
          <option value="1">★☆☆☆☆（1 分 · 不推荐）</option>
        </select></div>
        <div class="field full"><label for="rv-content">修读评价（4–300 字）</label><textarea id="rv-content" rows="4" required minlength="4" maxlength="300" placeholder="例如：作业量适中、老师讲解清晰、实验验收细致…"></textarea></div>
      </div>
      <div class="modal-actions"><button type="button" class="btn ghost" data-close>取消</button><button type="submit" class="btn" id="rv-submit">${icon('check')}提交口碑</button></div>
    </form>`);
  $('#review-form').addEventListener('submit', async e => {
    e.preventDefault();
    const btn = $('#rv-submit');
    btn.disabled = true;
    try {
      await api('/api/student/reviews', { method: 'POST', body: {
        course: $('#rv-course').value.trim(),
        rating: Number($('#rv-rating').value),
        content: $('#rv-content').value.trim(),
      }});
      closeModal();
      toast('课程口碑已提交，管理员审核通过后将展示');
      await renderReviews();
    } catch (err) { toast(err.message, true); btn.disabled = false; }
  });
}

/* ---------------------------------------------------------------- sources */
function renderSources() {
  const view = $('#view');
  const catalog = (state.meta && state.meta.catalog) || [];
  const conflicts = (state.meta && state.meta.conflicts) || [];
  view.innerHTML = `
  <section class="source-hero glass">
    <div>
      <h2>培养方案原文</h2>
      <p>按学院、专业与年级查阅官方附件和核对记录。</p>
    </div>
    <div class="source-hero-stats">
      <div><strong>${catalog.length}</strong><span>份学院官方 PDF</span></div>
      <div><strong>${(state.meta && state.meta.pdf_major_count) || 23}</strong><span>个专业在 PDF 列明</span></div>
      <div><strong>${state.curricula.length}</strong><span>个已逐课结构化</span></div>
      <div class="warn"><strong>${((state.meta && state.meta.pdf_major_count) || 23) - state.curricula.length}</strong><span>个待结构化</span></div>
    </div>
  </section>

  <section class="section" style="margin-top:16px">
    <div class="section-head"><div><h2>附件收录范围</h2><p>标记为已录入的专业可在工作台查看课程。</p></div></div>
    <div class="table-wrap">
      <table class="data">
        <thead><tr><th>学院</th><th>官方 PDF / 页码</th><th>学位与总学分</th><th>PDF 内专业</th><th>已结构化</th><th>说明</th></tr></thead>
        <tbody>${catalog.map(c => `<tr>
          <td class="course-name">${esc(c.college)}</td>
          <td><a class="mono" href="/api/source/pdf/${encodeURIComponent(c.pdf)}" target="_blank" rel="noopener">${esc(c.pdf)}</a><div class="sub">${esc(c.pages)}</div></td>
          <td class="sub">${esc(c.degree)}<div>${esc(c.total)}</div></td>
          <td><div class="major-tags">${c.majors.map(m => `<span class="tag ${c.structured.includes(m) ? 'on' : ''}">${esc(m)}</span>`).join('')}</div></td>
          <td>${c.structured.map(m => `<span class="badge green">${esc(m)}</span>`).join('<br>')}</td>
          <td class="sub">${esc(c.note || '')}</td>
        </tr>`).join('')}</tbody>
      </table>
    </div>
  </section>

  <section class="section">
    <div class="section-head"><div><h2>官方口径冲突台账</h2><p>查看原文位置和当前采用的计算口径。</p></div><span class="badge gray">${conflicts.length} 条记录</span></div>
    <div class="table-wrap">
      <table class="data">
        <thead><tr><th>学院</th><th>位置</th><th>冲突内容</th><th>本系统处理</th></tr></thead>
        <tbody>${conflicts.map(c => `<tr>
          <td class="course-name">${esc(c.college)}</td><td class="mono sub">${esc(c.where)}</td>
          <td>${esc(c.issue)}</td><td><span class="badge warn">${esc(c.handling)}</span></td>
        </tr>`).join('')}</tbody>
      </table>
    </div>
  </section>

  <section class="section">
    <div class="section-head"><div><h2>已录入的专业方案</h2></div></div>
    <div class="source-grid">
      ${state.curricula.map(c => `<article class="source-card">
        <div style="display:flex;justify-content:space-between;gap:10px;align-items:flex-start">
          <h3>${esc(c.college)}</h3><span class="badge ${c.status === 'verified' ? 'green' : 'warn'}">${esc(c.status_label)}</span>
        </div>
        <p class="muted small" style="margin-top:3px">${esc(c.major)} · ${c.year} 级 · 总学分 ${c.total_credits} · ${esc(c.degree)}</p>
        <p class="tiny muted" style="margin-top:6px">附件：${esc(c.source.attachment)} · 引用 ${esc(c.source.pages)} · 发布 ${esc(c.source.published)}</p>
        <div class="actions">
          <a class="btn ghost small" href="${esc(c.source.url)}" target="_blank" rel="noopener">${icon('link')}官方页面</a>
          <a class="btn small" href="/api/source/pdf/${encodeURIComponent(c.source.pdf)}" target="_blank" rel="noopener">${icon('file')}官方 PDF</a>
        </div>
      </article>`).join('')}
    </div>
  </section>

  <section class="section" id="policy-box">${loadingHTML('正在读取武汉大学重修政策…')}</section>

  <section class="section">
    <div class="section-head"><div><h2><span class="sec-no">04</span>数据治理原则</h2><p>我们宁可标注“待核实”，也不把推测写成事实。</p></div></div>
    <div class="grid" style="grid-template-columns:repeat(2,minmax(0,1fr))">
      <div class="card flat"><h3 class="ledger-h">逐项可追溯</h3><p class="muted small">每门课的学分、学时、建议学期都带 PDF 页码；每个方案都保留学院官网与附件链接。课程 ID 仅用于系统内部，不是教务课程号。</p></div>
      <div class="card flat"><h3 class="ledger-h">不编造教务数据</h3><p class="muted small">未接入教务系统，所以不展示真实教师、教室、开课容量；演示课表统一标注“非教务实时数据”。</p></div>
      <div class="card flat"><h3 class="ledger-h">矛盾原样保留</h3><p class="muted small">信息管理学院 p.6 的 81 学分、计算机学院 p.2 的 80 学分、新闻学院“8选6”仅列 4 门，均在上方台账中标注，不静默抹平。</p></div>
      <div class="card flat"><h3 class="ledger-h">尊重官方成绩规则</h3><p class="muted small">重考合格成绩按 60 分计；系统只统计已通过、在修与未修学分，不预测给分。</p></div>
    </div>
  </section>`;
  const box = $('#policy-box');
  if (box) loadPolicyCard(box);
}

/* ---------------------------------------------------------------- AI assistant */
function aiDockHTML() {
  const ai = (state.meta && state.meta.ai) || {};
  return `
  <div class="ai-layer" id="ai-layer" aria-hidden="true" inert>
    <div class="ai-scrim" data-ai-close></div>
    <aside class="ai-drawer" role="dialog" aria-modal="true" aria-label="珞珈 AI 自由问答">
      <header class="ai-head">
        <div class="ai-head-brand">
          <div class="ai-head-orb"><img class="fox-avatar-img" src="/static/mascot-fox.jpg" alt="珈小狐"></div>
          <div><strong>珈小狐 · AI 问答</strong><span>查学分、核对出处，也可以一句话找替补</span></div>
        </div>
        <div class="ai-head-actions">
          <span class="ai-status ${ai.configured ? 'online' : ''}" id="ai-drawer-status"><i></i>${esc(ai.configured ? (ai.model || '在线模型') : '本地 Agent')}</span>
          <button type="button" class="btn ghost small ai-clear-btn" id="ai-clear" title="清空当前对话并开启新对话">新对话</button>
          <button class="ai-close" data-ai-close aria-label="关闭问答">${icon('x')}</button>
        </div>
      </header>
      <div class="ai-context" id="ai-context"></div>
      <div class="ai-plan-cta">
        <span id="ai-plan-cta-text">排课需确认学期、学分上限、策略与早八</span>
        <button type="button" class="btn ghost small" id="ai-go-plan" aria-label="关闭问答并切到智能排课">${icon('target')}去智能排课 →</button>
      </div>
      <div class="ai-log" id="ai-log" aria-live="polite">
        <div class="ai-msg bot">
          <div class="ai-avatar"><img class="fox-avatar-img" src="/static/mascot-fox.jpg" alt="珈小狐"></div>
          <div class="ai-bubble">
            <p>这里是<b>自由问答</b>：可以问学分缺口、课程出处、政策口径。系统会先查官方方案再回答，每条结论带 PDF 页码；不确定就明说。</p>
            <div class="ai-prompts" id="ai-prompts">
              <button data-ai-q="我还差哪些官方分类学分？">我还差哪些学分？</button>
              <button data-ai-q="信息组织在 PDF 第几页？">这门课在哪一页？</button>
              <button data-ai-q="重修成绩怎么记？">重修成绩怎么记？</button>
            </div>
          </div>
        </div>
      </div>
      <form class="ai-composer" id="ai-form">
        <textarea id="ai-input" rows="1" placeholder="如：数据伦理没抢到，帮我找替补" aria-label="输入问题"></textarea>
        <button type="submit" class="ai-send" id="ai-send" aria-label="发送">${icon('send', '', 17)}</button>
      </form>
      <div class="ai-disclaimer">替补按当前课表计算，采用前可预览。</div>
    </aside>
  </div>`;
}

function aiStorageKey() {
  return 'luojia_ai_msgs_' + ((state.user && state.user.id) || 'demo');
}

function saveAIMessages() {
  try {
    localStorage.setItem(aiStorageKey(), JSON.stringify({
      items: (state.aiLogItems || []).slice(-16),
      history: (state.aiHistory || []).slice(-12),
    }));
  } catch (_) {}
}

function restoreAIMessages() {
  const log = $('#ai-log');
  if (!log || log.dataset.restored === '1') return;
  log.dataset.restored = '1';
  try {
    const raw = JSON.parse(localStorage.getItem(aiStorageKey()) || 'null');
    if (!raw || !Array.isArray(raw.items) || !raw.items.length) return;
    state.aiLogItems = raw.items;
    state.aiHistory = Array.isArray(raw.history) ? raw.history : [];
    for (const item of raw.items) {
      if (item.role === 'user') {
        addAIMsg('user', item.text || '');
      } else {
        const shell = addAIMsg('bot', `${item.intent === 'replacement' ? '' : buildTrustBarHTML(item)}<div class="ai-answer">${mdLite(item.text || '')}</div><div class="ai-result"></div>`);
        const result = $('.ai-result', shell);
        if (item.citations && item.citations.length) {
          result.innerHTML = `<details class="ai-source-list"><summary>查看出处</summary>${item.citations.map(citationHTML).join('')}</details>`;
        }
      }
    }
  } catch (_) {}
}

function buildTrustBarHTML(meta) {
  if (!meta) return '';
  const vOk = !meta.validation || meta.validation.ok !== false;
  const steps = Array.isArray(meta.steps) ? meta.steps : [];
  const modelName = meta.model?.used ? (meta.model.name || '在线模型') : '本地规则 Agent';
  const badgeCls = vOk ? 'ok' : 'warn';
  const title = `${vOk ? '已校验课程与引用' : '⚠ 部分校验待核实'} · ${steps.length ? `${steps.length} 个确定性工具` : '官方方案直连'} · ${modelName}`;
  return `<details class="ai-trust-bar ${badgeCls}">
    <summary><span>${esc(title)}</span></summary>
    <div class="ai-trust-body">
      ${steps.length ? `<div class="ai-trust-steps">${steps.map(s => `<span class="tool-chip mini">${esc(s.label || s.name)} (${s.ms || 0}ms)</span>`).join('')}</div>` : ''}
      ${meta.model?.error ? `<small class="ai-trust-note">${esc(meta.model.error)}</small>` : ''}
    </div>
  </details>`;
}

function clearAIChat() {
  state.aiAbort?.abort();
  state.aiAbort = null;
  state.aiBusy = false;
  state.aiHistory = [];
  state.aiLogItems = [];
  try { localStorage.removeItem(aiStorageKey()); } catch (_) {}
  const log = $('#ai-log');
  if (!log) return;
  const msgs = $$('.ai-msg', log);
  msgs.slice(1).forEach(el => el.remove());
  renderAIContext();
  toast('已开启新对话');
}

function bindAIDock() {
  const layer = $('#ai-layer');
  if (!layer) return;
  $('#ai-fab')?.addEventListener('click', () => openAI());
  $$('[data-sidebar-ai-q]').forEach(b => b.addEventListener('click', () => openAI(b.dataset.sidebarAiQ)));
  $('#ai-go-plan')?.addEventListener('click', gotoPlanFromAI);
  $('#ai-clear')?.addEventListener('click', clearAIChat);
  $$('[data-ai-close]', layer).forEach(el => el.addEventListener('click', closeAI));
  $$('[data-ai-q]', layer).forEach(b => b.addEventListener('click', () => sendAI(b.dataset.aiQ)));
  const form = $('#ai-form');
  const input = $('#ai-input');
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (state.aiBusy && state.aiAbort) {
      state.aiAbort.abort();
      return;
    }
    sendAI(input.value.trim());
  });
  restoreAIMessages();
  input.addEventListener('input', () => {
    input.style.height = 'auto';
    input.style.height = Math.min(120, input.scrollHeight) + 'px';
  });
  input.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  layer.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.stopPropagation();
      closeAI();
    }
    if (event.key !== 'Tab') return;
    const controls = [...layer.querySelectorAll('button:not(:disabled), textarea, a[href]')]
      .filter(el => el.getClientRects().length);
    const first = controls[0];
    const last = controls.at(-1);
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });
}

function renderAIContext() {
  const cur = state.curriculum;
  const gaps = cur ? gapCategories(cur) : [];
  const major = cur?.major || state.user?.major || '当前培养方案';
  const chips = [`<span class="ai-chip">${esc(major)}</span>`,
    `<span class="ai-chip">第 ${fmt(state.targetSemester)} 学期 · 上限 ${fmt(state.budget)} 学分</span>`];
  gaps.slice(0, 4).forEach(g => chips.push(`<span class="ai-chip warn">${esc(g.name)} 差 ${fmt(g.remaining)}</span>`));
  const ctx = $('#ai-context');
  if (ctx) ctx.innerHTML = chips.join('');
  const ctaText = $('#ai-plan-cta-text');
  if (ctaText) ctaText.textContent = `第 ${state.targetSemester} 学期 · 上限 ${fmt(state.budget)} 学分 · ${state.excludeEarly ? '排除第 1 节' : '不排除早八'}`;
  const prompts = $('#ai-prompts');
  if (prompts) {
    const first = gaps[0];
    const scheduledFirst = (state.plan?.courses || []).find(c => c.scheduled);
    const items = [
      ['我还差哪些官方分类学分？', '我还差哪些学分？'],
      [first ? `${first.name}在 PDF 第几页？` : '培养方案在 PDF 第几页？', first ? `${first.name}在哪一页？` : '方案在哪一页？'],
      scheduledFirst
        ? [`《${scheduledFirst.name}》没抢到，帮我找替补`, '掉课一键找替补']
        : ['帮我排第 6 学期，上限 20 学分，不要早八', '智能排下学期课表'],
      ['重修成绩怎么记？', '重修成绩怎么记？'],
    ];
    prompts.innerHTML = items.map(([q, label]) => `<button data-ai-q="${esc(q)}">${esc(label)}</button>`).join('');
    $$('[data-ai-q]', prompts).forEach(b => b.addEventListener('click', () => sendAI(b.dataset.aiQ)));
  }
  const aiInput = $('#ai-input');
  if (aiInput) {
    const scheduledFirst = (state.plan?.courses || []).find(c => c.scheduled);
    aiInput.placeholder = scheduledFirst
      ? `如：《${scheduledFirst.name}》没抢到，帮我找替补`
      : '如：我还差哪些学分？或 帮我排第 6 学期不要早八';
  }
}

function gotoPlanFromAI() {
  closeAI();
  const wasDash = state.view === 'dashboard';
  state.dashTab = 'planner';
  if (!wasDash) {
    navigate('dashboard', 'student');
  } else {
    switchDashTab('planner');
  }
  setTimeout(() => {
    switchDashTab('planner');
    $('#plan-card')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    setTimeout(() => $('#plan-generate')?.focus({ preventScroll: true }), 240);
  }, wasDash ? 40 : 220);
}

function openAI(prompt) {
  closeOnboardingTour({ markSeen: false });
  const layer = $('#ai-layer');
  if (!layer) return;
  if (!layer.classList.contains('open')) state.aiTrigger = document.activeElement;
  layer.inert = false;
  layer.classList.add('open');
  layer.setAttribute('aria-hidden', 'false');
  $$('#ai-fab, #top-ai').forEach(button => button.setAttribute('aria-expanded', 'true'));
  document.body.classList.add('ai-open');
  renderAIContext();
  const focusTarget = matchMedia('(pointer: coarse)').matches ? $('.ai-close', layer) : $('#ai-input');
  focusTarget?.focus({ preventScroll: true });
  if (prompt) sendAI(prompt);
}

function closeAI() {
  const layer = $('#ai-layer');
  if (!layer) return;
  layer.classList.remove('open');
  layer.setAttribute('aria-hidden', 'true');
  $$('#ai-fab, #top-ai').forEach(button => button.setAttribute('aria-expanded', 'false'));
  document.body.classList.remove('ai-open');
  state.aiTrigger?.focus({ preventScroll: true });
  layer.inert = true;
  layer.setAttribute('aria-hidden', 'true');
}

function addAIMsg(role, html) {
  const log = $('#ai-log');
  const el = document.createElement('div');
  el.className = 'ai-msg ' + role;
  el.innerHTML = role === 'user'
    ? `<div class="ai-bubble user-bubble">${esc(html)}</div>`
    : `<div class="ai-bubble">${html}</div>`;
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
  return el;
}
function mdLite(text) {
  const lines = esc(text).split('\n');
  const safeHref = rawUrl => {
    const u = String(rawUrl || '').replace(/&amp;/g, '&').trim();
    if (/^(https?:\/\/|\/api\/source\/pdf\/)/i.test(u)) return esc(u);
    return '';
  };
  const inline = t => t
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, url) => {
      const href = safeHref(url);
      return href ? `<a href="${href}" target="_blank" rel="noopener">${label}</a>` : label;
    })
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');
  let html = '';
  let listTag = '';
  let inTable = false;
  let tableHeaderDone = false;

  const closeList = () => { if (listTag) { html += `</${listTag}>`; listTag = ''; } };
  const closeTable = () => { if (inTable) { html += '</tbody></table></div>'; inTable = false; tableHeaderDone = false; } };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();
    if (/^\|.+\|$/.test(trimmed)) {
      closeList();
      const cells = trimmed.slice(1, -1).split('|').map(c => c.trim());
      if (cells.every(c => /^:?-{2,}:?$/.test(c))) {
        tableHeaderDone = true;
        continue;
      }
      if (!inTable) {
        const nextLine = (lines[i + 1] || '').trim();
        const hasSep = /^\|(\s*:?-{2,}:?\s*\|)+$/.test(nextLine);
        html += '<div class="ai-md-table-wrap"><table class="ai-md-table">';
        if (hasSep) {
          html += `<thead><tr>${cells.map(c => `<th>${inline(c)}</th>`).join('')}</tr></thead><tbody>`;
        } else {
          html += `<tbody><tr>${cells.map(c => `<td>${inline(c)}</td>`).join('')}</tr>`;
          tableHeaderDone = true;
        }
        inTable = true;
      } else {
        if (!tableHeaderDone) html += '<tbody>';
        tableHeaderDone = true;
        html += `<tr>${cells.map(c => `<td>${inline(c)}</td>`).join('')}</tr>`;
      }
      continue;
    }
    closeTable();

    if (/^---+$/.test(trimmed)) {
      closeList();
      html += '<hr class="ai-md-hr">';
    } else if (/^#{1,4}\s+/.test(trimmed)) {
      closeList();
      const lvl = Math.min(4, Math.max(3, trimmed.match(/^(#+)/)[1].length + 1));
      html += `<h${lvl} class="ai-md-h">${inline(trimmed.replace(/^#{1,4}\s+/, ''))}</h${lvl}>`;
    } else if (/^\s*[-*+]\s+/.test(line)) {
      if (listTag !== 'ul') { closeList(); html += '<ul>'; listTag = 'ul'; }
      html += `<li>${inline(line.replace(/^\s*[-*+]\s+/, ''))}</li>`;
    } else if (/^\s*\d+\.\s+/.test(line)) {
      if (listTag !== 'ol') { closeList(); html += '<ol>'; listTag = 'ol'; }
      html += `<li>${inline(line.replace(/^\s*\d+\.\s+/, ''))}</li>`;
    } else {
      closeList();
      if (trimmed) html += `<p>${inline(line)}</p>`;
    }
  }
  closeTable();
  closeList();
  return html;
}
function citationHTML(c) {
  const page = c.page ? `#page=${encodeURIComponent(c.page)}` : '';
  const label = c.label;
  return `<a class="ai-cite" href="/api/source/pdf/${encodeURIComponent(c.pdf)}${page}" target="_blank" rel="noopener">
    ${icon('file', '', 14)}<span class="ai-cite-body"><span>${esc(label)}</span>${c.snippet ? `<small class="ai-cite-snip">“${esc(c.snippet)}”</small>` : ''}</span>${icon('arrow', '', 12)}</a>`;
}
function validationTags(v) {
  if (!v) return '';
  const items = [];
  if (v.bad_names && v.bad_names.length) items.push(['课程名不存在', v.bad_names.join('、')]);
  if (v.bad_pages && v.bad_pages.length) items.push(['页码不存在', v.bad_pages.join('、')]);
  if (v.empty_pages && v.empty_pages.length) items.push(['页码无原文', v.empty_pages.join('、')]);
  if (v.bad_page_course && v.bad_page_course.length) items.push(['页码不含课程', v.bad_page_course.map(x => `${x.course} p.${x.page}`).join('、')]);
  if (v.bad_credits && v.bad_credits.length) items.push(['学分数值不一致', v.bad_credits.map(x => `${x.course}: ${x.answer} ≠ ${x.data}`).join('；')]);
  return items.length ? `<div class="validation-tags">${items.map(([name, detail]) => `<span class="badge warn" title="${esc(detail)}">${esc(name)}</span>`).join('')}</div>` : '';
}
function replacementCourseMatches(text, scheduled) {
  const quotes = [...text.matchAll(/[《「『“"]([^》」』”"]+)[》」』”"]/g)].map(match => match[1]);
  const normalize = value => value.normalize('NFKC').toLowerCase().replace(/\s/g, '');
  const query = normalize(text);
  if (quotes.length) {
    const keys = quotes.map(normalize);
    const exact = scheduled.filter(course => keys.includes(normalize(course.name)));
    return exact.length ? exact : scheduled.filter(course =>
      keys.some(key => key.length >= 2 && normalize(course.name).includes(key)));
  }
  const exact = scheduled.filter(course => query.includes(normalize(course.name)));
  if (exact.length) return exact;
  return scheduled.filter(course => {
    const base = normalize(course.name).replace(/\([^()]+\)$/, '');
    return base.length >= 3 && query.includes(base);
  });
}

async function sendAI(text) {
  if (!text || state.aiBusy) return;
  const input = $('#ai-input');
  if (input) { input.value = ''; input.style.height = 'auto'; }
  addAIMsg('user', text);
  const history = state.aiHistory.slice(-6);
  const previousPlan = history.findLast(item => item.plan)?.plan;
  const teachingTerm = state.targetSemester;
  const teachingRows = teachingRowsFor(teachingTerm).rows.trim();
  const offSec = teachingSectionsFor();
  const currentPlan = (state.plan && state.curriculum && state.plan.curriculum_id === state.curriculum.id) ? state.plan : null;
  state.aiHistory.push({ role: 'user', content: text });
  state.aiLogItems.push({ role: 'user', text });
  saveAIMessages();
  state.aiBusy = true;
  const controller = new AbortController();
  state.aiAbort = controller;
  const sendBtn = $('#ai-send');
  if (sendBtn) {
    sendBtn.classList.add('stopping');
    sendBtn.setAttribute('aria-label', '停止生成');
    sendBtn.innerHTML = icon('x', '', 16);
  }
  const shell = addAIMsg('bot', '<div class="ai-trust-slot"></div><div class="ai-wait">正在核对培养方案与成绩单…</div><div class="ai-answer"></div><div class="ai-result"></div>');
  const log = $('#ai-log');
  const trustSlot = $('.ai-trust-slot', shell);
  const wait = $('.ai-wait', shell);
  const answer = $('.ai-answer', shell);
  const result = $('.ai-result', shell);
  let full = '';
  let intent = '';
  let citations = [];
  let schedule = null;
  let replacementData = null;
  let suggestedAction = null;
  let validation = null;
  let doneSteps = [];
  let doneModel = null;
  let aborted = false;
  try {
    const reqHeaders = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${state.token}` };
    if (state.csrf) reqHeaders['X-CSRF-Token'] = state.csrf;
    const res = await fetch('/api/ai/chat', {
      method: 'POST',
      headers: reqHeaders,
      signal: controller.signal,
      body: JSON.stringify({
        message: text, curriculum_id: state.curriculum ? state.curriculum.id : undefined,
        simulate: Boolean(state.curriculum?.simulated),
        stream: true, context: {
          view: state.view,
          history,
          previous_plan: previousPlan,
          current_plan: currentPlan,
          teaching_rows: offSec ? '' : teachingRows,
          teaching_semester: offSec ? null : teachingTerm,
          teaching_sections_data: offSec?.sections || null,
          timetable_label: offSec?.source_label || '',
        },
      }),
    });
    if (!res.ok) {
      let msg = 'AI 请求失败';
      try { const j = await res.json(); msg = j.error || msg; } catch (_) { }
      if (res.status === 401) handleUnauthorized();
      throw new Error(msg);
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    let done = false;
    while (!done) {
      const { value, done: rd } = await reader.read();
      done = rd;
      buf += decoder.decode(value || new Uint8Array(), { stream: !rd });
      let idx;
      while ((idx = buf.indexOf('\n\n')) >= 0) {
        const block = buf.slice(0, idx); buf = buf.slice(idx + 2);
        const ev = (block.match(/^event: (.+)$/m) || [])[1];
        const raw = (block.match(/^data: (.+)$/m) || [])[1];
        if (!ev || !raw) continue;
        let data = {};
        try { data = JSON.parse(raw); } catch (_) { continue; }
        if (ev === 'meta') {
          intent = data.intent || '';
          doneModel = data.model || null;
          if (intent === 'plan') wait.textContent = '正在计算缺口并生成课表…';
          else if (intent === 'replacement') wait.textContent = '正在核对课表空档并计算替补…';
        } else if (ev === 'step') {
          doneSteps.push(data);
          wait.textContent = `${data.label || data.name}…`;
        } else if (ev === 'token') {
          full += data.text || '';
          if (intent !== 'replacement') {
            wait.hidden = true;
            answer.innerHTML = mdLite(full);
            log.scrollTop = log.scrollHeight;
          }
        } else if (ev === 'replace') {
          full = data.text || '';
          wait.hidden = true;
          answer.innerHTML = mdLite(full);
          log.scrollTop = log.scrollHeight;
        } else if (ev === 'citations') {
          citations = data.citations || [];
        } else if (ev === 'replacement') {
          replacementData = data;
        } else if (ev === 'plan') {
          schedule = { ...data.plan, timeConstraint: data.time_constraint,
            teachingRows: data.plan.schedule_source === 'teaching_sections' && !data.plan.teaching_sections_data ? teachingRows : '' };
          suggestedAction = data.suggested_action || null;
        } else if (ev === 'done') {
          validation = data.validation;
          if (data.model) doneModel = data.model;
          if (Array.isArray(data.steps) && data.steps.length) doneSteps = data.steps;
        }
      }
    }
    if (!log.isConnected) return;
    wait.hidden = true;
    if (!full) answer.innerHTML = '<p class="muted">没有收到回答，请重试。</p>';
    if (trustSlot && full) {
      trustSlot.innerHTML = buildTrustBarHTML({ validation, steps: doneSteps, model: doneModel });
    }
    if (replacementData) {
      if (replacementData.needs_plan) {
        result.innerHTML = '<div class="ai-result-actions"><button type="button" class="btn small ai" data-start-replacement-plan>去生成课表</button></div>';
        $('[data-start-replacement-plan]', result)?.addEventListener('click', gotoPlanFromAI);
      } else if (replacementData.result && currentPlan) {
        shell.classList.add('ai-replacement-turn');
        answer.hidden = true;
        trustSlot.hidden = true;
        result.innerHTML = '<section class="schedule-replacements ai-replacements" aria-label="替补选项"></section>';
        const panel = $('.ai-replacements', result);
        const pdf = state.curriculum?.source?.pdf;
        renderReplacementPanel(panel, replacementData.result, pdf, {
          plan: currentPlan, inChat: true,
          onRelax: () => previewScheduleReplacement(currentPlan, replacementData.target_course_id, pdf, panel, {
            inChat: true, allowMove: true,
          }),
        });
        if (validation?.ok === false) {
          result.insertAdjacentHTML('beforeend', `<details class="ai-replacement-checks"><summary>查看核对说明</summary>${validationTags(validation)}</details>`);
        }
        panel.scrollIntoView({ block: 'nearest' });
      } else if (replacementData.choices?.length) {
        result.innerHTML = `<div class="ai-result-actions">${replacementData.choices.map(c =>
          `<button class="btn ghost small" type="button" data-ai-pick-replace="${esc(c.name)}">${esc(c.name)}</button>`).join('')}</div>`;
        $$('[data-ai-pick-replace]', result).forEach(btn => btn.addEventListener('click', () =>
          sendAI(`替补《${btn.dataset.aiPickReplace}》`)));
      }
    } else if (schedule) {
      const hasSync = !!(suggestedAction && suggestedAction.params);
      const prefText = schedule.preferred_slots?.length
        ? (schedule.preferred_slots.length === 13 && !schedule.preferred_slots.includes(0)
          ? '尽量避开第 1 节（早八）'
          : `优先第 ${schedule.preferred_slots.map(n => n + 1).join('、')} 节`)
        : '';
      const parsed = [schedule.time_preference, prefText].filter(Boolean).join(' · ');
      result.innerHTML = `${parsed ? `<p class="plan-time-chip">排课条件 · ${esc(parsed)}</p>` : ''}<div class="ai-result-actions">
        <button type="button" class="btn small ai ai-show-schedule">${icon('calendar')}查看周课表</button>
        ${hasSync ? `<button type="button" class="btn ghost small ai-apply-plan">${icon('target')}${esc(suggestedAction.label || '一键将条件同步到方案卡')}</button>` : ''}
      </div>`;
      $('.ai-show-schedule', result).addEventListener('click', () => openSchedule(schedule));
      if (hasSync) {
        $('.ai-apply-plan', result).addEventListener('click', () => applyAISuggestedPlan(suggestedAction.params));
      }
      rememberSchedule(schedule);
    } else if (citations.length) {
      result.innerHTML = `<details class="ai-source-list"><summary>查看出处</summary>${citations.map(citationHTML).join('')}</details>`;
    }
    if (replacementData && !replacementData.result && full) answer.innerHTML = mdLite(full);
    if (validation?.ok === false && !replacementData?.result) result.insertAdjacentHTML('beforeend', validationTags(validation));
    const plan = schedule ? {
      curriculum_id: schedule.curriculum_id, target_semester: schedule.target_semester,
      budget: schedule.budget, mode: schedule.mode,
      excluded_slots: schedule.excluded_slots || [], excluded_days: schedule.excluded_days || [],
      day_slots: schedule.day_slots || {}, preferred_slots: schedule.preferred_slots || [],
    } : undefined;
    state.aiHistory.push({ role: 'assistant', content: full, intent, plan });
    if (state.aiHistory.length > 12) state.aiHistory = state.aiHistory.slice(-12);
    state.aiLogItems.push({ role: 'assistant', text: full, validation, steps: doneSteps, model: doneModel, citations });
    if (state.aiLogItems.length > 16) state.aiLogItems = state.aiLogItems.slice(-16);
    saveAIMessages();
  } catch (err) {
    if (err && err.name === 'AbortError') {
      aborted = true;
      wait.hidden = true;
      if (!full) answer.innerHTML = '<p class="muted">已停止生成。</p>';
      else answer.insertAdjacentHTML('beforeend', '<p class="muted" style="font-size:11px">（已手动停止生成）</p>');
    } else {
      answer.innerHTML = `<div class="ai-error">${icon('alert', '', 14)}${esc(err.message || 'AI 请求失败')}</div>
        <div class="ai-error-actions">
          <button type="button" class="btn small" data-ai-retry>重试</button>
          <button type="button" class="btn small ghost" data-ai-fallback>改用方案卡生成</button>
        </div>`;
      wait.hidden = true;
      $('[data-ai-retry]', answer)?.addEventListener('click', () => { shell.remove(); sendAI(text); });
      $('[data-ai-fallback]', answer)?.addEventListener('click', () => {
        closeAI();
        document.querySelector('.nav-item[data-nav="plan"]')?.click();
        setTimeout(() => $('#plan-generate')?.focus(), 150);
      });
    }
  } finally {
    if (log.isConnected) state.aiBusy = false;
    if (state.aiAbort === controller) state.aiAbort = null;
    if (sendBtn) {
      sendBtn.disabled = false;
      sendBtn.classList.remove('stopping');
      sendBtn.setAttribute('aria-label', '发送');
      sendBtn.innerHTML = icon('send', '', 17);
    }
    if (!aborted) log.scrollTop = log.scrollHeight;
  }
}

function applyAISuggestedPlan(params) {
  if (!params) return;
  if (params.target_semester) state.targetSemester = Number(params.target_semester) || state.targetSemester;
  if (params.budget) state.budget = Math.max(6, Math.min(30, Number(params.budget) || state.budget));
  if (params.mode && state.meta?.modes?.[params.mode]) state.planMode = params.mode;
  setPlannerTime(params);
  closeAI();
  if (state.view !== 'dashboard') {
    navigate('dashboard', 'student');
  } else {
    renderDashboard();
  }
  toast('已将 AI 解析出的排课条件同步到方案卡');
  setTimeout(() => {
    $('#plan-card')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    setTimeout(() => $('#plan-generate')?.focus({ preventScroll: true }), 260);
  }, 80);
}

/* ---------------------------------------------------------------- modal */
function openModal(html, opts = {}) {
  closeOnboardingTour({ markSeen: false });
  const root = $('#modal-root');
  root.returnFocus = opts.returnFocus;
  root.innerHTML = `<div class="modal-back" id="modal-back">
    <div class="modal" role="dialog" aria-modal="true" ${opts.labelId ? `aria-labelledby="${opts.labelId}"` : ''} style="${opts.wide ? 'width:min(860px,100%)' : ''}">${html}</div>
  </div>`;
  const back = $('#modal-back');
  back.addEventListener('click', e => { if (e.target === back) closeModal(); });
  $$('[data-close]', back).forEach(b => b.addEventListener('click', closeModal));
  document.addEventListener('keydown', modalEsc);
}
function closeModal() {
  const root = $('#modal-root');
  if (root) {
    root.innerHTML = '';
    root.returnFocus?.focus({ preventScroll: true });
    root.returnFocus = null;
  }
  document.removeEventListener('keydown', modalEsc);
}
function modalEsc(e) { if (e.key === 'Escape') closeModal(); }

/* ---------------------------------------------------------------- admin entry */
async function renderAdminView() {
  const view = $('#view');
  if (!view) return;
  if (state.view === 'overview') return renderAdminOverview();
  if (state.view === 'courses') return renderAdminCourses();
  if (state.view === 'plans') return renderAdminPlans();
  if (state.view === 'reviews') return renderAdminReviews();
  if (state.view === 'users') return renderAdminUsers();
  if (state.view === 'ai') return renderAdminAI();
  if (state.view === 'audit') return renderAdminAudit();
  view.innerHTML = errorHTML(new Error('未知管理页面'));
}
function setPendingCount(n) {
  const el = $('#pending-count');
  if (el) el.textContent = n;
}
function adminLoading(text) {
  const view = $('#view');
  if (view) view.innerHTML = loadingHTML(text);
}

async function renderAdminOverview() {
  const view = $('#view');
  adminLoading('正在汇总课程库与审核队列…');
  try {
    const out = await api('/api/admin/overview');
    setPendingCount(out.stats.pending_reviews);
    const maxCourses = Math.max(1, ...out.by_college.map(c => c.courses));
    const statusBadge = s => s === 'approved' ? '<span class="badge green">已通过</span>'
      : s === 'rejected' ? '<span class="badge red">已驳回</span>' : '<span class="badge gold">待审</span>';
    view.innerHTML = `
    <div class="admin-stat-grid">
      <div class="admin-stat"><div class="label">培养方案</div><strong>${out.stats.curricula}</strong><small>覆盖 ${out.by_college.length} 个学院</small></div>
      <div class="admin-stat"><div class="label">课程记录</div><strong>${out.stats.courses}</strong><small>含跨方案分年级记录</small></div>
      <div class="admin-stat"><div class="label">口径完全自洽</div><strong>${out.stats.verified}</strong><small>无汇总矛盾条目</small></div>
      <div class="admin-stat"><div class="label">含官方口径备注</div><strong>${out.stats.needs_review}</strong><small>保留原文差异说明</small></div>
      <div class="admin-stat"><div class="label">待审口碑</div><strong>${out.stats.pending_reviews}</strong><small>审核通过后才展示</small></div>
      <div class="admin-stat"><div class="label">演示学生</div><strong>${out.stats.students}</strong><small>预留统一身份认证位</small></div>
    </div>
    <div class="admin-grid">
      <div class="admin-col-main">
        <section class="card">
          <div class="card-head"><div><h3>各学院课程记录</h3><p>按培养方案课程表统计，不是教务实时开课数</p></div><a class="btn ghost small" data-goto="courses">课程库 ${icon('arrow')}</a></div>
          <div class="bar-chart">
            ${out.by_college.map(c => `<div class="bar-row"><span>${esc(c.college)}</span><div class="track"><i style="width:${Math.round(c.courses / maxCourses * 100)}%"></i></div><span class="val">${c.courses}</span></div>`).join('')}
          </div>
          <div class="divider"></div>
          <div class="note-list" style="margin:0">
            <div class="alert info" style="margin:0">${icon('info')}<div>课程库按“学院 + 专业 + 年级”区分方案。同一门课出现在多个方案时，会保留为多条记录，便于分别核对来源页码。</div></div>
          </div>
        </section>
        <section class="card">
          <div class="card-head"><div><h3>培养方案与口径总览</h3><p>全量结构化方案的学分与核对状态</p></div><a class="btn ghost small" data-goto="plans">方案管理 ${icon('arrow')}</a></div>
          <div class="admin-mini-list">
            ${(out.curricula_summary || []).slice(0, 5).map(p => `<div class="admin-mini-row">
              <div><b>${esc(p.major)}</b><small>${esc(p.college)} · ${p.year} 级 · ${p.total_credits} 学分 · ${p.course_count} 门记录</small></div>
              <span class="badge ${p.status === 'verified' ? 'green' : 'warn'}">${p.status === 'verified' ? '口径自洽' : `含 ${p.note_count || 1} 项备注`}</span>
            </div>`).join('')}
          </div>
        </section>
        ${out.ai ? `<section class="card">
          <div class="card-head"><div><h3>AI Agent 运行与防幻觉健康</h3><p>在线模型只组织语言，事实与页码经四项确定性校验</p></div><a class="btn ghost small" data-goto="ai">AI 运行台 ${icon('arrow')}</a></div>
          <div class="admin-ai-kpis">
            <div class="ai-kpi"><span>当前模式</span><strong>${out.ai.configured ? esc(out.ai.model || '在线模型') : '本地规则'}</strong><small>${out.ai.enabled ? '已启用学生端问答' : '已暂停'}</small></div>
            <div class="ai-kpi"><span>四项校验通过率</span><strong>${Math.round((out.ai.success_rate ?? 1) * 100)}%</strong><small>累计 ${out.ai.total_calls || 0} 次调用</small></div>
            <div class="ai-kpi"><span>确定性回归评测</span><strong>${out.ai.last_eval ? `${out.ai.last_eval.passed}/${out.ai.last_eval.total}` : '就绪'}</strong><small>${out.ai.last_eval ? out.ai.last_eval.time : '10 题覆盖 4 学院'}</small></div>
          </div>
        </section>` : ''}
      </div>
      <div>
        <section class="card">
          <div class="card-head"><div><h3>审核队列</h3><p>最近 5 条演示口碑</p></div><a class="btn ghost small" data-goto="reviews">全部 ${icon('arrow')}</a></div>
          ${out.reviews.length ? out.reviews.map(r => `<div class="review-row">
            <div><span class="stars">${'★'.repeat(r.rating)}${'☆'.repeat(5 - r.rating)}</span></div>
            <div><div class="rc">${esc(r.course)}</div><div class="rt">${esc(r.content).slice(0, 42)}${r.content.length > 42 ? '…' : ''}</div></div>
            ${statusBadge(r.status)}
          </div>`).join('') : `<div class="empty"><p>暂无口碑</p></div>`}
        </section>
        <section class="card" style="margin-top:14px">
          <div class="card-head"><div><h3>最近操作</h3><p>管理员写操作全部留痕</p></div><a class="btn ghost small" data-goto="audit">日志 ${icon('arrow')}</a></div>
          ${out.recent_audit.length ? out.recent_audit.slice(0, 4).map(a => `<div class="tl-item"><span class="tl-dot"></span><div><div class="t">${esc(a.time)}</div><div class="a">${esc(a.action)}</div><div class="d">${esc(a.actor)} · ${esc(a.detail)}</div></div></div>`).join('') : `<div class="empty"><p>暂无操作</p></div>`}
        </section>
      </div>
    </div>`;
    $$('[data-goto]', view).forEach(b => b.addEventListener('click', () => navigate(b.dataset.goto, 'admin')));
  } catch (e) { view.innerHTML = errorHTML(e); }
}

/* ---------------------------------------------------------------- admin courses */
async function ensureAdminCurricula() {
  if (!state.adminCurricula.length) {
    const out = await api('/api/admin/curricula');
    state.adminCurricula = out.curricula;
  }
  return state.adminCurricula;
}
async function renderAdminCourses() {
  const view = $('#view');
  adminLoading('正在读取课程库…');
  try {
    await ensureAdminCurricula();
    const out = await api('/api/admin/courses');
    state.adminCourses = out.courses;
    const colleges = [...new Set(state.adminCourses.map(c => c.college))];
    view.innerHTML = `
    <div class="alert info" style="margin-top:18px">${icon('shield')}<div><b>课程库是“培养方案课程表”的管理后台。</b>新增/修改会写入本地 ${ '<code>data/real/admin_state.json</code>' } 并记录审计日志；不改动官方 PDF 原件。</div></div>
    <section class="section">
      <div class="section-head"><div><h2>课程记录</h2><p>共 ${out.total} 条；同一课程在不同方案中分别计数。</p></div><button class="btn small" id="add-course">${icon('plus')}新增课程</button></div>
      <div class="table-toolbar">
        <div class="search">${icon('search')}<input id="admin-course-search" placeholder="搜索课程名 / 专业 / 类别…" value="${esc(state.adminCourseQuery)}"></div>
        <select class="toolbar-select" id="admin-college-filter"><option value="">全部学院</option>${colleges.map(c => `<option ${state.adminCollege === c ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select>
        <span class="table-count" id="admin-course-count"></span>
      </div>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>课程名称</th><th>学院 / 专业</th><th>官方类别</th><th>学分</th><th>学时</th><th>建议学期</th><th>状态</th><th>操作</th></tr></thead>
        <tbody id="admin-course-tbody"></tbody>
      </table>
      <div id="admin-course-pager"></div>
      </div>
    </section>`;
    $('#add-course').addEventListener('click', () => openCourseEditor());
    $('#admin-course-search').addEventListener('input', e => { state.adminCourseQuery = e.target.value.trim(); state.adminCoursePage = 1; renderAdminCourseRows(); });
    $('#admin-college-filter').addEventListener('change', e => { state.adminCollege = e.target.value; state.adminCoursePage = 1; renderAdminCourseRows(); });
    renderAdminCourseRows();
  } catch (e) { view.innerHTML = errorHTML(e); }
}
function renderAdminCourseRows() {
  const q = state.adminCourseQuery.toLowerCase();
  const rows = state.adminCourses.filter(c => {
    if (state.adminCollege && c.college !== state.adminCollege) return false;
    if (q && !(`${c.name} ${c.major} ${c.category_name}`.toLowerCase().includes(q))) return false;
    return true;
  });
  const tbody = $('#admin-course-tbody');
  if (!tbody) return;
  const size = state.adminCoursePageSize || 40;
  const pages = Math.max(1, Math.ceil(rows.length / size));
  if (state.adminCoursePage > pages) state.adminCoursePage = pages;
  if (state.adminCoursePage < 1) state.adminCoursePage = 1;
  const start = (state.adminCoursePage - 1) * size;
  const pageRows = rows.slice(start, start + size);
  tbody.innerHTML = rows.length ? pageRows.map(c => `<tr>
    <td><div class="course-name">${esc(c.name)}</div><div class="sub">${c.custom ? '管理员新增' : 'PDF p.' + (c.source_page || '—')} · ${esc(c.key)}</div></td>
    <td>${esc(c.college)}<div class="sub">${esc(c.major)} · ${c.year} 级</div></td>
    <td>${esc(c.category_name)}</td>
    <td class="num">${fmt(c.credits)}</td>
    <td class="num">${fmt(c.hours)}</td>
    <td>${semesterText(c.semesters)}</td>
    <td><span class="badge ${c.plan_status === 'verified' ? 'green' : 'warn'}">${esc(c.plan_status_label)}</span></td>
    <td><div class="admin-table-actions">
      <button class="btn ghost small" data-edit="${esc(c.key)}" title="编辑">${icon('edit')}</button>
      <button class="btn ghost small" data-del="${esc(c.key)}" title="删除">${icon('trash')}</button>
    </div></td>
  </tr>`).join('') : `<tr><td colspan="8"><div class="empty">${icon('search')}<p>没有匹配的课程</p></div></td></tr>`;
  $('#admin-course-count').textContent = `筛选 ${rows.length} / ${state.adminCourses.length} 条`;
  const pager = $('#admin-course-pager');
  if (pager) {
    pager.innerHTML = rows.length > size ? `
      <div class="pager">
        <span class="pager-info">第 ${state.adminCoursePage} / ${pages} 页 · 本页 ${pageRows.length} 条</span>
        <div class="pager-actions">
          <button class="btn ghost small" id="admin-prev" ${state.adminCoursePage <= 1 ? 'disabled' : ''}>上一页</button>
          <button class="btn ghost small" id="admin-next" ${state.adminCoursePage >= pages ? 'disabled' : ''}>下一页</button>
        </div>
      </div>` : '';
    const prev = $('#admin-prev'), next = $('#admin-next');
    if (prev) prev.addEventListener('click', () => { state.adminCoursePage--; renderAdminCourseRows(); });
    if (next) next.addEventListener('click', () => { state.adminCoursePage++; renderAdminCourseRows(); });
  }
  $$('[data-edit]', tbody).forEach(b => b.addEventListener('click', () => {
    const row = state.adminCourses.find(c => c.key === b.dataset.edit);
    if (row) openCourseEditor(row);
  }));
  $$('[data-del]', tbody).forEach(b => b.addEventListener('click', () => {
    const row = state.adminCourses.find(c => c.key === b.dataset.del);
    if (row) confirmDeleteCourse(row);
  }));
}
function openCourseEditor(row = null) {
  const curricula = state.adminCurricula;
  const isEdit = !!row;
  const selectedCur = row ? curricula.find(c => c.id === row.curriculum_id) : curricula[0];
  const cats = selectedCur ? selectedCur.categories : [];
  const firstSem = row && row.semesters && row.semesters.length ? row.semesters[0] : 6;
  openModal(`
    <h3>${isEdit ? '编辑课程记录' : '新增课程记录'}</h3>
    <p class="sub">${isEdit ? '课程 ID 与所属方案不可改；修改会写入管理状态并留痕。' : '新增记录仅用于演示管理流程，不会自动变成官方培养方案内容。'}</p>
    <form id="course-form">
      <div class="form-grid">
        <div class="field full"><label>培养方案</label><select id="cf-curriculum" ${isEdit ? 'disabled' : ''}>${curricula.map(c => `<option value="${esc(c.id)}" ${selectedCur && c.id === selectedCur.id ? 'selected' : ''}>${esc(c.college)} · ${esc(c.major)}（${c.year}）</option>`).join('')}</select></div>
        <div class="field full"><label>官方课程类别</label><select id="cf-category" ${isEdit ? 'disabled' : ''}>${cats.map(c => `<option value="${esc(c.id)}" ${row && row.category_id === c.id ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</select></div>
        <div class="field full"><label>课程名称</label><input id="cf-name" required value="${esc(row ? row.name : '')}" placeholder="例如：信息组织"></div>
        <div class="field"><label>学分</label><input id="cf-credits" type="number" min="0.5" max="10" step="0.5" required value="${row ? row.credits : 2}"></div>
        <div class="field"><label>学时</label><input id="cf-hours" type="number" min="8" max="400" step="8" required value="${row ? row.hours : 32}"></div>
        <div class="field"><label>建议学期</label><input id="cf-semester" type="number" min="1" max="8" required value="${firstSem}"></div>
        <div class="field"><label>课程属性</label><select id="cf-required" ${isEdit ? 'disabled' : ''}><option value="false" ${row && row.required ? '' : 'selected'}>选修 / 模块</option><option value="true" ${row && row.required ? 'selected' : ''}>必修</option></select></div>
        <div class="field full"><label>备注</label><input id="cf-note" value="${esc(row ? (row.note || '') : '管理员新增课程')}" placeholder="数据来源或说明"></div>
      </div>
      <div class="modal-actions"><button type="button" class="btn ghost" data-close>取消</button><button type="submit" class="btn" id="cf-submit">${isEdit ? '保存修改' : '新增课程'}</button></div>
    </form>`);
  const curSel = $('#cf-curriculum');
  if (curSel && !isEdit) curSel.addEventListener('change', () => {
    const cur = curricula.find(c => c.id === curSel.value);
    $('#cf-category').innerHTML = (cur ? cur.categories : []).map(c => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('');
  });
  $('#course-form').addEventListener('submit', async e => {
    e.preventDefault();
    const btn = $('#cf-submit');
    btn.disabled = true;
    const payload = {
      curriculum_id: row ? row.curriculum_id : curSel.value,
      category_id: row ? row.category_id : $('#cf-category').value,
      name: $('#cf-name').value.trim(), credits: Number($('#cf-credits').value),
      hours: Number($('#cf-hours').value), semester: Number($('#cf-semester').value),
      required: row ? row.required : $('#cf-required').value === 'true',
      note: $('#cf-note').value.trim(),
    };
    try {
      if (isEdit) {
        await api('/api/admin/courses/' + encodeURIComponent(row.key), { method: 'PUT', body: {
          name: payload.name, credits: payload.credits, hours: payload.hours,
          semesters: [payload.semester], note: payload.note,
        }});
        toast('课程已更新');
      } else {
        await api('/api/admin/courses', { method: 'POST', body: payload });
        toast('课程已新增');
      }
      closeModal();
      await renderAdminCourses();
      await refreshPendingCount();
    } catch (err) { toast(err.message, true); btn.disabled = false; }
  });
}
function confirmDeleteCourse(row) {
  openModal(`
    <h3>删除课程记录？</h3>
    <p class="sub">${esc(row.college)} · ${esc(row.major)} · ${esc(row.name)}</p>
    <div class="alert warn">${icon('alert')}<div>删除只影响本演示系统的课程库，不会修改学院官网 PDF。记录会写入审计日志。</div></div>
    <div class="modal-actions"><button class="btn ghost" data-close>取消</button><button class="btn danger" id="confirm-del">${icon('trash')}确认删除</button></div>`);
  $('#confirm-del').addEventListener('click', async () => {
    try {
      await api('/api/admin/courses/' + encodeURIComponent(row.key), { method: 'DELETE' });
      closeModal(); toast('课程已删除');
      await renderAdminCourses(); await refreshPendingCount();
    } catch (e) { toast(e.message, true); }
  });
}

/* ---------------------------------------------------------------- admin plans */
async function renderAdminPlans() {
  const view = $('#view');
  adminLoading('正在读取培养方案版本…');
  try {
    const out = await api('/api/admin/curricula');
    state.adminCurricula = out.curricula;
    view.innerHTML = `
    <div class="alert info" style="margin-top:18px">${icon('file')}<div><b>这里管理“核对状态”，不是改官方培养方案。</b>课程学分与分类仍来自 PDF 原件；发现口径矛盾时保留原文并标记“待核实”。</div></div>
    <section class="section" style="margin-top:16px">
      ${out.curricula.map(c => `<article class="curriculum-admin-card">
        <div>
          <div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap"><h3>${esc(c.college)} · ${esc(c.major)}</h3><span class="badge ${c.status === 'verified' ? 'green' : 'warn'}">${esc(c.status_label)}</span><span class="badge gray">${c.year} 级</span></div>
          <div class="meta"><span>${esc(c.degree)}</span><span>总学分 ${c.total_credits}</span><span>${c.course_count} 门课程</span><span>${c.categories.length} 个官方类别</span></div>
          <div class="cat-chips">${c.categories.map(x => `<span class="chip">${esc(x.name)} ${fmt(x.required)}</span>`).join('')}</div>
          <div class="url" style="font-family:var(--mono);font-size:9.5px;color:var(--muted);word-break:break-all;margin-top:9px">${esc(c.source.url)}<br>${esc(c.source.attachment)} · ${esc(c.source.pages)} · 发布 ${esc(c.source.published)}</div>
          ${c.notes && c.notes.length ? `<div style="margin-top:9px">${c.notes.map(n => `<div class="alert ${n.level === 'warn' ? 'warn' : 'info'}" style="margin-top:6px">${icon(n.level === 'warn' ? 'alert' : 'info')}<div>${esc(n.text)}</div></div>`).join('')}</div>` : ''}
        </div>
        <div class="side">
          <a class="btn ghost small" href="${esc(c.source.url)}" target="_blank" rel="noopener">${icon('link')}官网</a>
          <a class="btn ghost small" href="/api/source/pdf/${encodeURIComponent(c.source.pdf)}" target="_blank" rel="noopener">${icon('file')}PDF</a>
          <button class="btn small" data-plan="${esc(c.id)}" data-status="${c.status === 'verified' ? 'needs_review' : 'verified'}">${c.status === 'verified' ? '标记待核实' : '标记已核对'}</button>
        </div>
      </article>`).join('')}
    </section>`;
    $$('[data-plan]', view).forEach(b => b.addEventListener('click', async () => {
      try {
        const r = await api('/api/admin/curricula/' + encodeURIComponent(b.dataset.plan), { method: 'PUT', body: { status: b.dataset.status } });
        toast(`方案状态已改为“${r.status_label}”`);
        await renderAdminPlans();
      } catch (e) { toast(e.message, true); }
    }));
  } catch (e) { view.innerHTML = errorHTML(e); }
}

/* ---------------------------------------------------------------- admin reviews */
async function renderAdminReviews() {
  const view = $('#view');
  adminLoading('正在读取口碑审核队列…');
  try {
    const out = await api('/api/admin/reviews');
    const counts = { pending: 0, approved: 0, rejected: 0 };
    out.reviews.forEach(r => counts[r.status] = (counts[r.status] || 0) + 1);
    setPendingCount(counts.pending);
    const badge = s => s === 'approved' ? '<span class="badge green">已通过</span>' : s === 'rejected' ? '<span class="badge red">已驳回</span>' : '<span class="badge gold">待审</span>';
    view.innerHTML = `
    <div class="alert warn" style="margin-top:18px">${icon('alert')}<div><b>演示口碑审核：</b>全部内容为模拟数据。只有“已通过”的口碑会出现在学生端，体现审核流程而不是真实评价。</div></div>
    <div class="stat-row" style="grid-template-columns:repeat(3,1fr)">
      <div class="stat"><div class="label">待审核</div><strong>${counts.pending}</strong><small>需要管理员处理</small></div>
      <div class="stat"><div class="label">已通过</div><strong>${counts.approved}</strong><small>学生端可见</small></div>
      <div class="stat"><div class="label">已驳回</div><strong>${counts.rejected}</strong><small>学生端不可见</small></div>
    </div>
    <section class="section">
      <div class="section-head"><div><h2>全部口碑</h2><p>按发布时间倒序；操作立即生效并写入审计日志。</p></div><span class="badge gray">${out.reviews.length} 条</span></div>
      ${out.reviews.map(r => `<article class="review-admin-row" style="display:grid;grid-template-columns:1fr auto;gap:14px;padding:15px 0;border-bottom:1px solid var(--line)">
        <div>
          <div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap"><b style="font-size:13px">${esc(r.course)}</b>${badge(r.status)}<span class="stars">${'★'.repeat(r.rating)}${'☆'.repeat(5 - r.rating)}</span></div>
          <p style="font-size:11.5px;color:#4d5a52;line-height:1.7;margin-top:7px">${esc(r.content)}</p>
          <div class="tiny muted" style="margin-top:6px">${esc(r.author)} · ${esc(r.created)} · 内部 ID ${esc(r.id)}</div>
        </div>
        <div style="display:flex;gap:5px;align-items:center;flex-wrap:wrap;justify-content:flex-end">
          ${r.status !== 'approved' ? `<button class="btn small" data-rv="${esc(r.id)}" data-st="approved">${icon('check')}通过</button>` : ''}
          ${r.status !== 'pending' ? `<button class="btn ghost small" data-rv="${esc(r.id)}" data-st="pending">待审</button>` : ''}
          ${r.status !== 'rejected' ? `<button class="btn ghost small" data-rv="${esc(r.id)}" data-st="rejected">驳回</button>` : ''}
        </div>
      </article>`).join('')}
    </section>`;
    $$('[data-rv]', view).forEach(b => b.addEventListener('click', async () => {
      try {
        await api('/api/admin/reviews/' + encodeURIComponent(b.dataset.rv) + '/status', { method: 'POST', body: { status: b.dataset.st } });
        toast('审核状态已更新');
        await renderAdminReviews();
      } catch (e) { toast(e.message, true); }
    }));
  } catch (e) { view.innerHTML = errorHTML(e); }
}

/* ---------------------------------------------------------------- admin AI */
async function renderAdminAI() {
  const view = $('#view');
  adminLoading('正在读取 Agent 运行状态…');
  try {
    const [status, logOut] = await Promise.all([api('/api/admin/ai/status'), api('/api/admin/ai/logs')]);
    const logs = logOut.logs || [];
    view.innerHTML = `
    <section class="ai-admin-hero glass">
      <div>
        <div class="folio">Agent runtime · 不显示任何密钥</div>
        <h2>${icon('spark', '', 22)}珞珈 AI 运行状态</h2>
        <p>${esc(status.label)}。模型只负责组织语言；学分缺口、排课与引用由确定性工具计算，输出再经课程名、页码与数值四项一致性校验。</p>
        <div class="ai-tool-row">${(status.tools || []).map(t => `<span class="tool-chip">${esc(t)}</span>`).join('')}</div>
      </div>
      <div class="ai-admin-kpis">
        <div class="ai-kpi"><span>运行模式</span><strong>${status.mode === 'local' ? '本地 Agent' : '在线模型'}</strong><small>${esc(status.model || '')}</small></div>
        <div class="ai-kpi"><span>累计调用</span><strong>${status.total_calls || 0}</strong><small>本次服务进程内</small></div>
        <div class="ai-kpi"><span>校验通过率</span><strong>${Math.round((status.success_rate || 1) * 100)}%</strong><small>引用与课程名校验</small></div>
        <div class="ai-kpi"><span>助手开关</span><strong>${status.enabled ? '已启用' : '已暂停'}</strong><small>学生端 /api/ai/chat</small></div>
      </div>
    </section>
    <div class="admin-grid" style="margin-top:16px">
      <section class="card glass-light">
        <div class="card-head"><div><h3>模型接入与免费预设</h3><p>支持武大公共池（12.7 赛后停用）、智谱/硅基流动免费 Key 与本机 Ollama 零 Key 热切换；未配置或公池停用后自动回退本地确定性引擎，留空保存不覆盖已存 Key。</p></div>
          <span class="badge ${status.configured ? 'green' : 'warn'}">${status.configured ? '已配置在线模型' : '未配置在线模型'}</span></div>
        <div class="kv-list">
          <div class="kv"><span>MODEL_BASE_URL</span><b>${status.base_url_set ? esc(status.base_url || '已设置') : '未设置'}</b></div>
          <div class="kv"><span>MODEL_API_KEY</span><b>${status.key_set ? `已设置（${esc(status.key_hint || '不回显')}）` : '未设置'}</b></div>
          <div class="kv"><span>MODEL_NAME</span><b>${esc(status.model || 'local-rule-agent')}</b></div>
          <div class="kv"><span>回退策略</span><b>在线模型失败 / 引用校验失败 → 本地 Agent</b></div>
        </div>
        <div class="ai-preset-row" id="ai-preset-row">
          ${(status.presets || []).map(p => `<button type="button" class="btn ghost small ai-preset-btn ${status.preset === p.id ? 'active' : ''}" data-preset="${esc(p.id)}" title="${esc(p.hint)}">${esc(p.name)}</button>`).join('')}
        </div>
        <form id="ai-config-form" class="ai-config-form">
          <div class="ai-config-grid">
            <label class="field"><span>Base URL</span><input id="ai-cfg-url" value="${esc(status.base_url || '')}" placeholder="https://open.bigmodel.cn/api/paas/v4"></label>
            <label class="field"><span>模型名称</span><input id="ai-cfg-model" value="${esc(status.model === 'local-rule-agent' ? '' : (status.model || ''))}" placeholder="glm-4-flash"></label>
            <label class="field"><span>接口协议</span><select id="ai-cfg-wire">
              <option value="chat_completions" ${status.wire_api !== 'responses' ? 'selected' : ''}>OpenAI Chat Completions (/chat/completions)</option>
              <option value="responses" ${status.wire_api === 'responses' ? 'selected' : ''}>Responses API (/responses)</option>
            </select></label>
            <label class="field"><span>API Key（本机 Ollama 可留空）</span><input id="ai-cfg-key" type="password" autocomplete="new-password" placeholder="${status.key_set ? '已设置（留空保留原 Key）' : '粘贴免费 API Key'}"></label>
          </div>
          <div class="admin-actions" style="margin-top:10px">
            <button type="submit" class="btn small" id="ai-cfg-save">${icon('check')}保存配置</button>
            <button type="button" class="btn ghost small" id="ai-cfg-test">${icon('spark')}测试连接</button>
            <button type="button" class="btn ghost small" id="ai-cfg-local">恢复本地规则模式</button>
          </div>
          <div id="ai-cfg-status" class="ai-cfg-status" role="status" aria-live="polite"></div>
          <p class="tiny" style="margin-top:8px;color:var(--muted)">密钥仅保存在本机 <code>data/real/ai_config.json</code>（或云端环境变量 <code>MODEL_BASE_URL / MODEL_API_KEY / MODEL_NAME</code>），对外分享源码切勿包含本地配置文件；12.7 公池停用后不配置 Key 亦可零报错运行本地确定性规则引擎。</p>
        </form>
        <div class="divider"></div>
        <div class="admin-actions">
          <button class="btn ${status.enabled ? 'ghost' : ''} small" id="ai-toggle">${icon(status.enabled ? 'x' : 'check')}${status.enabled ? '暂停 AI 助手' : '启用 AI 助手'}</button>
          <button class="btn small" id="ai-eval-btn">${icon('target')}运行 10 题评测</button>
        </div>
        <div id="ai-eval-result" class="ai-eval-box">${status.last_eval ? `<div class="ai-eval-head"><strong>${status.last_eval.passed} / ${status.last_eval.total}</strong><span class="badge ${status.last_eval.passed === status.last_eval.total ? 'green' : 'warn'}">${status.last_eval.passed === status.last_eval.total ? '上次评测全部通过' : '上次评测存在失败'}</span></div><div class="ai-eval-time">${esc(status.last_eval.time || '')}</div>` : ''}</div>
      </section>
      <section class="card glass-light">
        <div class="card-head"><div><h3>防御性设计</h3><p>为什么不让模型直接“编”培养方案。</p></div><span class="badge blue">Agent</span></div>
        <div class="guard-list">
          <div class="guard"><span class="guard-n">1</span><div><b>确定性数据层</b><p>661 条课程记录带官方类别、学分、学时、建议学期与 PDF 页码。</p></div></div>
          <div class="guard"><span class="guard-n">2</span><div><b>工具调用</b><p>先调 get_category_gaps / build_plan / get_course_source，再生成解释。</p></div></div>
          <div class="guard"><span class="guard-n">3</span><div><b>四项输出校验</b><p>课程名存在、页码存在、页码含该课程、学分数值一致；任一失败自动回退本地回答。</p></div></div>
          <div class="guard"><span class="guard-n">4</span><div><b>边界声明</b><p>不计算加权平均、不预测给分、不做成绩替换；重修按官方 60 分规则说明。</p></div></div>
        </div>
      </section>
    </div>
    <section class="section">
      <div class="section-head"><div><h2>最近 Agent 调用</h2><p>问题、意图、工具轨迹、耗时、引用数与校验结果；最多显示 50 条。</p></div><span class="badge gray">${logs.length} 条</span></div>
      <div class="table-wrap glass-light"><table class="data ai-log-table">
        <thead><tr><th>时间</th><th>问题</th><th>意图</th><th>工具</th><th>引用</th><th>校验</th><th>耗时</th></tr></thead>
        <tbody>${logs.length ? logs.map(l => `<tr>
          <td class="mono sub">${esc(l.time || '')}</td>
          <td><div class="course-name">${esc((l.question || '').slice(0, 46))}${(l.question || '').length > 46 ? '…' : ''}</div><div class="sub">${esc(l.curriculum || '')}</div></td>
          <td><span class="badge blue">${esc(l.intent || '-')}</span></td>
          <td class="sub">${(l.tools || []).map(t => `<span class="tool-chip mini">${esc(t)}</span>`).join('') || '—'}</td>
          <td class="num">${l.citations || 0}</td>
          <td><span class="badge ${l.ok ? 'green' : 'warn'}">${l.ok ? '通过' : '回退'}</span>${validationTags(l.validation)}</td>
          <td class="mono sub">${l.latency_ms || 0} ms</td>
        </tr>`).join('') : `<tr><td colspan="7"><div class="empty">${icon('spark')}<p>还没有调用。打开学生端右下角的珞珈 AI 提问后，这里会出现工具轨迹。</p></div></td></tr>`}</tbody>
      </table></div>
    </section>`;
    let selectedPreset = status.preset || '';
    const cfgStatus = $('#ai-cfg-status');
    $$('.ai-preset-btn', view).forEach(btn => btn.addEventListener('click', () => {
      const preset = (status.presets || []).find(x => x.id === btn.dataset.preset);
      if (!preset) return;
      selectedPreset = preset.id;
      $('#ai-cfg-url').value = preset.base_url;
      $('#ai-cfg-model').value = preset.model;
      $('#ai-cfg-wire').value = preset.wire_api || 'chat_completions';
      $$('.ai-preset-btn', view).forEach(x => x.classList.toggle('active', x === btn));
      if (cfgStatus) cfgStatus.innerHTML = `<span class="sub">${esc(preset.hint || '')}</span>`;
    }));
    $('#ai-config-form')?.addEventListener('submit', async e => {
      e.preventDefault();
      const saveBtn = $('#ai-cfg-save');
      if (saveBtn) saveBtn.disabled = true;
      try {
        const next = await api('/api/admin/ai/config', { method: 'POST', body: {
          preset: selectedPreset,
          base_url: $('#ai-cfg-url').value.trim(),
          model: $('#ai-cfg-model').value.trim(),
          wire_api: $('#ai-cfg-wire').value,
          api_key: $('#ai-cfg-key').value.trim(),
        }});
        toast(`已保存模型配置：${next.model}`);
        await renderAdminAI();
      } catch (err) {
        if (cfgStatus) cfgStatus.innerHTML = `<div class="ai-error">${esc(err.message)}</div>`;
        if (saveBtn) saveBtn.disabled = false;
      }
    });
    $('#ai-cfg-test')?.addEventListener('click', async () => {
      const testBtn = $('#ai-cfg-test');
      if (testBtn) testBtn.disabled = true;
      if (cfgStatus) cfgStatus.innerHTML = '<div class="ai-thinking"><i></i><i></i><i></i>正在测试模型连通性…</div>';
      try {
        const r = await api('/api/admin/ai/test', { method: 'POST', body: {
          base_url: $('#ai-cfg-url').value.trim(),
          model: $('#ai-cfg-model').value.trim(),
          wire_api: $('#ai-cfg-wire').value,
          api_key: $('#ai-cfg-key').value.trim(),
        }});
        if (cfgStatus) {
          cfgStatus.innerHTML = r.ok
            ? `<div class="alert info" style="margin:6px 0 0">${icon('check')}<div>连接成功（${r.latency_ms} ms）· 模型 ${esc(r.model)} · 回复：${esc(r.reply_preview)}</div></div>`
            : `<div class="ai-error">${esc(r.error || '连接失败')}</div>`;
        }
      } catch (err) {
        if (cfgStatus) cfgStatus.innerHTML = `<div class="ai-error">${esc(err.message)}</div>`;
      } finally {
        if (testBtn) testBtn.disabled = false;
      }
    });
    $('#ai-cfg-local')?.addEventListener('click', async () => {
      try {
        await api('/api/admin/ai/config', { method: 'POST', body: { reset_local: true } });
        toast('已恢复本地规则 Agent 模式');
        await renderAdminAI();
      } catch (err) { toast(err.message, true); }
    });
    $('#ai-toggle').addEventListener('click', async () => {
      try {
        const out = await api('/api/admin/ai/toggle', { method: 'POST', body: { enabled: !status.enabled } });
        toast(out.enabled ? 'AI 助手已启用' : 'AI 助手已暂停');
        await renderAdminAI();
      } catch (e) { toast(e.message, true); }
    });
    $('#ai-eval-btn').addEventListener('click', async () => {
      const box = $('#ai-eval-result');
      box.innerHTML = `<div class="ai-thinking"><i></i><i></i><i></i>正在运行 10 题回归评测</div>`;
      try {
        const r = await api('/api/admin/ai/eval', { method: 'POST', body: {} });
        box.innerHTML = `<div class="ai-eval-head"><strong>${r.passed} / ${r.total}</strong><span class="badge ${r.passed === r.total ? 'green' : 'warn'}">${r.passed === r.total ? '全部通过' : '存在失败'}</span></div>
          <div class="ai-eval-list">${(r.results || []).map(x => `<div class="ai-eval-item ${x.ok ? 'ok' : 'bad'}">${icon(x.ok ? 'check' : 'x', '', 13)}<span>${esc(x.question)}<small class="sub" style="display:block">${esc((x.tools || []).join(' · ') || '无工具')}${x.validation && x.validation.ok === false ? ' · 校验失败' : ''}</small></span><em>${esc(x.got || x.intent || '')}</em>${validationTags(x.validation)}</div>`).join('')}</div>`;
      } catch (e) { box.innerHTML = `<div class="ai-error">${esc(e.message)}</div>`; }
    });
  } catch (e) { view.innerHTML = errorHTML(e); }
}

/* ---------------------------------------------------------------- admin audit */
async function renderAdminAudit() {
  const view = $('#view');
  adminLoading('正在读取审计日志…');
  try {
    const out = await api('/api/admin/audit');
    view.innerHTML = `
    <div class="alert info" style="margin-top:18px">${icon('shield')}<div><b>审计日志：</b>管理员的新增、修改、删除、方案状态与口碑审核操作都会留痕。时间显示为本机时间。</div></div>
    <section class="section">
      <div class="section-head"><div><h2>操作时间线</h2><p>最近 ${out.audit.length} 条记录</p></div><span class="badge gray">只读</span></div>
      <div class="timeline">
        ${out.audit.length ? out.audit.map(a => `<div class="tl-item"><span class="tl-dot"></span><div>
          <div class="t">${esc(a.time)} · ${esc(a.actor)}</div>
          <div class="a">${esc(a.action)}</div>
          <div class="d">目标：<span class="mono">${esc(a.target)}</span> · ${esc(a.detail)}</div>
        </div></div>`).join('') : `<div class="empty">${icon('shield')}<p>暂无操作记录</p></div>`}
      </div>
    </section>`;
  } catch (e) { view.innerHTML = errorHTML(e); }
}
async function renderAdminUsers() {
  const view = $('#view');
  adminLoading('正在读取演示账号…');
  try {
    const out = await api('/api/admin/users');
    view.innerHTML = `
    <div class="alert info" style="margin-top:18px">${icon('shield')}<div><b>账号边界：</b>${esc(out.notice)}</div></div>
    <div class="stat-row" style="grid-template-columns:repeat(3,1fr)">
      <div class="stat"><div class="label">学生账号</div><strong>${out.students.length}</strong><small>演示学号，非真实学籍</small></div>
      <div class="stat"><div class="label">管理员账号</div><strong>${out.admins.length}</strong><small>拥有写权限并留痕</small></div>
      <div class="stat"><div class="label">统一身份认证</div><strong style="font-size:18px;padding-top:6px">未接入</strong><small>比赛演示版</small></div>
    </div>
    <section class="section">
      <div class="section-head"><div><h2>学生账号</h2><p>学生只能读取培养方案、演示成绩单与已通过的口碑，不能调用管理员接口。</p></div><span class="badge gray">${out.students.length} 个</span></div>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>姓名</th><th>学号</th><th>学院</th><th>专业</th><th>年级</th><th>绑定方案</th><th>权限</th></tr></thead>
        <tbody>${out.students.map(u => `<tr>
          <td class="course-name">${esc(u.name)}</td><td class="mono">${esc(u.id)}</td>
          <td>${esc(u.college)}</td><td>${esc(u.major)}</td><td class="mono">${u.year}</td>
          <td class="mono sub">${esc(u.curriculum_id)}</td><td><span class="badge blue">只读学生</span></td>
        </tr>`).join('')}</tbody>
      </table></div>
    </section>
    <section class="section">
      <div class="section-head"><div><h2>管理员账号</h2><p>管理员的新增、修改、删除、方案状态与口碑审核操作均写入审计日志。</p></div><span class="badge gray">${out.admins.length} 个</span></div>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>姓名</th><th>账号</th><th>角色</th><th>权限范围</th></tr></thead>
        <tbody>${out.admins.map(u => `<tr>
          <td class="course-name">${esc(u.name)}</td><td class="mono">${esc(u.id)}</td>
          <td><span class="badge gold">系统管理员</span></td>
          <td class="sub">课程库 CRUD · 方案核对状态 · 口碑审核 · 审计日志</td>
        </tr>`).join('')}</tbody>
      </table></div>
    </section>
    <section class="section">
      <div class="section-head"><div><h2>接入真实身份认证时需要做什么</h2><p>当前只演示角色与权限边界，不伪造学校登录。</p></div></div>
      <div class="grid" style="grid-template-columns:repeat(3,minmax(0,1fr))">
        <div class="card flat"><h3 class="ledger-h">统一身份认证</h3><p class="muted small">对接学校 CAS / OAuth，学号与姓名由认证中心返回，不由前端输入决定。</p></div>
        <div class="card flat"><h3 class="ledger-h">教务数据授权</h3><p class="muted small">成绩单、在修课程、开课容量通过教务系统授权接口读取，替换当前演示数据。</p></div>
        <div class="card flat"><h3 class="ledger-h">管理员最小权限</h3><p class="muted small">课程库与方案版本分开授权；所有写操作保留操作者、时间、目标与变更字段。</p></div>
      </div>
    </section>`;
  } catch (e) { view.innerHTML = errorHTML(e); }
}
async function refreshPendingCount() {
  try {
    const out = await api('/api/admin/overview');
    setPendingCount(out.stats.pending_reviews);
  } catch (_) { }
}

/* ---------------------------------------------------------------- onboarding spotlight tour */
const TOUR_STORAGE_KEY = 'luojia_tour_session_seen';

function hasSeenTour() {
  try { return sessionStorage.getItem(TOUR_STORAGE_KEY) === '1'; } catch (_) { return false; }
}

function markTourSeen() {
  try { sessionStorage.setItem(TOUR_STORAGE_KEY, '1'); } catch (_) { }
}

function clearTourSeen() {
  try { sessionStorage.removeItem(TOUR_STORAGE_KEY); } catch (_) { }
}

function isTourTargetVisible(el) {
  if (!el) return false;
  const style = getComputedStyle(el);
  if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') return false;
  const r = el.getBoundingClientRect();
  return r.width > 0 && r.height > 0;
}

const ONBOARDING_STEPS = [
  {
    id: 'hero',
    tab: 'overview',
    selector: '.dash-hero.slim-hero',
    title: '一屏看清毕业总账与缺口',
    body: '已获、在修与还差学分按武大官方培养方案实时核算；点击右侧任意缺口项，可直接跳转补课试算。',
  },
  {
    id: 'semesters',
    tab: 'overview',
    selector: '#dash-viz .viz-card:last-child',
    fallback: '.dashboard-viz-fold',
    beforeShow: () => {
      const fold = $('.dashboard-viz-fold');
      if (fold && !fold.open) fold.open = true;
    },
    title: '8 学期负荷，点柱条看课程明细',
    body: '点击任意学期柱条即可展开该学期已修、在修与待修课程；虚线实时对齐你的排课学分上限。',
  },
  {
    id: 'planner',
    tab: 'planner',
    selector: '#official-timetable-box',
    fallback: '#plan-card',
    title: '看看这些课能不能排在一起',
    body: '可以先用模拟时段试排，也可以导入教务课表核对真实上课时间。排完后，在同类选修课里还能找替补。',
  },
  {
    id: 'try-course',
    tab: 'check',
    selector: '#course-check .card-head',
    fallback: '[data-dash-tab="check"]',
    title: '选这门课，能补几分？',
    body: '先试算一门选修课，看看修完后还差多少学分。你的课表和成绩都不会改变。',
  },
];

let tourSession = null;

function closeOnboardingTour({ markSeen = true } = {}) {
  if (markSeen) markTourSeen();
  const appShell = $('.app');
  if (appShell) appShell.inert = false;
  if (tourSession) {
    tourSession.stop.abort();
    tourSession.layer?.remove();
    tourSession = null;
  } else {
    $('#luojia-tour-layer')?.remove();
  }
}

function scheduleAutoTour({ force = false } = {}) {
  if (!force && hasSeenTour()) return;
  setTimeout(() => {
    if (!force && hasSeenTour()) return;
    if (state.user?.role !== 'student' || state.view !== 'dashboard' || state.dashTab !== 'overview') return;
    if ($('.credit-ring-stage') || $('dialog[open]') || $('#ai-layer.open') || $('#modal-back')) return;
    startOnboardingTour({ auto: true, force });
  }, 220);
}

function resolveTourTarget(step) {
  const sel = typeof step.selector === 'function' ? step.selector() : step.selector;
  let target = sel ? $(sel) : null;
  if (!isTourTargetVisible(target) && step.fallback) {
    target = $(step.fallback);
  }
  return isTourTargetVisible(target) ? target : null;
}

function positionOnboardingTour() {
  if (!tourSession) return;
  const step = ONBOARDING_STEPS[tourSession.index];
  const { spotlight, card, arrow } = tourSession;
  const target = resolveTourTarget(step);
  const mobile = innerWidth <= 720;

  if (!target) {
    spotlight.style.opacity = '0';
    card.removeAttribute('style');
    card.classList.add('tour-card-centered');
    if (arrow) arrow.hidden = true;
    return;
  }

  spotlight.style.opacity = '1';
  card.classList.remove('tour-card-centered');
  const rect = target.getBoundingClientRect();
  const pad = Math.min(rect.width, rect.height) < 52 ? 6 : 9;
  const sx = Math.max(4, rect.left - pad);
  const sy = Math.max(4, rect.top - pad);
  const sw = Math.min(innerWidth - sx - 4, rect.width + pad * 2);
  const sh = Math.min(innerHeight - sy - 4, rect.height + pad * 2);
  const radius = Math.min(22, Math.max(12, Math.round(Math.min(sw, sh) * 0.25)));

  spotlight.style.left = `${sx}px`;
  spotlight.style.top = `${sy}px`;
  spotlight.style.width = `${sw}px`;
  spotlight.style.height = `${sh}px`;
  spotlight.style.borderRadius = `${radius}px`;

  if (mobile) {
    card.removeAttribute('style');
    card.dataset.placement = 'bottom-sheet';
    if (arrow) arrow.hidden = true;
    return;
  }

  card.style.bottom = '';
  const gap = 16;
  const margin = 16;
  const cardW = Math.min(352, innerWidth - margin * 2);
  card.style.width = `${cardW}px`;
  const cardH = card.offsetHeight || 210;

  const rightSpace = innerWidth - (sx + sw) - margin;
  const leftSpace = sx - margin;
  const bottomSpace = innerHeight - (sy + sh) - margin;
  const topSpace = sy - margin;

  let placement = 'bottom';
  let left = sx;
  let top = sy + sh + gap;

  const preferSide = rect.width < 340 || step.id === 'try-course';
  if (preferSide && rightSpace >= cardW + gap) {
    placement = 'right';
    left = sx + sw + gap;
    top = Math.max(margin, Math.min(innerHeight - cardH - margin, rect.top + rect.height / 2 - cardH / 2));
  } else if (preferSide && leftSpace >= cardW + gap) {
    placement = 'left';
    left = sx - cardW - gap;
    top = Math.max(margin, Math.min(innerHeight - cardH - margin, rect.top + rect.height / 2 - cardH / 2));
  } else if (bottomSpace >= cardH + gap) {
    placement = 'bottom';
    top = sy + sh + gap;
    left = Math.max(margin, Math.min(innerWidth - cardW - margin, rect.left + rect.width / 2 - cardW / 2));
  } else if (topSpace >= cardH + gap) {
    placement = 'top';
    top = sy - cardH - gap;
    left = Math.max(margin, Math.min(innerWidth - cardW - margin, rect.left + rect.width / 2 - cardW / 2));
  } else {
    placement = bottomSpace >= topSpace ? 'bottom' : 'top';
    top = placement === 'bottom'
      ? Math.max(margin, Math.min(innerHeight - cardH - margin, sy + sh + gap))
      : Math.max(margin, sy - cardH - gap);
    left = Math.max(margin, Math.min(innerWidth - cardW - margin, rect.left + rect.width / 2 - cardW / 2));
  }

  card.style.left = `${Math.round(left)}px`;
  card.style.top = `${Math.round(top)}px`;
  card.dataset.placement = placement;

  if (arrow) {
    arrow.hidden = false;
    arrow.style.left = '';
    arrow.style.top = '';
    if (placement === 'bottom' || placement === 'top') {
      const targetMidX = sx + sw / 2;
      const ax = Math.max(22, Math.min(cardW - 22, targetMidX - left));
      arrow.style.left = `${Math.round(ax)}px`;
    } else {
      const targetMidY = sy + sh / 2;
      const ay = Math.max(22, Math.min(cardH - 22, targetMidY - top));
      arrow.style.top = `${Math.round(ay)}px`;
    }
  }
}

function tryTourCourseCredits() {
  switchDashTab('check');
  const form = $('#course-check-form');
  if (!form) {
    $('#check-enable-sim')?.focus({ preventScroll: true });
    return;
  }
  const cur = state.curriculum;
  const categories = [...cur.categories].filter(category => category.remaining > 0)
    .sort((a, b) => b.remaining - a.remaining);
  for (const category of categories) {
    const eligible = courseCandidatesFor(cur, category.id)
      .filter(course => !course.required && course.status === 'todo' && !isPracticeCourse(course));
    const course = eligible.find(course => course.semesters?.includes(state.targetSemester)) || eligible[0];
    if (!course) continue;
    const { category: field, primary, secondary } = form.elements;
    field.value = category.id;
    field.dispatchEvent(new Event('change', { bubbles: true }));
    primary.value = course.name;
    secondary.value = '';
    form.dataset.tourExample = '1';
    form.requestSubmit();
    return;
  }
  $('#check-primary-course')?.focus();
  toast('选一门想了解的课，就能查看它能补多少学分。');
}

function renderOnboardingStep(idx) {
  if (!tourSession) return;
  const total = ONBOARDING_STEPS.length;
  const stepIndex = Math.max(0, Math.min(total - 1, idx));
  tourSession.index = stepIndex;
  const step = ONBOARDING_STEPS[stepIndex];

  if (step.tab && state.dashTab !== step.tab) {
    switchDashTab(step.tab);
  }
  step.beforeShow?.();

  const target = resolveTourTarget(step);
  if (target) {
    const rect = target.getBoundingClientRect();
    const bottomReserve = innerWidth <= 720 ? 250 : 88;
    if (rect.top < 64 || rect.bottom > innerHeight - bottomReserve) {
      target.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'auto' });
    }
  }

  const { card } = tourSession;
  const isLast = stepIndex === total - 1;
  card.innerHTML = `
    <span class="tour-arrow" aria-hidden="true"></span>
    <div class="tour-card-head">
      <div class="tour-mascot-badge">
        <img class="tour-avatar" src="/static/mascot-fox.jpg" alt="珈小狐">
        <span class="tour-step-tag">珈小狐导览 · ${stepIndex + 1} / ${total}</span>
      </div>
      <button type="button" class="tour-skip" id="tour-skip">跳过</button>
    </div>
    <h4 class="tour-title" id="tour-title">${esc(step.title)}</h4>
    <p class="tour-body">${esc(step.body)}</p>
    <div class="tour-card-foot">
      <div class="tour-dots" role="tablist" aria-label="导览步骤">
        ${ONBOARDING_STEPS.map((s, i) => `<button type="button" class="tour-dot ${i === stepIndex ? 'active' : ''}" data-tour-dot="${i}" aria-label="第 ${i + 1} 步：${esc(s.title)}" aria-selected="${i === stepIndex}"></button>`).join('')}
      </div>
      <div class="tour-nav-btns">
        ${stepIndex > 0 ? '<button type="button" class="btn ghost small tour-prev" id="tour-prev">上一步</button>' : ''}
        <button type="button" class="btn ${isLast ? 'ghost' : 'ai'} small tour-next" id="tour-next">${isLast ? '开始使用' : '下一步 →'}</button>
        ${isLast ? '<button type="button" class="btn ai small" id="tour-try-course">试算一门选修课 →</button>' : ''}
      </div>
    </div>`;
  tourSession.arrow = $('.tour-arrow', card);

  $('#tour-skip', card)?.addEventListener('click', () => closeOnboardingTour({ markSeen: true }));
  $('#tour-try-course', card)?.addEventListener('click', () => {
    closeOnboardingTour({ markSeen: true });
    tryTourCourseCredits();
  });
  $('#tour-prev', card)?.addEventListener('click', () => renderOnboardingStep(stepIndex - 1));
  $('#tour-next', card)?.addEventListener('click', () => {
    if (isLast) closeOnboardingTour({ markSeen: true });
    else renderOnboardingStep(stepIndex + 1);
  });
  $$('[data-tour-dot]', card).forEach(dot => dot.addEventListener('click', () => {
    renderOnboardingStep(Number(dot.dataset.tourDot));
  }));

  positionOnboardingTour();
  requestAnimationFrame(positionOnboardingTour);
  setTimeout(positionOnboardingTour, 180);
  $(isLast ? '#tour-try-course' : '#tour-next', card)?.focus({ preventScroll: true });
}

function startOnboardingTour({ auto = false, force = false } = {}) {
  if (state.user?.role !== 'student' || state.view !== 'dashboard') return;
  if ($('dialog[open]') || $('#ai-layer.open') || $('#modal-back')) return;
  if (auto && !force && hasSeenTour()) return;
  closeOnboardingTour({ markSeen: auto });
  finishLoginRing?.();

  const stop = new AbortController();
  const layer = document.createElement('div');
  layer.id = 'luojia-tour-layer';
  layer.className = 'luojia-tour-layer';
  layer.setAttribute('role', 'dialog');
  layer.setAttribute('aria-modal', 'true');
  layer.setAttribute('aria-labelledby', 'tour-title');
  layer.innerHTML = `
    <div class="tour-backdrop" aria-hidden="true"></div>
    <div class="tour-spotlight" aria-hidden="true"></div>
    <article class="tour-card"></article>`;
  document.body.append(layer);
  const appShell = $('.app');
  if (appShell) appShell.inert = true;

  tourSession = {
    index: 0,
    stop,
    layer,
    spotlight: $('.tour-spotlight', layer),
    card: $('.tour-card', layer),
    arrow: null,
  };

  $('.tour-backdrop', layer)?.addEventListener('click', event => {
    event.preventDefault();
    event.stopPropagation();
    const card = tourSession?.card;
    if (!card) return;
    card.classList.remove('is-nudged');
    void card.offsetWidth;
    card.classList.add('is-nudged');
    $('#tour-next', card)?.focus({ preventScroll: true });
  }, { signal: stop.signal });
  window.addEventListener('resize', () => positionOnboardingTour(), { signal: stop.signal });
  window.addEventListener('scroll', () => positionOnboardingTour(), { capture: true, passive: true, signal: stop.signal });
  window.addEventListener('keydown', event => {
    if (!tourSession) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      closeOnboardingTour({ markSeen: true });
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      if (tourSession.index >= ONBOARDING_STEPS.length - 1) closeOnboardingTour({ markSeen: true });
      else renderOnboardingStep(tourSession.index + 1);
    } else if (event.key === 'ArrowLeft' && tourSession.index > 0) {
      event.preventDefault();
      renderOnboardingStep(tourSession.index - 1);
    }
  }, { signal: stop.signal });

  if (auto) markTourSeen();
  renderOnboardingStep(0);
}
