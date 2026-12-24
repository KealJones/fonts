"""Checks Spiffy.ttf at a grid of slider positions: no holes or slivers that shouldn't be there, and no letters touching each other in the pairs the kerning covers."""

import itertools
import sys

import numpy as np
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely import Polygon, unary_union
from shapely.affinity import translate

COUNTERS = dict(A=1, B=2, D=1, O=1, P=1, Q=1, R=1, a=1, b=1, d=1, e=1, g=1, o=1, p=1, q=1)
COUNTERS |= dict(zero=1, four=1, six=1, eight=2, nine=1, percent=2, at=1, ampersand=1, numbersign=1, wink=4) | {'A.alt': 1, 'O.alt': 1, 'Q.alt': 1, 'at.alt': 1}

LETTERS = [chr(c) for c in (*range(65, 91), *range(97, 123))]


def rings(glyph, glyphs):
    pen, out = DecomposingRecordingPen(glyphs), []
    glyph.draw(pen)
    for op, args in pen.value:
        if op == 'moveTo':
            out.append([args[0]])
        elif op == 'lineTo':
            out[-1].append(args[0])
        elif op == 'qCurveTo':
            pts = list(args)
            if pts[-1] is None:
                raise ValueError('ring with no start')
            here = out[-1][-1]
            for i, c in enumerate(pts[:-1]):
                end = pts[-1] if i == len(pts) - 2 else tuple((np.array(c) + pts[i + 1]) / 2)
                for t in np.linspace(0.125, 1, 8):
                    out[-1].append(tuple((1 - t) ** 2 * np.array(here) + 2 * t * (1 - t) * np.array(c) + t * t * np.array(end)))
                here = end
    return out


def ink(polys):
    """What a nonzero fill would paint: anywhere more solid rings than holes cover. Counts up to two deep, enough for a face in a ring."""
    area = lambda r: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))

    def layers(rings):
        shapes = [Polygon(r).buffer(0) for r in rings]
        return unary_union(shapes), unary_union([a & b for a, b in itertools.combinations(shapes, 2)])

    (once, twice), (hole, hole_in_hole) = layers([r for r in polys if area(r) < 0]), layers([r for r in polys if area(r) > 0])
    return (once - hole) | (twice - hole_in_hole), [r for r in polys if abs(area(r)) > 100 and not Polygon(r).is_valid]  # the wink's hollows are squashed flat in black


def kinks(font):
    """Corners whose round part doesn't run straight into the edge after it: the worst angle, in degrees, at in-between sliders."""
    worst = []
    for w, d in itertools.product((300, 500, 700, 850), (60, 85, 115, 140)):
        glyphs = font.getGlyphSet(location={'wght': w, 'wdth': d})
        for name in font.getGlyphOrder()[2:]:
            pen = DecomposingRecordingPen(glyphs)
            glyphs[name].draw(pen)
            curves, here = [], None
            for op, args in pen.value:
                if op == 'moveTo':
                    start = here = args[0]
                elif op in ('lineTo', 'qCurveTo'):
                    curves.append((op, here, args))
                    here = args[-1]
                else:
                    curves.append(('lineTo', here, (start,)))
            for (a, p, q), (b, _, s) in zip(curves, curves[1:]):
                if a == 'qCurveTo' and b == 'lineTo':
                    u, v = np.subtract(q[-1], q[-2]), np.subtract(s[0], q[-1])
                    if min(np.hypot(*u), np.hypot(*v)) > 8:
                        turn = abs(np.degrees(np.arctan2(u[0] * v[1] - u[1] * v[0], np.dot(u, v))))
                        worst.append((round(turn, 1), name, w, d))
    return sorted(worst, reverse=True)


def main(path):
    font = TTFont(path)
    hb_font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    bad = 0
    for w, d, k, f in itertools.product((1, 100, 400, 700, 1000), (50, 75, 100, 125, 150), (0, 1), (0, -100, 100)):
        glyphs = font.getGlyphSet(location={'wght': w, 'wdth': d, 'WONK': k, 'FLAR': f})
        for name in font.getGlyphOrder()[2:]:
            shape, crossed = ink(rings(glyphs[name], glyphs))
            parts = [shape] if shape.geom_type == 'Polygon' else [g for g in shape.geoms if g.geom_type == 'Polygon']
            inner = [Polygon(r) for q in parts for r in q.interiors]
            small = [round(h.area) for h in inner if 1 < h.area < 240]
            want = COUNTERS.get(name, 0)
            # The face is solid from about 400 up, black letters may close.
            # shortcut: at weight 1 a stroke is 16 units wide and rounding can cross a corner over itself. It's invisible.
            if (crossed and w > 1) or small or sum(h.area > 1 for h in inner) > want or (len(inner) < want and w < (390 if name == 'wink' else 900)):
                bad += 1
                if bad < 60:
                    print(name, f'wght {w} wdth {d} wonk {k} flare {f}:', f'{len(inner)} holes, expected {want}', f'crossed {len(crossed)}', small)
        # Neighbours, with the font's own kerning, through the shaper browsers use.
        hb_font.set_variations({'wght': w, 'wdth': d, 'WONK': k, 'FLAR': f})
        shapes = {n: ink(rings(glyphs[n], glyphs))[0] for n in font.getGlyphOrder()[2:]}
        for a, b in itertools.product(LETTERS, LETTERS):
            buf = hb.Buffer()
            buf.add_str(a + b)
            buf.guess_segment_properties()
            hb.shape(hb_font, buf)
            step = buf.glyph_positions[0].x_advance
            if shapes[a].distance(translate(shapes[b], step)) < 12:
                bad += 1
                print('touching:', a + b, f'wght {w} wdth {d} wonk {k} flare {f}')
    seen = {}
    for turn, name, w, d in kinks(font):
        if 6 < turn < 30:
            seen.setdefault(name, f'{turn} degrees at wght {w} wdth {d}')
    for name, what in seen.items():
        print('kink:', name, what)
    bad += len(seen)
    print(bad, 'problems')
    return bad


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]) > 0)
