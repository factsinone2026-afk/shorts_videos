"""Short «Эверест — самая высокая гора? Не в космосе!» (RU/EN). myth_kit voice/mix.
Facts (checked 13 Dec 2026): Olympus Mons ≈ 21.9 km above Mars datum (MOLA), ≈ 2.5× Everest (8.85 km above sea level);
≈ 600 km across (≈ Arizona; Moscow–St Petersburg ≈ 630 km straight line); average slope only ~5 %, so an observer near the
summit would not notice being on a mountain — the slope runs past the horizon only ~3 km away (Wikipedia/NASA; Space.com).
Graphics: cairo diagram (km grid), Everest vs Olympus silhouettes, procedural Mars sprite, flatten-to-true-scale reveal,
summit POV with near horizon.  usage: python3 olympus_everest.py OUTDIR  (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import planet_sprites as P
import cairocffi as cairo

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
GOLD, RED, GREEN, CYAN, RUST = (255, 196, 64), (255, 80, 70), (80, 230, 130), (110, 210, 255), (255, 128, 70)
if LANG == "ru":
    LINES = [["Эверест — самая высокая гора?", "Не в космосе!"],
             "На Марсе есть огромный вулкан Олимп.",
             "Его высота — почти двадцать два километра.",
             "Это два с половиной Эвереста!",
             "А в ширину он — как от Москвы до Петербурга.",
             ["На его вершине ты даже не поймёшь, что стоишь на горе.", "Горизонт — всего в трёх километрах!"],
             "Какую гору сравнить дальше? Напиши!",
             "Подпишись — завтра новый факт.",
             "Итак, вопрос:"]
    TXT = [("ЭВЕРЕСТ —", "САМАЯ ВЫСОКАЯ ГОРА?", GOLD), ("ГОРА НА МАРСЕ:", "ВУЛКАН ОЛИМП", RUST), ("ДОКАЗАТЕЛЬСТВО 1:", "≈ 22 КМ В ВЫСОТУ", RUST),
           ("ЭТО ЖЕ", "2,5 ЭВЕРЕСТА!", GOLD), ("ДОКАЗАТЕЛЬСТВО 2:", "≈ 600 КМ В ШИРИНУ", CYAN), ("НА ВЕРШИНЕ", "ГОРЫ НЕ ВИДНО", CYAN),
           ("КАКУЮ ГОРУ", "СРАВНИТЬ ДАЛЬШЕ?", GOLD)]
    CHIP = ["", "Самый большой вулкан Солнечной системы", "Лазерный высотомер MOLA · NASA", "Эверест ≈ 8,8 км над морем",
            "Москва — Санкт-Петербург ≈ 630 км", "Склон очень пологий · горизонт ≈ 3 км", "Пиши в комментариях ↓"]
    STAMP_W = "НЕ В КОСМОСЕ"; N_EV, N_OL, UNIT = "ЭВЕРЕСТ", "ОЛИМП", "км"
    END_L, END_R, MARS_L, YOU = "Москва", "Санкт-Петербург", "МАРС", "ТЫ"
else:
    LINES = [["Is Everest the tallest mountain?", "Not in space!"],
             "Mars has a volcano called Olympus Mons.",
             "It's almost fourteen miles high.",
             "That's two and a half Everests!",
             "And it's as wide as the whole state of Arizona.",
             ["Standing on top, you wouldn't even know you're on a mountain.", "The horizon is just two miles away!"],
             "Which mountain should I compare next? Comment below!",
             "Follow for a new fact every day.",
             "Quick question:"]
    TXT = [("IS EVEREST THE", "TALLEST MOUNTAIN?", GOLD), ("A MOUNTAIN ON MARS:", "OLYMPUS MONS", RUST), ("PROOF 1:", "≈ 13.6 MILES HIGH", RUST),
           ("THAT'S", "2.5 EVERESTS!", GOLD), ("PROOF 2:", "≈ 370 MILES WIDE", CYAN), ("ON THE SUMMIT", "YOU CAN'T SEE IT", CYAN),
           ("WHICH MOUNTAIN", "IS NEXT?", GOLD)]
    CHIP = ["", "The biggest volcano in the Solar System", "MOLA laser altimeter · NASA", "Everest ≈ 5.5 miles above sea level",
            "About the size of Arizona · NASA", "Very gentle slope · horizon ≈ 2 mi", "Tell me in the comments ↓"]
    STAMP_W = "NOT IN SPACE"; N_EV, N_OL, UNIT = "EVEREST", "OLYMPUS MONS", "mi"
    END_L, END_R, MARS_L, YOU = "", "", "MARS", "YOU"
NS = 7
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); STAMP_T = 0.10 + SPLIT

GROUND = 1390; PXKM = 36.0           # diagram: 22 km -> 880 px (top at y≈510)
EV_H, OL_H = 8.85, 21.9
EV_X = 250; OL_X = 690

def rgb(c): return tuple(v / 255 for v in c)
def bg(cr, t, mars=False):
    g = cairo.LinearGradient(0, 0, 0, H)
    if mars:
        g.add_color_stop_rgb(0, .05, .04, .07); g.add_color_stop_rgb(0.55, .22, .11, .08); g.add_color_stop_rgb(1, .10, .05, .04)
    else:
        g.add_color_stop_rgb(0, .03, .04, .09); g.add_color_stop_rgb(1, .07, .05, .10)
    cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill()
    K.dust(cr, t, 5, 60, (1, 1, 1), 0.18)

def grid(cr, a=1.0):
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(30)
    step = 5 if LANG == "ru" else 8.04672          # every 5 km / 5 mi
    for i in range(1, 5):
        if i * step > 21: break
        y = GROUND - i * step * PXKM
        cr.move_to(110, y); cr.line_to(W - 40, y); cr.set_source_rgba(1, 1, 1, 0.10 * a); cr.set_line_width(2); cr.set_dash([10, 12]); cr.stroke(); cr.set_dash([])
        lab = f"{i * 5} {UNIT}"; cr.move_to(24, y + 10); cr.set_source_rgba(1, 1, 1, 0.55 * a); cr.show_text(lab)
    cr.rectangle(0, GROUND, W, H - GROUND); cr.set_source_rgb(.06, .05, .07); cr.fill()
    cr.move_to(0, GROUND); cr.line_to(W, GROUND); cr.set_source_rgba(1, 1, 1, .35 * a); cr.set_line_width(3); cr.stroke()

def everest_pts(x, base, hpx, wpx):
    r = np.random.default_rng(4); pts = [(x - wpx / 2, base)]
    for i in range(1, 24):
        u = i / 24; xx = x - wpx / 2 + u * wpx
        prof = 1 - abs(u - 0.53) / 0.53; prof = max(0, prof) ** 1.15
        jag = r.normal(0, 0.035) * (0.4 + prof)
        pts.append((xx, base - hpx * max(0, min(1, prof + jag))))
    pts.append((x + wpx / 2, base)); return pts
EV_PTS = None
def everest(cr, x, base, hpx, wpx, a=1.0, ghost=False):
    pts = everest_pts(x, base, hpx, wpx)
    cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.close_path()
    if ghost:
        cr.set_source_rgba(.75, .85, 1, 0.16 * a); cr.fill_preserve(); cr.set_source_rgba(.8, .9, 1, .8 * a); cr.set_line_width(4); cr.set_dash([12, 8]); cr.stroke(); cr.set_dash([]); return
    g = cairo.LinearGradient(x - wpx / 2, 0, x + wpx / 2, 0); g.add_color_stop_rgba(0, .30, .36, .46, a); g.add_color_stop_rgba(.55, .55, .62, .74, a); g.add_color_stop_rgba(1, .22, .26, .34, a)
    cr.set_source(g); cr.fill()
    # snow above 70 %
    cr.save(); cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.close_path(); cr.clip()
    cr.rectangle(0, 0, W, base - hpx * 0.68); cr.set_source_rgba(.95, .97, 1, .92 * a); cr.fill(); cr.restore()

def olympus_pts(x, base, hpx, wpx, n=90):
    pts = []
    for i in range(n + 1):
        u = -1 + 2 * i / n; au = abs(u)
        h = (1 - au ** 1.7) if au < 0.9 else (1 - 0.9 ** 1.7) * max(0, (1 - au) / 0.1) ** 0.5   # cliffs at the rim
        if au < 0.10: h -= 0.06 * (1 - au / 0.10)                                                 # caldera
        pts.append((x + u * wpx / 2, base - hpx * max(0, h)))
    return pts
def olympus(cr, x, base, hpx, wpx, a=1.0):
    pts = olympus_pts(x, base, hpx, wpx)
    cr.move_to(x - wpx / 2, base)
    for p in pts: cr.line_to(*p)
    cr.line_to(x + wpx / 2, base); cr.close_path()
    g = cairo.LinearGradient(x - wpx / 2, 0, x + wpx / 2, 0)
    g.add_color_stop_rgba(0, .50, .20, .10, a); g.add_color_stop_rgba(.45, .86, .44, .24, a); g.add_color_stop_rgba(1, .42, .16, .09, a)
    cr.set_source(g); cr.fill_preserve(); cr.set_source_rgba(1, .7, .5, .55 * a); cr.set_line_width(3); cr.stroke()
    return pts

def name(cr, x, y, txt, col, size=40, a=1.0):
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(size); e = cr.text_extents(txt)
    cr.move_to(x - e[4] / 2, y); cr.text_path(txt); cr.set_source_rgba(0, 0, 0, .7 * a); cr.set_line_width(8); cr.stroke_preserve()
    cr.set_source_rgba(*rgb(col), a); cr.fill()

def hval(km):
    v = km if LANG == "ru" else km * 0.621371
    return (f"{v:.1f}".replace(".", ",") if LANG == "ru" else f"{v:.1f}") + f" {UNIT}"

MARS_SP = {}
def mars_sprite(rot):
    k = round(rot, 3)
    if k not in MARS_SP:
        MARS_SP.clear(); MARS_SP[k] = P.sprite("mars", 330, (-0.55, 0.35, 0.76), rot=rot, tilt=0.18)
    return MARS_SP[k]

def art(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, .1)
    if sc == 1:
        bg(cr, t); im = K.to_pil(s)
        sp, (cx, cy) = mars_sprite(-0.55 + t * 0.05); im.alpha_composite(sp, (int(540 - cx), int(900 - cy)))
        s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c2 = cairo.Context(s2)
        px, py = 540 - 330 * 0.36, 900 - 330 * 0.30            # Olympus marker (artistic position on the limb-lit side)
        g = ease((t - 0.3) / 0.4); pul = 1 + 0.15 * math.sin(t * 6)
        c2.arc(px, py, 34 * pul * g + 1, 0, 2 * math.pi); c2.set_source_rgba(1, .85, .3, .95 * g); c2.set_line_width(6); c2.stroke()
        c2.arc(px, py, 9 * g + .1, 0, 2 * math.pi); c2.set_source_rgba(1, .85, .3, g); c2.fill()
        c2.move_to(px + 34, py - 34); c2.line_to(px + 150, py - 150); c2.set_source_rgba(1, .85, .3, .9 * g); c2.set_line_width(4); c2.stroke()
        name(c2, px + 230, py - 165, N_OL, GOLD, 54, g); name(c2, 540, 1330, MARS_L, (240, 160, 120), 50, ease(t / .3))
        im.alpha_composite(K.to_pil(s2)); return im
    if sc == 5:
        # summit POV: almost flat plateau, horizon only ~3 km away, tiny explorer
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .04, .03, .06); g.add_color_stop_rgb(.5, .30, .15, .10); g.add_color_stop_rgb(.62, .55, .30, .18)
        cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill(); K.dust(cr, t, 9, 50, (1, .9, .8), .15)
        Rr = 5200; cy = 1060 + Rr
        cr.arc(540, cy, Rr, 0, 2 * math.pi); g2 = cairo.LinearGradient(0, 1000, 0, H); g2.add_color_stop_rgb(0, .62, .32, .18); g2.add_color_stop_rgb(1, .25, .11, .07)
        cr.set_source(g2); cr.fill()
        r = np.random.default_rng(3)
        for _ in range(140):
            x = r.uniform(0, W); y = r.uniform(1080, H); rr = r.uniform(2, 9) * (y - 1000) / 500
            cr.arc(x, y, rr, 0, 2 * math.pi); cr.set_source_rgba(.18, .08, .05, .55); cr.fill()
        # explorer
        x0, y0 = 540, 1330; hh = 210
        cr.set_source_rgb(.92, .92, .95)
        cr.arc(x0, y0 - hh * .86, hh * .11, 0, 2 * math.pi); cr.fill()
        cr.rectangle(x0 - hh * .11, y0 - hh * .74, hh * .22, hh * .36); cr.fill()
        cr.rectangle(x0 - hh * .10, y0 - hh * .40, hh * .08, hh * .40); cr.fill(); cr.rectangle(x0 + hh * .02, y0 - hh * .40, hh * .08, hh * .40); cr.fill()
        cr.set_source_rgb(.95, .7, .25); cr.arc(x0 + 6, y0 - hh * .86, hh * .07, -0.6, 0.9); cr.fill()
        # sight line to horizon + distance tag
        ga = ease((t - .6) / .5)
        cr.move_to(x0 + 20, y0 - hh * .86); cr.line_to(x0 + 20 + (980 - x0) * ga, 1062); cr.set_source_rgba(1, .9, .4, .9 * ga); cr.set_line_width(5); cr.set_dash([16, 10]); cr.stroke(); cr.set_dash([])
        name(cr, 820, 1010, "≈ 3 км" if LANG == "ru" else "≈ 2 mi", GOLD, 64, ga)
        name(cr, x0, y0 + 70, YOU, (255, 255, 255), 44, ease(t / .4))
        return K.to_pil(s)
    bg(cr, t, mars=False)
    if sc == 4:
        g = ease((t - 0.25) / 1.3)
        hpx = OL_H * PXKM * (1 - g) + OL_H * (980 / 600) * g          # true scale at the end: 22 km over 600 km -> ~36 px
        wpx = 600 * (1 - g) + 980 * g; x = OL_X * (1 - g) + 540 * g
        grid(cr, 1 - g)
        cr.rectangle(0, GROUND, W, H - GROUND); cr.set_source_rgb(.06, .05, .07); cr.fill()
        olympus(cr, x, GROUND, hpx, wpx)
        everest(cr, EV_X * (1 - g) + 980 * g, GROUND, EV_H * PXKM * (1 - g) + EV_H * (980 / 600) * g, 260 * (1 - g) + 6 * g, 1 - g)
        ra = ease((t - 1.5) / 0.4)
        if ra > 0:
            y = GROUND + 90
            cr.move_to(50, y); cr.line_to(50 + 980 * ra, y); cr.set_source_rgba(*rgb(CYAN), 1); cr.set_line_width(6); cr.stroke()
            for xx in (50, 50 + 980 * ra):
                cr.move_to(xx, y - 22); cr.line_to(xx, y + 22); cr.stroke()
            if ra > 0.95:
                if END_L:
                    for xx, lab in ((50, END_L), (1030, END_R)):
                        cr.arc(xx, GROUND - 4, 12, 0, 2 * math.pi); cr.set_source_rgba(1, .85, .3, 1); cr.fill()
                    name(cr, 170, y + 80, END_L, (255, 230, 160), 40); name(cr, 820, y + 80, END_R, (255, 230, 160), 40)
                name(cr, 540, GROUND - 90, "≈ 600 км" if LANG == "ru" else "≈ 370 mi", CYAN, 72)
        name(cr, 540, GROUND - 260 * (1 - g) - 30 * g - 120, N_OL, (255, 190, 150), 44, 1.0) if g < 0.05 else None
        return K.to_pil(s)
    grid(cr)
    hev = EV_H * PXKM; hol = OL_H * PXKM
    gro = 1.0
    if sc == 2: gro = ease((t - 0.15) / 1.6)
    olympus(cr, OL_X, GROUND, hol * gro, 600 * (0.55 + 0.45 * gro) if sc == 2 else 600)
    everest(cr, EV_X, GROUND, hev, 260)
    if sc == 3:
        for i in range(3):
            a = ease((t - 0.2 - i * 0.45) / 0.35)
            if a <= 0: continue
            frac = 1.0 if i < 2 else 0.5
            yb = GROUND - i * hev
            if i > 0:
                cr.save(); cr.rectangle(0, yb - hev * frac, W, hev * frac + 2); cr.clip()
                everest(cr, EV_X, yb, hev, 260, a, ghost=True); cr.restore()
            lab = f"×{i + 1}" if i < 2 else ("×2,5" if LANG == "ru" else "×2.5")
            name(cr, EV_X, yb - hev * frac * (0.35 if i == 0 else 0.45) + 18, lab, GOLD, 58, a)
    # climber flag on Everest + labels
    cr.move_to(EV_X + 6, GROUND - hev * 0.99); cr.line_to(EV_X + 6, GROUND - hev - 40); cr.set_source_rgb(1, 1, 1); cr.set_line_width(3); cr.stroke()
    cr.move_to(EV_X + 6, GROUND - hev - 40); cr.line_to(EV_X + 40, GROUND - hev - 30); cr.line_to(EV_X + 6, GROUND - hev - 20); cr.set_source_rgb(1, .3, .3); cr.fill()
    name(cr, EV_X, GROUND + 70, N_EV, (210, 225, 255), 42)
    name(cr, OL_X, GROUND + 70, N_OL, (255, 170, 120), 42)
    if sc in (0, 2, 6):
        name(cr, EV_X, GROUND - hev - 70, hval(EV_H), (220, 230, 255), 48)
    if sc == 2:
        name(cr, OL_X, GROUND - hol * gro - 40, hval(OL_H * gro), GOLD, 64)
    if sc in (0, 6):
        name(cr, OL_X, GROUND - hol - 40, hval(OL_H), GOLD, 58)
    if sc == 6:
        a = 0.6 + 0.4 * math.sin(t * 5); name(cr, 540, 860, "?", GOLD, 170, a)
    return K.to_pil(s)

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.35)
    l1, l2, col = TXT[sc]
    im = K.headline(im, l1, l2, col, t, instant=(sc == 0), y=130)
    if sc == 0 and t >= STAMP_T: im = K.stamp(im, STAMP_W, t - STAMP_T, 540, 900, col=RED, rot=-8)
    return K.chip(im, CHIP[sc], t, y=395)

if os.environ.get("PREVIEW"):
    TT = {0: 3.0, 1: 1.5, 2: 2.5, 3: 2.6, 4: 2.6, 5: 2.0, 6: 1.5}
    for sc in range(NS):
        draw(sc, min(TT[sc], D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "Olympus_EN" if LANG == "en" else "Olympus_RU", NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "piano"), seed=242, lang=LANG))
