const form = document.querySelector('#field');
const result = document.querySelector('#result');
const scale = JSON.parse(document.querySelector('#scale').textContent);

const el = (tag, cls, ...content) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...content);
  return node;
};
const capital = word => word[0].toUpperCase() + word.slice(1);

const VERDICTS = {
  clear: name => [`${capital(name)} suits this field`,
    'Fields like this one are in the data, and this crop clearly fits best.'],
  close: name => [`${capital(name)} leads, but it is close`,
    'More than one crop fits. Compare the three below, and let price, water and seed decide.'],
  unfamiliar: () => ['Ask an expert before planting here',
    'No field in the data looks like this one, so the ranking below is only a guess. Check the numbers for a typing mistake, then ask your agriculture office.'],
};

function comparison(crop) {
  const box = el('div', '');
  const legend = el('p', 'legend', el('i', 'band'), `where ${crop.crop} grew in the data`, el('i', 'dot'), 'your field');
  box.append(legend);
  for (const f of crop.factors) {
    const [min, max] = scale[f.factor];
    const at = v => Math.min(100, Math.max(0, (v - min) / (max - min) * 100));
    const band = el('i', 'band'), dot = el('i', 'dot');
    band.style.left = at(f.low) + '%';
    band.style.width = at(f.high) - at(f.low) + '%';
    dot.style.left = at(f.value) + '%';
    const unit = f.unit && (f.unit === 'mm' ? ' mm' : f.unit);
    const range = `${f.low} to ${f.high}${unit}`;
    const says = f.fit === 'ok' ? `${f.value}${unit} is in range` : `${f.value}${unit} is too ${f.fit}, grew at ${range}`;
    box.append(el('div', 'row' + (f.fit === 'ok' ? '' : ' off'), el('span', '', f.label), el('div', 'track', band, dot), el('span', 'says', says)));
  }
  return box;
}

function show(reply) {
  const [title, why] = VERDICTS[reply.status](reply.crops[0].crop);
  const detail = el('div', '');
  const tabs = reply.crops.map(crop => {
    const tab = el('button', '', el('b', '', crop.crop), `${Math.round(crop.score * 100)}% of the vote`);
    tab.type = 'button';
    tab.onclick = () => {
      tabs.forEach(t => t.setAttribute('aria-pressed', t === tab));
      detail.replaceChildren(comparison(crop));
    };
    return tab;
  });
  result.className = reply.status === 'unfamiliar' ? 'warn' : '';
  result.replaceChildren(el('h2', 'verdict', title), el('p', 'why', why), el('div', 'crops', ...tabs), detail);
  tabs[0].click();
}

function markErrors(errors) {
  for (const input of form.querySelectorAll('.input input')) {
    input.setAttribute('aria-invalid', input.id in errors);
    document.getElementById(input.id + '-error').textContent = errors[input.id] || '';
  }
  form.querySelector('[aria-invalid=true]')?.focus();
}

form.onsubmit = async event => {
  event.preventDefault();
  const body = {};
  for (const input of form.querySelectorAll('.input input')) body[input.id] = input.value;
  const go = form.querySelector('.go');
  go.disabled = true;
  try {
    const response = await fetch('/api/recommend', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    const reply = await response.json();
    markErrors(reply.errors || {});
    if (response.ok) {
      show(reply);
      if (matchMedia('(max-width: 860px)').matches) result.scrollIntoView();
    }
  } catch {
    result.className = 'warn';
    result.replaceChildren(el('p', '', 'The server did not answer. Try again in a moment.'));
  }
  go.disabled = false;
};

for (const button of document.querySelectorAll('[data-example]')) {
  button.onclick = () => {
    const values = button.dataset.example.split(',');
    form.querySelectorAll('.input input').forEach((input, i) => { input.value = values[i]; });
    form.requestSubmit();
  };
}

const fetchButton = document.querySelector('#fetch');
if (fetchButton) {
  const town = document.querySelector('#town'), error = document.querySelector('#town-error');
  const fill = async () => {
    fetchButton.disabled = true;
    error.textContent = '';
    try {
      const response = await fetch('/api/weather?town=' + encodeURIComponent(town.value));
      const reply = await response.json();
      if (!response.ok) throw new Error(reply.error);
      form.elements.temperature.value = reply.temperature;
      form.elements.humidity.value = reply.humidity;
    } catch (problem) {
      error.textContent = problem.message;
    }
    fetchButton.disabled = false;
  };
  fetchButton.onclick = fill;
  town.onkeydown = event => { if (event.key === 'Enter') { event.preventDefault(); fill(); } };
}
