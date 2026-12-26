import {compare} from './analytics.js';

export function orderSales(rows, sort) {
  const [field, direction] = sort.split('_');
  const sign = direction === 'asc' ? 1 : -1;
  return [...rows].sort((a, b) =>
    sign * compare(a[field], b[field]) || compare(a.sale_id, b.sale_id));
}

const fields = ['sale_id', 'date', 'product', 'category', 'quantity', 'unit_price'];

function quoted(value) {
  // Match the spreadsheet protection used in dataflow/web/export.py.
  const guard = /^\s*[\p{Cc}\p{Cf}=+\-@＝＋－＠]/u.test(value) ? "'" : '';
  return '"' + guard + String(value).replaceAll('"', '""') + '"';
}

export function csv(rows) {
  const lines = [fields, ...rows.map(sale => fields.map(field => sale[field]))];
  return lines.map(line => line.map(quoted).join(',') + '\r\n').join('');
}

export function download(rows) {
  const file = new Blob([csv(rows)], {type:'text/csv;charset=utf-8'});
  const link = document.createElement('a');
  link.download = 'dataflow-ventas.csv';
  link.href = URL.createObjectURL(file);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
