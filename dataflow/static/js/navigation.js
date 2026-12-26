(() => {
  const panel = document.querySelector('#side');
  const opener = document.querySelector('#open');
  const close = document.querySelector('#close');
  const mobile = matchMedia('(max-width: 900px)');
  const nav = panel.querySelector('nav');
  function markActive() {
    const active = nav.querySelector('[aria-current]');
    if (!active) return;
    nav.style.setProperty('--marker-y', active.offsetTop + 'px');
    nav.style.setProperty('--marker-height', active.offsetHeight + 'px');
    nav.classList.add('marked');
  }
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(markActive);
    observer.observe(nav);
    nav.querySelectorAll('a').forEach(link => observer.observe(link));
    document.addEventListener('sectionchange', markActive);
    markActive();
  }
  panel.inert = mobile.matches;
  function toggle(open) {
    panel.inert = mobile.matches && !open;
    document.body.classList.toggle('menu', open);
    opener.setAttribute('aria-expanded', open);
    document.querySelectorAll('main, header, .skip').forEach(el => el.inert = open);
    if (open) close.focus();
    else if (mobile.matches) opener.focus();
  }
  opener.addEventListener('click', () => toggle(true));
  document.querySelectorAll('#close, .shade, aside a').forEach(el =>
    el.addEventListener('click', () => toggle(false)));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && document.body.classList.contains('menu')) toggle(false);
  });
  mobile.addEventListener('change', () => {
    const wasOpen = document.body.classList.contains('menu');
    const focusInside = panel.contains(document.activeElement);
    if (wasOpen) toggle(false);
    panel.inert = mobile.matches;
    if (mobile.matches && focusInside) opener.focus();
    if (!mobile.matches && wasOpen) nav.querySelector('[aria-current]')?.focus();
  });
  window.addEventListener('hashchange', () => {
    if (document.body.classList.contains('menu')) toggle(false);
  });
})();
