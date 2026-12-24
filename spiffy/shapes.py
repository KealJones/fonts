"""The letters of Spiffy, drawn from a handful of rules taken from the Kealin.it logo.

A letter is a function of the pen `p`: how thick strokes are, how wide letters are, and how wonky it all is. Every function
makes the same number of points whatever the pen, so a font can slide between any two pens. Units: 1000 to the em, capitals
are 750 tall, y goes up.

Flare makes stems wider at the top, as the arch does to the letters of the logo, or at the bottom.

The logo's rules: corners that stick out are a little soft while
corners that go in are sharp, nothing is quite level, and letters are narrow with a low waist.
"""

import functools
import math

import numpy as np
from scipy.optimize import least_squares

CAP, XH, DESC = 750, 520, -190
LETTERS = {}


class Pen:
    def __init__(self, heavy, wide, wonk, flare):
        """heavy 0 or 1, wide -1, 0 or 1, wonk 0 or 1, flare -1, 0 or 1."""
        self.heavy, self.wide, self.wonk, self.flare = heavy, wide, wonk, flare
        self.w = (8, 8, 8)[wide + 1] if not heavy else (116, 162, 188)[wide + 1]  # stems, at the bottom
        self.h = 8 if not heavy else (116, 144, 152)[wide + 1]  # level strokes
        # Thin letters are a bit narrower, or their big open insides make them look wider than the heavy ones.
        self.scale = (0.63, 1, 1.55)[wide + 1] * (1 if heavy else 0.86)
        self.taper = 0.3 * max(flare, 0)  # how much wider stems are at cap height
        self.bell = 0.3 * max(-flare, 0)  # and at the baseline

    def extra(self, y):
        """How much a stem has grown at some height, as a share of its width."""
        return self.taper * y / CAP + self.bell * (1 - y / CAP)

    def diagonal(self, run, rise, share=0.87):
        """How wide a diagonal has to be, measured level, to look `share` as thick as a stem. The flatter it lies, the wider."""
        return self.w * (share if self.heavy else 1) * math.hypot(run, rise) / rise

    def small(self):
        """The pen for lowercase: a bit lighter, or the small counters clog."""
        q = Pen(self.heavy, self.wide, self.wonk, self.flare)
        if self.heavy:
            q.w *= 0.94
            q.h *= 0.9
        return q

    def room(self, n, k):
        """Like x, but never less than k stems wide: letters with many strokes get wider in condensed styles, not thinner."""
        return max(self.x(n), self.w * k)

    def x(self, n):
        return n * self.scale


# ---- Outlines. A node is ('c', x, y) for a corner to soften, ('s', x, y) for a point left alone, ('o', x, y) for a handle. ----
def corners(*points):
    return [('c', x, y) for x, y in points]


def arc(cx, cy, rx, ry, a, b, ends='s'):
    """Points along an ellipse from angle a to b, in degrees. Six pieces a turn at least, so quadratic curves are exact enough."""
    n = max(1, math.ceil(abs(b - a) / 31))
    step = math.radians((b - a) / n)
    out = []
    for i in range(n + 1):
        t = math.radians(a) + i * step
        out.append((ends if i in (0, n) else 's', cx + rx * math.cos(t), cy + ry * math.sin(t)))
        if i < n:
            m, k = t + step / 2, 1 / math.cos(step / 2)
            out.append(('o', cx + rx * k * math.cos(m), cy + ry * k * math.sin(m)))
    return out


def stem(p, x, y0=0, y1=CAP, lean=0.5, w=None):
    """An upright stroke whose bottom left corner is at x if it stood on the baseline. It gets wider upwards; `lean` says how
    much of that goes to the right."""
    w = w or p.w
    extra = lambda y: w * p.extra(y)
    left, right = (lambda y: x - extra(y) * (1 - lean)), (lambda y: x + w + extra(y) * lean)
    return corners((left(y0), y0), (right(y0), y0), (right(y1), y1), (left(y1), y1))


def sharp(shape, *which):
    """Leaves some corners unsoftened: the ones buried in a join, where softening would show as a dent."""
    return [('s', *n[1:]) if i in which else n for i, n in enumerate(shape)]


def settle(p, shape, i, cx, cy, rx, ry):
    """Where a heavy stem all but lines up with the curve joining it, moves its corner onto the curve, so there's no nick."""
    _, x, y = shape[i]
    on = cy + math.copysign(ry, y - cy) * math.sqrt(max(1 - ((x - cx) / rx) ** 2, 0))
    return [*shape[:i], ('s', x, on if p.heavy and abs(on - y) < 18 else y), *shape[i + 1 :]]


def touch(x, y, cx, cy, rx, ry, side):
    """The angle where a line from (x, y) runs smoothly into an ellipse. `side` is 1 or -1, for which of the two."""
    a, b = (x - cx) / rx, (y - cy) / ry
    return math.degrees(math.atan2(b, a) + side * math.acos(min(1 / math.hypot(a, b), 1)))


def bar(p, x0, x1, y0, h=None, tilt=1.0, end=1.0):
    """A level stroke with its bottom at y0. In the logo they slope a little, and their ends aren't upright either."""
    h = h or p.h
    drop, cut = p.wonk * tilt * 0.022 * (x1 - x0), p.wonk * end * 0.07 * h
    return corners((x0, y0 + drop / 2), (x1 - cut, y0 - drop / 2), (x1 + cut, y0 + h - drop / 2), (x0, y0 + h + drop / 2))


def slant(x0, y0, x1, y1, w0, w1=None):
    """A diagonal with level ends: x0 and x1 are its left edge at the bottom and top."""
    w1 = w1 or w0
    return corners((x0, y0), (x0 + w0, y0), (x1 + w1, y1), (x1, y1))


def rod(x0, y0, x1, y1, w):
    """A stroke of any direction, cut square at both ends."""
    d = math.hypot(x1 - x0, y1 - y0)
    a, b = (y1 - y0) / d * w / 2, (x1 - x0) / d * w / 2
    return corners((x0 - a, y0 + b), (x0 + a, y0 - b), (x1 + a, y1 - b), (x1 - a, y1 + b))


def ring(p, x0, x1, y0, y1, w=None, h=None):
    w, h = w or p.w, h or p.h
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    up = p.wonk * 0.05 * h  # the counter sits a touch low, so the top is heavier, like the stems
    return [arc(cx, cy, rx, ry, 0, 360)[:-1], arc(cx, cy - up, rx - w, ry - h, 360, 0)[:-1]]


def band(cx, cy, rx, ry, w, h, a, b):
    """Part of a ring, with soft ends."""
    return arc(cx, cy, rx, ry, a, b, 'c') + arc(cx, cy, rx - w, ry - h, b, a, 'c')


def dee(p, x1, y0, y1, flat, w=None, h=None, x0=0):
    """A stem and a bowl in one: D, and the parts of B, P and R. `flat` is where the bowl starts to turn."""
    w, h = w or p.w, h or p.h
    cy, ry = (y0 + y1) / 2, (y1 - y0) / 2
    top = lambda y: x0 + w * (1 + 0.6 * p.extra(y))
    inner = max(x1 - w - top(y1 - h), 4)
    turn = min(flat, x1 - w - min(inner * 0.9, (y1 - y0) / 2 - h)) if p.heavy else flat
    turn = max(turn, top(y1) + 1, top(y0) + 1)
    lift = lambda y: x0 - 0.4 * w * p.extra(y)
    return [
        corners((lift(y1), y1), (lift(y0), y0)) + arc(flat, cy, x1 - flat, ry, -90, 90),
        [('s', top(y0 + h), y0 + h), ('s', top(y1 - h), y1 - h)] + arc(turn, cy, x1 - w - turn, ry - h, 90, -90),
    ]


def curve(a, b, c, d, n=8):
    """A cubic curve from a to d, as quadratic pieces, without its first point. Every node is a fixed mix of the four points, so it
    stays smooth between pens."""
    at = lambda t: [(1 - t) ** 3 * i + 3 * t * (1 - t) ** 2 * j + 3 * t * t * (1 - t) * k + t**3 * m for i, j, k, m in zip(a, b, c, d)]
    slope = lambda t: [3 * (1 - t) ** 2 * (j - i) + 6 * t * (1 - t) * (k - j) + 3 * t * t * (m - k) for i, j, k, m in zip(a, b, c, d)]
    out = []
    for i in range(n):
        t, u = i / n, (i + 1) / n
        middle = [(x + y) / 2 + (v - w) / n / 4 for x, y, v, w in zip(at(t), at(u), slope(t), slope(u))]
        out += [('o', *middle), ('s', *at(u))]
    return out


def cubic(points, t):
    a, b, c, d = np.array(points, float)[:, None, :]
    t = np.asarray(t)[:, None]
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t**3 * d


@functools.cache
def even(edge, start, end, w0, w1, slide=0):
    """The other edge of a curved stroke, so that it's w0 thick at the start, w1 at the end and changes evenly in between. `edge` is
    the four points of a cubic that starts upright. Returns the four points of the other edge, which starts upright too. The
    end may move up to `slide` sideways if that helps."""
    t = np.linspace(0.08, 0.86, 14)
    here, line = cubic(edge, t), np.linspace(0, 1, 160)
    thick = w0 + (w1 - w0) * t
    (ax, ay), (dx, dy) = start, end
    rise = dy - ay
    guess = [(edge[1][1] - edge[0][1]) / rise, (edge[2][0] - edge[0][0]) / (edge[3][0] - edge[0][0]), (edge[2][1] - ay) / rise, 0]

    def points(q):
        x = dx + q[3] * slide
        return start, (ax, ay + q[0] * rise), (ax + q[1] * (x - ax), ay + q[2] * rise), (x, dy)

    def off(q):
        other = cubic(points(q), line)
        gap = np.sqrt(((here[:, None] - other[None]) ** 2).sum(-1).min(1))
        return np.r_[(gap - thick) / w0, 0.02 * (np.array(q) - guess)]  # stay near the first guess where thickness doesn't care

    return points(least_squares(off, guess, bounds=([0.05, 0, 0.2, -1], [0.95, 0.95, 0.98, 1])).x)


def ribbon(path, w, n=6):
    """A stroke of even width along a path. `path` is a list of (x, y, direction in degrees, handle back, handle forward)."""
    middle = []
    for (ax, ay, at, _, af), (bx, by, bt, bb, _) in zip(path, path[1:]):
        go, come = math.radians(at), math.radians(bt)
        c = ((ax, ay), (ax + af * math.cos(go), ay + af * math.sin(go)), (bx - bb * math.cos(come), by - bb * math.sin(come)), (bx, by))
        t = np.linspace(0, 1, n + 1)[1 if middle else 0 :]
        a, b, d, e = np.array(c, float)
        slope = 3 * (1 - t[:, None]) ** 2 * (b - a) + 6 * (t * (1 - t))[:, None] * (d - b) + 3 * t[:, None] ** 2 * (e - d)
        middle += list(zip(cubic(c, t), slope / np.hypot(*slope.T)[:, None]))

    def side(sign):
        spots = [(q + sign * w / 2 * np.array([-v[1], v[0]]), v) for q, v in middle]
        out = [('c', *spots[0][0])]
        for (a, u), (b, v) in zip(spots, spots[1:]):
            # The handle sits where the two directions cross.
            turn, far = u[0] * v[1] - u[1] * v[0], math.dist(a, b)
            k = ((b - a)[0] * v[1] - (b - a)[1] * v[0]) / turn if abs(turn) > 0.02 else far / 2
            k = min(max(k, far * 0.3), far * 0.7)  # where the bend flips they may cross miles away
            out += [('o', *(a + k * u)), ('s', *b)]
        out[-1] = ('c', *out[-1][1:])
        return out

    return side(-1) + side(1)[::-1]


@functools.cache
def spine(left, right, w, h, flat):
    """The two edges of the middle of an S, each as the four points of a cubic. `left` and `right` are where they start and end, always
    upright. `flat` says how level it lies. How far they bow apart is solved for, so the stroke stays as thick as the rest."""
    t, line = np.linspace(0.12, 0.88, 17), np.linspace(0, 1, 200)
    want = (w + h) / 2 + (w - h) / 2 * np.abs(2 * t - 1)

    def bow(ends, q):
        (x0, y0), (x1, y1) = ends
        return (x0, y0), (x0, y0 - (flat + q) / 2 * (y0 - y1)), (x1, y1 + (flat - q) / 2 * (y0 - y1)), (x1, y1)

    def off(q):
        a, b = bow(left, q[0]), bow(right, -q[1])
        gap = lambda c, d: np.sqrt(((cubic(c, t)[:, None] - cubic(d, line)[None]) ** 2).sum(-1).min(1)) - want
        return np.r_[gap(a, b), gap(b, a), (q[0] - q[1]) * 0.1 * w] / w

    q = least_squares(off, [0.1, 0.1], bounds=(-0.6, 0.9)).x
    return bow(left, q[0]), bow(right, -q[1])


def ess(p, top, low, y0, y1, waist, w, h, a=44, b=26, flat=1.35):
    """S, out of the B's parts: a bowl `top` wide over one `low` wide, sharing the stroke at the waist. Its ends are cut
    at `a` and `b` degrees: the top one like the C's, the bottom one longer."""
    up, down = (y1 + waist - h / 2) / 2, (y0 + waist + h / 2) / 2  # the middles of the bowls
    big, small = y1 - up, down - y0
    left, right = spine(((0, up), (low - w, down)), ((w, up), (low, down)), w, h, flat)
    out = arc(top / 2, up, top / 2, big, a, 180) + curve(*left)
    out += arc(low / 2, down, low / 2 - w, small - h, 0, b - 180)[1:] + arc(low / 2, down, low / 2, small, b - 180, 0)
    out += curve(*right[::-1]) + arc(top / 2, up, top / 2 - w, big - h, 180, a)[1:]
    ends = [k for k in range(len(out) - 1) if out[k][0] == out[k + 1][0] == 's']
    for k in (0, ends[0], ends[0] + 1, len(out) - 1):
        out[k] = ('c', *out[k][1:])
    return [out]


def turned(shapes, width, height):
    """Upside down."""
    return [[(k, width - x, height - y) for k, x, y in s] for s in shapes]


def letter(name, code=None, tilt=0.0, side='ss'):
    """Registers a letter. `tilt` is how far it leans in the logo style, in degrees. `side` says what its left and right edges
    are, for spacing: s straight, r round, d diagonal or open."""

    def add(f):
        LETTERS[name] = (f, ord(code or name) if code or len(name) == 1 else None, tilt, side)
        return f

    return add


# ---- Capitals ----
A_BAR = 150


@letter('A', side='dd')
def _(p):
    """Flat on top, as in the logo."""
    wide = p.x(488)
    w = p.diagonal(wide * 0.36, CAP)
    left = (wide - w * 1.28) / 2
    foot, head = w * (1 + p.bell * 0.6), w * (1 + p.taper * 0.3)
    at = p.w / 2 + left * A_BAR / CAP
    return [
        slant(0, 0, left, CAP, foot, head),
        slant(wide - foot, 0, wide - left - head, CAP, foot, head),
        bar(p, at, wide - at, A_BAR - p.h / 2, tilt=0.6, end=0),
    ]


@letter('A.alt', side='dd')
def _(p):
    """Comes to a point, barely blunted. Stylistic set 1."""
    wide = p.x(570)
    mid, tip = wide / 2, max(p.w * (0.07 + 0.3 * p.taper), 1)  # any narrower and rounding crosses it over itself
    w = p.diagonal(mid, CAP) * (1 + 0.6 * p.bell)
    crook = CAP * (mid - w) / (mid - tip)  # where the inner edges meet
    y = A_BAR + 10 - p.h * 0.5
    at = p.w * 0.5 + mid * y / CAP
    return [
        corners((0, 0), (w, 0)) + [('s', mid, crook)] + corners((wide - w, 0), (wide, 0), (mid + tip, CAP + 8), (mid - tip, CAP + 8)),
        bar(p, at, wide - at, y, tilt=0.6, end=0),
    ]


BIG, SMALL, WAIST = 465, 418, 295  # the bowls of B, P, R and S: how wide, and the middle of the stroke between them


@letter('B', tilt=0.5, side='sr')
def _(p):
    a, b = p.x(BIG), p.x(SMALL)
    return dee(p, a, WAIST - p.h / 2, CAP, a * 0.42) + dee(p, b, 0, WAIST + p.h / 2, b * 0.46)


ROUND = 640


def cee(p, wide, y0, y1, a=48):
    rx, ry = wide / 2, (y1 - y0) / 2
    return band(rx, (y0 + y1) / 2, rx, ry, p.w, p.h, a, 360 - a)


@letter('C', tilt=-1, side='rd')
def _(p):
    return [cee(p, p.x(ROUND), -10, 760)]


@letter('D', side='sr')
def _(p):
    return dee(p, p.x(475), 0, CAP, p.x(170))


@letter('E', tilt=0.6, side='sd')
def _(p):
    e = p.x(300)
    return [stem(p, 0, lean=0.9), bar(p, 0, e, CAP - p.h), bar(p, 0, e * 0.97, WAIST - p.h / 2), bar(p, 0, e * 0.94, 0)]


@letter('F', tilt=-0.6, side='sd')
def _(p):
    e = p.x(296)
    return [stem(p, 0, lean=0.9), bar(p, 0, e, CAP - p.h), bar(p, 0, e * 0.95, WAIST - p.h / 2)]


@letter('G', side='rs')
def _(p):
    wide = p.x(ROUND)
    out = cee(p, wide, -10, 760)
    right = wide / 2 * (1 + math.cos(math.radians(48)))
    low = 375 - 385 * math.sin(math.radians(48))
    y = 350 - p.h * 0.5
    return [out, slant(right - p.w, low - 6, right - p.w, y + p.h, p.w), bar(p, max(right - wide * 0.44, p.w * 1.25), right, y, tilt=0, end=0)]


@letter('H')
def _(p):
    wide = p.x(430)
    return [stem(p, 0, lean=0.3), stem(p, wide - p.w, lean=0.7), bar(p, p.w / 2, wide - p.w / 2, WAIST - p.h / 2, tilt=0.7, end=0)]


@letter('I', tilt=0.7)
def _(p):
    return [stem(p, 0, lean=0.8)]


def hook(p, right, y1, y0, reach, end=218, w=None):
    """A stem that curls to the left at the bottom: J, j, g."""
    w = w or p.w
    rx, ry = reach / 2, min(reach / 2, 215)
    cx, cy = right - rx, y0 + ry
    grow = w * p.taper * (y1 - cy) / CAP
    return corners((right + grow * 0.6, y1), (right - w - grow * 0.4, y1)) + arc(cx, cy, rx - w, ry - p.h, 360, end)[:-1] + [
        ('c', *arc(cx, cy, rx - w, ry - p.h, 360, end)[-1][1:]),
        ('c', *arc(cx, cy, rx, ry, end, 360)[0][1:]),
    ] + arc(cx, cy, rx, ry, end, 360)[1:]


@letter('J', side='ds')
def _(p):
    wide = max(p.x(385), p.w * 2.35)
    return [hook(p, wide, CAP, -10, wide * 1.06)]


def kay(p, top, x_top, x_leg, hub):
    """The arm and leg of a K in one piece, measured off the logo. Both run into the stem, at every weight."""
    a = d = p.w
    for _ in range(4):  # the widths depend on the slopes and the slopes on the widths
        cx = p.w + 0.79 * a
        a, d = p.diagonal(x_top - cx, top - hub), p.diagonal(x_leg - cx, hub)
    edge = lambda y: p.w * (1 + 0.5 * p.extra(y)) - 1
    up, down = (top - hub) / (x_top - cx), hub / (x_leg - cx)
    high, low = hub + (edge(hub) - cx + a) * up, hub - (edge(hub) - cx + d) * down
    hide = p.w * 0.4
    return [
        [('c', x_top, top), ('c', x_top - a, top), ('s', edge(high), high), ('s', hide, high), ('s', hide, low)]
        + [('s', edge(low), low), ('c', x_leg - d, 0), ('c', x_leg, 0), ('s', cx, hub)]
    ]


@letter('K', tilt=1, side='sd')
def _(p):
    return [stem(p, 0, lean=0.35), *kay(p, CAP, p.x(500), p.x(478), 262)]


@letter('L', tilt=0.6, side='sd')
def _(p):
    return [stem(p, 0, lean=0.7), bar(p, 0, p.x(290), 0, tilt=0.5)]


@letter('M')
def _(p):
    wide = p.room(600, 3.9)
    low = 175
    w = p.diagonal(wide / 2 - p.w * 0.5, CAP - low, 0.87)
    return [
        stem(p, 0, lean=0.15, w=p.w * 0.96),
        stem(p, wide - p.w * 0.96, lean=0.85, w=p.w * 0.96),
        slant(wide / 2 - w / 2, low, 0, CAP, w, p.w * 0.96),
        slant(wide / 2 - w / 2, low, wide - p.w * 0.96, CAP, w, p.w * 0.96),
    ]


@letter('N', tilt=-0.5)
def _(p):
    wide = p.x(445)
    w = p.diagonal(wide - p.w, CAP, 0.92)
    return [stem(p, 0, lean=0.1, w=p.w * 0.96), stem(p, wide - p.w * 0.96, lean=0.9, w=p.w * 0.96), slant(wide - w, 0, 0, CAP, w)]


@letter('O', side='rr')
def _(p):
    return ring(p, 0, p.x(ROUND + 15), -10, 760)


@letter('P', tilt=-0.5, side='sr')
def _(p):
    a = p.x(BIG)
    return [stem(p, 0, lean=0.6), *dee(p, a, WAIST - p.h / 2, CAP, a * 0.42)]


@letter('Q', side='rr')
def _(p):
    """An O with a leg like the ones on K and R. It grows out of the bowl and never pokes into the hole."""
    wide = p.x(ROUND + 15)
    foot = wide * 1.06
    lean = 0.42 * wide / 250  # how far it runs sideways for each unit it drops
    w = p.diagonal(lean, 1, 0.9)

    def buried(x):
        """Where the leg's edge from (x, 0) reaches the middle of the bowl's stroke."""
        low, high = 0, 375
        for _ in range(40):
            y = (low + high) / 2
            out = math.hypot((x - lean * y - wide / 2) / (wide / 2 - p.w / 2), (y - 375) / (385 - p.h / 2)) > 1
            low, high = (y, high) if out else (low, y)
        return ('s', x - lean * low, low)

    return [*ring(p, 0, wide, -10, 760), corners((foot - w, 0), (foot, 0)) + [buried(foot), buried(foot - w)]]


for name, wide in (('O', ROUND + 15), ('C', ROUND), ('G', ROUND), ('Q', ROUND + 15)):

    @letter(f'{name}.alt', side=LETTERS[name][3])
    def _(p, name=name, wide=wide):
        """Drawn on a perfect circle, whatever the width. Stylistic set 2."""
        q = Pen(p.heavy, p.wide, 0, p.flare)
        q.h, q.scale = q.w, 770 / wide
        return LETTERS[name][0](q)


@letter('R', tilt=0.5, side='sd')
def _(p):
    a, y = p.x(BIG), WAIST
    w = p.diagonal(p.x(180), y)
    return [stem(p, 0, lean=0.6), *dee(p, a, y - p.h / 2, CAP, a * 0.42), slant(p.x(485) - w, 0, max(p.x(300) - w, p.w * 0.4), y, w)]


@letter('S', tilt=-1.5, side='rr')
def _(p):
    return ess(p, p.x(BIG + 10), p.x(SMALL + 45), -10, 760, WAIST + 30, p.w, p.h)  # nudged up and out, or it slides off to the right


@letter('S.alt', side='rr')
def _(p):
    """The show-off: a bigger S that curls in at the top and sweeps back under itself. Stylistic set 3."""
    x = lambda v: v * (0.72, 1, 1.35)[p.wide + 1]
    k = (0.8, 1, 1.2)[p.wide + 1]
    w = min(p.w * 0.95, 152) if p.heavy else p.w
    path = [
        (445, 710, -88, 0, 60), (570, 600, 0, 75, 80), (705, 745, 90, 85, 120), (430, 945, 180, 170, 180), (110, 660, 270, 150, 160),
        (405, 385, -26, 170, 170), (755, 55, 270, 180, 190), (370, -225, 180, 210, 250), (-95, 15, 85, 150, 110), (100, 150, -8, 105, 0),
    ]
    return [ribbon([(x(a), b, c, d * k, e * k) for a, b, c, d, e in path], w)]


@letter('T', tilt=0.7, side='dd')
def _(p):
    wide = p.x(425)
    return [bar(p, 0, wide, CAP - p.h, tilt=-0.8), stem(p, (wide - p.w) / 2, y1=CAP - p.h * 0.3, lean=0.5)]


def cup(p, wide, y1, y0, ry, w=None):
    """U."""
    w = w or p.w
    cy = y0 + ry
    grow = w * p.taper * (y1 - cy) / CAP
    return (
        corners((wide + grow * 0.6, y1), (wide - w - grow * 0.4, y1))
        + arc(wide / 2, cy, wide / 2 - w, ry - p.h, 360, 180)
        + corners((w + grow * 0.4, y1), (-grow * 0.6, y1))
        + arc(wide / 2, cy, wide / 2, ry, 180, 360)
    )


@letter('U')
def _(p):
    wide = p.x(435)
    return [cup(p, wide, CAP, -10, min(230, wide * 0.6))]


def vee(p, wide, top, x=0, share=0.87):
    w = p.diagonal(wide * 0.36, top, share)
    big, foot = w * (1 + p.taper), w * 1.24
    at = (wide - foot) / 2
    return [slant(x + at, 0, x, top, w, big), slant(x + wide - at - w, 0, x + wide - big, top, w, big)]


@letter('V', side='dd')
def _(p):
    return vee(p, p.x(490), CAP)


@letter('W', side='dd')
def _(p):
    half = p.room(445, 2.75)
    step = half - p.diagonal(half * 0.36, CAP) * 0.66
    return vee(p, half, CAP) + vee(p, half, CAP, x=step)


def ex(p, wide, top):
    inset = p.x(14)
    w = p.diagonal(wide - inset - p.w, top, 0.9)
    big = w * (1 + p.taper * 0.4)
    return [slant(0, 0, wide - inset - big, top, w, big), slant(wide - w, 0, inset, top, w, big)]


@letter('X', side='dd')
def _(p):
    return ex(p, p.x(500), CAP)


@letter('Y', side='dd')
def _(p):
    wide, y = p.x(500), 300
    foot = (wide - p.w) / 2
    w = p.diagonal(foot, CAP - y, 0.86)
    big = w * (1 + p.taper * 0.4)
    # The arms' inner edges meet at the crook, their outer edges at the top of the stem.
    crook = y + (CAP - y) * min((w - p.w / 2) / (w - p.w / 2 + wide / 2 - big), 0.75)
    grow = p.w * p.extra(0) / 2
    return [
        corners((foot - grow, 0), (foot + p.w + grow, 0))
        + [('s', foot + p.w, y), ('c', wide, CAP), ('c', wide - big, CAP), ('s', wide / 2, crook)]
        + [('c', big, CAP), ('c', 0, CAP), ('s', foot, y)]
    ]


def zed(p, wide, top):
    """Z in one piece: the diagonal runs from corner to corner, so the strokes meet in points."""
    d = p.w  # where the diagonal meets the bottom bar
    for _ in range(30):
        g = (wide - d) / (top - p.h)
        d = p.diagonal(g, 1, 0.95) + p.h * g
    cut = p.wonk * 0.1 * p.h
    return [
        corners((0, 0), (wide, 0), (wide + cut, p.h)) + [('s', d, p.h)] + corners((wide, top), (cut, top), (0, top - p.h))
        + [('s', wide - d, top - p.h)]
    ]


@letter('Z', side='dd')
def _(p):
    return zed(p, p.x(430), CAP)


# ---- Lowercase. Bowls with stems, single-storey a and g, square dots like the logo's exclamation mark. ----
BOWL = 440


def to_bowl(p, shape, *which):
    for i in which:
        shape = settle(p, shape, i, p.x(BOWL) / 2, XH / 2, p.x(BOWL) / 2, XH / 2 + 5)
    return shape


def bowl(p, x0=0, wide=None):
    return ring(p, x0, x0 + (wide or p.x(BOWL)), -5, XH + 5)


@letter('a')
def _(p):
    p, wide = p.small(), p.x(BOWL)
    return [*bowl(p), sharp(to_bowl(p, stem(p, wide - p.w, 0, XH, lean=0.8), 3), 0)]


@letter('b', side='sr')
def _(p):
    p = p.small()
    return [sharp(stem(p, 0, lean=0.3), 1), *bowl(p)]


@letter('c', tilt=-1, side='rd')
def _(p):
    p = p.small()
    return [cee(p, p.x(420), -5, XH + 5)]


@letter('d', side='rs')
def _(p):
    p, wide = p.small(), p.x(BOWL)
    return [*bowl(p), sharp(stem(p, wide - p.w, lean=0.8), 0)]


@letter('e', side='rr')
def _(p):
    p, wide = p.small(), p.x(BOWL)
    h = p.h * 0.86
    cy = XH / 2
    y = cy - h * 0.62
    return [band(wide / 2, cy, wide / 2, cy + 8, p.w, p.h, 0, 312), bar(p, p.w * 0.6, wide, y, h=h, tilt=-1.6 * (wide > 300), end=0)]


@letter('f', side='dd')
def _(p):
    p = p.small()
    x = p.x(62)
    reach = max(p.x(330), p.w * 2.5)
    f = turned([hook(p, reach, CAP + 10, 0, reach, end=232)], reach, CAP + 10)
    # Turned over, the stem would get wider downwards, so draw it with a taper the other way round.
    f = [[(k, a + x - (0 if y > 400 else 0), y) for k, a, y in c] for c in f]
    return [*f, bar(p, 0, x + p.w + p.x(92), XH - p.h, tilt=0.6)]


@letter('g')
def _(p):
    p, wide = p.small(), p.x(BOWL)
    return [*bowl(p), hook(p, wide, XH, DESC - 8, wide * 0.98, end=214)]


def to_arch(p, shape, x1):
    ry = min(x1 / 2 * 1.05, 235)
    return settle(p, shape, 2, x1 / 2, XH + 5 - ry, x1 / 2, ry)


def arch(p, x0, x1, w=None):
    """The right half of an n, starting inside the stem before it."""
    w = w or p.w
    cx, rx = (x0 + x1) / 2, (x1 - x0) / 2
    ry = min(rx * 1.05, 235)
    cy = XH + 5 - ry
    return (
        corners((x1 - w, 0), (x1, 0))
        + arc(cx, cy, rx, ry, 0, 180)
        + arc(cx, cy, rx - w, ry - p.h, 180, 0)
    )


@letter('h')
def _(p):
    p = p.small()
    return [stem(p, 0, lean=0.4), arch(p, 0, p.x(420))]


def dot(p, x, y, lean=0.8):
    return stem(p, x, y, y + max(p.h * 1.05, p.w * 0.9), lean)


@letter('i')
def _(p):
    p = p.small()
    return [stem(p, 0, 0, XH, lean=0.7), dot(p, 0, XH + 30 + p.h * 0.45)]


@letter('j', side='ds')
def _(p):
    p = p.small()
    reach = max(p.x(300), p.w * 2.5)
    return [hook(p, reach * 0.8, XH, DESC - 8, reach, end=232), dot(p, reach * 0.8 - p.w, XH + 30 + p.h * 0.45)]


@letter('k', side='sd')
def _(p):
    p = p.small()
    return [stem(p, 0, lean=0.4), *kay(p, XH, p.x(410), p.x(415), 188)]


@letter('l')
def _(p):
    return [stem(p.small(), 0, lean=0.6)]


@letter('m')
def _(p):
    p = p.small()
    w, x = p.w, p.room(390, 2.55)
    return [to_arch(p, stem(p, 0, 0, XH, lean=0.3, w=w), x), arch(p, 0, x, w), arch(p, x - w, 2 * x - w, w)]


@letter('n')
def _(p):
    p = p.small()
    return [to_arch(p, stem(p, 0, 0, XH, lean=0.3), p.x(420)), arch(p, 0, p.x(420))]


@letter('o', side='rr')
def _(p):
    return bowl(p.small())


@letter('p', side='sr')
def _(p):
    p = p.small()
    return [to_bowl(p, stem(p, 0, DESC, XH, lean=0.3), 2), *bowl(p)]


@letter('q', side='rs')
def _(p):
    p, wide = p.small(), p.x(BOWL)
    return [*bowl(p), to_bowl(p, stem(p, wide - p.w, DESC, XH, lean=0.8), 3)]


@letter('r', side='sd')
def _(p):
    p = p.small()
    wide = p.x(430)
    ry = min(wide * 0.53, 235)
    return [to_arch(p, stem(p, 0, 0, XH, lean=0.4), wide), band(wide / 2, XH + 5 - ry, wide / 2, ry, p.w, p.h, 58, 180)]


@letter('s', tilt=-1.5, side='rr')
def _(p):
    p = p.small()
    return ess(p, p.x(380), p.x(372), -6, XH + 6, XH * 0.45, p.w * 0.97, p.h * 0.92)


@letter('t', side='dd')
def _(p):
    p = p.small()
    x = p.x(75)
    return [stem(p, x, 0, 690, lean=0.6), bar(p, 0, 2 * x + p.w, XH - p.h, tilt=0.6)]


@letter('u')
def _(p):
    p, wide = p.small(), p.x(420)
    return [*turned([arch(p, 0, wide)], wide, XH), sharp(stem(p, wide - p.w, 0, XH, lean=0.8), 0)]


@letter('v', side='dd')
def _(p):
    p = p.small()
    return vee(p, p.x(410), XH)


@letter('w', side='dd')
def _(p):
    p = p.small()
    half = p.room(385, 2.6)
    return vee(p, half, XH) + vee(p, half, XH, x=half - p.diagonal(half * 0.36, XH) * 0.66)


@letter('x', side='dd')
def _(p):
    p = p.small()
    return ex(p, p.x(415), XH)


@letter('y', side='dd')
def _(p):
    p, wide = p.small(), p.x(410)
    w = p.diagonal(wide * 0.36, XH)
    big = w * (1 + p.taper)
    at = (wide - w) / 2
    slope = (wide - big - at) / XH
    # The right arm carries on down past the baseline. The left one stops where it runs into it.
    return [slant(at + DESC * slope, DESC, wide - big, XH, w, big), slant(at + w * 0.12, 0, 0, XH, w * 0.92, big)]


@letter('z', side='dd')
def _(p):
    p = p.small()
    return zed(p, p.x(360), XH)


# ---- Figures ----
@letter('zero', '0', side='rr')
def _(p):
    return ring(p, 0, p.x(470), -10, 760)


@letter('one', '1', tilt=0.7, side='ds')
def _(p):
    x = p.x(120)
    return [sharp(stem(p, x, lean=0.8), 3), sharp(slant(0, 520, x, CAP, p.w * 1.02, p.w * 0.85), 2)]


def two(p, wide):
    """A bowl that sweeps down into a point at the bottom left."""
    ry = 225
    cy = 760 - ry
    g = (wide - p.w) / cy
    d = p.diagonal(g, 1, 0.95) + p.h * g
    inside = ((wide - p.w, cy), (wide - p.w, (0.7 if p.heavy else 0.58) * cy), (0.42 * (wide - p.w), 0.42 * cy), (0, 0))
    out = arc(wide / 2, cy, wide / 2, ry, 158, 0)
    out += curve(*even(inside, (wide, cy), (d, p.h), p.w, p.w * 0.95, slide=0.5 * p.w))
    out += corners((wide, p.h), (wide - p.wonk * 0.1 * p.h, 0), (0, 0))
    out += curve(*inside[::-1])
    out += arc(wide / 2, cy, wide / 2 - p.w, ry - p.h, 0, 158)[1:]
    out[0], out[-1] = ('c', *out[0][1:]), ('c', *out[-1][1:])
    return [out]


@letter('two', '2', tilt=0.5, side='dd')
def _(p):
    return two(p, p.x(430))


@letter('three', '3', tilt=-0.5, side='dr')
def _(p):
    a, b = p.x(405), p.x(430)
    mid = 395
    r1, r2 = (760 - mid + p.h / 2) / 2, (mid + p.h / 2 + 10) / 2
    return [
        band(a / 2, 760 - r1, a / 2, r1, p.w, p.h, 152, -90),
        band(b / 2, r2 - 10, b / 2, r2, p.w, p.h, 90, -152),
        bar(p, min(p.w * 0.9, a * 0.36), a * 0.5 + p.w * 0.3, mid - p.h / 2, tilt=0, end=0),
    ]


@letter('four', '4', side='dd')
def _(p):
    wide, y = p.room(540, 3.4), 140
    x = wide * 0.86 - p.w
    low, right, high, left = stem(p, x, y, CAP)
    top = left[1] + p.w * 0.2
    g = top / (CAP - y)
    m = p.diagonal(g, 1, 0.85)
    inside = lambda v: left[1] + (low[1] - left[1]) * (CAP - v) / (CAP - y)  # the stem's left edge
    peak = y + p.h
    for _ in range(30):
        peak = y + (inside(peak) - m) / g
    return [
        [('c', 0, y), ('s', *right[1:]), high, ('c', top, CAP)],
        [('s', inside(y + p.h), y + p.h), ('s', m + p.h * g, y + p.h), ('s', inside(peak), peak)],
        sharp(stem(p, x, 0, y + p.h), 2, 3),
        sharp(bar(p, x + p.w * 0.5, wide, y, tilt=0), 0, 3),
    ]


@letter('five', '5', tilt=-0.5, side='sr')
def _(p):
    """One stroke all the way: along the top, down the stem and round the bowl."""
    wide, r, cy = p.x(430), 250, 240
    x, w, cx, top = wide * 0.07, p.w * 0.94, wide / 2, cy + r
    end, cut = wide * 0.92, p.wonk * 0.07 * p.h
    under = top - p.h  # the top of the bowl's inside
    drop = 60  # how far the bowl's stroke falls away from its top to the stem
    foot = stem(p, x, under - drop, CAP, lean=0.7, w=w)
    reach = max(cx - x - w, 0) / (cx - x)
    join = top - drop * reach**1.5
    corner = stem(p, x, join, CAP, lean=0.7, w=w)[1]
    corner = ('c', min(corner[1], cx - 12), corner[2])  # in condensed black the stem is as wide as half the bowl
    inside = stem(p, x, CAP - p.h, CAP, lean=0.7, w=w)[1]
    inside = ('s', max(inside[1], corner[1]), inside[2])
    (_, a, b), (_, c, d) = foot[0], corner
    out = [foot[3], foot[0]]
    out += curve((a, b), (a + 0.35 * (cx - a), b + 0.7 * drop), (cx - 0.45 * (cx - a), under), (cx, under))
    out += arc(cx, cy, cx - p.w, r - p.h, 90, -152)[1:] + arc(cx, cy, cx, r, -152, 90)
    out += curve((cx, top), (cx - 0.45 * (cx - c), top), (c + 0.35 * (cx - c), d + 0.7 * (top - d)), (c, d))
    out += [('s', *inside[1:])] + corners((end - cut, CAP - p.h), (end + cut, CAP))
    ends = [k for k, (a, b) in enumerate(zip(out, out[1:])) if a[0] == b[0] == 's']
    for k in (ends[0], ends[0] + 1):
        out[k] = ('c', *out[k][1:])
    return [out]


@letter('six', '6', side='rr')
def _(p):
    """The stem sweeps into the side of the bowl and keeps its width all the way down."""
    wide, r = p.x(450), 245
    cy, rise = r - 10, CAP - r + 10
    right = wide * 0.84
    m = p.w
    for _ in range(9):
        m = p.diagonal(0.55 * (right - m), 0.38 * rise, 0.92)
    left = right - m
    outside = ((0, cy), (0, cy + 0.42 * rise), (0.45 * left, cy + 0.62 * rise), (left, CAP))
    out = corners((right, CAP), (left, CAP)) + curve(*outside[::-1]) + [('s', p.w, cy)]
    out += curve(*even(outside, (p.w, cy), (right, CAP), p.w, p.w * 0.94))[:-1]
    return [*ring(p, 0, wide, -10, 2 * r - 10), out]


@letter('seven', '7', side='dd')
def _(p):
    wide = p.x(430)
    foot = wide * 0.16
    m = p.w
    for _ in range(20):
        g = (wide - foot - m) / CAP
        m = p.diagonal(g, 1, 0.98)
    cut = p.wonk * 0.1 * p.h
    return [
        corners((foot, 0), (foot + m, 0), (wide, CAP), (cut, CAP), (0, CAP - p.h))
        + [('s', foot + (CAP - p.h) * g, CAP - p.h)]
    ]


@letter('eight', '8', side='rr')
def _(p):
    a, b = p.x(410), p.x(450)
    mid = 400
    q = Pen(p.heavy, p.wide, p.wonk, p.flare)
    q.h = p.h * 0.92
    return [*ring(q, (b - a) / 2, (b + a) / 2, mid - q.h / 2, 760), *ring(q, 0, b, -10, mid + q.h / 2)]


@letter('nine', '9', side='rr')
def _(p):
    wide = p.x(450)
    q = Pen(p.heavy, p.wide, 0, 0)
    return turned(LETTERS['six'][0](q), wide, CAP)


# ---- Marks ----
def point(p, x=0, y=0, k=1.0):
    """The logo's square dot."""
    s = max(p.w * k, 14 * k)
    return corners((x, y), (x + s, y), (x + s * (1 + p.taper * 0.3), y + s * 0.95), (x - s * p.taper * 0.1, y + s * 0.95))


def tail(p, y=0):
    s = max(p.w, 14)
    return corners((s * 0.1, y - s * 0.75), (s * 0.62, y - s * 0.75), (s * 1.05, y + s * 0.95), (0, y + s * 0.95))


@letter('period', '.')
def _(p):
    return [point(p)]


@letter('comma', ',')
def _(p):
    return [tail(p)]


@letter('colon', ':')
def _(p):
    return [point(p, k=0.94), point(p, 0, 330, 0.94)]


@letter('semicolon', ';')
def _(p):
    return [tail(p), point(p, 0, 330, 0.94)]


@letter('exclam', '!', tilt=1.2)
def _(p):
    s = max(p.w, 14)
    return [stem(p, 0, s * 0.95 + 28, lean=0.9, w=p.w), point(p)]


@letter('question', '?', side='dr')
def _(p):
    """A bowl that sweeps round into an upright foot, in one stroke."""
    wide, r = p.x(410), 205
    s = max(p.w, 14)
    cy, foot = 760 - r, s * 0.95 + 28
    left, right = wide / 2 - p.w / 2, wide / 2 + p.w / 2
    join = foot + (cy - foot) * 0.25  # where the foot starts to turn
    drop = cy - join
    out = arc(wide / 2, cy, wide / 2, r, 155, 0)
    out += curve((wide, cy), (wide, cy - 0.6 * drop), (right, join + 0.4 * drop), (right, join))
    out += corners((right, foot), (left, foot)) + [('s', left, join)]
    out += curve((left, join), (left, join + (0.6 if p.heavy else 0.4) * drop), (wide - p.w, cy - (0.35 if p.heavy else 0.6) * drop), (wide - p.w, cy))
    out += arc(wide / 2, cy, wide / 2 - p.w, r - p.h, 0, 155)[1:]
    out[0], out[-1] = ('c', *out[0][1:]), ('c', *out[-1][1:])
    return [out, point(p, wide / 2 - s * 0.5)]


def tick(p, x):
    w = max(p.w * 0.72, 8)
    return slant(x + w * 0.18, 470, x, CAP, w * 0.64, w)


@letter('quotesingle', "'")
def _(p):
    return [tick(p, 0)]


@letter('quotedbl', '"')
def _(p):
    return [tick(p, 0), tick(p, max(p.w * 0.72, 8) + 26 + p.x(20))]


def curl(p, x, up=1):
    """A curly quote: the comma, higher up."""
    s = max(p.w * 0.8, 10)
    t = corners((x + s * 0.1, 490), (x + s * 0.62, 490), (x + s * 1.05, CAP), (x, CAP))
    return t if up > 0 else [(k, 2 * x + s * 1.05 - a, CAP + 490 - b) for k, a, b in t]


for name, code, up, two_ in (('quoteright', '’', 1, 0), ('quoteleft', '‘', -1, 0), ('quotedblright', '”', 1, 1), ('quotedblleft', '“', -1, 1)):

    @letter(name, code)
    def _(p, up=up, two_=two_):
        gap = max(p.w * 0.8, 10) + 24 + p.x(18)
        return [curl(p, 0, up)] + ([curl(p, gap, up)] if two_ else [])


for name, code, long in (('hyphen', '-', 230), ('endash', '–', 380), ('emdash', '—', 640)):

    @letter(name, code, side='dd')
    def _(p, long=long):
        return [bar(p, 0, p.x(long), 300 - p.h / 2, tilt=0.5)]


@letter('underscore', '_')
def _(p):
    return [bar(p, 0, p.x(500), -110 - p.h / 2, tilt=0, end=0)]


SWOOSH = range(3, 15)  # how many underscores in a row make one, and about how many letters it runs under
for long in SWOOSH:

    @letter(f'swoosh{long}', side='zz')
    def _(p, long=long):
        """The stroke under the logo, drawn back under the word before it. Straight, until Flare bends it into the logo's arch."""
        wide, h = p.x(405 * long), p.h * 1.28
        top, bend = -100, 0.105 * wide
        end = top - bend * max(p.flare, 0)
        crown = top + bend * (p.flare if p.flare > 0 else 2 * p.flare)
        cut = h * (0.24 + 0.4 * p.flare)  # its ends are cut at an angle, and the left one has a notch
        return [
            [('c', cut, end - h), ('o', wide / 2, crown - h), ('c', wide - cut, end - h), ('c', wide, end), ('o', wide / 2, crown)]
            + corners((0, end), (cut * 0.3, end - h * 0.42), (cut * 0.3 + h * 0.1, end - h * 0.46))
        ]


@letter('plus', '+', side='dd')
def _(p):
    s = p.x(410)
    h = p.h * 0.86
    return [bar(p, 0, s, 330 - h / 2, h=h, tilt=0.4), stem(p, s / 2 - p.w * 0.43, 330 - 205, 330 + 205, w=p.w * 0.86)]


@letter('equal', '=', side='dd')
def _(p):
    s, h = p.x(400), p.h * 0.8
    gap = 45 + (1 - p.heavy) * 50
    return [bar(p, 0, s, 330 + gap / 2, h=h, tilt=0.4), bar(p, 0, s, 330 - gap / 2 - h, h=h, tilt=0.4)]


@letter('slash', '/', side='dd')
def _(p):
    return [slant(0, -90, p.x(330) - p.w * 0.95 + 40, 810, p.w * 0.95)]


@letter('backslash', '\\', side='dd')
def _(p):
    return [slant(p.x(330) - p.w * 0.95 + 40, -90, 0, 810, p.w * 0.95)]


@letter('parenleft', '(', side='rd')
def _(p):
    # Part of a tall ring.
    rx = p.x(330)
    return [band(rx, 340, rx, 560, p.w, p.w * 0.7, 130, 230)]


@letter('parenright', ')', side='dr')
def _(p):
    rx = p.x(330)
    return [band(0, 340, rx, 560, p.w, p.w * 0.7, 50, -50)]


@letter('bracketleft', '[', side='sd')
def _(p):
    e = p.x(230) + p.w * 0.1
    q = Pen(p.heavy, p.wide, 0, 0)
    return [stem(q, 0, -110, 790, w=p.w * 0.9), bar(q, 0, e, 790 - p.h * 0.85, h=p.h * 0.85), bar(q, 0, e, -110, h=p.h * 0.85)]


@letter('bracketright', ']', side='ds')
def _(p):
    e = p.x(230) + p.w * 0.1
    return [[(k, e - x, y) for k, x, y in c][::-1] for c in LETTERS['bracketleft'][0](p)]


@letter('asterisk', '*', side='dd')
def _(p):
    out = []
    w, r = max(p.w * 0.6, 8), 165
    for a in (90, 30, 150):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(-r, -w / 2), (r, -w / 2), (r, w / 2), (-r, w / 2)]
        out.append(corners(*[(r + x * c - y * s, 590 + x * s + y * c) for x, y in pts]))
    return out


@letter('numbersign', '#', side='dd')
def _(p):
    wide = p.x(560)
    w, h = p.w * 0.72, p.h * 0.66
    lean = 45
    a, b = wide * 0.36, wide * 0.72
    return [
        slant(a - w / 2 - lean, 0, a - w / 2 + lean, CAP, w),
        slant(b - w / 2 - lean, 0, b - w / 2 + lean, CAP, w),
        bar(p, 0, wide, 480 - h / 2, h=h, tilt=0.2),
        bar(p, 0, wide, 240 - h / 2, h=h, tilt=0.2),
    ]


@letter('dollar', '$', side='rr')
def _(p):
    wide = p.x(460)
    w = p.w * 0.6
    return [*ess(p, wide, wide * 0.95, 0, 750, WAIST + 30, p.w * 0.95, p.h * 0.95), stem(p, wide / 2 - w / 2, 650, 840, w=w), stem(p, wide / 2 - w / 2, -90, 100, w=w)]


@letter('percent', '%', side='rr')
def _(p):
    r = p.x(290)
    w, h = p.w * 0.66, p.h * 0.62
    wide = 2 * r + p.x(150)
    s = p.w * 0.74
    return [*ring(p, 0, r, 400, 760, w, h), *ring(p, wide - r, wide, -10, 350, w, h), slant(wide * 0.22, 0, wide * 0.78 - s, CAP, s)]


@letter('ampersand', '&', side='rd')
def _(p):
    # The old shopkeeper's one: a backwards 3 with a stroke through it.
    a, b = p.x(400), p.x(450)
    mid = 395
    r1, r2 = (760 - mid + p.h / 2) / 2, (mid + p.h / 2 + 10) / 2
    x = b * 0.5
    w = p.w
    return [
        band(b / 2, 760 - r1, a / 2, r1, p.w, p.h, 40, 270),
        band(b / 2, r2 - 10, b / 2, r2, p.w, p.h, 90, 360),
        sharp(bar(p, x - p.w * 0.3, b + p.x(60), mid - p.h / 2, tilt=0, end=0), 0, 3),
        slant(b - w, r2 - 40, b - w, mid + p.h / 2 + 60, w),
    ]


def swirl(p, wide, r):
    """An a whose stem curls under and carries on round it, all one stroke. `r` is how wide the a is."""
    w, h = p.w, p.h
    if p.heavy:
        w, h = w * 0.92, h * 0.86
    x0 = (wide - r) / 2 - 0.012 * wide
    left, foot = x0 + r - w, 120
    deep = max(160, h + 45)
    mid, rx = (left + wide) / 2, (wide - left) / 2
    around = arc(wide / 2, 330, wide / 2, 440, 308, 0) + arc(mid, foot + deep, rx, deep, 0, -180)
    around += corners((left, 545), (left + w, 545))
    around += arc(mid, foot + deep, rx - w, deep - h, -180, 0) + arc(wide / 2, 330, wide / 2 - w, 440 - h, 0, 308)
    around[0], around[-1] = ('c', *around[0][1:]), ('c', *around[-1][1:])
    return [around, *ring(p, x0, x0 + r, 115, 545, w, h)]


@letter('at', '@', side='rr')
def _(p):
    return swirl(p, p.room(810, 5.3), p.room(370, 2.5))


@letter('at.alt', side='rr')
def _(p):
    """On a perfect circle, like O.alt."""
    q = Pen(p.heavy, p.wide, 0, 0)
    q.w = q.h = min(p.w, 158)  # any fatter and the a runs into the ring
    return swirl(q, 880, 400)


@letter('bullet', '•')
def _(p):
    s = max(p.w * 1.1, 60)
    return [corners((0, 345 - s / 2), (s, 345 - s / 2), (s, 345 + s / 2), (0, 345 + s / 2))]


@letter('wink', '\U0001f609', side='rr')
def _(p):
    """The face from the logo, always at its own weight: solid in black, and hollowing out into an outline towards thin. Also what !D turns into: on its side, that is the face."""
    k, mid, base = 770 / 119, 59.5 * 770 / 119, -10
    dot, r, thin = 10.7 * k, 29.4 * k, 8
    line = dot if p.heavy else p.w
    face = Pen(p.heavy, p.wide, 0, 0)
    at = lambda x, y: ((x - 85) * k, base + (119 - y) * k)
    ex, ey = at(115.6, 48.1)
    x0, y0 = at(132.2, 56.6)
    x1, y1 = at(176.8, 39.6)
    mx, my = at(141.2, 69.4)

    def inside(shape, x, y):
        """The hollow that turns a solid into an outline. In black it has shrunk to nothing."""
        n = 0.002 if p.heavy else 1
        return [(kind, x + (a - x) * n, y + (b - y) * n) for kind, a, b in shape]

    slope = math.degrees(math.asin(thin / (r - thin)))
    # The bar's hollow closes to a line instead, so its walls stay even. The line sits on a whole unit, or rounding leaves a sliver.
    t = (y1 - y0) / 2 if p.heavy else thin
    low, high = (round((y0 + y1) / 2) - 1e-3, round((y0 + y1) / 2) + 1e-3) if p.heavy else (y0 + t, y1 - t)
    bar_in = [('s', x0 + t, low), ('s', x0 + t, high), ('s', x1 - t, high), ('s', x1 - t, low)]
    # So does the mouth's, halfway down and a bit under half as wide. Closing to a point would leave its corners fat in between.
    shut = round(my - r / 2)
    mouth_in = [(kind, mx + (a - mx) * 0.47, shut + (b - shut) * 1e-5) if p.heavy else (kind, a, b)
                for kind, a, b in arc(mx, my, r - thin, r - thin, 360 - slope, 180 + slope)]
    return [
        *ring(face, 0, 2 * mid, base, base + 2 * mid, line, line),
        arc(ex, ey, dot, dot, 0, 360)[:-1],
        inside(arc(ex, ey, dot - thin, dot - thin, 360, 0)[:-1], ex, ey),
        corners((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
        bar_in,
        arc(mx, my, r, r, 180, 360, 'c'),
        mouth_in,
    ]
