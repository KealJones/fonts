"""Builds Spiffy.ttf (variable: weight, width, wonk, flare). Usage: python3 build.py [output folder]"""

import functools
import itertools
import math
import sys

import numpy as np
from fontTools import designspaceLib, varLib
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

from shapes import CAP, DESC, LETTERS, SWOOSH, WINK_DOT, XH, Pen

NAME = 'Spiffy'
GRID = 2  # font units per unit in shapes.py. Hairline corners are smaller than one of those.
SOFT = 0.085  # how round outer corners are, as a share of the stem


PENS = [Pen(*s) for s in itertools.product((1, 0), (0, -1, 1), (1, 0), (0, -1, 1))]  # cuts() measures corners on the first: black, normal width, full wonk


@functools.cache
def cuts(name):
    """How far along each edge its corners are softened, for edges that turn as the sliders move. That has to be the same share of
    the edge for every pen. If it isn't, the curve and the straight part after it stop lining up between masters."""
    drawn = [LETTERS[name][0](p) for p in PENS]
    out = {}
    for ring, nodes in enumerate(drawn[0]):
        for i in range(len(nodes)):
            edges = [np.subtract(d[ring][(i + 1) % len(nodes)][1:], d[ring][i][1:]) for d in drawn]
            turn = [math.degrees(math.atan2(edges[0][0] * e[1] - edges[0][1] * e[0], np.dot(edges[0], e))) for e in edges]
            if max(turn) - min(turn) > 0.5:
                out[ring, i] = min(SOFT * PENS[0].w / max(math.hypot(*edges[0]), 1e-6), 0.45)
    return out


@functools.cache
def reach(name, ring, i):
    """How much further than at a right angle a corner's rounding starts, so that every corner looks equally round: a sharp one needs
    more room, a wide open one less. The same for every pen, like the cuts."""
    nodes = LETTERS[name][0](PENS[0])[ring]
    here = np.array(nodes[i][1:])
    a, b = (np.array(nodes[(i + s) % len(nodes)][1:]) - here for s in (-1, 1))
    angle = math.atan2(abs(a[0] * b[1] - a[1] * b[0]), np.dot(a, b))
    return min(max(1 / math.tan(max(angle, 0.01) / 2), 0.35), 2.2)


def outline(name, p):
    """Rings of (on the curve?, x, y), starting at x = 0, corners softened and the logo's tilt put in."""
    draw, _, tilt, _ = LETTERS[name]
    lean = math.tan(math.radians(tilt * p.wonk))
    r = SOFT * p.w
    rings = []
    for ring, nodes in enumerate(draw(p)):
        out, n = [], len(nodes)
        for i, (kind, x, y) in enumerate(nodes):
            if kind != 'c':
                out.append((kind == 's', x, y))
                continue
            ends = []
            for edge, (_, a, b) in (((i - 1) % n, nodes[i - 1]), (i, nodes[(i + 1) % n])):
                d = math.hypot(a - x, b - y)
                k = min(cuts(name).get((ring, edge), r / d if d else 0) * reach(name, ring, i), 0.45)
                ends.append((x + (a - x) * k, y + (b - y) * k))
            out += [(True, *ends[0]), (False, x, y), (True, *ends[1])]
        rings.append(out)
    # Rock it a little, like the logo's letters: they lean, and their feet aren't level.
    middle = max(x for r in rings for _, x, _ in r) / 2
    return [[(on, x + (y - CAP / 2) * lean, y - (x - middle) * lean) for on, x, y in r] for r in rings]


def area(ring):
    return sum(a[1] * b[2] - b[1] * a[2] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def holes(name):
    """Which rings are counters. ring() and dee() draw theirs clockwise and without any soft corners; nothing else does."""
    return [all(k != 'c' for k, _, _ in s) and area(s) < 0 for s in LETTERS[name][0](Pen(1, 0, 0, 0))]


def bearings(p):
    """Space beside straight, round and diagonal sides."""
    s = (38, 48, 70)[p.wide + 1] if not p.heavy else (27, 35, 46)[p.wide + 1]
    return {'s': s, 'z': 0, 'r': s * 0.62, 'd': s * 0.36}


HEIGHTS = np.arange(DESC + 10, CAP, 5)


def edges(rings, wide):
    """How far the ink is from the letter's left and right side, at a ladder of heights."""
    ys = HEIGHTS
    left, right = np.full(len(ys), 1e4), np.full(len(ys), 1e4)
    for ring in rings:
        pts = np.array([(x, y) for _, x, y in ring])
        for (x0, y0), (x1, y1) in zip(pts, np.roll(pts, -1, 0)):
            hit = (ys >= min(y0, y1)) & (ys <= max(y0, y1)) & (abs(y1 - y0) > 1e-6)
            x = x0 + (x1 - x0) * (ys[hit] - y0) / (y1 - y0) if hit.any() else np.zeros(0)
            left[hit] = np.minimum(left[hit], x)
            right[hit] = np.minimum(right[hit], wide - x)
    return left, right


def kerning(shapes, p):
    """For every pair of letters, evens out the white between them. Compares the average gap with the one in HH."""
    names = [n for n in LETTERS if len(n) == 1] + ['A.alt', 'O.alt', 'C.alt', 'G.alt', 'Q.alt', 'S.alt', 'period', 'comma', 'exclam', 'question', 'hyphen', 'quoteright', 'quotesingle']
    sides = {n: edges(*shapes[n]) for n in names}
    # For how close two letters get, count ink a little above and below too.
    reach = 8
    around = lambda v: np.min([np.roll(v, s) for s in range(-reach, reach + 1)], 0)
    near = {n: [around(v) for v in sides[n]] for n in names}
    deep = 95 + 75 * p.scale  # white further in than this doesn't count, it belongs to the letter

    def gap(a, b):
        ra, lb = np.minimum(sides[a][1], deep), np.minimum(sides[b][0], deep)
        used = (sides[a][1] < 1e3) | (sides[b][0] < 1e3)
        used &= HEIGHTS >= 0
        return (ra + lb)[used].mean(), (near[a][1] + near[b][0]).min()

    normal = gap('H', 'H')[0]
    out = {}
    for a, b in itertools.product(names, names):
        mean, least = gap(a, b)
        k = (normal - mean) * 0.62
        room = least - (44 if p.heavy else 60) * p.scale**0.5
        k = max(k, -room, -190 * p.scale)
        out[a, b] = round(min(k, 0))
    return out


def master(p, pairs):
    order = ['.notdef', 'space', *LETTERS]
    shapes, side = {}, bearings(p)
    for name in LETTERS:
        rings = outline(name, p)
        xs = [x for r in rings for on, x, _ in r if on]
        kinds = LETTERS[name][3]
        shift = side[kinds[0]] - min(xs)
        wide = max(xs) + shift + side[kinds[1]]
        if name.startswith('swoosh'):  # takes up no room: it goes back under the letters already there
            shift, wide = -max(xs) - side['s'], 0
        shapes[name] = [[(on, x + shift, y) for on, x, y in r] for r in rings], wide
    fb = FontBuilder(1000 * GRID, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({0x20: 'space', 0xA0: 'space', **{code: n for n, (_, code, _, _) in LETTERS.items() if code}})
    glyphs, widths = {}, {}
    for name in order:
        g = Glyph()
        rings, wide = shapes.get(name, ([], (0.24 + 0.05 * (not p.heavy)) * 1000 * p.scale))
        g.numberOfContours = len(rings)
        if rings:
            hole = HOLES[name]
            turned = [r if (area(r) > 0) == h else r[::-1] for r, h in zip(rings, hole)]
            g.endPtsOfContours = [int(e) - 1 for e in np.cumsum([len(r) for r in turned])]
            g.coordinates = GlyphCoordinates([(round(x * GRID), round(y * GRID)) for r in turned for _, x, y in r])
            g.flags = bytearray(int(on) for r in turned for on, _, _ in r)
            g.flags[0] |= 0x40  # strokes overlap
            g.program = Program()
            g.program.fromBytecode(b'')
        glyphs[name], widths[name] = g, round(wide * GRID)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (widths[n], getattr(glyphs[n], 'xMin', 0) if glyphs[n].numberOfContours else 0) for n in order})
    fb.setupHorizontalHeader(ascent=900 * GRID, descent=-250 * GRID)
    fb.setupOS2(
        sTypoAscender=900 * GRID, sTypoDescender=-250 * GRID, sTypoLineGap=0, usWinAscent=950 * GRID, usWinDescent=260 * GRID,
        sxHeight=XH * GRID, sCapHeight=CAP * GRID,
        usWeightClass=900, fsSelection=1 << 7 | 1 << 6, version=4,
    )
    fb.setupNameTable(
        dict(
            familyName=NAME, styleName='Regular', uniqueFontIdentifier=f'{NAME} 0.1', fullName=NAME, version='Version 0.100',
            psName=f'{NAME}-Regular', copyright='Copyright 2026 Keal Jones (https://github.com/KealJones/fonts)',
            licenseDescription='This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org', licenseInfoURL='https://openfontlicense.org',
        )
    )
    fb.setupPost()
    k = kerning(shapes, p)
    if pairs is None:
        return k
    lines = '\n'.join(f'pos {a} {b} {k[a, b] * GRID};' for a, b in pairs)
    swooshes = ' '.join(f"sub {'underscore ' * n} by swoosh{n};" for n in SWOOSH)
    addOpenTypeFeaturesFromString(fb.font, f'languagesystem DFLT dflt; languagesystem latn dflt; feature kern {{\n{lines}\n}} kern;'
        f' feature liga {{ sub exclam D by wink; {swooshes} }} liga;'
        ' feature ss01 { sub A by A.alt; } ss01; feature ss02 { sub [O C G Q S at] by [O.alt C.alt G.alt Q.alt S.alt at.alt]; } ss02; feature salt { sub [A O C G Q S at] by [A.alt O.alt C.alt G.alt Q.alt S.alt at.alt]; } salt;')
    return fb.font


HOLES = {n: holes(n) for n in LETTERS}


def even_wink(font):
    """Thickens the face's strokes as fast as the letters'. A stem is as thick as the logo's ring gets (the size of its dot) long before
    black, so the hollows close there, and from that weight up it is simply the logo."""
    thin, black = Pen(0, 0, 0, 0).w, Pen(1, 0, 0, 0).w
    for v in font['gvar'].variations['wink']:
        if 'wght' in v.axes:
            v.axes['wght'] = (-1, -1, (WINK_DOT - thin) / (black - thin) - 1)


def main(out='.'):
    ds = designspaceLib.DesignSpaceDocument()
    for tag, name, low, normal, high in (('wght', 'Weight', 1, 1000, 1000), ('wdth', 'Width', 50, 100, 150), ('WONK', 'Wonk', 0, 0, 1), ('FLAR', 'Flare', -100, 0, 100)):
        a = designspaceLib.AxisDescriptor()
        a.tag, a.name, a.minimum, a.default, a.maximum = tag, name, low, normal, high
        ds.addAxis(a)
    spots = list(itertools.product((1, 0), (0, -1, 1), (0, 1), (0, -1, 1)))
    kerns = [master(Pen(*s), None) for s in spots]
    pairs = [q for q in kerns[0] if any(abs(k[q]) >= 6 for k in kerns)]
    for heavy, wide, wonk, flare in spots:
        s = designspaceLib.SourceDescriptor()
        s.font = master(Pen(heavy, wide, wonk, flare), pairs)
        s.location = {'Weight': 1000 if heavy else 1, 'Width': 100 + 50 * wide, 'Wonk': wonk, 'Flare': 100 * flare}
        ds.addSource(s)
    for wide_name, wide in (('Condensed ', 50), ('', 100), ('Expanded ', 150)):
        for name, w in (('Hairline', 1), ('Light', 250), ('Regular', 400), ('Bold', 700), ('Black', 1000)):
            i = designspaceLib.InstanceDescriptor()
            i.styleName, i.location = wide_name + name, {'Weight': w, 'Width': wide, 'Wonk': 0, 'Flare': 0}
            i.familyName = NAME
            ds.addInstance(i)
    font, _, _ = varLib.build(ds)
    even_wink(font)
    font.save(f'{out}/{NAME}.ttf')
    print(len(LETTERS), 'letters and marks,', len(pairs), 'kerning pairs')


if __name__ == '__main__':
    main(*sys.argv[1:])
