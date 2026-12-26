// Dates are ISO calendar days. Compare strings and do calendar arithmetic only in UTC.
export function periodStart(latest, period) {
  if (period === 'year') return latest.slice(0, 4) + '-01-01';
  const day = new Date(latest + 'T00:00:00Z');
  day.setUTCDate(day.getUTCDate() - Number(period) + 1);
  return day.toISOString().slice(0, 10);
}

export function selectSales(rows, {start, end, category, q = ''}) {
  const term = q.trim().toLowerCase();
  return rows.filter(row =>
    (!start || row.date >= start) && (!end || row.date <= end) &&
    (!category || row.category === category) &&
    (!term || row.product.toLowerCase().includes(term) || row.sale_id.toLowerCase().includes(term))
  );
}

const formatter = new Intl.NumberFormat('es-CL');
export const number = value => formatter.format(value);
export const clp = value => '$' + number(value);
export const dateLabel = day => day.split('-').reverse().join('/');

// Positive amounts only. Preserve half-up rounding even for totals above 2^53.
function rounded(numerator, denominator) {
  return (numerator + denominator / 2n) / denominator;
}

export function ticketCents(revenue, count) {
  return count ? rounded(revenue * 100n, BigInt(count)) : 0n;
}

export function ticket(revenue, count) {
  const cents = ticketCents(revenue, count);
  const fraction = cents % 100n;
  return clp(cents / 100n) + (fraction ? ',' + String(fraction).padStart(2, '0') : '');
}

export function compare(a, b) {
  return a === b ? 0 : a < b ? -1 : 1;
}

function ranked(map) {
  return [...map].sort(([a, x], [b, y]) => compare(y, x) || compare(a, b));
}

const labels = 'Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic'.split(' ');

export function summarize(rows) {
  let revenue = 0n, units = 0;
  const monthly = new Map(), categories = new Map(), volume = new Map(), income = new Map();
  for (const row of rows) {
    const {product, category, quantity} = row;
    const amount = BigInt(row.amount);
    revenue += amount;
    units += quantity;
    volume.set(product, (volume.get(product) || 0) + quantity);
    income.set(product, (income.get(product) || 0n) + amount);
    categories.set(category, (categories.get(category) || 0n) + amount);
    const key = row.date.slice(0, 7);
    if (!monthly.has(key)) monthly.set(key, {sales:0, value:0n, units:0});
    const totals = monthly.get(key);
    totals.sales++;
    totals.units += quantity;
    totals.value += amount;
  }
  const months = [...monthly.keys()].sort().map(month => {
    const {sales, value, units} = monthly.get(month);
    const [year, index] = month.split('-');
    return {month, year, label:labels[Number(index) - 1], value, amount:clp(value),
      sales, units, ticket:ticket(value, sales)};
  });
  const groups = ranked(categories).map(([label, value]) => {
    const tenths = rounded(value * 1000n, revenue);
    return {label, value, amount:clp(value), share:tenths / 10n + ',' + tenths % 10n + ' %'};
  });
  return {revenue, units, sales:rows.length, average:ticket(revenue, rows.length),
    months, groups, volume:ranked(volume), income:ranked(income)};
}
