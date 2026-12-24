"""Draws the "Tonight only" poster on the specimen page: python3 poster.py -> poster.svg

The lettering is Spiffy, set and then bent between two curves (bend), so it is outlines, not live text.
Mackie comes from mackie.svg; his logo ball is cut off his finger to make room for the ham.
"""
import math, re
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).parent
W, H = 600, 1120
RED, DEEP, CREAM, INK, GOLD, PINK, GREY = '#b8412d', '#8e2c20', '#f4e4c1', '#2a1a17', '#dca545', '#e8917c', '#d8bd8b'
FONT = hb.Font(hb.Face(hb.Blob.from_file_path(str(HERE / 'Spiffy.ttf'))))


def flat(record, steps=14):
    """Drawing commands -> lists of points. Straight sides get points too, so they can bend."""
    loops, now = [], None
    for op, pts in record:
        if op == 'moveTo':
            loops.append([pts[0]])
        elif op == 'closePath':
            op, pts = 'lineTo', (loops[-1][0],)
        if op in ('lineTo', 'qCurveTo', 'curveTo'):
            if op == 'qCurveTo' and len(pts) > 2:  # implied points between the off-curve ones
                mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts[:-2], pts[1:-1])]
                hops = [p for pair in zip(pts[:-2], mids) for p in pair] + list(pts[-2:])
                hops = list(zip(hops[::2], hops[1::2]))
            else:
                hops = [pts]
            for hop in hops:
                ctrl = (loops[-1][-1], *hop)
                n = len(ctrl) - 1
                for i in range(1, steps + 1):
                    t = i / steps
                    loops[-1].append(tuple(sum(math.comb(n, k) * (1 - t) ** (n - k) * t ** k * c[a] for k, c in enumerate(ctrl)) for a in (0, 1)))
    return loops


def d(loops):
    slim = [LineString([*l, l[0]]).simplify(.06).coords[:-1] for l in loops]
    return ''.join('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in l) + 'Z' for l in slim)


def shape(loops):
    out = Polygon()
    for l in loops:
        out = out.symmetric_difference(Polygon(l).buffer(0))
    return out


def loops(geom):
    polys = getattr(geom, 'geoms', [geom])
    return [list(r.coords)[:-1] for p in polys for r in (p.exterior, *p.interiors)]


def letters(text, wght=1000, wdth=100, **axes):
    """Text as points, 1 unit = cap height, y down, starting at x = 0. Returns (loops, width)."""
    FONT.set_variations({'wght': wght, 'wdth': wdth, **axes})
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties(); hb.shape(FONT, buf)
    x, out = 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        pen = RecordingPen(); FONT.draw_glyph_with_pen(info.codepoint, pen)
        out += [[((px + x) / CAP, -py / CAP) for px, py in l] for l in flat(pen.value)]
        x += pos.x_advance
    xs = [p[0] for l in out for p in l]
    return [[(px - min(xs), py) for px, py in l] for l in out], max(xs) - min(xs)


CAP = 1
CAP = -min(p[1] for l in letters('H')[0] for p in l)


def bend(text, x0, x1, top, bottom, slant=0, **axes):
    """Set text so it fills the space between two curves; top and bottom take 0..1 across the line."""
    ls, w = letters(text, **axes)
    out = []
    for l in ls:
        row = []
        for x, y in l:
            t, up = x / w, -y
            row.append((x0 + (x1 - x0) * t + slant * (up - .5) * (1 - 2 * t), bottom(t) + (top(t) - bottom(t)) * up))
        out.append(row)
    return out


def line(text, x, y, cap, anchor='middle', turn=0, fill=CREAM, **axes):
    ls, w = letters(text, **axes)
    dx = {'start': 0, 'middle': -w / 2, 'end': -w}[anchor]
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return path([[(x + cap * ((px + dx) * c - py * s), y + cap * ((px + dx) * s + py * c)) for px, py in l] for l in ls], fill)


def path(ls, fill, extra=''):
    return f'<path d="{ls if isinstance(ls, str) else d(ls)}" fill="{fill}" {extra}/>'


def mackie():
    ps = re.findall(r'<path d="([^"]*)" class="cls-(\d)"', (HERE / 'mackie.svg').read_text())
    def get(i):
        pen = RecordingPen(); parse_path(ps[i][0], pen)
        return flat(pen.value, 8)
    ball = Point(749.6, 114.4)
    glove = shape(get(11))
    # the ball and his fingertip share an outline: cut the ball away, then give the fingertip its own
    line_art = shape(get(5)).difference(ball.buffer(107)).union(glove.intersection(box(600, 200, 800, 270)).buffer(17)).difference(glove)
    line_art = max(line_art.geoms, key=lambda g: g.area) if hasattr(line_art, 'geoms') else line_art
    body = unary_union([Polygon(line_art.exterior)] + [Polygon(l).buffer(0) for i in (6, 7, 8, 9, 10, 11, 12, 15, 17, 24) for l in get(i)])
    body = body.difference(Polygon(get(0)[0])).difference(Polygon(get(27)[2]))  # see through his arm and his legs
    tint = {'2': GREY, '3': INK, '4': CREAM}
    out = [path(loops(body), INK)]
    out += [path(get(i), tint[ps[i][1]], 'fill-rule="evenodd"') for i in [6, 7, 8, 9, 10, 11, 12, *range(13, 27)]]
    return body, ''.join(out)


def sparkle(x, y, r, fill=CREAM, line=False):
    p = f'M{x} {y-r}Q{x+r*.12:.1f} {y-r*.12:.1f} {x+r*.7:.1f} {y}Q{x+r*.12:.1f} {y+r*.12:.1f} {x} {y+r}Q{x-r*.12:.1f} {y+r*.12:.1f} {x-r*.7:.1f} {y}Q{x-r*.12:.1f} {y-r*.12:.1f} {x} {y-r}Z'
    return path(p, 'none' if line else fill, f'stroke="{fill}" stroke-width="3" stroke-linejoin="round"' if line else '')


def checks(x, y, cols, rows, s=9, fill=CREAM):
    return path(''.join(f'M{x+c*s} {y+r*s}h{s}v{s}h-{s}z' for r in range(rows) for c in range(cols) if (r + c) % 2 == 0), fill)


def pen(p, width=4, fill=CREAM):
    return f'<path d="{p}" fill="none" stroke="{fill}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def burst(x, y, r, n, fill):
    pts = [(x + (r if i % 2 else r * .86) * math.cos(math.pi * i / n), y + (r if i % 2 else r * .86) * math.sin(math.pi * i / n)) for i in range(2 * n)]
    return path([pts], fill)


# The ham lies on its side, cut face to the left, about 280 wide before scaling
def ham(x, y, turn, scale):
    leg = 'M-62-74C-20-92 60-70 92-22C104 0 92 20 66 34C20 62-30 76-62 70C-96 62-112 32-112-2C-112-38-94-66-62-74z'
    bone = 'M84-16C104-24 118-34 122-42C116-62 146-68 149-48C170-47 167-19 147-20C138-8 118 4 92 14z'
    face = '<ellipse cx="-66" cy="-2" rx="42" ry="68"'
    return f'''<g transform="translate({x} {y}) rotate({turn}) scale({scale})" stroke-linejoin="round" stroke-linecap="round">
<path d="{leg}{bone}" fill="{CREAM}" stroke="{CREAM}" stroke-width="42"/><path d="{bone}" fill="{CREAM}" stroke="{INK}" stroke-width="15"/>
<path d="{leg}" fill="{GOLD}" stroke="{INK}" stroke-width="15"/>
<path d="M-12-60L30 48M22-56L56 28M-8 46L34-54M26 46L66-34" stroke="{INK}" stroke-width="6" fill="none"/>
{face} fill="{CREAM}" stroke="{INK}" stroke-width="12"/><ellipse cx="-66" cy="-2" rx="29" ry="52" fill="{PINK}"/>
<ellipse cx="-68" cy="6" rx="11" ry="17" fill="{CREAM}" stroke="{INK}" stroke-width="7"/><path d="M-60-40Q-46-28-46-10" stroke="{CREAM}" stroke-width="6" fill="none"/></g>'''


def hat(x, y, turn, scale):
    """A top hat seen a little from above, with an ace tucked in the checkered band."""
    half = lambda y: 70 + 26 * (y / -190) ** 2  # the sides flare out toward the top
    ys = [-190 * k / 20 for k in range(21)]
    side = lambda m: ' '.join(f'{m * half(y):.1f} {y:.1f}' for y in (ys if m < 0 else ys[::-1]))
    crown = f'M{side(-1)}A96 24 0 0 1 96-190L{side(1)}A70 18 0 0 1-70 0z'
    brim = 'M-160-26C-176-4-120 30 0 30S176-4 160-26C152-42 128-34 118-22C100-6 60 2 0 2S-100-6-118-22C-128-34-152-42-160-26z'
    front = lambda u, y: (half(y) * math.sin(u), y + 18 * math.cos(u))
    turns = [math.pi * (k / 24 - .5) for k in range(25)]
    band = [front(u, -14) for u in turns] + [front(u, -58) for u in turns[::-1]]
    checks = [[front(turns[a], y) for a in range(c * 3, c * 3 + 4)] + [front(turns[a], y - 22) for a in range(c * 3 + 3, c * 3 - 1, -1)]
              for row, y in enumerate((-14, -36)) for c in range(row, 8, 2)]
    return f'''<g transform="translate({x} {y}) rotate({turn}) scale({scale})" stroke-linejoin="round" stroke-linecap="round"><path d="{crown}{brim}" fill="{CREAM}" stroke="{CREAM}" stroke-width="30"/>
<path d="{brim}" fill="{INK}" stroke="{INK}" stroke-width="8"/><path d="{crown}" fill="{INK}" stroke="{INK}" stroke-width="8"/>
<ellipse cy="-190" rx="86" ry="17" fill="none" stroke="{CREAM}" stroke-width="5"/><path d="M-72-150Q-66-120-62-84M-54-148v8" stroke="{CREAM}" stroke-width="7" fill="none"/>
{card(36, -82, 14, 'A', INK, .95)}{path([band], CREAM, f'stroke="{INK}" stroke-width="7"')}{path(checks, RED)}</g>'''


def card(x, y, turn, letter, ink, scale=1):
    pip = {'A': 'M0-14C14 0 18 4 16 11C14 17 6 17 2 12L6 21H-6L-2 12C-6 17-14 17-16 11C-18 4-14 0 0-14z',
           'K': 'M0 18C-18 2-20-4-17-11C-13-18-4-17 0-8C4-17 13-18 17-11C20-4 18 2 0 18z',
           '7': 'M0-19L14 0L0 19L-14 0z'}[letter]
    return f'''<g transform="translate({x} {y}) rotate({turn}) scale({scale})"><rect x="-32" y="-45" width="64" height="90" rx="9" fill="{CREAM}" stroke="{INK}" stroke-width="7"/>
{path(pip, ink, 'transform="translate(3 9)"')}{line(letter, -17, -17, 17, fill=ink)}</g>'''


def rabbit(x, y, scale):
    ears = 'M-14-26C-34-60-36-92-22-94C-8-94-4-58-4-30M6-30C8-60 18-92 32-88C44-82 34-50 18-24'
    return f'''<g transform="translate({x} {y}) scale({scale})">{pen(ears + "M-4-30Q2-31 6-30M-14-26C-34-14-34 18-10 26C6 32 28 28 32 8C34-8 28-20 18-24M-6 12l5 5l6-5M-1 17v5M-24 10l-20-4M-24 16l-19 5M26 10l20-5M26 16l19 4", 5)}
<circle cx="-11" cy="-3" r="4" fill="{CREAM}"/><circle cx="15" cy="-4" r="4" fill="{CREAM}"/></g>'''


def poster():
    o = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/><rect x="12" y="12" width="{W-24}" height="{H-24}" fill="{RED}"/>']
    o += [f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{DEEP}" opacity="{op}"/>' for x, y, rx, ry, op in
          ((300, 150, 262, 34, 1), (306, 250, 270, 36, .85), (296, 345, 258, 32, .7), (300, 600, 262, 40, .55), (300, 700, 268, 40, .45), (300, 800, 256, 34, .35))]
    o += [checks(28, 30, 2, 22), checks(W - 46, 30, 2, 22)]

    # Headline: the bottom of one word is the top of the next
    wave = lambda t: 218 + 30 * math.sin(math.pi * t) - 34 * t
    tonight = d(bend('TONIGHT', 56, 532, lambda t: 80 + 14 * math.sin(math.pi * t) - 26 * t, wave, slant=32, wdth=62))
    o.append(f'<path id="t" d="{tonight}" fill="{INK}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    o += [f'<use href="#t" x="{k}" y="{k}"/>' for k in range(1, 15)] + [path(tonight, CREAM)]
    o.append(path(bend('ONLY', 62, 538, lambda t: wave(t) + 27, lambda t: 430 - 44 * math.sin(math.pi * t) - 66 * t, slant=20, wdth=72), GOLD))
    o.append(line('The one, the amazing Mackie', 288, 54, 16, wght=640))

    # Mackie, with a cream edge like a cut-out photo
    body, art = mackie()
    s, mx, my = .5, 78, 418
    edge = affinity.affine_transform(body.buffer(13).simplify(.4), [s, 0, 0, s, mx, my])
    o.append(path(loops(edge), CREAM, 'fill-rule="evenodd"'))
    o.append(f'<g transform="translate({mx} {my}) scale({s})">{art}</g>')
    o.append(hat(mx + 318 * s, my + 60 * s, -12, .6))
    o.append(ham(478, 436, -20, .62))

    o += [pen(p, w) for p, w in (
        ('M74 58l-8-28l17 13l10-22l12 19l18-12l-4 28zM76 66l44-8', 3.5),                             # crown
        ('M426 42q44 0 84-14M436 52q34-1 60-9', 5),                                  # brush
        ('M422 508q-9 11 0 24M405 512q-7 9 0 17M488 512q9 11 0 24M505 514q7 9 0 17', 4),             # lift
        ('M34 500c-10 34 26 40 22 16c-4-20-30 4-16 40c6 16 16 26 24 32M64 588l-18 0M64 588l-2-18', 4),  # loopy arrow
        ('M552 342l14-16M566 362l18-6', 4),
        ('M534 566l24 4l-22 14l26 4l-24 14l26 5l-20 12', 4),                                         # zigzag
        ('M41 402a5 5 0 0 1 8 6a11 11 0 0 1-18-6a17 17 0 0 1 30-6a22 22 0 0 1-8 28', 3.5))]          # spiral
    o.append(path('M36 638l20-28l-3 20l14-2l-22 32l4-22z', GOLD))                                    # bolt
    o.append(rabbit(60, 836, .52))
    o += [card(452, 748, -24, 'K', RED, .72), card(500, 790, 14, '7', RED, .72), card(440, 826, -8, 'A', INK, .72)]
    o += [pen('M532 748q8 8 8 20M400 800q-8 8-7 18', 3.5)]
    o += [line('ta-da!', 508, 706, 27, turn=-12, fill=GOLD, wdth=80)]
    o += [sparkle(44, 452, 17, line=True), sparkle(552, 530, 20), sparkle(404, 398, 15, GOLD), sparkle(556, 650, 12, GOLD)]

    # What he does about it
    top = lambda t: 896 - 26 * math.cos(math.pi * 2 * t) - 8 * t
    mid = lambda t: 976 - 14 * math.cos(math.pi * 2 * t) - 8 * t
    o.append(path(bend('LEVITATES', 40, 560, top, mid, slant=10, wdth=80), CREAM))
    o.append(path(bend('A HAM', 40, 392, lambda t: mid(t * .68) + 11, lambda t: 1050 - 16 * t * t, wdth=88), GOLD))
    ls, w = letters('_' * 14)
    lo, hi = min(y for l in ls for _, y in l), max(y for l in ls for _, y in l)
    def swoosh(x, y):
        t = x / w
        return 34 + 376 * t, 1066 - 22 * t * t + ((y - lo) / (hi - lo) - .5) * (17 - 12 * t)
    o.append(path([[swoosh(x, y) for x, y in l] for l in ls], CREAM))
    o.append(burst(480, 1018, 54, 18, CREAM))
    o += [line(t, 480, y, c, turn=-8, fill=DEEP, **ax) for t, y, c, ax in (('NO WIRES', 1003, 13, dict(wdth=80)), ('NO MIRRORS', 1023, 13, dict(wdth=70)), ('no refunds', 1042, 11, dict(wght=700)))]
    o += [line('Doors at 8. Bring your own ham.', 40, 1096, 12, 'start', wght=640), checks(W - 40 - 9 * 27, 1080, 27, 2)]
    o += [line('!D  Kealin!t presents', 36, 800, 13, 'start', turn=-90, wght=640), line('Ham may be startled', 572, 850, 13, 'start', turn=-90, wght=640)]

    grain = '<filter id="g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .1  0 0 0 0 .05  0 0 0 0 0  .9 0 0 0 -.42"/></filter>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">{grain}{"".join(o)}<rect width="{W}" height="{H}" filter="url(#g)"/></svg>\n'


if __name__ == '__main__':
    body, _ = mackie()
    assert body.contains(Point(735, 230)) and not body.contains(Point(749, 60)), 'finger kept, ball gone'
    (HERE / 'poster.svg').write_text(poster())
