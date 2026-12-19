"""Short «Думаешь, Солнце неподвижно стоит в центре? Миф» (RU/EN). myth_kit voice/mix.
Facts (checked 19 Dec 2026):
- NASA Space Place «What Is a Barycenter?»: Jupiter "has 318 times more mass" than Earth; the Sun–Jupiter barycenter
  "is actually just outside the sun's surface!"; "Detecting a star's wobble is one way to find out if there are planets".
- Wikipedia «Doppler spectroscopy»: "Jupiter causes the Sun to change velocity by about 12.4 m/s over a period of
  12 years" (Earth: "only 0.1 m/s over a period of 1 year"). 12.4 m/s = 44.6 km/h = 27.7 mph.
- Computed: a_J*m_J/(M_sun+m_J) = 778.5e6 km / 1048.6 ≈ 742 000 km = 1.07 R_sun (drawn to that ratio).
Graphics: procedural granulated Sun with limb darkening + corona, planet_sprites Jupiter/Earth, perspective orbits,
Sun circling the barycentre crosshair, speedometer + city car, wobbling star with shifting spectral lines, bars.
NEW layout: LEFT «highlighter» headline (magenta kicker + black words on a solar-yellow marker stripe), barycentre
crosshair as recurring motif, scene-progress dots under the headline. Palette: deep ink-blue / solar yellow / magenta.
usage: python3 sun_wobble.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG
import planet_sprites as PS

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
SUN, MAG, WHT, INK, CYAN = (255, 214, 60), (255, 64, 150), (246, 246, 250), (14, 12, 24), (110, 220, 255)

if LANG == "ru":
    LINES = [["Думаешь, Солнце неподвижно стоит в центре?", "Это миф!"],
             "Юпитер в триста восемнадцать раз тяжелее Земли и тянет Солнце к себе.",
             "Солнце и Юпитер кружат вокруг общей точки, и она лежит за поверхностью Солнца.",
             "Круг длится около двенадцати лет, а скорость Солнца — около сорока пяти километров в час.",
             "Именно по такому покачиванию астрономы находят планеты у других звёзд.",
             "А Земля раскачивает Солнце больше чем в сто раз слабее.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("ДУМАЕШЬ, СОЛНЦЕ", "СТОИТ НА МЕСТЕ?"), ("ЮПИТЕР ТЯЖЕЛЕЕ ЗЕМЛИ", "В 318 РАЗ"),
           ("ОБЩИЙ ЦЕНТР МАСС", "ВНЕ СОЛНЦА"), ("СКОРОСТЬ СОЛНЦА", "≈ 45 КМ/Ч"),
           ("ТАК НАХОДЯТ", "ЧУЖИЕ ПЛАНЕТЫ"), ("А ЗЕМЛЯ?", "В 100+ РАЗ СЛАБЕЕ")]
    CHIP = ["", "и тянет Солнце к себе", "центр масс Солнца и Юпитера", "один круг — около 12 лет",
            "звезда «качается» — значит, у неё есть планета", "а вокруг чего кружит всё это? пиши ↓"]
    STAMP_W, CM, TOJ, PULL = "МИФ", "центр масс", "к Юпитеру", "тянет"
    SPEED_U, SPEED_V, CITY = "км/ч", 45, "как машина в городе"
    BLUE, RED = "← к нам: синее", "от нас: краснее →"
    BARS = [("Юпитер", "12,4 м/с"), ("Земля", "0,1 м/с")]
else:
    LINES = [["Think the Sun just sits still in the middle?", "That's a myth!"],
             "Jupiter is three hundred eighteen times heavier than Earth, and it tugs on the Sun.",
             "The two circle a shared point that lies just outside the Sun.",
             "One loop takes about twelve years, at roughly twenty-eight miles per hour.",
             "That's how astronomers find planets around other stars: by this wobble.",
             "And Earth? It moves the Sun over a hundred times less.",
             "Follow for more space facts.",
             "Quick question:"]
    TXT = [("THINK THE SUN", "STANDS STILL?"), ("JUPITER IS HEAVIER", "318× EARTH"),
           ("THE SHARED CENTRE IS", "OUTSIDE THE SUN"), ("THE SUN'S SPEED", "≈ 28 MPH"),
           ("THAT'S HOW WE FIND", "ALIEN PLANETS"), ("AND EARTH?", "100× WEAKER")]
    CHIP = ["", "and it tugs on the Sun", "centre of mass of the Sun + Jupiter", "one loop ≈ 12 years",
            "a wobbling star means a planet", "so what does all of this circle? ↓"]
    STAMP_W, CM, TOJ, PULL = "MYTH", "centre of mass", "to Jupiter", "pull"
    SPEED_U, SPEED_V, CITY = "mph", 28, "like a car in town"
    BLUE, RED = "← towards us: bluer", "away: redder →"
    BARS = [("Jupiter", "12.4 m/s"), ("Earth", "0.1 m/s")]
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

# ---------------------------------------------------------------- helpers
YY = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
def space(t, seed=3, tint=(0.02, 0.02, 0.06)):
    img = MG.stars(W, H, seed=seed, t=t, n=900) * 0.7
    img += np.array(tint) * (1 - YY) + np.array([0.04, 0.01, 0.05]) * YY ** 2
    return img

_rng = np.random.default_rng(5)
def _noise(n, s):
    g = _rng.random((n, n)).astype(np.float32); return cv2.resize(g, (s, s), interpolation=cv2.INTER_CUBIC)
GRAN = _noise(64, 1024) * 0.55 + _noise(160, 1024) * 0.3 + _noise(18, 1024) * 0.15
GRAN = (GRAN - GRAN.min()) / (GRAN.max() - GRAN.min())
def sun(img, cx, cy, R, t, corona=1.0):
    """granulated Sun: limb darkening, slowly flowing granulation, corona glow (additive)."""
    S = int(R * 4.4); x0, y0 = int(cx - S / 2), int(cy - S / 2)
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32); u, v = (xs - S / 2) / R, (ys - S / 2) / R
    r = np.sqrt(u * u + v * v); mu = np.sqrt(np.clip(1 - r * r, 0, 1))
    gx = ((u * 0.5 + 0.5 + t * 0.01) * 1023) % 1023; gy = ((v * 0.5 + 0.5) * 1023) % 1023
    g = cv2.remap(GRAN, gx.astype(np.float32), gy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    ld = 0.35 + 0.65 * mu ** 0.6
    disc = np.array([1.35, 1.02, 0.55]) * (ld * (0.86 + 0.22 * g))[..., None]
    disc += np.array([0.5, 0.15, 0.0]) * ((1 - mu) ** 3)[..., None]
    a = np.clip((1 - r) * R / 1.5, 0, 1)[..., None]
    halo = (np.exp(-np.clip(r - 1, 0, None) / 0.18) * 0.55 + np.exp(-np.clip(r - 1, 0, None) / 0.45) * 0.22) * (r >= 0.98)
    halo *= np.clip((2.15 - r) / 0.5, 0, 1) ** 2
    ang = np.arctan2(v, u); halo *= 0.8 + 0.2 * np.cos(ang * 7 + t * 0.6) ** 2
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if X1 <= X0 or Y1 <= Y0: return
    sl = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
    reg = img[Y0:Y1, X0:X1]
    reg[:] = reg * (1 - a[sl]) + disc[sl] * a[sl] + (halo[sl][..., None] * np.array([1.0, 0.62, 0.22]) * corona)

def put(img, spr, cx, cy):
    s, (c, _) = spr; a = np.asarray(s).astype(np.float32) / 255; S = a.shape[0]
    x0, y0 = int(cx - c), int(cy - c); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if X1 <= X0 or Y1 <= Y0: return
    p = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - p[..., 3:]) + p[..., :3] * p[..., 3:]
_SPR = {}
def spr(kind, R, rot=0.0, light=(-0.85, 0.2, 0.5)):
    k = (kind, int(R), round(rot, 2), light)
    if k not in _SPR:
        if len(_SPR) > 60: _SPR.clear()
        _SPR[k] = PS.sprite(kind, R, light=light, rot=rot)
    return _SPR[k]

def to_im(img): return Image.fromarray(MG.post(img, bloom=0.45, grain=2.0)).convert("RGBA")
def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, "Bold"), fill=col + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))
def cross(d, x, y, s=34, a=1.0, t=0.0):
    p = 1 + 0.12 * math.sin(t * 7)
    d.ellipse([x - s * 1.25 * p, y - s * 1.25 * p, x + s * 1.25 * p, y + s * 1.25 * p], outline=MAG + (int(200 * a),), width=4)
    d.line([x - s, y - s, x + s, y + s], fill=MAG + (int(255 * a),), width=9); d.line([x - s, y + s, x + s, y - s], fill=MAG + (int(255 * a),), width=9)
def dashed_ellipse(d, cx, cy, rx, ry, col, a=1.0, n=90, w=3, phase=0.0):
    for i in range(0, n, 2):
        t0, t1 = 2 * math.pi * (i + phase) / n, 2 * math.pi * (i + 1 + phase) / n
        d.line([cx + rx * math.cos(t0), cy + ry * math.sin(t0), cx + rx * math.cos(t1), cy + ry * math.sin(t1)], fill=col + (int(255 * a),), width=w)
def arrow(d, x0, y0, x1, y1, col, a=1.0, w=10, hs=34):
    d.line([x0, y0, x1, y1], fill=col + (int(255 * a),), width=w)
    an = math.atan2(y1 - y0, x1 - x0)
    d.polygon([(x1 + hs * 0.4 * math.cos(an), y1 + hs * 0.4 * math.sin(an)), (x1 - hs * math.cos(an - 0.5), y1 - hs * math.sin(an - 0.5)),
               (x1 - hs * math.cos(an + 0.5), y1 - hs * math.sin(an + 0.5))], fill=col + (int(255 * a),))

# ---------------------------------------------------------------- scenes
ORB = [(150, 3.2, "mercury", 9), (215, 2.3, "venus", 14), (285, 1.8, "earth", 15), (360, 1.4, "mars", 11), (470, 0.55, "jupiter", 36)]
def art(sc, t, L):
    if sc == 0:
        img = space(t, 3)
        cx, cy, fl = 540, 930, 0.40
        zoom = 1.0 + 0.06 * t / max(L, 1)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for r, *_ in ORB: d.ellipse([cx - r * zoom, cy - r * fl * zoom, cx + r * zoom, cy + r * fl * zoom], outline=(150, 170, 255, 70), width=3)
        a = np.asarray(lay).astype(np.float32) / 255; img = img * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]
        back_, front = [], []
        for r, w, k, R in ORB:
            th = 1.3 + w * t; x, y = cx + r * zoom * math.cos(th), cy + r * fl * zoom * math.sin(th)
            (front if math.sin(th) > 0 else back_).append((k, R, x, y, th))
        for k, R, x, y, th in back_: put(img, spr(k, R * zoom, light=(-math.cos(th), 0.1, 0.5)), x, y)
        sun(img, cx, cy, 105 * zoom, t)
        for k, R, x, y, th in front: put(img, spr(k, R * zoom, light=(-math.cos(th), 0.3, 0.5)), x, y)
        return to_im(img)
    if sc == 1:
        img = space(t, 6)
        sun(img, -170, 980, 420, t, 1.2)
        jx = 640 - 40 * ease(t / L); jr = 240 * (0.9 + 0.1 * back(min(1, t / 0.6)))
        put(img, spr("jupiter", jr, rot=t * 0.35, light=(-0.9, 0.15, 0.4)), jx, 900)
        put(img, spr("earth", 18, light=(-0.9, 0.2, 0.4)), 905, 1150)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        label(d, 905, 1205, "Земля" if LANG == "ru" else "Earth", CYAN, 34)
        a = ease((t - 0.9) / 0.4)
        for i in range(3):
            ph = (t * 1.2 + i / 3) % 1.0
            x1 = jx - jr - 40 - 170 * ph
            arrow(d, x1 + 90, 900 + (i - 1) * 150 * 0.6, x1, 900 + (i - 1) * 150 * 0.6 * 1.1, SUN, a * (1 - ph) * 0.9, 8, 28)
        label(d, jx - jr - 150, 720, PULL, SUN, 48, a)
        return im
    if sc == 2:
        img = space(t, 9)
        bx, by, R = 540, 880, 215
        th = 2.6 + t * 1.6; off = 1.07 * R
        sx, sy = bx + off * math.cos(th), by + off * math.sin(th)
        sun(img, sx, sy, R, t)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        dashed_ellipse(d, bx, by, off, off, (255, 255, 255), 0.45, 70, 3, t * 3)
        ax, ay = bx - math.cos(th) * 250, by - math.sin(th) * 250
        a = ease((t - 0.5) / 0.4)
        arrow(d, bx - math.cos(th) * 70, by - math.sin(th) * 70, ax, ay, (214, 170, 120), a, 7, 30)
        label(d, ax - math.cos(th) * 60, ay - math.sin(th) * 50, TOJ, (230, 190, 140), 36, a)
        cross(d, bx, by, 26, 1.0, t)
        label(d, bx, by + 70, CM, MAG, 38, ease((t - 0.2) / 0.3))
        return im
    if sc == 3:
        img = space(t, 12, tint=(0.03, 0.02, 0.07))
        cx, cy, r = 540, 860, 270
        sun(img, cx + 18 * math.cos(t * 2.4), 860 + 18 * math.sin(t * 2.4), 60, t, 0.6)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        d.arc([cx - r, cy - r, cx + r, cy + r], 150, 390, fill=(255, 255, 255, 70), width=26)
        k = ease(t / 0.75); val = SPEED_V * k; vmax = 60 if LANG == "ru" else 40
        d.arc([cx - r, cy - r, cx + r, cy + r], 150, 150 + 240 * val / vmax, fill=SUN + (255,), width=26)
        for i in range(0, vmax + 1, 10 if LANG == "ru" else 5):
            an = math.radians(150 + 240 * i / vmax)
            d.line([cx + (r - 40) * math.cos(an), cy + (r - 40) * math.sin(an), cx + (r - 64) * math.cos(an), cy + (r - 64) * math.sin(an)], fill=(255, 255, 255, 170), width=4)
            label(d, cx + (r - 100) * math.cos(an), cy + (r - 100) * math.sin(an), str(i), WHT, 30, 0.85)
        an = math.radians(150 + 240 * val / vmax)
        d.line([cx, cy, cx + (r - 30) * math.cos(an), cy + (r - 30) * math.sin(an)], fill=MAG + (255,), width=10)
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=MAG + (255,))
        label(d, cx, cy + 150, f"{int(round(val))} {SPEED_U}", SUN, 84)
        # road with a little city car
        ry = 1240; d.rectangle([60, ry, 1020, ry + 70], fill=(30, 30, 44, 255))
        for i in range(8):
            x = (i * 150 - t * 260) % 1100 - 60; d.rectangle([x, ry + 31, x + 70, ry + 39], fill=(255, 255, 255, 150))
        ca = ease((t - 0.8) / 0.4); carx = 140 + 520 * ease((t - 0.8) / max(L - 0.8, 0.5))
        if ca > 0:
            d.rounded_rectangle([carx, ry - 64, carx + 190, ry + 6], 18, fill=(70, 200, 255, int(255 * ca)))
            d.rounded_rectangle([carx + 38, ry - 104, carx + 142, ry - 56], 16, fill=(70, 200, 255, int(255 * ca)))
            d.rectangle([carx + 52, ry - 96, carx + 128, ry - 64], fill=(20, 30, 50, int(255 * ca)))
            for wx in (carx + 42, carx + 148): d.ellipse([wx - 24, ry - 18, wx + 24, ry + 30], fill=(15, 15, 20, int(255 * ca)))
            label(d, 540, ry - 150, CITY, CYAN, 42, ca)
        return im
    if sc == 4:
        img = space(t, 14)
        ph = t * 2.2; sx = 540 + 60 * math.sin(ph); sy = 800
        px, py = 540 - 330 * math.sin(ph), 800 + 80 * math.cos(ph)
        if math.cos(ph) < 0: put(img, spr("jupiter", 26, light=(math.sin(ph), 0.2, 0.5)), px, py)
        sun(img, sx, sy, 110, t, 1.0)
        if math.cos(ph) >= 0: put(img, spr("jupiter", 26, light=(math.sin(ph), 0.2, 0.5)), px, py)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        arrow(d, 540 - 150, 990, 540 + 150, 990, WHT, 0.5, 5, 22); arrow(d, 540 + 150, 990, 540 - 150, 990, WHT, 0.5, 5, 22)
        # spectrum with shifting absorption lines
        x0, x1, y0, y1 = 110, 930, 1080, 1210
        for i in range(x1 - x0):
            k = i / (x1 - x0); hue = int(270 * (1 - k)) // 2
            c = cv2.cvtColor(np.uint8([[[hue, 230, 255]]]), cv2.COLOR_HSV2RGB)[0, 0]
            d.line([x0 + i, y0, x0 + i, y1], fill=tuple(int(v) for v in c) + (255,))
        sh = 26 * math.cos(ph)
        for lx in (0.17, 0.33, 0.52, 0.61, 0.83):
            x = x0 + (x1 - x0) * lx + sh; d.rectangle([x - 5, y0, x + 5, y1], fill=(0, 0, 0, 235))
        d.rectangle([x0, y0, x1, y1], outline=(255, 255, 255, 150), width=3)
        label(d, x0, y1 + 46, BLUE, CYAN, 32, 1, "lm"); label(d, x1, y1 + 46, RED, (255, 120, 110), 32, 1, "rm")
        return im
    if sc == 5:
        img = space(t, 17)
        put(img, spr("jupiter", 110, rot=t * 0.3), 190, 700)
        put(img, spr("earth", 48), 190, 1060)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        k = ease(t / 0.7); x0, bw = 330, 600
        label(d, x0, 610, BARS[0][0], WHT, 40, 1, "lm")
        d.rounded_rectangle([x0, 650, x0 + max(10, bw * k), 750], 20, fill=SUN + (255,))
        if k > 0.35: d.text((x0 + bw * k - 24, 700), BARS[0][1], font=K.fnt(50), fill=INK, anchor="rm")
        k2 = ease((t - 0.5) / 0.5)
        label(d, x0, 970, BARS[1][0], WHT, 40, 1, "lm")
        d.rounded_rectangle([x0, 1010, x0 + max(6, bw / 124 * k2), 1110], 3, fill=CYAN + (255,))
        label(d, x0 + 40, 1060, BARS[1][1], CYAN, 50, k2, "lm")
        a3 = ease((t - 1.1) / 0.4)
        label(d, x0 + 330, 1060, "×124", MAG, 64, a3)
        return im

# ---------------------------------------------------------------- layout: highlighter headline (left)
def head(im, l1, l2, t, instant=False, sc=0):
    d = ImageDraw.Draw(im, "RGBA"); a = 1.0 if instant else ease(t / 0.18)
    x0 = 76
    f1 = K.fit(d, l1, 48, W - 220, "Bold")
    d.text((x0, 190), l1, font=f1, fill=MAG + (int(255 * a),), anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0, int(160 * a)))
    f2 = K.fit(d, l2, 104, W - 250)
    w2 = d.textlength(l2, font=f2)
    k = 1.0 if instant else ease((t - 0.06) / 0.3)
    if k > 0:
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.polygon([(x0 - 22, 248), (x0 - 22 + (w2 + 56) * k, 240), (x0 - 16 + (w2 + 56) * k, 362), (x0 - 16, 368)], fill=SUN + (245,))
        im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im, "RGBA")
        txt = Image.new("RGBA", im.size, (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
        td.text((x0, 304), l2, font=f2, fill=INK + (255,), anchor="lm")
        m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rectangle([0, 0, x0 - 16 + (w2 + 56) * k, H], fill=255)
        txt.putalpha(Image.fromarray(np.minimum(np.asarray(txt.split()[3]), np.asarray(m))))
        im = Image.alpha_composite(im, txt); d = ImageDraw.Draw(im, "RGBA")
    for i in range(NS):   # progress dots
        c = SUN if i == sc else (255, 255, 255)
        d.ellipse([x0 + i * 34, 400, x0 + i * 34 + 16, 416], fill=c + (int((255 if i <= sc else 70) * a),))
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.35)
    im = head(im, *TXT[sc], t, instant=(sc == 0), sc=sc)
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 560, 1240, col=MAG, rot=-8)
    return K.chip(im, CHIP[sc], t, y=1372) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "SunWobble_EN" if LANG == "en" else "SunWobble_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "piano"), seed=327, lang=LANG))
