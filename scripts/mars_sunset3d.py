"""Short 'Sunsets on Mars are blue' v2 — 3D ray-marched landscapes (mars3d.py), moving camera, god rays, bloom.
Background frames are rendered once (length = longest language) and reused for RU and EN; text/voice per language.
usage: python3 mars_sunset3d.py <outdir>
"""
import sys, os, subprocess, math, numpy as np, soundfile as sf, scipy.signal as ss, cv2
import sherpa_onnx as so
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B, music, mars3d as M
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30; RW, RH = 720, 1280

VOICE = {
 "ru": ["На Марсе закат — голубой.",
        "Днём небо там рыжее, как пыль под ногами.",
        "Но когда Солнце садится, вокруг него появляется холодное голубое свечение.",
        "Всё дело в пыли. Она такая мелкая, что пропускает к нам именно голубой свет.",
        "На Земле наоборот: днём небо голубое, а закат красный.",
        "Марсоходы НАСА снимали такие закаты не раз.",
        "Подпишись на «Факты за минуту» — новый факт каждый день.",
        "И запомни:"],
 "en": ["On Mars, sunsets are blue.",
        "During the day, the sky there is orange, like the dust under your feet.",
        "But as the Sun goes down, a cold blue glow appears around it.",
        "It's all about the dust. It's so fine that it lets mostly blue light through to us.",
        "On Earth it's the opposite: a blue sky by day, and a red sunset.",
        "NASA's rovers have photographed these sunsets many times.",
        "Follow Facts in One for a new fact every day.",
        "And remember,"],
}
TXT = {
 "ru": [["НА МАРСЕ", "ЗАКАТ ГОЛУБОЙ"], ["ДНЁМ НЕБО", "РЫЖЕЕ"], ["А НА ЗАКАТЕ —", "ГОЛУБОЕ"], ["ВСЁ ДЕЛО", "В ПЫЛИ"],
        ["ЗЕМЛЯ", "МАРС"], ["СНЯТО", "МАРСОХОДАМИ NASA"]],
 "en": [["ON MARS,", "SUNSETS ARE BLUE"], ["THE DAY SKY", "IS ORANGE"], ["BUT AT SUNSET", "IT TURNS BLUE"], ["IT'S ALL", "ABOUT THE DUST"],
        ["EARTH", "MARS"], ["SEEN BY", "NASA ROVERS"]],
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
        tail = 0.06 if i == 7 else 0.35
        d = LEAD + len(s) / SR + tail
        if i < 7: d = max(2.2, d)
        ds.append(d)
    return ds
D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(6)]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- 3D background scenes (render once)
rng = np.random.default_rng(4)
DUST = rng.uniform([-30, -6, 8], [30, 14, 90], (380, 3))  # camera-relative dust motes
def hook_cam(t): return (800, 800 + 3.0 * t, 6.0, 0.0, 3.0)
def bg_frame(sc, t, L):
    if sc == 0:
        img, dep, ci = M.render(hook_cam(t), 2.5, 0, 1.0, w=RW, h=RH); rays = 0.55
    elif sc == 1:
        img, dep, ci = M.render((780 + 2 * t, 760 + 4 * t, 45.0, 0.55 + 0.03 * t, -9.0), 34, 25, 0.0, w=RW, h=RH); rays = 0.0
    elif sc == 2:
        k = ease(t / L); el = 30 * (1 - k) + 2.5 * k; mode = min(1.0, k * 1.15)
        img, dep, ci = M.render((820, 860 + 3 * t, 22.0 - 8 * k, 0.15 * (1 - k), 1.0 * k - 3), el, 0, mode, w=RW, h=RH); rays = 0.6 * k
    elif sc == 3:
        img, dep, ci = M.render((805 + 1.5 * t, 900 + 2 * t, 5.0, -0.05, 4.0), 2.0, 0, 1.0, w=RW, h=RH); rays = 1.3
    elif sc == 4:
        top, _, _ = M.render((800, 800 + 3 * t, 7.0, 0.0, 6.0), 4.0, 0, 0.62, pal="earth", w=RW, h=RH)
        bot, _, _ = M.render((800, 800 + 3 * t, 7.0, 0.0, 2.0), 2.5, 0, 1.0, w=RW, h=RH)
        a = M.post(top, bloom=0.5, seed=int(t * 30)); b = M.post(bot, bloom=0.5, seed=int(t * 30) + 7)
        h2 = RH // 2; c0 = RH // 4 + 40
        out = np.concatenate([a[c0:c0 + h2], b[c0:c0 + h2]], 0)
        return cv2.resize(out, (W, H), interpolation=cv2.INTER_LANCZOS4)
    else:
        img, dep, ci = M.render((800, 1000 + 1.2 * t, 5.0, -0.25 + 0.015 * t, 3.0), 2.0, 12, 1.0, w=RW, h=RH); rays = 0.6
    sp = M.sun_screen(ci, RW, RH)
    out = M.post(img, sp[:2] if sp else None, rays=rays, seed=int(t * 30) + sc * 1000)
    out = cv2.resize(out, (W, H), interpolation=cv2.INTER_LANCZOS4)
    if sc == 3: out = dust_overlay(out, t, ci)
    if sc == 5: out = rover_overlay(out, t, ci)
    return out

def dust_overlay(img, t, ci):
    """floating dust motes with depth-of-field bokeh, lit blue by the sun behind them."""
    sx, sy, sz, cx, cy, cz, yaw = ci[:7]
    lay = np.zeros((H, W, 3), np.float32)
    for (x, y, z) in DUST:
        z2 = z - (t * 6) % 80
        if z2 < 3: z2 += 80
        wx = x + 1.5 * math.sin(t * 0.7 + z); wy = y + 0.6 * math.sin(t + x)
        u = W / 2 + wx / z2 * (W / 1.2); v = H * 0.45 - wy / z2 * (W / 1.2)
        if not (0 <= u < W and 0 <= v < H): continue
        r = max(2, int(140 / z2)); a = 0.35 if z2 < 15 else 0.6
        col = (1.0, 0.78, 0.55) if (int(x * 10) % 3) == 0 else (0.65, 0.8, 1.0)
        cv2.circle(lay, (int(u), int(v)), r, tuple(c * a for c in col), -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 2.2)
    return np.clip(img.astype(np.float32) + lay * 255, 0, 255).astype(np.uint8)

def rover_overlay(img, t, ci):
    """backlit rover silhouette standing on a dune crest, drawn at the projected world position."""
    sx, sy, sz, cx, cy, cz, yaw = ci[:7]
    ang = yaw - 0.08
    wx, wz = cx + math.sin(ang) * 24, cz + math.cos(ang) * 24
    wy = float(M.hsample(M.HF, wx, wz))
    p = M.project((wx, wy, wz), ci, RW, RH)
    if p is None: return img
    u, v, dz = p[0] * W / RW, p[1] * H / RH, p[2]
    s = 2600 / dz
    im = Image.fromarray(img); d = ImageDraw.Draw(im); c = (14, 9, 8)
    def R(x0, y0, x1, y1): d.rectangle([u + x0 * s, v - y1 * s, u + x1 * s, v - y0 * s], fill=c)
    R(-1.4, 0.55, 1.4, 1.15)                                   # body
    for wxo in (-1.15, 0.0, 1.15):                             # 6 wheels (3 visible)
        d.ellipse([u + (wxo - 0.32) * s, v - 0.62 * s, u + (wxo + 0.32) * s, v + 0.02 * s], fill=c)
    d.line([(u - 1.15 * s, v - 0.3 * s), (u - 0.6 * s, v - 0.75 * s), (u, v - 0.3 * s)], fill=c, width=max(2, int(0.12 * s)))
    d.line([(u + 1.15 * s, v - 0.3 * s), (u + 0.6 * s, v - 0.75 * s), (u, v - 0.3 * s)], fill=c, width=max(2, int(0.12 * s)))
    R(0.75, 1.15, 0.92, 2.6)                                   # mast
    R(0.45, 2.45, 1.3, 2.85)                                   # camera head
    R(-1.25, 1.15, -0.65, 1.55)                                # RTG
    d.line([(u - 1.4 * s, v - 0.95 * s), (u - 2.3 * s, v - 1.5 * s), (u - 2.6 * s, v - 1.1 * s)], fill=c, width=max(2, int(0.14 * s)))
    d.ellipse([u - 0.35 * s, v - 1.75 * s, u + 0.15 * s, v - 1.2 * s], outline=c, width=max(2, int(0.08 * s)))  # antenna dish
    return np.asarray(im)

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
        im = Image.fromarray(bg_frame(sc, 1.2 if sc != 2 else BGD[2] * 0.6, BGD[sc])).convert("RGBA")
        im = split_labels(im, "ru", 1.0, B.THEMES["ru"]["acc"]) if sc == 4 else headline(im, TXT["ru"][sc], 1.0, B.THEMES["ru"]["acc"])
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
                im = split_labels(im, lang, t, acc) if sc == 4 else headline(im, TXT[lang][sc], t, acc, instant=(sc == 0))
            elif sc == 6:
                im = outro_frame(t, lang)
            else:
                k = ease(t / max(min(0.5, dur), 0.05))
                im = Image.blend(outro_frame(2.4 + t, lang), ff, k) if k < 1 else ff
            p.stdin.write(im.convert("RGB").tobytes())
        p.stdin.close(); p.wait(); files.append(out)
    total = sum(ds); clips = CLIPS[lang]
    voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
    for d, s in zip(ds, clips):
        i = int((t0 + LEAD) * SR); voice[i:i + len(s)] += s; t0 += d
    voice = voice[:int(total * SR)]; voice = voice / (np.abs(voice).max() + 1e-6) * 0.95
    tt = np.arange(len(voice)) / SR
    bed = music.make_track(total + 0.1, seed=21, style="space")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
    mix = np.tanh((voice + bed * 0.5 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/MarsSunset3D_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
