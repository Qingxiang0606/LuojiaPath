'use strict';

(() => {
  const key = 'luojia_theme';
  const themeColor = document.querySelector('meta[name="theme-color"]');
  let preference;
  try { preference = localStorage.getItem(key); } catch (_) { /* Storage may be unavailable. */ }
  if (preference !== 'light' && preference !== 'dark') preference = null;

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    themeColor.content = theme === 'dark' ? '#0b1417' : '#f6f3ec';
    const label = theme === 'dark' ? '切换到日间' : '切换到夜间';
    for (const button of document.querySelectorAll('[data-theme-toggle]')) {
      button.setAttribute('aria-label', label);
      button.title = label;
    }
  }

  const preferredTheme = () => preference || 'dark';
  applyTheme(preferredTheme());

  document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-theme-toggle]');
    if (!button) return;
    preference = preferredTheme() === 'dark' ? 'light' : 'dark';
    applyTheme(preference);
    try { localStorage.setItem(key, preference); } catch (_) { /* Keep the choice for this page. */ }
  });
})();
