"""Short «Думаешь, Солнце выделяет больше тепла, чем ты — литр в литр? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 29 Dec 2026):
- Wikipedia «Solar core»: "At the center of the Sun, fusion power is estimated by models to be about 276.5 watts/m3"
  (cites LLNL «Layers of the Sun», 2000); the core's peak power density is "similar to an active compost heap" and
  "lower than the power density produced by the metabolism of an adult human"; the Sun is hot because of its enormous
  volume and limited thermal conductivity (cites K. Kruszelnicki, ABC Science, 17 Apr 2012, «Lazy Sun is less energetic
  than compost»).
- 276.5 W/m3 = 0.28 W per litre (< 1/3 W). Adult at rest ~80-100 W, body volume ~65-70 L -> ~1.2-1.5 W per litre
  (> 1 W) -> 4-5x the very centre of the Sun (computed; the voice says «в четыре-пять раз»).
- Like with like: litre vs litre (volume) throughout; the whole-body 100 W is only the intuition step.
NEW layout: «thermal camera» — the whole picture is rendered as a heat field through an iron false-colour LUT;
top-left mono OSD (crosshair icon + «ТЕПЛОВИЗОР · ЛИТР В ЛИТР n/6») + big white line; persistent LEFT colour scale
(cold→hot) with a moving marker showing the scene's reading; centre reticle brackets around the measured object.
Palette: iron (black/indigo/magenta/red/orange/yellow/white) + mint OSD. Scenes: Sun behind a human silhouette; glowing
person + light bulb and 0→100 W counter; cut-open Sun zooming into a litre cube at the centre; two litre cubes with bars
(Sun core vs you); steaming compost heap; huge Sun with a dot-sized Earth and heat slowly leaking out.
usage: python3 body_heat.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
MINT, WHITE, INK = (120, 255, 210), (250, 250, 252), (10, 6, 20)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_MF = {}
def mono(s):
    if s not in _MF: _MF[s] = ImageFont.truetype(MONO, s)
    return _MF[s]

if LANG == "ru":
    LINES = [["Думаешь, Солнце греет сильнее тебя? Сравним по литру!", "Миф!"],
             "Всё твоё тело выделяет около сотни ватт. Как яркая лампочка.",
             "А один литр из самого центра Солнца даёт меньше, чем треть ватта.",
             "Литр твоего тела — больше одного ватта. В четыре-пять раз больше!",
             "По этой мерке ядро Солнца греет, как тёплая компостная куча.",
             "Солнце горячее, потому что оно огромное, а тепло выходит наружу очень медленно.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("ЛИТР НА ЛИТР:", "СОЛНЦЕ ГОРЯЧЕЕ?"), ("ВСЁ ТВОЁ ТЕЛО", "≈ 100 ВТ"), ("ЛИТР ЯДРА СОЛНЦА", "< 0,3 ВТ"),
           ("ЛИТР ТВОЕГО ТЕЛА", "> 1 ВТ"), ("ЯДРО СОЛНЦА ГРЕЕТ", "КАК КОМПОСТ"), ("СЕКРЕТ СОЛНЦА —", "ОГРОМНЫЙ РАЗМЕР")]
    CHIP = ["", "как яркая лампочка", "≈ 276 Вт на кубометр (модель ядра)", "≈ 1,2–1,5 Вт на литр", "источник: ABC Science, «Solar core»",
            "что ещё «греет» сильнее Солнца? ↓"]
    STAMP_W = "МИФ"; OSD = "ТЕПЛОВИЗОР · ЛИТР В ЛИТР"; COLD, HOT = "холод", "жар"
    READ = ["?", "100 Вт", "0,28 Вт/л", "1,3 Вт/л", "≈ компост", "очень много литров"]
    LBL_SUN, LBL_YOU, LITRE, X45 = "ядро Солнца", "ты", "1 л", "×4–5"
    WU = "Вт"; DEC = ","
else:
    LINES = [["Think the Sun makes more heat than your body, size for size?", "Myth!"],
             "Your whole body gives off about a hundred watts. Like a bright light bulb.",
             "But a liter from the Sun's very centre makes under a third of a watt.",
             "A liter of your body makes over one watt. Four to five times more!",
             "By that measure, the Sun's core is about as warm as a compost heap.",
             "The Sun is hot because it's huge, and heat escapes very slowly.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("SIZE FOR SIZE", "IS THE SUN HOTTER?"), ("YOUR WHOLE BODY", "≈ 100 WATTS"), ("A LITER OF SUN CORE", "< 0.3 W"),
           ("A LITER OF YOU", "> 1 W"), ("THE SUN'S CORE IS", "LIKE COMPOST"), ("THE SUN'S SECRET:", "SHEER SIZE")]
    CHIP = ["", "like a bright light bulb", "≈ 276 W per cubic metre (core model)", "≈ 1.2–1.5 W per liter", "source: ABC Science, «Solar core»",
            "what else out-heats the Sun? ↓"]
    STAMP_W = "MYTH"; OSD = "THERMAL CAM · SIZE FOR SIZE"; COLD, HOT = "cold", "hot"
    READ = ["?", "100 W", "0.28 W/L", "1.3 W/L", "≈ compost", "SO many liters"]
    LBL_SUN, LBL_YOU, LITRE, X45 = "Sun's core", "you", "1 L", "×4–5"
    WU = "W"; DEC = "."
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT
LEVEL = [0.92, 0.70, 0.22, 0.74, 0.30, 0.98]

# ---------------------------------------------------------------- iron LUT + heat field (half res)
HW, HH = W // 2, H // 2
_P = np.array([0, 0.15, 0.32, 0.5, 0.66, 0.82, 1.0]); _C = np.array([(4, 2, 14), (34, 4, 92), (120, 8, 140), (210, 30, 70), (250, 110, 20), (255, 200, 40), (255, 252, 230)], np.float32)
LUT = np.stack([np.interp(np.linspace(0, 1, 256), _P, _C[:, k]) for k in range(3)], 1).astype(np.uint8)
YS, XS = np.mgrid[0:HH, 0:HW].astype(np.float32)
_rng = np.random.default_rng(5)
def _noise(n, s): return cv2.resize(_rng.random((n, n)).astype(np.float32), (s, s), interpolation=cv2.INTER_CUBIC)
GRAN = _noise(60, 1024) * 0.6 + _noise(160, 1024) * 0.4; GRAN = (GRAN - GRAN.min()) / (GRAN.max() - GRAN.min())
def bg(t, base=0.06):
    n = cv2.resize(GRAN, (HW, HH))
    return base + 0.05 * n + 0.03 * np.sin(YS / 70 + t * 0.6)
def sun_field(f, cx, cy, R, t, rim=1.0):
    cx, cy, R = cx / 2, cy / 2, R / 2
    u, v = (XS - cx) / R, (YS - cy) / R; r = np.sqrt(u * u + v * v)
    gx = ((u * 0.4 + 0.5 + t * 0.01) * 1023) % 1023; gy = ((v * 0.4 + 0.5) * 1023) % 1023
    g = cv2.remap(GRAN, gx.astype(np.float32), gy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    mu = np.sqrt(np.clip(1 - r * r, 0, 1))
    disc = 0.78 + 0.16 * mu + 0.08 * g
    halo = 0.75 * np.exp(-np.clip(r - 1, 0, None) / 0.12) * rim
    return np.where(r < 1, np.maximum(f, disc), np.maximum(f, halo * (r >= 1)))

_MASK = {}
def person_mask(cx, cy, s):
    k = (cx, cy, s)
    if k not in _MASK:
        im = Image.new("L", (HW, HH), 0); d = ImageDraw.Draw(im)
        def P(x, y): return (cx / 2 + x * s, cy / 2 + y * s)
        d.ellipse([*P(-34, -250), *P(34, -170)], fill=255)                     # head
        d.rounded_rectangle([*P(-14, -178), *P(14, -150)], 6, fill=255)          # neck
        d.rounded_rectangle([*P(-54, -160), *P(54, 20)], 30, fill=255)           # torso
        d.line([P(-48, -152), P(-92, -40), P(-100, 40)], fill=255, width=int(24 * s), joint="curve")   # arms
        d.line([P(48, -152), P(92, -40), P(100, 40)], fill=255, width=int(24 * s), joint="curve")
        d.line([P(-30, 10), P(-36, 140), P(-38, 250)], fill=255, width=int(34 * s), joint="curve")    # legs
        d.line([P(28, 10), P(34, 140), P(38, 250)], fill=255, width=int(34 * s), joint="curve")
        m = np.array(im).astype(np.float32) / 255
        core = cv2.GaussianBlur(m, (0, 0), 14 * s) ; edge = cv2.GaussianBlur(m, (0, 0), 3)
        warm = np.clip((YS - (cy / 2 - 250 * s)) / (500 * s), 0, 1)           # head/torso warmer than feet
        cn = core / (core.max() + 1e-6)
        heat = edge * (0.38 + 0.34 * cn ** 0.8 + 0.12 * (1 - warm))
        aura = cv2.GaussianBlur(m, (0, 0), 22 * s) * 0.35
        _MASK[k] = (np.maximum(heat, aura), edge)
    return _MASK[k]
def person(f, cx, cy, s, t, breathe=True):
    heat, edge = person_mask(cx, cy, s)
    return np.maximum(f * (1 - edge * 0.9), heat * (1 + (0.03 * math.sin(t * 2.4) if breathe else 0)))
def blob(f, cx, cy, r, val, soft=0.4):
    d = np.sqrt((XS - cx / 2) ** 2 + (YS - cy / 2) ** 2) / (r / 2)
    return np.maximum(f, val * np.exp(-np.clip(d, 0, None) ** 2 / soft))
def to_img(f):
    f = np.clip(f, 0, 1); im = LUT[(f * 255).astype(np.uint8)]
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    gr = _rng.normal(0, 3.5, (H // 4, W // 4)).astype(np.float32); gr = cv2.resize(gr, (W, H))
    im = np.clip(im.astype(np.float32) + gr[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(im).convert("RGBA")

def lab(d, x, y, txt, col, size=40, a=1.0, anchor="mm", font=None):
    if a < 0.02: return
    d.text((x, y), txt, font=font or K.fnt(size, "Bold"), fill=tuple(col) + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(8, 4, 16, int(220 * a)))
def reticle(d, x0, y0, x1, y1, a=1.0, col=WHITE):
    L = 46; c = tuple(col) + (int(230 * a),)
    for (x, y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([x, y, x + L * sx, y], fill=c, width=6); d.line([x, y, x, y + L * sy], fill=c, width=6)
def readout(d, x, y, txt, a=1.0, col=MINT):
    if a <= 0.02: return
    f = mono(54); w = d.textlength(txt, font=f)
    d.rounded_rectangle([x - w / 2 - 28, y - 46, x + w / 2 + 28, y + 46], 16, fill=(6, 4, 14, int(215 * a)), outline=col + (int(230 * a),), width=4)
    d.text((x, y), txt, font=f, fill=WHITE + (int(255 * a),), anchor="mm")

def cube(d, cx, cy, s, a=1.0, col=WHITE, fill=None):
    o = s * 0.42
    F = [(cx - s / 2, cy - s / 2 + o / 2), (cx + s / 2 - o, cy - s / 2 + o / 2), (cx + s / 2 - o, cy + s / 2), (cx - s / 2, cy + s / 2)]
    B = [(x + o, y - o) for x, y in F]; c = tuple(col) + (int(255 * a),)
    if fill: d.polygon(F, fill=tuple(fill) + (int(150 * a),))
    for i in range(4):
        d.line([F[i], F[(i + 1) % 4]], fill=c, width=6); d.line([B[i], B[(i + 1) % 4]], fill=c, width=4); d.line([F[i], B[i]], fill=c, width=4)

# ---------------------------------------------------------------- compost heap field
def heap_field(f, t):
    base, top, cx, wd = 1330 / 2, 860 / 2, W / 4, 470 / 2
    yy = (YS - top) / (base - top); xx = (XS - cx) / wd
    edge = top + (base - top) * xx ** 2 * 0.95
    inside = (YS > edge) & (YS < base) & (np.abs(xx) < 1)
    depth = np.clip((YS - edge) / 120, 0, 1) * np.clip((base - YS) / 60, 0, 1)
    n = cv2.resize(GRAN, (HW, HH))
    heat = np.where(inside, 0.34 + 0.22 * depth + 0.06 * n, 0)
    f = np.maximum(f, cv2.GaussianBlur(heat.astype(np.float32), (0, 0), 3))
    for j in range(7):               # steam wisps rising
        r = np.random.default_rng(j); x0 = cx + r.uniform(-0.7, 0.7) * wd; ph = r.random()
        k = (t * 0.35 + ph) % 1.0
        y = top + 10 - k * 300; x = x0 + 24 * math.sin(k * 6 + j)
        f = np.maximum(f, 0.28 * (1 - k) * np.exp(-((XS - x) ** 2 / 300 + (YS - y) ** 2 / 900)))
    return f

# ---------------------------------------------------------------- scenes
def art(sc, t, L):
    if sc == 0:
        f = sun_field(bg(t), 360, 900, 520 + 20 * ease(t / L), t)
        f = person(f, 720, 1100, 1.3, t)
        im = to_img(f); d = ImageDraw.Draw(im, "RGBA")
        reticle(d, 560, 720, 880, 1460, 0.9)
        lab(d, 300, 1120, "☀", WHITE, 90, 0.0)
        return im
    if sc == 1:
        f = person(bg(t, 0.05), 400, 1080, 1.4, t)
        bx, by = 800, 900; f = blob(f, bx, by - 40, 220 + 20 * math.sin(t * 3), 0.62, 0.5)
        im = to_img(f); d = ImageDraw.Draw(im, "RGBA")
        a = ease((t - 0.3) / 0.3)       # bulb icon
        d.ellipse([bx - 70, by - 160, bx + 70, by - 20], outline=WHITE + (int(255 * a),), width=7)
        d.rectangle([bx - 34, by - 14, bx + 34, by + 40], outline=WHITE + (int(255 * a),), width=7)
        for k in range(3): d.line([bx - 34, by + k * 16 - 2, bx + 34, by + k * 16 - 2], fill=WHITE + (int(200 * a),), width=4)
        d.line([bx - 22, by - 30, bx - 22, by - 80, bx, by - 100, bx + 22, by - 80, bx + 22, by - 30], fill=WHITE + (int(220 * a),), width=5)
        reticle(d, 220, 600, 580, 1380, 0.9)
        v = int(round(100 * ease(t / 0.8))); readout(d, bx, by + 130, f"{v} {WU}", ease(t / 0.15))
        return im
    if sc == 2:
        z = 1 + 1.4 * ease((t - 0.6) / (L * 0.5))
        R = 470 * z; cx, cy = 540, 1000
        f = bg(t, 0.04)
        u, v = (XS - cx / 2) / (R / 2), (YS - cy / 2) / (R / 2); r = np.sqrt(u * u + v * v)
        g = cv2.resize(GRAN, (HW, HH))
        inside = 0.45 + 0.5 * np.exp(-(r / 0.25) ** 2) + 0.05 * g
        f = np.where(r < 1, inside, np.maximum(f, 0.6 * np.exp(-np.clip(r - 1, 0, None) / 0.08)))
        im = to_img(f); d = ImageDraw.Draw(im, "RGBA")
        a = ease((t - 0.9) / 0.4)
        cube(d, cx, cy, 150, a, MINT)
        lab(d, cx - 20, cy + 130, LITRE, MINT, 50, a)
        if a > 0: d.line([cx + 60, cy - 70, cx + 200, cy - 240], fill=MINT + (int(220 * a),), width=5)
        readout(d, cx + 240, cy - 290, f"0{DEC}28 {WU}", ease((t - 1.1) / 0.3))
        return im
    if sc == 3:
        f = bg(t, 0.05)
        f = blob(f, 300, 780, 330, 0.30, 0.6); f = blob(f, 760, 780, 330, 0.80 + 0.03 * math.sin(t * 3), 0.6)
        im = to_img(f); d = ImageDraw.Draw(im, "RGBA")
        cube(d, 300, 760, 230, 1, WHITE); cube(d, 760, 760, 230, 1, WHITE)
        lab(d, 300, 930, LBL_SUN, WHITE, 46); lab(d, 760, 930, LBL_YOU, WHITE, 52)
        bY, maxh = 1340, 280
        for x, val, mx, col in ((300, 0.28, 1.3, (220, 40, 130)), (760, 1.3, 1.3, (255, 210, 70))):
            k = ease((t - 0.2) / 0.7); h = maxh * val / mx * k
            d.rounded_rectangle([x - 70, bY - max(h, 6), x + 70, bY], 12, fill=col + (255,), outline=WHITE + (200,), width=3)
            lab(d, x, bY - max(h, 6) - 40, (f"{val:g}".replace(".", DEC)) + f" {WU}", WHITE, 44, k)
        sa = ease((t - 1.1) / 0.25)
        if sa > 0:
            d.rounded_rectangle([450, 1220, 610, 1310], 24, fill=(255, 210, 70, int(255 * sa)))
            d.text((530, 1266), X45, font=K.fnt(56), fill=INK + (int(255 * sa),), anchor="mm")
        return im
    if sc == 4:
        f = heap_field(bg(t, 0.05), t)
        im = to_img(f); d = ImageDraw.Draw(im, "RGBA")
        # little Sun-core inset
        a = ease((t - 0.6) / 0.3)
        if a > 0:
            d.ellipse([720, 600, 940, 820], fill=(210, 30, 70, int(230 * a)), outline=WHITE + (int(255 * a),), width=5)
            d.ellipse([780, 660, 880, 760], fill=(250, 110, 20, int(255 * a)))
            lab(d, 830, 870, "≈", WHITE, 90, a)
        reticle(d, 240, 780, 840, 1360, 0.9)
        return im
    if sc == 5:
        R = 760 - 60 * ease(t / L)
        f = sun_field(bg(t, 0.03), 540, 1080, R, t, rim=0.8)
        for j in range(8):          # heat slowly leaking out
            r = np.random.default_rng(40 + j); an = r.uniform(-math.pi, 0); k = (t * 0.18 + r.random()) % 1
            rr = R * (1.0 + 0.35 * k); x, y = 540 + rr * math.cos(an), 1080 + rr * math.sin(an)
            f = np.maximum(f, 0.5 * (1 - k) * np.exp(-((XS - x / 2) ** 2 + (YS - y / 2) ** 2) / 90))
        im = to_img(f); d = ImageDraw.Draw(im, "RGBA")
        a = ease((t - 0.5) / 0.3); ex, ey = 930, 560        # dot-sized Earth for scale
        d.ellipse([ex - 7, ey - 7, ex + 7, ey + 7], fill=(90, 200, 255, int(255 * a)))
        d.line([ex - 20, ey + 16, ex - 120, ey + 90], fill=WHITE + (int(200 * a),), width=4)
        lab(d, ex - 150, ey + 120, "Земля" if LANG == "ru" else "Earth", WHITE, 40, a)
        return im

# ---------------------------------------------------------------- layout: thermal-camera OSD + left scale
SCALE = np.array([LUT[int(255 * (1 - y / 799))] for y in range(800)], np.uint8)
def osd(im, l1, l2, t, sc, instant=False):
    a1 = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([40, 90, 960, 420], 30, fill=(4, 2, 12, 175))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(16))); d = ImageDraw.Draw(im, "RGBA")
    # crosshair icon + mono kicker
    cx, cy = 92, 140
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], outline=MINT + (255,), width=4)
    d.line([cx - 30, cy, cx + 30, cy], fill=MINT + (255,), width=3); d.line([cx, cy - 30, cx, cy + 30], fill=MINT + (255,), width=3)
    d.text((136, cy), OSD, font=mono(30), fill=MINT + (255,), anchor="lm")
    d.text((940, cy), f"{sc + 1}/{NS}", font=mono(30), fill=MINT + (255,), anchor="rm")
    f1 = K.fit(d, l1, 50, 860, "Bold"); f2 = K.fit(d, l2, 112, 880)
    d.text((70, 222 - (1 - a1) * 16), l1, font=f1, fill=(255, 200, 120, int(255 * a1)), anchor="lm")
    d.text((66 - (1 - a2) * 24, 338), l2, font=f2, fill=WHITE + (int(255 * a2),), anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0, int(200 * a2)))
    # left colour scale (y 560..1360)
    X0, Y0, Hs = 46, 560, 800
    bar = Image.fromarray(np.repeat(SCALE[:, None, :], 30, 1)).convert("RGBA")
    im.alpha_composite(bar, (X0, Y0)); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([X0 - 2, Y0 - 2, X0 + 32, Y0 + Hs + 2], outline=WHITE + (200,), width=3)
    d.text((X0 + 15, Y0 - 28), HOT, font=mono(24), fill=WHITE + (230,), anchor="mm")
    d.text((X0 + 15, Y0 + Hs + 28), COLD, font=mono(24), fill=WHITE + (230,), anchor="mm")
    prev = LEVEL[sc - 1] if sc else 0.5
    lv = prev + (LEVEL[sc] - prev) * ease(t / 0.5)
    my = Y0 + Hs * (1 - lv)
    d.polygon([(X0 + 36, my), (X0 + 60, my - 16), (X0 + 60, my + 16)], fill=WHITE + (255,))
    rt = READ[sc]; f = mono(26); w = d.textlength(rt, font=f)
    d.rounded_rectangle([X0 + 64, my - 22, X0 + 84 + w, my + 22], 10, fill=(6, 4, 14, 210))
    d.text((X0 + 74, my), rt, font=f, fill=MINT + (255,), anchor="lm")
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.3)
    im = osd(im, *TXT[sc], t, sc, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 560, 1200, col=(120, 255, 210), rot=-8)
    if sc == 5: return K.chip(im, CHIP[5], max(0.0, t - L * 0.45), y=1395)
    return K.chip(im, CHIP[sc], t, y=1395) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in [int(s) for s in os.environ.get("SCENES", "0,1,2,3,4,5").split(",")]:
        for kk in [float(x) for x in os.environ.get("KS", "0,0.5,0.97").split(",")]:
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "BodyHeat_EN" if LANG == "en" else "BodyHeat_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "piano"), seed=457, lang=LANG))
