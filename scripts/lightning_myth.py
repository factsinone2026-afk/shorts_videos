"""Short «Думаешь, молния не бьёт дважды в одно место? Миф» (RU). myth_kit voice/mix.
Facts: Empire State Building is hit ~25 times a year on average (NWS via NYC.gov; Uman ~20–25; NASA/NOAA ~23); once
8 strikes in 24 minutes (NYC.gov); lightning often strikes tall, pointed, isolated objects repeatedly (NASA SVS);
park ranger Roy Sullivan was struck 7 times and survived (Guinness, CS Monitor). Safety: avoid tall isolated trees.
Graphics: cairo night storm — procedural clouds, rain, art-deco tower silhouette, fractal lightning with glow & flash.
usage: python3 lightning_myth.py OUTDIR   (PREVIEW=1 -> stills)"""
import sys, os, math, numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import cairocffi as cairo

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
ELEC, GOLD, RED, CYAN = (150, 200, 255), (255, 196, 64), (235, 60, 55), (90, 220, 255)
LINES = [["Молния не бьёт дважды в одно место?", "Ещё как бьёт!"],
         "В один нью-йоркский небоскрёб она бьёт около двадцати пяти раз в год.",
         "А однажды — восемь ударов за двадцать четыре минуты!",
         "Молния ищет самое высокое и острое место.",
         ["В смотрителя парка Роя Салливана молния ударила семь раз.", "И он выжил!"],
         "Поэтому в грозу не стой под высоким деревом.",
         "Какой миф о погоде разобрать дальше? Напиши!",
         "Подпишись — завтра новый факт.",
         "Итак, вопрос:"]
TXT = [("МОЛНИЯ НЕ БЬЁТ", "ДВАЖДЫ?", CYAN), ("ДОКАЗАТЕЛЬСТВО 1:", "≈ 25 УДАРОВ В ГОД", CYAN), ("РЕКОРД ОДНОЙ ГРОЗЫ:", "8 УДАРОВ ЗА 24 МИН", GOLD),
       ("ПОЧЕМУ?", "ВЫСОКОЕ — ПЕРВЫМ", CYAN), ("ДОКАЗАТЕЛЬСТВО 2:", "7 УДАРОВ — 1 ЧЕЛОВЕК", GOLD), ("В ГРОЗУ", "НЕ СТОЙ ПОД ДЕРЕВОМ", RED),
       ("КАКОЙ МИФ", "РАЗОБРАТЬ ДАЛЬШЕ?", GOLD)]
CHIP = ["", "Эмпайр-стейт-билдинг · метеослужба США", "Данные Нью-Йорка, NYC.gov", "NASA: высокие объекты — чаще",
        "Рекорд Гиннесса · Рой Салливан", "Молния бьёт в высокое и одинокое", "Пиши в комментариях ↓"]
LANG = os.environ.get("LANG_", "ru")
if LANG == "en":
    LINES = [["Lightning never strikes twice?", "Oh, it does!"],
         "The Empire State Building gets hit about twenty-five times a year.",
         "Once, it was hit eight times in twenty-four minutes!",
         "Lightning goes for the tallest, pointiest spot.",
         ["Park ranger Roy Sullivan was struck seven times.", "And he survived!"],
         "So never shelter under a tall tree in a storm.",
         "Which weather myth should I bust next? Comment below!",
         "Follow for a new fact every day.",
         "Quick question:"]
    TXT = [("LIGHTNING NEVER", "STRIKES TWICE?", CYAN), ("PROOF 1:", "≈ 25 HITS A YEAR", CYAN), ("ONE STORM RECORD:", "8 HITS IN 24 MIN", GOLD),
       ("WHY?", "TALLEST GOES FIRST", CYAN), ("PROOF 2:", "7 STRIKES, 1 MAN", GOLD), ("IN A STORM", "AVOID TALL TREES", RED),
       ("WHICH MYTH", "IS NEXT?", GOLD)]
    CHIP = ["", "Empire State Building · NWS", "NYC.gov data", "NASA: tall objects get hit more", "Guinness record · Roy Sullivan",
        "Lightning hits tall, lone things", "Tell me in the comments ↓"]
NS = 7
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
MYTH_WORD = "МИФ" if LANG == "ru" else "MYTH"
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

# ------------------------------------------------------------------ static layers
def clouds_img(seed):
    r = np.random.default_rng(seed); acc = np.zeros((240, 135), np.float32)
    for o in range(6):
        n = r.random((3 * 2 ** o, 2 * 2 ** o)).astype(np.float32)
        acc += cv2.resize(n, (135, 240), interpolation=cv2.INTER_CUBIC) / 2 ** o
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    yy = np.linspace(0, 1, 240)[:, None]; dens = np.clip((acc - 0.35) * 2.2, 0, 1) * np.clip(1.25 - yy * 1.9, 0, 1)
    dens = cv2.resize(dens, (W, H), interpolation=cv2.INTER_CUBIC); dens = cv2.GaussianBlur(dens, (0, 0), 6)
    return np.clip(dens, 0, 1)
CL = clouds_img(5)
def sky(t, flash=0.0, hue=(0.05, 0.06, 0.16)):
    yy = np.linspace(0, 1, H)[:, None, None]
    base = np.array(hue)[None, None, :] * (1 - yy) + np.array((0.01, 0.01, 0.03))[None, None, :] * yy
    base = np.repeat(base, W, axis=1)
    shift = int(t * 12) % W; cl = np.roll(CL, shift, axis=1)[..., None]
    cc = np.array((0.16, 0.17, 0.26)) + flash * np.array((0.55, 0.6, 0.75))
    img = base * (1 - cl * 0.9) + cc * cl
    img = img + flash * 0.12
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)
def to_surface(rgb):
    a = np.dstack([rgb[..., 2], rgb[..., 1], rgb[..., 0], np.full(rgb.shape[:2], 255, np.uint8)]).copy()
    s = cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4)
    return s, a

def bolt_pts(x0, y0, x1, y1, seed, rough=0.22, depth=7):
    r = np.random.default_rng(seed); pts = [(x0, y0), (x1, y1)]
    for d in range(depth):
        new = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; L = math.dist(a, b)
            nx, ny = -(b[1] - a[1]) / (L + 1e-6), (b[0] - a[0]) / (L + 1e-6); off = r.normal(0, rough * L / 2)
            new += [(mx + nx * off, my + ny * off), b]
        pts = new
    return pts
def bolt(cr, x0, y0, x1, y1, seed, a=1.0, prog=1.0, width=7, branches=3):
    pts = bolt_pts(x0, y0, x1, y1, seed); n = max(2, int(len(pts) * prog)); pts = pts[:n]
    r = np.random.default_rng(seed + 99)
    paths = [pts]
    for _ in range(branches):
        i = int(r.integers(len(pts) // 5, max(len(pts) // 5 + 1, len(pts) * 3 // 4)))
        if i >= len(pts): continue
        bx, by = pts[i]; ang = r.uniform(-1.2, 1.2) + math.pi / 2; L = r.uniform(120, 300)
        paths.append(bolt_pts(bx, by, bx + math.cos(ang) * L * (1 if r.random() > .5 else -1), by + math.sin(ang) * L, seed + i, 0.3, 5))
    for w_, al, col in ((width * 7, 0.08, (0.5, 0.6, 1)), (width * 3, 0.25, (0.65, 0.78, 1)), (width, 1.0, (0.97, 0.98, 1))):
        for j, p in enumerate(paths):
            cr.move_to(*p[0])
            for q in p[1:]: cr.line_to(*q)
            cr.set_source_rgba(*col, al * a * (1 if j == 0 else 0.6)); cr.set_line_width(w_ * (1 if j == 0 else 0.45)); cr.set_line_join(1); cr.stroke()

TOWER_X, GROUND = 540, 1520
def tower(cr, x=TOWER_X, base=GROUND, s=0.86, lit=0.0):
    """art-deco skyscraper silhouette with setbacks and a spire; returns spire tip."""
    steps = [(150, 0, 520), (115, 520, 700), (85, 700, 860), (55, 860, 960), (30, 960, 1020), (14, 1020, 1120)]
    for hw, y0, y1 in steps:
        cr.rectangle(x - hw * s, base - y1 * s, 2 * hw * s, (y1 - y0) * s)
    cr.set_source_rgb(0.03 + lit * 0.3, 0.035 + lit * 0.3, 0.06 + lit * 0.35); cr.fill()
    r = np.random.default_rng(3)
    for hw, y0, y1 in steps[:3]:
        for yy in range(int(y0) + 20, int(y1) - 10, 26):
            for xx in range(int(-hw) + 16, int(hw) - 10, 22):
                if r.random() < 0.35:
                    cr.rectangle(x + xx * s, base - yy * s, 8 * s, 12 * s); cr.set_source_rgba(1, 0.85, 0.5, 0.55); cr.fill()
    cr.move_to(x, base - 1220 * s); cr.line_to(x, base - 1120 * s); cr.set_source_rgb(0.05, 0.05, 0.08); cr.set_line_width(8 * s); cr.stroke()
    return x, base - 1220 * s
def skyline(cr, seed=7, lit=0.0):
    r = np.random.default_rng(seed); x = -20
    while x < W + 20:
        w = r.uniform(60, 140); h = r.uniform(120, 420)
        if abs(x + w / 2 - TOWER_X) > 190:
            cr.rectangle(x, GROUND - h, w, h + 400)
        x += w + r.uniform(2, 14)
    cr.set_source_rgb(0.02 + lit * 0.2, 0.025 + lit * 0.2, 0.045 + lit * 0.25); cr.fill()
    cr.rectangle(0, GROUND, W, H - GROUND); cr.set_source_rgb(0.01, 0.01, 0.02); cr.fill()
def rain(cr, t, a=0.35):
    r = np.random.default_rng(11)
    for _ in range(170):
        x, y, L = r.uniform(-100, W), r.uniform(0, H), r.uniform(30, 70); sp = r.uniform(1400, 2200)
        y = (y + sp * t) % (H + 100) - 100; x2 = x + (y % 400) * 0.0
        cr.move_to(x, y); cr.line_to(x - L * 0.25, y + L); cr.set_source_rgba(0.7, 0.8, 1, a * r.uniform(0.3, 1)); cr.set_line_width(2); cr.stroke()

def strike_env(t, times, dur=0.22):
    """flash amount from strikes at given times (double-flicker)."""
    f = 0.0
    for t0 in times:
        dt = t - t0
        if 0 <= dt < dur: f = max(f, (1 - dt / dur) * (0.7 + 0.3 * math.sin(dt * 90)))
    return f

def ranger(cr, x, base, h, col, a=1.0):
    cr.save(); cr.translate(x, base); cr.set_source_rgba(*col, a)
    for sx in (-1, 1): cr.rectangle(sx * 0.05 * h - 0.035 * h, -0.48 * h, 0.07 * h, 0.48 * h); cr.fill()
    cr.move_to(-0.13 * h, -0.80 * h); cr.line_to(-0.11 * h, -0.45 * h); cr.line_to(0.11 * h, -0.45 * h); cr.line_to(0.13 * h, -0.80 * h); cr.close_path(); cr.fill()
    cr.set_line_width(0.05 * h); cr.set_line_cap(1)
    for sx in (-1, 1): cr.move_to(sx * 0.12 * h, -0.78 * h); cr.line_to(sx * 0.15 * h, -0.5 * h); cr.stroke()
    cr.arc(0, -0.88 * h, 0.065 * h, 0, 2 * math.pi); cr.fill()
    cr.save(); cr.translate(0, -0.945 * h); cr.scale(1, 0.25); cr.arc(0, 0, 0.16 * h, 0, 2 * math.pi); cr.restore(); cr.fill()   # wide brim
    cr.move_to(-0.07 * h, -0.95 * h); cr.line_to(-0.05 * h, -1.02 * h); cr.line_to(0.05 * h, -1.02 * h); cr.line_to(0.07 * h, -0.95 * h); cr.fill()
    cr.restore()
def tree(cr, x, base, h, col):
    cr.set_source_rgb(*col); cr.rectangle(x - 0.04 * h, base - 0.35 * h, 0.08 * h, 0.35 * h); cr.fill()
    for i, (dy, rr) in enumerate(((0.45, 0.30), (0.65, 0.26), (0.82, 0.18))):
        cr.arc(x + (i - 1) * 0.04 * h, base - dy * h, rr * h, 0, 2 * math.pi); cr.fill()
    return x, base - 0.98 * h
def clockface(cr, x, y, R, frac, col=(1, 0.8, 0.3)):
    cr.arc(x, y, R, 0, 2 * math.pi); cr.set_source_rgba(0.05, 0.06, 0.1, 0.85); cr.fill_preserve(); cr.set_source_rgba(*col, 0.9); cr.set_line_width(8); cr.stroke()
    cr.move_to(x, y); cr.arc(x, y, R - 14, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac); cr.close_path(); cr.set_source_rgba(*col, 0.35); cr.fill()
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(R * 0.42); txt = f"{int(round(24 * frac))} " + ("мин" if LANG == "ru" else "min")
    e = cr.text_extents(txt); cr.move_to(x - e[4] / 2, y + e[3] / 2); cr.set_source_rgb(1, 1, 1); cr.show_text(txt)
def big_count(cr, x, y, txt, size, col, a=1.0):
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(size); e = cr.text_extents(txt)
    cr.move_to(x - e[4] / 2, y); cr.text_path(txt); cr.set_source_rgba(0, 0, 0, 0.6 * a); cr.set_line_width(10); cr.stroke_preserve()
    cr.set_source_rgba(*col, a); cr.fill()

STRIKES = {0: [0.0, 1.9], 1: [0.25, 0.9, 1.5, 2.1, 2.7, 3.3], 2: [], 3: [1.1], 4: [], 5: [0.9], 6: [0.6]}
def art(sc, t, L):
    k = t / max(L, 0.1)
    if sc == 2: times = [0.3 + i * (L - 0.6) / 8 for i in range(8)]
    else: times = STRIKES[sc]
    fl = strike_env(t, times)
    if sc == 0 and t < 0.25: fl = max(fl, 0.55)            # first frame: bolt visible, sky lit
    s, buf = to_surface(sky(t, fl, (0.06, 0.06, 0.18) if sc != 5 else (0.05, 0.09, 0.08)))
    cr = cairo.Context(s)
    on = [t0 for t0 in times if 0 <= t - t0 < 0.22]
    if sc in (0, 1, 2):
        skyline(cr, lit=fl); tip = tower(cr, lit=fl * 0.6); rain(cr, t)
        for j, t0 in enumerate(on):
            bolt(cr, tip[0] + (-160 if j % 2 else 140), 420, tip[0], tip[1], seed=int(t0 * 100) + sc * 7, a=1 - (t - t0) / 0.22 * 0.5)
        if sc == 0 and t < 0.25: bolt(cr, tip[0] - 120, 420, tip[0], tip[1], seed=5)
        if sc == 1:
            n = sum(1 for t0 in times if t >= t0); cnt = int(round(25 * min(1, n / len(times)))) if n else 0
            big_count(cr, 210, 760, f"×{cnt}", 150, (0.6, 0.85, 1))
        if sc == 2:
            n = sum(1 for t0 in times if t >= t0); clockface(cr, 880, 1170, 110, min(1, k * 1.05))
            for i in range(8):
                xx = 90 + i * 62; cr.move_to(xx, 1130); cr.line_to(xx - 18, 1190); cr.line_to(xx + 4, 1190); cr.line_to(xx - 14, 1250)
                cr.set_source_rgba(1, 0.85, 0.3, 1 if i < n else 0.18); cr.set_line_width(9); cr.set_line_join(1); cr.stroke()
    elif sc == 3:
        cr.rectangle(0, GROUND, W, H - GROUND); cr.set_source_rgb(0.02, 0.03, 0.03); cr.fill()
        for hx, hh in ((170, 110), (300, 90), (860, 120)):
            cr.rectangle(hx - 60, GROUND - hh, 120, hh); cr.set_source_rgb(0.05, 0.05, 0.08); cr.fill()
            cr.move_to(hx - 75, GROUND - hh); cr.line_to(hx, GROUND - hh - 60); cr.line_to(hx + 75, GROUND - hh); cr.fill()
        tree(cr, 700, GROUND, 260, (0.07, 0.16, 0.08))
        tip = tower(cr, 480, GROUND, 0.75, lit=fl * 0.6); rain(cr, t, 0.25)
        g = ease(k / 0.45)               # stepped leaders reaching down; the tallest wins
        for j, (tx, ty) in enumerate(((170, GROUND - 250), (700, GROUND - 260), tip)):
            bolt(cr, 540 + (j - 1) * 60, 420, tx, ty, seed=40 + j, a=0.45 if j < 2 else 0.9, prog=min(1, g * (0.7 if j < 2 else 1.0)), width=4, branches=1)
        if t >= 1.1:
            K.glow(cr, tip[0], tip[1], 160, (0.6, 0.8, 1), 0.7 * (1 - ease((t - 1.1) / 0.8)))
            cr.arc(tip[0], tip[1], 40, 0, 2 * math.pi); cr.set_source_rgba(1, 0.85, 0.3, 0.9); cr.set_line_width(6); cr.stroke()
    elif sc == 4:
        cr.rectangle(0, GROUND, W, H - GROUND); cr.set_source_rgb(0.02, 0.03, 0.03); cr.fill(); rain(cr, t, 0.25)
        K.glow(cr, 540, 1150, 420, (1, 0.8, 0.3), 0.18)
        ranger(cr, 540, GROUND, 640, (0.95, 0.75, 0.3))
        n = min(7, int(t / max(0.2, (L * 0.75) / 7)) + 1)
        for i in range(7):
            ang = math.pi * (0.95 + i / 6 * 1.1); xx = 540 + math.cos(ang) * 400; yy = 1120 + math.sin(ang) * 420
            if i < n:
                cr.move_to(xx, yy - 45); cr.line_to(xx - 22, yy + 5); cr.line_to(xx + 6, yy + 5); cr.line_to(xx - 16, yy + 55)
                cr.set_source_rgba(1, 0.85, 0.3, 1); cr.set_line_width(10); cr.set_line_join(1); cr.stroke()
        big_count(cr, 540, 640, f"{n} / 7", 130, (1, 0.85, 0.3))
    elif sc == 5:
        cr.rectangle(0, GROUND, W, H - GROUND); cr.set_source_rgb(0.02, 0.03, 0.03); cr.fill()
        tip = tree(cr, 540, GROUND, 760, (0.07, 0.16, 0.08)); rain(cr, t, 0.3)
        for t0 in on: bolt(cr, 380, 420, tip[0], tip[1], seed=77, a=1 - (t - t0) / 0.22 * 0.5)
        ranger(cr, 820, GROUND, 330, (0.3, 0.35, 0.45))
        g = ease((t - 1.2) / 0.3)
        if g > 0:          # red cross over "standing under the tree"
            cr.move_to(700, 1220); cr.line_to(940, 1460); cr.move_to(940, 1220); cr.line_to(700, 1460)
            cr.set_source_rgba(1, 0.25, 0.2, g); cr.set_line_width(18); cr.set_line_cap(1); cr.stroke()
    elif sc == 6:
        skyline(cr, lit=fl); tip = tower(cr, lit=fl * 0.6); rain(cr, t)
        for t0 in on: bolt(cr, tip[0] + 150, 420, tip[0], tip[1], seed=91)
        big_count(cr, 860, 760, "?", 200, (1, 0.85, 0.3), 0.8 + 0.2 * math.sin(t * 4))
    s.flush(); im = Image.fromarray(buf[..., [2, 1, 0, 3]].copy(), "RGBA")
    return K.vignette(im, 0.45)

def draw(sc, t, L):
    im = art(sc, t, L); l1, l2, col = TXT[sc]
    im = K.headline(im, l1, l2, col, t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, MYTH_WORD, t - MYTH_T, 540, 1000)
    return K.chip(im, CHIP[sc], t, y=1385)

if os.environ.get("PREVIEW"):
    TT = {0: 0.05, 1: 0.95, 2: 2.0, 3: 1.25, 4: 3.0, 5: 1.6, 6: 0.65}
    for sc in range(NS):
        tt = TT[sc]
        if sc == 0 and os.environ.get("T0"): tt = float(os.environ["T0"])
        draw(sc, min(tt, D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "Lightning_EN" if LANG == "en" else "Molniya_RU", NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "trap"), seed=233, lang=LANG))
