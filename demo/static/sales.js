import {clp, dateLabel, number, selectSales} from './analytics.js';
import {download, orderSales} from './export.js';
import {$, categories, element, invalidRange, liveForm, notify, row} from './ui.js';

function saleRow(sale) {
  return row(sale.sale_id, dateLabel(sale.date), sale.product,
    element('span', sale.category, 'badge neutral'), number(sale.quantity),
    clp(sale.unit_price), clp(sale.amount));
}

export function salesTable(container) {
  const body = container.querySelector('tbody');
  const pager = container.querySelector('.pager');
  const [prev, next] = pager.querySelectorAll('button');
  let rows, size, page;
  function show(index) {
    page = index;
    const start = index * size;
    body.replaceChildren(...rows.slice(start, start + size).map(saleRow));
    prev.disabled = page === 0;
    next.disabled = start + size >= rows.length;
    pager.hidden = rows.length <= size;
    pager.querySelector('span').textContent = 'Página ' + (page + 1) + ' de ' +
      Math.ceil(rows.length / size) + ' · ' + number(rows.length) + ' ventas';
  }
  prev.onclick = () => show(page - 1);
  next.onclick = () => show(page + 1);
  return (data, limit = 20) => {
    rows = data;
    size = limit;
    show(0);
  };
}

export function explorer(state) {
  const form = $('#search');
  const table = salesTable($('#matches'));
  const button = $('#export');
  let matches = [];
  function render() {
    const filters = Object.fromEntries(new FormData(form));
    const invalid = invalidRange(form, $('#search-error'));
    matches = invalid ? [] : orderSales(selectSales(state.rows, filters), filters.sort);
    $('#matches').hidden = button.disabled = matches.length === 0;
    $('#matches .badge').textContent = number(matches.length);
    $('#no-matches').hidden = invalid || !!matches.length;
    table(matches, Number(filters.size));
  }
  liveForm(form, render);
  button.onclick = () => {
    download(matches);
    notify('CSV preparado para descargar · ' + number(matches.length) + ' registros');
  };
  return () => { categories(form, state.rows); render(); };
}
