import {dashboard} from './dashboard.js';
import {explorer} from './sales.js';
import {imports} from './imports.js';
import {createSession} from './session.js';
import {$} from './ui.js';

function start(examples) {
  const state = createSession(examples.demo);
  const pages = new Map([
    ['dashboard', dashboard(state)],
    ['upload', imports(state, examples)],
    ['sales', explorer(state)]
  ]);

  function navigate() {
    const hash = location.hash.slice(1);
    const current = pages.has(hash) ? hash : 'dashboard';
    document.querySelectorAll('[data-page]').forEach(page => {
      page.hidden = page.dataset.page !== current;
    });
    document.querySelectorAll('nav a[href^="#"]').forEach(link => {
      if (link.hash === '#' + current) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    document.title = $('[data-page]:not([hidden]) h1').textContent + ' · DataFlow';
    pages.get(current)();
    window.scrollTo(0, 0);
    $('#content').focus({preventScroll:true});
  }
  $('.skip').addEventListener('click', event => {
    event.preventDefault();
    $('#content').focus();
  });
  window.addEventListener('hashchange', navigate);
  navigate();
  $('#loading').hidden = true;
}

async function load() {
  try {
    const response = await fetch('examples.json');
    if (!response.ok) throw Error('Datos no disponibles');
    const examples = await response.json();
    await document.fonts.ready;
    start(examples);
  } catch (error) {
    $('#loading').textContent = 'No se pudo cargar la demo. Revisa la conexión y recarga la página.';
    console.error(error);
  }
}
load();
