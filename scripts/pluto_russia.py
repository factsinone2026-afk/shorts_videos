"""Short 'Is Russia bigger than Pluto?' (myth-buster) — 3D Pluto globe (pluto_globe.py), Pluto surface (mars3d pal=pluto) with Charon and stars, New Horizons, area bars.
Background frames are rendered once (length = longest language) and reused for RU and EN; text/voice per language.
usage: python3 pluto_russia.py <outdir>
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
 "ru": ["Ты слышал, что Россия больше Плутона?",
        "Этот факт до сих пор гуляет по интернету. Но он устарел.",
        "В две тысячи пятнадцатом году к Плутону впервые долетел зонд «Новые горизонты» и измерил его точно.",
        "Оказалось, Плутон крупнее, чем думали, и теперь он чуть больше России.",
        "Разница — примерно одна Франция.",
        "Какой факт про Плутон разобрать дальше? Пиши в комментариях.",
        "А теперь вопрос:"],
 "en": ["Have you heard that Russia is bigger than Pluto?",
        "That fact is still all over the internet. But it's outdated.",
        "In 2015, the New Horizons probe flew past Pluto for the first time and measured it precisely.",
        "Pluto turned out bigger than we thought. Now it's slightly bigger than Russia.",
        "The difference is about one France.",
        "What Pluto fact should I cover next? Tell me in the comments.",
        "Now tell me:"],
}
TXT = {
 "ru": [["РОССИЯ БОЛЬШЕ", "ПЛУТОНА?"], ["ЭТОТ ФАКТ", "УСТАРЕЛ"], ["2015 ГОД", "«НОВЫЕ ГОРИЗОНТЫ»"],
        ["ТЕПЕРЬ ПЛУТОН", "ЧУТЬ БОЛЬШЕ"], ["РАЗНИЦА ≈", "ОДНА ФРАНЦИЯ"], ["КАКОЙ ФАКТ", "РАЗОБРАТЬ ДАЛЬШЕ?"]],
 "en": [["RUSSIA IS BIGGER", "THAN PLUTO?"], ["THIS FACT", "IS OUTDATED"], ["2015", "NEW HORIZONS"],
        ["NOW PLUTO IS", "SLIGHTLY BIGGER"], ["THE GAP ≈", "ONE FRANCE"], ["WHAT FACT", "SHOULD BE NEXT?"]],
}
BARS = {"ru": [("ПЛУТОН", 17.6, "17,6 МЛН КМ²"), ("РОССИЯ", 17.1, "17,1 МЛН КМ²")],
        "en": [("PLUTO", 17.6, "17.6M KM²"), ("RUSSIA", 17.1, "17.1M KM²")]}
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
import pluto_globe as G
STARS = G.stars(W, H, seed=5, t=0)
def sky_layer(img, depth, t, ch_xy, ch_r):
    """stars + Charon composited into the sky pixels of a surface render (upscaled to W x H)."""
    sky = cv2.resize((depth > 1e8).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    base = cv2.resize(img, (W, H), interpolation=cv2.INTER_LINEAR)
    st = G.stars(W, H, seed=5, t=t) * 0.6
    ch, ca = G.charon_layer(W, H, ch_xy[0], ch_xy[1], ch_r, light=(-0.85, 0.25, 0.45))
    add = st * (1 - ca[..., None]) + ch * 1.2
    return base * (1 - sky * ca[..., None]) + add * sky
def surf(t, cam, el, az, ch_xy, ch_r, seed):
    img, dep, ci = M.render(cam, el, az, 0.0, pal="pluto", w=RW, h=RH)
    full = sky_layer(img * 1.05, dep, t, ch_xy, ch_r)
    return M.post(full, bloom=0.6, exposure=1.0, seed=seed)
def globe_img(t, cx, cy, R, rot, light=(-0.75, 0.3, 0.6), sd=(0, 0)):
    g, a = G.globe(W, H, cx, cy, R, rot, light=light)
    return STARS_T(t, sd) * (1 - a[..., None]) + g
def STARS_T(t, sd): return G.stars(W, H, seed=5, t=t, drift=sd)
def bg_frame(sc, t, L):
    s = int(t * 30) + sc * 1000
    if sc == 0:
        k = t / 6.0
        img = globe_img(t, 540, 1120, 520 + 40 * k, -0.12 + 0.05 * t)
        return M.post(img, bloom=0.45, exposure=1.0, seed=s)
    if sc == 1:
        # 'old data': the blurry, pixelated Pluto we had before 2015, sharpening a little over time
        img = globe_img(t, 540, 1120, 470, 0.4 + 0.03 * t)
        out = M.post(img, bloom=0.45, exposure=1.0, seed=s).astype(np.float32)
        k = ease(t / L)
        px = int(14 + 10 * k)
        small = cv2.resize(out, (px, int(px * H / W)), interpolation=cv2.INTER_AREA)
        pix = cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)
        pix = cv2.GaussianBlur(pix, (0, 0), 6)
        st = STARS_T(t, (0, 0)); st = np.clip(st * 255 * 0.5, 0, 255)
        mask = cv2.GaussianBlur((cv2.cvtColor(pix.astype(np.uint8), cv2.COLOR_RGB2GRAY) > 18).astype(np.float32), (0, 0), 8)[..., None]
        outp = pix * mask + st * (1 - mask)
        noise = np.random.default_rng(s).normal(0, 6, outp.shape[:2])[..., None]
        return np.clip(outp + noise, 0, 255).astype(np.uint8)
    if sc == 2:
        k = ease(t / L)
        R = 380 + 420 * k ** 1.4; cy = 1150 + 150 * k
        img = globe_img(t, 540 - 60 * k, cy, R, 0.35 - 0.35 * k, light=(-0.6, 0.45, 0.65), sd=(-20, 10))
        out = M.post(img, bloom=0.45, exposure=1.0, seed=s)
        im = Image.fromarray(out)
        px = 1250 - 1700 * (t / L); py = 1650 - 900 * (t / L); ps = 34 + 40 * (t / L)
        G.probe(im, px, py, ps, ang=-0.35)
        return np.asarray(im)
    if sc == 3:
        img = globe_img(t, 540, 820, 300, 0.05 * t - 0.1)
        return M.post(img, bloom=0.45, exposure=1.0, seed=s)
    if sc == 4:
        bg = STARS_T(t, (-6, 0))
        chx, chy = 830 - 12 * t, 760 + 4 * t
        ch, ca = G.charon_layer(W, H, chx, chy, 200, light=(-0.8, 0.3, 0.5))
        bg = bg * (1 - ca[..., None]) + ch
        g, a = G.globe(W, H, 470 + 10 * t, 1200, 440 + 8 * t, 0.25 + 0.06 * t, light=(-0.8, 0.3, 0.5))
        return M.post(bg * (1 - a[..., None]) + g, bloom=0.45, exposure=1.0, seed=s)
    # departing view: backlit crescent with the glowing blue haze ring
    g, a = G.globe(W, H, 540, 1180, 520, 0.6 + 0.04 * t, light=(-0.85, 0.25 + 0.01 * t, -0.45), haze=3.5)
    return M.post(STARS_T(t, (4, 0)) * (1 - a[..., None]) + g, bloom=0.7, exposure=1.25, seed=s)

def bars(im, lang, t, acc):
    d = ImageDraw.Draw(im, "RGBA"); x0, maxw = 110, 860
    for i, (lbl, val, txt) in enumerate(BARS[lang]):
        y = 1270 + i * 230; k = ease((t - 0.25 - 0.35 * i) / 0.9)
        if k <= 0: continue
        f1 = B.font(54, "ExtraBold"); f2 = B.font(50, "ExtraBold")
        col = acc if i == 0 else (235, 235, 240)
        d.text((x0, y - 74), lbl, font=f1, fill=col + (int(255 * min(1, k * 2)),))
        w = maxw * val / 17.6 * k
        d.rounded_rectangle([x0, y, x0 + maxw, y + 70], 35, fill=(255, 255, 255, 28))
        d.rounded_rectangle([x0, y, x0 + max(70, w), y + 70], 35, fill=col + (235,))
        num = txt if k >= 1 else txt.replace("17,6", f"{val * k:.1f}".replace(".", ",") if lang == "ru" else "").replace("17,1", f"{val * k:.1f}".replace(".", ","))
        if lang == "en" and k < 1: num = f"{val * k:.1f}M KM²"
        tw = d.textlength(num, font=f2)
        d.text((x0 + maxw - tw, y - 70), num, font=f2, fill=(255, 255, 255, int(255 * min(1, k * 2))))
    return im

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
        if sc == 3: im = bars(im, "ru", 2.0, B.THEMES["ru"]["acc"])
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
                if sc == 3: im = bars(im, lang, t, acc)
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
    bed = music.make_track(total + 0.1, seed=47, style="space")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
    mix = np.tanh((voice + bed * 0.5 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/PlutoRussia3D_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
