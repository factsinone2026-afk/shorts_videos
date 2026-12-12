"""Mix for chess_story.py videos: voice cues from cfg.json, move clicks, booms, whooshes, music2 bed with ducking.
usage: python3 chess_audio.py WORKDIR OUT.mp4"""
import sys, os, json, numpy as np, soundfile as sf, scipy.signal as ss, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import music2
WD, OUTF = sys.argv[1], sys.argv[2]; SR = 48000
cfg = json.load(open(f"{WD}/cfg.json")); tl = json.load(open(f"{WD}/out/timeline.json"))
TOTAL, END0, INTRO, TEACH = tl["TOTAL"], tl["END0"], tl["INTRO"], tl.get("TEACH", 0.0)
st = {int(k): v for k, v in tl["starts"].items()}; moves = json.load(open(f"{WD}/moves.json")); NM = len(moves)
N = int((TOTAL + 0.5) * SR); rng = np.random.default_rng(7)
def load(p):
    a, sr = sf.read(p); a = a.mean(1) if a.ndim > 1 else a
    a = ss.resample_poly(a, SR, sr); return a / (np.abs(a).max() + 1e-9) * 0.9
vo = np.zeros(N); placed = {}
for cue in cfg["cues"]:
    key, base = cue[0], cue[1]
    if base == "t": t = cue[2]
    elif base == "after": t = placed[cue[2]] + cue[3]
    elif base == "ply": t = st[cue[2]] + cue[3]
    elif base == "end0": t = END0 + cue[2]
    elif base == "end": t = END0 + TEACH + cue[2]
    a = load(f"{WD}/v/{key}.wav"); i = int(t * SR); vo[i:i + len(a)] += a[:max(0, N - i)]; placed[key] = t + len(a) / SR
def click(strength=1.0, cap=False):
    L = int(0.09 * SR); n = rng.standard_normal(L) * np.exp(-np.arange(L) / (0.008 * SR))
    b, a = ss.butter(2, [900 / (SR / 2), 4200 / (SR / 2)], "band"); x = ss.lfilter(b, a, n)
    tone = np.sin(2 * np.pi * (420 if cap else 620) * np.arange(L) / SR) * np.exp(-np.arange(L) / (0.02 * SR)) * 0.35
    return (x / np.abs(x).max() * 0.6 + tone) * strength * (1.3 if cap else 1.0)
def boom():
    L = int(1.6 * SR); t = np.arange(L) / SR
    return np.sin(2 * np.pi * (55 * np.exp(-t * 1.5) + 30) * t) * np.exp(-t * 2.2) * 1.2
def whoosh(L=0.45):
    n = rng.standard_normal(int(L * SR)); env = np.sin(np.linspace(0, np.pi, len(n))) ** 2
    b, a = ss.butter(2, [300 / (SR / 2), 3000 / (SR / 2)], "band"); return ss.lfilter(b, a, n) * env * 0.25
sfx = np.zeros(N)
for i in range(1, NM + 1):
    d = tl["plan"][str(i)]["d"]; t = st[i] + min(0.18, d * 0.6); san = moves[i - 1]["san"]
    c = click(0.5 if d < 0.3 else 0.8, any(ch in san for ch in "x+#")); j = int(t * SR); sfx[j:j + len(c)] += c[:N - j]
b = boom(); j = int((st[NM] + 0.18) * SR); sfx[j:j + len(b)] += b[:N - j] * 0.9
b = boom(); j = int(0.05 * SR); sfx[j:j + len(b)] += b[:N - j] * 0.45
for t in [INTRO - 0.45, END0 - 0.05] + ([END0 + TEACH - 0.1] if TEACH else []):
    w = whoosh(); j = int(t * SR); sfx[j:j + len(w)] += w
m = np.asarray(music2.make(TOTAL + 0.5, style=cfg.get("music", "pulse"), seed=cfg.get("seed", 91)), np.float64)
m = ss.resample_poly(m, SR, 44100)[:N]; m = np.pad(m, (0, N - len(m))); m = m / (np.abs(m).max() + 1e-9) * 0.55
env = np.convolve(np.abs(vo), np.ones(2400) / 2400, mode="same"); env = env / (env.max() + 1e-9)
duck = 10 ** (-7 / 20 * np.clip(env * 6, 0, 1))
b, a = ss.butter(2, 80 / (SR / 2), "high"); vo = ss.lfilter(b, a, vo)
mix = np.tanh((vo + sfx * 0.45 + m * duck) * 1.05) * 0.95
sf.write(f"{WD}/mix.wav", np.stack([mix, mix], 1), SR)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{WD}/out/video.mp4", "-i", f"{WD}/mix.wav", "-map", "0:v", "-map", "1:a",
                "-af", "apad,loudnorm=I=-14:TP=-1.5:LRA=9", "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", OUTF], check=True)
print("ok", OUTF, round(TOTAL, 1))
