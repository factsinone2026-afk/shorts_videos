"""Short «Думаешь, ты везде весишь одинаково? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 23 Dec 2026):
- Live Science «Would I Weigh Less at the Equator?»: "an object at the equator weighs a mere 0.5 percent less than at
  the poles"; cause = Earth's rotation and the equatorial bulge.
- Normal gravity (WGS84 / Somigliana): equator 9.780 m/s², poles 9.832 m/s² -> −0.53 % (70 kg -> −0.37 kg; 150 lb -> −0.8 lb).
- Radii 6 378 km (equator) vs 6 357 km (poles) -> 21 km (13 mi) farther (Baird, WTAMU «Do I weigh less on the equator»).
- Equator speed: 40 075 km / 23.93 h = 1 674 km/h (1 040 mph). Centrifugal 0.0339 m/s² vs gravitation ≈9.814 at the
  equator -> weightless at sqrt(9.814/0.0339) ≈ 17× faster spin -> day 23.93 h / 17 ≈ 84 min (computed).
NEW layout: headline inside a bathroom-scale LCD panel (dark glass, lime segment-style digits, 6-cell battery progress)
at the top-left; palette ice-blue pole vs coral equator on deep teal-black; scenes: Earth with two people (pole/equator),
two bathroom scales with readouts, polar view spinning Earth with speed arrow, oblate cross-section with radii,
fast-spinning Earth with a person lifting off, 24 h ring shrinking to 1 h 24 min.
usage: python3 equator_weight.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
ICE, CORAL, LIME, SAND, WHT, INK = (160, 212, 255), (255, 128, 92), (190, 255, 110), (236, 214, 170), (246, 246, 250), (10, 22, 24)

if LANG == "ru":
    LINES = [["Думаешь, ты везде весишь одинаково?", "Миф!"],
             "На полюсе семьдесят килограммов, а на экваторе на триста семьдесят граммов меньше.",
             "Причина первая: Земля крутится, экватор мчится почти тысяча семьсот километров в час.",
             "Вторая: Земля сплюснута, на экваторе ты на двадцать один километр дальше от центра.",
             "А крутись Земля в семнадцать раз быстрее, на экваторе ты бы не весил ничего.",
             "Сутки длились бы меньше полутора часов.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("ТЫ ВЕЗДЕ ВЕСИШЬ", "ОДИНАКОВО?"), ("НА ЭКВАТОРЕ ВЕСЫ ПОКАЖУТ", "−370 ГРАММ"), ("ПРИЧИНА 1: ЗЕМЛЯ КРУТИТСЯ", "≈ 1 700 КМ/Ч"),
           ("ПРИЧИНА 2: ЗЕМЛЯ СПЛЮСНУТА", "+21 КМ ОТ ЦЕНТРА"), ("КРУТИСЬ ЗЕМЛЯ В 17 РАЗ БЫСТРЕЕ", "0 КГ"), ("СУТКИ ДЛИЛИСЬ БЫ", "1 Ч 24 МИН")]
    CHIP = ["", "g: 9,832 на полюсе → 9,780 на экваторе", "вращение «отнимает» часть веса", "сплюснутость на рисунке преувеличена",
            "вес на экваторе исчез бы совсем", "а где на Земле ты легче всего? ↓"]
    STAMP_W, POLE, EQ, UNIT, KMH, SPD = "МИФ", "ПОЛЮС", "ЭКВАТОР", "кг", "км/ч", "≈ 1 700"
    W0, W1, DEC = 70.0, 69.63, ","
    RP, RE, DR, H_, M_ = "6 357 км", "6 378 км", "+21 км", "ч", "мин"
else:
    LINES = [["Do you weigh the same everywhere on Earth?", "Myth!"],
             "A hundred fifty pounds at the North Pole is almost a pound less at the equator.",
             "Reason one: Earth spins, and the equator moves at over a thousand miles per hour.",
             "Reason two: Earth is squashed, so the equator is thirteen miles farther out.",
             "Spin Earth seventeen times faster, and you'd weigh nothing at the equator.",
             "A day would last less than an hour and a half.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("DO YOU WEIGH THE SAME", "EVERYWHERE?"), ("AT THE EQUATOR A SCALE SHOWS", "ALMOST 1 LB LESS"), ("REASON 1: EARTH SPINS", "1,000+ MPH"),
           ("REASON 2: EARTH IS SQUASHED", "+13 MILES OUT"), ("IF EARTH SPUN 17× FASTER", "0 LB"), ("A DAY WOULD LAST", "1 H 24 MIN")]
    CHIP = ["", "g: 9.832 at the pole → 9.780 at the equator", "spinning “takes away” some weight", "flattening exaggerated in the drawing",
            "your weight at the equator would vanish", "where on Earth do you weigh the least? ↓"]
    STAMP_W, POLE, EQ, UNIT, KMH, SPD = "MYTH", "POLE", "EQUATOR", "lb", "mph", "1,040"
    W0, W1, DEC = 150.0, 149.2, "."
    RP, RE, DR, H_, M_ = "3,950 mi", "3,963 mi", "+13 mi", "h", "min"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

def space(t, seed, tint=(0.0, 0.05, 0.06)):
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    img = np.repeat((np.array([0.0, 0.012, 0.018]) * (1 - yy) + np.array(tint) * yy).astype(np.float32), W, axis=1)
    return img + MG.stars(W, H, seed=seed, t=t, n=900) * 0.55
def to_im(img, bloom=0.45): return Image.fromarray(MG.post(img, bloom=bloom, grain=2.0)).convert("RGBA")
def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=tuple(col) + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))
def num(v, dec=1): return f"{v:.{dec}f}".replace(".", DEC)

def person(im, x, y, s, ang=0.0, col=WHT, a=1.0):
    """pictogram standing with feet at (x, y); ang = degrees, 0 = upright (ccw)."""
    S = int(s * 2.4); lay = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c = S / 2; A = int(255 * a); C = tuple(col) + (A,)
    d.ellipse([c - s * 0.13, c - s * 1.0, c + s * 0.13, c - s * 0.74], fill=C)                   # head
    d.rounded_rectangle([c - s * 0.17, c - s * 0.70, c + s * 0.17, c - s * 0.28], int(s * 0.08), fill=C)   # torso
    for k in (-1, 1):
        d.line([c + k * s * 0.17, c - s * 0.64, c + k * s * 0.30, c - s * 0.36], fill=C, width=max(3, int(s * 0.09)))
        d.line([c + k * s * 0.08, c - s * 0.30, c + k * s * 0.11, c], fill=C, width=max(3, int(s * 0.11)))
    lay = lay.rotate(ang, resample=Image.BICUBIC, center=(c, c))
    im.alpha_composite(lay, (int(x - c), int(y - c)))

def scale_top(im, cx, cy, w, reading, accent, a=1.0, feet=True):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([cx - w / 2 + 10, cy - w / 2 + 22, cx + w / 2 + 10, cy + w / 2 + 22], int(w * 0.16), fill=(0, 0, 0, 120))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([cx - w / 2, cy - w / 2, cx + w / 2, cy + w / 2], int(w * 0.16), fill=(236, 238, 240, 255), outline=accent + (255,), width=8)
    d.rounded_rectangle([cx - w * 0.43, cy - w * 0.43, cx + w * 0.43, cy + w * 0.43], int(w * 0.12), fill=(214, 220, 226, 255))
    lw, lh = w * 0.56, w * 0.20; ly = cy - w * 0.25
    d.rounded_rectangle([cx - lw / 2, ly - lh / 2, cx + lw / 2, ly + lh / 2], 14, fill=(16, 26, 20, 255))
    f = K.fnt(int(lh * 0.78), "ExtraBold")
    d.text((cx + lw * 0.06, ly), reading, font=f, fill=LIME + (255,), anchor="mm")
    d.text((cx + lw / 2 - 10, ly + lh * 0.30), UNIT, font=K.fnt(int(lh * 0.26), "Bold"), fill=(150, 200, 110, 255), anchor="rm")
    if feet:
        for k in (-1, 1):
            fx = cx + k * w * 0.17
            d.ellipse([fx - w * 0.085, cy - w * 0.04, fx + w * 0.085, cy + w * 0.33], fill=(60, 66, 80, 235))
            for j in range(5):
                tx = fx + k * (-0.05 + 0.025 * j) * w
                d.ellipse([tx - w * 0.018, cy - w * 0.08 - (j % 2) * 4, tx + w * 0.018, cy - w * 0.045], fill=(60, 66, 80, 235))

# ---------------------------------------------------------------- scenes
EQV = MG.view_basis(0.18)
def art(sc, t, L):
    if sc == 0:
        img = space(t, 5)
        body = MG.spin(MG.frame_basis((0.0, 0.0, 1.0)), 0.6 + t * 0.12)
        cx, cy, R = 520, 960, 360
        MG.sphere(img, cx, cy, R, body, MG.view_basis(0.0), (0.5, 0.45, 0.75), "earth")
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        d.line([cx - 2, cy - R - 70, cx - 2, cy + R + 70], fill=(255, 255, 255, 60), width=3)          # axis
        d.arc([cx - R, cy - 26, cx + R, cy + 26], 0, 180, fill=CORAL + (200,), width=5)              # equator
        bob = 6 * math.sin(t * 3)
        person(im, cx, cy - R + 2, 120, 0, ICE)
        person(im, cx - R + 2, cy, 120, 90, CORAL)
        d = ImageDraw.Draw(im, "RGBA")
        label(d, cx + 40, cy - R - 120 + bob, POLE, ICE, 44, 1, "lm", "ExtraBold")
        label(d, cx - R - 150, cy + 120 - bob, EQ, CORAL, 44, 1, "lm", "ExtraBold")
        return im
    if sc == 1:
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; xx = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
        k = np.clip((xx - 0.42) / 0.16, 0, 1)
        left = np.array([0.10, 0.20, 0.32]) * (1 - yy) + np.array([0.30, 0.45, 0.60]) * yy
        right = np.array([0.30, 0.12, 0.06]) * (1 - yy) + np.array([0.70, 0.40, 0.18]) * yy
        img = (left * (1 - k) + right * k).astype(np.float32)
        im = to_im(img, 0.2); d = ImageDraw.Draw(im, "RGBA")
        r = np.random.default_rng(3)                                                                # snow left, sun rays right
        for _ in range(60):
            x, y = r.uniform(0, 440), (r.uniform(0, H) + t * r.uniform(30, 90)) % H
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 255, int(r.uniform(60, 160))))
        for i in range(9):
            q = math.radians(200 + i * 14 + 3 * math.sin(t)); d.line([1080, 520, 1080 + 900 * math.cos(q), 520 - 900 * math.sin(q)], fill=(255, 220, 140, 26), width=40)
        k2 = ease((t - 0.5) / 0.7)
        scale_top(im, 285, 960, 380, num(W0), ICE)
        scale_top(im, 735, 960, 380, num(W0 + (W1 - W0) * k2, 1 if LANG == "en" else 1), CORAL)
        d = ImageDraw.Draw(im, "RGBA")
        label(d, 285, 715, POLE, ICE, 52, 1, w="ExtraBold"); label(d, 735, 715, EQ, CORAL, 52, 1, w="ExtraBold")
        if k2 > 0.95:
            label(d, 735, 1215, f"−{num(W0 - W1, 2 if LANG == 'ru' else 1)} {UNIT}", LIME, 70, ease((t - 1.2) / 0.3), w="ExtraBold")
        return im
    if sc == 2:
        img = space(t, 9)
        e = 0.30; body = MG.spin(MG.frame_basis((0.0, 0.0, 1.0)), -t * 0.9)
        cx, cy, R = 540, 930, 370
        MG.sphere(img, cx, cy, R, body, MG.view_basis(e), (0.45, 0.5, 0.75), "earth")
        im = to_im(img, 0.3); d = ImageDraw.Draw(im, "RGBA")
        ry = R * math.sin(e)
        d.arc([cx - R, cy - ry, cx + R, cy + ry], 0, 180, fill=CORAL + (170,), width=5)            # equator (front half)
        k = ease((t - 0.2) / 0.9)
        th1 = math.pi - k * math.pi * 0.85
        pts = [(cx + (R + 34) * math.cos(th), cy + (ry + 34) * math.sin(th)) for th in np.linspace(math.pi, th1, 40)]
        if k > 0.03:
            d.line(pts, fill=LIME + (255,), width=14, joint="curve")
            (x0, y0), (x1, y1) = pts[-2], pts[-1]; L_ = math.hypot(x1 - x0, y1 - y0) + 1e-6; ux, uy = (x1 - x0) / L_, (y1 - y0) / L_
            d.polygon([(x1 + ux * 42, y1 + uy * 42), (x1 - uy * 26, y1 + ux * 26), (x1 + uy * 26, y1 - ux * 26)], fill=LIME + (255,))
        d.line([cx, cy - R - 60, cx, cy - R + 10], fill=(255, 255, 255, 120), width=4)
        person(im, cx - R + 2, cy, 110, 90, CORAL)
        d = ImageDraw.Draw(im, "RGBA")
        label(d, cx, 1290, f"{SPD} {KMH}", LIME, 86, k, w="ExtraBold")
        return im
    if sc == 3:
        img = space(t, 13)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        cx, cy = 520, 930; k = ease(t / 0.8)
        rx, ry = 380, 380 - 70 * k
        for f_, col in ((1.0, (40, 110, 200)), (0.97, (70, 140, 90)), (0.86, (190, 80, 40)), (0.52, (240, 150, 50)), (0.26, (255, 230, 140))):
            d.ellipse([cx - rx * f_, cy - ry * f_, cx + rx * f_, cy + ry * f_], fill=col + (255,))
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(170, 220, 255, 255), width=6)
        d.ellipse([cx - 380, cy - 380, cx + 380, cy + 380], outline=(255, 255, 255, 70), width=3)   # ghost sphere
        d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=WHT + (255,))
        k2 = ease((t - 0.6) / 0.5)
        d.line([cx, cy, cx, cy - ry], fill=ICE + (255,), width=8); d.line([cx, cy, cx - rx, cy], fill=CORAL + (255,), width=8)
        label(d, cx + 24, cy - ry / 2, RP, ICE, 42, 1, "lm", "ExtraBold")
        label(d, cx - rx / 2, cy + 46, RE, CORAL, 42, 1, "mm", "ExtraBold")
        person(im, cx - rx + 2, cy, 110, 90, CORAL)
        d = ImageDraw.Draw(im, "RGBA")
        if k2 > 0:
            bx = cx - rx - 30
            d.line([bx - 170, cy - 60, bx - 170, cy + 60], fill=LIME + (int(255 * k2),), width=6)
            label(d, 170, cy - 130, DR, LIME, 72, k2, "mm", "ExtraBold")
        return im
    if sc == 4:
        img = space(t, 17)
        m = 1 + 16 * ease((t - 0.3) / 1.6)
        ang = 0.6 + 0.25 * t + 0.6 * max(0, t - 0.3) * (m - 1) / 4
        cx, cy, R = 600, 980, 360
        MG.sphere(img, cx, cy, R, MG.spin(MG.frame_basis((0.0, 0.0, 1.0)), ang), MG.view_basis(0.0), (0.5, 0.45, 0.75), "earth")
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        sp = (m - 1) / 16
        for i in range(10):                                                                         # motion streaks
            yy = cy - R * 0.8 + i * R * 0.18; ww = math.sqrt(max(0, R * R - (yy - cy) ** 2))
            off = ((t * 900 * sp + i * 97) % (2 * ww + 1)) - ww
            d.line([cx + off - 80 * sp, yy, cx + off, yy], fill=(255, 255, 255, int(90 * sp)), width=4)
        lift = 120 * ease((t - 1.6) / 1.0)
        person(im, cx - R - 10 - lift, cy - 0.3 * lift, 120, 90 + 25 * ease((t - 1.6) / 1.0), CORAL)
        d = ImageDraw.Draw(im, "RGBA")
        label(d, 640, 520, f"×{int(round(m))}", LIME, 120, 1, w="ExtraBold")
        wv = max(0.0, W1 * (1 - ease((t - 0.3) / 1.9)))
        d.rounded_rectangle([90, 1230, 470, 1330], 18, fill=(16, 26, 20, 240), outline=LIME + (160,), width=3)
        d.text((280, 1280), f"{num(wv)} {UNIT}", font=K.fnt(64), fill=LIME + (255,), anchor="mm")
        return im
    if sc == 5:
        img = space(t, 21)
        cx, cy, R = 540, 900, 330
        MG.sphere(img, cx, cy, 170, MG.spin(MG.frame_basis((0.0, 0.0, 1.0)), t * 3.0), MG.view_basis(0.0), (0.7, 0.3, 0.6), "earth")
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        k = ease((t - 0.2) / 1.0); frac = 1 - (1 - 84 / 1440) * k
        d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(255, 255, 255, 50), width=36)
        d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * frac, fill=LIME + (255,), width=36)
        for i in range(24):
            q = math.radians(90 - i * 15); r1 = R + 34
            d.line([cx + (R + 22) * math.cos(q), cy - (R + 22) * math.sin(q), cx + r1 * math.cos(q), cy - r1 * math.sin(q)], fill=(255, 255, 255, 140), width=4)
        mins = 1440 * frac
        label(d, cx, cy + R + 110, f"{int(mins // 60)} {H_} {int(mins % 60):02d} {M_}", WHT, 78, 1, w="ExtraBold")
        return im

# ---------------------------------------------------------------- layout: bathroom-scale LCD headline
def lcd(im, sc, l1, l2, t, instant=False):
    x0, x1, y0, y1 = 70, 1010, 100, 400
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0 - 14, y0 - 14, x1 + 14, y1 + 14], 40, fill=(222, 226, 230, 235))
    d.rounded_rectangle([x0, y0, x1, y1], 30, fill=(14, 24, 18, 245))
    for gy in range(y0 + 10, y1 - 6, 6): d.line([x0 + 16, gy, x1 - 16, gy], fill=(255, 255, 255, 6), width=1)
    im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im, "RGBA")
    k = 1.0 if instant else ease((t - 0.04) / 0.22)
    f1 = K.fit(d, l1, 46, x1 - x0 - 90, "Bold"); f2 = K.fit(d, l2, 112, x1 - x0 - 90)
    d.text((x0 + 46, y0 + 66), l1, font=f1, fill=SAND + (240,), anchor="lm")
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.text((x0 + 46, y0 + 178 + (1 - k) * 10), l2, font=f2, fill=LIME + (int(170 * k),), anchor="lm")
    im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(10))); d = ImageDraw.Draw(im, "RGBA")
    d.text((x0 + 46, y0 + 178 + (1 - k) * 10), l2, font=f2, fill=LIME + (int(255 * k),), anchor="lm")
    for i in range(NS):                                                                              # battery-style progress
        cx0 = x0 + 46 + i * 52
        d.rounded_rectangle([cx0, y1 - 44, cx0 + 40, y1 - 26], 5, fill=LIME + (230,) if i <= sc else (255, 255, 255, 40))
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.30)
    im = lcd(im, sc, *TXT[sc], t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 520, 960, col=(255, 70, 70), rot=-9)
    return K.chip(im, CHIP[sc], t, y=1385) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "EquatorWeight_EN" if LANG == "en" else "EquatorWeight_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "synthwave"), seed=379, lang=LANG))
