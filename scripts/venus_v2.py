"""Venus Short v2: template_venus.py visuals + neural voiceover synced per scene.
usage: python3 venus_v2.py <ru|en> <outdir>
Voice models (see TTS section in LOG.md): sherpa-onnx<2, Piper ru_RU-ruslan-medium (sid 0), Kokoro en v0_19 (sid 6 = am_michael).
"""
import sys, os, subprocess, importlib.util, numpy as np, soundfile as sf, scipy.signal as ss
import sherpa_onnx as so

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("tpl", os.path.join(HERE, "template_venus.py"))
tpl = importlib.util.module_from_spec(spec); spec.loader.exec_module(tpl)

lang, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
MODELS = os.environ.get("TTS_MODELS", "/home/claude/tts")

# lesson: hook must be a question/contrast in second 1, text must match the voice, facts stated precisely
tpl.T["ru"].update(hook=["На Венере", "сутки длиннее", "года?!"], cmp_t=["Оборот вокруг оси", "длиннее её года!"],
                   cta=["Подпишись —", "завтра", "новый факт"])
tpl.T["en"].update(hook=["On Venus", "a day is longer", "than a year?!"], cmp_t=["One spin takes longer", "than its whole year!"],
                   cta=["Follow —", "a new fact", "tomorrow"])

VOICE = {
 "ru": ["На Венере сутки длиннее, чем год. Как такое возможно?",
        "Один оборот вокруг своей оси Венера делает за двести сорок три земных дня.",
        "А вокруг Солнца облетает всего за двести двадцать пять.",
        "Получается, один её оборот вокруг оси длиннее целого года!",
        "И вращается она в обратную сторону. Поэтому Солнце там встаёт на западе.",
        "Подпишись — завтра будет новый факт!"],
 "en": ["On Venus, a day is longer than a year. How is that possible?",
        "Venus takes two hundred and forty-three Earth days to spin once on its axis.",
        "But it circles the Sun in just two hundred and twenty-five.",
        "So a single spin takes longer than its whole year!",
        "And it spins backwards, so the Sun rises in the west.",
        "Follow for a new fact tomorrow!"],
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

LEAD = 0.15  # voice starts almost immediately (hook in first second)
scenes = []
for (fn, base), s in zip(tpl.SCENES, clips):
    scenes.append((fn, max(2.4, LEAD + len(s) / SR + 0.45)))
sys.path.insert(0, HERE); from outro import outro_frame
scenes[-1] = (lambda t, L: outro_frame(t, lang), max(2.4, scenes[-1][1]))
tpl.SCENES = scenes
total = sum(d for _, d in scenes)

voice = np.zeros(int(total * SR) + SR, np.float32); t0 = 0.0
for (fn, d), s in zip(scenes, clips):
    i = int((t0 + LEAD) * SR); voice[i:i + len(s)] += s; t0 += d
voice = voice[:int(total * SR)]
voice = voice / (np.abs(voice).max() + 1e-6) * 0.95

# self-synthesised music track (scripts/music.py), ducked under the voice
sys.path.insert(0, HERE); import music
tt = np.arange(len(voice)) / SR
bed = music.make_track(total + 0.1, seed=3, style=os.environ.get("MUSIC_STYLE", "space"))[:len(voice)]
bed = np.pad(bed, (0, len(voice) - len(bed)))
env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
duck = 1 - 0.40 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
fade = np.clip(np.minimum(tt / 1.0, (total - tt) / 1.5), 0, 1)
mix = voice + bed * 0.38 * duck * fade
mix = np.tanh(mix * 1.1) / np.tanh(1.1) * 0.97
wav = f"{outdir}/{lang}_audio.wav"; sf.write(wav, np.stack([mix, mix], 1), SR)

files = tpl.render(lang, outdir)
lst = f"{outdir}/{lang}_list.txt"
open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
out = f"{outdir}/Venus_{lang.upper()}_v2.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", out], check=True)
print(out, round(total, 1), "s")
