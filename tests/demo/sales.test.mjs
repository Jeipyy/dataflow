import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {selectSales} from '../../demo/static/analytics.js';
import {csv, orderSales} from '../../demo/static/export.js';

const {records} = JSON.parse(readFileSync('dist/dataflow/examples.json', 'utf8')).demo;

test('literal search, stable ID tie breaker and export of all matches', () => {
  assert.equal(selectSales(records, {q:' d0001 '}).length, 1);
  assert.equal(selectSales(records, {q:'%'}).length, 0);
  const matches = selectSales(records, {q:'INALÁMBRICO'});
  assert.ok(matches.length > 50);
  const sorted = orderSales(matches, 'amount_desc');
  for (let i = 1; i < sorted.length; i++) {
    const [a, b] = [sorted[i - 1], sorted[i]];
    assert.ok(a.amount > b.amount || (a.amount === b.amount && a.sale_id < b.sale_id));
  }
  assert.equal(csv(sorted).split('\r\n').length, matches.length + 2);
  assert.match(csv(sorted), /Mouse Inalámbrico/);
});

test('quote cells and neutralize formulas, controls and full-width operators', () => {
  const data = csv([{...records[0], sale_id:'  =3', product:'\u200bX,"y"', category:'＋z'}]);
  assert.ok(data.includes("\"'  =3\""));
  assert.ok(data.includes("\"'\u200bX,\"\"y\"\"\""));
  assert.ok(data.includes("\"'＋z\""));
});
