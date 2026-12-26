(() => {
  const panel = document.querySelector('#side');
  const opener = document.querySelector('#open');
  const close = document.querySelector('#close');
  const mobile = matchMedia('(max-width: 900px)');
  function toggle(open) {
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
    if (document.body.classList.contains('menu')) toggle(false);
  });
})();
