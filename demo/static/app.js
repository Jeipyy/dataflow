import {dashboard} from './dashboard.js';
import {explorer} from './sales.js';
import {imports} from './imports.js';
import {createSession} from './session.js';
import {$, element, notify, row} from './ui.js';
import {number} from './analytics.js';

function renderHistory(history) {
  $('#recent').replaceChildren(...history.slice(0, 5).map(({example, inserted}) => {
    const item = element('div', undefined, 'row');
    item.append(element('span', example.filename), element('p', number(inserted) + ' nuevas'));
    return item;
  }));
  $('#history tbody').replaceChildren(...history.map(({example, inserted, existing, conflicts}, i) =>
    row(i === history.length - 1 ? 'Carga inicial' : 'Simulación ' + (history.length - 1 - i),
      example.filename, number(example.total_rows), number(example.records.length),
      example.invalid_rows, example.duplicate_rows, example.conflict_rows,
      number(inserted), number(existing), conflicts)));
}

function start(examples) {
  const state = createSession(examples.demo);
  const overview = dashboard(state);
  const pages = new Map([
    ['dashboard', overview.show],
    ['upload', imports(state, examples)],
    ['sales', explorer(state)],
    ['imports', () => renderHistory(state.history)],
    ['about', () => {}]
  ]);

  function navigate(event) {
    const hash = location.hash.slice(1);
    const current = pages.has(hash) ? hash : 'dashboard';
    if (current !== 'dashboard') overview.leave();
    document.querySelectorAll('[data-page]').forEach(page => {
      page.hidden = page.dataset.page !== current;
    });
    document.querySelectorAll('nav a[href^="#"]').forEach(link => {
      if (link.hash === '#' + current) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    document.title = $('[data-page]:not([hidden]) h1').textContent + ' · DataFlow';
    document.dispatchEvent(new Event('sectionchange'));
    if (event) $('[data-page]:not([hidden])').classList.add('visited');
    if (current === 'dashboard') renderHistory(state.history);
    pages.get(current)();
    window.scrollTo(0, 0);
    if (event) $('#content').focus({preventScroll:true});
  }
  $('.skip').addEventListener('click', event => {
    event.preventDefault();
    $('#content').focus();
  });
  window.addEventListener('hashchange', navigate);
  $('#restore').onclick = () => {
    Object.assign(state, createSession(examples.demo));
    $('#overview').reset();
    $('#search').reset();
    location.hash = 'dashboard';
    notify('Se restablecieron las ventas originales.');
  };
  navigate();
  $('#loading').hidden = true;
}

async function load() {
  $('#loading').hidden = false;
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
