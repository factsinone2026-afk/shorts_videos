"""What If #1 (EN): «What if you stopped sleeping?»  Facts: CDC/NIOSH — 17 h awake ≈ BAC 0.05 %, 24 h ≈ 0.10 % (US driving
limit 0.08); microsleeps up to 30 s (CDC); Randy Gardner, 17, stayed awake 11 days 24 min in 1964 and had hallucinations
(Wikipedia/NPR); Guinness stopped monitoring the record in 1997 for safety. usage: python3 whatif_sleep.py OUTDIR [PREVIEW=1]"""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K, whatif_common as C
from myth_kit import W, H, ease, back
from whatif_common import YEL, WHITE, PINK, CYAN, RED, GREEN, rgb
import cairocffi as cairo
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LINES = [["What if you stopped sleeping?", "Here's what happens, hour by hour."],
         "After seventeen hours awake, your brain works like you've had a drink.",
         "After a full day, it's like being legally drunk.",
         "Then your brain starts switching off for seconds. Microsleeps.",
         "After several days, people start seeing things that aren't there.",
         "The record? Seventeen-year-old Randy Gardner. Eleven days, in 1964.",
         "Guinness stopped tracking this record. It's too dangerous.",
         "What's the longest you've stayed awake? Comment below!",
         "Follow for a new what if every day.",
         "Quick question:"]
TXT = [("WHAT IF YOU", "STOPPED SLEEPING?", YEL), ("LIKE A BLOOD", "ALCOHOL OF 0.05%", YEL), ("AS IMPAIRED AS", "BEING DRUNK", RED),
       ("MICROSLEEPS:", "BRAIN SWITCHES OFF", CYAN), ("YOU START", "SEEING THINGS", PINK), ("THE RECORD:", "11 DAYS AWAKE", YEL),
       ("TOO DANGEROUS —", "RECORD CLOSED", RED), ("YOUR LONGEST", "TIME AWAKE?", YEL)]
TIME = ["", "17 HOURS", "24 HOURS", "1+ DAY", "SEVERAL DAYS", "11 DAYS", "SINCE 1997", ""]
CHIP = ["", "Source: CDC / NIOSH", "0.10% — above the 0.08% US driving limit", "Up to 30 seconds — CDC",
        "Reported in Randy Gardner's 1964 experiment", "Randy Gardner, age 17, San Diego", "Guinness, 1997 · Don't try this", "Tell me in the comments ↓"]
LANG = os.environ.get("LANG_", "en")
if LANG == "ru":
    LINES = [["Что будет, если перестать спать?", "Смотри по часам."],
         "Через семнадцать часов без сна мозг работает, как у слегка выпившего.",
         "Через сутки — как у пьяного.",
         "Потом мозг начинает отключаться на секунды. Это микросон.",
         "Через несколько суток человек видит то, чего нет.",
         "Рекорд — семнадцатилетний Рэнди Гарднер. Одиннадцать суток, в шестьдесят четвёртом году.",
         "Книга Гиннесса перестала фиксировать этот рекорд. Слишком опасно.",
         "А сколько ты максимум не спал? Напиши!",
         "Подпишись — завтра новое «что если».",
         "Итак, вопрос:"]
    TXT = [("ЧТО БУДЕТ, ЕСЛИ", "ПЕРЕСТАТЬ СПАТЬ?", YEL), ("КАК ПОСЛЕ", "0,5 ‰ АЛКОГОЛЯ", YEL), ("КАК У", "ПЬЯНОГО", RED),
       ("МИКРОСОН:", "МОЗГ ОТКЛЮЧАЕТСЯ", CYAN), ("НАЧИНАЮТСЯ", "ГАЛЛЮЦИНАЦИИ", PINK), ("РЕКОРД:", "11 СУТОК БЕЗ СНА", YEL),
       ("СЛИШКОМ ОПАСНО —", "РЕКОРД ЗАКРЫТ", RED), ("А ТВОЙ", "РЕКОРД?", YEL)]
    TIME = ["", "17 ЧАСОВ", "24 ЧАСА", "БОЛЬШЕ СУТОК", "НЕСКОЛЬКО СУТОК", "11 СУТОК", "С 1997 ГОДА", ""]
    CHIP = ["", "Источник: CDC (США)", "1 ‰ — выше лимита для водителей в США", "До 30 секунд — CDC",
        "Так было в опыте Рэнди Гарднера, 1964", "Рэнди Гарднер, 17 лет, Сан-Диего", "Книга Гиннесса, 1997 · Не повторяй!", "Пиши в комментариях ↓"]
NS = 8
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG); D = K.durations(CLIPS, NS)

def face(cr, x, y, s, lid=0.5, t=0.0, bags=0.0):
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    # shoulders + hoodie
    g = cairo.LinearGradient(0, 230, 0, 700); g.add_color_stop_rgb(0, 0.22, 0.26, 0.42); g.add_color_stop_rgb(1, 0.10, 0.11, 0.2)
    cr.move_to(-380, 700); cr.curve_to(-380, 380, -200, 300, 0, 300); cr.curve_to(200, 300, 380, 380, 380, 700); cr.close_path(); cr.set_source(g); cr.fill()
    cr.rectangle(-70, 190, 140, 140); cr.set_source_rgb(0.80, 0.60, 0.48); cr.fill()                       # neck
    for ex in (-262, 262):                                                                                 # ears
        cr.save(); cr.translate(ex, -10); cr.scale(0.55, 1); cr.arc(0, 0, 60, 0, 2 * math.pi); cr.restore(); cr.set_source_rgb(0.86, 0.66, 0.54); cr.fill()
    g = cairo.RadialGradient(-70, -90, 20, 0, 0, 330); g.add_color_stop_rgb(0, 0.98, 0.84, 0.72); g.add_color_stop_rgb(1, 0.80, 0.58, 0.46)
    cr.save(); cr.scale(0.9, 1.05); cr.arc(0, 0, 285, 0, 2 * math.pi); cr.restore(); cr.set_source(g); cr.fill()
    # messy hair
    cr.move_to(-265, -40); cr.curve_to(-300, -260, -120, -360, 20, -330); cr.curve_to(170, -330, 300, -250, 262, -40)
    cr.curve_to(240, -150, 180, -200, 120, -190); cr.line_to(150, -240); cr.line_to(60, -200); cr.line_to(40, -250); cr.line_to(-20, -195)
    cr.line_to(-60, -240); cr.line_to(-110, -190); cr.curve_to(-180, -200, -240, -150, -265, -40); cr.close_path()
    cr.set_source_rgb(0.18, 0.12, 0.09); cr.fill()
    for ex in (-105, 105):
        cr.save(); cr.translate(ex, -10); cr.scale(1, 0.6); cr.arc(0, 0, 62, 0, 2 * math.pi); cr.restore(); cr.set_source_rgb(0.97, 0.95, 0.94); cr.fill()
        cr.arc(ex, -10, 26, 0, 2 * math.pi); cr.set_source_rgb(0.28, 0.38, 0.55); cr.fill()
        cr.arc(ex, -10, 12, 0, 2 * math.pi); cr.set_source_rgb(0.05, 0.05, 0.08); cr.fill()
        cr.rectangle(ex - 72, -10 - 44, 144, 88 * lid); cr.set_source_rgb(0.86, 0.66, 0.54); cr.fill()      # eyelid
        cr.move_to(ex - 66, -54 + 88 * lid); cr.line_to(ex + 66, -54 + 88 * lid); cr.set_source_rgb(0.3, 0.2, 0.16); cr.set_line_width(6); cr.stroke()
        cr.move_to(ex - 60, -82); cr.line_to(ex + 55, -78 + (8 if ex < 0 else -8)); cr.set_source_rgb(0.2, 0.13, 0.1); cr.set_line_width(14); cr.stroke()   # brows
        if bags > 0:
            cr.arc(ex, 36, 54, 0.25, math.pi - 0.25); cr.set_source_rgba(0.45, 0.28, 0.40, 0.6 * bags); cr.set_line_width(11); cr.stroke()
    cr.move_to(-20, 30); cr.curve_to(-30, 80, -10, 95, 20, 92); cr.set_source_rgba(0.55, 0.36, 0.28, 0.8); cr.set_line_width(6); cr.stroke()   # nose
    cr.move_to(-60, 160); cr.curve_to(-20, 150, 20, 150, 60, 158); cr.set_source_rgb(0.45, 0.22, 0.2); cr.set_line_width(9); cr.stroke()     # flat tired mouth
    cr.restore()

def meter(cr, val, t, legal=0.08):
    x0, y0, w, h = 160, 760, 760, 120
    g = ease(t / 0.8); v = val * g
    cr.rectangle(x0, y0, w, h); cr.set_source_rgba(1, 1, 1, 0.08); cr.fill()
    cr.rectangle(x0, y0, w * min(1, v / 0.12), h); cr.set_source_rgb(*(rgb(RED) if v >= legal else rgb(YEL))); cr.fill()
    lx = x0 + w * legal / 0.12; cr.move_to(lx, y0 - 30); cr.line_to(lx, y0 + h + 30); cr.set_source_rgb(1, 1, 1); cr.set_line_width(5); cr.set_dash([12, 8]); cr.stroke(); cr.set_dash([])
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(34); cr.move_to(lx - 110, y0 + h + 70); cr.set_source_rgb(1, 1, 1); cr.show_text("US limit 0.08%" if LANG != "ru" else "лимит США 0,8 ‰")
    C.bigtext(cr, 540, y0 - 80, f"BAC {v:.2f}%" if LANG != "ru" else f"{v * 10:.1f} ‰".replace(".", ","), 96, rgb(RED) if v >= legal else rgb(YEL))
    # beer glass
    cr.save(); cr.translate(540, 1130)
    cr.move_to(-90, -130); cr.line_to(-70, 130); cr.line_to(70, 130); cr.line_to(90, -130); cr.close_path()
    cr.set_source_rgba(1, 1, 1, 0.15); cr.fill_preserve(); cr.set_source_rgba(1, 1, 1, 0.8); cr.set_line_width(6); cr.stroke()
    lvl = 130 - 230 * min(1, v / 0.10)
    cr.move_to(-87 + (130 - lvl) * 0.0, lvl); cr.line_to(-70, 130); cr.line_to(70, 130); cr.line_to(87, lvl); cr.close_path()
    cr.set_source_rgba(1, 0.72, 0.15, 0.9); cr.fill(); cr.restore()

def calendar(cr, n_crossed, t):
    for i in range(12):
        x = 190 + (i % 4) * 233; y = 720 + (i // 4) * 220
        cr.rectangle(x - 95, y - 85, 190, 170); cr.set_source_rgba(1, 1, 1, 0.92 if i < 11 else 0.25); cr.fill()
        cr.rectangle(x - 95, y - 85, 190, 44); cr.set_source_rgb(*rgb(RED)); cr.fill()
        if i < 11:
            C.bigtext(cr, x, y + 55, f"{i + 1}", 72, (0.1, 0.1, 0.15))
            k = ease((t - 0.15 * i) / 0.2)
            if k > 0 and i < n_crossed: C.cross(cr, x, y + 20, 55 * k, 0.9)

def art(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, 0.1)
    if sc == 0:
        C.bg(cr, t, 1, glowc=(0.2, 0.2, 0.7)); face(cr, 540, 1000, 1.1, lid=0.55 + 0.1 * math.sin(t * 2), bags=1.0)
        C.bigtext(cr, 800, 680, "Z", 110, (1, 1, 1), 0.8); C.bigtext(cr, 880, 590, "z", 80, (1, 1, 1), 0.6); C.bigtext(cr, 940, 520, "z", 60, (1, 1, 1), 0.4)
    elif sc == 1: C.bg(cr, t, 2); meter(cr, 0.05, t)
    elif sc == 2: C.bg(cr, t, 3, glowc=(0.7, 0.15, 0.15)); meter(cr, 0.10, t)
    elif sc == 3:
        C.bg(cr, t, 4, glowc=(0.1, 0.5, 0.8)); blink = 1.0 if (t % 1.2) > 0.6 else 0.6 + 0.4 * ((t % 1.2) / 0.6)
        face(cr, 540, 1000, 1.0, lid=blink, bags=1.0)
        if blink > 0.95: C.bigtext(cr, 540, 760, "OFF" if LANG != "ru" else "ВЫКЛ", 90, rgb(CYAN))
    elif sc == 4:
        C.bg(cr, t, 5, glowc=(0.7, 0.2, 0.6)); face(cr, 540, 1080, 0.9, lid=0.45, bags=1.0)
        for i in range(6):   # floating hallucination shapes
            a = t * 0.8 + i; x = 540 + math.cos(a) * 380; y = 800 + math.sin(a * 1.3) * 180
            cr.arc(x, y, 40 + 15 * math.sin(t * 3 + i), 0, 2 * math.pi)
            cr.set_source_rgba(*[(1, 0.4, 0.7), (0.4, 0.9, 1), (1, 0.85, 0.3)][i % 3], 0.55); cr.fill()
    elif sc == 5: C.bg(cr, t, 6); calendar(cr, 11, t)
    elif sc == 6:
        C.bg(cr, t, 7, glowc=(0.7, 0.15, 0.15))
        cr.arc(540, 980, 260, 0, 2 * math.pi); cr.set_source_rgb(*rgb(RED)); cr.fill()
        cr.rectangle(370, 940, 340, 80); cr.set_source_rgb(1, 1, 1); cr.fill()
        C.bigtext(cr, 540, 1340, "DON'T TRY THIS" if LANG != "ru" else "НЕ ПОВТОРЯЙ", 70, (1, 1, 1))
    elif sc == 7:
        C.bg(cr, t, 8); face(cr, 540, 1000, 1.0, lid=0.5, bags=0.6)
        C.bigtext(cr, 860, 700, "?", 200, rgb(YEL), 0.8 + 0.2 * math.sin(t * 4))
    return K.vignette(K.to_pil(s), 0.45)

def draw(sc, t, L):
    im = art(sc, t, L); l1, l2, col = TXT[sc]
    im = C.headline(im, l1, l2, col, t, instant=(sc == 0))
    im = C.time_pill(im, TIME[sc], t, sc - 1, 6) if 1 <= sc <= 6 else im
    return K.chip(im, CHIP[sc], t, y=1430)

if os.environ.get("PREVIEW"):
    for sc in range(NS): draw(sc, 0.0 if sc == 0 else min(1.6, D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    C.outro(1.6).convert("RGB").save(f"{OUT}/prev_outro.jpg"); print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()
print(K.render(OUT, "WhatIf_Sleep" + ("_RU" if LANG == "ru" else ""), NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "piano"), seed=401, lang=LANG, outro=C.outro))
