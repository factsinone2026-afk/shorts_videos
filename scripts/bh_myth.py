"""Short 'A black hole is a vacuum cleaner? Myth' — ray-traced Schwarzschild black hole (bh3d.py) with lensed accretion disk, Sun collapsing into a black hole, Earth orbit, frozen Earth.
Background frames are rendered once (length = longest language) and reused for RU and EN; text/voice per language.
usage: python3 bh_myth.py <outdir>
"""
import sys, os, subprocess, math, numpy as np, soundfile as sf, scipy.signal as ss, cv2
import sherpa_onnx as so
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B, music, mars3d as M
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30; RW, RH = 540, 960

VOICE = {
 "ru": ["Чёрная дыра засасывает всё вокруг, как пылесос?",
        "Это миф. Она притягивает так же, как любая звезда той же массы.",
        "Если бы Солнце вдруг стало чёрной дырой, Земля продолжила бы лететь по той же орбите.",
        "А сама чёрная дыра была бы крошечной — всего около шести километров в поперечнике.",
        "Вот только светить стало бы нечему: на Земле стало бы темно и очень холодно.",
        "Про что сделать следующий ролик? Пиши тему в комментариях.",
        "А теперь вопрос:"],
 "en": ["Does a black hole suck in everything around it, like a vacuum cleaner?",
        "That's a myth. It pulls just like any star with the same mass.",
        "If the Sun suddenly became a black hole, Earth would keep flying on the same orbit.",
        "And that black hole would be tiny, only about six kilometers across.",
        "The catch? With no sunlight, Earth would turn dark and freezing cold.",
        "What should my next video be about? Tell me in the comments.",
        "Now tell me:"],
}
TXT = {
 "ru": [["ЧЁРНАЯ ДЫРА —", "ПЫЛЕСОС?"], ["ЭТО", "МИФ"], ["ЗЕМЛЯ ОСТАЛАСЬ БЫ", "НА ОРБИТЕ"],
        ["РАЗМЕР — ВСЕГО", "6 КМ"], ["НО СТАЛО БЫ", "ТЕМНО И ХОЛОДНО"], ["ПРО ЧТО", "СЛЕДУЮЩИЙ РОЛИК?"]],
 "en": [["A BLACK HOLE —", "A VACUUM CLEANER?"], ["THAT'S", "A MYTH"], ["EARTH WOULD STAY", "IN ORBIT"],
        ["ONLY", "6 KM ACROSS"], ["BUT IT WOULD BE", "DARK AND COLD"], ["WHAT SHOULD BE", "NEXT?"]],
}
SR = 44100
def voices(lang):
    if lang == "ru":
        d = f"{MODELS}/vits-piper-ru_RU-ruslan-medium/"
        m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=d + "ru_RU-ruslan-medium.onnx", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=2); sid = 0
    else:
        d = f"{MODELS}/kokoro-en-v0_19/"
        m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=d + "model.onnx", voices=d + "voices.bin", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=2); sid = 6
    tts = so.OfflineTts(so.OfflineTtsConfig(model=m)); out = []
    for line in VOICE[lang]:
        a = tts.generate(line, sid=sid, speed=1.05)
        s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]; out.append(s[max(0, nz[0] - 600): nz[-1] + 600])
    return out
CLIPS = {l: voices(l) for l in ("ru", "en")}
LEAD = 0.1
def durs(lang):
    ds = []
    for i, s in enumerate(CLIPS[lang]):
        tail = 0.06 if i == 6 else 0.35
        d = LEAD + len(s) / SR + tail
        if i < 6: d = max(2.2, d)
        ds.append(d)
    return ds
D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(6)]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- 3D background scenes (render once)
import bh3d as BH
SKYBG = None
def skybg():
    global SKYBG
    if SKYBG is None:
        SKYBG = cv2.resize(BH.render(400, 80, 10, 0, w=RW, h=RH, disk=False), (W, H), interpolation=cv2.INTER_CUBIC)
    return SKYBG
def up(img): return cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
def bg_frame(sc, t, L):
    s = int(t * 30) + sc * 1000; k = t / max(L, 0.1)
    if sc == 0:
        img = BH.render(30 - 1.0 * t, 84, 0 + 2.5 * t, t, w=RW, h=RH)
        return M.post(up(img), bloom=0.9, exposure=1.05, seed=s)
    if sc == 1:
        img = BH.render(46 - 3 * t, 72, 30 + 2 * t, t + 5, w=RW, h=RH)
        return M.post(up(img), bloom=0.9, exposure=1.05, seed=s)
    if sc == 2:
        # the Sun collapses into a tiny black hole; Earth keeps orbiting
        cx, cy = 540, 1150
        bh = up(BH.render(70, 80, 10, 0, w=RW, h=RH, disk=False))
        tc = 0.35 * L
        if t < tc:
            q = t / tc; R = 240 * (1 - q ** 3) + 4
            sr, sa = BH.sun(W, H, cx, cy, R, t)
            img = skybg() * (1 - sa[..., None]) + sr
            if q > 0.85: img += (q - 0.85) / 0.15 * 1.5
        else:
            q = (t - tc) / (L - tc)
            img = bh + max(0.0, 1.5 - q * 12)
        # orbit ellipse + Earth
        ang = 0.2 + 2.2 * k
        ex, ey = cx + 330 * math.cos(ang), cy + 130 * math.sin(ang)
        out = M.post(img, bloom=0.9, exposure=1.05, seed=s)
        im = Image.fromarray(out); d = ImageDraw.Draw(im, "RGBA")
        pts = [(cx + 330 * math.cos(a_), cy + 130 * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 140)]
        for i_ in range(0, 140, 2): d.line([pts[i_], pts[(i_ + 1) % 140]], fill=(255, 255, 255, 70), width=3)
        lit = 1.0 if t < tc else max(0.75, 1 - (t - tc) * 0.3)
        er, ea = BH.sphere(W, H, ex, ey, 62, 0.5 + 0.3 * t, (cx - ex, -(cy - ey), 160) if t < tc else (-0.6, 0.4, 0.7), frozen=0.0)
        arr = np.asarray(im).astype(np.float32) / 255.0
        arr = arr * (1 - ea[..., None]) + np.clip(er * lit, 0, 1) * ea[..., None] * 1.0
        return (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    if sc == 3:
        img = BH.render(17 - 1.2 * t, 86, 20 + 6 * t, 0, w=RW, h=RH, disk=False, fov_deg=60)
        return M.post(up(img), bloom=0.7, exposure=1.35, seed=s)
    if sc == 4:
        er, ea = BH.sphere(W, H, 540, 1180, 430, 0.8 + 0.08 * t, (-0.9, 0.3, 0.35), frozen=min(1.0, 0.35 + 0.7 * k))
        img = skybg() * (1 - ea[..., None]) + er * (0.55 - 0.2 * k)
        return M.post(img, bloom=0.5, exposure=1.0, seed=s)
    img = BH.render(62 - 4 * t, 78 - 1.2 * t, -20 + 3 * t, t + 9, w=RW, h=RH)
    return M.post(up(img), bloom=0.9, exposure=1.05, seed=s)

nb = sum(int(round(d * FPS)) for d in BGD)
if not os.path.exists(f"{FR}/done") and not os.environ.get("PREVIEW"):
    import time; t0 = time.time(); k = 0
    for sc, L in enumerate(BGD):
        for f in range(int(round(L * FPS))):
            fn = f"{FR}/s{sc}_{f:04d}.jpg"
            if not os.path.exists(fn):
                cv2.imwrite(fn, bg_frame(sc, f / FPS, L)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
            k += 1
            if k % 60 == 0: print(f"{k}/{nb} frames, {time.time() - t0:.0f}s", flush=True)
    open(f"{FR}/done", "w").write("ok")

# ---------------------------------------------------------------- text + per-language assembly
def headline(im, lines, t, acc, instant=False, y=210, sizes=(100, 122)):
    d = ImageDraw.Draw(im, "RGBA")
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    items = []
    for i, ln in enumerate(lines):
        a = 1.0 if instant else ease((t - 0.1 * i) / 0.35)
        if a <= 0: continue
        s = sizes[min(i, len(sizes) - 1)]
        while d.textlength(ln, font=B.font(s, "ExtraBold")) > W - 120: s -= 4
        f = B.font(s, "ExtraBold"); w = d.textlength(ln, font=f)
        yy = y + sum(int(sizes[min(j, len(sizes) - 1)] * 1.12) for j in range(i)) + (1 - a) * 30
        col = acc if i == len(lines) - 1 else (255, 255, 255)
        items.append(((W - w) / 2, yy, ln, f, col, a))
        gd.text(((W - w) / 2, yy + 6), ln, font=f, fill=(0, 0, 0, int(200 * a)))
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    im = Image.alpha_composite(im, glow); d = ImageDraw.Draw(im, "RGBA")
    for x, yy, ln, f, col, a in items:
        d.text((x, yy), ln, font=f, fill=col + (int(255 * a),))
    return im

def split_labels(im, lang, t, acc):
    d = ImageDraw.Draw(im, "RGBA"); k = ease(t / 0.4); f = B.font(110, "ExtraBold")
    d.rectangle([0, H // 2 - 3, W, H // 2 + 3], fill=(255, 255, 255, 220))
    for lbl, y, col in ((TXT[lang][4][0], 200, (255, 255, 255)), (TXT[lang][4][1], H // 2 + 170, acc)):
        w = d.textlength(lbl, font=f)
        d.text(((W - w) / 2 + 2, y + 6), lbl, font=f, fill=(0, 0, 0, int(160 * k)))
        d.text(((W - w) / 2, y), lbl, font=f, fill=col + (int(255 * k),))
    return im

def first_frame(lang, acc):
    return headline(Image.open(f"{FR}/s0_0000.jpg").convert("RGBA"), TXT[lang][0], 0, acc, instant=True)

if os.environ.get("PREVIEW"):
    ims = []
    for sc in range(6):
        im = Image.fromarray(bg_frame(sc, 1.2, BGD[sc])).convert("RGBA")
        im = headline(im, TXT["ru"][sc], 1.0, B.THEMES["ru"]["acc"])
        ims.append(np.asarray(im.convert("RGB").resize((360, 640))))
    cv2.imwrite(f"{outdir}/preview.jpg", np.hstack(ims)[..., ::-1]); sys.exit()
for lang in ("ru", "en"):
    acc = B.THEMES[lang]["acc"]; ds = D[lang]; files = []
    for sc, dur in enumerate(ds):
        out = f"{outdir}/{lang}_s{sc}.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-tune", "grain", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        n = int(round(dur * FPS)); ff = first_frame(lang, acc)
        for f in range(n):
            t = f / FPS
            if sc < 6:
                im = Image.open(f"{FR}/s{sc}_{min(f, int(round(BGD[sc] * FPS)) - 1):04d}.jpg").convert("RGBA")
                im = headline(im, TXT[lang][sc], t, acc, instant=(sc == 0))
            else:
                if f == 0: last = headline(Image.open(f"{FR}/s5_{int(round(BGD[5] * FPS)) - 1:04d}.jpg").convert("RGBA"), TXT[lang][5], 9, acc)
                k = ease((f + 1) / n)
                im = Image.blend(last, ff, k) if f < n - 1 else ff
            p.stdin.write(im.convert("RGB").tobytes())
        p.stdin.close(); p.wait(); files.append(out)
    total = sum(ds); clips = CLIPS[lang]
    voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
    for d, s in zip(ds, clips):
        i = int((t0 + LEAD) * SR); voice[i:i + len(s)] += s; t0 += d
    voice = voice[:int(total * SR)]; voice = voice / (np.abs(voice).max() + 1e-6) * 0.95
    tt = np.arange(len(voice)) / SR
    bed = music.make_track(total + 0.1, seed=59, style="space")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
    mix = np.tanh((voice + bed * 0.5 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/BlackHoleMyth3D_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
