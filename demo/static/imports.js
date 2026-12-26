import {clp, number} from './analytics.js';
import {salesTable} from './sales.js';
import {confirmImport, preview} from './session.js';
import {$, element, row} from './ui.js';

function issueRow(issue) {
  const labels = {duplicate:'Duplicado', conflict:'Conflicto'};
  const kind = element('span', labels[issue.code] || 'Inválida',
    issue.code === 'duplicate' ? 'badge partial' : 'badge warning');
  return row(issue.line, issue.sale_id || '—', kind, issue.field, issue.value || 'Vacío', issue.message);
}

export function imports(state, examples) {
  const buttons = [...document.querySelectorAll('[data-example]')];
  const table = salesTable($('#accepted'));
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
  }

  function finish(message) {
    selected = null;
    buttons.forEach(button => button.setAttribute('aria-pressed', false));
    $('#preview').hidden = true;
    $('#receipt span').textContent = message;
    $('#receipt').hidden = false;
    $('#receipt').focus();
  }

  buttons.forEach(button => {
    button.onclick = () => show(examples[button.dataset.example]);
  });
  $('#cancel').onclick = () => finish('Simulación cancelada. Se conservaron las ventas de la sesión.');
  $('#confirm').onclick = () => {
    if (!selected) return;
    const result = confirmImport(state, selected);
    finish('Simulación completada · ' + number(result.inserted) + ' nuevas · ' +
      number(result.existing) + ' existentes · ' + result.conflicts + ' conflictos con la sesión');
  };
  return () => show(selected || examples.sample);
}
