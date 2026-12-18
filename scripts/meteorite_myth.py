"""Short «Думаешь, упавший метеорит раскалённый? Миф» (RU/EN). myth_kit voice/mix.
Facts (checked 18 Dec 2026):
- WUSTL Meteorite site (R. Korotev) «Hot rock»: "Meteorites land cold, or maybe a bit warm, but they do not land hot";
  the glowing period "is only a few seconds"; "it stops glowing about 7 miles above the Earth's surface" (~11 km),
  then "the minute or so of subsequent dark fall"; "most of the hot material immediately ablates away ... rocks are not
  good conductors of heat"; "Frost has been reported on the exterior of some recently fallen meteorites (Colby ...,
  on a hot summer day)".
- WUSTL «Meteorite fusion crust»: "fusion crusts are seldom more than 1 or 2 mm thick".
- Alaska Science Forum «Cold Meteorites»: fresh finds "usually no more than lukewarm".
Graphics: procedural 2.5D rock sprite (lumpy outline, fbm bumps, regmaglypt dimples, lambert + rim light, ember glow,
frost), fireball with additive blurred trail, altitude ruler, ablation droplets + bow glow, dark flight, cut face with
chondrules and 1-mm crust, summer meadow with frost. NEW layout: centred headline framed by corner brackets + a
persistent COLD↔RED-HOT meter whose needle travels through the story. Palette: graphite/violet night, ember, frost.
usage: python3 meteorite_myth.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
EMBER, FROST, WHT, GOLD = (255, 112, 40), (150, 226, 255), (246, 246, 250), (255, 200, 90)

if LANG == "ru":
    LINES = [["Думаешь, упавший метеорит раскалённый?", "Это миф!"],
             "Светится он всего несколько секунд — высоко в небе.",
             "Расплавленный слой тут же сдувает встречным воздухом.",
             "На высоте около одиннадцати километров он гаснет и примерно минуту падает в темноте.",
             "А камень плохо проводит тепло, поэтому внутри он остаётся ледяным.",
             "На свежих метеоритах находили даже иней — летом!",
             "Подпишись — завтра новый миф о небе.",
             "Итак, вопрос:"]
    TXT = [("УПАВШИЙ МЕТЕОРИТ —", "РАСКАЛЁН?"), ("СВЕТИТСЯ ВСЕГО", "НЕСКОЛЬКО СЕКУНД"),
           ("РАСПЛАВ СРАЗУ", "СДУВАЕТ ВОЗДУХОМ"), ("НА ВЫСОТЕ ~11 КМ", "ОН ГАСНЕТ"),
           ("КАМЕНЬ ПЛОХО ПРОВОДИТ ТЕПЛО", "ВНУТРИ — ХОЛОД"), ("НА СВЕЖИХ МЕТЕОРИТАХ", "ИНЕЙ ЛЕТОМ!")]
    CHIP = ["", "сияние — лишь несколько секунд", "корка всего 1–2 мм", "дальше — «тёмный полёт» ≈ 1 мин",
            "в руке — максимум тёплый", "взял бы его в руки? пиши ↓"]
    STAMP_W, COLD, HOT = "МИФ", "ХОЛОДНЫЙ", "РАСКАЛЁННЫЙ"
    ALT = [(100, "100 км"), (50, "50 км"), (11, "11 км"), (0, "0")]; KM = "км"
    CRUST, INSIDE, MIN1 = "корка 1–2 мм", "внутри — холод", "≈ 1 мин"
else:
    LINES = [["Think a fallen meteorite is red-hot?", "That's a myth!"],
             "It glows for just a few seconds, high up in the sky.",
             "The melted skin is blasted away by the air.",
             "About seven miles up, the glow dies, and it falls in the dark for about a minute.",
             "And rock barely conducts heat, so the inside stays icy cold.",
             "Fresh meteorites have even been found with frost on them, in summer!",
             "Follow for more sky myths.",
             "Quick question:"]
    TXT = [("A FALLEN METEORITE IS", "RED-HOT?"), ("IT GLOWS FOR", "A FEW SECONDS"),
           ("THE MELT IS", "BLOWN AWAY"), ("ABOUT 7 MILES UP", "THE GLOW DIES"),
           ("ROCK BARELY CONDUCTS HEAT", "INSIDE: COLD"), ("FRESH METEORITES HAD", "FROST IN SUMMER!")]
    CHIP = ["", "the glow lasts only seconds", "the crust is just 1–2 mm thick", "then ~1 minute of «dark flight»",
            "in your hand: barely warm", "would you pick it up? ↓"]
    STAMP_W, COLD, HOT = "MYTH", "COLD", "RED-HOT"
    ALT = [(100, "60 mi"), (50, "30 mi"), (11, "7 mi"), (0, "0")]; KM = "mi"
    CRUST, INSIDE, MIN1 = "crust 1–2 mm", "inside: cold", "≈ 1 min"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

# ---------------------------------------------------------------- rock sprite
_r = np.random.default_rng(7)
def _noise(n, s):
    g = _r.random((n, n)).astype(np.float32); return cv2.resize(g, (s, s), interpolation=cv2.INTER_CUBIC)
N1 = _noise(10, 512) * 0.6 + _noise(28, 512) * 0.3 + _noise(90, 512) * 0.1
N1 = (N1 - N1.min()) / (N1.max() - N1.min())
DIMP = np.zeros((512, 512), np.float32)
for _ in range(38):
    x, y, rr = _r.uniform(40, 472), _r.uniform(40, 472), _r.uniform(14, 40)
    yy, xx = np.ogrid[:512, :512]; DIMP -= np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * rr * rr)) * 0.7
NF = cv2.GaussianBlur(_noise(60, 512) * 0.7 + _noise(16, 512) * 0.3, (0, 0), 2.0)
CHON = np.zeros((512, 512), np.float32)
for _ in range(160):
    x, y, rr = _r.uniform(0, 512), _r.uniform(0, 512), _r.uniform(3, 11)
    cv2.circle(CHON, (int(x), int(y)), int(rr), float(_r.uniform(0.4, 1.0)), -1)
CHON = cv2.GaussianBlur(CHON, (0, 0), 1.0)

def rock(R, rot, glow=0.0, frost=0.0, cut=False, cold=0.0, light=(-0.55, -0.62, 0.56), rim=(0.45, 0.55, 0.75)):
    S = int(R * 2.7) | 1; c = S / 2
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32); u, v = (xs - c) / R, (ys - c) / R
    cs, sn = math.cos(rot), math.sin(rot); ur, vr = u * cs + v * sn, -u * sn + v * cs
    th = np.arctan2(vr, ur); r = np.hypot(ur, vr)
    rr = 1 + 0.12 * np.sin(3 * th + 0.7) + 0.07 * np.sin(5 * th + 2.1) + 0.04 * np.sin(8 * th + 0.3)
    d = r / rr
    mx, my = np.clip((ur + 1.3) / 2.6 * 511, 0, 511), np.clip((vr + 1.3) / 2.6 * 511, 0, 511)
    n = cv2.remap(N1, mx, my, cv2.INTER_LINEAR); dm = cv2.remap(DIMP, mx, my, cv2.INTER_LINEAR)
    a = np.clip((1 - d) * R / 2.0, 0, 1)
    if cut:
        ch = cv2.remap(CHON, mx, my, cv2.INTER_LINEAR)
        inner = np.array([0.50, 0.50, 0.47]) * (0.75 + 0.45 * n[..., None]) + ch[..., None] * np.array([0.22, 0.20, 0.16])
        inner = inner * (1 - cold) + cold * (inner * np.array([0.65, 0.85, 1.15]) + np.array([0.02, 0.06, 0.12]))
        crust = np.clip((d - (1 - 14 / R)) * R / 3, 0, 1)[..., None]
        rgb = inner * (1 - crust) + np.array([0.06, 0.05, 0.05]) * crust
        return rgb.astype(np.float32), a.astype(np.float32)
    z = np.sqrt(np.clip(1 - d * d, 0, 1))
    h = z * R * 0.9 + (n - 0.5) * R * 0.16 + dm * R * 0.06
    gy, gx = np.gradient(h)
    nr = np.stack([-gx, -gy, np.ones_like(h)], -1); nr /= np.linalg.norm(nr, axis=-1, keepdims=True)
    L = np.array(light, np.float32); L /= np.linalg.norm(L)
    lam = np.clip(nr @ L, 0, 1)
    rimv = np.clip(nr @ (-L * np.array([1, 1, -0.2])), 0, 1) ** 3
    base = np.array([0.16, 0.13, 0.11]) * (0.6 + 0.8 * n[..., None])
    rgb = base * (0.25 + 2.3 * lam[..., None]) + np.array(rim) * rimv[..., None] * 0.35
    rgb += np.clip(lam - 0.85, 0, 1)[..., None] * 1.2 * np.array([0.9, 0.85, 0.8])          # glossy crust highlight
    if glow > 0:
        e = glow * (0.45 + 0.9 * n) * (0.55 + 0.45 * np.clip(d, 0, 1))
        rgb += e[..., None] * np.array([1.0, 0.42, 0.10]) * 1.6 + (e ** 2)[..., None] * np.array([1.0, 0.85, 0.5])
    if frost > 0:
        f = cv2.remap(NF, mx, my, cv2.INTER_LINEAR)
        m = np.clip((f - (1 - frost * 0.95)) * 3, 0, 1) * 0.9 * np.clip(0.4 + nr[..., 1] * -0.4 + nr[..., 2] * 0.6, 0, 1)
        rgb = rgb * (1 - m[..., None]) + m[..., None] * np.array([0.86, 0.93, 1.0]) * (0.7 + 0.5 * lam[..., None])
    return rgb.astype(np.float32), a.astype(np.float32)

def paste(img, rgb, a, cx, cy):
    S = rgb.shape[0]; x0, y0 = int(cx - S / 2), int(cy - S / 2)
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if X1 <= X0 or Y1 <= Y0: return
    sr, sa = rgb[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0], a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
    img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - sa) + sr * sa

def add_glow(img, pts, widths, col, sig=(16, 4), k=(1.0, 1.4)):
    buf = np.zeros((H // 2, W // 2, 3), np.float32)
    for (p, q), w, c in zip(zip(pts[:-1], pts[1:]), widths, col):
        cv2.line(buf, (int(p[0] / 2), int(p[1] / 2)), (int(q[0] / 2), int(q[1] / 2)), c, max(1, int(w / 2)), cv2.LINE_AA)
    g = cv2.GaussianBlur(buf, (0, 0), sig[0] / 2) * k[0] + cv2.GaussianBlur(buf, (0, 0), sig[1] / 2) * k[1]
    img += cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)

def fireball(img, hx, hy, dx, dy, length, R, glow=1.0, t=0.0):
    n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
    pts = [(hx - dx * length * i / 24 + math.sin(i * 1.7 + t * 9) * i * 0.4, hy - dy * length * i / 24) for i in range(25)]
    widths = [R * 2.4 * (1 - i / 25) ** 1.4 + 2 for i in range(24)]
    cols = [tuple(glow * np.array([1.0, 0.55 + 0.3 * (1 - i / 24), 0.25]) * (1 - i / 24) ** 1.2) for i in range(24)]
    add_glow(img, pts, widths, cols)
    MG_glow = np.zeros((H // 4, W // 4, 3), np.float32)
    cv2.circle(MG_glow, (int(hx / 4), int(hy / 4)), int(R * 1.2 / 4) + 1, (glow * 1.0, glow * 0.75, glow * 0.45), -1)
    img += cv2.resize(cv2.GaussianBlur(MG_glow, (0, 0), R / 3), (W, H)) * 1.6
    rgb, a = rock(R, t * 2.0, glow=glow); paste(img, rgb, a, hx, hy)

# ---------------------------------------------------------------- backgrounds
YY = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
def night(t, seed=3, warm=0.0):
    img = MG.stars(W, H, seed=seed, t=t, n=900) * 0.8
    img += np.array([0.05, 0.03, 0.10]) * (1 - YY) + np.array([0.02, 0.06, 0.09]) * YY ** 2 + np.array([0.18, 0.06, 0.02]) * warm * YY ** 3
    return img
HX = np.arange(W)
HILL = (1180 + 40 * np.sin(HX / 160 + 0.8) + 18 * np.sin(HX / 47) + 8 * np.sin(HX / 13)).astype(np.int32)
def hills(img, col=(0.012, 0.010, 0.02)):
    poly = np.array([[x, HILL[x]] for x in range(0, W, 6)] + [[W, H], [0, H]], np.int32)
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [poly], 1); img[m > 0] = col
def to_im(img): return Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.1) * 255).astype(np.uint8)).convert("RGBA")

def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm"):
    d.text((x, y), txt, font=K.fnt(size, "Bold"), fill=col + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))

RUL_X, RUL_TOP, RUL_BOT = 120, 470, 1180
def alt_y(alt): return RUL_BOT - (RUL_BOT - RUL_TOP) * alt / 100
def ruler(im, a=1.0, hl=None):
    d = ImageDraw.Draw(im, "RGBA")
    d.line([RUL_X, RUL_TOP, RUL_X, RUL_BOT], fill=(255, 255, 255, int(150 * a)), width=4)
    for alt in range(0, 101, 10): d.line([RUL_X - 12, alt_y(alt), RUL_X + 12, alt_y(alt)], fill=(255, 255, 255, int(120 * a)), width=3)
    for alt, s in ALT:
        c = EMBER if hl == alt else WHT
        label(d, RUL_X + 28, alt_y(alt), s, c, 40 if hl == alt else 32, a, "lm")
    return im

def stopwatch(im, cx, cy, r, frac, col, txt=None, a=1.0):
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 8, 18, int(210 * a)), outline=col + (int(255 * a),), width=7)
    d.rectangle([cx - 14, cy - r - 26, cx + 14, cy - r - 6], fill=col + (int(255 * a),))
    if frac > 0: d.pieslice([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], -90, -90 + 360 * frac, fill=col + (int(110 * a),))
    an = -math.pi / 2 + 2 * math.pi * frac
    d.line([cx, cy, cx + (r - 22) * math.cos(an), cy + (r - 22) * math.sin(an)], fill=WHT + (int(255 * a),), width=7)
    if txt: label(d, cx, cy + r + 46, txt, col, 44, a)
    return im

# ---------------------------------------------------------------- scenes
def art(sc, t, L):
    if sc == 0:
        img = night(t, warm=0.6); hills(img)
        k = 0.36 + 0.56 * t / max(L, 1)
        hx, hy = 1000 - 760 * k, 220 + 900 * k
        fireball(img, hx, hy, -760, 900, 700, 42, 1.0, t)
        return to_im(img)
    if sc == 1:
        img = night(t, seed=5, warm=0.4)
        k = ease(t / (L * 0.85)); alt = 96 - (96 - 11) * k
        hx, hy = 900 - 340 * k, alt_y(alt)
        g = 1.0 if alt > 13 else max(0.0, (alt - 11) / 2)
        band = np.zeros_like(img); band[int(alt_y(100)):int(alt_y(11))] = np.array([0.10, 0.03, 0.0])
        img += band * 0.6
        fireball(img, hx, hy, -340, alt_y(11) - alt_y(96), 330, 22, max(g, 0.25), t)
        im = ruler(to_im(img), hl=11)
        return stopwatch(im, 760, 1030, 78, min(1, t / (L * 0.85)), EMBER)
    if sc == 2:
        img = night(t, seed=9) * 0.5
        sp = np.zeros((H // 2, W // 2, 3), np.float32); r = np.random.default_rng(4)
        for _ in range(40):
            x, y, l = r.uniform(0, W / 2), r.uniform(0, H / 2), r.uniform(40, 160)
            off = (t * 900 * r.uniform(0.7, 1.3)) % (H / 2 + 400)
            p = (x + off * 0.62 % (W / 2), y + off * 0.75)
            x1, y1 = p[0] % (W / 2), p[1] % (H / 2)
            cv2.line(sp, (int(x1), int(y1)), (int(x1 + l * 0.62), int(y1 + l * 0.75)), (0.25, 0.2, 0.3), 1, cv2.LINE_AA)
        img += cv2.resize(sp, (W, H))
        cx, cy, R = 560, 840, 200
        # bow glow on the leading (lower-left) side
        bg = np.zeros((H // 4, W // 4, 3), np.float32)
        cv2.ellipse(bg, (int((cx - 120) / 4), int((cy + 140) / 4)), (int(R * 1.15 / 4), int(R * 0.9 / 4)), -40, 0, 360, (1.0, 0.5, 0.15), -1)
        img += cv2.resize(cv2.GaussianBlur(bg, (0, 0), 14), (W, H)) * (0.9 + 0.15 * math.sin(t * 20))
        # molten droplets streaming off to the upper-right
        dr = np.zeros((H // 2, W // 2, 3), np.float32); r = np.random.default_rng(11)
        for i in range(120):
            ang = r.uniform(-1.9, 0.3); ph = r.uniform(0, 1.0)
            age = (t * 0.9 + ph) % 1.0
            sx, sy = cx + R * 0.95 * math.cos(ang + 2.2), cy + R * 0.95 * math.sin(ang + 2.2)
            vx, vy = 620 + r.uniform(-120, 120), -760 + r.uniform(-120, 120)
            x, y = sx + vx * age * 0.9, sy + vy * age * 0.9
            c = (1 - age) ** 1.5
            cv2.circle(dr, (int(x / 2), int(y / 2)), max(1, int(r.uniform(2, 6) * (1 - age * 0.6))), (1.0 * c, 0.6 * c, 0.2 * c), -1, cv2.LINE_AA)
        img += cv2.GaussianBlur(dr, (0, 0), 1.2).repeat(2, 0).repeat(2, 1) * 1.4
        img += cv2.resize(cv2.GaussianBlur(dr, (0, 0), 6), (W, H)) * 0.8
        rgb, a = rock(R, 0.4 + t * 0.35, glow=0.55); paste(img, rgb, a, cx, cy)
        return to_im(img)
    if sc == 3:
        img = night(t, seed=12) * 0.9; hills(img)
        k = ease(t / (L * 0.9)); alt = 11 * (1 - k)
        cx, cy = 560, 700 + 120 * k
        g = max(0.0, 0.7 - t / 1.2)
        sl = np.zeros((H // 2, W // 2, 3), np.float32); r = np.random.default_rng(8)
        for _ in range(26):
            x = r.uniform(cx / 2 - 140, cx / 2 + 140); y = (r.uniform(0, H / 2) - t * 700) % (H / 2); l = r.uniform(30, 90)
            cv2.line(sl, (int(x), int(y)), (int(x), int(y + l)), (0.18, 0.2, 0.28), 1, cv2.LINE_AA)
        img += cv2.resize(sl, (W, H))
        rgb, a = rock(110, 0.3 + t * 0.9, glow=g); paste(img, rgb, a, cx, cy)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        ruler(im, hl=11)
        my = alt_y(alt); d.polygon([(RUL_X - 16, my), (RUL_X - 44, my - 16), (RUL_X - 44, my + 16)], fill=FROST + (255,))
        label(d, cx + 150, cy, f"{alt:.1f} {KM}".replace(".", ",") if LANG == "ru" else f"{alt * 0.621:.1f} {KM}", FROST, 46, 1, "lm")
        return stopwatch(im, 820, 1040, 70, k, FROST, MIN1)
    if sc == 4:
        img = night(t, seed=14) * 0.6
        cx, cy, R = 540, 830, 290
        cold = ease((t - 0.6) / 1.2)
        bg = np.zeros((H // 4, W // 4, 3), np.float32); cv2.circle(bg, (cx // 4, cy // 4), int(R * 1.1 / 4), (0.1, 0.3, 0.5), -1)
        img += cv2.resize(cv2.GaussianBlur(bg, (0, 0), 20), (W, H)) * cold
        rgb, a = rock(R, 0.2, cut=True, cold=cold); paste(img, rgb, a, cx, cy)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        a1 = ease((t - 0.2) / 0.3)
        # arrow to the crust (upper-left edge)
        ex, ey = cx - R * 0.66, cy - R * 0.70
        d.line([ex, ey, 200, 520], fill=EMBER + (int(255 * a1),), width=6); d.ellipse([ex - 12, ey - 12, ex + 12, ey + 12], outline=EMBER + (int(255 * a1),), width=5)
        label(d, 90, 490, CRUST, EMBER, 46, a1, "lm")
        a2 = ease((t - 0.8) / 0.3)
        label(d, cx, cy, INSIDE, FROST, 66, a2)
        return im
    if sc == 5:
        img = np.empty((H, W, 3), np.float32)
        img[:] = np.array([0.18, 0.42, 0.85]) * (1 - YY) + np.array([0.62, 0.80, 0.95]) * YY
        img += MG.sun_glow(W, H, 190, 560, 70) * 0.5
        gy = 1080
        img[gy:] = np.array([0.12, 0.36, 0.09]) * (0.8 + 0.4 * YY[gy:])
        img = np.ascontiguousarray(img); r = np.random.default_rng(2)
        for _ in range(1100):
            x = r.uniform(0, W); y = r.uniform(gy - 6, H); l = r.uniform(18, 60) * (0.6 + (y - gy) / 700)
            c = np.array([0.18, 0.55, 0.12]) * r.uniform(0.6, 1.3)
            cv2.line(img, (int(x), int(y)), (int(x + r.uniform(-8, 8)), int(y - l)), tuple(float(v) for v in c), 3, cv2.LINE_AA)
        fr = ease((t - 0.3) / 1.4)
        rgb, a = rock(190, 0.9, frost=fr * 0.72, light=(-0.6, -0.7, 0.4), rim=(0.6, 0.6, 0.5))
        sh = np.zeros((H // 4, W // 4), np.float32); cv2.ellipse(sh, (540 // 4, 1120 // 4), (60, 12), 0, 0, 360, 1, -1)
        img *= 1 - 0.5 * cv2.resize(cv2.GaussianBlur(sh, (0, 0), 6), (W, H))[..., None]
        paste(img, rgb, a, 540, 965)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        r = np.random.default_rng(5)
        for i in range(14):
            x, y = 540 + r.uniform(-160, 160), 965 + r.uniform(-150, 110); ph = r.uniform(0, 6)
            s = max(0, math.sin(t * 5 + ph)) * fr * 22
            if s > 2:
                d.line([x - s, y, x + s, y], fill=(255, 255, 255, 230), width=3); d.line([x, y - s, x, y + s], fill=(255, 255, 255, 230), width=3)
        return im

# ---------------------------------------------------------------- layout: bracket headline + COLD↔HOT meter
NEEDLE = [0.95, 0.95, 0.92, 0.40, 0.10, 0.03]
def needle(sc, t, L):
    prev = NEEDLE[sc - 1] if sc else NEEDLE[0]
    if sc == 0: return 0.95
    return prev + (NEEDLE[sc] - prev) * ease(t / min(L * 0.8, 2.5))

def meter(im, v, q=False):
    d = ImageDraw.Draw(im, "RGBA"); x0, x1, y = 150, 930, 1260
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([x0 - 60, y - 70, x1 + 60, y + 66], 30, fill=(6, 6, 14, 170))
    im = Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(6))); d = ImageDraw.Draw(im, "RGBA")
    for i in range(120):
        k = i / 119; c = tuple(int(FROST[j] * (1 - k) + EMBER[j] * k) for j in range(3))
        xa = x0 + (x1 - x0) * k; d.line([xa, y - 10, xa + (x1 - x0) / 119 + 1, y - 10], fill=c + (255,), width=22)
    d.text((x0, y + 36), COLD, font=K.fnt(32, "Bold"), fill=FROST, anchor="lm")
    d.text((x1, y + 36), HOT, font=K.fnt(32, "Bold"), fill=EMBER, anchor="rm")
    nx = x0 + (x1 - x0) * v
    d.polygon([(nx, y + 6), (nx - 20, y - 42), (nx + 20, y - 42)], fill=WHT, outline=(0, 0, 0), width=3)
    if q: d.text((nx, y - 60), "?", font=K.fnt(52), fill=WHT, anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    return im

def head(im, l1, l2, col, t, instant=False):
    a = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([60, 120, W - 60, 400], 24, fill=(4, 4, 10, int(150 * a)))
    im = Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(14))); d = ImageDraw.Draw(im, "RGBA")
    L_, T_, R_, B_, s = 80, 135, W - 80, 390, 54
    for (x, y, dx, dy) in [(L_, T_, 1, 1), (R_, T_, -1, 1), (L_, B_, 1, -1), (R_, B_, -1, -1)]:
        d.line([x, y, x + dx * s, y], fill=col + (int(255 * a),), width=8); d.line([x, y, x, y + dy * s], fill=col + (int(255 * a),), width=8)
    f1 = K.fit(d, l1, 50, W - 260, "Bold"); d.text((W / 2, 200), l1, font=f1, fill=col + (int(255 * a),), anchor="mm")
    sz = 112 if instant else int(112 * (0.9 + 0.1 * back(min(1, max(0, (t - 0.08) / 0.3)))))
    d.text((W / 2, 300), l2, font=K.fit(d, l2, sz, W - 230), fill=WHT + (int(255 * a2),), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a2)))
    return im

COLS = [EMBER, EMBER, EMBER, FROST, FROST, FROST]
def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.3)
    l1, l2 = TXT[sc]
    im = head(im, l1, l2, COLS[sc], t, instant=(sc == 0))
    im = meter(im, needle(sc, t, L), q=(sc == 0 and t < MYTH_T))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 820, col=FROST, rot=-9)
    return K.chip(im, CHIP[sc], t, y=1368) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "Meteorite_EN" if LANG == "en" else "Meteorite_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "pulse"), seed=311, lang=LANG))
