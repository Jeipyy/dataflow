export const $ = selector => document.querySelector(selector);

// A single, permanently mounted live region. Pause dismissal while reading or focusing.
const toast = $('#toast');
const close = toast.querySelector('button');
const message = toast.querySelector('[role=status]');
let dismissal, previousFocus;

function dismiss() {
  clearTimeout(dismissal);
  toast.classList.remove('visible');
  if (document.activeElement === close) previousFocus?.focus({preventScroll:true});
  close.hidden = true;
  message.textContent = '';
}

function schedule() {
  clearTimeout(dismissal);
  if (!close.hidden && !toast.matches(':focus-within') &&
      !(matchMedia('(hover: hover)').matches && toast.matches(':hover'))) {
    dismissal = setTimeout(dismiss, 5000);
  }
}

close.onclick = dismiss;
toast.onpointerenter = () => clearTimeout(dismissal);
toast.onpointerleave = schedule;
toast.onfocusin = event => {
  previousFocus = event.relatedTarget;
  clearTimeout(dismissal);
};
toast.onfocusout = () => queueMicrotask(schedule);

export function notify(text, tone = 'info') {
  toast.dataset.tone = tone;
  if (message.textContent !== text) message.textContent = text;
  close.hidden = false;
  toast.classList.add('visible');
  schedule();
}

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
