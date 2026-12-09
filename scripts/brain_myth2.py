"""Short 'Do you use only 10% of your brain? Myth' — 3D SDF brain (brain3d.py) with neural-activity glow. Two RU variants: A = Ruslan voice + music, B = no voice, subtitles + SFX (trending track added by the user in the app).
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
 "ru": ["Ты используешь всего десять процентов мозга?",
        "Нет. Учёные это проверили.",
        "Томограф видит мозг изнутри. И за сутки в нём загорается каждая часть.",
        "А если повредить любую часть, например при инсульте, человек что-то теряет: речь, зрение или движение.",
        "Значит, лишних девяноста процентов просто нет.",
        "Про что сделать следующий ролик? Пиши в комментариях.",
        "Итак:"],
 "en": ["Do you only use ten percent of your brain?",
        "No. Scientists checked.",
        "Brain scanners see inside your head. And over a day, every part lights up.",
        "Damage any part, like in a stroke, and something is lost: speech, sight, or movement.",
        "So there is no unused ninety percent.",
        "What should my next video be about? Tell me in the comments.",
        "So,"],
}
TXT = {
 "ru": [["ТЫ ИСПОЛЬЗУЕШЬ", "10 % МОЗГА?"], ["НЕТ.", "УЧЁНЫЕ ПРОВЕРИЛИ"], ["ДОКАЗАТЕЛЬСТВО 1:", "ТОМОГРАФ"],
        ["ДОКАЗАТЕЛЬСТВО 2:", "ЛЮБАЯ ТРАВМА"], ["ЛИШНИХ 90 %", "НЕТ"], ["ПРО ЧТО", "СЛЕДУЮЩИЙ РОЛИК?"]],
 "en": [["DO YOU USE ONLY", "10 % OF YOUR BRAIN?"], ["NO.", "SCIENTISTS CHECKED"], ["PROOF 1:", "BRAIN SCANS"],
        ["PROOF 2:", "ANY DAMAGE"], ["NO UNUSED", "90 %"], ["WHAT SHOULD BE", "NEXT?"]],
}
CHIP = {"ru": ["", "", "Снимки мозга: «спящих» зон не нашли", "Теряется речь · зрение · движение", "Мозг работает весь", ""],
        "en": ["", "", "Brain scans: no silent areas found", "Lost: speech · sight · movement", "Your whole brain works", ""]}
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
import brain3d as BR
BGCACHE = {}
def bgl(t):
    k = int(t * 10)
    if k not in BGCACHE: BGCACHE[k] = cv2.resize(BR.background(270, 480, k / 10), (W, H))
    return BGCACHE[k]
def up(img): return cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
def comp(img, a, t):
    return bgl(t) * (1 - up(a)[..., None]) + up(img)
def energy(out, t, k):
    lay = np.zeros((H, W, 3), np.float32); r = np.random.default_rng(12)
    for n in range(140):
        x0 = r.random() * W; ph = (t * (0.35 + 0.4 * r.random()) + r.random()) % 1.0
        x = x0 + (540 - x0) * ph ** 1.5; y = H + 40 - (H + 40 - 1050) * ph
        a = math.sin(ph * math.pi) * 0.9
        cv2.circle(lay, (int(x), int(y)), int(3 + 5 * r.random()), (1.0 * a, 0.75 * a, 0.25 * a), -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 2.5) * 1.6 + cv2.GaussianBlur(lay, (0, 0), 10) * 1.2
    return out + lay * k
def bg_frame(sc, t, L):
    s = int(t * 30) + sc * 1000; k = t / max(L, 0.1)
    if sc == 0:
        img, a = BR.render(t, 0.9 + 0.35 * t, 14, dist=4.4, act=0.2, w=RW, h=RH, base=1.6)
        return M.post(comp(img, a, t), bloom=0.8, exposure=1.0, seed=s)
    if sc == 1:
        img, a = BR.render(t + 2, 1.6 + 0.2 * t, 10, dist=4.2 - 0.3 * k, act=min(1.0, 0.11 + 1.6 * k), wave=k, w=RW, h=RH, base=max(0.05, 0.9 - 2 * k))
        out = comp(img, a, t) + max(0.0, 0.8 - t * 3)
        return M.post(out, bloom=0.9, exposure=1.0, seed=s)
    if sc == 2:
        img, a = BR.render(t + 4, 1.75 + 0.12 * t, 12, dist=4.3, act=0.0, wave=0.0, w=RW, h=RH, scan=0.7 - 1.6 * min(1.0, k * 1.15))
        return M.post(comp(img, a, t), bloom=0.9, exposure=1.0, seed=s)
    if sc == 3:
        img, a = BR.render(t + 6, 1.05 + 0.08 * t, 10, dist=3.9, act=1.0, wave=0.12, w=RW, h=RH, dmg=min(1.0, k * 3))
        return M.post(comp(img, a, t), bloom=0.9, exposure=1.0, seed=s)
    if sc == 4:
        img, a = BR.render(t + 8, 1.5 + 0.3 * t, 14, dist=4.4 - 0.4 * k, act=1.0, wave=1.0, w=RW, h=RH, base=0.35)
        return M.post(comp(img, a, t), bloom=0.9, exposure=1.0, seed=s)
    img, a = BR.render(t + 10, 2.2 + 0.2 * t, 12, dist=4.5, act=1.0, wave=0.8, w=RW, h=RH)
    return M.post(comp(img, a, t), bloom=0.8, exposure=1.0, seed=s)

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
    bed = music.make_track(total + 0.1, seed=73, style="space")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    mix = np.tanh((voice + bed * 0.5 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/Brain10v2_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
