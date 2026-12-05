"""Mature, topic-neutral channel branding: stopwatch logo + science line-icons banner."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
OUT = "/home/claude/brand/"
import os

def font(size, w="ExtraBold"):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_name(w); return f

def bg(w, h, c1, c2, accent, glow_xy, glow_r):
    yy, xx = np.mgrid[0:h, 0:w]
    k = (yy / h)[..., None]
    g = np.array(c1) * (1 - k) + np.array(c2) * k
    d = np.sqrt((xx - glow_xy[0]) ** 2 + (yy - glow_xy[1]) ** 2)[..., None]
    g = g + np.array(accent) * 0.22 * np.exp(-(d / glow_r) ** 2)
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGBA")

def stopwatch(img, cx, cy, R, acc, letter, frac=0.25):
    S = 4  # supersample
    lay = Image.new("RGBA", (img.width * S, img.height * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy, R = cx * S, cy * S, R * S
    lw = int(R * 0.075)
    # crown + side button
    d.rounded_rectangle([cx - R * 0.16, cy - R * 1.30, cx + R * 0.16, cy - R * 1.12], radius=int(R * 0.05), fill=(235, 235, 240))
    d.rectangle([cx - R * 0.06, cy - R * 1.14, cx + R * 0.06, cy - R * 1.0], fill=(235, 235, 240))
    a = math.radians(-45)
    bx, by = cx + R * 1.08 * math.sin(a + math.pi / 2 * 0) , cy
    d.line([(cx + R * 0.80, cy - R * 0.80), (cx + R * 0.93, cy - R * 0.93)], fill=(235, 235, 240), width=int(lw * 1.4))
    # ring
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(235, 235, 240), width=lw)
    # progress arc (accent)
    r2 = R * 0.80
    d.arc([cx - r2, cy - r2, cx + r2, cy + r2], -90, -90 + 360 * frac, fill=acc, width=int(R * 0.12))
    # ticks
    for i in range(60):
        ang = math.radians(i * 6 - 90)
        r_in = R * (0.84 if i % 5 else 0.78); r_out = R * 0.90
        if i % 5 == 0:
            d.line([(cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)), (cx + r_out * math.cos(ang), cy + r_out * math.sin(ang))],
                   fill=(235, 235, 240, 200), width=int(R * 0.025))
    # letter
    sz = int(R * 1.0)
    while True:
        f = font(sz, "Black"); bb = d.textbbox((0, 0), letter, font=f)
        if bb[2] - bb[0] <= R * 1.18: break
        sz -= 4
    d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), letter, font=f, fill=(255, 255, 255))
    lay = lay.resize(img.size, Image.LANCZOS)
    img.alpha_composite(lay)

# ---- line icons for banner pattern ----
def icon_atom(d, x, y, s, col, w):
    for k in range(3):
        ang = k * 60
        pts = [(x + s * math.cos(t) * math.cos(math.radians(ang)) - s * 0.38 * math.sin(t) * math.sin(math.radians(ang)),
                y + s * math.cos(t) * math.sin(math.radians(ang)) + s * 0.38 * math.sin(t) * math.cos(math.radians(ang)))
               for t in np.linspace(0, 2 * math.pi, 60)]
        d.line(pts, fill=col, width=w)
    d.ellipse([x - s * .12, y - s * .12, x + s * .12, y + s * .12], fill=col)

def icon_planet(d, x, y, s, col, w):
    d.ellipse([x - s * .55, y - s * .55, x + s * .55, y + s * .55], outline=col, width=w)
    d.arc([x - s, y - s * .3, x + s, y + s * .3], 160, 380, fill=col, width=w)

def icon_dna(d, x, y, s, col, w):
    for ph in (0, math.pi):
        pts = [(x + s * .35 * math.sin(t * 2 + ph), y - s + t / math.pi * s) for t in np.linspace(0, 2 * math.pi, 50)]
        d.line(pts, fill=col, width=w)
    for t in np.linspace(0.3, 2 * math.pi - 0.3, 7):
        yy = y - s + t / math.pi * s
        d.line([(x + s * .35 * math.sin(t * 2), yy), (x - s * .35 * math.sin(t * 2), yy)], fill=col, width=max(1, w - 1))

def icon_bulb(d, x, y, s, col, w):
    d.ellipse([x - s * .45, y - s * .75, x + s * .45, y + s * .15], outline=col, width=w)
    d.rectangle([x - s * .2, y + s * .2, x + s * .2, y + s * .45], outline=col, width=w)

def icon_globe(d, x, y, s, col, w):
    d.ellipse([x - s * .6, y - s * .6, x + s * .6, y + s * .6], outline=col, width=w)
    d.ellipse([x - s * .25, y - s * .6, x + s * .25, y + s * .6], outline=col, width=w)
    d.line([(x - s * .6, y), (x + s * .6, y)], fill=col, width=w)

def icon_flask(d, x, y, s, col, w):
    d.line([(x - s * .15, y - s * .6), (x - s * .15, y - s * .1), (x - s * .5, y + s * .55), (x + s * .5, y + s * .55),
            (x + s * .15, y - s * .1), (x + s * .15, y - s * .6)], fill=col, width=w, joint="curve")

def icon_hourglass(d, x, y, s, col, w):
    d.line([(x - s * .4, y - s * .6), (x + s * .4, y - s * .6), (x - s * .4, y + s * .6), (x + s * .4, y + s * .6), (x - s * .4, y - s * .6)],
           fill=col, width=w)

ICONS = [icon_atom, icon_planet, icon_dna, icon_bulb, icon_globe, icon_flask, icon_hourglass]

THEMES = {
    "ru": dict(acc=(46, 196, 182), letter="ФАКТ", title="ФАКТЫ ЗА МИНУТУ",
               cats="Космос · Природа · Человек · История · Наука", tag="Проверенный факт каждый день"),
    "en": dict(acc=(255, 140, 50), letter="FACT", title="FACTS IN ONE",
               cats="Space · Nature · Human body · History · Science", tag="A verified fact every day"),
}
C1, C2 = (14, 16, 24), (24, 28, 40)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for lang, th in THEMES.items():
        acc = th["acc"]
        # avatar
        A = 800
        av = bg(A, A, C1, C2, acc, (A / 2, A / 2), 380)
        stopwatch(av, A / 2, A / 2 + 40, 250, acc + (255,), th["letter"], 0.25)
        av.convert("RGB").save(OUT + f"avatar_{lang}.png")
        # banner 2560x1440, safe 1546x423
        BW, BH = 2560, 1440
        bn = bg(BW, BH, C1, C2, acc, (BW / 2, BH / 2), 700)
        d = ImageDraw.Draw(bn, "RGBA")
        r = np.random.default_rng(5)
        sx0, sy0 = (BW - 1546) / 2, (BH - 423) / 2
        for gy in range(0, BH + 200, 200):
            for gx in range(0, BW + 200, 220):
                x, y = gx + (110 if (gy // 200) % 2 else 0) + r.uniform(-20, 20), gy + r.uniform(-20, 20)
                if sx0 - 60 < x < sx0 + 1546 + 60 and sy0 - 60 < y < sy0 + 423 + 60: continue
                ICONS[int(r.integers(len(ICONS)))](d, x, y, 46, (255, 255, 255, 34), 3)
        stopwatch(bn, sx0 + 190, BH / 2 + 15, 150, acc + (255,), th["letter"], 0.25)
        d = ImageDraw.Draw(bn, "RGBA")
        tx0, tw = sx0 + 400, 1546 - 420
        s = 140
        while d.textlength(th["title"], font=font(s)) > tw: s -= 4
        f1 = font(s); d.text((tx0, sy0 + 70), th["title"], font=f1, fill=(255, 255, 255))
        d.rectangle([tx0, sy0 + 80 + s * 1.05, tx0 + 140, sy0 + 88 + s * 1.05], fill=acc)
        f2 = font(50, "SemiBold"); d.text((tx0, sy0 + 115 + s * 1.05), th["cats"], font=f2, fill=(210, 214, 225))
        f3 = font(46, "Bold"); d.text((tx0, sy0 + 190 + s * 1.05), th["tag"], font=f3, fill=acc)
        bn.convert("RGB").save(OUT + f"banner_{lang}.png")
    print("ok")
