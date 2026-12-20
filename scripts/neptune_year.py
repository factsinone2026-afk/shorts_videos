"""Short «Хоть один человек прожил год Нептуна? Ни один!» (RU/EN). myth_kit voice/mix.
Facts (checked 20 Dec 2026):
- NASA Science «Neptune: Facts»: one orbit "in about 165 Earth years (60,190 Earth days)"; "In 2011 Neptune completed
  its first 165-year orbit since its discovery in 1846"; Galle found it, Le Verrier predicted its position mathematically.
- NASA/Hubble «Neptune Completes its First Circuit Around the Sun Since its Discovery» (12 Jul 2011): Galle discovered
  the planet on September 23, 1846; "Today marks Neptune's first orbit around the Sun since it was discovered".
- Oldest verified person: Jeanne Calment, 122 years (Guinness). 122 < 165. Next lap: 2011 + 164.8 ≈ 2176.
NEW layout: «calendar sheet» headline (cream card with coral binding + rings, top-left), year-progress arc motif.
Palette: deep Neptune blue / coral / cream / aqua. Scenes: Neptune + life-arc, orbits with Earth-lap counter,
life-vs-year bars, telescope view 1846, full lap with year counter 1846→2011, timeline 1846–2011–2026–2176.
usage: python3 neptune_year.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG
import planet_sprites as PS

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
CORAL, CREAM, AQUA, INK, BLUE, WHT = (255, 112, 92), (250, 240, 222), (96, 226, 232), (22, 28, 52), (70, 120, 255), (246, 246, 250)

if LANG == "ru":
    LINES = [["Хоть один человек прожил целый год Нептуна?", "Ни один!"],
             "Нептун облетает Солнце за сто шестьдесят пять земных лет.",
             "А рекорд жизни человека — сто двадцать два года.",
             "Нептун открыли в тысяча восемьсот сорок шестом году.",
             "И первый полный круг с тех пор он закончил только в две тысячи одиннадцатом.",
             "Следующий — примерно в две тысячи сто семьдесят шестом.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("ХОТЬ КТО-ТО ПРОЖИЛ", "ГОД НЕПТУНА?"), ("ОДИН ГОД НЕПТУНА", "165 ЛЕТ"),
           ("РЕКОРД ЖИЗНИ", "122 ГОДА"), ("НЕПТУН ОТКРЫТ", "В 1846"),
           ("ПЕРВЫЙ КРУГ", "ТОЛЬКО В 2011"), ("СЛЕДУЮЩИЙ", "≈ 2176")]
    CHIP = ["", "за это время Земля делает 165 кругов", "до года Нептуна не хватило бы 43 лет",
            "сначала его вычислили на бумаге", "весь круг — за одну жизнь Нептуна", "а сколько тебе лет по Нептуну? пиши ↓"]
    STAMP_W, EARTH_L, LAPS, YR = "НИ ОДИН", "Земля", "кругов Земли", "лет"
    BARS = [("Рекорд жизни", "122"), ("Год Нептуна", "165")]
    YOU = "ты здесь"
else:
    LINES = [["Has anyone ever lived through one year on Neptune?", "Nobody!"],
             "Neptune takes one hundred sixty-five Earth years to go around the Sun once.",
             "The oldest person ever lived to one hundred twenty-two.",
             "Neptune was discovered in eighteen forty-six.",
             "It finished its first full lap since then only in twenty eleven.",
             "The next one? Around twenty one seventy-six.",
             "Follow for more space facts.",
             "Quick question:"]
    TXT = [("HAS ANYONE LIVED", "A NEPTUNE YEAR?"), ("ONE NEPTUNE YEAR", "165 YEARS"),
           ("OLDEST HUMAN EVER", "122 YEARS"), ("NEPTUNE FOUND", "IN 1846"),
           ("FIRST FULL LAP", "ONLY IN 2011"), ("THE NEXT ONE", "≈ 2176")]
    CHIP = ["", "Earth goes around 165 times meanwhile", "still 43 years short of one Neptune year",
            "it was first found with maths, on paper", "one full lap = one Neptune year", "how old are you in Neptune years? ↓"]
    STAMP_W, EARTH_L, LAPS, YR = "NOBODY", "Earth", "Earth laps", "yrs"
    BARS = [("Oldest human", "122"), ("Neptune year", "165")]
    YOU = "you are here"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

# ---------------------------------------------------------------- helpers
YY = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
def space(t, seed=3, tint=(0.01, 0.03, 0.09)):
    img = MG.stars(W, H, seed=seed, t=t, n=900) * 0.7
    img += np.array(tint) * (1 - YY) + np.array([0.0, 0.03, 0.07]) * YY ** 2
    return img

def sun(img, cx, cy, R, t):
    S = int(R * 5); x0, y0 = int(cx - S / 2), int(cy - S / 2)
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32); r = np.sqrt((xs - S / 2) ** 2 + (ys - S / 2) ** 2) / R
    core = np.clip((1.05 - r) * 6, 0, 1)[..., None] * np.array([1.4, 1.15, 0.7])
    halo = (np.exp(-np.clip(r - 1, 0, None) / 0.35) * 0.6 * (r > 0.9))[..., None] * np.array([1.0, 0.65, 0.25])
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if X1 <= X0 or Y1 <= Y0: return
    sl = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0)); a = np.clip((1.05 - r) * 6, 0, 1)[..., None][sl]
    img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - a) + core[sl] + halo[sl]

def put(img, spr, cx, cy):
    s, (c, _) = spr; a = np.asarray(s).astype(np.float32) / 255; S = a.shape[0]
    x0, y0 = int(cx - c), int(cy - c); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if X1 <= X0 or Y1 <= Y0: return
    p = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - p[..., 3:]) + p[..., :3] * p[..., 3:]
_SPR = {}
def spr(kind, R, rot=0.0, light=(-0.7, 0.35, 0.6)):
    k = (kind, int(R), round(rot, 2), tuple(round(v, 2) for v in light))
    if k not in _SPR:
        if len(_SPR) > 80: _SPR.clear()
        _SPR[k] = PS.sprite(kind, R, light=light, rot=rot)
    return _SPR[k]

def to_im(img): return Image.fromarray(MG.post(img, bloom=0.4, grain=2.0)).convert("RGBA")
def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=col + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))
def dashed_ellipse(d, cx, cy, rx, ry, col, a=1.0, n=90, w=3):
    for i in range(0, n, 2):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d.line([cx + rx * math.cos(t0), cy + ry * math.sin(t0), cx + rx * math.cos(t1), cy + ry * math.sin(t1)], fill=col + (int(255 * a),), width=w)
def person(d, x, y, h, col, a=1.0):
    """generic pictogram person, feet at (x, y)."""
    c = col + (int(255 * a),); r = h * 0.11
    d.ellipse([x - r, y - h, x + r, y - h + 2 * r], fill=c)
    d.rounded_rectangle([x - h * 0.15, y - h + 2.3 * r, x + h * 0.15, y - h * 0.38], int(h * 0.06), fill=c)
    d.rounded_rectangle([x - h * 0.14, y - h * 0.42, x - h * 0.02, y], int(h * 0.05), fill=c)
    d.rounded_rectangle([x + h * 0.02, y - h * 0.42, x + h * 0.14, y], int(h * 0.05), fill=c)

def orbit_view(t, ang_n, earth_ang, seed, cx=540, cy=900, rn=410, fl=0.5, rn_pl=44, trail=None):
    img = space(t, seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([cx - 140, cy - 140 * fl, cx + 140, cy + 140 * fl], outline=(140, 200, 255, 120), width=3)
    d.ellipse([cx - rn, cy - rn * fl, cx + rn, cy + rn * fl], outline=(140, 170, 255, 80), width=3)
    if trail is not None:
        a0, a1 = trail
        pts = [(cx + rn * math.cos(a), cy + rn * fl * math.sin(a)) for a in np.linspace(a0, a1, max(2, int(abs(a1 - a0) * 40)))]
        if len(pts) > 1: d.line(pts, fill=CORAL + (230,), width=9, joint="curve")
    a = np.asarray(lay).astype(np.float32) / 255; img = img * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]
    ex, ey = cx + 140 * math.cos(earth_ang), cy + 140 * fl * math.sin(earth_ang)
    nx, ny = cx + rn * math.cos(ang_n), cy + rn * fl * math.sin(ang_n)
    if math.sin(earth_ang) < 0: put(img, spr("earth", 15, light=(-math.cos(earth_ang), 0.2, 0.5)), ex, ey)
    if math.sin(ang_n) < 0: put(img, spr("neptune", rn_pl, light=(-math.cos(ang_n), 0.2, 0.5)), nx, ny)
    sun(img, cx, cy, 46, t)
    if math.sin(earth_ang) >= 0: put(img, spr("earth", 15, light=(-math.cos(earth_ang), 0.2, 0.5)), ex, ey)
    if math.sin(ang_n) >= 0: put(img, spr("neptune", rn_pl, light=(-math.cos(ang_n), 0.2, 0.5)), nx, ny)
    return img, (ex, ey), (nx, ny)

# ---------------------------------------------------------------- scenes
_yy, _xx = np.mgrid[0:H, 0:W]; TELE_MASK = (((_xx - 540) ** 2 + (_yy - 860) ** 2) < 330 * 330)[..., None]; del _yy, _xx
def art(sc, t, L):
    if sc == 0:
        img = space(t, 3)
        cx, cy, R = 540, 900, 270
        put(img, spr("neptune", R, rot=t * 0.25, light=(-0.75, 0.3, 0.6)), cx, cy)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        rr = R + 60
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], 0, 360, fill=(255, 255, 255, 50), width=14)
        k = 0.74 * ease(t / 1.1)                    # 122/165 of the year arc
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], -90, -90 + 360 * k, fill=CORAL + (255,), width=14)
        an = math.radians(-90 + 360 * k)
        px, py = cx + (rr + 70) * math.cos(an), cy + (rr + 70) * math.sin(an)
        person(d, px, py + 40, 84, CREAM, ease(t / 0.3))
        return im
    if sc == 1:
        p = ease(t / max(L - 0.3, 1.0))
        an = -math.pi / 2 + 2 * math.pi * p * 0.999
        img, e, n = orbit_view(t, an, -math.pi / 2 + 2 * math.pi * 165 * p, 6, trail=(-math.pi / 2, an))
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        n_laps = int(165 * p)
        label(d, 540, 1220, f"{n_laps}", CREAM, 120, 1, w="ExtraBold"); label(d, 540, 1300, LAPS, AQUA, 40)
        return im
    if sc == 2:
        img = space(t, 9, tint=(0.02, 0.02, 0.07))
        put(img, spr("neptune", 110, rot=t * 0.3), 800, 600)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        x0, bw = 90, 820; sc_ = bw / 165
        for yv in range(0, 166, 20):
            x = x0 + yv * sc_; d.line([x, 1150, x, 1172], fill=(255, 255, 255, 140), width=3)
            label(d, x, 1200, str(yv), WHT, 28, 0.7)
        k1 = ease(t / 0.7); k2 = ease((t - 0.35) / 0.7)
        label(d, x0, 830, BARS[0][0], CREAM, 40, 1, "lm")
        d.rounded_rectangle([x0, 865, x0 + max(12, 122 * sc_ * k1), 955], 22, fill=CORAL + (255,))
        person(d, x0 + 122 * sc_ * k1 + 40, 955, 90, CREAM, k1)
        if k1 > 0.5: d.text((x0 + 122 * sc_ * k1 - 22, 910), BARS[0][1], font=K.fnt(54), fill=INK, anchor="rm")
        label(d, x0, 1010, BARS[1][0], AQUA, 40, k2, "lm")
        if k2 > 0:
            d.rounded_rectangle([x0, 1045, x0 + max(12, 165 * sc_ * k2), 1135], 22, fill=AQUA + (int(255 * k2),))
            if k2 > 0.5: d.text((x0 + 165 * sc_ * k2 - 22, 1090), BARS[1][1], font=K.fnt(54), fill=INK, anchor="rm")
        a3 = ease((t - 1.1) / 0.35)
        if a3 > 0:
            xa, xb = x0 + 122 * sc_, x0 + 165 * sc_
            d.line([xa, 845, xb, 845], fill=CORAL + (int(255 * a3),), width=5)
            for xx in (xa, xb): d.line([xx, 830, xx, 860], fill=CORAL + (int(255 * a3),), width=5)
            label(d, (xa + xb) / 2, 800, f"−43 {YR}", CORAL, 50, a3)
        return im
    if sc == 3:
        img = space(t, 12, tint=(0.0, 0.01, 0.03))
        cx, cy, R = 540, 860, 330
        tele = MG.stars(W, H, seed=40, t=t, n=1600) * 1.1
        m = TELE_MASK
        img = np.where(m, tele + np.array([0.02, 0.04, 0.08]), img * 0.6)
        nx, ny = cx + 60 - 25 * ease(t / L), cy - 40
        put(img, spr("neptune", 13), nx, ny)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(200, 210, 230, 220), width=12)
        d.line([cx - R, cy, cx + R, cy], fill=(255, 255, 255, 60), width=2); d.line([cx, cy - R, cx, cy + R], fill=(255, 255, 255, 60), width=2)
        a = ease((t - 0.4) / 0.3); s = 44 + 10 * math.sin(t * 6)
        d.ellipse([nx - s, ny - s, nx + s, ny + s], outline=CORAL + (int(255 * a),), width=6)
        k = back(min(1, max(0, (t - 0.15) / 0.5)))
        if k > 0: d.text((cx, 1300), "1846", font=K.fnt(int(150 * (0.8 + 0.2 * k))), fill=CREAM + (int(255 * min(1, k)),), anchor="mm",
                         stroke_width=5, stroke_fill=(0, 0, 0, 200))
        return im
    if sc == 4:
        p = ease(min(1, t / max(L - 0.5, 1.0)))
        an = -math.pi / 2 + 2 * math.pi * p * 0.999
        img, e, n = orbit_view(t, an, -math.pi / 2 + 2 * math.pi * 165 * p, 17, cx=540, cy=860, rn=400, fl=0.62, rn_pl=48,
                               trail=(-math.pi / 2, an))
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        sx, sy = 540, 860 - 400 * 0.62
        d.line([sx, sy - 40, sx, sy - 90], fill=CREAM + (220,), width=5); d.polygon([(sx, sy - 90), (sx + 44, sy - 78), (sx, sy - 66)], fill=CORAL + (255,))
        yr = int(round(1846 + 165 * p))
        label(d, 540, 1270, str(yr), CORAL if p > 0.995 else CREAM, 130, 1, w="ExtraBold")
        return im
    if sc == 5:
        img = space(t, 21)
        put(img, spr("neptune", 150, rot=t * 0.3, light=(-0.8, 0.3, 0.5)), 540, 700)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        x0, x1, y = 100, 900, 1110; f = lambda yv: x0 + (x1 - x0) * (yv - 1846) / (2176 - 1846)
        d.line([x0, y, x1, y], fill=(255, 255, 255, 90), width=10)
        k = ease(t / 0.8)
        d.line([x0, y, f(1846 + (2026 - 1846) * k), y], fill=AQUA + (255,), width=10)
        for yv, col in ((1846, CREAM), (2011, CREAM), (2176, CORAL)):
            a = ease((t - (0 if yv < 2100 else 0.5)) / 0.3)
            d.ellipse([f(yv) - 18, y - 18, f(yv) + 18, y + 18], fill=col + (int(255 * a),))
            label(d, f(yv), y + 60, str(yv), col, 40, a)
        a = ease((t - 0.8) / 0.3); xu = f(2026)
        if a > 0:
            d.polygon([(xu, y - 24), (xu - 18, y - 56), (xu + 18, y - 56)], fill=AQUA + (int(255 * a),))
            person(d, xu, y - 64, 70, AQUA, a)
            label(d, xu, y - 170, YOU, AQUA, 34, a)
        return im

# ---------------------------------------------------------------- layout: calendar-sheet headline (top-left)
def head(im, l1, l2, t, instant=False, sc=0):
    d = ImageDraw.Draw(im, "RGBA"); a = 1.0 if instant else ease(t / 0.2)
    x0, y0 = 70, 150
    f1 = K.fit(d, l1, 44, 780, "Bold"); f2 = K.fit(d, l2, 104, 800)
    w = max(d.textlength(l1, font=f1), d.textlength(l2, font=f2)) + 80
    dy = 0 if instant else (1 - ease(t / 0.25)) * -40
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([x0 + 8, y0 + 14 + dy, x0 + w + 8, y0 + 300 + dy], 26, fill=(0, 0, 0, int(110 * a)))
    ld.rounded_rectangle([x0, y0 + dy, x0 + w, y0 + 290 + dy], 26, fill=CREAM + (int(250 * a),))
    ld.rounded_rectangle([x0, y0 + dy, x0 + w, y0 + 58 + dy], 26, fill=CORAL + (int(255 * a),))
    ld.rectangle([x0, y0 + 34 + dy, x0 + w, y0 + 58 + dy], fill=CORAL + (int(255 * a),))
    for rx in (x0 + 70, x0 + w - 70):
        ld.ellipse([rx - 13, y0 - 22 + dy, rx + 13, y0 + 4 + dy], outline=INK + (int(255 * a),), width=7)
        ld.ellipse([rx - 9, y0 + 22 + dy, rx + 9, y0 + 40 + dy], fill=INK + (int(255 * a),))
    im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im, "RGBA")
    d.text((x0 + 40, y0 + 104 + dy), l1, font=f1, fill=(90, 96, 120, int(255 * a)), anchor="lm")
    k = 1.0 if instant else ease((t - 0.08) / 0.25)
    d.text((x0 + 40, y0 + 200 + dy + (1 - k) * 16), l2, font=f2, fill=INK + (int(255 * k),), anchor="lm")
    d.text((x0 + w - 24, y0 + 30 + dy), f"{sc + 1}/{NS}", font=K.fnt(30, "Bold"), fill=CREAM + (int(255 * a),), anchor="rm")
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.35)
    im = head(im, *TXT[sc], t, instant=(sc == 0), sc=sc)
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 1300, col=CORAL, rot=-7)
    return K.chip(im, CHIP[sc], t, y=1372) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "NeptuneYear_EN" if LANG == "en" else "NeptuneYear_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "trap"), seed=341, lang=LANG))
