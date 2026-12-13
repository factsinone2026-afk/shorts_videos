"""What If #3 (EN): «What if you swallowed gum?»  Facts: Mayo Clinic — body can't digest gum, it doesn't stay in the stomach,
passes intact in stool; rare blockages with large amounts (esp. children); typical transit 2–5 days (Mayo via VERIFY);
gum base largely synthetic (Cleveland Clinic); scans don't show years-old gum (Scientific American).
usage: python3 whatif_gum.py OUTDIR [PREVIEW=1]"""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K, whatif_common as C
from myth_kit import W, H, ease, back
from whatif_common import YEL, WHITE, PINK, CYAN, RED, GREEN, rgb
import cairocffi as cairo
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LINES = [["What if you swallowed your gum?", "Does it really stay for seven years?"],
         "Down it goes, straight to your stomach.",
         "Your body can't digest it. Gum base is mostly synthetic.",
         "But it doesn't stick. It just moves along with everything else.",
         "In a few days, it leaves your body.",
         "Seven years? Total myth. Doctors don't find old gum inside people.",
         "Just don't swallow a lot. Big wads can cause blockages, especially in kids.",
         "Who told you the seven-year myth? Comment below!",
         "Follow for a new what if every day.",
         "Quick question:"]
TXT = [("WHAT IF YOU", "SWALLOWED GUM?", PINK), ("DOWN IT GOES", "TO YOUR STOMACH", PINK), ("YOUR BODY CAN'T", "DIGEST GUM BASE", YEL),
       ("BUT IT DOESN'T", "GET STUCK", GREEN), ("A FEW DAYS LATER", "IT'S GONE", GREEN), ("SEVEN YEARS?", "MYTH!", RED),
       ("BUT DON'T", "SWALLOW A LOT", RED), ("WHO TOLD YOU", "THE 7-YEAR MYTH?", YEL)]
TIME = ["", "1 SECOND", "1 HOUR", "1 DAY", "2–5 DAYS", "7 YEARS?", "CAREFUL", ""]
CHIP = ["", "", "Source: Mayo Clinic", "It moves through like other food", "Normal digestion time — Mayo Clinic",
        "Scans don't show old gum — Scientific American", "Large amounts can block intestines — Mayo Clinic", "Tell me in the comments ↓"]
LANG = os.environ.get("LANG_", "en")
if LANG == "ru":
    LINES = [["Что будет, если проглотить жвачку?", "Она правда останется на семь лет?"],
         "Она проскальзывает прямо в желудок.",
         "Организм не может её переварить. Основа жвачки в основном синтетическая.",
         "Но она не прилипает. Она просто движется дальше вместе с едой.",
         "Через несколько дней она выходит из организма.",
         "Семь лет? Это миф. Врачи не находят внутри старую жвачку.",
         "Только не глотай много. Большой комок может закупорить кишечник, особенно у детей.",
         "Кто рассказал тебе про семь лет? Напиши!",
         "Подпишись — завтра новое «что если».",
         "Итак, вопрос:"]
    TXT = [("ЧТО БУДЕТ, ЕСЛИ", "ПРОГЛОТИТЬ ЖВАЧКУ?", PINK), ("ОНА ПОПАДАЕТ", "В ЖЕЛУДОК", PINK), ("ОРГАНИЗМ НЕ МОЖЕТ", "ЕЁ ПЕРЕВАРИТЬ", YEL),
       ("НО ОНА", "НЕ ЗАСТРЕВАЕТ", GREEN), ("ЧЕРЕЗ ПАРУ ДНЕЙ", "ЕЁ НЕТ", GREEN), ("СЕМЬ ЛЕТ?", "МИФ!", RED),
       ("НО НЕ ГЛОТАЙ", "МНОГО", RED), ("КТО ТЕБЕ РАССКАЗАЛ", "ПРО 7 ЛЕТ?", YEL)]
    TIME = ["", "1 СЕКУНДА", "1 ЧАС", "1 ДЕНЬ", "2–5 ДНЕЙ", "7 ЛЕТ?", "ОСТОРОЖНО", ""]
    CHIP = ["", "", "Источник: клиника Мэйо (США)", "Движется, как обычная еда", "Обычное время пищеварения — клиника Мэйо",
        "На снимках старой жвачки нет — Scientific American", "Большой комок может закупорить кишечник — клиника Мэйо", "Пиши в комментариях ↓"]
NS = 8
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG); D = K.durations(CLIPS, NS)

# digestive path (screen coords): mouth → esophagus → stomach → small intestine loops → colon → exit
PATH = [(540, 700), (540, 820), (545, 930), (580, 990), (640, 1020), (660, 1060), (600, 1100), (480, 1110), (440, 1150), (520, 1180),
        (640, 1190), (660, 1230), (560, 1260), (440, 1250), (400, 1210), (380, 1140), (390, 1060), (420, 1300), (520, 1360), (540, 1420)]
def point_on(prog):
    segs = [math.dist(PATH[i], PATH[i + 1]) for i in range(len(PATH) - 1)]; L = sum(segs) * prog
    for i, sg in enumerate(segs):
        if L <= sg: k = L / sg; return (PATH[i][0] + (PATH[i + 1][0] - PATH[i][0]) * k, PATH[i][1] + (PATH[i + 1][1] - PATH[i][1]) * k)
        L -= sg
    return PATH[-1]
def body(cr, t, upto=1.0):
    # human torso: neck, broad shoulders, upper arms
    g = cairo.LinearGradient(160, 0, 920, 0); g.add_color_stop_rgba(0, 0.28, 0.32, 0.58, 0.45); g.add_color_stop_rgba(0.5, 0.45, 0.5, 0.82, 0.55); g.add_color_stop_rgba(1, 0.28, 0.32, 0.58, 0.45)
    cr.move_to(475, 520); cr.line_to(480, 640); cr.curve_to(330, 650, 200, 670, 170, 760); cr.line_to(140, 1300); cr.line_to(230, 1310)
    cr.line_to(260, 880); cr.curve_to(270, 1100, 300, 1350, 340, 1520); cr.line_to(740, 1520); cr.curve_to(780, 1350, 810, 1100, 820, 880)
    cr.line_to(850, 1310); cr.line_to(940, 1300); cr.line_to(910, 760); cr.curve_to(880, 670, 750, 650, 600, 640); cr.line_to(605, 520); cr.close_path()
    cr.set_source(g); cr.fill()
    cr.save(); cr.translate(620, 1000); cr.rotate(-0.4); cr.scale(1.2, 0.8); cr.arc(0, 0, 75, 0, 2 * math.pi); cr.restore()   # stomach
    cr.set_source_rgba(1, 0.55, 0.6, 0.35); cr.fill()
    cr.move_to(*PATH[0])
    for p in PATH[1:]: cr.line_to(*p)
    cr.set_source_rgba(1, 0.6, 0.65, 0.55); cr.set_line_width(26); cr.set_line_join(1); cr.set_line_cap(1); cr.stroke()
def gum(cr, x, y, r=34, t=0.0, a=1.0):
    g = cairo.RadialGradient(x - r * 0.3, y - r * 0.3, 2, x, y, r); g.add_color_stop_rgba(0, 1, 0.75, 0.85, a); g.add_color_stop_rgba(1, 0.95, 0.35, 0.6, a)
    cr.save(); cr.translate(x, y); cr.scale(1 + 0.06 * math.sin(t * 5), 1 - 0.06 * math.sin(t * 5)); cr.translate(-x, -y)
    cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source(g); cr.fill(); cr.restore()
def warn(cr, x, y, s):
    cr.move_to(x, y - s); cr.line_to(x + s * 1.1, y + s * 0.8); cr.line_to(x - s * 1.1, y + s * 0.8); cr.close_path()
    cr.set_source_rgb(*rgb(YEL)); cr.fill(); C.bigtext(cr, x, y + s * 0.6, "!", s * 1.2, (0.1, 0.08, 0.1))

def art(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, 0.1)
    if sc == 0:
        C.bg(cr, t, 1, glowc=(0.8, 0.2, 0.5)); body(cr, t); gum(cr, 620, 1000, 44, t)
        cr.move_to(660, 980); cr.line_to(800, 860); cr.set_source_rgb(1, 1, 1); cr.set_line_width(5); cr.stroke()
        cr.rectangle(700, 740, 300, 130); cr.set_source_rgb(*rgb(RED)); cr.fill(); C.bigtext(cr, 850, 830, "7 YEARS?" if LANG != "ru" else "7 ЛЕТ?", 62, (1, 1, 1))
    elif sc in (1, 2, 3, 4):
        C.bg(cr, t, sc + 1, glowc=(0.8, 0.2, 0.5)); body(cr, t)
        p0, p1 = {1: (0.0, 0.17), 2: (0.17, 0.2), 3: (0.2, 0.8), 4: (0.8, 1.0)}[sc]
        x, y = point_on(p0 + (p1 - p0) * ease(k / 0.85)); gum(cr, x, y, 30, t)
        if sc == 2:
            for i in range(8):
                a = t * 2 + i; cr.arc(620 + math.cos(a) * 70, 1000 + math.sin(a * 1.4) * 40, 8, 0, 2 * math.pi)
                cr.set_source_rgba(0.6, 1, 0.5, 0.6); cr.fill()
        if sc == 4 and k > 0.85: C.bigtext(cr, 540, 1500, "BYE!" if LANG != "ru" else "ПОКА!", 90, rgb(GREEN), ease((k - 0.85) / 0.15))
    elif sc == 5:
        C.bg(cr, t, 6, glowc=(0.8, 0.2, 0.2))
        cr.rectangle(290, 700, 500, 460); cr.set_source_rgb(1, 1, 1); cr.fill(); cr.rectangle(290, 700, 500, 110); cr.set_source_rgb(*rgb(RED)); cr.fill()
        C.bigtext(cr, 540, 1050, "7 YEARS" if LANG != "ru" else "7 ЛЕТ", 92, (0.1, 0.1, 0.15)); C.cross(cr, 540, 950, 200 * ease((t - 0.4) / 0.3), 0.9)
    elif sc == 6:
        C.bg(cr, t, 7, glowc=(0.8, 0.5, 0.1))
        for i in range(9): gum(cr, 320 + (i % 3) * 220, 1000 + (i // 3) * 150, 60, t + i)
        warn(cr, 540, 760, 120)
    elif sc == 7:
        C.bg(cr, t, 8, glowc=(0.8, 0.2, 0.5)); body(cr, t); gum(cr, 620, 1000, 44, t)
        C.bigtext(cr, 860, 720, "?", 200, rgb(YEL), 0.8 + 0.2 * math.sin(t * 4))
    return K.vignette(K.to_pil(s), 0.45)

def draw(sc, t, L):
    im = art(sc, t, L); l1, l2, col = TXT[sc]
    im = C.headline(im, l1, l2, col, t, instant=(sc == 0))
    im = C.time_pill(im, TIME[sc], t, sc - 1, 6) if 1 <= sc <= 6 else im
    return K.chip(im, CHIP[sc], t, y=1440)

if os.environ.get("PREVIEW"):
    for sc in range(NS): draw(sc, 0.0 if sc == 0 else min(1.8, D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()
print(K.render(OUT, "WhatIf_Gum" + ("_RU" if LANG == "ru" else ""), NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "synthwave"), seed=405, lang=LANG, outro=C.outro))
