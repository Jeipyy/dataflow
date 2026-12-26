(() => {
  const form = document.querySelector('#upload');
  const input = form.querySelector('[type=file]');
  const zone = form.querySelector('.drop');
  const selection = form.querySelector('#selection');
  const problem = form.querySelector('#problem');
  const submit = form.querySelector('[type=submit]');
  const size = new Intl.NumberFormat('es-CL');

  function update(files) {
    const file = files[0];
    let error = '';
    if (files.length > 1) error = 'Selecciona un solo archivo.';
    else if (file && !/\.csv$/i.test(file.name)) error = 'Elige un archivo con extensión .csv.';
    else if (file?.size > 5 * 1024 * 1024) error = 'El archivo supera los 5 MiB.';
    else if (file?.size === 0) error = 'El archivo está vacío.';
    problem.textContent = error;
    problem.hidden = !error;
    selection.hidden = !file || !!error;
    if (selection.hidden) input.value = '';
    else {
      input.files = files;
      selection.querySelector('span').textContent = file.name + ' · ' + size.format(file.size) + ' bytes';
    }
    zone.classList.toggle('selected', !selection.hidden);
  }
  input.addEventListener('change', () => update(input.files));
  selection.querySelector('button').addEventListener('click', () => {
    update([]);
    input.focus();
  });
  zone.addEventListener('dragover', e => {
    e.preventDefault();
    zone.classList.add('over');
  });
  zone.addEventListener('dragleave', () => zone.classList.remove('over'));
  zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.classList.remove('over');
    update(e.dataTransfer.files);
  });
  const original = submit.textContent;
  form.addEventListener('submit', () => {
    submit.disabled = true;
    submit.textContent = 'Procesando…';
    form.setAttribute('aria-busy', 'true');
  });
  window.addEventListener('pageshow', () => {
    if (submit.disabled) submit.textContent = original;
    submit.disabled = false;
    form.removeAttribute('aria-busy');
    update(input.files);
  });
})();
