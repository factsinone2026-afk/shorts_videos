import sys, json, glob, difflib, re, numpy as np, soundfile as sf, sherpa_onnx as so
sys.path.insert(0,"/home/claude/tts"); from tts import make
D="/home/claude/tts/sherpa-onnx-small-zipformer-ru-2024-09-18/"
f=lambda p: sorted(glob.glob(D+p))[0]
r=so.OfflineRecognizer.from_transducer(encoder=f("encoder.int8.onnx"),decoder=f("decoder.onnx"),joiner=f("joiner.int8.onnx"),tokens=D+"tokens.txt",num_threads=2)
norm=lambda s: re.sub(r"[^а-я ]","",s.lower().replace("ё","е").replace("ь","")).strip()
def asr(a,sr):
    s=r.create_stream(); s.accept_waveform(sr,a); r.decode_stream(s); return s.result.text
lines=json.load(open(sys.argv[1])); out=sys.argv[2]
settings=[(0.4,0.6,1.12),(0.5,0.6,1.08),(0.35,0.5,1.15)]
T=[make(*x) for x in settings]
res={}
for k,s in lines.items():
    best=None
    for ti,t in enumerate(T):
        for rep in range(3):
            a=t.generate(s,sid=0,speed=1.0); x=np.array(a.samples); h=asr(x,a.sample_rate)
            sc=difflib.SequenceMatcher(None,norm(s),norm(h)).ratio()
            if best is None or sc>best[0]: best=(sc,h,x,a.sample_rate,ti)
            if sc>0.97: break
        if best[0]>0.97: break
    sf.write(f"{out}/{k}.wav",best[2],best[3]); res[k]=(round(best[0],3),best[1],settings[best[4]],round(len(best[2])/best[3],2))
    print(k,res[k],flush=True)
json.dump(res,open(f"{out}/report.json","w"),ensure_ascii=False)
