"""Sound QA: measures what an obsessive editor listens for, so problems are found before anyone hears them.
usage: python3 tools/sound/qa.py reel/out/flyover.mp4 [--sfx reel/out/audio/sfx.wav]
Reads the mix, the stems written by podcast_mix.py (reel/out/audio/voice.wav, bed.wav), words.js and the cue sheet.
Prints PASS / WARN / FAIL per check and writes <mix>_qa.json."""
import argparse, json, os, re, subprocess, numpy as np
SR = 48000
ap = argparse.ArgumentParser(); ap.add_argument('mix'); ap.add_argument('--sfx'); A = ap.parse_args()
def ld(p, ch=1):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).astype(float)
    return x.reshape(-1, ch) if ch > 1 else x
db = lambda x: 20 * np.log10(np.maximum(x, 1e-12))
rms = lambda x: float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0
def seg(x, a, b): return x[max(0, int(a * SR)):max(0, int(b * SR))]
def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))
res = []
def report(name, status, detail): res.append(dict(check=name, status=status, detail=detail)); print(f'{status:4s}  {name:22s} {detail}')

STEMS = os.path.join(os.path.dirname(os.path.abspath(A.mix)), 'audio')   # podcast_mix writes its stems next to the mix
if not os.path.exists(os.path.join(STEMS, 'voice.wav')): STEMS = 'reel/out/audio'
mix2 = ld(A.mix, 2); mix = mix2.mean(1); voice = ld(f'{STEMS}/voice.wav'); bed = ld(f'{STEMS}/bed.wav') if os.path.exists(f'{STEMS}/bed.wav') else None
s = open('reel/words.js').read(); W = json.loads(s[s.index('['):s.rindex(']') + 1]); first, last = W[0]['s'], W[-1]['e']; DUR = len(mix) / SR

# 1 loudness
o = subprocess.run(['ffmpeg', '-hide_banner', '-i', A.mix, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]); LRA = float(re.findall(r'LRA:\s+(-?[\d.]+) LU', o)[-1]); TP = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', o)[-1])
report('loudness', 'PASS' if -15 <= I <= -13 and TP <= -1.0 else 'FAIL', f'{I:.1f} LUFS (target -14), true peak {TP:.1f} dBFS (max -1), range {LRA:.1f} LU')

# 2 start: no dip right before the voice, no entry from digital silence
BEDINFO = json.load(open(f'{STEMS}/bed.json')) if os.path.exists(f'{STEMS}/bed.json') else {}
BEAT = 60 / BEDINFO['bpm'] if BEDINFO.get('bpm') else None   # rhythmic bed: measure per 8th note / beat, not per 50 ms
if BEAT:
    w = [db(rms(seg(mix, first - 3 * BEAT / 2 + k * BEAT / 2, first - BEAT + k * BEAT / 2))) for k in range(3)]
else:
    w = [db(rms(seg(mix, first - 0.35 + k * 0.05, first - 0.30 + k * 0.05))) for k in range(6)]
dip = max(w) - w[-1]; zero = rms(seg(voice, first - 0.3, first - 0.02)) < 1e-6
report('start', 'FAIL' if dip > 1.5 or zero else 'PASS', f'level change in the 300 ms before the first word: -{dip:.1f} dB (max 1.5); voice starts from ' + ('digital silence' if zero else 'room tone'))
att = seg(voice, first - 0.05, first + 0.25); e = np.sqrt(np.convolve(att ** 2, np.ones(48) / 48, 'same')); pk = e.max()
rise = (np.argmax(e > pk * 0.5) - np.argmax(e > pk * 0.01)) / SR * 1000
report('voice attack', 'WARN' if rise < 20 else 'PASS', f'first word rises in {rise:.0f} ms (under 20 ms reads as a jump cut)')

# 3 tail / dead air
tail = DUR - last; tw = 0.05
if os.path.exists(f'{STEMS}/bed.json') and json.load(open(f'{STEMS}/bed.json')).get('bpm'): tw = 30 / json.load(open(f'{STEMS}/bed.json'))['bpm']
env = [db(rms(seg(mix, t, t + tw))) for t in np.arange(last, DUR - tw, 0.05)]
quiet = 0.05 * sum(1 for x in env if x < -50)
report('tail', 'FAIL' if quiet > 1.0 or tail > 2.5 else 'PASS', f'{tail:.1f} s after the last word, {quiet:.1f} s of it near-silent (max 1.0)')

# 4 clicks the edit introduced (vs. bursts already in the raw TTS take)
def bursts(x):
    d = np.diff(x); e = np.sqrt(np.convolve(d ** 2, np.ones(96) / 96, 'same')); loc = np.convolve(e, np.ones(9600) / 9600, 'same')
    ev = []
    for k in np.where((e > 8 * loc) & (e > 1e-4))[0]:
        if not ev or k - ev[-1] > 4800: ev.append(k)
    return [k / SR for k in ev]
raw = ld('reel/voice_raw.mp3') if os.path.exists('reel/voice_raw.mp3') else None
bm, br = bursts(mix), (bursts(raw) if raw is not None else [])
rate_m, rate_r = len(bm) / DUR * 60, (len(br) / (len(raw) / SR) * 60 if raw is not None else 0)
report('clicks', 'FAIL' if rate_m > rate_r * 1.5 + 2 else 'PASS', f'{len(bm)} sharp bursts ({rate_m:.1f}/min) vs raw voice {rate_r:.1f}/min — more than the raw means the edit adds clicks')
if os.path.exists('reel/splices.json'):
    S = json.load(open('reel/splices.json')); hard = 0
    for sp in S:
        i = int(sp['out_t'] * SR); jump = abs(voice[i] - voice[i - 1]) if 0 < i < len(voice) else 0
        hard += jump > 0.05
    report('splices', 'FAIL' if hard else 'PASS', f'{len(S)} joins in the voice, {hard} with a waveform step > 0.05')
    if raw is not None:   # what each cut REMOVED from the raw take must be silence, not syllables (TTS timestamps drift)
        fr = lambda x: [db(rms(x[k:k + 480])) for k in range(0, max(1, len(x) - 480), 240)]
        sp_lvl = np.percentile([v for v in fr(raw) if v > -60], 80); bad = []
        for sp in S:
            if sp.get('raw_prev_out') is None or sp['raw_in'] - sp['raw_prev_out'] < 0.01: continue
            pk = max(fr(seg(raw, sp['raw_prev_out'], sp['raw_in'])) or [-120])
            if pk > sp_lvl - 22: bad.append(f"{sp.get('out_t', 0):.1f}s '{sp.get('word', '')}' ({pk - sp_lvl:+.0f} dB)")
        report('cut content', 'FAIL' if bad else 'PASS', f'{len(bad)} of {len(S)} cuts removed speech-level audio (swallowed syllables)' + (': ' + ', '.join(bad[:6]) if bad else ''))

# 5 pacing
gaps = [W[i + 1]['s'] - W[i]['e'] for i in range(len(W) - 1)]; sg = [g for i, g in enumerate(gaps) if re.search(r'[.?!]["”]?$', W[i]['w'])]
wpm = len(W) / (last - first) * 60
report('pacing', 'PASS' if 150 <= wpm <= 185 and (not sg or max(sg) < 1.0) else 'WARN', f'{wpm:.0f} wpm (read-along 150-185), ' + (f'sentence gaps {min(sg):.2f}-{max(sg):.2f} s, median {np.median(sg):.2f}' if sg else 'no between-sentence gaps'))

# 6 music bed: ducking depth and pumping
if bed is not None:
    bw, bs = (4 * BEAT, BEAT) if BEAT else (0.05, 0.05)    # a pulse bed is judged over a bar, its repeating pattern (hits decay by design)
    be = np.array([rms(seg(bed, t, t + bw)) for t in np.arange(first, last - bw, bs)]); be = db(be[be > 0])
    jumps = np.abs(np.diff(be)); report('bed movement', 'WARN' if jumps.max() > 3 else 'PASS', f'largest {int(bs * 1000)} ms-step level change over {int(bw * 1000)} ms windows {jumps.max():.1f} dB (pumping if > 3), range {np.percentile(be, 95) - np.percentile(be, 5):.1f} dB')
    vb = db(rms(voice)) - db(rms(seg(bed, first, last)))
    report('bed level', 'PASS' if 14 <= vb <= 30 else 'WARN', f'music sits {vb:.1f} dB under the voice (14-30)')

# 6b emotional beats: a line marked as a beat (window.__sfx.punch) must actually lift in the voice. A flat read under
#    a music dip sounds worse than no dip (viewer feedback on "And my jaw dropped").
def f0(x):
    out, w = [], int(0.04 * SR)
    for i in range(0, len(x) - w, w // 2):
        fr = x[i:i + w]
        if rms(fr) < 0.02: continue
        fr = fr - fr.mean(); c = np.correlate(fr, fr, 'full')[w - 1:]; lo, hi = int(SR / 320), int(SR / 70); k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > 0.45 * c[0]: out.append(SR / k)
    return np.array(out)
ev = json.load(open('reel/sfx_events.json')) if os.path.exists('reel/sfx_events.json') else {}
punch = (ev.get('cues') or {}).get('punch') or []
if punch:
    # judged against the 3 s of speech just before the line (not the whole take): the viewer compares with what they just heard.
    # Over-acted = > 4 dB louder or > +6 st over the line before (the rejected 'jaw dropped' read: +7 dB, ~+6 st); clearly sinking
    # (< -1 st) loses the beat. |lift| >= 9 st is treated as a pitch-tracking octave error and skipped.
    flat, loud = [], []
    for p_ in punch:
        i = min(range(len(W)), key=lambda k: abs(W[k]['s'] - p_)); j = i
        while j < len(W) - 1 and not re.search(r'[.?!]["”]?$', W[j]['w']): j += 1
        a0 = max(first, W[i]['s'] - 3.0); ctx, line = seg(voice, a0, W[i]['s'] - 0.05), seg(voice, W[i]['s'], W[j]['e'])
        cf, pf = f0(ctx), f0(line); txt = '"' + ' '.join(w['w'] for w in W[i:j + 1])[:30] + '"'
        if not (len(cf) and len(pf)): continue
        lift = 12 * np.log2(np.median(pf) / np.median(cf)); dl = db(rms(line)) - db(rms(ctx))
        if abs(lift) >= 9: lift = 0.0                               # octave error: judge loudness only
        if dl > 4.0 or lift > 6.0: loud.append(f'{txt} {lift:+.1f} st, {dl:+.1f} dB')
        elif lift < -1.0: flat.append(f'{txt} {lift:+.1f} st')
    det = (('over-acted (> +4 dB or > +6 st vs the line before): ' + ', '.join(loud) + '; ') if loud else '') + \
          (('sinking (< -1 st vs the line before): ' + ', '.join(flat)) if flat else '')
    report('emotional beats', 'WARN' if flat or loud else 'PASS', f'{len(punch)} beats; ' + (det + ' — re-voice that line (tag or none), or drop the music dip' if det else 'none over-acted (> +4 dB / +6 st) or sinking (< -1 st) vs the line before'))

# 7 sound effects
if A.sfx and os.path.exists(A.sfx):
    fx = ld(A.sfx); fx = np.pad(fx, (0, max(0, len(voice) - len(fx))))[:len(voice)]
    cj = os.path.splitext(A.sfx)[0] + '_cues.json'; cues = json.load(open(cj)) if os.path.exists(cj) else []
    gain = 10 ** ((db(rms(seg(voice, first, last))) - db(rms(seg(ld('reel/voice.wav'), first, last)))) / 20) if os.path.exists('reel/voice.wav') else 1
    vs = np.array([rms(seg(voice, wd['s'], wd['e'])) for wd in W]); vref = db(np.median(vs[vs > 0]))   # typical spoken level
    LIM = {'bg': -18, 'support': -14, 'accent': -8}; over = []; rel = []
    for c in cues:                                            # each cue's own loudness against the typical voice
        a, b = c['t'], c['t'] + min(c.get('dur', 0.2), 0.4); r_ = db(rms(seg(fx, a, b))) - vref; rel.append(r_)
        if r_ > LIM.get(c.get('role', 'bg'), -14): over.append(f"{c['name']}@{a:.1f}s {r_:+.0f}dB")
    report('sfx vs voice', 'WARN' if over else 'PASS', (f'{len(cues)} cues, {min(rel):+.0f} to {max(rel):+.0f} dB vs the spoken voice; over their role limit: ' if rel else 'No cues; over their role limit: ') + (', '.join(over[:6]) if over else 'none'))
    wh = sorted([c for c in cues if c['name'].startswith('whoosh')], key=lambda c: c['t'])
    if wh:
        gaps = [b['t'] - a['t'] for a, b in zip(wh, wh[1:])]; same = sum(a['name'] == b['name'] for a, b in zip(wh, wh[1:]))
        pm = len(wh) / DUR * 60
        report('transitions', 'WARN' if pm > 4.5 or (gaps and min(gaps) < 5) or same else 'PASS', f'{len(wh)} whooshes ({pm:.1f}/min, max 4), closest {min(gaps) if gaps else 0:.1f} s apart (min 6), {same} back-to-back same family — viewers hear similar transitions as "the same whoosh"')
    key = [c for c in cues if c['name'] in ('tick.counter', 'thud.question', 'chime.question', 'pop.card')]
    if key:
        lv = {}
        for c in key: lv[c['name']] = max(lv.get(c['name'], -99), db(rms(seg(fx, c['t'], c['t'] + min(c.get('dur', 0.2), 0.4)))) - vref)
        quiet = sorted(f'{n} ({v:+.0f} dB)' for n, v in lv.items() if v < -30)   # the moment lands if its strongest cue is heard
        report('key moments', 'WARN' if quiet else 'PASS', 'punchline sounds (counters, question, cards) audible over the narration' + (': too quiet — ' + ', '.join(quiet) if quiet else ''))
    mask = 0
    for wd in W:
        a = wd['s']; f_ = rms(bandpass(seg(fx, a, a + 0.06), 1000, 5000)); v_ = rms(bandpass(seg(voice, a, a + 0.06), 1000, 5000))
        mask += v_ > 0 and db(f_) - db(v_) > -12
    report('masking', 'WARN' if mask > 3 else 'PASS', f'{mask} word attacks with effects within 12 dB in the 1-5 kHz speech band')
    names = {}
    for c in cues: names.setdefault(c['name'], []).append(c)
    same = []
    for n_, cs in names.items():
        if len(cs) < 2 or 'tick' in n_: continue
        segs_ = [seg(fx, c['t'], c['t'] + min(0.3, c.get('dur', 0.3))) for c in cs]; L = min(len(x) for x in segs_)
        for i in range(len(segs_) - 1):
            a_, b_ = segs_[i][:L], segs_[i + 1][:L]; r_ = abs(np.dot(a_, b_)) / (np.linalg.norm(a_) * np.linalg.norm(b_) + 1e-12)
            if r_ > 0.9: same.append(f'{n_} ({r_:.2f})')
    report('repetition', 'WARN' if same else 'PASS', 'identical-sounding repeats: ' + (', '.join(sorted(set(same))) if same else 'none (every repeat varies)'))
    t_ = np.array([c['t'] for c in cues if c['name'] not in ('click.check', 'tick.counter')]); dens = max([np.sum((t_ >= x) & (t_ < x + 10)) for x in np.arange(0, DUR, 1)] or [0])
    report('density', 'WARN' if dens > 8 else 'PASS', f'busiest 10 s: {dens} cues (checks and counter ticks count as one gesture)')
    sub = rms(bandpass(fx, 20, 120)) / (rms(fx) + 1e-12)
    report('phone translation', 'WARN' if sub > 0.35 else 'PASS', f'{100 * sub ** 2:.0f}% of effect energy below 120 Hz (phones drop it)')
fails = sum(r['status'] == 'FAIL' for r in res); warns = sum(r['status'] == 'WARN' for r in res)
print(f'---- {fails} FAIL, {warns} WARN, {len(res) - fails - warns} PASS')
json.dump(res, open(os.path.splitext(A.mix)[0] + '_qa.json', 'w'), indent=1)
