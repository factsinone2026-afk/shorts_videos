"""Shared quality kit for «миф → правда» Shorts (RU), Dec 2026.

Voice: Piper Ruslan (the user's chosen voice, timbre untouched). For every phrase ~12 takes over a grid of
noise/noise_w/length; ASR (zipformer-ru) keeps only takes that are understood (≥ best − 0.02); among them the take with
the most LIVELY intonation wins (std of F0 in semitones, pyin), clipped so odd/whiny takes don't win. Natural pauses:
0.22 s between sentences of one scene; overall pace ~1.0 (not sped up — fast Piper sounds more robotic).
Mix: high-pass 80 Hz, light presence lift, soft limiter, music2 bed ducked under speech, loudnorm −14 LUFS.
Visual helpers: cairo canvas → PIL, centred headline, chip, stamp, proof tag, easing.
"""
import os, sys, re, json, math, hashlib, difflib, subprocess, numpy as np, soundfile as sf, scipy.signal as ss
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import branding_v2 as B
from outro import outro_frame

W, H, FPS, SR = 1080, 1920, 30, 44100
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")
WHITE = (242, 242, 246)

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def back(x, s=1.7):
    x = max(0.0, min(1.0, x)); x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2

# ------------------------------------------------------------------ voice
_TTS = {}; _ASR = None
def _tts(ns, nw, ls):
    import sherpa_onnx as so
    k = (ns, nw, ls)
    if k not in _TTS:
        d = f"{MODELS}/vits-piper-ru_RU-ruslan-medium/"
        m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=d + "ru_RU-ruslan-medium.onnx", tokens=d + "tokens.txt",
            data_dir=d + "espeak-ng-data", noise_scale=ns, noise_scale_w=nw, length_scale=ls), num_threads=2)
        _TTS[k] = so.OfflineTts(so.OfflineTtsConfig(model=m))
    return _TTS[k]
def _asr():
    global _ASR
    if _ASR is None:
        import sherpa_onnx as so
        D = f"{MODELS}/sherpa-onnx-small-zipformer-ru-2024-09-18/"
        _ASR = so.OfflineRecognizer.from_transducer(encoder=D + "encoder.int8.onnx", decoder=D + "decoder.onnx",
                                                    joiner=D + "joiner.int8.onnx", tokens=D + "tokens.txt", num_threads=2)
    return _ASR
def _norm(s): return " ".join(re.sub(r"[^а-я ]", " ", s.lower().replace("ё", "е")).split())
def liveliness(x, sr):
    import librosa
    y = librosa.resample(x.astype(np.float32), orig_sr=sr, target_sr=16000)
    f0, vf, _ = librosa.pyin(y, fmin=60, fmax=320, sr=16000, frame_length=1024)
    f0 = f0[vf & np.isfinite(f0)]
    if len(f0) < 8: return 0.0
    st = 12 * np.log2(f0 / np.median(f0))
    return float(np.std(np.clip(st, -12, 12)))
GRID = [(ns, nw, ls) for ns in (0.55, 0.667, 0.75) for nw in (0.7, 0.85) for ls in (0.98, 1.05)]
def take(line, log=None):
    """best take of one phrase -> float32 @ SR, trimmed."""
    text_for_asr = _norm(line); best = []
    for ns, nw, ls in GRID:
        a = _tts(ns, nw, ls).generate(line, sid=0, speed=1.0); x = np.array(a.samples, np.float32)
        st = _asr().create_stream(); st.accept_waveform(a.sample_rate, x); _asr().decode_stream(st)
        sc = difflib.SequenceMatcher(None, text_for_asr, _norm(st.result.text)).ratio()
        best.append(dict(asr=sc, x=x, sr=a.sample_rate, txt=st.result.text, cfg=(ns, nw, ls)))
    top = max(b["asr"] for b in best)
    ok = [b for b in best if b["asr"] >= top - 0.02]
    durs = np.array([len(b["x"]) / b["sr"] for b in ok]); med = np.median(durs)
    for b in ok:
        b["live"] = liveliness(b["x"], b["sr"])
        b["score"] = min(b["live"], 4.2) - 2.0 * abs(len(b["x"]) / b["sr"] / med - 1)   # lively, but not odd tempo
    w = max(ok, key=lambda b: b["score"])
    if log is not None: log.append(dict(line=line, asr=round(w["asr"], 3), live=round(w["live"], 2), cfg=w["cfg"], heard=w["txt"]))
    s = ss.resample_poly(w["x"], SR, w["sr"]).astype(np.float32)
    nz = np.where(np.abs(s) > 0.01)[0]; return s[max(0, nz[0] - 600): nz[-1] + 900]

_KOK = None
def take_en(line, log=None):
    """English: Kokoro Michael (sid 6) — already natural; speed 1.0."""
    global _KOK
    import sherpa_onnx as so
    if _KOK is None:
        d = f"{MODELS}/kokoro-en-v0_19/"
        m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=d + "model.onnx", voices=d + "voices.bin",
            tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=2)
        _KOK = so.OfflineTts(so.OfflineTtsConfig(model=m))
    a = _KOK.generate(line, sid=6, speed=1.02)
    if log is not None: log.append(dict(line=line))
    s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
    nz = np.where(np.abs(s) > 0.01)[0]; return s[max(0, nz[0] - 600): nz[-1] + 900]

def voice(lines, cache, lang="ru"):
    """lines: list of str | list[str] (sentences of one scene). Returns clips, split (time of 2nd sentence in clip 0), log."""
    key = lang + hashlib.md5(json.dumps(lines, ensure_ascii=False).encode()).hexdigest()[:10]
    fn = f"{cache}/voice_{key}.npz"
    if os.path.exists(fn):
        z = np.load(fn, allow_pickle=True); return list(z["clips"]), float(z["split"]), list(z["log"])
    clips, split, log = [], 0.0, []
    for i, line in enumerate(lines):
        parts = line if isinstance(line, list) else [line]
        segs = []
        for j, p in enumerate(parts):
            seg = take(p, log) if lang == "ru" else take_en(p, log)
            if j: segs.append(np.zeros(int(0.22 * SR), np.float32))
            if i == 0 and j == 1: split = sum(len(s) for s in segs) / SR
            segs.append(seg)
        clips.append(np.concatenate(segs)); print(f"  voice {i}: {log[-1]}", flush=True)
    np.savez(fn, clips=np.array(clips, dtype=object), split=split, log=np.array(log, dtype=object))
    return clips, split, log

def durations(clips, ns, lead=0.10):
    ds = []
    for i, c in enumerate(clips):
        d = lead + len(c) / SR + (0.05 if i == ns + 1 else 0.28)
        if i < ns: d = max(2.2, d)
        if i == ns: d = max(2.4, d)
        ds.append(d)
    return ds

# ------------------------------------------------------------------ canvas helpers
def canvas():
    import cairocffi as cairo
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); return s, cairo.Context(s)
def to_pil(s):
    s.flush(); a = np.ndarray((H, W, 4), np.uint8, s.get_data()).copy()
    return Image.fromarray(a[..., [2, 1, 0, 3]], "RGBA")
def vgrad(cr, top, bot):
    import cairocffi as cairo
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    cr.rectangle(0, 0, W, H); cr.set_source(g); cr.fill()
def glow(cr, x, y, r, rgb, a):
    import cairocffi as cairo
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *rgb, a); g.add_color_stop_rgba(1, *rgb, 0)
    cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source(g); cr.fill()
def dust(cr, t, seed, n=70, rgb=(1, 1, 1), a=0.25):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, sz, sp = r.uniform(0, W), r.uniform(0, H), r.uniform(1, 3.5), r.uniform(8, 30)
        y = (y - sp * t) % H
        cr.arc(x, y, sz, 0, 2 * math.pi); cr.set_source_rgba(*rgb, a * r.uniform(0.3, 1)); cr.fill()
def vignette(im, k=0.55):
    yy, xx = np.mgrid[0:H:8, 0:W:8]; d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.55)) ** 2)
    m = np.clip(1 - k * np.clip(d - 0.55, 0, 1) ** 1.2, 0, 1)
    m = np.array(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    a = np.array(im).astype(np.float32); a[..., :3] *= m[..., None]; return Image.fromarray(a.astype(np.uint8), "RGBA")

def fnt(s, w="ExtraBold"): return B.font(s, w)
def fit(d, text, size, maxw, w="ExtraBold"):
    while d.textlength(text, font=fnt(size, w)) > maxw: size -= 3
    return fnt(size, w)

def headline(im, l1, l2, col, t, instant=False, y=150, tag=None):
    d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease(t / 0.22); a2 = 1.0 if instant else ease((t - 0.1) / 0.28)
    f1 = fit(d, l1, 58, W - 140, "Bold"); f2 = fit(d, l2, 116, W - 110)
    w1 = d.textlength(l1, font=f1); w2 = d.textlength(l2, font=f2)
    bk = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(bk)
    bd.rounded_rectangle([W / 2 - max(w1, w2) / 2 - 50, y - 30, W / 2 + max(w1, w2) / 2 + 50, y + 228], 30, fill=(4, 6, 12, int(160 * max(a1, a2))))
    im = Image.alpha_composite(im, bk.filter(ImageFilter.GaussianBlur(18))); d = ImageDraw.Draw(im, "RGBA")
    if a1 > 0: d.text((W / 2, y + 30 - (1 - a1) * 20), l1, font=f1, fill=WHITE + (int(255 * a1),), anchor="mm")
    if a2 > 0:
        d.text((W / 2, y + 128), l2, font=fit(d, l2, int(116 * (0.92 + 0.08 * a2)), W - 110), fill=col + (int(255 * a2),), anchor="mm",
               stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a2)))
        bw = w2 if instant else w2 * ease((t - 0.2) / 0.35)
        d.rounded_rectangle([W / 2 - bw / 2, y + 200, W / 2 + bw / 2, y + 210], 5, fill=col + (int(230 * a2),))
    return im

def chip(im, text, t, y=1355):
    if not text: return im
    d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 0.35) / 0.3)
    if a <= 0: return im
    f = fit(d, text, 44, W - 170, "Bold"); w = d.textlength(text, font=f)
    d.rounded_rectangle([W / 2 - w / 2 - 28, y - 8, W / 2 + w / 2 + 28, y + 64], 32, fill=(8, 10, 16, int(200 * a)), outline=(255, 255, 255, int(60 * a)), width=2)
    d.text((W / 2, y + 28), text, font=f, fill=(255, 255, 255, int(255 * a)), anchor="mm")
    return im

def stamp(im, text, t, cx=540, cy=1000, col=(255, 60, 55), rot=12):
    a = ease(t / 0.18)
    if a <= 0: return im
    s = 1.6 - 0.6 * a
    lay = Image.new("RGBA", (760, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([20, 20, 740, 280], 26, outline=col + (255,), width=16)
    d.text((380, 150), text, font=fit(d, text, 180, 640), fill=col + (255,), anchor="mm")
    lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((int(lay.width * s * 0.72), int(lay.height * s * 0.72)), Image.BICUBIC)
    r, g, b, al = lay.split(); lay.putalpha(al.point(lambda p: int(p * a)))
    im.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2))); return im

# ------------------------------------------------------------------ render + mix
def render(outdir, name, ns, ds, clips, draw, style, seed=1, crf=18, lang="ru", outro=None):
    of = outro or outro_frame
    """draw(sc, t, L) -> RGBA PIL for content scenes 0..ns-1; scene ns = outro; ns+1 = bridge back to frame 0."""
    files = []; ff = draw(0, 0.0, ds[0]).convert("RGB")
    for sc, dur in enumerate(ds):
        out = f"{outdir}/{name}_s{sc}.mp4"
        if os.environ.get("RESUME") and os.path.exists(out): files.append(out); continue
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-", "-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-pix_fmt", "yuv420p", out + ".tmp.mp4"], stdin=subprocess.PIPE)
        n = int(round(dur * FPS))
        for f in range(n):
            t = f / FPS
            if sc < ns: im = draw(sc, t, dur).convert("RGB")
            elif sc == ns: im = of(t, lang).convert("RGB")
            else:
                if f == 0: last = of(ds[ns] - 1 / FPS, lang).convert("RGB")
                im = Image.blend(last, ff, ease((f + 1) / n)) if f < n - 1 else ff
            p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait(): raise SystemExit("ffmpeg failed")
        os.replace(out + ".tmp.mp4", out); files.append(out); print(f"  scene {sc} done", flush=True)
    total = sum(ds); voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
    for d_, c in zip(ds, clips):
        i = int((t0 + 0.10) * SR); voice[i:i + len(c)] += c; t0 += d_
    voice = voice[:int(total * SR)]; voice /= np.abs(voice).max() + 1e-6
    b, a = ss.butter(2, 80 / (SR / 2), "high"); voice = ss.lfilter(b, a, voice)
    b, a = ss.butter(2, [2800 / (SR / 2), 5500 / (SR / 2)], "band"); voice = voice + 0.18 * ss.lfilter(b, a, voice)
    voice = np.tanh(voice * 1.3) / np.tanh(1.3) * 0.95
    import music2
    bed = np.asarray(music2.make(total + 0.1, style=style, seed=seed), np.float32)[:len(voice)]; bed = np.pad(bed, (0, len(voice) - len(bed)))
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.45 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    tt = np.arange(len(voice)) / SR; edge = np.clip(np.minimum(tt / 0.02, (total - tt) / 0.02), 0, 1)
    mix = np.tanh((voice + bed * 0.40 * duck) * 1.05) / np.tanh(1.05) * 0.97 * edge
    wav = f"{outdir}/{name}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)
    lst = f"{outdir}/{name}_list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    out = f"{outdir}/{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "apad,loudnorm=I=-14:TP=-1.5:LRA=9", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out], check=True)
    return out
