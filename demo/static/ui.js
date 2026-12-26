export const $ = selector => document.querySelector(selector);

export function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

export function row(...values) {
  const tr = element('tr');
  for (const value of values) {
    const td = element('td');
    td.append(value);
    tr.append(td);
  }
  return tr;
}

export function categories(form, rows) {
  const select = form.elements.category;
  const previous = select.value;
  const names = [...new Set(rows.map(r => r.category))].sort();
  select.replaceChildren(new Option('Todas las categorías', ''), ...names.map(name => new Option(name)));
  select.value = names.includes(previous) ? previous : '';
}

export function invalidRange(form, message) {
  const {start, end} = form.elements;
  const invalid = !start.validity.valid || !end.validity.valid;
  const reversed = end.value && start.value > end.value;
  message.hidden = !invalid && !reversed;
  message.textContent = invalid ? 'Completa las fechas o déjalas vacías.'
    : reversed ? 'La fecha inicial debe ser anterior o igual a la final.' : '';
  return !message.hidden;
}

export function liveForm(form, render) {
  form.addEventListener('input', render);
  form.addEventListener('submit', event => { event.preventDefault(); render(); });
  // The browser restores the controls after dispatching the reset event.
  form.addEventListener('reset', () => setTimeout(() => {
    if (!form.closest('[data-page]').hidden) render();
  }, 0));
}
