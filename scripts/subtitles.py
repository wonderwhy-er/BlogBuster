"""Exact subtitles from the narration timings: reel/words.js -> reel/out/subtitles-en.srt (upload "with timing" on YouTube).
usage (from the project folder): python3 tools/subtitles.py [--max 46]
Whole sentences when they fit; longer ones are split into balanced parts, preferring commas, never leaving a one-word cue.
Better than auto-captions for names (ElevenLabs, FFmpeg, TypeSafe/Jev) because the text is the script itself."""
import argparse, json, math, re
ap = argparse.ArgumentParser(); ap.add_argument('--max', type=int, default=46); ap.add_argument('--out', default='reel/out/subtitles-en.srt'); a = ap.parse_args()
s = open('reel/words.js').read(); W = json.loads(s[s.index('['):s.rindex(']') + 1])
def ts(t): m = int(t // 60); h = m // 60; m %= 60; sec = t % 60; ms = min(999, int(round((sec - int(sec)) * 1000))); return f'{h:02d}:{m:02d}:{int(sec):02d},{ms:03d}'
sents, cur = [], []
for w in W:
    cur.append(w)
    if re.search(r'[.?!]["”)]?$', w['w']): sents.append(cur); cur = []
if cur: sents.append(cur)
cues = []
for S in sents:
    txt = ' '.join(w['w'] for w in S); n = max(1, math.ceil(len(txt) / a.max)); target = len(txt) / n; parts, p = [], []
    for i, w in enumerate(S):
        p.append(w); L = len(' '.join(x['w'] for x in p)); rem = len(S) - i - 1
        if len(parts) < n - 1 and rem >= 2 and (L >= target or (re.search(r'[,:;]$', w['w']) and L >= 0.6 * target)): parts.append(p); p = []
    if p:
        if parts and len(p) <= 1: parts[-1] += p
        else: parts.append(p)
    cues += [(q[0]['s'], q[-1]['e'], ' '.join(x['w'] for x in q)) for q in parts]
out = []
for k, (s0, e0, t) in enumerate(cues):
    nb = cues[k + 1][0] if k + 1 < len(cues) else e0 + 0.8
    out.append(f'{k + 1}\n{ts(s0)} --> {ts(min(max(e0 + 0.15, s0 + 1.0), nb - 0.02))}\n{t}\n')
open(a.out, 'w').write('\n'.join(out))
print(f'{len(cues)} cues -> {a.out} (longest {max(len(c[2]) for c in cues)} chars)')
