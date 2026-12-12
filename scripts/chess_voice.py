"""Chess voice lines with myth_kit's lively best-take selection -> WORKDIR/v/<key>.wav.  usage: python3 chess_voice.py WORKDIR"""
import sys, os, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
WD = sys.argv[1]; cfg = json.load(open(f"{WD}/cfg.json")); os.makedirs(f"{WD}/v", exist_ok=True); log = []
for k, line in cfg["voice"].items():
    fn = f"{WD}/v/{k}.wav"
    if os.path.exists(fn): continue
    x = K.take(line, log) if cfg.get("lang", "ru") == "ru" else K.take_en(line, log)
    sf.write(fn, x, K.SR); print(k, log[-1], flush=True)
