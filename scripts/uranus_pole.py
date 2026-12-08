"""Short 'The Sun doesn't set for 42 years' — the poles of Uranus (axis tilt ~98 deg, year ~84 Earth years).
Procedural 3D Uranus with rings (uranus3d.py). New layout vs earlier videos: centred captions in the TOP third,
object in the middle; cyan/navy palette; 'space' music seed 71.
usage: python3 uranus_pole.py <outdir>      (PREVIEW=1 -> contact sheet of stills only)
Fact sources: NASA Science 'Uranus: Facts' (tilt 97.77 deg, orbit ~84 Earth years, 21-year winter around solstice);
timeanddate.com 'Uranus: The Sideways Planet' (solstices every 42 years; hemisphere in permanent sunlight / darkness).
Pole: the Sun is above the horizon for half the orbit = ~42 years, then below it for ~42 years.
"""
import sys, os, subprocess, math, glob, numpy as np, soundfile as sf, scipy.signal as ss, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B, music, moon_globe as G, uranus3d as U
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30
PREVIEW = os.environ.get("PREVIEW")
NAME = "UranusPole"

VOICE = {
 "ru": ["Есть место, где Солнце не заходит сорок два года.",
        "Это полюс Урана. Планета лежит на боку: её ось наклонена на девяносто восемь градусов.",
        "Вокруг Солнца Уран летит восемьдесят четыре земных года.",
        "Полпути полюс повёрнут к Солнцу: сорок два года длится день.",
        "А потом сорок два года — ночь.",
        "Родился на полюсе — за всю жизнь увидишь максимум один рассвет.",
        "А ты выдержал бы сорок два года ночи? Пиши в комментариях.",
        "Подпишись — новый факт каждый день.",
        "И запомни:"],
 "en": ["There's a place where the Sun doesn't set for forty-two years.",
        "It's the pole of Uranus. The planet lies on its side, tilted ninety-eight degrees.",
        "One trip around the Sun takes eighty-four Earth years.",
        "For half of that, the pole faces the Sun: forty-two years of daylight.",
        "Then, forty-two years of night.",
        "Born at the pole? You'd see one sunrise in your whole life, at most.",
        "Could you handle forty-two years of darkness? Tell me in the comments.",
        "Follow for a new fact every day.",
        "And remember,"],
}
TXT = {
 "ru": [["СОЛНЦЕ НЕ ЗАХОДИТ", "42 ГОДА"], ["УРАН", "ЛЕЖИТ НА БОКУ"], ["ГОД НА УРАНЕ", "84 НАШИХ ГОДА"],
        ["НА ПОЛЮСЕ", "42 ГОДА ДЕНЬ"], ["А ПОТОМ", "42 ГОДА НОЧЬ"], ["ЗА ВСЮ ЖИЗНЬ", "ОДИН РАССВЕТ"], ["ВЫДЕРЖАЛ БЫ", "42 ГОДА НОЧИ?"]],
 "en": [["THE SUN DOESN'T SET", "FOR 42 YEARS"], ["URANUS", "LIES ON ITS SIDE"], ["ONE URANUS YEAR", "= 84 EARTH YEARS"],
        ["AT THE POLE", "42 YEARS OF DAY"], ["THEN", "42 YEARS OF NIGHT"], ["ONE SUNRISE", "IN A LIFETIME"], ["COULD YOU HANDLE", "42 YEARS OF NIGHT?"]],
}
POLE = {"ru": "ПОЛЮС", "en": "POLE"}
NSC = 7           # 3D scenes; 7 = outro, 8 = loop bridge
SR = 44100
DAY, NIGHT = (255, 196, 90), (120, 170, 255)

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
    D = {l: [2.8, 4.5, 3.2, 3.6, 2.4, 3.8, 3.6, 2.4, 1.0] for l in ("ru", "en")}
else:
    CLIPS = {l: voices(l) for l in ("ru", "en")}
    LEAD = 0.08
    def durs(lang):
        ds = []
        for i, s in enumerate(CLIPS[lang]):
            d = LEAD + len(s) / SR + (0.05 if i == 8 else 0.25)
            if i < 8: d = max(2.2, d)
            ds.append(d)
        return ds
    D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(NSC)]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
STAR = G.stars(W, H, seed=19)
NEB = None
def sky(t, drift=(0, 0), k=0.5):
    global NEB
    if NEB is None:   # faint teal/violet nebula wash (new palette)
        r = np.random.default_rng(4); g = r.random((12, 7)).astype(np.float32)
        a = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC); a = np.clip(a - 0.45, 0, 1)
        NEB = a[..., None] * np.array([0.010, 0.030, 0.045], np.float32) + np.array([0.004, 0.006, 0.014], np.float32)
    dx, dy = int(drift[0] * t) % W, int(drift[1] * t) % H
    s = np.roll(STAR, (dy, dx), (0, 1)) if (dx or dy) else STAR
    return s * k + NEB

TILT = math.radians(97.77)
N = np.array([math.sin(TILT), math.cos(TILT), 0.0])          # spin axis (north) — nearly in the orbit plane, pointing +x

def scr(p, view, cx, cy, R):
    return cx + R * (p @ view[0]), cy - R * (p @ view[1]), p @ view[2]

def sun_at(img, view, L, cx, cy, dist=1500, r=80, k=0.5):
    sx, sy, sz = scr(np.asarray(L, float) / np.linalg.norm(L), view, cx, cy, dist)
    if sz > -0.3: img += G.sun_glow(W, H, sx, sy, r) * k
    return img

def pin(im_arr, x, y, col, t):
    """glowing pole marker drawn into the float frame"""
    m = np.zeros((H, W), np.float32)
    cv2.circle(m, (int(x), int(y)), 9, 1.0, -1, cv2.LINE_AA)
    ring = np.zeros((H, W), np.float32); rr = 16 + 10 * (t * 1.3 % 1)
    cv2.circle(ring, (int(x), int(y)), int(rr), 1.0, 3, cv2.LINE_AA)
    c = np.array(col, np.float32) / 255 * 1.5
    im_arr += m[..., None] * c + ring[..., None] * c * (1 - (t * 1.3 % 1)) * 0.8

# ---------------------------------------------------------------- scenes
def hook_scene(t, L):          # looking down the sunlit pole: bull's-eye planet with concentric rings
    yaw = math.radians(72 + 4 * t / L); elev = math.radians(14 - 3 * t / L)
    view = G.view_basis(elev, yaw); R = 235 + 22 * ease(t / L)
    light = N + np.array([0.15, 0.35, 0.45])
    img = sky(t, (-6, 0)); cx, cy = 540, 1000
    img = sun_at(img, view, light, cx, cy, 900, 70, 0.45)
    U.planet(img, cx, cy, R, N, view, light)
    px, py, pz = scr(N, view, cx, cy, R * 0.98)
    if pz > 0: pin(img, px, py, DAY, t)
    return G.post(img, bloom=0.6, exposure=0.95, seed=int(t * 30))

def side_scene(t, L, lang=None):  # side view: axis lies almost in the orbit plane
    view = G.view_basis(math.radians(4), math.radians(-6 + 8 * t / L))
    light = np.array([-0.55, 0.2, 0.85]); R = 255; cx, cy = 540, 1000
    img = sky(t, (0, 5))
    img = sun_at(img, view, light, cx, cy, 1200, 60, 0.35)
    U.planet(img, cx, cy, R, N, view, light, ring_gain=1.0)
    return G.post(img, bloom=0.5, exposure=0.95, seed=int(t * 30) + 999)

def side_overlay(im, t, acc, view_t, L):
    """axis line (dashed, accent) vs the orbit normal (white) + angle label — drawn as vectors on top"""
    view = G.view_basis(math.radians(4), math.radians(-6 + 8 * view_t / L)); cx, cy, R = 540, 1000, 255
    d = ImageDraw.Draw(im, "RGBA"); k = ease((t - 0.4) / 0.6)
    if k <= 0: return im
    ax, ay, _ = scr(N, view, cx, cy, 1.55 * R * k); bx, by, _ = scr(-N, view, cx, cy, 1.55 * R * k)
    for i in range(16):
        f0, f1 = i / 16, (i + 0.55) / 16
        d.line([(bx + (ax - bx) * f0, by + (ay - by) * f0), (bx + (ax - bx) * f1, by + (ay - by) * f1)], fill=acc + (255,), width=7)
    up = np.array([0, 1.0, 0])
    ux, uy, _ = scr(up, view, cx, cy, 1.25 * R * k); dx_, dy_, _ = scr(-up, view, cx, cy, 1.25 * R * k)
    d.line([(dx_, dy_), (ux, uy)], fill=(255, 255, 255, int(150 * k)), width=4)
    # arc between up and the axis
    a0 = math.degrees(math.atan2(-(uy - cy), ux - cx)); a1 = math.degrees(math.atan2(-(ay - cy), ax - cx))
    rr = 150
    d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start=-a0, end=-a1 if -a1 > -a0 else -a1 + 360, fill=(255, 255, 255, int(230 * k)), width=5)
    f = B.font(64, "ExtraBold"); txt = "98°"
    d.text((cx + 120 + 3, cy - 250 + 4), txt, font=f, fill=(0, 0, 0, int(170 * k)))
    d.text((cx + 120, cy - 250), txt, font=f, fill=(255, 255, 255, int(255 * k)))
    return im

def orbit_scene(t, L):          # top-down orbit: axis keeps its direction, pole lit then dark
    view = G.view_basis(math.radians(62), math.radians(-4)); cx, cy = 540, 1010; s = 360
    img = sky(t, (-4, 0))
    img += G.sun_glow(W, H, cx, cy, 55) * 0.6
    ring = np.zeros((H, W), np.float32)
    for a in np.linspace(0, 2 * math.pi, 120, endpoint=False):
        x, y, _ = scr(np.array([math.cos(a), 0, -math.sin(a)]), view, cx, cy, s)
        cv2.circle(ring, (int(x), int(y)), 3, 1.0, -1, cv2.LINE_AA)
    img += ring[..., None] * np.array([0.25, 0.4, 0.45])
    th = math.radians(150 - 140 * ease(t / L))
    p = np.array([math.cos(th), 0, -math.sin(th)])
    x, y, _ = scr(p, view, cx, cy, s)
    U.planet(img, x, y, 62, N, view, -p, ring_gain=1.05)
    px, py, pz = scr(N, view, x, y, 62 * 0.98)
    if pz > -0.2: pin(img, px, py, DAY if (N @ -p) > 0 else NIGHT, t)
    return G.post(img, bloom=0.6, exposure=1.0, seed=int(t * 30) + 1999)

def pole_scene(t, L, day):      # pole in endless day / endless night
    yaw = math.radians(48 + 10 * t / L); elev = math.radians(18)
    view = G.view_basis(elev, yaw); cx, cy, R = 540, 1010, 300
    light = N + np.array([0.0, 0.15, 0.25]) if day else -N + np.array([0.0, 0.1, -0.1])
    img = sky(t, (5, 0) if day else (-5, 0))
    if not day: img = sun_at(img, view, light, cx, cy, 1000, 75, 0.5)
    U.planet(img, cx, cy, R, N, view, light)
    px, py, pz = scr(N, view, cx, cy, R * 0.98)
    if pz > 0: pin(img, px, py, DAY if day else NIGHT, t)
    return G.post(img, bloom=0.6, exposure=0.95, seed=int(t * 30) + (2999 if day else 3999))

def sunrise_scene(t, L):        # the one sunrise: Sun creeping over the limb of a huge Uranus
    view = G.view_basis(0, 0); R = 1500; cx, cy = 540, 2470 - 10 * t
    k = ease(t / L)
    light = np.array([0.0, 0.10 + 0.25 * k, -1.0])
    img = sky(t, (-3, 0))
    sx, sy = 540, 1000 - 150 * k
    img += G.sun_glow(W, H, sx, sy, 55 + 25 * k) * (0.35 + 0.45 * k)
    U.planet(img, cx, cy, R, N * 0 + np.array([0, 0, 1.0]), view, light, rings=False)
    return G.post(img, bloom=0.9, exposure=1.0, seed=int(t * 30) + 4999)

def cta_scene(t, L):            # pulled back: crescent Uranus with rings
    view = G.view_basis(math.radians(22), math.radians(25 + 10 * t / L)); cx, cy, R = 540, 1010, 230
    light = np.array([-0.9, 0.2, -0.45])
    img = sky(t, (0, -4))
    U.planet(img, cx, cy, R, N, view, light, ring_gain=1.1)
    return G.post(img, bloom=0.7, exposure=1.1, seed=int(t * 30) + 5999)

def bg_frame(sc, t, L):
    return [hook_scene, side_scene, orbit_scene, lambda t, L: pole_scene(t, L, True), lambda t, L: pole_scene(t, L, False),
            sunrise_scene, cta_scene][sc](t, L)

# ---------------------------------------------------------------- captions (top third, centred)
SHADE = None
def top_shade(im):
    global SHADE
    if SHADE is None:
        y = np.arange(H)[:, None]; a = np.clip((640 - y) / 300, 0, 1) * 150
        SHADE = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), np.repeat(a, W, 1).astype(np.uint8)]), "RGBA")
    return Image.alpha_composite(im, SHADE)

def caption(im, lines, t, acc, sc, instant=False):
    im = top_shade(im); d = ImageDraw.Draw(im, "RGBA")
    second = DAY if sc == 3 else NIGHT if sc == 4 else acc
    yy = 250; maxw = 900
    for i, ln in enumerate(lines):
        a = 1.0 if instant else ease((t - 0.1 * i) / 0.28)
        s = 66 if i == 0 else 118
        while d.textlength(ln, font=B.font(s, "ExtraBold")) > maxw: s -= 3
        f = B.font(s, "ExtraBold"); w = d.textlength(ln, font=f)
        sc_ = 0.85 + 0.15 * a; x = 540 - w / 2; yo = yy + (1 - a) * 25
        col = (255, 255, 255) if i == 0 else second
        d.text((x + 4, yo + 6), ln, font=f, fill=(0, 0, 0, int(170 * a)))
        d.text((x, yo), ln, font=f, fill=col + (int(255 * a),))
        yy += int((66 if i == 0 else 118) * 1.22)
    return im

def pole_label(im, lang, t, sc, L):
    """label next to the pole pin in the day/night scenes"""
    if sc not in (3, 4): return im
    yaw = math.radians(48 + 10 * t / L); view = G.view_basis(math.radians(18), yaw)
    px, py, _ = scr(N, view, 540, 1010, 300 * 0.98)
    d = ImageDraw.Draw(im, "RGBA"); f = B.font(44, "ExtraBold"); k = ease((t - 0.3) / 0.3)
    col = DAY if sc == 3 else NIGHT
    tx, ty = px - d.textlength(POLE[lang], font=f) - 40, py - 80
    d.line([(px - 14, py - 14), (tx + d.textlength(POLE[lang], font=f) + 6, ty + 50)], fill=col + (int(220 * k),), width=4)
    d.text((tx + 3, ty + 4), POLE[lang], font=f, fill=(0, 0, 0, int(170 * k)))
    d.text((tx, ty), POLE[lang], font=f, fill=col + (int(255 * k),))
    return im

def compose(sc, bg, lang, t, acc):
    im = Image.fromarray(bg).convert("RGBA")
    if sc == 1: im = side_overlay(im, t, acc, t, BGD[1])
    im = pole_label(im, lang, t, sc, BGD[sc])
    return caption(im, TXT[lang][sc], t, acc, sc, instant=(sc == 0))

if PREVIEW:
    shots = [(0, 0.0), (1, 2.5), (2, 0.4), (2, 2.8), (3, 2.0), (4, 1.5), (5, 2.5), (6, 1.5)]
    ims = []
    for j, (sc, t) in enumerate(shots):
        lang = "ru" if j % 2 == 0 else "en"
        tt = t if sc == 0 else t + 1
        im = compose(sc, bg_frame(sc, t, BGD[sc]), lang, tt, B.THEMES[lang]["acc"])
        im.convert("RGB").save(f"{outdir}/prev_{sc}_{t}.jpg", quality=90)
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
    bed = music.make_track(total + 0.1, seed=71, style="space")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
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
