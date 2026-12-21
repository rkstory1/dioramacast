"""align.py PROJECT: voice/voice.mp3 + voice/script.txt -> timeline.json. Every word of the script gets a start and
end time (faster-whisper), so shots and events can be cued on spoken words. project.json: lead (s of picture before
the voice), tail (s after it). Re-run it after any change to the voice."""
import difflib, json, os, re, subprocess, sys
P = sys.argv[1] if len(sys.argv) > 1 else '.'
cfg = json.load(open(f'{P}/project.json')) if os.path.exists(f'{P}/project.json') else {}
lead, tail = cfg.get('lead', 0.5), cfg.get('tail', 1.8)
from faster_whisper import WhisperModel
m = WhisperModel(cfg.get('whisper', 'small.en'), device='cpu', compute_type='int8')
import numpy as np
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{P}/voice/voice.mp3', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
audio = np.frombuffer(raw, np.float32)
segs, _ = m.transcribe(audio, word_timestamps=True, language='en', condition_on_previous_text=False)
heard = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
script = open(f'{P}/voice/script.txt').read().split()
n = lambda w: re.sub(r'[^a-z0-9]', '', w.lower())
a, b = [n(w) for w in script], [n(w[0]) for w in heard]
out = [None] * len(script)
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
bad = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal':
        for q in range(i2 - i1):
            out[i1 + q] = heard[j1 + q][1:]
    elif i2 > i1:
        if j2 > j1:
            s, e = heard[j1][1], heard[j2 - 1][2]
        else:
            s = heard[j1 - 1][2] if j1 else 0
            e = heard[j1][1] if j1 < len(heard) else s + 0.3
        step = max(0.0, e - s) / (i2 - i1)
        for q in range(i2 - i1):
            out[i1 + q] = (s + q * step, s + (q + 1) * step)
        bad.append((' '.join(script[i1:i2]), ' '.join(w[0] for w in heard[j1:j2])))
dur = len(audio) / 16000
words = [dict(t=w, w=n(w), s=round(o[0] + lead, 3), e=round(o[1] + lead, 3)) for w, o in zip(script, out)]
json.dump(dict(fps=30, lead=lead, end=round(dur + lead + tail, 3), words=words), open(f'{P}/timeline.json', 'w'))
print(len(words), 'words, film', round(dur + lead + tail, 2), 's')
print('heard differently:', bad)
