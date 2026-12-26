"""Short «Думаешь, звёзды мерцают? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 26 Dec 2026):
- EarthSky (D. Byrd, «Why don't planets twinkle as stars do?»): starlight "is refracted ... by the various temperature and
  density layers in Earth's atmosphere"; "If you could see stars and planets from outer space, both would shine steadily";
  "Planets appear as tiny disks ... the zigs and zags of light from a planetary disk cancel each other out"; near any horizon
  "you're looking through more atmosphere"; planets can twinkle when low in the sky (so: «почти не мерцают»).
- Space.com (C. Stuart, «Why do stars twinkle?»): "The honest answer to why stars twinkle is that they don't." "In space, high
  above the atmosphere, stars don't twinkle at all." Stars near the horizon twinkle more; Sirius is "a classic example" of
  colour changes.
- BBC Sky at Night: «atmospheric scintillation», can make stars "flicker red and blue and other colours".
NEW layout: centred kicker + big line at the top, and a persistent «STAR BRIGHTNESS» oscilloscope strip under it whose trace
is jittery while the star twinkles and flat in space / for planets. Palette: midnight blue, starlight white, cyan, amber,
rose. Scenes: twinkling star over hills, steady star above Earth's limb, warm/cold air layers bending a ray into an eye,
coin under pool waves (cv2.remap ripples + caustics), long air path to the horizon + Sirius flashing colours, star point vs
planet disk in two magnifiers.
usage: python3 star_twinkle.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
CY_, AMB, ROSE, WHT, MID = (110, 220, 255), (255, 190, 90), (255, 110, 150), (244, 246, 252), (8, 12, 30)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_MF = {}
def mono(s):
    if s not in _MF: _MF[s] = ImageFont.truetype(MONO, s)
    return _MF[s]

if LANG == "ru":
    LINES = [["Думаешь, звёзды мерцают?", "Миф!"],
             "В космосе они светят ровно, не мигая.",
             "Мигает не звезда, а наш воздух: тёплые и холодные слои гнут её луч.",
             "Как монетка на дне бассейна, когда по воде бегут волны.",
             "У горизонта воздуха больше: звёзды мерцают сильнее, а Сириус вспыхивает разными цветами.",
             "А планеты почти не мерцают: это крошечные диски, а не точки. Звезда не мигает? Скорее всего, это планета.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("ДУМАЕШЬ, ЗВЁЗДЫ", "МЕРЦАЮТ?"), ("В КОСМОСЕ", "СВЕТЯТ РОВНО"), ("МИГАЕТ", "НАШ ВОЗДУХ"),
           ("КАК МОНЕТКА", "ПОД ВОЛНАМИ"), ("У ГОРИЗОНТА", "МЕРЦАЮТ СИЛЬНЕЕ"), ("ПЛАНЕТЫ", "ПОЧТИ НЕ МЕРЦАЮТ")]
    TR = "ЯРКОСТЬ ЗВЕЗДЫ"; TRP = "ПЛАНЕТА"
    CHIP = ["", "за атмосферой мерцания нет", "тёплый и холодный воздух преломляют свет", "волны «гнут» картинку дна",
            "у горизонта луч идёт сквозь толщу воздуха", "а вы видели, как звезда меняет цвет? ↓"]
    STAMP_W = "МИФ"; WARMW, COLDW = "тёплый", "холодный"; LITTLE, MUCH = "мало воздуха", "много воздуха"
    SIR = "Сириус"; PLQ = "не мигает → планета"; PT, DK = "звезда = точка", "планета = диск"
else:
    LINES = [["Think stars twinkle?", "Myth!"],
             "In space, they shine perfectly steady.",
             "It's our air that twinkles: warm and cold layers bend the starlight.",
             "Like a coin at the bottom of a pool when waves run across it.",
             "Near the horizon there's more air, so stars twinkle harder, and bright Sirius even flashes colors.",
             "Planets barely twinkle: they're tiny disks, not points. A bright star that doesn't twinkle? It's probably a planet.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("THINK STARS", "TWINKLE?"), ("IN SPACE", "THEY'RE STEADY"), ("IT'S OUR AIR", "THAT TWINKLES"),
           ("LIKE A COIN", "UNDER WAVES"), ("NEAR THE HORIZON", "MORE TWINKLE"), ("PLANETS", "BARELY TWINKLE")]
    TR = "STAR BRIGHTNESS"; TRP = "PLANET"
    CHIP = ["", "above the air, no twinkling", "warm and cold air bend the light", "waves bend the view of the bottom",
            "low stars shine through much more air", "ever seen a star change color? ↓"]
    STAMP_W = "MYTH"; WARMW, COLDW = "warm", "cold"; LITTLE, MUCH = "little air", "lots of air"
    SIR = "Sirius"; PLQ = "no twinkle → planet"; PT, DK = "star = point", "planet = disk"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT
CX = 540
AMP = [1.0, 0.0, 0.9, 0.6, 1.3, 0.9]          # twinkle strength of the hero trace per scene

def bright(t, k, s=0.0):
    v = 0.42 * math.sin(17.3 * t + s) + 0.3 * math.sin(31.7 * t + 2.1 * s + 1) + 0.22 * math.sin(53.1 * t + 3.3 * s + 2) + 0.12 * math.sin(89.0 * t + s)
    return max(0.12, 1 + k * v)
def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=tuple(col) + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))
def grad(top, bot):
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    return np.repeat((np.array(top, np.float32) * (1 - yy) + np.array(bot, np.float32) * yy), W, axis=1)
def to_im(img, bloom=0.4, grain=2.0): return Image.fromarray(MG.post(img, bloom=bloom, grain=grain)).convert("RGBA")

# ---- star sprite (additive, float image)
def _g(s, n):
    a = np.arange(-n, n + 1, dtype=np.float32); g = np.exp(-(a[:, None] ** 2 + a[None, :] ** 2) / (2 * s * s)); return g
SPR_N = 120
_core, _halo = _g(3.0, SPR_N), _g(22.0, SPR_N)
_a = np.arange(-SPR_N, SPR_N + 1, dtype=np.float32)
_spk = (np.exp(-_a[:, None] ** 2 / 4.0) * np.exp(-np.abs(_a[None, :]) / 38.0) + np.exp(-_a[None, :] ** 2 / 4.0) * np.exp(-np.abs(_a[:, None]) / 38.0))
def add_star(img, x, y, amp, col=(1.0, 0.97, 0.92), size=1.0, spikes=1.0):
    x, y = int(round(x)), int(round(y)); n = SPR_N
    y0, y1, x0, x1 = max(0, y - n), min(H, y + n + 1), max(0, x - n), min(W, x + n + 1)
    if y0 >= y1 or x0 >= x1: return
    sl = (slice(y0 - (y - n), y1 - (y - n)), slice(x0 - (x - n), x1 - (x - n)))
    g = (_core[sl] * 2.4 + _halo[sl] * 0.35 * size + _spk[sl] * 0.45 * spikes * size) * amp
    img[y0:y1, x0:x1] += g[..., None] * np.array(col, np.float32)
def tw_col(t, k, s=0.0):
    """colour flicker (scintillation) — strong only when k is large."""
    p = (math.sin(11.3 * t + s) + math.sin(23.9 * t + 2 * s)) * 0.5
    if p > 0.45: c = (1.0, 0.55, 0.45)
    elif p < -0.45: c = (0.5, 0.7, 1.0)
    else: c = (1.0, 0.97, 0.94)
    return tuple(1 + (ci - 1) * k for ci in c)

_ST = {}
def stars_static(seed, n=900):
    if seed not in _ST: _ST[seed] = MG.stars(W, H, seed=seed, t=0.0, n=n) * 0.5
    return _ST[seed]
_HILL = None
def hills():
    global _HILL
    if _HILL is None:
        m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
        xs = np.arange(0, W + 20, 20); y = 1290 + 40 * np.sin(xs / 170.0) + 25 * np.sin(xs / 61.0 + 1)
        d.polygon([(0, H)] + list(zip(xs.tolist(), y.tolist())) + [(W, H)], fill=255)
        xs2 = np.arange(0, W + 20, 20); y2 = 1360 + 30 * np.sin(xs2 / 120.0 + 2) + 18 * np.sin(xs2 / 47.0)
        d.polygon([(0, H)] + list(zip(xs2.tolist(), y2.tolist())) + [(W, H)], fill=180)
        _HILL = (np.array(m, np.float32) / 255.0)[..., None]
    return _HILL
def night(t, seed, twk=1.0):
    img = grad((0.006, 0.01, 0.035), (0.05, 0.07, 0.16)) + MG.stars(W, H, seed=seed, t=t * 2.5 * twk, n=900) * 0.55
    return img

# ---- pool floor (precomputed) for scene 3
_POOL = None
def pool_floor():
    global _POOL
    if _POOL is None:
        im = Image.new("RGB", (W, 980), (30, 140, 190)); d = ImageDraw.Draw(im)
        for x in range(-60, W + 60, 120): d.line([x, 0, x, 980], fill=(200, 240, 250), width=5)
        for y in range(0, 980, 120): d.line([0, y, W, y], fill=(200, 240, 250), width=5)
        d.rectangle([0, 430, W, 470], fill=(20, 60, 120))                       # lane stripe
        cx, cy, r = CX, 450, 120                                                   # generic coin
        d.ellipse([cx - r + 8, cy - r + 12, cx + r + 8, cy + r + 12], fill=(20, 80, 110))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(230, 180, 60), outline=(160, 110, 30), width=8)
        d.ellipse([cx - r + 26, cy - r + 26, cx + r - 26, cy + r - 26], outline=(250, 215, 120), width=6)
        d.text((cx, cy), "1", font=K.fnt(130), fill=(170, 120, 30), anchor="mm")
        d.ellipse([cx - 70, cy - 95, cx - 20, cy - 60], fill=(255, 240, 190))
        _POOL = np.array(im, np.float32) / 255.0
        yy, xx = np.mgrid[0:980, 0:W].astype(np.float32); _POOL = (_POOL, xx, yy)
    return _POOL

# ---------------------------------------------------------------- scenes
def art(sc, t, L):
    k = AMP[sc]
    if sc == 0:
        img = night(t, 11) * (1 - hills()) + hills() * np.array([0.004, 0.006, 0.012], np.float32)
        b = bright(t, 1.0); jx, jy = 3 * math.sin(t * 37), 3 * math.cos(t * 29)
        add_star(img, CX + jx, 850 + jy, 1.25 * b, tw_col(t, 0.5), size=0.6 + 0.6 * b, spikes=b)
        for (x, y, s) in ((230, 640, 1.3), (830, 600, 2.7), (330, 1080, 4.1), (790, 1040, 5.2)):
            bb = bright(t, 0.9, s); add_star(img, x, y, 0.45 * bb, size=0.35 * bb, spikes=0.3 * bb)
        return to_im(img, 0.5)
    if sc == 1:
        img = grad((0.0, 0.0, 0.004), (0.004, 0.006, 0.02)) + np.roll(stars_static(17), int(-t * 8), axis=1)
        MG.sphere(img, CX, 2480, 1300, MG.spin(MG.frame_basis((0.0, 0.0, 1.0), (1.0, 0.0, 0.0)), 2.0 + t * 0.03), MG.view_basis(0.3), (-0.5, 0.6, 0.5), "earth")
        im = to_im(img, 0.4)
        gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
        gd.ellipse([CX - 1312, 2480 - 1312, CX + 1312, 2480 + 1312], outline=(90, 170, 255, 170), width=14)
        im = Image.alpha_composite(im, gl.filter(ImageFilter.GaussianBlur(10)))
        lay = np.zeros((H, W, 3), np.float32); add_star(lay, CX, 800, 1.3, size=1.0, spikes=1.0)
        lay = np.clip(lay, 0, 1.6); arr = np.array(im.convert("RGB"), np.float32) / 255.0
        arr = 1 - (1 - np.clip(arr, 0, 1)) * (1 - np.clip(lay, 0, 1))
        im = Image.fromarray((arr * 255).astype(np.uint8)).convert("RGBA")
        return im
    if sc == 2:
        img = grad((0.01, 0.015, 0.05), (0.03, 0.05, 0.12)) + stars_static(23) * 0.6
        add_star(img, CX, 560, 1.1 * bright(t, 0.8), size=0.8)
        im = to_im(img, 0.35); d = ImageDraw.Draw(im, "RGBA")
        y0, nl, hl = 690, 6, 95
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        bounds = []
        for i in range(nl + 1):
            xs = np.arange(0, W + 30, 30)
            ys = y0 + i * hl + 14 * np.sin(xs / 140.0 + t * (1.3 + 0.3 * i) + i) + 6 * np.sin(xs / 47.0 - t * 2.1 + i)
            bounds.append(ys)
        for i in range(nl):
            col = AMB if i % 2 == 0 else CY_
            poly = list(zip(np.arange(0, W + 30, 30).tolist(), bounds[i].tolist())) + list(zip(np.arange(0, W + 30, 30)[::-1].tolist(), bounds[i + 1][::-1].tolist()))
            ld.polygon(poly, fill=col + (64,))
        im = Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(6))); d = ImageDraw.Draw(im, "RGBA")
        for i in range(nl):
            label(d, 70, y0 + i * hl + hl / 2, WARMW if i % 2 == 0 else COLDW, AMB if i % 2 == 0 else CY_, 30, 0.85 * ease((t - 0.2 - 0.08 * i) / 0.3), anchor="lm")
        # zigzag ray
        kr = ease((t - 0.1) / 0.6)
        pts = [(CX, 590)]; x = CX
        for i in range(nl + 1):
            yb = y0 + i * hl
            if i: x += (1 if i % 2 else -1) * (26 + 18 * math.sin(t * 7.0 + i * 1.7))
            pts.append((x, yb))
        pts.append((x + 10 * math.sin(t * 9), 1300))
        n = max(2, int(len(pts) * kr + 0.999)); pp = pts[:n]
        ray = Image.new("RGBA", im.size, (0, 0, 0, 0)); rd = ImageDraw.Draw(ray)
        rd.line(pp, fill=(255, 250, 220, 255), width=10, joint="curve")
        im = Image.alpha_composite(im, ray.filter(ImageFilter.GaussianBlur(9))); im = Image.alpha_composite(im, ray)
        d = ImageDraw.Draw(im, "RGBA")
        ex, ey = CX, 1318                                                          # eye
        d.ellipse([ex - 70, ey - 34, ex + 70, ey + 34], fill=(240, 244, 250, 255), outline=(20, 24, 40, 255), width=5)
        d.ellipse([ex - 26, ey - 26, ex + 26, ey + 26], fill=(60, 120, 200, 255)); d.ellipse([ex - 11, ey - 11, ex + 11, ey + 11], fill=(10, 10, 20, 255))
        if kr >= 1:
            fl = bright(t, 1.0)
            g = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([pp[-1][0] - 40 * fl, 1300 - 40 * fl, pp[-1][0] + 40 * fl, 1300 + 40 * fl], fill=(255, 250, 220, 120))
            im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(14)))
        return im
    if sc == 3:
        floor, xx, yy = pool_floor()
        wv = ease((t - 0.6) / 0.7)
        h1 = np.sin(xx / 55.0 + yy / 90.0 - t * 4.2) + 0.7 * np.sin(xx / 33.0 - yy / 61.0 - t * 5.3 + 1) + 0.5 * np.sin(yy / 40.0 + t * 3.1)
        dx = (14 * np.cos(xx / 55.0 + yy / 90.0 - t * 4.2) + 9 * np.cos(xx / 33.0 - yy / 61.0 - t * 5.3 + 1)) * wv
        dy = (11 * np.sin(yy / 40.0 + t * 3.1 + 0.5) + 8 * np.cos(xx / 70.0 - t * 3.7)) * wv
        warp = cv2.remap(floor, xx + dx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        caus = np.clip(h1 / 2.2, 0, 1) ** 3 * 0.35 * wv
        warp = warp * (0.85 + caus[..., None]) + caus[..., None] * 0.25
        img = grad((0.02, 0.05, 0.09), (0.02, 0.08, 0.12)); img[460:1440] = warp * 0.95
        im = to_im(img, 0.2, 1.5)
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.rectangle([0, 460, W, 1440], outline=(255, 255, 255, 60), width=6)
        return Image.alpha_composite(im, lay)
    if sc == 4:
        img = grad((0.006, 0.01, 0.04), (0.06, 0.09, 0.2)) + stars_static(31) * 0.7
        R, gy = 2600, 1290; ecx, ecy = CX, gy + R
        yy, xx = np.ogrid[0:H, 0:W]
        rr = np.sqrt((xx - ecx) ** 2 + (yy - ecy) ** 2)
        shell = ((rr > R) & (rr < R + 300)).astype(np.float32)[..., None] if sc == 4 else 0
        img = img + shell * np.array([0.05, 0.1, 0.2], np.float32)
        img = np.where((rr <= R)[..., None], np.array([0.006, 0.01, 0.016], np.float32), img)
        b1 = bright(t, 0.35, 1.0); add_star(img, CX - 120, 640, 0.9 * b1, size=0.6)
        b2 = bright(t, 1.4, 2.0); kS = ease((t - 1.0) / 0.4)
        add_star(img, 860, 1150, 1.2 * b2 * (0.5 + 0.5 * kS), tw_col(t, kS), size=0.4 + 0.7 * b2, spikes=b2)
        kZ = ease((t - L * 0.52) / 0.35); ZX, ZY, ZR = 560, 820, 230
        if kZ > 0:
            yy2, xx2 = np.ogrid[0:H, 0:W]; m = ((xx2 - ZX) ** 2 + (yy2 - ZY) ** 2 <= (ZR * kZ) ** 2)[..., None]
            zl = np.zeros_like(img) + np.array([0.01, 0.015, 0.04], np.float32)
            add_star(zl, ZX + 6 * math.sin(t * 31), ZY + 6 * math.cos(t * 27), 2.2 * b2, tw_col(t, 1.0, 0.3), size=1.4 + 0.9 * b2, spikes=1.6 * b2)
            img = np.where(m, zl, img)
        im = to_im(img, 0.5); d = ImageDraw.Draw(im, "RGBA")
        if kZ > 0:
            d.ellipse([ZX - ZR * kZ, ZY - ZR * kZ, ZX + ZR * kZ, ZY + ZR * kZ], outline=ROSE + (240,), width=8)
            d.line([ZX + ZR * 0.6, ZY + ZR * 0.8, 845, 1120], fill=ROSE + (int(160 * kZ),), width=4)
            label(d, ZX, ZY - ZR - 44, SIR, WHT, 46, kZ, w="ExtraBold")
        ox, oy = CX - 300, gy - 4
        d.ellipse([ox - 16, oy - 60, ox + 16, oy - 28], fill=(230, 234, 240, 255)); d.rounded_rectangle([ox - 18, oy - 28, ox + 18, oy + 4], 8, fill=(230, 234, 240, 255))
        ka, kb = ease((t - 0.1) / 0.5), ease((t - 0.5) / 0.5)
        # short path (up) vs long path (to the low star) inside the air shell
        top = (ox + (CX - 120 - ox) * 0.42, oy - 300 * 1.05)
        if ka > 0:
            d.line([ox, oy - 60, ox + (top[0] - ox) * ka, oy - 60 + (top[1] - oy + 60) * ka], fill=CY_ + (255,), width=10)
            label(d, ox - 10, oy - 400, LITTLE, CY_, 34, ka, anchor="lm")
        if kb > 0:
            ex, ey = 860, 1150
            d.line([ox, oy - 40, ox + (ex - ox) * kb, oy - 40 + (ey - oy + 40) * kb], fill=AMB + (255,), width=10)
            label(d, ox + 120, oy - 140, MUCH, AMB, 34, kb, anchor="lm")
        if kS > 0 and kZ <= 0: label(d, 770, 1060, SIR, WHT, 40, kS, anchor="rm")
        return im
    if sc == 5 and t > L * 0.5:
        tt = t - L * 0.5; kq = ease(tt / 0.3)
        img = night(t, 41) * (1 - hills()) + hills() * np.array([0.004, 0.006, 0.012], np.float32)
        for (x, y, s_) in ((230, 700, 1.1), (840, 640, 2.3), (330, 1060, 3.7), (800, 1000, 4.4), (450, 560, 5.9)):
            bb = bright(t, 1.0, s_); add_star(img, x, y, 0.75 * bb, size=0.45 * bb, spikes=0.5 * bb)
        add_star(img, 600, 840, 1.25, (1.0, 0.85, 0.6), size=0.9, spikes=0.0)
        im = to_im(img, 0.5); d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([600 - 70, 840 - 70, 600 + 70, 840 + 70], outline=AMB + (int(220 * kq),), width=6)
        label(d, 600, 950, PLQ, AMB, 46, kq, w="ExtraBold")
        return im
    if sc == 5:
        img = grad((0.008, 0.012, 0.04), (0.04, 0.05, 0.12)) + stars_static(37) * 0.4
        cxs = (290, 790); cy, r = 840, 200
        # star: one point that jumps around
        b = bright(t, 1.0, 0.7)
        add_star(img, cxs[0] + 22 * math.sin(t * 13.1), cy + 18 * math.cos(t * 11.7), 1.1 * b, size=0.35 * b, spikes=0.3 * b)
        im = to_im(img, 0.45); d = ImageDraw.Draw(im, "RGBA")
        # planet: a disk made of many jittering points -> the disk as a whole stays steady
        pl = Image.new("RGBA", im.size, (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
        pr = 90; pd.ellipse([cxs[1] - pr, cy - pr, cxs[1] + pr, cy + pr], fill=(240, 200, 140, 255))
        for j in range(4): pd.ellipse([cxs[1] - pr, cy - 50 + j * 28, cxs[1] + pr, cy - 34 + j * 28], fill=(210, 160, 100, 120))
        m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse([cxs[1] - pr, cy - pr, cxs[1] + pr, cy + pr], fill=255)
        pl.putalpha(Image.composite(pl.getchannel("A"), Image.new("L", im.size, 0), m))
        g = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([cxs[1] - pr - 30, cy - pr - 30, cxs[1] + pr + 30, cy + pr + 30], fill=(255, 220, 170, 70))
        im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(20))); im = Image.alpha_composite(im, pl); d = ImageDraw.Draw(im, "RGBA")
        rng = np.random.default_rng(3)
        for i in range(60):                                                         # tiny jitters on the disk cancel out
            a0, rr_ = rng.uniform(0, 6.28), rng.uniform(0, 1) ** 0.5 * pr * 0.95
            x = cxs[1] + rr_ * math.cos(a0) + 5 * math.sin(t * 23 + i); y = cy + rr_ * math.sin(a0) + 5 * math.cos(t * 19 + i * 1.3)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 250, 235, 150))
        for x, col in zip(cxs, (CY_, AMB)):
            d.ellipse([x - r, cy - r, x + r, cy + r], outline=col + (230,), width=8)
            d.line([x + r * 0.7, cy + r * 0.7, x + r * 1.05, cy + r * 1.05], fill=col + (230,), width=16)
        label(d, cxs[0], cy + 290, PT, CY_, 40, ease((t - 0.2) / 0.3))
        label(d, cxs[1] - 40, cy + 290, DK, AMB, 40, ease((t - 0.5) / 0.3))
        # mini traces under the magnifiers
        for x, kk, col, s in ((cxs[0], 1.0, CY_, 0.7), (cxs[1] - 40, 0.04, AMB, 0.0)):
            ys = [1240 - 55 * (bright(t - j / 60.0, kk, s) - 1) for j in range(0, 120, 3)]
            d.line([(x - 160 + j * 8, yv) for j, yv in enumerate(ys)], fill=col + (255,), width=5)
        return im

# ---------------------------------------------------------------- layout: headline + brightness oscilloscope
def header(im, l1, l2, t, sc, instant=False):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for i in range(30): sd.rectangle([0, i * 18, W, i * 18 + 18], fill=(4, 6, 16, int(200 * (1 - i / 30) ** 1.3)))
    im = Image.alpha_composite(im, sh); d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    f1 = K.fit(d, l1, 52, 820, "Bold"); f2 = K.fit(d, l2, 118, 900)
    w1 = d.textlength(l1, font=f1)
    d.text((CX + 26, 150), l1, font=f1, fill=CY_ + (int(255 * a1),), anchor="mm")
    sx, sy, sr = CX + 26 - w1 / 2 - 44, 150, 22 * (0.8 + 0.3 * bright(t, AMP[sc]))     # 4-point star icon (twinkles with the scene)
    d.polygon([(sx, sy - sr), (sx + sr * 0.25, sy - sr * 0.25), (sx + sr, sy), (sx + sr * 0.25, sy + sr * 0.25), (sx, sy + sr),
               (sx - sr * 0.25, sy + sr * 0.25), (sx - sr, sy), (sx - sr * 0.25, sy - sr * 0.25)], fill=WHT + (int(255 * a1),))
    d.text((CX, 262 + (1 - a2) * 14), l2, font=f2, fill=WHT + (int(255 * a2),), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, int(180 * a2)))
    # oscilloscope strip
    x0, x1, y0, y1 = 90, 990, 360, 470
    d.rounded_rectangle([x0, y0, x1, y1], 18, fill=(4, 8, 20, 190), outline=(110, 220, 255, 110), width=3)
    for gx in range(x0 + 60, x1, 60): d.line([gx, y0 + 6, gx, y1 - 6], fill=(110, 220, 255, 28), width=2)
    d.line([x0 + 10, (y0 + y1) / 2 + 12, x1 - 10, (y0 + y1) / 2 + 12], fill=(110, 220, 255, 50), width=2)
    d.text((x0 + 20, y0 + 20), (TRP if sc == 5 else TR), font=mono(24), fill=(AMB if sc == 5 else CY_) + (230,), anchor="lm")
    kk = 0.04 if sc == 5 else AMP[sc]
    n = 150; pts = []
    for j in range(n):
        tt = t - (n - j) / 75.0
        v = bright(tt, kk, 0.7) - 1
        pts.append((x0 + 14 + j * (x1 - x0 - 28) / (n - 1), (y0 + y1) / 2 + 12 - 34 * max(-1.0, min(1.0, v))))
    col = AMB if sc == 5 else (ROSE if sc == 4 else CY_)
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).line(pts, fill=col + (200,), width=8)
    im = Image.alpha_composite(im, gl.filter(ImageFilter.GaussianBlur(5))); d = ImageDraw.Draw(im, "RGBA")
    d.line(pts, fill=col + (255,), width=4)
    d.ellipse([pts[-1][0] - 8, pts[-1][1] - 8, pts[-1][0] + 8, pts[-1][1] + 8], fill=WHT + (255,))
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.28)
    im = header(im, *TXT[sc], t, sc, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, CX, 1140, col=(255, 70, 110), rot=-9)
    return K.chip(im, CHIP[sc], t, y=1385) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in [int(s) for s in os.environ.get("SCENES", "0,1,2,3,4,5").split(",")]:
        for kk in [float(x) for x in os.environ.get("KS", "0,0.5,0.97").split(",")]:
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "StarTwinkle_EN" if LANG == "en" else "StarTwinkle_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "future"), seed=419, lang=LANG))
