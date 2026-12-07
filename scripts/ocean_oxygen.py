"""Short 'Every second breath comes from the ocean' — 3D ocean (ocean3d.py): surface, underwater light shafts, plankton cells.
Background frames are rendered once (length = longest language) and reused for RU and EN; text/voice per language.
usage: python3 ocean_oxygen.py <outdir>
"""
import sys, os, subprocess, math, numpy as np, soundfile as sf, scipy.signal as ss, cv2
import sherpa_onnx as so
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B, music, mars3d as M, ocean3d as O
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30; RW, RH = 540, 960

VOICE = {
 "ru": ["Каждый второй твой вдох — не от деревьев.",
        "Этот кислород делают крошечные водоросли в океане.",
        "Их не видно глазом, но вместе они дают половину кислорода на Земле.",
        "А одна микроскопическая бактерия даёт до пятой части всего кислорода.",
        "Это больше, чем все тропические леса вместе взятые.",
        "А ты знал, что дышишь океаном? Напиши в комментариях.",
        "И запомни:"],
 "en": ["Every second breath you take doesn't come from trees.",
        "That oxygen is made by tiny algae in the ocean.",
        "You can't see them, but together they make half of Earth's oxygen.",
        "And one microscopic bacterium makes up to a fifth of all of it.",
        "That's more than all the rainforests combined.",
        "Did you know you breathe the ocean? Tell me in the comments.",
        "And remember,"],
}
TXT = {
 "ru": [["КАЖДЫЙ 2-Й ВДОХ", "НЕ ОТ ДЕРЕВЬЕВ"], ["ЕГО ДАЁТ", "ОКЕАН"], ["ПОЛОВИНА", "КИСЛОРОДА ЗЕМЛИ"],
        ["1 БАКТЕРИЯ", "= ДО 1/5 КИСЛОРОДА"], ["БОЛЬШЕ, ЧЕМ", "ВСЕ ТРОПИЧЕСКИЕ ЛЕСА"], ["А ТЫ ЗНАЛ?", "ПИШИ В КОММЕНТАРИЯХ"]],
 "en": [["EVERY 2ND BREATH", "ISN'T FROM TREES"], ["IT COMES FROM", "THE OCEAN"], ["HALF", "OF EARTH'S OXYGEN"],
        ["1 BACTERIUM", "= UP TO 1/5 OF IT"], ["MORE THAN", "ALL RAINFORESTS"], ["DID YOU KNOW?", "TELL ME IN THE COMMENTS"]],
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
rng = np.random.default_rng(4)
PART = rng.uniform([-14, -12, 2], [14, 12, 40], (520, 3))   # camera-relative plankton motes
CELLS0 = np.array([[1.6, -6.0, 14, 1.25], [-2.6, -4.6, 21, 1.0], [3.4, -8.4, 27, 1.5], [-1.2, -7.6, 9.5, 0.6],
                   [-4.0, -9.0, 33, 1.8], [0.2, -3.6, 38, 1.1], [5.5, -5.0, 45, 1.3]])
def bg_frame(sc, t, L):
    rays = 0.0; parts = 0
    if sc == 0:
        img, ci = O.surface(t, (0, 2.2, 3 + 4 * t, 0.0, 1.5), 4, 0, 0.85, w=RW, h=RH); rays = 0.0
    elif sc == 1:
        img, ci = O.underwater(t, (0, -3 - 0.8 * t, 2 * t, 0.3 + 0.05 * t, 55 - 3 * t), 50, 10, w=RW, h=RH); parts = 1
    elif sc == 2:
        img, ci = O.underwater(t, (0, -8, 3 * t, 0.05 * t, 12), 50, 10, w=RW, h=RH); parts = 2
    elif sc == 3:
        c = CELLS0.copy(); c[:, 2] -= 2.6 * t
        c[:, 0] += 0.25 * np.sin(t * 0.8 + np.arange(len(c))); c[:, 1] += 0.2 * np.sin(t * 0.6 + 2 * np.arange(len(c)))
        img, ci = O.underwater(t, (0, -6, 0, 0.02 * t, 6), 50, 10, cells=c, w=RW, h=RH); parts = 2
    elif sc == 4:
        img, ci = O.surface(t, (0, 70 - 2 * t, 6 * t, 0.4 + 0.03 * t, -40), 35, 150, 0.0, bloom=1.0, w=RW, h=RH)
    else:
        img, ci = O.surface(t, (0, 2.5 + 0.9 * t, 3 + 3 * t, 0.25, 2 + 0.5 * t), 3, -10, 0.85, w=RW, h=RH); rays = 0.0
    sp = M.sun_screen(ci, RW, RH)
    out = M.post(img, sp[:2] if (sp and rays) else None, rays=rays, seed=int(t * 30) + sc * 1000)
    out = cv2.resize(out, (W, H), interpolation=cv2.INTER_LANCZOS4)
    if parts: out = motes(out, t, parts)
    return out

def motes(img, t, strength):
    """drifting glowing phytoplankton specks with depth-of-field bokeh."""
    lay = np.zeros((H, W, 3), np.float32); f = W / 1.25
    for n, (x, y, z) in enumerate(PART):
        z2 = z - (t * 2.5) % 38
        if z2 < 1.5: z2 += 38
        wx = x + 0.6 * math.sin(t * 0.5 + n); wy = y + 0.4 * math.sin(t * 0.7 + 2 * n) + 0.3 * t
        u = W / 2 + wx / z2 * f; v = H / 2 - wy / z2 * f
        if not (-40 <= u < W + 40 and -40 <= v < H + 40): continue
        foc = abs(z2 - 10) / 10
        r = max(1.5, 26 / z2 * (1 + 2.5 * foc)); a = (0.55 if strength == 2 else 0.35) / (1 + 2.2 * foc)
        col = (0.35, 1.0, 0.7) if n % 4 else (0.8, 1.0, 0.9)
        cv2.circle(lay, (int(u), int(v)), int(r), tuple(c * a for c in col), -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 1.6)
    return np.clip(img.astype(np.float32) + lay * 255, 0, 255).astype(np.uint8)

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
    bed = music.make_track(total + 0.1, seed=33, style="space")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
    mix = np.tanh((voice + bed * 0.5 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/OceanOxygen3D_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
