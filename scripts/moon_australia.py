"""Short «Думаешь, Луна шире Австралии? Миф» / «Is the Moon wider than Australia? Myth».
Facts (NASA via Snopes «Australia wider than Earth's moon»; astronomyscope):
  Moon diameter 3 474 km (2 159 mi); Australia west->east almost 4 000 km (~2 500 mi) -> Australia ~500 km wider.
  But the Moon is a ball: surface 37.9 mln km² vs Australia 7.7 mln km² -> almost 5x bigger by area.
New in this video: real-coastline 3D Earth (Natural Earth land mask rasterised onto the globe texture, highlighted country),
procedural 3D Moon (moon_globe), Australia silhouette to scale laid over the Moon, silver/gold/cyan palette,
music2 rotation style. Captions: top-left badge headlines + chip.
usage: python3 moon_australia.py <outdir>      (PREVIEW=1 -> stills only)
"""
import sys, os, subprocess, math, glob, time, warnings, numpy as np, soundfile as sf, scipy.signal as ss, cv2
from PIL import Image, ImageDraw, ImageFilter
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B
from outro import outro_frame
import moon_globe as MG

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30
GOLD, SILVER, RED, CYAN = (255, 196, 64), (215, 222, 235), (255, 70, 60), (90, 210, 255)

# ------------------------------------------------------------------ script
VOICE = {
 "ru": [["Думаешь, Луна шире Австралии?", "Нет. Это миф."],
        "Луна поперёк — три с половиной тысячи километров.",
        "А Австралия с запада на восток — почти четыре тысячи.",
        "Положи Австралию на Луну — и она не поместится!",
        "Она шире Луны примерно на пятьсот километров.",
        "Но не спеши. Луна — это шар.",
        "Её поверхность почти в пять раз больше Австралии.",
        "А Россия шире Луны? Пиши в комментариях!",
        "Подпишись — завтра новый факт.",
        "Итак, вопрос:"],
 "en": [["Is the Moon wider than Australia?", "Nope. That's a myth."],
        "The Moon is about two thousand one hundred sixty miles across.",
        "Australia, west to east? Almost two thousand five hundred.",
        "Put Australia on the Moon, and it doesn't fit!",
        "It's about three hundred miles wider.",
        "But wait. The Moon is a ball.",
        "Its surface is almost five times bigger than Australia.",
        "So is the USA wider than the Moon? Comment below!",
        "Follow for a new fact every day.",
        "Quick question:"],
}
TXT = {
 "ru": [("ЛУНА ШИРЕ", "АВСТРАЛИИ?", GOLD), ("ЛУНА ПОПЕРЁК", "3 474 КМ", SILVER), ("АВСТРАЛИЯ", "≈ 4 000 КМ", GOLD),
        ("ДОКАЗАТЕЛЬСТВО:", "НЕ ПОМЕЩАЕТСЯ", RED), ("ШИРЕ ЛУНЫ НА", "≈ 500 КМ", GOLD), ("НО ЛУНА —", "ЭТО ШАР", CYAN),
        ("ПЛОЩАДЬ ЛУНЫ", "×5 БОЛЬШЕ", CYAN), ("А РОССИЯ", "ШИРЕ ЛУНЫ?", GOLD)],
 "en": [("IS THE MOON WIDER", "THAN AUSTRALIA?", GOLD), ("THE MOON", "2,159 MI", SILVER), ("AUSTRALIA", "≈ 2,500 MI", GOLD),
        ("PROOF:", "IT DOESN'T FIT", RED), ("WIDER BY", "≈ 300 MI", GOLD), ("BUT THE MOON", "IS A BALL", CYAN),
        ("ITS SURFACE", "5× BIGGER", CYAN), ("IS THE USA", "WIDER?", GOLD)],
}
CHIP = {
 "ru": ["", "Источник: NASA", "С запада на восток", "В одном масштабе", "4 000 − 3 474 ≈ 500 км", "",
        "38 млн км² против 7,7 млн км²", "Пиши в комментариях ↓"],
 "en": ["", "3,474 km · Source: NASA", "≈ 4,000 km, west to east", "Same scale", "≈ 500 km", "",
        "14.6M sq mi vs 3M sq mi", "Tell me in the comments ↓"],
}
MYTH = {"ru": "МИФ", "en": "MYTH"}
NS = 8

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
        if isinstance(line, list):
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

# ------------------------------------------------------------------ geography
def _geo():
    import geopandas as gpd
    w = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
    def polys(g): return list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    return w, polys
_GC = "/home/claude/earth_real.npz"
TW, TH = MG.TW, MG.TH
def build_earth():
    w, polys = _geo()
    def ras(geoms):
        m = np.zeros((TH, TW), np.uint8)
        for g in geoms:
            for p in polys(g):
                pts = np.array([((x + 180) / 360 * TW * 16, (90 - y) / 180 * TH * 16) for x, y in p.exterior.coords], np.int32)
                cv2.fillPoly(m, [pts], 255, lineType=cv2.LINE_AA, shift=4)
        return m.astype(np.float32) / 255
    land = ras(w.geometry)
    hl = {k: ras(w[w.name == n].geometry) for k, n in (("au", "Australia"), ("ru", "Russia"), ("us", "United States of America"))}
    return land, hl
if os.path.exists(_GC):
    z = np.load(_GC); LAND = z["land"]; HL = {k: z[k] for k in ("au", "ru", "us")}
else:
    LAND, HL = build_earth(); np.savez(_GC, land=LAND, **HL)

def earth_texture(key):
    f1, f2, f3 = MG.fbm(31, oct=9, g_=0.58), MG.fbm(32, oct=9, g_=0.6), MG.fbm(33, oct=9, g_=0.62)
    lat = np.abs(MG.LAT) * np.ones((1, TW))
    land = cv2.GaussianBlur(LAND, (0, 0), 0.8)
    ocean = np.array([0.015, 0.08, 0.26]) * (0.8 + 0.4 * f2[..., None])
    dry = np.clip(1 - np.abs(np.degrees(lat) - 24) / 14, 0, 1) * 0.9 + (f3 - 0.5) * 0.6
    dry = np.clip(dry, 0, 1)[..., None]
    green = np.array([0.08, 0.22, 0.07]) * (1 - f3[..., None] * 0.5)
    desert = np.array([0.62, 0.38, 0.18]) * (0.85 + 0.3 * f1[..., None])
    lc = green * (1 - dry) + desert * dry
    ice = np.clip((lat - 1.30) * 5, 0, 1)[..., None] * 0.8
    col = ocean * (1 - land[..., None]) + lc * land[..., None]
    col = col * (1 - ice) + 0.88 * ice
    if key:
        m = HL[key]; mb = cv2.GaussianBlur(m, (0, 0), 1.2)
        edge = np.clip(cv2.GaussianBlur(m, (0, 0), 3.0) - cv2.GaussianBlur(m, (0, 0), 0.6), 0, 1) * 0 + \
               np.clip(np.abs(cv2.Laplacian(mb, cv2.CV_32F, ksize=3)) * 3, 0, 1)
        g = np.array(GOLD, np.float32) / 255
        col = col * (1 - 0.75 * mb[..., None]) + g * 0.5 * mb[..., None] * (0.8 + 0.3 * f1[..., None])
        col = col + g * edge[..., None] * 1.2
    cl = np.clip((f2 * 0.6 + f3 * 0.6 - 0.70) * 3.0, 0, 1) * 0.55
    if key: cl = cl * (1 - HL[key] * 0.85)
    col = col * (1 - cl[..., None]) + 0.95 * cl[..., None]
    return np.clip(col, 0, 1).astype(np.float32)
ETEX = {k: earth_texture(k) for k in ("au", "ru", "us")}

# Australia mainland silhouette in km (local equal-distance-ish projection), Chaikin-smoothed
def _aus_km():
    w, polys = _geo()
    g = w[w.name == "Australia"].geometry.iloc[0]
    out = []
    for p in polys(g):
        c = np.array(p.exterior.coords)
        x = (c[:, 0] - 133.5) * 111.32 * np.cos(np.radians(c[:, 1])); y = (c[:, 1] + 26.0) * 111.32
        pts = np.stack([x, y], 1)
        for _ in range(2):
            q = np.roll(pts, -1, 0); pts = np.concatenate([0.75 * pts + 0.25 * q, 0.25 * pts + 0.75 * q], 1).reshape(-1, 2)
        out.append(pts)
    allp = np.concatenate(out); cx = (allp[:, 0].max() + allp[:, 0].min()) / 2; cy = (allp[:, 1].max() + allp[:, 1].min()) / 2
    out = [p - [cx, cy] for p in out]
    return out, allp[:, 0].max() - allp[:, 0].min(), allp[:, 1].max() - allp[:, 1].min()
AUS, AUS_W, AUS_H = _aus_km()
print("Australia width in this projection, km:", round(AUS_W), "height", round(AUS_H), flush=True)
MOON_D = 3474.8

def aus_layer(cx, cy, km2px, alpha=1.0, fill=GOLD, fill_a=80, line=GOLD, lw=6, glow=True):
    """RGBA layer with the Australia silhouette centred at (cx, cy)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for p in AUS:
        pts = [(cx + x * km2px, cy - y * km2px) for x, y in p]
        d.polygon(pts, fill=fill + (int(fill_a * alpha),))
        d.line(pts + [pts[0]], fill=line + (int(255 * alpha),), width=lw, joint="curve")
    if glow:
        gl = lay.filter(ImageFilter.GaussianBlur(14)); lay = Image.alpha_composite(gl, lay)
    return lay

# ------------------------------------------------------------------ 3D helpers
ST = MG.stars(W, H, seed=23, n=1300)
def stars(t=0.0, drift=(0, 0)): return ST if t == 0 else np.roll(ST, (int(drift[1] * t), int(drift[0] * t)), (0, 1))
VIEW = MG.view_basis(0.0, 0.0)
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def face(lat0, lon0, spin=0.0, tilt_extra=0.0):
    body = MG.spin(np.eye(3), -math.radians(lon0) + spin)
    R = rx(math.radians(lat0) + tilt_extra)
    return (R @ body.T).T
def project(lat, lon, body, cx, cy, R):
    la, lo = math.radians(lat), math.radians(lon)
    b = np.array([math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)])
    w = b @ body
    return cx + R * (w @ VIEW[0]), cy - R * (w @ VIEW[1]), w @ VIEW[2]
def moon(img, cx, cy, R, rot, light=(-0.75, 0.35, 0.6)):
    MG.sphere(img, cx, cy, R, face(4, 10, rot), VIEW, light, "moon", amb=0.02)
def earth(img, cx, cy, R, key, body, light=(-0.6, 0.35, 0.75)):
    MG.EARTH = ETEX[key]; MG.sphere(img, cx, cy, R, body, VIEW, light, "earth")
def post(img, s, bloom=0.5, exp=1.0): return MG.post(img, bloom=bloom, exposure=exp, seed=s)
def sunglow(img, x, y, r, k=1.0): img += MG.sun_glow(W, H, x, y, r) * k

# ------------------------------------------------------------------ background scenes
MC = (540, 1000)
def bg_frame(sc, t, L):
    s = int(t * 30) + sc * 1000; k = t / max(L, 0.1)
    if sc in (0, 3):   # Moon, same scale both times (diameter 660 px)
        img = stars(t, (-5, 0)).copy(); sunglow(img, -260, 200, 200, 0.32)
        moon(img, MC[0], MC[1], 330, 0.05 * t + (0.6 if sc == 3 else 0.0))
        return post(img, s, 0.5)
    if sc == 1:        # Moon close-up rotating
        img = stars(t, (-7, 0)).copy(); sunglow(img, -240, 260, 190, 0.3)
        moon(img, 540, 1000, 410 + 25 * ease(k), 1.2 + 0.08 * t, (-0.9, 0.3, 0.55))
        return post(img, s, 0.5)
    if sc == 2:        # Earth facing Australia
        img = stars(t, (-4, 0)).copy() * 0.8
        R = 600 + 60 * ease(k)
        earth(img, 560, 1010, R, "au", face(-24, 136 - 6 * ease(k), 0.0), (-0.45, 0.5, 0.8))
        return post(img, s, 0.6)
    if sc == 4:        # dim Moon behind bars
        img = stars(t, (-3, 0)).copy(); moon(img, 760, 1180, 460, 2.0 + 0.04 * t, (-0.6, 0.4, 0.7))
        return (post(img, s, 0.4).astype(np.float32) * 0.42).astype(np.uint8)
    if sc == 5:        # the Moon as a ball: big, fast-ish spin, low sun -> strong terminator
        img = stars(t, (-6, 0)).copy(); sunglow(img, -300, 760, 220, 0.38)
        moon(img, 560, 1020, 470 + 40 * ease(k), 2.6 + 0.35 * t, (-1.0, 0.15, 0.25))
        return post(img, s, 0.6)
    if sc == 6:        # small Moon top-right + room for 5 Australias
        img = stars(t, (-3, 0)).copy() * 0.8
        moon(img, 800, 690, 170, 3.0 + 0.2 * t, (-0.8, 0.3, 0.6))
        return post(img, s, 0.5)
    # sc 7: Earth facing Russia (RU) or USA (EN) -> rendered per language below via bg_frame_lang
    raise RuntimeError
def bg7(t, L, key):
    k = t / max(L, 0.1)
    img = stars(t, (-4, 0)).copy() * 0.8
    if key == "ru": body = face(52, 95 + 8 * ease(k), 0.0)
    else: body = face(30, -97 + 6 * ease(k), 0.0)
    earth(img, 560, 1060, 560 + 30 * ease(k), key, body, (-0.4, 0.55, 0.8))
    return post(img, int(t * 30) + 7000, 0.6)

# ------------------------------------------------------------------ overlays
def fnt(s, w="ExtraBold"): return B.font(s, w)
def fit(d, text, size, maxw, w="ExtraBold"):
    while d.textlength(text, font=fnt(size, w)) > maxw: size -= 3
    return fnt(size, w)

def badge(im, line1, line2, col, t, instant=False, x=64, y=170):
    d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease(t / 0.25); a2 = 1.0 if instant else ease((t - 0.12) / 0.3)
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

def chip(im, text, t, y=1350):
    if not text: return im
    d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 0.25) / 0.3)
    if a <= 0: return im
    f = fit(d, text, 50, W - 200, "Bold"); w = d.textlength(text, font=f)
    x = 90
    d.rounded_rectangle([x - 26, y - 8, x + w + 26, y + 70], 16, fill=(10, 10, 16, int(185 * a)))
    d.text((x, y + 31), text, font=f, fill=(255, 255, 255, int(255 * a)), anchor="lm")
    return im

def stamp(im, text, t, cx=540, cy=1000):
    a = ease(t / 0.18)
    if a <= 0: return im
    s = 1.6 - 0.6 * a
    lay = Image.new("RGBA", (700, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([20, 20, 680, 280], 26, outline=(255, 50, 50, 255), width=16)
    d.text((350, 150), text, font=fit(d, text, 190, 600), fill=(255, 50, 50, 255), anchor="mm")
    lay = lay.rotate(14, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((int(lay.width * s * 0.75), int(lay.height * s * 0.75)), Image.BICUBIC)
    r, g, b, al = lay.split(); al = al.point(lambda p: int(p * a)); lay.putalpha(al)
    im.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))
    return im

def measure(im, x0, y0, x1, y1, label, col, t, above=True, size=58):
    """animated measuring line with end ticks and a label."""
    d = ImageDraw.Draw(im, "RGBA"); g = ease(t / 0.6)
    if g <= 0: return im
    mx = (x0 + x1) / 2; my = (y0 + y1) / 2
    ax, ay = mx + (x0 - mx) * g, my + (y0 - my) * g; bx, by = mx + (x1 - mx) * g, my + (y1 - my) * g
    d.line([(ax, ay), (bx, by)], fill=(0, 0, 0, 150), width=14)
    d.line([(ax, ay), (bx, by)], fill=col + (255,), width=7)
    for px, py in ((ax, ay), (bx, by)):
        d.line([(px, py - 34), (px, py + 34)], fill=(0, 0, 0, 150), width=14); d.line([(px, py - 34), (px, py + 34)], fill=col + (255,), width=7)
    a = ease((t - 0.35) / 0.3)
    if a > 0:
        f = fnt(size); tw = d.textlength(label, font=f); ly = my - 80 if above else my + 80
        d.rounded_rectangle([mx - tw / 2 - 24, ly - 46, mx + tw / 2 + 24, ly + 46], 18, fill=(10, 10, 16, int(200 * a)))
        d.text((mx, ly), label, font=f, fill=col + (int(255 * a),), anchor="mm")
    return im

def overhang(im, cx, cy, R, km2px, t):
    """red brackets where Australia sticks out beyond the Moon's disc (left and right)."""
    d = ImageDraw.Draw(im, "RGBA"); a = ease(t / 0.3)
    if a <= 0: return im
    half = AUS_W / 2 * km2px
    for sgn in (-1, 1):
        x_in, x_out = cx + sgn * R, cx + sgn * half
        y = cy - 330
        d.line([(x_in, cy - 300), (x_in, cy + 300)], fill=RED + (int(200 * a),), width=5)
        d.rectangle([min(x_in, x_out), cy - 260, max(x_in, x_out), cy + 260], fill=RED + (int(70 * a),))
    return im

def bars(im, lang, t):
    d = ImageDraw.Draw(im, "RGBA")
    rows = {"ru": [("Луна", 3474, "3 474 км", SILVER), ("Австралия", 4000, "≈ 4 000 км", GOLD)],
            "en": [("The Moon", 2159, "2,159 mi", SILVER), ("Australia", 2485, "≈ 2,500 mi", GOLD)]}[lang]
    x0, maxw, vmax = 80, 900, rows[1][1]
    for i, (name, val, lab, col) in enumerate(rows):
        y = 640 + i * 260; g = ease((t - 0.18 * i) / 0.5)
        if g <= 0: continue
        d.text((x0, y), name, font=fnt(56, "Bold"), fill=(255, 255, 255, int(255 * g)))
        w = maxw * val / vmax * g
        d.rounded_rectangle([x0, y + 80, x0 + max(w, 30), y + 170], 18, fill=col + (int(240 * g),))
        d.text((x0 + max(w, 30) - 20, y + 125), lab, font=fnt(54), fill=(14, 12, 18, int(255 * g)), anchor="rm")
    g = ease((t - 0.55) / 0.4)
    if g > 0:   # the gap
        xa, xb = x0 + maxw * rows[0][1] / vmax, x0 + maxw
        for yy in range(700, 1190, 26): d.line([(xa, yy), (xa, yy + 13)], fill=(255, 255, 255, int(210 * g)), width=4)
        d.line([(xa, 1215), (xb, 1215)], fill=RED + (int(255 * g),), width=8)
        for xx in (xa, xb): d.line([(xx, 1190), (xx, 1240)], fill=RED + (int(255 * g),), width=8)
    return im

def five(im, lang, t):
    """five Australia silhouettes pop in = the Moon's surface."""
    pos = [(200, 1010), (470, 1010), (740, 1010), (335, 1205), (605, 1205)]
    km2px = 230 / AUS_W
    for i, (x, y) in enumerate(pos):
        g = ease((t - 0.15 - 0.22 * i) / 0.25)
        if g <= 0: continue
        lay = aus_layer(x, y, km2px * (0.6 + 0.4 * g), alpha=g, fill_a=210, lw=4, glow=False)
        im = Image.alpha_composite(im, lay)
    d = ImageDraw.Draw(im, "RGBA"); n = sum(1 for i in range(5) if t - 0.15 - 0.22 * i > 0.1)
    if n:
        d.text((910, 1205), f"×{n}", font=fnt(110), fill=CYAN + (255,), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 160))
    return im

AUS_KM2PX = 330 / (MOON_D / 2)
def overlay(im, sc, t, lang, L, instant=False):
    l1, l2, col = TXT[lang][sc]
    if sc == 0:
        im = Image.alpha_composite(im, aus_layer(MC[0], MC[1], AUS_KM2PX, fill_a=70))
        im = badge(im, l1, l2, col, t, instant=True)
        if t >= MYTH_T[lang]: im = stamp(im, MYTH[lang], t - MYTH_T[lang], 540, 1010)
        return im
    if sc == 3:   # Australia slides in from the right and lands on the Moon
        g = ease(t / 0.9); x = MC[0] + (1 - g) * 900
        im = Image.alpha_composite(im, aus_layer(x, MC[1], AUS_KM2PX, fill_a=95))
        if t > 0.95: im = overhang(im, MC[0], MC[1], 330, AUS_KM2PX, t - 0.95)
    im = badge(im, l1, l2, col, t)
    im = chip(im, CHIP[lang][sc], t)
    if sc == 1:
        R = 410 + 25 * ease(t / max(L, 0.1))
        im = measure(im, 540 - R, 1000, 540 + R, 1000, "3 474 км" if lang == "ru" else "2,159 mi", SILVER, t - 0.2)
    if sc == 2:
        body = face(-24, 136 - 6 * ease(t / max(BGD[2], 0.1)), 0.0); R = 600 + 60 * ease(t / max(BGD[2], 0.1))
        xa, ya, _ = project(-26.1, 113.2, body, 560, 1010, R); xb, yb, _ = project(-28.6, 153.6, body, 560, 1010, R)
        im = measure(im, xa, (ya + yb) / 2, xb, (ya + yb) / 2, "≈ 4 000 км" if lang == "ru" else "≈ 2,500 mi", GOLD, t - 0.25, above=False)
    if sc == 4: im = bars(im, lang, t)
    if sc == 6: im = five(im, lang, t)
    return im

def bg_for(sc, t, L, lang):
    return bg7(t, L, "ru" if lang == "ru" else "us") if sc == 7 else bg_frame(sc, t, L)

# ------------------------------------------------------------------ preview stills
if os.environ.get("PREVIEW"):
    sel = [int(x) for x in os.environ.get("SCENES", ",".join(map(str, range(NS)))).split(",")]
    lg = os.environ.get("LANG_", "ru")
    for sc in sel:
        tt = float(os.environ.get("T", "1.6")) if sc else 0.0
        im = Image.fromarray(bg_for(sc, tt, BGD[sc], lg)).convert("RGBA")
        im = overlay(im, sc, tt, lg, BGD[sc])
        im.convert("RGB").save(f"{outdir}/prev_{lg}_{sc}.jpg", quality=88)
    print("durations ru", [round(x, 2) for x in D["ru"]], round(sum(D["ru"]), 1), "en", [round(x, 2) for x in D["en"]], round(sum(D["en"]), 1))
    sys.exit()

# ------------------------------------------------------------------ render backgrounds once (scene 7 per language)
jobs = [(sc, L, None) for sc, L in enumerate(BGD) if sc != 7] + [(7, BGD[7], "ru"), (7, BGD[7], "en")]
nb = sum(int(round(L * FPS)) for _, L, _ in jobs); t0 = time.time(); k = 0
def fname(sc, f, lg): return f"{FR}/s{sc}{'_' + lg if lg else ''}_{f:04d}.jpg"
for sc, L, lg in jobs:
    for f in range(int(round(L * FPS))):
        fn = fname(sc, f, lg)
        if not os.path.exists(fn):
            cv2.imwrite(fn + ".tmp.jpg", bg_for(sc, f / FPS, L, lg or "ru")[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94]); os.rename(fn + ".tmp.jpg", fn)
        k += 1
        if k % 90 == 0: print(f"{k}/{nb} bg frames, {time.time() - t0:.0f}s", flush=True)

def nframes(sc, lg): return len(glob.glob(f"{FR}/s{sc}{'_' + lg if lg else ''}_[0-9][0-9][0-9][0-9].jpg"))
def first_frame(lang): return overlay(Image.open(fname(0, 0, None)).convert("RGBA"), 0, 0.0, lang, BGD[0])

import music2
STYLE = os.environ.get("MUSIC") or music2.next_style()
print("music style:", STYLE, flush=True)
for lang in ("ru", "en"):
    ds = D[lang]; files = []
    ff = first_frame(lang)
    for sc, dur in enumerate(ds):
        out = f"{outdir}/{lang}_s{sc}.mp4"; tmp = f"{outdir}/{lang}_s{sc}.tmp.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        n = int(round(dur * FPS)); lg = lang if sc == 7 else None
        for f in range(n):
            t = f / FPS
            if sc < NS:
                im = Image.open(fname(sc, min(f, nframes(sc, lg) - 1), lg)).convert("RGBA")
                im = overlay(im, sc, t, lang, dur)
            elif sc == NS:
                im = outro_frame(t, lang).convert("RGBA")
            else:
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
    bed = music2.make(total + 0.1, style=STYLE, seed=141)[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.38 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    tt = np.arange(len(voice)) / SR; edge = np.clip(np.minimum(tt / 0.02, (total - tt) / 0.02), 0, 1)
    mix = np.tanh((voice + bed * 0.42 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/MoonAustralia_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
