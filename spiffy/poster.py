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
    crown = 'M-74-8L-88-150Q0-176 88-150L74-8Q0 14-74-8z'
    brim = 'M-140-22Q-150-2-128 8Q0 48 128 8Q150-2 140-22Q120-10 74-6Q0 12-74-6Q-120-10-140-22z'
    return f'''<g transform="translate({x} {y}) rotate({turn}) scale({scale})" stroke-linejoin="round"><path d="{crown}{brim}" fill="{CREAM}" stroke="{CREAM}" stroke-width="18"/>
<path d="{crown}{brim}" fill="{INK}" stroke="{INK}" stroke-width="6"/><path d="M-78-50Q0-28 78-50L75-18Q0 6-75-18z" fill="{RED}"/><path d="M-66-138L-58-66" stroke="{CREAM}" stroke-width="7" stroke-linecap="round"/></g>'''


def poster():
    o = [f'<rect width="{W}" height="{H}" fill="{CREAM}"/><rect x="12" y="12" width="{W-24}" height="{H-24}" fill="{RED}"/>']
    o += [f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{DEEP}" opacity="{op}"/>' for x, y, rx, ry, op in
          ((300, 150, 262, 34, 1), (306, 250, 270, 36, .85), (296, 345, 258, 32, .7), (300, 600, 262, 40, .55), (300, 700, 268, 40, .45), (300, 800, 256, 34, .35))]
    o += [checks(28, 30, 2, 22), checks(W - 46, 30, 2, 22)]

    # Headline: the bottom of one word is the top of the next
    wave = lambda t: 196 + 44 * math.sin(math.pi * t) - 26 * t
    o.append(path(bend('TONIGHT', 62, 538, lambda t: 72 + 34 * math.sin(math.pi * t) - 18 * t, wave, slant=26, wdth=62), CREAM))
    o.append(path(bend('ONLY', 62, 538, lambda t: wave(t) + 13, lambda t: 430 - 44 * math.sin(math.pi * t) - 66 * t, slant=20, wdth=72), CREAM))
    o.append(line('The one, the amazing Mackie', 300, 58, 17, wght=640))

    # Mackie, with a cream edge like a cut-out photo
    body, art = mackie()
    s, mx, my = .495, 82, 411
    edge = affinity.affine_transform(body.buffer(13).simplify(.4), [s, 0, 0, s, mx, my])
    o.append(path(loops(edge), CREAM, 'fill-rule="evenodd"'))
    o.append(f'<g transform="translate({mx} {my}) scale({s})">{art}</g>')
    o.append(hat(mx + 330 * s, my + 74 * s, -9, .62))
    o.append(ham(474, 440, -16, .56))

    o += [pen(p) for p in ('M420 494q-7 11 0 22M404 500q-5 8 0 15M486 502q7 11 0 22M502 498q5 8 0 15',  # lift
                           'M30 520q-8 60 14 96M44 616l-15-8M44 616l3-17',                 # arrow
                           'M540 604q14 22 0 44t0 44', 'M548 352l14-16M560 372l18-6')]
    o += [sparkle(50, 470, 20, line=True), sparkle(556, 560, 22), sparkle(414, 392, 15, GOLD), sparkle(528, 770, 17, line=True), sparkle(46, 690, 14, GOLD)]

    # What he does about it
    top = lambda t: 896 - 26 * math.cos(math.pi * 2 * t) - 8 * t
    mid = lambda t: 976 - 14 * math.cos(math.pi * 2 * t) - 8 * t
    o.append(path(bend('LEVITATES', 40, 560, top, mid, slant=10, wdth=80), CREAM))
    o.append(path(bend('A HAM', 40, 392, lambda t: mid(t * .68) + 11, lambda t: 1066, wdth=88), GOLD))
    o.append(burst(480, 1018, 54, 18, CREAM))
    o += [line(t, 480, y, c, turn=-8, fill=DEEP, **ax) for t, y, c, ax in (('NO WIRES', 1003, 13, dict(wdth=80)), ('NO MIRRORS', 1023, 13, dict(wdth=70)), ('no refunds', 1042, 11, dict(wght=700)))]
    o += [line('Doors at 8. Bring your own ham.', 40, 1093, 13, 'start', wght=640), checks(W - 40 - 9 * 27 + 0, 1078, 27, 2)]
    o += [line('!D  Kealin!t presents', 36, 850, 13, 'start', turn=-90, wght=640), line('Ham may be startled', 572, 850, 13, 'start', turn=-90, wght=640)]

    grain = '<filter id="g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .1  0 0 0 0 .05  0 0 0 0 0  .9 0 0 0 -.42"/></filter>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">{grain}{"".join(o)}<rect width="{W}" height="{H}" filter="url(#g)"/></svg>\n'


if __name__ == '__main__':
    body, _ = mackie()
    assert body.contains(Point(735, 230)) and not body.contains(Point(749, 60)), 'finger kept, ball gone'
    (HERE / 'poster.svg').write_text(poster())
