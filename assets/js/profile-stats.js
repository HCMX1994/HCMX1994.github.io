/* Public snapshots only. No API keys or visitor identifiers are stored here. */
(() => {
  'use strict';
  const ownScript = document.currentScript;
  const base = new URL('../data/', ownScript.src);
  // Preserve the provider's SVG coordinate system when its host becomes narrower.
  const visitorMap = document.querySelector('.visitor-map');
  if (visitorMap) {
    const fitVisitorMap = () => {
      const svg = visitorMap.querySelector('.jvectormap-container svg');
      if (!svg) return false;
      const width = Number(svg.getAttribute('width'));
      const height = Number(svg.getAttribute('height'));
      if (!(width > 0 && height > 0)) return false;
      svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
      visitorMap.style.setProperty('--visitor-map-ratio', `${width} / ${height}`);
      return true;
    };
    if (!fitVisitorMap()) {
      const observer = new MutationObserver(() => { if (fitVisitorMap()) observer.disconnect(); });
      observer.observe(visitorMap, {childList: true, subtree: true});
    }
  }
  async function json(name) {
    const response = await fetch(new URL(name, base), {cache: 'no-cache'});
    if (!response.ok) throw new Error('Data unavailable');
    return response.json();
  }
  if (document.querySelector('[data-scholar="citations"]')) {
    json('scholar.json').then(data => {
      const keys = ['citations', 'h_index', 'i10_index'];
      if (data.author_id !== 'vj_3bhQAAAAJ' || !keys.every(k => Number.isSafeInteger(data[k]) && data[k] >= 0)) throw new Error('Invalid metrics');
      if (!/^\d{4}-\d{2}-\d{2}$/.test(data.updated_at)) throw new Error('Invalid date');
      keys.forEach(k => {document.querySelector(`[data-scholar="${k}"]`).textContent = data[k].toLocaleString('en-GB');});
      const exact = typeof data.checked_at === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(data.checked_at);
      const date = new Date(exact ? data.checked_at : `${data.updated_at}T00:00:00Z`);
      if (Number.isNaN(date.getTime())) throw new Error('Invalid date');
      const stale = Date.now() - date.getTime() > 7 * 86400000;
      // London time with GMT/BST, e.g. "7 Dec 2026, 09:30 GMT" (fixed month names, as on the WoS line).
      const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', {timeZone: 'Europe/London', year: 'numeric', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'}).formatToParts(date).map(x => [x.type, x.value]));
      const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      const offset = Date.UTC(+p.year, p.month - 1, +p.day, +p.hour, +p.minute) - Math.floor(date.getTime() / 60000) * 60000;
      const label = exact
        ? `${+p.day} ${months[p.month - 1]} ${p.year}, ${p.hour}:${p.minute} ${offset === 3600000 ? 'BST' : 'GMT'}`
        : `${date.getUTCDate()} ${months[date.getUTCMonth()]} ${date.getUTCFullYear()}`;
      const status = document.getElementById('scholar-status');
      const time = document.createElement('time');
      time.dateTime = exact ? data.checked_at : data.updated_at;
      time.textContent = label;
      status.replaceChildren('Google Scholar · Last verified ', time, stale ? ' · Update pending' : '');
    }).catch(() => {document.getElementById('scholar-status').textContent = 'Metrics temporarily unavailable. View the latest figures on Google Scholar.';});
  }
})();

/* Mobile header: the Menu button opens and closes the main navigation (hidden on desktop). */
(() => {
  'use strict';
  const header = document.querySelector('.site-header');
  const toggle = header && header.querySelector('.nav-toggle');
  if (!toggle) return;
  const label = toggle.querySelector('.nav-toggle-label');
  header.classList.add('nav-ready');
  const setOpen = (open) => {
    header.classList.toggle('nav-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    if (label) label.textContent = open ? 'Close' : 'Menu';
  };
  toggle.addEventListener('click', () => setOpen(!header.classList.contains('nav-open')));
  header.querySelectorAll('nav a').forEach((link) => link.addEventListener('click', () => setOpen(false)));
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape') setOpen(false); });
  document.addEventListener('click', (event) => { if (!header.contains(event.target)) setOpen(false); });
})();
