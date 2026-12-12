"""Short «Думаешь, Наполеон был коротышкой? Миф» (RU). myth_kit voice/mix.
Facts: recorded at death as 5 pieds 2 pouces (French units); French inch (pouce) ≈ 2.71 cm vs English 2.54 cm →
≈ 168–170 cm (HowStuffWorks/National Gallery of Victoria: ~169 cm); average Frenchman of the time ≈ 165 cm (5 ft 5 in —
todayifoundout, HowStuffWorks); the myth was spread by English caricatures and the nickname «le petit caporal» (Bloomberg).
Graphics: cairo silhouettes (no portraits), height ruler, parchment record, inch rulers, lineup; navy/gold/parchment.
usage: python3 napoleon_myth.py OUTDIR   (PREVIEW=1 -> stills)"""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import cairocffi as cairo

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
GOLD, RED, PARCH, CYAN = (255, 196, 64), (235, 60, 55), (235, 210, 160), (90, 210, 255)
LINES = [["Думаешь, Наполеон был коротышкой?", "Нет. Это миф."],
         "После смерти записали: пять футов два дюйма.",
         "Но это французские дюймы. Они длиннее английских.",
         "Значит, его рост — около ста шестидесяти девяти сантиметров.",
         "А средний француз тогда был ростом около ста шестидесяти пяти.",
         "Миф раздули английские карикатуры.",
         "Какой исторический миф разобрать дальше? Напиши!",
         "Подпишись — завтра новый факт.",
         "Итак, вопрос:"]
TXT = [("НАПОЛЕОН —", "КОРОТЫШКА?", GOLD), ("ЗАПИСЬ ПОСЛЕ СМЕРТИ:", "5 ФУТОВ 2 ДЮЙМА", PARCH), ("ДОКАЗАТЕЛЬСТВО 1:", "ФРАНЦУЗСКИЙ ДЮЙМ", CYAN),
       ("НАСТОЯЩИЙ РОСТ", "≈ 169 СМ", GOLD), ("ДОКАЗАТЕЛЬСТВО 2:", "ВЫШЕ СРЕДНЕГО", GOLD), ("МИФ РАЗДУЛИ", "КАРИКАТУРЫ", RED),
       ("КАКОЙ МИФ", "РАЗОБРАТЬ ДАЛЬШЕ?", GOLD)]
CHIP = ["", "1821 год, остров Святой Елены", "2,71 см против 2,54 см", "5 фр. футов 2 дюйма ≈ 169 см",
        "Средний француз тогда ≈ 165 см", "И прозвище «Маленький капрал»", "Пиши в комментариях ↓"]
LANG = os.environ.get("LANG_", "ru")
if LANG == "en":
    LINES = [["Think Napoleon was tiny?", "Nope. That's a myth."],
         "At his death, he was measured at five feet two.",
         "But those were French inches. They're longer than English ones.",
         "So he was about five foot seven. Around one hundred sixty-nine centimeters.",
         "The average Frenchman back then? About five foot five.",
         "British cartoonists made the myth.",
         "Which history myth should I bust next? Comment below!",
         "Follow for a new fact every day.",
         "Quick question:"]
    TXT = [("NAPOLEON WAS", "TINY?", GOLD), ("RECORDED AT DEATH:", "5 FT 2 IN", PARCH), ("PROOF 1:", "THE FRENCH INCH", CYAN),
       ("HIS REAL HEIGHT", "≈ 5 FT 7 IN", GOLD), ("PROOF 2:", "ABOVE AVERAGE", GOLD), ("THE MYTH CAME FROM", "CARTOONS", RED),
       ("WHICH MYTH", "IS NEXT?", GOLD)]
    CHIP = ["", "1821, island of Saint Helena", "2.71 cm vs 2.54 cm", "≈ 169 cm", "Average Frenchman then ≈ 5 ft 5 in",
        "Plus the nickname «the Little Corporal»", "Tell me in the comments ↓"]
NS = 7
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
MYTH_WORD = "МИФ" if LANG == "ru" else "MYTH"
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT
BASE = 1440; PX = 4.7           # px per cm on the ruler

def bg(cr, t, tint=(0.05, 0.07, 0.16), seed=1):
    K.vgrad(cr, tint, (0.01, 0.01, 0.03)); K.glow(cr, 540, 950, 900, tuple(min(1, c * 2.5) for c in tint), 0.25); K.dust(cr, t, seed, a=0.18)

def person(cr, x, base, cm, col, hat=None, a=1.0, glowc=None, px=None, napo=False):
    """human silhouette; head top at `cm` cm above base (hat above that). Shaded left→right for depth."""
    px = px or PX; h = cm * px; cr.save(); cr.translate(x, base)
    if glowc: K.glow(cr, 0, -h / 2, h * 0.6, glowc, 0.22 * a)
    def P(u, v): return (u * h, -v * h)
    g = cairo.LinearGradient(-0.2 * h, 0, 0.2 * h, 0)
    g.add_color_stop_rgba(0, *[min(1, c * 1.15) for c in col], a); g.add_color_stop_rgba(0.6, *col, a); g.add_color_stop_rgba(1, *[c * 0.62 for c in col], a)
    dark = tuple(c * 0.55 for c in col)
    cr.set_line_join(1); cr.set_line_cap(1)
    for sx in (-1, 1):                      # breeches + boots
        cr.rectangle(*P(sx * 0.045 - 0.032, 0.50), 0.064 * h, 0.24 * h); cr.set_source(g); cr.fill()
        cr.move_to(*P(sx * 0.045 - 0.035, 0.27)); cr.line_to(*P(sx * 0.045 + 0.035, 0.27)); cr.line_to(*P(sx * 0.045 + 0.04, 0.0))
        cr.line_to(*P(sx * 0.045 - 0.04 + (0.03 if sx > 0 else -0.03), 0.0)); cr.close_path(); cr.set_source_rgba(*dark, a); cr.fill()
    # coat: shoulders → waist → flared tails
    cr.move_to(*P(-0.035, 0.825)); cr.curve_to(*P(-0.10, 0.83), *P(-0.13, 0.81), *P(-0.135, 0.78))
    cr.line_to(*P(-0.105, 0.56)); cr.line_to(*P(-0.15, 0.30)); cr.line_to(*P(-0.03, 0.40)); cr.line_to(*P(0.03, 0.40))
    cr.line_to(*P(0.15, 0.30)); cr.line_to(*P(0.105, 0.56)); cr.line_to(*P(0.135, 0.78))
    cr.curve_to(*P(0.13, 0.81), *P(0.10, 0.83), *P(0.035, 0.825)); cr.close_path(); cr.set_source(g); cr.fill()
    cr.move_to(*P(0, 0.82)); cr.line_to(*P(0, 0.42)); cr.set_source_rgba(*dark, 0.6 * a); cr.set_line_width(0.008 * h); cr.stroke()
    cr.set_line_width(0.05 * h); cr.set_source(g)
    cr.move_to(*P(-0.125, 0.78)); cr.line_to(*P(-0.15, 0.62)); cr.line_to(*P(-0.145, 0.50)); cr.stroke()     # left arm down
    if napo:                                 # right hand tucked into the waistcoat
        cr.move_to(*P(0.125, 0.78)); cr.line_to(*P(0.12, 0.66)); cr.line_to(*P(0.03, 0.66)); cr.stroke()
    else:
        cr.move_to(*P(0.125, 0.78)); cr.line_to(*P(0.15, 0.62)); cr.line_to(*P(0.145, 0.50)); cr.stroke()
    cr.rectangle(*P(-0.022, 0.86), 0.044 * h, 0.05 * h); cr.set_source(g); cr.fill()          # neck
    cr.save(); cr.translate(*P(0, 0.93)); cr.scale(0.056 * h, 0.07 * h); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()
    cr.set_source(g); cr.fill()                                                                  # head, top at h
    if hat == "bicorne":                     # worn sideways: flat-bottomed crescent with pointed tips
        cr.move_to(*P(-0.20, 0.955)); cr.curve_to(*P(-0.18, 1.075), *P(0.18, 1.075), *P(0.20, 0.955))
        cr.curve_to(*P(0.09, 0.995), *P(-0.09, 0.995), *P(-0.20, 0.955)); cr.close_path(); cr.set_source_rgba(*dark, a); cr.fill()
        cr.move_to(*P(-0.19, 0.962)); cr.curve_to(*P(-0.09, 0.985), *P(0.09, 0.985), *P(0.19, 0.962))
        cr.set_source_rgba(*col, 0.5 * a); cr.set_line_width(0.012 * h); cr.stroke()
        cr.arc(*P(0.0, 1.02), 0.018 * h, 0, 2 * math.pi); cr.set_source_rgba(0.9, 0.2, 0.2, a); cr.fill()   # cockade
    cr.restore()

def ruler(cr, x, top_cm=185, a=1.0):
    cr.set_source_rgba(1, 1, 1, 0.12 * a); cr.rectangle(x - 6, BASE - top_cm * PX, 12, top_cm * PX); cr.fill()
    f = "Montserrat"
    cr.select_font_face(f, 0, 1)
    for cm in range(0, top_cm + 1, 5):
        y = BASE - cm * PX; L = 46 if cm % 10 == 0 else 22
        cr.move_to(x, y); cr.line_to(x + L, y); cr.set_source_rgba(1, 1, 1, 0.75 * a); cr.set_line_width(3 if cm % 10 == 0 else 2); cr.stroke()
        if cm % 20 == 0 and cm >= 120:
            cr.set_font_size(30); cr.move_to(x + 56, y + 10); cr.set_source_rgba(1, 1, 1, 0.8 * a); cr.show_text(str(cm))

def mark(cr, x0, x1, cm, col, label, a=1.0, size=48, left=False):
    y = BASE - cm * PX
    cr.set_dash([16, 10]); cr.move_to(x0, y); cr.line_to(x1, y); cr.set_source_rgba(*col, 0.9 * a); cr.set_line_width(4); cr.stroke(); cr.set_dash([])
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(size); ext = cr.text_extents(label)
    bx = x1 + 14 if not left else x0 - ext[4] - 14
    cr.rectangle(bx - 10, y - ext[3] / 2 - 18, ext[4] + 20, ext[3] + 36); cr.set_source_rgba(0.04, 0.05, 0.1, 0.85 * a); cr.fill()
    cr.move_to(bx, y + ext[3] / 2); cr.set_source_rgba(*col, a); cr.show_text(label)

def parchment(cr, t):
    cr.save(); cr.translate(540, 900); cr.rotate(-0.06 + 0.01 * math.sin(t))
    g = cairo.LinearGradient(-380, -300, 380, 300); g.add_color_stop_rgb(0, 0.93, 0.85, 0.66); g.add_color_stop_rgb(1, 0.78, 0.66, 0.45)
    cr.move_to(-380, -300)
    for i in range(9): cr.line_to(-380 + i * 95, -300 + (8 if i % 2 else -6))
    cr.line_to(380, 300); cr.line_to(-380, 300); cr.close_path(); cr.set_source(g); cr.fill()
    cr.rectangle(-380, -300, 760, 600); cr.set_source_rgba(0.35, 0.22, 0.08, 0.25); cr.set_line_width(10); cr.stroke()
    cr.select_font_face("Serif", 1, 0); cr.set_source_rgba(0.25, 0.15, 0.05, 0.9)
    for i, (txt, sz) in enumerate((("Procès-verbal", 44), ("Napoléon Bonaparte", 50), ("taille :", 40), ("5 pieds 2 pouces", 64))):
        cr.set_font_size(sz); e = cr.text_extents(txt); cr.move_to(-e[4] / 2, -170 + i * 120); cr.show_text(txt)
    k = ease((t - 0.6) / 0.5)
    if k > 0:   # underline the height
        cr.move_to(-220, 220); cr.line_to(-220 + 440 * k, 215); cr.set_source_rgba(0.75, 0.1, 0.08, 0.9); cr.set_line_width(8); cr.stroke()
    cr.restore()

def inches(cr, t):
    cr.select_font_face("Montserrat", 0, 1)
    rows = [("Английский дюйм" if LANG == "ru" else "English inch", 2.54, (0.55, 0.75, 1.0), 780), ("Французский дюйм" if LANG == "ru" else "French inch", 2.71, (0.35, 0.85, 1.0), 1080)]
    sc = 230
    for i, (lab, cm, col, y) in enumerate(rows):
        g = ease((t - 0.15 - 0.25 * i) / 0.5)
        if g <= 0: continue
        cr.set_font_size(46); cr.move_to(110, y - 40); cr.set_source_rgba(1, 1, 1, g); cr.show_text(lab)
        w = cm * sc * g
        cr.rectangle(110, y, w, 110); cr.set_source_rgba(*col, 0.9 * g); cr.fill()
        for j in range(11):
            xx = 110 + w * j / 10; cr.move_to(xx, y); cr.line_to(xx, y + (50 if j % 5 == 0 else 28)); cr.set_source_rgba(0, 0, 0, 0.6 * g); cr.set_line_width(3); cr.stroke()
        cr.set_font_size(54); cr.move_to(110 + w + 20, y + 75); cr.set_source_rgba(*col, g); cr.show_text(f"{cm:.2f} см".replace(".", ",") if LANG == "ru" else f"{cm:.2f} cm")
    g = ease((t - 1.0) / 0.4)
    if g > 0:
        x0 = 110 + 2.54 * sc; x1 = 110 + 2.71 * sc
        cr.rectangle(x0, 1080, x1 - x0, 110); cr.set_source_rgba(1, 0.75, 0.2, 0.75 * g); cr.fill()
        cr.set_font_size(44); cr.move_to(110, 1300); cr.set_source_rgba(1, 0.8, 0.3, g); cr.show_text("× 62 дюйма = +10 см" if LANG == "ru" else "× 62 inches = +4 in")

def caricature(cr, t):
    cr.save(); cr.translate(540, 940); cr.rotate(0.04 * math.sin(t * 1.5))
    cr.rectangle(-360, -420, 720, 820); cr.set_source_rgb(0.92, 0.88, 0.78); cr.fill()
    cr.rectangle(-360, -420, 720, 820); cr.set_source_rgb(0.45, 0.3, 0.12); cr.set_line_width(26); cr.stroke()
    cr.restore()
    person(cr, 540, 1250, 60, (0.15, 0.12, 0.1), hat="bicorne")      # tiny cartoon emperor
    person(cr, 360, 1250, 120, (0.15, 0.12, 0.1)); person(cr, 720, 1250, 125, (0.15, 0.12, 0.1))
    cr.select_font_face("Serif", 1, 1); cr.set_font_size(48); cr.set_source_rgb(0.3, 0.18, 0.06)
    e = cr.text_extents("«Little Boney»"); cr.move_to(540 - e[4] / 2, 1330); cr.show_text("«Little Boney»")

def art(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, 0.1)
    if sc == 0:
        bg(cr, t, (0.06, 0.07, 0.17), 1); ruler(cr, 760)
        person(cr, 470, BASE, 169, (0.95, 0.75, 0.25), hat="bicorne", glowc=(1, 0.75, 0.2), napo=True)
        mark(cr, 560, 760, 157, (1, 0.3, 0.25), "157 см?" if LANG == "ru" else "5'2\"?")
    elif sc == 1:
        bg(cr, t, (0.12, 0.08, 0.04), 2); parchment(cr, t)
    elif sc == 2:
        bg(cr, t, (0.03, 0.08, 0.14), 3); inches(cr, t)
    elif sc == 3:
        bg(cr, t, (0.06, 0.07, 0.17), 4); ruler(cr, 760)
        g = ease(k / 0.6); cm = 157 + 12 * g
        mark(cr, 560, 760, 157, (1, 0.3, 0.25), "157", a=1 - g)
        person(cr, 470, BASE, cm, (0.95, 0.75, 0.25), hat="bicorne", glowc=(1, 0.75, 0.2), napo=True)
        mark(cr, 560, 760, cm, (1, 0.82, 0.3), f"{cm:.0f} см" if LANG == "ru" else f"{int(cm / 2.54) // 12}'{round(cm / 2.54) % 12}\"")
    elif sc == 4:
        bg(cr, t, (0.05, 0.06, 0.14), 5); ruler(cr, 940, a=0.7)
        for i, x in enumerate((140, 360, 800)):
            person(cr, x, BASE, 165, (0.55, 0.6, 0.72), a=ease((t - 0.1 * i) / 0.3))
        person(cr, 580, BASE, 169, (0.95, 0.75, 0.25), glowc=(1, 0.75, 0.2), napo=True)
        g = ease((t - 0.6) / 0.4)
        if g > 0:
            mark(cr, 130, 940, 165, (0.7, 0.78, 0.9), "165", a=g, size=40, left=True); mark(cr, 130, 940, 169, (1, 0.82, 0.3), "169", a=g, size=40)
    elif sc == 5:
        bg(cr, t, (0.14, 0.05, 0.04), 6); caricature(cr, t)
    elif sc == 6:
        bg(cr, t, (0.06, 0.07, 0.17), 7)
        person(cr, 540, BASE, 169, (0.95, 0.75, 0.25), hat="bicorne", glowc=(1, 0.75, 0.2), napo=True)
        cr.select_font_face("Montserrat", 0, 1)
        for i, (x, y, sz) in enumerate(((250, 760, 160), (830, 700, 200), (300, 1180, 120), (820, 1150, 140))):
            cr.set_font_size(sz * (0.9 + 0.1 * math.sin(t * 3 + i))); cr.move_to(x - sz * 0.25, y); cr.set_source_rgba(1, 0.8, 0.3, 0.55); cr.show_text("?")
    return K.vignette(K.to_pil(s))

def draw(sc, t, L):
    im = art(sc, t, L); l1, l2, col = TXT[sc]
    im = K.headline(im, l1, l2, col, t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, MYTH_WORD, t - MYTH_T, 540, 1000)
    return K.chip(im, CHIP[sc], t)

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        tt = 0.0 if sc == 0 else min(D[sc] * 0.8, D[sc] - 0.05)
        if sc == 0 and os.environ.get("T0"): tt = float(os.environ["T0"])
        draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "Napoleon_EN" if LANG == "en" else "Napoleon_RU", NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "pulse"), seed=223, lang=LANG))
