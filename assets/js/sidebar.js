(() => {
  'use strict';
  const rail = document.querySelector('.rail');
  const roleButton = rail.querySelector('.role-toggle');
  roleButton.addEventListener('click', () => {
    const open = rail.classList.toggle('all-roles');
    roleButton.setAttribute('aria-expanded', String(open));
    roleButton.textContent = open ? 'Less' : 'All roles';
  });

  // The same seven links serve the desktop navigation and phone disclosure.
  const toggle = document.querySelector('.nav-toggle');
  const label = toggle.querySelector('.nav-current');
  const links = document.getElementById('nav-links');
  let sectionLabel = label.textContent;
  const isOpen = () => toggle.getAttribute('aria-expanded') === 'true';

  function setMenu(open) {
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Close menu' : sectionLabel + ', open menu');
    label.textContent = open ? 'Menu' : sectionLabel;
    if (!open) return;
    links.scrollTop = 0;
    // The profile can still be above the bar on short phones.
    const clipped = links.getBoundingClientRect().bottom + 10 - window.innerHeight;
    if (clipped > 0) window.scrollBy({top:clipped, behavior:'instant'});
  }

  function closeMenu() {
    if (isOpen()) setMenu(false);
  }
  setMenu(false);
  toggle.hidden = false;
  toggle.addEventListener('click', () => setMenu(!isOpen()));
  document.addEventListener('click', event => {
    if (!toggle.contains(event.target)) closeMenu();
  });
  document.addEventListener('focusin', event => {
    if (!toggle.contains(event.target) && !links.contains(event.target)) closeMenu();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && isOpen()) {
      closeMenu();
      toggle.focus({preventScroll:true});
    }
  });
  matchMedia('(max-width:599px), (pointer:coarse) and (max-width:960px) and (max-height:500px)')
    .addEventListener('change', closeMenu);
  addEventListener('pageshow', event => { if (event.persisted) closeMenu(); });

  // Draw the profile accent once. Only its vertical offset changes between sections.
  const curves = Array.from({length:13}, (_, n) =>
    `<path d="M-30 ${164+4*n} C145 ${134+5*n} 192 ${245-7*n} 334 ${101+3*n} S477 ${17+9*n} 535 ${33+10*n}"/>`);
  rail.insertAdjacentHTML('beforebegin', `
    <div class="signal-layer" aria-hidden="true"><div class="signal-frame">
      <svg viewBox="0 0 500 210" preserveAspectRatio="none" fill="none">
        <defs><linearGradient id="wave-ink">
          <stop stop-color="#95e5d4" stop-opacity=".03"/>
          <stop offset=".6" stop-color="#95e5d4" stop-opacity=".12"/>
          <stop offset="1" stop-color="#95e5d4" stop-opacity=".27"/>
        </linearGradient></defs>
        <g stroke="url(#wave-ink)">${curves.join('')}</g>
      </svg>
    </div></div>`);
  const wave = document.querySelector('.signal-frame svg');
  const header = toggle.closest('.nav');
  const tabs = [...links.querySelectorAll('[data-nav]')];

  function placeMarker() {
    const active = links.querySelector('[aria-current]');
    const shift = [0, 7, -3, 5, 1, -5, 4][tabs.indexOf(active)] ?? 0;
    wave.style.setProperty('--signal-shift', shift + '%');
    if (!active || toggle.offsetWidth || !active.offsetWidth) {
      header.removeAttribute('data-slider');
      return;
    }
    const tab = active.getBoundingClientRect();
    const bar = header.getBoundingClientRect();
    header.style.setProperty('--mark-left', (tab.left - bar.left) + 'px');
    header.style.setProperty('--mark-width', tab.width + 'px');
    header.style.setProperty('--mark-top', (tab.bottom - bar.top - 2) + 'px');
    header.setAttribute('data-slider', '');
  }
  // Reposition after a font swap, viewport change or return from the phone menu.
  if ('ResizeObserver' in window) {
    const sizes = new ResizeObserver(placeMarker);
    sizes.observe(header);
    tabs.forEach(tab => sizes.observe(tab));
  } else {
    addEventListener('resize', placeMarker);
  }

  const panels = document.querySelectorAll('main > .pane');
  if (!panels.length) return placeMarker();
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
    sectionLabel = links.querySelector('[aria-current]')?.textContent || current.dataset.title;
    setMenu(false);
    placeMarker();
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
        const home = current.id === 'about' && (!fragment || fragment === 'home' || fragment === 'hero-title'
          || (fragment === 'about' && toggle.offsetWidth > 0));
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
