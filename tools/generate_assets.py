#!/usr/bin/env python3
"""
QuantumManga pixel art asset generator.

Produces the starter PNG art for every theme into res/drawable-nodpi/.
These are STARTER files — the whole point of the asset architecture is that
you open them in a pixel editor (Aseprite / Piskel / LibreSprite) and repaint
them by hand. Rerunning this script OVERWRITES your edits, so only rerun it
for themes you haven't painted yet.

Usage:  python tools/generate_assets.py [theme ...]
        (no args = all themes)
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "res", "drawable-nodpi")

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def C(h, a=255):
    """'rrggbb' hex -> RGBA tuple"""
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# ---------------------------------------------------------------- value noise
class Noise:
    def __init__(self, seed, scale=16.0, octaves=2):
        self.rnd = random.Random(seed)
        self.grid = {}
        self.scale = scale
        self.octaves = octaves
        self.seed = seed

    def _g(self, ix, iy, o):
        key = (ix, iy, o)
        if key not in self.grid:
            self.grid[key] = random.Random((ix * 73856093) ^ (iy * 19349663) ^ (self.seed + o * 977)).random()
        return self.grid[key]

    def at(self, x, y):
        total, amp, norm, sc = 0.0, 1.0, 0.0, self.scale
        for o in range(self.octaves):
            fx, fy = x / sc, y / sc
            ix, iy = int(math.floor(fx)), int(math.floor(fy))
            tx, ty = fx - ix, fy - iy
            tx = tx * tx * (3 - 2 * tx)
            ty = ty * ty * (3 - 2 * ty)
            a = self._g(ix, iy, o)
            b = self._g(ix + 1, iy, o)
            c = self._g(ix, iy + 1, o)
            d = self._g(ix + 1, iy + 1, o)
            v = a + (b - a) * tx + (c - a) * ty + (a - b - c + d) * tx * ty
            total += v * amp
            norm += amp
            amp *= 0.55
            sc /= 2.1
        return total / norm


# ------------------------------------------------------------------- helpers
def vgrad(im, stops, dither=True):
    """Vertical gradient with ordered dithering. stops = [(y_frac, rgba), ...]"""
    w, h = im.size
    px = im.load()
    for y in range(h):
        f = y / max(1, h - 1)
        c0, c1, t = stops[0][1], stops[-1][1], 0.0
        for i in range(len(stops) - 1):
            if stops[i][0] <= f <= stops[i + 1][0]:
                c0, c1 = stops[i][1], stops[i + 1][1]
                span = stops[i + 1][0] - stops[i][0]
                t = (f - stops[i][0]) / span if span > 0 else 0
                break
        for x in range(w):
            tt = t
            if dither:
                tt = t + (BAYER[y % 4][x % 4] / 15.0 - 0.5) * 0.14
            tt = max(0.0, min(1.0, tt))
            px[x, y] = tuple(int(c0[i] + (c1[i] - c0[i]) * tt) for i in range(4))


def stars(im, n, seed, ymax_frac=1.0, twinkle_frac=0.15):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(im)
    w, h = im.size
    for _ in range(n):
        x, y = rnd.randrange(w), rnd.randrange(int(h * ymax_frac))
        b = rnd.random()
        if b > 0.92:
            c = C("ffffff")
            d.point((x, y), c)
            d.point((x + 1, y), C("ffffff", 140))
            d.point((x, y + 1), C("ffffff", 140))
        elif b > 0.6:
            d.point((x, y), C("e8e0ff", 220))
        else:
            d.point((x, y), C("9a90c0", 170))
        if rnd.random() < twinkle_frac:  # cross sparkle
            c = C("ffffff", 180)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                d.point((x + dx, y + dy), c)


def silhouette(im, y_base_frac, amp, color, seed, scale=22.0):
    """Fill from a jagged noise line down to the bottom."""
    w, h = im.size
    n = Noise(seed, scale, 2)
    px = im.load()
    for x in range(w):
        top = int(h * y_base_frac + (n.at(x, 0) - 0.5) * 2 * amp)
        for y in range(max(0, top), h):
            px[x, y] = color


def blend_px(px, x, y, c, w, h):
    if 0 <= x < w and 0 <= y < h:
        b = px[x, y]
        a = c[3] / 255.0
        px[x, y] = (int(b[0] * (1 - a) + c[0] * a), int(b[1] * (1 - a) + c[1] * a),
                    int(b[2] * (1 - a) + c[2] * a), max(b[3], c[3]))


def glow(im, cx, cy, r, color, max_a):
    """Radial glow properly BLENDED into the image (never punches alpha holes)."""
    px = im.load()
    w, h = im.size
    for y in range(max(0, int(cy - r)), min(h, int(cy + r + 1))):
        for x in range(max(0, int(cx - r)), min(w, int(cx + r + 1))):
            dd = math.hypot(x - cx, y - cy) / r
            if dd < 1.0:
                a = int(max_a * (1 - dd) ** 2)
                if a > 2:
                    blend_px(px, x, y, (color[0], color[1], color[2], a), w, h)


def deco_px(im, x, y, c):
    """Paint a decoration pixel only on top of existing opaque border art."""
    w, h = im.size
    p = im.load()
    if 0 <= x < w and 0 <= y < h and p[x, y][3] > 40:
        blend_px(p, x, y, c, w, h)


def outline(im, color):
    """1px dark outline around every opaque region (classic pixel art look)."""
    w, h = im.size
    px = im.load()
    edge = []
    for y in range(h):
        for x in range(w):
            if px[x, y][3] > 40:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] > 40:
                    edge.append((x, y))
                    break
    for x, y in edge:
        px[x, y] = color


def rim_light(im, color, chance=0.85):
    """Light pixels on upper-left exposed edges (consistent top-left light)."""
    w, h = im.size
    px = im.load()
    rnd = random.Random(7)
    lit = []
    for y in range(h):
        for x in range(w):
            if px[x, y][3] < 200:
                continue
            up = y == 0 or px[x, y - 1][3] < 100
            left = x == 0 or px[x - 1, y][3] < 100
            if (up or left) and rnd.random() < chance:
                lit.append((x, y))
    for x, y in lit:
        px[x, y] = color


def leaf_cluster(im, cx, cy, r, dark, mid, light, seed):
    rnd = random.Random(seed)
    px = im.load()
    w, h = im.size
    for _ in range(int(r * r * 0.9)):
        ang = rnd.random() * 6.283
        rad = rnd.random() ** 0.6 * r
        x, y = int(cx + math.cos(ang) * rad), int(cy + math.sin(ang) * rad * 0.8)
        if not (0 <= x < w and 0 <= y < h):
            continue
        dd = rad / r
        # light source top-left
        lightness = 1.0 - dd * 0.7 - max(0.0, (math.sin(ang) * 0.5 + (math.cos(ang) < 0) * -0.2))
        c = light if lightness > 0.72 else (mid if lightness > 0.35 else dark)
        px[x, y] = c


def save(im, name):
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, name + ".png"))
    print("  wrote", name + ".png", im.size)


def grid_sprite(rows, palette, scale=1):
    """Draw a sprite from strings; palette maps char -> rgba. '.' = transparent."""
    h, w = len(rows), len(rows[0])
    im = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == '.':
                continue
            c = palette[ch]
            for sy in range(scale):
                for sx in range(scale):
                    px[x * scale + sx, y * scale + sy] = c
    return im


# ============================================================================
#  EDGE FRAME BUILDER — organic, irregular borders shared by all themes
# ============================================================================
def edge_profile(length, seed, base=13, var=9, protrusions=3, prot_amp=22):
    """Returns (depth[], spill[]) arrays along the edge; both irregular."""
    n = Noise(seed, 26, 2)
    n2 = Noise(seed + 5, 9, 1)
    depth = []
    spill = []
    for i in range(length):
        d = base + (n.at(i, 0) - 0.5) * 2 * var + (n2.at(i, 0) - 0.5) * 4
        depth.append(max(4, int(d)))
        spill.append(0)
    rnd = random.Random(seed + 9)
    for _ in range(protrusions):
        cx = rnd.randrange(int(length * 0.08), int(length * 0.92))
        pw = rnd.randrange(10, 22)
        pa = rnd.randrange(int(prot_amp * 0.5), prot_amp)
        for i in range(max(0, cx - pw), min(length, cx + pw)):
            f = 1 - abs(i - cx) / pw
            spill[i] = max(spill[i], int(pa * (f ** 1.4)))
    return depth, spill


def make_edges(theme, texture, decorate, outline_c, rim_c, seed):
    """texture(x, y, edge, t_along, t_deep) -> rgba; decorate(im, edge)"""
    # TOP 220x80: drawer boundary at y=30 (art goes down to 30+depth, up to 30-spill)
    for edge, size, boundary, along_axis in (
            ("top", (220, 80), 30, 0), ("bottom", (220, 80), 50, 0),
            ("left", (70, 420), 40, 1), ("right", (40, 420), 40, 1)):
        w, h = size
        im = Image.new("RGBA", size, (0, 0, 0, 0))
        px = im.load()
        length = w if along_axis == 0 else h
        depth, spill = edge_profile(length, seed + hash(edge) % 1000,
                                    base=14 if along_axis == 0 else 12,
                                    var=8, protrusions=3 if along_axis == 0 else 2,
                                    prot_amp=24 if edge != "right" else 8)
        for i in range(length):
            d, sp = depth[i], spill[i]
            if edge == "top":
                y0, y1 = boundary - sp, boundary + d
                for y in range(max(0, y0), min(h, y1)):
                    px[i, y] = texture(i, y, edge, i, (y - y0) / max(1, y1 - y0))
            elif edge == "bottom":
                y0, y1 = boundary - d, boundary + sp
                for y in range(max(0, y0), min(h, y1)):
                    px[i, y] = texture(i, y, edge, i, 1 - (y - y0) / max(1, y1 - y0))
            elif edge == "left":
                x0, x1 = boundary - sp, boundary + d
                for x in range(max(0, x0), min(w, x1)):
                    px[x, i] = texture(x, i, edge, i, (x - x0) / max(1, x1 - x0))
            else:  # right; drawer edge is at x=40 (art hugs right side)
                x0 = w - d - sp
                for x in range(max(0, x0), w):
                    px[x, i] = texture(x, i, edge, i, (x - x0) / max(1, w - x0))
        decorate(im, edge)
        outline(im, outline_c)
        rim_light(im, rim_c)
        save(im, f"{theme}_edge_{edge}")


# ============================================================================
#  THEMES
# ============================================================================

def gen_meadow():
    print("MEADOW (overgrown nature)")
    # ---------------- background: misty forest depths ----------------
    bg = Image.new("RGBA", (180, 640))
    vgrad(bg, [(0.0, C("9fd8c0")), (0.28, C("55a882")), (0.55, C("2e7057")),
               (0.8, C("1b4a38")), (1.0, C("0d2b20"))])
    # sun glow upper-left
    glow(bg, 30, 54, 44, C("fff8c8"), 120)
    d = ImageDraw.Draw(bg)
    d.ellipse((24, 48, 37, 61), fill=C("fffbe0"))
    # distant canopy bands (lighter = farther)
    silhouette(bg, 0.30, 12, C("3f8a68"), 31, 30)
    silhouette(bg, 0.42, 14, C("2c6e50"), 32, 24)
    silhouette(bg, 0.58, 16, C("1d5038"), 33, 20)
    silhouette(bg, 0.76, 14, C("123828"), 34, 26)
    # mist bands
    n = Noise(77, 30, 2)
    px = bg.load()
    for y in range(240, 520):
        for x in range(180):
            if n.at(x, y) > 0.62:
                blend_px(px, x, y, C("bfe8d8", 26), 180, 640)
    save(bg, "meadow_bg")

    # ---------------- midground: trunks, hanging vines, bushes -------------
    mid = Image.new("RGBA", (180, 640), (0, 0, 0, 0))
    d = ImageDraw.Draw(mid)
    rnd = random.Random(5)
    # two thick mossy trunks framing the sides
    for tx, tw_, sd in ((-4, 22, 1), (162, 24, 2)):
        nz = Noise(sd * 17, 20, 1)
        bark = Noise(sd * 29, 5, 2)
        for y in range(0, 640):
            wob = int((nz.at(0, y) - 0.5) * 6)
            for x in range(tx + wob, tx + wob + tw_):
                if 0 <= x < 180:
                    t = (x - tx - wob) / tw_
                    v = bark.at(x * 2, y * 0.6)
                    if t < 0.12 or t > 0.9:
                        c = C("142e22")
                    elif v > 0.62:
                        c = C("3a6a50")
                    elif v > 0.3:
                        c = C("2b5240")
                    else:
                        c = C("1a3a2c")
                    mid.putpixel((x, y), c)
        # moss clumps + branch stubs on trunk
        for _ in range(20):
            leaf_cluster(mid, tx + rnd.randrange(2, tw_), rnd.randrange(640), rnd.randrange(3, 6),
                         C("1d5038"), C("2e7057"), C("55a882"), rnd.randrange(9999))
        for by in range(80, 640, 140):
            direction = 1 if tx < 90 else -1
            bx0 = tx + (tw_ if direction == 1 else 0)
            for k in range(rnd.randrange(10, 18)):
                bx = bx0 + direction * k
                byy = by - k // 2 + rnd.randrange(-1, 2)
                if 0 <= bx < 180:
                    mid.putpixel((bx, byy), C("2b5240"))
                    if k > 6 and k % 4 == 0:
                        leaf_cluster(mid, bx, byy - 2, 3, C("1d5038"), C("2e7057"), C("6dbb92"), bx * 7)
    # hanging vines from top
    for vx in (22, 60, 92, 118, 150):
        nz = Noise(vx * 3, 11, 1)
        vl = rnd.randrange(70, 200)
        for y in range(vl):
            x = vx + int((nz.at(0, y) - 0.5) * 8)
            if 0 <= x < 180:
                mid.putpixel((x, y), C("2e7057"))
                if y % 7 < 2 and x + 1 < 180:
                    mid.putpixel((x + 1, y), C("55a882"))
        leaf_cluster(mid, vx, vl, 4, C("1d5038"), C("2e7057"), C("6dbb92"), vx)
    # foreground bushes at the very bottom
    for bx in range(0, 190, 24):
        leaf_cluster(mid, bx + rnd.randrange(-6, 6), 630 + rnd.randrange(-8, 4),
                     rnd.randrange(12, 20), C("0d2b20"), C("123828"), C("1d5038"), bx)
    # scattered fireflies glow dots
    for _ in range(14):
        x, y = rnd.randrange(180), rnd.randrange(200, 620)
        blend_px(mid.load(), x, y, C("fff176", 200), 180, 640)
    save(mid, "meadow_mid")

    # ---------------- edges: mossy bark frame ----------------
    bark_n = Noise(41, 7, 2)
    moss_n = Noise(43, 11, 2)

    def tex(x, y, edge, t_along, t_deep):
        v = bark_n.at(x * 1.6, y * 0.5) if edge in ("left", "right") else bark_n.at(x * 0.5, y * 1.6)
        mossy = moss_n.at(x, y) > 0.58 and t_deep > 0.55
        if mossy:
            return C("2e7057") if v > 0.5 else C("1d5038")
        if v > 0.72:
            return C("7a5a40")
        if v > 0.45:
            return C("5c4230")
        if v > 0.22:
            return C("46311f")
        return C("2e2014")

    def deco(im, edge):
        rnd2 = random.Random(hash(edge) % 100)
        w, h = im.size
        spots = 5 if edge in ("top", "bottom") else 6
        for _ in range(spots):
            if edge == "top":
                cx, cy = rnd2.randrange(10, w - 10), rnd2.randrange(18, 44)
            elif edge == "bottom":
                cx, cy = rnd2.randrange(10, w - 10), rnd2.randrange(36, 66)
            elif edge == "left":
                cx, cy = rnd2.randrange(26, 62), rnd2.randrange(10, h - 10)
            else:
                cx, cy = rnd2.randrange(w - 30, w - 4), rnd2.randrange(10, h - 10)
            leaf_cluster(im, cx, cy, rnd2.randrange(4, 8),
                         C("1d5038"), C("2e7057"), C("6dbb92"), rnd2.randrange(9999))
            if rnd2.random() < 0.6:  # flower
                fx, fy = cx + rnd2.randrange(-3, 3), cy + rnd2.randrange(-3, 3)
                fc = C("e91e63") if rnd2.random() < 0.6 else C("ba68c8")
                p = im.load()
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    blend_px(p, fx + dx, fy + dy, fc, w, h)
                blend_px(p, fx, fy, C("ffeb3b"), w, h)

    make_edges("meadow", tex, deco, C("140d08"), C("8faf7a"), seed=101)

    # ---------------- overlay: god rays ----------------
    ov = Image.new("RGBA", (180, 300), (0, 0, 0, 0))
    p = ov.load()
    for ray_x, rw in ((20, 16), (74, 10), (120, 20), (162, 8)):
        for y in range(300):
            xx = ray_x + int(y * 0.35)
            for k in range(rw):
                a = int(46 * (1 - y / 300) * (1 - abs(k - rw / 2) / (rw / 2)))
                if a > 4:
                    blend_px(p, xx + k, y, C("fff8c8", a), 180, 300)
    save(ov, "meadow_overlay")

    # ---------------- sprites ----------------
    P = {'k': C("140d08"), 'w': C("46311f"), 'W': C("5c4230"), 'g': C("ffb300"),
         'G': C("ffe082"), 'l': C("2e7057"), 'L': C("6dbb92"), 'd': C("1d5038"),
         'y': C("ffeb3b"), 'o': C("e65100")}
    lantern = [
        "......kk......",
        "......kk......",
        ".....kWWk.....",
        "....kWwwWk....",
        "...kWwwwwWk...",
        "..dLlkkkklLd..",
        ".dLlk.GG.klLd.",
        ".dlk.GggG.kld.",
        "..k.GgggG.k...",
        "..k.gGGgg.k...",
        "..k.GgggG.k...",
        "..k..GgG..k...",
        "...k.gGg.k....",
        "...kWwwwWk....",
        "....kWWWk.....",
        ".....kkk......",
        "....dlLld.....",
        "...dLl.lLd....",
        "....d...d.....",
        "..............",
        "..............",
        "..............",
        "..............",
        ".............."]
    save(grid_sprite(lantern, P), "meadow_spr_lantern")

    vine = Image.new("RGBA", (12, 30), (0, 0, 0, 0))
    nz = Noise(9, 6, 1)
    for y in range(30):
        x = 6 + int((nz.at(0, y * 1.4) - 0.5) * 6)
        vine.putpixel((max(0, min(11, x)), y), C("2e7057"))
        if y % 5 == 2:
            leaf_cluster(vine, x, y, 2, C("1d5038"), C("2e7057"), C("6dbb92"), y)
    leaf_cluster(vine, 6, 28, 3, C("1d5038"), C("2e7057"), C("6dbb92"), 3)
    bp = vine.load()
    blend_px(bp, 6, 29, C("e91e63"), 12, 30)
    save(vine, "meadow_spr_vine")

    BEE = {'k': C("140d08"), 'y': C("ffca28"), 'w': C("ffffff", 190)}
    bee1 = ["..ww....", ".wwkyk..", "kykykyk.", ".kykyk..", "..kk...."]
    bee2 = ["........", "..wwkyk.", "kykykyk.", ".kykyk..", "..kk...."]
    strip = Image.new("RGBA", (16, 5), (0, 0, 0, 0))
    strip.paste(grid_sprite(bee1, BEE), (0, 0))
    strip.paste(grid_sprite(bee2, BEE), (8, 0))
    save(strip, "meadow_anim_bee")

    BF = {'k': C("140d08"), 'p': C("ba68c8"), 'P': C("e1bee7"), 'o': C("ff9800")}
    bf1 = ["p..k..p...", "pPpkpPp...", ".pPkPp....", "..pkp.....", "...k......"]
    bf2 = ["...k......", ".ppkpp....", "pPpkpPp...", ".pPkPp....", "...k......"]
    strip = Image.new("RGBA", (20, 5), (0, 0, 0, 0))
    strip.paste(grid_sprite(bf1, BF), (0, 0))
    strip.paste(grid_sprite(bf2, BF), (10, 0))
    save(strip, "meadow_anim_butterfly")


def gen_enchant():
    print("ENCHANT (cosmic nebula)")
    bg = Image.new("RGBA", (180, 640))
    vgrad(bg, [(0.0, C("06020f")), (0.35, C("120a2e")), (0.65, C("241145")),
               (0.85, C("391a5e")), (1.0, C("120a2e"))])
    # nebula clouds
    n1, n2 = Noise(21, 42, 3), Noise(22, 23, 2)
    px = bg.load()
    for y in range(640):
        for x in range(180):
            v = n1.at(x, y)
            if v > 0.60:
                a = int((v - 0.60) * 330)
                blend_px(px, x, y, C("e040fb", min(70, a)), 180, 640)
            v2 = n2.at(x + 500, y)
            if v2 > 0.66:
                a = int((v2 - 0.66) * 380)
                blend_px(px, x, y, C("00bcd4", min(56, a)), 180, 640)
    stars(bg, 210, 55)
    # ringed planet
    d = ImageDraw.Draw(bg)
    cxp, cyp, rp = 138, 120, 17
    d.ellipse((cxp - rp, cyp - rp, cxp + rp, cyp + rp), fill=C("7c4dff"))
    d.ellipse((cxp - rp + 3, cyp - rp + 2, cxp + rp - 5, cyp + rp - 7), fill=C("9575cd"))
    d.ellipse((cxp - rp + 5, cyp - rp + 4, cxp + rp - 10, cyp - 2), fill=C("b39ddb"))
    for tt in range(-30, 31):
        rx = cxp + tt
        ry = cyp + int(tt * 0.22) + 4
        if abs(tt) > rp - 3:
            blend_px(px, rx, ry, C("e1bee7", 200), 180, 640)
            blend_px(px, rx, ry + 1, C("ce93d8", 120), 180, 640)
    save(bg, "enchant_bg")

    # mid: floating crystal islands with rim light
    mid = Image.new("RGBA", (180, 640), (0, 0, 0, 0))
    rnd = random.Random(8)
    for ix, iy, iw in ((30, 180, 34), (140, 320, 26), (60, 470, 40), (150, 90, 18), (20, 560, 24)):
        p = mid.load()
        for yy in range(iw // 2):
            row_w = int(iw * (1 - yy / (iw * 0.55)))
            for xx in range(-row_w // 2, row_w // 2):
                c = C("241145") if yy > 3 else C("391a5e")
                blend_px(p, ix + xx, iy + yy, c, 180, 640)
        for xx in range(-iw // 2, iw // 2):  # grass-like crystal top
            blend_px(p, ix + xx, iy - 1, C("7c4dff"), 180, 640)
            if rnd.random() < 0.3:
                blend_px(p, ix + xx, iy - 2, C("b388ff"), 180, 640)
        # small crystals growing up
        for _ in range(3):
            sx = ix + rnd.randrange(-iw // 3, iw // 3)
            sh = rnd.randrange(4, 9)
            for k in range(sh):
                blend_px(p, sx, iy - 2 - k, C("e040fb" if k < sh - 2 else "f3e5f5"), 180, 640)
    save(mid, "enchant_mid")

    # edges: amethyst crystal frame (faceted voronoi)
    rndf = random.Random(31)
    seeds = [(rndf.randrange(300), rndf.randrange(500), rndf.choice(
        [C("4a148c"), C("6a1b9a"), C("7b1fa2"), C("9c27b0"), C("512da8")])) for _ in range(120)]

    def tex(x, y, edge, t_along, t_deep):
        best, bd, second = None, 1e9, 1e9
        for sx, sy, sc in seeds:
            dd = (x * 2.4 - sx) ** 2 + (y * 2.4 - sy) ** 2
            if dd < bd:
                second, bd, best = bd, dd, sc
            elif dd < second:
                second = dd
        if second - bd < 30:  # facet boundary
            return C("2a0a4a")
        if t_deep > 0.8:
            return C("b388ff")
        return best

    def deco(im, edge):
        rnd2 = random.Random(hash(edge) % 77)
        w, h = im.size
        p = im.load()
        for _ in range(5 if edge in ("top", "bottom") else 7):
            if edge == "top":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(16, 46)
            elif edge == "bottom":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(34, 64)
            elif edge == "left":
                cx, cy = rnd2.randrange(24, 62), rnd2.randrange(8, h - 8)
            else:
                cx, cy = rnd2.randrange(w - 28, w - 4), rnd2.randrange(8, h - 8)
            # glowing embedded gem
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                blend_px(p, cx + dx, cy + dy, C("e040fb"), w, h)
            blend_px(p, cx, cy, C("f3e5f5"), w, h)
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                blend_px(p, cx + dx, cy + dy, C("e040fb", 90), w, h)

    make_edges("enchant", tex, deco, C("14052a"), C("d1c4e9"), seed=202)

    # sprites
    P = {'k': C("14052a"), 'a': C("7b1fa2"), 'A': C("ba68c8"), 'w': C("f3e5f5"), 't': C("00bcd4")}
    shard = [
        ".....kw.....",
        "....kwAk....",
        "....kwAk....",
        "...kwAAak...",
        "...kwAaak...",
        "..kwAAaaak..",
        "..kwAaaaak..",
        ".kwAAaaaaak.",
        ".kwAaaaaaak.",
        ".kwAaaaaaak.",
        ".kAaaaaaaak.",
        "..kAaaaaak..",
        "..kAaaaaak..",
        "...kAaaak...",
        "...kAaaak...",
        "....kAak....",
        "....kAak....",
        ".....kk.....",
        "....t..t....",
        ".....tt....."]
    save(grid_sprite(shard, P), "enchant_spr_shard")

    # rune circle 4 frames (rotating glyph)
    frames = []
    for f in range(4):
        im = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
        p = im.load()
        ang0 = f * math.pi / 8
        for k in range(12):
            a = ang0 + k * math.pi / 6
            x = 7 + int(math.cos(a) * 5.5)
            y = 7 + int(math.sin(a) * 5.5)
            blend_px(p, x, y, C("00bcd4", 230), 14, 14)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            blend_px(p, 6 + dx, 6 + dy, C("e040fb"), 14, 14)
        frames.append(im)
    strip = Image.new("RGBA", (14 * 4, 14), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        strip.paste(fr, (i * 14, 0))
    save(strip, "enchant_anim_rune")


def gen_fire():
    print("FIRE (ember cavern)")
    bg = Image.new("RGBA", (180, 640))
    vgrad(bg, [(0.0, C("1a0505")), (0.4, C("2d0a06")), (0.75, C("4a1206")),
               (0.92, C("7a2606")), (1.0, C("a33d05"))])
    # lava glow at the bottom + smoke haze
    px = bg.load()
    n = Noise(61, 26, 2)
    for y in range(640):
        for x in range(180):
            v = n.at(x, y)
            if y > 520 and v > 0.5:
                a = int((y - 520) / 120 * (v - 0.5) * 300)
                blend_px(px, x, y, C("ff6b35", min(90, a)), 180, 640)
            if y < 400 and v > 0.64:
                blend_px(px, x, y, C("3a2a24", 40), 180, 640)
    # drifting embers
    rnd = random.Random(3)
    for _ in range(40):
        x, y = rnd.randrange(180), rnd.randrange(180, 630)
        c = rnd.choice([C("ffb347"), C("ff6b35"), C("ffd700")])
        blend_px(px, x, y, c, 180, 640)
        blend_px(px, x, y + 1, (c[0], c[1], c[2], 90), 180, 640)
    # charred tree silhouettes
    silhouette(bg, 0.82, 30, C("120404"), 66, 16)
    save(bg, "fire_bg")

    mid = Image.new("RGBA", (180, 640), (0, 0, 0, 0))
    # burnt branches reaching in from sides
    for sx, sd, flip in ((0, 71, 1), (179, 72, -1)):
        nz = Noise(sd, 10, 1)
        for by in (140, 320, 500):
            ln = rnd.randrange(30, 60)
            yy = by
            for k in range(ln):
                x = sx + flip * k
                yy = by + int((nz.at(k, by) - 0.5) * 14)
                if 0 <= x < 180:
                    for th in range(max(1, 3 - k // 18)):
                        blend_px(mid.load(), x, yy + th, C("120404"), 180, 640)
                    if k % 9 == 4:  # twig
                        for j in range(5):
                            blend_px(mid.load(), x + flip * j // 2, yy - j, C("120404"), 180, 640)
    # ember glow spots on branches
    p = mid.load()
    for _ in range(26):
        x, y = rnd.randrange(180), rnd.randrange(100, 620)
        if p[x, y][3] > 100:
            blend_px(p, x, y, C("ff6b35"), 180, 640)
    save(mid, "fire_mid")

    bark_n = Noise(81, 6, 2)
    char_n = Noise(82, 13, 2)

    def tex(x, y, edge, t_along, t_deep):
        v = bark_n.at(x * 1.6, y * 0.5) if edge in ("left", "right") else bark_n.at(x * 0.5, y * 1.6)
        charred = char_n.at(x, y) > 0.6 and t_deep < 0.4
        if charred:
            return C("120404") if v > 0.4 else C("1f0a06")
        if t_deep > 0.86:
            return C("ff6b35") if v > 0.55 else C("a33d05")  # inner ember rim
        if v > 0.7:
            return C("6b4226")
        if v > 0.42:
            return C("4a2c18")
        return C("2d1a0e")

    def deco(im, edge):
        rnd2 = random.Random(hash(edge) % 55)
        w, h = im.size
        p2 = im.load()
        for _ in range(6):
            if edge == "top":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(16, 44)
            elif edge == "bottom":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(36, 64)
            elif edge == "left":
                cx, cy = rnd2.randrange(24, 62), rnd2.randrange(8, h - 8)
            else:
                cx, cy = rnd2.randrange(w - 26, w - 4), rnd2.randrange(8, h - 8)
            # glowing crack cluster
            for k in range(rnd2.randrange(3, 7)):
                deco_px(im, cx + rnd2.randrange(-3, 4), cy + rnd2.randrange(-3, 4), C("ff6b35", 220))
            deco_px(im, cx, cy, C("ffd700"))
            if rnd2.random() < 0.5:  # iron bracket
                for k in range(4):
                    deco_px(im, cx - 2 + k, cy + 3, C("4a4a52"))
                deco_px(im, cx - 2, cy + 4, C("6a6a72"))

    make_edges("fire", tex, deco, C("0d0302"), C("8a5a35"), seed=303)

    P = {'k': C("0d0302"), 'i': C("4a4a52"), 'I': C("6a6a72"), 'g': C("ff6b35"),
         'G': C("ffd700"), 'w': C("4a2c18"), 'e': C("a33d05")}
    lantern = [
        ".....kk.....",
        ".....kk.....",
        "....kIIk....",
        "...kIiiIk...",
        "..kIi..iIk..",
        "..ki.gg.ik..",
        "..ki.gG.ik..",
        "..ki.Gg.ik..",
        "..ki.gg.ik..",
        "..kIi..iIk..",
        "...kIiiIk...",
        "....kIIk....",
        ".....kk.....",
        "....e..e....",
        ".....ee.....",
        "............",
        "............",
        "............"]
    save(grid_sprite(lantern, P), "fire_spr_lantern")

    branch = Image.new("RGBA", (26, 18), (0, 0, 0, 0))
    p = branch.load()
    nz = Noise(19, 7, 1)
    for k in range(26):
        y = 14 - int(k * 0.45 + (nz.at(k, 0) - 0.5) * 3)
        for th in range(max(1, 3 - k // 9)):
            blend_px(p, k, y + th, C("2d1a0e"), 26, 18)
        if k % 7 == 3:
            for j in range(4):
                blend_px(p, k + j // 2, y - j, C("1f0a06"), 26, 18)
        if k > 18:
            blend_px(p, k, y, C("ff6b35", 200), 26, 18)
    outline(branch, C("0d0302"))
    save(branch, "fire_spr_branch")

    # flame strip: 4 frames of a licking flame 12x16
    strip = Image.new("RGBA", (48, 16), (0, 0, 0, 0))
    for f in range(4):
        im = Image.new("RGBA", (12, 16), (0, 0, 0, 0))
        p = im.load()
        rf = random.Random(f * 7 + 1)
        for y in range(16):
            t = 1 - y / 15
            wdt = max(1, int(6 * (1 - t * 0.85)))
            cx = 6 + int(math.sin(f * 1.7 + y * 0.5) * t * 2.4)
            for x in range(cx - wdt // 2 - 1, cx + wdt // 2 + 1):
                r = abs(x - cx) / max(1, wdt / 2)
                if r > 1 + 0.2 * rf.random():
                    continue
                c = C("ffd700") if (t > 0.55 and r < 0.5) else (C("ffb347") if r < 0.75 else C("ff4500"))
                blend_px(p, x, 15 - y, c, 12, 16)
        strip.paste(im, (f * 12, 0))
    save(strip, "fire_anim_flame")


def gen_ocean():
    print("OCEAN (sunken reef)")
    bg = Image.new("RGBA", (180, 640))
    vgrad(bg, [(0.0, C("1c6ba0")), (0.3, C("14507e")), (0.6, C("0d3a60")),
               (0.85, C("082742")), (1.0, C("051a2e"))])
    px = bg.load()
    # light shafts from the surface
    for ray_x, rw in ((26, 14), (70, 8), (112, 18), (158, 10)):
        for y in range(0, 360):
            xx = ray_x + int(y * 0.18)
            for k in range(rw):
                a = int(36 * (1 - y / 360) * (1 - abs(k - rw / 2) / (rw / 2)))
                if a > 3:
                    blend_px(px, xx + k, y, C("aee6ff", a), 180, 640)
    # distant fish school
    rnd = random.Random(12)
    for _ in range(30):
        x, y = rnd.randrange(180), rnd.randrange(140, 480)
        blend_px(px, x, y, C("0a2d4a"), 180, 640)
        blend_px(px, x + 1, y, C("0a2d4a"), 180, 640)
        blend_px(px, x - 1, y, C("0a2d4a", 150), 180, 640)
    # seafloor
    silhouette(bg, 0.9, 12, C("241a2e"), 90, 24)
    for _ in range(20):  # glowing anemone dots on floor
        x = rnd.randrange(180)
        y = rnd.randrange(590, 636)
        blend_px(px, x, y, rnd.choice([C("ff6b6b"), C("00e5ff"), C("ffc1cc")]), 180, 640)
    save(bg, "ocean_bg")

    mid = Image.new("RGBA", (180, 640), (0, 0, 0, 0))
    p = mid.load()
    # coral towers at the sides
    for cx0, ch, sd in ((10, 200, 1), (168, 260, 2), (30, 120, 3), (150, 150, 4)):
        nz = Noise(sd * 13, 9, 1)
        for y in range(ch):
            yy = 640 - y
            wdt = max(2, int(8 * (1 - y / ch) + (nz.at(0, y) - 0.5) * 4))
            for x in range(cx0 - wdt // 2, cx0 + wdt // 2):
                c = C("8b2252") if (x + y) % 7 else C("b0306a")
                blend_px(p, x, yy, c, 180, 640)
        # polyp dots
        rnd2 = random.Random(sd)
        for _ in range(ch // 6):
            blend_px(p, cx0 + rnd2.randrange(-6, 6), 640 - rnd2.randrange(ch), C("ffc1cc"), 180, 640)
    # kelp strands
    for kx in (52, 88, 126):
        nz = Noise(kx, 8, 1)
        kl = rnd.randrange(160, 280)
        for y in range(kl):
            x = kx + int(math.sin(y * 0.09 + kx) * 6 + (nz.at(0, y) - 0.5) * 3)
            blend_px(p, x, 640 - y, C("0f5c46"), 180, 640)
            if y % 6 < 2:
                blend_px(p, x + 1, 640 - y, C("18876a"), 180, 640)
    # bubbles column
    for _ in range(24):
        x, y = rnd.randrange(180), rnd.randrange(640)
        blend_px(p, x, y, C("aee6ff", 130), 180, 640)
    save(mid, "ocean_mid")

    sand_n = Noise(91, 5, 2)
    coral_n = Noise(92, 12, 2)

    def tex(x, y, edge, t_along, t_deep):
        v = sand_n.at(x, y)
        cor = coral_n.at(x, y)
        if cor > 0.66 and t_deep < 0.5:
            return C("8b2252") if v > 0.45 else C("6d1a40")
        if t_deep > 0.85:
            return C("00bfa5") if v > 0.5 else C("0d8a76")  # teal inner rim
        if v > 0.7:
            return C("c2a878")
        if v > 0.42:
            return C("9a825c")
        return C("6e5a40")

    def deco(im, edge):
        rnd2 = random.Random(hash(edge) % 88)
        w, h = im.size
        p2 = im.load()
        for _ in range(6):
            if edge == "top":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(16, 44)
            elif edge == "bottom":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(36, 64)
            elif edge == "left":
                cx, cy = rnd2.randrange(24, 62), rnd2.randrange(8, h - 8)
            else:
                cx, cy = rnd2.randrange(w - 26, w - 4), rnd2.randrange(8, h - 8)
            kind = rnd2.random()
            if kind < 0.4:  # shell spiral
                for k in range(8):
                    a = k * 0.9
                    blend_px(p2, cx + int(math.cos(a) * k * 0.45), cy + int(math.sin(a) * k * 0.4),
                             C("ffc1cc") if k % 2 else C("e0888a"), w, h)
            elif kind < 0.7:  # starfish
                for a5 in range(5):
                    aa = a5 * 6.283 / 5 - 1.57
                    for r in range(4):
                        blend_px(p2, cx + int(math.cos(aa) * r), cy + int(math.sin(aa) * r), C("ff8c42"), w, h)
                blend_px(p2, cx, cy, C("ffd8a8"), w, h)
            else:  # barnacle cluster
                for k in range(rnd2.randrange(3, 6)):
                    bx, by = cx + rnd2.randrange(-4, 4), cy + rnd2.randrange(-3, 3)
                    blend_px(p2, bx, by, C("d8cfc0"), w, h)
                    blend_px(p2, bx + 1, by, C("a89a88"), w, h)

    make_edges("ocean", tex, deco, C("140e1e"), C("d8e8f0"), seed=404)

    # fish strip 2 frames 14x8
    F = {'k': C("06121e"), 'b': C("ff8c42"), 'B': C("ffb37a"), 'w': C("ffffff"), 'f': C("e06a20")}
    fish1 = [
        "....kkkk......",
        "..kkbBBbk..f..",
        ".kbBBBBbbk.ff.",
        "kbwkBBBbbbkff.",
        "kbbBBBBbbbkff.",
        ".kbbBBbbbk.ff.",
        "..kkbbbk...f..",
        "....kkk......."]
    fish2 = [
        "....kkkk......",
        "..kkbBBbk.....",
        ".kbBBBBbbk.f..",
        "kbwkBBBbbbkff.",
        "kbbBBBBbbbkff.",
        ".kbbBBbbbk.f..",
        "..kkbbbk......",
        "....kkk......."]
    strip = Image.new("RGBA", (28, 8), (0, 0, 0, 0))
    strip.paste(grid_sprite(fish1, F), (0, 0))
    strip.paste(grid_sprite(fish2, F), (14, 0))
    save(strip, "ocean_anim_fish")

    J = {'k': C("140e2e"), 'j': C("7c4dff"), 'J': C("b39ddb"), 'w': C("e8e0ff", 220), 't': C("9575cd", 190)}
    jelly = [
        "....kJJk....",
        "..kJJwwJJk..",
        ".kJwwwwwwJk.",
        ".kJwJJJJwJk.",
        "kjJwwwwwwJjk",
        "kjjJJJJJJjjk",
        ".kjkjkkjkjk.",
        "..t.t..t.t..",
        "..t..t.t.t..",
        "...t.t..t...",
        "..t..t.t....",
        "...t..t.t...",
        "....t...t...",
        "...t..t.....",
        "....t.......",
        "............"]
    save(grid_sprite(jelly, J), "ocean_spr_jelly")

    kelp = Image.new("RGBA", (12, 40), (0, 0, 0, 0))
    p = kelp.load()
    for y in range(40):
        x = 6 + int(math.sin(y * 0.28) * 3)
        blend_px(p, x, 39 - y, C("0f5c46"), 12, 40)
        blend_px(p, x + 1, 39 - y, C("18876a"), 12, 40)
        if y % 5 == 2:
            side = 1 if (y // 5) % 2 else -1
            for j in range(3):
                blend_px(p, x + side * (j + 1), 39 - y - j // 2, C("18876a"), 12, 40)
    outline(kelp, C("06251c"))
    save(kelp, "ocean_spr_kelp")


def gen_cyber():
    print("CYBER (rainy neon city)")
    bg = Image.new("RGBA", (180, 640))
    vgrad(bg, [(0.0, C("0a0a14")), (0.4, C("101024")), (0.7, C("181430")),
               (0.9, C("241838")), (1.0, C("2e1a40"))])
    px = bg.load()
    rnd = random.Random(14)
    # distant skyline with lit windows
    silhouette(bg, 0.55, 40, C("0d0d1a"), 51, 34)
    for _ in range(160):
        x, y = rnd.randrange(180), rnd.randrange(int(640 * 0.5), 640)
        if px[x, y][:3] == C("0d0d1a")[:3]:
            c = rnd.choice([C("ffd54f"), C("00e5ff"), C("ff4081"), C("b2ebf2")])
            if rnd.random() < 0.75:
                px[x, y] = c
    # neon glow pools at the bottom (wet street reflections)
    for gx, gc in ((40, C("ff4081")), (120, C("00e5ff")), (86, C("7c4dff"))):
        glow(bg, gx, 614, 26, gc, 95)
        for k in range(-10, 11):  # vertical streak reflection
            blend_px(px, gx + k // 5, 614 + k, (gc[0], gc[1], gc[2], 70), 180, 640)
    # rain streaks
    for _ in range(150):
        x, y = rnd.randrange(180), rnd.randrange(640)
        ln = rnd.randrange(3, 7)
        for k in range(ln):
            blend_px(px, x + k // 3, y + k, C("8fb8d8", 60), 180, 640)
    save(bg, "cyber_bg")

    mid = Image.new("RGBA", (180, 640), (0, 0, 0, 0))
    p = mid.load()
    # nearer rooftops left & right with antennas
    for bx, bw_, by in ((0, 44, 200), (140, 40, 320), (0, 30, 470), (150, 30, 100)):
        for y in range(by, 640):
            for x in range(bx, min(180, bx + bw_)):
                p[x, y] = C("101018")
        # windows
        rnd2 = random.Random(bx * 7 + by)
        for wy in range(by + 4, 636, 7):
            for wx in range(bx + 3, min(178, bx + bw_ - 2), 6):
                if rnd2.random() < 0.5:
                    c = rnd2.choice([C("ffd54f"), C("00e5ff"), C("ff4081")])
                    p[wx, wy] = c
                    p[wx + 1, wy] = (c[0], c[1], c[2], 140)
        # antenna
        ax = bx + bw_ // 2
        for k in range(14):
            blend_px(p, ax, by - k, C("2a2a3a"), 180, 640)
        blend_px(p, ax, by - 14, C("ff1744"), 180, 640)
    # hanging cables between buildings
    for y0, sag in ((150, 26), (400, 18)):
        for x in range(180):
            y = y0 + int(math.sin(x / 180 * math.pi) * sag)
            blend_px(p, x, y, C("06060a"), 180, 640)
    # neon sign glows on building walls
    for sx, sy, sc in ((8, 240, C("ff4081")), (150, 360, C("00e5ff")), (6, 500, C("76ff03"))):
        for dx in range(10):
            for dy in range(4):
                blend_px(p, sx + dx, sy + dy, (sc[0], sc[1], sc[2], 190), 180, 640)
        for dx in range(-2, 13):
            blend_px(p, sx + dx, sy - 1, (sc[0], sc[1], sc[2], 60), 180, 640)
            blend_px(p, sx + dx, sy + 4, (sc[0], sc[1], sc[2], 60), 180, 640)
    save(mid, "cyber_mid")

    panel_n = Noise(71, 4, 1)

    def tex(x, y, edge, t_along, t_deep):
        # dark metal panels with seams + neon inner rim
        seam = (x % 14 == 0) or (y % 11 == 0)
        if t_deep > 0.86:
            return C("00e5ff") if (x + y) % 3 else C("00acc1")  # neon trim
        if seam:
            return C("06060a")
        v = panel_n.at(x, y)
        if v > 0.62:
            return C("2a2a3a")
        if v > 0.3:
            return C("1c1c28")
        return C("12121c")

    def deco(im, edge):
        rnd2 = random.Random(hash(edge) % 66)
        w, h = im.size
        p2 = im.load()
        for _ in range(7):
            if edge == "top":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(16, 44)
            elif edge == "bottom":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(36, 64)
            elif edge == "left":
                cx, cy = rnd2.randrange(24, 62), rnd2.randrange(8, h - 8)
            else:
                cx, cy = rnd2.randrange(w - 26, w - 4), rnd2.randrange(8, h - 8)
            k = rnd2.random()
            if k < 0.4:  # blinking LED block
                c = rnd2.choice([C("00ff41"), C("ff1744"), C("00e5ff")])
                blend_px(p2, cx, cy, c, w, h)
                blend_px(p2, cx + 1, cy, (c[0], c[1], c[2], 110), w, h)
            elif k < 0.7:  # vent slits
                for j in range(3):
                    for i2 in range(5):
                        blend_px(p2, cx + i2, cy + j * 2, C("06060a"), w, h)
            else:  # rivet cluster
                for dx, dy in ((0, 0), (4, 0), (0, 4), (4, 4)):
                    blend_px(p2, cx + dx, cy + dy, C("3a3a4a"), w, h)
                    blend_px(p2, cx + dx, cy + dy - 1, C("5a5a6a"), w, h)

    make_edges("cyber", tex, deco, C("030308"), C("4a4a5a"), seed=505)

    # hanging neon sign sprite
    S = {'k': C("030308"), 'm': C("1c1c28"), 'p': C("ff4081"), 'P': C("ff80ab"),
         'c': C("00e5ff"), 'i': C("2a2a3a")}
    sign = [
        ".....kk.....kk......",
        ".....ki.....ik......",
        ".kkkkkkkkkkkkkkkkk..",
        ".kmmmmmmmmmmmmmmmk..",
        ".kmpPpmmcmcmcmmpmk..",
        ".kmpmpmmcmmmcmmpmk..",
        ".kmpPpmmcmcmcmmpmk..",
        ".kmpmmmmcmmmcmmmmk..",
        ".kmpmmmmcmcmcmmpmk..",
        ".kmmmmmmmmmmmmmmmk..",
        ".kkkkkkkkkkkkkkkkk..",
        "....p.........c.....",
        "....P.........c.....",
        "....................",
        "....................",
        "...................."]
    save(grid_sprite(sign, S), "cyber_spr_sign")

    # screen with 3 frames of shifting data
    strip = Image.new("RGBA", (54, 14), (0, 0, 0, 0))
    for f in range(3):
        im = Image.new("RGBA", (18, 14), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 17, 13), fill=C("06121e"), outline=C("2a2a3a"))
        rnd2 = random.Random(f * 3 + 2)
        for row in range(2, 12, 2):
            x = 2
            while x < 15:
                ln = rnd2.randrange(2, 6)
                if rnd2.random() < 0.8:
                    for k in range(min(ln, 15 - x)):
                        im.putpixel((x + k, row), C("00ff41", 220))
                x += ln + 2
        strip.paste(im, (f * 18, 0))
    save(strip, "cyber_anim_screen")

    # dangling cable
    cable = Image.new("RGBA", (10, 34), (0, 0, 0, 0))
    p = cable.load()
    for y in range(34):
        x = 5 + int(math.sin(y * 0.2) * 2.5)
        blend_px(p, x, y, C("12121c"), 10, 34)
        blend_px(p, x + 1, y, C("2a2a3a"), 10, 34)
    blend_px(p, 5 + int(math.sin(33 * 0.2) * 2.5), 33, C("00e5ff"), 10, 34)
    outline(cable, C("030308"))
    save(cable, "cyber_spr_cable")


def gen_grimoire():
    print("GRIMOIRE (brass workshop)")
    bg = Image.new("RGBA", (180, 640))
    vgrad(bg, [(0.0, C("1a120a")), (0.35, C("241812")), (0.65, C("2e2016")),
               (0.85, C("3a2818")), (1.0, C("241812"))])
    px = bg.load()
    rnd = random.Random(16)
    # warm lamp glows
    for gx, gy in ((36, 130), (140, 300), (70, 480)):
        glow(bg, gx, gy, 24, C("ffb300"), 110)
        px[gx, gy] = C("ffe082")
        px[gx, gy - 1] = C("fff8dc")
    # bookshelf silhouettes
    for sy in (200, 380, 560):
        for x in range(12, 168):
            blend_px(px, x, sy, C("140d08"), 180, 640)
            blend_px(px, x, sy + 1, C("140d08"), 180, 640)
        bx = 14
        while bx < 166:
            bw_ = rnd.randrange(4, 9)
            bh = rnd.randrange(10, 22)
            c = rnd.choice([C("4a2c18"), C("5d4037"), C("6d1a40"), C("3e4a28"), C("36455a")])
            for x in range(bx, min(166, bx + bw_)):
                for y in range(sy - bh, sy):
                    px[x, y] = c
            for x in range(bx, min(166, bx + bw_)):
                px[x, sy - bh] = (min(255, c[0] + 40), min(255, c[1] + 30), min(255, c[2] + 25), 255)
            bx += bw_ + 1
    # dust motes
    for _ in range(50):
        blend_px(px, rnd.randrange(180), rnd.randrange(640), C("ffe082", 70), 180, 640)
    save(bg, "grimoire_bg")

    mid = Image.new("RGBA", (180, 640), (0, 0, 0, 0))
    p = mid.load()
    # big gear silhouettes at the sides — solid pixel-filled gears with real
    # rectangular teeth, rim, four spokes and a hub
    for gx, gy, gr, teeth in ((0, 160, 40, 10), (180, 400, 52, 12), (10, 560, 30, 8)):
        r_tooth, r_rim, r_inner, r_hub = gr + 6, gr, gr - 9, 7
        for yy in range(gy - r_tooth - 1, gy + r_tooth + 2):
            for xx in range(gx - r_tooth - 1, gx + r_tooth + 2):
                if not (0 <= xx < 180 and 0 <= yy < 640):
                    continue
                dx, dy = xx - gx, yy - gy
                r = math.hypot(dx, dy)
                if r > r_tooth:
                    continue
                theta = math.atan2(dy, dx)
                sector = (theta / 6.28318 * teeth) % 1.0
                on_tooth = sector < 0.45
                inside = (r <= r_rim) or (on_tooth and r <= r_tooth)
                if not inside:
                    continue
                # spokes: 4 arms between hub and inner rim, gaps elsewhere
                if r_hub < r < r_inner:
                    arm = (theta / 6.28318 * 4 + 0.125) % 1.0
                    if arm > 0.28:
                        continue
                blend_px(p, xx, yy, C("1a120a", 240), 180, 640)
    # pipes crossing
    for py0, sag in ((240, 6), (520, -8)):
        for x in range(180):
            y = py0 + int(math.sin(x / 60) * sag)
            blend_px(p, x, y, C("5a4020"), 180, 640)
            blend_px(p, x, y + 1, C("7a5a30"), 180, 640)
            blend_px(p, x, y + 2, C("3a2812"), 180, 640)
            if x % 26 == 12:
                for j in range(-1, 4):
                    blend_px(p, x, y + j, C("8a6a3a"), 180, 640)
                    blend_px(p, x + 1, y + j, C("8a6a3a"), 180, 640)
    save(mid, "grimoire_mid")

    plate_n = Noise(75, 5, 1)

    def tex(x, y, edge, t_along, t_deep):
        seam = (x % 16 == 0) or (y % 13 == 0)
        if t_deep > 0.86:
            return C("ffd700") if (x + y) % 4 == 0 else C("b8860b")  # gold inner trim
        if seam:
            return C("1a0f08")
        v = plate_n.at(x, y)
        if v > 0.6:
            return C("8a6a3a")
        if v > 0.32:
            return C("6a4e28")
        return C("4a3418")

    def deco(im, edge):
        rnd2 = random.Random(hash(edge) % 44)
        w, h = im.size
        p2 = im.load()
        for _ in range(7):
            if edge == "top":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(16, 44)
            elif edge == "bottom":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(36, 64)
            elif edge == "left":
                cx, cy = rnd2.randrange(24, 62), rnd2.randrange(8, h - 8)
            else:
                cx, cy = rnd2.randrange(w - 26, w - 4), rnd2.randrange(8, h - 8)
            k = rnd2.random()
            if k < 0.45:  # rivets
                for dx, dy in ((0, 0), (5, 0), (0, 5), (5, 5)):
                    blend_px(p2, cx + dx, cy + dy, C("b8860b"), w, h)
                    blend_px(p2, cx + dx - 1, cy + dy - 1, C("ffd700", 160), w, h)
            elif k < 0.75:  # tiny gauge
                for a_i in range(10):
                    a = a_i / 10 * 6.283
                    blend_px(p2, cx + int(math.cos(a) * 3), cy + int(math.sin(a) * 3), C("d8d0c0"), w, h)
                blend_px(p2, cx, cy, C("8a1a1a"), w, h)
                blend_px(p2, cx + 1, cy - 1, C("8a1a1a"), w, h)
            else:  # pipe stub
                for j in range(6):
                    blend_px(p2, cx + j, cy, C("7a5a30"), w, h)
                    blend_px(p2, cx + j, cy + 1, C("5a4020"), w, h)
                blend_px(p2, cx + 6, cy - 1, C("8a6a3a"), w, h)
                blend_px(p2, cx + 6, cy + 2, C("8a6a3a"), w, h)

    make_edges("grimoire", tex, deco, C("120a04"), C("c8a86a"), seed=606)

    # pendulum sprite (hangs from bottom border, anchor top)
    P = {'k': C("120a04"), 'b': C("b8860b"), 'B': C("ffd700"), 'i': C("6a4e28"), 'w': C("fff8dc")}
    pend = [
        "....kk....",
        "....ki....",
        "....ik....",
        "....ki....",
        "....ik....",
        "....ki....",
        "....ik....",
        "....ki....",
        "....ik....",
        "....ki....",
        "....ik....",
        "....ki....",
        "...kBBk...",
        "..kBBBBk..",
        ".kBBwBBBk.",
        ".kBBBBBBk.",
        ".kbBBBBbk.",
        "..kbBBbk..",
        "...kbbk...",
        "....kk...."]
    save(grid_sprite(pend, P), "grimoire_spr_pendulum")

    # rotating gear strip: 4 frames 22x22, solid brass gear with real teeth.
    # One tooth pitch is 45 deg; 4 frames step 11.25 deg for a seamless loop.
    strip = Image.new("RGBA", (88, 22), (0, 0, 0, 0))
    teeth = 8
    for f in range(4):
        im = Image.new("RGBA", (22, 22), (0, 0, 0, 0))
        p = im.load()
        ang0 = f * (6.28318 / teeth / 4)
        cxg = cyg = 10.5
        r_tooth, r_rim, r_hole = 10.4, 8.2, 2.4
        for yy in range(22):
            for xx in range(22):
                dx, dy = xx - cxg, yy - cyg
                r = math.hypot(dx, dy)
                if r > r_tooth or r < r_hole:
                    continue
                theta = math.atan2(dy, dx) - ang0
                sector = (theta / 6.28318 * teeth) % 1.0
                on_tooth = sector < 0.48
                if r > r_rim and not on_tooth:
                    continue
                # shading: consistent top-left light source
                lit = (dx - dy) < -3
                dark = (dx - dy) > 4
                if r > r_rim - 1.2:  # tooth/rim band
                    col = C("ffd700") if lit else (C("8a6a3a") if dark else C("b8860b"))
                elif r > r_hole + 1.5:  # face
                    col = C("b8860b") if lit else C("8a6a3a")
                else:  # around the axle hole
                    col = C("6a4e28")
                p[xx, yy] = col
        outline(im, C("120a04"))
        strip.paste(im, (f * 22, 0))
    save(strip, "grimoire_anim_gear")


def gen_crown():
    print("CROWN (royal hall)")
    bg = Image.new("RGBA", (180, 640))
    vgrad(bg, [(0.0, C("140a24")), (0.4, C("1c1030")), (0.7, C("241640")),
               (0.9, C("2e1c4e")), (1.0, C("1c1030"))])
    px = bg.load()
    rnd = random.Random(18)
    # tall arched windows glowing with moonlight: bright dithered panes,
    # dark stone mullions, and a soft halo bleeding onto the wall
    for wx in (24, 84, 144):
        glow(bg, wx, 150, 30, C("aec6f0"), 70)
        for y in range(88, 242):
            if y < 120:
                arch = int(math.sqrt(max(0, 16 ** 2 - (y - 120) ** 2 * 0.28)))
            else:
                arch = 16
            if arch < 2:
                continue
            for x in range(wx - arch // 2, wx + arch // 2):
                if not (0 <= x < 180):
                    continue
                # mullions: center bar + horizontal bars every 30px
                mull = (x == wx) or (y % 30 == 0 and y >= 120)
                if mull:
                    px[x, y] = C("0d0618")
                    continue
                # dithered moonlit glass, brighter near the top of the arch
                bright = y < 150
                d = BAYER[y % 4][x % 4]
                if bright:
                    px[x, y] = C("dce8ff") if d < 8 else C("aec6f0")
                else:
                    px[x, y] = C("aec6f0") if d < 7 else C("7d94c8")
            # stone frame
            blend_px(px, wx - arch // 2 - 1, y, C("0d0618"), 180, 640)
            blend_px(px, wx + arch // 2, y, C("0d0618"), 180, 640)
        # window sill
        for x in range(wx - 9, wx + 10):
            blend_px(px, x, 242, C("342a4a"), 180, 640)
        # moonbeam falling into the hall
        for y in range(243, 380):
            for k in range(8):
                a = int(30 * (1 - (y - 243) / 137) * (1 - abs(k - 4) / 4.5))
                if a > 2:
                    blend_px(px, wx - 4 + k + int((y - 243) * 0.2), y, C("aec6f0", a), 180, 640)
    # hanging banners
    for bx, bc in ((54, C("6d1a40")), (114, C("1a3a6d"))):
        for y in range(60, 150):
            for x in range(bx, bx + 14):
                tip = y > 135 and abs(x - bx - 7) < (150 - y) * 0.5
                if y <= 135 or tip:
                    px[x, y] = bc if (x + y) % 9 else (min(255, bc[0] + 30), bc[1] + 10, bc[2] + 20, 255)
        for x in range(bx, bx + 14):
            px[x, 60] = C("ffd700")
        # emblem
        for dx, dy in ((6, 40), (7, 40), (6, 41), (7, 41), (5, 42), (8, 42)):
            px[bx + dx, 60 + dy] = C("ffd700")
    # candle glow dots along the floor
    for _ in range(16):
        x, y = rnd.randrange(180), rnd.randrange(560, 636)
        blend_px(px, x, y, C("ffb300", 200), 180, 640)
        blend_px(px, x, y - 1, C("ffe082", 150), 180, 640)
    save(bg, "crown_bg")

    mid = Image.new("RGBA", (180, 640), (0, 0, 0, 0))
    p = mid.load()
    # fluted marble columns at the sides
    for cx0 in (0, 166):
        for y in range(640):
            for k in range(14):
                x = cx0 + k
                if 0 <= x < 180:
                    t = k / 14
                    flute = (k % 4) < 2
                    if t < 0.1 or t > 0.92:
                        c = C("241a38")
                    elif t < 0.35:
                        c = C("564a78") if flute else C("463a5e")
                    elif t < 0.7:
                        c = C("6a5c8e") if flute else C("564a78")
                    else:
                        c = C("342a4a") if flute else C("2e2444")
                    p[x, y] = c
            if y % 64 < 3:  # gold capital band
                for k in range(-1, 15):
                    x = cx0 + k
                    if 0 <= x < 180:
                        p[x, y] = C("ffd700") if y % 64 == 0 else C("b8860b")
    # chandelier with glowing candles
    chx, chy = 90, 110
    glow(mid, chx, chy - 6, 30, C("ffb300"), 60)
    for j in range(40):
        blend_px(p, chx, chy - 40 + j, C("241a38"), 180, 640)
    for k in range(-24, 25):
        arm_y = chy + int(abs(k) * 0.3)
        blend_px(p, chx + k, arm_y, C("241a38"), 180, 640)
        blend_px(p, chx + k, arm_y + 1, C("342a4a"), 180, 640)
    for k in (-24, -12, 0, 12, 24):
        arm_y = chy + int(abs(k) * 0.3)
        for j in range(4):
            blend_px(p, chx + k, arm_y - j, C("342a4a"), 180, 640)
        blend_px(p, chx + k, arm_y - 4, C("ffb300"), 180, 640)
        blend_px(p, chx + k, arm_y - 5, C("ffe082"), 180, 640)
        glow(mid, chx + k, arm_y - 5, 5, C("ffe082"), 120)
    save(mid, "crown_mid")

    stone_n = Noise(85, 6, 2)

    def tex(x, y, edge, t_along, t_deep):
        v = stone_n.at(x, y)
        block = ((x // 12) + (y // 9)) % 2
        mortar = (x % 12 == 0) or (y % 9 == 0)
        if t_deep > 0.86:
            return C("ffd700") if (x + y) % 4 == 0 else C("b8860b")
        if mortar:
            return C("18102a")
        base = 0.12 if block else 0.0
        if v + base > 0.66:
            return C("564a78")
        if v + base > 0.38:
            return C("463a5e")
        return C("342a4a")

    def deco(im, edge):
        rnd2 = random.Random(hash(edge) % 33)
        w, h = im.size
        p2 = im.load()
        for _ in range(6):
            if edge == "top":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(16, 44)
            elif edge == "bottom":
                cx, cy = rnd2.randrange(8, w - 8), rnd2.randrange(36, 64)
            elif edge == "left":
                cx, cy = rnd2.randrange(24, 62), rnd2.randrange(8, h - 8)
            else:
                cx, cy = rnd2.randrange(w - 26, w - 4), rnd2.randrange(8, h - 8)
            k = rnd2.random()
            if k < 0.5:  # embedded gem (diamond)
                gc = rnd2.choice([C("e53935"), C("1e88e5"), C("00c853")])
                for dx, dy in ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)):
                    deco_px(im, cx + dx, cy + dy, gc)
                deco_px(im, cx, cy - 1, C("ffffff", 220))
                for dx, dy in ((0, -2), (-2, 0), (2, 0), (0, 2)):
                    deco_px(im, cx + dx, cy + dy, C("ffd700"))
            else:  # gold filigree curl
                for a_i in range(10):
                    a = a_i * 0.55
                    deco_px(im, cx + int(math.cos(a) * a_i * 0.5), cy + int(math.sin(a) * a_i * 0.4),
                            C("ffd700") if a_i % 2 else C("b8860b"))

    make_edges("crown", tex, deco, C("0d0618"), C("d8c8f0"), seed=707)

    # waving banner sprite
    B = {'k': C("0d0618"), 'r': C("6d1a40"), 'R': C("8b2252"), 'g': C("ffd700"), 'G': C("b8860b"), 'w': C("fff8dc")}
    banner = [
        "kggggggggggggk..",
        ".kGrrrrrrrrGk...",
        ".kRrrrrrrrrRk...",
        ".kRrrgggrrrRk...",
        ".kRrrgwgrrrRk...",
        ".kRrrgggrrrRk...",
        ".kRrrrgrrrrRk...",
        ".kRrrrgrrrrRk...",
        ".kRrrgggrrrRk...",
        ".kRrrrrrrrrRk...",
        ".kRrrrrrrrrRk...",
        ".kRrrRrrRrrRk...",
        ".kRrRkrrkRrRk...",
        ".kRRk.kk.kRRk...",
        ".kRk......kRk...",
        ".kk........kk...",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................"]
    save(grid_sprite(banner, B), "crown_spr_banner")

    # gold chain with medallion
    CH = {'k': C("0d0618"), 'g': C("ffd700"), 'G': C("b8860b"), 'r': C("e53935"), 'w': C("fff8dc")}
    chain = [
        "..gG..",
        ".g..G.",
        "..gG..",
        ".g..G.",
        "..gG..",
        ".g..G.",
        "..gG..",
        ".g..G.",
        "..gG..",
        ".g..G.",
        "..gG..",
        ".kggk.",
        "kgGGgk",
        "kgrrgk",
        "kgrwgk",
        "kgrrgk",
        "kgGGgk",
        ".kggk.",
        "..kk..",
        "......",
        "......",
        "......",
        "......",
        "......",
        "......",
        "......",
        "......",
        "......"]
    save(grid_sprite(chain, CH), "crown_spr_chain")

    # torch flame strip (reuse fire technique, warmer)
    strip = Image.new("RGBA", (40, 18), (0, 0, 0, 0))
    for f in range(4):
        im = Image.new("RGBA", (10, 18), (0, 0, 0, 0))
        p = im.load()
        for y in range(13):
            t = 1 - y / 12
            wdt = max(1, int(5 * (1 - t * 0.8)))
            cx = 5 + int(math.sin(f * 1.9 + y * 0.6) * t * 1.8)
            for x in range(cx - wdt // 2 - 1, cx + wdt // 2 + 1):
                r = abs(x - cx) / max(1, wdt / 2)
                if r > 1:
                    continue
                c = C("fff8dc") if (t > 0.6 and r < 0.4) else (C("ffd700") if r < 0.7 else C("ff8f00"))
                blend_px(p, x, 12 - y, c, 10, 18)
        # torch handle
        for y in range(13, 18):
            blend_px(p, 4, y, C("4a2c18"), 10, 18)
            blend_px(p, 5, y, C("6b4226"), 10, 18)
        strip.paste(im, (f * 10, 0))
    save(strip, "crown_anim_torch")


THEMES = {
    "meadow": gen_meadow, "enchant": gen_enchant, "fire": gen_fire,
    "ocean": gen_ocean, "cyber": gen_cyber, "grimoire": gen_grimoire,
    "crown": gen_crown,
}

if __name__ == "__main__":
    which = [a.lower() for a in sys.argv[1:]] or list(THEMES)
    for t in which:
        THEMES[t]()
    print("done.")
