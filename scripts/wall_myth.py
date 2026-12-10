"""Short 'Great Wall visible from space? Myth' (wall3d.py terrain + Earth limb). Based on — 3D SDF brain (brain3d.py) with neural-activity glow. Two RU variants: A = Ruslan voice + music, B = no voice, subtitles + SFX (trending track added by the user in the app).
Background frames are rendered once (length = longest language) and reused for RU and EN; text/voice per language.
usage: python3 brain_myth.py <outdir>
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
 "ru": ["Ты веришь, что Китайскую стену видно из космоса?",
        "Нет. Это миф.",
        "Стена шириной всего около шести метров. Увидеть её с орбиты, как разглядеть волос с километра.",
        "Первый космонавт Китая Ян Ливэй в две тысячи третьем году сказал прямо: стену не видел.",
        "С орбиты её сняли только через объектив с сильным зумом.",
        "Про что сделать следующий ролик? Пиши в комментариях.",
        "Итак:"],
 "en": ["Do you believe you can see the Great Wall of China from space?",
        "No. It's a myth.",
        "The wall is only about six meters wide. Spotting it from orbit is like seeing a human hair from a kilometer away.",
        "China's first astronaut, Yang Liwei, said it plainly in 2003: he didn't see it.",
        "From orbit, it was only photographed through a strong zoom lens.",
        "What should my next video be about? Tell me in the comments.",
        "So,"],
}
TXT = {
 "ru": [["КИТАЙСКУЮ СТЕНУ", "ВИДНО ИЗ КОСМОСА?"], ["НЕТ.", "ЭТО МИФ"], ["ДОКАЗАТЕЛЬСТВО 1:", "ВОЛОС С 1 КМ"],
        ["ДОКАЗАТЕЛЬСТВО 2:", "КОСМОНАВТ НЕ УВИДЕЛ"], ["ТОЛЬКО", "ЧЕРЕЗ ЗУМ"], ["ПРО ЧТО", "СЛЕДУЮЩИЙ РОЛИК?"]],
 "en": [["THE GREAT WALL", "VISIBLE FROM SPACE?"], ["NO.", "IT'S A MYTH"], ["PROOF 1:", "A HAIR FROM 1 KM"],
        ["PROOF 2:", "ASTRONAUT SAW NOTHING"], ["ONLY", "WITH A ZOOM LENS"], ["WHAT SHOULD BE", "NEXT?"]],
}
CHIP = {"ru": ["", "", "Ширина ~6 м · высота орбиты ~400 км", "Ян Ливэй, первый космонавт Китая, 2003", "Фото с МКС, 2004 год", ""],
        "en": ["", "", "~6 m wide · orbit ~400 km up", "Yang Liwei, China's first astronaut, 2003", "Photo from the ISS, 2004", ""]}
NS = len(TXT["ru"])
SR = 44100
def voices(lang):
    if lang == "ru":
        d = f"{MODELS}/vits-piper-ru_RU-ruslan-medium/"
        m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=d + "ru_RU-ruslan-medium.onnx", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data", noise_scale=0.8, noise_scale_w=1.0), num_threads=2); sid = 0
    else:
        d = f"{MODELS}/kokoro-en-v0_19/"
        m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=d + "model.onnx", voices=d + "voices.bin", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=2); sid = 6
    tts = so.OfflineTts(so.OfflineTtsConfig(model=m)); out = []
    for line in VOICE[lang]:
        a = tts.generate(line, sid=sid, speed=(1.0 if lang == "ru" else 1.05))
        s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]; out.append(s[max(0, nz[0] - 600): nz[-1] + 600])
    return out
CLIPS = {l: voices(l) for l in ("ru", "en")}
LEAD = 0.1
def durs(lang):
    ds = []
    for i, s in enumerate(CLIPS[lang]):
        tail = 0.06 if i == NS else 0.35
        d = LEAD + len(s) / SR + tail
        if i < NS: d = max(2.0, d)
        ds.append(d)
    return ds
D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(NS)]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- 3D background scenes (render once)
import wall3d as WL, pluto_globe as G
STARS = G.stars(W, H, seed=8)
def up(img): return cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
def wallcam(x, h_, yaw, pitch, dz=25):
    return (x, WL.crest_z(x) + dz, h_, yaw, pitch)
def earth(t, rot0, R=2600, cy=None, tilt=-1.25):
    er, ea = WL.earth_limb(W, H, t, R=R, cy=cy, rot=rot0 + 0.012 * t, tilt=tilt)
    return STARS * (1 - ea[..., None]) + er
def window(img, k=1.0):
    im = Image.fromarray(img); d = ImageDraw.Draw(im, "RGBA")
    mask = Image.new("L", (W, H), 255); md = ImageDraw.Draw(mask); r = 430
    md.ellipse([540 - r, 1080 - r, 540 + r, 1080 + r], fill=0)
    frame = Image.new("RGBA", (W, H), (18, 20, 24, 255)); im.paste(frame, (0, 0), mask)
    d = ImageDraw.Draw(im, "RGBA")
    for i, c in enumerate([(70, 74, 80, 255), (40, 42, 46, 255), (110, 116, 124, 160)]):
        d.ellipse([540 - r - 6 - i * 10, 1080 - r - 6 - i * 10, 540 + r + 6 + i * 10, 1080 + r + 6 + i * 10], outline=c, width=8)
    d.arc([540 - r + 30, 1080 - r + 30, 540 + r - 30, 1080 + r - 30], 200, 250, fill=(255, 255, 255, 70), width=10)
    return np.asarray(im.convert("RGB"))
def finder(img, t):
    im = Image.fromarray(img); d = ImageDraw.Draw(im, "RGBA"); c = (255, 255, 255, 210); L = 90
    for (x, y, sx, sy) in [(120, 520, 1, 1), (960, 520, -1, 1), (120, 1640, 1, -1), (960, 1640, -1, -1)]:
        d.line([(x, y), (x + sx * L, y)], fill=c, width=6); d.line([(x, y), (x, y + sy * L)], fill=c, width=6)
    d.line([(540 - 40, 1080), (540 + 40, 1080)], fill=c, width=3); d.line([(540, 1080 - 40), (540, 1080 + 40)], fill=c, width=3)
    f = B.font(46, "ExtraBold"); d.text((150, 1450), f"ZOOM ×{int(20 + 380 * min(1, t / 2.5))}", font=f, fill=(255, 210, 80, 230))
    if int(t * 2) % 2 == 0: d.ellipse([890, 560, 920, 590], fill=(255, 60, 60, 230))
    return np.asarray(im.convert("RGB"))
def bg_frame(sc, t, L):
    s = int(t * 30) + sc * 1000; k = t / max(L, 0.1)
    if sc == 0:
        return M.post(earth(t, 0.3), bloom=0.6, exposure=1.0, seed=s)
    if sc == 1:
        img, _ = WL.render(wallcam(500 + 6 * t, 22, 1.45 + 0.02 * t, -6), w=RW, h=RH, fov_deg=60)
        return M.post(up(img), bloom=0.4, exposure=1.0, seed=s)
    if sc == 2:
        h_ = 20 * (1500 / 20) ** ease(k)
        img, _ = WL.render(wallcam(500 + 8 * t, h_, 1.45, -6 - 56 * ease(k), dz=25), w=RW, h=RH, fov_deg=58)
        return M.post(up(img), bloom=0.4, exposure=1.0, seed=s)
    if sc == 3:
        img = M.post(earth(t + 20, 1.4, R=2200, cy=1080 + 2200 - 250, tilt=-1.1), bloom=0.6, exposure=1.0, seed=s)
        return window(img)
    if sc == 4:
        fov = 55 - 43 * ease(min(1.0, t / 2.5))
        x = 700; zc = WL.crest_z(x); hc = float(WL.hs(WL.HF, x, zc))
        img, _ = WL.render((x, zc + 300, hc + 800, math.pi, -math.degrees(math.atan(800 / 300))), w=RW, h=RH, fov_deg=fov, abs_height=True)
        return finder(M.post(up(img), bloom=0.4, exposure=1.0, seed=s), t)
    img, _ = WL.render(wallcam(430 + 5 * t, 60, 1.5 + 0.03 * t, -10, dz=140), w=RW, h=RH, fov_deg=60, sun_elev=24, sun_az=160)
    return M.post(up(img), bloom=0.5, exposure=1.0, seed=s)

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
    for sc in range(NS):
        im = Image.fromarray(bg_frame(sc, 1.2, BGD[sc])).convert("RGBA")
        im = headline(im, TXT["ru"][sc], 1.0, B.THEMES["ru"]["acc"])
        ims.append(np.asarray(im.convert("RGB").resize((360, 640))))
    cv2.imwrite(f"{outdir}/preview.jpg", np.hstack(ims)[..., ::-1]); sys.exit()
def subtitle(im, text, t):
    if not text: return im
    d = ImageDraw.Draw(im, "RGBA"); f = B.font(52, "ExtraBold"); a = ease((t - 0.15) / 0.3)
    words = text.split(" "); lines = [""]
    for w_ in words:
        if d.textlength((lines[-1] + " " + w_).strip(), font=f) > W - 160: lines.append(w_)
        else: lines[-1] = (lines[-1] + " " + w_).strip()
    y = 1540
    for ln in lines:
        w_ = d.textlength(ln, font=f)
        d.rounded_rectangle([(W - w_) / 2 - 22, y - 10, (W + w_) / 2 + 22, y + 66], 18, fill=(0, 0, 0, int(150 * a)))
        d.text(((W - w_) / 2, y), ln, font=f, fill=(255, 255, 255, int(255 * a)))
        y += 84
    return im

def sfx(ds, total):
    n = int(total * SR); out = np.zeros(n, np.float32); r = np.random.default_rng(5); t0 = 0.0
    for i, d in enumerate(ds):
        if i > 0:
            L = int(0.45 * SR); nz = r.normal(0, 1, L).astype(np.float32)
            b_, a_ = ss.butter(2, [800 / (SR / 2), 6000 / (SR / 2)], "band"); nz = ss.lfilter(b_, a_, nz)
            env = np.sin(np.linspace(0, np.pi, L)) ** 2; st = max(0, int((t0 - 0.25) * SR))
            out[st:st + L] += (nz * env * 0.18)[:max(0, min(L, n - st))]
        if i == 1:
            L = int(1.0 * SR); tt = np.arange(L) / SR
            boom = np.sin(2 * np.pi * (55 - 20 * tt) * tt) * np.exp(-tt * 4) * 0.8
            st = int(t0 * SR); out[st:st + L] += boom[:max(0, min(L, n - st))]
        t0 += d
    return out

import glob
NF = [len(glob.glob(f"{FR}/s{i}_*.jpg")) for i in range(NS)]
for lang in ("ru", "en"):
    acc = B.THEMES[lang]["acc"]; ds = D[lang]; files = []
    for sc, dur in enumerate(ds):
        out = f"{outdir}/{lang}_s{sc}.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-tune", "grain", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        n = int(round(dur * FPS)); ff = first_frame(lang, acc)
        for f in range(n):
            t = f / FPS
            if sc < NS:
                im = Image.open(f"{FR}/s{sc}_{min(f, NF[sc] - 1):04d}.jpg").convert("RGBA")
                im = headline(im, TXT[lang][sc], t, acc, instant=(sc == 0))
                im = subtitle(im, CHIP[lang][sc], t)
            else:
                if f == 0:
                    last = headline(Image.open(f"{FR}/s{NS - 1}_{NF[NS - 1] - 1:04d}.jpg").convert("RGBA"), TXT[lang][NS - 1], 9, acc)
                k = ease((f + 1) / n)
                im = Image.blend(last, ff, k) if f < n - 1 else ff
            p.stdin.write(im.convert("RGB").tobytes())
        p.stdin.close(); p.wait(); files.append(out)
    total = sum(ds); clips = CLIPS[lang]
    tt = np.arange(int(total * SR)) / SR
    edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
    voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
    for d, s_ in zip(ds, clips):
        i = int((t0 + LEAD) * SR); voice[i:i + len(s_)] += s_; t0 += d
    voice = voice[:int(total * SR)]; voice = voice / (np.abs(voice).max() + 1e-6) * 0.95
    bed = music.make_track(total + 0.1, seed=79, style="space")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    mix = np.tanh((voice + bed * 0.5 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/GreatWall_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
