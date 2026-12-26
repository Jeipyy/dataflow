import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {periodStart, selectSales, summarize, ticket} from '../../demo/static/analytics.js';

const examples = JSON.parse(readFileSync('dist/dataflow/examples.json', 'utf8'));
const {records} = examples.demo;

test('every example agrees with Python totals, rankings and monthly revenue', () => {
  for (const {records, metrics} of Object.values(examples)) {
    const result = summarize(records);
    assert.equal(result.sales, metrics.sales);
    assert.equal(result.units, metrics.units);
    assert.equal(result.revenue, BigInt(metrics.revenue));
    assert.deepEqual(result.volume, metrics.product_units);
    assert.deepEqual(result.income, metrics.product_revenue.map(([name, n]) => [name, BigInt(n)]));
    assert.deepEqual(result.groups.map(g => [g.label, Number(g.value)]), metrics.category_revenue);
    assert.deepEqual(result.months.map(m => [m.month, Number(m.value)]), Object.entries(metrics.monthly_revenue));
  }
});

test('inclusive ranges, month with one category and rolling periods', () => {
  const category = 'Monitores';
  const latest = records.map(row => row.date).sort().at(-1);
  assert.equal(periodStart(latest, 'year'), '2026-01-01');
  assert.equal(periodStart(latest, '90'), '2026-10-03');
  for (const [filters, expected] of [
    [{}, [1000, 2350, 106510000n, '$106.510']],
    [{category}, [147, 185, 31250000n, '$212.585,03']],
    [{category, start:'2026-02-01', end:'2026-02-28'}, [3, 5, 750000n, '$250.000']],
    [{start:periodStart(latest, '30'), end:latest}, [124, 298, 13725000n, '$110.685,48']],
    [{end:'2020-01-01'}, [0, 0, 0n, '$0']]
  ]) {
    const s = summarize(selectSales(records, filters));
    assert.deepEqual([s.sales, s.units, s.revenue, s.average], expected);
  }
  assert.equal(selectSales(records, {start:latest, end:latest}).length,
    records.filter(row => row.date === latest).length);
});

test('CLP averages preserve fractional cents, ties and large integers', () => {
  assert.equal(ticket(1n, 8), '$0,13');
  assert.equal(ticket(113000n, 3), '$37.666,67');
  assert.equal(ticket(9007199254740993n, 1), '$9.007.199.254.740.993');
});
