"""Gentler version of the wordreel tighten step, for read-along: trims long silences but keeps short
breaths (sentence 0.30 s, comma 0.15 s, word 0.05 s), no speed-up, voice compressed and normalised to -16 LUFS.
usage: python3 tools/tighten_soft.py   (reel/voice_raw.mp3 + reel/words_raw.json -> reel/voice.wav + reel/words.js)"""
import json, re, subprocess
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent.parent / 'reel'
SR = 44100
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(D / 'voice_raw.mp3'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
a = np.frombuffer(raw, np.float32)
W = json.loads((D / 'words_raw.json').read_text())
segs, out, t = [], [], 0.25
segs.append(np.zeros(int(0.25 * SR), np.float32))
for i, w in enumerate(W):
    keep = 0.30 if re.search(r'[.?!]["”]?$', w['w']) else 0.15 if w['w'].endswith(',') else 0.05
    s = w['s'] if i == 0 else max(w['s'] - 0.02, W[i - 1]['e'])
    e = min(w['e'] + keep, W[i + 1]['s'] - 0.02) if i < len(W) - 1 else w['e'] + 0.3
    e = max(e, w['e'])
    seg = a[int(s * SR):int(e * SR)]
    out.append({'w': w['w'], 's': round(t + w['s'] - s, 3), 'e': round(t + w['e'] - s, 3)})
    segs.append(seg); t += len(seg) / SR
np.concatenate(segs).astype(np.float32).tofile(D / 'tight.f32')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', str(D / 'tight.f32'), '-af',
                'acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=3,loudnorm=I=-16:TP=-1.5:LRA=5', '-ar', '48000', str(D / 'voice.wav')], check=True)
(D / 'tight.f32').unlink()
(D / 'words.js').write_text('window.WORDS=' + json.dumps(out) + ';\n')
(D / 'reel.json').write_text(json.dumps({'slug': D.parent.name, 'duration': round(out[-1]['e'] + 5.0, 2), 'fps': 30}) + '\n')
dur = out[-1]['e']
print(f'{len(out)} words, {dur:.2f}s, {len(out) / dur * 60:.0f} wpm')
