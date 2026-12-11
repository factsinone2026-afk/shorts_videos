import sys, json, numpy as np, soundfile as sf, scipy.signal as ss, subprocess
sys.path.insert(0, "/home/claude/shorts_videos/scripts"); import music2
SR = 48000
tl = json.load(open("out/timeline.json")); TOTAL = tl["TOTAL"]; st = {int(k): v for k, v in tl["starts"].items()}; END0 = tl["END0"]
moves = json.load(open("moves.json"))
N = int((TOTAL + 0.5) * SR)
rng = np.random.default_rng(7)

def load(p):
    a, sr = sf.read(p)
    if a.ndim > 1: a = a.mean(1)
    return ss.resample_poly(a, SR, sr)

# --- voice track
vo = np.zeros(N)
cues = [("hook", 0.12), ("rooks", st[35] + 0.25), ("blunder", st[40] + 0.15), ("queen", st[43] + 0.15), ("mate", st[45] + 0.2), ("end", END0 + 1.25)]
for k, t in cues:
    a = load(f"/home/claude/tts/v/{k}.wav"); i = int(t * SR); vo[i:i + len(a)] += a[:N - i]
sf.write("vo_raw.wav", vo, SR)

# --- sfx: wooden click per move, heavier on captures/checks, boom on mate
def click(strength=1.0, cap=False):
    L = int(0.09 * SR); n = rng.standard_normal(L) * np.exp(-np.arange(L) / (0.008 * SR))
    b, a = ss.butter(2, [900 / (SR / 2), 4200 / (SR / 2)], "band"); x = ss.lfilter(b, a, n)
    tone = np.sin(2 * np.pi * (420 if cap else 620) * np.arange(L) / SR) * np.exp(-np.arange(L) / (0.02 * SR)) * 0.35
    return (x / np.abs(x).max() * 0.6 + tone) * strength * (1.3 if cap else 1.0)
def boom():
    L = int(1.6 * SR); t = np.arange(L) / SR
    return np.sin(2 * np.pi * (55 * np.exp(-t * 1.5) + 30) * t) * np.exp(-t * 2.2) * 1.2
sfx = np.zeros(N)
for i in range(1, 46):
    d = tl["plan"][str(i)]["d"] if str(i) in tl["plan"] else 0.3
    anim = min(0.18, d * 0.6); t = st[i] + anim
    cap = "x" in moves[i - 1]["san"]; chk = "+" in moves[i - 1]["san"] or "#" in moves[i - 1]["san"]
    c = click(0.55 if d < 0.4 else 0.8, cap or chk); j = int(t * SR); sfx[j:j + len(c)] += c[:N - j]
b = boom(); j = int((st[45] + 0.18) * SR); sfx[j:j + len(b)] += b[:N - j] * 0.9
# whoosh into game and into end card
def whoosh(L=0.45):
    n = rng.standard_normal(int(L * SR)); env = np.sin(np.linspace(0, np.pi, len(n))) ** 2
    b, a = ss.butter(2, [300 / (SR / 2), 3000 / (SR / 2)], "band"); return ss.lfilter(b, a, n) * env * 0.25
for t in (tl["INTRO"] - 0.3, END0 - 0.1):
    w = whoosh(); j = int(t * SR); sfx[j:j + len(w)] += w
sf.write("sfx.wav", sfx * 0.5, SR)

# --- music
m = music2.make(TOTAL + 0.5, style="pulse", seed=11)
m = np.asarray(m, dtype=np.float64)
if m.ndim > 1: m = m.mean(1) if m.shape[1] <= 2 else m.mean(0)
sf.write("music_raw.wav", m, getattr(music2, "SR", 44100))
print("ok", TOTAL)
