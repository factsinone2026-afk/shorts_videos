"""Self-synthesised background music (no copyright). Calm but rhythmic 'cinematic lo-fi' bed.
make_track(seconds, seed, style) -> mono float32 at 44.1 kHz, peak ~0.9
styles: 'lofi' (90 BPM, Am-F-C-G) and 'space' (80 BPM, Dm-Bb-F-C, more pad)
"""
import numpy as np, scipy.signal as ss

SR = 44100

def midi(n): return 440.0 * 2 ** ((n - 69) / 12)

def lowpass(x, fc, order=2):
    b, a = ss.butter(order, fc / (SR / 2), "low"); return ss.lfilter(b, a, x)

def highpass(x, fc, order=2):
    b, a = ss.butter(order, fc / (SR / 2), "high"); return ss.lfilter(b, a, x)

def reverb(x, secs=1.8, mix=0.25, seed=0):
    r = np.random.default_rng(seed)
    n = int(secs * SR); ir = r.standard_normal(n) * np.exp(-np.linspace(0, 7, n))
    ir = lowpass(ir, 5000); ir /= np.abs(ir).sum() ** 0.5 * 6
    wet = ss.fftconvolve(x, ir)[:len(x)]
    return x * (1 - mix) + wet * mix * 3

def saw(f, t, detune=0.0):
    ph = (f * (1 + detune)) * t
    return 2 * (ph - np.floor(ph + 0.5))

def env_adsr(n, a, d, s, r):
    e = np.ones(n) * s
    A, D, R = int(a * SR), int(d * SR), int(r * SR)
    A = min(A, n); e[:A] = np.linspace(0, 1, A)
    D = min(D, n - A); e[A:A + D] = np.linspace(1, s, D)
    if R and R < n: e[-R:] *= np.linspace(1, 0, R)
    return e

def add(buf, x, start):
    i = int(start * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(x)); buf[i:j] += x[:j - i]

def make_track(seconds, seed=1, style="lofi"):
    rng = np.random.default_rng(seed)
    if style == "space":
        bpm, prog = 80, [(62, [62, 65, 69]), (58, [58, 62, 65]), (65, [65, 69, 72]), (60, [60, 64, 67])]
    else:
        bpm, prog = 90, [(57, [57, 60, 64, 67]), (53, [53, 57, 60, 64]), (60, [60, 64, 67, 71]), (55, [55, 59, 62, 66])]
    beat = 60 / bpm; bar = 4 * beat
    n = int((seconds + 2) * SR)
    pad, bass, keys, drums = (np.zeros(n) for _ in range(4))
    nbars = int(np.ceil(seconds / bar)) + 1
    for b in range(nbars):
        root, chord = prog[b % len(prog)]
        t0 = b * bar
        # warm pad: detuned saws, low-passed
        L = int(bar * 1.15 * SR); t = np.arange(L) / SR
        p = sum(saw(midi(c), t, dt) for c in chord for dt in (-0.004, 0.004)) / (2 * len(chord))
        add(pad, lowpass(p, 1400) * env_adsr(L, 0.6, 0.3, 0.85, 0.6), t0)
        # sub bass on root (2 notes per bar)
        for k, off in enumerate((0, 2.5 * beat)):
            Lb = int(beat * 1.4 * SR); tb = np.arange(Lb) / SR
            fb = midi(root - 24)
            x = np.sin(2 * np.pi * fb * tb) + 0.25 * np.sin(4 * np.pi * fb * tb)
            add(bass, x * env_adsr(Lb, 0.01, 0.2, 0.6, 0.25), t0 + off)
        # soft electric-piano arpeggio (8ths), skip some notes for groove
        for s in range(8):
            if rng.random() < 0.18: continue
            note = chord[[0, 2, 1, 3, 2, 1, 3, 2][s] % len(chord)] + 12
            Lk = int(beat * 1.2 * SR); tk = np.arange(Lk) / SR; f = midi(note)
            x = (np.sin(2 * np.pi * f * tk) + 0.35 * np.sin(2 * np.pi * 2 * f * tk) * np.exp(-tk * 6)
                 + 0.15 * np.sin(2 * np.pi * 3 * f * tk) * np.exp(-tk * 10))
            vel = 0.55 + 0.35 * rng.random()
            add(keys, x * np.exp(-tk * 3.2) * vel, t0 + s * beat / 2 + (0.03 if s % 2 else 0))  # swing
        # drums
        for q in range(4):
            tq = t0 + q * beat
            if q in (0, 2) or (q == 3 and b % 2):  # kick
                Lk = int(0.35 * SR); tk = np.arange(Lk) / SR
                f = 55 + 70 * np.exp(-tk * 30)
                add(drums, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tk * 9) * 1.0, tq + (beat / 2 if q == 3 else 0))
            if q in (1, 3):  # soft snare/clap
                Ls = int(0.25 * SR); ts = np.arange(Ls) / SR
                x = bandn = ss.lfilter(*ss.butter(2, [900 / (SR / 2), 5000 / (SR / 2)], "band"), rng.standard_normal(Ls))
                x = x * np.exp(-ts * 18) * 0.9 + 0.3 * np.sin(2 * np.pi * 190 * ts) * np.exp(-ts * 25)
                add(drums, x, tq)
            for h in range(2):  # hats (8ths, swung)
                Lh = int(0.06 * SR); th = np.arange(Lh) / SR
                x = highpass(rng.standard_normal(Lh), 7000) * np.exp(-th * 70) * (0.25 if h else 0.18)
                add(drums, x, tq + h * (beat / 2 + 0.03))
    pad = reverb(pad, 2.5, 0.35, seed)
    keys = reverb(keys, 1.6, 0.3, seed + 1)
    drums = reverb(lowpass(drums, 9000), 0.8, 0.12, seed + 2)
    mix = 0.30 * pad + 0.45 * bass + 0.32 * keys + 0.55 * drums
    # gentle intro: drums enter after 1 bar
    t = np.arange(n) / SR
    mix = 0.30 * pad + 0.45 * bass + 0.32 * keys + 0.55 * drums * np.clip((t - bar * 0.9) / 0.3, 0, 1)
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)  # soft glue
    mix = mix[:int(seconds * SR)]
    return (mix / (np.abs(mix).max() + 1e-6) * 0.9).astype(np.float32)

if __name__ == "__main__":
    import sys, soundfile as sf
    sec, style = float(sys.argv[1]), sys.argv[2]; out = sys.argv[3]
    sf.write(out, make_track(sec, 1, style), SR)
