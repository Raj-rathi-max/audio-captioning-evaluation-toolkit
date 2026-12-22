"""Rebuild the bundled synthetic source clips (requires FFmpeg with flite + libmp3lame).
All audio is generated from authored English text; no human voices or third-party recordings.
"""
import base64, json, math, random, subprocess, tempfile, wave, array
from pathlib import Path
from audiolens.cases import CASES
ROOT=Path(__file__).resolve().parents[1]
RATE=16000

def rms(values):
    return math.sqrt(sum(v*v for v in values)/max(1,len(values)))/32768

def stats(data):
    peak=max(abs(x) for x in data)/32768
    level=rms(data)
    frames=[data[i:i+320] for i in range(0,len(data),320)]
    silence=sum(rms(f)<.01 for f in frames)/len(frames)
    wave_bins=[round(max(abs(x) for x in data[i*len(data)//88:(i+1)*len(data)//88])/32768,3) for i in range(88)]
    return {"duration":round(len(data)/RATE,3),"sample_rate":RATE,"channels":1,
            "peak_dbfs":round(20*math.log10(max(peak,1e-8)),1),"rms_dbfs":round(20*math.log10(max(level,1e-8)),1),
            "clipped_pct":round(sum(abs(x)>=32767 for x in data)/len(data)*100,3),"silence_pct":round(silence*100,2),"waveform":wave_bins}
def clip(x):return max(-32768,min(32767,round(x)))
def generate():
    result={}
    with tempfile.TemporaryDirectory() as t:
        t=Path(t)
        for case in CASES:
            text=t/"speech.txt";text.write_text(case.source,encoding="utf-8")
            raw=t/"raw.wav"; out=t/"clip.wav"; mp3=t/"clip.mp3"
            subprocess.run(["ffmpeg","-loglevel","error","-y","-f","lavfi","-i",f"flite=textfile={text}:voice=slt","-ar",str(RATE),"-ac","1","-c:a","pcm_s16le",str(raw)],check=True)
            with wave.open(str(raw),"rb") as f: data=array.array("h",f.readframes(f.getnframes()))
            rng=random.Random(case.id)
            cond=case.condition
            if cond=="quiet": data=array.array("h",(clip(x*.13) for x in data))
            if cond=="clip": data=array.array("h",(clip(x*6) for x in data))
            if cond=="noise": data=array.array("h",(clip(x+rng.randint(-1250,1250)) for x in data))
            if cond=="buzz": data=array.array("h",(clip(x+2300*math.sin(2*math.pi*110*i/RATE)) for i,x in enumerate(data)))
            if cond in ("chime","beeps"):
                prefix=array.array("h")
                for k in range(2 if cond=="beeps" else 1):
                    prefix.extend(clip(9000*math.sin(2*math.pi*880*i/RATE)*min(1,i/200,(3200-i)/200)) for i in range(3200))
                    prefix.extend([0]*2000)
                data=prefix+data
            with wave.open(str(out),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(RATE);f.writeframes(data.tobytes())
            subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(out),"-codec:a","libmp3lame","-b:a","24k",str(mp3)],check=True)
            result[case.id]={"metrics":stats(data),"mp3":base64.b64encode(mp3.read_bytes()).decode()}
    (ROOT/"audiolens"/"audio_samples.json").write_text(json.dumps(result,separators=(",",":"))+"\n")
if __name__=="__main__":generate()
