"""Short «Думаешь, космос очень далеко? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 22 Dec 2026):
- Space.com «The Kármán Line: Where does space begin?»: "a boundary 62 miles (100 kilometers) above mean sea level";
  the FAI uses 100 km; NASA / US military use 50 miles (~80 km). National Geographic «Where is the edge of space?» agrees.
- ISS: "orbits Earth at an average altitude of 248 miles (400 kilometers)" (Space.com) -> ~4 h at 100 km/h (60 mph).
- Moon: mean distance 384 400 km / 238 855 mi (NASA) -> 3 844 h = 160 days at 100 km/h; at 60 mph ~3 981 h = ~5.5 months.
- Everest 8 849 m -> 100 km ≈ 11.3 Everests.
NEW layout: headline on a green HIGHWAY SIGN (white border, up-arrow) at the top + persistent LEFT log-scale ALTITUDE
gauge (1 km … 400 000 km) whose marker climbs through the story. Palette: road-sign green / asphalt / sky blue → space
black / taillight red / lane yellow.
Scenes: road that bends straight up into the stars + car (rear view); vertical climb with sky darkening and the Kármán
line; speedometer + clock (1 h); 11 stacked Everests; Earth limb + station at 400 km; Earth → Moon road with day counter.
usage: python3 space_drive.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
SIGN, ASPH, LANE, RED, SKY, WHT, ICE, GOLD = (0, 112, 72), (52, 54, 60), (255, 206, 60), (255, 62, 58), (90, 170, 255), (246, 246, 250), (190, 225, 255), (255, 196, 84)

if LANG == "ru":
    LINES = [["Думаешь, космос очень далеко?", "Миф!"],
             "До границы космоса всего сто километров.",
             "Если бы машина могла ехать прямо вверх, ты был бы там примерно за час.",
             "Это всего в одиннадцать раз выше Эвереста.",
             "До космической станции около четырёхсот километров. Четыре часа пути.",
             "А вот до Луны ехать без остановок сто шестьдесят дней.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("КОСМОС", "ОЧЕНЬ ДАЛЕКО?"), ("ГРАНИЦА КОСМОСА", "100 КМ"), ("НА МАШИНЕ ВВЕРХ", "≈ 1 ЧАС"),
           ("ЭТО ВЫШЕ ЭВЕРЕСТА", "В 11 РАЗ"), ("ДО КОСМИЧЕСКОЙ СТАНЦИИ", "≈ 4 ЧАСА"), ("А ДО ЛУНЫ", "160 ДНЕЙ")]
    CHIP = ["", "линия Кармана — граница по FAI", "при 100 км/ч без остановок", "Эверест — 8,8 км",
            "МКС летает на высоте ≈ 400 км", "угадай: сколько ехать до Солнца? ↓"]
    STAMP_W, KM, KMH, MIN, DAY, H_ = "МИФ", "км", "км/ч", "мин", "день", "ч"
    KARMAN, ISS_L, MOON_L, ALT = "линия Кармана", "МКС", "Луна", "ВЫСОТА"
    TICKS = [(1, "1"), (10, "10"), (100, "100"), (1000, "1 тыс"), (10000, "10 тыс"), (100000, "100 тыс")]
    MAXH, KARMAN_H, ISS_H, MOON_H, EVER = 100, 100, 400, 384400, 8.849
    MOON_DIST = "384 400 км"; DAYS = 160
else:
    LINES = [["Do you think space is really far away?", "Myth!"],
             "The edge of space is just sixty-two miles up.",
             "If your car could drive straight up, you'd get there in about an hour.",
             "That's only about eleven times higher than Mount Everest.",
             "The space station is about two hundred fifty miles up. Around four hours.",
             "But driving nonstop to the Moon would take about five and a half months.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("IS SPACE", "REALLY FAR AWAY?"), ("THE EDGE OF SPACE", "62 MILES"), ("DRIVING STRAIGHT UP", "≈ 1 HOUR"),
           ("THAT'S EVEREST", "× 11"), ("TO THE SPACE STATION", "≈ 4 HOURS"), ("BUT TO THE MOON", "5.5 MONTHS")]
    CHIP = ["", "the Kármán line, 100 km", "at 60 mph, no stops", "Everest = 5.5 miles",
            "the ISS flies ~250 miles up", "guess: how long to drive to the Sun? ↓"]
    STAMP_W, KM, KMH, MIN, DAY, H_ = "MYTH", "mi", "mph", "min", "day", "h"
    KARMAN, ISS_L, MOON_L, ALT = "Kármán line", "ISS", "Moon", "ALTITUDE"
    TICKS = [(1, "1"), (10, "10"), (100, "100"), (1000, "1k"), (10000, "10k"), (100000, "100k")]
    MAXH, KARMAN_H, ISS_H, MOON_H, EVER = 62, 62, 250, 238855, 5.5
    MOON_DIST = "238 855 mi"; DAYS = 166
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

YY = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
def sky(dark, t, seed=3, stars=1.0):
    """dark 0 = day-blue sky, 1 = black space; stars fade in with dark."""
    top = np.array([0.10, 0.32, 0.75]) * (1 - dark) + np.array([0.0, 0.0, 0.01]) * dark
    bot = np.array([0.55, 0.78, 1.0]) * (1 - dark) ** 1.5 + np.array([0.03, 0.08, 0.22]) * dark
    img = np.repeat((top * (1 - YY) + bot * YY).astype(np.float32), W, axis=1)
    if dark > 0.2: img += MG.stars(W, H, seed=seed, t=t, n=900) * 0.7 * min(1, (dark - 0.2) / 0.5) * stars
    return img
def to_im(img, bloom=0.4): return Image.fromarray(MG.post(img, bloom=bloom, grain=2.0)).convert("RGBA")
def fmt(n): return f"{int(n):,}".replace(",", " ")
def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=col + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))

# ---------------------------------------------------------------- car sprites
def car_rear(d, cx, by, w, t):
    h = w * 0.62
    d.rounded_rectangle([cx - w * 0.5, by - h * 0.62, cx + w * 0.5, by - h * 0.05], int(w * 0.09), fill=(200, 40, 46, 255))
    d.polygon([(cx - w * 0.36, by - h * 0.62), (cx + w * 0.36, by - h * 0.62), (cx + w * 0.28, by - h), (cx - w * 0.28, by - h)], fill=(170, 30, 38, 255))
    d.polygon([(cx - w * 0.30, by - h * 0.64), (cx + w * 0.30, by - h * 0.64), (cx + w * 0.24, by - h * 0.94), (cx - w * 0.24, by - h * 0.94)], fill=(30, 40, 60, 255))
    glow = 0.8 + 0.2 * math.sin(t * 6)
    for s in (-1, 1):
        x0 = cx + s * w * 0.40
        d.rounded_rectangle([min(x0, x0 - s * w * 0.16), by - h * 0.50, max(x0, x0 - s * w * 0.16), by - h * 0.38], 6, fill=(255, int(70 * glow), 60, 255))
        d.rounded_rectangle([cx + s * w * 0.30 - w * 0.08, by - h * 0.06, cx + s * w * 0.30 + w * 0.08, by + h * 0.10], 8, fill=(18, 18, 22, 255))
    d.rounded_rectangle([cx - w * 0.13, by - h * 0.30, cx + w * 0.13, by - h * 0.18], 4, fill=(236, 236, 230, 255))

def car_top(im, cx, cy, L, ang=0.0):
    """top view car pointing up (ang in degrees, ccw)."""
    S = int(L * 1.3); lay = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c = S / 2; w = L * 0.48
    d.rounded_rectangle([c - w / 2, c - L / 2, c + w / 2, c + L / 2], int(w * 0.35), fill=(210, 42, 48, 255))
    d.rounded_rectangle([c - w * 0.38, c - L * 0.22, c + w * 0.38, c + L * 0.18], int(w * 0.2), fill=(40, 52, 76, 255))
    d.rounded_rectangle([c - w * 0.34, c - L * 0.12, c + w * 0.34, c + L * 0.08], int(w * 0.15), fill=(176, 34, 40, 255))
    for s in (-1, 1):
        d.ellipse([c + s * w * 0.32 - 7, c - L / 2 + 4, c + s * w * 0.32 + 7, c - L / 2 + 16], fill=(255, 250, 210, 255))
        d.rectangle([c + s * w * 0.36 - 6, c + L / 2 - 10, c + s * w * 0.36 + 6, c + L / 2 - 2], fill=(255, 60, 50, 255))
    lay = lay.rotate(ang, resample=Image.BICUBIC)
    im.alpha_composite(lay, (int(cx - S / 2), int(cy - S / 2)))

def mountain(d, cx, by, w, h, a=1.0):
    A = int(255 * a)
    d.polygon([(cx - w / 2, by), (cx + w / 2, by), (cx + w * 0.06, by - h), (cx - w * 0.04, by - h * 0.92)], fill=(92, 100, 118, A))
    d.polygon([(cx + w * 0.06, by - h), (cx + w / 2, by), (cx + w * 0.12, by)], fill=(66, 72, 88, A))
    d.polygon([(cx - w * 0.04, by - h * 0.92), (cx + w * 0.06, by - h), (cx + w * 0.17, by - h * 0.66), (cx + w * 0.05, by - h * 0.72),
               (cx - w * 0.06, by - h * 0.62), (cx - w * 0.16, by - h * 0.66)], fill=(240, 244, 250, A))

def station(d, cx, cy, s, a=1.0):
    A = int(255 * a)
    d.rectangle([cx - s, cy - s * 0.05, cx + s, cy + s * 0.05], fill=(200, 200, 205, A))
    for k in (-0.85, -0.55, 0.55, 0.85):
        x = cx + k * s
        d.rectangle([x - s * 0.12, cy - s * 0.55, x + s * 0.12, cy - s * 0.08], fill=(200, 150, 50, A), outline=(90, 60, 20, A))
        d.rectangle([x - s * 0.12, cy + s * 0.08, x + s * 0.12, cy + s * 0.55], fill=(200, 150, 50, A), outline=(90, 60, 20, A))
    d.rounded_rectangle([cx - s * 0.12, cy - s * 0.22, cx + s * 0.12, cy + s * 0.22], 6, fill=(230, 230, 235, A))
    d.rounded_rectangle([cx - s * 0.45, cy - s * 0.09, cx + s * 0.45, cy + s * 0.09], 6, fill=(225, 225, 230, A))

def dial(d, cx, cy, r, frac, col, top, sub, ticks=10, a=1.0):
    A = int(255 * a)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(14, 18, 28, int(235 * a)), outline=(255, 255, 255, int(90 * a)), width=4)
    a0, a1 = math.radians(225), math.radians(-45)
    for i in range(ticks + 1):
        q = a0 + (a1 - a0) * i / ticks; r1 = r * (0.80 if i % 2 else 0.74)
        d.line([cx + r * 0.9 * math.cos(q), cy - r * 0.9 * math.sin(q), cx + r1 * math.cos(q), cy - r1 * math.sin(q)], fill=(255, 255, 255, int(200 * a)), width=4)
    d.arc([cx - r * 0.9, cy - r * 0.9, cx + r * 0.9, cy + r * 0.9], -225, -225 + 270 * frac, fill=col + (A,), width=12)
    q = a0 + (a1 - a0) * frac
    d.line([cx, cy, cx + r * 0.72 * math.cos(q), cy - r * 0.72 * math.sin(q)], fill=col + (A,), width=9)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=col + (A,))
    d.text((cx, cy + r * 0.42), top, font=K.fnt(int(r * 0.30)), fill=WHT + (A,), anchor="mm")
    d.text((cx, cy + r * 0.68), sub, font=K.fnt(int(r * 0.15), "Bold"), fill=(200, 205, 215, A), anchor="mm")

def clock(d, cx, cy, r, mins, col, a=1.0):
    A = int(255 * a)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(236, 238, 242, A), outline=(14, 18, 28, A), width=8)
    for i in range(12):
        q = math.radians(90 - i * 30); r1 = r * 0.78
        d.line([cx + r * 0.9 * math.cos(q), cy - r * 0.9 * math.sin(q), cx + r1 * math.cos(q), cy - r1 * math.sin(q)], fill=(30, 34, 44, A), width=6)
    if mins > 0:
        d.pieslice([cx - r * 0.74, cy - r * 0.74, cx + r * 0.74, cy + r * 0.74], -90, -90 + 360 * min(mins, 60) / 60, fill=col + (int(110 * a),))
    q = math.radians(90 - mins * 6)
    d.line([cx, cy, cx + r * 0.70 * math.cos(q), cy - r * 0.70 * math.sin(q)], fill=(20, 24, 34, A), width=9)
    q = math.radians(90 - mins * 0.5)
    d.line([cx, cy, cx + r * 0.45 * math.cos(q), cy - r * 0.45 * math.sin(q)], fill=(20, 24, 34, A), width=12)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=col + (A,))

def dashed(d, p0, p1, col, w=5, dash=22, gap=16, off=0.0):
    (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0)
    if L < 1: return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L; s = -(off % (dash + gap))
    while s < L:
        a, b = max(0, s), min(L, s + dash)
        if b > a: d.line([x0 + ux * a, y0 + uy * a, x0 + ux * b, y0 + uy * b], fill=col, width=w)
        s += dash + gap

# ---------------------------------------------------------------- scenes
ALT_OF = {}
def alt(sc, t, L):
    if sc == 0: return 0.0
    if sc == 1: return MAXH * ease((t - 0.15) / max(0.8, L - 0.6))
    if sc in (2, 3): return MAXH
    if sc == 4: return MAXH + (ISS_H - MAXH) * ease((t - 0.2) / 1.2)
    return ISS_H * (MOON_H / ISS_H) ** ease((t - 0.3) / 1.4)

def art(sc, t, L):
    if sc == 0:
        img = sky(0.55, t, 5)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        hz = 1080
        d.rectangle([0, hz, W, H], fill=(22, 52, 34, 255))
        for i in range(8):                                           # field stripes
            y = hz + (i ** 1.6) * 14; d.line([0, y, W, y], fill=(30, 66, 42, 255), width=3)
        d.polygon([(540 - 60, hz), (540 + 60, hz), (540 + 520, H), (540 - 520, H)], fill=ASPH + (255,))
        # glowing ribbon: the road bends straight up into the sky
        for k in range(26, 0, -1):
            d.polygon([(540 - 60 - k * 2, hz + 4), (540 + 60 + k * 2, hz + 4), (540 + 14 + k, 470), (540 - 14 - k, 470)], fill=(120, 190, 255, 4))
        d.polygon([(540 - 60, hz + 2), (540 + 60, hz + 2), (540 + 12, 470), (540 - 12, 470)], fill=(64, 70, 84, 230))
        for i in range(14):                                          # lane dashes moving toward the viewer / up
            s0 = ((i + t * 2.2) % 14) / 14
            y0 = hz + (H - hz) * s0 ** 2; y1 = hz + (H - hz) * min(1, (s0 + 0.035)) ** 2; wl = 4 + 22 * s0
            d.polygon([(540 - wl / 2, y0), (540 + wl / 2, y0), (540 + wl / 2 * 1.1, y1), (540 - wl / 2 * 1.1, y1)], fill=LANE + (255,))
            u0 = ((i + t * 2.2) % 14) / 14; ya = hz - (hz - 470) * u0; yb = ya - 26 * (1 - u0) - 6
            d.line([540, ya, 540, yb], fill=LANE + (int(220 * (1 - u0)),), width=max(2, int(8 * (1 - u0))))
        car_rear(d, 540 + 10 * math.sin(t * 1.3), 1440, 330, t)
        return im
    if sc == 1:
        k = alt(1, t, L) / MAXH
        img = sky(min(1, k * 1.1), t, 9)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        gy = 1500 + 900 * k                                          # ground falls away
        if gy < H + 400:
            R = 3000 + 6000 * k
            d.ellipse([540 - R, gy, 540 + R, gy + 2 * R], fill=(22, 60, 40, 255))
            d.ellipse([540 - R, gy - 10, 540 + R, gy + 2 * R], outline=(140, 200, 255, int(160 * (1 - k))), width=14)
        # Kármán line comes down from above and stops at the car
        ky = -40 + (720 - -40) * ease((t - 0.2) / max(0.8, L - 0.6))
        dashed(d, (150, ky), (1000, ky), (255, 255, 255, 230), w=5, off=t * 40)
        label(d, 490, ky - 32, KARMAN, ICE, 38, 1.0, "rm"); label(d, 600, ky - 32, f"{MAXH} {KM}", ICE, 42, 1.0, "lm", "ExtraBold")
        d.rectangle([505, 0, 575, H], fill=(52, 56, 66, 220))
        dashed(d, (540, H), (540, 0), LANE + (230,), w=6, dash=34, gap=26, off=-t * 420)
        im2 = im; car_top(im2, 540, 860, 170)
        d = ImageDraw.Draw(im2, "RGBA")
        label(d, 780, 1150, f"{fmt(alt(1, t, L))} {KM}", WHT, 92, 1, w="ExtraBold")
        return im2
    if sc == 2:
        img = sky(1.0, t, 13)
        ys = np.arange(H, dtype=np.float32)[:, None, None]
        img += np.array([0.10, 0.30, 0.80]) * np.exp(-np.clip(1700 - ys, 0, None) / 120)[..., :1] * 0.8
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        k = ease((t - 0.1) / 1.0)
        dial(d, 360, 820, 205, 0.5 * ease(t / 0.4), RED, "100" if LANG == "ru" else "60", KMH)
        clock(d, 760, 820, 175, 60 * k, LANE)
        label(d, 760, 1040, f"{int(60 * k)} {MIN}", WHT, 56, 1, w="ExtraBold")
        d.rounded_rectangle([250, 1130, 900, 1250], 22, fill=(10, 12, 18, 230), outline=(255, 255, 255, 80), width=3)
        label(d, 575, 1190, f"{fmt(MAXH * k):>3} {KM}  ↑", LANE, 70, 1, w="ExtraBold")
        return im
    if sc == 3:
        img = sky(0.75, t, 17)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        by, top = 1310, 540; seg = (by - top) / 11.3
        d.rectangle([0, by, W, H], fill=(20, 26, 34, 255))
        # 100 km ruler
        d.rectangle([186, top, 206, by], fill=(255, 255, 255, 60))
        d.line([170, top, 222, top], fill=WHT + (255,), width=6); label(d, 230, top - 34, f"{MAXH} {KM}", WHT, 44, 1, "lm", "ExtraBold")
        n = min(11, int(11 * ease((t - 0.05) / 1.0) + 0.999)) if t > 0.05 else 0
        for i in range(n):
            mountain(d, 560, by - i * seg, 200, seg * 1.0)
        if n: label(d, 820, by - (n - 0.5) * seg, f"×{n}", GOLD, 84, 1, "lm", "ExtraBold")
        return im
    if sc == 4:
        img = sky(1.0, t, 21)
        body = MG.spin(MG.frame_basis((0.2, 0.5, 1)), t * 0.05)
        MG.sphere(img, 540, 2900, 1650, body, MG.view_basis(0.0), (-0.5, 0.7, 0.6), "earth")
        im = to_im(img, 0.5); d = ImageDraw.Draw(im, "RGBA")
        surf, iy = 1252, 640
        ky = surf - (surf - iy) * KARMAN_H / ISS_H
        dashed(d, (540, surf), (540, iy + 40), (255, 255, 255, 200), w=5, off=-t * 60)
        d.line([440, ky, 640, ky], fill=ICE + (255,), width=4); label(d, 660, ky, f"{MAXH} {KM}", ICE, 38, 1, "lm")
        station(d, 540, iy, 110 + 6 * math.sin(t))
        label(d, 540, iy - 100, f"{ISS_L} · ≈{ISS_H} {KM}", WHT, 46, 1, w="ExtraBold")
        k = ease((t - 0.2) / 1.2)
        car_top(im, 540, ky - (ky - iy - 80) * k, 90)
        d = ImageDraw.Draw(im, "RGBA")
        label(d, 800, 1000, f"{4 * k:.1f} {H_}".replace(".", "," if LANG == "ru" else "."), LANE, 72, 1, w="ExtraBold")
        return im
    if sc == 5:
        img = sky(1.0, t, 25)
        ex, ey, mx, my = 270, 1190, 820, 640
        MG.sphere(img, ex, ey, 130, MG.spin(MG.frame_basis((0.3, 0.3, 1)), t * 0.4), MG.view_basis(0.0), (0.8, 0.4, 0.5), "earth")
        MG.sphere(img, mx, my, 70, MG.frame_basis((0, 0, 1)), MG.view_basis(0.0), (-0.8, -0.2, 0.55), "moon")
        im = to_im(img, 0.5); d = ImageDraw.Draw(im, "RGBA")
        pts = [(ex + (mx - ex) * u + 160 * math.sin(math.pi * u), ey + (my - ey) * u - 60 * math.sin(math.pi * u)) for u in np.linspace(0.12, 0.88, 60)]
        for i in range(0, len(pts) - 1, 2): d.line([pts[i], pts[i + 1]], fill=LANE + (200,), width=6)
        k = ease((t - 0.3) / 1.4); j = min(len(pts) - 2, int(k * (len(pts) - 2)))
        p, q = pts[j], pts[j + 1]; ang = math.degrees(math.atan2(-(q[1] - p[1]), q[0] - p[0])) - 90
        car_top(im, p[0], p[1], 70, ang)
        d = ImageDraw.Draw(im, "RGBA")
        label(d, mx, my - 110, MOON_L, ICE, 44); label(d, 560, 980, MOON_DIST, ICE, 44, 1)
        d.rounded_rectangle([330, 1210, 800, 1320], 22, fill=(236, 238, 242, 240))
        d.rounded_rectangle([330, 1210, 800, 1242], 22, fill=RED + (255,))
        d.text((565, 1282), f"{DAY} {int(DAYS * k)}", font=K.fnt(54), fill=(20, 24, 34, 255), anchor="mm")
        return im

# ---------------------------------------------------------------- layout: highway sign + altitude gauge
GY0, GY1, GX = 560, 1400, 70
LMAX = math.log10(MOON_H * 1.1)
def gy(h): return GY1 - (math.log10(max(h, 1)) / LMAX) * (GY1 - GY0)
def gauge(im, h):
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([GX - 14, GY0 - 20, GX + 14, GY1 + 20], 14, fill=(10, 12, 20, 200), outline=(255, 255, 255, 70), width=2)
    for v, s in TICKS:
        y = gy(v); d.line([GX - 10, y, GX + 10, y], fill=(255, 255, 255, 150), width=3)
        d.text((GX + 22, y), s, font=K.fnt(22, "Bold"), fill=(220, 225, 235, 190), anchor="lm")
    y = gy(h); d.rounded_rectangle([GX - 10, y, GX + 10, GY1 + 14], 10, fill=LANE + (230,))
    d.ellipse([GX - 18, y - 18, GX + 18, y + 18], fill=RED + (255,), outline=(255, 255, 255, 255), width=4)
    d.text((GX, GY0 - 44), ALT, font=K.fnt(22, "Bold"), fill=(220, 225, 235, 200), anchor="mm")
    return im

def sign(im, l1, l2, t, instant=False):
    a = 1.0
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, x1, y0, y1 = 90, 990, 110, 400
    d.rounded_rectangle([x0, y0, x1, y1], 30, fill=SIGN + (int(250 * a),))
    d.rounded_rectangle([x0 + 12, y0 + 12, x1 - 12, y1 - 12], 22, outline=(255, 255, 255, int(255 * a)), width=7)
    ax, ay = 190, 255                                               # up arrow
    d.polygon([(ax, ay - 95), (ax + 62, ay - 15), (ax + 24, ay - 15), (ax + 24, ay + 95), (ax - 24, ay + 95), (ax - 24, ay - 15), (ax - 62, ay - 15)],
              fill=(255, 255, 255, int(255 * a)))
    im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im, "RGBA")
    f1 = K.fit(d, l1, 50, 640, "Bold"); f2 = K.fit(d, l2, 104, 690)
    k = 1.0 if instant else ease((t - 0.06) / 0.22)
    d.text((290, 196), l1, font=f1, fill=(255, 255, 255, int(235 * a)), anchor="lm")
    d.text((290, 300 + (1 - k) * 12), l2, font=f2, fill=(255, 255, 255, int(255 * k)), anchor="lm")
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.30)
    im = gauge(im, alt(sc, t, L))
    im = sign(im, *TXT[sc], t, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 560, 800, col=(255, 70, 70), rot=-8)
    return K.chip(im, CHIP[sc], t, y=1372) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "SpaceDrive_EN" if LANG == "en" else "SpaceDrive_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "pulse"), seed=367, lang=LANG))
