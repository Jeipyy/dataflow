import test from 'node:test';
import assert from 'node:assert/strict';
import {counter, labels} from '../../dataflow/static/js/metrics.js';

function setup() {
  const pending = new Map();
  const frames = [];
  let time = 0, id = 0;
  const clock = {
    performance:{now:() => time},
    requestAnimationFrame(fn) { pending.set(++id, fn); return id; },
    cancelAnimationFrame(key) { pending.delete(key); }
  };
  function step(ms) {
    time += ms;
    assert.equal(pending.size, 1);
    const [key, next] = pending.entries().next().value;
    pending.delete(key);
    next(time);
  }
  return {frames, pending, step, ...counter(values => frames.push(values), clock)};
}

const full = [106510000n, 1000n, 2350n, 10651000n];
const filtered = [31250000n, 147n, 185n, 21258503n];

test('interruptions descend from the displayed values with only one pending frame', () => {
  const c = setup();
  c.update(full, 800);
  c.step(400);
  const middle = c.frames.at(-1);
  assert.ok(middle[0] > filtered[0] && middle[0] < full[0]);
  c.update(filtered, 300);
  assert.deepEqual(c.frames.at(-1), middle);
  c.step(100);
  assert.ok(c.frames.at(-1)[0] < middle[0]);
  c.update(full, 300);
  c.update(filtered, 300);
  c.step(300);
  assert.deepEqual(labels(c.frames.at(-1)), ['$31.250.000', '147', '185', '$212.585,03']);
  assert.equal(c.pending.size, 0);
});

test('instant and interrupted motion always finish on the exact latest value', () => {
  const c = setup();
  c.update(full, 0);
  assert.equal(c.pending.size, 0);
  assert.deepEqual(labels(c.frames.at(-1)), ['$106.510.000', '1.000', '2.350', '$106.510']);
  const large = [9007199254740993n, 1n, 2n, 900719925474099301n];
  c.update(large, 300);
  c.step(80);
  c.finish();
  assert.equal(c.pending.size, 0);
  assert.deepEqual(labels(c.frames.at(-1)), ['$9.007.199.254.740.993','1','2','$9.007.199.254.740.993,01']);
});
