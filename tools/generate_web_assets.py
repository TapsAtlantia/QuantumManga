#!/usr/bin/env python3
"""Generate + gather the pixel art for the download website (docs/assets/)."""
import math
import os
import random
import shutil

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), "..")
SRC = os.path.join(ROOT, "app", "src", "main", "res", "drawable-nodpi")
OUT = os.path.join(ROOT, "docs", "assets")
os.makedirs(OUT, exist_ok=True)


def C(h, a=255):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def save(im, name):
    im.save(os.path.join(OUT, name + ".png"))
    print("  wrote", name + ".png", im.size)


# ---- copy the app's own art so the site shows the real thing ---------------
COPY = [
    "fire_bg", "ocean_bg", "cyber_bg", "enchant_bg", "grimoire_bg", "crown_bg",
    "meadow_bg", "meadow_anim_bee", "meadow_anim_butterfly", "ocean_anim_fish",
    "fire_anim_flame", "grimoire_anim_gear", "enchant_anim_rune",
    "crown_anim_torch", "enchant_spr_shard", "ocean_spr_jelly",
    "meadow_spr_lantern",
]
for name in COPY:
    shutil.copyfile(os.path.join(SRC, name + ".png"), os.path.join(OUT, name + ".png"))
    print("  copied", name + ".png")

# ---- starfield tiles (two parallax depths) ---------------------------------
rnd = random.Random(7)
far = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
for _ in range(42):
    x, y = rnd.randrange(160), rnd.randrange(160)
    far.putpixel((x, y), rnd.choice([C("9a90c0", 150), C("6a5c8e", 170), C("e8e0ff", 110)]))
save(far, "stars_far")

near = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
d = ImageDraw.Draw(near)
for _ in range(26):
    x, y = rnd.randrange(200), rnd.randrange(200)
    kind = rnd.random()
    if kind > 0.8:  # cross sparkle
        c = C("ffffff", 230)
        d.point((x, y), c)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            d.point((x + dx, y + dy), C("b388ff", 150))
    elif kind > 0.5:
        d.point((x, y), C("ffffff", 220))
        d.point((x + 1, y), C("ffffff", 120))
    else:
        d.point((x, y), C("00e5d0", 180))
save(near, "stars_near")

# ---- moon with halo --------------------------------------------------------
moon = Image.new("RGBA", (36, 36), (0, 0, 0, 0))
p = moon.load()
for y in range(36):
    for x in range(36):
        r = math.hypot(x - 18, y - 18)
        if r < 9:
            c = C("fff8dc") if (x - y) < 2 else C("e8dfc0")
            if (x * 7 + y * 13) % 23 == 0 and r < 7:
                c = C("cfc4a0")  # craters
            p[x, y] = c
        elif r < 17:
            a = int(60 * (1 - (r - 9) / 8) ** 2)
            if a > 3:
                p[x, y] = C("fff8dc", a)
save(moon, "moon")

# ---- floating island (hero) ------------------------------------------------
isl = Image.new("RGBA", (110, 64), (0, 0, 0, 0))
p = isl.load()
rnd = random.Random(4)
top = 18
# rocky underside: inverted jagged cone
for y in range(top, 58):
    t = (y - top) / 40
    half = int(52 * (1 - t ** 0.8)) + rnd.randrange(-2, 3)
    for x in range(55 - half, 55 + half):
        if 0 <= x < 110:
            v = (x * 13 + y * 7) % 17
            c = C("342a4a") if v < 6 else (C("463a5e") if v < 12 else C("241a38"))
            p[x, y] = c
# grass cap
for x in range(3, 107):
    depth = 3 + (x * 11 % 3)
    for y in range(top - depth, top + 2):
        if 0 <= y < 64:
            v = (x * 5 + y * 3) % 11
            p[x, y] = C("2e7057") if v < 5 else (C("55a882") if v < 8 else C("1d5038"))
# flowers + crystals on top
for fx, fc in ((20, "e91e63"), (44, "ffeb3b"), (78, "ba68c8"), (95, "e91e63")):
    p[fx, top - 4] = C(fc)
    p[fx, top - 5] = C(fc, 200)
for cx0, ch in ((32, 8), (62, 12), (68, 7)):
    for k in range(ch):
        p[cx0, top - 4 - k] = C("b388ff") if k < ch - 2 else C("f3e5f5")
        if k % 3 == 1 and cx0 + 1 < 110:
            p[cx0 + 1, top - 4 - k] = C("7c4dff")
# dangling vines
for vx in (18, 40, 87):
    ln = rnd.randrange(6, 14)
    for k in range(ln):
        yy = 40 + k
        if yy < 64:
            p[vx, yy] = C("2e7057", 220)
save(isl, "island")

# ---- mountain ridges (seamless horizontal tiles) ---------------------------
for name, w, h, col, amp, base in (("ridge_far", 320, 90, "241640", 26, 0.45),
                                   ("ridge_near", 320, 70, "140a24", 20, 0.5)):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = im.load()
    for x in range(w):
        t = x / w * 2 * math.pi
        yy = int(h * base + math.sin(t * 2) * amp * 0.5 + math.sin(t * 5 + 1.3) * amp * 0.3
                 + math.sin(t * 9 + 0.4) * amp * 0.2)
        for y in range(max(0, yy), h):
            p[x, y] = C(col)
        if 0 <= yy - 1 < h and x % 3 != 0:
            p[x, yy - 1] = C(col, 160)  # soft crest
    save(im, name)

# ---- favicon ---------------------------------------------------------------
fav = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
p = fav.load()
shard = [
    "......11......",
    ".....1221.....",
    ".....1231.....",
    "....12331.....",
    "....123321....",
    "...1233321....",
    "...12333321...",
    "..123333321...",
    "..1233333321..",
    "..1233333321..",
    "...12333321...",
    "...123321.....",
    "....1231......",
    "....121.......",
    ".....1........",
]
cols = {1: C("14052a"), 2: C("b388ff"), 3: C("7c4dff")}
for y, row in enumerate(shard):
    for x, ch in enumerate(row):
        if ch != ".":
            p[x + 1, y] = cols[int(ch)]
save(fav, "favicon")

# ---- og banner for link previews ------------------------------------------
og = Image.new("RGBA", (640, 336))
enchant = Image.open(os.path.join(SRC, "enchant_bg.png")).convert("RGBA")
crop = enchant.crop((0, 40, 180, 134)).resize((640, 336), Image.NEAREST)
og.paste(crop, (0, 0))
d = ImageDraw.Draw(og)
d.rectangle((0, 116, 640, 226), fill=(13, 10, 30, 200))
try:
    font = ImageFont.load_default()
    txt = Image.new("RGBA", (200, 40), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    td.text((2, 2), "QUANTUMMANGA", font=font, fill=C("00e5d0"))
    td.text((30, 18), "pixel reader", font=font, fill=C("d8c8f0"))
    big = txt.resize((800, 160), Image.NEAREST).crop((0, 0, 640, 160))
    og.alpha_composite(big, (16, 100))
except Exception:
    pass
save(og.convert("RGB").convert("RGBA"), "og")

print("done.")
