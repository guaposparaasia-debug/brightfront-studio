#!/usr/bin/env python3
"""
generate_sets.py - Roblox classic clothing generator (Python 3.8+ / Pillow only).

Builds 5 original shirt + pants sets (10 textures, 585x559 PNG, transparent outside
the 18 template faces), 5 front-view preview mockups and one contact sheet.
Deterministic: every random choice uses a seeded random.Random, nothing else is random.

Run:   python3 generate_sets.py [output_dir]      (default: ./output next to the script)

Notes
* Torso is painted as ONE 384x128 wrap strip (right|front|left|back) and limbs as one
  256x128 strip each (R limb: left|back|right|front, L limb: front|left|back|right),
  then sliced into faces -> stripes / pleats / hems line up across every seam.
* Pants only use the lowest ZONE px of the torso faces (waistband / hips); the rest of
  the torso area is left transparent so the shirt shows through, like real classic pants.
* Previews composite: shirt torso, pants waistband zone on top, shirt arms, pants legs.
"""
import colorsys
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, SS = 585, 559, 4
RES = getattr(Image, "Resampling", Image)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
SKIN = (233, 188, 150)
ZONE = 10  # px of torso kept by pants (waistband / hips)

# ----------------------------------------------------------------- template
TORSO = dict(up=(231, 8, 128, 64), right=(165, 74, 64, 128), front=(231, 74, 128, 128),
             left=(361, 74, 64, 128), back=(427, 74, 128, 128), down=(231, 204, 128, 64))
RLIMB = dict(up=(217, 289, 64, 64), left=(19, 355, 64, 128), back=(85, 355, 64, 128),
             right=(151, 355, 64, 128), front=(217, 355, 64, 128), down=(217, 485, 64, 64))
LLIMB = dict(up=(308, 289, 64, 64), front=(308, 355, 64, 128), left=(374, 355, 64, 128),
             back=(440, 355, 64, 128), right=(506, 355, 64, 128), down=(308, 485, 64, 64))
PARTS = dict(T=TORSO, R=RLIMB, L=LLIMB)
TORSO_ORDER = ["right", "front", "left", "back"]
RLIMB_ORDER = ["left", "back", "right", "front"]
LLIMB_ORDER = ["front", "left", "back", "right"]
FACE_LIGHT = dict(front=1.0, right=0.98, left=0.9, back=0.9, up=1.07, down=0.72)  # light: upper-left-front


# ----------------------------------------------------------------- colour helpers
def dk(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def mixc(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hue_rgb(t, lo=185, hi=315):
    r, g, b = colorsys.hsv_to_rgb((lo + (hi - lo) * t) / 360.0, 0.62, 1.0)
    return int(r * 255), int(g * 255), int(b * 255)


# ----------------------------------------------------------------- geometry helpers
def ellpts(cx, cy, rx, ry, a0=0, a1=360, n=48):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def bez(p0, p1, p2, p3=None, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        if p3 is None:
            pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
        else:
            pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                        u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def rot(pts, cx, cy, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


def wavy(x0, y0, x1, y1, amp, rng, n=16):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    ph = rng.random() * 6.283
    pts = []
    for i in range(n + 1):
        t = i / n
        o = amp * math.sin(t * math.pi * 1.5 + ph) * math.sin(t * math.pi)
        pts.append((x0 + dx * t + nx * o, y0 + dy * t + ny * o))
    return pts


# ----------------------------------------------------------------- super-sampled canvas
class Cv:
    """Anti-aliased canvas (4x supersampled). Coordinates are in final 1x pixels."""

    def __init__(self, w, h, fill=(0, 0, 0), mode="RGB"):
        self.w, self.h, self.mode = w, h, mode
        self.im = Image.new(mode, (w * SS, h * SS), fill)
        self._d()

    def _d(self):
        self.d = ImageDraw.Draw(self.im, "RGBA") if self.mode == "RGB" else ImageDraw.Draw(self.im)

    @staticmethod
    def _i(v):
        return int(round(v * SS))

    def _s(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        kw = dict(width=max(1, self._i(width))) if outline is not None else {}
        self.d.rectangle([self._i(x0), self._i(y0), self._i(x1) - 1, self._i(y1) - 1], fill=fill, outline=outline, **kw)

    def rrect(self, x0, y0, x1, y1, r, fill=None, outline=None, width=1):
        kw = dict(width=max(1, self._i(width))) if outline is not None else {}
        self.d.rounded_rectangle([self._i(x0), self._i(y0), self._i(x1) - 1, self._i(y1) - 1],
                                 radius=self._i(r), fill=fill, outline=outline, **kw)

    def ell(self, cx, cy, rx, ry, fill=None, outline=None, width=1):
        kw = dict(width=max(1, self._i(width))) if outline is not None else {}
        self.d.ellipse([self._i(cx - rx), self._i(cy - ry), self._i(cx + rx), self._i(cy + ry)],
                       fill=fill, outline=outline, **kw)

    def poly(self, pts, fill=None, outline=None, ow=0.7):
        pts = list(pts)
        if fill is not None:
            self.d.polygon(self._s(pts), fill=fill)
        if outline is not None:
            self.line(pts + [pts[0]], outline, ow, False)

    def line(self, pts, fill, width=1.0, cap=True):
        pts = list(pts)
        wd = max(1, self._i(width))
        self.d.line(self._s(pts), fill=fill, width=wd, joint="curve")
        if cap and width >= 1.4:
            for x, y in (pts[0], pts[-1]):
                r = wd / 2.0
                self.d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=fill)

    def dash(self, pts, fill, dash=3.0, gap=2.0, width=1.0, off=0.0):
        pts = list(pts)
        pat, pos = dash + gap, off
        wd = max(1, self._i(width))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            if L == 0:
                continue
            ux, uy, t = (x1 - x0) / L, (y1 - y0) / L, 0.0
            while t < L - 1e-6:
                ph = pos % pat
                seg = max(min((dash - ph) if ph < dash else (pat - ph), L - t), 0.01)
                if ph < dash:
                    self.d.line([((x0 + ux * t) * SS, (y0 + uy * t) * SS),
                                 ((x0 + ux * (t + seg)) * SS, (y0 + uy * (t + seg)) * SS)], fill=fill, width=wd)
                t += seg
                pos += seg

    def _region(self, layer, pad):
        bb = layer.getbbox()
        if not bb:
            return None
        return (max(0, bb[0] - pad), max(0, bb[1] - pad), min(layer.size[0], bb[2] + pad), min(layer.size[1], bb[3] + pad))

    def glow(self, fn, blur=3.0, gain=1.0):
        t = Cv(self.w, self.h, (0, 0, 0))
        fn(t)
        r = self._region(t.im, int(blur * SS * 3) + 2)
        if r is None:
            return
        im = t.im.crop(r).filter(ImageFilter.GaussianBlur(blur * SS))
        if gain != 1.0:
            im = im.point(lambda v: min(255, int(v * gain)))
        self.im.paste(ImageChops.screen(self.im.crop(r), im), (r[0], r[1]))

    def shadow(self, fn, dx=1.0, dy=1.5, blur=2.0, alpha=110):
        m = Cv(self.w, self.h, 0, "L")
        fn(m)
        r = self._region(m.im, int(blur * SS * 3) + 2)
        if r is None:
            return
        b = m.im.crop(r).filter(ImageFilter.GaussianBlur(blur * SS)).point(lambda v: v * alpha // 255)
        ox, oy = r[0] + int(dx * SS), r[1] + int(dy * SS)
        self.im.paste((0, 0, 0), (ox, oy, ox + b.size[0], oy + b.size[1]), b)

    def clip(self, mask, fn):
        t = Cv(self.w, self.h, (0, 0, 0))
        t.im = self.im.copy()
        t._d()
        fn(t)
        self.im.paste(t.im, mask=mask.im)

    def done(self):
        return self.im.resize((self.w, self.h), RES.BOX)


def mask_cv(w, h, fn):
    m = Cv(w, h, 0, "L")
    fn(m)
    return m


# ----------------------------------------------------------------- small garment motifs
def stitch(c, pts, col=(255, 255, 255, 170), dash=3.0, gap=2.0, w=1.0, shadow=True):
    pts = list(pts)
    if shadow:
        c.dash([(x + 0.5, y + 0.8) for x, y in pts], (0, 0, 0, 80), dash, gap, w)
    c.dash(pts, col, dash, gap, w)


def seam(c, pts, w=1.6, dark=(0, 0, 0, 110), light=(255, 255, 255, 28)):
    pts = list(pts)
    c.line([(x + 0.9, y + 0.6) for x, y in pts], light, w, False)
    c.line(pts, dark, w, False)


def knit(c, x0, y0, x1, y1, step=4, col=(0, 0, 0, 30), hi=(255, 255, 255, 22)):
    for y in range(y0, y1, step):
        for x in range(x0, x1, step):
            c.line([(x, y), (x + step / 2.0, y + step / 2.0 - 0.4), (x + step, y)], col, 0.9, False)
            c.line([(x + .4, y - 1.0), (x + step / 2.0 + .4, y + step / 2.0 - 1.4), (x + step + .4, y - 1.0)], hi, 0.7, False)


def rib(c, x0, y0, x1, y1, base, period=4, dark=90, light=26):
    c.rect(x0, y0, x1, y1, base)
    for x in range(x0, x1, period):
        c.rect(x + period * .5, y0, x + period * .5 + 1.4, y1, (0, 0, 0, dark))
        c.rect(x, y0, x + 1.1, y1, (255, 255, 255, light))


def sparkle(c, x, y, r, col=(255, 255, 255), glow=True):
    pts = [(x, y - r), (x + r * .22, y - r * .22), (x + r, y), (x + r * .22, y + r * .22),
           (x, y + r), (x - r * .22, y + r * .22), (x - r, y), (x - r * .22, y - r * .22)]
    if glow:
        c.glow(lambda t: t.poly(pts, col + (255,)), blur=1.6)
    c.poly(pts, col + (255,))


def aura_ring(c, cx, cy, r, w=2.4, glow=3.0):
    def ring(t, wid, a=255):
        n = 72
        for i in range(n):
            t0, t1 = i / n * 2 * math.pi, (i + 1.3) / n * 2 * math.pi
            col = hue_rgb(0.5 + 0.5 * math.sin(t0 + 0.5)) + (a,)
            t.line([(cx + r * math.cos(t0), cy + r * math.sin(t0)), (cx + r * math.cos(t1), cy + r * math.sin(t1))], col, wid, False)
    c.glow(lambda t: ring(t, w * 2.4), blur=glow)
    c.glow(lambda t: ring(t, w * 1.3), blur=1.1)
    ring(c, w)
    c.ell(cx, cy, r, r, outline=(255, 255, 255, 140), width=0.7)


def frog(c, x, y, s=1.0):
    G, GD = (98, 188, 88), (50, 126, 60)
    for sx in (-5.6, 5.6):
        c.ell(x + sx * s, y - 5.4 * s, 3.9 * s, 3.9 * s, G, GD, .6)
    c.ell(x, y, 9.4 * s, 6.8 * s, G, GD, .7)
    c.ell(x - 2.2 * s, y + 1.2 * s, 5.4 * s, 2.4 * s, (170, 228, 140, 120))
    for sx in (-5.6, 5.6):
        c.rrect(x + (sx - 3.9) * s, y - 7.8 * s, x + (sx + 3.9) * s, y - 2.6 * s, 1.8 * s, (14, 14, 22), (0, 0, 0), .6)
        c.line([(x + (sx - 2.8) * s, y - 3.5 * s), (x + (sx - .6) * s, y - 6.6 * s)], (255, 255, 255, 170), .8, False)
    c.line([(x - 1.8 * s, y - 5.4 * s), (x + 1.8 * s, y - 5.4 * s)], (14, 14, 22), 1.1, False)
    c.ell(x - 1.6 * s, y - .2 * s, .55, .55, GD)
    c.ell(x + 1.6 * s, y - .2 * s, .55, .55, GD)
    c.line([(x - 5 * s, y + 2.2 * s), (x - 2.4 * s, y + 4.3 * s), (x + 2.4 * s, y + 4.3 * s), (x + 5 * s, y + 2.2 * s)], GD, .9, False)


def bow(c, x, y, s, col):
    d, l = dk(col, .68), mixc(col, (255, 255, 255), .5)
    for sg in (-1, 1):
        lobe = [(x, y), (x + sg * s * .9, y - s * .95), (x + sg * s * 2.0, y - s * .75),
                (x + sg * s * 2.1, y + .1 * s), (x + sg * s * 1.9, y + s * .85), (x + sg * s * .9, y + s)]
        c.poly(lobe, col, d)
        c.line([(x + sg * s * .5, y), (x + sg * s * 1.7, y - s * .25)], d + (150,), .7, False)
        c.line([(x + sg * s * .9, y - s * .7), (x + sg * s * 1.8, y - s * .55)], l + (210,), .8, False)
    c.poly([(x - s * .3, y + s * .5), (x - s * 1.3, y + s * 2.5), (x - s * .2, y + s * 2.0)], col, d)
    c.poly([(x + s * .3, y + s * .5), (x + s * 1.3, y + s * 2.5), (x + s * .2, y + s * 2.0)], col, d)
    c.ell(x, y, s * .62, s * .72, col, d, .6)
    c.ell(x - s * .15, y - s * .2, s * .2, s * .25, l + (230,))


def orange(c, x, y, r):
    c.ell(x, y, r, r, (244, 142, 34), (190, 90, 14), .7)
    c.ell(x - r * .35, y - r * .38, r * .38, r * .26, (255, 208, 134, 175))
    for dx, dy in ((.3, .2), (-.2, .45), (.45, -.2), (0, -.1), (-.5, .1)):
        c.ell(x + dx * r, y + dy * r, .5, .5, (190, 92, 14, 170))
    leaf = [(x + r * .1, y - r * .95), (x + r * .5, y - r * 1.6), (x + r * 1.3, y - r * 1.3), (x + r * .9, y - r * .7)]
    c.poly(leaf, (96, 160, 72), (52, 104, 44))
    c.line([(x + r * .2, y - r * .95), (x + r * 1.05, y - r * 1.25)], (170, 215, 130, 200), .6, False)


def cone(c, cx, base_y, h, bw, ang=0.0):
    """Traffic-cone motif (orange, two reflective bands), tilted around its base."""
    tip = 1.7
    hw = lambda f: bw * (1 - f) + tip * f
    ry = bw * .26
    arc = ellpts(cx, base_y, bw, ry, 0, 180, 24)
    body = [(cx - tip, base_y - h), (cx + tip, base_y - h)] + [(x, y) for x, y in arc]
    R = lambda p: rot(p, cx, base_y, ang)
    c.shadow(lambda m: m.poly(R(body), 255), 1.0, 1.4, 1.3, 90)
    c.poly(R(body), (255, 120, 28), (170, 64, 8))
    for f0, f1 in ((.26, .42), (.56, .72)):
        band = [(cx - hw(f0), base_y - h * f0), (cx + hw(f0), base_y - h * f0), (cx + hw(f1), base_y - h * f1), (cx - hw(f1), base_y - h * f1)]
        c.poly(R(band), (250, 250, 252), (200, 200, 208))
    c.poly(R([(cx + bw * .05, base_y - h), (cx + tip, base_y - h), (cx + bw, base_y), (cx + bw * .2, base_y + ry * .9)]), (0, 0, 0, 36))
    c.poly(R([(cx - tip - .2, base_y - h + 1), (cx - tip + 1.1, base_y - h + 1), (cx - bw + 3, base_y), (cx - bw + 1, base_y)]), (255, 255, 255, 80))
    c.poly(R([(cx - tip, base_y - h), (cx + tip, base_y - h), (cx + tip, base_y - h - 2.4), (cx - tip, base_y - h - 2.4)]), (255, 150, 60), (170, 64, 8))


def numerals(c, cx, cy, h):
    cw, gap, sw = h * .62, h * .1, h * .2
    paths = []
    for ox, kind in ((cx - (cw + gap) / 2, 6), (cx + (cw + gap) / 2, 7)):
        P = lambda p, ox=ox: (ox + p[0] * cw, cy + p[1] * h)
        if kind == 6:
            paths.append([P(p) for p in bez((.36, -.47), (-.5, -.55), (-.46, .18), n=20)])
            paths.append([P(p) for p in ellpts(0, .2, .46, .3, 0, 360, 48)])
        else:
            paths.append([P(p) for p in [(-.44, -.47), (.44, -.47), (-.14, .5)]])
    for dx, dy, wd, col in ((2.2, 2.6, sw + 4.4, (8, 22, 72, 235)), (0, 0, sw + 3.8, (244, 190, 48)), (0, 0, sw, (250, 250, 252))):
        for p in paths:
            c.line([(x + dx, y + dy) for x, y in p], col, wd)
    for p in paths:
        c.line([(x - .7, y - .7) for x, y in p], (255, 255, 255, 110), 1.0, False)
        c.line([(x + 1.6, y + 1.6) for x, y in p], (150, 160, 190, 70), 1.0, False)


# ----------------------------------------------------------------- limb helper
class Limb:
    def __init__(self, side):
        self.side = side
        self.order = RLIMB_ORDER if side == "R" else LLIMB_ORDER
        self.x0 = {n: i * 64 for i, n in enumerate(self.order)}
        self.outer = "right" if side == "R" else "left"
        self.inner = "left" if side == "R" else "right"

    def x(self, face, u):
        """u = px from the OUTER edge for front/back faces (mirrored for the other limb)."""
        x0 = self.x0[face]
        if face == "front":
            return x0 + (u if self.side == "R" else 64 - u)
        if face == "back":
            return x0 + (64 - u if self.side == "R" else u)
        return x0 + u

    def P(self, face, pts):
        return [(self.x(face, u), y) for u, y in pts]


def hand(s, lm, y0):
    s.rect(0, y0, 256, 128, SKIN)
    for i in range(6):
        s.rect(0, y0 + i, 256, y0 + i + 1, (0, 0, 0, max(0, 66 - i * 12)))
    for face in ("front", "back"):
        for u in (16, 32, 48):
            xx = lm.x0[face] + u
            s.line([(xx, y0 + 7), (xx, 128)], (120, 66, 44, 70), .8, False)


def hand_face():
    f = Cv(64, 64, SKIN)
    f.ell(32, 32, 22, 22, (0, 0, 0, 0), (150, 96, 70, 70), 1)
    for u in (14, 26, 38, 50):
        f.line([(u, 10), (u, 22)], (130, 80, 56, 60), .8, False)
    return f


def sole_face(col, mid):
    f = Cv(64, 64, col)
    f.rrect(5, 3, 59, 61, 12, None, mid, 3)
    for y in range(9, 56, 5):
        f.line([(14, y), (50, y)], (0, 0, 0, 70), 1.4, False)
    return f


def shoes(s, lm, y0, up, acc, mid, sole, lace=True, strap=False, stripes=True, collar=None):
    s.rect(0, y0, 256, 128, up)
    for i in range(6):
        s.rect(0, y0 + i, 256, y0 + i + 1, (0, 0, 0, max(0, 84 - i * 15)))
    if collar:
        s.rect(0, y0, 256, y0 + 2.6, collar)
        s.line([(0, y0 + 2.6), (256, y0 + 2.6)], (0, 0, 0, 70), .8, False)
    s.rect(0, 120.5, 256, 128, mid)
    s.rect(0, 124.6, 256, 128, sole)
    s.line([(0, 120.5), (256, 120.5)], (0, 0, 0, 80), .9, False)
    s.line([(0, 124.6), (256, 124.6)], (0, 0, 0, 70), .9, False)
    for k in range(0, 256, 5):
        s.line([(k + 2, 125.6), (k + 2, 128)], (255, 255, 255, 40), .8, False)
    fx, bx = lm.x0["front"], lm.x0["back"]
    s.rrect(fx + 6, 113.8, fx + 58, 122, 3.6, up, (0, 0, 0, 70), .8)
    s.line([(fx + 6, 118.2), (fx + 58, 118.2)], acc, 1.2, False)
    s.rrect(bx + 22, y0 + 3, bx + 42, 121, 2, acc)
    s.line([(bx + 32, y0 + 3), (bx + 32, 121)], (0, 0, 0, 60), .8, False)
    if lace:
        s.rrect(fx + 23, y0 + 1.5, fx + 41, y0 + 8, 2, (255, 255, 255, 60), (0, 0, 0, 50), .6)
        for yy in (y0 + 3.5, y0 + 6):
            s.line([(fx + 24, yy), (fx + 40, yy)], (255, 255, 255, 190), 1.0, False)
    if strap:
        s.rect(fx + 3, y0 + 6.5, fx + 61, y0 + 9.5, acc)
        s.rrect(fx + 43, y0 + 5.2, fx + 50, y0 + 10.8, 1.2, (232, 198, 100), (120, 90, 30), .6)
    if stripes:
        for face in ("left", "right"):
            x0 = lm.x0[face]
            for off in (0, 9):
                s.poly([(x0 + 14 + off, 121), (x0 + 25 + off, y0 + 6), (x0 + 29 + off, y0 + 6), (x0 + 18 + off, 121)], acc)


def waist(t, band, thread, loops=(82, 174, 288, 352, 32, 224), button=None):
    t.rect(0, 118, 384, 128, band)
    t.line([(0, 118.4), (384, 118.4)], (0, 0, 0, 90), 1, False)
    for yy in (120.2, 126.4):
        stitch(t, [(0, yy), (384, yy)], thread, 3, 2, .8, False)
    for x in loops:
        t.rect(x - 2.8, 116.6, x + 2.8, 128, dk(band, 1.14))
        t.line([(x - 2.8, 117), (x - 2.8, 128)], (0, 0, 0, 90), .8, False)
        t.line([(x + 2.8, 117), (x + 2.8, 128)], (255, 255, 255, 40), .8, False)
    if button:
        t.ell(128, 123.4, 3.3, 3.3, button, dk(button, .5), .8)
        t.ell(127.2, 122.6, 1.1, 1.1, (255, 255, 255, 150))


def patch(s, cx, cy, w, h, ang, fill, thread=(255, 255, 255, 180)):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    R = lambda pts: [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]
    outer = R([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
    inner = R([(-w / 2 + 2, -h / 2 + 2), (w / 2 - 2, -h / 2 + 2), (w / 2 - 2, h / 2 - 2), (-w / 2 + 2, h / 2 - 2)])
    s.shadow(lambda m: m.poly(outer, 255), .8, 1.3, 1.3, 140)
    s.poly(outer, fill, dk(fill, .6))
    stitch(s, inner + [inner[0]], thread, 2.4, 1.8, .8)


# ----------------------------------------------------------------- surface finishing
def grain(img, seed, amt=12):
    rng = random.Random(seed)
    w, h = img.size
    n = Image.frombytes("L", (w, h), bytes(rng.getrandbits(8) for _ in range(w * h))).filter(ImageFilter.GaussianBlur(0.6))
    n = ImageOps.autocontrast(n)
    m = n.point(lambda v: 255 - int(amt * v / 255))
    return ImageChops.multiply(img, Image.merge("RGB", (m, m, m)))


def mottle(img, seed, amt=30, cell=5):
    rng = random.Random(seed)
    w, h = img.size
    sw, sh = w // cell + 2, h // cell + 2
    n = Image.frombytes("L", (sw, sh), bytes(rng.getrandbits(8) for _ in range(sw * sh))).resize((w, h), RES.BICUBIC)
    n = ImageOps.autocontrast(n)
    m = n.point(lambda v: 255 - int(amt * v / 255))
    return ImageChops.multiply(img, Image.merge("RGB", (m, m, m)))


def fuzz(img, seed, count=700, col=(255, 255, 255, 46)):
    rng = random.Random(seed)
    c = Cv(img.size[0], img.size[1], (0, 0, 0))
    c.im = img.resize((img.size[0] * SS, img.size[1] * SS), RES.BICUBIC)
    c._d()
    for _ in range(count):
        x, y, a = rng.uniform(0, img.size[0]), rng.uniform(0, img.size[1]), rng.uniform(0, 6.28)
        c.line([(x, y), (x + math.cos(a) * 2.4, y + math.sin(a) * 2.4)], col, .6, False)
    return c.done()


class Folds:
    """Soft fold shadows (multiply) with a lit rim (screen), blurred - light from upper-left."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.sh = Image.new("L", (w * 2, h * 2), 255)
        self.hi = Image.new("L", (w * 2, h * 2), 0)
        self.ds, self.dh = ImageDraw.Draw(self.sh), ImageDraw.Draw(self.hi)

    def add(self, pts, width=4.0, depth=55, lit=30):
        P = [(x * 2, y * 2) for x, y in pts]
        self.ds.line(P, fill=max(0, 255 - int(depth)), width=int(width * 2), joint="curve")
        o = width * 1.5
        self.dh.line([(x - o, y - o * .6) for x, y in P], fill=int(lit), width=max(2, int(width * 1.2)), joint="curve")

    def apply(self, img, blur=2.0):
        sh = self.sh.filter(ImageFilter.GaussianBlur(blur * 2)).resize((self.w, self.h), RES.BOX)
        hi = self.hi.filter(ImageFilter.GaussianBlur(blur * 2)).resize((self.w, self.h), RES.BOX)
        img = ImageChops.multiply(img, Image.merge("RGB", (sh, sh, sh)))
        return ImageChops.screen(img, Image.merge("RGB", (hi, hi, hi)))


def torso_folds(fo, rng, f):
    for _ in range(f["n"]):
        x, y, L, a = rng.uniform(0, 340), rng.uniform(f["y0"], f["y1"]), rng.uniform(26, 58), rng.uniform(-.3, .3)
        fo.add(wavy(x, y, x + L * math.cos(a), y + L * math.sin(a), 2.4, rng), rng.uniform(3, 6), f["depth"] * rng.uniform(.6, 1.1), f["lit"] * rng.uniform(.6, 1.1))
    for _ in range(f.get("nv", 6)):
        x, y = rng.uniform(4, 380), rng.uniform(8, 60)
        fo.add(wavy(x, y, x + rng.uniform(-6, 6), y + rng.uniform(20, 44), 2.4, rng), rng.uniform(3, 5), f["depth"] * .75, f["lit"] * .75)


def limb_folds(fo, rng, f):
    for i in range(4):
        for _ in range(f["n"]):
            y = rng.uniform(f["y0"], f["y1"])
            fo.add(wavy(i * 64 + 4, y, i * 64 + 60, y + rng.uniform(-5, 5), 2.6, rng), rng.uniform(3, 5.5), f["depth"] * rng.uniform(.6, 1.1), f["lit"] * rng.uniform(.6, 1.1))
        if f.get("elbow"):
            ey = f["elbow"]
            for dy in (-3, 3):
                fo.add(wavy(i * 64 + 3, ey + dy, i * 64 + 61, ey + dy + rng.uniform(-3, 3), 2.2, rng), 3.2, f["depth"] * 1.2, f["lit"])
        x = i * 64 + rng.uniform(14, 50)
        fo.add(wavy(x, 8, x + rng.uniform(-5, 5), 8 + rng.uniform(26, 50), 2.4, rng), 3.6, f["depth"] * .7, f["lit"] * .7)


def prep(img, cfg, seed, kind):
    rng = random.Random(seed)
    if cfg.get("fuzz"):
        img = fuzz(img, seed + 3, cfg["fuzz"])
    img = grain(img, seed, cfg.get("grain", 10))
    if cfg.get("mottle"):
        img = mottle(img, seed + 7, cfg["mottle"])
    fo = Folds(*img.size)
    if kind == "torso":
        torso_folds(fo, rng, cfg["torso"])
    else:
        limb_folds(fo, rng, cfg["limb"])
    return fo.apply(img)


_LIGHT = {}


def light_maps(w, h, edge, side, hi):
    key = (w, h, edge, side, hi)
    if key not in _LIGHT:
        m, l = [], []
        for y in range(h):
            v = (y + .5) / h * 2 - 1
            for x in range(w):
                u = (x + .5) / w * 2 - 1
                d = min(x + .5, w - x - .5, y + .5, h - y - .5)
                mm = 1 - edge * math.exp(-d / 3.6) - side * abs(u) ** 2.4 - .07 * max(0, v) ** 2
                ll = hi * math.exp(-((u + .2) ** 2 * 2.0 + (v + .3) ** 2 * 2.4))
                m.append(max(0, min(255, int(255 * mm))))
                l.append(max(0, min(255, int(255 * ll))))
        a, b = Image.new("L", (w, h)), Image.new("L", (w, h))
        a.putdata(m)
        b.putdata(l)
        _LIGHT[key] = (a, b)
    return _LIGHT[key]


def finish_face(img, name, cfg):
    w, h = img.size
    a, b = light_maps(w, h, cfg.get("edge", .34), cfg.get("side", .14), cfg.get("hi", .15))
    img = ImageChops.multiply(img, Image.merge("RGB", (a, a, a)))
    img = ImageChops.screen(img, Image.merge("RGB", (b, b.point(lambda v: int(v * .96)), b.point(lambda v: int(v * .9)))))
    f = FACE_LIGHT[name]
    return img.point(lambda v: min(255, int(v * f)))


def build(parts, cfg, pants, seed):
    faces = {}
    T = prep(parts["T"], cfg, seed, "torso")
    x = 0
    for n in TORSO_ORDER:
        w = TORSO[n][2]
        crop = T.crop((x, 0, x + w, 128))
        x += w
        off = (0, 0)
        if pants:
            crop, off = crop.crop((0, 128 - ZONE, w, 128)), (0, 128 - ZONE)
        faces[("T", n)] = (finish_face(crop, n, cfg), off)
    if not pants:
        faces[("T", "up")] = (finish_face(parts["Tup"], "up", cfg), (0, 0))
    faces[("T", "down")] = (finish_face(parts["Tdown"], "down", cfg), (0, 0))
    for part, order in (("R", RLIMB_ORDER), ("L", LLIMB_ORDER)):
        S = prep(parts[part], cfg, seed + (11 if part == "R" else 23), "limb")
        for i, n in enumerate(order):
            faces[(part, n)] = (finish_face(S.crop((i * 64, 0, i * 64 + 64, 128)), n, cfg), (0, 0))
        faces[(part, "up")] = (finish_face(parts[part + "up"], "up", cfg), (0, 0))
        faces[(part, "down")] = (finish_face(parts[part + "down"], "down", cfg), (0, 0))
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (part, name), (img, off) in faces.items():
        x, y, _, _ = PARTS[part][name]
        canvas.paste(img.convert("RGBA"), (x + off[0], y + off[1]))
    return canvas


def cap_face(col, ring=None, w=64, h=64):
    f = Cv(w, h, col)
    if ring:
        f.ell(w / 2, h / 2, w * .34, h * .34, None, ring, 1)
        stitch(f, ellpts(w / 2, h / 2, w * .4, h * .4), (255, 255, 255, 70), 2.5, 2.5, .8, False)
    return f


def done_all(**kw):
    return {k: v.done() for k, v in kw.items()}


# ================================================================== SET 1  AURA
def hoodie_sleeve(lm, BASE, HEM):
    s = Cv(256, 128, BASE)
    ix = lm.x0[lm.inner] + 32
    seam(s, [(ix, 14), (ix, 100)])
    stitch(s, [(ix + 2.2, 14), (ix + 2.2, 99)], (125, 125, 142, 115), 2.5, 2.5, .8, False)
    seam(s, [(0, 12), (256, 12)], 1.2)
    stitch(s, [(0, 14.6), (256, 14.6)], (125, 125, 142, 110), 3, 2.5, .8, False)
    rib(s, 0, 102, 256, 116, HEM, 4, 110, 22)
    s.line([(0, 102), (256, 102)], (0, 0, 0, 150), 1.4, False)
    stitch(s, [(0, 100.4), (256, 100.4)], (125, 125, 142, 110), 3, 2, .8, False)
    hand(s, lm, 116)
    ox = lm.x0[lm.outer] + 32
    s.ell(ox, 40, 6.4, 6.4, (14, 10, 34, 220))
    aura_ring(s, ox, 40, 6.4, 1.5, 2.0)
    sparkle(s, ox + 9, 30, 2.2)
    return s


def aura_set():
    BASE, HEM, BAND, ST = (27, 27, 34), (21, 21, 27), (38, 38, 48), (125, 125, 142, 115)
    t = Cv(384, 128, BASE)
    for sx in (32, 224):
        seam(t, [(sx, 8), (sx, 110)])
        stitch(t, [(sx + 2.2, 8), (sx + 2.2, 108)], ST, 2.5, 2.5, .8, False)
    for xs in (128, 320):
        for sg in (-1, 1):
            p = bez((xs + sg * 58, 0), (xs + sg * 63, 14), (xs + sg * 59, 34))
            seam(t, p, 1.2)
            stitch(t, [(x - sg * 2, y) for x, y in p], ST, 2.5, 2.5, .8, False)
    # --- front: hood band, drawstrings, ring + frog, kangaroo pocket
    t.ell(128, 0, 40, 25, BAND)
    t.ell(128, 0, 29, 15, (8, 8, 12))
    t.ell(128, 0, 40, 25, outline=(95, 95, 118, 150), width=1)
    stitch(t, ellpts(128, 0, 34.5, 20, 0, 180), ST, 2.6, 2.2, .8, False)
    pk = [(84, 90), (172, 90), (181, 112), (75, 112)]
    t.shadow(lambda m: m.poly(pk, 255), .5, 1.8, 1.6, 140)
    t.poly(pk, (34, 34, 44))
    t.line([(84, 90), (172, 90)], (78, 78, 96, 170), 1.0, False)
    stitch(t, [(88, 92.6), (168, 92.6)], ST, 3, 2, .8)
    for sg, xo in ((-1, 88), (1, 168)):
        t.line([(xo, 93.5), (xo + sg * -8 * -1, 108)], (0, 0, 0, 180), 2.0, False)
        t.line([(xo + 1, 93.5), (xo + 1 + sg * 8, 108)], (255, 255, 255, 30), .8, False)
    aura_ring_bg = (14, 10, 34, 235)
    t.ell(128, 64, 15.6, 15.6, aura_ring_bg)
    t.glow(lambda c: c.ell(128, 64, 12, 12, (70, 34, 150)), blur=4)
    t.dash(ellpts(128, 64, 23, 23, 0, 360, 72), (190, 170, 255, 120), 1.6, 2.6, .9)
    aura_ring(t, 128, 64, 17, 2.4)
    frog(t, 128, 66.5, .95)
    for x, y, r in ((111, 43, 2.8), (147, 87, 2.4), (108, 86, 2.0)):
        sparkle(t, x, y, r, (225, 215, 255))
    for p0, c1, p1 in (((106, 13), (97, 32), (101, 54)), ((150, 13), (159, 30), (155, 47))):
        pts = bez(p0, c1, p1)
        t.line([(x + .8, y + 1.0) for x, y in pts], (0, 0, 0, 120), 2.3, False)
        t.line(pts, (238, 238, 246), 2.1)
        t.line([(x - .4, y - .3) for x, y in pts], (255, 255, 255, 130), .7, False)
        t.rrect(p1[0] - 1.5, p1[1], p1[0] + 1.5, p1[1] + 5.5, 1.2, (196, 200, 212), (70, 70, 82), .5)
        t.ell(p0[0], p0[1], 1.9, 1.9, (190, 194, 206), (60, 60, 72), .6)
    # --- back: hood bump + big ring
    hood = ellpts(320, 0, 42, 46, 0, 180, 40)
    t.shadow(lambda m: m.poly(hood, 255), 0, 3.2, 2.6, 170)
    t.poly(hood, (40, 40, 51))
    t.ell(320, 0, 42, 46, outline=(92, 92, 114, 140), width=1)
    t.ell(320, 0, 30, 33, outline=(0, 0, 0, 80), width=2)
    t.ell(320, 0, 29, 32, outline=(255, 255, 255, 26), width=1)
    for sg in (-1, 1):
        p = bez((320 + sg * 22, 2), (320 + sg * 26, 22), (320 + sg * 18, 38))
        t.line(p, (0, 0, 0, 90), 2.4, False)
        t.line([(x - sg * 2, y - .5) for x, y in p], (255, 255, 255, 36), 1.0, False)
    seam(t, [(320, 0), (320, 46)], 1.2)
    stitch(t, [(317.8, 1), (317.8, 45)], ST, 2.5, 2.5, .8, False)
    stitch(t, [(322.2, 1), (322.2, 45)], ST, 2.5, 2.5, .8, False)
    t.ell(320, 80, 19, 19, aura_ring_bg)
    t.glow(lambda c: c.ell(320, 80, 15, 15, (70, 34, 150)), blur=5)
    t.dash(ellpts(320, 80, 26, 26, 0, 360, 80), (190, 170, 255, 120), 1.6, 2.6, .9)
    aura_ring(t, 320, 80, 19.5, 2.6)
    for x, y, r in ((290, 66, 3.0), (352, 94, 2.6), (350, 58, 2.0), (292, 98, 2.2)):
        sparkle(t, x, y, r, (225, 215, 255))
    # --- hem
    rib(t, 0, 112, 384, 128, HEM, 4, 110, 22)
    t.line([(0, 112), (384, 112)], (0, 0, 0, 160), 1.5, False)
    stitch(t, [(0, 110.2), (384, 110.2)], ST, 3, 2, .8, False)
    # --- up / down
    up = Cv(128, 64, BASE)
    up.poly(ellpts(64, 0, 46, 24, 0, 180), (42, 42, 53))
    up.ell(64, 36, 40, 26, BAND)
    up.ell(64, 38, 27, 17, (8, 8, 12))
    up.ell(64, 36, 40, 26, outline=(95, 95, 118, 150), width=1)
    stitch(up, ellpts(64, 36, 34, 21), ST, 2.6, 2.2, .8, False)
    for x in (14, 114):
        stitch(up, [(x, 4), (x, 60)], ST, 2.5, 2.5, .8, False)
    down = Cv(128, 64, HEM)
    for x in range(0, 128, 4):
        down.line([(x + 2, 0), (x + 2, 64)], (0, 0, 0, 70), 1.2, False)
    down.ell(64, 32, 44, 22, (10, 10, 14, 120))
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    for side in ("R", "L"):
        lm = Limb(side)
        parts[side] = hoodie_sleeve(lm, BASE, HEM).done()
        parts[side + "up"] = cap_face(BASE, (60, 60, 74, 150)).done()
        parts[side + "down"] = hand_face().done()
    cfg = dict(edge=.40, side=.16, hi=.10, grain=8,
               torso=dict(y0=40, y1=104, n=10, nv=7, depth=80, lit=40),
               limb=dict(y0=26, y1=94, n=2, depth=80, lit=40, elbow=58))
    shirt = build(parts, cfg, False, 101)

    # --- jeans
    DEN = (66, 106, 170)
    t = Cv(384, 128, DEN)
    waist(t, (52, 88, 148), (238, 178, 72, 210), button=(186, 190, 202))
    t.line([(128, 123), (128, 128)], (0, 0, 0, 90), 1, False)
    t.line([(320, 119), (320, 128)], (0, 0, 0, 70), 1, False)
    up = Cv(128, 64, DEN)
    down = Cv(128, 64, dk(DEN, .8))
    seam(down, [(64, 0), (64, 64)], 1.4)
    seam(down, [(0, 32), (128, 32)], 1.4)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    TH = (238, 178, 72, 225)
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, DEN)
        for x in range(-128, 256, 3):
            s.line([(x, 0), (x + 128, 128)], (255, 255, 255, 9), .9, False)
        for sgn in (-1, 1):  # whiskers
            s.poly(lm.P("front", [(44 + sgn * 4, 5), (60, 9), (57, 12), (40 + sgn * 4, 8)]), (255, 255, 255, 30))
            s.poly(lm.P("front", [(40, 12), (60, 17), (57, 19.5), (37, 15)]), (255, 255, 255, 24))
        s.ell(lm.x("front", 32), 62, 20, 12, (190, 215, 245, 36))
        s.ell(lm.x("back", 32), 60, 18, 8, (20, 36, 80, 52))
        for x in (lm.x0[lm.outer] + 32, lm.x0[lm.inner] + 32):
            seam(s, [(x, 0), (x, 100)], 1.5)
            for dx in (-2.4, 2.4):
                stitch(s, [(x + dx, 0), (x + dx, 99)], TH, 3, 2, .8, False)
        # front pocket opening
        po = bez((22, 0), (6, 9), (0, 28))
        s.line(lm.P("front", po), (0, 0, 0, 110), 2.0, False)
        stitch(s, lm.P("front", [(x + 2.2, y + 1.2) for x, y in po]), TH, 3, 2, .8)
        # fly
        if side == "R":
            stitch(s, lm.P("front", [(57, 0), (57, 20)] + bez((57, 20), (57, 28), (47, 29), n=8)), TH, 3, 2, .8)
        else:
            stitch(s, lm.P("front", [(58, 0), (58, 26)]), TH, 3, 2, .8)
            s.rect(*(lambda a, b: (min(a, b), 2, max(a, b), 5))(lm.x("front", 57), lm.x("front", 59)), (180, 184, 196))
        # back pockets
        bp = [(8, 6), (40, 6), (40, 25), (24, 32), (8, 25)]
        s.shadow(lambda m: m.poly(lm.P("back", bp), 255), .6, 1.3, 1.2, 110)
        s.poly(lm.P("back", bp), (72, 114, 178), (36, 62, 108))
        stitch(s, lm.P("back", [(11, 9), (37, 9), (37, 23.5), (24, 29), (11, 23.5), (11, 9)]), TH, 3, 2, .8)
        stitch(s, lm.P("back", [(12, 14), (24, 25), (36, 14)]), TH, 3, 2, .8, False)
        # patches
        if side == "R":
            patch(s, lm.x("front", 30), 62, 26, 22, -6, (230, 210, 160))
            patch(s, lm.x(lm.outer, 32), 46, 26, 18, 10, (150, 182, 224))
            sparkle(s, lm.x("front", 30), 62, 4.2, (200, 90, 90), False)
        else:
            patch(s, lm.x("front", 30), 34, 24, 20, 7, (152, 58, 70))
            for dx, dy in ((-6, -4), (0, 4), (6, -4)):
                s.ell(lm.x("front", 30) + dx, 34 + dy, 1.1, 1.1, (255, 255, 255, 190))
            patch(s, lm.x("back", 32), 80, 22, 16, -9, (56, 150, 150))
        # chain loop (right leg only)
        if side == "R":
            p0, c1, p1 = (10, 4), (17, 58), (38, 22)
            pts = bez(p0, c1, p1, n=40)
            acc = 0.0
            links = []
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                acc += math.hypot(xb - xa, yb - ya)
                if acc >= 3.0:
                    links.append((xb, yb, math.atan2(yb - ya, xb - xa)))
                    acc = 0.0
            for i, (u, y, a) in enumerate(links):
                x = lm.x("front", u)
                s.ell(x + .6, y + 1.2, 2, 1.2, (0, 0, 0, 70))
                if i % 2 == 0:
                    dx, dy = math.cos(a) * 1.8, math.sin(a) * 1.8
                    s.line([(x - dx, y - dy), (x + dx, y + dy)], (70, 76, 90), 2.3, False)
                    s.line([(x - dx, y - dy), (x + dx, y + dy)], (214, 220, 232), 1.3, False)
                else:
                    s.ell(x, y, 1.15, 1.15, (206, 212, 224), (70, 76, 90), .5)
            s.ell(lm.x("front", 10), 4, 2.2, 2.2, None, (214, 220, 232), 1.1)
            s.ell(lm.x("front", 38.5), 22, 2.4, 2.4, (206, 212, 224), (70, 76, 90), .7)
            s.ell(lm.x("front", 37.8), 21.2, .8, .8, (255, 255, 255, 220))
        # cuff + shoes
        s.rect(0, 94, 256, 108, (92, 134, 192))
        s.rect(0, 94, 256, 98, (0, 0, 0, 55))
        s.line([(0, 94.2), (256, 94.2)], (255, 255, 255, 50), 1, False)
        for yy in (95.8, 106.2):
            stitch(s, [(0, yy), (256, yy)], TH, 3, 2, .8)
        s.rect(0, 108, 256, 110, (30, 54, 96, 190))
        shoes(s, lm, 110, (236, 236, 242), (38, 38, 50), (246, 246, 250), (70, 70, 84))
        parts[side] = s.done()
        parts[side + "up"] = cap_face(DEN).done()
        parts[side + "down"] = sole_face((70, 70, 84), (236, 236, 242)).done()
    cfg = dict(edge=.34, side=.14, hi=.16, grain=12, mottle=34,
               torso=dict(y0=40, y1=100, n=0, nv=0, depth=0, lit=0),
               limb=dict(y0=66, y1=92, n=4, depth=85, lit=44, elbow=None))
    pants = build(parts, cfg, True, 102)
    return shirt, pants


# ================================================================== SET 2  CAPYBARA
def capy_sil(c, cx, cy, col):
    c.rrect(cx - 22, cy - 12, cx + 22, cy + 16, 9, col)
    c.ell(cx - 20, cy - 10, 4, 3.6, col)
    c.ell(cx + 20, cy - 10, 4, 3.6, col)
    c.ell(cx, cy - 15.5, 6.4, 6.4, col)


def capy_face(c, cx, cy):
    BR, MZ, DK = (166, 112, 70), (204, 156, 106), (52, 32, 24)
    c.shadow(lambda m: capy_sil(m, cx, cy, 255), 1.0, 1.5, 1.4, 105)
    for sg in (-1, 1):
        c.ell(cx + sg * 20, cy - 10, 4, 3.6, (126, 84, 52), (88, 56, 32), .7)
        c.ell(cx + sg * 20, cy - 9.8, 1.8, 1.5, (214, 150, 130))
    c.rrect(cx - 22, cy - 12, cx + 22, cy + 16, 9, BR, (112, 74, 44), .8)
    c.ell(cx - 7, cy - 7, 12, 4.5, (192, 140, 92, 110))
    c.rrect(cx - 16, cy + 0.5, cx + 16, cy + 16, 6, MZ, (150, 104, 68), .7)
    c.rrect(cx - 9.5, cy + 1.5, cx + 9.5, cy + 8.5, 3.4, DK)
    c.ell(cx - 3, cy + 3, 3.6, 1.0, (255, 255, 255, 70))
    for sg in (-1, 1):
        c.ell(cx + sg * 4.2, cy + 5.6, 1.6, 1.9, (12, 6, 4))
        c.ell(cx + sg * 13, cy - 4, 2.1, 2.5, (22, 14, 12))
        c.ell(cx + sg * 13 - .6, cy - 4.8, .7, .7, (255, 255, 255, 230))
        c.line([(cx + sg * 16, cy - 6.2), (cx + sg * 10, cy - 5.8)], (84, 52, 34), 1.0, False)
        c.ell(cx + sg * 17, cy + 3.5, 3.6, 2.4, (228, 130, 112, 80))
        for k in range(3):
            c.ell(cx + sg * (12 + k * 1.2), cy + 10 + k * 1.5, .55, .55, (96, 62, 40, 170))
    c.line([(cx, cy + 8.5), (cx, cy + 11.5)], DK, .9, False)
    c.line([(cx - 5, cy + 12.4), (cx, cy + 11.5), (cx + 5, cy + 12.4)], DK, .9, False)
    orange(c, cx, cy - 15.5, 6.4)


def capy_set():
    CR, RIB, ST = (236, 225, 200), (214, 200, 170), (120, 96, 62, 130)
    STR = ((86, 3.4, (196, 146, 96)), (91.6, 2.8, (240, 150, 62)))
    t = Cv(384, 128, CR)
    for y, h_, col in STR:
        t.rect(0, y, 384, y + h_, col)
    knit(t, 0, 0, 384, 108, 4, (96, 78, 50, 36), (255, 255, 255, 26))
    for sx in (32, 224):
        seam(t, [(sx, 8), (sx, 106)])
        stitch(t, [(sx + 2.2, 8), (sx + 2.2, 106)], ST, 2.5, 2.5, .8, False)
    t.rect(0, 100, 384, 110, (0, 0, 0, 22))
    capy_face(t, 128, 58)
    stitch(t, ellpts(128, 57, 29, 22), (150, 120, 80, 120), 2.5, 2.8, .8, False)
    for cx, ry, ny in ((128, 20, 13), (320, 11, 7)):
        t.ell(cx, 0, 34, ry, RIB)
        for k in range(1, 7):
            t.ell(cx, 0, 34 - k * 1.6, ry - k * (ry / 24.0), outline=(0, 0, 0, 38), width=.8)
        t.ell(cx, 0, 24, ny, (98, 80, 58))
        t.ell(cx, 0, 34, ry, outline=(130, 106, 76, 160), width=1)
        t.ell(cx, 0, 24, ny, outline=(255, 255, 255, 50), width=1)
    t.rect(314, 12, 326, 19, (250, 246, 236), (150, 130, 100), .6)
    stitch(t, [(315, 13.2), (325, 13.2), (325, 17.8), (315, 17.8), (315, 13.2)], (150, 130, 100, 150), 1.2, 1, .5, False)
    t.ell(320, 15.5, 1.4, 1.4, (240, 150, 62))
    # back: fruit + leaves
    t.shadow(lambda m: m.ell(320, 62, 12, 12, 255), 1, 1.6, 1.6, 100)
    orange(t, 320, 62, 11)
    for dx, dy, a in ((-22, 70, -30), (24, 66, 20), (-12, 90, 10)):
        leaf = rot([(320 + dx, 56 + dy), (320 + dx + 4, 56 + dy - 7), (320 + dx + 9, 56 + dy), (320 + dx + 4, 56 + dy + 3)], 320 + dx, 56 + dy, a)
        t.poly(leaf, (110, 168, 82), (60, 112, 50))
    for x, y, r in ((292, 54, 2.4), (350, 80, 2.6), (346, 46, 1.8)):
        sparkle(t, x, y, r, (255, 240, 200), False)
    rib(t, 0, 110, 384, 128, RIB, 4, 80, 26)
    t.line([(0, 110), (384, 110)], (0, 0, 0, 100), 1.3, False)
    up = Cv(128, 64, CR)
    knit(up, 0, 0, 128, 64, 4, (96, 78, 50, 30))
    up.ell(64, 34, 42, 26, RIB)
    for k in range(1, 7):
        up.ell(64, 34, 42 - k * 1.6, 26 - k * 1.1, outline=(0, 0, 0, 38), width=.8)
    up.ell(64, 36, 30, 18, (84, 66, 46))
    up.ell(64, 34, 42, 26, outline=(130, 106, 76, 160), width=1)
    down = Cv(128, 64, RIB)
    for x in range(0, 128, 4):
        down.line([(x + 2, 0), (x + 2, 64)], (0, 0, 0, 60), 1.2, False)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, CR)
        s.rect(0, 34, 256, 37.4, STR[0][2])
        s.rect(0, 40, 256, 42.8, STR[1][2])
        knit(s, 0, 0, 256, 102, 4, (96, 78, 50, 36), (255, 255, 255, 26))
        ix = lm.x0[lm.inner] + 32
        seam(s, [(ix, 14), (ix, 100)])
        stitch(s, [(ix + 2.2, 14), (ix + 2.2, 98)], ST, 2.5, 2.5, .8, False)
        seam(s, [(0, 10), (256, 10)], 1.2)
        s.rect(0, 94, 256, 104, (0, 0, 0, 22))
        rib(s, 0, 104, 256, 119, RIB, 4, 80, 26)
        s.line([(0, 104), (256, 104)], (0, 0, 0, 110), 1.3, False)
        hand(s, lm, 119)
        ox = lm.x0[lm.outer] + 32
        orange(s, ox, 66, 5)
        parts[side] = s.done()
        parts[side + "up"] = cap_face(CR, (170, 146, 110, 150)).done()
        parts[side + "down"] = hand_face().done()
    cfg = dict(edge=.30, side=.12, hi=.16, grain=9, fuzz=300,
               torso=dict(y0=40, y1=104, n=9, nv=7, depth=62, lit=34),
               limb=dict(y0=26, y1=94, n=2, depth=60, lit=32, elbow=62))
    shirt = build(parts, cfg, False, 201)

    # --- cargo pants
    K = (192, 168, 118)
    TH = (112, 88, 52, 220)
    t = Cv(384, 128, K)
    waist(t, (176, 152, 104), TH, button=(150, 120, 70))
    t.line([(128, 123), (128, 128)], (0, 0, 0, 90), 1, False)
    up = Cv(128, 64, K)
    down = Cv(128, 64, dk(K, .8))
    seam(down, [(64, 0), (64, 64)], 1.4)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, K)
        for x in range(-128, 256, 3):
            s.line([(x, 0), (x + 128, 128)], (0, 0, 0, 12), .9, False)
        ox, ix = lm.x0[lm.outer], lm.x0[lm.inner]
        for xx in (ox + 3.5, ox + 60.5):
            stitch(s, [(xx, 2), (xx, 96)], TH, 3, 2, .9)
        seam(s, [(ix + 32, 0), (ix + 32, 96)], 1.5)
        for dx in (-2.4, 2.4):
            stitch(s, [(ix + 32 + dx, 0), (ix + 32 + dx, 95)], TH, 3, 2, .8, False)
        for face in ("front", "back"):
            xx = lm.x0[face] + 32
            s.line([(xx, 6), (xx, 94)], (0, 0, 0, 36), 1.0, False)
            s.line([(xx + 1, 6), (xx + 1, 94)], (255, 255, 255, 34), 1.0, False)
        # cargo pocket
        body = [(ox + 7, 48), (ox + 57, 48), (ox + 58, 90), (ox + 6, 90)]
        s.shadow(lambda m: m.poly(body, 255), .6, 2.2, 1.8, 135)
        s.rrect(ox + 6, 46, ox + 58, 90, 3, (200, 176, 124), (118, 94, 56), .8)
        for xx in (ox + 12, ox + 52):
            s.line([(xx, 50), (xx, 88)], (0, 0, 0, 56), 1.2, False)
            s.line([(xx + 1.2, 50), (xx + 1.2, 88)], (255, 255, 255, 40), .8, False)
        stitch(s, [(ox + 9, 88), (ox + 55, 88)], TH, 3, 2, .8)
        flap = [(ox + 4, 36), (ox + 60, 36), (ox + 60, 52), (ox + 32, 57), (ox + 4, 52)]
        s.shadow(lambda m: m.poly(flap, 255), .4, 2.0, 1.4, 150)
        s.poly(flap, (184, 158, 108), (112, 88, 52))
        stitch(s, [(ox + 7, 39), (ox + 57, 39), (ox + 57, 50.5), (ox + 32, 54.6), (ox + 7, 50.5), (ox + 7, 39)], TH, 3, 2, .8)
        s.ell(ox + 32, 48.6, 2.7, 2.7, (176, 150, 100), (96, 72, 40), .8)
        s.ell(ox + 31.2, 47.8, .9, .9, (255, 240, 210, 220))
        # back pocket + front crease detail
        bp = [(8, 8), (40, 8), (40, 33), (8, 33)]
        s.shadow(lambda m: m.poly(lm.P("back", bp), 255), .6, 1.4, 1.2, 120)
        s.poly(lm.P("back", bp), (198, 174, 124), (112, 88, 52))
        s.poly(lm.P("back", [(8, 8), (40, 8), (40, 17), (24, 20), (8, 17)]), (184, 158, 108), (112, 88, 52))
        stitch(s, lm.P("back", [(10.5, 10), (37.5, 10), (37.5, 16), (24, 18.4), (10.5, 16), (10.5, 10)]), TH, 3, 2, .8)
        s.ell(lm.x("back", 24), 15.4, 1.8, 1.8, (160, 134, 86), (90, 66, 36), .6)
        po = bez((22, 0), (8, 6), (0, 22))
        s.line(lm.P("front", po), (0, 0, 0, 100), 1.8, False)
        stitch(s, lm.P("front", [(x + 2.0, y + 1.2) for x, y in po]), TH, 3, 2, .8)
        # hem + boots
        s.rect(0, 94, 256, 108, (176, 150, 102))
        s.rect(0, 94, 256, 97.5, (0, 0, 0, 50))
        for yy in (96.3, 105.8):
            stitch(s, [(0, yy), (256, yy)], TH, 3, 2, .8)
        s.rect(0, 108, 256, 110, (60, 44, 24, 150))
        shoes(s, lm, 109, (112, 78, 52), (72, 50, 32), (212, 196, 160), (52, 40, 30), collar=(86, 58, 38))
        parts[side] = s.done()
        parts[side + "up"] = cap_face(K).done()
        parts[side + "down"] = sole_face((52, 40, 30), (212, 196, 160)).done()
    cfg = dict(edge=.34, side=.14, hi=.15, grain=11,
               torso=dict(y0=40, y1=100, n=0, nv=0, depth=0, lit=0),
               limb=dict(y0=60, y1=92, n=3, depth=62, lit=34, elbow=None))
    pants = build(parts, cfg, True, 202)
    return shirt, pants


# ================================================================== SET 3  JERSEY 67
def jersey_set():
    BL, DK, GD, WH = (30, 68, 164), (16, 40, 112), (244, 190, 48), (248, 248, 252)

    def mesh(c, x0, y0, x1, y1):
        for y in range(y0, y1, 3):
            for x in range(x0 + (y // 3 % 2) * 1, x1, 3):
                c.ell(x + 1.5, y + 1.5, .55, .55, (0, 0, 0, 52))
                c.ell(x + 2.0, y + 2.0, .4, .4, (255, 255, 255, 18))

    t = Cv(384, 128, BL)
    mesh(t, 0, 0, 384, 112)
    for x0, x1 in ((0, 64), (192, 256)):  # side panels
        t.rect(x0, 0, x1, 112, DK)
        mesh(t, x0, 0, x1, 112)
        xc = (x0 + x1) / 2
        t.rect(xc - 9, 0, xc + 9, 112, GD)
        t.rect(xc - 7.2, 0, xc + 7.2, 112, WH)
        t.rect(xc - 2.2, 0, xc + 2.2, 112, GD)
    for x in (64, 192, 256, 0):
        t.line([(x, 0), (x, 112)], (0, 0, 0, 90), 1.2, False)
    # V neck front
    outer = [(94, 0), (162, 0), (128, 38)]
    t.poly(outer, WH)
    t.line([(94, 0), (128, 38), (162, 0)], GD, 2.6)
    t.poly([(100, 0), (156, 0), (128, 30)], SKIN)
    t.poly([(110, 6), (146, 6), (128, 30)], (150, 98, 70, 90))
    t.line([(100, 0), (128, 30), (156, 0)], (0, 0, 0, 90), 1.2, False)
    # crew neck back
    t.ell(320, 0, 34, 15, WH)
    t.ell(320, 0, 34, 15, outline=GD, width=2.4)
    t.ell(320, 0, 26, 9, SKIN)
    t.ell(320, 0, 26, 9, outline=(0, 0, 0, 90), width=1)
    numerals(t, 128, 66, 46)
    numerals(t, 320, 66, 54)
    for x in (64, 192, 256):
        t.line([(x, 0), (x, 112)], (0, 0, 0, 40), 1.0, False)
    rib(t, 0, 108, 384, 128, DK, 4, 100, 24)
    t.rect(0, 108, 384, 111, GD)
    t.rect(0, 111, 384, 113.5, WH)
    t.line([(0, 108), (384, 108)], (0, 0, 0, 120), 1.2, False)
    t.rect(0, 124.5, 384, 128, GD)
    up = Cv(128, 64, BL)
    mesh(up, 0, 0, 128, 64)
    up.ell(64, 34, 36, 24, WH)
    up.ell(64, 34, 36, 24, outline=GD, width=2.4)
    up.ell(64, 36, 26, 16, SKIN)
    up.ell(64, 36, 26, 16, outline=(0, 0, 0, 80), width=1)
    down = Cv(128, 64, DK)
    for x in range(0, 128, 4):
        down.line([(x + 2, 0), (x + 2, 64)], (0, 0, 0, 60), 1.2, False)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, SKIN)
        s.rect(0, 0, 256, 20, BL)
        mesh(s, 0, 0, 256, 20)
        s.rect(0, 18, 256, 25, WH)
        s.rect(0, 18, 256, 20.2, GD)
        s.rect(0, 23, 256, 25.4, GD)
        s.line([(0, 25.4), (256, 25.4)], (0, 0, 0, 100), 1, False)
        for i in range(7):
            s.rect(0, 25.4 + i, 256, 26.4 + i, (60, 20, 10, max(0, 64 - i * 11)))
        for face in lm.order:  # soft muscle definition
            x0 = lm.x0[face]
            s.ell(x0 + 22, 56, 9, 22, (255, 240, 225, 26))
            s.ell(x0 + 50, 60, 8, 24, (120, 60, 40, 24))
        for face in ("front", "back"):
            s.ell(lm.x0[face] + 30, 64, 14, 7, (120, 62, 44, 22))
        hand(s, lm, 116)
        parts[side] = s.done()
        parts[side + "up"] = cap_face(BL, (200, 210, 240, 140)).done()
        parts[side + "down"] = hand_face().done()
    cfg = dict(edge=.30, side=.14, hi=.15, grain=8,
               torso=dict(y0=40, y1=100, n=7, nv=5, depth=55, lit=32),
               limb=dict(y0=40, y1=96, n=1, depth=30, lit=18, elbow=64))
    shirt = build(parts, cfg, False, 301)

    # --- shorts
    t = Cv(384, 128, BL)
    waist(t, DK, (255, 255, 255, 200), loops=(), button=None)
    t.rect(0, 118, 384, 120.2, GD)
    for x0 in (112, 140):
        t.line([(x0 + 4, 120.5), (x0 + 4, 128)], (255, 255, 255, 240), 1.6, False)
    t.ell(128, 123.2, 2.2, 2.2, WH, (150, 150, 160), .6)
    for xx in (120, 136):
        t.ell(xx, 123, .9, .9, (0, 0, 0, 110))
    up = Cv(128, 64, BL)
    down = Cv(128, 64, dk(BL, .75))
    seam(down, [(64, 0), (64, 64)], 1.4)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, SKIN)
        # skin legs shading
        for face in lm.order:
            x0 = lm.x0[face]
            s.ell(x0 + 22, 84, 8, 26, (255, 240, 225, 26))
            s.ell(x0 + 50, 88, 8, 22, (120, 60, 40, 24))
        for face in ("front",):
            xx = lm.x0[face] + 32
            s.ell(xx, 80, 14, 9, (255, 242, 230, 34))
            s.ell(xx, 91, 12, 5, (120, 62, 44, 30))
        s.ell(lm.x0["back"] + 32, 76, 16, 7, (110, 56, 40, 30))
        # shorts body
        s.rect(0, 0, 256, 62, BL)
        mesh(s, 0, 0, 256, 62)
        ox = lm.x0[lm.outer]
        s.rect(ox, 0, ox + 64, 62, DK)
        mesh(s, ox, 0, ox + 64, 62)
        xc = ox + 32
        s.rect(xc - 9, 0, xc + 9, 62, GD)
        s.rect(xc - 7.2, 0, xc + 7.2, 62, WH)
        s.rect(xc - 2.2, 0, xc + 2.2, 62, GD)
        for xx in (ox, ox + 64):
            s.line([(xx, 0), (xx, 62)], (0, 0, 0, 100), 1.2, False)
        rib(s, 0, 52, 256, 62, DK, 4, 90, 22)
        s.rect(0, 52, 256, 54.4, GD)
        s.rect(0, 54.4, 256, 56.4, WH)
        s.line([(0, 62), (256, 62)], (0, 0, 0, 120), 1.3, False)
        s.rect(0, 59.6, 256, 62, GD)
        for i in range(9):
            s.rect(0, 62 + i, 256, 63 + i, (60, 20, 10, max(0, 92 - i * 11)))
        # shoes: white high-tops
        shoes(s, lm, 108, (244, 244, 248), (34, 64, 150), (250, 250, 252), (36, 40, 60), collar=GD)
        s.rect(0, 108, 256, 110.6, GD)
        parts[side] = s.done()
        parts[side + "up"] = cap_face(BL).done()
        parts[side + "down"] = sole_face((36, 40, 60), (250, 250, 252)).done()
    cfg = dict(edge=.30, side=.13, hi=.15, grain=8,
               torso=dict(y0=40, y1=100, n=0, nv=0, depth=0, lit=0),
               limb=dict(y0=18, y1=58, n=2, depth=58, lit=30, elbow=None))
    pants = build(parts, cfg, True, 302)
    return shirt, pants


# ================================================================== SET 4  DUCK CONE TEE
def duck_set():
    TL, TD, YEL, ORG, WHT = (40, 190, 178), (24, 140, 134), (255, 222, 70), (255, 140, 24), (250, 250, 252)

    def duck(c, cx, cy):
        for sg in (-1, 1):  # wings
            wing = rot(ellpts(cx + sg * 31, cy + 24, 9, 5.2), cx + sg * 31, cy + 24, sg * 30)
            c.poly(wing, (240, 190, 40), (190, 130, 20))
        c.ell(cx, cy + 25, 27, 12.5, YEL, (200, 150, 20), .8)
        c.ell(cx - 6, cy + 22, 14, 5, (255, 244, 170, 120))
        for sg in (-1, 1):  # feet
            fx, fy = cx + sg * 11, cy + 37
            c.poly([(fx, fy - 3), (fx - 7.5, fy + 5), (fx - 3, fy + 3.6), (fx, fy + 6.8), (fx + 3, fy + 3.6), (fx + 7.5, fy + 5)], ORG, (170, 80, 8))
        c.ell(cx, cy, 20, 19, YEL, (200, 150, 20), .9)
        c.ell(cx - 6, cy - 7, 11, 6, (255, 246, 180, 150))
        c.ell(cx + 8, cy + 8, 11, 7, (225, 170, 30, 70))
        c.ell(cx, cy + 9, 15, 7, ORG, (180, 84, 10), .8)
        c.ell(cx, cy + 12, 12.5, 3.8, (232, 108, 12))
        c.ell(cx - 5, cy + 7.2, 1.1, .9, (120, 50, 6))
        c.ell(cx + 5, cy + 7.2, 1.1, .9, (120, 50, 6))
        c.ell(cx - 5, cy + 6.4, 7, 2.2, (255, 190, 100, 110))
        c.line([(cx - 9, cy + 12), (cx, cy + 14), (cx + 9, cy + 12)], (150, 60, 6), .9, False)
        c.ell(cx + 3, cy + 17.5, 3.8, 4.4, (240, 96, 124), (170, 50, 80), .6)
        c.line([(cx + 3, cy + 14.5), (cx + 3, cy + 20)], (170, 50, 80), .7, False)
        for ex, ey, er, px, py, pr in ((cx - 10, cy - 4, 7.4, 2.8, -2.6, 3.4), (cx + 11, cy - 5.5, 5.8, -1.8, 2.2, 2.7)):
            c.ell(ex, ey, er, er, WHT, (30, 30, 30), 1.0)
            c.ell(ex + px, ey + py, pr, pr, (14, 14, 20))
            c.ell(ex + px - .9, ey + py - 1.0, pr * .32, pr * .32, (255, 255, 255))
        c.line([(cx - 17, cy - 13), (cx - 10, cy - 15.5), (cx - 3, cy - 12)], (60, 40, 10), 1.3, False)
        c.line(bez((cx + 22, cy - 22), (cx + 25, cy - 17), (cx + 22, cy - 15)), (60, 150, 240), 2.2, False)
        c.poly([(cx + 24, cy - 14), (cx + 21, cy - 9), (cx + 27, cy - 9)], (90, 170, 255), (30, 90, 180))

    t = Cv(384, 128, TL)
    for cx, cy in ((128, 66), (320, 62)):
        for k in range(18):
            a0, a1 = k * 20, k * 20 + 10
            t.poly([(cx, cy)] + ellpts(cx, cy, 56, 56, a0, a1, 5), (255, 255, 255, 26))
    for sx in (32, 224):
        seam(t, [(sx, 8), (sx, 108)])
        stitch(t, [(sx + 2.2, 8), (sx + 2.2, 106)], (255, 255, 255, 120), 2.5, 2.5, .8, False)
    duck(t, 128, 66)
    cone(t, 130, 47, 27, 13.5, 14)
    for x, y, r in ((82, 52, 3.0), (176, 36, 2.6), (170, 98, 2.4), (84, 92, 2.2)):
        sparkle(t, x, y, r, (255, 244, 170))
    # back: giant cone standing on duck feet
    cone(t, 320, 92, 62, 24, -8)
    for sg in (-1, 1):
        fx, fy = 320 + sg * 11, 100
        t.line([(fx, 93), (fx, fy)], ORG, 2.4, False)
        t.poly([(fx, fy - 1), (fx - 8, fy + 7.5), (fx - 3, fy + 5.5), (fx, fy + 9.5), (fx + 3, fy + 5.5), (fx + 8, fy + 7.5)], ORG, (170, 80, 8))
    t.poly([(317, 26), (326, 14), (333, 20), (326, 22), (332, 30), (322, 27)], YEL, (200, 150, 20))
    for x, y, r in ((284, 46, 3.0), (356, 70, 2.8), (290, 90, 2.2), (352, 36, 2.0)):
        sparkle(t, x, y, r, (255, 244, 170))
    # collars
    for cx, ry in ((128, 15), (320, 10)):
        t.ell(cx, 0, 32, ry, TD)
        for k in range(1, 6):
            t.ell(cx, 0, 32 - k * 1.5, ry - k * ry / 22.0, outline=(0, 0, 0, 36), width=.8)
        t.ell(cx, 0, 24, ry - 7, (22, 100, 98))
        t.ell(cx, 0, 32, ry, outline=ORG, width=1.6)
    # hem
    rib(t, 0, 112, 384, 128, TD, 4, 90, 22)
    t.line([(0, 112), (384, 112)], (0, 0, 0, 120), 1.3, False)
    for x in range(0, 384, 16):
        t.rect(x, 124, x + 8, 128, ORG)
        t.rect(x + 8, 124, x + 16, 128, WHT)
    stitch(t, [(0, 114.2), (384, 114.2)], (255, 160, 60, 200), 3, 2, .8, False)
    up = Cv(128, 64, TL)
    up.ell(64, 34, 40, 26, TD)
    for k in range(1, 6):
        up.ell(64, 34, 40 - k * 1.5, 26 - k * 1.1, outline=(0, 0, 0, 36), width=.8)
    up.ell(64, 36, 28, 17, (20, 92, 90))
    up.ell(64, 34, 40, 26, outline=ORG, width=1.6)
    down = Cv(128, 64, TD)
    for x in range(0, 128, 4):
        down.line([(x + 2, 0), (x + 2, 64)], (0, 0, 0, 60), 1.2, False)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, SKIN)
        s.rect(0, 0, 256, 46, TL)
        ix = lm.x0[lm.inner] + 32
        seam(s, [(ix, 10), (ix, 40)])
        stitch(s, [(ix + 2.2, 10), (ix + 2.2, 39)], (255, 255, 255, 110), 2.5, 2.5, .8, False)
        seam(s, [(0, 8), (256, 8)], 1.2)
        s.rect(0, 38, 256, 47, TD)
        s.rect(0, 38, 256, 40, ORG)
        s.rect(0, 40, 256, 41.6, WHT)
        s.line([(0, 47), (256, 47)], (0, 0, 0, 110), 1.3, False)
        stitch(s, [(0, 44.6), (256, 44.6)], (255, 160, 60, 200), 3, 2, .8, False)
        ox = lm.x0[lm.outer] + 32
        bolt = [(ox + 3, 8), (ox - 7, 21), (ox - 1, 21), (ox - 5, 34), (ox + 8, 17), (ox + 2, 17), (ox + 7, 8)]
        s.shadow(lambda m: m.poly(bolt, 255), .8, 1.2, 1.0, 120)
        s.poly(bolt, YEL, (200, 150, 20), .9)
        for i in range(7):
            s.rect(0, 47 + i, 256, 48 + i, (60, 20, 10, max(0, 80 - i * 11)))
        for face in lm.order:
            x0 = lm.x0[face]
            s.ell(x0 + 22, 82, 8, 26, (255, 240, 225, 24))
            s.ell(x0 + 50, 84, 8, 24, (120, 60, 40, 22))
        hand(s, lm, 116)
        parts[side] = s.done()
        parts[side + "up"] = cap_face(TL, (255, 255, 255, 110)).done()
        parts[side + "down"] = hand_face().done()
    cfg = dict(edge=.30, side=.13, hi=.16, grain=9,
               torso=dict(y0=40, y1=104, n=8, nv=6, depth=56, lit=32),
               limb=dict(y0=14, y1=40, n=1, depth=50, lit=28, elbow=None))
    shirt = build(parts, cfg, False, 401)

    # --- loud pattern pants
    COL = [(236, 40, 150), (255, 224, 40), (36, 208, 228), (96, 46, 190), (130, 232, 56)]

    def zigzag(c, w, h):
        for k in range(-1, 12):
            y0 = -6 + 14 * k
            pts = [(x, y0 + (7 if (x // 16) % 2 else 0)) for x in range(0, w + 17, 16)]
            c.poly(pts + [(w + 16, h), (0, h)], COL[k % 5])
        for k in range(-1, 12):  # dots on violet / pink bands
            y0 = -6 + 14 * k
            if k % 5 in (0, 3):
                for x in range(8, w, 16):
                    c.ell(x, y0 + 10.5 + (7 if (x // 16) % 2 else 0) - 3, 1.7, 1.7, (255, 255, 255, 220) if k % 5 == 3 else (255, 224, 40))
    t = Cv(384, 128, (96, 46, 190))
    t.rect(0, 118, 384, 128, (70, 30, 150))
    waist(t, (70, 30, 150), (255, 224, 40, 230), button=(255, 224, 40))
    up = Cv(128, 64, (96, 46, 190))
    down = Cv(128, 64, (70, 30, 150))
    seam(down, [(64, 0), (64, 64)], 1.4)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, COL[0])
        zigzag(s, 256, 128)
        for x in (lm.x0[lm.outer] + 32, lm.x0[lm.inner] + 32):
            seam(s, [(x, 0), (x, 96)], 1.4)
            for dx in (-2.4, 2.4):
                stitch(s, [(x + dx, 0), (x + dx, 95)], (255, 255, 255, 190), 3, 2, .8, False)
        bp = [(8, 8), (40, 8), (40, 28), (24, 34), (8, 28)]
        s.shadow(lambda m: m.poly(lm.P("back", bp), 255), .6, 1.4, 1.2, 130)
        s.poly(lm.P("back", bp), (40, 20, 90), (20, 8, 50))
        stitch(s, lm.P("back", [(10.5, 10.5), (37.5, 10.5), (37.5, 27), (24, 31.4), (10.5, 27), (10.5, 10.5)]), (255, 224, 40, 230), 3, 2, .8)
        s.ell(lm.x("front", 30), 40, 7, 7, (255, 255, 255, 235), (20, 20, 30), 1.0)
        s.ell(lm.x("front", 30), 40, 3.5, 3.5, ORG)
        s.rect(0, 94, 256, 108, ORG)
        s.rect(0, 94, 256, 97.4, (0, 0, 0, 55))
        for yy in (96.2, 105.8):
            stitch(s, [(0, yy), (256, yy)], (255, 255, 255, 220), 3, 2, .8)
        shoes(s, lm, 109, (140, 240, 40), (255, 40, 160), (255, 244, 130), (40, 40, 56), collar=(255, 40, 160))
        parts[side] = s.done()
        parts[side + "up"] = cap_face(COL[1]).done()
        parts[side + "down"] = sole_face((40, 40, 56), (255, 244, 130)).done()
    cfg = dict(edge=.32, side=.13, hi=.16, grain=8,
               torso=dict(y0=40, y1=100, n=0, nv=0, depth=0, lit=0),
               limb=dict(y0=22, y1=90, n=3, depth=70, lit=36, elbow=None))
    pants = build(parts, cfg, True, 402)
    return shirt, pants


# ================================================================== SET 5  SOFTIE
def lace_collar(c, cx, rx, ry, nrx, nry):
    LACE, LN = (255, 252, 250), (206, 166, 182)
    spots = [(cx + rx * math.cos(math.radians(a)), ry * math.sin(math.radians(a))) for a in range(4, 180, 11)]
    body = ellpts(cx, 0, rx, ry, 0, 180)

    def sil(m):
        m.poly(body, 255)
        for x, y in spots:
            m.ell(x, y, 4.4, 4.4, 255)
    c.shadow(sil, .4, 1.6, 1.4, 120)
    for x, y in spots:
        c.ell(x, y, 4.9, 4.9, LN)
    c.poly(body, LN)
    for x, y in spots:
        c.ell(x, y, 4.3, 4.3, LACE)
    c.poly(ellpts(cx, 0, rx - .6, ry - .6, 0, 180), LACE)
    msk = mask_cv(c.w, c.h, lambda m: (m.poly(body, 255), [m.ell(x, y, 4.3, 4.3, 255) for x, y in spots]))

    def pat(t):
        for yy in range(2, int(ry) + 8, 5):
            for xx in range(int(cx - rx - 4), int(cx + rx + 5), 5):
                xo = xx + (2.5 if (yy // 5) % 2 else 0)
                t.ell(xo, yy, 1.5, 1.5, None, (206, 166, 182, 200), .7)
                t.ell(xo, yy, .4, .4, (206, 166, 182, 200))
    c.clip(msk, pat)
    for x, y in spots:
        c.ell(x, y + 1.0, .9, .9, LN)
    c.ell(cx, 0, nrx, nry, (140, 82, 108))
    c.ell(cx, 0, nrx - 2, nry - 1.5, (110, 62, 88))
    c.ell(cx, 0, nrx, nry, outline=(214, 156, 178), width=1.6)


def softie_set():
    PK, RB, BW = (248, 188, 206), (238, 160, 186), (240, 106, 150)
    ST = (255, 255, 255, 120)
    t = Cv(384, 128, PK)
    knit(t, 0, 0, 384, 110, 4, (150, 70, 100, 34), (255, 255, 255, 34))
    for sx in (32, 224):
        seam(t, [(sx, 8), (sx, 106)])
        stitch(t, [(sx + 2.2, 8), (sx + 2.2, 106)], ST, 2.5, 2.5, .8, False)
    lace_collar(t, 128, 46, 28, 21, 11)
    lace_collar(t, 320, 46, 17, 21, 7)
    bow(t, 128, 27, 4.2, BW)
    bow(t, 320, 22, 4.6, BW)
    sparkle(t, 128, 66, 8.5, (255, 246, 214))
    for x, y, r in ((106, 58, 3.2), (152, 52, 2.6), (150, 82, 3.6), (100, 84, 2.4), (122, 90, 2.0), (136, 46, 1.8)):
        sparkle(t, x, y, r, (255, 255, 255))
    bow(t, 98, 66, 2.8, BW)
    bow(t, 160, 70, 2.8, (236, 132, 170))
    bow(t, 320, 70, 7.5, BW)
    for x, y, r in ((286, 52, 3.4), (354, 60, 3.0), (352, 92, 2.8), (290, 90, 3.0), (320, 98, 2.0), (302, 70, 2.0), (340, 44, 1.8)):
        sparkle(t, x, y, r, (255, 255, 255))
    rib(t, 0, 112, 384, 128, RB, 4, 80, 30)
    t.line([(0, 112), (384, 112)], (0, 0, 0, 90), 1.2, False)
    stitch(t, [(0, 110.2), (384, 110.2)], ST, 3, 2, .8, False)
    up = Cv(128, 64, PK)
    knit(up, 0, 0, 128, 64, 4, (150, 70, 100, 30))
    up.ell(64, 34, 44, 27, (255, 252, 250))
    up.ell(64, 36, 30, 18, (110, 62, 88))
    up.ell(64, 34, 44, 27, outline=(206, 166, 182), width=1.4)
    down = Cv(128, 64, RB)
    for x in range(0, 128, 4):
        down.line([(x + 2, 0), (x + 2, 64)], (0, 0, 0, 60), 1.2, False)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, PK)
        knit(s, 0, 0, 256, 100, 4, (150, 70, 100, 34), (255, 255, 255, 34))
        ix = lm.x0[lm.inner] + 32
        seam(s, [(ix, 14), (ix, 98)])
        stitch(s, [(ix + 2.2, 14), (ix + 2.2, 97)], ST, 2.5, 2.5, .8, False)
        seam(s, [(0, 10), (256, 10)], 1.2)
        ox = lm.x0[lm.outer] + 32
        bow(s, ox, 34, 3.6, BW)
        for face, (px, py, r) in zip(lm.order, ((16, 62, 2.6), (44, 78, 2.2), (22, 52, 2.4), (46, 50, 2.0))):
            sparkle(s, lm.x0[face] + px, py, r, (255, 255, 255))
        rib(s, 0, 100, 256, 114, RB, 4, 80, 30)
        s.line([(0, 100), (256, 100)], (0, 0, 0, 90), 1.2, False)
        for k in range(32):  # scalloped lace cuff edge
            xk = k * 8 + 4
            s.ell(xk, 114, 4.4, 4.4, (206, 166, 182))
        s.rect(0, 100, 256, 114.4, RB)
        rib(s, 0, 100, 256, 114, RB, 4, 80, 30)
        for k in range(32):
            xk = k * 8 + 4
            s.ell(xk, 114, 4.4, 4.4, (206, 166, 182))
        for k in range(32):
            xk = k * 8 + 4
            s.ell(xk, 114, 3.8, 3.8, (255, 252, 250))
            s.ell(xk, 115, .9, .9, (206, 166, 182))
        s.rect(0, 112, 256, 114, (255, 252, 250))
        hand(s, lm, 120)
        parts[side] = s.done()
        parts[side + "up"] = cap_face(PK, (255, 255, 255, 140)).done()
        parts[side + "down"] = hand_face().done()
    cfg = dict(edge=.28, side=.12, hi=.18, grain=7, fuzz=900,
               torso=dict(y0=40, y1=104, n=8, nv=6, depth=50, lit=34),
               limb=dict(y0=26, y1=92, n=2, depth=50, lit=34, elbow=60))
    shirt = build(parts, cfg, False, 501)

    # --- pleated skirt pants
    BK = (24, 22, 28)

    def pleats(c, y0, y1):
        dark = (0, 0, 0, 0)
        for x in range(0, 256, 8):
            for dx, (da, la) in enumerate(((0, 60), (0, 42), (0, 20), (10, 0), (30, 0), (62, 0), (96, 0), (130, 0))):
                if da:
                    c.rect(x + dx, y0, x + dx + 1, y1, (0, 0, 0, da))
                if la:
                    c.rect(x + dx, y0, x + dx + 1, y1, (255, 255, 255, la))
            c.line([(x + 7.6, y0), (x + 7.6, y1)], (0, 0, 0, 70), .8, False)

    t = Cv(384, 128, BK)
    waist(t, (14, 12, 18), (255, 255, 255, 190), loops=(), button=None)
    t.line([(0, 118.6), (384, 118.6)], (255, 255, 255, 120), 1.0, False)
    bow(t, 128, 123.4, 1.7, (240, 130, 170))
    up = Cv(128, 64, BK)
    down = Cv(128, 64, dk(BK, .8))
    seam(down, [(64, 0), (64, 64)], 1.4)
    parts = dict(T=t.done(), Tup=up.done(), Tdown=down.done())
    SOCK = (248, 246, 248)
    for side in ("R", "L"):
        lm = Limb(side)
        s = Cv(256, 128, SKIN)
        for face in lm.order:
            x0 = lm.x0[face]
            s.ell(x0 + 22, 56, 8, 8, (255, 240, 225, 28))
            s.ell(x0 + 50, 56, 8, 8, (120, 60, 40, 22))
        # skirt
        s.rect(0, 0, 256, 46, BK)
        pleats(s, 0, 46)
        s.rect(0, 42, 256, 48, (14, 12, 18))
        s.rect(0, 42, 256, 43, (0, 0, 0, 100))
        s.line([(0, 47.2), (256, 47.2)], (255, 255, 255, 190), 1.0, False)
        for k in range(7):
            s.rect(0, 48 + k, 256, 49 + k, (60, 20, 10, max(0, 56 - k * 8)))
        # knee socks
        s.rect(0, 62, 256, 110, SOCK)
        for x in range(0, 256, 4):
            s.line([(x + 2, 64), (x + 2, 110)], (170, 160, 170, 40), 1.0, False)
        s.rect(0, 62, 256, 74, (255, 255, 255))
        rib(s, 0, 62, 256, 74, (252, 250, 252), 4, 40, 20)
        s.rect(0, 65, 256, 67.2, (246, 150, 180))
        s.rect(0, 69, 256, 71.2, (246, 150, 180))
        s.line([(0, 74), (256, 74)], (150, 130, 140, 90), 1.0, False)
        s.rect(0, 62, 256, 63.4, (0, 0, 0, 36))
        for face in lm.order:  # sock shading
            x0 = lm.x0[face]
            s.rect(x0 + 50, 74, x0 + 64, 110, (120, 100, 120, 34))
            s.rect(x0, 74, x0 + 10, 110, (255, 255, 255, 40))
        for y in (98, 102, 106):
            s.line([(0, y), (256, y)], (150, 130, 146, 60), 1.0, False)
        shoes(s, lm, 110, (26, 24, 30), (232, 198, 100), (246, 244, 240), (60, 54, 62), lace=False, strap=True, stripes=False, collar=None)
        parts[side] = s.done()
        parts[side + "up"] = cap_face(BK).done()
        parts[side + "down"] = sole_face((60, 54, 62), (246, 244, 240)).done()
    cfg = dict(edge=.30, side=.12, hi=.14, grain=7,
               torso=dict(y0=40, y1=100, n=0, nv=0, depth=0, lit=0),
               limb=dict(y0=78, y1=104, n=2, depth=36, lit=22, elbow=None))
    pants = build(parts, cfg, True, 502)
    return shirt, pants


# ================================================================== previews / sheet
def head_img():
    c = Cv(75, 64, SKIN)
    c.ell(37.5, 26, 24, 22, (255, 232, 210, 70))
    for sx in (-1, 1):
        c.ell(37.5 + sx * 13, 28, 3.2, 4.4, (24, 20, 24))
        c.ell(37.5 + sx * 13 - .8, 26.4, 1.0, 1.2, (255, 255, 255, 220))
        c.ell(37.5 + sx * 20, 38, 5, 3, (232, 130, 120, 70))
    c.line(ellpts(37.5, 38, 12, 8, 25, 155, 16), (120, 54, 40), 1.8, False)
    img = finish_face(c.done(), "front", dict(edge=.3, side=.12, hi=.18))
    m = mask_cv(75, 64, lambda k: k.rrect(0, 0, 75, 64, 9, 255)).done()
    out = img.convert("RGBA")
    out.putalpha(m)
    return out


def box(part, name):
    x, y, w, h = PARTS[part][name]
    return (x, y, x + w, y + h)


def preview(shirt, pants):
    Wc, Hc, S = 640, 790, 2
    bg = Image.new("RGB", (Wc, Hc))
    d = ImageDraw.Draw(bg)
    for y in range(Hc):
        t = y / Hc
        d.line([(0, y), (Wc, y)], fill=(int(206 + 34 * t), int(210 + 32 * t), int(220 + 26 * t)))
    d.ellipse([140, 724, 500, 756], fill=(196, 200, 210))
    bg = bg.filter(ImageFilter.GaussianBlur(0)).convert("RGBA")
    shad = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    ImageDraw.Draw(shad).ellipse([150, 724, 490, 758], fill=(40, 44, 60, 70))
    bg = Image.alpha_composite(bg, shad.filter(ImageFilter.GaussianBlur(8)))
    up = lambda im: im.resize((im.size[0] * S, im.size[1] * S), RES.BICUBIC)
    torso = Image.alpha_composite(shirt.crop(box("T", "front")), pants.crop(box("T", "front")))
    place = [
        (up(shirt.crop(box("R", "front"))), (64, 210)),     # character's right arm (viewer left)
        (up(shirt.crop(box("L", "front"))), (448, 210)),
        (up(pants.crop(box("R", "front"))), (192, 466)),
        (up(pants.crop(box("L", "front"))), (320, 466)),
        (up(torso), (192, 210)),
    ]
    fig = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    neck = Image.new("RGBA", (64, 16), SKIN + (255,))
    fig.paste(neck, (288, 196))
    for im, pos in place:
        fig.paste(im, pos)
    hd = up(head_img())
    fig.paste(hd, (245, 70), hd)
    ol = ImageDraw.Draw(fig, "RGBA")
    for x, y, w, h in ((64, 210, 128, 256), (448, 210, 128, 256), (192, 466, 128, 256), (320, 466, 128, 256), (192, 210, 256, 256), (245, 70, 150, 128)):
        ol.rectangle([x, y, x + w - 1, y + h - 1], outline=(0, 0, 0, 70), width=2)
    sh = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    sh.paste((30, 34, 50, 90), (0, 0, Wc, Hc), fig.getchannel("A"))
    sh = ImageChops.offset(sh, 8, 8).filter(ImageFilter.GaussianBlur(7))
    return Image.alpha_composite(Image.alpha_composite(bg, sh), fig).convert("RGB")


def get_font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    try:
        return ImageFont.load_default(sz)
    except TypeError:
        return ImageFont.load_default()


def contact_sheet(items):
    cw, ch, pad, top = 540, 700, 24, 76
    cols = 3
    sheet = Image.new("RGB", (cols * cw + (cols + 1) * pad, top + 2 * ch + 3 * pad), (26, 28, 36))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 22), "Classic clothing - 5 original sets (front previews)", fill=(236, 238, 245), font=get_font(30))
    for i, (label, im) in enumerate(items):
        row, col = divmod(i, cols)
        n_in_row = cols if row == 0 else len(items) - cols
        x0 = pad + col * (cw + pad) + (0 if row == 0 else (cols - n_in_row) * (cw + pad) // 2)
        y0 = top + pad + row * (ch + pad)
        th = im.resize((int(640 * .8), int(790 * .8)), RES.LANCZOS)
        sheet.paste(th, (x0 + (cw - th.size[0]) // 2, y0))
        f = get_font(24)
        tw = d.textlength(label, font=f)
        d.text((x0 + (cw - tw) / 2, y0 + th.size[1] + 8), label, fill=(236, 238, 245), font=f)
    return sheet


def verify(path, pants):
    im = Image.open(path).convert("RGBA")
    assert im.size == (W, H), (path, im.size)
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for p in PARTS.values():
        for x, y, w, h in p.values():
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=255)
    a = im.getchannel("A")
    assert ImageChops.multiply(a, ImageOps.invert(m)).getbbox() is None, "pixels outside faces"
    hole = ImageChops.multiply(ImageOps.invert(a), m)
    if not pants:
        assert hole.getbbox() is None, "transparent hole inside a face"
    return "ok" if not pants else "ok (upper torso intentionally clear)"


SETS = [
    ("aura", "Aura Y2K hoodie set", aura_set, "aura-hoodie-shirt.png", "aura-baggy-pants.png"),
    ("capybara", "Capybara cozy sweater set", capy_set, "capybara-sweater-shirt.png", "capybara-cargo-pants.png"),
    ("jersey67", "67 basketball jersey set", jersey_set, "jersey67-shirt.png", "jersey67-shorts-pants.png"),
    ("duck", "Duck-cone tee set", duck_set, "duck-cone-tee-shirt.png", "duck-pattern-pants.png"),
    ("softie", "Softie pink set", softie_set, "softie-pink-shirt.png", "softie-skirt-pants.png"),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet_items = []
    for key, label, fn, sf, pf in SETS:
        shirt, pants = fn()
        shirt.save(os.path.join(OUT, sf))
        pants.save(os.path.join(OUT, pf))
        pv = preview(shirt, pants)
        pv.save(os.path.join(OUT, "preview-%s.png" % key))
        sheet_items.append((label, pv))
        print("%-28s %s | %-28s %s" % (sf, verify(os.path.join(OUT, sf), False), pf, verify(os.path.join(OUT, pf), True)))
    contact_sheet(sheet_items).save(os.path.join(OUT, "contact-sheet.png"))
    print("done ->", OUT)


if __name__ == "__main__":
    main()
