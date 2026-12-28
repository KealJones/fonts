"""Paints the background of the film card, the way cartoon backgrounds were done in the 1920s: soft
graphite and grey wash, light from the top left. python3 trolley.py -> trolley.webp

Everything is a mask with some shape to it; light() rounds it off and paper() adds the pencil grain.
"""
import math
from pathlib import Path

import cv2
import numpy as np

W, H, S = 900, 675, 2  # S: pixels per unit
w, h = W * S, H * S
rng = np.random.default_rng(27)
Y, X = np.mgrid[0:h, 0:w].astype(np.float32) / S
T = np.ones((h, w), np.float32)  # the painting, 0 black to 1 white


def blur(a, r):
    return cv2.GaussianBlur(a, (0, 0), r * S) if r > 0 else a


def noise(fx, fy, size=(h, w)):
    """Smooth noise, about 0 +- 1; fx and fy are the size of its blotches in units."""
    a = rng.normal(size=(max(2, int(size[0] / S / fy) + 2), max(2, int(size[1] / S / fx) + 2))).astype(np.float32)
    return cv2.resize(a, (size[1], size[0]), interpolation=cv2.INTER_CUBIC)


def cloudy(size, stretch=1):
    return sum(noise(size * stretch / 2 ** k, size / 2 ** k) / 1.7 ** k for k in range(4)) / 2


def poly(*pts):
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round(np.array(pts) * S * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def oval(x, y, rx, ry):
    return np.clip((1 - np.hypot((X - x) / rx, (Y - y) / ry)) * min(rx, ry) * S + .5, 0, 1)


def tube(pts, wide):
    """A line with thickness: its mask, and how far across it each pixel is, -1 to 1."""
    best, side = np.full((h, w), 1e9, np.float32), np.zeros((h, w), np.float32)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / n ** 2, 0, 1)
        far = np.hypot(X - ax - t * dx, Y - ay - t * dy)
        near = far < best
        best[near], side[near] = far[near], (((X - ax) * dy - (Y - ay) * dx) / n)[near]
    return np.clip((wide / 2 - best) * S + .5, 0, 1), np.clip(side / (wide / 2), -1, 1)


def lay(mask, tone):
    global T
    T = T * (1 - mask) + np.clip(tone, 0, 1) * mask


def dim(mask, much):
    """Rub some graphite over what is there."""
    global T
    T = T * (1 - mask * much)


def light(mask, r, soft=1.5):
    """Round the edges of a flat shape and light it from the top left: about -1 to 1."""
    far = cv2.distanceTransform((mask > .5).astype(np.uint8), cv2.DIST_L2, 5) / S
    rise = blur(np.sqrt(np.clip(1 - (1 - np.minimum(far / r, 1)) ** 2, 0, 1)).astype(np.float32) * r, soft)
    gx, gy = cv2.Sobel(rise, cv2.CV_32F, 1, 0, scale=S / 8), cv2.Sobel(rise, cv2.CV_32F, 0, 1, scale=S / 8)
    return (.6 * gx + .8 * gy) / np.sqrt(1 + gx * gx + gy * gy)


def draw(pts, dark=.55, wide=1.1, wob=.5):
    """A hand-held pencil line, heavier in some places than others."""
    pts = np.array(pts, float)
    long = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    n = max(2, int(long[-1] / 5))
    at = np.linspace(0, long[-1], n)
    slow = lambda: np.interp(np.arange(n), np.linspace(0, n - 1, max(2, n // 7) + 1), rng.normal(size=max(2, n // 7) + 1))
    x, y = np.interp(at, long, pts[:, 0]) + wob * slow(), np.interp(at, long, pts[:, 1]) + wob * slow()
    m, heavy = np.zeros((h, w), np.uint8), np.clip(.75 + .25 * slow(), .3, 1)
    for k in range(n - 1):
        cv2.line(m, (int(x[k] * S * 16), int(y[k] * S * 16)), (int(x[k + 1] * S * 16), int(y[k + 1] * S * 16)), int(255 * heavy[k]), max(1, round(wide * S * (.7 + .3 * heavy[k]))), cv2.LINE_AA, 4)
    dim(blur(m.astype(np.float32) / 255, .35), dark)


def leaves(x, y, bw, bh, tone, clump, n, dark=.3):
    """A tree: clumps of leaves laid from the back to the front, each lit on top and casting a little shade."""
    global T
    a, d = rng.uniform(0, 2 * math.pi, n), np.sqrt(rng.uniform(0, 1, n))
    px, py = x + bw / 2 * d * np.cos(a), y + bh / 2 * d * np.sin(a)
    for k in np.argsort(py - .35 * px + rng.normal(0, bh * .08, n)):
        r = clump * rng.uniform(.6, 1.25)
        x0, x1 = int(max(0, (px[k] - 2.2 * r) * S)), int(min(w, (px[k] + 2.2 * r) * S))
        y0, y1 = int(max(0, (py[k] - 2.2 * r) * S)), int(min(h, (py[k] + 2.4 * r) * S))
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        gx, gy = (X[y0:y1, x0:x1] - px[k]) / r, (Y[y0:y1, x0:x1] - py[k]) / (r * .82)
        turn, off = np.arctan2(gy, gx), rng.uniform(0, 6.28, 3)
        edge = 1 + .13 * np.abs(np.sin(turn * 3.5 + off[0])) + .07 * np.sin(turn * 9 + off[1]) - .08
        far = np.hypot(gx, gy) / edge
        shade = np.clip(1.55 - np.hypot(gx - .22, gy - .42) / 1.05, 0, 1) ** 1.5
        bit = T[y0:y1, x0:x1]
        bit *= 1 - dark * shade
        m = np.clip((1 - far) * r * S * .55 + .5, 0, 1)
        sun = np.clip(-(.6 * gx + .8 * gy) * .8 + .15, -1, 1)
        inside = ((px[k] - x) / bw * .6 + (py[k] - y) / bh * .9)  # the whole tree is round too
        leaf = tone + .13 * sun - .24 * inside + .035 * np.sin(gx * 9 + 3 * np.sin(gy * 5 + off[2])) * np.sin(gy * 10 + off[0]) - .10 * np.clip(far - .72, 0, 1) / .28 * (sun < 0)
        bit[:] = bit * (1 - m) + np.clip(leaf, .05, 1) * m


def hill(pts, tone, dark, soft=9, rough=.05):
    """Rolling ground under a line of points; returns the height of its top at any x."""
    xs, ys = zip(*pts)
    def top(x):
        k = max(0, min(len(xs) - 2, sum(v <= x for v in xs) - 1))
        t = min(1, max(0, (x - xs[k]) / (xs[k + 1] - xs[k])))
        return ys[k] + (ys[k + 1] - ys[k]) * (1 - math.cos(math.pi * t)) / 2
    line = np.array([top(x / S) for x in range(w)], np.float32)
    deep = Y - line
    m = np.clip(deep * S + .5, 0, 1)
    slope = blur(np.gradient(line)[None].repeat(3, 0) * 1.0, 6)[1]
    lit = np.clip(-slope * 1.2, -1, 1)[None] * np.exp(-np.clip(deep, 0, None) / 40)
    ground = tone + .13 * lit - dark * np.clip(deep / 70, 0, 1) - .10 * np.exp(-np.clip(deep, 0, None) / soft * 2.2) + rough * cloudy(26, 3)
    lay(m, ground)
    dim(np.exp(-(deep / .9) ** 2), .32)
    return top


def tufts(top, x0, x1, n, deep, dark=.3):
    for _ in range(n):
        x = rng.uniform(x0, x1)
        y = top(x) + rng.uniform(2, deep)
        for k in range(rng.integers(3, 6)):
            draw([(x + k * 1.6, y), (x + k * 1.6 + rng.uniform(-2, 2.5), y - rng.uniform(3, 6))], dark, .6, 0)


def grain(along, across, stretch=16, fine=1.3):
    """Wood grain in any direction, from two maps of where each pixel is along and across the plank (units)."""
    size = 1024
    out = 0
    for f, a in ((fine * 5, .5), (fine * 2, .7), (fine, .55)):
        t = rng.normal(size=(size, size)).astype(np.float32)
        t = cv2.GaussianBlur(t, (0, 0), .8); t /= t.std()
        out = out + a * cv2.remap(t, np.float32((along / (f * stretch)) % (size - 1)), np.float32((across / f + .6 * np.sin(along / 23)) % (size - 1)), cv2.INTER_LINEAR)
    return out


def countryside():
    global T
    T[:] = .80 + .13 * np.clip(Y / 380, 0, 1) + .022 * cloudy(150, 3)
    for x, y, bw, bh in ((70, 300, 170, 52), (300, 322, 190, 44), (650, 312, 230, 60), (880, 268, 170, 60), (470, 345, 240, 30)):  # airbrushed clouds
        puff = np.zeros((h, w), np.float32)
        for _ in range(16):
            u = rng.uniform(-1, 1)
            r = bh * rng.uniform(.28, .5) * (1.15 - .6 * abs(u))
            puff = np.maximum(puff, np.clip((1 - np.hypot(X - x - u * bw / 2, (Y - y + r * .8 * (1 - u * u)) * 1.15) / r) * 3, 0, 1))
        puff = blur(puff, 2.2) * np.clip((y + bh * .22 - Y) / (bh * .3), 0, 1)
        lay(puff * .85, .97 - .17 * np.clip((Y - y + bh * .4) / (bh * .7), 0, 1) + .03 * cloudy(16))

    # mountains, the big one with a tunnel in it
    for pts, tone in (([(560, 480), (612, 378), (640, 356), (662, 362), (690, 334), (712, 330), (748, 372), (776, 366), (820, 404), (930, 420), (930, 480)], .79),
                      ([(120, 480), (150, 398), (182, 372), (196, 344), (214, 338), (232, 312), (252, 316), (262, 338), (286, 350), (302, 384), (340, 400), (390, 480)], .72)):
        m = poly(*pts)
        crag = cloudy(24, .55)
        lumps = blur(cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / S, 2) * .8 + 9 * crag
        gx, gy = cv2.Sobel(lumps, cv2.CV_32F, 1, 0, scale=S / 8), cv2.Sobel(lumps, cv2.CV_32F, 0, 1, scale=S / 8)
        lay(m, tone + .16 * np.tanh(blur(.8 * gx + .35 * gy, .8) * .9) + .10 * np.clip((Y - 380) / 60, 0, 1) - .02)
        dim(np.clip(blur(m, .7) - blur(m, 2.2), 0, 1) * m, .5)
        draw(pts[1:-1], .3, .9, .8)
    dim(poly((219, 414), (219, 396), (224, 387), (233, 384), (242, 387), (247, 396), (247, 414)), .8)
    draw([(216, 414), (216, 395), (222, 384), (233, 380), (244, 384), (250, 395), (250, 414)], .5, 1.6)

    far = hill([(0, 408), (120, 396), (250, 412), (420, 392), (560, 414), (720, 392), (900, 410)], .80, .16)
    for x in (*range(8, 210, 17), *range(262, 640, 21), *range(790, 900, 18)):
        x = x + rng.uniform(-6, 6)
        r = rng.uniform(9, 17)
        leaves(x, far(x) - r * .35, r * 1.7, r * 1.3, .66, r * .3, 26, .22)

    # a little depot and its water tank
    wall, roof = poly((664, 402), (664, 374), (716, 374), (716, 402)), poly((656, 376), (670, 354), (712, 354), (724, 376))
    dim(blur(poly((664, 402), (742, 402), (730, 408), (660, 407)), 2), .4)
    lay(wall, .74 + .05 * grain(Y, X, 10, 1) - .10 * np.clip((X - 664) / 52, 0, 1)); lay(roof, .48 + .05 * grain(Y, X, 6, 1.2) + .10 * np.clip((376 - Y) / 22, 0, 1))
    dim(blur(poly((664, 376), (716, 376), (716, 381), (664, 381)), .8), .4)
    for bx, by, bw, bh in ((671, 384, 9, 18), (689, 383, 8, 8), (703, 383, 8, 8)):
        lay(poly((bx, by), (bx + bw, by), (bx + bw, by + bh), (bx, by + bh)), .32 * np.ones_like(T))
    draw([(656, 376), (670, 354), (712, 354), (724, 376), (656, 376)], .55, .9, .3); draw([(664, 376), (664, 402), (716, 402), (716, 376)], .45, .8, .3)
    tank = poly((778, 338), (820, 338), (818, 372), (780, 372))
    for lx, ly in ((783, 780), (795, 794), (805, 806), (815, 819)):
        draw([(lx, 372), (ly, 408)], .7, 1.8, .2)
    draw([(782, 392), (816, 376)], .5, .8, .2); draw([(782, 376), (816, 392)], .5, .8, .2)
    lay(tank, .72 - .36 * np.clip((X - 786) / 32, 0, 1) ** 1.3 - .12 * np.clip((786 - X) / 8, 0, 1) + .04 * grain(Y, X, 10, 1))
    lay(poly((774, 339), (799, 322), (824, 339)), .60 - .22 * np.clip((X - 792) / 26, 0, 1))
    for y in (346, 364):
        draw([(778, y), (820, y)], .5, .9, .2)
    draw([(778, 339), (780, 372), (818, 372), (820, 339)], .5, .9, .3); draw([(774, 339), (799, 322), (824, 339), (774, 339)], .55, .9, .3)

    mid = hill([(0, 428), (110, 420), (240, 440), (380, 424), (520, 446), (690, 422), (900, 438)], .77, .20, 12)
    # the line winding out of the tunnel and along
    path = np.array([(233, 414), (246, 421), (290, 427), (350, 430), (420, 439), (500, 452), (600, 466), (700, 482)], float)
    t = np.linspace(0, 1, 90); k = np.linspace(0, 1, len(path))
    cx, cy = np.interp(t, k, path[:, 0]), np.interp(t, k, path[:, 1])
    cx, cy = (np.convolve(np.pad(v, 8, 'edge'), np.ones(17) / 17, 'valid') for v in (cx, cy))
    size = np.linspace(1.6, 9, 90)
    bed = poly(*zip(cx, cy - size), *zip(cx[::-1], (cy + size)[::-1]))
    lay(blur(bed, .8), .83 + .04 * cloudy(6))
    for j in range(0, 90, 2):
        draw([(cx[j] - size[j] * .5, cy[j] - size[j] * .75), (cx[j] + size[j] * .5, cy[j] + size[j] * .75)], .5, .5 + size[j] * .16, .1)
    for side in (-.5, .5):
        draw(list(zip(cx, cy + side * size)), .75, 1.1, .1)
    tufts(mid, 0, 900, 70, 26)
    for x, r in ((168, 24), (196, 16), (396, 15), (560, 22), (590, 15), (640, 13), (866, 24)):
        leaves(x, mid(x) - r * .2, r * 2, r * 1.5, .60, r * .3, 44, .28)
    # stones by the line
    for x, y, r in ((318, 446, 9), (333, 449, 6), (520, 470, 0), (612, 452, 8), (626, 455, 5)):
        if r:
            a = np.linspace(0, 2 * math.pi, 9)[:-1]
            m = poly(*zip(x + r * np.cos(a) * rng.uniform(.8, 1.15, 8), y + r * .7 * np.sin(a) * rng.uniform(.8, 1.1, 8)))
            dim(blur(oval(x + 2, y + r * .55, r * 1.2, r * .35), 1), .4); lay(m, .72 + .30 * light(m, r * .8, .8) + .05 * cloudy(4))

    # big trees at both edges
    for trunk, crowns in (([(24, 512), (32, 420), (24, 360), (34, 310)], ((16, 330, 170, 150, 230), (88, 372, 80, 66, 80), (-4, 400, 90, 80, 80))),
                          ([(874, 512), (868, 420), (876, 370), (868, 320)], ((882, 322, 150, 140, 210), (838, 372, 66, 58, 70), (900, 396, 80, 70, 70)))):
        for x, y, bw, bh, n in crowns[:1]:
            leaves(x, y, bw, bh, .50, 12, n // 2, .35)
        m, side = tube(trunk, 17)
        lay(m, .42 - .17 * side * (-1 if trunk[0][0] < 400 else 1) + .07 * grain(Y, X, 7, 1.6)); draw([(p[0] - 8, p[1]) for p in trunk], .5, 1); draw([(p[0] + 8, p[1]) for p in trunk], .6, 1.2)
        for x, y, bw, bh, n in crowns:
            leaves(x, y, bw, bh, .60, 10.5, n, .33)
    dim(np.clip((Y - 425) / 50, 0, 1), .16)
    # dusk: the sky is dark up where the title goes and still bright along the hills
    dusk = np.clip((Y - 190) / 175, 0, 1)
    T = np.clip(T * (.21 + .79 * dusk * dusk * (3 - 2 * dusk)) + .035 * cloudy(110, 3) * (1 - dusk), 0, 1)


def trolley():
    # floorboards running away from us
    vx, vy = 470, 210
    floor = poly((92, 586), (W, 580), (W, H), (0, H), (0, 668))
    away = np.maximum(Y - vy, 1)
    across, along = (X - vx) / away * 400, 60000 / away
    board, spot = np.floor(across / 62), (across / 62) % 1
    each = rng.normal(size=60)[(board.astype(int) % 60)]
    wood = .70 + .035 * each + .055 * grain(along + 90 * each, across, 14, 2.6)
    dim(blur(poly((92, 586), (112, 600), (0, 690), (0, 668)), 4), .4)
    lay(floor, wood + .06 * np.clip((Y - 580) / 90, 0, 1) - .03 * np.clip((X - 500) / 400, 0, 1))
    seam = np.minimum(spot, 1 - spot) * 62 * (Y - vy) / 400
    dim(floor * np.exp(-(seam / .9) ** 2), .62); dim(floor * np.exp(-(seam / 4) ** 2), .16)
    for x, y in ((214, 612), (330, 655), (566, 606), (650, 648), (742, 616), (838, 650), (150, 650)):  # knots and nails
        r = np.hypot((X - x) / 5.5, (Y - y) / 2.4)
        dim(np.exp(-r ** 2) * .5 + .3 * np.exp(-((r - 1.6) / .3) ** 2), .5)
    dim(floor * np.exp(-np.clip(Y - 584, 0, None) / 13), .42)

    draw([(92, 588), (0, 669)], .7, 1.6)

    # the side: tongue and groove under a round rail
    side = poly((120, 474), (W, 468), (W, 582), (112, 588))
    plank = (X + (Y - 470) * .02) / 29
    each = rng.normal(size=60)[(np.floor(plank).astype(int) % 60)]
    lay(side, .65 + .03 * each + .045 * grain(Y + 70 * each, X, 14, 2) - .10 * np.clip((Y - 500) / 80, 0, 1))
    spot = (plank % 1) * 29
    dim(side * np.exp(-((spot - 1) / .8) ** 2), .6); dim(side * np.exp(-(spot / 5)), .18)
    lay(side * np.exp(-((spot - 3.2) / .7) ** 2) * .35, np.ones_like(T) * .9)
    dim(side * np.exp(-np.clip(Y - 474, 0, None) / 12), .55)  # shade under the rail
    skirt = poly((112, 570), (W, 565), (W, 582), (112, 588))
    lay(skirt, .52 + .04 * grain(X, Y, 18, 1.6) + .12 * np.exp(-np.abs(Y - 570 + (X - 112) * .0065) / 2)); draw([(112, 570), (W, 565)], .6, 1.2); draw([(112, 588), (W, 582)], .75, 1.5)
    dim(blur(tube([(105, 477), (W, 471)], 14)[0], 3), .3)
    m, round_ = tube([(104, 465), (W + 20, 458)], 19)
    lay(m, .74 + .24 * np.sqrt(np.clip(1 - (round_ - .35) ** 2, 0, 1)) - .20 + .20 * round_ + .035 * grain(X, Y, 20, 1.7))
    draw([(104, 455.5), (W, 448.5)], .65, 1.3); draw([(104, 474.5), (W, 468)], .75, 1.6)

    # posts
    for x, wide, y1 in ((119, 19, 590), (751, 16, 462)):
        dim(blur(poly((x + 5, 0), (x + 5 + wide, 0), (x + 5 + wide, y1), (x + 5, y1)), 3) * (Y > 470), .3)
        m = poly((x - wide / 2, -4), (x + wide / 2, -4), (x + wide / 2, y1), (x - wide / 2, y1))
        u = (X - x) / (wide / 2)
        lay(m, .84 - .42 * np.clip(u + .35, 0, 1.4) ** 1.4 - .16 * np.clip(-u - .45, 0, 1) + .03 * grain(Y, X, 20, 1.7))
        for s in (-1, 1):
            draw([(x + s * wide / 2, 0), (x + s * wide / 2, y1)], .7, 1.4, .3)
        for y, tall in ((437, 9), (450, 6)):
            m = poly((x - wide / 2 - 4, y), (x + wide / 2 + 4, y), (x + wide / 2 + 4, y + tall), (x - wide / 2 - 4, y + tall))
            lay(m, .78 - .40 * np.clip(u + .3, 0, 1.4) ** 1.3 - .10 * (Y - y) / tall); draw([(x - wide / 2 - 4, y), (x + wide / 2 + 4, y), (x + wide / 2 + 4, y + tall), (x - wide / 2 - 4, y + tall), (x - wide / 2 - 4, y)], .65, 1.1, .2)

    # the front, and its lamp
    lay(poly((0, 492), (112, 486), (112, 600), (0, 668)), .50 + .10 * cloudy(9, 9) - .12 * np.clip((60 - X) / 60, 0, 1))
    beam = poly((40, 520), (-60, 470), (-60, 640), (40, 556)); lay(blur(beam, 5) * .55 * np.clip(X / 45, .25, 1), np.ones_like(T) * .97)
    dash = poly((112, 466), (94, 471), (78, 494), (71, 540), (77, 594), (112, 612))
    lay(dash, .44 + .30 * np.clip((X - 70) / 42, 0, 1) + .03 * grain(Y, X, 14, 1.7)); draw([(112, 466), (94, 471), (78, 494), (71, 540), (77, 594), (112, 612), (112, 466)], .75, 1.6, .3)
    cone = poly((82, 516), (55, 507), (55, 567), (82, 556)); lay(cone, .78 - .5 * np.abs((Y - 527) / 40)); draw([(82, 516), (55, 507), (55, 567), (82, 556)], .75, 1.5, .2)
    lens = oval(54, 537, 9, 30); lay(lens, .97 - .14 * np.hypot((X - 52) / 9, (Y - 530) / 30)); a = np.linspace(0, 2 * math.pi, 40); draw(list(zip(54 + 9 * np.cos(a), 537 + 30 * np.sin(a))), .8, 1.7, .1)

    # roof with a scalloped edge
    drop = 21 + 9 * np.sqrt(np.clip(1 - (((X + 10) % 30 - 15) / 15) ** 2, 0, 1))
    dim(np.clip((drop + 17 - Y) / 17, 0, 1), .30)
    m = np.clip((drop - Y) * S + .5, 0, 1)
    fold = np.cos((X + 10) / 30 * 2 * math.pi + math.pi)
    lay(m, .50 + .20 * fold * .6 + .16 * np.clip((Y - 8) / 20, 0, 1) + .03 * grain(Y, X, 5, 1))
    dim(m * np.exp(-((Y - 13) / 1) ** 2), .5); dim(np.exp(-((Y - drop) / .8) ** 2), .75)
    dim(m * np.exp(-((drop - Y - 4) / .6) ** 2), .35)

    # the bell cord, twisted, swagging across to a brass bell
    xs = np.linspace(128, 743, 60)
    cord = [(x, 312 + 42 * math.sin(math.pi * (x - 128) / 615) - 6 * (x - 128) / 615) for x in xs]
    m, u = tube(cord, 7)
    lay(m, .73 - .18 * u + .14 * np.sin((X * 1.0 + u * 3.6) / 1.35)); draw([(x, y - 3.6) for x, y in cord], .6, .9, .1); draw([(x, y + 3.6) for x, y in cord], .7, 1.1, .1)
    draw([(127, 330), (142, 326), (158, 336)], .85, 3.4, .1)
    a = np.linspace(0, 1, 24)
    prof = 7 + 17 * a ** 2.6 + 5 * np.sin(a * 1.6)
    bell = poly(*zip(158 - prof, 336 + 34 * a), *zip((158 + prof)[::-1], (336 + 34 * a)[::-1]))
    wide = 7 + 17 * np.clip((Y - 336) / 34, 0, 1) ** 2.6 + 5 * np.sin(np.clip((Y - 336) / 34, 0, 1) * 1.6)
    u = np.clip((X - 158) / wide, -1, 1)
    lay(oval(159, 373, 5, 5), .3 - .2 * (X - 159) / 5 * .5)
    lay(bell, .62 - .34 * np.clip(u, 0, 1) ** 1.5 - .20 * np.clip(-u - .5, 0, 1) + .42 * np.exp(-((u + .33) / .16) ** 2) + .12 * np.exp(-((u - .72) / .1) ** 2))
    draw([*zip(158 - prof, 336 + 34 * a), *zip((158 + prof)[::-1], (336 + 34 * a)[::-1])], .85, 1.5, .1); draw([(131, 366), (185, 366)], .5, .9, .1)
    draw([(158 - 7, 336), (165, 336)], .8, 1.5, .1)

    # enamel notice; its words are added in film()
    sign = poly((648, 494), (850, 492), (850, 555), (648, 557))
    dim(blur(poly((652, 499), (855, 497), (855, 561), (652, 563)), 2.5), .5)
    lay(sign, .93 + .015 * cloudy(20) - .10 * np.clip(1 - np.minimum.reduce([X - 648, 850 - X, Y - 494, 556 - Y]) / 4, 0, 1))
    draw([(648, 494), (850, 492), (850, 555), (648, 557), (648, 494)], .85, 1.8, .2); draw([(653, 499), (845, 497), (845, 550), (653, 552), (653, 499)], .7, .9, .2)
    for x, y in ((657, 503), (841, 501), (657, 548), (841, 546)):
        lay(oval(x, y, 2, 2), .35 - .1 * (X - x))

    # the controller he cranks
    front, flank, lid = ((286, 496), (338, 501), (340, 636), (290, 626)), ((338, 501), (374, 482), (376, 612), (340, 636)), ((280, 494), (322, 474), (381, 478), (340, 502))
    dim(blur(poly((290, 628), (340, 640), (376, 614), (500, 640), (430, 660), (300, 652)), 5), .5)
    dim(blur(poly((374, 486), (398, 492), (402, 590), (376, 600)), 5), .35)
    lay(poly(*front), .74 + .05 * grain(Y, X, 14, 2) - .14 * np.clip((Y - 500) / 130, 0, 1)); lay(poly(*flank), .42 + .045 * grain(Y, X, 14, 2) + .10 * np.clip((370 - X) / 34, 0, 1))
    lay(poly(*lid), .86 + .03 * grain(X, Y, 14, 1.6) - .08 * np.clip((X - 330) / 50, 0, 1))
    dim(poly(*front) * np.exp(-np.clip(Y - 499, 0, None) / 6), .4)
    for q in (front, flank, lid):
        draw([*q, q[0]], .9, 1.9, .2)
    plate = poly((294, 520), (333, 523), (333, 574), (295, 571)); lay(plate, .92 * np.ones_like(T)); draw([(294, 520), (333, 523), (333, 574), (295, 571), (294, 520)], .8, 1.1, .1)
    dim(blur(oval(500, 640, 135, 10), 5), .5)  # his shadow
    dim(blur(oval(625, 520, 40, 60), 14) * poly((112, 474), (W, 468), (W, 588), (112, 588)), .22)


def paper():
    """Tooth of the paper: graphite catches on the high spots, and more where it is dark."""
    global T
    tooth = blur(rng.normal(size=(h, w)).astype(np.float32), .42)
    tooth /= tooth.std()
    strokes = grain((X + Y) * .7, (X - Y) * .7, 9, .8)
    T = np.clip(T + (.022 * tooth + .013 * strokes) * (1.25 - T) * 1.5, 0, 1)
    T = np.clip(.07 + .93 * T, 0, 1)


if __name__ == '__main__':
    countryside()
    trolley()
    paper()
    warm = np.stack([T ** 1.10, T ** 1.03, T], -1)  # blue, green, red: old paper is a little yellow
    cv2.imwrite(str(Path(__file__).parent / 'trolley.webp'), np.uint8(np.clip(warm * 250, 0, 255)), [cv2.IMWRITE_WEBP_QUALITY, 82])
