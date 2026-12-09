"""Short 'Is summer hot because Earth is closer to the Sun? Myth.' — perihelion is in early January (~147.1 mln km),
aphelion in early July (~152.1 mln km); seasons come from the 23.4 deg axial tilt.
Procedural 3D Earth (moon_globe.py), new layout vs earlier videos: LEFT-aligned captions with an accent bar in the top
third, warm amber/sun palette, 'lofi' music seed 92. Loop bridge «А теперь вопрос:» -> first line (the hook question).
usage: python3 seasons_myth.py <outdir>      (PREVIEW=1 -> stills only)
Sources: NASA Space Place 'What Causes the Seasons?'; USNO 'The Seasons and the Earth's Orbit' (23.4 deg, perihelion early
January, ~3 % closer); timeanddate 'Perihelion, Aphelion and the Solstices' (2027: perihelion Jan 2/3, 91 406 556 mi).
"""
import sys, os, subprocess, math, glob, numpy as np, soundfile as sf, scipy.signal as ss, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B, music, moon_globe as G
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30
PREVIEW = os.environ.get("PREVIEW")
NAME = "SeasonsMyth"

VOICE = {
 "ru": ["Летом жарко, потому что Земля ближе к Солнцу?",
        "Нет. Это миф.",
        "Ближе всего к Солнцу мы в начале января.",
        "На пять миллионов километров ближе, чем в июле.",
        "Всё дело в наклоне земной оси.",
        "Летом твоё полушарие наклонено к Солнцу. Лучи падают круче и греют сильнее.",
        "Поэтому в январе в Австралии лето.",
        "Какой миф разобрать дальше? Пиши в комментариях.",
        "Подпишись. Тут только проверенные факты.",
        "А теперь вопрос:"],
 "en": ["Is summer hot because Earth is closer to the Sun?",
        "Nope. That's a myth.",
        "We're actually closest to the Sun in early January.",
        "About five million kilometers closer than in July.",
        "It's all about Earth's tilted axis.",
        "In summer, your half of the planet leans toward the Sun. Sunlight hits more directly and heats more.",
        "That's why January is summer in Australia.",
        "Which myth should I bust next? Tell me in the comments.",
        "Follow for facts that are actually true.",
        "Now, a question:"],
}
TXT = {
 "ru": [["ЛЕТОМ ЖАРКО,", "ПОТОМУ ЧТО ЗЕМЛЯ", "БЛИЖЕ К СОЛНЦУ?"], ["НЕТ.", "ЭТО МИФ"], ["БЛИЖЕ ВСЕГО К СОЛНЦУ —", "В ЯНВАРЕ"],
        ["НА 5 МЛН КМ БЛИЖЕ,", "ЧЕМ В ИЮЛЕ"], ["ВСЁ ДЕЛО", "В НАКЛОНЕ ОСИ"], ["ЛУЧИ ПАДАЮТ КРУЧЕ —", "ГРЕЮТ СИЛЬНЕЕ"],
        ["В ЯНВАРЕ В АВСТРАЛИИ", "ЛЕТО"], ["КАКОЙ МИФ", "РАЗОБРАТЬ ДАЛЬШЕ?"]],
 "en": [["IS SUMMER HOT", "BECAUSE EARTH IS", "CLOSER TO THE SUN?"], ["NOPE.", "IT'S A MYTH"], ["CLOSEST TO THE SUN:", "JANUARY"],
        ["5 MILLION KM CLOSER", "THAN IN JULY"], ["IT'S ALL ABOUT", "THE TILT"], ["MORE DIRECT SUNLIGHT", "= MORE HEAT"],
        ["JANUARY IN AUSTRALIA", "IS SUMMER"], ["WHICH MYTH", "SHOULD I BUST NEXT?"]],
}
LBL = {"ru": {"jan": "ЯНВАРЬ", "jul": "ИЮЛЬ", "near": "147 МЛН КМ", "far": "152 МЛН КМ", "sun": "СОЛНЦЕ",
              "nw": "СЕВЕР: ЗИМА", "ss": "ЮГ: ЛЕТО", "ns": "СЕВЕР: ЛЕТО"},
       "en": {"jan": "JANUARY", "jul": "JULY", "near": "147 MILLION KM", "far": "152 MILLION KM", "sun": "SUN",
              "nw": "NORTH: WINTER", "ss": "SOUTH: SUMMER", "ns": "NORTH: SUMMER"}}
NSC = 8           # 3D scenes; 8 = outro, 9 = loop bridge
SR = 44100
SUN = (255, 190, 80)

def voices(lang):
    import sherpa_onnx as so
    if lang == "ru":
        d = f"{MODELS}/vits-piper-ru_RU-ruslan-medium/"
        m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=d + "ru_RU-ruslan-medium.onnx", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=2); sid = 0
    else:
        d = f"{MODELS}/kokoro-en-v0_19/"
        m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=d + "model.onnx", voices=d + "voices.bin", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=2); sid = 6
    tts = so.OfflineTts(so.OfflineTtsConfig(model=m)); out = []
    for line in VOICE[lang]:
        a = tts.generate(line, sid=sid, speed=1.07 if lang == "ru" else 1.08)
        s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]; out.append(s[max(0, nz[0] - 600): nz[-1] + 600])
    return out

if PREVIEW:
    D = {l: [2.8, 1.6, 2.8, 3.0, 2.4, 5.0, 2.6, 3.4, 2.4, 1.0] for l in ("ru", "en")}
else:
    CLIPS = {l: voices(l) for l in ("ru", "en")}
    LEAD = 0.06
    def durs(lang):
        ds = []
        for i, s in enumerate(CLIPS[lang]):
            d = LEAD + len(s) / SR + (0.05 if i == NSC + 1 else 0.22)
            if i < NSC + 1: d = max(1.8 if i == 1 else 2.2, d)
            ds.append(d)
        return ds
    D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(NSC)]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
STAR = G.stars(W, H, seed=27, n=900)
WARM = None
def sky(t, drift=(0, 0), k=0.45):
    global WARM
    if WARM is None:   # warm dusty wash (new palette: amber/brown instead of navy/teal)
        r = np.random.default_rng(9); g = r.random((10, 6)).astype(np.float32)
        a = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC); a = np.clip(a - 0.4, 0, 1)
        WARM = a[..., None] * np.array([0.040, 0.020, 0.008], np.float32) + np.array([0.010, 0.006, 0.004], np.float32)
    dx, dy = int(drift[0] * t) % W, int(drift[1] * t) % H
    s = np.roll(STAR, (dy, dx), (0, 1)) if (dx or dy) else STAR
    return s * k + WARM

TILT = math.radians(23.44)
def axis(lean):
    """north axis in world coords. lean=+1: north pole tilted toward -x (the Sun on the left), -1: away, 0: toward camera-ish"""
    return np.array([-math.sin(TILT) * lean, math.cos(TILT), math.sin(TILT) * (1 - abs(lean))])

def earth(img, cx, cy, R, north, view, light, ang):
    body = G.spin(G.frame_basis((0, 0, 1), north), ang)
    G.sphere(img, cx, cy, R, body, view, light, kind="earth")

def scr(p, view, cx, cy, R):
    return cx + R * (p @ view[0]), cy - R * (p @ view[1]), p @ view[2]

V0 = G.view_basis(0, 0)

# ---------------------------------------------------------------- scenes
def hook_scene(t, L):      # big Earth, the Sun blazing at the upper right, slow push-in
    view = G.view_basis(math.radians(6), math.radians(-8 + 5 * t / L))
    R = 330 + 25 * ease(t / L); cx, cy = 520, 1090
    light = np.array([0.75, 0.35, 0.55])
    img = sky(t, (-5, 0))
    img += G.sun_glow(W, H, 930, 700, 95) * 0.9
    earth(img, cx, cy, R, axis(0.6), view, light, 1.2 + 0.12 * t)
    return G.post(img, bloom=0.8, exposure=1.0, seed=int(t * 30))

def myth_scene(t, L):      # snap: close-up, flash
    view = G.view_basis(math.radians(10), math.radians(-3)); k = ease(t / L)
    R = 470 + 60 * k; cx, cy = 560, 1150
    light = np.array([0.6, 0.3, 0.75])
    img = sky(t, (0, 6))
    img += G.sun_glow(W, H, 1000, 560, 80) * 0.7
    earth(img, cx, cy, R, axis(0.6), view, light, 1.5 + 0.1 * t)
    img = img + max(0.0, 0.9 - t * 4)
    return G.post(img, bloom=0.8, exposure=1.0, seed=int(t * 30) + 999)

# orbit seen from above (tilted camera). Eccentricity exaggerated for legibility; positions: Jan = perihelion (left of Sun)
OV = G.view_basis(math.radians(58), math.radians(0)); OCX, OCY, OS = 540, 1080, 330; ECC = 0.07
def orbit_pt(th):          # th=0 -> perihelion (January), th=pi -> aphelion (July); Sun at the focus
    r = (1 - ECC ** 2) / (1 + ECC * math.cos(th))
    return np.array([-r * math.cos(th), 0, -r * math.sin(th) * 1.0])
def orbit_xy(th): x, y, _ = scr(orbit_pt(th), OV, OCX, OCY, OS); return x, y
def orbit_base(t):
    img = sky(t, (-3, 0))
    img += G.sun_glow(W, H, OCX, OCY, 50) * 0.75
    ring = np.zeros((H, W), np.float32)
    for a in np.linspace(0, 2 * math.pi, 140, endpoint=False):
        x, y = orbit_xy(a); cv2.circle(ring, (int(x), int(y)), 3, 1.0, -1, cv2.LINE_AA)
    img += ring[..., None] * np.array([0.45, 0.32, 0.18])
    return img
def orbit_earth(img, th, t):
    x, y = orbit_xy(th); p = orbit_pt(th)
    earth(img, x, y, 58, axis(0.3), OV, -p, 0.6 * t)
def orbit_th(sc, t, L):
    if sc == 2: return math.radians(110 - 110 * ease(t / (L * 0.75)))       # glides into January (perihelion)
    return math.radians(180 - 180 * ease((t - 0.2) / (L * 0.8)))            # July -> January
def orbit_scene(t, L, sc):
    img = orbit_base(t); orbit_earth(img, orbit_th(sc, t, L), t)
    return G.post(img, bloom=0.6, exposure=1.0, seed=int(t * 30) + 1999 + sc)

def tilt_scene(t, L):      # side view, the Sun on the left, Earth with its axis drawn
    view = V0; cx, cy, R = 560, 1080, 300
    light = np.array([-1.0, 0.0, 0.35])
    img = sky(t, (0, 4))
    img += G.sun_glow(W, H, -120, 1080, 150) * 0.8
    earth(img, cx, cy, R, axis(1.0), view, light, 0.4 + 0.35 * t)
    return G.post(img, bloom=0.7, exposure=1.0, seed=int(t * 30) + 2999)

def rays_scene(t, L):      # northern summer: north tilted toward the Sun; parallel sunlight
    view = G.view_basis(math.radians(4), math.radians(10 * t / L)); cx, cy, R = 600, 1080, 300
    light = np.array([-1.0, 0.0, 0.25])
    img = sky(t, (0, -4))
    img += G.sun_glow(W, H, -150, 1000, 160) * 0.9
    earth(img, cx, cy, R, axis(1.0), view, light, 2.0 + 0.3 * t)
    return G.post(img, bloom=0.8, exposure=1.0, seed=int(t * 30) + 3999)

def south_scene(t, L):     # January: north tilted away -> southern summer
    view = G.view_basis(math.radians(2), math.radians(-6 + 8 * t / L)); cx, cy, R = 560, 1080, 300
    light = np.array([-1.0, 0.0, 0.3])
    img = sky(t, (4, 0))
    img += G.sun_glow(W, H, -150, 1150, 150) * 0.85
    earth(img, cx, cy, R, axis(-1.0), view, light, 3.0 + 0.3 * t)
    return G.post(img, bloom=0.7, exposure=1.0, seed=int(t * 30) + 4999)

def cta_scene(t, L):       # pulled back: crescent Earth with the Sun behind
    view = G.view_basis(math.radians(12), math.radians(20 + 8 * t / L)); cx, cy, R = 540, 1080, 250
    light = np.array([0.95, 0.25, -0.5])
    img = sky(t, (0, -3))
    img += G.sun_glow(W, H, 980, 860, 70) * 0.6
    earth(img, cx, cy, R, axis(0.5), view, light, 4.0 + 0.2 * t)
    return G.post(img, bloom=0.8, exposure=1.1, seed=int(t * 30) + 5999)

def bg_frame(sc, t, L):
    return [hook_scene, myth_scene, lambda t, L: orbit_scene(t, L, 2), lambda t, L: orbit_scene(t, L, 3),
            tilt_scene, rays_scene, south_scene, cta_scene][sc](t, L)

# ---------------------------------------------------------------- overlays
def txt(d, x, y, s, f, col, a, anchor="la"):
    d.text((x + 3, y + 4), s, font=f, fill=(0, 0, 0, int(180 * a)), anchor=anchor)
    d.text((x, y), s, font=f, fill=col + (int(255 * a),), anchor=anchor)

def dashed(d, p0, p1, col, a, width=6, n=18):
    for i in range(n):
        f0, f1 = i / n, (i + 0.55) / n
        d.line([(p0[0] + (p1[0] - p0[0]) * f0, p0[1] + (p1[1] - p0[1]) * f0), (p0[0] + (p1[0] - p0[0]) * f1, p0[1] + (p1[1] - p0[1]) * f1)],
               fill=col + (int(255 * a),), width=width)

def overlay(im, sc, lang, t, acc):
    L = BGD[sc]; d = ImageDraw.Draw(im, "RGBA"); lb = LBL[lang]; f = B.font(46, "ExtraBold")
    if sc in (2, 3):
        k = ease((t - 0.2) / 0.35)
        jx, jy = orbit_xy(0); ux, uy = orbit_xy(math.pi)
        txt(d, jx - 20, jy + 70, lb["jan"], f, SUN, k, "ma")
        txt(d, ux - 30, uy + 70, lb["jul"], f, (170, 200, 255), k, "ma")
        if sc == 3:
            th = orbit_th(3, t, L); ex, ey = orbit_xy(th)
            d.line([(OCX, OCY), (ex, ey)], fill=(255, 255, 255, int(200 * k)), width=4)
            fs = B.font(40, "ExtraBold"); mx, my = (OCX + ex) / 2, (OCY + ey) / 2
            ka = ease((t - 0.1) / 0.3) * (1 - ease((t - L * 0.45) / 0.25)); kn = ease((t - L * 0.75) / 0.25)
            txt(d, mx, my - 75, lb["far"], fs, (200, 220, 255), ka, "mb")
            txt(d, mx, my - 75, lb["near"], fs, SUN, kn, "mb")
    if sc == 4:              # axis + vertical + 23.4 deg arc
        k = ease((t - 0.3) / 0.5); cx, cy, R = 560, 1080, 300; n = axis(1.0)
        ax, ay, _ = scr(n, V0, cx, cy, 1.5 * R * k); bx, by, _ = scr(-n, V0, cx, cy, 1.5 * R * k)
        d.line([(cx, cy - 1.35 * R * k), (cx, cy + 1.35 * R * k)], fill=(255, 255, 255, int(130 * k)), width=4)
        dashed(d, (bx, by), (ax, ay), acc, k, 7)
        rr = 190; a1 = -90 - math.degrees(TILT)
        if k > 0.05: d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start=a1, end=-90, fill=(255, 255, 255, int(230 * k)), width=5)
        txt(d, cx + 30, cy - rr - 120, "23,4°" if lang == "ru" else "23.4°", B.font(72, "ExtraBold"), (255, 255, 255), k, "la")
    if sc == 5:              # parallel sunrays from the left hitting the northern hemisphere
        k = ease((t - 0.2) / 0.6); cx, cy, R = 600, 1080, 300
        for i, yy in enumerate(np.linspace(cy - 0.85 * R, cy + 0.85 * R, 7)):
            dy = yy - cy; xs = cx - math.sqrt(max(0.0, R * R - dy * dy)) + 6
            x1 = 0 + (xs - 0) * k
            col = SUN if dy < 0 else (255, 225, 170)
            d.line([(0, yy), (x1, yy)], fill=col + (int(200 * k),), width=5 if dy < 0 else 3)
        n = axis(1.0); vw = G.view_basis(math.radians(4), math.radians(10 * t / L)); px, py, _ = scr(n, vw, cx, cy, R)
        ka = ease((t - 0.4) / 0.5); ax, ay, _ = scr(n, vw, cx, cy, 1.35 * R * ka); bx, by, _ = scr(-n, vw, cx, cy, 1.35 * R * ka)
        dashed(d, (bx, by), (ax, ay), acc, ka * 0.9, 6)
        txt(d, px + 10, py - 70, lb["ns"], f, SUN, ease((t - 0.8) / 0.4), "ma")
    if sc == 6:
        k = ease((t - 0.3) / 0.4); cx, cy, R = 560, 1080, 300
        n = axis(-1.0); vw = G.view_basis(math.radians(2), math.radians(-6 + 8 * t / L))
        ax, ay, _ = scr(n, vw, cx, cy, 1.15 * R * k); bx, by, _ = scr(-n, vw, cx, cy, 1.15 * R * k)
        dashed(d, (bx, by), (ax, ay), acc, k * 0.9, 6)
        txt(d, cx + 20, cy - R - 110, lb["nw"], f, (170, 200, 255), k, "ma")
        txt(d, cx + 20, cy + R + 22, lb["ss"], f, SUN, k, "ma")
    return im

SHADE = None
def top_shade(im):
    global SHADE
    if SHADE is None:
        y = np.arange(H)[:, None]; a = np.clip((700 - y) / 330, 0, 1) * 160
        SHADE = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), np.repeat(a, W, 1).astype(np.uint8)]), "RGBA")
    return Image.alpha_composite(im, SHADE)

def caption(im, lines, t, acc, instant=False):
    """left-aligned, accent bar on the left; line 1 white (smaller), line 2 accent (big)"""
    im = top_shade(im); d = ImageDraw.Draw(im, "RGBA")
    x0, yy, maxw = 100, 240, 840
    sizes = []
    for i, ln in enumerate(lines):
        s = 104 if i == len(lines) - 1 else (64 if len(lines) == 2 else 84)
        while d.textlength(ln, font=B.font(s, "ExtraBold")) > maxw: s -= 3
        sizes.append(s)
    htot = sum(int(s * 1.2) for s in sizes)
    kb = 1.0 if instant else ease(t / 0.25)
    d.rounded_rectangle([60, yy + 8, 72, yy + 8 + (htot - 16) * kb], 6, fill=SUN + (255,))
    for i, ln in enumerate(lines):
        a = 1.0 if instant else ease((t - 0.08 * i) / 0.28)
        f = B.font(sizes[i], "ExtraBold"); xo = x0 - (1 - a) * 40
        txt(d, xo, yy, ln, f, (255, 255, 255) if i < len(lines) - 1 else acc, a)
        yy += int(sizes[i] * 1.2)
    return im

def compose(sc, bg, lang, t, acc):
    im = Image.fromarray(bg).convert("RGBA")
    im = overlay(im, sc, lang, t, acc)
    return caption(im, TXT[lang][sc], t, acc, instant=(sc == 0))

if PREVIEW:
    shots = [(0, 0.0), (1, 0.8), (2, 2.4), (3, 2.9), (4, 1.8), (5, 2.5), (6, 1.8), (7, 1.5)]
    ims = []
    for j, (sc, t) in enumerate(shots):
        lang = "ru" if j % 2 == 0 else "en"
        im = compose(sc, bg_frame(sc, t, BGD[sc]), lang, t, B.THEMES[lang]["acc"])
        im.convert("RGB").save(f"{outdir}/prev_{sc}.jpg", quality=90)
        ims.append(np.asarray(im.convert("RGB").resize((360, 640))))
    cv2.imwrite(f"{outdir}/preview.jpg", np.vstack([np.hstack(ims[:4]), np.hstack(ims[4:])])[..., ::-1]); sys.exit()

# ---------------------------------------------------------------- render backgrounds once
nb = sum(int(round(d * FPS)) for d in BGD)
if not os.path.exists(f"{FR}/done"):
    import time; t0 = time.time(); k = 0
    for sc, L in enumerate(BGD):
        for f in range(int(round(L * FPS))):
            fn = f"{FR}/s{sc}_{f:04d}.jpg"
            if not os.path.exists(fn):
                cv2.imwrite(fn, bg_frame(sc, f / FPS, L)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
            k += 1
            if k % 60 == 0: print(f"{k}/{nb} frames, {time.time() - t0:.0f}s", flush=True)
    open(f"{FR}/done", "w").write("ok")

NF = [len(glob.glob(f"{FR}/s{sc}_*.jpg")) for sc in range(NSC)]
def first_frame(lang, acc):
    return compose(0, np.asarray(Image.open(f"{FR}/s0_0000.jpg")), lang, 0, acc)

for lang in os.environ.get("LANGS", "ru,en").split(","):
    acc = B.THEMES[lang]["acc"]; ds = D[lang]; files = []
    ff = first_frame(lang, acc)
    for sc, dur in enumerate(ds):
        out = f"{outdir}/{lang}_s{sc}.mp4"; tmp = out.replace(".mp4", ".tmp.mp4")
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-crf", "21", "-maxrate", "14M", "-bufsize", "28M", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        n = int(round(dur * FPS))
        for f in range(n):
            t = f / FPS
            if sc < NSC:
                bg = np.asarray(Image.open(f"{FR}/s{sc}_{min(f, NF[sc] - 1):04d}.jpg"))
                im = compose(sc, bg, lang, t, acc)
            elif sc == NSC:
                im = outro_frame(t, lang)
            else:
                if f == 0: last = outro_frame(ds[NSC], lang)
                k = ease((f + 1) / n)
                im = Image.blend(last.convert("RGBA"), ff, k) if f < n - 1 else ff
            p.stdin.write(im.convert("RGB").tobytes())
        p.stdin.close()
        if p.wait() != 0: raise SystemExit(f"ffmpeg failed on {out}")
        os.replace(tmp, out); files.append(out)
    total = sum(ds); clips = CLIPS[lang]
    voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
    for d, s in zip(ds, clips):
        i = int((t0 + LEAD) * SR); voice[i:i + len(s)] += s; t0 += d
    voice = voice[:int(total * SR)]; voice = voice / (np.abs(voice).max() + 1e-6) * 0.95
    tt = np.arange(len(voice)) / SR
    bed = music.make_track(total + 0.1, seed=92, style="lofi")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.4 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
    mix = np.tanh((voice + bed * 0.42 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/{NAME}_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
