(function () {
  'use strict';
  const keys = ['gclid', 'gbraid', 'wbraid'];
  const storageKey = 'et_click_ids_v1';
  let current = {};
  const clean = v => typeof v === 'string' && /^[A-Za-z0-9_-]{1,1024}$/.test(v) ? v : '';
  if (location.hostname === 'electrondipesh-jpg.github.io') {
    const params = new URLSearchParams(location.search);
    const fresh = keys.some(k => params.has(k));
    if (fresh) {
      keys.forEach(k => { const v = clean(params.get(k)); if (v) current[k] = v; });
      try { sessionStorage.removeItem(storageKey); sessionStorage.setItem(storageKey, JSON.stringify(current)); } catch (_) {}
    } else {
      try {
        const saved = JSON.parse(sessionStorage.getItem(storageKey) || '{}');
        keys.forEach(k => { const v = clean(saved[k]); if (v) current[k] = v; });
      } catch (_) {}
    }
  }
  window.etClickIds = function () { return Object.assign({}, current); };
})();
