// Runs the tester, the style list and the character viewer of a specimen page. The page describes its font in `SPEC`.
const $ = (q, el = document) => el.querySelector(q);
const make = (tag, props = {}, ...kids) => {
  const el = Object.assign(document.createElement(tag), props);
  el.append(...kids);
  return el;
};
const settings = (values) => Object.entries(values).map(([tag, v]) => `'${tag}' ${v}`).join(', ');

const tester = $('.tester');
const line = $('.line', tester);
const now = Object.fromEntries(SPEC.axes.map((a) => [a.tag, a.value]));
const sliders = {};
let size;

function draw() {
  line.style.fontVariationSettings = settings(now);
  for (const a of SPEC.axes) {
    sliders[a.tag].value = now[a.tag];
    sliders[a.tag].previousElementSibling.textContent = a.max > 1 ? Math.round(now[a.tag]) : (+now[a.tag]).toFixed(2);
  }
}
function slider(name, min, max, step, value, on) {
  const input = make('input', { type: 'range', min, max, step, value });
  input.oninput = () => on(+input.value);
  $('.panel', tester).append(make('label', {}, make('span', { textContent: name }), make('output'), input));
  return input;
}
const setSize = (v) => {
  line.style.fontSize = `${v}px`;
  size.value = v;
  size.previousElementSibling.textContent = Math.round(v);
};
size = slider('Size', 16, 400, 1, 100, setSize);
for (const a of SPEC.axes) sliders[a.tag] = slider(a.name, a.min, a.max, a.max > 1 ? 1 : 0.01, a.value, (v) => (play(false), (now[a.tag] = v), draw()));

const buttons = $('.actions', tester);
const toggle = (text, pressed, on) => {
  const b = make('button', { type: 'button', className: 'button', textContent: text });
  b.setAttribute('aria-pressed', pressed);
  b.onclick = () => {
    const next = b.getAttribute('aria-pressed') !== 'true';
    b.setAttribute('aria-pressed', next);
    on(next);
  };
  buttons.append(b);
  return b;
};
const features = {};
for (const f of SPEC.features || []) {
  toggle(f.name, !!f.on, (on) => {
    features[f.tag] = on !== !!f.on ? 1 : 0; // a feature that starts on is the font's default, so pressing it off is what needs a tag
    line.style.fontFeatureSettings = settings(features);
  });
}
let playing = false;
const player = toggle('Play', false, (on) => play(on));
function play(on) {
  if (on === playing) return;
  playing = on;
  player.setAttribute('aria-pressed', on);
  const start = performance.now();
  const from = { ...now };
  const step = (t) => {
    if (!playing) return;
    SPEC.axes.forEach((a, i) => {
      const mid = (a.min + a.max) / 2;
      const wave = mid + ((a.max - a.min) / 2) * Math.sin((t - start) / (900 + 500 * i));
      const ease = Math.min((t - start) / 900, 1);
      now[a.tag] = from[a.tag] + (wave - from[a.tag]) * ease;
    });
    draw();
    requestAnimationFrame(step);
  };
  if (on) requestAnimationFrame(step);
}
let colour = 0;
const paint = () => {
  const [b, i] = SPEC.colours[colour % SPEC.colours.length];
  tester.style.setProperty('--b', b);
  tester.style.setProperty('--i', i);
};
const recolour = make('button', { type: 'button', className: 'button', textContent: 'Change colours' });
recolour.onclick = () => (colour++, paint());
buttons.append(recolour);
paint();
draw();
setSize(Math.max(56, Math.min(innerWidth * SPEC.fit, 260)));

for (const s of SPEC.styles) {
  const values = Object.fromEntries(SPEC.axes.map((a) => [a.tag, s[a.tag] ?? a.value]));
  const b = make('button', { type: 'button', textContent: s.name });
  b.style.fontVariationSettings = settings(values);
  b.onclick = () => {
    play(false);
    Object.assign(now, values);
    draw();
    tester.scrollIntoView();
  };
  $('.styles').append(make('li', {}, b));
}

const stage = $('.stage b');
const caption = $('.big p');
let chosen;
function choose(button, c) {
  chosen?.setAttribute('aria-pressed', false);
  (chosen = button).setAttribute('aria-pressed', true);
  stage.textContent = c.text;
  stage.style.fontFeatureSettings = button.style.fontFeatureSettings;
  caption.replaceChildren(c.name, make('br'), c.how);
}
for (const set of SPEC.characters) {
  const grid = make('div', { className: 'grid' });
  for (const item of set.items) {
    const c = typeof item === 'string' ? { text: item, name: SPEC.nameOf(item), how: `U+${item.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')}` } : item;
    const b = make('button', { type: 'button', textContent: c.text });
    b.setAttribute('aria-label', c.name);
    b.setAttribute('aria-pressed', false);
    if (c.feature) b.style.fontFeatureSettings = `'${c.feature}' 1`;
    b.onclick = () => choose(b, c);
    b.onpointerenter = (e) => e.pointerType === 'mouse' && choose(b, c);
    grid.append(b);
    if (c.text === SPEC.first && !chosen) choose(b, c);
  }
  $('.sets').append(make('h3', { textContent: set.name }), grid);
}

// Block shadows: data-deep="colour depth, colour depth" stacks copies of the letters down and to the right
document.querySelectorAll('[data-deep]').forEach(top => {
  let from = 1;
  const layers = top.dataset.deep.split(',').flatMap(part => {
    const [colour, depth] = part.trim().split(' '), made = [];
    for (; from <= depth; from++) {
      const copy = top.cloneNode(true);
      copy.removeAttribute('data-deep');
      copy.setAttribute('fill', colour);
      if (top.closest('[stroke]')) copy.setAttribute('stroke', colour);
      copy.setAttribute('transform', `translate(${from} ${from})`);
      made.push(copy);
    }
    return made;
  });
  top.before(...layers.reverse());
});
