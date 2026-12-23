"""Places: paper scenery in layers, so the camera can look into it like a little theatre."""
import math
import random

import cv2
import numpy as np

from . import props
from .faces import ribbon, ring
from .paper import Cut, P, blob, circle, color, curve, ellipse, rect, rrect, scallop, star, tint, turn

PLACES = {}

OPTIONS = ("door", "lit", "color", "pattern", "on", "rays", "rays_y", "floor", "signs", "board", "wall", "curtain", "ground", "snow", "mirror")
SKY = dict(day="#9AD4EA", morning="#F9D9A6", noon="#BFE3EA", evening="#F3A46B", night="#22355C", rain="#93A6B3", hot="#FBD58A")
TIMES = dict(day=(1, 1, 1), noon=(1.02, 1.0, .95), morning=(1.02, .98, .90), evening=(1.03, .90, .76), night=(.70, .78, 1.0), rain=(.84, .89, .95), hot=(1.05, .98, .82))


def place(fn):
    PLACES[fn.__name__] = fn
    return fn


class Layer:
    """One sheet of scenery: a picture, how much it moves with the camera, and when it pops up."""

    def __init__(self, img, x, y, par, rise, order):
        self.img, self.x, self.y, self.par, self.rise, self.order = img, x, y, par, rise, order


def with_shadow(spr, U, lift):
    """Bake a soft shadow behind a finished sheet."""
    dx, dy, s, a = 9 * lift * U, 15 * lift * U, 13 * lift * U, .34
    p = int(dy + s * 2.4) + 2
    img = cv2.copyMakeBorder(spr.img, p, p, p, p, cv2.BORDER_CONSTANT, value=0)
    al = img[:, :, 3]
    h, w = al.shape
    q = cv2.resize(al, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    q = cv2.GaussianBlur(q, (0, 0), max(.6, s / 4))
    sh = cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR)
    sh = cv2.warpAffine(sh, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h))
    sh = cv2.multiply(cv2.bitwise_not(al), sh, scale=a / 255)
    img[:, :, 3] = cv2.add(al, sh)
    return img, spr.ox + p, spr.oy + p


class Backdrop:
    """Collects the sheets of a place. Units: the frame is 1920 high and self.w wide."""

    def __init__(self, W, H, time="day", seed=1, **opt):
        if time not in TIMES:
            raise ValueError(f"I don't know the time {time!r}. Use one of: {', '.join(TIMES)}")
        self.W, self.H, self.U = W, H, H / 1920
        self.w, self.m = W / self.U, 170
        self.tall = H > W
        self.g = 1330 if self.tall else 1560  # where feet stand
        self.time, self.seed, self.opt = time, seed, opt
        self.r = random.Random(seed)
        self.cuts = []

    def sheet(self, par, rise=1.0, lift=1.0):
        c = Cut()
        self.cuts.append((c, par, rise, lift))
        return c

    def dark(self):
        return self.time == "night"

    def finish(self):
        out = []
        for i, (c, par, rise, lift) in enumerate(self.cuts):
            if not c.ops:
                continue
            s = c.build(self.U, self.seed * 101 + i)
            if lift > 0:
                img, ox, oy = with_shadow(s, self.U, lift)
            else:
                img, ox, oy = s.img, s.ox, s.oy
            out.append(Layer(img, -ox, -oy, par, rise, i))
        return out

    # ---- pieces used by many places

    def sky(self, c=None, sun=True, clouds=3, x=.78, y=330):
        c = c or SKY[self.time]
        a = self.sheet(.04, 0, 0)
        a.paper(rect(-self.m, -self.m, self.w + 2 * self.m, 1920 + 2 * self.m), c, cut=0)
        if self.time in ("morning", "evening", "hot"):
            for i, k in enumerate((.10, .20, .30)):
                a.paper(self.hill(620 + i * 170, 26, 7 + i), tint(c, k) if self.time != "evening" else ("#F6B77A", "#F9C98E", "#FBDDA9")[i], lift=.5)
        b = self.sheet(.10, .0, 1.2)
        if self.dark():
            for _ in range(int(34 * self.w / 1080)):
                b.paper(star(self.r.uniform(0, self.w), self.r.uniform(60, 900), self.r.uniform(8, 19), 5, .45, self.r.uniform(0, 70)), "lemon", lift=.5)
        if sun:
            sx, sy = self.w * x, y
            if self.dark():
                b.add(props.make("moon")[0], sx, sy, .8, -14)
            elif self.time != "rain":
                k = 1.25 if self.time in ("noon", "hot") else 1.0
                b.add(props.make("sun")[0], sx, sy, k)
        d = self.sheet(.18, .0, 1.4)
        cc = {"night": "#4A628F", "evening": "#FBE3C6", "rain": "#DDE3E8"}.get(self.time, "white")
        n = int(round(clouds * max(1, self.w / 1500)))
        for i in range(n):
            cx = self.w * ((i + .5) / n + self.r.uniform(-.1, .1))
            d.add(props.make("cloud", c=cc)[0], cx, 210 + 190 * ((i * 2) % 3) + self.r.uniform(-40, 40), self.r.uniform(.75, 1.25))
        return a

    def hill(self, y, amp=60, k=1, end=None):
        """A rolling edge from left to right, filled to the bottom."""
        r = random.Random(self.seed * 13 + k)
        n = max(5, int(self.w / 230))
        pts = [(-self.m + (self.w + 2 * self.m) * i / n, y + r.uniform(-amp, amp)) for i in range(n + 1)]
        top = curve(*pts)
        return np.concatenate([top, P((self.w + self.m, end or 1920 + self.m), (-self.m, end or 1920 + self.m))])

    def grass(self, c, y, h=46, par=1.25):
        s = self.sheet(par, 1.4, 1.2)
        pts = [(-self.m, 1920 + self.m)]
        x = -self.m
        while x < self.w + self.m:
            st = self.r.uniform(22, 40)
            pts += [(x, y + self.r.uniform(-6, 10)), (x + st / 2, y - h * self.r.uniform(.55, 1.2))]
            x += st
        pts += [(self.w + self.m, 1920 + self.m)]
        s.paper(P(*pts), c)
        return s

    def ground(self, c, pattern=None, on=None, y=None, amp=16):
        s = self.sheet(1.0, 1.0, 1.0)
        s.paper(self.hill(y or self.g - 120, amp, 9), c, pattern, on)
        return s

    def put(self, sheet, name, x, y, size, rot=0, **kw):
        c, tall, _ = props.make(name, **kw)
        sheet.add(c, x, y, size / tall, rot)


# ---------------------------------------------------------------- outdoors

@place
def village(b):
    b.sky()
    h = b.sheet(.28, .5)
    h.paper(b.hill(b.g - 430, 70, 1), "#8FBF8A" if not b.dark() else "#4C7A78")
    h.paper(b.hill(b.g - 340, 50, 2), "#7DB26B", lift=1.2)
    t = b.sheet(.5, .8)
    for x in np.arange(60, b.w + 100, 330):
        b.put(t, "tree", x + b.r.uniform(-60, 60), b.g - 220, b.r.uniform(330, 470), c=b.r.choice(("leaf", "green", "lime")))
    m = b.sheet(.68, 1.0)
    m.paper(b.hill(b.g - 250, 30, 3), "lime")
    b.put(m, "hut", b.w * .16, b.g - 180, 380)
    b.put(m, "hut", b.w * .86, b.g - 170, 460, wall="peach", roof="brown")
    b.ground("sand")
    g = b.cuts[-1][0]
    for _ in range(int(16 * b.w / 1080)):
        x, y = b.r.uniform(0, b.w), b.r.uniform(b.g + 60, 1880)
        g.paper(blob((x - 30, y), (x - 12, y - 13), (x + 20, y - 11), (x + 32, y + 3), (x + 4, y + 13)), tint("sand", -.18), lift=.4)
    b.grass("green", 1800)


@place
def farm(b):
    b.sky()
    h = b.sheet(.28, .5)
    h.paper(b.hill(b.g - 420, 60, 1), "#9CC98A").paper(b.hill(b.g - 330, 40, 2), "marigold", "stripes:44", on="#D98E1C", lift=1.2)
    t = b.sheet(.55, .9)
    b.put(t, "house", b.w * .82, b.g - 210, 430, wall="brick", roof="chocolate", door="cream")
    b.put(t, "tree", b.w * .12, b.g - 190, 560)
    f = b.sheet(.8, 1.1)
    for x in np.arange(-b.m, b.w + b.m, 120):
        f.paper(rect(x, b.g - 260, 26, 150), "mud", "wood")
    f.paper(rect(-b.m, b.g - 232, b.w + 2 * b.m, 22), "mud", "wood").paper(rect(-b.m, b.g - 172, b.w + 2 * b.m, 22), "mud", "wood")
    g = b.ground("mud", "bands:64", on="#8F6239")
    for y in np.arange(b.g + 90, 1900, 140):
        for x in np.arange(20 + (y % 90), b.w, 170):
            g.paper(blob((x, y), (x - 44, y - 46), (x - 8, y - 34), (x, y - 72), (x + 10, y - 34), (x + 46, y - 46)), "leaf", lift=.6)
    b.grass("leaf", 1820)


@place
def forest(b):
    b.sky("#CFE8C9" if not b.dark() else "#1D3B47", sun=b.dark(), clouds=0)
    for i, (par, y, c, sz) in enumerate(((.22, -330, "#A9CFA0", 760), (.40, -260, "#7FB57A", 860), (.62, -190, "green", 980))):
        c = c if not b.dark() else ("#2A5560", "#24505A", "#1F4A50")[i]
        s = b.sheet(par, .5 + i * .2)
        for x in np.arange(-40 + i * 90, b.w + 200, 270 + i * 40):
            b.put(s, "tree", x + b.r.uniform(-30, 30), b.g + y, sz * b.r.uniform(.85, 1.1), c=c, trunk=tint("brown", -.05 * i), kind=b.r.choice(("round", "round", "pine")))
        s.paper(b.hill(b.g + y - 20, 26, i + 1), tint(c, -.1))
    b.ground("#7FA650" if not b.dark() else "#3C6A57")
    g = b.cuts[-1][0]
    for _ in range(int(12 * b.w / 1080)):
        x, y = b.r.uniform(0, b.w), b.r.uniform(b.g + 50, 1880)
        g.paper(turn(blob((x - 24, y), (x, y - 11), (x + 26, y), (x, y + 11)), b.r.uniform(0, 180), x, y), b.r.choice(("orange", "marigold", "brick")), lift=.4)
    n = b.sheet(1.3, 1.5, 1.5)
    for x, k in ((-30, 1), (b.w + 30, -1)):
        n.paper(blob((x - 70, 1960), (x - 58, 900), (x - 74, -190), (x + 74, -190), (x + 52, 900), (x + 80, 1960)), "chocolate", "wood")
        for j in range(3):
            y = 60 + j * 90
            n.paper(turn(blob((0, -30), (150, -70), (300, 0), (160, 60), (0, 30)), 18 + j * 22) * (k, 1) + (x, y), tint("forest", j * .1))
    b.grass("forest", 1810, 70)


@place
def jungle(b):
    forest(b)


@place
def river(b):
    b.sky()
    h = b.sheet(.28, .5)
    h.paper(b.hill(b.g - 520, 60, 1), "#8FBF8A").paper(b.hill(b.g - 440, 40, 2), "leaf", lift=1.2)
    for x in np.arange(40, b.w + 200, 300):
        b.put(h, "tree", x + b.r.uniform(-50, 50), b.g - 400, b.r.uniform(260, 380), c=b.r.choice(("green", "leaf")))
    for i in range(4):
        s = b.sheet(.5 + i * .12, .8 + i * .1, .7)
        y = b.g - 400 + i * 74
        n = int((b.w + 2 * b.m) / 90)
        pts = [(-b.m + 90 * j + 45 * (i % 2), y + (15 if j % 2 else -15)) for j in range(n + 2)]
        s.paper(np.concatenate([curve(*pts), P((b.w + b.m + 90, 1920), (-b.m, 1920))]), tint("blue", (.36, .24, .12, 0)[i]))
        for _ in range(4):
            x = b.r.uniform(0, b.w)
            s.ink(curve((x, y + 42), (x + 26, y + 32), (x + 52, y + 42), (x + 78, y + 32)), "white", 6, .7)
    b.ground("sand", y=b.g - 100)
    r = b.sheet(1.15, 1.3)
    for x in (30, 78, 120, b.w - 40, b.w - 90, b.w - 130):
        hh = b.r.uniform(260, 420)
        r.paper(ribbon(curve((x, b.g + 60), (x + b.r.uniform(-20, 20), b.g - hh * .5), (x + b.r.uniform(-30, 30), b.g - hh)), 13, 8), "green").paper(ellipse(x + b.r.uniform(-14, 14), b.g - hh, 15, 50), "chocolate")
    b.grass("green", 1810)


@place
def beach(b):
    b.sky()
    for i in range(3):
        s = b.sheet(.3 + i * .14, .5, .7)
        y = b.g - 430 + i * 90
        pts = [(-b.m + 110 * j, y + (12 if (j + i) % 2 else -12)) for j in range(int((b.w + 2 * b.m) / 110) + 2)]
        s.paper(np.concatenate([curve(*pts), P((b.w + b.m + 110, 1920), (-b.m, 1920))]), ("#5FB3D4", "#3F9CC4", "teal")[i])
    s = b.sheet(.8, 1.0)
    s.paper(b.hill(b.g - 160, 18, 4), "white").paper(b.hill(b.g - 130, 18, 4), "sand")
    b.put(s, "tree", b.w * .1, b.g - 60, 900, kind="palm")
    b.ground("sand", y=b.g - 60)
    g = b.cuts[-1][0]
    g.paper(star(b.w * .8, b.g + 260, 46, 5, .5), "tomato").paper(scallop(b.w * .25, b.g + 330, 40, 34, 7, .1), "pink")


@place
def underwater(b):
    a = b.sheet(.04, 0, 0)
    a.paper(rect(-b.m, -b.m, b.w + 2 * b.m, 1920 + 2 * b.m), "#7CC7DA", cut=0)
    for i in range(3):
        a.paper(b.hill(420 + i * 330, 60, i + 1), ("#58B0CC", "#3C97BA", "#2A7FA6")[i], lift=1)
    s = b.sheet(.5, .8)
    s.paper(b.hill(b.g - 120, 50, 5), "#C9A86A")
    for x in np.arange(30, b.w, 150):
        hh = b.r.uniform(260, 640)
        s.paper(ribbon(curve((x, b.g), (x + 40, b.g - hh * .33), (x - 26, b.g - hh * .66), (x + 24, b.g - hh)), 40, 14), b.r.choice(("green", "leaf", "teal", "rose")))
    c = b.sheet(.7, .5)
    for _ in range(int(16 * b.w / 1080)):
        r = b.r.uniform(9, 26)
        x, y = b.r.uniform(0, b.w), b.r.uniform(150, b.g)
        c.paper(circle(x, y, r), "#CDEBF3", lift=.6).fill(circle(x - r * .3, y - r * .3, r * .25), "white")
    b.ground("sand", y=b.g - 40, amp=30)


@place
def desert(b):
    b.sky("#FBD58A" if b.time in ("day", "noon", "hot") else None, clouds=1)
    for i, (y, c) in enumerate(((-440, "#EFC07A"), (-330, "#E5AC62"), (-230, "#DA9A50"))):
        s = b.sheet(.25 + i * .18, .5 + i * .2)
        s.paper(b.hill(b.g + y, 80 - i * 20, i + 2), c)
        if i:
            x = b.w * (.12 if i == 1 else .87)
            yy = b.g + y + 90
            k = .8 + .3 * i
            s.paper(rrect(x - 30 * k, yy - 330 * k, 60 * k, 340 * k, 30 * k), "green").paper(ribbon(curve((x - 20 * k, yy - 130 * k), (x - 90 * k, yy - 150 * k), (x - 96 * k, yy - 240 * k)), 40 * k), "green").paper(
                ribbon(curve((x + 20 * k, yy - 180 * k), (x + 84 * k, yy - 200 * k), (x + 90 * k, yy - 280 * k)), 38 * k), "green")
    b.ground("sand")
    g = b.cuts[-1][0]
    for _ in range(int(9 * b.w / 1080)):
        x, y = b.r.uniform(0, b.w), b.r.uniform(b.g + 70, 1880)
        g.ink(curve((x - 60, y), (x, y - 16), (x + 60, y)), tint("sand", -.2), 7, .8)


@place
def mountains(b):
    b.sky(clouds=3)
    s = b.sheet(.18, .4)
    for i, x in enumerate(np.arange(-60, b.w + 260, 300)):
        h = b.r.uniform(620, 900)
        y = b.g - 230
        s.paper(P((x - 330, y), (x - 20, y - h), (x + 40, y - h + 60), (x + 340, y)), ("#8FA7BF", "#7C95B0", "#9DB2C6")[i % 3])
        s.paper(P((x - 20, y - h), (x + 40, y - h + 60), (x + 116, y - h * .70), (x + 60, y - h * .74), (x + 16, y - h * .66), (x - 34, y - h * .75), (x - 80, y - h * .69), (x - 112, y - h * .72)), "white", lift=.5)
    t = b.sheet(.5, .8)
    t.paper(b.hill(b.g - 290, 40, 3), "green")
    for x in np.arange(20, b.w + 100, 190):
        b.put(t, "tree", x + b.r.uniform(-40, 40), b.g - 220, b.r.uniform(320, 520), kind="pine", c="forest")
    b.ground("leaf" if not b.opt.get("snow") else "white")
    b.grass("green", 1810)


@place
def snow(b):
    b.opt["snow"] = True
    mountains(b)


# ---------------------------------------------------------------- town

def _skyline(b, s, y, lo, hi, cs, lit):
    x = -b.m
    while x < b.w + b.m:
        cols = b.r.choice((2, 3, 3, 4))
        fl = b.r.randint(lo, hi)
        c, _, _ = props.make("building", c=b.r.choice(cs), floors=fl, cols=cols, lit=lit)
        k = .62
        s.add(c, x + (130 * cols + 60) * k / 2, y, k)
        x += (130 * cols + 60) * k + b.r.uniform(-14, 26)


@place
def city(b):
    b.sky()
    s = b.sheet(.2, .4)
    x = -b.m
    while x < b.w + b.m:
        w, h = b.r.uniform(110, 220), b.r.uniform(420, 900)
        s.paper(rect(x, b.g - 200 - h, w, h + 40), "#B9C9D6" if not b.dark() else "#31476F")
        x += w + b.r.uniform(-20, 20)
    _skyline(b, b.sheet(.5, .8), b.g - 170, 4, 8, ("peach", "cream", "mint", "rose", "sky", "lemon"), b.dark())
    _road(b)


def _road(b):
    s = b.sheet(1.0, 1.0)
    s.paper(rect(-b.m, b.g - 190, b.w + 2 * b.m, 2000), "ash").paper(rect(-b.m, b.g - 84, b.w + 2 * b.m, 40), "black", "stripes:150", on="yellow", lift=.6).paper(
        rect(-b.m, b.g - 44, b.w + 2 * b.m, 1900), "slate")
    for x in np.arange(-b.m, b.w + b.m, 260):
        s.paper(rect(x, b.g + 210, 150, 24), "white", lift=.4)


@place
def street(b):
    b.sky()
    f = b.sheet(.3, .5)
    _skyline(b, f, b.g - 300, 4, 6, ("#C8D3DA", "#D5CFC4", "#BCCBD2") if not b.dark() else ("#31476F", "#3A527D"), b.dark())
    s = b.sheet(.72, .9)
    x = -60
    i = b.r.randint(0, 2)
    names = b.opt.get("signs") or ("CHAI", "BOOKS", "KIRANA", "MOBILE", "SWEETS")
    while x < b.w + b.m:
        if i % 3 == 2:
            b.put(s, "house", x + 190, b.g - 176, 620, wall=b.r.choice(("mint", "peach", "sky")), roof=b.r.choice(("brick", "plum")), door=b.r.choice(("teal", "red")))
            x += 430
        else:
            b.put(s, "shop", x + 210, b.g - 176, 560, sign=names[i % len(names)], c=b.r.choice(("cream", "peach", "mint")), awning=b.r.choice(("red", "teal", "purple", "blue")))
            x += 520
        i += 1
    w = b.sheet(.85, 1.0, .8)
    for x in (b.w * .02, b.w * .98):
        w.paper(rect(x - 11, b.g - 1010, 22, 860), "slate").paper(rect(x - 80, b.g - 960, 160, 16), "slate")
    for k in range(3):
        y = b.g - 952 + k * 26
        w.paper(ribbon(curve((-b.m, y + 60), (b.w * .02, y), (b.w * .5, y + 120 + k * 18), (b.w * .98, y), (b.w + b.m, y + 60)), 5), "ink", cut=0, lift=.5)
    _road(b)


@place
def market(b):
    b.opt.setdefault("signs", ("FRUITS", "SPICES", "SWEETS", "TOYS"))
    street(b)
    s = b.sheet(1.1, .6)
    cs = ("red", "yellow", "teal", "orange", "purple", "leaf")
    for row, y in enumerate((210, 330)):
        n = int(b.w / 92) + 2
        pts = [(-60 + i * 92, y + 50 * math.sin(i * math.pi / 5 + row) ** 2) for i in range(n + 1)]
        s.paper(ribbon(curve(*pts), 6), "white", cut=0, lift=.4)
        for i, (x, yy) in enumerate(pts):
            s.paper(P((x - 34, yy), (x + 34, yy), (x, yy + 82)), cs[(i + row) % 6])


# ---------------------------------------------------------------- indoors

def _wall(b, c, pattern, on, floor="mud", y=None):
    y = y or b.g - 150
    a = b.sheet(.55, 0, 0)
    a.paper(rect(-b.m, -b.m, b.w + 2 * b.m, 1920 + 2 * b.m), c, pattern, on, cut=0)
    f = b.sheet(1.0, 0, .8)
    f.paper(rect(-b.m, y, b.w + 2 * b.m, 2000), floor, "wood").paper(rect(-b.m, y - 34, b.w + 2 * b.m, 40), tint(c, .45), lift=.6)
    return a


def _window(s, x, y, w, h, b, curtain="rose"):
    s.paper(rect(x - w / 2 - 22, y - 22, w + 44, h + 44), "white").paper(rect(x - w / 2, y, w, h), SKY[b.time], lift=.2)
    if b.dark():
        s.add(props.make("moon")[0], x + w * .2, y + h * .3, .34)
        for i in range(5):
            s.paper(star(x - w * .4 + i * w * .16, y + 40 + (i * 67) % (h * .5), 9, 5, .45), "lemon", lift=.3)
    else:
        s.add(props.make("sun", rays=False)[0], x + w * .24, y + h * .26, .30)
    s.paper(blob((x - w / 2, y + h), (x - w / 2, y + h * .72), (x - w * .1, y + h * .62), (x + w * .24, y + h * .76), (x + w / 2, y + h * .66), (x + w / 2, y + h)), "leaf" if not b.dark() else "#2E5C58", lift=.4)
    s.paper(rect(x - 8, y, 16, h), "white", lift=.5).paper(rect(x - w / 2, y + h / 2 - 8, w, 16), "white", lift=.5)
    if curtain:
        for k in (-1, 1):
            s.paper(blob((x + k * w * .20, y - 50), (x + k * (w / 2 + 70), y - 50), (x + k * (w / 2 + 80), y + h + 60), (x + k * (w / 2 - 10), y + h + 60), (x + k * w * .36, y + h * .5)), curtain, "stripes:40", on=tint(curtain, .3))
        s.paper(rrect(x - w / 2 - 110, y - 66, w + 220, 24, 12), "brown")


@place
def room(b):
    wall = b.opt.get("wall", "#F3D9A4")
    _wall(b, wall, "buti:120", tint(wall, -.10))
    s = b.sheet(.7, .5)
    _window(s, b.w * .24, 420, 260, 400, b, b.opt.get("curtain", "teal"))
    s.paper(rect(b.w * .60, 690, 360, 26), "brown", "wood")
    x = b.w * .60 + 20
    while x < b.w * .60 + 320:
        w, h = b.r.uniform(26, 44), b.r.uniform(110, 170)
        s.paper(rect(x, 690 - h, w, h), b.r.choice(("red", "teal", "marigold", "navy", "leaf", "plum")), lift=.6)
        x += w + 3
    s.paper(rect(b.w * .66, 330, 190, 220), "brown", "wood").paper(rect(b.w * .66 + 20, 350, 150, 180), "cream", lift=.4).add(props.make("flower")[0], b.w * .66 + 95, 524, .5)
    r = b.sheet(1.0, .3, .7)
    r.paper(ellipse(b.w / 2, b.g + 120, min(520, b.w * .46), 130), "rose", lift=.5).paper(ellipse(b.w / 2, b.g + 120, min(440, b.w * .39), 102), "cream", lift=.4).paper(ellipse(b.w / 2, b.g + 120, min(360, b.w * .32), 76), "rose", lift=.4)


@place
def bedroom(b):
    b.opt.setdefault("wall", "#BFD3E6")
    room(b)
    b.cuts.pop()
    s = b.sheet(.95, .6)
    b.put(s, "bed", b.w * .5, b.g - 40, 380)


@place
def kitchen(b):
    _wall(b, "#D7E8DC", "grid:96", "#BCD6C6", "brick")
    s = b.sheet(.72, .5)
    _window(s, b.w * .5, 380, 260, 280, b, None)
    s.paper(rect(-b.m, 790, b.w + 2 * b.m, 24), "brown", "wood")
    for i, x in enumerate(np.arange(70, b.w, 170)):
        if i % 2:
            s.paper(rrect(x - 50, 690, 100, 100, 12), ("marigold", "red", "teal", "plum")[i % 4]).paper(rect(x - 40, 670, 80, 26), "slate", lift=.4)
        else:
            s.add(props.make("pot", c="ash")[0], x, 790, .30)
    c = b.sheet(.95, .8)
    c.paper(rect(-b.m, b.g - 380, b.w + 2 * b.m, 330), "teal", "wood", on=tint("teal", -.12)).paper(rect(-b.m, b.g - 410, b.w + 2 * b.m, 46), "ash")
    for x in np.arange(-60, b.w, 250):
        c.paper(rect(x, b.g - 330, 220, 240), tint("teal", .12), lift=.5).paper(circle(x + 110, b.g - 290, 11), "gold", lift=.5)


@place
def classroom(b):
    _wall(b, "#F6E7BE", "news:22", "#EAD8A8")
    s = b.sheet(.75, .5)
    w = min(860, b.w * .8)
    x = b.w / 2 - w / 2
    s.paper(rect(x - 26, 520, w + 52, 470), "brown", "wood").paper(rect(x, 546, w, 418), "forest", "scribble:30", on=tint("forest", .06), lift=.3)
    t = str(b.opt.get("board", "A B C D\n1 + 1 = 2"))
    lines = t.split("\n")
    for i, line in enumerate(lines):
        s.text(line, b.w / 2, 755 + (i - (len(lines) - 1) / 2) * 120, min(110, w * .92 / max(4, len(line) * .5)), "white", "hand")
    s.paper(rect(b.w * .5 + w * .28, 958, 60, 14), "white", lift=.4)
    for i, c in enumerate(("red", "teal", "marigold")):
        s.paper(rect(x + 20 + i * 180, 300, 140, 170), "white").add(props.make(("apple", "ball", "sun")[i])[0], x + 90 + i * 180, 384, (.62, .66, .28)[i])


@place
def office(b):
    _wall(b, "#D9E2E7", "bands:120", "#CDD8DE", "slate")
    s = b.sheet(.5, .4)
    s.paper(rect(-20, 330, b.w + 40, 620), "white").paper(rect(0, 350, b.w, 580), SKY[b.time], lift=.2)
    x = 0
    while x < b.w:
        w, h = b.r.uniform(80, 170), b.r.uniform(170, 430)
        s.paper(rect(x, 930 - h, w, h), b.r.choice(("#A9BDCB", "#93AABB", "#BDCDD8")), lift=.5)
        x += w + 8
    for x in np.arange(0, b.w + 20, 300):
        s.paper(rect(x - 9, 340, 18, 600), "white", lift=.5)
    d = b.sheet(.9, .8)
    d.paper(rect(-b.m, b.g - 260, b.w + 2 * b.m, 40), "mud", "wood")
    for x in np.arange(90, b.w + 200, 420):
        d.add(props.make("laptop", screen=b.r.choice(("sky", "mint", "lemon")))[0], x, b.g - 346, .70)
    d.paper(rect(-b.m, b.g - 224, b.w + 2 * b.m, 150), "ash")
    b.put(d, "bush", b.w - 50, b.g - 256, 180)


@place
def shop(b):
    _wall(b, "#F3D7B2", None, None, "mud")
    s = b.sheet(.7, .5)
    for j, y in enumerate((470, 700, 930)):
        s.paper(rect(-b.m, y, b.w + 2 * b.m, 26), "brown", "wood")
        x = 20 + j * 30
        while x < b.w:
            k = b.r.choice(("bottle", "box", "book", "pot", "box"))
            c, tall, cen = props.make(k, c=b.r.choice(("red", "teal", "marigold", "leaf", "purple", "sky", "orange")))
            q = 165 / tall
            s.add(c, x + 60, y - (82 if cen else 0), q)
            x += 150
    c = b.sheet(.95, .8)
    c.paper(rect(-b.m, b.g - 330, b.w + 2 * b.m, 290), "mud", "wood").paper(rect(-b.m, b.g - 360, b.w + 2 * b.m, 44), "brown", "wood")


@place
def palace(b):
    _wall(b, "#E9C07C", "buti:110", "#D9A95C", "brick")
    s = b.sheet(.6, .5)
    for x in np.arange(b.w * .5 % 360 - 360, b.w + 360, 360):
        s.paper(np.concatenate([P((x - 130, b.g - 150), (x - 130, 720)), curve((x - 130, 720), (x - 96, 590), (x - 40, 560), (x, 470), (x + 40, 560), (x + 96, 590), (x + 130, 720)), P((x + 130, b.g - 150))]), SKY[b.time] if not b.dark() else "navy", lift=.3)
        for k in (-1, 1):
            s.paper(blob((x + k * 20, 520), (x + k * 134, 620), (x + k * 140, 1010), (x + k * 92, 1010), (x + k * 60, 760)), "red", "stripes:36", on=tint("red", -.2))
    p = b.sheet(.8, .8)
    for x in np.arange(b.w * .5 % 360 - 180, b.w + 360, 360):
        p.paper(rect(x - 34, 420, 68, b.g - 560), "cream").paper(rect(x - 58, 380, 116, 60), "gold").paper(rect(x - 58, b.g - 200, 116, 60), "gold")
    p.paper(rect(-b.m, 250, b.w + 2 * b.m, 140), "purple", "dots:60", on="gold")
    c = b.sheet(1.0, .3, .6)
    c.paper(P((b.w / 2 - 190, b.g - 110), (b.w / 2 + 190, b.g - 110), (b.w / 2 + 420, 1960), (b.w / 2 - 420, 1960)), "red", "buti:120", on="gold")


@place
def stage(b):
    a = b.sheet(.5, 0, 0)
    c = b.opt.get("color", "plum")
    a.paper(rect(-b.m, -b.m, b.w + 2 * b.m, 1920 + 2 * b.m), c, cut=0)
    s = b.sheet(.6, .3)
    s.paper(P((b.w / 2 - 90, -b.m), (b.w / 2 + 90, -b.m), (b.w / 2 + 430, b.g), (b.w / 2 - 430, b.g)), tint(c, .22))
    f = b.sheet(1.0, 0)
    f.paper(rect(-b.m, b.g - 130, b.w + 2 * b.m, 2000), "mud", "wood")
    d = b.sheet(1.25, .3, 1.6)
    for k, x in ((1, -b.m), (-1, b.w + b.m)):
        d.paper(blob((x, -b.m), (x + k * 380, -b.m), (x + k * 330, 500), (x + k * 250, 1000), (x + k * 300, 1960), (x, 1960)), "red", "stripes:70", on=tint("red", -.22))
    pts = [(-b.m, -b.m), (b.w + b.m, -b.m)] + [(b.w + b.m - i * 120, 190 + (70 if i % 2 else 0)) for i in range(int((b.w + 2 * b.m) / 120) + 2)]
    d.paper(P(*pts), tint("red", -.08), "stripes:70", on=tint("red", -.26))


@place
def haveli(b):
    """An old empty mansion. door=0 closed, 1 open; lit=which window has light (0 to 5)."""
    a = b.sheet(.05, 0, 0)
    a.paper(rect(-b.m, -b.m, b.w + 2 * b.m, 1920 + 2 * b.m), SKY[b.time], cut=0)
    a.add(props.make("moon")[0], b.w * .80, 230, .9)
    for i in range(26):
        a.paper(star(b.r.uniform(0, b.w), b.r.uniform(20, 620), b.r.uniform(4, 9), 5, .45), "lemon", lift=.2)
    far = b.sheet(.35, .3)
    pts = [(-b.m, b.g)] + [(x, b.g - 330 - b.r.uniform(0, 150)) for x in np.arange(-b.m, b.w + b.m + 90, 90)] + [(b.w + b.m, b.g)]
    far.paper(blob(*pts), "#22304A")
    h = b.sheet(.72, .4)
    x, W, top, wall = b.w / 2, min(b.w * .92, 1000), 420, "#75665A"
    h.paper(rect(x - W / 2, top, W, b.g - top - 60), wall, "bricks", on=tint(wall, -.10))
    h.paper(P((x - W / 2 - 40, top + 30), (x - W / 2 - 40, top - 26), (x - W * .20, top - 26), (x, top - 170), (x + W * .20, top - 26), (x + W / 2 + 40, top - 26), (x + W / 2 + 40, top + 30)), tint(wall, -.18))
    h.paper(circle(x, top - 66, 40), "#15161C", lift=.4)
    lit = b.opt.get("lit")
    n = 0
    for row, y in enumerate((top + 110, top + 430)):
        for k in (-.36, 0, .36):
            if row == 1 and k == 0:
                continue
            c = "#FFB95A" if lit == n else "#14161E"
            h.paper(np.concatenate([P((x + k * W - 74, y + 210), (x + k * W - 74, y + 60)), curve((x + k * W - 74, y + 60), (x + k * W, y - 30), (x + k * W + 74, y + 60)), P((x + k * W + 74, y + 210))]), tint(wall, .16))
            h.paper(np.concatenate([P((x + k * W - 54, y + 196), (x + k * W - 54, y + 66)), curve((x + k * W - 54, y + 66), (x + k * W, y - 4), (x + k * W + 54, y + 66)), P((x + k * W + 54, y + 196))]), c, lift=.2)
            h.paper(rect(x + k * W - 4, y + 4, 8, 190), tint(wall, -.05), lift=.2).paper(rect(x + k * W - 54, y + 96, 108, 8), tint(wall, -.05), lift=.2)
            n += 1
    for q in range(5):
        cx, cy = x + b.r.uniform(-.42, .42) * W, b.r.uniform(top + 60, b.g - 420)
        h.ink(P((cx, cy), (cx + 18, cy + 50), (cx - 6, cy + 90), (cx + 22, cy + 150)), "#3B332E", 5, .8)
    o = float(b.opt.get("door", 0))
    dw, dh = 300, 520
    dy = b.g - 60
    h.paper(np.concatenate([P((x - dw / 2 - 40, dy), (x - dw / 2 - 40, dy - dh + 120)), curve((x - dw / 2 - 40, dy - dh + 120), (x, dy - dh - 70), (x + dw / 2 + 40, dy - dh + 120)), P((x + dw / 2 + 40, dy))]), tint(wall, .22))
    h.paper(np.concatenate([P((x - dw / 2, dy), (x - dw / 2, dy - dh + 130)), curve((x - dw / 2, dy - dh + 130), (x, dy - dh - 20), (x + dw / 2, dy - dh + 130)), P((x + dw / 2, dy))]), "#07070B", lift=.1)
    for k in (-1, 1):  # the two halves swing open
        w = (dw / 2) * (1 - .72 * o)
        e = x + k * dw / 2
        h.paper(P((e, dy), (e, dy - dh + 128), (e - k * w, dy - dh + (18 if o < .5 else 70)), (e - k * w, dy + 26 * o)), "#5A3A28", "wood", on="#48301F")
        h.paper(circle(e - k * (w - 22), dy - 230, 12), "gold", lift=.3)
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(-b.m, b.g - 66, b.w + 2 * b.m, 2000), "#3C3A3A", "scribble", on="#444140")
    f.paper(P((x - 210, b.g - 66), (x + 210, b.g - 66), (x + 420, 1960), (x - 420, 1960)), "#54504C", lift=.4)
    for k, x1 in ((-1, 40), (1, b.w - 40)):
        t = props.make("tree", c="leaf", trunk="#2A2320", kind="bare")[0]
        f.add(t, x1, b.g - 40, 1.0)


@place
def corridor(b):
    """A long passage inside, doors on both sides, one bulb."""
    wall = b.opt.get("wall", "#6F6A5E")
    a = b.sheet(.55, 0, 0)
    x, y, w, h = b.w / 2, 640, 230, 430
    L, R, T, B = -b.m, b.w + b.m, -b.m, 1920 + b.m
    a.paper(rect(L, T, R - L, B - T), wall, cut=0)
    a.paper(P((L, T), (x - w / 2, y - h / 2), (x - w / 2, y + h / 2), (L, B - 260)), tint(wall, -.12), lift=.3)
    a.paper(P((R, T), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (R, B - 260)), tint(wall, -.20), lift=.3)
    a.paper(P((L, T), (R, T), (x + w / 2, y - h / 2), (x - w / 2, y - h / 2)), tint(wall, -.42), lift=.3)
    a.paper(P((L, B), (R, B), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)), "#4A3A30", "wood", on="#3C2F27", lift=.3)
    a.paper(rect(x - w / 2, y - h / 2, w, h), tint(wall, -.34), lift=.2)
    a.paper(rect(x - 66, y - h / 2 + 110, 132, h - 110), "#0A0A0E", lift=.2)
    for k in (-1, 1):
        for q0, q1 in ((.30, .44), (.60, .82)):
            def pt(q, v):  # q: 0 far .. 1 near; v: 0 floor .. 1 ceiling
                ex, ey0, ey1 = (L if k < 0 else R), B - 260, T
                fx, fy0, fy1 = x + k * w / 2, y + h / 2, y - h / 2
                return fx + (ex - fx) * q, (fy0 + (ey0 - fy0) * q) * (1 - v) + (fy1 + (ey1 - fy1) * q) * v
            a.paper(P(pt(q0, 0), pt(q0, .66), pt(q1, .66), pt(q1, 0)), "#4B3527", "wood", on="#3C2A1E", lift=.5)
    s = b.sheet(.8, .1)
    s.paper(rect(x - 3, -b.m, 6, 330 + b.m), "#1B1B1B", lift=.3).add(props.make("bulb")[0], x, 380, .34, 180)


# ---------------------------------------------------------------- places for the night

def bays(b, w=1080):
    """Left edges of a piece of scenery that repeats sideways; one of them sits in the middle of the frame."""
    n = int(math.ceil(((b.w + 2 * b.m) / w - 1) / 2))
    return [b.w / 2 - w / 2 + i * w for i in range(-n, n + 1)]


@place
def metro(b):
    """Inside a metro coach at night. door=0 shut, 1 open; board="LAST METRO"."""
    q, L, W = b.g - 1330, -b.m, b.w + 2 * b.m
    a = b.sheet(.45, 0, 0)
    a.paper(rect(L, -b.m, W, 1920 + 2 * b.m), "#8C949C", cut=0)
    a.paper(rect(L, -b.m, W, 300 + q + b.m), "#4A525C", lift=.4)
    o = float(b.opt.get("door", 0))
    for x0 in bays(b):
        mid = abs(x0 + 540 - b.w / 2) < 5
        for x in (110, 640):
            a.paper(rrect(x0 + x, 190 + q, 330, 46, 22), "#F4F7E8", lift=.3)
        for x in (30, 750):
            a.paper(rrect(x0 + x, 520 + q, 300, 470, 60), "#59616B", lift=.4).paper(rrect(x0 + x + 20, 540 + q, 260, 430, 46), "#0B0F1A", lift=.2)
            for i in range(4):
                a.paper(rect(x0 + x + 34 + 30 * i, 600 + q + 85 * i, 120, 8), "#3F5B86", lift=0)
        a.paper(rect(x0 + 380, 450 + q, 320, b.g - 450 - q), "#3E4650", lift=.3).paper(rect(x0 + 400, 470 + q, 280, b.g - 480 - q), "#05070C", lift=.1)
        w = 140 * (1 - .85 * (o if mid else 0))
        for x in (400, 680 - w):
            a.paper(rect(x0 + x, 470 + q, w, b.g - 480 - q), "#A7AFB7", lift=.4)
            if w > 60:
                a.paper(rrect(x0 + x + 22, 540 + q, w - 44, 330, 30), "#0B0F1A", lift=.2)
        if mid:
            a.paper(rrect(x0 + 330, 330 + q, 420, 86, 20), "#12151C", lift=.4).text(str(b.opt.get("board", "LAST METRO")), x0 + 540, 373 + q, 46, "#FF8A3D")
    s = b.sheet(.75, .2)
    s.paper(rect(L, 440 + q, W, 20), "#D9B23A", lift=.5)
    for x0 in bays(b):
        for x in (90, 230, 850, 990):
            s.paper(rect(x0 + x - 6, 455 + q, 12, 90), "#20242B", lift=.3).ink(curve((x0 + x - 34, 580 + q), (x0 + x, 540 + q), (x0 + x + 34, 580 + q), (x0 + x, 610 + q), (x0 + x - 34, 580 + q)), "#E8E2D0", 13)
        for x in (10, 730):
            s.paper(rrect(x0 + x, 1040 + q, 340, 130, 34), "#B8463E", lift=.6).paper(rrect(x0 + x - 8, 1150 + q, 356, 80, 26), "#93332E", lift=.6)
            for k in (30, 300):
                s.paper(rect(x0 + x + k, 1225 + q, 16, 105), "#4B525B", lift=.3)
        for x in (366, 706):
            s.paper(rect(x0 + x, 440 + q, 16, b.g - 440 - q), "#D9B23A", lift=.5)
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(L, b.g - 20, W, 2000), "#3A3F47", "scribble", on="#424850")


@place
def platform(b):
    """An empty station platform with a train standing. board="11:47  LAST METRO"."""
    q, L, W = b.g - 1330, -b.m, b.w + 2 * b.m
    a = b.sheet(.3, 0, 0)
    a.paper(rect(L, -b.m, W, 1920 + 2 * b.m), "#2B3140", cut=0)
    a.paper(rect(L, 560 + q, W, 770), "#07080E", lift=.3)
    t = b.sheet(.6, .25)
    t.paper(rect(L, 700 + q, W, 470), "#8E979F", lift=.6)
    for i, x in enumerate(np.arange(b.w / 2 - 500 - 290 * int(b.w / 580 + 1), b.w + b.m, 290)):
        t.paper(rrect(x, 770 + q, 210, 230, 36), "#10131C" if i % 5 == 3 else "#E9DFAE", lift=.3)
    t.paper(rect(L, 1055 + q, W, 34), "#B8463E", lift=.3)
    s = b.sheet(.8, .2)
    s.paper(rrect(b.w / 2 - 300, 540 + q, 600, 120, 24), "#10131A", lift=.6).text(str(b.opt.get("board", "11:47  LAST METRO")), b.w / 2, 600 + q, 48, "#FF8A3D")
    for x0 in bays(b):
        for x in (60, 1000):
            s.paper(rect(x0 + x, -b.m, 46, b.g + b.m), "#59616B", lift=.6)
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(L, b.g - 70, W, 2000), "#565A61", "scribble", on="#5E636A").paper(rect(L, b.g - 70, W, 26), "#E0B52F", lift=.3)


@place
def lift(b):
    """Inside a lift, looking at its doors. door=0 shut, 1 open; board="13" is the floor on the display."""
    q, L, W, x = b.g - 1330, -b.m, b.w + 2 * b.m, b.w / 2
    a = b.sheet(.5, 0, 0)
    a.paper(rect(L, -b.m, W, 1920 + 2 * b.m), "#4F565E", cut=0)
    for k in range(-int(b.w / 540) - 1, int(b.w / 540) + 2):
        a.paper(rrect(x + k * 270 - 124, 250 + q, 248, 1040, 18), "#59626B", lift=.3)
    a.paper(rect(L, -b.m, W, 190 + q + b.m), "#343A42", lift=.4).paper(rrect(x - 230, 96 + q, 460, 54, 24), "#F1F4E6", lift=.3)
    a.paper(rect(x - 270, 470 + q, 540, b.g - 470 - q), "#2B3037", lift=.5).paper(rect(x - 240, 500 + q, 480, b.g - 500 - q), "#050609", lift=.1)
    a.paper(P((x - 240, b.g), (x - 90, b.g - 190), (x + 90, b.g - 190), (x + 240, b.g)), "#14161B", lift=.1).paper(rect(x - 60, 720 + q, 120, b.g - 910 - q), "#0D0F14", lift=.1)
    o = float(b.opt.get("door", 0))
    w = 240 * (1 - .82 * o)
    for x1 in (x - 240, x + 240 - w):
        a.paper(rect(x1, 500 + q, w, b.g - 500 - q), "#98A1A9", lift=.5)
        if w > 90:
            a.paper(rect(x1 + 26, 540 + q, w - 52, b.g - 590 - q), "#A4ADB5", lift=.2)
    a.paper(rrect(x - 130, 330 + q, 260, 120, 22), "#0E1014", lift=.5).text(str(b.opt.get("board", "13")), x, 392 + q, 92, "#FF4A32")
    p = b.sheet(.6, .1)
    p.paper(rrect(x + 330, 700 + q, 130, 400, 20), "#2A2F36", lift=.5)
    for i in range(10):
        on = i == 9
        p.paper(circle(x + 365 + 60 * (i % 2), 750 + q + 72 * (i // 2), 21), "#FF4A32" if on else "#8E979F", lift=.3)
    p.paper(rect(L, 1010 + q, x - 300 - L, 22), "#B9C1C8", lift=.5)
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(L, b.g - 30, W, 2000), "#33373D", "checks:70", on="#3A3F46")


@place
def highway(b):
    """An empty road through trees at night. board="DEHRADUN 13" is on the milestone, board="" leaves it out."""
    q, L, W, x = b.g - 1330, -b.m, b.w + 2 * b.m, b.w / 2
    b.sky(clouds=2, x=.76, y=300)
    far = b.sheet(.3, .2)
    far.paper(b.hill(830 + q, 60, 3), "#1D2A40")
    m = b.sheet(.5, .3)
    m.paper(b.hill(960 + q, 26, 4), "#1A2320")
    r = b.sheet(.8, .2, .6)
    r.paper(rect(L, 980 + q, W, 2000), "#1C2622", "scribble", on="#212C27")
    r.paper(P((x - 46, 985 + q), (x + 46, 985 + q), (x + 900, 2100), (x - 900, 2100)), "#3A3D44", lift=.4)
    for i in range(7):
        y0, y1 = 985 + q + 1115 * ((i + .25) / 7) ** 1.7, 985 + q + 1115 * ((i + .72) / 7) ** 1.7
        k0, k1 = 1 + (y0 - 985 - q) * .012, 1 + (y1 - 985 - q) * .012
        r.paper(P((x - 1.4 * k0, y0), (x + 1.4 * k0, y0), (x + 1.4 * k1, y1), (x - 1.4 * k1, y1)), "#D8D3C4", lift=0)
    for side in (-1, 1):
        for i, (k, dx, dy) in enumerate(((.42, 150, 0), (.62, 270, 60), (.95, 430, 150), (1.0, 760, 130), (1.1, 1160, 160), (1.0, 1500, 130))):
            if x + side * dx < L - 60 or x + side * dx > b.w + b.m + 60:
                continue
            t = b.sheet(.6 + .1 * min(i, 3), .3)
            t.add(props.make("tree", c="leaf", trunk="#1E1A18", kind="bare" if (i + (side > 0)) % 2 else "round")[0], x + side * dx, 1010 + q + dy, k * 1.25)
    txt = b.opt.get("board", "DEHRADUN 13")
    if txt:
        s = b.sheet(1.0, .2)
        sx, sy = x + min(b.w * .33, 520), b.g + 30
        s.paper(np.concatenate([P((sx - 92, sy), (sx - 92, sy - 150)), curve((sx - 92, sy - 150), (sx, sy - 232), (sx + 92, sy - 150)), P((sx + 92, sy))]), "#E8E2D2", lift=.7)
        s.paper(np.concatenate([P((sx - 92, sy - 146), (sx - 92, sy - 150)), curve((sx - 92, sy - 150), (sx, sy - 232), (sx + 92, sy - 150)), P((sx + 92, sy - 146))]), "#E0B52F", lift=.2)
        for i, word in enumerate(str(txt).split()[:3]):
            s.text(word, sx, sy - 104 + i * 52, 34 if len(word) > 5 else 46, "#22262B")


@place
def hospital(b):
    """A hospital corridor with one double door. door=0 shut, 1 open; board="WARD 13"."""
    q, L, W, x = b.g - 1330, -b.m, b.w + 2 * b.m, b.w / 2
    a = b.sheet(.5, 0, 0)
    a.paper(rect(L, -b.m, W, 1920 + 2 * b.m), "#BFCAC1", cut=0)
    a.paper(rect(L, 880 + q, W, 460), "#6F9488", lift=.3).paper(rect(L, 862 + q, W, 26), "#4F6F66", lift=.3)
    a.paper(rect(L, -b.m, W, 170 + q + b.m), "#8D9A92", lift=.4)
    for x0 in bays(b, 760):
        a.paper(rrect(x0 + 200, 92 + q, 360, 44, 20), "#F6F9EE", lift=.3)
    a.paper(rect(x - 270, 480 + q, 540, b.g - 500 - q), "#5D6B66", lift=.4).paper(rect(x - 240, 510 + q, 480, b.g - 530 - q), "#06080A", lift=.1)
    o = float(b.opt.get("door", 0))
    for k in (-1, 1):
        w, e = 240 * (1 - .74 * o), x + k * 240
        y1 = b.g - 20
        a.paper(P((e, y1), (e, 510 + q), (e - k * w, 510 + q + 40 * o), (e - k * w, y1 + 24 * o)), "#C9D2CC", lift=.5)
        a.paper(ellipse(e - k * w * .52, 720 + q, 62 * w / 240, 74), "#1B2422", lift=.3)
        a.paper(rect(min(e, e - k * w) + 8, 1010 + q, max(8, w - 16), 74), "#9FB0A8", lift=.2)
    a.paper(rrect(x - 190, 350 + q, 380, 100, 18), "#B8322C", lift=.5).text(str(b.opt.get("board", "WARD 13")), x, 402 + q, 62, "white")
    s = b.sheet(.75, .2)
    for bx in [x - 470] + ([x + 470, x - 1150, x + 1150] if not b.tall else []):
        s.paper(rrect(bx - 150, 1070 + q, 300, 90, 16), "#47635C", lift=.6).paper(rrect(bx - 160, 1170 + q, 320, 46, 14), "#3A524C", lift=.6)
        for k in (-120, 100):
            s.paper(rect(bx + k, 1212 + q, 18, 120), "#2A3835", lift=.3)
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(L, b.g - 30, W, 2000), "#8E9A93", "checks:110", on="#818D86")


@place
def bathroom(b):
    """A tiled bathroom with a mirror over the basin. mirror=1 puts a ghost into the mirror."""
    q, L, W, x = b.g - 1330, -b.m, b.w + 2 * b.m, b.w / 2
    a = b.sheet(.5, 0, 0)
    a.paper(rect(L, -b.m, W, 1920 + 2 * b.m), "#8FA9A6", "grid:92", on="#7C9693", cut=0)
    a.paper(rect(L, 960 + q, W, 400), "#5F7F80", "grid:92", on="#547273", lift=.2).paper(rect(L, 946 + q, W, 20), "#3F5A5B", lift=.3)
    m = b.sheet(.6, .1)
    m.paper(rrect(x - 262, 372 + q, 524, 584, 34), "#4A3A2E", lift=.7).paper(rrect(x - 232, 402 + q, 464, 524, 22), "#1A2730", lift=.1)
    if b.opt.get("mirror"):
        from .faces import MOODS, person_head
        h, back, top, face = person_head(skin="#AEB4B0", hair="ghost")
        g = Cut()
        g.paper(rrect(-120, 120, 240, 420, 60), "#CFCBC3")
        if back is not None:
            g.add(back)
        g.add(h)
        for (ex, ey) in face.eyes:
            g.paper(ellipse(ex, ey, 34, 42), "#0B0608", lift=.3)
        g.fill(ellipse(0, 96, 26, 44), "#12060A").add(top)
        m.add(g, x, 664 + q, .86)
    else:
        for x1, x2 in ((-190, -60), (-120, 40)):
            m.fill(P((x + x1, 906 + q), (x + x1 + 26, 906 + q), (x + x2 + 160, 420 + q), (x + x2 + 134, 420 + q)), "#2C3E49", .5)
    s = b.sheet(.7, .15)
    s.paper(rrect(x - 300, 950 + q, 600, 46, 12), "#D9DED8", lift=.7)
    s.paper(np.concatenate([P((x - 230, 996 + q), (x + 230, 996 + q)), curve((x + 230, 996 + q), (x + 180, 1120 + q), (x, 1160 + q), (x - 180, 1120 + q), (x - 230, 996 + q))]), "#E9ECE6", lift=.7)
    s.paper(P((x - 60, 1150 + q), (x + 60, 1150 + q), (x + 84, b.g), (x - 84, b.g)), "#D3D8D2", lift=.5)
    s.paper(rrect(x - 14, 880 + q, 28, 80, 12), "#AEB7BC", lift=.4).paper(rrect(x - 14, 872 + q, 74, 24, 10), "#AEB7BC", lift=.4)
    c = b.sheet(.85, .2)
    cx = x + min(b.w * .42, 640)
    c.paper(rect(cx - 220, 250 + q, 900, 18), "#AEB7BC", lift=.4)
    c.paper(P((cx - 200, 262 + q), (cx + 700, 262 + q), (cx + 700, b.g - 20), (cx - 170, b.g - 20), (cx - 190, 900 + q)), "#C9BFA9", "stripes:60", on="#B9AE96", lift=.8)
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(L, b.g - 30, W, 2000), "#4E6264", "grid:130", on="#435557")


@place
def terrace(b):
    """The flat roof of a house at night: water tank, washing line, the door to the stairs. door=0 shut, 1 open."""
    q, L, W, x = b.g - 1330, -b.m, b.w + 2 * b.m, b.w / 2
    b.sky(clouds=2, x=.24, y=290)
    far = b.sheet(.25, .3)
    for i, x1 in enumerate(np.arange(L, b.w + b.m, 190)):
        h = 210 + 150 * b.r.random()
        far.paper(rect(x1, 1010 + q - h, 176, h + 60), "#1F2A40" if i % 2 else "#26324B", lift=.4)
        for k in range(int(h // 90)):
            if b.r.random() < .34:
                far.paper(rect(x1 + 26 + 74 * (k % 2), 1040 + q - h + 80 * (k // 2) + 20, 34, 44), "#E8B45E", lift=.1)
    w = b.sheet(.7, .3)
    w.paper(rect(L, 1010 + q, W, 330), "#7A6A60", "bricks", on="#6A5B52", lift=.6).paper(rect(L, 984 + q, W, 40), "#93837A", lift=.6)
    s = b.sheet(.85, .3)
    dx = x + min(b.w * .30, 620)
    s.paper(rect(dx - 230, 560 + q, 460, 780), "#8B7B70", lift=.7).paper(rect(dx - 262, 520 + q, 524, 54), "#A29287", lift=.6)
    o = float(b.opt.get("door", 0))
    s.paper(rect(dx - 118, 760 + q, 236, 580), "#050609", lift=.2)
    dw = 236 * (1 - .74 * o)
    s.paper(P((dx + 118, b.g + 6), (dx + 118, 760 + q), (dx + 118 - dw, 760 + q + 44 * o), (dx + 118 - dw, b.g + 6 + 26 * o)), "#3F5B66", "wood", on="#36505A", lift=.5)
    t = b.sheet(.8, .3)
    tx = x - min(b.w * .33, 640)
    t.paper(rect(tx - 130, 1150 + q, 260, 190), "#8B7B70", lift=.6).paper(rrect(tx - 118, 850 + q, 236, 312, 36), "#15181D", lift=.7)
    for k in range(4):
        t.paper(rect(tx - 118, 896 + q + 62 * k, 236, 9), "#23272E", lift=.2)
    t.paper(rrect(tx - 66, 818 + q, 132, 44, 16), "#15181D", lift=.5)
    l = b.sheet(.95, .3)
    l.ink(curve((L, 742 + q), (x, 812 + q), (b.w + b.m, 730 + q)), "#D8D3C4", 5)
    l.paper(blob((x - 170, 800 + q), (x - 20, 812 + q), (x + 40, 810 + q), (x + 34, 1010 + q), (x + 48, 1096 + q), (x - 60, 1084 + q), (x - 166, 1100 + q), (x - 158, 960 + q)), "#D9D5CC", lift=.7)
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(L, b.g - 30, W, 2000), "#6C625B", "scribble", on="#756A63")


# ---------------------------------------------------------------- not on earth, or nowhere

@place
def space(b):
    a = b.sheet(.04, 0, 0)
    a.paper(rect(-b.m, -b.m, b.w + 2 * b.m, 1920 + 2 * b.m), "night", cut=0)
    s = b.sheet(.12, 0, .8)
    for _ in range(int(60 * b.w / 1080)):
        s.paper(star(b.r.uniform(0, b.w), b.r.uniform(30, 1880), b.r.uniform(6, 20), 5, .45, b.r.uniform(0, 70)), b.r.choice(("lemon", "white", "white")), lift=.5)
    p = b.sheet(.3, .3, 1.4)
    p.paper(circle(b.w * .82, 380, 170), "orange").paper(blob((b.w * .82 - 160, 340), (b.w * .82, 300), (b.w * .82 + 164, 350), (b.w * .82, 370)), "marigold", lift=.4).paper(ring(b.w * .82, 384, 280, 70, 26), "sand", cut=0)
    p.paper(circle(b.w * .14, 760, 84), "teal").paper(circle(b.w * .12, 740, 22), "mint", lift=.3).paper(circle(b.w * .16, 790, 15), "mint", lift=.3)
    if b.opt.get("ground", True):
        b.ground("#A9A4B8", amp=30)
        g = b.cuts[-1][0]
        for x, y, r in ((.2, 120, 70), (.62, 220, 96), (.86, 90, 48), (.36, 400, 84)):
            g.paper(ellipse(b.w * x, b.g + y, r, r * .36), "#8D88A0", lift=.3)


@place
def sky(b):
    b.sky(clouds=2)
    for i, (par, y, k) in enumerate(((.35, 900, 1.3), (.6, 1300, 1.7), (1.1, 1720, 2.3))):
        s = b.sheet(par, .4, 1.4)
        cc = {"night": "#4A628F", "evening": "#FBE3C6", "rain": "#DDE3E8"}.get(b.time, "white")
        for x in np.arange(-40 + i * 170, b.w + 300, 520):
            s.add(props.make("cloud", c=tint(cc, -.05 * (2 - i)))[0], x, y + b.r.uniform(-60, 60), k)


def _clip(pts, x0, y0, x1, y1):
    """The part of a polygon that lies inside a rectangle."""
    for axis, lim, keep in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for i, p in enumerate(pts):
            q = pts[i - 1]
            pin, qin = (p[axis] - lim) * keep >= 0, (q[axis] - lim) * keep >= 0
            if pin != qin:
                f = (lim - q[axis]) / (p[axis] - q[axis])
                out.append((q[0] + (p[0] - q[0]) * f, q[1] + (p[1] - q[1]) * f))
            if pin:
                out.append(p)
        pts = out
        if not pts:
            break
    return pts


@place
def plain(b):
    """One sheet of coloured paper. color=, pattern=, rays=True for a sunburst."""
    c = b.opt.get("color", "marigold")
    a = b.sheet(.2, 0, 0)
    a.paper(rect(-b.m, -b.m, b.w + 2 * b.m, 1920 + 2 * b.m), c, b.opt.get("pattern"), b.opt.get("on"), cut=0)
    if b.opt.get("rays"):
        cx, cy = b.w / 2, b.opt.get("rays_y", 960)
        n = 14
        R = math.hypot(b.w, 1920) + 2 * b.m
        for i in range(n):
            a0, a1 = 2 * math.pi / n * i, 2 * math.pi / n * (i + .5)
            ray = _clip(((cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)), (cx + R * math.cos(a1), cy + R * math.sin(a1))), -b.m, -b.m, b.w + b.m, 1920 + b.m)
            if len(ray) > 2:
                a.paper(P(*ray), tint(c, .20), lift=.6)
    if b.opt.get("floor", False):
        b.ground(tint(c, -.18))


def make(name, W, H, time="day", seed=1, **opt):
    n = name.lower().replace(" ", "_")
    if n not in PLACES:
        raise ValueError(f"I don't know the place {name!r}. Use one of: {', '.join(sorted(PLACES))}")
    b = Backdrop(W, H, time, seed, **opt)
    PLACES[n](b)
    return b


def names():
    return sorted(PLACES)
