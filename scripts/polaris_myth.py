"""Short «Думаешь, Полярная звезда — самая яркая? Миф» (RU/EN). myth_kit voice/mix, NEW left-aligned layout.
Facts (checked 15 Dec 2026): Polaris is only ~48th brightest star (EarthSky «Polaris, the present-day North Star»;
Sky & Telescope «Meet Polaris»: "about the 50th brightest"); Sirius is the brightest (mag −1.46 vs Polaris ~+2.0 →
~24× brighter, so "more than 20×"); Polaris sits within 1° of the north celestial pole, so the sky turns around it;
in about 12 000 years Vega will be the North Star (NASA APOD 2015-05-08, precession ~26 000 years).
Graphics: cairo — night sky with pine horizon, brightness leaderboard, Sirius vs Polaris glow, star trails around the pole,
precession circle Polaris→Vega, Big Dipper pointer stars.
usage: python3 polaris_myth.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import cairocffi as cairo

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
GOLD, ICE, PINK, WHT, VEGA = (255, 212, 96), (120, 220, 255), (255, 105, 190), (245, 248, 255), (170, 190, 255)
if LANG == "ru":
    LINES = [["Думаешь, Полярная звезда — самая яркая на небе?", "Это миф!"],
             "По яркости она лишь сорок восьмая.",
             "Самая яркая — Сириус. Он ярче больше чем в двадцать раз.",
             "Зато Полярная почти не двигается. Всё небо крутится вокруг неё.",
             "Но не навсегда. Через двенадцать тысяч лет полярной станет Вега.",
             "А ты найдёшь её по ковшу Большой Медведицы? Напиши!",
             "Подпишись — завтра новый миф о небе.",
             "Итак, вопрос:"]
    TXT = [("ДУМАЕШЬ, ПОЛЯРНАЯ —", "САМАЯ ЯРКАЯ?", GOLD), ("НА САМОМ ДЕЛЕ", "ЛИШЬ № 48", ICE), ("САМАЯ ЯРКАЯ —", "СИРИУС", ICE),
           ("ЕЁ СИЛА —", "ОНА НЕ ДВИЖЕТСЯ", GOLD), ("НО НЕ НАВСЕГДА:", "ЧЕРЕЗ 12 000 ЛЕТ", PINK), ("НАЙДИ ЕЁ", "ПО КОВШУ", GOLD)]
    CHIP = ["", "EarthSky: около 48-го места", "Сириус ярче Полярной в 20+ раз", "Она в пределах 1° от полюса мира",
            "NASA: ось Земли качается, как волчок", "Пиши в комментариях ↓"]
    STAMP_W = "МИФ"
    NAMES = ["Сириус", "Канопус", "Альфа Центавра", "Арктур", "Вега", "Полярная"]
    POL, SIR, VEG, POLE, YEARS, NOW = "ПОЛЯРНАЯ", "СИРИУС", "ВЕГА", "полюс мира", "лет", "сейчас"
else:
    LINES = [["Think the North Star is the brightest star in the sky?", "That's a myth!"],
             "It's only about the forty-eighth brightest.",
             "The brightest is Sirius. It's over twenty times brighter.",
             "But the North Star barely moves. The whole sky turns around it.",
             "Not forever, though. In twelve thousand years, Vega takes its place.",
             "Can you find it using the Big Dipper? Tell me below!",
             "Follow for a new sky myth tomorrow.",
             "Quick question:"]
    TXT = [("THINK THE NORTH STAR", "IS THE BRIGHTEST?", GOLD), ("ACTUALLY, IT'S", "ONLY #48", ICE), ("THE BRIGHTEST IS", "SIRIUS", ICE),
           ("ITS SUPERPOWER:", "IT DOESN'T MOVE", GOLD), ("BUT NOT FOREVER:", "IN 12,000 YEARS", PINK), ("FIND IT WITH", "THE BIG DIPPER", GOLD)]
    CHIP = ["", "EarthSky: about 48th brightest", "Sirius is 20+ times brighter", "It sits within 1° of the sky's pole",
            "NASA: Earth's axis wobbles like a top", "Tell me in the comments ↓"]
    STAMP_W = "MYTH"
    NAMES = ["Sirius", "Canopus", "Alpha Centauri", "Arcturus", "Vega", "North Star"]
    POL, SIR, VEG, POLE, YEARS, NOW = "NORTH STAR", "SIRIUS", "VEGA", "sky's pole", "years", "now"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

def mix(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
def c1(c): return tuple(x / 255 for x in c)

# ---------------------------------------------------------------- sky primitives
RNG = np.random.default_rng(15)
STARS = np.c_[RNG.uniform(-1500, 1500, 900), RNG.uniform(-1700, 1700, 900), RNG.uniform(0.5, 2.4, 900), RNG.uniform(0.15, 0.95, 900), RNG.uniform(0, 6.28, 900)]

def night(cr, top=(0.01, 0.02, 0.07), bot=(0.07, 0.10, 0.26)):
    K.vgrad(cr, top, bot)
    g = cairo.RadialGradient(820, 300, 0, 820, 300, 900); g.add_color_stop_rgba(0, 0.45, 0.25, 0.65, 0.14); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill()                       # faint nebula tint, varies palette

def starfield(cr, t, cx=540, cy=760, ang=0.0, a=1.0, trail=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    for x, y, r, al, ph in STARS:
        px, py = cx + x * ca - y * sa, cy + x * sa + y * ca
        if not (-20 < px < W + 20 and -20 < py < H + 20): continue
        tw = 0.75 + 0.25 * math.sin(t * 3 + ph)
        if trail > 0:
            rad = math.hypot(x, y); th0 = math.atan2(y, x) + ang
            cr.arc(cx, cy, rad, th0 - trail, th0); cr.set_source_rgba(0.75, 0.85, 1, al * 0.35 * a); cr.set_line_width(r * 0.9); cr.stroke()
        cr.arc(px, py, r, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, al * tw * a); cr.fill()

def star(cr, x, y, r, col, t, glow=1.0, spikes=True):
    col = c1(col)
    for rr, al in ((r * 9, 0.08), (r * 4.5, 0.22), (r * 2.2, 0.55)):
        K.glow(cr, x, y, rr * glow, col, al)
    if spikes:
        for k in range(4):
            an = k * math.pi / 2 + 0.785 * 0; L = r * (5.5 + 0.6 * math.sin(t * 4 + k)) * glow
            cr.move_to(x - math.cos(an) * L, y - math.sin(an) * L); cr.line_to(x + math.cos(an) * L, y + math.sin(an) * L)
            cr.set_source_rgba(*col, 0.45); cr.set_line_width(max(1.5, r * 0.25)); cr.stroke()
    cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source_rgb(*mix(col, (1, 1, 1), 0.7)); cr.fill()

def pines(cr, y=1500, col=(0.01, 0.015, 0.04)):
    cr.move_to(0, H); cr.line_to(0, y)
    r = np.random.default_rng(4); x = 0
    while x < W + 60:
        h = r.uniform(60, 190); w = r.uniform(40, 80)
        cr.line_to(x, y); cr.line_to(x + w / 2, y - h); cr.line_to(x + w, y); x += w * r.uniform(0.6, 1.0)
    cr.line_to(W, H); cr.close_path(); cr.set_source_rgb(*col); cr.fill()

def label(cr, x, y, txt, col, size=42, a=1.0, anchor="c"):
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(size); e = cr.text_extents(txt)
    x0 = x - e[4] / 2 if anchor == "c" else (x if anchor == "l" else x - e[4])
    cr.move_to(x0, y); cr.text_path(txt); cr.set_source_rgba(0, 0, 0, .75 * a); cr.set_line_width(8); cr.stroke_preserve()
    cr.set_source_rgba(*c1(col), a); cr.fill()

def ring(cr, x, y, r, col, a, t):
    cr.arc(x, y, r * (1 + 0.05 * math.sin(t * 6)), 0, 2 * math.pi); cr.set_source_rgba(*c1(col), a); cr.set_line_width(6); cr.stroke()

# ---------------------------------------------------------------- left-aligned headline (new layout vs centred myth_kit)
def headline(im, l1, l2, col, t, instant=False, x=70, y=170):
    d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease(t / 0.22); a2 = 1.0 if instant else ease((t - 0.1) / 0.28)
    f1 = K.fit(d, l1, 54, W - 230, "Bold"); f2 = K.fit(d, l2, 104, W - 220)
    w = max(d.textlength(l1, font=f1), d.textlength(l2, font=f2))
    bk = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(bk)
    bd.rounded_rectangle([x - 30, y - 30, x + w + 50, y + 200], 26, fill=(3, 5, 16, int(170 * max(a1, a2))))
    im = Image.alpha_composite(im, bk.filter(ImageFilter.GaussianBlur(16))); d = ImageDraw.Draw(im, "RGBA")
    bh = 190 * (1.0 if instant else ease(t / 0.3))
    d.rounded_rectangle([x - 22, y - 12, x - 10, y - 12 + bh], 6, fill=col + (255,))
    if a1 > 0: d.text((x + 14 - (1 - a1) * 30, y + 26), l1, font=f1, fill=K.WHITE + (int(255 * a1),), anchor="lm")
    if a2 > 0:
        d.text((x + 10 - (1 - a2) * 40, y + 120), l2, font=f2, fill=col + (int(255 * a2),), anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a2)))
    return im

def chip(im, text, t, x=70, y=1330):
    if not text: return im
    d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 0.35) / 0.3)
    if a <= 0: return im
    f = K.fit(d, text, 42, W - 260, "Bold"); w = d.textlength(text, font=f)
    d.rounded_rectangle([x - 10, y - 8, x + w + 46, y + 62], 31, fill=(8, 10, 22, int(205 * a)), outline=ICE + (int(110 * a),), width=2)
    d.text((x + 18, y + 27), text, font=f, fill=(255, 255, 255, int(255 * a)), anchor="lm")
    return im

# ---------------------------------------------------------------- scenes
PX, PY = 540, 700           # Polaris on screen in the sky scenes
def art(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, .1)
    if sc == 0:
        night(cr); starfield(cr, t, cx=PX, cy=PY, ang=0.012 * t)
        g = cairo.LinearGradient(0, 1300, W, 300); g.add_color_stop_rgba(0, 0.6, 0.65, 0.9, 0); g.add_color_stop_rgba(0.5, 0.6, 0.65, 0.9, 0.10); g.add_color_stop_rgba(1, 0.6, 0.65, 0.9, 0)
        cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill()                      # milky-way band
        star(cr, PX, PY, 15 + 2 * math.sin(t * 5), GOLD, t, 1.5 + 0.2 * ease(t / 0.4))
        ring(cr, PX, PY, 130, GOLD, 0.9, t); label(cr, PX, PY + 200, POL, GOLD, 52)
        pines(cr)
    elif sc == 1:
        night(cr, (0.01, 0.02, 0.06), (0.04, 0.06, 0.16)); starfield(cr, t, ang=0.4, a=0.5)
        rows = [(1, NAMES[0], 1.00), (2, NAMES[1], 0.88), (3, NAMES[2], 0.80), (4, NAMES[3], 0.75), (5, NAMES[4], 0.72), None, (48, NAMES[5], 0.26)]
        y0 = 560
        for i, r in enumerate(rows):
            a = ease((t - 0.08 * i) / 0.3); y = y0 + i * 118
            if r is None:
                for j in range(3):
                    cr.arc(300 + j * 40, y + 30, 7, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.6 * a); cr.fill()
                continue
            n, nm, v = r; hi = n == 48
            col = GOLD if hi else ICE
            cr.rectangle(70, y, 940, 92); cr.set_source_rgba(*(c1(col) if hi else (1, 1, 1)), (0.16 if hi else 0.06) * a); cr.fill()
            label(cr, 185, y + 62, f"№{n}" if LANG == "ru" else f"#{n}", col, 46, a, "r")
            label(cr, 210, y + 62, nm, WHT if not hi else GOLD, 44, a, "l")
            bw = 300 * v * ease((t - 0.08 * i - 0.1) / 0.5)
            cr.rectangle(980 - bw - 10, y + 30, bw, 32); cr.set_source_rgba(*c1(col), 0.9 * a); cr.fill()
        if t > 0.9:
            a = ease((t - 0.9) / 0.3); yy = y0 + 6 * 118
            cr.rectangle(60, yy - 10, 960, 112); cr.set_source_rgba(*c1(GOLD), 0.9 * a); cr.set_line_width(6 + 2 * math.sin(t * 6)); cr.stroke()
    elif sc == 2:
        night(cr); starfield(cr, t, ang=1.1, a=0.6)
        g = ease((t - 0.2) / 0.8)
        star(cr, 330, 860, 22 + 6 * g, (200, 230, 255), t, 1.0 + 0.5 * g)
        star(cr, 820, 900, 6, GOLD, t, 0.7, spikes=False)
        label(cr, 330, 1150, SIR, ICE, 50); label(cr, 820, 1150, POL, GOLD, 40)
        # brightness bars: 1 vs ~24
        for j in range(24):
            a = ease((t - 0.6 - j * 0.03) / 0.2)
            cr.rectangle(120 + (j % 12) * 34, 1210 + (j // 12) * 40, 26, 30); cr.set_source_rgba(*c1(ICE), 0.9 * a); cr.fill()
        cr.rectangle(760, 1210, 26, 30); cr.set_source_rgba(*c1(GOLD), 0.95); cr.fill()
    elif sc == 3:
        night(cr, (0.0, 0.01, 0.05), (0.05, 0.07, 0.2))
        tr = min(1.6, 0.05 + 1.5 * ease(t / (L * 0.85)))
        starfield(cr, t, cx=PX, cy=PY + 120, ang=0.35 * t, trail=tr)
        star(cr, PX, PY + 120, 9, GOLD, t, 1.1)
        label(cr, PX, PY + 270, POL, GOLD, 44)
        pines(cr)
    elif sc == 4:
        night(cr); starfield(cr, t, ang=2.0, a=0.5)
        cx, cy, R = 540, 900, 330
        cr.arc(cx, cy, R, 0, 2 * math.pi); cr.set_source_rgba(*c1(PINK), 0.55); cr.set_dash([14, 12]); cr.set_line_width(5); cr.stroke(); cr.set_dash([])
        a0 = -math.pi / 2 - 0.15; a1 = math.pi / 2 + 0.25        # Polaris near top, Vega near bottom of the precession circle
        star(cr, cx + R * math.cos(a0), cy + R * math.sin(a0), 8, GOLD, t, 0.8)
        star(cr, cx + R * math.cos(a1), cy + R * math.sin(a1), 13, VEGA, t, 1.0)
        label(cr, cx + R * math.cos(a0) + 150, cy + R * math.sin(a0) - 10, POL, GOLD, 34)
        label(cr, cx + R * math.cos(a1) - 120, cy + R * math.sin(a1) + 70, VEG, VEGA, 42)
        m = ease((t - 0.3) / (L * 0.75)); ap = a0 - (2 * math.pi - (a1 - a0)) * m     # pole marker travels along the circle
        # travelled arc
        cr.arc_negative(cx, cy, R, a0, ap) if m > 0.01 else None; cr.set_source_rgba(*c1(PINK), 0.95); cr.set_line_width(9); cr.stroke()
        px, py = cx + R * math.cos(ap), cy + R * math.sin(ap)
        K.glow(cr, px, py, 60, (1, 1, 1), 0.35)
        cr.move_to(px - 38, py); cr.line_to(px + 38, py); cr.move_to(px, py - 38); cr.line_to(px, py + 38)
        cr.set_source_rgba(1, 1, 1, 0.95); cr.set_line_width(7); cr.stroke()
        yrs = int(round(12000 * m / 100.0)) * 100
        label(cr, cx, cy + 20, f"{yrs:,}".replace(",", " " if LANG == "ru" else ",") + f" {YEARS}", WHT, 64)
        label(cr, cx, cy - 60, POLE, PINK, 34)
        # tiny spinning-top Earth axis
        tilt = 0.41; ang = -math.pi / 2 + tilt * math.sin(t * 2.2)
        cr.move_to(cx, cy + 140); cr.line_to(cx + 90 * math.cos(ang), cy + 140 + 90 * math.sin(ang)); cr.set_source_rgba(*c1(ICE), 0.9); cr.set_line_width(5); cr.stroke()
        cr.arc(cx, cy + 140, 34, 0, 2 * math.pi); cr.set_source_rgb(0.15, 0.4, 0.85); cr.fill()
    elif sc == 5:
        night(cr); starfield(cr, t, cx=PX, cy=PY, ang=0.0, a=0.55)
        # Big Dipper (schematic), pointer stars Merak->Dubhe line through to Polaris
        dip = [(250, 1250), (330, 1180), (420, 1150), (520, 1170), (560, 1270), (690, 1290), (720, 1150)]   # handle ... bowl
        dub, mer = dip[6], dip[5]
        n = ease(t / 0.8) * (len(dip) - 1)
        for i in range(len(dip) - 1):
            f = max(0, min(1, n - i))
            if f <= 0: continue
            x0, y0 = dip[i]; x1, y1 = dip[i + 1]
            cr.move_to(x0, y0); cr.line_to(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f); cr.set_source_rgba(*c1(ICE), 0.7); cr.set_line_width(4); cr.stroke()
        cr.move_to(*dip[3]); cr.line_to(*dip[6]); cr.set_source_rgba(*c1(ICE), 0.7 * ease((t - 0.8) / 0.2)); cr.stroke()
        for x, y in dip: star(cr, x, y, 6, (220, 235, 255), t, 0.6, spikes=False)
        g = ease((t - 1.0) / 1.0)
        tx, ty = mer[0] + 5 * (dub[0] - mer[0]), mer[1] + 5 * (dub[1] - mer[1])   # 5x the pointer gap
        cr.move_to(*mer); cr.line_to(mer[0] + (tx - mer[0]) * g, mer[1] + (ty - mer[1]) * g)
        cr.set_source_rgba(*c1(GOLD), 0.95); cr.set_dash([18, 10]); cr.set_line_width(6); cr.stroke(); cr.set_dash([])
        star(cr, tx, ty, 9, GOLD, t, 0.4 + 0.8 * g);
        if g > 0.95: ring(cr, tx, ty, 80, GOLD, 0.9, t); label(cr, tx - 250, ty + 15, POL, GOLD, 44)
        pines(cr, 1520)
    return K.to_pil(s)

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.4)
    l1, l2, col = TXT[sc]
    im = headline(im, l1, l2, col, t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 1130, rot=-10)
    return chip(im, CHIP[sc], t, y=430)

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = 0.0 if (sc == 0 and kk == 0) else D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "Polaris_EN" if LANG == "en" else "Polaris_RU", NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "trap"), seed=271, lang=LANG))
