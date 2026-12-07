"""Read-along edit of the raw take. Cuts ONLY inside measured silence, never at word timestamps: TTS timestamps can be
off by 100-250 ms (eleven_v4 ran ~140 ms late), and cutting at them swallows syllables ("c-puter", "the a-cle").
  1. Finds pauses in the audio itself (10 ms frames > 28 dB under the speech level, >= 90 ms long).
  2. Measures how far the timestamps are off against those pauses and shifts every word by that (highlights stay in sync).
  3. Shortens each pause to a steady breath chosen by the punctuation before it (sentence 0.32 s, paragraph 0.5 s,
     comma 0.2 s, other 0.12 s), keeping 35 ms of the pause's own edges untouched (soft consonants, breath tails) and
     joining with a 10 ms crossfade. Pauses shorter than the target get silence added in their middle.
  4. Starts at the first speech onset (an in-breath before the first word is dropped), LEAD s of quiet before it,
     soft 15 ms entry; ends 0.3 s after the last speech.
Then light compression, -16 LUFS. Env: LEAD (0.6), PARA_PAUSE, SENT_PAUSE, COMMA_PAUSE, WORD_PAUSE, TAIL (1.6),
SKIP_WORDS (drop the first N spoken words, e.g. a title read aloud). Writes reel/splices.json for tools/sound/qa.py
(each cut: out_t, raw_prev_out = cut start, raw_in = cut end) — qa checks that no cut removed speech.
usage: python3 tools/tighten_soft.py   (reel/voice_raw.mp3 + reel/words_raw.json -> reel/voice.wav + reel/words.js)"""
import json, os, re, subprocess
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent.parent / 'reel'
SR, HOP = 44100, 441
env = lambda k, d: float(os.environ.get(k, d))
LEAD, PARA, SENT, COMMA, WORD = env('LEAD', 0.6), env('PARA_PAUSE', 0.5), env('SENT_PAUSE', 0.32), env('COMMA_PAUSE', 0.2), env('WORD_PAUSE', 0.12)
EDGE, XF = 0.035, 0.010

a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(D / 'voice_raw.mp3'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                 capture_output=True, check=True).stdout, np.float32).copy()
W = json.loads((D / 'words_raw.json').read_text())
n = len(a) // HOP
db = 20 * np.log10(np.sqrt((a[:n * HOP].reshape(n, HOP) ** 2).mean(1)) + 1e-9)
speech = np.percentile(db[db > -60], 80)
quiet = db < speech - 28
runs, i = [], 0                                   # silent runs (seconds) >= 90 ms
while i < n:
    if quiet[i]:
        j = i
        while j < n and quiet[j]: j += 1
        if j - i >= 9: runs.append([i * HOP / SR, j * HOP / SR])
        i = j
    else: i += 1

# timestamp offset: pause centres vs the nearest timestamp gap centres (only gaps that are clearly pauses)
gaps = [((W[k]['e'] + W[k + 1]['s']) / 2, k) for k in range(len(W) - 1) if W[k + 1]['s'] - W[k]['e'] > 0.06]
offs = []
for r0, r1 in runs:
    if gaps:
        c, _ = min(gaps, key=lambda g: abs(g[0] - (r0 + r1) / 2))
        if abs(c - (r0 + r1) / 2) < 0.4: offs.append((r0 + r1) / 2 - c)
OFF = float(np.clip(np.median(offs), -0.3, 0.3)) if len(offs) >= 3 else 0.0
for w in W: w['s'] += OFF; w['e'] += OFF

SKIP = int(os.environ.get('SKIP_WORDS', '0'))
paras = [p.split() for p in re.sub(r'\[[^\]]*\]\s*', '', (D / 'script.txt').read_text()).strip().split('\n\n')]
PEND, k = set(), 0
for p in paras: k += len(p); PEND.add(k - 1)
if k != len(W): PEND = set()

def want(t):                                      # target pause by the last word that ends before the pause centre
    prev = [i for i, w in enumerate(W) if w['e'] <= t + 0.08]
    if not prev: return WORD
    i = prev[-1]; w = W[i]['w']
    return PARA if i in PEND else SENT if re.search(r'[.?!]["”]?$', w) else COMMA if re.search(r'[,;:—–-]$', w) else WORD

# speech span: from the first onset loud enough to be a word (in-breaths are 15+ dB quieter) to the last speech
loud = np.where(db > speech - 12)[0]
start_floor = W[SKIP - 1]['e'] + 0.02 if SKIP else 0.0
first = next((f for f in loud if f * HOP / SR >= start_floor), loud[0])
t0 = max(start_floor, first * HOP / SR - 0.05)
for r in runs:                                    # begin right after the pause that holds the onset, if any
    if r[0] <= t0 <= r[1]: t0 = max(t0, r[1] - EDGE)
t1 = min(len(a) / SR, (loud[-1] + 1) * HOP / SR + 0.3)

keep, SPL, pos = [], [], t0                       # kept raw intervals
for r0, r1 in runs:
    if r1 <= t0 or r0 >= t1: continue
    L = r1 - r0; T = max(want((r0 + r1) / 2), 2 * EDGE)
    if L > T + 0.02:                              # shorten: keep T/2 from each edge
        c0, c1 = r0 + T / 2, r1 - T / 2
        keep.append((pos, c0)); pos = c1
        SPL.append({'raw_prev_out': round(c0, 4), 'raw_in': round(c1, 4)})
    elif L < T - 0.02:                            # lengthen: silence in the middle of the pause
        m = (r0 + r1) / 2; keep.append((pos, m)); keep.append(('pad', T - L)); pos = m
keep.append((pos, t1))

segs, out_t, MAP = [np.zeros(int(LEAD * SR), np.float32)], LEAD, []   # MAP: (raw_start, raw_end, out_start)
for kk, seg in enumerate(keep):
    if seg[0] == 'pad':
        x = np.zeros(int(seg[1] * SR), np.float32); segs.append(x); out_t += len(x) / SR; continue
    s, e = seg; x = a[int(s * SR):int(e * SR)].copy()
    f = min(int(XF * SR), len(x) // 2)
    if kk == 0: g = min(int(0.015 * SR), len(x) // 2); x[:g] *= np.linspace(0, 1, g) ** 2
    elif f: x[:f] *= np.linspace(0, 1, f)
    if f: x[-f:] *= np.linspace(1, 0, f)
    MAP.append((s, e, out_t))
    segs.append(x); out_t += len(x) / SR
for sp in SPL:                                    # where each cut sits in the output, and the word after it
    for s, e, o in MAP:
        if abs(s - sp['raw_in']) < 1e-3: sp['out_t'] = round(o, 4)
    sp['word'] = next((w['w'] for w in W if w['s'] >= sp['raw_in'] - 0.05), '')

def to_out(t):
    for s, e, o in MAP:
        if t < s: return o                        # inside a removed pause: snap to the next kept audio
        if t <= e: return o + t - s
    return MAP[-1][2] + MAP[-1][1] - MAP[-1][0]
out = []
for w in W[SKIP:]:
    s = to_out(max(w['s'], t0)); e = max(s + 0.04, to_out(w['e']))
    out.append({'w': w['w'], 's': round(s, 3), 'e': round(e, 3)})
for i in range(1, len(out)): out[i]['s'] = max(out[i]['s'], out[i - 1]['s'] + 0.02)

np.concatenate(segs).astype(np.float32).tofile(D / 'tight.f32')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', str(D / 'tight.f32'), '-af',
                f'afade=t=in:st={LEAD:.3f}:d=0.04,acompressor=threshold=-22dB:ratio=1.8:attack=12:release=180:makeup=1.5,loudnorm=I=-16:TP=-1.5:LRA=9',
                '-ar', '48000', str(D / 'voice.wav')], check=True)
(D / 'tight.f32').unlink()
(D / 'splices.json').write_text(json.dumps(SPL))
(D / 'words.js').write_text('window.WORDS=' + json.dumps(out) + ';\n')
dur = out_t
(D / 'reel.json').write_text(json.dumps({'slug': D.parent.name, 'duration': round(dur + env('TAIL', 1.6) - 0.3, 2), 'fps': 30}) + '\n')
print(f'{len(out)} words, {dur:.2f}s, {len(out) / dur * 60:.0f} wpm; timestamps shifted {OFF * 1000:+.0f} ms; '
      f'{len(SPL)} cuts, all inside pauses; started at {t0:.2f}s of the raw take')
