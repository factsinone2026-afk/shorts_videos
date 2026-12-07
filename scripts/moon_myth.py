"""Short 'Is the far side of the Moon always dark?' (myth-buster) — procedural 3D Moon/Earth (moon_globe.py):
orbit diagram with the Sun, camera swing around the Moon at new moon, near vs far side, crescent + Earth, branded outro, loop bridge.
New layout vs earlier videos: lower-third, left-aligned captions with an accent bar; the object fills the upper 2/3.
Background frames are rendered once (length = longer language per scene) and reused for RU and EN.
usage: python3 moon_myth.py <outdir>      (PREVIEW=1 -> contact sheet of stills only)
Fact sources: NASA StarChild 'The Dark Side of the Moon'; BBC Sky at Night 'Dark side of the Moon? There's no such thing'.
"""
import sys, os, subprocess, math, numpy as np, soundfile as sf, scipy.signal as ss, cv2
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B, music, moon_globe as G
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30
PREVIEW = os.environ.get("PREVIEW")

VOICE = {
 "ru": ["Обратная сторона Луны всегда тёмная?",
        "Это миф. Луна всегда повёрнута к Земле одной стороной.",
        "Поэтому вторую мы не видим. Но Солнце освещает её так же, как ближнюю.",
        "В новолуние, когда Луна для нас тёмная, её обратная сторона вся залита солнцем.",
        "И выглядит она иначе: на ней почти нет тёмных пятен — лунных морей.",
        "Про что сделать следующий ролик? Пиши тему в комментариях.",
        "Подпишись — новый факт каждый день.",
        "А теперь вопрос:"],
 "en": ["Is the dark side of the Moon really dark?",
        "It's a myth. The Moon always shows Earth the same face.",
        "So we never see the other side. But the Sun lights it just like the near side.",
        "At new moon, when the Moon looks dark to us, its far side is in full sunlight.",
        "And it looks different: almost none of those dark patches, the lunar seas.",
        "What should my next video be about? Drop a topic in the comments.",
        "Follow for a new fact every day.",
        "Now tell me:"],
}
TXT = {
 "ru": [["ОБРАТНАЯ СТОРОНА", "ЛУНЫ ТЁМНАЯ?"], ["ЭТО МИФ", "К НАМ ВСЕГДА", "ОДНА СТОРОНА"], ["НО СОЛНЦЕ СВЕТИТ", "НА ОБЕ СТОРОНЫ"],
        ["В НОВОЛУНИЕ", "ОНА ВСЯ НА СОЛНЦЕ"], ["А ЕЩЁ НА НЕЙ", "ПОЧТИ НЕТ «МОРЕЙ»"], ["ПРО ЧТО СЛЕДУЮЩИЙ", "РОЛИК? ПИШИ ТЕМУ"]],
 "en": [["IS THE DARK SIDE", "OF THE MOON", "REALLY DARK?"], ["IT'S A MYTH", "SAME FACE", "TO EARTH"], ["BUT THE SUN LIGHTS", "BOTH SIDES"],
        ["AT NEW MOON", "IT'S ALL SUNLIT"], ["AND IT HAS ALMOST", "NO DARK \"SEAS\""], ["WHAT SHOULD BE", "NEXT? DROP A TOPIC"]],
}
LABELS = {"ru": ("БЛИЖНЯЯ", "ОБРАТНАЯ"), "en": ("NEAR SIDE", "FAR SIDE")}
NSC = 6           # 3D scenes; 6 = outro, 7 = loop bridge
SR = 44100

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
        a = tts.generate(line, sid=sid, speed=1.05 if lang == "ru" else 1.07)
        s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]; out.append(s[max(0, nz[0] - 600): nz[-1] + 600])
    return out

if PREVIEW:
    D = {l: [3.0, 3.6, 4.2, 4.2, 3.6, 3.2, 2.4, 1.0] for l in ("ru", "en")}
else:
    CLIPS = {l: voices(l) for l in ("ru", "en")}
    LEAD = 0.08
    def durs(lang):
        ds = []
        for i, s in enumerate(CLIPS[lang]):
            d = LEAD + len(s) / SR + (0.05 if i == 7 else 0.3)
            if i < 7: d = max(2.2, d)
            ds.append(d)
        return ds
    D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(NSC)]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
STAR = G.stars(W, H, seed=8)
def sky(t, drift=(0, 0), k=0.55):
    if drift == (0, 0): return STAR * k
    dx, dy = int(drift[0] * t) % W, int(drift[1] * t) % H
    return np.roll(STAR, (dy, dx), (0, 1)) * k

SUN = np.array([-1.0, 0.0, 0.0])          # world direction toward the Sun (Sun far to the left / -x)

def project(p, view, cx, cy, s):
    return cx + s * (p @ view[0]), cy - s * (p @ view[1]), p @ view[2]

def orbit_scene(t, L, sc):
    """top-down-ish orbit: Earth at the origin, Moon tidally locked (front = toward Earth), Sun to the left."""
    if sc == 1:
        k = t / L; elev = math.radians(62 - 6 * k); yaw = math.radians(-8 + 6 * k)
        th = math.radians(-35 + 95 * k); s = 300; cx, cy = 560, 690
    else:
        k = t / L; elev = math.radians(40 - 14 * ease(k)); yaw = math.radians(-2 + 10 * k)
        th = math.radians(60 + 120 * ease(k)); s = 320 + 40 * k; cx, cy = 600, 700
    view = G.view_basis(elev, yaw)
    img = sky(t, (-8, 0))
    # Sun glow at the left edge (direction -x projected)
    sx = cx + 1400 * (SUN @ view[0]); sy = cy - 1400 * (SUN @ view[1])
    img = img + G.sun_glow(W, H, max(-200, sx), sy, 70) * 0.45
    # orbit ring (dotted ellipse)
    ring = np.zeros((H, W), np.float32)
    for a in np.linspace(0, 2 * math.pi, 140, endpoint=False):
        x, y, _ = project(np.array([math.cos(a), 0, -math.sin(a)]), view, cx, cy, s)
        cv2.circle(ring, (int(x), int(y)), 3, 1.0, -1, cv2.LINE_AA)
    img = img + ring[..., None] * np.array([0.35, 0.38, 0.45])
    mp = np.array([math.cos(th), 0, -math.sin(th)])
    mx, my, mz = project(mp, view, cx, cy, s)
    ebody = G.spin(G.frame_basis((0, 0, 1)), 0.4 * t + sc)
    mbody = G.frame_basis(-mp)
    # sun rays: faint horizontal beams from the left
    order = [("earth", cx, cy, 110, ebody, 0), ("moon", mx, my, 84, mbody, mz)]
    order.sort(key=lambda o: o[5])
    for kind, x, y, R, body, _ in order:
        G.sphere(img, x, y, R, body, view, SUN, kind=kind, amb=0.02)
    # white pointer on the Moon's near side -> shows it always faces Earth
    dx, dy = cx - mx, cy - my; dn = math.hypot(dx, dy) + 1e-6; ux, uy = dx / dn, dy / dn
    tip = (mx + ux * 128, my + uy * 128); b0 = (mx + ux * 96, my + uy * 96)
    pts = np.array([tip, (b0[0] - uy * 13, b0[1] + ux * 13), (b0[0] + uy * 13, b0[1] - ux * 13)], np.int32)
    ptr = np.zeros((H, W), np.float32); cv2.fillPoly(ptr, [pts], 1.0, cv2.LINE_AA)
    img = img * (1 - ptr[..., None]) + ptr[..., None] * 1.6
    return G.post(img, bloom=0.5, exposure=0.85, seed=int(t * 30) + sc * 999)

def swing_scene(t, L):
    """new moon: start on the Earth side (dark disc, Sun corona behind), swing round to the fully lit far side."""
    k = ease((t - 0.3) / (L - 0.9)); yaw = math.radians(90 - 178 * k); elev = math.radians(8 + 6 * k)
    view = G.view_basis(elev, yaw)
    body = G.frame_basis((1, 0, 0))                       # Moon at -x of Earth, near side faces +x (Earth)
    R = 400 + 60 * t / L; cx, cy = 540, 680
    img = sky(t, (6, 0))
    SUNS = np.array([-1.0, 0.22, 0.12]); SUNS /= np.linalg.norm(SUNS)
    sd = SUNS @ view[2]
    if sd < -0.2:                                        # Sun behind the Moon, a little above -> glare at the top
        sx = cx + 1500 * (SUNS @ view[0]); sy = cy - 1500 * (SUNS @ view[1])
        img = img + G.sun_glow(W, H, sx, max(-150, sy), 110) * min(1, (-sd - 0.2) * 2) * 0.55
    e_dir = np.array([1.0, 0, 0])                         # Earth far behind (+x)
    ed = e_dir @ view[2]
    if ed < -0.5:                                        # Earth visible behind the Moon at the end
        ex = 860 + 30 * (e_dir @ view[0]); ey = 230
        G.sphere(img, ex, ey, 46, G.frame_basis((0, 0, 1)), view, SUNS, kind="earth", amb=0.01)
    G.sphere(img, cx, cy, R, body, view, SUNS, kind="moon", amb=0.004, earthshine=(1, 0, 0))
    return G.post(img, bloom=0.7, exposure=0.85, seed=int(t * 30) + 3999)

def twin_scene(t, L, lang):
    view = G.view_basis(0.05 * math.sin(t * 0.8), 0)
    img = sky(t, (0, 4))
    light = (-0.45, 0.25, 1.0)
    a = 0.25 * math.sin(t * 0.6)
    G.sphere(img, 285, 700, 235, G.spin(G.frame_basis((0, 0, 1)), a), view, light)
    G.sphere(img, 795, 700, 235, G.spin(G.frame_basis((0, 0, -1)), -a), view, light)
    return G.post(img, bloom=0.4, exposure=0.8, seed=int(t * 30) + 4999)

def crescent_scene(t, L):
    view = G.view_basis(0.0, 0)
    img = sky(t, (-5, 0))
    rot = 0.06 * t
    light = (math.cos(2.25 + rot * 0.2), 0.12, math.sin(2.25 + rot * 0.2) * -1)   # mostly from behind-left
    G.sphere(img, 250 + 18 * t, 250 + 8 * t, 80, G.spin(G.frame_basis((0, 0, 1)), t * 0.5), view, light, kind="earth")
    G.sphere(img, 540, 760 + 15 * t, 520, G.spin(G.frame_basis((0, 0, 1)), 0.4 + rot), view, light, amb=0.004, earthshine=(0.2, 0.3, 1))
    return G.post(img, bloom=0.8, exposure=0.95, seed=int(t * 30) + 5999)

def hook_scene(t, L):
    view = G.view_basis(0, 0)
    img = sky(t, (-4, 0))
    R = 470 + 14 * t; light = (1.0, 0.15, 0.12 + 0.03 * t)
    G.sphere(img, 540, 650, R, G.spin(G.frame_basis((0, 0, 1)), -0.9 + 0.07 * t), view, light, amb=0.006, earthshine=(-0.3, 0, 1))
    return G.post(img, bloom=0.6, exposure=0.85, seed=int(t * 30))

def bg_frame(sc, t, L, lang="ru"):
    if sc == 0: return hook_scene(t, L)
    if sc in (1, 2): return orbit_scene(t, L, sc)
    if sc == 3: return swing_scene(t, L)
    if sc == 4: return twin_scene(t, L, lang)
    return crescent_scene(t, L)

# ---------------------------------------------------------------- captions (lower third, left aligned)
SHADE = None
def lower_shade(im):
    global SHADE
    if SHADE is None:
        y = np.arange(H)[:, None]; a = np.clip((y - 1020) / 160, 0, 1) * np.clip((1560 - y) / 120, 0, 1) * 150
        SHADE = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), np.repeat(a, W, 1).astype(np.uint8)]), "RGBA")
    return Image.alpha_composite(im, SHADE)

def caption(im, lines, t, acc, instant=False, y0=1150):
    im = lower_shade(im); d = ImageDraw.Draw(im, "RGBA"); y0 -= 70 * (len(lines) - 2)
    sizes = (76, 92); yy = y0; x0 = 92; maxw = 830
    a0 = 1.0 if instant else ease(t / 0.25)
    bh = 76 * 1.25 + 92 * 1.25 * (len(lines) - 1) - 20
    d.rounded_rectangle([58, y0 + 6, 68, y0 + 6 + int(bh * a0)], 5, fill=acc + (int(255 * a0),))
    for i, ln in enumerate(lines):
        a = 1.0 if instant else ease((t - 0.08 * i) / 0.3)
        s = sizes[min(i, 1)]
        while d.textlength(ln, font=B.font(s, "ExtraBold")) > maxw: s -= 3
        f = B.font(s, "ExtraBold"); col = (255, 255, 255) if i == 0 else acc
        xo = x0 - (1 - a) * 40
        d.text((xo + 3, yy + 5), ln, font=f, fill=(0, 0, 0, int(150 * a)))
        d.text((xo, yy), ln, font=f, fill=col + (int(255 * a),))
        yy += int(sizes[min(i, 1)] * 1.25)
    return im

def twin_labels(im, lang, t, acc):
    d = ImageDraw.Draw(im, "RGBA"); f = B.font(52, "ExtraBold"); k = ease(t / 0.3)
    for (lbl, x, col) in ((LABELS[lang][0], 285, (230, 232, 240)), (LABELS[lang][1], 795, acc)):
        w = d.textlength(lbl, font=f)
        d.text((x - w / 2 + 2, 380 + 4), lbl, font=f, fill=(0, 0, 0, int(160 * k)))
        d.text((x - w / 2, 380), lbl, font=f, fill=col + (int(255 * k),))
    return im

def compose(sc, bg, lang, t, acc):
    im = Image.fromarray(bg).convert("RGBA")
    if sc == 4: im = twin_labels(im, lang, t, acc)
    return caption(im, TXT[lang][sc], t, acc, instant=(sc == 0))

if PREVIEW:
    shots = [(0, 0.0), (1, 1.5), (2, 3.5), (3, 0.5), (3, 2.0), (3, 3.9), (4, 1.5), (5, 1.5)]
    ims = []
    for sc, t in shots:
        lang = "ru" if len(ims) % 2 == 0 else "en"
        im = compose(sc, bg_frame(sc, t, BGD[sc], lang), lang, t + 1, B.THEMES[lang]["acc"])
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

import glob
NF = [len(glob.glob(f"{FR}/s{sc}_*.jpg")) for sc in range(NSC)]   # TTS lengths vary run to run: clamp to rendered frames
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
            elif sc == 6:
                im = outro_frame(t, lang)
            else:
                if f == 0: last = outro_frame(ds[6], lang)
                k = ease((f + 1) / n)
                im = Image.blend(last, ff, k) if f < n - 1 else ff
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
    bed = music.make_track(total + 0.1, seed=58, style="lofi")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.4 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
    mix = np.tanh((voice + bed * 0.42 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/MoonFarSide_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
