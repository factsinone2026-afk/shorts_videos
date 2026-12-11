import sys, json, numpy as np, soundfile as sf, scipy.signal as ss, subprocess
sys.path.insert(0, "/home/claude/shorts_videos/scripts"); import music2
SR = 48000
tl = json.load(open("out/timeline.json")); TOTAL = tl["TOTAL"]; st = {int(k): v for k, v in tl["starts"].items()}; END0 = tl["END0"]; INTRO = tl["INTRO"]
moves = json.load(open("moves.json")); NM = len(moves)
N = int((TOTAL + 0.5) * SR); rng = np.random.default_rng(7)
def load(p):
    a, sr = sf.read(p)
    if a.ndim > 1: a = a.mean(1)
    a = ss.resample_poly(a, SR, sr); return a / (np.abs(a).max() + 1e-9) * 0.9
V = "/home/claude/tts/v/"
vo = np.zeros(N)
h1 = load(V + "hook1.wav")
cues = [("hook1", 0.10), ("hook2", 0.10 + len(h1) / SR + 0.12), ("knight", st[19] + 0.25), ("rook", st[25] + 0.25),
        ("queen", st[31] + 0.15), ("mate", st[33] + 0.2), ("end1", END0 + 1.25), ("end2", END0 + 3.05)]
for k, t in cues:
    a = load(V + k + ".wav"); i = int(t * SR); vo[i:i + len(a)] += a[:N - i]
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
    d = tl["plan"][str(i)]["d"]; t = st[i] + min(0.18, d * 0.6)
    san = moves[i - 1]["san"]; c = click(0.55 if d < 0.4 else 0.8, "x" in san or "+" in san or "#" in san)
    j = int(t * SR); sfx[j:j + len(c)] += c[:N - j]
b = boom(); j = int((st[NM] + 0.18) * SR); sfx[j:j + len(b)] += b[:N - j] * 0.9
b = boom(); j = int(0.05 * SR); sfx[j:j + len(b)] += b[:N - j] * 0.5          # hit under the hook (mate on screen)
for t in (INTRO - 0.45, END0 - 0.1):
    w = whoosh(); j = int(t * SR); sfx[j:j + len(w)] += w
m = np.asarray(music2.make(TOTAL + 0.5, style="piano", seed=58), np.float64)
m = ss.resample_poly(m, SR, getattr(music2, "SR", 44100))[:N]; m = np.pad(m, (0, N - len(m)))
m = m / (np.abs(m).max() + 1e-9) * 0.55
env = np.convolve(np.abs(vo), np.ones(2400) / 2400, mode="same"); env = env / (env.max() + 1e-9)
duck = 10 ** (-7 / 20 * np.clip(env * 6, 0, 1))
mix = vo * 1.0 + sfx * 0.45 + m * duck
mix = np.tanh(mix * 1.05) * 0.95
sf.write("mix.wav", np.stack([mix, mix], 1), SR)
print("mixed", TOTAL)
