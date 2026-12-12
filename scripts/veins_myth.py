"""Short «Думаешь, кровь в венах синяя? Миф» (RU). Built on myth_kit (lively best-take Ruslan voice, new mix).
Facts: blood is always red (venous blood is dark red) — Live Science, Mental Floss; veins look blue because red light
goes deeper into skin and is absorbed by the vein while blue is scattered back by the skin — The Conversation, BI;
experiment: tubes of blood lowered into a skin-like milky fluid look bluer the deeper they go (Kienle/Lilge et al., 1996,
McMaster, Canada) — Discover. Graphics: cairo 2.5D (arm, test tube, skin cross-section, beaker), blue → red palette.
usage: python3 veins_myth.py OUTDIR   (PREVIEW=1 -> stills)"""
import sys, os, math, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import cairocffi as cairo

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
BLUE, RED, GOLD = (95, 160, 255), (235, 50, 60), (255, 196, 64)
LINES = [["Думаешь, кровь в венах синяя?", "Нет. Это миф."],
         "Возьми кровь из вены — она тёмно-красная.",
         "Всё дело в коже и свете.",
         ["Красный свет тонет в вене.", "А синий — отражается к тебе."],
         ["Учёные опустили трубку с кровью в жидкость, похожую на кожу.", "Чем глубже — тем синее!"],
         "Так что кровь у всех — красная.",
         "Какой миф о теле разобрать дальше? Напиши!",
         "Подпишись — завтра новый факт.",
         "Итак, вопрос:"]
TXT = [("КРОВЬ В ВЕНАХ", "СИНЯЯ?", BLUE), ("ДОКАЗАТЕЛЬСТВО 1:", "ИЗ ВЕНЫ — КРАСНАЯ", RED), ("ПОЧЕМУ ЖЕ СИНЯЯ?", "ОБМАН СВЕТА", GOLD),
       ("КРАСНЫЙ ТОНЕТ,", "СИНИЙ — К ТЕБЕ", BLUE), ("ДОКАЗАТЕЛЬСТВО 2:", "ОПЫТ С ТРУБКОЙ", BLUE), ("КРОВЬ ВСЕГДА", "КРАСНАЯ", RED),
       ("КАКОЙ МИФ", "РАЗОБРАТЬ ДАЛЬШЕ?", GOLD)]
CHIP = ["", "Венозная кровь — тёмно-красная", "Белый свет = все цвета", "Красный проникает глубже синего",
        "Опыт учёных, Канада, 1996", "Синий цвет — только эффект кожи", "Пиши в комментариях ↓"]
LANG = os.environ.get("LANG_", "ru")
if LANG == "en":
    LINES = [["Think the blood in your veins is blue?", "Nope. That's a myth."],
         "Draw blood from a vein, and it's dark red.",
         "It's all about your skin and light.",
         ["Red light sinks deep into the vein.", "Blue light bounces back to your eyes."],
         ["Scientists lowered a tube of blood into a skin-like liquid.", "The deeper it went, the bluer it looked!"],
         "So everyone's blood is red.",
         "Which body myth should I bust next? Comment below!",
         "Follow for a new fact every day.",
         "Quick question:"]
    TXT = [("IS THE BLOOD IN", "YOUR VEINS BLUE?", BLUE), ("PROOF 1:", "IT'S RED IN A TUBE", RED), ("SO WHY BLUE?", "A TRICK OF LIGHT", GOLD),
       ("RED SINKS,", "BLUE BOUNCES BACK", BLUE), ("PROOF 2:", "THE TUBE TEST", BLUE), ("BLOOD IS ALWAYS", "RED", RED), ("WHICH MYTH", "IS NEXT?", GOLD)]
    CHIP = ["", "Blood from a vein is dark red", "White light = all colors", "Red light goes deeper than blue",
        "Experiment, Canada, 1996", "Blue is just a skin effect", "Tell me in the comments ↓"]
NS = 7
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
MYTH_WORD = "МИФ" if LANG == "ru" else "MYTH"
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

def rgb(c): return tuple(v / 255 for v in c)
SKIN_T, SKIN_B = (0.95, 0.78, 0.66), (0.80, 0.58, 0.47)

# ------------------------------------------------------------------ art
def bg(cr, t, tint=(0.05, 0.07, 0.16), seed=1):
    K.vgrad(cr, tint, (0.01, 0.01, 0.03)); K.glow(cr, 540, 1000, 900, tuple(min(1, c * 3) for c in tint), 0.25); K.dust(cr, t, seed)

def arm(cr, t, vein_col, zoom=1.0):
    """inner forearm, diagonal, with branching veins."""
    cr.save(); cr.translate(540, 1010); cr.scale(zoom, zoom); cr.rotate(-0.42)
    w, L = 430, 1500
    g = cairo.LinearGradient(0, -w / 2, 0, w / 2)
    g.add_color_stop_rgb(0, *[c * 0.78 for c in SKIN_B]); g.add_color_stop_rgb(0.25, *SKIN_T); g.add_color_stop_rgb(0.6, *SKIN_T)
    g.add_color_stop_rgb(1, *[c * 0.72 for c in SKIN_B])
    cr.move_to(-L / 2, -w / 2 + 30); cr.curve_to(-L / 6, -w / 2 - 10, L / 6, -w / 2 + 10, L / 2, -w / 2 + 60)
    cr.line_to(L / 2, w / 2 - 60); cr.curve_to(L / 6, w / 2 - 10, -L / 6, w / 2 + 10, -L / 2, w / 2 - 30); cr.close_path()
    cr.set_source(g); cr.fill_preserve(); cr.set_source_rgba(0, 0, 0, 0.25); cr.set_line_width(4); cr.stroke()
    veins = [[(-760, 20), (-350, -30), (0, 40), (380, -10), (760, 30)],
             [(-200, 10), (-60, -90), (120, -140), (420, -150), (760, -130)],
             [(60, 40), (200, 110), (420, 120), (760, 140)],
             [(-760, -110), (-520, -60), (-350, -30)]]
    pulse = 0.85 + 0.15 * math.sin(t * 5)
    for wdt, alpha in ((54, 0.12), (30, 0.38), (17, 0.85)):
        for v in veins:
            cr.move_to(*v[0])
            for i in range(1, len(v) - 1):
                xa, ya = v[i]; xb, yb = v[i + 1]; cr.curve_to(xa, ya, xa, ya, (xa + xb) / 2, (ya + yb) / 2)
            cr.line_to(*v[-1])
            cr.set_source_rgba(*vein_col, alpha * pulse); cr.set_line_width(wdt * (0.8 if v is not veins[0] else 1)); cr.set_line_cap(1); cr.stroke()
    cr.restore()

def tube(cr, x, y, h, level, col, tilt=0.0, w=150, cap=(0.55, 0.12, 0.45)):
    cr.save(); cr.translate(x, y); cr.rotate(tilt)
    # blood
    if level > 0:
        top = h / 2 - h * level
        g = cairo.LinearGradient(-w / 2, 0, w / 2, 0)
        g.add_color_stop_rgb(0, *[c * 0.55 for c in col]); g.add_color_stop_rgb(0.35, *col); g.add_color_stop_rgb(1, *[c * 0.5 for c in col])
        cr.move_to(-w / 2 + 8, top); cr.line_to(-w / 2 + 8, h / 2 - w / 2); cr.arc_negative(0, h / 2 - w / 2, w / 2 - 8, math.pi, 0)
        cr.line_to(w / 2 - 8, top); cr.close_path(); cr.set_source(g); cr.fill()
        cr.save(); cr.scale(1, 0.22); cr.arc(0, top / 0.22, w / 2 - 8, 0, 2 * math.pi); cr.restore()
        cr.set_source_rgb(*[min(1, c * 1.35) for c in col]); cr.fill()
    # glass
    cr.move_to(-w / 2, -h / 2); cr.line_to(-w / 2, h / 2 - w / 2); cr.arc_negative(0, h / 2 - w / 2, w / 2, math.pi, 0); cr.line_to(w / 2, -h / 2)
    cr.set_source_rgba(0.85, 0.92, 1, 0.55); cr.set_line_width(6); cr.stroke()
    cr.rectangle(-w / 2 + 22, -h / 2 + 30, 16, h - w); cr.set_source_rgba(1, 1, 1, 0.35); cr.fill()
    cr.rectangle(w / 2 - 34, -h / 2 + 60, 8, h - w - 80); cr.set_source_rgba(1, 1, 1, 0.18); cr.fill()
    # cap
    cr.rectangle(-w / 2 - 12, -h / 2 - 90, w + 24, 100); cr.set_source_rgb(*cap); cr.fill()
    cr.rectangle(-w / 2 - 12, -h / 2 - 90, w + 24, 22); cr.set_source_rgba(1, 1, 1, 0.25); cr.fill()
    cr.restore()

def ray(cr, pts, col, width, prog, a=1.0):
    """polyline drawn up to prog (0..1) with glow."""
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(segs); left = tot * prog
    path = [pts[0]]
    for i, s in enumerate(segs):
        if left <= 0: break
        k = min(1, left / s); x0, y0 = pts[i]; x1, y1 = pts[i + 1]; path.append((x0 + (x1 - x0) * k, y0 + (y1 - y0) * k)); left -= s
    for w_, al in ((width * 4, 0.12), (width * 2, 0.3), (width, 1.0)):
        cr.move_to(*path[0])
        for p in path[1:]: cr.line_to(*p)
        cr.set_source_rgba(*col, al * a); cr.set_line_width(w_); cr.set_line_cap(1); cr.set_line_join(1); cr.stroke()
    return path[-1]

def skin_section(cr, vein_y=1260):
    layers = [(860, 930, (0.96, 0.80, 0.70)), (930, 1180, (0.90, 0.62, 0.58)), (1180, 1500, (0.98, 0.88, 0.62))]
    for y0, y1, c in layers:
        cr.rectangle(0, y0, W, y1 - y0); cr.set_source_rgb(*c); cr.fill()
    for y0, y1, c in layers:
        cr.move_to(0, y0); cr.line_to(W, y0); cr.set_source_rgba(0, 0, 0, 0.2); cr.set_line_width(3); cr.stroke()
    K.glow(cr, 700, vein_y, 120, (0.4, 0.02, 0.05), 0.6)
    cr.arc(700, vein_y, 85, 0, 2 * math.pi); cr.set_source_rgb(0.42, 0.03, 0.07); cr.fill_preserve()
    cr.set_source_rgba(0.2, 0, 0.02, 1); cr.set_line_width(6); cr.stroke()
    cr.arc(680, vein_y - 25, 28, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.15); cr.fill()

def eye(cr, x, y, s=1.0):
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    cr.move_to(-90, 0); cr.curve_to(-40, -60, 40, -60, 90, 0); cr.curve_to(40, 60, -40, 60, -90, 0); cr.close_path()
    cr.set_source_rgb(0.97, 0.97, 1); cr.fill_preserve(); cr.set_source_rgb(0.1, 0.1, 0.15); cr.set_line_width(6); cr.stroke()
    cr.arc(0, 0, 34, 0, 2 * math.pi); cr.set_source_rgb(0.25, 0.45, 0.85); cr.fill()
    cr.arc(0, 0, 16, 0, 2 * math.pi); cr.set_source_rgb(0.02, 0.02, 0.05); cr.fill()
    cr.arc(10, -10, 7, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill(); cr.restore()

def drop(cr, x, y, s, t):
    cr.save(); cr.translate(x, y + 8 * math.sin(t * 2.5)); cr.scale(s, s)
    cr.move_to(0, -260); cr.curve_to(60, -140, 190, -20, 190, 90); cr.curve_to(190, 200, 100, 270, 0, 270)
    cr.curve_to(-100, 270, -190, 200, -190, 90); cr.curve_to(-190, -20, -60, -140, 0, -260); cr.close_path()
    g = cairo.RadialGradient(-60, 40, 10, 0, 90, 260); g.add_color_stop_rgb(0, 0.95, 0.2, 0.22); g.add_color_stop_rgb(0.6, 0.65, 0.03, 0.08)
    g.add_color_stop_rgb(1, 0.3, 0.0, 0.03); cr.set_source(g); cr.fill()
    cr.save(); cr.translate(-80, 30); cr.rotate(-0.5); cr.scale(0.45, 1); cr.arc(0, 0, 55, 0, 2 * math.pi); cr.restore()
    cr.set_source_rgba(1, 1, 1, 0.45); cr.fill(); cr.restore()

def mix_col(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))

def art(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, 0.1)
    if sc == 0:
        bg(cr, t, (0.04, 0.07, 0.18), 1); arm(cr, t, (0.22, 0.45, 0.98), 1.0 + 0.04 * k)
    elif sc == 1:
        bg(cr, t, (0.16, 0.03, 0.05), 2); K.glow(cr, 540, 1000, 420, (0.9, 0.1, 0.15), 0.25)
        tube(cr, 540, 1010, 640, 0.15 + 0.6 * ease(k / 0.7), (0.50, 0.03, 0.06), tilt=0.06 * math.sin(t))
        # needle line feeding the tube
        cr.move_to(540, 600); cr.line_to(540, 640 + 0 * t); cr.set_source_rgba(0.8, 0.85, 0.9, 0.7); cr.set_line_width(6); cr.stroke()
    elif sc == 2:
        bg(cr, t, (0.06, 0.06, 0.10), 3)
        cr.rectangle(0, 1150, W, 770); g = cairo.LinearGradient(0, 1150, 0, 1920); g.add_color_stop_rgb(0, *SKIN_T); g.add_color_stop_rgb(1, *SKIN_B)
        cr.set_source(g); cr.fill()
        p = ray(cr, [(80, 520), (540, 1150)], (1, 1, 1), 18, ease(k / 0.35))
        if k > 0.35:
            q = ease((k - 0.35) / 0.4)
            cols = [(1, 0.15, 0.1), (1, 0.55, 0.1), (1, 0.95, 0.2), (0.2, 0.9, 0.3), (0.2, 0.6, 1), (0.45, 0.2, 1)]
            for i, c in enumerate(cols):
                ang = math.radians(60 + i * 12); ex = 540 + math.cos(ang) * 600; ey = 1150 + math.sin(ang) * 600
                ray(cr, [(540, 1150), (ex, ey)], c, 12, q, 0.85)
    elif sc == 3:
        bg(cr, t, (0.05, 0.06, 0.12), 4); skin_section(cr)
        eye(cr, 300, 560, 1.0)
        r1 = ease(k / 0.55)
        end = ray(cr, [(760, 520), (760, 860), (720, 1190)], (1, 0.15, 0.12), 16, r1, 1 - 0.7 * ease((k - 0.6) / 0.3))
        if k > 0.55:
            K.glow(cr, 700, 1260, 160 * ease((k - 0.55) / 0.2), (1, 0.2, 0.1), 0.5 * (1 - ease((k - 0.75) / 0.25)))
        r2 = ease((k - 0.2) / 0.6)
        if r2 > 0: ray(cr, [(420, 520), (460, 900), (330, 640)], (0.25, 0.6, 1), 16, r2)
    elif sc == 4:
        bg(cr, t, (0.04, 0.06, 0.12), 5)
        # beaker with milky skin-like fluid
        cr.rectangle(200, 820, 680, 640); g = cairo.LinearGradient(0, 820, 0, 1460)
        g.add_color_stop_rgba(0, 0.98, 0.90, 0.82, 0.92); g.add_color_stop_rgba(1, 0.85, 0.72, 0.66, 0.98); cr.set_source(g); cr.fill()
        cr.rectangle(200, 640, 680, 820); cr.set_source_rgba(0.85, 0.92, 1, 0.6); cr.set_line_width(8); cr.stroke()
        for i, lab in enumerate(("0 мм", "2 мм", "4 мм")):
            yy = 860 + i * 180; cr.move_to(860, yy); cr.line_to(880, yy); cr.set_source_rgba(0.2, 0.2, 0.3, 0.8); cr.set_line_width(4); cr.stroke()
        depth = ease(k / 0.85)
        ty = 560 + 600 * depth
        col = mix_col((0.55, 0.04, 0.07), (0.18, 0.30, 0.62), np.clip((ty - 760) / 520, 0, 1))
        tube(cr, 540, ty, 520, 0.85, col, w=110, cap=(0.3, 0.3, 0.35))
        # fluid surface in front (milky veil over the submerged part)
        cr.rectangle(200, 820, 680, 640); cr.set_source_rgba(0.98, 0.9, 0.84, 0.32); cr.fill()
    elif sc == 5:
        bg(cr, t, (0.18, 0.02, 0.04), 6); drop(cr, 540, 960, 1.0 + 0.05 * ease(k), t)
    elif sc == 6:
        bg(cr, t, (0.14, 0.03, 0.06), 7); arm(cr, t, mix_col((0.32, 0.52, 0.95), (0.85, 0.12, 0.16), ease(k / 0.5)), 1.04)
    im = K.to_pil(s); return K.vignette(im)

def draw(sc, t, L):
    im = art(sc, t, L); l1, l2, col = TXT[sc]
    im = K.headline(im, l1, l2, col, t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, MYTH_WORD, t - MYTH_T, 540, 1010)
    im = K.chip(im, CHIP[sc], t)
    return im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        tt = 0.0 if sc == 0 else min(D[sc] * 0.75, D[sc] - 0.05)
        if sc == 0 and os.environ.get("T0"): tt = float(os.environ["T0"])
        draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "Veins_EN" if LANG == "en" else "Veny_RU", NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "piano"), seed=211, lang=LANG))
