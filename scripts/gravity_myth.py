"""Short 'No gravity in space? Myth.' — at the space station's altitude Earth's gravity is about 90 % of the surface value;
astronauts float because they are in free fall: the station falls toward Earth while moving sideways at ~28 000 km/h
(17 500 mph), so it keeps missing the planet.
Procedural 3D Earth (moon_globe.py) + new procedural space station (iss3d.py). New layout vs earlier videos: CENTRED
captions in a dark rounded box in the LOWER-MIDDLE (y 1180-1430), cold blue/white palette with a magenta second accent,
'space' music seed 117. Loop bridge «Итак, вопрос:» / «So, a question:» -> first line (the hook question).
usage: python3 gravity_myth.py <outdir>      (PREVIEW=1 -> stills only)
Sources: NASA «What Is Microgravity? (Grades 5-8)» ("about 90 percent", "free fall", "17,500 miles per hour");
JAXA «What's Outer Space like? The ever-flying ball» ("about 90 percent of the gravity on Earth").
"""
import sys, os, subprocess, math, glob, numpy as np, soundfile as sf, scipy.signal as ss, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B, music, moon_globe as G, iss3d as I
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30
PREVIEW = os.environ.get("PREVIEW")
NAME = "GravityMyth"

VOICE = {
 "ru": ["Ты думаешь, в космосе нет гравитации?",
        "Нет. Это миф.",
        "На космической станции гравитация — почти девяносто процентов от земной.",
        "Космонавты не парят. Они падают.",
        "Станция летит со скоростью двадцать восемь тысяч километров в час.",
        "Она всё время падает на Землю — и всё время промахивается.",
        "Какой миф разобрать дальше? Пиши в комментариях.",
        "Подпишись. Тут только проверенные факты.",
        "Итак, вопрос:"],
 "en": ["You think there's no gravity in space?",
        "Nope. That's a myth.",
        "On the space station, gravity is about ninety percent of what you feel on Earth.",
        "Astronauts aren't floating. They're falling.",
        "The station flies at twenty-eight thousand kilometers an hour.",
        "So it keeps falling toward Earth, and keeps missing it.",
        "Which myth should I bust next? Tell me in the comments.",
        "Follow for facts that are actually true.",
        "So, a question:"],
}
TXT = {
 "ru": [["В КОСМОСЕ", "НЕТ ГРАВИТАЦИИ?"], ["НЕТ.", "ЭТО МИФ"], ["ГРАВИТАЦИЯ НА МКС", "≈ 90% ЗЕМНОЙ"],
        ["КОСМОНАВТЫ НЕ ПАРЯТ —", "ОНИ ПАДАЮТ"], ["СКОРОСТЬ СТАНЦИИ", None], ["ПАДАЕТ НА ЗЕМЛЮ —", "И ПРОМАХИВАЕТСЯ"],
        ["КАКОЙ МИФ", "РАЗОБРАТЬ ДАЛЬШЕ?"]],
 "en": [["NO GRAVITY", "IN SPACE?"], ["NOPE.", "IT'S A MYTH"], ["GRAVITY ON THE STATION", "≈ 90% OF EARTH'S"],
        ["ASTRONAUTS AREN'T FLOATING —", "THEY'RE FALLING"], ["STATION SPEED", None], ["FALLING TOWARD EARTH —", "AND MISSING IT"],
        ["WHICH MYTH", "SHOULD I BUST NEXT?"]],
}
LBL = {"ru": {"earth": "ЗЕМЛЯ", "iss": "МКС, 400 КМ", "kmh": "КМ/Ч", "fall": "ПАДАЕТ", "fly": "ЛЕТИТ ВБОК"},
       "en": {"earth": "EARTH", "iss": "STATION, 400 KM", "kmh": "KM/H", "fall": "FALLS", "fly": "MOVES SIDEWAYS"}}
NSC = 7           # 3D scenes; 7 = outro, 8 = loop bridge
SR = 44100
MAG = (255, 92, 190)   # second accent (magenta)
ICE = (150, 205, 255)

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
        a = tts.generate(line, sid=sid, speed=1.08 if lang == "ru" else 1.08)
        s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]; out.append(s[max(0, nz[0] - 600): nz[-1] + 600])
    return out

if PREVIEW:
    D = {l: [2.6, 1.6, 4.0, 2.6, 3.6, 3.4, 3.2, 2.4, 1.0] for l in ("ru", "en")}
else:
    CLIPS = {l: voices(l) for l in ("ru", "en")}
    LEAD = 0.06
    def durs(lang):
        ds = []
        for i, s in enumerate(CLIPS[lang]):
            d = LEAD + len(s) / SR + (0.05 if i == NSC + 1 else 0.2)
            if i < NSC + 1: d = max(1.7 if i == 1 else 2.2, d)
            ds.append(d)
        return ds
    D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(NSC)]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
STAR = G.stars(W, H, seed=41, n=1000)
NEB = None
def sky(t, drift=(0, 0), k=0.5):
    global NEB
    if NEB is None:   # faint cold-blue/violet wash
        r = np.random.default_rng(17); g = r.random((9, 5)).astype(np.float32)
        a = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC); a = np.clip(a - 0.45, 0, 1)
        NEB = a[..., None] * np.array([0.020, 0.018, 0.050], np.float32) + np.array([0.003, 0.004, 0.010], np.float32)
    dx, dy = int(drift[0] * t) % W, int(drift[1] * t) % H
    s = np.roll(STAR, (dy, dx), (0, 1)) if (dx or dy) else STAR
    return s * k + NEB

NORTH = (1.0, 0.15, 0.0)   # pole sideways -> the limb at the top shows tropics, not the ice cap
def earth(img, cx, cy, R, view, light, ang):
    body = G.spin(G.frame_basis((0, 0, 1), NORTH), ang)
    G.sphere(img, cx, cy, R, body, view, light, kind="earth")

SUNL = (0.55, 0.65, 0.55)
def limb(img, t, cy=3250, R=1900, ang0=2.2, rate=0.01, elev=25, light=(0.45, 0.6, 0.7)):
    earth(img, 540, cy, R, G.view_basis(math.radians(elev), 0), light, ang0 + rate * t)

# ---------------------------------------------------------------- scenes
def hook_scene(t, L):      # station over the Earth's limb, slow turn + push-in
    img = sky(t, (-4, 0)); limb(img, t)
    I.draw_station(img, 540, 700 - 10 * t, 60 + 4 * t, I.rot(0.45 + 0.07 * t, 0.45, 0.12), SUNL, glow=0.12)
    return G.post(img, bloom=0.7, exposure=1.0, seed=int(t * 30))

def myth_scene(t, L):      # snap closer, different angle, flash
    k = ease(t / L)
    img = sky(t, (0, 5)); limb(img, t, cy=3000, R=1800, ang0=2.6, elev=20)
    I.draw_station(img, 540, 760, 92 + 12 * k, I.rot(-0.35 - 0.1 * k, 0.6, -0.1), SUNL, glow=0.15)
    img = img + max(0.0, 0.9 - t * 4)
    return G.post(img, bloom=0.8, exposure=1.0, seed=int(t * 30) + 999)

def gauge_scene(t, L):     # station small at the top, bars appear in the middle
    img = sky(t, (-3, 0)); limb(img, t, cy=3400, R=2000, ang0=3.1, elev=30)
    I.draw_station(img, 540, 420, 30, I.rot(0.2 + 0.08 * t, 0.5, 0.05), SUNL, glow=0.1)
    return G.post(img, bloom=0.6, exposure=1.0, seed=int(t * 30) + 1999)

def fall_scene(t, L):      # side view, station slowly sinking, Earth big below
    img = sky(t, (0, -8)); limb(img, t, cy=2700, R=1500, ang0=0.9, elev=12, light=(0.7, 0.5, 0.5))
    I.draw_station(img, 540, 560 + 40 * ease(t / L), 50, I.rot(1.3, 0.12, 0.0), (0.7, 0.5, 0.5), glow=0.12)
    return G.post(img, bloom=0.7, exposure=1.0, seed=int(t * 30) + 2999)

def speed_scene(t, L):     # Earth surface rushing below, station crossing, streaks
    img = sky(t, (-60, 0)); limb(img, t, cy=2350, R=1300, ang0=4.0, rate=0.16, elev=35, light=(0.3, 0.7, 0.6))
    x = 300 + 480 * ease(t / L)
    I.draw_station(img, x, 640, 40, I.rot(0.15, 0.95, 0.0), (0.3, 0.8, 0.5), glow=0.1)
    return G.post(img, bloom=0.6, exposure=1.0, seed=int(t * 30) + 3999)

OCX, OCY, ER, OR_ = 540, 820, 230, 330
def orbit_scene(t, L):     # whole Earth, orbit ring (altitude exaggerated)
    img = sky(t, (2, 0))
    earth(img, OCX, OCY, ER, G.view_basis(math.radians(15), 0), (0.7, 0.4, 0.6), 1.5 + 0.25 * t)
    ring = np.zeros((H, W), np.float32)
    cv2.circle(ring, (OCX, OCY), OR_, 1.0, 3, cv2.LINE_AA)
    img += ring[..., None] * np.array([0.30, 0.45, 0.70])
    th = orbit_th(t, L); sx, sy = OCX + OR_ * math.cos(th), OCY - OR_ * math.sin(th)
    I.draw_station(img, sx, sy, 9, I.rot(-th, 0.5, 0), (0.7, 0.4, 0.6), ss=4, glow=0.6)
    return G.post(img, bloom=0.8, exposure=1.0, seed=int(t * 30) + 4999)
def orbit_th(t, L): return math.radians(112 - 40 * t / L)

def cta_scene(t, L):       # station near the terminator, sunrise on the limb
    img = sky(t, (0, -3))
    img += G.sun_glow(W, H, 860, 1080, 60) * 0.55
    limb(img, t, cy=2900, R=1900, ang0=5.0, elev=18, light=(0.6, 0.25, -0.75))
    I.draw_station(img, 520, 640, 46 + 3 * t, I.rot(2.4 + 0.06 * t, 0.35, 0.2), (0.6, 0.25, -0.75), glow=0.1)
    return G.post(img, bloom=0.9, exposure=1.1, seed=int(t * 30) + 5999)

def bg_frame(sc, t, L):
    return [hook_scene, myth_scene, gauge_scene, fall_scene, speed_scene, orbit_scene, cta_scene][sc](t, L)

# ---------------------------------------------------------------- overlays
def txt(d, x, y, s, f, col, a, anchor="mm"):
    d.text((x + 3, y + 4), s, font=f, fill=(0, 0, 0, int(180 * a)), anchor=anchor)
    d.text((x, y), s, font=f, fill=col + (int(255 * a),), anchor=anchor)

def arrow(d, p0, p1, col, a, width=10, head=34):
    if a <= 0.01: return
    d.line([p0, p1], fill=col + (int(255 * a),), width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    pts = [p1, (p1[0] - head * math.cos(ang - 0.45), p1[1] - head * math.sin(ang - 0.45)), (p1[0] - head * math.cos(ang + 0.45), p1[1] - head * math.sin(ang + 0.45))]
    d.polygon(pts, fill=col + (int(255 * a),))

def overlay(im, sc, lang, t, acc):
    L = BGD[sc]; d = ImageDraw.Draw(im, "RGBA"); lb = LBL[lang]; f = B.font(46, "ExtraBold")
    if sc == 2:              # gravity bars: Earth 100 %, station 90 %
        x0, x1 = 150, 900; k = ease((t - 0.15) / 0.3); kb = ease((t - 0.35) / 0.7)
        for i, (name, frac, col) in enumerate([(lb["earth"], 1.0, ICE), (lb["iss"], 0.9 * kb, acc)]):
            y = 690 + i * 190; ka = k if i == 0 else ease((t - 0.3) / 0.3)
            d.text((x0, y - 62), name, font=f, fill=(255, 255, 255, int(240 * ka)))
            d.rounded_rectangle([x0, y, x1, y + 60], 30, fill=(255, 255, 255, int(40 * ka)))
            if frac > 0.02: d.rounded_rectangle([x0, y, x0 + (x1 - x0) * frac, y + 60], 30, fill=col + (int(255 * ka),))
            pct = "100%" if i == 0 else f"{int(round(90 * kb))}%"
            d.text((x1, y - 62), pct, font=f, fill=col + (int(255 * ka),), anchor="ra")
    if sc == 3:              # gravity arrow pointing down to Earth
        k = ease((t - 0.2) / 0.5); y0 = 760 + 40 * ease(t / L)
        arrow(d, (540, y0), (540, y0 + 260 * k), MAG, k, 12, 40)
        txt(d, 600, y0 + 140, "g", B.font(80, "ExtraBold"), MAG, k, "lm")
    if sc == 4:              # speed counter (finishes within 0.8 s) + streaks
        k = ease(t / 0.8); v = int(round(28000 * k / 100.0) * 100)
        num = f"{v:,}".replace(",", " ")
        txt(d, 540, 1210, num, B.font(150, "ExtraBold"), acc, 1.0)
        txt(d, 540, 1330, lb["kmh"], B.font(60, "ExtraBold"), (255, 255, 255), 1.0)
        r = np.random.default_rng(int(t * 30))
        for _ in range(14):
            y = r.uniform(280, 1000); x = r.uniform(-100, 1000); ln = r.uniform(80, 260)
            d.line([(x, y), (x + ln, y)], fill=(200, 225, 255, int(r.uniform(40, 120))), width=2)
    if sc == 5:              # fall arrow + sideways arrow + curved path
        th = orbit_th(t, L); sx, sy = OCX + OR_ * math.cos(th), OCY - OR_ * math.sin(th)
        k1 = ease((t - 0.2) / 0.4); k2 = ease((t - 0.8) / 0.4)
        ux, uy = (OCX - sx) / OR_, (OCY - sy) / OR_           # toward Earth centre
        tx, ty = math.sin(th), math.cos(th)                    # direction of motion (th decreasing)
        arrow(d, (sx + ux * 40, sy + uy * 40), (sx + ux * (40 + 150 * k1), sy + uy * (40 + 150 * k1)), MAG, k1, 10, 34)
        arrow(d, (sx + tx * 70, sy + ty * 70), (sx + tx * (70 + 190 * k2), sy + ty * (70 + 190 * k2)), (255, 255, 255), k2, 10, 34)
        fs = B.font(44, "ExtraBold")
        txt(d, sx + ux * 120 + 30, sy + uy * 120, lb["fall"], fs, MAG, k1, "lm")
        txt(d, min(sx + tx * 170, 700), sy + ty * 170 - 70, lb["fly"], fs, (255, 255, 255), k2, "mm")
    return im

def caption(im, lines, t, acc, instant=False):
    """centred, dark rounded box in the lower-middle; line 1 white, line 2 accent (big)"""
    lines = [l for l in lines if l]
    d = ImageDraw.Draw(im, "RGBA"); maxw = 760; cx = 510
    sizes = []
    for i, ln in enumerate(lines):
        s = 112 if (i == len(lines) - 1 and len(lines) > 1) else 70
        while d.textlength(ln, font=B.font(s, "ExtraBold")) > maxw: s -= 3
        sizes.append(s)
    htot = sum(int(s * 1.18) for s in sizes)
    yb = 1430 - 40 if len(lines) > 1 else 1250; y0 = yb - htot - 40
    if len(lines) == 1: y0, yb = 1000, 1000 + htot + 40
    kb = 1.0 if instant else ease(t / 0.22)
    hw = (max(d.textlength(ln, font=B.font(s, "ExtraBold")) for ln, s in zip(lines, sizes)) / 2 + 50) * (0.6 + 0.4 * kb)
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rounded_rectangle([cx - hw, y0, cx + hw, yb], 34, fill=(6, 10, 22, int(185 * kb)))
    od.rounded_rectangle([cx - hw, y0, cx + hw, y0 + 8], 4, fill=acc + (int(255 * kb),))
    im = Image.alpha_composite(im, ov); d = ImageDraw.Draw(im, "RGBA")
    yy = y0 + 30
    for i, ln in enumerate(lines):
        a = 1.0 if instant else ease((t - 0.06 * i) / 0.25)
        f = B.font(sizes[i], "ExtraBold"); h = int(sizes[i] * 1.18)
        col = acc if (i == len(lines) - 1 and len(lines) > 1) else (255, 255, 255)
        txt(d, cx, yy + h / 2 + (1 - a) * 20, ln, f, col, a, "mm")
        yy += h
    return im

def compose(sc, bg, lang, t, acc):
    im = Image.fromarray(bg).convert("RGBA")
    if sc == 4:   # speed: caption on top-ish box, counter below it
        im = caption(im, TXT[lang][sc], t, acc)
        return overlay(im, sc, lang, t, acc)
    im = overlay(im, sc, lang, t, acc)
    return caption(im, TXT[lang][sc], t, acc, instant=(sc == 0))

if PREVIEW:
    shots = [(0, 0.0), (1, 0.8), (2, 2.4), (3, 1.8), (4, 1.5), (5, 2.5), (6, 1.5), (0, 2.5)]
    ims = []
    for j, (sc, t) in enumerate(shots):
        lang = "ru" if j % 2 == 0 else "en"
        im = compose(sc, bg_frame(sc, t, BGD[sc]), lang, t, B.THEMES[lang]["acc"])
        im.convert("RGB").save(f"{outdir}/prev_{j}.jpg", quality=90)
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
    bed = music.make_track(total + 0.1, seed=117, style="space")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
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
