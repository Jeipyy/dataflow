// Revenue, sales and units are integers. The ticket is an integer number of cents.
const numbers = new Intl.NumberFormat('es-CL');
export function labels([revenue, sales, units, cents]) {
  const fraction = cents % 100n;
  return [
    '$' + numbers.format(revenue), numbers.format(sales), numbers.format(units),
    '$' + numbers.format(cents / 100n) + (fraction ? ',' + String(fraction).padStart(2, '0') : '')
  ];
}

// One pending frame for all four cards. Only the time fraction uses floating point.
export function counter(paint, clock = window) {
  let frame, target, current = [0n, 0n, 0n, 0n];

  function finish() {
    if (frame === undefined) return;
    clock.cancelAnimationFrame(frame);
    frame = undefined;
    current = target;
    paint(target);
  }

  function update(values, duration) {
    if (target && values.every((value, i) => value === target[i])) return;
    if (frame !== undefined) clock.cancelAnimationFrame(frame);
    target = values;
    const from = current;
    const start = clock.performance.now();
    function tick(now) {
      const t = duration ? Math.max(0, (now - start) / duration) : 1;
      if (t >= 1) {
        frame = undefined;
        current = target;
      } else {
        const amount = BigInt(Math.floor((1 - (1 - t) ** 3) * 1000000));
        current = from.map((n, i) => n + (target[i] - n) * amount / 1000000n);
        // Keep whole-peso tickets compact when both endpoints are whole pesos.
        if (!(from[3] % 100n || target[3] % 100n)) current[3] -= current[3] % 100n;
        frame = clock.requestAnimationFrame(tick);
      }
      paint(current);
    }
    tick(start);
  }
  return {update, finish};
}

export function metricCards(container) {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const style = getComputedStyle(document.documentElement);
  const duration = name => parseFloat(style.getPropertyValue('--motion-' + name));
  const fields = [...container.querySelectorAll('.metric strong')];
  const readings = fields.map(field => {
    const reading = document.createElement('span');
    reading.className = 'metric-reading';
    field.after(reading);
    field.setAttribute('aria-hidden', 'true');
    return reading;
  });
  let initial = true;
  const animation = counter(values => {
    labels(values).forEach((text, i) => {
      if (fields[i].textContent !== text) fields[i].textContent = text;
    });
  });
  reduced.addEventListener('change', () => {
    if (reduced.matches) animation.finish();
  });
  return {
    finish:animation.finish,
    update(values) {
      labels(values).forEach((text, i) => {
        if (readings[i].textContent !== text) readings[i].textContent = text;
      });
      animation.update(values, reduced.matches ? 0 : duration(initial ? 'count' : 'slow'));
      initial = false;
    }
  };
}
