"""Makes the try-it page, with the font inside it. Usage: python3 page.py Spiffy.ttf index.html"""

import base64
import io
import sys

from fontTools.ttLib import TTFont

font, buf = TTFont(sys.argv[1]), io.BytesIO()
font.flavor = 'woff2'
font.save(buf)
HTML = r'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spiffy</title>
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="icon.png">
<style>
@font-face { font-family: Spiffy; src: url(data:font/woff2;base64,FONT) format('woff2'); font-weight: 1 1000; font-stretch: 50% 150%; }
* { box-sizing: border-box; }
body { margin: 0; font-family: Spiffy; background: var(--b, #f2b632); color: var(--i, #1d1410); transition: background .3s, color .3s; font-variation-settings: 'wght' 600, 'wdth' 90, 'WONK' 0; }
main { padding: clamp(16px, 3vw, 40px); }
#text { outline: 0; font-size: clamp(64px, 19vw, 300px); line-height: 1.12; min-height: 1em; padding-bottom: .3em; overflow-wrap: anywhere; font-variation-settings: 'wght' var(--w), 'wdth' var(--d), 'WONK' var(--k), 'FLAR' var(--f); }
#panel { position: sticky; bottom: 0; z-index: 2; display: flex; flex-wrap: wrap; gap: 8px 28px; align-items: center; padding: 12px clamp(16px, 3vw, 40px); background: var(--i, #1d1410); color: var(--b, #f2b632); font-size: 20px; }
label { display: flex; gap: 10px; align-items: center; min-height: 44px; }
input { width: 150px; accent-color: var(--b, #f2b632); }
output { min-width: 2.4em; }
button { font: inherit; font-variation-settings: inherit; color: inherit; background: none; border: 2px solid; min-height: 44px; padding: 4px 16px; cursor: pointer; }
button[aria-pressed=true] { background: var(--b, #f2b632); color: var(--i, #1d1410); }
.all { font-size: clamp(34px, 6.6vw, 96px); line-height: 1.12; margin: .5em 0; overflow-wrap: anywhere; font-variation-settings: 'wght' var(--w), 'wdth' var(--d), 'WONK' var(--k), 'FLAR' var(--f); }
.row { white-space: nowrap; overflow-x: clip; padding-bottom: .5em; margin-bottom: -.4em; font-size: clamp(30px, 6vw, 84px); line-height: 1.16; }
:focus-visible { outline: 3px solid; outline-offset: 2px; }
</style>
<main>
  <div id="text" contenteditable="true" spellcheck="false" role="textbox" aria-label="Type here">KEALIN!T________ !D</div>
</main>
<div id="panel">
  <label>Weight <input id="w" type="range" min="1" max="1000" value="1000"><output></output></label>
  <label>Width <input id="d" type="range" min="50" max="150" value="100"><output></output></label>
  <label>Wonk <input id="k" type="range" min="0" max="100" value="0"><output></output></label>
  <label>Flare <input id="f" type="range" min="-100" max="100" value="0"><output></output></label>
  <button id="wiggle" type="button" aria-pressed="false">Wiggle</button>
  <button id="point" type="button" aria-pressed="false">Pointy A</button>
  <button id="circles" type="button" aria-pressed="false">Circles</button>
  <button id="sassy" type="button" aria-pressed="false">Show-off S</button>
  <button id="colours" type="button">Colours</button>
</div>
<main>
  <div class="all">ABCDEFGHIJKLMNOPQRSTUVWXYZ</div>
  <div class="all">abcdefghijklmnopqrstuvwxyz</div>
  <div class="all">0123456789 &amp;@$%#!?*()[]/ .,:;“”‘’–— !D</div>
  <div id="rows"></div>
</main>
<script>
const $ = (id) => document.getElementById(id);
const show = () => {
  for (const id of ['w', 'd', 'k', 'f']) {
    $(id).nextElementSibling.textContent = Math.round($(id).value);
    document.body.style.setProperty('--' + id, id === 'k' ? $(id).value / 100 : $(id).value);
  }
};
const wiggle = (on) => $('wiggle').setAttribute('aria-pressed', on);
for (const id of ['w', 'd', 'k', 'f']) $(id).oninput = () => (wiggle(false), show());
$('wiggle').onclick = () => wiggle($('wiggle').getAttribute('aria-pressed') !== 'true');
const colours = [['#f2b632', '#1d1410'], ['#f4ede0', '#c8321f'], ['#17324d', '#f6d8a8'], ['#d9482b', '#fbeed3'], ['#2f6b4f', '#ffd9c2'], ['#ffffff', '#000000']];
const pressed = (id) => $(id).getAttribute('aria-pressed') === 'true';
for (const id of ['point', 'circles', 'sassy']) $(id).onclick = () => {
  $(id).setAttribute('aria-pressed', !pressed(id));
  document.body.style.fontFeatureSettings = `'ss01' ${+pressed('point')}, 'ss02' ${+pressed('circles')}, 'ss03' ${+pressed('sassy')}`;
};
let c = 0;
$('colours').onclick = () => {
  const [b, i] = colours[++c % colours.length];
  document.body.style.setProperty('--b', b);
  document.body.style.setProperty('--i', i);
};
for (const [w, d, t, f = 0] of [[1000, 100, 'Sassy, huh?'], [1000, 50, 'Tonight only! The amazing Kealin!t'], [1, 100, 'Thinner than a hair !D'], [250, 75, 'Orange soda & a jukebox'], [500, 100, 'Quick jazzy foxes vex Bob'], [800, 125, 'Bowling alley'], [1000, 150, 'Big ol’ sign'], [1000, 80, 'Wide on top', 100], [1000, 80, 'Bell bottoms', -100], [1000, 100, 'SWOOSH______'], [1000, 100, 'SWOOSH______', 100], [1000, 100, 'SWOOSH______', -100]]) {
  const e = document.createElement('div');
  e.className = 'row';
  e.textContent = t;
  e.style.fontVariationSettings = `'wght' ${w}, 'wdth' ${d}, 'WONK' var(--k), 'FLAR' ${f}`;
  if (t.startsWith('Sassy')) e.style.cssText += "font-feature-settings: 'ss03'; margin: .2em 0 .1em";
  if (t.startsWith('SW')) e.style.marginBottom = '.1em';
  $('rows').append(e);
}
const tick = (t) => {
  if ($('wiggle').getAttribute('aria-pressed') === 'true') {
    $('w').value = 500 - 500 * Math.cos(t / 1300);
    $('d').value = 100 + 50 * Math.sin(t / 2100);
    $('f').value = 100 * Math.sin(t / 900);
    show();
  }
  requestAnimationFrame(tick);
};
show();
requestAnimationFrame(tick);
</script>
</html>
'''
open(sys.argv[2], 'w').write(HTML.replace('FONT', base64.b64encode(buf.getvalue()).decode()))
