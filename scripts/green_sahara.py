"""Short «Думаешь, Сахара всегда была пустыней? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 27 Dec 2026):
- MIT News 2013 («Sahara was far less dusty than today», McGee et al.): "As recently as 5,000 years ago, the Sahara ... was a
  verdant landscape, with sprawling vegetation and numerous lakes"; African Humid Period "likely lasted from 11,000 to 5,000
  years ago"; "Ancient cave paintings in the region depict hippos in watering holes, and roving herds of elephants and
  giraffes"; it "ended abruptly, with the region drying back into desert within a span of one to two centuries".
- MIT News 2019 («A pacemaker for North African climate», Skonieczny et al., Science Advances): greening driven by "changes to
  the Earth's axis as the planet orbits the sun", "every 20,000 years".
- University of Bristol 2023 (Armstrong et al., Nature Communications): humid periods "occurred every 21,000 years", driven by
  "Earth's orbital precession" ("how Earth wobbles on its axis"); rivers, lakes and hippos; none during the ice ages.
NEW layout: top-left «expedition tag» (terracotta pill with compass + big sand-white line, left-aligned) and a persistent
«ЛЕТ НАЗАД» timeline 12 000 → сейчас with the green 11 000–5 000 band and a moving marker. Palette: sand ochre, savanna
green, lake turquoise, terracotta. Scenes: dunes with heat shimmer, dunes turning into savanna with a lake + acacias +
hippo, rock-art wall with animals drawn stroke by stroke, 3D Earth whose tilted axis wobbles (sped up), moisture wave
with ≈21 000-year bracket over a landscape that follows it, savanna drying back to dunes with a «100–200 лет» counter.
usage: python3 green_sahara.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
SAND, TERRA, GRN, LAKE, CREAM, INK = (238, 196, 128), (214, 96, 58), (120, 200, 90), (70, 200, 210), (252, 242, 222), (34, 22, 14)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_MF = {}
def mono(s):
    if s not in _MF: _MF[s] = ImageFont.truetype(MONO, s)
    return _MF[s]

if LANG == "ru":
    LINES = [["Думаешь, Сахара всегда была пустыней?", "Миф!"],
             "Всего пять тысяч лет назад здесь росли травы и было много озёр.",
             "На скалах люди рисовали бегемотов, слонов и жирафов.",
             "Причина — в космосе: земная ось медленно покачивается, как волчок.",
             "Примерно раз в двадцать одну тысячу лет летнее солнце греет сильнее, и в Сахару приходят дожди.",
             "А высохла она быстро — всего за одно-два столетия. Как думаешь, Сахара снова станет зелёной?",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("САХАРА", "ВСЕГДА ПУСТЫНЯ?"), ("5 000 ЛЕТ НАЗАД", "ТРАВА И ОЗЁРА"), ("НАСКАЛЬНЫЕ РИСУНКИ", "БЕГЕМОТЫ В САХАРЕ"),
           ("ПРИЧИНА — В КОСМОСЕ", "ОСЬ ЗЕМЛИ КАЧАЕТСЯ"), ("КАЖДЫЕ ~21 000 ЛЕТ", "ДОЖДИ ВОЗВРАЩАЮТСЯ"), ("И ВДРУГ", "ВЫСОХЛА ЗА 1–2 ВЕКА")]
    CHIP = ["", "озёра, саванна, бегемоты", "рисункам тысячи лет", "показано очень ускоренно",
            "лето в Африке теплее → сильнее муссоны", "позеленеет ли Сахара снова? ↓"]
    STAMP_W = "МИФ"; TL = "ЛЕТ НАЗАД"; NOW = "сейчас"; ANIM = ["бегемот", "слон", "жираф"]
    WET, DRY, BR = "влажно", "сухо", "≈ 21 000 лет"; CNT = "100–200 ЛЕТ"; AX = "ось"; GREENB = "зелёная Сахара"
else:
    LINES = [["Think the Sahara was always a desert?", "Myth!"],
             "Five thousand years ago, it had grass and lakes.",
             "People painted hippos, elephants and giraffes on its rocks.",
             "The cause is in space: Earth's axis wobbles like a spinning top.",
             "Every twenty-one thousand years or so, summers get sunnier, and the rains return.",
             "And it dried out in just one or two centuries. Will it turn green again?",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("THE SAHARA", "ALWAYS A DESERT?"), ("5,000 YEARS AGO", "GRASS AND LAKES"), ("ROCK ART", "HIPPOS IN THE SAHARA"),
           ("THE CAUSE IS IN SPACE", "EARTH'S AXIS WOBBLES"), ("EVERY ~21,000 YEARS", "THE RAINS RETURN"), ("THEN, SUDDENLY", "DRY IN 1–2 CENTURIES")]
    CHIP = ["", "lakes, savanna, hippos", "these paintings are thousands of years old", "shown hugely sped up",
            "warmer African summers → stronger monsoon", "will the Sahara turn green again? ↓"]
    STAMP_W = "MYTH"; TL = "YEARS AGO"; NOW = "now"; ANIM = ["hippo", "elephant", "giraffe"]
    WET, DRY, BR = "wet", "dry", "≈ 21,000 years"; CNT = "100–200 YEARS"; AX = "axis"; GREENB = "green Sahara"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

def lerp(a, b, k): return tuple(int(x + (y - x) * k) for x, y in zip(a, b))
def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=tuple(col) + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(20, 12, 6, int(200 * a)))

# ---------------------------------------------------------------- landscape: dunes <-> savanna (g = greenness 0..1)
_YY = np.linspace(0, 1, H, dtype=np.float32)[:, None]
_SH = None
def shimmer_maps():
    global _SH
    if _SH is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); _SH = (xx, yy)
    return _SH
LAYERS = [  # base y, amplitude, wavelength, phase, parallax speed, desert col, green col
    (900, 60, 260, 0.3, 6, (228, 170, 120), (110, 150, 120)),
    (1010, 80, 330, 1.7, 12, (236, 178, 110), (96, 160, 84)),
    (1150, 95, 410, 3.1, 22, (242, 186, 104), (110, 176, 70)),
    (1330, 110, 520, 4.6, 36, (248, 196, 112), (126, 186, 64))]
def ridge(x, base, amp, wl, ph, sh):
    xs = x + sh
    return base - amp * (0.6 * np.abs(np.sin(xs / wl + ph)) + 0.4 * np.sin(xs / (wl * 0.43) + 2 * ph) * 0.5)

def land(t, g, hippo=True, caravan=True):
    sky_top = np.array(lerp((150, 170, 205), (60, 120, 200), g), np.float32) / 255
    sky_bot = np.array(lerp((252, 222, 170), (190, 225, 240), g), np.float32) / 255
    yv = np.clip(_YY / 0.62, 0, 1)[..., None]
    img = np.repeat(sky_top * (1 - yv) + sky_bot * yv, W, axis=1)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    # sun
    sl = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
    sx, sy = 770, 700
    sd.ellipse([sx - 220, sy - 220, sx + 220, sy + 220], fill=(255, 240, 200, int(120 - 60 * g)))
    im = Image.alpha_composite(im, sl.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(im, "RGBA"); d.ellipse([sx - 80, sy - 80, sx + 80, sy + 80], fill=(255, 248, 225, 255))
    # clouds when green
    if g > 0.05:
        cl = Image.new("RGBA", im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cl)
        for i, (cx, cy, s) in enumerate(((220, 560, 1.0), (560, 500, 0.8), (930, 600, 1.1))):
            cx = (cx + t * 14 * (1 + i * 0.3)) % (W + 300) - 150
            for dx, dy, r in ((0, 0, 70), (70, 10, 55), (-70, 15, 50), (30, -35, 50)):
                cd.ellipse([cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s], fill=(255, 255, 255, int(200 * g)))
        im = Image.alpha_composite(im, cl.filter(ImageFilter.GaussianBlur(6)))
    xs = np.arange(-20, W + 40, 12).astype(np.float32)
    for li, (base, amp, wl, ph, sp, dc, gc) in enumerate(LAYERS):
        ys = ridge(xs, base, amp * (1 - 0.55 * g), wl, ph, t * sp)
        col = lerp(dc, gc, g)
        mk = Image.new("L", im.size, 0); ImageDraw.Draw(mk).polygon([(-20, H)] + list(zip(xs.tolist(), ys.tolist())) + [(W + 40, H)], fill=255)
        fy = np.clip((_YY - (base - amp) / H) / ((amp + 320) / H), 0, 1)[..., None]
        gcol = np.array(col, np.float32)[None, None] * (1.10 - 0.38 * fy)
        lay = Image.fromarray(np.clip(np.repeat(gcol, W, axis=1), 0, 255).astype(np.uint8)).convert("RGBA"); lay.putalpha(mk)
        ld = ImageDraw.Draw(lay)
        if li >= 2 and g < 0.9:      # wind ripples
            for r in range(7):
                yy0 = base + 40 + r * 55 + li * 10
                rx = np.arange(-20, W + 40, 16).astype(np.float32)
                ry = yy0 + 10 * np.sin(rx / 45.0 + r * 1.3 + li) + 0.25 * (ridge(rx, base, amp, wl, ph, t * sp) - base)
                ld.line(list(zip(rx.tolist(), ry.tolist())), fill=lerp(col, (120, 70, 40), 0.35) + (int(90 * (1 - g)),), width=3)
        lay.putalpha(Image.fromarray(np.minimum(np.array(lay.getchannel("A")), np.array(mk))))
        # crest highlight + slip-face shadow (desert only)
        if g < 0.95:
            ld.line(list(zip(xs.tolist(), (ys + 3).tolist())), fill=lerp(col, (255, 240, 210), 0.5) + (int(200 * (1 - g)),), width=5)
        im = Image.alpha_composite(im, lay)
        if li == 2 and g < 0.98 and caravan:    # camel caravan walking along the ridge
            ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); a = int(235 * (1 - g))
            for ci in range(3):
                cxp = (180 + ci * 150 + t * 30) % (W + 200) - 100
                cyp = float(np.interp(cxp, xs, ys)) + 6
                c = (80, 48, 28, a); ph_ = t * 6 + ci
                for lgx, sgn in ((-30, 1), (-18, -1), (22, 1), (34, -1)):
                    d.line([cxp + lgx, cyp - 50, cxp + lgx + 9 * sgn * math.sin(ph_), cyp], fill=c, width=7)
                d.ellipse([cxp - 48, cyp - 80, cxp + 48, cyp - 42], fill=c); d.ellipse([cxp - 26, cyp - 104, cxp + 16, cyp - 60], fill=c)
                d.line([cxp + 42, cyp - 62, cxp + 64, cyp - 104], fill=c, width=12); d.ellipse([cxp + 56, cyp - 116, cxp + 86, cyp - 96], fill=c)
            im = Image.alpha_composite(im, ov)
        if li == 1 and g > 0.02:      # acacias on the middle layer
            ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            for tx in (150, 470, 820):
                ty = float(np.interp(tx, xs, ridge(xs, base, amp * (1 - 0.55 * g), wl, ph, t * sp))) + 18
                a = int(255 * ease((g - 0.3) / 0.5))
                if a <= 0: continue
                c = (40, 70, 30, a)
                d.line([tx, ty, tx - 6, ty - 95], fill=c, width=9); d.line([tx - 4, ty - 70, tx + 40, ty - 105], fill=c, width=6)
                d.ellipse([tx - 95, ty - 140, tx + 85, ty - 92], fill=c); d.ellipse([tx - 60, ty - 158, tx + 60, ty - 118], fill=c)
            im = Image.alpha_composite(im, ov)
    arr = np.array(im.convert("RGB"), np.float32) / 255
    # depth shading toward the bottom
    arr *= (1.0 - 0.25 * np.clip((_YY[..., None] - 0.55) / 0.45, 0, 1))
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    # lake + grass in the foreground
    if g > 0.02:
        lk = Image.new("RGBA", im.size, (0, 0, 0, 0)); kd = ImageDraw.Draw(lk)
        lw, lh, lx, ly = 420 * ease(g), 95 * ease(g), 470, 1290
        kd.ellipse([lx - lw, ly - lh, lx + lw, ly + lh], fill=LAKE + (int(235 * ease(g)),))
        for i in range(5):
            yy = ly - lh * 0.6 + i * lh * 0.3; ww = lw * (0.75 - 0.08 * abs(i - 2)); off = 30 * math.sin(t * 1.5 + i)
            kd.line([lx - ww * 0.5 + off, yy, lx + ww * 0.3 + off, yy], fill=(220, 250, 255, int(130 * ease(g))), width=4)
        im = Image.alpha_composite(im, lk); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        if hippo and g > 0.75:          # hippo head peeking out of the water
            a = int(255 * ease((g - 0.75) / 0.25)); hx, hy = 400 + 10 * math.sin(t), 1292 + 4 * math.sin(t * 2)
            c = (95, 80, 95, a)
            d.ellipse([hx - 70, hy - 34, hx + 70, hy + 22], fill=c); d.ellipse([hx + 30, hy - 30, hx + 110, hy + 16], fill=c)
            d.ellipse([hx - 60, hy - 62, hx - 34, hy - 30], fill=c); d.ellipse([hx - 14, hy - 62, hx + 12, hy - 30], fill=c)
            d.ellipse([hx - 30, hy - 40, hx - 16, hy - 26], fill=(20, 20, 20, a)); d.ellipse([hx + 2, hy - 40, hx + 16, hy - 26], fill=(20, 20, 20, a))
            d.line([hx - 80, hy + 20, hx + 120, hy + 20], fill=(220, 250, 255, a // 2), width=4)
        rng = np.random.default_rng(5); ga = int(255 * ease((g - 0.2) / 0.6))
        if ga > 0:
            for i in range(140):
                x = rng.uniform(-10, W + 10); y = rng.uniform(1380, 1920); hgt = rng.uniform(25, 60) * (0.6 + y / 2400)
                sw = 8 * math.sin(t * 2.2 + x / 90)
                d.line([x, y, x + sw, y - hgt], fill=lerp((70, 130, 40), (150, 200, 80), rng.uniform()) + (ga,), width=4)
        im = Image.alpha_composite(im, ov)
    # heat shimmer (desert)
    if g < 0.9:
        xx, yy = shimmer_maps(); k = (1 - g) * np.clip(1 - np.abs(yy - 900) / 140, 0, 1)
        dx = (2.6 * np.sin(yy / 6.0 + t * 9.0) * k).astype(np.float32)
        a = np.array(im); a = cv2.remap(a, xx + dx, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        im = Image.fromarray(a, "RGBA")
    return im

# ---------------------------------------------------------------- rock wall
_WALL = None
def wall():
    global _WALL
    if _WALL is None:
        rng = np.random.default_rng(9); n = np.zeros((H, W), np.float32)
        for s, a in ((6, 0.5), (24, 0.3), (90, 0.2), (300, 0.15)):
            r = rng.random((H // s + 2, W // s + 2)).astype(np.float32)
            n += a * cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)[:H, :W]
        n = (n - n.min()) / (n.max() - n.min())
        base = np.array([0.80, 0.56, 0.38], np.float32) * (0.80 + 0.35 * n[..., None])
        strata = 0.06 * np.sin(np.arange(H, dtype=np.float32) / 37.0 + 3 * n.mean(axis=1))[:, None, None]
        _WALL = np.clip(base + strata, 0, 1)
        im = Image.fromarray((_WALL * 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im, "RGBA")
        for i in range(9):
            x0, y0 = rng.uniform(0, W), rng.uniform(450, 1600); pts = [(x0, y0)]
            for j in range(6): x0 += rng.uniform(-60, 60); y0 += rng.uniform(30, 80); pts.append((x0, y0))
            d.line(pts, fill=(60, 30, 18, 120), width=3)
        _WALL = im
    return _WALL.copy()

def strokes_hippo(cx, cy):
    return [("e", (cx - 130, cy - 60, cx + 110, cy + 60)), ("e", (cx + 80, cy - 55, cx + 190, cy + 15)),
            ("l", [(cx - 90, cy + 40), (cx - 95, cy + 105)]), ("l", [(cx - 40, cy + 50), (cx - 40, cy + 110)]),
            ("l", [(cx + 30, cy + 50), (cx + 32, cy + 110)]), ("l", [(cx + 80, cy + 40), (cx + 86, cy + 105)]),
            ("e", (cx + 100, cy - 75, cx + 125, cy - 50)), ("l", [(cx - 130, cy - 10), (cx - 165, cy + 15)])]
def strokes_elephant(cx, cy):
    return [("e", (cx - 140, cy - 80, cx + 90, cy + 60)), ("e", (cx + 50, cy - 110, cx + 160, cy - 10)),
            ("l", [(cx + 150, cy - 60), (cx + 185, cy), (cx + 190, cy + 70), (cx + 170, cy + 100)]),
            ("e", (cx + 30, cy - 95, cx + 90, cy - 5)),
            ("l", [(cx - 110, cy + 40), (cx - 110, cy + 130)]), ("l", [(cx - 60, cy + 50), (cx - 60, cy + 130)]),
            ("l", [(cx + 20, cy + 50), (cx + 20, cy + 130)]), ("l", [(cx + 65, cy + 40), (cx + 65, cy + 130)]),
            ("l", [(cx - 140, cy - 20), (cx - 170, cy + 30)])]
def strokes_giraffe(cx, cy):
    return [("e", (cx - 100, cy - 40, cx + 70, cy + 40)), ("l", [(cx + 50, cy - 20), (cx + 90, cy - 120), (cx + 115, cy - 220)]),
            ("e", (cx + 95, cy - 250, cx + 165, cy - 215)), ("l", [(cx + 110, cy - 245), (cx + 105, cy - 275)]),
            ("l", [(cx - 80, cy + 25), (cx - 90, cy + 150)]), ("l", [(cx - 40, cy + 30), (cx - 40, cy + 150)]),
            ("l", [(cx + 20, cy + 30), (cx + 25, cy + 150)]), ("l", [(cx + 55, cy + 20), (cx + 65, cy + 150)]),
            ("l", [(cx - 100, cy - 10), (cx - 130, cy + 40)])]
def paint(d, strokes, k, col):
    n = len(strokes)
    for i, (kind, geo) in enumerate(strokes):
        kk = max(0.0, min(1.0, k * n - i))
        if kk <= 0: break
        a = int(235 * kk)
        if kind == "e": d.ellipse(geo, outline=col + (a,), width=16)
        else:
            pts = geo; m = max(2, int(round(len(pts) * kk + 0.49)))
            d.line(pts[:m], fill=col + (a,), width=16, joint="curve")

# ---------------------------------------------------------------- Earth with wobbling axis
TILT = math.radians(23.4)
def body_from_axis(n, ang):
    n = np.array(n, float); n /= np.linalg.norm(n)
    f = np.cross(n, (1.0, 0.0, 0.0)); f /= np.linalg.norm(f); e = np.cross(n, f)
    return MG.spin(np.stack([e, n, f]), ang)
_STARS = {}
def stars(seed):
    if seed not in _STARS: _STARS[seed] = MG.stars(W, H, seed=seed, t=0.0, n=900) * 0.6
    return _STARS[seed]

# ---------------------------------------------------------------- scenes
def wave(x):  # moisture vs "time" (x in periods)
    return math.cos(2 * math.pi * x) * (0.75 + 0.25 * math.cos(2 * math.pi * x / 4.3))

def art(sc, t, L):
    if sc == 0:
        return land(t, 0.0)
    if sc == 1:
        return land(t, ease((t - 0.15) / 1.4))
    if sc == 2:
        im = wall(); d = ImageDraw.Draw(im, "RGBA")
        col = (135, 28, 16); cols = [col, (110, 24, 14), (150, 45, 18)]
        pos = [(290, 720), (330, 1110), (720, 900)]
        fns = [strokes_hippo, strokes_elephant, strokes_giraffe]; ANI = [ANIM[0], ANIM[1], ANIM[2]]
        for i, (fn, (cx, cy)) in enumerate(zip(fns, pos)):
            k = ease((t - 0.2 - i * 0.55) / 0.75)
            if k > 0:
                lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); paint(ImageDraw.Draw(lay, "RGBA"), fn(cx, cy), k, cols[i])
                im = Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(1.5)))
                d = ImageDraw.Draw(im, "RGBA")
                lx = cx + 20; ly = cy + 185
                label(d, lx, ly, ANI[i], CREAM, 44, ease((k - 0.7) / 0.3))
        # torch light
        lx, ly = 540 + 260 * math.sin(t * 0.8), 1000 + 160 * math.cos(t * 0.6)
        yy, xx = np.ogrid[0:H:4, 0:W:4]
        m = np.clip(1.15 - np.sqrt((xx * 4 - lx) ** 2 + (yy * 4 - ly) ** 2) / 1200, 0.6, 1.15).astype(np.float32)
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
        a = np.array(im.convert("RGB"), np.float32) * m[..., None] * np.array([1.05, 0.95, 0.85], np.float32)
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    if sc == 3:
        img = np.zeros((H, W, 3), np.float32) + np.array([0.004, 0.006, 0.02], np.float32) + stars(21)
        phi = 0.4 + t * 1.1
        n = (math.sin(TILT) * math.cos(phi), math.cos(TILT), math.sin(TILT) * math.sin(phi))
        view = MG.view_basis(0.12); R, cx, cy = 300, 540, 1010
        MG.sphere(img, cx, cy, R, body_from_axis(n, t * 2.2), view, (-0.8, 0.3, 0.6), "earth")
        im = Image.fromarray(MG.post(img, bloom=0.4, grain=2.0)).convert("RGBA"); d = ImageDraw.Draw(im, "RGBA")
        def proj(v, s): return (cx + s * (np.dot(v, view[0])), cy - s * (np.dot(v, view[1])))
        # precession cone at the top
        ring = []
        for j in range(73):
            p = 2 * math.pi * j / 72; v = (math.sin(TILT) * math.cos(p), math.cos(TILT), math.sin(TILT) * math.sin(p)); ring.append(proj(v, R * 1.55))
        for j in range(0, 72, 2): d.line([ring[j], ring[j + 1]], fill=SAND + (200,), width=5)
        top, bot = proj(n, R * 1.55), proj(n, -R * 1.35)
        d.line([bot, (cx, cy)], fill=(255, 255, 255, 120), width=6)
        d.line([(cx, cy), top], fill=CREAM + (255,), width=8)
        d.ellipse([top[0] - 14, top[1] - 14, top[0] + 14, top[1] + 14], fill=TERRA + (255,))
        label(d, top[0] + 30, top[1] - 10, AX, CREAM, 38, ease((t - 0.3) / 0.3), anchor="lm")
        d.line([(cx, cy - R * 1.75), (cx, cy - R * 1.2)], fill=(255, 255, 255, 70), width=3)
        label(d, cx - 40, cy - R * 1.7, "23,4°" if LANG == "ru" else "23.4°", SAND, 36, ease((t - 0.6) / 0.3), anchor="rm")
        return im
    if sc == 4:
        # cursor runs over 2.2 periods; the landscape follows the moisture under it
        u = ease(t / (L * 0.85)) * 2.2 - 0.1
        gnow = max(0.0, min(1.0, (wave(u) + 0.1) / 0.7))
        im = land(t, gnow, hippo=False, caravan=False); d = ImageDraw.Draw(im, "RGBA")
        x0, x1, y0, y1 = 70, 1000, 520, 900
        pn = Image.new("RGBA", im.size, (0, 0, 0, 0)); pd = ImageDraw.Draw(pn)
        pd.rounded_rectangle([x0, y0, x1, y1], 28, fill=(30, 20, 12, 205), outline=SAND + (140,), width=3)
        im = Image.alpha_composite(im, pn); d = ImageDraw.Draw(im, "RGBA")
        mid = (y0 + y1) / 2 + 20; amp = 120
        pts = []
        for j in range(181):
            xx = -0.1 + 2.2 * j / 180
            pts.append((x0 + 40 + (x1 - x0 - 80) * j / 180, mid - amp * wave(xx), xx))
        for j in range(180):
            if pts[j][2] > u: break
            col = GRN if wave(pts[j][2]) > 0.1 else SAND
            d.line([pts[j][:2], pts[j + 1][:2]], fill=col + (255,), width=9)
        d.line([x0 + 30, mid - amp * 0.1, x1 - 30, mid - amp * 0.1], fill=(255, 255, 255, 50), width=2)
        d.text((x0 + 26, y0 + 28), WET, font=mono(30), fill=GRN + (230,), anchor="lm")
        d.text((x0 + 26, y1 - 28), DRY, font=mono(30), fill=SAND + (230,), anchor="lm")
        cxu = x0 + 40 + (x1 - x0 - 80) * (u + 0.1) / 2.2
        d.ellipse([cxu - 13, mid - amp * wave(u) - 13, cxu + 13, mid - amp * wave(u) + 13], fill=CREAM + (255,))
        kb = ease((u - 1.0) / 0.2)
        if kb > 0:   # bracket between the first two peaks (x=0 and x=1)
            xa = x0 + 40 + (x1 - x0 - 80) * 0.1 / 2.2; xb = x0 + 40 + (x1 - x0 - 80) * 1.1 / 2.2; yb = mid - amp - 34
            d.line([xa, yb + 18, xa, yb, xb, yb, xb, yb + 18], fill=CREAM + (int(255 * kb),), width=5)
            label(d, (xa + xb) / 2, yb - 30, BR, CREAM, 40, kb, w="ExtraBold")
        return im
    if sc == 5:
        kd = ease((t - 0.3) / 1.3); g = 1 - kd
        im = land(t, g); d = ImageDraw.Draw(im, "RGBA")
        ka = ease((t - 0.2) / 0.3)
        if ka > 0:
            f = K.fnt(92); w = d.textlength(CNT, font=f)
            d.rounded_rectangle([540 - w / 2 - 40, 640, 540 + w / 2 + 40, 790], 36, fill=(30, 20, 12, int(215 * ka)), outline=TERRA + (int(255 * ka),), width=6)
            d.text((540, 716), CNT, font=f, fill=CREAM + (int(255 * ka),), anchor="mm")
        return im

# ---------------------------------------------------------------- layout: expedition tag + years-ago timeline
TL_MARK = [0, 5000, 7000, 5000, 5000, None]
def header(im, l1, l2, t, sc, L, instant=False):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for i in range(26): sd.rectangle([0, i * 18, W, i * 18 + 18], fill=(24, 14, 6, int(190 * (1 - i / 26) ** 1.4)))
    im = Image.alpha_composite(im, sh); d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    f1 = K.fit(d, l1, 40, 700, "Bold"); w1 = d.textlength(l1, font=f1)
    X = 80
    d.rounded_rectangle([X, 118, X + w1 + 110, 186], 34, fill=TERRA + (int(245 * a1),))
    ccx, ccy = X + 40, 152                                                           # compass icon
    d.ellipse([ccx - 20, ccy - 20, ccx + 20, ccy + 20], outline=CREAM + (int(255 * a1),), width=4)
    ang = 0.6 * math.sin(t * 2.0)
    d.polygon([(ccx + 16 * math.sin(ang), ccy - 16 * math.cos(ang)), (ccx + 5 * math.cos(ang), ccy + 5 * math.sin(ang)),
               (ccx - 5 * math.cos(ang), ccy - 5 * math.sin(ang))], fill=CREAM + (int(255 * a1),))
    d.text((X + 74, 153), l1, font=f1, fill=CREAM + (int(255 * a1),), anchor="lm")
    f2 = K.fit(d, l2, 100, 900)
    d.text((X - 4 + (1 - a2) * -20, 262), l2, font=f2, fill=CREAM + (int(255 * a2),), anchor="lm", stroke_width=5, stroke_fill=INK + (int(220 * a2),))
    # timeline (12 000 years ago -> now)
    tx0, tx1, ty = 90, 900, 392
    def X_(y): return tx0 + (tx1 - tx0) * (1 - y / 12000)
    d.rounded_rectangle([tx0 - 20, ty - 44, tx1 + 70, ty + 50], 20, fill=(24, 14, 6, 170))
    d.line([tx0, ty, tx1, ty], fill=SAND + (255,), width=10)
    d.line([X_(11000), ty, X_(5000), ty], fill=GRN + (255,), width=14)
    for yv, lab in ((11000, "11 000" if LANG == "ru" else "11,000"), (5000, "5 000" if LANG == "ru" else "5,000"), (0, NOW)):
        d.line([X_(yv), ty - 14, X_(yv), ty + 14], fill=CREAM + (220,), width=4)
        d.text((X_(yv), ty + 32), lab, font=mono(24), fill=CREAM + (220,), anchor="mm")
    d.text((tx0, ty - 26), TL, font=mono(24), fill=SAND + (220,), anchor="lm")
    if sc == 1: d.text((X_(8000), ty - 26), GREENB, font=mono(24), fill=GRN + (int(255 * ease((t - 0.8) / 0.4)),), anchor="mm")
    m = TL_MARK[sc]
    if sc == 0: m = 0
    if sc == 1: m = 5000 * ease((t - 0.1) / 0.9)
    if sc == 5: m = 5000 - 200 * ease((t - 0.3) / 1.3)
    mx = X_(m); d.ellipse([mx - 17, ty - 17, mx + 17, ty + 17], fill=CREAM + (255,), outline=TERRA + (255,), width=6)
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.25)
    im = header(im, *TXT[sc], t, sc, L, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 1180, col=(200, 40, 30), rot=-9)
    if sc == 5:
        return K.chip(im, CHIP[5], max(0.0, t - L * 0.45), y=1385)
    return K.chip(im, CHIP[sc], t, y=1385) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in [int(s) for s in os.environ.get("SCENES", "0,1,2,3,4,5").split(",")]:
        for kk in [float(x) for x in os.environ.get("KS", "0,0.5,0.97").split(",")]:
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "GreenSahara_EN" if LANG == "en" else "GreenSahara_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "pulse"), seed=431, lang=LANG))
