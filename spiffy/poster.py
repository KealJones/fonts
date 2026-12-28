"""Draws the four posters on the specimen page: python3 poster.py -> poster.svg, soda.svg, mother.svg and film.svg

The lettering is Spiffy turned into shapes, so it can be bent, chipped and carved. It isn't live text.
Mackie comes from mackie.svg; his logo ball is cut off his finger to make room for the ham.
Oswald comes from oswald.svg and rides in front of trolley.webp, which trolley.py paints.
The wear on the soda sign is all plain shapes in named groups, so it opens properly in Illustrator.
"""
import base64, math, random, re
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
    return out.buffer(0)


def solid(loops):
    """Letters are drawn as overlapping strokes, so join those and only cut out the real holes."""
    area = lambda l: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(l, l[1:] + l[:1]))
    out, first = Polygon(), None
    for l in sorted(loops, key=lambda l: -abs(area(l))):  # biggest first, so a face can sit inside a ring
        first = first or area(l)
        piece = Polygon(l).buffer(0)
        out = out.union(piece) if area(l) * first > 0 else out.difference(piece)
    return out.buffer(0)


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
        return flat(pen.value, 20)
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
    edge = affinity.affine_transform(body.buffer(13, 32), [s, 0, 0, s, mx, my])
    o.append(path(loops(edge), CREAM, 'fill-rule="evenodd"'))
    o.append(f'<g transform="translate({mx} {my}) scale({s})">{art}</g>')
    o.append(hat(mx + 318 * s, my + 60 * s, -12, .6))
    o.append(ham(478, 436, -20, .62))

    o += [pen(p, w) for p, w in (
        ('M74 58l-8-28l17 13l10-22l12 19l18-12l-4 28zM76 66l44-8', 3.5),                             # crown
        ('M426 42q44 0 84-14M436 52q34-1 60-9', 5),                                  # brush
        ('M422 508q-9 11 0 24M405 512q-7 9 0 17M488 512q9 11 0 24M505 514q7 9 0 17', 4),             # lift
        ('M34 500c-10 34 26 40 22 16c-4-20-30 4-16 40c6 16 16 26 24 32M64 588l-18 0M64 588l-2-18', 4),  # loopy arrow
        ('M550 342l12-15M563 361l14-6', 4),
        ('M534 566l24 4l-22 14l26 4l-24 14l26 5l-20 12', 4),                                         # zigzag
        ('M41 402a5 5 0 0 1 8 6a11 11 0 0 1-18-6a17 17 0 0 1 30-6a22 22 0 0 1-8 28', 3.5))]          # spiral
    o.append(path('M36 638l20-28l-3 20l14-2l-22 32l4-22z', GOLD))                                    # bolt
    o.append(rabbit(49, 846, .46))
    o += [card(452, 748, -24, 'K', RED, .72), card(500, 790, 14, '7', RED, .72), card(440, 826, -8, 'A', INK, .72)]
    o += [pen('M532 748q8 8 8 20M400 800q-8 8-7 18', 3.5)]
    o += [line('ta-da!', 508, 706, 27, turn=-12, fill=GOLD, wdth=80)]
    o += [sparkle(44, 452, 17, line=True), sparkle(552, 530, 20), sparkle(376, 392, 14, GOLD), sparkle(556, 650, 12, GOLD)]

    # What he does about it
    top = lambda t: 908 - 24 * math.cos(math.pi * 2 * t) - 8 * t
    mid = lambda t: 976 - 14 * math.cos(math.pi * 2 * t) - 8 * t
    o.append(path(bend('LEVITATES', 40, 560, top, mid, slant=10, wdth=80), CREAM))
    o.append(path(bend('A HAM', 40, 392, lambda t: mid(t * .68) + 11, lambda t: 1050 - 16 * t * t, wdth=88), GOLD))
    ls, w = letters('_' * 14)
    lo, hi = min(y for l in ls for _, y in l), max(y for l in ls for _, y in l)
    def swoosh(x, y):
        t = x / w
        return 34 + 376 * t, 1066 - 22 * t * t + ((y - lo) / (hi - lo) - .5) * (17 - 12 * t)
    o.append(path([[swoosh(x, y) for x, y in l] for l in ls], CREAM))
    o.append(burst(482, 1024, 52, 18, CREAM))
    o += [line(t, 482, y + 6, c, turn=-8, fill=DEEP, **ax) for t, y, c, ax in (('NO WIRES', 1003, 13, dict(wdth=80)), ('NO MIRRORS', 1023, 13, dict(wdth=70)), ('no refunds', 1042, 11, dict(wght=700)))]
    o += [line('Doors at 8. Bring your own ham.', 40, 1096, 12, 'start', wght=640), checks(W - 40 - 9 * 27, 1080, 27, 2)]
    o += [line('!D  Kealin!t presents', 36, 800, 13, 'start', turn=-90, wght=640), line('Ham may be startled', 572, 850, 13, 'start', turn=-90, wght=640)]

    grain = '<filter id="g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .1  0 0 0 0 .05  0 0 0 0 0  .9 0 0 0 -.42"/></filter>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">{grain}{"".join(o)}<rect width="{W}" height="{H}" filter="url(#g)"/></svg>\n'


def word(text, x, y, cap, anchor='middle', skew=0, **axes):
    """Text as one shapely shape."""
    ls, w = letters(text, **axes)
    dx = {'start': 0, 'middle': -w / 2, 'end': -w}[anchor]
    slope = math.tan(math.radians(skew))
    return solid([[(x + cap * (px + dx), y + cap * (py + (px + dx) * slope)) for px, py in l] for l in ls])


def arch(text, cx, cy, radius, cap, **axes):
    """Text around a circle: over the top, or along the bottom if the radius is negative."""
    ls, w = letters(text, **axes)
    out = []
    for l in ls:
        row = []
        for x, y in l:
            a = (x - w / 2) * cap / abs(radius)
            r_ = radius - y * cap  # y is up when negative, so letters stand up either way
            row.append((cx + abs(r_) * math.sin(a), cy - r_ * math.cos(a)))
        out.append(row)
    return solid(out)


def deep(geom, n):
    return unary_union([affinity.translate(geom, k, k) for k in range(n + 1)])


def rough(geom, amp=.7, step=3):
    """Edges the way cheap ink leaves them."""
    def ring(r):
        out = []
        for x, y in r.segmentize(step).coords[:-1]:
            a = math.sin(x * 1.9 + 2 * math.sin(y * .7)) + math.sin(y * 2.3 + 2 * math.sin(x * .5))
            b = math.sin(x * .33 + y * .21) + math.sin(y * 1.3 - x * .8)
            out.append((x + amp * .5 * a, y + amp * .5 * b))
        return out
    polys = getattr(geom, 'geoms', [geom])
    return unary_union([Polygon(ring(p.exterior), [ring(h) for h in p.interiors]).buffer(0) for p in polys])


def halftone(geom, size, gap=5.2):
    """Dots on a tilted grid, inside a shape. size(x, y) is 0 to 1."""
    x0, y0, x1, y1 = geom.bounds
    dots, k = [], math.sqrt(.5)
    n = int(max(x1 - x0, y1 - y0) / gap) + 2
    for i in range(-n, n):
        for j in range(-n, n):
            x, y = (x0 + x1) / 2 + (i - j) * gap * k, (y0 + y1) / 2 + (i + j) * gap * k
            r_ = gap * .66 * max(0, min(1, size(x, y)))
            if r_ > .5 and geom.contains(Point(x, y)):
                dots.append(Point(x, y).buffer(r_, 3))
    return unary_union(dots).intersection(geom)


def specks(rng, n, low, high, at):
    out = []
    for _ in range(n):
        x, y = at()
        r_ = low + (high - low) * rng.random() ** 5
        turn, squash = rng.random() * 3, .4 + .6 * rng.random()
        out.append([(x + r_ * (.6 + .4 * rng.random()) * math.cos(a + turn), y + r_ * squash * math.sin(a + turn)) for a in (0, 1.1, 2.3, 3.4, 4.5, 5.5)])
    return out


def soda():
    ORANGE, LIGHT, BLACK, PAPER = '#ee6a26', '#f58438', '#26201d', '#f1e0bd'
    w, h = 680, 480
    rng = random.Random(5)
    ink = lambda g, fill, amp=.7: path(loops(rough(g, amp)), fill, 'fill-rule="evenodd"')
    group = lambda name, *parts: f'<g id="{name}">{"".join(parts)}</g>'
    sheet = box(9, 9, w - 9, h - 9)
    cx, cy = 226, 206

    rays = unary_union([Polygon([(cx, cy), *[(cx + 800 * math.cos(a), cy + 800 * math.sin(a)) for a in (math.pi * k / 11, math.pi * (k + .5) / 11)]]) for k in range(22)]).intersection(sheet)
    out = [group('Paper', f'<rect width="{w}" height="{h}" fill="{PAPER}"/>'),
           group('Orange_ink', ink(sheet, ORANGE, 2.2), ink(rays.intersection(sheet.buffer(-3)), LIGHT))]

    # the cap
    teeth = Polygon([(cx + rr * math.cos(a), cy + rr * math.sin(a)) for k in range(26 * 12) for a in [2 * math.pi * k / (26 * 12)] for rr in [184 + 9 * abs(math.sin(a * 13))]])
    face = Point(cx, cy).buffer(168, 64)
    shine = halftone(face, lambda x, y: .85 - math.hypot(x - cx + 70, y - cy + 80) / 190, 6)
    out.append(group('Cap', ink(affinity.translate(teeth, 8, 9), BLACK), ink(teeth, PAPER), ink(face, BLACK), path(loops(shine), '#5a4a40'),
                     ink(Point(cx, cy).buffer(158, 64).difference(Point(cx, cy).buffer(155, 64)), PAPER, .5)))
    cold, drink = arch('COLD AS YOUR EX', cx, cy, 124, 25), word('Drink', cx - 6, 143, 25, skew=-9, wght=620, wdth=110)
    out.append(group('Cap_words', ink(cold, PAPER, .3), ink(drink, PAPER, .2),
                     ink(word('SODA', cx + 14, 326, 52, skew=-9, wdth=118), PAPER)))

    # the name: outline and shadow in black, orange printed a hair off
    name = word('Orange', cx + 8, 246, 102, skew=-9, wdth=86, FLAR=45, WONK=1)
    edge = name.buffer(5.5)
    out.append(group('Orange_lettering', ink(deep(edge, 10).buffer(6), PAPER), ink(deep(edge, 10), BLACK), ink(affinity.translate(name, -1.6, 1.4), ORANGE),
                     path(loops(halftone(affinity.translate(name, -1.6, 1.4), lambda x, y: (y - 180 + (x - cx) * .158) / 95, 4.6)), '#c94a14')))

    # the bottle
    pen_ = RecordingPen()
    parse_path('M-17-214H17V-168C17-128 54-104 54-52C54-20 42-6 42 24C42 54 54 66 54 104V166Q54 190 32 190H-32Q-54 190-54 166V104C-54 66-42 54-42 24C-42-6-54-20-54-52C-54-104-17-128-17-168z', pen_)
    put = lambda g: affinity.translate(affinity.rotate(affinity.scale(g, .9, .9, origin=(0, 0)), 8, origin=(0, 0)), 592, 220)
    glass = shape(flat(pen_.value))
    pop = glass.buffer(-5).intersection(box(-60, -140, 60, 200))
    shade = halftone(put(pop), lambda x, y: (x - 592 + (y - 220) * .14) / 62, 4.6)
    ribs = unary_union([LineString([(x, 82), (x, 176)]).buffer(2.4) for x in (-22, 0, 22)])
    glint = LineString([(-37, -52), (-35, -76), (-24, -102)]).buffer(4)
    out.append(group('Bottle', ink(put(glass.buffer(14)), PAPER), ink(put(glass.buffer(4)), BLACK), ink(put(glass.buffer(-4)), PAPER), ink(put(affinity.translate(pop, -1.5, 1)), ORANGE),
                     path(loops(shade), BLACK), ink(put(unary_union([ribs, box(-24, -218, 24, -196)])), BLACK, .4), ink(put(unary_union([glint, box(-18, -213, 18, -201)])), PAPER, .4),
                     ink(put(Point(0, 6).buffer(40)), BLACK), ink(put(Point(0, 6).buffer(33)), PAPER), ink(put(word('!D', 0, 23, 34)), BLACK, .1)))

    # how fizzy
    cups = []
    for k, (label, n) in enumerate((('flat', 0), ('fizzy', 5), ('fizzier', 14), ('run', 40))):
        x, y = 474, 52 + 74 * k + (14 if k > 1 else 0)
        disc = Point(x, y).buffer(23)
        fizz = unary_union([Point(x + rr * math.cos(a), y + rr * math.sin(a)).buffer(rng.uniform(1.6, 4.6)) for _ in range(n) for a in [rng.random() * 6.28] for rr in [(24 if k == 3 else 17) * rng.random() ** .5]])
        level = disc.buffer(-2).intersection(box(x - 30, y + 3, x + 30, y + 30)) if k == 0 else fizz
        cups.append(ink(disc, PAPER) + ink(level, BLACK, .2) + ink(word(label, x, y + 38, 10.5, wght=800), BLACK, .15))
    out.append(group('Fizz_chart', *cups))
    spray = unary_union([Point(x, y).buffer(r_) for x, y, r_ in ((582, 45, 5), (567, 29, 7), (585, 21, 4), (660, 24, 5.5), (655, 62, 5), (548, 52, 4), (552, 20, 3))])
    out.append(group('Bubbles', ink(spray.buffer(3), BLACK, .4), ink(spray, PAPER, .3)))

    # the band along the bottom
    band = box(9, 412, w - 9, 456)
    coin = Point(62, 416).buffer(45)
    cent = word('5¢', 62, 436, 40)
    now, purposes = word('NOW WITH ORANGE', 124, 445, 23, 'start', wdth=92), word('The pop for all purposes', w - 26, 443, 17.5, 'end', wght=560, wdth=104)
    out.append(group('Band', ink(band, BLACK, 1.2), ink(now, PAPER, .3), ink(purposes, PAPER, .15)))
    out.append(group('Price', ink(coin.buffer(7), PAPER), ink(coin, BLACK), ink(coin.buffer(-5), ORANGE), ink(cent, PAPER, .5)))

    # wear, on top of everything: hide or delete this group for the clean version
    spots = [(rng.uniform(0, w), rng.choice((rng.uniform(0, 60), rng.uniform(420, h), rng.uniform(0, h)))) for _ in range(16)]
    near = lambda: (lambda q: (rng.gauss(q[0], 26), rng.gauss(q[1], 18)))(rng.choice(spots))
    rub = lambda: (rng.uniform(0, w), rng.choice((rng.gauss(10, 5), rng.gauss(h - 10, 5))))
    side = lambda: (rng.choice((rng.gauss(10, 5), rng.gauss(w - 10, 5))), rng.uniform(0, h))
    anywhere = lambda: (rng.uniform(0, w), rng.uniform(0, h))
    scratches = [LineString([(x, y), (x + rng.uniform(-9, 9), y + rng.uniform(8, 26)), (x + rng.uniform(-16, 16), y + rng.uniform(26, 60))]).buffer(rng.uniform(.25, .7), 1) for x, y in (near() for _ in range(22))]
    chips = specks(rng, 1100, .5, 3.4, near) + specks(rng, 700, .4, 2.2, anywhere) + specks(rng, 260, .8, 6, rub) + specks(rng, 200, .8, 6, side)
    words = unary_union([cold.buffer(4), now.buffer(4), cent.buffer(4), drink.buffer(12), purposes.buffer(14)])  # a chip beside a word reads as a full stop
    keep = lambda marks, where: path(loops(unary_union([Polygon(m).buffer(0) for m in marks]).intersection(where)), fill=PAPER if where is not page else BLACK)
    page = box(0, 0, w, h)  # opened by itself, the file shows whatever hangs over the edge
    out.append(group('Texture', group('Missing_ink', keep(chips + loops(unary_union(scratches)), page.difference(words))), group('Ink_specks', keep(specks(rng, 260, .4, 2, anywhere), page))))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{"".join(out)}</svg>\n'


def carve(geom, depth, tones, step=.75):
    """Cut a shape into the sloping sides of raised letters. Returns {tone: shape} and what's left on top.
    It goes in a sliver at a time, so slopes that run into each other meet in a clean ridge."""
    light = (-.55, -.835)
    slopes = {}
    for _ in range(round(depth / step)):
        inner = geom.buffer(-step, join_style='mitre', mitre_limit=12)
        for p in getattr(geom, 'geoms', [geom]):
            for hole, r_ in enumerate((p.exterior, *p.interiors)):
                pts = list(r_.coords)[:-1]
                if r_.is_ccw != (hole == 0):  # walk with the inside always on the same hand
                    pts.reverse()
                n = len(pts)
                normal = []
                for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                    size = math.hypot(bx - ax, by - ay) or 1
                    normal.append((-(by - ay) / size, (bx - ax) / size))  # points inward
                corner = []
                for k in range(n):
                    (ax, ay), (bx, by) = normal[k - 1], normal[k]
                    scale = step / max(.05, 1 + ax * bx + ay * by)
                    corner.append((pts[k][0] + (ax + bx) * scale, pts[k][1] + (ay + by) * scale))
                for k in range(n):
                    m = (k + 1) % n
                    glow = -(normal[k][0] * light[0] + normal[k][1] * light[1])
                    tone = min(tones - 1, int((glow + 1) / 2 * tones))
                    slopes.setdefault(tone, []).append(Polygon([pts[k], pts[m], corner[m], corner[k]]).buffer(.04).intersection(geom))
        geom = inner
    return {t: unary_union(q) for t, q in slopes.items()}, geom


def mother():
    """Every line is stretched to the same width, then the letters are carved."""
    w, h, wide, size, gap = 640, 860, 556, 143, 9
    teal = '#1f6f78'
    done = []
    for row, text in enumerate(('TELL YOUR', 'MOTHER', 'I SAID', 'HELLO')):
        def cells(wdth):
            out, x = [], 0
            for ch in text:
                if ch == ' ':
                    x += 14 if len(text) > 8 else 40  # the long line only just fits
                    continue
                ls, cw = letters(ch, wdth=wdth)
                out.append((x, ls)); x += cw * size + gap
            return out, x - gap
        lo, hi = 50, 150
        for _ in range(20):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if cells(mid)[1] < wide else (lo, mid)
        found, got = cells(lo)
        assert abs(got - wide) < 12, (text, got)
        for x, ls in found:
            g = solid([[(42 + (x + px * size) * wide / got, 200 + row * 161 + py * size) for px, py in l] for l in ls])
            done.append(g.buffer(-5, join_style='mitre').buffer(5, join_style='mitre').simplify(.03).intersection(g.buffer(2.5)))  # crisp corners
    assert all(a.distance(b) > 5 for i, a in enumerate(done) for b in done[:i]), 'letters bump into each other'

    ramp = ['#d9b48a', '#f7e6c4', '#ffffff']  # shaded side, face, lit side
    blend = lambda a, b, t: '#' + ''.join(f'{round(int(a[k:k+2], 16) * (1 - t) + int(b[k:k+2], 16) * t):02x}' for k in (1, 3, 5))
    ramp = [blend(a, b, t / 24) for a, b in zip(ramp, ramp[1:]) for t in range(24)] + ramp[-1:]
    sides, tops = {}, []
    for g in done:
        cut, top = carve(g, 9, len(ramp))
        tops.append(top)
        for t, q in cut.items():
            sides.setdefault(t, []).append(q)
    every = unary_union(done)
    o = [f'<rect width="{w}" height="{h}" fill="{teal}"/>',
         path(loops(every.buffer(3.5)), '#2f8791', 'transform="translate(-2 -2.5)"'), path(loops(deep(every.buffer(2.5), 8)), '#134a51'),
         path(loops(every.buffer(1.2)), '#8a6a45'), path(loops(every), '#f7e6c4', 'fill-rule="evenodd"')]
    o += [path(loops(unary_union(q)), ramp[t], f'stroke="{ramp[t]}" stroke-width=".3" fill-rule="evenodd"') for t, q in sorted(sides.items())]
    o.append(path(loops(unary_union(tops)), '#f7e6c4', 'fill-rule="evenodd"'))
    o.append(line('She will know what it means.', w / 2, 780, 21, fill='#f7e6c4', wght=700))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{"".join(o)}</svg>\n'


def oswald():
    return re.search(r'<svg[^>]*>(.*)</svg>', (HERE / 'oswald.svg').read_text(), re.S)[1]


def slab(face, away, deep, cuts=12):
    """Push letters back toward a point. Returns the sides you can see, as (tone, shape), and the whole silhouette.
    It works from the front to the back in thin slices, so nearer sides hide the ones behind them."""
    back = lambda x, y, k: (x + (away[0] - x) * k, y + (away[1] - y) * k)
    seen, tones = face, {}
    for n in range(cuts):
        near, far, slice_ = deep * n / cuts, deep * (n + 1) / cuts, []
        for p in getattr(face, 'geoms', [face]):
            for hole, r_ in enumerate((p.exterior, *p.interiors)):
                pts = list(r_.simplify(.05).coords)
                if r_.is_ccw != (hole == 0):
                    pts.reverse()
                for a, b in zip(pts, pts[1:]):
                    size = math.hypot(b[0] - a[0], b[1] - a[1])
                    if size < 1e-6:
                        continue
                    out = ((b[1] - a[1]) / size, -(b[0] - a[0]) / size)
                    if out[0] * (away[0] - a[0]) + out[1] * (away[1] - a[1]) <= 0:
                        continue  # this side faces away from us
                    lit = max(0, min(1, .42 - .30 * out[0] - .34 * out[1]))  # undersides are darkest
                    q = Polygon([back(*a, near), back(*b, near), back(*b, far), back(*a, far)])
                    if q.is_valid and q.area > 1e-4:
                        q = q.buffer(.03)
                        slice_.append(q); tones.setdefault((round(lit * 14), n), []).append(q)
        layer = unary_union(slice_)
        for key in [k for k in tones if k[1] == n]:
            tones[key] = unary_union(tones[key]).difference(seen)
        seen = seen.union(layer)
    sides = []
    for level in sorted({k[0] for k in tones}):
        v = 34 + level * 13
        sides.append((f'#{v:02x}{v - 2:02x}{v - 6:02x}', unary_union([g for k, g in tones.items() if k[0] == level]).simplify(.1)))
    return sides, seen


def film():
    """A cartoon title card: the rabbit at the front of a runaway trolley. trolley.py paints what's behind him."""
    left_, top_, w, h = 108, -281, 654, 981  # the same view of the scene as trolley.py
    place = f'x="{left_}" y="{top_}" width="{w}" height="{h}"'
    rng = random.Random(27)
    page = box(left_, top_, left_ + w, top_ + h)
    washes = []

    def fade(top, bottom):
        washes.append(f'<linearGradient id="w{len(washes)}" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>')
        return f'url(#w{len(washes) - 1})'

    paint = base64.b64encode((HERE / 'trolley.webp').read_bytes()).decode()  # a picture inside an <img> can't load another file
    o = [f'<image {place} href="data:image/webp;base64,{paint}"/>']
    # the title: slabs of letters climbing to the right, lit from the top left
    glow, faces = fade('#fbf8ef', '#c9c5b9'), []
    for text, x0, x1, left, right, tall, grow, wd in (('TROLLEY', 146, 654, 84, 48, 86, 18, 88), ('TROUBLES!', 156, 728, 198, 162, 84, 18, 74)):
        foot = lambda t: left + (right - left) * t - 9 * math.sin(math.pi * t)
        faces.append(solid(bend(text, x0, x1, lambda t: foot(t) - tall - grow * t - 5 * math.sin(math.pi * t), foot, slant=14, wdth=wd)))
    name = unary_union(faces)
    sides, whole = slab(name, (520, 900), .042)
    o.append(path(loops(affinity.translate(whole, 8, 10)), '#000', 'opacity=".6" filter="url(#soft)"'))
    o += [path(loops(whole.buffer(.9)), '#0d0c0b')] + [path(loops(g), tone, f'stroke="{tone}" stroke-width=".3"') for tone, g in sides]
    o += [path(loops(name), glow, 'stroke="#fffdf6" stroke-width=".7"'), f'<g clip-path="url(#name)"><rect {place} filter="url(#stone)"/></g>']
    def credit(text, y, cap, **axes):
        """Pale letters standing just off the card, so they drop a hard black shadow."""
        ls, wide = letters(text, **axes)
        g = solid([[(435 + cap * (px - wide / 2), y + cap * py) for px, py in l] for l in ls])
        shade = unary_union([affinity.translate(g, -k * .5, k * .6) for k in range(round(cap / 6) + 2)])
        return path(loops(affinity.translate(shade.buffer(1), -2, 3)), '#000', 'opacity=".95" filter="url(#close)"') + path(loops(shade.buffer(.7)), '#0b0a09') + path(loops(g), fade('#f3efe4', '#bdb9ad'))
    o += [line('!D  A Kealin!t Picture', 435, -222, 12, fill='#d8d4c9', wght=260, wdth=135), credit('OSWALD', -154, 42, wght=900, wdth=128), credit('THE LUCKY RABBIT', -112, 27, wght=880, wdth=91),
          line('IN', 435, -68, 27, fill='#f3efe4', wght=170, wdth=150)]

    scale = .72  # his feet stay on the floor at 640
    o.append(f'<g transform="translate({450 + (190 - 450) * 1.25} {640 + (87 - 640) * 1.25}) scale({scale})">{oswald()}</g>')
    o += [line(t, x, 686, 10.5, side, fill='#1c1a17', **ax) for t, x, side, ax in (('Drawn by Keal Jones', 134, 'start', dict(wght=420, wdth=112)), ('Lettered in Spiffy', 736, 'end', dict(wght=420, wdth=112)))]

    # what a hundred years in a tin does to it
    marks = lambda n, tone: path(loops(unary_union([Polygon(q).buffer(0) for q in specks(rng, n, .4, 2.2, lambda: (rng.uniform(left_, left_ + w), rng.uniform(top_, top_ + h)))]).intersection(page)), tone, 'opacity=".55"')
    runs = ''.join(f'<rect x="{rng.uniform(left_, left_ + w):.1f}" y="{top_ + y0:.0f}" width="{rng.choice((.6, .8, 1.2))}" height="{tall:.0f}" fill="{rng.choice(("#fff", "#000"))}" opacity="{rng.uniform(.1, .28):.2f}"/>'
                   for _ in range(12) for y0, tall in [rng.choice(((0, h), (rng.uniform(0, 600), rng.uniform(90, 400))))])
    looks = '''<radialGradient id="dark" cx=".5" cy=".5" r=".74"><stop offset=".55" stop-opacity="0"/><stop offset="1" stop-opacity=".5"/></radialGradient><filter id="close"><feGaussianBlur stdDeviation="1.6"/></filter><filter id="soft" x="-10%" y="-20%" width="120%" height="150%"><feGaussianBlur stdDeviation="7"/></filter>
<radialGradient id="leak" cx=".97" cy="0" r=".6"><stop stop-color="#fff" stop-opacity=".34"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<filter id="stone" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .1  0 0 0 0 .1  0 0 0 0 .09  1.1 0 0 0 -.42"/></filter><filter id="lens"><feGaussianBlur stdDeviation=".35"/></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="7"/><feColorMatrix values="0 0 0 0 .55  0 0 0 0 .54  0 0 0 0 .5  1.3 0 0 0 -.5"/></filter>'''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left_} {top_} {w} {h}"><defs>{"".join(washes)}{looks}<clipPath id="name">{path(loops(name), "#000")}</clipPath></defs><g filter="url(#lens)">{"".join(o)}</g>{runs}{marks(130, "#fff")}{marks(150, "#000")}'
            f'<rect {place} filter="url(#grain)" opacity=".42"/><rect {place} fill="url(#leak)"/><rect {place} fill="url(#dark)"/></svg>\n')


if __name__ == '__main__':
    body, _ = mackie()
    assert body.contains(Point(735, 230)) and not body.contains(Point(749, 60)), 'finger kept, ball gone'
    for draw in (poster, soda, mother, film):
        (HERE / f'{draw.__name__}.svg').write_text(draw())
