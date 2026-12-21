"""Short «Звёзд в Галактике больше, чем деревьев на Земле? Миф» (RU/EN). myth_kit voice/mix.
Facts (checked 21 Dec 2026):
- Yale School of the Environment, «Yale study reveals there are 3 trillion trees on Earth» (2 Sep 2015; Crowther et al.,
  Nature 525, 201–205): "there are 3.04 trillion trees"; "roughly 422 trees per person"; "the total number of trees has
  plummeted by roughly 46 percent since the start of human civilization".
- NASA Goddard «Blueshift» (2015): Milky Way "100 billion stars ... on the low-end and 400 billion on the high end";
  Smithsonian «How many stars are there in our galaxy?»: ~100 billion, "up to 400 billion".
  -> 3 040 / 400 = 7.6 : even at the highest star estimate trees win by more than 7×.
NEW layout: «scoreboard» — a full-width VS bar at the top (violet ★ side vs green tree side, values fill in as the
story goes), centred kicker + big line under it. Palette: night violet / pine green / warm gold.
Scenes: galaxy over a forest skyline, procedural spiral galaxy zoom, forest growing + 3 040 000 000 000, dot grids
(1 dot = 10 bn), person in a field of 422 trees, then-vs-now forest strips (−46 %).
usage: python3 trees_stars.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
VIO, PINE, GOLD, CREAM, INK, WHT = (168, 120, 255), (86, 214, 120), (255, 196, 84), (248, 240, 224), (14, 16, 30), (246, 246, 250)

if LANG == "ru":
    LINES = [["Думаешь, звёзд в нашей Галактике больше, чем деревьев на Земле?", "Миф!"],
             "В Млечном Пути от ста до четырёхсот миллиардов звёзд.",
             "А деревьев на Земле — больше трёх триллионов.",
             "Даже если звёзд четыреста миллиардов, деревьев больше в семь с лишним раз.",
             "Это примерно четыреста двадцать деревьев на каждого человека.",
             "Но с начала цивилизации деревьев стало почти вдвое меньше.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("ЗВЁЗД В ГАЛАКТИКЕ", "БОЛЬШЕ, ЧЕМ ДЕРЕВЬЕВ?"), ("ЗВЁЗД В МЛЕЧНОМ ПУТИ", "100–400 МЛРД"),
           ("ДЕРЕВЬЕВ НА ЗЕМЛЕ", "≈ 3 ТРЛН"), ("ДЕРЕВЬЕВ БОЛЬШЕ", "В 7+ РАЗ"),
           ("НА КАЖДОГО ЧЕЛОВЕКА", "≈ 422 ДЕРЕВА"), ("С НАЧАЛА ЦИВИЛИЗАЦИИ", "−46 % ДЕРЕВЬЕВ")]
    CHIP = ["", "точно звёзды не пересчитать — это оценка", "подсчёт учёных Йеля, журнал Nature",
            "1 точка = 10 миллиардов", "каждый значок — одно дерево", "угадай: в какой стране больше всего деревьев? ↓"]
    STAMP_W, BN, THEN, NOW, STARS_L, TREES_L = "МИФ", "млрд", "ТОГДА ≈5,6 трлн", "СЕЙЧАС ≈3 трлн", "звёзды", "деревья"
else:
    LINES = [["Do you think our galaxy has more stars than Earth has trees?", "Myth!"],
             "The Milky Way has one hundred to four hundred billion stars.",
             "Earth has more than three trillion trees.",
             "Even with four hundred billion stars, trees win by more than seven times.",
             "That's about four hundred twenty trees for every person.",
             "But since civilization began, the number of trees has fallen by almost half.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("MORE STARS IN THE GALAXY", "THAN TREES ON EARTH?"), ("STARS IN THE MILKY WAY", "100–400 BILLION"),
           ("TREES ON EARTH", "≈ 3 TRILLION"), ("TREES WIN", "7+ TIMES OVER"),
           ("FOR EVERY PERSON", "≈ 422 TREES"), ("SINCE CIVILIZATION BEGAN", "−46 % TREES")]
    CHIP = ["", "nobody can count them all — it's an estimate", "Yale scientists' count, journal Nature",
            "1 dot = 10 billion", "every icon is one tree", "guess: which country has the most trees? ↓"]
    STAMP_W, BN, THEN, NOW, STARS_L, TREES_L = "MYTH", "bn", "THEN ≈5.6 trillion", "NOW ≈3 trillion", "stars", "trees"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

# ---------------------------------------------------------------- galaxy (procedural, built once)
def _galaxy(S=1000, seed=5):
    rng = np.random.default_rng(seed)
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32); x = (xs - S / 2) / (S / 2); y = (ys - S / 2) / (S / 2)
    r = np.sqrt(x * x + y * y) + 1e-4; th = np.arctan2(y, x)
    arms = np.zeros_like(r)
    for k in range(2):
        ph = np.log(r / 0.05) / math.tan(math.radians(16)) + k * math.pi
        dth = np.angle(np.exp(1j * (th - ph)))
        arms += np.exp(-(dth ** 2) / (2 * (0.28 + 0.25 * r) ** 2))
    noise = cv2.GaussianBlur(rng.random((S, S)).astype(np.float32), (0, 0), 6)
    noise = (noise - noise.min()) / (np.ptp(noise) + 1e-6)
    disk = np.exp(-r / 0.32) * (r < 1.0)
    a = arms * disk * (0.55 + 0.9 * noise)
    bulge = np.exp(-(r / 0.11) ** 2) * 1.6 + np.exp(-r / 0.08) * 0.6
    img = a[..., None] * np.array([0.55, 0.62, 1.0]) * 1.1 + bulge[..., None] * np.array([1.2, 0.95, 0.65])
    pts = rng.random((9000, 2)) * S; keep = []
    for px, py in pts:
        if rng.random() < a[int(py), int(px)] * 1.4: keep.append((px, py))
    for px, py in keep[:5000]:
        b = rng.uniform(0.4, 1.2); c = np.array([0.8, 0.85, 1.0]) if rng.random() < 0.7 else np.array([1.0, 0.75, 0.9])
        cv2.circle(img, (int(px), int(py)), 1, tuple(float(v) for v in c * b), -1, cv2.LINE_AA)
    dust = np.exp(-(np.angle(np.exp(1j * (th - np.log(r / 0.05) / math.tan(math.radians(16)) - 0.45))) ** 2) / 0.02) * (r > 0.12) * (r < 0.8)
    img *= (1 - 0.45 * dust)[..., None]
    alpha = np.clip(np.max(img, 2) * 1.6, 0, 1) * (1 - np.clip((r - 0.85) / 0.15, 0, 1))
    return img.astype(np.float32), alpha.astype(np.float32)
GAL, GAL_A = _galaxy()

def put_galaxy(img, cx, cy, size, rot, tilt=0.5):
    S = GAL.shape[0]; M = cv2.getRotationMatrix2D((S / 2, S / 2), rot, 1.0)
    g = cv2.warpAffine(GAL, M, (S, S)); a = cv2.warpAffine(GAL_A, M, (S, S))
    w, h = int(size), max(2, int(size * tilt))
    g = cv2.resize(g, (w, h), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    x0, y0 = int(cx - w / 2), int(cy - h / 2); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    gs = g[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; as_ = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0][..., None]
    img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - as_ * 0.4) + gs

YY = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
def sky(t, seed=3, n=900):
    img = MG.stars(W, H, seed=seed, t=t, n=n) * 0.7
    img += np.array([0.03, 0.015, 0.09]) * (1 - YY) + np.array([0.02, 0.06, 0.08]) * YY ** 2
    return img
def to_im(img, bloom=0.5): return Image.fromarray(MG.post(img, bloom=bloom, grain=2.0)).convert("RGBA")

# ---------------------------------------------------------------- trees
def pine(d, x, y, h, col, k=1.0):
    """pine silhouette, base at (x, y), height h, grown by k."""
    if k <= 0.01: return
    h *= k; w = h * 0.42
    d.rectangle([x - h * 0.035, y - h * 0.16, x + h * 0.035, y], fill=col)
    for i, (yy, ww) in enumerate(((0.12, 1.0), (0.38, 0.78), (0.62, 0.55))):
        base = y - h * yy; top = y - h * (yy + 0.45 if i < 2 else 1.0)
        d.polygon([(x - w * ww, base), (x + w * ww, base), (x, top)], fill=col)

def forest(d, t, y_base, layers=((0.55, (24, 58, 52)), (0.8, (14, 38, 34)), (1.0, (6, 18, 18))), grow=None, seed=4, xshift=0.0):
    rng = np.random.default_rng(seed)
    for li, (sc, col) in enumerate(layers):
        n = int(14 / sc); xs = np.sort(rng.uniform(-60, W + 60, n)); hs = rng.uniform(170, 290, n) * sc
        yb = y_base - (len(layers) - 1 - li) * 55
        d.rectangle([0, yb - 4, W, H], fill=col + (255,))
        for i, (x, h) in enumerate(zip(xs, hs)):
            k = 1.0 if grow is None else back(min(1, max(0, (grow - (x / W) * 0.6 - li * 0.15) / 0.45)))
            pine(d, x + xshift * sc, yb, h, col + (255,), k)

def tree_icon(d, x, y, s, col):
    d.polygon([(x - s * 0.45, y), (x + s * 0.45, y), (x, y - s)], fill=col); d.rectangle([x - s * 0.08, y, x + s * 0.08, y + s * 0.2], fill=col)

def person(d, x, y, h, col, a=1.0):
    c = col + (int(255 * a),); r = h * 0.11
    d.ellipse([x - r, y - h, x + r, y - h + 2 * r], fill=c)
    d.rounded_rectangle([x - h * 0.15, y - h + 2.3 * r, x + h * 0.15, y - h * 0.38], int(h * 0.06), fill=c)
    d.rounded_rectangle([x - h * 0.14, y - h * 0.42, x - h * 0.02, y], int(h * 0.05), fill=c)
    d.rounded_rectangle([x + h * 0.02, y - h * 0.42, x + h * 0.14, y], int(h * 0.05), fill=c)

def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=col + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))

def fmt(n): return f"{n:,}".replace(",", " ")

# ---------------------------------------------------------------- scenes
def art(sc, t, L):
    if sc == 0:
        img = sky(t, 3)
        put_galaxy(img, 540, 760, 900, 8 * t, 0.52)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        forest(d, t, 1330, xshift=-12 * t)
        return im
    if sc == 1:
        z = 1.0 + 0.3 * ease(t / L)
        img = sky(t, 7, 1200)
        put_galaxy(img, 540, 860, 1000 * z, 8 * t + 20, 0.56 + 0.1 * ease(t / L))
        im = to_im(img, 0.6); d = ImageDraw.Draw(im, "RGBA")
        k = back(min(1, max(0, (t - 0.2) / 0.45)))
        if k > 0: d.text((540, 1250), f"100–400 {BN}", font=K.fnt(int(104 * (0.8 + 0.2 * min(1, k)))), fill=VIO + (int(255 * min(1, k)),),
                         anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 210))
        return im
    if sc == 2:
        img = sky(t, 11, 700); img *= 0.8
        im = to_im(img, 0.3); d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([720, 520, 840, 640], fill=(240, 236, 214, 230))
        forest(d, t, 1180, layers=((0.45, (34, 74, 64)), (0.7, (22, 56, 48)), (0.9, (12, 36, 32)), (1.15, (5, 18, 16))), grow=0.5 + t * 1.4, seed=9)
        k = ease((t - 0.25) / 0.7); n = int(3_040_000_000_000 * k) // 10 ** 9 * 10 ** 9
        f = K.fit(d, fmt(3_040_000_000_000), 92, W - 160)
        if k > 0: d.text((540, 1240), fmt(n), font=f, fill=PINE + (int(255 * min(1, k * 3)),), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 220))
        return im
    if sc == 3:
        img = sky(t, 13, 500) * 0.6
        im = to_im(img, 0.2); d = ImageDraw.Draw(im, "RGBA")
        sp = 30
        # stars: 40 dots (8x5)
        label(d, 220, 590, STARS_L, VIO, 44); label(d, 690, 590, TREES_L, PINE, 44)
        for i in range(40):
            a = ease((t - i * 0.006) / 0.2); x = 115 + (i % 7) * sp; y = 650 + (i // 7) * sp
            if a > 0: d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=VIO + (int(255 * a),))
        for i in range(304):
            a = ease((t - 0.3 - i * 0.0035) / 0.2); x = 455 + (i % 16) * sp; y = 650 + (i // 16) * sp
            if a > 0: d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=PINE + (int(255 * a),))
        label(d, 220, 870, f"400 {BN}", VIO, 46, ease((t - 0.2) / 0.3)); label(d, 690, 1250, f"3 040 {BN}", PINE, 50, ease((t - 1.3) / 0.3))
        k = back(min(1, max(0, (t - 1.5) / 0.4)))
        if k > 0: d.text((230, 1080), "×7,6" if LANG == "ru" else "×7.6", font=K.fnt(int(130 * (0.7 + 0.3 * min(1, k)))), fill=GOLD + (int(255 * min(1, k)),),
                         anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 220))
        return im
    if sc == 4:
        img = sky(t, 17, 400) * 0.5
        img += np.array([0.0, 0.05, 0.03]) * YY
        im = to_im(img, 0.2); d = ImageDraw.Draw(im, "RGBA")
        cols, rows, sp = 24, 19, 36; x0, y0 = 540 - (cols - 1) * sp / 2, 560
        cx, cy = 540, 560 + 9 * sp
        order = sorted([(i % cols, i // cols) for i in range(cols * rows)],
                       key=lambda p: (p[0] * sp + x0 - cx) ** 2 + (p[1] * sp + y0 - cy) ** 2)
        shown = 0
        for j, (c, r) in enumerate(order):
            x, y = x0 + c * sp, y0 + r * sp
            if abs(x - cx) < 70 and abs(y - cy) < 110: continue
            if shown >= 422: break
            shown += 1
            a = ease((t - 0.1 - shown * 0.0028) / 0.15)
            if a > 0: tree_icon(d, x, y + 14, 30, PINE + (int(255 * a),))
        d.rounded_rectangle([cx - 70, cy - 110, cx + 70, cy + 110], 24, fill=(10, 14, 24, 200))
        person(d, cx, cy + 90, 170, CREAM)
        k = min(1.0, ease((t - 0.1) / 1.2)); label(d, 540, 1300, fmt(int(422 * k)), GOLD, 80, 1, w="ExtraBold")
        return im
    if sc == 5:
        img = sky(t, 21, 600) * 0.7
        im = to_im(img, 0.2); d = ImageDraw.Draw(im, "RGBA")
        # THEN strip: full forest
        label(d, 90, 610, THEN, CREAM, 46, 1, "lm")
        d.rounded_rectangle([80, 650, 1000, 860], 24, fill=(14, 30, 28, 230))
        rng = np.random.default_rng(2)
        xs = np.linspace(110, 970, 30)
        for x in xs: pine(d, x + rng.uniform(-8, 8), 845, rng.uniform(140, 185), (70, 170, 100, 255))
        # NOW strip: trees vanish from the right down to 54 %
        k = ease((t - 0.4) / 1.2); cut = 110 + (970 - 110) * (1 - 0.46 * k)
        label(d, 90, 960, NOW, PINE, 46, 1, "lm")
        d.rounded_rectangle([80, 1000, 1000, 1210], 24, fill=(14, 30, 28, 230))
        rng = np.random.default_rng(2)
        for x in xs:
            h = rng.uniform(140, 185); xx = x + rng.uniform(-8, 8)
            if xx < cut: pine(d, xx, 1195, h, (70, 170, 100, 255))
            else: d.rectangle([xx - 7, 1180, xx + 7, 1195], fill=(110, 80, 60, 255))      # stumps
        if k > 0.05:
            d.line([cut + 14, 1010, cut + 14, 1200], fill=GOLD + (230,), width=5)
            label(d, (cut + 980) / 2 + 10, 1105, "−46 %", GOLD, 62, ease((t - 0.9) / 0.3), w="ExtraBold")
        return im

# ---------------------------------------------------------------- layout: scoreboard (top) + kicker/headline
def board(im, sc, t):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    y0, y1, xm = 120, 222, 540
    d.rounded_rectangle([60, y0, 1020, y1], 30, fill=(10, 10, 22, 235))
    d.rounded_rectangle([66, y0 + 6, xm - 8, y1 - 6], 26, fill=(58, 36, 104, 255))
    d.rounded_rectangle([xm + 8, y0 + 6, 1014, y1 - 6], 26, fill=(20, 72, 44, 255))
    im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im, "RGBA")
    cx, cy, r = 118, (y0 + y1) / 2, 28
    pts = [(cx + (r if i % 2 == 0 else r * 0.45) * math.cos(-math.pi / 2 + i * math.pi / 5),
            cy + (r if i % 2 == 0 else r * 0.45) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=VIO + (255,)); tree_icon(d, 962, cy + 16, 50, PINE + (255,))
    sv = "?" if sc == 0 else f"≤400 {BN}"; tv = "?" if sc < 2 else f"3 040 {BN}"
    f = K.fnt(48, "ExtraBold")
    d.text((160, cy), sv, font=f, fill=WHT + (255,), anchor="lm")
    d.text((920, cy), tv, font=f, fill=(GOLD if sc >= 2 else WHT) + (255,), anchor="rm")
    d.ellipse([xm - 34, cy - 34, xm + 34, cy + 34], fill=(10, 10, 22, 255))
    d.text((xm, cy), "VS", font=K.fnt(30, "ExtraBold"), fill=(255, 255, 255, 220), anchor="mm")
    return im

def head(im, l1, l2, t, instant=False):
    d = ImageDraw.Draw(im, "RGBA"); a = 1.0 if instant else ease(t / 0.2)
    f1 = K.fit(d, l1, 46, 900, "Bold"); f2 = K.fit(d, l2, 96, 940)
    w2 = d.textlength(l2, font=f2)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([540 - w2 / 2 - 40, 250, 540 + w2 / 2 + 40, 440], 26, fill=(6, 8, 16, int(150 * a)))
    im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im, "RGBA")
    d.text((540, 290), l1, font=f1, fill=GOLD + (int(255 * a),), anchor="mm")
    k = 1.0 if instant else ease((t - 0.08) / 0.25)
    d.text((540, 375 + (1 - k) * 14), l2, font=f2, fill=WHT + (int(255 * k),), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, int(180 * k)))
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.35)
    im = board(im, sc, t)
    im = head(im, *TXT[sc], t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 1000, col=(255, 70, 70), rot=-8)
    return K.chip(im, CHIP[sc], t, y=1372) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "TreesStars_EN" if LANG == "en" else "TreesStars_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "future"), seed=353, lang=LANG))
