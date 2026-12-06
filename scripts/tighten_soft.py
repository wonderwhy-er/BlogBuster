"""Read-along edit of the raw take: trims long silences to steady breaths (sentence 0.32 s, paragraph 0.5 s, comma 0.15 s),
adds air where the take has too little, 2 ms fades on every join (no clicks), a soft first-word entry after a LEAD of
silence (0.6 s; the music fills it), light compression, -16 LUFS. Env: LEAD, PARA_PAUSE, SENT_PAUSE, TAIL (1.6 s),
SKIP_WORDS (drop the first N spoken words, e.g. a title read aloud). Writes reel/splices.json for tools/sound/qa.py.
usage: python3 tools/tighten_soft.py   (reel/voice_raw.mp3 + reel/words_raw.json -> reel/voice.wav + reel/words.js)"""
import json, os, re, subprocess
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent.parent / 'reel'
SR = 44100
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(D / 'voice_raw.mp3'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
a = np.frombuffer(raw, np.float32)
W = json.loads((D / 'words_raw.json').read_text())
SKIP = int(os.environ.get('SKIP_WORDS', '0')); PREV_E = W[SKIP - 1]['e'] if SKIP else 0.0; W = W[SKIP:]   # e.g. drop a spoken title and open on the tension
import os
PARA = float(os.environ.get('PARA_PAUSE', '0.5')); SENT = float(os.environ.get('SENT_PAUSE', '0.32'))   # breath at the end of each script paragraph (longer than a sentence)
paras = [p.split() for p in re.sub(r'\[[^\]]*\]\s*', '', (D / 'script.txt').read_text()).strip().split('\n\n')]   # [delivery tags] are not words
PEND = set(); k = 0
for p in paras: k += len(p); PEND.add(k - 1)
if k != len(W): PEND = set()
LEAD = float(os.environ.get('LEAD', '0.6'))   # quiet lead-in before the first word (the pad and an intro swell fill it)
segs, out, t, SPL = [], [], LEAD, []
segs.append(np.zeros(int(LEAD * SR), np.float32))
for i, w in enumerate(W):
    keep = PARA if i in PEND else SENT if re.search(r'[.?!]["”]?$', w['w']) else 0.15 if w['w'].endswith(',') else 0.05
    s = max(PREV_E, w['s'] - 0.08) if i == 0 else max(w['s'] - 0.02, W[i - 1]['e'])
    e = min(w['e'] + keep, W[i + 1]['s'] - 0.02) if i < len(W) - 1 else w['e'] + 0.3
    e = max(e, w['e'])
    seg = a[int(s * SR):int(e * SR)].copy(); f_ = min(int(0.002 * SR), len(seg) // 2)
    if i == 0: g_ = min(int(0.015 * SR), len(seg) // 2); seg[:g_] *= np.linspace(0, 1, g_) ** 2
    if f_: seg[:f_] *= np.linspace(0, 1, f_); seg[-f_:] *= np.linspace(1, 0, f_)   # no waveform steps at joins
    if i == 0 or s > W[i - 1].get('_e', -1) + 0.001 or segs and len(segs[-1]) and not segs[-1].any(): SPL.append({'out_t': round(t, 4), 'raw_in': round(s, 4), 'raw_prev_out': round(W[i - 1].get('_e', 0), 4) if i else None, 'word': w['w']})
    w['_e'] = e
    out.append({'w': w['w'], 's': round(t + w['s'] - s, 3), 'e': round(t + w['e'] - s, 3)})
    segs.append(seg); t += len(seg) / SR
    want = PARA if i in PEND else SENT if re.search(r'[.?!]["”]?$', w['w']) else 0
    short = want - (t - out[-1]['e'])                      # the raw take may not have that much air: add silence
    if i < len(W) - 1 and short > 0.01: segs.append(np.zeros(int(short * SR), np.float32)); t += int(short * SR) / SR
np.concatenate(segs).astype(np.float32).tofile(D / 'tight.f32')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', str(D / 'tight.f32'), '-af',
                f'afade=t=in:st={LEAD:.3f}:d=0.04,acompressor=threshold=-22dB:ratio=1.8:attack=12:release=180:makeup=1.5,loudnorm=I=-16:TP=-1.5:LRA=9', '-ar', '48000', str(D / 'voice.wav')], check=True)
(D / 'tight.f32').unlink()
(D / 'splices.json').write_text(json.dumps(SPL))
(D / 'words.js').write_text('window.WORDS=' + json.dumps(out) + ';\n')
(D / 'reel.json').write_text(json.dumps({'slug': D.parent.name, 'duration': round(out[-1]['e'] + float(os.environ.get('TAIL', '1.6')), 2), 'fps': 30}) + '\n')
dur = out[-1]['e']
print(f'{len(out)} words, {dur:.2f}s, {len(out) / dur * 60:.0f} wpm')
