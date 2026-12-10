"""More self-synthesised background music styles (no copyright), rotated between videos so the channel doesn't
repeat one track. make(seconds, style, seed) -> mono float32 44.1 kHz, peak ~0.9.

styles:
  pulse     — cinematic tension, 118 BPM: pulsing 16th synth with sidechain, deep boom each bar, string pad, riser
  synthwave — 100 BPM 80s drive: 8th-note bass, gated snare, bright arpeggio, Am-F-C-G
  piano     — 76 BPM emotional piano + soft pad + shaker, C-G-Am-F
  trap      — 140 BPM half-time: 808 sub with glides, rolling hats, dark bell melody
  future    — 128 BPM future-bass: wide supersaw chords pumping to a four-on-the-floor kick
next_style(state_file) rotates through STYLES and remembers the last one.
"""
import numpy as np, scipy.signal as ss, json, os
from music import SR, midi, lowpass, highpass, reverb, saw, env_adsr, add

STYLES = ["pulse", "synthwave", "piano", "trap", "future"]

def kick(L=0.4, f0=50, f1=120, dec=8.0):
    n = int(L * SR); t = np.arange(n) / SR
    f = f0 + (f1 - f0) * np.exp(-t * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * dec)

def snare(rng, L=0.25, bright=1.0):
    n = int(L * SR); t = np.arange(n) / SR
    nz = ss.lfilter(*ss.butter(2, [1200 / (SR / 2), min(0.99, 7000 * bright / (SR / 2))], "band"), rng.standard_normal(n))
    return nz * np.exp(-t * 16) * 0.9 + 0.35 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 22)

def hat(rng, L=0.05, open_=False):
    n = int((0.25 if open_ else L) * SR); t = np.arange(n) / SR
    return highpass(rng.standard_normal(n), 7500) * np.exp(-t * (12 if open_ else 80))

def supersaw(freqs, L, cutoff=3000, voices=(-0.012, -0.005, 0.0, 0.005, 0.012)):
    t = np.arange(int(L * SR)) / SR
    x = sum(saw(f, t + 0.01 * i, d) for f in freqs for i, d in enumerate(voices)) / (len(freqs) * len(voices))
    return lowpass(x, cutoff)

def piano_note(f, L, vel=0.8):
    t = np.arange(int(L * SR)) / SR
    x = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 2.5)
         + 0.25 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 4) + 0.1 * np.sin(2 * np.pi * 4.01 * f * t) * np.exp(-t * 6))
    att = np.clip(t / 0.004, 0, 1)
    return x * att * np.exp(-t * 1.6) * vel

def bell(f, L, vel=0.6):
    t = np.arange(int(L * SR)) / SR
    x = np.sin(2 * np.pi * f * t + 1.8 * np.sin(2 * np.pi * f * 3.5 * t) * np.exp(-t * 4))
    return x * np.exp(-t * 3.0) * vel * np.clip(t / 0.003, 0, 1)

def pump(n, beat, depth=0.75, start=0.0):
    t = np.arange(n) / SR
    ph = ((t - start) % beat) / beat
    return 1 - depth * np.exp(-ph * 9)

def make(seconds, style="pulse", seed=1):
    rng = np.random.default_rng(seed)
    n = int((seconds + 2) * SR); t = np.arange(n) / SR
    pad, bass, lead, drums = (np.zeros(n) for _ in range(4))
    if style == "pulse":
        bpm = 118; beat = 60 / bpm; bar = 4 * beat
        prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (55, [55, 59, 62]), (52, [52, 55, 59])]
        for b in range(int(seconds / bar) + 2):
            root, ch = prog[b % 4]; t0 = b * bar
            add(pad, supersaw([midi(c) for c in ch], bar * 1.1, 1800) * env_adsr(int(bar * 1.1 * SR), 0.5, 0.2, 0.9, 0.5), t0)
            for s in range(16):  # pulsing 16ths
                L = beat / 4 * 0.9; tt = np.arange(int(L * SR)) / SR; f = midi(root - 12)
                x = lowpass(saw(f, tt) + 0.5 * saw(2 * f, tt), 900 + 900 * (s % 4 == 0)) * np.exp(-tt * 14)
                add(bass, x * (1.0 if s % 4 == 0 else 0.6), t0 + s * beat / 4)
            add(drums, kick(1.2, 35, 90, 3.0) * 1.1, t0)                     # deep boom
            add(drums, snare(rng, 0.5, 0.6) * 0.45, t0 + 3 * beat)
            for q in range(8): add(drums, hat(rng) * 0.12, t0 + q * beat / 2)
        riser = lowpass(highpass(rng.standard_normal(n), 2500), 8000) * np.clip((t % (4 * bar)) / (4 * bar), 0, 1) ** 4 * 0.025
        mix = 0.30 * reverb(pad, 2.5, 0.35, seed) + 0.40 * bass + 0.55 * reverb(drums, 1.0, 0.18, seed + 2) + riser
    elif style == "synthwave":
        bpm = 100; beat = 60 / bpm; bar = 4 * beat
        prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (60, [60, 64, 67]), (55, [55, 59, 62])]
        for b in range(int(seconds / bar) + 2):
            root, ch = prog[b % 4]; t0 = b * bar
            add(pad, supersaw([midi(c + 12) for c in ch], bar * 1.05, 2600) * env_adsr(int(bar * 1.05 * SR), 0.05, 0.3, 0.7, 0.3), t0)
            for s in range(8):  # driving octave bass
                L = beat / 2 * 0.85; tt = np.arange(int(L * SR)) / SR; f = midi(root - 24 + (12 if s % 2 else 0))
                add(bass, lowpass(saw(f, tt), 700) * np.exp(-tt * 6), t0 + s * beat / 2)
            arp = [ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[0] + 12, ch[2]]
            for s, nt in enumerate(arp * 2):
                L = beat / 4; tt = np.arange(int(L * 1.5 * SR)) / SR; f = midi(nt + 12)
                x = (np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 + saw(f, tt, 0.003) * 0.5)
                add(lead, lowpass(x, 3500) * np.exp(-tt * 9) * 0.6, t0 + s * beat / 4)
            for q in range(4):
                add(drums, kick(0.35, 48, 140, 10), t0 + q * beat)
                if q in (1, 3): add(drums, snare(rng, 0.45, 1.0), t0 + q * beat)
                add(drums, hat(rng) * 0.25, t0 + q * beat + beat / 2)
        mix = 0.28 * reverb(pad, 2.0, 0.3, seed) + 0.42 * bass + 0.25 * reverb(lead, 1.2, 0.35, seed + 1) + 0.55 * reverb(drums, 0.9, 0.2, seed + 2)
    elif style == "piano":
        bpm = 76; beat = 60 / bpm; bar = 4 * beat
        prog = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [57, 60, 64]), (41, [57, 60, 65])]
        for b in range(int(seconds / bar) + 2):
            root, ch = prog[b % 4]; t0 = b * bar
            add(lead, piano_note(midi(root), bar * 1.2, 0.7), t0)
            add(lead, piano_note(midi(root + 12), bar, 0.45), t0 + 2 * beat)
            patt = [ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1]]
            for s, nt in enumerate(patt):
                add(lead, piano_note(midi(nt + 12), beat * 2, 0.35 + 0.15 * rng.random()), t0 + s * bar / 6)
            if b % 2 == 1:
                mel = ch[2] + 12 + [0, 2, -1, 0][b // 2 % 4]
                add(lead, piano_note(midi(mel + 12), bar, 0.5), t0 + beat * 0.5)
            add(pad, lowpass(sum(np.sin(2 * np.pi * midi(c) * np.arange(int(bar * 1.1 * SR)) / SR) for c in ch) / 3, 1500)
                * env_adsr(int(bar * 1.1 * SR), 1.0, 0.2, 0.9, 0.8), t0)
            for q in range(8): add(drums, hat(rng, 0.09) * (0.10 if q % 2 else 0.06), t0 + q * beat / 2)
            add(drums, kick(0.5, 45, 90, 7) * 0.5, t0)
        mix = 0.20 * reverb(pad, 3.0, 0.45, seed) + 0.55 * reverb(lead, 2.4, 0.4, seed + 1) + 0.35 * drums
    elif style == "trap":
        bpm = 140; beat = 60 / bpm; bar = 4 * beat
        roots = [45, 45, 41, 43]
        mel = [69, 72, 76, 74, 72, 69, 67, 69]
        for b in range(int(seconds / bar) + 2):
            r = roots[b % 4]; t0 = b * bar
            for k_, off in enumerate((0, 1.5 * beat, 2.75 * beat)):  # 808 with glide
                L = beat * (1.4 if k_ < 2 else 1.1); tt = np.arange(int(L * SR)) / SR
                f = midi(r - 24) * (1 + 0.5 * np.exp(-tt * 25))
                x = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-tt * 2.0)
                add(bass, x, t0 + off)
            add(drums, snare(rng, 0.35, 1.1) * 0.9, t0 + 2 * beat)               # half-time clap
            for q in range(16):                                               # hats with rolls
                vol = 0.16 if q % 2 == 0 else 0.10
                add(drums, hat(rng) * vol, t0 + q * beat / 4)
                if q in (14, 15) and b % 2:
                    for rr in range(3): add(drums, hat(rng) * 0.08, t0 + q * beat / 4 + rr * beat / 12)
            for s in range(8):
                if rng.random() < 0.25: continue
                add(lead, bell(midi(mel[(s + b) % 8]), beat * 1.5, 0.45), t0 + s * beat / 2)
        mix = 0.55 * bass + 0.5 * drums + 0.28 * reverb(lead, 1.8, 0.4, seed + 1)
    else:  # future
        bpm = 128; beat = 60 / bpm; bar = 4 * beat
        prog = [(53, [65, 69, 72, 76]), (55, [67, 71, 74, 77]), (52, [64, 67, 71, 74]), (57, [64, 69, 72, 76])]
        for b in range(int(seconds / bar) + 2):
            root, ch = prog[b % 4]; t0 = b * bar
            for hit in (0, 1.5, 3):
                L = beat * (1.4 if hit != 3 else 0.9)
                x = supersaw([midi(c) for c in ch], L, 4200) * env_adsr(int(L * SR), 0.01, 0.15, 0.7, 0.15)
                add(pad, x, t0 + hit * beat)
            L = bar; tt = np.arange(int(L * SR)) / SR
            add(bass, np.sin(2 * np.pi * midi(root - 24) * tt) * env_adsr(len(tt), 0.01, 0.1, 0.8, 0.2), t0)
            for q in range(4):
                add(drums, kick(0.35, 50, 150, 10), t0 + q * beat)
                if q in (1, 3): add(drums, snare(rng, 0.3, 1.2) * 0.8, t0 + q * beat)
                add(drums, hat(rng, open_=True) * 0.08, t0 + q * beat + beat / 2)
        pm = pump(n, 60 / 128)
        mix = (0.38 * reverb(pad, 1.8, 0.3, seed) + 0.4 * bass) * pm + 0.5 * reverb(drums, 0.8, 0.15, seed + 2)
    mix = highpass(mix, 30)
    mix = mix * np.clip(t / 0.4, 0, 1)
    mix = np.tanh(mix * 1.3) / np.tanh(1.3)
    mix = mix[:int(seconds * SR)]
    return (mix / (np.abs(mix).max() + 1e-6) * 0.9).astype(np.float32)

def next_style(state_file=os.path.join(os.path.dirname(__file__), "..", "music_rotation.json")):
    try: st = json.load(open(state_file))
    except Exception: st = {"last": None, "history": []}
    i = (STYLES.index(st["last"]) + 1) % len(STYLES) if st["last"] in STYLES else 0
    st["last"] = STYLES[i]; st["history"] = (st.get("history", []) + [STYLES[i]])[-20:]
    json.dump(st, open(state_file, "w"))
    return STYLES[i]

if __name__ == "__main__":
    import sys, soundfile as sf
    for s in STYLES:
        sf.write(f"{sys.argv[1]}/music_{s}.wav", make(20, s, 3), SR)
