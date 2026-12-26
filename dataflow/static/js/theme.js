(() => {
  const root = document.documentElement;
  const scheme = matchMedia('(prefers-color-scheme: dark)');
  let preference;
  try { preference = localStorage.getItem('dataflow-theme'); } catch {}
  function apply() {
    const mode = preference === 'light' || preference === 'dark'
      ? preference : scheme.matches ? 'dark' : 'light';
    const changed = root.dataset.theme !== mode;
    root.dataset.theme = mode;
    document.querySelectorAll('[data-mode]').forEach(button => {
      button.setAttribute('aria-pressed', button.dataset.mode === root.dataset.theme);
    });
    if (changed) document.dispatchEvent(new Event('themechange'));
  }
  apply();
  scheme.addEventListener('change', apply);
  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-mode]').forEach(button => {
      button.addEventListener('click', () => {
        preference = button.dataset.mode;
        try { localStorage.setItem('dataflow-theme', preference); } catch {}
        apply();
      });
    });
    apply();
  });
})();
