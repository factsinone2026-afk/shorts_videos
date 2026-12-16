"""Short «Думаешь, Луна у горизонта огромная? Миф» (RU/EN). myth_kit voice/mix, NEW lower-middle headline layout.
Facts (checked 16 Dec 2026):
- NASA Science «The Moon Illusion: Why Does the Moon Look So Big Sometimes?»: an actual illusion; with the same zoom the
  Moon is the same width in photos low and high; your outstretched index fingernail is about the Moon's size.
- timeanddate «Moon Illusion»: the rising Moon is ~6 400 km (~4 000 mi) farther away than overhead and ~1.5 % smaller;
  Sky & Telescope «Moon illusion confusion» (B. King, 2015): "actually 1.5% smaller than when it's overhead",
  across Earth's radius.
Graphics: cairo — dusk skyline with rising procedural 3D Moon (moon_globe), two photo cards with equal-width ruler,
overlay of 100 % vs 98.5 % discs with magnifier, Earth/observer distance diagram, Ebbinghaus «houses» illusion,
outstretched fingertip covering the Moon. Palette: dusk teal → coral, cream Moon, mint accent.
usage: python3 moon_illusion.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG
import cairocffi as cairo

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
CORAL, MINT, CREAM, AMBER, WHT = (255, 120, 92), (90, 235, 190), (255, 240, 205), (255, 182, 80), (245, 248, 255)
if LANG == "ru":
    LINES = [["Думаешь, Луна у горизонта огромная?", "Это миф!"],
             "На фото — у горизонта и высоко — размер одинаковый.",
             "Более того, у горизонта она даже на полтора процента меньше.",
             "До неё дальше на шесть тысяч четыреста километров — это радиус Земли.",
             "Это мозг обманывается: рядом с домами и деревьями Луна кажется больше.",
             "Проверь: ноготь вытянутой руки закроет Луну и внизу, и высоко. Напиши, что вышло!",
             "Подпишись — завтра новый миф о небе.",
             "Итак, вопрос:"]
    TXT = [("ДУМАЕШЬ, ЛУНА У ГОРИЗОНТА", "ОГРОМНАЯ?", AMBER), ("НА ФОТО", "РАЗМЕР ТОТ ЖЕ", MINT), ("У ГОРИЗОНТА ОНА", "МЕНЬШЕ НА 1,5 %", CORAL),
           ("ПОТОМУ ЧТО ДАЛЬШЕ", "НА 6 400 КМ", AMBER), ("ОБМАНЫВАЕТ", "МОЗГ", MINT), ("ПРОВЕРЬ", "НОГТЕМ", AMBER)]
    CHIP = ["", "NASA: на фото та же ширина", "timeanddate, Sky & Telescope", "на радиус Земли дальше",
            "одинаковые круги!", "напиши, что вышло ↓"]
    STAMP_W = "МИФ"
    LOW, HIGH, YOU, EARTH, KM = "У горизонта", "Высоко", "ты", "ЗЕМЛЯ", "+6 400 км"
else:
    LINES = [["Think the Moon looks huge on the horizon?", "That's a myth!"],
             "In photos, low or high, it's the same size.",
             "In fact, on the horizon it's about one and a half percent smaller.",
             "Because it's four thousand miles farther away. That's Earth's radius.",
             "Your brain is fooled: next to houses and trees, the Moon looks bigger.",
             "Test it: at arm's length, your fingernail covers the Moon, low or high. Tell me what you see!",
             "Follow for a new sky myth tomorrow.",
             "Quick question:"]
    TXT = [("THINK THE HORIZON MOON", "IS HUGE?", AMBER), ("IN PHOTOS", "SAME SIZE", MINT), ("ON THE HORIZON", "1.5% SMALLER", CORAL),
           ("BECAUSE IT'S", "4,000 MI FARTHER", AMBER), ("IT'S YOUR", "BRAIN", MINT), ("TEST IT WITH", "YOUR FINGERNAIL", AMBER)]
    CHIP = ["", "NASA: same width in photos", "timeanddate, Sky & Telescope", "one Earth radius farther",
            "identical circles!", "tell me below ↓"]
    STAMP_W = "MYTH"
    LOW, HIGH, YOU, EARTH, KM = "On the horizon", "High up", "you", "EARTH", "+4,000 mi"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

def c1(c): return tuple(x / 255 for x in c)
def spil(s):
    s.flush(); h, w = s.get_height(), s.get_width(); a = np.ndarray((h, w, 4), np.uint8, s.get_data()).copy()
    return Image.fromarray(a[..., [2, 1, 0, 3]], "RGBA")

# ---------------------------------------------------------------- moon sprite (procedural 3D, full moon), cached by radius
_MS = {}
BODY = MG.frame_basis((0, 0, 1)); VIEW = MG.view_basis(0.0, 0.0)
def moon(R, tint=(1, 1, 1)):
    R = int(round(R)); k = (R, tint)
    if k not in _MS:
        S = 2 * R + 8; img = np.zeros((S, S, 3), np.float32)
        MG.sphere(img, S / 2, S / 2, R, BODY, VIEW, (0.08, 0.1, 1.0), "moon", amb=0.02)
        ys, xs = np.mgrid[0:S, 0:S]; rr = np.hypot(xs + 0.5 - S / 2, ys + 0.5 - S / 2)
        a = np.clip((R - 1.5 - rr) * 0.9 + 0.5, 0, 1)
        rgb = np.clip(img * 1.45 * np.array(tint), 0, 1)
        _MS[k] = Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), "RGBA")
    return _MS[k]
def put_moon(im, cx, cy, R, tint=(1, 1, 1), glow=0.0, glow_col=(255, 220, 170)):
    if glow > 0:
        g = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
        d.ellipse([cx - R * 1.6, cy - R * 1.6, cx + R * 1.6, cy + R * 1.6], fill=glow_col + (int(120 * glow),))
        im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(R * 0.35)))
    sp = moon(R, tint); im.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2))); return im

# ---------------------------------------------------------------- backgrounds
RNG = np.random.default_rng(16)
STARS = np.c_[RNG.uniform(0, W, 260), RNG.uniform(0, 1000, 260), RNG.uniform(0.6, 2.0, 260), RNG.uniform(0, 6.28, 260)]
def dusk(cr, t, warm=1.0):
    g = cairo.LinearGradient(0, 0, 0, 1100)
    g.add_color_stop_rgb(0, 0.02, 0.06, 0.12); g.add_color_stop_rgb(0.55, 0.05, 0.20, 0.27)
    g.add_color_stop_rgb(0.85, 0.40 * warm + 0.05, 0.25 * warm + 0.12, 0.25); g.add_color_stop_rgb(1, 0.95 * warm, 0.47 * warm, 0.32 * warm)
    cr.rectangle(0, 0, W, 1100); cr.set_source(g); cr.fill()
    cr.rectangle(0, 1100, W, H - 1100); cr.set_source_rgb(0.02, 0.03, 0.05); cr.fill()
    for x, y, r, ph in STARS:
        a = (1 - y / 1000) * (0.6 + 0.4 * math.sin(t * 3 + ph))
        cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, a * 0.8); cr.fill()

SKY = []
_r = np.random.default_rng(7); _x = -20
while _x < W + 40:
    w = _r.uniform(60, 150); h = _r.uniform(70, 330) * (1.25 if _r.random() < 0.15 else 1)
    SKY.append((_x, w, h, _r.random() < 0.25, [(_r.uniform(0.15, 0.85), _r.uniform(0.15, 0.9)) for _ in range(int(h / 30))])); _x += w * _r.uniform(0.75, 1.05)
def skyline(cr, base=1100, scale=1.0, t=0.0):
    for x, w, h, tree, wins in SKY:
        h *= scale
        if tree:
            cr.arc(x + w / 2, base - h * 0.45, w * 0.55, 0, 2 * math.pi); cr.rectangle(x + w / 2 - 6, base - h * 0.45, 12, h * 0.45)
            cr.set_source_rgb(0.015, 0.035, 0.045); cr.fill(); continue
        cr.rectangle(x, base - h, w - 6, h); cr.set_source_rgb(0.02, 0.04, 0.06); cr.fill()
        for i, (u, v) in enumerate(wins):
            on = math.sin(t * 0.7 + i * 1.7 + x) > -0.6
            if on:
                cr.rectangle(x + u * (w - 26), base - h + v * (h - 20) + 6, 10, 13); cr.set_source_rgba(1, 0.8, 0.45, 0.75); cr.fill()

def label(cr, x, y, txt, col, size=42, a=1.0, anchor="c"):
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(size); e = cr.text_extents(txt)
    x0 = x - e[4] / 2 if anchor == "c" else (x if anchor == "l" else x - e[4])
    cr.move_to(x0, y); cr.text_path(txt); cr.set_source_rgba(0, 0, 0, .75 * a); cr.set_line_width(8); cr.stroke_preserve()
    cr.set_source_rgba(*c1(col), a); cr.fill()

# ---------------------------------------------------------------- lower-middle headline (new layout: tag + big line under the picture)
def headline(im, l1, l2, col, t, instant=False, y=1110):
    d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.26)
    f1 = K.fit(d, l1, 46, W - 220, "Bold"); f2 = K.fit(d, l2, 112, W - 180)
    w1 = d.textlength(l1, font=f1); w2 = d.textlength(l2, font=f2)
    # tag pill with the kicker
    x1 = W / 2 - w1 / 2
    if a1 > 0:
        d.rounded_rectangle([x1 - 26, y - 34, x1 + w1 + 26, y + 34], 34, fill=col + (int(235 * a1),))
        d.text((W / 2, y + 1), l1, font=f1, fill=(12, 14, 20, int(255 * a1)), anchor="mm")
    if a2 > 0:
        sc = 1.0 if instant else 0.9 + 0.1 * back(min(1, (t - 0.08) / 0.3))
        f2b = K.fit(d, l2, int(112 * sc), W - 180)
        d.text((W / 2, y + 120), l2, font=f2b, fill=WHT + (int(255 * a2),), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, int(220 * a2)))
    return im

def chip(im, text, t, y=1345):
    return K.chip(im, text, t, y=y) if text else im

# ---------------------------------------------------------------- scenes
def art(sc, t, L):
    s, cr = K.canvas()
    if sc == 0:
        dusk(cr, t)
        im = K.to_pil(s)
        R = 255 + 6 * ease(t / L); cy = 880 - 14 * t
        im = put_moon(im, 560, cy, R, (1.0, 0.86, 0.66), glow=0.9)
        s2, cr2 = K.canvas(); skyline(cr2, 1100, 1.0, t)
        return Image.alpha_composite(im, K.to_pil(s2))
    if sc == 1:
        cr.rectangle(0, 0, W, H); cr.set_source_rgb(0.05, 0.07, 0.10); cr.fill()
        im = K.to_pil(s); r = 92
        cards = [(70, 300, -4, True), (560, 300, 4, False)]
        for i, (x, y, rot, low) in enumerate(cards):
            a = ease((t + 0.12 - 0.15 * i) / 0.35)
            if a <= 0: continue
            cw, ch = 450, 560
            card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); cs = cairo.ImageSurface(cairo.FORMAT_ARGB32, cw, ch); c = cairo.Context(cs)
            c.rectangle(0, 0, cw, ch); c.set_source_rgb(0.96, 0.95, 0.92); c.fill()
            g = cairo.LinearGradient(0, 20, 0, 440)
            if low: g.add_color_stop_rgb(0, 0.04, 0.12, 0.2); g.add_color_stop_rgb(1, 0.9, 0.48, 0.32)
            else: g.add_color_stop_rgb(0, 0.01, 0.03, 0.08); g.add_color_stop_rgb(1, 0.05, 0.14, 0.24)
            c.rectangle(20, 20, cw - 40, 420); c.set_source(g); c.fill()
            if low:
                c.save(); c.rectangle(20, 20, cw - 40, 420); c.clip(); c.translate(20, 0); c.scale(0.38, 0.4); skyline(c, 1100, 1.0, 0); c.restore()
            c.select_font_face("Montserrat", 0, 1); c.set_font_size(36); e = c.text_extents(LOW if low else HIGH)
            c.move_to(cw / 2 - e[4] / 2, 505); c.set_source_rgb(0.12, 0.12, 0.15); c.show_text(LOW if low else HIGH)
            card = spil(cs)
            mcy = 300 if low else 170
            mm = moon(r, (1.0, 0.88, 0.7) if low else (1, 1, 1))
            if low:   # moon behind buildings: composite moon first then re-draw skyline strip
                base = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); base.alpha_composite(card)
                base.alpha_composite(mm, (cw // 2 - mm.width // 2, mcy - mm.height // 2))
                cs2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, cw, ch); c2 = cairo.Context(cs2); c2.rectangle(20, 20, cw - 40, 420); c2.clip()
                c2.translate(20, 0); c2.scale(0.38, 0.4); skyline(c2, 1100, 1.0, 0)
                base.alpha_composite(spil(cs2)); card = base
            else:
                card.alpha_composite(mm, (cw // 2 - mm.width // 2, mcy - mm.height // 2))
            sh = Image.new("RGBA", (cw + 80, ch + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([40, 50, cw + 40, ch + 50], fill=(0, 0, 0, 150))
            sh = sh.filter(ImageFilter.GaussianBlur(18))
            dy = int((1 - a) * 120)
            cr_ = card.rotate(rot * a, expand=True, resample=Image.BICUBIC); shr = sh.rotate(rot * a, expand=True, resample=Image.BICUBIC)
            im.alpha_composite(shr, (x + cw // 2 - shr.width // 2, y + ch // 2 - shr.height // 2 + dy))
            im.alpha_composite(cr_, (x + cw // 2 - cr_.width // 2, y + ch // 2 - cr_.height // 2 + dy))
        # equal-width ruler under both moons
        g = ease((t - 0.9) / 0.4)
        if g > 0:
            s3, c3 = K.canvas()
            for cx in (295, 785):
                yy = 960; w = 2 * r * g
                c3.move_to(cx - w / 2, yy); c3.line_to(cx + w / 2, yy); c3.set_source_rgba(*c1(MINT), 1); c3.set_line_width(8); c3.stroke()
                for xx in (cx - w / 2, cx + w / 2):
                    c3.move_to(xx, yy - 22); c3.line_to(xx, yy + 22); c3.stroke()
            if g > 0.9: label(c3, 540, 985, "=", MINT, 110)
            im = Image.alpha_composite(im, K.to_pil(s3))
        return im
    if sc == 2:
        cr.rectangle(0, 0, W, H); cr.set_source_rgb(0.03, 0.04, 0.07); cr.fill()
        g = cairo.RadialGradient(540, 620, 0, 540, 620, 600); g.add_color_stop_rgba(0, 0.9, 0.45, 0.35, 0.18); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill()
        im = K.to_pil(s)
        R0 = 300; Rh = R0 * 0.985
        im = put_moon(im, 540, 620, Rh, (1.0, 0.88, 0.7), glow=0.5)
        s2, c2 = K.canvas()
        a = ease((t - 0.3) / 0.4)
        c2.arc(540, 620, R0, 0, 2 * math.pi); c2.set_source_rgba(*c1(MINT), 0.95 * a); c2.set_dash([16, 10]); c2.set_line_width(4); c2.stroke(); c2.set_dash([])
        label(c2, 540, 260, f"{HIGH}: 100 %" if LANG == "ru" else f"{HIGH}: 100%", MINT, 40, a)
        im = Image.alpha_composite(im, K.to_pil(s2))
        # magnifier on the right limb (x4) showing the gap
        m = ease((t - 0.8) / 0.45)
        if m > 0:
            Mx, My, MR, Z = 540 + R0 * 0.71, 620 + R0 * 0.71, 150 * m, 4.0
            src = im.crop((int(540 + R0 * 0.71 - 40), int(620 + R0 * 0.71 - 40), int(540 + R0 * 0.71 + 40), int(620 + R0 * 0.71 + 40)))
            src = src.resize((int(80 * Z * m) + 1, int(80 * Z * m) + 1), Image.BICUBIC)
            mask = Image.new("L", src.size, 0); ImageDraw.Draw(mask).ellipse([0, 0, src.width - 1, src.height - 1], fill=255)
            px, py = int(Mx + 60 - src.width / 2), int(My + 10 - src.height / 2)
            im.paste(src, (px, py), mask)
            d = ImageDraw.Draw(im); d.ellipse([px, py, px + src.width, py + src.height], outline=WHT, width=8)
        s4, c4 = K.canvas()
        b = ease((t - 1.0) / 0.35)
        label(c4, 400, 1030, f"{LOW}: 98,5 %" if LANG == "ru" else f"{LOW}: 98.5%", CORAL, 40, b)
        return Image.alpha_composite(im, K.to_pil(s4))
    if sc == 3:
        cr.rectangle(0, 0, W, H); cr.set_source_rgb(0.02, 0.04, 0.08); cr.fill()
        for x, y, r, ph in STARS: cr.arc(x, y * 1.1, r, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.5); cr.fill()
        im = K.to_pil(s)
        ER = 230; ex, ey = 300, 760
        earth = np.zeros((2 * ER + 40, 2 * ER + 40, 3), np.float32)
        MG.sphere(earth, ER + 20, ER + 20, ER, MG.frame_basis((0.3, 0.2, 1)), VIEW, (0.5, 0.4, 0.8), "earth")
        e8 = np.clip(earth * 1.2, 0, 1); ea = (np.hypot(*np.mgrid[0:e8.shape[0], 0:e8.shape[1]] - (ER + 20)) < ER + 14).astype(np.float32) * 1.0
        eim = Image.fromarray((np.dstack([e8, np.maximum(ea * (e8.max(-1) > 0.01), 0)]) * 255).astype(np.uint8), "RGBA")
        im.alpha_composite(eim, (ex - ER - 20, ey - ER - 20))
        # observer at the top of the Earth; moon overhead (above) vs moon on horizon (to the right, same level as observer)
        ox, oy = ex, ey - ER
        mx1, my1 = ex, 140 + 30         # overhead moon (straight up)
        k = ease((t - 0.2) / 0.6)
        mx2, my2 = ex + int(640 * 1.0), oy   # horizon moon
        im = put_moon(im, mx1, my1, 52); im = put_moon(im, mx2, my2, 52, (1, 0.86, 0.66))
        s2, c2 = K.canvas()
        c2.arc(ox, oy, 14, 0, 2 * math.pi); c2.set_source_rgb(*c1(AMBER)); c2.fill()
        label(c2, ox - 60, oy - 10, YOU, AMBER, 36, 1, "r")
        # sight lines
        c2.set_line_width(5)
        c2.move_to(ox, oy - 18); c2.line_to(ox, oy - 18 - (oy - 18 - my1 - 56) * k); c2.set_source_rgba(*c1(MINT), 0.95); c2.stroke()
        c2.move_to(ox + 18, oy); c2.line_to(ox + 18 + (mx2 - 56 - ox - 18) * k, oy); c2.set_source_rgba(*c1(CORAL), 0.95); c2.stroke()
        # extra distance = Earth radius: bracket from centre to surface, mirrored on the horizon line
        b = ease((t - 0.9) / 0.5)
        if b > 0:
            c2.move_to(ex, ey); c2.line_to(ex, ey - ER * b); c2.set_source_rgba(*c1(AMBER), 1); c2.set_dash([12, 8]); c2.set_line_width(6); c2.stroke(); c2.set_dash([])
            c2.arc(ex, ey, 9, 0, 2 * math.pi); c2.fill()
            label(c2, ex + 30, ey - ER / 2 + 14, "R", AMBER, 48, b, "l")
            label(c2, mx2 - 40, oy + 110, KM, AMBER, 52, b, "r")
        label(c2, ex, ey + ER + 70, EARTH, (150, 200, 255), 40)
        return Image.alpha_composite(im, K.to_pil(s2))
    if sc == 4:
        dusk(cr, t, 0.7)
        im = K.to_pil(s)
        R = 110; L1, L2 = (290, 640), (790, 640)
        a = ease(t / 0.4)
        s2, c2 = K.canvas()
        # left: small houses ring (makes the moon look big); right: big circles ring (makes it look small)
        for i in range(8):
            an = i / 8 * 2 * math.pi + 0.2
            x, y = L1[0] + 175 * math.cos(an), L1[1] + 175 * math.sin(an)
            hs = 30 * a
            c2.rectangle(x - hs, y - hs * 0.6, hs * 2, hs * 1.6); c2.move_to(x - hs * 1.2, y - hs * 0.6); c2.line_to(x, y - hs * 1.6); c2.line_to(x + hs * 1.2, y - hs * 0.6)
            c2.close_path(); c2.set_source_rgba(0.30, 0.40, 0.50, 1); c2.fill()
        for i in range(6):
            an = i / 6 * 2 * math.pi
            x, y = L2[0] + 270 * math.cos(an) * 0.68, L2[1] + 270 * math.sin(an)
            c2.arc(x, y, 80 * a, 0, 2 * math.pi); c2.set_source_rgba(0.30, 0.40, 0.50, 1); c2.fill()
        im = Image.alpha_composite(im, K.to_pil(s2))
        im = put_moon(im, *L1, R, (1, 0.88, 0.7)); im = put_moon(im, *L2, R, (1, 0.88, 0.7))
        g = ease((t - 1.3) / 0.5)
        if g > 0:   # reveal: equal-size ring slides from left to right
            s3, c3 = K.canvas(); x = L1[0] + (L2[0] - L1[0]) * g
            c3.arc(x, L1[1], R + 4, 0, 2 * math.pi); c3.set_source_rgba(*c1(MINT), 1); c3.set_line_width(7); c3.stroke()
            c3.arc(L1[0], L1[1], R + 4, 0, 2 * math.pi); c3.set_source_rgba(*c1(MINT), 0.5); c3.set_dash([10, 8]); c3.stroke()
            im = Image.alpha_composite(im, K.to_pil(s3))
        return im
    if sc == 5:
        dusk(cr, t)
        im = K.to_pil(s)
        R = 64; mx, my = 560, 560
        im = put_moon(im, mx, my, R, (1, 0.86, 0.66), glow=0.6)
        s2, c2 = K.canvas(); skyline(c2, 1100, 0.7, t); im = Image.alpha_composite(im, K.to_pil(s2))
        # finger rises from the lower-left toward the moon
        k = ease((t - 0.2) / 1.0); tip = (mx + (1 - k) * -200, my + (1 - k) * 520)
        s3, c3 = K.canvas()
        ang = math.atan2(1300 - tip[1], 160 - tip[0])
        fw = 72
        c3.save(); c3.translate(*tip); c3.rotate(ang - math.pi / 2)
        c3.move_to(-fw, 0); c3.arc_negative(0, 0, fw, math.pi, 0); c3.line_to(fw, 1200); c3.line_to(-fw, 1200); c3.close_path()
        c3.set_source_rgb(0.86, 0.62, 0.50); c3.fill()
        c3.save(); c3.scale(1, 1.25); c3.arc(0, 26, fw * 0.72, 0, 2 * math.pi); c3.restore(); c3.set_source_rgb(0.97, 0.82, 0.78); c3.fill()
        c3.move_to(-fw, 300); c3.line_to(fw, 300); c3.set_source_rgba(0.6, 0.38, 0.3, 0.6); c3.set_line_width(4); c3.stroke()
        c3.restore()
        if k > 0.98:
            c3.arc(mx, my, R + 24 + 4 * math.sin(t * 6), 0, 2 * math.pi); c3.set_source_rgba(*c1(MINT), 0.9); c3.set_line_width(6); c3.stroke()
        im = Image.alpha_composite(im, K.to_pil(s3))
        return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.35)
    if sc == 0:   # dark ground under the headline stays clean; stamp over the moon
        pass
    l1, l2, col = TXT[sc]
    im = headline(im, l1, l2, col, t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 560, 760, rot=-9)
    return chip(im, CHIP[sc], t)

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = 0.0 if (sc == 0 and kk == 0) else D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "MoonIllusion_EN" if LANG == "en" else "MoonIllusion_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "synthwave"), seed=283, lang=LANG))
