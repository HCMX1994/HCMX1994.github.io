(() => {
  'use strict';
  const rail = document.querySelector('.rail');
  const roleButton = rail.querySelector('.role-toggle');
  roleButton.addEventListener('click', () => {
    const open = rail.classList.toggle('all-roles');
    roleButton.setAttribute('aria-expanded', String(open));
    roleButton.textContent = open ? 'Less' : 'All roles';
  });

  const panels = document.querySelectorAll('main > .pane');
  if (!panels.length) return;
  const aliases = new Map(Object.entries({
    home: 'journey', 'academic-journey': 'journey', 'hero-title': 'journey',
    papers: 'publications', recognition: 'service', profile: 'about',
    'work-experience': 'experience', education: 'experience', 'experience-title': 'experience',
    'visitor-page': 'visitors', 'news-title': 'news', 'projects-title': 'projects',
    'teaching-title': 'teaching'
  }));
  const title = document.title;

  function show() {
    let fragment = location.hash.slice(1);
    try { fragment = decodeURIComponent(fragment); } catch { fragment = ''; }
    const requested = document.getElementById(aliases.get(fragment) || fragment);
    const current = requested?.closest('.pane') || document.getElementById('journey');
    panels.forEach(panel => { panel.hidden = panel !== current; });
    const section = current.dataset.section;
    document.body.dataset.section = section;
    document.querySelectorAll('[data-nav], .connect').forEach(link => {
      if ((link.dataset.nav || 'contact') === section) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    document.title = current.id === 'journey' ? title : current.dataset.title + ' | Xuekang Liu';

    // A saved link can point inside a collapsed record, including the location list.
    const nested = requested && current !== requested && current.contains(requested);
    if (nested) {
      for (let item = requested; item !== current; item = item.parentElement) {
        if (item.localName === 'details') item.open = true;
      }
    }
    requestAnimationFrame(() => {
      if (nested && !requested.matches('h1,h2,#recognition-title')) {
        requested.scrollIntoView({block: 'start', behavior: 'instant'});
      } else {
        const stacked = getComputedStyle(rail).position === 'static';
        const top = stacked && current.id !== 'journey' ? rail.offsetHeight : 0;
        window.scrollTo({top, behavior: 'instant'});
      }
    });
  }

  addEventListener('hashchange', show);
  addEventListener('pageshow', event => { if (event.persisted) show(); });
  document.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    if (link.hash === '#main') {
      event.preventDefault();
      document.getElementById('main').focus();
    } else if (link.origin === location.origin && link.pathname === '/' &&
               link.hash && link.hash === location.hash) {
      event.preventDefault();
      show();
    }
  });
  show();
})();
