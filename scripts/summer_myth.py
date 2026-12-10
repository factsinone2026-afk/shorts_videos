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
 "ru": ["Ты думаешь, летом жарко, потому что Земля ближе к Солнцу?",
        "Нет. Это миф.",
        "Ближе всего к Солнцу Земля в начале января. То есть у нас зимой.",
        "А в Австралии в январе разгар лета. Солнце одно, расстояние одно.",
        "Всё дело в наклоне земной оси. Летом лучи падают отвесно и греют сильнее.",
        "Про что сделать следующий ролик? Пиши в комментариях.",
        "Итак:"],
 "en": ["Do you think summer is hot because Earth is closer to the Sun?",
        "No. It's a myth.",
        "Earth is closest to the Sun in early January. That's winter for the north.",
        "And in Australia, January is the middle of summer. Same Sun, same distance.",
        "It's all about Earth's tilted axis. In summer, sunlight hits more directly and heats more.",
        "What should my next video be about? Tell me in the comments.",
        "So,"],
}
TXT = {
 "ru": [["ЛЕТОМ ЖАРКО, ПОТОМУ ЧТО", "ЗЕМЛЯ БЛИЖЕ К СОЛНЦУ?"], ["НЕТ.", "ЭТО МИФ"], ["ДОКАЗАТЕЛЬСТВО 1:", "БЛИЖЕ ВСЕГО — В ЯНВАРЕ"],
        ["ДОКАЗАТЕЛЬСТВО 2:", "В АВСТРАЛИИ — ЛЕТО"], ["ВСЁ ДЕЛО", "В НАКЛОНЕ ОСИ"], ["ПРО ЧТО", "СЛЕДУЮЩИЙ РОЛИК?"]],
 "en": [["IS SUMMER HOT BECAUSE", "EARTH IS CLOSER TO THE SUN?"], ["NO.", "IT'S A MYTH"], ["PROOF 1:", "CLOSEST IN JANUARY"],
        ["PROOF 2:", "AUSTRALIA: SUMMER"], ["IT'S ALL ABOUT", "THE TILTED AXIS"], ["WHAT SHOULD BE", "NEXT?"]],
}
CHIP = {"ru": ["", "", "3 января — 147 млн км · 4 июля — 152 млн км", "Январь: у нас зима, в Австралии лето", "Наклон оси — 23,4°", ""],
        "en": ["", "", "Jan 3: 147 million km · Jul 4: 152 million km", "January: winter up north, summer in Australia", "Axial tilt: 23.4°", ""]}
LAB = {2: [(860, 1150, "ЯНВАРЬ", "JANUARY", (255, 210, 90)), (215, 1150, "ИЮЛЬ", "JULY", (150, 200, 255))],
       3: [(840, 860, "ЗИМА", "WINTER", (150, 200, 255)), (330, 1450, "ЛЕТО", "SUMMER", (255, 190, 80))],
       4: [(700, 600, "23,4°", "23.4°", (255, 255, 255))]}
NS = len(TXT["ru"])
MUSIC_STYLE = os.environ.get("MUSIC", "synthwave")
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
import wall3d as WL, pluto_globe as G, bh3d as BH
STARS = G.stars(W, H, seed=8)
TILT = math.radians(23.4)
def globe(cx, cy, R, rot, light=(-1.0, 0.0, 0.35), axial=TILT):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xs - cx) / R; ny = -(ys - cy) / R; r2 = nx * nx + ny * ny; nz = np.sqrt(np.clip(1 - r2, 0, 1))
    ca, sa = math.cos(axial), math.sin(axial)
    bx = nx * ca - ny * sa; by = nx * sa + ny * ca
    lat = np.arcsin(np.clip(by, -1, 1)); lon = np.arctan2(bx, nz) + rot
    u = (((lon / (2 * math.pi) + 0.5) % 1.0) * WL.EW).astype(np.float32); v = np.clip((0.5 - lat / math.pi) * WL.EH, 0, WL.EH - 1).astype(np.float32)
    col = cv2.remap(WL.ECOL, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    cl = cv2.remap(WL.ECLOUD, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) * 0.8
    ice = (np.abs(lat) > 1.2).astype(np.float32)[..., None]
    col = col * (1 - ice) + 0.9 * ice
    col = col * (1 - cl[..., None]) + cl[..., None] * 0.95
    lx, ly, lz = light; ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    ndl = np.clip((nx * lx + ny * ly + nz * lz) / ln, 0, 1)
    rgb = col * (ndl ** 0.8 * 1.35 + 0.015)[..., None]
    rim = (1 - nz) ** 3
    rgb += np.array([0.2, 0.45, 1.0]) * (rim * np.clip(ndl + 0.2, 0, 1) * 0.8)[..., None]
    rr = np.sqrt(r2); halo = np.exp(-np.clip(rr - 1, 0, None) * R / 14) * (rr >= 1) * np.clip((nx * lx + ny * ly) / ln / np.maximum(rr, 1e-3) + 0.3, 0, 1)
    rgb = rgb * (r2 < 1)[..., None] + np.array([0.25, 0.5, 1.1]) * (halo * 0.8)[..., None]
    a = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)
    return rgb.astype(np.float32), a.astype(np.float32)
def sun_layer(cx, cy, R, t):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) / R
    mu = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    gran = 0.93 + 0.07 * np.sin(xs * 0.11 + t * 2 + np.sin(ys * 0.09)) * np.sin(ys * 0.1 - t * 1.5)
    disk = (rr < 1) * (0.55 + 0.45 * mu ** 0.5) * gran
    rgb = np.stack([2.4 * disk, 1.45 * disk, 0.55 * disk], -1)
    glow = (np.exp(-np.clip(rr - 1, 0, None) * 6.0) * 0.8 + np.exp(-np.clip(rr - 1, 0, None) * 1.6) * 0.12) * (rr >= 1)
    rgb += np.stack([1.3 * glow, 0.65 * glow, 0.2 * glow], -1)
    a = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)
    return rgb.astype(np.float32), a.astype(np.float32)
def comp(layers, base=None):
    img = STARS.copy() if base is None else base
    for rgb, a in layers:
        img = img * (1 - a[..., None]) + rgb
    return img
def scene_pair(t, zoom=1.0):
    sr, sa = sun_layer(-120, 720, 430, t)
    er, ea = globe(700, 1260, 240 * zoom, 0.8 + 0.08 * t, light=(-0.9, 0.35, 0.3))
    return comp([(sr, sa), (er, ea)])
def bg_frame(sc, t, L):
    s = int(t * 30) + sc * 1000; k = t / max(L, 0.1)
    if sc == 0:
        return M.post(scene_pair(t), bloom=0.9, exposure=1.0, seed=s)
    if sc == 1:
        img = scene_pair(t + 3, zoom=1.0 + 0.15 * ease(k)) + max(0.0, 0.8 - t * 3)
        return M.post(img, bloom=0.9, exposure=1.0, seed=s)
    if sc == 2:
        # orbit seen from above (eccentricity exaggerated); Sun at the focus, Earth travels to perihelion (January, right)
        a_, b_, c_ = 330.0, 300.0, 140.0; cx0 = 540 - c_; cy0 = 1150
        ang = math.pi * (1 - ease(min(1.0, k * 1.25)))       # from aphelion (left) to perihelion (right)
        ex, ey = cx0 + a_ * math.cos(ang), cy0 - b_ * math.sin(ang)
        sr, sa = sun_layer(540, 1150, 70, t)
        er, ea = globe(ex, ey, 44, 0.5 + t, light=(540 - ex, -(1150 - ey) + 1e-3, 60))
        out = M.post(comp([(sr, sa), (er, ea)]), bloom=0.9, exposure=1.0, seed=s)
        im = Image.fromarray(out); d = ImageDraw.Draw(im, "RGBA")
        pts = [(cx0 + a_ * math.cos(q), cy0 - b_ * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 160)]
        for i_ in range(0, 160, 2): d.line([pts[i_], pts[(i_ + 1) % 160]], fill=(255, 255, 255, 90), width=3)
        d.line([(540, 1150), (ex, ey)], fill=(255, 220, 120, 170), width=3)
        arr = np.asarray(im).astype(np.float32) / 255
        arr = arr * (1 - ea[..., None]) + np.clip(er, 0, 1) * ea[..., None]
        return (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    if sc in (3, 4):
        er, ea = globe(560, 1160, 380, 1.6 + 0.1 * t, light=(-1.0, 0.0, 0.25))
        img = comp([(er, ea)])
        out = M.post(img, bloom=0.6, exposure=1.05, seed=s)
        im = Image.fromarray(out); d = ImageDraw.Draw(im, "RGBA")
        # sun rays from the left
        for i_ in range(7):
            y = 880 + i_ * 95; a = int(110 + 60 * math.sin(t * 3 + i_))
            d.line([(0, y), (150, y)], fill=(255, 220, 120, a), width=5); d.polygon([(150, y - 12), (178, y), (150, y + 12)], fill=(255, 220, 120, a))
        # axis
        L_ = 520; dx_, dy_ = math.sin(TILT), -math.cos(TILT)
        d.line([(560 - dx_ * L_, 1160 - dy_ * L_), (560 + dx_ * L_, 1160 + dy_ * L_)], fill=(255, 255, 255, 220), width=5)
        if sc == 4:
            for yy in range(1160 - 520, 1160 + 520, 28): d.line([(560, yy), (560, yy + 14)], fill=(255, 255, 255, 120), width=3)
            d.arc([560 - 300, 1160 - 300, 560 + 300, 1160 + 300], 270, 270 + 23.4, fill=(255, 210, 90, 255), width=6)
        # equator line (tilted)
        return np.asarray(im)
    sr, sa = sun_layer(-120 - 30 * k, 720, 430, t)
    er, ea = globe(700, 1260, 240 * (1.15 - 0.15 * ease(k)), 0.8 + 0.08 * t, light=(-0.9, 0.35, 0.3))
    return M.post(comp([(sr, sa), (er, ea)]), bloom=0.9, exposure=1.0, seed=s)

def labels(im, sc, lang):
    if sc not in LAB: return im
    d = ImageDraw.Draw(im, "RGBA"); f = B.font(54, "ExtraBold")
    for x, y, ru, en, col in LAB[sc]:
        txt = ru if lang == "ru" else en
        d.text((x, y), txt, font=f, fill=col + (255,), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 180))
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
                im = labels(im, sc, lang)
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
    import music2; bed = music2.make(total + 0.1, style=MUSIC_STYLE, seed=83)[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    mix = np.tanh((voice + bed * 0.5 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/Summer_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
