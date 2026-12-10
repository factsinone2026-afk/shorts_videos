"""Chess Short generator on the 3D board (chess3d.py). Spec = JSON file with:
  pgn, title, scenes: [{voice, txt:[line1,line2], chip, mode:"pos"|"moves", ply (position after N half-moves),
                        ply_to (for "moves"), cam:"top"|"orbit"|"low"|"side", focus:[file,rank], hl:[[f,r,"y"|"r"|"g"],...]}]
  music: style for music2
usage: python3 chess_short.py spec.json outdir      (PREVIEW=1 → only preview.jpg)
"""
import os; os.environ.setdefault("NUMBA_THREADING_LAYER", "workqueue")
import sys, os, json, math, io, subprocess, numpy as np, cv2, soundfile as sf, scipy.signal as ss
import chess, chess.pgn
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import chess3d as C, mars3d as M, branding_v2 as B, music2

spec = json.load(open(sys.argv[1])); outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
W, H, FPS = 1080, 1920, 30; RW, RH = 540, 960; SR = 44100; LEAD = 0.1
ACC = (63, 208, 182)
COL = {"y": (1.0, 0.82, 0.2), "r": (1.0, 0.3, 0.25), "g": (0.3, 0.95, 0.5), "b": (0.3, 0.6, 1.0)}

game = chess.pgn.read_game(io.StringIO(spec["pgn"]))
MOVES = list(game.mainline_moves())
def board_at(ply):
    b = game.board()
    for m in MOVES[:ply]: b.push(m)
    return b

# ---------- voice (Ruslan) ----------
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def voices():
    code = """
import sys, json, numpy as np, soundfile as sf, scipy.signal as ss, sherpa_onnx as so
spec = json.load(open(sys.argv[1])); od = sys.argv[2]
d = "/home/claude/tts/vits-piper-ru_RU-ruslan-medium/"
cfg = so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(
    model=d + "ru_RU-ruslan-medium.onnx", tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data", noise_scale=0.8, noise_scale_w=1.0)))
tts = so.OfflineTts(cfg)
for i, sc in enumerate(spec["scenes"]):
    a = tts.generate(sc["voice"], sid=0, speed=1.0)
    s = ss.resample_poly(np.array(a.samples, np.float32), 44100, a.sample_rate).astype(np.float32)
    sf.write(f"{od}/v{i}.wav", s, 44100)
"""
    subprocess.run([sys.executable, "-c", code, sys.argv[1], outdir], check=True)
    return [sf.read(f"{outdir}/v{i}.wav", dtype="float32")[0] for i in range(len(spec["scenes"]))]
CL = voices()
DUR = [LEAD + len(s) / SR + (0.35 if i < len(CL) - 1 else 0.08) for i, s in enumerate(CL)]
for i, sc in enumerate(spec["scenes"]):
    if sc.get("min"): DUR[i] = max(DUR[i], sc["min"])

# ---------- cameras ----------
def cam_for(sc, t, L):
    k = t / max(L, 0.1); mode = sc.get("cam", "top"); fx, fr = sc.get("focus", [3.5, 3.5])
    fx += 0.5; fr += 0.5
    if mode == "top":
        return (4.0, 16.0 - 0.8 * k, -2.6 + 0.3 * k), (4.0, 0.0, 4.15), 50
    if mode == "orbit":
        a = -0.5 + 0.6 * k
        return (4 + 9.5 * math.sin(a), 7.5, 4 - 9.5 * math.cos(a)), (4, 0.2, 4.2), 42
    if mode == "low":
        a = -0.35 + 0.25 * k
        a = 1.25 + 0.2 * k
        return (fx + 3.4 * math.sin(a), 2.8 - 0.3 * k, fr + 3.4 * math.cos(a)), (fx, 0.45, fr), 44
    # side
    return (fx - 4.5 + 0.6 * k, 4.2, fr - 4.0), (fx, 0.2, fr), 42

def hl_list(sc):
    return [(f, r, *COL[c]) for f, r, c in sc.get("hl", [])]

def frame_bg(sc, t, L):
    cam, tg, fov = cam_for(sc, t, L)
    if sc.get("mode") == "moves":
        p0, p1 = sc["ply"], sc["ply_to"]; n = p1 - p0
        per = L / max(n, 1); i = min(n - 1, int(t / per)); u = (t - i * per) / per
        b = board_at(p0 + i); mv = MOVES[p0 + i]
        cells = C.cells_from_board(b)
        fr_, ff_ = chess.square_rank(mv.from_square), chess.square_file(mv.from_square)
        tr_, tf_ = chess.square_rank(mv.to_square), chess.square_file(mv.to_square)
        code = cells[fr_, ff_]
        if u < 0.65:
            q = ease(u / 0.65); cells[fr_, ff_] = 0
            if q > 0.85: cells[tr_, tf_] = 0
            lift = 0.25 * math.sin(math.pi * q) * (2.0 if (code - 1) % 6 == 1 else 1.0)
            moving = (code, ff_ + 0.5 + (tf_ - ff_) * q, lift, fr_ + 0.5 + (tr_ - fr_) * q)
        else:
            cells = C.cells_from_board(board_at(p0 + i + 1)); moving = None
        hl = [(ff_, fr_, *COL["y"]), (tf_, tr_, *COL["y"])] + hl_list(sc)
        img = C.render(cells, cam, target=tg, w=RW, h=RH, fov=fov, moving=moving, hl=hl)
    else:
        cells = C.cells_from_board(board_at(sc["ply"]))
        img = C.render(cells, cam, target=tg, w=RW, h=RH, fov=fov, hl=hl_list(sc))
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
    return M.post(img, bloom=0.45, exposure=1.05, seed=int(t * 30))

# ---------- text ----------
def headline(im, lines, t, instant=False):
    d = ImageDraw.Draw(im, "RGBA"); a = 1.0 if instant else ease(t / 0.25)
    y = 150
    for i, ln in enumerate(lines):
        size = 74 if i == 0 else 92
        f = B.font(size, "ExtraBold")
        while d.textlength(ln, font=f) > W - 90: size -= 4; f = B.font(size, "ExtraBold")
        w_ = d.textlength(ln, font=f)
        col = (255, 255, 255) if i == 0 else ACC
        d.text(((W - w_) / 2, y), ln, font=f, fill=col + (int(255 * a),), stroke_width=6, stroke_fill=(0, 0, 0, int(200 * a)))
        y += size + 22
    return im
def chip(im, text, t):
    if not text: return im
    d = ImageDraw.Draw(im, "RGBA"); f = B.font(50, "ExtraBold"); a = ease((t - 0.15) / 0.3)
    words = text.split(" "); lines = [""]
    for w_ in words:
        if d.textlength((lines[-1] + " " + w_).strip(), font=f) > W - 160: lines.append(w_)
        else: lines[-1] = (lines[-1] + " " + w_).strip()
    y = 1560
    for ln in lines:
        w_ = d.textlength(ln, font=f)
        d.rounded_rectangle([(W - w_) / 2 - 22, y - 10, (W + w_) / 2 + 22, y + 64], 18, fill=(0, 0, 0, int(160 * a)))
        d.text(((W - w_) / 2, y), ln, font=f, fill=(255, 255, 255, int(255 * a)))
        y += 82
    return im

SC = spec["scenes"]
if os.environ.get("PREVIEW"):
    ims = []
    for i, sc in enumerate(SC):
        bg = frame_bg(sc, DUR[i] * 0.6, DUR[i])
        im = chip(headline(Image.fromarray(bg).convert("RGBA"), sc["txt"], 1, True), sc.get("chip", ""), 1)
        ims.append(np.asarray(im.convert("RGB").resize((360, 640))))
    cv2.imwrite(f"{outdir}/preview.jpg", np.hstack(ims)[..., ::-1]); print([round(d, 1) for d in DUR]); sys.exit()

# ---------- render scenes ----------
files = []; first = None
for i, sc in enumerate(SC):
    out = f"{outdir}/s{i}.mp4"; n = int(round(DUR[i] * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for f in range(n):
        t = f / FPS
        im = Image.fromarray(frame_bg(sc, t, DUR[i])).convert("RGBA")
        im = chip(headline(im, sc["txt"], t, instant=(i == 0)), sc.get("chip", ""), t)
        if i == len(SC) - 1 and first is not None:          # loop: blend into the first frame at the end
            k = ease((f - (n - 12)) / 12) if f >= n - 12 else 0
            if k > 0: im = Image.blend(im.convert("RGB"), first, k).convert("RGBA")
        rgb = im.convert("RGB")
        if i == 0 and f == 0: first = rgb.copy()
        p.stdin.write(rgb.tobytes())
    p.stdin.close(); p.wait(); files.append(out); print("scene", i, "done", flush=True)

total = sum(DUR); voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0
for d, s_ in zip(DUR, CL):
    j = int((t0 + LEAD) * SR); voice[j:j + len(s_)] += s_; t0 += d
voice = voice[:int(total * SR)]; voice = voice / (np.abs(voice).max() + 1e-6) * 0.95
bed = music2.make(total + 0.1, style=spec.get("music", "pulse"), seed=5)[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same"); duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
tt = np.arange(len(voice)) / SR; edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)
mix = np.tanh((voice + bed * 0.45 * duck) * 1.1) / np.tanh(1.1) * 0.97 * edge
sf.write(f"{outdir}/audio.wav", np.stack([mix, mix], 1), SR)
open(f"{outdir}/list.txt", "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
out = f"{outdir}/{spec.get('name', 'chess')}.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{outdir}/list.txt", "-i", f"{outdir}/audio.wav",
                "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "fast", "-crf", "25", "-maxrate", "6M", "-bufsize", "12M",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
print(out, round(total, 1), "s")
