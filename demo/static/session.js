// The ETL already validated and deduplicated this batch. Only compare it to the session.
export function preview(rows, example) {
  const stored = new Map(rows.map(row => [row.sale_id, row]));
  const fields = ['date', 'product', 'category', 'quantity', 'unit_price'];
  const added = [], existing = [], conflicts = [];
  for (const sale of example.records) {
    const previous = stored.get(sale.sale_id);
    if (!previous) added.push(sale);
    else if (fields.every(key => sale[key] === previous[key])) existing.push(sale.sale_id);
    else conflicts.push(sale.sale_id);
  }
  return {added, existing, conflicts};
}

export function confirmImport(state, example) {
  const {added, existing, conflicts} = preview(state.rows, example);
  const receipt = {example, inserted:added.length, existing:existing.length, conflicts:conflicts.length};
  state.rows.push(...added);
  state.history.unshift(receipt);
  return receipt;
}

export function createSession(initial) {
  const state = {rows:[], history:[]};
  confirmImport(state, initial);
  return state;
}
