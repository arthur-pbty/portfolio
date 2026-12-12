(() => {
  'use strict';
  // Bandeau qui propose l'autre langue quand celle du navigateur ne correspond pas à la page.
  // Jamais de redirection : on propose seulement. Le refus est gardé dans le stockage local.
  const hint = document.querySelector('[data-lang-hint]');
  if (hint) {
    const KEY = 'lang-hint-dismissed';
    let dismissed = false;
    try { dismissed = localStorage.getItem(KEY) === '1'; } catch (_) { /* stockage indisponible */ }
    const preferred = ((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase();
    const target = hint.dataset.langHint;
    const wants = target === 'fr' ? preferred.startsWith('fr') : preferred !== '' && !preferred.startsWith('fr');
    if (wants && !dismissed) {
      hint.hidden = false;
      hint.querySelector('button').addEventListener('click', () => {
        hint.hidden = true;
        try { localStorage.setItem(KEY, '1'); } catch (_) { /* stockage indisponible */ }
      });
    }
  }
})();
(() => {
  'use strict';
  // Textes de la visionneuse dans la langue de la page
  const EN = document.documentElement.lang === 'en';
  const root = document.documentElement;
  document.querySelector('.print-btn')?.addEventListener('click', () => window.print());
  // Les photos et les logos se dégradent proprement si les fichiers manquent.
  document.querySelectorAll('.photo img').forEach(img => {
    const tile = img.closest('.photo');
    const ready = () => { if (img.naturalWidth) tile.classList.add('photo-ready'); };
    img.addEventListener('load', ready);
    img.addEventListener('error', () => img.remove());
    if (img.complete) { if (img.naturalWidth) ready(); else img.remove(); }
  });
  document.querySelectorAll('.sponsor-card img').forEach(img => {
    const ready = () => { if (img.naturalWidth) img.parentElement.classList.add('logo-loaded'); };
    img.addEventListener('load', ready);
    img.addEventListener('error', () => img.remove());
    if (img.complete) { if (img.naturalWidth) ready(); else img.remove(); }
  });
  const sheets = [...document.querySelectorAll('.sheet')];
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Le contenu reste visible sans JS, et les animations sont désactivées
  // pour les personnes demandant moins de mouvement.
  if (!reduceMotion && 'IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      }
    }, {threshold: 0.05, rootMargin: '0px 0px -6% 0px'});
    for (const sheet of sheets) {
      if (sheet.getBoundingClientRect().top < window.innerHeight * .96) {
        sheet.classList.add('is-visible');
      } else {
        observer.observe(sheet);
      }
    }
    root.classList.add('motion-ready');
  }

  const navLinks = [...document.querySelectorAll('.topbar nav a[href^="#"]')];
  let scheduled = false;
  function updateReadingPosition() {
    const scrollable = Math.max(1, root.scrollHeight - window.innerHeight);
    root.style.setProperty('--reading-progress', `${Math.max(0, Math.min(100, window.scrollY / scrollable * 100)).toFixed(2)}%`);
    let activeId = '';
    for (const a of navLinks) {
      const target = document.querySelector(a.getAttribute('href'));
      if (target && target.getBoundingClientRect().top <= window.innerHeight * .40) activeId = target.id;
    }
    for (const a of navLinks) {
      if (a.getAttribute('href') === '#' + activeId) a.setAttribute('aria-current', 'location');
      else a.removeAttribute('aria-current');
    }
    scheduled = false;
  }
  window.addEventListener('scroll', () => {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(updateReadingPosition);
    }
  }, {passive:true});
  window.addEventListener('resize', updateReadingPosition, {passive:true});

  // Visionneuse : zoom au départ de la photo, clavier, galerie, clic extérieur.
  const photoTiles = [...document.querySelectorAll('.photo')];
  const zoomDialog = document.getElementById('zoom-dialog');
  const zoomArtwork = zoomDialog.querySelector('.zoom-art');
  const zoomCaption = zoomDialog.querySelector('.zoom-caption');
  const zoomCount = zoomDialog.querySelector('.zoom-count');
  const zoomClose = zoomDialog.querySelector('.zoom-close');
  const zoomPrev = zoomDialog.querySelector('.zoom-prev');
  const zoomNext = zoomDialog.querySelector('.zoom-next');
  let zoomIndex = -1;
  let zoomFocusBefore = null;
  let zoomClosingTimer = null;
  let bodyOverflowBefore = '';
  for (const [i, tile] of photoTiles.entries()) {
    const caption = tile.querySelector('img')?.alt || tile.dataset.caption || `Illustration ${i+1}`;
    tile.setAttribute('role','button');
    tile.setAttribute('tabindex','0');
    tile.setAttribute('aria-label',`${caption} — ${EN ? 'enlarge' : 'agrandir'}`);
    tile.addEventListener('click', () => openZoom(i, tile));
    tile.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        openZoom(i, tile);
      }
    });
  }
  function setZoomContent(index) {
    zoomIndex = (index + photoTiles.length) % photoTiles.length;
    const tile = photoTiles[zoomIndex];
    const image = tile.querySelector('img');
    const ready = image && tile.classList.contains('photo-ready') && image.complete && image.naturalWidth;
    zoomArtwork.replaceChildren();
    if (ready) {
      const large = new Image();
      large.src = image.dataset.zoomSrc || image.currentSrc || image.src;
      large.alt = image.alt;
      large.decoding = 'async';
      zoomArtwork.append(large);
    } else {
      const fallback = tile.querySelector('svg.illustration');
      if (fallback) zoomArtwork.append(fallback.cloneNode(true));
    }
    zoomCaption.textContent = image?.alt || tile.dataset.caption || (EN ? 'Portfolio illustration' : 'Illustration du portfolio');
    zoomCount.textContent = `${String(zoomIndex+1).padStart(2,'0')} / ${String(photoTiles.length).padStart(2,'0')}`;
  }
  function openZoom(index, tile) {
    if (zoomClosingTimer) clearTimeout(zoomClosingTimer);
    if (zoomDialog.classList.contains('is-open')) {setZoomContent(index);return;}
    zoomFocusBefore = document.activeElement;
    bodyOverflowBefore = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    setZoomContent(index);
    zoomDialog.hidden = false;
    zoomDialog.setAttribute('aria-hidden','false');
    requestAnimationFrame(() => {
      zoomDialog.classList.add('is-open');
      if (!reduceMotion && zoomArtwork.animate) {
        const start = tile.getBoundingClientRect();
        const end = zoomArtwork.getBoundingClientRect();
        if (end.width && end.height && start.width && start.height) {
          const tx = start.left + start.width/2 - end.left - end.width/2;
          const ty = start.top + start.height/2 - end.top - end.height/2;
          zoomArtwork.animate([
            {transform:`translate(${tx}px, ${ty}px) scale(${start.width/end.width}, ${start.height/end.height})`,opacity:.75},
            {transform:'translate(0, 0) scale(1,1)',opacity:1}
          ], {duration:480,easing:'cubic-bezier(.2,.8,.2,1)'});
        }
      }
    });
    zoomClose.focus({preventScroll:true});
  }
  function closeZoom() {
    if (zoomDialog.hidden) return;
    zoomDialog.classList.remove('is-open');
    zoomDialog.setAttribute('aria-hidden','true');
    document.body.style.overflow=bodyOverflowBefore;
    const previous=zoomFocusBefore;
    zoomClosingTimer = setTimeout(() => {
      zoomDialog.hidden=true;
      zoomArtwork.replaceChildren();
      if (previous && previous.focus) previous.focus({preventScroll:true});
      zoomClosingTimer = null;
    }, reduceMotion?0:285);
  }
  function moveZoom(direction) {
    if (zoomDialog.hidden) return;
    if (!reduceMotion && zoomArtwork.animate) {
      zoomArtwork.animate([{opacity:.55,transform:`translateX(${direction*8}px)`},{opacity:1,transform:'translateX(0)'}],{duration:235,easing:'ease-out'});
    }
    setZoomContent(zoomIndex+direction);
  }
  zoomClose.addEventListener('click',closeZoom);
  zoomDialog.querySelector('.zoom-backdrop').addEventListener('click',closeZoom);
  zoomPrev.addEventListener('click',()=>moveZoom(-1));
  zoomNext.addEventListener('click',()=>moveZoom(1));
  document.addEventListener('keydown', (event) => {
    if (zoomDialog.hidden) return;
    if (event.key==='Escape') {event.preventDefault();closeZoom();}
    if (event.key==='ArrowLeft') {event.preventDefault();moveZoom(-1);}
    if (event.key==='ArrowRight') {event.preventDefault();moveZoom(1);}
    if (event.key==='Tab') {
      // Maintenir le focus sur les contrôles pendant l'affichage du dialogue.
      const controls=[zoomClose, zoomPrev, zoomNext];
      const current=controls.indexOf(document.activeElement);
      if (current===-1 || (event.shiftKey&&current===0) || (!event.shiftKey&&current===2)) {
        event.preventDefault();
        (event.shiftKey ? controls[2]:controls[0]).focus();
      }
    }
  });

  updateReadingPosition();
})();
