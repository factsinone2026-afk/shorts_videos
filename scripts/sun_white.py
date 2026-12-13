"""Short «Думаешь, Солнце жёлтое? Миф» (RU/EN). myth_kit voice/mix.
Facts (checked 13 Dec 2026): sunlight mixes all visible colours -> white; above the atmosphere (ISS) the Sun looks white
(NASA, Lou Mayo «What color is the Sun?», eclipse2017.nasa.gov); air scatters blue light more (Rayleigh) -> sky blue,
Sun looks yellowish, red at sunset (longer path); white paper in sunlight looks white, not yellow (Scientific American).
Graphics: cairo — glowing Sun, ISS over Earth limb (procedural Earth sprite), light beam losing blue, sunset, paper test.
usage: python3 sun_white.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import planet_sprites as P
import cairocffi as cairo

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
GOLD, RED, CYAN, WHT, ORANGE = (255, 196, 64), (255, 80, 70), (110, 210, 255), (245, 248, 255), (255, 150, 40)
if LANG == "ru":
    LINES = [["Думаешь, Солнце жёлтое?", "Это миф!"],
             "На самом деле Солнце — белое.",
             "Таким его видят с космической станции.",
             "Жёлтым его делает воздух: он рассеивает синий свет.",
             "Поэтому небо голубое, а закат — красный.",
             ["Проверь сам: белый лист на солнце — белый.", "Если бы свет был жёлтым, лист бы пожелтел!"],
             "А какого цвета закат на Марсе? Напиши!",
             "Подпишись — завтра новый факт.",
             "Итак, вопрос:"]
    TXT = [("ДУМАЕШЬ,", "СОЛНЦЕ ЖЁЛТОЕ?", GOLD), ("НА САМОМ ДЕЛЕ", "СОЛНЦЕ БЕЛОЕ", WHT), ("ДОКАЗАТЕЛЬСТВО 1:", "ВИД С ОРБИТЫ", CYAN),
           ("ПОЧЕМУ ЖЁЛТОЕ?", "ВОЗДУХ КРАДЁТ СИНИЙ", CYAN), ("ПОЭТОМУ", "ЗАКАТ КРАСНЫЙ", ORANGE), ("ДОКАЗАТЕЛЬСТВО 2:", "БЕЛЫЙ ЛИСТ — БЕЛЫЙ", GOLD),
           ("КАКОГО ЦВЕТА", "ЗАКАТ НА МАРСЕ?", GOLD)]
    CHIP = ["", "Свет Солнца — смесь всех цветов", "NASA: над атмосферой Солнце белое", "Синий рассеивается сильнее всего",
            "Вечером свет идёт сквозь толщу воздуха", "Scientific American", "Пиши в комментариях ↓"]
    STAMP_W, ISS_L, EARTH_L, NOON, EVE = "МИФ", "МКС", "ЗЕМЛЯ", "днём", "вечером"
else:
    LINES = [["You think the Sun is yellow?", "That's a myth!"],
             "The Sun is actually white.",
             "That's how astronauts see it from the space station.",
             "Our air makes it look yellow by scattering blue light.",
             "That's why the sky is blue and sunsets are red.",
             ["Try it: white paper in sunlight looks white.", "If sunlight were yellow, the paper would be too!"],
             "So what color is a sunset on Mars? Comment below!",
             "Follow for a new fact every day.",
             "Quick question:"]
    TXT = [("YOU THINK", "THE SUN IS YELLOW?", GOLD), ("ACTUALLY,", "THE SUN IS WHITE", WHT), ("PROOF 1:", "THE VIEW FROM ORBIT", CYAN),
           ("WHY YELLOW?", "AIR STEALS THE BLUE", CYAN), ("THAT'S WHY", "SUNSETS ARE RED", ORANGE), ("PROOF 2:", "WHITE PAPER STAYS WHITE", GOLD),
           ("WHAT COLOR IS", "A SUNSET ON MARS?", GOLD)]
    CHIP = ["", "Sunlight is a mix of all colors", "NASA: above the air, the Sun is white", "Blue light scatters the most",
            "At sunset light crosses much more air", "Scientific American", "Tell me in the comments ↓"]
    STAMP_W, ISS_L, EARTH_L, NOON, EVE = "MYTH", "ISS", "EARTH", "noon", "sunset"
NS = 7
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

def mix(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
SUN_Y = (1.0, 0.86, 0.32); SUN_W = (1.0, 1.0, 1.0); SUN_R = (1.0, 0.42, 0.18)

def sun(cr, x, y, r, col, t, rays=1.0, glow=1.0):
    for rr, a in ((r * 4.2, 0.10), (r * 2.6, 0.20), (r * 1.6, 0.45)):
        g = cairo.RadialGradient(x, y, r * 0.8, x, y, rr); g.add_color_stop_rgba(0, *col, a * glow); g.add_color_stop_rgba(1, *col, 0)
        cr.arc(x, y, rr, 0, 2 * math.pi); cr.set_source(g); cr.fill()
    if rays > 0:
        for i in range(14):
            ang = i / 14 * 2 * math.pi + t * 0.12; L = r * (1.9 + 0.25 * math.sin(t * 3 + i * 1.7))
            cr.move_to(x + math.cos(ang - 0.05) * r * 1.05, y + math.sin(ang - 0.05) * r * 1.05)
            cr.line_to(x + math.cos(ang) * L, y + math.sin(ang) * L)
            cr.line_to(x + math.cos(ang + 0.05) * r * 1.05, y + math.sin(ang + 0.05) * r * 1.05); cr.close_path()
            cr.set_source_rgba(*col, 0.22 * rays); cr.fill()
    g = cairo.RadialGradient(x - r * 0.2, y - r * 0.2, 0, x, y, r)
    g.add_color_stop_rgb(0, *mix(col, (1, 1, 1), 0.6)); g.add_color_stop_rgb(1, *col)
    cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source(g); cr.fill()

def sky(cr, top, bot):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot); cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill()

def hills(cr, col, y=1430):
    cr.move_to(0, H); cr.line_to(0, y)
    for i in range(0, W + 41, 40): cr.line_to(i, y - 30 * math.sin(i / 170) - 18 * math.sin(i / 63 + 1))
    cr.line_to(W, H); cr.close_path(); cr.set_source_rgb(*col); cr.fill()

def stars(cr, seed=3, a=1.0):
    r = np.random.default_rng(seed)
    for _ in range(260):
        cr.arc(r.uniform(0, W), r.uniform(0, H), r.uniform(0.6, 2.2), 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, a * r.uniform(0.2, 0.9)); cr.fill()

EARTH_SP = P.sprite("earth", 1500, (0.3, 0.6, 0.74), rot=0.0)
def iss(cr, x, y, s, ang=-0.12):
    cr.save(); cr.translate(x, y); cr.rotate(ang); cr.scale(s, s)
    cr.rectangle(-230, -6, 460, 12); cr.set_source_rgb(.75, .76, .8); cr.fill()                 # truss
    for px in (-210, -150, 150, 210):
        for py in (-1, 1):
            cr.rectangle(px - 24, py * 14 if py > 0 else -14 - 110, 48, 110); cr.set_source_rgb(.62, .45, .12); cr.fill_preserve()
            cr.set_source_rgba(1, .9, .6, .5); cr.set_line_width(2); cr.stroke()
    cr.rectangle(-40, -22, 80, 44); cr.set_source_rgb(.88, .88, .9); cr.fill()
    cr.rectangle(-16, -60, 32, 120); cr.set_source_rgb(.82, .82, .86); cr.fill()
    cr.restore()

def name(cr, x, y, txt, col, size=44, a=1.0):
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(size); e = cr.text_extents(txt)
    cr.move_to(x - e[4] / 2, y); cr.text_path(txt); cr.set_source_rgba(0, 0, 0, .7 * a); cr.set_line_width(8); cr.stroke_preserve()
    cr.set_source_rgba(*[c / 255 for c in col], a); cr.fill()

SPEC = [(0.55, 0.2, 1.0), (0.2, 0.45, 1.0), (0.2, 0.85, 1.0), (0.3, 0.95, 0.35), (1.0, 0.95, 0.25), (1.0, 0.6, 0.15), (1.0, 0.25, 0.2)]

def art(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, .1)
    if sc == 0:
        sky(cr, (0.16, 0.45, 0.85), (0.55, 0.78, 0.98)); sun(cr, 540, 860, 190, SUN_Y, t); hills(cr, (0.22, 0.5, 0.25))
    elif sc == 1:
        g = ease((t - 0.2) / 1.2)
        sky(cr, mix((0.16, 0.45, 0.85), (0.01, 0.01, 0.03), g), mix((0.55, 0.78, 0.98), (0.02, 0.02, 0.06), g))
        stars(cr, 3, g); sun(cr, 540, 880, 200, mix(SUN_Y, SUN_W, g), t)
        cr.rectangle(0, 1430 + 600 * g, W, H); hills(cr, mix((0.22, 0.5, 0.25), (0.02, 0.02, 0.04), g), 1430 + 520 * g)
    elif sc == 2:
        sky(cr, (0.0, 0.0, 0.02), (0.01, 0.01, 0.04)); stars(cr, 5, 0.8)
        sun(cr, 800, 640, 110, SUN_W, t)
        s.flush(); im = K.to_pil(s); sp, (cx, cy) = EARTH_SP
        im.alpha_composite(sp, (int(540 - cx - 150), int(1480 + 1500 - cy)))
        s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c2 = cairo.Context(s2)
        iss(c2, 400 + t * 18, 1010, 1.0); name(c2, 400 + t * 18, 1175, ISS_L, (230, 235, 245), 44)
        im.alpha_composite(K.to_pil(s2)); return im
    elif sc == 3:
        g = ease((t - 0.3) / 1.6)
        sky(cr, mix((0.02, 0.03, 0.08), (0.12, 0.38, 0.82), g), mix((0.03, 0.04, 0.10), (0.5, 0.74, 0.97), g))
        sun(cr, 140, 560, 85, SUN_W, t, 0.6)
        # atmosphere band
        cr.rectangle(0, 900, W, 400); cr.set_source_rgba(0.6, 0.8, 1, 0.08); cr.fill()
        x0, y0, x1, y1 = 200, 620, 860, 1440
        for i, c in enumerate(SPEC):
            off = (i - 3) * 7
            yb = 900 + (i * 23) % 140 if i <= 2 else None
            if i <= 2:      # blue/violet scatter off at the air band
                xs = x0 + (x1 - x0) * (900 - y0) / (y1 - y0); ys = 900 + i * 40
                cr.move_to(x0 + off, y0); cr.line_to(xs + off, ys); cr.set_source_rgba(*c, 0.95); cr.set_line_width(9); cr.stroke()
                for j in range(4):
                    a2 = ease((t - 0.3 - j * 0.15) / 0.8); ang = -2.4 + j * 0.9 + i * 0.25
                    cr.move_to(xs + off, ys); cr.line_to(xs + off + math.cos(ang) * 320 * a2, ys + math.sin(ang) * 320 * a2)
                    cr.set_source_rgba(*c, 0.75 * a2); cr.set_line_width(6); cr.stroke()
            else:
                cr.move_to(x0 + off, y0); cr.line_to(x1 + off, y1); cr.set_source_rgba(*c, 0.95); cr.set_line_width(9); cr.stroke()
        # eye at the end + what it sees
        hills(cr, (0.18, 0.35, 0.2), 1480)
        sun(cr, 900, 1560, 55, SUN_Y, t, 0.0, 0.8)
        name(cr, 690, 1575, "мы видим:" if LANG == "ru" else "we see:", (255, 255, 255), 40, ease((t - 1.2) / 0.4))
    elif sc == 4:
        g = ease((t - 0.2) / (L * 0.8))
        top = mix((0.14, 0.42, 0.85), (0.10, 0.08, 0.22), g); bot = mix((0.55, 0.78, 0.98), (0.98, 0.45, 0.18), g)
        sky(cr, top, bot)
        sy = 640 + 760 * g; col = mix(SUN_Y, SUN_R, g)
        sun(cr, 540, sy, 120 + 30 * g, col, t, 1 - g)
        hills(cr, mix((0.22, 0.5, 0.25), (0.08, 0.05, 0.08), g), 1450)
        name(cr, 860, 640, NOON, (255, 255, 255), 44, 1 - g); name(cr, 860, 1360, EVE, (255, 220, 180), 44, g)
    elif sc == 5:
        sky(cr, (0.16, 0.45, 0.85), (0.55, 0.78, 0.98)); sun(cr, 880, 560, 95, SUN_Y, t, 0.6)
        cr.rectangle(0, 1180, W, H); cr.set_source_rgb(0.45, 0.30, 0.20); cr.fill()            # table
        for i in range(8):
            cr.move_to(0, 1200 + i * 90); cr.line_to(W, 1180 + i * 90); cr.set_source_rgba(0.3, 0.2, 0.12, 0.5); cr.set_line_width(3); cr.stroke()
        def sheet(x, y, col, a=1.0, rot=0.0):
            cr.save(); cr.translate(x, y); cr.rotate(rot); cr.rectangle(-170, -230, 340, 460); cr.set_source_rgba(0, 0, 0, .25 * a); cr.fill()
            cr.rectangle(-180, -240, 340, 460); cr.set_source_rgba(*col, a); cr.fill(); cr.restore()
        sheet(330, 1080, (0.99, 0.99, 1.0), 1.0, -0.06)
        name(cr, 330, 1400, "✓" if False else ("ТАК" if LANG == "ru" else "REAL"), (120, 255, 150), 56)
        a = ease((t - (2.6 if LANG == "ru" else 2.2)) / 0.4)
        if a > 0:
            sheet(760, 1080, (1.0, 0.88, 0.35), a, 0.05)
            cr.move_to(600, 880); cr.line_to(920, 1280); cr.move_to(920, 880); cr.line_to(600, 1280)
            cr.set_source_rgba(1, 0.25, 0.2, a); cr.set_line_width(22); cr.set_line_cap(1); cr.stroke()
            name(cr, 760, 1400, "НЕ ТАК" if LANG == "ru" else "NOPE", (255, 110, 100), 56, a)
    elif sc == 6:
        sky(cr, (0.20, 0.12, 0.10), (0.62, 0.44, 0.30))      # dusty Mars sky, cool glow near the sun (teaser)
        g = cairo.RadialGradient(540, 1180, 0, 540, 1180, 520); g.add_color_stop_rgba(0, 0.9, 0.8, 0.7, 0.35); g.add_color_stop_rgba(1, 0.9, 0.8, 0.7, 0)
        cr.arc(540, 1180, 520, 0, 2 * math.pi); cr.set_source(g); cr.fill()
        sun(cr, 540, 1240, 60, (0.95, 0.97, 1.0), t, 0.2)
        hills(cr, (0.28, 0.12, 0.07), 1300)
        name(cr, 540, 900, "?", GOLD, 220, 0.6 + 0.4 * math.sin(t * 5))
    return K.to_pil(s)

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.35)
    l1, l2, col = TXT[sc]
    im = K.headline(im, l1, l2, col, t, instant=(sc == 0), y=130)
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 1150)
    return K.chip(im, CHIP[sc], t, y=395)

if os.environ.get("PREVIEW"):
    TT = {0: 2.5, 1: 1.8, 2: 1.5, 3: 2.6, 4: 2.4, 5: 4.5, 6: 1.5}
    for sc in range(NS):
        draw(sc, min(TT[sc], D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "SunWhite_EN" if LANG == "en" else "SunWhite_RU", NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "future"), seed=243, lang=LANG))
