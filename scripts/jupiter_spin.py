"""Short 'The biggest planet spins the fastest' (Jupiter) — 3D ray-traced oblate Jupiter (jupiter3d.py), moving camera,
left-aligned headline layout, progress-ring clocks, speed bars, flattening outline. Branded outro + loop bridge.
usage: python3 jupiter_spin.py <outdir>        (PREVIEW=1 -> preview.jpg of key frames)
Facts (NASA NSSDC Jupiter fact sheet): day 9.9259 h; eq radius 71,492 km, polar 66,854 km (diff in diameter 9,276 km);
eq. radius 11.2x Earth; eq. speed = 2*pi*71492/9.925 = 45,260 km/h vs Earth 1,674 km/h (27x).
"""
import sys, os, subprocess, math, numpy as np, soundfile as sf, scipy.signal as ss, cv2
import sherpa_onnx as so
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B, music, mars3d as M, jupiter3d as J
from outro import outro_frame

outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True); FR = f"{outdir}/frames"; os.makedirs(FR, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
W, H, FPS = 1080, 1920, 30; RW, RH = 720, 1280
NS = 6  # content scenes

VOICE = {
 "ru": ["Самая большая планета вращается быстрее всех.",
        "Юпитер в одиннадцать раз шире Земли.",
        "Но сутки на нём длятся меньше десяти часов.",
        "Его экватор несётся со скоростью сорок пять тысяч километров в час.",
        "Это в двадцать семь раз быстрее, чем у Земли.",
        "Поэтому Юпитер сплюснут: от полюса до полюса он на девять тысяч триста километров короче, чем по экватору.",
        "Подпишись на «Факты за минуту» — новый факт каждый день.",
        "И запомни:"],
 "en": ["The biggest planet spins the fastest.",
        "Jupiter is eleven times wider than Earth.",
        "Yet a day there lasts less than ten hours.",
        "Its equator races along at forty-five thousand kilometers per hour.",
        "That's twenty-seven times faster than Earth's.",
        "So Jupiter is squashed: pole to pole, it's nine thousand three hundred kilometers shorter than across the equator.",
        "Follow Facts in One for a new fact every day.",
        "And remember,"],
}
TXT = {
 "ru": [["САМАЯ БОЛЬШАЯ", "ПЛАНЕТА", "*ВРАЩАЕТСЯ", "*БЫСТРЕЕ ВСЕХ"], ["ЮПИТЕР", "*В 11 РАЗ", "*ШИРЕ ЗЕМЛИ"], ["СУТКИ НА ЮПИТЕРЕ", "*МЕНЬШЕ 10 ЧАСОВ"],
        ["СКОРОСТЬ ЭКВАТОРА", "*45 000 КМ/Ч"], ["В 27 РАЗ", "*БЫСТРЕЕ ЗЕМЛИ"], ["ЮПИТЕР", "*СПЛЮСНУТ"]],
 "en": [["THE BIGGEST", "PLANET", "*SPINS THE", "*FASTEST"], ["JUPITER IS", "*11× WIDER", "*THAN EARTH"], ["A DAY ON JUPITER", "*UNDER 10 HOURS"],
        ["EQUATOR SPEED", "*45,000 KM/H"], ["27 TIMES", "*FASTER THAN EARTH"], ["JUPITER IS", "*SQUASHED"]],
}
LBL = {
 "ru": dict(earth="ЗЕМЛЯ", jup="ЮПИТЕР", eday="24 ч", jday="9 ч 56 мин", espd="1 670 км/ч", jspd="45 000 км/ч", flat="−9 300 км", eq="142 984 км", pol="133 708 км"),
 "en": dict(earth="EARTH", jup="JUPITER", eday="24 h", jday="9 h 56 min", espd="1,670 km/h", jspd="45,000 km/h", flat="−9,300 km", eq="142,984 km", pol="133,708 km"),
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
        a = tts.generate(line, sid=sid, speed=1.08)
        s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]; out.append(s[max(0, nz[0] - 600): nz[-1] + 600])
    return out
CLIPS = {l: voices(l) for l in ("ru", "en")}
LEAD = 0.05
def durs(lang):
    ds = []
    for i, s in enumerate(CLIPS[lang]):
        tail = 0.06 if i == 7 else 0.25
        d = LEAD + len(s) / SR + tail
        if i < 7: d = max(2.0, d)
        ds.append(d)
    return ds
D = {l: durs(l) for l in ("ru", "en")}
BGD = [max(D["ru"][i], D["en"][i]) for i in range(NS)]

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def eout(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

# ---------------------------------------------------------------- 3D backgrounds (shared by both languages)
SUN = (-0.55, 0.3, 0.78)
def bg_frame(sc, t, L):
    k = t / L; info = None
    if sc == 0:   # hook: close, pushing in, planet visibly spinning
        img, info = J.render((0.05 - 0.1 * k, 0.3, 3.3 - 0.35 * k), (0, 0.5, 0), 50, 30 + 24 * t, w=RW, h=RH, sun=SUN)
    elif sc == 1:  # pull back to reveal tiny Earth
        z = 3.3 + 2.6 * eout(t / 1.6)
        img, info = J.render((0.35, 0.2, z), (0.05, -0.15, 0), 50, 30 + 24 * (BGD[0] + t), w=RW, h=RH, sun=SUN,
                             earth=((0.0, -1.42, 1.1), 1 / 11.21, 100 + 40 * t))
    elif sc == 2:  # high in frame, clocks below
        img, info = J.render((-0.3, 0.15, 4.9 - 0.2 * k), (-0.05, -1.05, 0), 46, 60 + 40 * t, w=RW, h=RH, sun=SUN)
    elif sc == 3:  # grazing view along the equator
        img, info = J.render((0.0, 0.12, 1.75), (0.9, -0.35, 0), 64, 90 * t, w=RW, h=RH, sun=(-0.3, 0.35, 0.9))
    elif sc == 4:  # dim slow orbit backdrop for bars
        a = -0.5 + 0.3 * k
        img, info = J.render((4.2 * math.sin(a), 0.9, 4.2 * math.cos(a)), (0, 0.9, 0), 48, 200 + 30 * t, w=RW, h=RH, sun=SUN, exposure=0.55)
    else:          # face-on, no tilt, for the flattening outline
        img, info = J.render((0, 0, 6.3 - 0.5 * k), (0, -0.1, 0), 46, 300 + 30 * t, w=RW, h=RH, sun=(-0.35, 0.25, 0.9), tilt=0.0)
    out = M.post(img, bloom=0.45, seed=int(t * 30) + sc * 1000)
    return cv2.resize(out, (W, H), interpolation=cv2.INTER_LANCZOS4), info

nb = sum(int(round(d * FPS)) for d in BGD)
BBOX5 = f"{FR}/bbox5.npy"
if not os.path.exists(f"{FR}/done") and not os.environ.get("PREVIEW"):
    import time; t0 = time.time(); kk = 0; boxes = []
    for sc, L in enumerate(BGD):
        for f in range(int(round(L * FPS))):
            fn = f"{FR}/s{sc}_{f:04d}.jpg"
            img, info = bg_frame(sc, f / FPS, L)
            if sc == 5: boxes.append(info["bbox"])
            cv2.imwrite(fn, img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95]); kk += 1
            if kk % 90 == 0: print(f"{kk}/{nb} frames, {time.time() - t0:.0f}s", flush=True)
    np.save(BBOX5, np.array(boxes, np.float32)); open(f"{FR}/done", "w").write("ok")

# ---------------------------------------------------------------- overlays
X0 = 92
def headline(im, lines, t, acc, instant=False, y=190):
    """left-aligned two-line headline with an accent bar (different layout from earlier centred videos)."""
    d = ImageDraw.Draw(im, "RGBA")
    maxw = W - X0 - 150
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow); items = []; yy = y
    for i, ln in enumerate(lines):
        a = 1.0 if instant else eout((t - 0.08 * i) / 0.3)
        accent = ln.startswith("*"); ln = ln.lstrip("*"); s = 104 if accent else 72
        while d.textlength(ln, font=B.font(s, "ExtraBold")) > maxw: s -= 3
        f = B.font(s, "ExtraBold"); dx = (1 - a) * -40
        if a > 0:
            col = acc if accent else (255, 255, 255)
            items.append((X0 + 34 + dx, yy, ln, f, col, a)); gd.text((X0 + 34 + dx, yy + 5), ln, font=f, fill=(0, 0, 0, int(210 * a)))
        yy += int(s * 1.18)
    glow = glow.filter(ImageFilter.GaussianBlur(12)); im = Image.alpha_composite(im, glow); d = ImageDraw.Draw(im, "RGBA")
    ab = 1.0 if instant else eout(t / 0.25)
    d.rounded_rectangle([X0, y + 6, X0 + 12, y + 6 + (yy - y - 14) * ab], radius=6, fill=acc + (255,))
    for x, y2, ln, f, col, a in items: d.text((x, y2), ln, font=f, fill=col + (int(255 * a),))
    return im

def panel(d, box, a):
    d.rounded_rectangle(box, radius=34, fill=(10, 12, 20, int(170 * a)), outline=(255, 255, 255, int(40 * a)), width=2)

def clocks(im, lang, t, acc):
    d = ImageDraw.Draw(im, "RGBA"); a = eout(t / 0.25); L = LBL[lang]
    panel(d, [70, 1000, 900, 1430], a)
    for i, (cx, frac, name, val, col) in enumerate(((270, 1.0, L["earth"], L["eday"], (120, 170, 255)),
                                                    (690, 9.9259 / 24, L["jup"], L["jday"], acc))):
        k = eout((t - 0.15 - 0.15 * i) / 0.7) * frac; cy, R = 1160, 105
        d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(255, 255, 255, int(60 * a)), width=20)
        if k > 0: d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * k, fill=col + (255,), width=20)
        ang = math.radians(-90 + 360 * k)
        d.line([(cx, cy), (cx + 0.62 * R * math.cos(ang), cy + 0.62 * R * math.sin(ang))], fill=(255, 255, 255, int(230 * a)), width=8)
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(255, 255, 255, int(255 * a)))
        f1 = B.font(40, "SemiBold"); f2 = B.font(50, "ExtraBold")
        w1 = d.textlength(name, font=f1); w2 = d.textlength(val, font=f2)
        d.text((cx - w1 / 2, 1290), name, font=f1, fill=(210, 215, 228, int(255 * a)))
        d.text((cx - w2 / 2, 1342), val, font=f2, fill=col + (int(255 * a),))
    return im

def speed_streaks(im, t, acc):
    d = ImageDraw.Draw(im, "RGBA"); r = np.random.default_rng(3)
    for i in range(26):
        y = r.uniform(700, 1400); sp = r.uniform(900, 1600); ln = r.uniform(120, 320)
        x = (r.uniform(0, W + 400) - sp * t) % (W + 400) - 200
        d.line([(x, y), (x + ln, y)], fill=(255, 245, 225, int(r.uniform(40, 110))), width=int(r.uniform(2, 5)))
    return im

def bars(im, lang, t, acc):
    d = ImageDraw.Draw(im, "RGBA"); a = eout(t / 0.25); L = LBL[lang]
    panel(d, [70, 980, 900, 1430], a)
    full = 720; ratio = 1674 / 45260
    for i, (name, val, col, frac) in enumerate(((L["earth"], L["espd"], (120, 170, 255), ratio), (L["jup"], L["jspd"], acc, 1.0))):
        y = 1040 + i * 200; k = eout((t - 0.1 - 0.1 * i) / 0.6)
        f1 = B.font(40, "SemiBold"); f2 = B.font(46, "ExtraBold")
        d.text((115, y), name, font=f1, fill=(210, 215, 228, int(255 * a)))
        wv = d.textlength(val, font=f2); d.text((855 - wv, y - 4), val, font=f2, fill=col + (int(255 * a),))
        d.rounded_rectangle([115, y + 62, 115 + full, y + 112], radius=25, fill=(255, 255, 255, int(28 * a)))
        if k > 0: d.rounded_rectangle([115, y + 62, 115 + max(50, full * frac * k), y + 112], radius=25, fill=col + (255,))
    return im

def outline(im, lang, t, acc, box):
    """dashed circle of the equatorial radius around the squashed disc + polar gap marker."""
    x0, y0, x1, y1 = [v * W / RW for v in box]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; R = (x1 - x0) / 2; Rp = (y1 - y0) / 2
    d = ImageDraw.Draw(im, "RGBA"); k = eout((t - 0.2) / 0.8)
    n = 72
    for i in range(int(n * k)):
        if i % 2: continue
        a0 = 360 * i / n - 90
        d.arc([cx - R - 6, cy - R - 6, cx + R + 6, cy + R + 6], a0, a0 + 360 / n, fill=(255, 255, 255, 220), width=5)
    b = eout((t - 1.0) / 0.4)
    if b > 0:
        for sgn in (-1, 1):
            ya, yb = cy + sgn * Rp, cy + sgn * (R + 6)
            d.line([(cx, ya), (cx, yb)], fill=acc + (int(255 * b),), width=7)
        f = B.font(54, "ExtraBold"); s = LBL[lang]["flat"]; w = d.textlength(s, font=f)
        tx, ty = cx - w / 2, cy + R + 28
        d.rounded_rectangle([tx - 24, ty - 6, tx + w + 24, ty + 68], radius=20, fill=(10, 12, 20, int(190 * b)))
        d.text((tx, ty), s, font=f, fill=acc + (int(255 * b),))
    c = eout((t - 3.0) / 0.4)   # second beat: both diameters
    if c > 0:
        L = LBL[lang]; f = B.font(44, "ExtraBold"); wc = (255, 255, 255, int(255 * c))
        d.line([(cx - R, cy), (cx + R, cy)], fill=wc, width=5); d.line([(cx, cy - Rp), (cx, cy + Rp)], fill=wc, width=5)
        for txt, (x, y) in ((L["eq"], (cx - R + 30, cy - 74)), (L["pol"], (cx + 26, cy - Rp + 40))):
            w = d.textlength(txt, font=f)
            d.rounded_rectangle([x - 16, y - 4, x + w + 16, y + 58], radius=16, fill=(10, 12, 20, int(200 * c)))
            d.text((x, y), txt, font=f, fill=wc)
    return im

def compose(sc, lang, t, base, acc, box5=None):
    im = base.convert("RGBA")
    if sc == 2: im = clocks(im, lang, t, acc)
    if sc == 3: im = speed_streaks(im, t, acc)
    if sc == 4: im = bars(im, lang, t, acc)
    if sc == 5 and box5 is not None: im = outline(im, lang, t, acc, box5)
    return headline(im, TXT[lang][sc], t, acc, instant=(sc == 0))

def first_frame(lang, acc):
    return compose(0, lang, 0, Image.open(f"{FR}/s0_0000.jpg"), acc)

if os.environ.get("PREVIEW"):
    ims = []
    lang = os.environ.get("PREVIEW_LANG", "ru"); acc = B.THEMES[lang]["acc"]
    for sc in range(NS):
        t = 0.0 if sc == 0 else (4.0 if sc == 5 else min(BGD[sc] - 0.1, 2.0))
        bg, info = bg_frame(sc, t, BGD[sc])
        im = compose(sc, lang, t, Image.fromarray(bg), acc, info["bbox"])
        im.convert("RGB").save(f"{outdir}/full_{lang}_{sc}.jpg", quality=88)
        ims.append(np.asarray(im.convert("RGB").resize((360, 640))))
    cv2.imwrite(f"{outdir}/preview_{lang}.jpg", np.hstack(ims)[..., ::-1]); print(BGD, D); sys.exit()

BOX5 = np.load(BBOX5)
for lang in ("ru", "en"):
    acc = B.THEMES[lang]["acc"]; ds = D[lang]; files = []
    ff = first_frame(lang, acc)
    for sc, dur in enumerate(ds):
        out = f"{outdir}/{lang}_s{sc}.mp4"; tmp = out[:-4] + ".tmp.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-crf", "21", "-maxrate", "14M", "-bufsize", "20M", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        n = int(round(dur * FPS))
        for f in range(n):
            t = f / FPS
            if sc < NS:
                fi = min(f, int(round(BGD[sc] * FPS)) - 1)
                im = compose(sc, lang, t, Image.open(f"{FR}/s{sc}_{fi:04d}.jpg"), acc, BOX5[fi] if sc == 5 else None)
            elif sc == NS:
                im = outro_frame(t, lang)
            else:
                k = ease(t / max(min(0.5, dur), 0.05))
                im = Image.blend(outro_frame(2.4 + t, lang), ff, k) if k < 1 else ff
            p.stdin.write(im.convert("RGB").tobytes())
        p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); files.append(out)
    total = sum(ds); clips = CLIPS[lang]
    voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
    for d, s in zip(ds, clips):
        i = int((t0 + LEAD) * SR); voice[i:i + len(s)] += s; t0 += d
    voice = voice[:int(total * SR)]; voice = voice / (np.abs(voice).max() + 1e-6) * 0.95
    tt = np.arange(len(voice)) / SR
    bed = music.make_track(total + 0.1, seed=33, style="lofi")[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.4 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
    mix = np.tanh((voice + bed * 0.42 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
    wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{lang}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/JupiterSpin_{lang.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, round(total, 1), "s", flush=True)
