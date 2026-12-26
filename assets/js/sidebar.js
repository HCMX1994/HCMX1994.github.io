(() => {
  'use strict';
  const rail = document.querySelector('.rail');
  const roleButton = rail.querySelector('.role-toggle');
  roleButton.addEventListener('click', () => {
    const open = rail.classList.toggle('all-roles');
    roleButton.setAttribute('aria-expanded', String(open));
    roleButton.textContent = open ? 'Less' : 'All roles';
  });

  // Use the same links on section and article pages. Without JS all stay visible.
  const more = document.querySelector('.nav-more');
  const links = document.getElementById('more-links');
  const closeMore = () => {
    if (more.getAttribute('aria-expanded') === 'true') more.setAttribute('aria-expanded', 'false');
  };
  more.hidden = false;
  more.addEventListener('click', () => {
    const open = more.getAttribute('aria-expanded') === 'true';
    more.setAttribute('aria-expanded', String(!open));
  });
  document.addEventListener('click', event => {
    if (event.target !== more) closeMore();
  });
  document.addEventListener('focusin', event => {
    if (event.target !== more && !links.contains(event.target)) closeMore();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && more.getAttribute('aria-expanded') === 'true') {
      closeMore();
      more.focus({preventScroll:true});
    }
  });
  matchMedia('(max-width:599px)').addEventListener('change', closeMore);
  // The menu can already be in use while the portrait is loading.
  addEventListener('pageshow', event => { if (event.persisted) closeMore(); });

  const panels = document.querySelectorAll('main > .pane');
  if (!panels.length) return;
  const aliases = new Map(Object.entries({
    home: 'about', journey: 'academic-journey', 'hero-title': 'about',
    papers: 'publications', recognition: 'service', profile: 'about',
    'work-experience': 'experience', education: 'experience', 'experience-title': 'experience',
    'visitor-page': 'visitors', 'news-title': 'news', 'projects-title': 'projects',
    'teaching-title': 'teaching'
  }));
  const title = document.title;

  // Keep the home page light. Start all three image requests together on entry,
  // including images below the fold, without blocking the initial load event.
  const researchPhotos = document.querySelectorAll('#research .topic img');
  function loadResearchPhotos() {
    if (document.readyState !== 'complete') return;
    for (const photo of researchPhotos) {
      if (photo.loading === 'lazy') photo.loading = 'eager';
    }
  }
  window.addEventListener('load', () => {
    if (document.body.dataset.section === 'research') loadResearchPhotos();
  }, {once:true});
  document.querySelector('[data-nav="research"]')?.addEventListener('pointerdown', loadResearchPhotos);

  // Keep native disclosures as the fallback. Dialogs let the grid stay in place.
  const schools = new Map();
  if (typeof HTMLDialogElement !== 'undefined' && HTMLDialogElement.prototype.showModal) {
    document.querySelectorAll('details.university').forEach(record => {
      const card = document.createElement('div');
      card.id = record.id;
      card.className = record.className;
      const summary = record.querySelector('summary');
      const button = document.createElement('button');
      button.type = 'button';
      button.className = summary.className;
      button.setAttribute('aria-haspopup', 'dialog');
      button.append(...summary.children);

      const dialog = document.createElement('dialog');
      dialog.className = 'school-dialog';
      const content = record.querySelector('.info');
      const header = document.createElement('header');
      const heading = document.createElement('h2');
      heading.id = card.id + '-title';
      heading.textContent = button.querySelector('strong').textContent;
      dialog.setAttribute('aria-labelledby', heading.id);
      const close = document.createElement('button');
      close.type = 'button';
      close.className = 'school-close';
      close.setAttribute('aria-label', 'Close');
      header.append(heading, close);
      content.prepend(header);
      dialog.append(content);
      card.append(button, dialog);
      record.replaceWith(card);
      schools.set(card.id, dialog);
      button.addEventListener('click', () => dialog.showModal());
      close.addEventListener('click', () => dialog.close());
      dialog.addEventListener('click', event => {
        if (event.target === dialog) dialog.close();
      });
      dialog.addEventListener('close', () => {
        if (location.hash === '#' + card.id) history.replaceState(history.state, '', '#journey');
      });
    });
  }

  function show() {
    closeMore();
    let fragment = location.hash.slice(1);
    try { fragment = decodeURIComponent(fragment); } catch { fragment = ''; }
    const requested = document.getElementById(aliases.get(fragment) || fragment);
    const school = schools.get(fragment);
    for (const dialog of schools.values()) {
      if (dialog.open && dialog !== school) dialog.close();
    }
    const current = requested?.closest('.pane') || document.getElementById('about');
    panels.forEach(panel => { panel.hidden = panel !== current; });
    const section = current.dataset.section;
    document.body.dataset.section = section;
    if (section === 'research') loadResearchPhotos();
    document.querySelectorAll('[data-nav], .rail-links a').forEach(link => {
      const active = link.dataset.nav ? link.dataset.nav === section : link.hash === '#' + current.id;
      if (active) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    document.title = current.id === 'about' ? title : current.dataset.title + ' | Xuekang Liu';

    // A saved link can point inside a collapsed record, including the location list.
    const nested = requested && current !== requested && current.contains(requested);
    if (nested) {
      for (let item = requested; item !== current; item = item.parentElement) {
        if (item.localName === 'details') item.open = true;
      }
    }
    requestAnimationFrame(() => {
      if (school) {
        requested.scrollIntoView({block: 'center', behavior: 'instant'});
        requested.querySelector('button').focus({preventScroll:true});
        school.showModal();
      } else if (nested && !requested.matches('h1,h2,#recognition-title')) {
        requested.scrollIntoView({block: 'start', behavior: 'instant'});
      } else {
        const stacked = getComputedStyle(rail).position === 'static';
        const home = current.id === 'about' && (!fragment || fragment === 'home' || fragment === 'hero-title');
        const top = stacked && !home ? rail.offsetHeight : 0;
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
