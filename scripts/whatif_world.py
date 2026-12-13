"""«What If…» world scenarios (RU «А что если?» / EN «What If Daily»), Dec 2026. One script, three stories: SCEN=spin|jump|moon.
spin — Earth stops spinning: equator ≈1 670 km/h (NASA via Universe Today / Astronomy.com); everything not anchored to bedrock
       keeps moving east, winds ~1 600+ km/h, oceans surge; a solar day would last a year (Universe Today, WorldAtlas, Discover);
       NASA: Earth won't stop spinning for billions of years.
jump — everyone jumps at once: >8 billion people (UN); Earth outweighs all humans >10 trillion times; Earth would move less than
       an atom's width and settle back on landing (xkcd What If #8 «Everybody Jump», Live Science, Science ABC).
moon — Moon disappears: nights much darker (full Moon ~2 000× brighter than Venus, AIP Inside Science); tides ~1/3 (NASA JPL's
       Matt Siegler in PopSci; Royal Museums Greenwich); no eclipses (AIP); nocturnal animals confused (RMG); over very long times
       Earth's tilt would wobble → extreme seasons (RMG, Astronomy.com, PBS).
Style: brand kit whatif_common (navy→violet, yellow TIME PILL + track) + a reacting cartoon character (own design) —
inspired by the user's reference (scenario with a step counter and a reacting hero).
usage: SCEN=spin LANG_=ru python3 whatif_world.py OUTDIR  (PREVIEW=1)"""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K, whatif_common as C, planet_sprites as P
from myth_kit import W, H, ease, back
from whatif_common import YEL, WHITE, PINK, CYAN, RED, GREEN, rgb
import cairocffi as cairo
from PIL import Image

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru"); SCEN = os.environ.get("SCEN", "spin")
RU = LANG == "ru"

S = {}
S["spin"] = dict(ru=dict(
    LINES=[["Что будет, если Земля перестанет вращаться?", "Смотри по шагам."],
           "Сейчас экватор несётся со скоростью тысяча шестьсот семьдесят километров в час.",
           "Если Земля встанет, всё на ней продолжит лететь на восток.",
           "Ветер в пять раз сильнее любого урагана снесёт дома и деревья.",
           "Океаны хлынут на сушу огромными волнами.",
           ["А сутки станут длиной в целый год.", "Полгода день, полгода ночь!"],
           "Не бойся, это невозможно. А где бы ты спрятался? Напиши!",
           "Подпишись — завтра новое «что если».", "Итак, вопрос:"],
    TXT=[("ЧТО ЕСЛИ ЗЕМЛЯ", "ОСТАНОВИТСЯ?", YEL), ("СЕЙЧАС ЭКВАТОР:", "1 670 КМ/Ч", CYAN), ("ПЕРВАЯ СЕКУНДА:", "ВСЁ ЛЕТИТ НА ВОСТОК", RED),
         ("ВЕТЕР", "СИЛЬНЕЕ УРАГАНА", RED), ("ОКЕАНЫ", "ХЛЫНУТ НА СУШУ", CYAN), ("НОВЫЕ СУТКИ:", "ДЛИНОЙ В ГОД", YEL),
         ("А ГДЕ БЫ ТЫ", "СПРЯТАЛСЯ?", YEL)],
    TIME=["", "СЕЙЧАС", "1 СЕКУНДА", "1 МИНУТА", "ПЕРВЫЕ ЧАСЫ", "1 ГОД", ""],
    CHIP=["", "Почти вдвое быстрее самолёта", "По инерции — как при резком торможении", "NASA: устоит только то, что на скале",
          "Волны сильнее любого цунами", "Солнце обойдёт небо за год", "NASA: Земля не остановится миллиарды лет"]),
  en=dict(
    LINES=[["What if Earth stopped spinning?", "Here's what happens, step by step."],
           "Right now, the equator is moving at about a thousand miles per hour.",
           "If Earth stopped, everything on it would keep flying east.",
           "Winds five times stronger than any hurricane would rip away homes and trees.",
           "The oceans would crash over the land in giant waves.",
           ["And one day would last a whole year.", "Six months of daylight, six months of night!"],
           "Don't worry, it can't happen. But where would you hide? Comment below!",
           "Follow for a new what if every day.", "Quick question:"],
    TXT=[("WHAT IF EARTH", "STOPPED SPINNING?", YEL), ("RIGHT NOW THE EQUATOR:", "≈1,000 MPH", CYAN), ("SECOND ONE:", "EVERYTHING FLIES EAST", RED),
         ("WINDS STRONGER", "THAN ANY HURRICANE", RED), ("THE OCEANS", "FLOOD THE LAND", CYAN), ("ONE DAY", "= ONE YEAR", YEL),
         ("WHERE WOULD", "YOU HIDE?", YEL)],
    TIME=["", "NOW", "1 SECOND", "1 MINUTE", "FIRST HOURS", "1 YEAR", ""],
    CHIP=["", "Faster than a jet airliner", "Inertia — like slamming the brakes", "NASA: only what's on bedrock stays",
          "Bigger than any tsunami", "The Sun takes a year to cross the sky", "NASA: Earth won't stop for billions of years"]))
S["jump"] = dict(ru=dict(
    LINES=[["Что будет, если все люди на Земле прыгнут одновременно?", "Проверим!"],
           "Нас больше восьми миллиардов.",
           "Вместе мы весим сотни миллионов тонн.",
           "Но Земля тяжелее всех людей в десять триллионов раз.",
           "Наш прыжок сдвинет её меньше, чем на ширину атома.",
           ["А когда мы приземлимся, Земля вернётся на место.", "Никто ничего не заметит!"],
           "А что могло бы сдвинуть Землю по-настоящему? Напиши!",
           "Подпишись! Завтра новое «что если».", "Итак, вопрос:"],
    TXT=[("ЧТО ЕСЛИ ВСЕ ЛЮДИ", "ПРЫГНУТ РАЗОМ?", YEL), ("НАС НА ЗЕМЛЕ:", "8 МЛРД+", CYAN), ("НАШ ВЕС:", "СОТНИ МЛН ТОНН", CYAN),
         ("ЗЕМЛЯ ТЯЖЕЛЕЕ", "В 10 ТРЛН РАЗ", YEL), ("ЗЕМЛЯ СДВИНЕТСЯ", "МЕНЬШЕ АТОМА", RED), ("ПРИЗЕМЛИЛИСЬ —", "ВСЁ НА МЕСТЕ", GREEN),
         ("ЧТО СДВИНЕТ", "ЗЕМЛЮ?", YEL)],
    TIME=["", "ШАГ 1", "ШАГ 2", "ШАГ 3", "ПРЫЖОК!", "ПРИЗЕМЛЕНИЕ", ""],
    CHIP=["", "Население Земли — ООН", "Взрослые, дети — все вместе", "xkcd What If · Рэндалл Манро", "Атом ≈ одна десятимиллиардная метра",
          "Земля даже не почувствует", "Пиши в комментариях ↓"]),
  en=dict(
    LINES=[["What if everyone on Earth jumped at the same time?", "Let's find out!"],
           "There are more than eight billion of us.",
           "Together we weigh hundreds of millions of tons.",
           "But Earth is ten trillion times heavier than all of us.",
           "Our jump would move it less than the width of an atom.",
           ["And when we land, Earth moves right back.", "Nobody would notice a thing!"],
           "So what could really move the Earth? Comment below!",
           "Follow for a new what if every day.", "Quick question:"],
    TXT=[("WHAT IF EVERYONE", "JUMPED AT ONCE?", YEL), ("THERE ARE", "8 BILLION+ OF US", CYAN), ("OUR WEIGHT:", "100s OF MILLIONS OF TONS", CYAN),
         ("EARTH IS HEAVIER", "×10 TRILLION", YEL), ("EARTH MOVES", "LESS THAN AN ATOM", RED), ("WE LAND —", "NOTHING CHANGED", GREEN),
         ("WHAT COULD", "MOVE EARTH?", YEL)],
    TIME=["", "STEP 1", "STEP 2", "STEP 3", "JUMP!", "LANDING", ""],
    CHIP=["", "World population — UN", "Adults and kids, all together", "xkcd What If · Randall Munroe", "An atom ≈ one ten-billionth of a meter",
          "Earth wouldn't even feel it", "Tell me in the comments ↓"]))
S["moon"] = dict(ru=dict(
    LINES=[["Что будет, если Луна исчезнет?", "Прямо сейчас."],
           "Ночи станут намного темнее.",
           "Приливы станут втрое слабее: их будет тянуть только Солнце.",
           "Солнечных и лунных затмений больше не будет.",
           "Ночные хищники, которые охотятся при луне, растеряются.",
           ["А за миллионы лет ось Земли начнёт раскачиваться.", "Времена года станут экстремальными."],
           "Что бы ты заметил первым? Напиши!",
           "Подпишись — завтра новое «что если».", "Итак, вопрос:"],
    TXT=[("ЧТО ЕСЛИ", "ЛУНА ИСЧЕЗНЕТ?", YEL), ("ПЕРВАЯ НОЧЬ:", "ТЕМНОТА", CYAN), ("ПРИЛИВЫ:", "ВТРОЕ СЛАБЕЕ", CYAN),
         ("ЗАТМЕНИЯ:", "БОЛЬШЕ НИКОГДА", RED), ("НОЧНЫЕ ХИЩНИКИ", "РАСТЕРЯЮТСЯ", PINK), ("ОСЬ ЗЕМЛИ", "РАСКАЧИВАЕТСЯ", RED),
         ("ЧТО ТЫ ЗАМЕТИШЬ", "ПЕРВЫМ?", YEL)],
    TIME=["", "1-Я НОЧЬ", "1-Й ДЕНЬ", "НАВСЕГДА", "1-Й МЕСЯЦ", "МИЛЛИОНЫ ЛЕТ", ""],
    CHIP=["", "Полная Луна ярче Венеры почти в 2000 раз", "NASA JPL · Королевская обсерватория Гринвича", "Нечему закрывать Солнце",
          "Королевская обсерватория Гринвича", "Луна держит наклон оси ≈ 23,5°", "Пиши в комментариях ↓"]),
  en=dict(
    LINES=[["What if the Moon disappeared?", "Right now."],
           "Nights would get much darker.",
           "Tides would shrink to a third. Only the Sun would pull them.",
           "No more solar or lunar eclipses. Ever.",
           "Night hunters that rely on moonlight would be lost.",
           ["And over millions of years, Earth's axis would start to wobble.", "Seasons would turn extreme."],
           "What would you notice first? Comment below!",
           "Follow for a new what if every day.", "Quick question:"],
    TXT=[("WHAT IF THE MOON", "DISAPPEARED?", YEL), ("NIGHT ONE:", "DARKNESS", CYAN), ("TIDES:", "ONE THIRD AS HIGH", CYAN),
         ("ECLIPSES:", "NEVER AGAIN", RED), ("NIGHT HUNTERS", "GET LOST", PINK), ("EARTH'S AXIS", "STARTS TO WOBBLE", RED),
         ("WHAT WOULD YOU", "NOTICE FIRST?", YEL)],
    TIME=["", "NIGHT 1", "DAY 1", "FOREVER", "MONTH 1", "MILLIONS OF YEARS", ""],
    CHIP=["", "A full Moon is ~2,000× brighter than Venus", "NASA JPL · Royal Museums Greenwich", "Nothing left to block the Sun",
          "Royal Museums Greenwich", "The Moon keeps our tilt near 23.5°", "Tell me in the comments ↓"]))
cfg = S[SCEN][LANG]; LINES, TXT, TIME, CHIP = cfg["LINES"], cfg["TXT"], cfg["TIME"], cfg["CHIP"]
NS = 7
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG); D = K.durations(CLIPS, NS)

# ------------------------------------------------------------------ characters & props (own designs)
SKIN, SKIN_D = (0.98, 0.80, 0.66), (0.86, 0.64, 0.52)
def hero(cr, x, y, s, mood="calm", t=0.0, hair_wind=0.0, look=0.0):
    """our reacting hero: round head, messy dark hair, yellow hoodie with '?' — mood: calm/shock/happy/think/scared"""
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    g = cairo.LinearGradient(0, 200, 0, 640); g.add_color_stop_rgb(0, 1.0, 0.80, 0.22); g.add_color_stop_rgb(1, 0.85, 0.55, 0.10)
    cr.move_to(-330, 640); cr.curve_to(-330, 330, -180, 250, 0, 250); cr.curve_to(180, 250, 330, 330, 330, 640); cr.close_path(); cr.set_source(g); cr.fill()
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(170); e = cr.text_extents("?"); cr.move_to(-e[4] / 2, 540); cr.set_source_rgb(0.10, 0.09, 0.18); cr.show_text("?")
    up = 0.0
    if mood in ("shock", "scared"):   # hands up beside the head
        for sx in (-1, 1):
            cr.move_to(sx * 230, 360); cr.curve_to(sx * 330, 200, sx * 330, 40, sx * 300, -40)
            cr.set_source_rgb(1.0, 0.75, 0.18); cr.set_line_width(80); cr.set_line_cap(1); cr.stroke()
            cr.arc(sx * 300, -60, 55, 0, 2 * math.pi); cr.set_source_rgb(*SKIN); cr.fill()
    cr.rectangle(-60, 160, 120, 110); cr.set_source_rgb(*SKIN_D); cr.fill()
    for ex in (-232, 232):
        cr.save(); cr.translate(ex, 0); cr.scale(0.55, 1); cr.arc(0, 0, 55, 0, 2 * math.pi); cr.restore(); cr.set_source_rgb(*SKIN_D); cr.fill()
    gh = cairo.RadialGradient(-60, -80, 20, 0, 0, 300); gh.add_color_stop_rgb(0, 1.0, 0.88, 0.76); gh.add_color_stop_rgb(1, *SKIN_D)
    cr.save(); cr.scale(0.92, 1.0); cr.arc(0, 0, 250, 0, 2 * math.pi); cr.restore(); cr.set_source(gh); cr.fill()
    # hair (blown by wind -> shifts right)
    hw = hair_wind * 60
    cr.move_to(-235, -40); cr.curve_to(-260, -230, -100, -310, 20 + hw, -300); cr.curve_to(160 + hw, -300, 270 + hw * 1.5, -220, 235, -40)
    for i, (px, py) in enumerate(((180, -170), (130, -205), (90, -160), (40, -215), (-10, -165), (-60, -210), (-110, -165), (-170, -190))):
        cr.line_to(px + hw * (1 + i * 0.1), py)
    cr.close_path(); cr.set_source_rgb(0.20, 0.13, 0.10); cr.fill()
    # eyes
    big = mood in ("shock", "scared"); er = 52 if big else 44
    for ex in (-92, 92):
        cr.save(); cr.translate(ex, -10); cr.scale(1, 1.15 if big else 0.95); cr.arc(0, 0, er, 0, 2 * math.pi); cr.restore(); cr.set_source_rgb(1, 1, 1); cr.fill()
        px = ex + look * 14
        cr.arc(px, -6, 22 if not big else 18, 0, 2 * math.pi); cr.set_source_rgb(0.15, 0.25, 0.40); cr.fill()
        cr.arc(px, -6, 10, 0, 2 * math.pi); cr.set_source_rgb(0.03, 0.03, 0.05); cr.fill()
        cr.arc(px + 7, -14, 5, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill()
        by = -84 if big else -66; tilt = (-14 if ex < 0 else 14) if mood == "think" else (10 if ex < 0 else -10) if mood == "scared" else 0
        cr.move_to(ex - 50, by + tilt); cr.line_to(ex + 50, by - tilt); cr.set_source_rgb(0.2, 0.13, 0.1); cr.set_line_width(13); cr.set_line_cap(1); cr.stroke()
    blink = t > 0.6 and (t % 3.1) < 0.12 and not big
    if blink:
        for ex in (-92, 92):
            cr.rectangle(ex - 50, -60, 100, 100); cr.set_source_rgb(*SKIN); cr.fill()
            cr.move_to(ex - 40, -8); cr.line_to(ex + 40, -8); cr.set_source_rgb(0.2, 0.13, 0.1); cr.set_line_width(7); cr.stroke()
    for sx in (-1, 1):   # cheeks
        cr.arc(sx * 150, 70, 34, 0, 2 * math.pi); cr.set_source_rgba(1, 0.45, 0.45, 0.25); cr.fill()
    cr.move_to(-14, 40); cr.curve_to(-22, 80, 0, 92, 22, 86); cr.set_source_rgba(0.6, 0.38, 0.3, 0.8); cr.set_line_width(6); cr.stroke()
    if mood in ("shock", "scared"):
        cr.save(); cr.translate(0, 150); cr.scale(1, 1.25 + 0.08 * math.sin(t * 9)); cr.arc(0, 0, 44, 0, 2 * math.pi); cr.restore()
        cr.set_source_rgb(0.35, 0.08, 0.10); cr.fill()
    elif mood == "happy":
        cr.arc(0, 120, 80, 0.15, math.pi - 0.15); cr.close_path(); cr.set_source_rgb(0.35, 0.08, 0.10); cr.fill()
    elif mood == "think":
        cr.move_to(-40, 150); cr.curve_to(-10, 140, 20, 160, 50, 145); cr.set_source_rgb(0.4, 0.15, 0.15); cr.set_line_width(10); cr.stroke()
    else:
        cr.arc(0, 110, 60, 0.4, math.pi - 0.4); cr.set_source_rgb(0.4, 0.15, 0.15); cr.set_line_width(10); cr.stroke()
    cr.restore()

def house(cr, x, base, w, h, col=(0.85, 0.45, 0.35), roof=(0.55, 0.18, 0.18), ang=0.0):
    cr.save(); cr.translate(x, base); cr.rotate(ang)
    cr.rectangle(-w / 2, -h, w, h); cr.set_source_rgb(*col); cr.fill()
    cr.move_to(-w / 2 - 14, -h); cr.line_to(0, -h - w * 0.55); cr.line_to(w / 2 + 14, -h); cr.close_path(); cr.set_source_rgb(*roof); cr.fill()
    cr.rectangle(-w * 0.18, -h * 0.45, w * 0.36, h * 0.45); cr.set_source_rgb(0.3, 0.18, 0.12); cr.fill()
    for wx in (-w * 0.32, w * 0.20):
        cr.rectangle(wx, -h * 0.85, w * 0.14, w * 0.14); cr.set_source_rgb(1, 0.9, 0.55); cr.fill()
    cr.restore()
def tree(cr, x, base, h, bend=0.0):
    cr.move_to(x, base); cr.curve_to(x, base - h * 0.4, x + bend * h * 0.3, base - h * 0.6, x + bend * h * 0.5, base - h * 0.75)
    cr.set_source_rgb(0.40, 0.25, 0.15); cr.set_line_width(h * 0.08); cr.stroke()
    for dx, dy, r in ((0, 0.8, 0.28), (-0.16, 0.66, 0.22), (0.16, 0.66, 0.22)):
        cr.arc(x + bend * h * 0.55 + dx * h, base - dy * h, r * h, 0, 2 * math.pi); cr.set_source_rgb(0.20, 0.55, 0.28); cr.fill()
def ground(cr, y, col=(0.16, 0.36, 0.22)):
    cr.rectangle(0, y, W, H - y); cr.set_source_rgb(*col); cr.fill()
def sky(cr, top, bot):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot); cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill()
def stars(cr, a=1.0, seed=3, n=220):
    r = np.random.default_rng(seed)
    for _ in range(n):
        cr.arc(r.uniform(0, W), r.uniform(0, H * 0.75), r.uniform(0.7, 2.4), 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, a * r.uniform(0.25, 0.9)); cr.fill()
def speed_lines(cr, t, n=26, a=0.5, y0=600, y1=1500):
    r = np.random.default_rng(4)
    for _ in range(n):
        y = r.uniform(y0, y1); L = r.uniform(120, 340); x = (r.uniform(0, W + 400) + t * 1800) % (W + 400) - 200
        cr.move_to(x, y); cr.line_to(x - L, y); cr.set_source_rgba(1, 1, 1, a * r.uniform(0.3, 1)); cr.set_line_width(r.uniform(3, 7)); cr.set_line_cap(1); cr.stroke()
def arrow(cr, x0, y0, x1, y1, col, w=14, head=36, a=1.0):
    cr.move_to(x0, y0); cr.line_to(x1, y1); cr.set_source_rgba(*col, a); cr.set_line_width(w); cr.set_line_cap(1); cr.stroke()
    ang = math.atan2(y1 - y0, x1 - x0)
    cr.move_to(x1 + math.cos(ang) * 8, y1 + math.sin(ang) * 8)
    cr.line_to(x1 - math.cos(ang - 0.5) * head, y1 - math.sin(ang - 0.5) * head); cr.line_to(x1 - math.cos(ang + 0.5) * head, y1 - math.sin(ang + 0.5) * head)
    cr.close_path(); cr.fill()

def paste(im, sp, x, y, a=1.0):
    img, (cx, cy) = sp
    if a < 1:
        img = img.copy(); img.putalpha(img.getchannel("A").point(lambda p: int(p * a)))
    im.alpha_composite(img, (int(round(x - cx)), int(round(y - cy))))
_G = {}
def globe(R, rot, kind="earth", tilt=0.41):
    key = (kind, R, round(rot, 3))
    if key not in _G:
        if len(_G) > 4: _G.clear()
        _G[key] = P.sprite(kind, R, (-0.5, 0.35, 0.8), rot=rot, tilt=tilt)
    return _G[key]

def layer():
    s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); return s2, cairo.Context(s2)

# ------------------------------------------------------------------ scenes
def art_spin(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, .1)
    if sc in (0, 1, 6):
        C.bg(cr, t, 3 + sc, glowc=(0.2, 0.3, 0.8)); stars(cr, 0.6)
        im = K.to_pil(s)
        spinning = 1.0 if sc == 1 else (max(0.0, 1 - ease((t - 1.2) / 0.8)) if sc == 0 else 0.0)
        rot = 0.3 + (t * 0.9 * spinning if sc != 0 else 0.9 * (min(t, 1.2) + 0.4 * max(0, min(t - 1.2, 0.8))))
        paste(im, globe(330 if sc != 6 else 250, rot), 540, 930 if sc != 6 else 800)
        s2, c2 = layer()
        if sc == 1:   # equator speed arrow
            arrow(c2, 280, 1020, 820, 1020, rgb(YEL), 16, 44)
            jx = 470 + ((t * 120) % 200) - 100
            c2.save(); c2.translate(jx, 1340); c2.scale(0.6, 0.6)
            c2.move_to(-120, 0); c2.line_to(120, -10); c2.line_to(140, 0); c2.line_to(120, 10); c2.close_path(); c2.set_source_rgb(0.9, 0.92, 0.96); c2.fill()
            c2.move_to(0, -5); c2.line_to(-40, -70); c2.line_to(-10, -70); c2.line_to(40, -5); c2.fill(); c2.move_to(0, 5); c2.line_to(-40, 70); c2.line_to(-10, 70); c2.line_to(40, 5); c2.fill()
            c2.restore(); C.bigtext(c2, jx + 160, 1362, "×2", 54, (1, 1, 1))
        elif sc == 0:
            a = 1.0; pul = 1.0 + 0.08 * max(0, math.sin((t - 1.2) * 8)) * (1 if 1.2 < t < 1.6 else 0)
            if a > 0:   # STOP sign
                c2.save(); c2.translate(830, 680); c2.scale(pul, pul)
                c2.new_path()
                for i in range(8):
                    ang = math.pi / 8 + i * math.pi / 4; c2.line_to(math.cos(ang) * 130, math.sin(ang) * 130)
                c2.close_path(); c2.set_source_rgba(0.85, 0.12, 0.12, a); c2.fill_preserve(); c2.set_source_rgba(1, 1, 1, a); c2.set_line_width(10); c2.stroke()
                C.bigtext(c2, 0, 22, "STOP", 64, (1, 1, 1), a); c2.restore()
        elif sc == 6:
            hero(c2, 540, 1240, 0.42, "think", t)
            C.bigtext(c2, 860, 1150, "?", 170, rgb(YEL), 0.7 + 0.3 * math.sin(t * 4))
        im.alpha_composite(K.to_pil(s2)); return im
    if sc in (2, 3):
        sky(cr, (0.35, 0.62, 0.95), (0.75, 0.88, 1.0)); ground(cr, 1380)
        fly = ease((t - 0.2) / 1.2) if sc == 2 else 1.0
        speed_lines(cr, t, 30 if sc == 3 else 18, 0.6 if sc == 3 else 0.4)
        for i, (hx, w, h) in enumerate(((160, 170, 160), (420, 150, 140), (860, 190, 170))):
            dx = fly * (600 + i * 250) + (t * 900 if sc == 3 else 0)
            house(cr, hx + dx % (W + 600) - (0 if sc == 2 else 300), 1380 - fly * (80 + i * 40) * (1 if sc == 2 else 0.5), w, h, ang=fly * 0.5 * (1 + i * 0.3))
        for i, tx in enumerate((300, 640, 980)):
            tree(cr, tx + (fly * 500 if sc == 2 else 0), 1380, 260, bend=1.2 if sc == 3 else fly * 0.6)
        hero(cr, 540, 1560, 0.45, "scared" if sc == 3 else "shock", t, hair_wind=1.0 if sc == 3 else fly, look=1.0)
        arrow(cr, 640, 1120, 980, 1120, rgb(RED), 18, 50, 0.9)
        C.bigtext(cr, 810, 1080, "ВОСТОК" if RU else "EAST", 52, (1, 1, 1))
    elif sc == 4:
        sky(cr, (0.20, 0.30, 0.50), (0.45, 0.55, 0.70)); ground(cr, 1420, (0.18, 0.30, 0.22))
        for i, (hx, w, h) in enumerate(((620, 150, 260), (780, 130, 340), (930, 160, 230))):
            cr.rectangle(hx - w / 2, 1420 - h, w, h); cr.set_source_rgb(0.30, 0.33, 0.42); cr.fill()
        g = ease(t / (L * 0.9)); front = -100 + g * 1000
        def wy(x):
            f = 0.55 + 0.45 * math.exp(-((front - x) / 320) ** 2) if x < front else math.exp(-((x - front) / 60) ** 2)
            return 1500 - 560 * f - 18 * math.sin(x / 40 + t * 6)
        cr.move_to(-50, H)
        for x in range(-50, int(front) + 200, 12): cr.line_to(x, wy(x))
        cr.line_to(front + 200, H); cr.close_path()
        gw = cairo.LinearGradient(0, 900, 0, H); gw.add_color_stop_rgb(0, 0.55, 0.85, 1.0); gw.add_color_stop_rgb(1, 0.05, 0.25, 0.55)
        cr.set_source(gw); cr.fill()
        cr.save(); cr.translate(front + 10, 960); cr.arc_negative(0, 0, 70, 0.2, -2.6); cr.set_source_rgba(0.75, 0.92, 1, 0.95); cr.set_line_width(36); cr.stroke(); cr.restore()
        for i in range(46):   # foam + spray
            r = np.random.default_rng(i); x = front - r.uniform(-60, 240); y = wy(x) + r.uniform(-30, 25)
            cr.arc(x, y, r.uniform(7, 20), 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.85); cr.fill()
    elif sc == 5:
        g = ease(t / L); ang = math.pi * (0.95 - 0.9 * g)
        day = math.sin(ang)
        sky(cr, (0.05 + 0.3 * day, 0.07 + 0.5 * day, 0.18 + 0.6 * day), (0.1 + 0.5 * day, 0.12 + 0.6 * day, 0.25 + 0.6 * day))
        stars(cr, max(0, 0.6 - day))
        sx, sy = 540 + math.cos(ang) * 420, 1250 - math.sin(ang) * 620
        for rr_, aa in ((160, 0.15), (100, 0.3)):
            gg = cairo.RadialGradient(sx, sy, 50, sx, sy, rr_); gg.add_color_stop_rgba(0, 1, 0.9, 0.5, aa); gg.add_color_stop_rgba(1, 1, 0.9, 0.5, 0)
            cr.arc(sx, sy, rr_, 0, 2 * math.pi); cr.set_source(gg); cr.fill()
        cr.arc(sx, sy, 60, 0, 2 * math.pi); cr.set_source_rgb(1, 0.92, 0.55); cr.fill()
        cr.arc(540, 1250, 420, math.pi, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.35); cr.set_dash([14, 12]); cr.set_line_width(5); cr.stroke(); cr.set_dash([])
        ground(cr, 1250, (0.12, 0.22, 0.16))
        months = ["ЯНВ", "ФЕВ", "МАР", "АПР", "МАЙ", "ИЮН"] if RU else ["JAN", "FEB", "MAR", "APR", "MAY", "JUN"]
        m = months[min(5, int(g * 6))]
        C.bigtext(cr, 540, 1370, m, 100, (1, 1, 1)); hero(cr, 860, 1150, 0.3, "think", t, look=-1)
    return K.to_pil(s)

def crowd(cr, cx, base, R, t, jump=0.0, n=90, seed=2):
    r = np.random.default_rng(seed)
    for i in range(n):
        ang = math.pi * (1.08 + 0.84 * i / (n - 1)); x = cx + math.cos(ang) * R; y = base + math.sin(ang) * R + R * 0.0
        h = r.uniform(34, 52); col = [(1, .8, .25), (.4, .8, 1), (1, .45, .6), (.5, .95, .5), (1, 1, 1)][i % 5]
        jy = -jump * h * 1.2
        cr.save(); cr.translate(x, y + jy); cr.rotate(ang + math.pi / 2)
        cr.arc(0, -h, h * 0.22, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()
        cr.rectangle(-h * 0.14, -h * 0.78, h * 0.28, h * 0.48); cr.fill()
        la = 0.9 if jump > 0.3 else 0.3
        cr.move_to(-h * 0.14, -h * 0.7); cr.line_to(-h * 0.36, -h * (0.7 + la * 0.4)); cr.move_to(h * 0.14, -h * 0.7); cr.line_to(h * 0.36, -h * (0.7 + la * 0.4))
        cr.move_to(-h * 0.08, -h * 0.3); cr.line_to(-h * 0.12, 0); cr.move_to(h * 0.08, -h * 0.3); cr.line_to(h * 0.12, 0)
        cr.set_line_width(h * 0.1); cr.set_line_cap(1); cr.stroke(); cr.restore()

def art_jump(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, .1)
    C.bg(cr, t, 10 + sc, glowc=(0.25, 0.25, 0.85)); stars(cr, 0.5, 7)
    if sc in (0, 1, 4, 5):
        im = K.to_pil(s); R = 700; cy = 1300 + R
        paste(im, globe(R, 0.9, tilt=0.2), 540, cy)
        s2, c2 = layer()
        jump = 0.0
        if sc == 0: jump = max(0, math.sin(min(1, t / 1.0) * math.pi)) * (1 if t < 1.0 else 0) + (max(0, math.sin((t - 1.4) / 0.7 * math.pi)) if 1.4 < t < 2.1 else 0)
        if sc == 4: jump = max(0, math.sin(min(1, (t - 0.2) / 1.1) * math.pi)) if t > 0.2 else 0
        crowd(c2, 540, cy, R + 4, t, jump, 70)
        if sc == 1:
            cnt = int(8_300_000_000 * ease(t / 1.4))
            C.bigtext(c2, 540, 900, f"{cnt:,}".replace(",", " " if RU else ","), 96, rgb(CYAN))
        if sc == 4:
            # zoom bubble on Earth's surface -> atom
            a = ease((t - 0.8) / 0.4)
            if a > 0:
                c2.arc(780, 820, 210, 0, 2 * math.pi); c2.set_source_rgba(0.05, 0.06, 0.15, 0.92 * a); c2.fill_preserve()
                c2.set_source_rgba(*rgb(RED), a); c2.set_line_width(8); c2.stroke()
                c2.move_to(640, 1000); c2.line_to(560, 1280); c2.set_source_rgba(*rgb(RED), 0.8 * a); c2.set_line_width(5); c2.stroke()
                for i in range(3):
                    c2.save(); c2.translate(780, 820); c2.rotate(i * math.pi / 3 + t * 0.6); c2.scale(1, 0.38)
                    c2.arc(0, 0, 140, 0, 2 * math.pi); c2.restore(); c2.set_source_rgba(0.6, 0.9, 1, a); c2.set_line_width(4); c2.stroke()
                    ang = t * 3 + i * 2.1; ex, ey = math.cos(ang) * 140, math.sin(ang) * 140 * 0.38
                    rot = i * math.pi / 3 + t * 0.6
                    c2.arc(780 + ex * math.cos(rot) - ey * math.sin(rot), 820 + ex * math.sin(rot) + ey * math.cos(rot), 10, 0, 2 * math.pi); c2.set_source_rgba(0.6, 0.9, 1, a); c2.fill()
                c2.arc(780, 820, 26, 0, 2 * math.pi); c2.set_source_rgba(*rgb(YEL), a); c2.fill()
                C.bigtext(c2, 780, 1080, "АТОМ" if RU else "ATOM", 52, (1, 1, 1), a)
        if sc == 5:
            hero(c2, 540, 1080, 0.4, "happy", t)
        im.alpha_composite(K.to_pil(s2)); return im
    if sc == 2:
        g = ease((t - 0.1) / 1.2)
        for i in range(10):
            for j in range(4):
                idx = i * 4 + j
                if idx / 40 > g: continue
                x = 120 + i * 94; y = 1350 - j * 110
                cr.rectangle(x - 38, y - 90, 76, 90); cr.set_source_rgba(1, 0.8, 0.25, 0.85); cr.fill()
        C.bigtext(cr, 540, 900, "1 блок ≈ 10 млн т" if RU else "1 block ≈ 10 million t", 50, (1, 1, 1), g)
        hero(cr, 860, 1200, 0.28, "shock", t)
    elif sc == 3:
        # balance scale: humans vs Earth
        tilt = 0.32 * ease((t - 0.2) / 0.9)
        cr.move_to(540, 1500); cr.line_to(540, 900); cr.set_source_rgb(0.85, 0.85, 0.9); cr.set_line_width(18); cr.stroke()
        cr.move_to(470, 1500); cr.line_to(610, 1500); cr.stroke()
        bx0, by0 = 540 - math.cos(tilt) * 380, 900 - math.sin(tilt) * 380; bx1, by1 = 540 + math.cos(tilt) * 380, 900 + math.sin(tilt) * 380
        cr.move_to(bx0, by0); cr.line_to(bx1, by1); cr.set_line_width(14); cr.stroke()
        for (x, y) in ((bx0, by0), (bx1, by1)):
            cr.move_to(x, y); cr.line_to(x - 110, y + 220); cr.move_to(x, y); cr.line_to(x + 110, y + 220); cr.set_line_width(4); cr.stroke()
            cr.arc(x, y + 220, 130, 0, math.pi); cr.set_source_rgb(0.75, 0.75, 0.82); cr.fill()
        im = K.to_pil(s); paste(im, globe(115, 0.9), bx1, by1 + 110)
        s2, c2 = layer()
        for i in range(7):   # a little group of people on the left pan
            x = bx0 - 90 + i * 30; y = by0 + 222; h = 46 + (i % 3) * 6; col = [(1, .8, .25), (.4, .8, 1), (1, .45, .6), (.5, .95, .5)][i % 4]
            c2.arc(x, y - h, h * 0.22, 0, 2 * math.pi); c2.set_source_rgb(*col); c2.fill(); c2.rectangle(x - h * 0.14, y - h * 0.78, h * 0.28, h * 0.5); c2.fill()
            c2.move_to(x - h * 0.08, y - h * 0.3); c2.line_to(x - h * 0.1, y); c2.move_to(x + h * 0.08, y - h * 0.3); c2.line_to(x + h * 0.1, y); c2.set_line_width(4); c2.stroke()
        C.bigtext(c2, 540, 1680, "×10 000 000 000 000", 70, rgb(YEL), ease((t - 0.6) / 0.4))
        im.alpha_composite(K.to_pil(s2)); return im
    elif sc == 6:
        im = K.to_pil(s); paste(im, globe(230, t * 0.3), 540, 760)
        s2, c2 = layer(); hero(c2, 540, 1250, 0.4, "think", t); C.bigtext(c2, 860, 700, "?", 170, rgb(YEL), 0.7 + 0.3 * math.sin(t * 4))
        im.alpha_composite(K.to_pil(s2)); return im
    return K.to_pil(s)

def art_moon(sc, t, L):
    s, cr = K.canvas(); k = t / max(L, .1)
    if sc in (0, 1):
        dark = 0.0 if sc == 0 else ease(t / 1.0)
        sky(cr, (0.04 * (1 - dark), 0.07 * (1 - dark), 0.20 * (1 - dark) + 0.01), (0.10 * (1 - dark), 0.15 * (1 - dark), 0.32 * (1 - dark) + 0.02))
        stars(cr, 0.9, 5, 300)
        im = K.to_pil(s)
        gone = 0.0 if sc == 1 else ease((t - 1.6) / 0.5)
        if sc == 0 and gone < 1:
            s3, c3 = layer(); K.glow(c3, 720, 720, 360, (0.8, 0.85, 1), 0.35 * (1 - gone)); im.alpha_composite(K.to_pil(s3))
            paste(im, P.sprite("moon", 170 * (1 - 0.6 * gone), (-0.3, 0.2, 0.93)), 720, 720, 1 - gone)
        s2, c2 = layer()
        if sc == 0 and gone > 0:
            for i in range(14):   # poof particles
                ang = i / 14 * 2 * math.pi; rr = 120 + 260 * gone
                c2.arc(720 + math.cos(ang) * rr, 720 + math.sin(ang) * rr, 14 * (1 - gone) + 2, 0, 2 * math.pi); c2.set_source_rgba(0.9, 0.9, 1, 1 - gone); c2.fill()
        # landscape silhouette + hero
        c2.move_to(0, H); c2.line_to(0, 1380)
        for x in range(0, W + 41, 40): c2.line_to(x, 1380 - 50 * math.sin(x / 210) - 20 * math.sin(x / 77))
        c2.line_to(W, H); c2.close_path(); c2.set_source_rgb(0.03 + 0.08 * (1 - dark), 0.05 + 0.12 * (1 - dark), 0.06 + 0.1 * (1 - dark)); c2.fill()
        hero(c2, 300, 1500, 0.40, "shock" if (sc == 0 and gone > 0.3) else ("scared" if sc == 1 else "calm"), t, look=1.0)
        im.alpha_composite(K.to_pil(s2)); return im
    if sc == 2:
        sky(cr, (0.35, 0.62, 0.95), (0.75, 0.88, 1.0))
        g = ease(t / 1.2); amp = 1 - 0.66 * g
        cr.move_to(0, H)
        for x in range(0, W + 21, 20): cr.line_to(x, 1150 - 260 * amp * (0.6 + 0.4 * math.sin(t * 1.5)) + 18 * math.sin(x / 50 + t * 3))
        cr.line_to(W, H); cr.close_path()
        gw = cairo.LinearGradient(0, 800, 0, H); gw.add_color_stop_rgb(0, 0.25, 0.6, 0.95); gw.add_color_stop_rgb(1, 0.05, 0.2, 0.5); cr.set_source(gw); cr.fill()
        # tide gauge
        cr.rectangle(900, 700, 40, 800); cr.set_source_rgb(0.95, 0.95, 0.98); cr.fill()
        for i in range(9):
            cr.rectangle(900, 720 + i * 90, 20 if i % 2 else 40, 6); cr.set_source_rgb(0.1, 0.1, 0.15); cr.fill()
        C.bigtext(cr, 300, 860, "1/3", 150, rgb(YEL), g)
    elif sc == 3:
        sky(cr, (0.05, 0.07, 0.15), (0.15, 0.18, 0.30)); stars(cr, 0.5)
        x = 540; y = 900
        gg = cairo.RadialGradient(x, y, 100, x, y, 360); gg.add_color_stop_rgba(0, 1, 0.85, 0.4, 0.5); gg.add_color_stop_rgba(1, 1, 0.85, 0.4, 0); cr.arc(x, y, 360, 0, 2 * math.pi); cr.set_source(gg); cr.fill()
        cr.arc(x, y, 180, 0, 2 * math.pi); cr.set_source_rgb(1, 0.9, 0.55); cr.fill()
        mx = x - 600 + 600 * ease(t / 1.2)
        cr.arc(mx, y, 176, 0, 2 * math.pi); cr.set_source_rgba(0.05, 0.05, 0.08, 0.95 * (1 - ease((t - 1.3) / 0.3))); cr.fill()
        a = ease((t - 1.5) / 0.3)
        if a > 0: C.cross(cr, x, y, 220, a)
        C.bigtext(cr, x, 1330, "ЗАТМЕНИЕ" if RU else "ECLIPSE", 80, (1, 1, 1), 1 - a * 0.4)
    elif sc == 4:
        sky(cr, (0.0, 0.0, 0.02), (0.02, 0.03, 0.06)); stars(cr, 0.8, 8, 260)
        cr.move_to(0, H); cr.line_to(0, 1300)
        for x in range(0, W + 41, 40): cr.line_to(x, 1300 - 40 * math.sin(x / 150))
        cr.line_to(W, H); cr.close_path(); cr.set_source_rgb(0.02, 0.03, 0.03); cr.fill()
        r = np.random.default_rng(5)
        for i in range(7):   # glowing eyes in the dark, looking around
            x, y = r.uniform(120, 960), r.uniform(1050, 1500); sh = math.sin(t * 2 + i) * 8
            for dx in (-30, 30):
                gl = cairo.RadialGradient(x + dx + sh, y, 2, x + dx + sh, y, 34); gl.add_color_stop_rgba(0, 1, 0.9, 0.3, 0.5); gl.add_color_stop_rgba(1, 1, 0.9, 0.3, 0)
                cr.arc(x + dx + sh, y, 34, 0, 2 * math.pi); cr.set_source(gl); cr.fill()
                cr.save(); cr.translate(x + dx + sh, y); cr.scale(1, 0.7 + 0.3 * abs(math.sin(t * 1.3 + i))); cr.arc(0, 0, 15, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(1, 0.9, 0.3, 0.95); cr.fill()
        C.bigtext(cr, 300, 900, "?", 150, rgb(PINK), 0.7 + 0.3 * math.sin(t * 4)); C.bigtext(cr, 800, 820, "?", 120, rgb(PINK), 0.7 + 0.3 * math.sin(t * 4 + 1))
    elif sc == 5:
        C.bg(cr, t, 21, glowc=(0.3, 0.2, 0.8)); stars(cr, 0.5)
        im = K.to_pil(s); wob = math.sin(t * 2.2) * 0.35
        paste(im, globe(300, 0.5 + t * 0.4, tilt=0.41 + wob), 540, 950)
        s2, c2 = layer()
        ax = 0.41 + wob
        c2.move_to(540 - math.sin(ax) * 430, 950 - math.cos(ax) * 430); c2.line_to(540 + math.sin(ax) * 430, 950 + math.cos(ax) * 430)
        c2.set_source_rgba(1, 1, 1, 0.85); c2.set_line_width(6); c2.set_dash([18, 10]); c2.stroke(); c2.set_dash([])
        C.bigtext(c2, 540, 1340, "ЖАРА · ЛЁД" if RU else "HEAT · ICE", 70, rgb(RED))
        im.alpha_composite(K.to_pil(s2)); return im
    elif sc == 6:
        C.bg(cr, t, 22); stars(cr, 0.5)
        im = K.to_pil(s); s2, c2 = layer(); hero(c2, 540, 1200, 0.42, "think", t)
        c2.arc(830, 650, 120, 0, 2 * math.pi); c2.set_line_width(8); c2.set_source_rgba(1, 1, 1, 0.5); c2.set_dash([14, 10]); c2.stroke(); c2.set_dash([])
        C.bigtext(c2, 830, 700, "?", 150, rgb(YEL), 0.7 + 0.3 * math.sin(t * 4))
        im.alpha_composite(K.to_pil(s2)); return im
    return K.to_pil(s)

ART = dict(spin=art_spin, jump=art_jump, moon=art_moon)[SCEN]
NAME = dict(spin="WhatIf_Spin", jump="WhatIf_Jump", moon="WhatIf_Moon")[SCEN] + ("_RU" if RU else "_EN")

CHIP_Y = dict(spin={2: 1250, 3: 1250}, moon={1: 1220})
def draw(sc, t, L):
    im = K.vignette(ART(sc, t, L), 0.4); l1, l2, col = TXT[sc]
    im = C.headline(im, l1, l2, col, t, instant=(sc == 0))
    if 1 <= sc <= 5: im = C.time_pill(im, TIME[sc], t, sc - 1, 5)
    return K.chip(im, CHIP[sc], t, y=CHIP_Y.get(SCEN, {}).get(sc, 1430))

if os.environ.get("PREVIEW"):
    TT = [float(x) for x in os.environ.get("TT", "1.9,1.8,1.2,1.8,2.0,2.5,1.5").split(",")]
    for sc in range(NS):
        draw(sc, min(TT[sc], D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()
MUS = dict(spin="trap", jump="pulse", moon="piano")[SCEN]
print(K.render(OUT, NAME, NS, D, CLIPS, draw, style=os.environ.get("MUSIC", MUS), seed={"spin": 501, "jump": 502, "moon": 503}[SCEN], lang=LANG, outro=C.outro))
