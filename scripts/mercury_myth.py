"""Short «Самая горячая планета — Меркурий? Миф» / «Is Mercury the hottest planet? Myth».
Facts (NASA «Temperatures Across Our Solar System»; BBC Sky at Night «Venus is the hottest planet…»):
  Mercury: ~57-58 mln km from the Sun, days up to 430 °C (800 °F), nights down to -180 °C (-290 °F), no real atmosphere.
  Venus: ~108 mln km, mean surface 464 °C (867 °F), little day/night difference, thick CO2 greenhouse,
  above the melting point of lead (327 °C).
New in this video: procedural 3D Mercury (crater bump) + Venus (cloud deck, thick limb), Venus surface via mars3d
terrain with an orange fog grade + heat shimmer, LEFT thermometer, top-LEFT "badge" headlines (white plate + hot/cold
colour plate), hot orange/cold cyan palette, music2 'pulse' style.
usage: python3 mercury_myth.py <outdir>      (PREVIEW=1 -> stills only)
"""
import sys, os, subprocess, math, glob, time, numpy as np, soundfile as sf, scipy.signal as ss, cv2
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30
HOT, COLD, GOLD = (255, 92, 36), (90, 205, 255), (255, 200, 80)

# ------------------------------------------------------------------ script
VOICE = {
 "ru": [["Самая горячая планета — Меркурий?", "Нет. Это миф."],
        "Меркурий ближе всех к Солнцу. Днём — плюс четыреста тридцать.",
        "Но воздуха нет. И ночью — минус сто восемьдесят.",
        "Венера почти вдвое дальше от Солнца.",
        "Но там — плюс четыреста шестьдесят четыре. Днём и ночью.",
        "Там расплавился бы даже свинец.",
        "Жар держит толстое одеяло из углекислого газа.",
        "А какая планета самая холодная? Пиши!",
        "Подпишись — завтра новый факт.",
        "Итак, вопрос:"],
 "en": [["Is Mercury the hottest planet?", "Nope. That's a myth."],
        "Mercury is closest to the Sun. Days hit four hundred thirty degrees.",
        "But with no air, nights drop to minus one hundred eighty.",
        "Venus is almost twice as far from the Sun.",
        "Yet it's four hundred sixty-four degrees there. Day and night.",
        "That's hot enough to melt lead.",
        "A thick blanket of carbon dioxide traps the heat.",
        "So which planet is the coldest? Comment below!",
        "Follow for a new fact every day.",
        "Quick question:"],
}
# headline: (white line, coloured line, colour)
TXT = {
 "ru": [("САМАЯ ГОРЯЧАЯ ПЛАНЕТА —", "МЕРКУРИЙ?", HOT), ("МЕРКУРИЙ ДНЁМ", "+430 °C", HOT), ("НОЧЬЮ", "−180 °C", COLD),
        ("ВЕНЕРА —", "ВДВОЕ ДАЛЬШЕ", GOLD), ("НА ВЕНЕРЕ", "+464 °C", HOT), ("ДОКАЗАТЕЛЬСТВО:", "ПЛАВИТ СВИНЕЦ", HOT),
        ("ПРИЧИНА:", "ОДЕЯЛО ИЗ CO2", GOLD), ("А САМАЯ", "ХОЛОДНАЯ?", COLD)],
 "en": [("HOTTEST PLANET:", "MERCURY?", HOT), ("MERCURY BY DAY", "+430 °C", HOT), ("AT NIGHT", "−180 °C", COLD),
        ("VENUS IS", "TWICE AS FAR", GOLD), ("ON VENUS", "+464 °C", HOT), ("PROOF:", "IT MELTS LEAD", HOT),
        ("THE REASON:", "A CO2 BLANKET", GOLD), ("AND THE", "COLDEST ONE?", COLD)],
}
CHIP = {
 "ru": ["", "≈ 58 млн км от Солнца", "Атмосферы нет — тепло уходит", "58 млн км → 108 млн км", "Днём и ночью почти одинаково",
        "Источник: NASA", "Парниковый эффект", "Пиши в комментариях ↓"],
 "en": ["", "≈ 36 million miles from the Sun", "No atmosphere to hold the heat", "36 → 67 million miles", "About the same day and night",
        "Source: NASA", "A runaway greenhouse", "Tell me in the comments ↓"],
}
MYTH = {"ru": "МИФ", "en": "MYTH"}
NS = 8  # content scenes; then outro (8) and bridge (9)

# ------------------------------------------------------------------ voice
SR = 44100
def voices(lang):
    import sherpa_onnx as so
    if lang == "ru":
        d = f"{MODELS}/vits-piper-ru_RU-ruslan-medium/"
        m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=d + "ru_RU-ruslan-medium.onnx", tokens=d + "tokens.txt",
            data_dir=d + "espeak-ng-data", noise_scale=0.8, noise_scale_w=1.0), num_threads=2); sid, sp = 0, 1.12
    else:
        d = f"{MODELS}/kokoro-en-v0_19/"
        m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=d + "model.onnx", voices=d + "voices.bin",
            tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=2); sid, sp = 6, 1.07
    tts = so.OfflineTts(so.OfflineTtsConfig(model=m))
    def gen(line):
        a = tts.generate(line, sid=sid, speed=sp)
        s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]; return s[max(0, nz[0] - 500): nz[-1] + 600]
    out, split = [], 0.0
    for line in VOICE[lang]:
        if isinstance(line, list):           # hook: question + "No, myth" with a short beat between
            a, b = gen(line[0]), gen(line[1]); gap = np.zeros(int(0.12 * SR), np.float32)
            split = len(a) / SR + 0.12; out.append(np.concatenate([a, gap, b]))
        else: out.append(gen(line))
    return out, split
CACHE = f"{outdir}/voice.npz"
if os.path.exists(CACHE):
    z = np.load(CACHE, allow_pickle=True); CLIPS, SPLIT = z["clips"].item(), z["split"].item()
else:
    CLIPS, SPLIT = {}, {}
    for l in ("ru", "en"): CLIPS[l], SPLIT[l] = voices(l)
    np.savez(CACHE, clips=np.array(CLIPS, dtype=object), split=np.array(SPLIT, dtype=object))
LEAD = 0.08
def durs(lang):
    ds = []
    for i, s in enumerate(CLIPS[lang]):
        tail = 0.04 if i == NS + 1 else 0.2
        d = LEAD + len(s) / SR + tail
        if i < NS: d = max(2.0, d)
        if i == NS: d = max(2.4, d)
        ds.append(d)
    return ds
D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(NS)]
MYTH_T = {l: LEAD + SPLIT[l] for l in ("ru", "en")}

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# ------------------------------------------------------------------ textures
import moon_globe as MG
TW, TH = MG.TW, MG.TH
_f1, _f2 = MG.fbm(41, oct=8, g_=0.58), MG.fbm(42, oct=6, g_=0.6, start=1)
MERC_ALB = (0.50 + 0.30 * (_f1 - 0.5) + 0.15 * (_f2 - 0.5)).astype(np.float32)
MERC_BUMP = (MG.MBUMP * 1.0 + 0.25 * _f1).astype(np.float32)
_v1, _v2 = MG.fbm(51, oct=7, g_=0.6), MG.fbm(52, oct=5, g_=0.55)
_band = 0.5 + 0.5 * np.sin(MG.LAT * 7 + (_v1 - 0.5) * 5 + 1.3 * np.abs(MG.LAT) * np.cos(MG.LON)) * np.ones_like(_v1)
_vv = np.clip(0.55 * _band + 0.45 * _v2, 0, 1)
_vv = cv2.GaussianBlur(cv2.resize(_vv, (TW // 2, TH)), (0, 0), 3); _vv = cv2.resize(_vv, (TW, TH))  # stretched along latitude
_vv = np.clip((_vv - _vv.mean()) * 2.2 + 0.5, 0, 1)
VENUS_TEX = (np.array([0.98, 0.84, 0.52]) * (1 - _vv[..., None]) + np.array([0.70, 0.40, 0.16]) * _vv[..., None]).astype(np.float32)
_u1 = MG.fbm(61, oct=4, g_=0.5)
ICE_TEX = (np.array([0.62, 0.86, 0.92]) * (0.92 + 0.12 * (0.5 + 0.5 * np.sin(MG.LAT * 9 + _u1 * 2)))[..., None]).astype(np.float32)

ST = MG.stars(W, H, seed=19, n=1300)
def stars(t=0.0, drift=(0, 0)): return ST if t == 0 else np.roll(ST, (int(drift[1] * t), int(drift[0] * t)), (0, 1))

def planet(img, cx, cy, R, rot, light, tex, bump=None, alb=None, atm=None, atm_w=0.0, tilt=0.0, amb=0.01, night_glow=None):
    """composite a textured sphere into float img (in place). light = (x right, y up, z toward camera)."""
    pad = int(R * (atm_w + 0.05)) + 4
    x0, x1 = max(0, int(cx - R - pad)), min(W, int(cx + R + pad) + 1)
    y0, y1 = max(0, int(cy - R - pad)), min(H, int(cy + R + pad) + 1)
    if x1 <= x0 or y1 <= y0: return
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    nx = (xs - cx) / R; ny = -(ys - cy) / R; r2 = nx * nx + ny * ny; nz = np.sqrt(np.clip(1 - r2, 0, 1))
    ct, st_ = math.cos(tilt), math.sin(tilt); bx = nx * ct - ny * st_; by = nx * st_ + ny * ct
    lat = np.arcsin(np.clip(by, -1, 1)); lon = np.arctan2(bx, nz) + rot
    u = (((lon / (2 * math.pi) + 0.5) % 1.0) * TW).astype(np.float32); v = np.clip((0.5 - lat / math.pi) * TH, 0, TH - 1).astype(np.float32)
    col = cv2.remap(tex, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) if tex.ndim == 3 else None
    if alb is not None:
        a = cv2.remap(alb, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); col = a[..., None] * np.array(tex, np.float32) if tex.ndim == 1 else col * a[..., None]
    lx, ly, lz = light; ln = math.sqrt(lx * lx + ly * ly + lz * lz); lx, ly, lz = lx / ln, ly / ln, lz / ln
    ndl = nx * lx + ny * ly + nz * lz
    if bump is not None:
        b = cv2.remap(bump, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        gx = cv2.Sobel(b, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(b, cv2.CV_32F, 0, 1, ksize=3)
        k = 0.45 * TW / (2 * math.pi * R)
        ndl = ndl - (gx * lx - gy * ly) * k * 1.6
    sh = np.clip(ndl, 0, None)
    rgb = col * (sh ** 0.9 * 1.45 + amb)[..., None]
    if night_glow is not None: rgb += np.array(night_glow, np.float32) * np.clip(-ndl * 1.2 + 0.2, 0, 1)[..., None] * (r2 < 1)[..., None]
    rr = np.sqrt(r2); inside = (r2 < 1).astype(np.float32)
    if atm is not None:
        lit = np.clip((nx * lx + ny * ly) / np.maximum(rr, 1e-3) * 0.7 + lz * 0.5 + 0.45, 0, 1)
        rim = (1 - nz) ** 2.2 * inside
        halo = np.exp(-np.clip(rr - 1, 0, None) / max(atm_w, 1e-3) * 2.5) * (rr >= 1)
        rgb = rgb * inside[..., None] + np.array(atm, np.float32) * ((rim * 0.9 + halo * 0.9) * lit)[..., None]
        alpha = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)
        sub = img[y0:y1, x0:x1]; sub[:] = sub * (1 - alpha[..., None]) + rgb * alpha[..., None] + (rgb * (1 - alpha[..., None])) * (rr >= 1)[..., None]
        return
    alpha = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)
    sub = img[y0:y1, x0:x1]; sub[:] = sub * (1 - alpha[..., None]) + rgb * alpha[..., None]

def sunglow(img, x, y, r, k=1.0): img += MG.sun_glow(W, H, x, y, r) * k

def mercury(img, cx, cy, R, rot, light): planet(img, cx, cy, R, rot, light, np.array([0.70, 0.64, 0.58]), bump=MERC_BUMP, alb=MERC_ALB)
def venus(img, cx, cy, R, rot, light): planet(img, cx, cy, R, rot, light, VENUS_TEX, atm=(1.0, 0.78, 0.45), atm_w=0.10, tilt=0.05, amb=0.03)

# Venus surface (mars3d terrain + orange grade + fog + shimmer), rendered at half size
_M = None
def venus_surface(t, cam_y=0.0):
    global _M
    if _M is None:
        import mars3d; _M = mars3d
    img, dep, ci = _M.render((790 + 9 * t, 900 + 14 * t, 26.0 + cam_y, 0.35 + 0.02 * t, -6.0), 62, 30, 0.0, w=540, h=960)
    lum = img.mean(-1, keepdims=True)
    g = (lum ** 1.7) * np.array([1.35, 0.50, 0.17], np.float32) * 1.5
    fog = 1 - np.exp(-np.clip(dep, 0, 3000) / 700.0)
    sky = (dep <= 0) | (dep > 2900)
    fog = np.where(sky, 1.0, fog)[..., None]
    ys = np.linspace(0, 1, 960)[:, None, None]
    fogc = np.array([1.05, 0.40, 0.12], np.float32) * (0.55 + 0.6 * (1 - ys))
    g = g * (1 - fog) + fogc * fog
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)
    # heat shimmer
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mx = xx + 3.0 * np.sin(yy * 0.045 + t * 9) ; my = yy + 2.0 * np.sin(xx * 0.03 + t * 7)
    return cv2.remap(g, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def post(img, s, bloom=0.6, exp=1.0): return MG.post(img, bloom=bloom, exposure=exp, seed=s)

# ------------------------------------------------------------------ background scenes (shared by both languages)
SUNXY = (-140, 260)
def bg_frame(sc, t, L):
    s = int(t * 30) + sc * 1000; k = t / max(L, 0.1)
    if sc == 0:   # hook: Mercury (small, close to the glare) and Venus (big, creamy)
        img = stars(t, (-6, 0)).copy(); sunglow(img, *SUNXY, 260, 1.0)
        z = 1 + 0.05 * k
        mercury(img, 330, 880, 175 * z, 0.4 + 0.05 * t, (-1.0, 0.45, 0.5))
        venus(img, 700, 1230, 285 * z, 1.0 + 0.03 * t, (-0.9, 0.55, 0.45))
        return post(img, s, 0.7)
    if sc in (1, 2):  # Mercury close-up, day (1) -> terminator sweeps to night (2)
        img = stars(t + sc * 5, (-8, 0)).copy()
        if sc == 1:
            sunglow(img, -60, 380, 240, 0.9); lgt = (-1.0, 0.35, 0.65); R = 470 + 30 * ease(k)
        else:
            a = math.radians(-35 - 95 * ease(k / 0.7)); lgt = (math.sin(a), 0.2, math.cos(a)); R = 500
        mercury(img, 560, 1020, R, 1.1 + 0.04 * (t + sc * 3), lgt)
        out = post(img, s, 0.6, 1.0)
        if sc == 2:  # cold tint on the night side
            out = np.clip(out.astype(np.float32) * np.array([0.82, 0.95, 1.15]), 0, 255).astype(np.uint8)
        return out
    if sc == 3:   # orbits from above (radii to scale: 58 : 108)
        img = stars(t, (0, -5)).copy() * 0.8; sunglow(img, 540, 1000, 55, 0.7)
        RM, RV, E = 200, 372, 0.5
        a1 = 2.3 + t * 1.1; a2 = 0.9 + t * 0.4
        mx, my = 540 + RM * math.cos(a1), 1000 - RM * math.sin(a1) * E
        vx, vy = 540 + RV * math.cos(a2), 1000 - RV * math.sin(a2) * E
        out = Image.fromarray(post(img, s, 0.8)); d = ImageDraw.Draw(out, "RGBA")
        for r_, c_ in ((RM, (210, 210, 210)), (RV, GOLD)):
            pts = [(540 + r_ * math.cos(q), 1000 - r_ * math.sin(q) * E) for q in np.linspace(0, 2 * math.pi, 181)]
            for i_ in range(0, 180, 2): d.line([pts[i_], pts[i_ + 1]], fill=c_ + (140,), width=3)
        g = ease(t / 0.6)
        d.line([(540, 1000), (540 - RM * g, 1000)], fill=(235, 235, 235, 240), width=6)
        d.line([(540, 1000), (540 + RV * g, 1000)], fill=GOLD + (245,), width=6)
        img2 = np.asarray(out.convert("RGB")).astype(np.float32) / 255
        lin = img2 ** 1.9
        mercury(lin, mx, my, 34, 0.3, (540 - mx, (1000 - my) * -1 + 1e-3, 30))
        venus(lin, vx, vy, 64, 0.3, (540 - vx, (1000 - vy) * -1 + 1e-3, 40))
        return (np.clip(lin, 0, 1) ** (1 / 1.9) * 255).astype(np.uint8)
    if sc == 4:   # Venus surface, hot fog
        return post(venus_surface(t), s, 0.5, 1.0)
    if sc == 5:   # proof: dim surface behind bars
        return (post(venus_surface(t + 8, 6.0), s, 0.4, 0.75).astype(np.float32) * 0.55).astype(np.uint8)
    if sc == 6:   # Venus globe with a thick glowing blanket
        img = stars(t, (-4, 0)).copy(); sunglow(img, -120, 300, 230, 0.9)
        venus(img, 600, 1080, 420 + 25 * ease(k), 2.0 + 0.04 * t, (-0.85, 0.45, 0.55))
        return post(img, s, 0.7)
    # sc 7: cold question -- pale icy planet far from the Sun
    img = stars(t, (-3, 0)).copy() * 0.9
    planet(img, 560, 1050, 330 + 20 * ease(k), 0.5 + 0.03 * t, (-0.7, 0.3, 0.65), ICE_TEX, atm=(0.5, 0.8, 1.0), atm_w=0.06, amb=0.02, tilt=1.2)
    return post(img, s, 0.5)

# ------------------------------------------------------------------ overlays
def fnt(s, w="ExtraBold"): return B.font(s, w)
def fit(d, text, size, maxw, w="ExtraBold"):
    while d.textlength(text, font=fnt(size, w)) > maxw: size -= 3
    return fnt(size, w)

def badge(im, line1, line2, col, t, instant=False, x=64, y=170):
    """top-left headline: white plate with dark text, then a coloured plate with dark text (slides in)."""
    d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease((t - 0.0) / 0.25); a2 = 1.0 if instant else ease((t - 0.12) / 0.3)
    f1 = fit(d, line1, 66, W - 2 * x - 60); f2 = fit(d, line2, 128, W - 2 * x - 60)
    w1 = d.textlength(line1, font=f1); w2 = d.textlength(line2, font=f2)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    y2 = y + 104
    if a1 > 0: sd.rectangle([x + 8, y + 10, x + w1 + 52, y + 96], fill=(0, 0, 0, int(140 * a1)))
    if a2 > 0: sd.rectangle([x + 8, y2 + 10, x + w2 + 62, y2 + 168], fill=(0, 0, 0, int(140 * a2)))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(10))); d = ImageDraw.Draw(im, "RGBA")
    if a1 > 0:
        ox = -(1 - a1) * 60
        d.rectangle([x + ox, y, x + ox + w1 + 44, y + 88], fill=(250, 248, 242, int(245 * a1)))
        d.text((x + ox + 22, y + 44), line1, font=f1, fill=(18, 18, 24, int(255 * a1)), anchor="lm")
    if a2 > 0:
        ox = -(1 - a2) * 80
        d.rectangle([x + ox, y2, x + ox + w2 + 54, y2 + 158], fill=col + (int(250 * a2),))
        d.text((x + ox + 27, y2 + 80), line2, font=f2, fill=(14, 12, 18, int(255 * a2)), anchor="lm")
    return im

def chip(im, text, t, y=1330):
    if not text: return im
    d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 0.25) / 0.3)
    if a <= 0: return im
    f = fit(d, text, 50, W - 260, "Bold"); w = d.textlength(text, font=f)
    x = 200
    d.rounded_rectangle([x - 26, y - 8, x + w + 26, y + 70], 16, fill=(10, 10, 16, int(175 * a)))
    d.text((x, y + 31), text, font=f, fill=(255, 255, 255, int(255 * a)), anchor="lm")
    return im

TMIN, TMAX = -200, 500
def thermo(im, value, col, t, label=True):
    d = ImageDraw.Draw(im, "RGBA"); x, top, bot = 100, 560, 1260
    d.rounded_rectangle([x - 26, top - 20, x + 26, bot + 10], 26, fill=(255, 255, 255, 60), outline=(255, 255, 255, 200), width=4)
    d.ellipse([x - 46, bot - 20, x + 46, bot + 72], fill=col + (255,), outline=(255, 255, 255, 220), width=4)
    for v_ in range(-200, 501, 100):
        yy = bot - (v_ - TMIN) / (TMAX - TMIN) * (bot - top)
        d.line([(x + 30, yy), (x + 48, yy)], fill=(255, 255, 255, 170), width=3)
        if v_ in (-200, 0, 200, 400): d.text((x + 56, yy), f"{v_:+d}" if v_ else "0", font=fnt(26, "Bold"), fill=(255, 255, 255, 170), anchor="lm")
    yv = bot - (value - TMIN) / (TMAX - TMIN) * (bot - top)
    d.rounded_rectangle([x - 14, yv, x + 14, bot + 20], 14, fill=col + (255,))
    if label:
        txt = f"{int(round(value)):+d}°".replace("-", "−")
        d.rounded_rectangle([x + 54, yv - 36, x + 54 + d.textlength(txt, font=fnt(54)) + 30, yv + 36], 14, fill=(10, 10, 16, 200))
        d.text((x + 69, yv), txt, font=fnt(54), fill=col + (255,), anchor="lm")
    return im

def stamp(im, text, t):
    a = ease(t / 0.18)
    if a <= 0: return im
    s = 1.6 - 0.6 * a
    lay = Image.new("RGBA", (700, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([20, 20, 680, 280], 26, outline=(255, 50, 50, 255), width=16)
    d.text((350, 150), text, font=fit(d, text, 190, 600), fill=(255, 50, 50, 255), anchor="mm")
    lay = lay.rotate(14, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((int(lay.width * s * 0.75), int(lay.height * s * 0.75)), Image.BICUBIC)
    r, g, b, al = lay.split(); al = al.point(lambda p: int(p * a)); lay.putalpha(al)
    im.alpha_composite(lay, (int(340 - lay.width / 2), int(880 - lay.height / 2)))
    return im

def bars(im, lang, t):
    d = ImageDraw.Draw(im, "RGBA")
    rows = {"ru": [("Свинец плавится", 327, (190, 195, 205)), ("Меркурий днём", 430, (235, 170, 120)), ("Венера", 464, HOT)],
            "en": [("Lead melts", 327, (190, 195, 205)), ("Mercury by day", 430, (235, 170, 120)), ("Venus", 464, HOT)]}[lang]
    x0, maxw = 90, 780
    for i, (name, val, col) in enumerate(rows):
        y = 640 + i * 200; g = ease((t - 0.15 * i) / 0.5)
        if g <= 0: continue
        d.text((x0, y), name, font=fnt(50, "Bold"), fill=(255, 255, 255, int(255 * g)))
        w = maxw * val / 500 * g
        d.rounded_rectangle([x0, y + 70, x0 + max(w, 30), y + 140], 16, fill=col + (int(240 * g),))
        d.text((x0 + max(w, 30) - 16, y + 105), f"{val}°", font=fnt(52), fill=(14, 12, 18, int(255 * g)), anchor="rm")
    # melting line at 327
    g = ease((t - 0.5) / 0.4)
    if g > 0:
        xl = x0 + maxw * 327 / 500
        for yy in range(620, 1260, 26): d.line([(xl, yy), (xl, yy + 13)], fill=(255, 255, 255, int(200 * g)), width=4)
    return im

def arrows(im, t):
    """greenhouse sketch on the Venus globe: sunlight comes in, heat bounces back under the cloud deck."""
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(4):
        ph = (t * 0.9 + i * 0.25) % 1.0
        sx, sy = 120 + i * 70, 560 + i * 30
        ex, ey = sx + 300 * ph, sy + 340 * ph
        d.line([(sx, sy), (ex, ey)], fill=GOLD + (220,), width=7)
        d.polygon([(ex, ey), (ex - 26, ey - 6), (ex - 8, ey - 26)], fill=GOLD + (220,))
    for i in range(3):
        ph = (t * 0.7 + i * 0.33) % 1.0
        cx, cy = 600 + (i - 1) * 150, 1080
        r = 120 + 230 * ph; a = int(220 * (1 - ph))
        d.arc([cx - r, cy - r, cx + r, cy + r], 230, 310, fill=HOT + (a,), width=8)
    return im

def headline_for(sc, lang): return TXT[lang][sc]
def overlay(im, sc, t, lang, L, instant=False):
    l1, l2, col = headline_for(sc, lang)
    if sc == 0:
        im = badge(im, l1, l2, col, t, instant=True)
        im = thermo(im, 430 * 0 + 0, col, t, label=False) if False else im
        if t >= MYTH_T[lang]: im = stamp(im, MYTH[lang], t - MYTH_T[lang])
        return im
    im = badge(im, l1, l2, col, t)
    im = chip(im, CHIP[lang][sc], t)
    if sc == 1: im = thermo(im, 20 + 410 * ease(t / 0.7), HOT, t)
    if sc == 2: im = thermo(im, 430 - 610 * ease(t / 0.75), COLD, t)
    if sc == 4: im = thermo(im, 464, HOT, t)
    if sc == 3:
        d = ImageDraw.Draw(im, "RGBA"); g = ease((t - 0.4) / 0.3)
        if g > 0:
            a = "58 млн км" if lang == "ru" else "36M mi"; b = "108 млн км" if lang == "ru" else "67M mi"
            d.text((440, 955), a, font=fnt(40, "Bold"), fill=(235, 235, 235, int(255 * g)), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 160))
            d.text((726, 955), b, font=fnt(44), fill=GOLD + (int(255 * g),), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 160))
    if sc == 5: im = bars(im, lang, t)
    if sc == 6: im = arrows(im, t)
    return im

# ------------------------------------------------------------------ preview stills
if os.environ.get("PREVIEW"):
    sel = [int(x) for x in os.environ.get("SCENES", ",".join(map(str, range(NS)))).split(",")]
    for sc in sel:
        tt = float(os.environ.get("T", "1.3"))
        im = Image.fromarray(bg_frame(sc, tt, BGD[sc])).convert("RGBA")
        im = overlay(im, sc, tt, os.environ.get("LANG_", "ru"), BGD[sc])
        im.convert("RGB").save(f"{outdir}/prev_{sc}.jpg", quality=90)
    print("durations ru", [round(x, 2) for x in D["ru"]], round(sum(D["ru"]), 1), "en", [round(x, 2) for x in D["en"]], round(sum(D["en"]), 1))
    sys.exit()

# ------------------------------------------------------------------ render backgrounds once
nb = sum(int(round(d * FPS)) for d in BGD); t0 = time.time(); k = 0
for sc, L in enumerate(BGD):
    for f in range(int(round(L * FPS))):
        fn = f"{FR}/s{sc}_{f:04d}.jpg"
        if not os.path.exists(fn):
            cv2.imwrite(fn + ".tmp.jpg", bg_frame(sc, f / FPS, L)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94]); os.rename(fn + ".tmp.jpg", fn)
        k += 1
        if k % 90 == 0: print(f"{k}/{nb} bg frames, {time.time() - t0:.0f}s", flush=True)

NF = [len(glob.glob(f"{FR}/s{i}_[0-9][0-9][0-9][0-9].jpg")) for i in range(NS)]
def first_frame(lang):
    return overlay(Image.open(f"{FR}/s0_0000.jpg").convert("RGBA"), 0, 0.0, lang, BGD[0])

import music2
for lang in ("ru", "en"):
    ds = D[lang]; files = []
    ff = first_frame(lang)
    for sc, dur in enumerate(ds):
        out = f"{outdir}/{lang}_s{sc}.mp4"; tmp = f"{outdir}/{lang}_s{sc}.tmp.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        n = int(round(dur * FPS))
        for f in range(n):
            t = f / FPS
            if sc < NS:
                im = Image.open(f"{FR}/s{sc}_{min(f, NF[sc] - 1):04d}.jpg").convert("RGBA")
                im = overlay(im, sc, t, lang, dur)
            elif sc == NS:
                im = outro_frame(t, lang).convert("RGBA")
            else:   # loop bridge: outro -> first frame
                if f == 0: last = outro_frame(ds[NS] - 1 / FPS, lang).convert("RGBA")
                kk = ease((f + 1) / n); im = Image.blend(last, ff, kk) if f < n - 1 else ff
            p.stdin.write(im.convert("RGB").tobytes())
        p.stdin.close()
        if p.wait() != 0: raise SystemExit("ffmpeg failed")
        os.replace(tmp, out); files.append(out)
    total = sum(ds); clips = CLIPS[lang]
    voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
    for d_, s_ in zip(ds, clips):
        i = int((t0 + LEAD) * SR); voice[i:i + len(s_)] += s_; t0 += d_
    voice = voice[:int(total * SR)]; voice = voice / (np.abs(voice).max() + 1e-6) * 0.95
    bed = music2.make(total + 0.1, style="pulse", seed=131)[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.38 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    tt = np.arange(len(voice)) / SR; edge = np.clip(np.minimum(tt / 0.02, (total - tt) / 0.02), 0, 1)
    mix = np.tanh((voice + bed * 0.42 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/MercuryMyth_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
