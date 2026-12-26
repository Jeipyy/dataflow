import {clp, dateLabel, number, periodStart, selectSales, summarize, ticketCents} from './analytics.js';
import {metricCards} from './js/metrics.js';
import {$, categories, element, invalidRange, liveForm, row} from './ui.js';

function spark(line, values) {
  const low = Math.min(...values), high = Math.max(...values);
  const points = values.map((v, i) => [
    i * 90 / (values.length - 1), high === low ? 16 : 28 - 24 * (v - low) / (high - low)
  ]);
  line.setAttribute('points', values.length > 1 ? points.join(' ') : '');
}

function ranking([name, value], tag = 'div') {
  const item = element(tag, undefined, tag === 'div' ? 'row' : '');
  item.append(element('span', name), element('b', typeof value === 'bigint' ? clp(value) : number(value)));
  return item;
}

function renderStats(stats, cards) {
  const {months, groups, revenue, units, sales, income, volume} = stats;
  const series = [m => Number(m.value), m => m.sales, m => m.units, m => Number(m.value) / m.sales];
  document.querySelectorAll('.metric').forEach((card, i) => {
    spark(card.querySelector('polyline'), months.map(series[i]));
  });
  $('.trend small').textContent = [...new Set(months.map(m => m.year))].join(' – ') + ' · CLP';
  $('.trend tbody').replaceChildren(...months.map(m => row(m.month, m.amount, m.sales, m.units, m.ticket)));
  $('.distribution .row small').textContent = groups.length + ' en total';
  $('.ring div').hidden = false;
  $('.ring b').textContent = clp(revenue);
  $('.legend').replaceChildren(...groups.map(g => {
    const li = element('li');
    li.append(element('span', g.label), element('b', g.amount), element('small', g.share));
    return li;
  }));
  const list = $('#volume');
  const top = volume.slice(0, 5);
  while (list.children.length > top.length * 2) list.lastElementChild.remove();
  top.forEach(([name, count], index) => {
    const offset = index * 2;
    if (!list.children[offset]) list.append(ranking([name, count]), element('progress'));
    const label = list.children[offset];
    label.firstElementChild.textContent = name;
    label.lastElementChild.textContent = number(count);
    const track = list.children[offset + 1];
    const bar = track.querySelector('progress') || track;
    bar.setAttribute('aria-label', name);
    bar.max = volume[0][1];
    bar.value = count;
  });
  cards.update([revenue, BigInt(sales), BigInt(units), ticketCents(revenue, sales)]);
  $('.rankings section:last-child small').textContent = income.length + ' en total';
  const leaders = $('.rankings ol');
  const items = income.slice(0, 5).map(pair => ranking(pair, 'li'));
  if (items.some((item, i) => !item.isEqualNode(leaders.children[i] || null)) ||
      items.length !== leaders.children.length) leaders.replaceChildren(...items);
  $('#ranking').hidden = income.length <= 5;
  document.querySelectorAll('#ranking .grid > div > div').forEach((list, i) =>
    list.replaceChildren(...[volume, income][i].slice(0, 10).map(pair => ranking(pair))));
  drawSalesCharts(stats);
}

export function dashboard(state) {
  const form = $('#overview');
  const cards = metricCards($('.metrics'));
  const {period, start, end} = form.elements;
  const mobile = matchMedia('(max-width: 760px)');
  const adapt = () => { $('.filter-panel').open = !mobile.matches; };
  mobile.addEventListener('change', adapt);
  adapt();

  function render() {
    const latest = state.rows.reduce((day, sale) => sale.date > day ? sale.date : day, '');
    period.querySelector('[value=year]').textContent = 'Año ' + latest.slice(0, 4);
    const quick = !['all', 'custom'].includes(period.value);
    if (quick || period.value === 'all') {
      start.value = quick ? periodStart(latest, period.value) : '';
      end.value = quick ? latest : '';
    }
    form.querySelector('small').hidden = !quick;
    form.querySelector('small').textContent = 'Período hasta la última venta disponible (' + dateLabel(latest) + ').';
    const filters = Object.fromEntries(new FormData(form));
    $('.filter-panel summary span').textContent = ['Filtros', filters.category,
      dateLabel(filters.start), dateLabel(filters.end)].filter(Boolean).join(' · ');
    const invalid = invalidRange(form, $('#range-error'));
    const rows = invalid ? [] : selectSales(state.rows, filters);
    $('#no-sales').hidden = invalid || rows.length > 0;
    $('#results').hidden = !rows.length;
    if (rows.length) renderStats(summarize(rows), cards);
    else cards.finish();
  }
  for (const field of [start, end]) field.addEventListener('input', () => { period.value = 'custom'; });
  liveForm(form, render);
  return {show() { categories(form, state.rows); render(); }, leave:cards.finish};
}
