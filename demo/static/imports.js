import {clp, number} from './analytics.js';
import {salesTable} from './sales.js';
import {confirmImport, preview} from './session.js';
import {$, element, notify, row} from './ui.js';

function issueRow(issue) {
  const labels = {duplicate:'Duplicado', conflict:'Conflicto'};
  const kind = element('span', labels[issue.code] || 'Inválida',
    issue.code === 'duplicate' ? 'badge partial' : 'badge warning');
  return row(issue.line, issue.sale_id || '—', kind, issue.field, issue.value || 'Vacío', issue.message);
}

export function imports(state, examples) {
  const buttons = [...document.querySelectorAll('[data-example]')];
  const table = salesTable($('#accepted'));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let reveal;
  reduced.addEventListener('change', () => { if (reduced.matches) reveal?.cancel(); });
  let selected;

  function show(example) {
    selected = example;
    for (const button of buttons) {
      button.setAttribute('aria-pressed', examples[button.dataset.example] === example);
    }
    $('#receipt').hidden = true;
    $('#preview').hidden = false;
    $('#original').href = 'data/' + example.filename;
    $('#counts').replaceChildren(...[
      ['Recibidas', number(example.total_rows)],
      ['Válidas', number(example.records.length)],
      ['Inválidas', number(example.invalid_rows)],
      ['Duplicados', number(example.duplicate_rows)],
      ['Conflictos', number(example.conflict_rows)],
      ['Ingresos válidos', clp(example.metrics.revenue)]
    ].map(([name, value]) => {
      const block = element('div');
      block.append(element('dt', name), element('dd', value));
      return block;
    }));
    const {added, existing, conflicts} = preview(state.rows, example);
    $('#comparison').textContent = number(added.length) + ' nuevas · ' +
      number(existing.length) + ' existentes · ' + conflicts.length + ' conflictos con la sesión';
    $('#issues').hidden = !example.errors.length;
    $('#issues tbody').replaceChildren(...example.errors.map(issueRow));
    table(example.records);
    reveal?.cancel();
    if (!reduced.matches) {
      reveal = $('#preview').animate(
        [{opacity:.65, transform:'translateY(5px)'}, {opacity:1, transform:'none'}],
        {duration:230, easing:'ease-out'}
      );
    }
  }

  function finish(message) {
    const trigger = buttons.find(button => examples[button.dataset.example] === selected);
    trigger?.focus();
    selected = null;
    buttons.forEach(button => button.setAttribute('aria-pressed', false));
    $('#preview').hidden = true;
    $('#receipt span').textContent = message;
    $('#receipt').hidden = false;
  }

  buttons.forEach(button => {
    button.onclick = () => {
      const example = examples[button.dataset.example];
      if (example !== selected) show(example);
    };
  });
  $('#cancel').onclick = () => {
    finish('Se conservaron las ventas de la sesión.');
    notify('Simulación cancelada.');
  };
  $('#confirm').onclick = () => {
    if (!selected) return;
    const result = confirmImport(state, selected);
    finish(selected.filename + ' · ' + number(result.inserted) + ' nuevas · ' +
      number(result.existing) + ' existentes · ' + result.conflicts + ' conflictos con la sesión');
    if (result.conflicts) notify('Se conservaron las ventas en conflicto.', 'warning');
    else if (!result.inserted) notify('No se encontraron ventas nuevas.', 'warning');
    else notify('Se añadieron ' + number(result.inserted) + ' ventas nuevas.', 'success');
  };
  return () => show(examples.sample);
}
