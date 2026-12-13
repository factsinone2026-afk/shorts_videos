"""Short «Все планеты влезут между Землёй и Луной? Не всегда!» (RU/EN). myth_kit voice/mix.
Facts (checked 13 Dec 2026): mean diameters (NASA fact sheets) Mercury 4 879, Venus 12 104, Mars 6 779, Jupiter 139 820,
Saturn 116 460, Uranus 50 724, Neptune 49 244 -> sum 380 010 km. Earth–Moon mean centre distance 384 400 km; minus radii
(6 371 + 1 737) -> ~376 300 km surface to surface -> planets do NOT fit (short ~3 700 km). Apogee ~405 500–406 700 km
-> ~398 000 km surface to surface -> they fit with ~17 000+ km to spare (Phil Plait, Bad Astronomy / SYFY; WRAL; Futurism).
Earth (12 742 km) would fit in that spare room -> comment question.
Graphics: true-scale vertical stack between a tiny Earth (bottom) and Moon (top); planets = procedural sprites.
usage: python3 planets_fit.py OUTDIR   (PREVIEW=1 -> stills; LANG_=en)"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import planet_sprites as P

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
GOLD, RED, GREEN, CYAN, ORANGE = (255, 196, 64), (255, 80, 70), (80, 230, 130), (110, 210, 255), (255, 150, 40)
if LANG == "ru":
    LINES = [["Все планеты влезут между Землёй и Луной?", "Не всегда!"],
             "Выстроим в ряд все семь планет.",
             "Вместе это примерно триста восемьдесят тысяч километров.",
             "А между Землёй и Луной в среднем — триста семьдесят шесть тысяч.",
             "Не хватает почти четырёх тысяч километров!",
             ["Но орбита Луны вытянутая.", "Когда Луна дальше всего — запас семнадцать тысяч километров."],
             "А Земля влезет в этот запас? Напиши!",
             "Подпишись — завтра новый факт.",
             "Итак, вопрос:"]
    TXT = [("ВСЕ ПЛАНЕТЫ", "МЕЖДУ ЗЕМЛЁЙ И ЛУНОЙ?", GOLD), ("ШАГ 1:", "ВСЕ ПЛАНЕТЫ В РЯД", CYAN), ("СУММА ДИАМЕТРОВ:", "≈ 380 000 КМ", CYAN),
           ("ДОКАЗАТЕЛЬСТВО 1:", "≈ 376 000 КМ", GOLD), ("В СРЕДНЕМ", "НЕ ВЛЕЗАЮТ!", RED), ("ДОКАЗАТЕЛЬСТВО 2:", "В АПОГЕЕ — ВЛЕЗАЮТ", GREEN),
           ("А ЗЕМЛЯ", "ВЛЕЗЕТ В ЗАПАС?", GOLD)]
    CHIP = ["", "Диаметры планет: NASA", "Средние диаметры, NASA", "От поверхности Земли до поверхности Луны",
            "Нахлёст ≈ 3 700 км", "Апогей ≈ 406 000 км · Фил Плейт", "Пиши в комментариях ↓"]
    STAMP_W, NAMES = "НЕ ВСЕГДА", dict(mercury="Меркурий", venus="Венера", mars="Марс", jupiter="Юпитер", saturn="Сатурн",
                                      uranus="Уран", neptune="Нептун", earth="ЗЕМЛЯ", moon="ЛУНА")
    UNIT, SUM_T, GAP_T, SPARE_T, LAB_NO, LAB_YES = "км", 380000, 376000, "+17 000 км", "НЕ ВЛЕЗАЕТ", "ЕСТЬ ЗАПАС"
else:
    LINES = [["Can every planet fit between Earth and the Moon?", "Not always!"],
             "Let's line up all seven planets.",
             "Together they're about two hundred thirty-six thousand miles wide.",
             "But the average gap to the Moon is only two hundred thirty-four thousand.",
             "They come up over two thousand miles short!",
             ["But the Moon's orbit is stretched.", "At its farthest, there's eleven thousand miles to spare."],
             "Would Earth fit in that gap? Comment below!",
             "Follow for a new fact every day.",
             "Quick question:"]
    TXT = [("EVERY PLANET", "BETWEEN EARTH & MOON?", GOLD), ("STEP 1:", "LINE UP THE PLANETS", CYAN), ("ALL DIAMETERS:", "≈ 236,000 MI", CYAN),
           ("PROOF 1:", "≈ 234,000 MI GAP", GOLD), ("ON AVERAGE", "THEY DON'T FIT!", RED), ("PROOF 2:", "AT APOGEE — THEY FIT", GREEN),
           ("WOULD EARTH", "FIT IN THE GAP?", GOLD)]
    CHIP = ["", "Planet diameters: NASA", "Mean diameters, NASA", "Earth's surface to the Moon's surface",
            "Overlap ≈ 2,300 mi", "Apogee ≈ 252,000 mi · Phil Plait", "Tell me in the comments ↓"]
    STAMP_W, NAMES = "NOT ALWAYS", dict(mercury="Mercury", venus="Venus", mars="Mars", jupiter="Jupiter", saturn="Saturn",
                                       uranus="Uranus", neptune="Neptune", earth="EARTH", moon="MOON")
    UNIT, SUM_T, GAP_T, SPARE_T, LAB_NO, LAB_YES = "mi", 236000, 234000, "+11,000 mi", "DOESN'T FIT", "ROOM TO SPARE"
NS = 7
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); STAMP_T = 0.10 + SPLIT

# ------------------------------------------------------------------ geometry (true scale)
GAP_AVG, GAP_APO = 376292.0, 397588.0
S = 960.0 / GAP_AVG                     # px per km
CX, EARTH_Y = 540, 1540
ER, MR = 12742 / 2 * S, 1737 * S         # ~16 px, ~4.4 px
E_TOP = EARTH_Y - ER
def moon_bottom(apo): return E_TOP - (GAP_AVG + (GAP_APO - GAP_AVG) * apo) * S
DIAM = [("mercury", 4879), ("venus", 12104), ("mars", 6779), ("jupiter", 139820), ("saturn", 116460), ("uranus", 50724), ("neptune", 49244)]
STACK = []; y = E_TOP
for k, d in DIAM:
    r = d / 2 * S; STACK.append((k, y - r, r)); y -= d * S
STACK_TOP = y
LIGHT = (-0.62, 0.42, 0.66)

# ------------------------------------------------------------------ static layers
def make_bg():
    r = np.random.default_rng(7); a = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    band = np.exp(-((xx * 0.55 + yy * 0.3 - 1050) / 260) ** 2)       # faint milky way diagonal
    a += np.array([0.035, 0.03, 0.06]) * band[..., None] + np.array([0.012, 0.014, 0.035])
    n = 1500; xs, ys = r.random(n) * W, r.random(n) * H; b = r.random(n) ** 7 * 1.4 + 0.04
    for x, y_, bb in zip(xs, ys, b): a[int(y_), int(x)] += bb
    import cv2
    a = cv2.GaussianBlur(a, (0, 0), 0.8) * 2.2 + cv2.GaussianBlur(a, (0, 0), 3) * 0.4
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
BG = make_bg()
SPR = {}
def spr(kind, r, rot=0.0):
    key = (kind, round(r, 1), round(rot, 2))
    if key not in SPR:
        SPR[key] = P.sprite(kind, r, LIGHT, rot=rot, tilt=0.05 if kind != "uranus" else 1.45)
        if len(SPR) > 60: SPR.pop(next(iter(SPR)))
    return SPR[key]
SAT_R = [r for k, _, r in STACK if k == "saturn"][0]
RB, RF, RC = P.rings(SAT_R, 0.15, LIGHT)
EARTH_SP = P.sprite("earth", ER, LIGHT, rot=0.6)
MOON_SP = P.sprite("moon", MR, LIGHT)
F = {}
def font(sz, w="Bold"):
    if (sz, w) not in F: F[(sz, w)] = K.fnt(sz, w)
    return F[(sz, w)]

def paste(im, sp, x, y, a=1.0):
    img, (cx, cy) = sp
    if a < 1:
        img = img.copy(); al = img.getchannel("A").point(lambda p: int(p * a)); img.putalpha(al)
    im.alpha_composite(img, (int(round(x - cx)), int(round(y - cy))))

def label(d, x, y, text, col=(235, 238, 245), a=1.0, size=34, anchor="rm"):
    if a <= 0: return
    d.text((x, y), text, font=font(size), fill=col + (int(255 * a),), anchor=anchor, stroke_width=3, stroke_fill=(0, 0, 0, int(180 * a)))

def scene_layout(sc, t, L):
    """returns per-planet (alpha, dy) and moon apogee fraction"""
    k = t / max(L, 0.1)
    apo = 0.0
    if sc == 5: apo = ease((t - 0.6) / 1.4)
    elif sc == 6: apo = 1.0
    st = []
    for i in range(7):
        if sc == 1:
            t0 = 0.15 + i * (L * 0.72) / 7; g = ease((t - t0) / 0.45)
            st.append((g, -(1 - back(min(1, max(0, (t - t0) / 0.45)))) * 260 if g > 0 else 0))
        else: st.append((1.0, 0.0))
    return st, apo

def marker(im, sc, t, L):
    st, apo = scene_layout(sc, t, L); my = moon_bottom(apo) - MR
    ImageDraw.Draw(im, "RGBA").ellipse([CX - 16, my - 16, CX + 16, my + 16], outline=(230, 230, 240, 150), width=2)

def draw_system(im, sc, t, L, rot_t):
    st, apo = scene_layout(sc, t, L); d = ImageDraw.Draw(im, "RGBA")
    mb = moon_bottom(apo); my = mb - MR
    # Earth + Moon
    K_ = ImageDraw.Draw(im, "RGBA")
    for rr, aa in ((26, 50), (18, 90)):
        K_.ellipse([CX - ER - rr, EARTH_Y - ER - rr, CX + ER + rr, EARTH_Y + ER + rr], outline=(120, 180, 255, aa), width=2)
    paste(im, EARTH_SP, CX, EARTH_Y)
    # Saturn ring back half first
    for i, (kind, cy, r) in enumerate(STACK):
        a, dy = st[i]
        if a <= 0: continue
        if kind == "saturn": paste(im, (RB, RC), CX, cy + dy, a)
        rot = 0.35 + rot_t * (0.06 if kind in ("jupiter", "saturn") else 0.03)
        paste(im, spr(kind, r, rot if r > 40 else 0.3), CX, cy + dy, a)
        if kind == "saturn": paste(im, (RF, RC), CX, cy + dy, a)
    paste(im, MOON_SP, CX, my)
    if sc == 4:
        K_ = ImageDraw.Draw(im, "RGBA"); K_.ellipse([CX - MR - 1, my - MR - 1, CX + MR + 1, my + MR + 1], outline=(255, 80, 70, 255), width=1)
    # labels (left side)
    d = ImageDraw.Draw(im, "RGBA")
    la = 1.0 if sc != 1 else 1.0
    for i, (kind, cy, r) in enumerate(STACK):
        a, dy = st[i]
        if kind in ("mercury", "venus", "mars") or a <= 0.6: continue
        x = CX - r - 26 if kind != "saturn" else CX - SAT_R * 2.27 + 10
        yy = cy + dy if kind != "saturn" else cy - SAT_R * 0.55
        label(d, x, yy, NAMES[kind], a=a)
    if min(st[0][0], st[1][0], st[2][0]) > 0.6:
        small = " · ".join(NAMES[k] for k in ("mercury", "venus", "mars"))
        label(d, CX - 40, E_TOP - 28, small, size=28, col=(200, 205, 215))
    label(d, CX - 34, EARTH_Y + 8, NAMES["earth"], col=(130, 190, 255), size=36)
    label(d, CX - 30, my, NAMES["moon"], col=(230, 230, 235), size=36)
    return mb

def counter(d, x, y, val, unit, col, size=66, prefix=""):
    s = f"{prefix}{val:,}".replace(",", " " if LANG == "ru" else ",") + f" {unit}"
    w = d.textlength(s, font=font(size, "ExtraBold"))
    d.rounded_rectangle([x - w / 2 - 22, y - size * 0.75, x + w / 2 + 22, y + size * 0.75], 22, fill=(6, 8, 16, 215), outline=col + (160,), width=3)
    d.text((x, y), s, font=font(size, "ExtraBold"), fill=col + (255,), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 220))

def bracket(d, x, y0, y1, col, g, side=1):
    yb = y0 + (y1 - y0) * g
    d.line([(x, y0), (x, yb)], fill=col + (255,), width=6)
    d.line([(x - 18 * side, y0), (x + 4 * side, y0)], fill=col + (255,), width=6)
    if g > 0.98: d.line([(x - 18 * side, y1), (x + 4 * side, y1)], fill=col + (255,), width=6)

def inset(im, src, cx, cy, R, fx, fy, zoom, col, lab, a=1.0, arrow=False):
    if a <= 0: return im
    r = R / zoom; crop = src.crop((int(fx - r), int(fy - r), int(fx + r), int(fy + r))).resize((2 * R, 2 * R), Image.BICUBIC)
    if arrow:
        gd = ImageDraw.Draw(crop, "RGBA"); y0 = R + (moon_bottom(1.0) - fy) * zoom + 4; y1 = R + (STACK_TOP - fy) * zoom - 4
        x = R + 46; gd.line([(x, y0), (x, y1)], fill=col + (255,), width=5)
        for yy, s_ in ((y0, 1), (y1, -1)): gd.polygon([(x, yy), (x - 12, yy + 18 * s_), (x + 12, yy + 18 * s_)], fill=col + (255,))
    m = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(m).ellipse([0, 0, 2 * R - 1, 2 * R - 1], fill=int(255 * a))
    im.paste(crop.convert("RGBA"), (cx - R, cy - R), m)
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=col + (int(255 * a),), width=7)
    d.line([(fx, fy), (cx - R * 0.72, cy + R * 0.68)], fill=col + (int(200 * a),), width=4)
    d.ellipse([fx - 22, fy - 22, fx + 22, fy + 22], outline=col + (int(255 * a),), width=4)
    d.text((cx, cy + R + 40), lab, font=font(46, "ExtraBold"), fill=col + (int(255 * a),), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 220))
    return im

INS = (800, 640, 128)
def draw(sc, t, L):
    im = BG.copy(); rot_t = sum(D[:sc]) + t
    mb = draw_system(im, sc, t, L, rot_t)
    d = ImageDraw.Draw(im, "RGBA"); k = t / max(L, 0.1)
    if sc == 0:
        a = 0.6 + 0.4 * math.sin(t * 5)
        d.text((CX + 120, mb - 10), "?", font=font(120, "ExtraBold"), fill=GOLD + (int(255 * a),), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 200))
    if sc == 2:
        g = ease((t - 0.3) / 1.6); bracket(d, 70, E_TOP, STACK_TOP, CYAN, g, -1)
        counter(d, 250, 650, int(SUM_T * g / 1000) * 1000, UNIT, CYAN, 60)
    if sc in (3, 4):
        g = 1.0 if sc == 4 else ease((t - 0.3) / 1.6)
        bracket(d, 1000, E_TOP, mb, GOLD, g, 1)
        if sc == 3: counter(d, 830, 650, int(GAP_T * g / 1000) * 1000, UNIT, GOLD, 60)
        if sc == 3:
            bracket(d, 70, E_TOP, STACK_TOP, CYAN, 1.0, -1)
    src = im.copy()
    if sc not in (4, 5, 6) or True: marker(im, sc, t, L)
    d = ImageDraw.Draw(im, "RGBA")
    if sc == 4:
        a = ease((t - 0.25) / 0.4); fy = (STACK_TOP + mb) / 2
        g = 0.5 + 0.5 * math.sin(t * 8)
        im = inset(im, src, INS[0], INS[1], INS[2], CX, fy, 6.0, RED, LAB_NO, a)
    if sc == 5:
        a = ease((t - 1.6) / 0.4); fy = (STACK_TOP + mb) / 2
        im = inset(im, src, INS[0], INS[1], INS[2], CX, fy, 4.0, GREEN, LAB_YES, a, arrow=True)
        if t > 1.8:
            d = ImageDraw.Draw(im, "RGBA"); ga = ease((t - 1.8) / 0.4)
            d.text((CX + 210, (STACK_TOP + mb) / 2 - 80), SPARE_T, font=font(54, "ExtraBold"), fill=GREEN + (int(255 * ga),), anchor="lm",
                   stroke_width=4, stroke_fill=(0, 0, 0, 220)) if False else None
    if sc == 6:
        fy = (STACK_TOP + mb) / 2
        im = inset(im, src, INS[0], INS[1], INS[2], CX, fy, 4.0, GREEN, LAB_YES, 1.0, arrow=True)
        # ghost Earth hovering next to the gap inside the inset, with a pulsing "?"
        d = ImageDraw.Draw(im, "RGBA"); er = ER * 4; gx, gy = 200, 600 + 8 * math.sin(t * 2.2)
        sp = P.sprite("earth", er, LIGHT, rot=0.6 + t * 0.2); paste(im, sp, gx, gy, 1.0)
        d.line([(gx + er + 10, gy), (INS[0] - INS[2] - 10, INS[1])], fill=GOLD + (200,), width=4)
        a = 0.6 + 0.4 * math.sin(t * 5)
        d.text((gx, gy - er - 70), "?", font=font(110, "ExtraBold"), fill=GOLD + (int(255 * a),), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 200))
    im = K.vignette(im, 0.35)
    l1, l2, col = TXT[sc]
    im = K.headline(im, l1, l2, col, t, instant=(sc == 0), y=130)
    if sc == 0 and t >= STAMP_T: im = K.stamp(im, STAMP_W, t - STAMP_T, 540, 1010, col=ORANGE, rot=-8)
    return K.chip(im, CHIP[sc], t, y=395)

if os.environ.get("PREVIEW"):
    TT = {0: 1.8, 1: 2.0, 2: 2.6, 3: 2.6, 4: 2.0, 5: 3.4, 6: 1.5}
    for sc in range(NS):
        tt = TT[sc]
        draw(sc, min(tt, D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "PlanetsFit_EN" if LANG == "en" else "PlanetsFit_RU", NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "synthwave"), seed=241, lang=LANG))
