"""Short «Россия шире Луны? Правда» (RU) / «Is the USA wider than the Moon? True» (EN) — a different country per language.
Facts:
  Moon diameter 3 474 km (2 159 mi), half circumference 5 458 km, surface 37.9 mln km² (14.6 mln sq mi).
  Russia: Kaliningrad -> Chukotka ~6 570 km in a straight line (great circle, computed; astronomyscope gives ~9 000 km along
  the land) -> almost 2x the Moon and more than half way around it; area 17.1 mln km² -> Moon = 2.2 Russias.
  USA (lower 48): Point Arena CA -> West Quoddy Head ME 2 892 mi / 4 650 km (USGS / Gizmodo) -> 1.3x the Moon, wraps
  ~85 % of half the Moon; whole USA 9.83 mln km² -> the Moon's surface is almost 4 USAs (scaleofuniverse).
New in this video: the country is DRAPED onto the 3D Moon at true scale (azimuthal-equidistant mapping Earth -> Moon), so
it visibly wraps around the limb while the Moon turns; great-circle arc on the 3D Earth; centred top headlines,
teal/orange palette, green «ПРАВДА/TRUE» stamp; RU voice picked by ASR (best of several takes).
usage: python3 country_moon.py <outdir>      (PREVIEW=1 -> stills only)
"""
import sys, os, subprocess, math, glob, time, warnings, difflib, re, numpy as np, soundfile as sf, scipy.signal as ss, cv2
from PIL import Image, ImageDraw, ImageFilter
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B
from outro import outro_frame
import moon_globe as MG

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30
TEAL, ORANGE, WHITE, GREEN = (40, 215, 195), (255, 150, 50), (240, 240, 245), (60, 210, 90)
LANGS = ("ru", "en")
KEY = {"ru": "ru", "en": "us"}

# ------------------------------------------------------------------ script
VOICE = {
 "ru": [["Россия шире Луны?", "Да. И почти вдвое."],
        "От края до края — шесть с половиной тысяч километров. По прямой.",
        "А Луна поперёк — всего три с половиной тысячи.",
        "Расстели Россию на Луне — она обернёт её больше чем наполовину!",
        "Но смотри: вторая половина Луны пустая.",
        "По площади Луна больше. Это две с лишним России.",
        "Какую страну сравнить с Луной дальше? Пиши!",
        "Подпишись — завтра новый факт.",
        "Итак, вопрос:"],
 "en": [["Is the USA wider than the Moon?", "Yes. By a lot."],
        "Coast to coast, it's almost two thousand nine hundred miles.",
        "The Moon? Only two thousand one hundred sixty.",
        "Lay the USA on the Moon, and it wraps almost halfway around!",
        "But look: the other side of the Moon is empty.",
        "The Moon has more surface. Almost four whole USAs.",
        "Which country should we compare next? Comment below!",
        "Follow for a new fact every day.",
        "Quick question:"],
}
TXT = {
 "ru": [("РОССИЯ ШИРЕ", "ЛУНЫ?", TEAL), ("РОССИЯ", "≈ 6 570 КМ", TEAL), ("ЛУНА ПОПЕРЁК", "3 474 КМ", ORANGE),
        ("ДОКАЗАТЕЛЬСТВО:", "ОБОРАЧИВАЕТ ЛУНУ", TEAL), ("НО ПЛОЩАДЬ", "ЛУНЫ БОЛЬШЕ", ORANGE),
        ("ЛУНА =", "2,2 РОССИИ", ORANGE), ("КАКУЮ СТРАНУ", "СРАВНИТЬ ДАЛЬШЕ?", TEAL)],
 "en": [("IS THE USA WIDER", "THAN THE MOON?", TEAL), ("THE USA", "2,892 MI", TEAL), ("THE MOON", "2,159 MI", ORANGE),
        ("PROOF:", "IT WRAPS AROUND", TEAL), ("BUT THE MOON", "HAS MORE SURFACE", ORANGE),
        ("THE MOON =", "≈ 4 USAs", ORANGE), ("WHICH COUNTRY", "IS NEXT?", TEAL)],
}
CHIP = {
 "ru": ["", "Калининград → Чукотка, по прямой", "Источник: NASA", "Больше половины окружности Луны", "Обратная сторона — без России",
        "38 млн км² против 17,1 млн км²", "Пиши в комментариях ↓"],
 "en": ["", "California → Maine, farthest points (USGS)", "3,474 km · Source: NASA", "Almost half the Moon's circumference",
        "The far side stays bare", "14.6M sq mi vs 3.8M sq mi", "Tell me in the comments ↓"],
}
STAMP = {"ru": "ПРАВДА", "en": "TRUE"}
NS = 7

# ------------------------------------------------------------------ voice (RU: best of several takes by ASR)
SR = 44100
def _asr():
    import sherpa_onnx as so
    D = f"{MODELS}/sherpa-onnx-small-zipformer-ru-2024-09-18/"
    return so.OfflineRecognizer.from_transducer(encoder=D + "encoder.int8.onnx", decoder=D + "decoder.onnx", joiner=D + "joiner.int8.onnx",
                                                tokens=D + "tokens.txt", num_threads=2)
def _norm(s): return re.sub(r"[^а-я ]", "", s.lower().replace("ё", "е").replace("ь", "").replace("—", " ")).split()
def voices(lang):
    import sherpa_onnx as so
    def trim(a, sr):
        s = ss.resample_poly(np.array(a, np.float32), SR, sr).astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]; return s[max(0, nz[0] - 500): nz[-1] + 600]
    if lang == "ru":
        d = f"{MODELS}/vits-piper-ru_RU-ruslan-medium/"
        def mk(ns, nw, ls):
            m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=d + "ru_RU-ruslan-medium.onnx", tokens=d + "tokens.txt",
                data_dir=d + "espeak-ng-data", noise_scale=ns, noise_scale_w=nw, length_scale=ls), num_threads=2)
            return so.OfflineTts(so.OfflineTtsConfig(model=m))
        T = [mk(0.5, 0.6, 0.93), mk(0.4, 0.55, 0.97), mk(0.6, 0.7, 0.90)]
        R = _asr()
        def gen(line):
            best = None
            for t in T:
                for rep in range(2):
                    a = t.generate(line, sid=0, speed=1.0); x = np.array(a.samples, np.float32)
                    st = R.create_stream(); st.accept_waveform(a.sample_rate, x); R.decode_stream(st)
                    sc = difflib.SequenceMatcher(None, " ".join(_norm(line)), " ".join(_norm(st.result.text))).ratio()
                    if best is None or sc > best[0] + 1e-6: best = (sc, x, a.sample_rate, st.result.text)
                    if sc > 0.97: break
                if best[0] > 0.97: break
            print(f"  [{best[0]:.2f}] {line} -> {best[3]}", flush=True)
            return trim(best[1], best[2])
    else:
        d = f"{MODELS}/kokoro-en-v0_19/"
        m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=d + "model.onnx", voices=d + "voices.bin",
            tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=2)
        tts = so.OfflineTts(so.OfflineTtsConfig(model=m))
        def gen(line): a = tts.generate(line, sid=6, speed=1.07); return trim(a.samples, a.sample_rate)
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
    for l in LANGS: CLIPS[l], SPLIT[l] = voices(l)
    np.savez(CACHE, clips=np.array(CLIPS, dtype=object), split=np.array(SPLIT, dtype=object))
LEAD = 0.08
def durs(lang):
    ds = []
    for i, s in enumerate(CLIPS[lang]):
        tail = 0.04 if i == NS + 1 else 0.22
        d = LEAD + len(s) / SR + tail
        if i < NS: d = max(2.2, d)
        if i == NS: d = max(2.4, d)
        ds.append(d)
    return ds
D = {l: durs(l) for l in LANGS}
STAMP_T = {l: LEAD + SPLIT[l] for l in LANGS}
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# ------------------------------------------------------------------ geography
TW, TH = MG.TW, MG.TH
import geopandas as gpd
WORLD = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
def polys(g): return list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
def country_polys(key):
    name = {"ru": "Russia", "us": "United States of America"}[key]
    ps = polys(WORLD[WORLD.name == name].geometry.iloc[0])
    if key == "us":   # lower 48 only (no Alaska/Hawaii) -> matches the 2,892 mi figure
        ps = [p for p in ps if -130 < p.centroid.x < -60 and 23 < p.centroid.y < 50]
    return [np.array(p.exterior.coords) for p in ps]
def ras(rings):
    m = np.zeros((TH, TW), np.uint8)
    for c in rings:
        pts = np.stack([(c[:, 0] + 180) / 360 * TW * 16, (90 - c[:, 1]) / 180 * TH * 16], 1).astype(np.int32)
        cv2.fillPoly(m, [pts], 255, lineType=cv2.LINE_AA, shift=4)
    return m.astype(np.float32) / 255
_GC = "/home/claude/earth_country.npz"
if os.path.exists(_GC):
    z = np.load(_GC); LAND, MASK = z["land"], {"ru": z["ru"], "us": z["us"]}
else:
    LAND = ras([np.array(p.exterior.coords) for g in WORLD.geometry for p in polys(g)])
    MASK = {k: ras(country_polys(k)) for k in ("ru", "us")}
    np.savez(_GC, land=LAND, **MASK)
CENTER = {"ru": (62.0, 97.0), "us": (39.5, -96.5)}     # flat silhouette projection centres (familiar shape)
CENTER_DRAPE = {"ru": (62.0, 97.0), "us": (39.5, -96.5)}   # RU: Russia centre (true km from the centre kept); US: great-circle midpoint of the measured line
# ends land exactly 3 285 / 2 325 km from the Moon drape centre, i.e. the drape is faithful to the straight-line width
WIDTH_KM = {"ru": 6570.0, "us": 4650.0}
R_E, R_M = 6371.0, 1737.4

def earth_texture(key):
    f1, f2, f3 = MG.fbm(31, oct=9, g_=0.58), MG.fbm(32, oct=9, g_=0.6), MG.fbm(33, oct=9, g_=0.62)
    lat = np.abs(MG.LAT) * np.ones((1, TW)); land = cv2.GaussianBlur(LAND, (0, 0), 0.8)
    ocean = np.array([0.012, 0.07, 0.24]) * (0.8 + 0.4 * f2[..., None])
    dry = np.clip(np.clip(1 - np.abs(np.degrees(lat) - 24) / 14, 0, 1) * 0.9 + (f3 - 0.5) * 0.6, 0, 1)[..., None]
    lc = np.array([0.08, 0.22, 0.07]) * (1 - f3[..., None] * 0.5) * (1 - dry) + np.array([0.62, 0.38, 0.18]) * (0.85 + 0.3 * f1[..., None]) * dry
    tund = np.clip((np.degrees(lat) - 58) / 10, 0, 1)[..., None]      # tundra/taiga tint in the north
    lc = lc * (1 - tund) + np.array([0.30, 0.32, 0.24]) * tund
    ice = np.clip((lat - 1.30) * 5, 0, 1)[..., None] * 0.8
    col = ocean * (1 - land[..., None]) + lc * land[..., None]; col = col * (1 - ice) + 0.88 * ice
    cl = np.clip((f2 * 0.6 + f3 * 0.6 - 0.70) * 3.0, 0, 1) * 0.5
    if key:
        m = MASK[key]; mb = cv2.GaussianBlur(m, (0, 0), 1.0)
        edge = np.clip(np.abs(cv2.Laplacian(mb, cv2.CV_32F, ksize=3)) * 3, 0, 1)
        t = np.array(TEAL, np.float32) / 255
        col = col * (1 - 0.7 * mb[..., None]) + t * 0.45 * mb[..., None] * (0.8 + 0.3 * f1[..., None]) + t * edge[..., None] * 1.1
        cl = cl * (1 - m * 0.9)
    col = col * (1 - cl[..., None]) + 0.95 * cl[..., None]
    return np.clip(col, 0, 1).astype(np.float32)
ETEX = {k: earth_texture(k) for k in ("ru", "us", None)}

# --- drape: Moon texel (body lat/lon) -> distance & azimuth from the Moon drape centre -> Earth point at the same km
DRAPE_C = (4.0, 10.0)        # body lat/lon of the Moon point that faces the camera at rot = 0 (see moon())
def drape_mask(key):
    la0, lo0 = map(math.radians, DRAPE_C)
    la, lo = MG.LAT * np.ones((1, TW)), MG.LON * np.ones((TH, 1))
    cosc = np.sin(la0) * np.sin(la) + np.cos(la0) * np.cos(la) * np.cos(lo - lo0)
    c = np.arccos(np.clip(cosc, -1, 1))
    az = np.arctan2(np.sin(lo - lo0) * np.cos(la), np.cos(la0) * np.sin(la) - np.sin(la0) * np.cos(la) * np.cos(lo - lo0))
    dlt = c * R_M / R_E
    pc, lc = map(math.radians, CENTER_DRAPE[key])
    pe = np.arcsin(np.clip(np.sin(pc) * np.cos(dlt) + np.cos(pc) * np.sin(dlt) * np.cos(az), -1, 1))
    le = lc + np.arctan2(np.sin(az) * np.sin(dlt) * np.cos(pc), np.cos(dlt) - np.sin(pc) * np.sin(pe))
    u = (((le / (2 * math.pi) + 0.5) % 1.0) * TW).astype(np.float32); v = np.clip((0.5 - pe / math.pi) * TH, 0, TH - 1).astype(np.float32)
    return cv2.remap(MASK[key], u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
MOON0 = MG.MOON.copy()
def moon_texture(key):
    m = drape_mask(key); mb = cv2.GaussianBlur(m, (0, 0), 0.8)
    lum = MOON0.mean(-1, keepdims=True)
    t = np.array(TEAL, np.float32) / 255
    edge = np.clip(np.abs(cv2.Laplacian(mb, cv2.CV_32F, ksize=3)) * 3.5, 0, 1)[..., None]
    col = MOON0 * (1 - 0.62 * mb[..., None]) + t * (0.25 + 0.85 * lum) * 0.8 * mb[..., None]
    col = col * (1 - edge) + np.array([0.85, 1.0, 0.97]) * edge
    return np.clip(col, 0, 1).astype(np.float32), m
MTEX, DMASK = {}, {}
for k in ("ru", "us"): MTEX[k], DMASK[k] = moon_texture(k)
cover = {k: float((DMASK[k] * np.cos(MG.LAT)).sum() / (np.cos(MG.LAT) * np.ones((1, TW))).sum()) for k in DMASK}
print("draped share of the Moon's surface:", {k: round(v, 3) for k, v in cover.items()}, flush=True)

# --- flat silhouettes in the same azimuthal-equidistant projection (km), for the hook and the icons
def ae_km(key):
    pc, lc = map(math.radians, CENTER[key]); out = []
    for c in country_polys(key):
        if len(c) < 8: continue
        la, lo = np.radians(c[:, 1]), np.radians(c[:, 0])
        cosc = np.sin(pc) * np.sin(la) + np.cos(pc) * np.cos(la) * np.cos(lo - lc); cc = np.arccos(np.clip(cosc, -1, 1))
        k_ = np.where(cc > 1e-9, cc / np.sin(np.maximum(cc, 1e-9)), 1.0)
        x = R_E * k_ * np.cos(la) * np.sin(lo - lc); y = R_E * k_ * (np.cos(pc) * np.sin(la) - np.sin(pc) * np.cos(la) * np.cos(lo - lc))
        pts = np.stack([x, y], 1)
        for _ in range(2):
            q = np.roll(pts, -1, 0); pts = np.concatenate([0.75 * pts + 0.25 * q, 0.25 * pts + 0.75 * q], 1).reshape(-1, 2)
        out.append(pts)
    allp = np.concatenate(out)
    cx = (allp[:, 0].max() + allp[:, 0].min()) / 2; cy = (allp[:, 1].max() + allp[:, 1].min()) / 2
    return [p - [cx, cy] for p in out], allp[:, 0].max() - allp[:, 0].min()
SIL = {k: ae_km(k) for k in ("ru", "us")}
print("flat widths km:", {k: round(v[1]) for k, v in SIL.items()}, flush=True)

def sil_layer(key, cx, cy, km2px, alpha=1.0, fill=TEAL, fill_a=80, line=TEAL, lw=5, glow=True, clip_x=None):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for p in SIL[key][0]:
        pts = [(cx + x * km2px, cy - y * km2px) for x, y in p]
        d.polygon(pts, fill=fill + (int(fill_a * alpha),))
        if len(p) > 30: d.line(pts + [pts[0]], fill=line + (int(255 * alpha),), width=lw, joint="curve")
    if clip_x is not None:
        a = np.array(lay); a[:, int(clip_x):] = 0; lay = Image.fromarray(a)
    if glow: lay = Image.alpha_composite(lay.filter(ImageFilter.GaussianBlur(12)), lay)
    return lay

# ------------------------------------------------------------------ 3D helpers
ST = MG.stars(W, H, seed=37, n=1400)
def stars(t=0.0, drift=(0, 0)): return ST if t == 0 else np.roll(ST, (int(drift[1] * t), int(drift[0] * t)), (0, 1))
VIEW = MG.view_basis(0.0, 0.0)
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def face(lat0, lon0, spin=0.0):
    body = MG.spin(np.eye(3), -math.radians(lon0) + spin); return (rx(math.radians(lat0)) @ body.T).T
def project(lat, lon, body, cx, cy, R):
    la, lo = math.radians(lat), math.radians(lon)
    w = np.array([math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)]) @ body
    return cx + R * (w @ VIEW[0]), cy - R * (w @ VIEW[1]), w @ VIEW[2]
def moon(img, cx, cy, R, rot, light=(-0.7, 0.35, 0.62), key=None):
    MG.MOON = MTEX[key] if key else MOON0
    MG.sphere(img, cx, cy, R, face(DRAPE_C[0], DRAPE_C[1], rot), VIEW, light, "moon", amb=0.03)
def earth(img, cx, cy, R, key, body, light=(-0.5, 0.45, 0.75)):
    MG.EARTH = ETEX[key]; MG.sphere(img, cx, cy, R, body, VIEW, light, "earth")
def post(img, s, bloom=0.5, exp=1.0): return MG.post(img, bloom=bloom, exposure=exp, seed=s, grain=2.5)
def rim_light(img, x, y, r, col=(0.25, 0.55, 1.0), k=0.25):     # soft coloured nebula glow instead of a sun flare
    ys, xs = np.mgrid[0:H:4, 0:W:4].astype(np.float32); d = np.sqrt((xs - x) ** 2 + (ys - y) ** 2) / r
    g = cv2.resize(np.exp(-d * d), (W, H))[..., None] * np.array(col, np.float32) * k; img += g

GC = {"ru": ((54.9, 19.64), (65.78, -169.05)), "us": ((38.95, -123.74), (44.815, -66.95))}
EARTH_VIEW = {"ru": (66.0, 100.0), "us": (40.0, -95.0)}
def gc_points(key, n=120):
    (a1, b1), (a2, b2) = GC[key]
    p = [np.array([math.cos(math.radians(a)) * math.sin(math.radians(b)), math.sin(math.radians(a)), math.cos(math.radians(a)) * math.cos(math.radians(b))]) for a, b in ((a1, b1), (a2, b2))]
    om = math.acos(np.clip(p[0] @ p[1], -1, 1)); out = []
    for t in np.linspace(0, 1, n):
        v = (math.sin((1 - t) * om) * p[0] + math.sin(t * om) * p[1]) / math.sin(om)
        out.append((math.degrees(math.asin(v[1])), math.degrees(math.atan2(v[0], v[2]))))
    return out

# ------------------------------------------------------------------ background scenes (sc1/3/4/5/6 differ by language)
HOOK_R_L = {"ru": 262, "en": 330}
def bg_frame(sc, t, L, lang):
    key = KEY[lang]; s = int(t * 30) + sc * 1000; k = t / max(L, 0.1)
    if sc == 0:    # Moon (small, to scale with the country silhouette in the overlay)
        img = stars(t, (-4, 0)).copy(); rim_light(img, 900, 500, 700, (0.2, 0.5, 1.0), 0.18)
        moon(img, 540, 1000, HOOK_R_L[lang], 0.05 * t)
        return post(img, s, 0.5)
    if sc == 1:    # Earth with the country and a great-circle arc
        img = stars(t, (-4, 0)).copy() * 0.8; la, lo = EARTH_VIEW[key]
        earth(img, 560, 1060, 620 + 40 * ease(k), key, face(la, lo - 4 * ease(k)), (-0.35, 0.6, 0.75))
        return post(img, s, 0.6)
    if sc == 2:    # Moon close-up with measure
        img = stars(t, (-7, 0)).copy(); rim_light(img, 100, 400, 800, (1.0, 0.55, 0.2), 0.12)
        moon(img, 540, 1010, 400 + 25 * ease(k), 1.2 + 0.08 * t, (-0.9, 0.3, 0.55))
        return post(img, s, 0.5)
    if sc == 3:    # draped Moon: turns so both ends of the country appear at the limb
        img = stars(t, (-6, 0)).copy(); rim_light(img, 540, 1000, 800, (0.2, 0.9, 0.8), 0.10)
        moon(img, 540, 1010, 430, -0.55 + 1.1 * ease(k), (-0.45, 0.4, 0.8), key=key)
        return post(img, s, 0.5)
    if sc == 4:    # keeps turning to the bare far side
        img = stars(t, (-6, 0)).copy(); rim_light(img, 540, 1000, 800, (1.0, 0.6, 0.2), 0.10)
        moon(img, 540, 1010, 430, 0.55 + 2.0 * ease(k), (-0.3, 0.4, 0.85), key=key)
        return post(img, s, 0.5)
    if sc == 5:    # small Moon + silhouettes
        img = stars(t, (-3, 0)).copy() * 0.8
        moon(img, 800, 700, 170, 3.0 + 0.25 * t, (-0.8, 0.3, 0.6))
        return post(img, s, 0.5)
    # sc 6: whole Earth turning (no highlight)
    img = stars(t, (-3, 0)).copy() * 0.85
    earth(img, 540, 1060, 560, None, face(20, 40 - 40 * k), (-0.4, 0.5, 0.8))
    return post(img, s, 0.6)

# ------------------------------------------------------------------ overlays
def fnt(s, w="ExtraBold"): return B.font(s, w)
def fit(d, text, size, maxw, w="ExtraBold"):
    while d.textlength(text, font=fnt(size, w)) > maxw: size -= 3
    return fnt(size, w)

def headline(im, line1, line2, col, t, instant=False, y=150):
    """centred two-line headline: small white caps line + big coloured line with a thin dark backing and accent bar."""
    d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease(t / 0.22); a2 = 1.0 if instant else ease((t - 0.1) / 0.28)
    f1 = fit(d, line1, 58, W - 140, "Bold"); f2 = fit(d, line2, 118, W - 120)
    w1 = d.textlength(line1, font=f1); w2 = d.textlength(line2, font=f2)
    back = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(back)
    bd.rounded_rectangle([W / 2 - max(w1, w2) / 2 - 50, y - 30, W / 2 + max(w1, w2) / 2 + 50, y + 228], 30, fill=(4, 6, 12, int(150 * max(a1, a2))))
    im = Image.alpha_composite(im, back.filter(ImageFilter.GaussianBlur(18))); d = ImageDraw.Draw(im, "RGBA")
    if a1 > 0:
        d.text((W / 2, y + 30 - (1 - a1) * 20), line1, font=f1, fill=WHITE + (int(255 * a1),), anchor="mm")
    if a2 > 0:
        sc = 0.92 + 0.08 * a2
        d.text((W / 2, y + 128), line2, font=fit(d, line2, int(118 * sc), W - 120), fill=col + (int(255 * a2),), anchor="mm",
               stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a2)))
        bw = w2 * ease((t - 0.2) / 0.35) if not instant else w2
        d.rounded_rectangle([W / 2 - bw / 2, y + 200, W / 2 + bw / 2, y + 210], 5, fill=col + (int(230 * a2),))
    return im

def chip(im, text, t, y=1355):
    if not text: return im
    d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 0.3) / 0.3)
    if a <= 0: return im
    f = fit(d, text, 46, W - 180, "Bold"); w = d.textlength(text, font=f)
    d.rounded_rectangle([W / 2 - w / 2 - 28, y - 8, W / 2 + w / 2 + 28, y + 66], 33, fill=(8, 10, 16, int(195 * a)), outline=(255, 255, 255, int(60 * a)), width=2)
    d.text((W / 2, y + 29), text, font=f, fill=(255, 255, 255, int(255 * a)), anchor="mm")
    return im

def stamp(im, text, t, cx=540, cy=1000, col=GREEN):
    a = ease(t / 0.18)
    if a <= 0: return im
    s = 1.6 - 0.6 * a
    lay = Image.new("RGBA", (820, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([20, 20, 800, 280], 26, outline=col + (255,), width=16)
    d.text((410, 150), text, font=fit(d, text, 170, 700), fill=col + (255,), anchor="mm")
    lay = lay.rotate(-10, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((int(lay.width * s * 0.72), int(lay.height * s * 0.72)), Image.BICUBIC)
    r, g, b, al = lay.split(); al = al.point(lambda p: int(p * a)); lay.putalpha(al)
    im.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))
    return im

def measure(im, x0, y0, x1, y1, label, col, t, above=True, size=56):
    d = ImageDraw.Draw(im, "RGBA"); g = ease(t / 0.6)
    if g <= 0: return im
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    ax, ay = mx + (x0 - mx) * g, my + (y0 - my) * g; bx, by = mx + (x1 - mx) * g, my + (y1 - my) * g
    for w_, c_ in ((14, (0, 0, 0, 150)), (7, col + (255,))):
        d.line([(ax, ay), (bx, by)], fill=c_, width=w_)
        for px, py in ((ax, ay), (bx, by)): d.line([(px, py - 34), (px, py + 34)], fill=c_, width=w_)
    a = ease((t - 0.35) / 0.3)
    if a > 0:
        f = fnt(size); tw = d.textlength(label, font=f); ly = my - 80 if above else my + 80
        d.rounded_rectangle([mx - tw / 2 - 24, ly - 46, mx + tw / 2 + 24, ly + 46], 18, fill=(10, 10, 16, int(200 * a)))
        d.text((mx, ly), label, font=f, fill=col + (int(255 * a),), anchor="mm")
    return im

def arc_overlay(im, key, body, cx, cy, R, t, label):
    """great-circle arc drawn progressively on the visible hemisphere + end dots + label."""
    d = ImageDraw.Draw(im, "RGBA"); g = ease((t - 0.2) / 0.8)
    if g <= 0: return im
    pts = gc_points(key); n = max(2, int(len(pts) * g))
    sp = [project(a, b, body, cx, cy, R) for a, b in pts[:n]]
    seg = [(x, y) for x, y, z in sp if z > 0.02]
    if len(seg) > 1:
        d.line(seg, fill=(0, 0, 0, 160), width=14, joint="curve"); d.line(seg, fill=ORANGE + (255,), width=7, joint="curve")
    for x, y, z in (sp[0], sp[-1]):
        if z > 0.02: d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=WHITE + (255,), outline=ORANGE + (255,), width=5)
    a = ease((t - 0.9) / 0.3)
    if a > 0 and len(seg) > 1:
        mx, my = seg[len(seg) // 2]
        f = fnt(56); tw = d.textlength(label, font=f); ly = my - 90
        d.rounded_rectangle([mx - tw / 2 - 24, ly - 46, mx + tw / 2 + 24, ly + 46], 18, fill=(10, 10, 16, int(210 * a)))
        d.text((mx, ly), label, font=f, fill=ORANGE + (int(255 * a),), anchor="mm")
    return im

def icons(im, lang, t):
    key = KEY[lang]; n_full, frac = (2, 0.2) if lang == "ru" else (3, 0.86)
    km2px = (300 if lang == "ru" else 250) / SIL[key][1]
    if lang == "ru": pos = [(330, 1040), (750, 1040), (540, 1235)]
    else: pos = [(210, 1035), (490, 1035), (770, 1035), (400, 1230)]
    for i, (x, y) in enumerate(pos):
        g = ease((t - 0.15 - 0.25 * i) / 0.25)
        if g <= 0: continue
        clip = None; fa = 215
        if i == n_full:
            wpx = SIL[key][1] * km2px; clip = x - wpx / 2 + wpx * frac
            ghost = sil_layer(key, x, y, km2px, alpha=g * 0.6, fill_a=40, lw=3, glow=False); im = Image.alpha_composite(im, ghost)
        im = Image.alpha_composite(im, sil_layer(key, x, y, km2px * (0.7 + 0.3 * g), alpha=g, fill_a=fa, lw=4, glow=False, clip_x=clip))
    d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 1.0) / 0.3)
    if a > 0:
        lab = "×2,2" if lang == "ru" else "×3.9"
        d.text((W / 2 + (0 if lang == "ru" else 300), 1235 if lang == "en" else 1235), "", font=fnt(10))
        d.text((900 if lang == "en" else 860, 1235), lab, font=fnt(100), fill=ORANGE + (int(255 * a),), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 170))
    return im

def overlay(im, sc, t, lang, L):
    key = KEY[lang]; l1, l2, col = TXT[lang][sc]
    if sc == 0:
        km2px = HOOK_R_L[lang] / R_M * WIDTH_KM[key] / SIL[key][1]   # silhouette width = the straight-line width, same scale as the Moon
        im = Image.alpha_composite(im, sil_layer(key, 540, 1000, km2px, fill_a=70))
        im = headline(im, l1, l2, col, t, instant=True)
        if t >= STAMP_T[lang]: im = stamp(im, STAMP[lang], t - STAMP_T[lang], 540, 1000)
        return im
    im = headline(im, l1, l2, col, t)
    im = chip(im, CHIP[lang][sc], t)
    if sc == 1:
        k = t / max(L, 0.1); la, lo = EARTH_VIEW[key]; R = 620 + 40 * ease(k)
        im = arc_overlay(im, key, face(la, lo - 4 * ease(k)), 560, 1060, R, t, "≈ 6 570 км" if lang == "ru" else "2,892 mi")
    if sc == 2:
        R = 400 + 25 * ease(t / max(L, 0.1))
        im = measure(im, 540 - R, 1010, 540 + R, 1010, "3 474 км" if lang == "ru" else "2,159 mi", ORANGE, t - 0.2)
    if sc == 5: im = icons(im, lang, t)
    return im

# ------------------------------------------------------------------ preview stills
if os.environ.get("PREVIEW"):
    lg = os.environ.get("LANG_", "ru")
    sel = [int(x) for x in os.environ.get("SCENES", ",".join(map(str, range(NS)))).split(",")]
    for sc in sel:
        tt = 0.0 if sc == 0 else min(float(os.environ.get("T", "1.8")), D[lg][sc] - 0.05)
        if sc == 0 and os.environ.get("T0"): tt = float(os.environ["T0"])
        im = Image.fromarray(bg_frame(sc, tt, D[lg][sc], lg)).convert("RGBA")
        im = overlay(im, sc, tt, lg, D[lg][sc]); im.convert("RGB").save(f"{outdir}/prev_{lg}_{sc}.jpg", quality=88)
    print("durations", {l: ([round(x, 2) for x in D[l]], round(sum(D[l]), 1)) for l in LANGS})
    sys.exit()

# ------------------------------------------------------------------ render (backgrounds per language: different country)
def fname(lang, sc, f): return f"{FR}/{lang}_s{sc}_{f:04d}.jpg"
t0 = time.time(); k = 0; nb = sum(int(round(D[l][sc] * FPS)) for l in LANGS for sc in range(NS))
for lang in LANGS:
    for sc in range(NS):
        if sc in (0, 2) and lang == "en":   # language-independent scenes: reuse RU frames when long enough
            pass
        L = D[lang][sc]
        for f in range(int(round(L * FPS))):
            fn = fname(lang, sc, f)
            if not os.path.exists(fn):
                cv2.imwrite(fn + ".tmp.jpg", bg_frame(sc, f / FPS, L, lang)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95]); os.rename(fn + ".tmp.jpg", fn)
            k += 1
            if k % 90 == 0: print(f"{k}/{nb} bg frames, {time.time() - t0:.0f}s", flush=True)

import music2
STYLE = os.environ.get("MUSIC") or music2.next_style()
print("music style:", STYLE, flush=True)
for lang in LANGS:
    ds = D[lang]; files = []
    ff = overlay(Image.open(fname(lang, 0, 0)).convert("RGBA"), 0, 0.0, lang, ds[0])
    for sc, dur in enumerate(ds):
        out = f"{outdir}/{lang}_s{sc}.mp4"; tmp = f"{outdir}/{lang}_s{sc}.tmp.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        n = int(round(dur * FPS))
        for f in range(n):
            t = f / FPS
            if sc < NS: im = overlay(Image.open(fname(lang, sc, f)).convert("RGBA"), sc, t, lang, dur)
            elif sc == NS: im = outro_frame(t, lang).convert("RGBA")
            else:
                if f == 0: last = outro_frame(ds[NS] - 1 / FPS, lang).convert("RGBA")
                kk = ease((f + 1) / n); im = Image.blend(last, ff, kk) if f < n - 1 else ff
            p.stdin.write(im.convert("RGB").tobytes())
        p.stdin.close()
        if p.wait() != 0: raise SystemExit("ffmpeg failed")
        os.replace(tmp, out); files.append(out)
    total = sum(ds); clips = CLIPS[lang]
    voice = np.zeros(int(total * SR) + SR, np.float32); tt0 = 0.0
    for d_, s_ in zip(ds, clips):
        i = int((tt0 + LEAD) * SR); voice[i:i + len(s_)] += s_; tt0 += d_
    voice = voice[:int(total * SR)]; voice = voice / (np.abs(voice).max() + 1e-6) * 0.95
    # gentle voice polish: high-pass 90 Hz + light presence lift
    b, a = ss.butter(2, 90 / (SR / 2), "high"); voice = ss.lfilter(b, a, voice).astype(np.float32)
    b, a = ss.butter(2, [2500 / (SR / 2), 5000 / (SR / 2)], "band"); voice = (voice + 0.25 * ss.lfilter(b, a, voice)).astype(np.float32)
    bed = music2.make(total + 0.1, style=STYLE, seed=163)[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.42 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    tt = np.arange(len(voice)) / SR; edge = np.clip(np.minimum(tt / 0.02, (total - tt) / 0.02), 0, 1)
    mix = np.tanh((voice + bed * 0.42 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    name = "RussiaMoon_RU" if lang == "ru" else "USAMoon_EN"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "apad,loudnorm=I=-14:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    f"{outdir}/{name}.mp4"], check=True)
    print(name, round(total, 1), "s", flush=True)
