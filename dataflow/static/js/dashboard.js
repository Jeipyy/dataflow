import {metricCards} from './metrics.js';

(() => {
  const mobile = matchMedia('(max-width: 760px)');
  const panel = document.querySelector('.filter-panel');
  const adapt = () => { panel.open = !mobile.matches; };
  adapt();
  mobile.addEventListener('change', adapt);
  const period = document.querySelector('[data-latest]');
  if (period) {
    period.parentElement.hidden = false;
    const { start, end } = period.form.elements;
    const anchor = document.querySelector('#anchor');
    period.addEventListener('change', () => {
      const choice = period.value;
      anchor.hidden = ['all', 'custom'].includes(choice);
      if (choice === 'custom') return;
      start.value = end.value = '';
      if (choice === 'all') return;
      end.value = period.dataset.latest;
      const date = new Date(end.value + 'T00:00:00Z');
      if (choice === 'year') date.setUTCMonth(0, 1);
      else date.setUTCDate(date.getUTCDate() - Number(choice) + 1);
      start.value = date.getUTCFullYear() < 1 ? '0001-01-01' : date.toISOString().slice(0, 10);
    });
    for (const field of [start, end]) field.addEventListener('input', () => {
      period.value = 'custom';
      anchor.hidden = true;
    });
  }

  const cards = document.querySelector('.metrics');
  if (cards) metricCards(cards).update(cards.dataset.values.split(' ').map(BigInt));
  const source = document.querySelector('#series');
  if (!source || !window.Chart) return;
  const { months, groups } = JSON.parse(source.textContent);
  const draw = () => drawSalesCharts({months, groups});
  document.fonts.ready.then(() => {
    draw();
    document.querySelector('.trend details').open = false;
    document.addEventListener('themechange', draw);
  });
})();
