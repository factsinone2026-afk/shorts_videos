"""Venus Short v3 = v2 + branded outro + seamless loop back to the hook.
Structure: hook -> facts -> branded outro ("Follow Facts in One...") -> bridge ("And remember...") that
visually lands on the first frame, so YouTube's auto-replay continues the sentence: "...and remember — on Venus, a day..."
No fade-in on the first scene and no fade-out on the last one (a black flash would break the loop).
usage: python3 venus_v3.py <ru|en> <outdir>
"""
import sys, os, subprocess, importlib.util, numpy as np, soundfile as sf, scipy.signal as ss
import sherpa_onnx as so
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("tpl", os.path.join(HERE, "template_venus.py"))
tpl = importlib.util.module_from_spec(spec); spec.loader.exec_module(tpl)
from outro import outro_frame
import music

lang, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")

tpl.T["ru"].update(hook=["На Венере", "сутки длиннее", "года?!"], cmp_t=["Оборот вокруг оси", "длиннее её года!"])
tpl.T["en"].update(hook=["On Venus", "a day is longer", "than a year?!"], cmp_t=["One spin takes longer", "than its whole year!"])

VOICE = {
 "ru": ["На Венере сутки длиннее, чем год.",
        "Смотри: один оборот вокруг своей оси Венера делает за двести сорок три земных дня.",
        "А вокруг Солнца облетает всего за двести двадцать пять.",
        "Получается, один её оборот вокруг оси длиннее целого года!",
        "И вращается она в обратную сторону. Поэтому Солнце там встаёт на западе.",
        "Подпишись на «Факты за минуту» — новый факт каждый день.",
        "И запомни:"],
 "en": ["On Venus, a day is longer than a year.",
        "Here's why: Venus takes two hundred and forty-three Earth days to spin once on its axis.",
        "But it circles the Sun in just two hundred and twenty-five.",
        "So a single spin takes longer than its whole year!",
        "And it spins backwards, so the Sun rises in the west.",
        "Follow Facts in One for a new fact every day.",
        "And remember,"],
}[lang]

def engine():
    if lang == "ru":
        d = f"{MODELS}/vits-piper-ru_RU-ruslan-medium/"
        m = so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=d + "ru_RU-ruslan-medium.onnx",
            tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=4)
        return so.OfflineTts(so.OfflineTtsConfig(model=m)), 0
    d = f"{MODELS}/kokoro-en-v0_19/"
    m = so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=d + "model.onnx", voices=d + "voices.bin",
        tokens=d + "tokens.txt", data_dir=d + "espeak-ng-data"), num_threads=4)
    return so.OfflineTts(so.OfflineTtsConfig(model=m)), 6

SR = 44100
tts, sid = engine()
clips = []
for line in VOICE:
    a = tts.generate(line, sid=sid, speed=1.08)
    s = ss.resample_poly(np.array(a.samples, np.float32), SR, a.sample_rate).astype(np.float32)
    nz = np.where(np.abs(s) > 0.01)[0]; s = s[max(0, nz[0] - 600): nz[-1] + 600]
    clips.append(s)

def s_outro(t, L): return outro_frame(t, lang)

def s_bridge(t, L, dur=[1.0]):
    # planet grows into exactly the hook's first frame (R=260, no text) -> invisible cut on replay
    im = tpl.BG.convert("RGBA")
    k = tpl.ease(t / max(dur[0], 0.01))
    R = int(200 + 60 * k)
    tpl.paste_c(im, tpl.GLOW, tpl.W / 2, 1230, k)
    tpl.paste_c(im, tpl.make_planet(R, -0.05 + 0.05 * k), tpl.W / 2, 1230)
    return im

LEAD = 0.12
fns = [f for f, _ in tpl.SCENES[:5]] + [s_outro, s_bridge]
scenes = []
for i, (fn, s) in enumerate(zip(fns, clips)):
    tail = 0.08 if i == len(fns) - 1 else 0.45   # bridge ends right after "remember," -> loop continues the sentence
    d = LEAD + len(s) / SR + tail
    if fn is s_outro: d = max(2.4, d)
    elif i < len(fns) - 1: d = max(2.4, d)
    scenes.append((fn, d))
s_bridge.__defaults__[0][0] = scenes[-1][1]
total = sum(d for _, d in scenes)

voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
for (fn, d), s in zip(scenes, clips):
    i = int((t0 + LEAD) * SR); voice[i:i + len(s)] += s; t0 += d
voice = voice[:int(total * SR)]
voice = voice / (np.abs(voice).max() + 1e-6) * 0.95

tt = np.arange(len(voice)) / SR
bed = music.make_track(total + 0.1, seed=3, style="space")[:len(voice)]
bed = np.pad(bed, (0, len(voice) - len(bed)))
env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
duck = 1 - 0.40 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
edge = np.clip(np.minimum(tt / 0.03, (total - tt) / 0.03), 0, 1)   # click-free, but no audible fade (loop)
mix = voice + bed * 0.42 * duck
mix = np.tanh(mix * 1.1) / np.tanh(1.1) * 0.97 * edge
wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)

def fade_io(im, t, dur, fin, fout):
    k = 1.0
    if fin: k = min(k, t / 0.25)
    if fout: k = min(k, (dur - t) / 0.25)
    if k >= 1: return im.convert("RGB")
    blk = Image.new("RGBA", im.size, (0, 0, 0, int(255 * (1 - max(0, k)))))
    return Image.alpha_composite(im, blk).convert("RGB")

L = tpl.T[lang]; files = []
for i, (fn, dur) in enumerate(scenes):
    out = f"{outdir}/{lang}_s{i}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{tpl.W}x{tpl.H}", "-r", str(tpl.FPS), "-i", "-", "-c:v", "libx264", "-crf", "19",
        "-preset", "veryfast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = int(round(dur * tpl.FPS))
    for k in range(n):
        t = k / tpl.FPS
        p.stdin.write(fade_io(fn(t, L), t, dur, fin=i > 0, fout=i < len(scenes) - 2).tobytes())
    p.stdin.close(); p.wait(); files.append(out)
lst = f"{outdir}/{lang}_list.txt"
open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
out = f"{outdir}/Venus_{lang.upper()}_v3.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", out], check=True)
print(out, round(total, 1), "s")
