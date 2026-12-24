"""Short «Думаешь, у динозавров в сутках было 24 часа? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 24 Dec 2026):
- AGU press release 9 Mar 2020 (de Winter et al., Paleoceanography & Paleoclimatology), rudist shell ~70 Myr old:
  Earth rotated "372 times a year, compared to the current 365" -> "a day lasted only 23 and a half hours";
  cause: "friction from ocean tides, caused by the Moon's gravity, slows Earth's rotation";
  "The moon is pulling away from Earth at 3.82 centimeters (1.5 inches) per year"; the year length itself is constant.
- UW-Madison News 4 Jun 2018 (Meyers & Malinverno, PNAS): 1.4 billion years ago a day lasted "just over 18 hours".
- Fingernails grow ~3 mm/month (~3.5 cm/yr) -> "roughly as fast as fingernails grow" (common NASA comparison).
NEW layout: headline engraved in a STONE SLAB (sandstone texture, chiselled shadow) top; persistent LEFT geological
STRATA column (now / 70 Myr / 1.4 Byr) with an amber marker that travels to the era of each scene.
Palette: sandstone/amber, jungle green, moon silver, coral for "lost time". Scenes: dusk jungle with a walking
sauropod silhouette + «24?» clock, clock losing 30 min, shell cross-section with daily growth lines + 365→372 counter,
Earth with tidal bulge + Moon (brake), Earth-Moon distance creeping + fingertip, day-length bars across eras.
usage: python3 dino_day.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
AMB, SANDC, JUNG, SILV, CORAL, WHT = (255, 176, 64), (232, 206, 160), (96, 190, 110), (200, 214, 230), (255, 112, 90), (246, 244, 238)

if LANG == "ru":
    LINES = [["Думаешь, у динозавров в сутках тоже было двадцать четыре часа?", "Миф!"],
             "Семьдесят миллионов лет назад сутки длились всего двадцать три с половиной часа.",
             "А в году было триста семьдесят два дня — это видно по слоям раковины.",
             "Виновата Луна: её приливы тормозят Землю.",
             "И Луна уходит почти на четыре сантиметра в год — как растут ногти.",
             "А миллиард четыреста миллионов лет назад — чуть больше восемнадцати часов.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("У ДИНОЗАВРОВ В СУТКАХ", "24 ЧАСА?"), ("70 МЛН ЛЕТ НАЗАД СУТКИ", "23,5 ЧАСА"), ("А В ГОДУ БЫЛО", "372 ДНЯ"),
           ("ВИНОВАТА ЛУНА", "ПРИЛИВЫ ТОРМОЗЯТ"), ("ЛУНА УДАЛЯЕТСЯ", "3,8 СМ В ГОД"), ("1,4 МЛРД ЛЕТ НАЗАД", "≈ 18 ЧАСОВ")]
    CHIP = ["", "на 30 минут короче, чем сейчас", "дневные слои раковины, 70 млн лет (AGU)", "приливный горб «трёт» Землю, как тормоз",
            "примерно как растут ногти", "сколько дней было в году при 18-часовых сутках? ↓"]
    STAMP_W = "МИФ"; ERAS = ("сейчас", "70 млн лет", "1,4 млрд лет"); DAYS = "дней"; YR = "в году"
    HH = "ч"; DIST = "384 400 км"; PERY = "+3,8 см/год"; NAIL = "ноготь: ~3,5 см/год"
    BARS = [("1,4 млрд", 18.0, "18 ч"), ("70 млн", 23.5, "23,5 ч"), ("сейчас", 24.0, "24 ч")]
else:
    LINES = [["Think dinosaurs had twenty-four-hour days?", "Myth!"],
             "Seventy million years ago, a day was just twenty-three and a half hours.",
             "And a year had three hundred seventy-two days, recorded in an ancient shell.",
             "Blame the Moon: its tides act like a brake on Earth's spin.",
             "And the Moon drifts away an inch and a half a year, as fast as fingernails grow.",
             "One point four billion years ago? Just over eighteen hours.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("DID DINOSAURS HAVE", "24-HOUR DAYS?"), ("70 MILLION YEARS AGO A DAY", "23.5 HOURS"), ("AND A YEAR HAD", "372 DAYS"),
           ("BLAME THE MOON", "TIDES = BRAKES"), ("THE MOON DRIFTS AWAY", "1.5 INCHES/YEAR"), ("1.4 BILLION YEARS AGO", "≈ 18 HOURS")]
    CHIP = ["", "30 minutes shorter than today", "daily growth layers in a 70-million-year-old shell", "the tidal bulge rubs Earth like a brake",
            "about as fast as fingernails grow", "how many days were in a year with 18-hour days? ↓"]
    STAMP_W = "MYTH"; ERAS = ("today", "70M yrs ago", "1.4B yrs ago"); DAYS = "days"; YR = "a year"
    HH = "h"; DIST = "238,900 mi"; PERY = "+1.5 in/yr"; NAIL = "fingernail: ~1.4 in/yr"
    BARS = [("1.4B yrs ago", 18.0, "18 h"), ("70M yrs ago", 23.5, "23.5 h"), ("today", 24.0, "24 h")]
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT
ERA_OF = [1, 1, 1, 0, 0, 2]
CX = 585                                           # content centre (strata column sits on the left)

def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=tuple(col) + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))
def grad(top, bot):
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    return np.repeat((np.array(top, np.float32) * (1 - yy) + np.array(bot, np.float32) * yy), W, axis=1)
def to_im(img, bloom=0.4, grain=2.0): return Image.fromarray(MG.post(img, bloom=bloom, grain=grain)).convert("RGBA")
def space(t, seed):
    return grad((0.0, 0.006, 0.014), (0.02, 0.02, 0.035)) + MG.stars(W, H, seed=seed, t=t, n=900) * 0.55

# ---------------------------------------------------------------- props
def blobline(d, pts, r0, r1, col):
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        r = r0 + (r1 - r0) * i / max(1, n - 1); d.ellipse([x - r, y - r, x + r, y + r], fill=col)
def bez(p0, p1, p2, n=40):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1])
            for u in np.linspace(0, 1, n)]
def sauropod(d, x, y, s, ph, col):
    """generic long-necked dinosaur silhouette, body centre (x, y), facing right."""
    for k, (lx, off) in enumerate(((-0.55, 0.0), (-0.35, math.pi), (0.45, math.pi), (0.65, 0.0))):
        sw = 0.12 * s * math.sin(ph + off); top = y + 0.15 * s
        d.polygon([(x + lx * s - 0.13 * s, top), (x + lx * s + 0.13 * s, top), (x + lx * s + 0.11 * s + sw, y + 0.95 * s), (x + lx * s - 0.11 * s + sw, y + 0.95 * s)], fill=col)
    d.ellipse([x - 1.05 * s, y - 0.42 * s, x + 1.05 * s, y + 0.45 * s], fill=col)
    bob = 0.04 * s * math.sin(ph * 2)
    blobline(d, bez((x + 0.7 * s, y - 0.1 * s), (x + 1.45 * s, y - 0.5 * s), (x + 1.65 * s, y - 1.75 * s + bob)), 0.30 * s, 0.11 * s, col)
    hx, hy = x + 1.68 * s, y - 1.82 * s + bob
    d.ellipse([hx - 0.12 * s, hy - 0.10 * s, hx + 0.30 * s, hy + 0.10 * s], fill=col)
    blobline(d, bez((x - 0.85 * s, y - 0.05 * s), (x - 1.9 * s, y + 0.05 * s), (x - 2.7 * s, y + 0.45 * s + 0.08 * s * math.sin(ph))), 0.30 * s, 0.03 * s, col)
def palm(d, x, y, h, lean, col, t=0.0):
    pts = bez((x, y), (x + lean * 0.4, y - h * 0.5), (x + lean, y - h), 24)
    blobline(d, pts, h * 0.035, h * 0.022, col)
    tx, ty = pts[-1]
    for i in range(9):
        q = math.radians(-10 + i * 22.5) + 0.05 * math.sin(t * 1.5 + i)
        ex, ey = tx + h * 0.42 * math.cos(q), ty - h * 0.10 + h * 0.30 * abs(math.sin(q)) * 0.4 + h * 0.16 * (1 - math.sin(q))
        blobline(d, bez((tx, ty), (tx + (ex - tx) * 0.5, ty - h * 0.14), (ex, ey), 16), h * 0.028, h * 0.006, col)
def clock(im, cx, cy, R, hours_frac, lost=0.0, a=1.0, face=(250, 244, 230)):
    """24-hour dial. hours_frac: hand position 0..1 of a full day; lost: fraction of the dial shaded coral (missing time)."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([cx - R - 18, cy - R - 18 + 16, cx + R + 18, cy + R + 18 + 16], fill=(0, 0, 0, int(130 * a)))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im, "RGBA"); A = int(255 * a)
    d.ellipse([cx - R - 16, cy - R - 16, cx + R + 16, cy + R + 16], fill=AMB + (A,))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=face + (A,))
    if lost > 0.001:
        d.pieslice([cx - R + 8, cy - R + 8, cx + R - 8, cy + R - 8], -90 - 360 * lost, -90, fill=CORAL + (int(230 * a),))
    for i in range(48):
        q = math.radians(90 - i * 7.5); big = i % 2 == 0
        r0 = R * (0.84 if big else 0.90)
        d.line([cx + r0 * math.cos(q), cy - r0 * math.sin(q), cx + R * 0.95 * math.cos(q), cy - R * 0.95 * math.sin(q)], fill=(40, 34, 28, A), width=6 if big else 3)
    for hh in (0, 6, 12, 18):
        q = math.radians(90 - hh * 15)
        d.text((cx + R * 0.68 * math.cos(q), cy - R * 0.68 * math.sin(q)), "24" if hh == 0 else str(hh), font=K.fnt(int(R * 0.17)), fill=(40, 34, 28, A), anchor="mm")
    q = math.radians(90 - 360 * hours_frac)
    d.line([cx, cy, cx + R * 0.78 * math.cos(q), cy - R * 0.78 * math.sin(q)], fill=(30, 26, 22, A), width=12)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(30, 26, 22, A))

# ---------------------------------------------------------------- scenes
_JBG = None
def jungle(t, dusk=1.0):
    global _JBG
    if _JBG is None: _JBG = grad((0.10, 0.06, 0.16), (0.95, 0.45, 0.16)) + MG.sun_glow(W, H, 700, 1080, 200) * 0.7
    im = to_im(_JBG, 0.25, 1.5); d = ImageDraw.Draw(im, "RGBA")
    d.polygon([(520, 1330), (760, 980), (830, 990), (1080, 1330)], fill=(70, 34, 40, 255))              # volcano
    for i in range(6):                                                                                  # smoke
        r = 40 + i * 22 + 6 * t; yy = 950 - i * 70 - t * 18
        d.ellipse([795 - r + i * 18, yy - r * 0.7, 795 + r + i * 18, yy + r * 0.7], fill=(60, 40, 50, max(0, 120 - i * 18)))
    d.rectangle([0, 1320, W, H], fill=(26, 18, 22, 255))
    return im, d

def art(sc, t, L):
    if sc == 0:
        im, d = jungle(t)
        DK = (22, 14, 18, 255)
        sauropod(d, 380 + 26 * t, 1190, 140, t * 3.2, DK)
        for x, h, ln in ((130, 560, 60), (1000, 640, -90), (60, 380, 40)):
            palm(d, x, 1350, h, ln, DK, t)
        clock(im, CX + 20, 640, 170, (t * 0.35) % 1.0)
        d = ImageDraw.Draw(im, "RGBA")
        label(d, CX + 20, 640, "?", CORAL, 150, 0.85 + 0.15 * math.sin(t * 6), w="ExtraBold")
        return im
    if sc == 1:
        im, d = jungle(t); d.rectangle([0, 0, W, H], fill=(10, 6, 10, 150))
        k = ease((t - 0.35) / 1.1)
        clock(im, CX, 880, 330, 1.0 - k * 30 / 1440, lost=k * 30 / 1440)
        d = ImageDraw.Draw(im, "RGBA")
        mins = 24 * 60 - 30 * k
        txt = f"{int(mins // 60)}:{int(mins % 60):02d}"
        d.rounded_rectangle([CX - 210, 1250, CX + 210, 1350], 22, fill=(20, 16, 14, 230), outline=AMB + (200,), width=4)
        d.text((CX, 1300), txt, font=K.fnt(78), fill=(AMB if k < 1 else CORAL) + (255,), anchor="mm")
        if k > 0.05: label(d, CX + 250, 560, "−30 мин" if LANG == "ru" else "−30 min", CORAL, 64, k, "mm", "ExtraBold")
        return im
    if sc == 2:
        img = grad((0.05, 0.09, 0.12), (0.02, 0.20, 0.24))
        im = to_im(img, 0.2); d = ImageDraw.Draw(im, "RGBA")
        cx, cy = CX, 1000; k = ease((t - 0.2) / 1.6)
        for i in range(70):                                                                             # shell cross-section (cone)
            u = i / 69; r = 90 + 300 * u
            col = (int(225 - 60 * (i % 5 == 0) - 25 * u), int(200 - 55 * (i % 5 == 0) - 30 * u), int(160 - 40 * u), 255)
            d.chord([cx - r, cy - r * 1.05, cx + r, cy + r * 1.05], 200, 340, fill=col)
        for i in range(140):                                                                            # daily growth lines
            u = i / 139; r = 92 + 296 * u
            if u > k: break
            d.arc([cx - r, cy - r * 1.05, cx + r, cy + r * 1.05], 202, 338, fill=(120, 80, 50, 120 if i % 7 else 230), width=2)
        mx, my = cx + 150, cy - 280                                                                     # magnifier
        d.ellipse([mx - 120, my - 120, mx + 120, my + 120], outline=SILV + (255,), width=12)
        d.line([mx + 85, my + 85, mx + 170, my + 170], fill=SILV + (255,), width=22)
        for j in range(9): d.line([mx - 90, my - 70 + j * 18, mx + 90, my - 70 + j * 18], fill=(120, 80, 50, 200), width=3)
        n = int(round(365 + 7 * ease((t - 1.0) / 0.7)))
        d.rounded_rectangle([CX - 230, 1180, CX + 230, 1300], 24, fill=(14, 20, 22, 235), outline=JUNG + (220,), width=4)
        d.text((CX, 1240), f"{n} {DAYS}", font=K.fnt(80), fill=(JUNG if n > 365 else WHT) + (255,), anchor="mm")
        return im
    if sc == 3:
        img = space(t, 31)
        ex, ey, R = 470, 960, 230
        th = 0.6 + t * 0.5
        MG.sphere(img, ex, ey, R, MG.spin(MG.frame_basis((0.0, 0.0, 1.0)), th), MG.view_basis(0.5), (0.3, 0.5, 0.8), "earth")
        MG.sphere(img, 900, 760, 70, MG.frame_basis((0.0, 0.0, 1.0)), MG.view_basis(0.0), (-0.6, 0.4, 0.7), "moon")
        im = to_im(img, 0.35)
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        k = ease(t / 0.6); ang = math.radians(-24 + 6 * math.sin(t))                                      # tidal bulge, ahead of the Moon line
        bul = Image.new("RGBA", (800, 800), (0, 0, 0, 0)); bd = ImageDraw.Draw(bul)
        bd.ellipse([400 - R - 70 * k, 400 - R + 10, 400 + R + 70 * k, 400 + R - 10], fill=(80, 170, 255, 90), outline=(140, 210, 255, 200), width=4)
        bul = bul.rotate(36 + 4 * math.sin(t), resample=Image.BICUBIC)
        lay.alpha_composite(bul, (ex - 400, ey - 400))
        im = Image.alpha_composite(im, lay)
        d = ImageDraw.Draw(im, "RGBA")
        d.line([ex, ey, 900, 760], fill=(255, 255, 255, 50), width=3)
        sp = 1.0 - 0.35 * ease((t - 0.8) / 1.5)                                                            # spin arrow shrinking = braking
        a0 = math.degrees(t * 1.6 * sp) % 360
        d.arc([ex - R - 50, ey - R - 50, ex + R + 50, ey + R + 50], a0, a0 + 120 * sp, fill=AMB + (255,), width=14)
        q = math.radians(a0 + 120 * sp); px, py = ex + (R + 50) * math.cos(q), ey + (R + 50) * math.sin(q)
        d.polygon([(px - 30 * math.sin(q) * -1, py + 30 * math.cos(q)), (px - 22 * math.cos(q), py - 22 * math.sin(q)), (px + 22 * math.cos(q), py + 22 * math.sin(q))], fill=AMB + (255,))
        for i in range(3):                                                                                   # brake sparks
            if t > 0.8:
                fx = ex + (R + 75) * math.cos(math.radians(-30 + i * 9)); fy = ey + (R + 75) * math.sin(math.radians(-30 + i * 9))
                d.ellipse([fx - 7, fy - 7, fx + 7, fy + 7], fill=CORAL + (int(200 * (0.5 + 0.5 * math.sin(t * 20 + i))),))
        label(d, 900, 880, "Луна" if LANG == "ru" else "Moon", SILV, 42, 1)
        return im
    if sc == 4:
        img = space(t, 37)
        k = ease((t - 0.2) / 2.2)
        mx = 760 + 120 * k
        MG.sphere(img, 300, 860, 120, MG.spin(MG.frame_basis((0.0, 0.0, 1.0)), t * 0.6), MG.view_basis(0.3), (0.5, 0.4, 0.7), "earth")
        MG.sphere(img, int(mx), 860, 60, MG.frame_basis((0.0, 0.0, 1.0)), MG.view_basis(0.0), (-0.7, 0.3, 0.6), "moon")
        im = to_im(img, 0.35); d = ImageDraw.Draw(im, "RGBA")
        d.line([300, 990, mx, 990], fill=SILV + (200,), width=4)
        for x in (300, mx): d.line([x, 970, x, 1010], fill=SILV + (220,), width=4)
        label(d, (300 + mx) / 2, 1040, DIST, SILV, 40, 1)
        label(d, mx, 760, PERY, JUNG, 58, ease((t - 0.3) / 0.4), w="ExtraBold")
        fx, fy = CX, 1240                                                                                    # fingertip with nail
        d.rounded_rectangle([fx - 230, fy - 70, fx + 60, fy + 70], 70, fill=(222, 170, 140, 255))
        d.rounded_rectangle([fx - 40, fy - 52, fx + 50, fy + 52], 40, fill=(250, 220, 214, 255), outline=(190, 140, 120, 255), width=4)
        g = 6 + 14 * ease((t - 1.2) / 1.0)
        d.rounded_rectangle([fx + 30, fy - 46, fx + 50 + g, fy + 46], 18, fill=(255, 246, 240, 255))
        return im
    if sc == 5:
        img = grad((0.05, 0.04, 0.08), (0.12, 0.08, 0.06))
        im = to_im(img, 0.2); d = ImageDraw.Draw(im, "RGBA")
        x0, x1 = 210, 950; base = 1190; top = 540
        for i, (nm, hrs, tx) in enumerate(BARS):
            k = ease((t - 0.2 - i * 0.35) / 0.7)
            y = base - i * 0.0; cx = x0 + 50 + i * 245
            hgt = (base - top) * hrs / 24 * k
            col = (CORAL, AMB, JUNG)[i]
            d.rounded_rectangle([cx, base - hgt, cx + 170, base], 20, fill=col + (235,))
            if k > 0.6:
                label(d, cx + 85, base - hgt - 50, tx, WHT, 60, ease((k - 0.6) / 0.4), w="ExtraBold")
            f = K.fit(d, nm, 42, 240, "ExtraBold")
            d.text((cx + 85, base + 45), nm, font=f, fill=SANDC + (255,), anchor="mm")
        d.line([x0 + 30, base, x1, base], fill=(255, 255, 255, 120), width=4)
        return im

# ---------------------------------------------------------------- layout: stone slab + strata column
_rng = np.random.default_rng(7)
_SLAB = None
def slab_tex(w, h):
    global _SLAB
    if _SLAB is None:
        n = _rng.normal(0, 1, (h // 4 + 1, w // 4 + 1)).astype(np.float32)
        n = np.array(Image.fromarray(((n * 20) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) - 128
        yy = np.arange(h)[:, None]; bands = 10 * np.sin(yy / 9.0 + np.sin(np.arange(w)[None, :] / 90.0) * 2)
        base = np.array([150, 120, 86], np.float32)
        img = np.clip(base[None, None, :] + (n + bands)[..., None] * np.array([0.9, 0.8, 0.6]), 0, 255).astype(np.uint8)
        _SLAB = Image.fromarray(img).convert("RGBA")
    return _SLAB
def slab(im, l1, l2, t, instant=False):
    x0, x1, y0, y1 = 150, 1000, 105, 395
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([x0 + 10, y0 + 20, x1 + 10, y1 + 20], 26, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(16)))
    tex = slab_tex(x1 - x0, y1 - y0); m = Image.new("L", tex.size, 0)
    ImageDraw.Draw(m).polygon([(0, 14), (30, 0), (x1 - x0 - 40, 6), (x1 - x0, 30), (x1 - x0 - 6, y1 - y0 - 20), (x1 - x0 - 50, y1 - y0), (20, y1 - y0 - 8), (4, y1 - y0 - 50)], fill=255)
    im.paste(tex, (x0, y0), m)
    d = ImageDraw.Draw(im, "RGBA")
    k = 1.0 if instant else ease((t - 0.02) / 0.22)
    f1 = K.fit(d, l1, 46, x1 - x0 - 80, "Bold"); f2 = K.fit(d, l2, 112, x1 - x0 - 80)
    for (dx, dy, c) in ((-2, -2, (60, 40, 24, 255)), (2, 2, (250, 230, 190, 160))):                 # chiselled look
        d.text((x0 + 44 + dx, y0 + 70 + dy), l1, font=f1, fill=c, anchor="lm")
    d.text((x0 + 44, y0 + 70), l1, font=f1, fill=(54, 34, 20, 255), anchor="lm")
    yy = y0 + 190 + (1 - k) * 12
    d.text((x0 + 44 + 4, yy + 5), l2, font=f2, fill=(40, 22, 10, int(220 * k)), anchor="lm")
    d.text((x0 + 44, yy), l2, font=f2, fill=AMB + (int(255 * k),), anchor="lm", stroke_width=3, stroke_fill=(70, 36, 10, int(255 * k)))
    return im
ERA_Y = (520, 930, 1340)
def strata(im, sc, t):
    d = ImageDraw.Draw(im, "RGBA"); x0, x1 = 38, 92
    cols = [(120, 150, 90), (170, 130, 80), (140, 100, 70), (190, 160, 110), (110, 80, 60), (160, 120, 90), (90, 64, 50)]
    y = 470; i = 0
    while y < 1400:
        hgt = 60 + (i * 37) % 70; d.rectangle([x0, y, x1, min(1400, y + hgt)], fill=cols[i % len(cols)] + (230,)); y += hgt; i += 1
    d.rectangle([x0, 470, x1, 1400], outline=(255, 255, 255, 90), width=3)
    prev = ERA_OF[sc - 1] if sc > 0 else ERA_OF[0]
    k = 1.0 if sc == 0 else ease(t / 0.5)
    my = ERA_Y[prev] + (ERA_Y[ERA_OF[sc]] - ERA_Y[prev]) * k
    for j, nm in enumerate(ERAS):
        on = j == ERA_OF[sc]
        d.line([x1, ERA_Y[j], x1 + 14, ERA_Y[j]], fill=(255, 255, 255, 160), width=3)
        d.text((x0, ERA_Y[j] - 40), nm, font=K.fnt(31, "ExtraBold"), fill=(AMB if on else (210, 200, 180)) + (255 if on else 150,), anchor="lm",
               stroke_width=3, stroke_fill=(0, 0, 0, 180))
    d.polygon([(x1 + 4, my), (x1 + 34, my - 20), (x1 + 34, my + 20)], fill=AMB + (255,))
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.30)
    im = strata(im, sc, t)
    im = slab(im, *TXT[sc], t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, CX, 1000, col=(255, 70, 70), rot=-9)
    return K.chip(im, CHIP[sc], t, y=1385) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "DinoDay_EN" if LANG == "en" else "DinoDay_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "trap"), seed=391, lang=LANG))
