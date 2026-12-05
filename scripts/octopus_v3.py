"""Octopus Short v3: octopus_voice.py + branded outro + seamless loop (bridge line lands on the first frame).
usage: python3 octopus_v3.py <ru|en> <out.mp4>"""
import sys, math, json, subprocess, numpy as np, soundfile as sf, sherpa_onnx as so
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import os
D = os.environ.get("TTS_MODELS", "/home/claude/tts") + "/"
W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"

LANG = sys.argv[1]
OUT = sys.argv[2]

if LANG == "ru":
    TITLE = ["У ОСЬМИНОГА", "3 СЕРДЦА?!"]
    LINES = [
        "У осьминога три сердца.",
        "Два из них качают кровь через жабры.",
        "А третье гонит её по всему телу.",
        "И кровь у него не красная, а голубая!",
        "Всё дело в меди: она переносит кислород вместо железа.",
        "Подпишись на «Факты за минуту» — новый факт каждый день.",
        "И запомни:",
    ]
else:
    TITLE = ["AN OCTOPUS HAS", "3 HEARTS?!"]
    LINES = [
        "An octopus has three hearts.",
        "Two of them pump blood through the gills.",
        "The third one pushes it around the whole body.",
        "And its blood isn't red. It's blue!",
        "That's because of copper, which carries oxygen instead of iron.",
        "Follow Facts in One for a new fact every day.",
        "And remember,",
    ]

# ---------- voice ----------
def tts_engine():
    if LANG == "ru":
        d = D + "vits-piper-ru_RU-ruslan-medium/"
        m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(
            model=d + "ru_RU-ruslan-medium.onnx", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=4)
        return so.OfflineTts(so.OfflineTtsConfig(model=m)), 0
    d = D + "kokoro-en-v0_19/"
    m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(
        model=d + "model.onnx", voices=d + "voices.bin", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=4)
    return so.OfflineTts(so.OfflineTtsConfig(model=m)), 6

tts, sid = tts_engine()
SR = 44100
import scipy.signal as ss
lead = 0.12
pieces, timings, t = [np.zeros(int(SR * lead), np.float32)], [], lead
for line in LINES:
    a = tts.generate(line, sid=sid, speed=1.05)
    s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
    # trim silence
    nz = np.where(np.abs(s) > 0.01)[0]
    s = s[max(0, nz[0] - 800): nz[-1] + 800]
    dur = len(s) / SR
    timings.append((t, t + dur))
    gap = 0.35 if line is not LINES[-1] else 0.08
    if line is LINES[-2]: gap = 0.5
    pieces += [s, np.zeros(int(SR * gap), np.float32)]
    t += dur + gap
    timings[-1] = (timings[-1][0], t)
voice = np.concatenate(pieces)
voice = voice / (np.abs(voice).max() + 1e-6) * 0.9
TOTAL = len(voice) / SR

# soft ambient pad (self-generated, no copyright)
tt = np.arange(len(voice)) / SR
chords = [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 329.63)]
pad = np.zeros_like(tt)
seg = 4.0
for i, ch in enumerate(chords * 20):
    st = i * seg
    if st > TOTAL: break
    m = (tt >= st) & (tt < st + seg + 1)
    env = np.clip(np.minimum((tt[m] - st) / 1.0, (st + seg + 1 - tt[m]) / 1.0), 0, 1)
    for f in ch:
        pad[m] += env * (np.sin(2 * np.pi * f * tt[m]) + 0.3 * np.sin(2 * np.pi * f * 2 * tt[m]))
pad = pad / (np.abs(pad).max() + 1e-6) * 0.16
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music
from outro import outro_frame
bed = music.make_track(TOTAL + 0.1, seed=7, style="lofi")[:len(voice)]
bed = np.pad(bed, (0, len(voice) - len(bed)))
env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
duck = 1 - 0.40 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
edge = np.clip(np.minimum(tt / 0.03, (TOTAL - tt) / 0.03), 0, 1)
mix = (voice + bed * 0.42 * duck)
mix = np.tanh(mix * 1.1) / np.tanh(1.1) * 0.97 * edge
mix = np.stack([mix, mix], 1)
sf.write(f"/tmp/audio_{LANG}.wav", mix, SR)

# ---------- visuals ----------
def font(size, weight="Black"):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_name(weight)
    except Exception: f.set_variation_by_axes([900])
    return f

F_TITLE, F_CAP, F_SMALL = font(110), font(76), font(44, "Bold")

def bg(blue_amt):
    y = np.linspace(0, 1, H)[:, None]
    top = np.array([20, 18, 60]) * (1 - blue_amt) + np.array([8, 40, 90]) * blue_amt
    bot = np.array([5, 70, 110]) * (1 - blue_amt) + np.array([0, 120, 170]) * blue_amt
    g = top * (1 - y) + bot * y
    return np.repeat(g[:, None, :], W, 1).astype(np.uint8)

rng = np.random.default_rng(3)
bubbles = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(6, 22), rng.uniform(40, 110)) for _ in range(28)]

def heart(d, cx, cy, s, col):
    pts = []
    for k in range(60):
        th = 2 * math.pi * k / 60
        x = 16 * math.sin(th) ** 3
        y = -(13 * math.cos(th) - 5 * math.cos(2 * th) - 2 * math.cos(3 * th) - math.cos(4 * th))
        pts.append((cx + x * s, cy + y * s))
    d.polygon(pts, fill=col)

def octopus(img, t, blue_amt, hearts_on, hearts_split):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W // 2, 1060 + 18 * math.sin(t * 1.6)
    body = tuple(int(v) for v in (np.array([235, 90, 120]) * (1 - blue_amt) + np.array([90, 140, 255]) * blue_amt))
    # tentacles
    for i in range(8):
        base = cx - 210 + i * 60
        pts = []
        for k in range(26):
            u = k / 25
            x = base + (i - 3.5) * 55 * u + 38 * math.sin(t * 2.2 + i * 0.9 + u * 5) * u
            y = cy + 120 + u * 360
            pts.append((x, y))
        for k in range(len(pts) - 1):
            w = int(46 * (1 - k / 26) + 8)
            d.line([pts[k], pts[k + 1]], fill=body, width=w)
            d.ellipse([pts[k][0] - w / 2, pts[k][1] - w / 2, pts[k][0] + w / 2, pts[k][1] + w / 2], fill=body)
    # head
    d.ellipse([cx - 240, cy - 330, cx + 240, cy + 190], fill=body)
    # eyes
    blink = 1 if ((t + 2.0) % 4.0) > 0.15 else 0.15
    for ex in (-95, 95):
        d.ellipse([cx + ex - 48, cy - 60 - 52 * blink, cx + ex + 48, cy - 60 + 52 * blink], fill=(255, 255, 255))
        d.ellipse([cx + ex - 22, cy - 50 - 24 * blink, cx + ex + 22, cy - 50 + 24 * blink], fill=(25, 25, 40))
    d.arc([cx - 50, cy + 20, cx + 50, cy + 80], 20, 160, fill=(60, 20, 40), width=8)
    # hearts
    if hearts_on > 0:
        beat = 1 + 0.12 * max(0, math.sin(t * 7))
        hc = (255, 40, 70, int(255 * hearts_on)) if blue_amt < 0.5 else (40, 120, 255, int(255 * hearts_on))
        for k, hx in enumerate((-140, 0, 140)):
            s = 3.2 * beat * (1.15 if k == 1 else 1)
            hy = cy - 215
            if k != 1: hy += 40 * hearts_split
            heart(d, cx + hx, hy, s, hc)

def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        tst = (cur + " " + w_).strip()
        if d.textlength(tst, font=f) <= maxw: cur = tst
        else: lines.append(cur); cur = w_
    lines.append(cur)
    return lines

def draw_text_block(d, lines, f, y0, col=(255, 255, 255), stroke=(0, 0, 0)):
    for i, ln in enumerate(lines):
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2, y0 + i * f.size * 1.18), ln, font=f, fill=col, stroke_width=8, stroke_fill=stroke)

proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                         "-i", "-", "-i", f"/tmp/audio_{LANG}.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                        stdin=subprocess.PIPE)
nfr = int(TOTAL * FPS)
_tmp = ImageDraw.Draw(Image.new("RGB",(10,10)))
sz = 110
while max(_tmp.textlength(x, font=font(sz)) for x in TITLE) > W - 100: sz -= 4
F_T = font(sz)
bg_cache = {}
def scene_frame(t):
    blue_amt = float(np.clip((t - timings[3][0] + 0.3) / 0.8, 0, 1))
    return t, blue_amt
OUT_A, OUT_B = timings[-2][0] - 0.1, timings[-1][0] - 0.05
first = None
for fi in range(nfr):
    t = fi / FPS
    if OUT_A <= t < OUT_B:
        proc.stdin.write(outro_frame(t - OUT_A, LANG).convert("RGB").tobytes()); continue
    if t >= OUT_B:
        # bridge: fade from the outro into the exact first frame of the video
        k = min(1.0, (t - OUT_B) / 0.25)
        im = Image.blend(outro_frame(OUT_B - OUT_A, LANG).convert("RGB"), first, k) if k < 1 else first
        proc.stdin.write(im.tobytes()); continue
    blue_amt = float(np.clip((t - timings[3][0] + 0.3) / 0.8, 0, 1))
    key = round(blue_amt, 2)
    if key not in bg_cache: bg_cache[key] = bg(key)
    img = Image.fromarray(bg_cache[key].copy())
    d = ImageDraw.Draw(img, "RGBA")
    for (bx, by, r, sp) in bubbles:
        y = (by - t * sp) % (H + 60) - 30
        x = bx + 12 * math.sin(t + by)
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255, 70), width=3)
    hearts_on = float(np.clip((t - timings[0][0]) / 0.4, 0, 1))
    hearts_split = float(np.clip((t - timings[1][0]) / 0.5, 0, 1))
    octopus(img, t, blue_amt, hearts_on, hearts_split)
    d = ImageDraw.Draw(img, "RGBA")
    # title (top)
    pop = min(1.0, t / 0.35)
    draw_text_block(d, TITLE, F_T, 170 - (1 - pop) * 80, col=(255, 225, 60))
    # caption (bottom)
    cur = None
    for i, (a, b) in enumerate(timings[:-2]):
        if a - 0.1 <= t <= b + 0.3: cur = i
    if cur is not None:
        lines = wrap(d, LINES[cur], F_CAP, W - 140)
        yb = 1330 - (len(lines) - 1) * 45
        pad_ = 30
        hh = len(lines) * F_CAP.size * 1.18
        d.rounded_rectangle([50, yb - pad_, W - 50, yb + hh + pad_ - 10], radius=40, fill=(0, 0, 0, 120))
        draw_text_block(d, lines, F_CAP, yb)
    # progress bar
    d.rectangle([0, H - 14, int(W * t / TOTAL), H], fill=(255, 225, 60))
    if first is None: first = img.convert("RGB").copy()
    proc.stdin.write(img.tobytes())
proc.stdin.close(); proc.wait()
print(OUT, round(TOTAL, 1), "s")
