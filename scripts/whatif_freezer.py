"""What If #2 (EN): «What if you put your phone in the freezer?»  Facts (Apple support 118431/HT201678): iPhone works at
0–35 °C (32–95 °F), storage −20–45 °C; very cold → battery life temporarily shorter, device may turn off, may not charge;
battery returns to normal when warm; heat can permanently shorten battery life; avoid dramatic temperature/humidity changes
(condensation). Home freezer ≈ 0 °F / −18 °C. usage: python3 whatif_freezer.py OUTDIR [PREVIEW=1]"""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K, whatif_common as C
from myth_kit import W, H, ease, back
from whatif_common import YEL, WHITE, PINK, CYAN, RED, GREEN, rgb
import cairocffi as cairo
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LINES = [["What if you put your phone in the freezer?", "Let's see, minute by minute."],
         "Phones are built to work from thirty-two to ninety-five degrees.",
         "A freezer is about zero degrees. Way too cold.",
         "The battery drains fast. Cold slows down its chemistry.",
         "Then the phone may shut down. And it won't charge.",
         ["The real danger comes when you take it out.", "Warm air hits the cold phone, and water condenses inside."],
         "Good news: the cold effect is temporary. Heat is actually worse.",
         "Ever left your phone in a hot car? Tell me below!",
         "Follow for a new what if every day.",
         "Quick question:"]
TXT = [("WHAT IF YOU PUT YOUR", "PHONE IN THE FREEZER?", CYAN), ("PHONES WORK FROM", "32°F TO 95°F", GREEN), ("A FREEZER IS", "ABOUT 0°F", CYAN),
       ("THE BATTERY", "DROPS FAST", YEL), ("IT CAN", "SHUT DOWN", RED), ("THE REAL DANGER:", "WATER INSIDE", CYAN),
       ("THE COLD EFFECT", "IS TEMPORARY", GREEN), ("EVER LEFT YOUR PHONE", "IN A HOT CAR?", YEL)]
TIME = ["", "0 MIN", "1 MIN", "10 MIN", "30 MIN", "TAKE IT OUT", "1 HOUR LATER", ""]
CHIP = ["", "0–35°C · Apple's official range", "About −18°C — far below the range", "Cold slows the battery's chemistry",
        "It may also refuse to charge — Apple", "Warm air + cold phone = condensation", "Heat can hurt the battery for good — Apple",
        "Tell me in the comments ↓"]
LANG = os.environ.get("LANG_", "en")
if LANG == "ru":
    LINES = [["Что будет, если положить телефон в морозилку?", "Смотрим по минутам."],
         "Телефоны работают от нуля до тридцати пяти градусов тепла.",
         "А в морозилке — минус восемнадцать. Слишком холодно.",
         "Заряд тает прямо на глазах. Холод замедляет химию батареи.",
         "Потом телефон может выключиться. И не будет заряжаться.",
         ["Главная опасность — когда ты его достанешь.", "Тёплый воздух встречает холодный телефон, и внутри появляется вода."],
         "Хорошая новость: от холода батарея страдает временно. Жара хуже.",
         "А ты оставлял телефон в машине на солнце? Напиши!",
         "Подпишись — завтра новое «что если».",
         "Итак, вопрос:"]
    TXT = [("ЧТО БУДЕТ, ЕСЛИ ПОЛОЖИТЬ", "ТЕЛЕФОН В МОРОЗИЛКУ?", CYAN), ("ТЕЛЕФОН РАБОТАЕТ", "ОТ 0 ДО 35 °C", GREEN), ("В МОРОЗИЛКЕ", "−18 °C", CYAN),
       ("БАТАРЕЯ", "САДИТСЯ", YEL), ("ТЕЛЕФОН", "ВЫКЛЮЧАЕТСЯ", RED), ("ГЛАВНАЯ ОПАСНОСТЬ:", "ВОДА ВНУТРИ", CYAN),
       ("ВРЕД ОТ ХОЛОДА", "ВРЕМЕННЫЙ", GREEN), ("ОСТАВЛЯЛ ТЕЛЕФОН", "В ЖАРКОЙ МАШИНЕ?", YEL)]
    TIME = ["", "0 МИН", "1 МИН", "10 МИН", "30 МИН", "ДОСТАЛ", "ЧЕРЕЗ ЧАС", ""]
    CHIP = ["", "Официальные данные Apple", "Намного ниже допустимого", "Холод замедляет химию батареи",
        "Может и не заряжаться — Apple", "Тёплый воздух + холодный телефон = конденсат", "Жара может испортить батарею навсегда — Apple",
        "Пиши в комментариях ↓"]
NS = 8
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG); D = K.durations(CLIPS, NS)

def freezer(cr, t, open_=1.0):
    x0, y0, w, h = 190, 640, 700, 820
    g = cairo.LinearGradient(x0, 0, x0 + w, 0); g.add_color_stop_rgb(0, 0.80, 0.86, 0.92); g.add_color_stop_rgb(1, 0.62, 0.70, 0.80)
    cr.rectangle(x0, y0, w, h); cr.set_source(g); cr.fill()
    cr.rectangle(x0 + 30, y0 + 30, w - 60, h - 60); g2 = cairo.LinearGradient(0, y0, 0, y0 + h)
    g2.add_color_stop_rgb(0, 0.70, 0.86, 1.0); g2.add_color_stop_rgb(1, 0.45, 0.62, 0.85); cr.set_source(g2); cr.fill()
    for yy in (y0 + 290, y0 + 560):
        cr.rectangle(x0 + 30, yy, w - 60, 14); cr.set_source_rgba(1, 1, 1, 0.7); cr.fill()
    rng = np.random.default_rng(2)
    for _ in range(80):                                   # frost speckle
        px, py = rng.uniform(x0 + 30, x0 + w - 30), rng.choice([rng.uniform(y0 + 30, y0 + 90), rng.uniform(y0 + h - 90, y0 + h - 30)])
        cr.arc(px, py, rng.uniform(3, 10), 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.6); cr.fill()
    if open_ < 1:   # door swinging
        cr.rectangle(x0, y0, w * (1 - open_), h); cr.set_source_rgb(0.86, 0.9, 0.95); cr.fill()

def thermo(cr, t, mark_f, show_range=True):
    x, top, bot = 540, 640, 1360
    ru = LANG == "ru"
    def fy(f): return bot - (f + 20) / (120 + 20) * (bot - top)
    def c2f(c): return c * 9 / 5 + 32
    cr.rectangle(x - 40, top, 80, bot - top); cr.set_source_rgba(1, 1, 1, 0.12); cr.fill()
    if show_range:
        cr.rectangle(x - 40, fy(95), 80, fy(32) - fy(95)); cr.set_source_rgba(*rgb(GREEN), 0.75); cr.fill()
        for f, lab in ((95, "95°F" if not ru else "+35 °C"), (32, "32°F" if not ru else "0 °C")):
            cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(44); cr.move_to(x + 70, fy(f) + 15); cr.set_source_rgb(1, 1, 1); cr.show_text(lab)
    g = ease(t / 0.8); f = 70 + (mark_f - 70) * g
    cr.rectangle(x - 18, fy(f), 36, bot - fy(f) + 40); cr.set_source_rgb(*(rgb(CYAN) if f < 32 else rgb(RED))); cr.fill()
    cr.arc(x, bot + 60, 70, 0, 2 * math.pi); cr.fill()
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(52); lab = f"{f:.0f}°F" if not ru else f"{(f - 32) * 5 / 9:+.0f} °C".replace("-", "−"); e = cr.text_extents(lab)
    cr.move_to(x - 70 - e[4], fy(f) + 18); cr.set_source_rgb(*(rgb(CYAN) if f < 32 else (1, 1, 1))); cr.show_text(lab)

def art(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, 0.1)
    if sc == 0:
        C.bg(cr, t, 1, glowc=(0.2, 0.5, 0.9)); freezer(cr, t); C.phone(cr, 540, 1050, 0.75, battery=0.9, frost=0.5, t=t); C.snowflakes(cr, t, 30)
    elif sc == 1: C.bg(cr, t, 2, glowc=(0.2, 0.7, 0.4)); thermo(cr, t, 70)
    elif sc == 2: C.bg(cr, t, 3, glowc=(0.2, 0.5, 0.9)); thermo(cr, t, 0); C.snowflakes(cr, t, 25, 0.5)
    elif sc == 3:
        C.bg(cr, t, 4, glowc=(0.2, 0.5, 0.9)); C.snowflakes(cr, t, 30)
        C.phone(cr, 540, 1000, 1.0, battery=max(0.08, 0.85 - 0.75 * ease(k / 0.85)), frost=0.6 + 0.4 * k, t=t)
    elif sc == 4:
        C.bg(cr, t, 5, glowc=(0.6, 0.15, 0.15)); C.snowflakes(cr, t, 30)
        C.phone(cr, 540, 1000, 1.0, screen=(0.02, 0.02, 0.03), battery=0.0, frost=1.0, t=t)
        C.bigtext(cr, 540, 1420, "SHUT DOWN" if LANG != "ru" else "ВЫКЛЮЧИЛСЯ", 80, rgb(RED), 0.6 + 0.4 * math.sin(t * 6))
    elif sc == 5:
        C.bg(cr, t, 6, top=(0.20, 0.10, 0.06), bot=(0.05, 0.02, 0.02), glowc=(0.9, 0.5, 0.2))
        C.phone(cr, 540, 1000, 1.0, battery=0.12, frost=max(0, 1 - 2 * k), drops=min(1, 0.2 + 1.2 * k), t=t)
    elif sc == 6:
        C.bg(cr, t, 7, glowc=(0.2, 0.7, 0.4)); C.phone(cr, 540, 1000, 1.0, battery=min(1, 0.12 + 0.75 * ease(k / 0.8)), t=t)
    elif sc == 7:
        C.bg(cr, t, 8, top=(0.25, 0.12, 0.05), bot=(0.06, 0.02, 0.02), glowc=(1, 0.5, 0.1))
        K.glow(cr, 860, 700, 260, (1, 0.8, 0.2), 0.7); cr.arc(860, 700, 110, 0, 2 * math.pi); cr.set_source_rgb(1, 0.82, 0.25); cr.fill()
        C.phone(cr, 520, 1050, 0.95, battery=0.6, t=t, rot=-0.08)
    return K.vignette(K.to_pil(s), 0.45)

def draw(sc, t, L):
    im = art(sc, t, L); l1, l2, col = TXT[sc]
    im = C.headline(im, l1, l2, col, t, instant=(sc == 0))
    im = C.time_pill(im, TIME[sc], t, sc - 1, 6) if 1 <= sc <= 6 else im
    return K.chip(im, CHIP[sc], t, y=1480)

if os.environ.get("PREVIEW"):
    for sc in range(NS): draw(sc, 0.0 if sc == 0 else min(1.8, D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()
print(K.render(OUT, "WhatIf_Freezer" + ("_RU" if LANG == "ru" else ""), NS, D, CLIPS, draw, style=os.environ.get("MUSIC", "future"), seed=403, lang=LANG, outro=C.outro))
