"""Draws Letter-parts.html: what the parts of letters and numbers are called, on Spiffy's own letters. Usage: python3 parts.py [folder with the font]"""

import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

out = sys.argv[1]
font = TTFont(f'{out}/Spiffy.ttf')
at = {'wght': 800, 'wdth': 100, 'WONK': 0, 'FLAR': 0}
glyphs, cmap = font.getGlyphSet(location=at), font.getBestCmap()
# letter: (words, x, y of the part, side its label goes). Font units, capitals are 750 tall.
CARDS = [
    ('Capitals', [
        ('A', [('apex', 245, 735, 'r'), ('counter', 245, 330, 'l'), ('crossbar', 250, 150, 'r')]),
        ('K', [('stem', 70, 420, 'l'), ('arm', 390, 600, 'r'), ('crotch', 170, 400, 'l'), ('leg', 365, 110, 'r')]),
        ('E', [('arm', 230, 690, 'r'), ('arm', 230, 285, 'r'), ('arm', 230, 60, 'r')]),
        ('B', [('bowl', 430, 540, 'r'), ('waist*', 400, 300, 'r'), ('bowl', 390, 130, 'r'), ('counter', 230, 530, 'l')]),
        ('S', [('terminal', 425, 640, 'r'), ('spine', 240, 375, 'l'), ('terminal', 80, 125, 'l')]),
        ('Q', [('counter', 320, 400, 'l'), ('bowl', 590, 500, 'r'), ('tail', 620, 40, 'r')]),
        ('C', [('aperture', 500, 370, 'r'), ('terminal', 510, 640, 'r'), ('counter', 300, 380, 'l')]),
        ('V', [('diagonal', 90, 480, 'l'), ('crotch', 235, 260, 'r'), ('vertex', 235, 20, 'r')]),
    ]),
    ('Lowercase', [
        ('h', [('ascender', 70, 640, 'r'), ('shoulder', 330, 500, 'r'), ('stem', 70, 230, 'l')]),
        ('p', [('bowl', 390, 260, 'r'), ('counter', 230, 260, 'r'), ('descender', 70, -110, 'l')]),
        ('e', [('eye', 220, 370, 'l'), ('crossbar', 230, 225, 'r'), ('terminal', 370, 70, 'r')]),
        ('f', [('hook', 260, 725, 'r'), ('cross stroke', 70, 460, 'l'), ('stem', 125, 200, 'r')]),
        ('i', [('tittle (the dot)', 70, 645, 'r'), ('stem', 70, 260, 'r')]),
        ('y', [('arm', 330, 420, 'r'), ('crotch', 200, 250, 'l'), ('tail', 140, -110, 'l')]),
    ]),
    ('Numbers', [
        ('1', [('flag', 60, 600, 'l'), ('stem', 200, 330, 'r')]),
        ('2', [('terminal', 60, 640, 'l'), ('bowl*', 380, 590, 'r'), ('neck*', 270, 290, 'r'), ('base*', 260, 65, 'r')]),
        ('4', [('apex', 380, 725, 'r'), ('diagonal', 215, 460, 'l'), ('counter', 280, 340, 'l'), ('crossbar', 500, 210, 'r'), ('stem', 380, 60, 'r')]),
        ('5', [('flag', 300, 690, 'r'), ('neck*', 90, 520, 'l'), ('bowl', 380, 250, 'r'), ('terminal', 60, 110, 'l')]),
        ('6', [('stem', 170, 560, 'l'), ('crotch', 260, 500, 'r'), ('bowl', 390, 240, 'r'), ('counter', 225, 220, 'l')]),
        ('7', [('bar', 180, 690, 'l'), ('joint', 370, 690, 'r'), ('diagonal', 230, 330, 'r')]),
        ('8', [('bowl', 370, 590, 'r'), ('waist*', 105, 400, 'l'), ('bowl', 390, 190, 'r')]),
        ('9', [('bowl', 70, 520, 'l'), ('counter', 225, 520, 'r'), ('stem', 290, 170, 'r')]),
    ]),
]
W, CARD, TALL, S = 1200, 600, 490, 0.42


def text(x, y, words, size=30, anchor='start', weight=600, extra=''):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" text-anchor="{anchor}" style="font-variation-settings:\'wght\' {weight},\'wdth\' 110,\'WONK\' 0" {extra}>{words}</text>'


body, y = [text(40, 100, 'What’s that part called?', 76, weight=1000)], 150
# The lines everything sits on
base, k = y + 370, 0.42
x, word = 400, ''
for ch in 'Type':
    pen = SVGPathPen(glyphs)
    glyphs[cmap[ord(ch)]].draw(pen)
    word += f'<path transform="translate({x:.0f} {base}) scale({k / 2} {-k / 2})" d="{pen.getCommands()}"/>'
    x += glyphs[cmap[ord(ch)]].width * k / 2
for name, up in (('cap height', 750), ('x-height', 520), ('baseline', 0), ('descender line', -190)):
    v = base - up * k
    body.append(f'<path class="line" d="M300 {v:.0f}H{W - 40}"/>' + text(280, v + 10, name, 30, 'end'))
body.append(word)
y += 510
for title, cards in CARDS:
    body.append(f'<path class="line" d="M40 {y}H{W - 40}"/>' + text(40, y + 62, title, 50, weight=1000))
    y += 80
    for n, (ch, parts) in enumerate(cards):
        left, top = (n % 2) * CARD, y + (n // 2) * TALL
        g = glyphs[cmap[ord(ch)]]
        pen = SVGPathPen(glyphs)
        g.draw(pen)
        wide = g.width / 2 * S
        gx, gy = left + CARD / 2 - wide / 2, top + 385
        body.append(f'<path transform="translate({gx:.0f} {gy}) scale({S / 2} {-S / 2})" d="{pen.getCommands()}"/>')
        for side in 'lr':
            mine = sorted((p for p in parts if p[3] == side), key=lambda p: -p[2])
            spots = [gy - p[2] * S for p in mine]
            for i in range(1, len(spots)):
                spots[i] = max(spots[i], spots[i - 1] + 46)  # labels never overlap
            for (words, px, py, _), ly in zip(mine, spots):
                ax, ay = gx + px * S, gy - py * S
                lx = gx - 34 if side == 'l' else gx + wide + 34
                body.append(f'<path class="lead" d="M{ax:.0f} {ay:.0f}L{lx:.0f} {ly:.0f}"/><circle cx="{ax:.0f}" cy="{ay:.0f}" r="8"/>')
                body.append(text(lx + (-10 if side == 'l' else 10), ly + 10, words, 32, 'end' if side == 'l' else 'start'))
    y += (len(cards) + 1) // 2 * TALL + 20
for line in ('* Handy but informal. Numbers never got their own official words, so people borrow the', 'ones for letters. Flag is the closest thing to a number word: the top of a 5, or the tip of a 1.'):
    body.append(text(40, y + 30, line, 27))
    y += 42
page = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Letter parts</title>
<style>@font-face{{font-family:V;src:url(Spiffy.ttf);font-weight:1 1000;font-stretch:50% 150%}}body{{margin:0;background:#f4ede0}}svg{{display:block;width:100%;max-width:1200px;margin:auto;fill:#1d1410;font-family:V}}
.line{{stroke:#1d1410;stroke-width:2;opacity:.35}}.lead{{stroke:#d9482b;stroke-width:4;fill:none}}circle{{fill:#d9482b;stroke:#f4ede0;stroke-width:3}}</style>
<svg viewBox="0 0 {W} {y + 40}">{''.join(body)}</svg></html>'''
open(f'{out}/Letter-parts.html', 'w').write(page)
