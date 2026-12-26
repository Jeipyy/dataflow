import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {summarize} from '../../demo/static/analytics.js';
import {confirmImport, createSession, preview} from '../../demo/static/session.js';

const {demo, invalid, sample} = JSON.parse(readFileSync('dist/dataflow/examples.json', 'utf8'));

test('preview is read-only, repeat imports are idempotent and sessions reset independently', () => {
  const state = createSession(demo);
  assert.equal(preview(state.rows, invalid).added.length, 3);
  assert.equal(state.rows.length, 1000);
  assert.equal(state.history.length, 1);
  assert.equal(confirmImport(state, demo).inserted, 0);
  assert.equal(confirmImport(state, invalid).inserted, 3);
  assert.equal(confirmImport(state, invalid).existing, 3);
  const result = summarize(state.rows);
  assert.deepEqual([result.sales, result.units, result.revenue], [1003, 2354, 106623000n]);
  assert.equal(confirmImport(state, sample).inserted, 20);
  assert.equal(state.history[0].example.filename, sample.filename);
  assert.equal(createSession(demo).rows.length, 1000);
});

test('business conflicts never overwrite a sale, and source line numbers are immaterial', () => {
  const state = createSession(sample);
  const original = state.rows[0];
  const edit = changes => ({records:[{...original, ...changes}]});
  assert.equal(confirmImport(state, edit({line:900})).existing, 1);
  for (const field of ['quantity', 'unit_price', 'category', 'date', 'product']) {
    assert.equal(confirmImport(state, edit({[field]:'changed'})).conflicts, 1);
  }
  assert.equal(state.rows.length, 20);
  assert.equal(state.rows[0], original);
  assert.equal(confirmImport(state, edit({sale_id:'s001'})).inserted, 1);
});
