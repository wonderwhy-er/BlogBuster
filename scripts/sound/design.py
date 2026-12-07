"""Cue designer: turns what happens on screen (reel/sfx_events.json) into a sound cue sheet, applies the rules in
SOUND_RULES.md, renders a stereo stem levelled for a -14 LUFS voice, and writes the cue sheet for tools/sound/qa.py.
usage: python3 tools/sound/design.py [--out reel/out/audio/sfx.wav] [--seed 7] [--gain-db 0] [--no-flights]
The sound for each cue type: built-in mapping below, plus palette.json (and an optional reel/palette.json override)."""
import argparse, json, os, sys, numpy as np, subprocess
sys.path.insert(0, os.path.dirname(__file__)); from synth import *
from samples import Pool, files as sample_files

ROLE_DB = {'bg': -36, 'support': -31, 'accent': -26}       # peak level per role, relative to a voice mastered at -14 LUFS
ap = argparse.ArgumentParser(); ap.add_argument('--out', default='reel/out/audio/sfx.wav'); ap.add_argument('--seed', type=int, default=7)
ap.add_argument('--gain-db', type=float, default=0.0); ap.add_argument('--no-flights', action='store_true')
A = ap.parse_args(); rng = np.random.default_rng(A.seed)
E = json.load(open('reel/sfx_events.json')); C = E['cues']; DUR = E['dur']; N = int(DUR * SR) + SR
WORDS = E.get('wordspans') or [[w, w + 0.25] for w in E['words']]
cues = []                                                    # (t, name, role, signal, pan, priority)
def cue(t, name, role, sig, pan=0.0, prio=1): cues.append(dict(t=float(t), name=name, role=role, sig=sig, pan=float(pan), prio=prio))

# ---- camera flights -> varied whooshes, scaled by how far/fast the camera actually moves ----
cam = np.array(E['cam']); ct = cam[:, 0]
sp = np.hypot(np.gradient(cam[:, 1], ct), np.gradient(cam[:, 2], ct)) + 900 * np.abs(np.gradient(np.log(cam[:, 3]), ct))
lvl = np.clip((sp - 450) / 2600, 0, 1); flights = []; on = None
for i, v in enumerate(lvl):
    if v > 0.2 and on is None: on = i
    if v <= 0.2 and on is not None: flights.append((ct[on], ct[i], lvl[on:i].max(), np.sign(np.mean(np.gradient(cam[on:i + 1, 2])) or 1))); on = None
# Transition budget (from viewer feedback: 7 similar whooshes in 72 s read as "the same whoosh"): only real section
# flights get a sound, biggest first, >= 6 s apart, <= 4 per minute, and consecutive ones from clearly different
# families (air -> paper -> swipe -> breath), each pitched +-2.5 semitones.
order = ['air', 'paper', 'swipe', 'breath']; MIN_GAP, PER_MIN = 6.0, 4
cand = sorted([f for f in flights if f[1] - f[0] >= 0.45 and f[2] >= 0.4], key=lambda f: -f[2] * (f[1] - f[0]))
chosen = []
for f in cand:
    if all(abs(f[0] - g[0]) >= MIN_GAP for g in chosen) and len(chosen) < max(1, int(PER_MIN * DUR / 60)): chosen.append(f)
if not A.no_flights:
    for k, (a, b, pk, d) in enumerate(sorted(chosen)):
        fam = order[k % len(order)]
        dur = float(np.clip((b - a) * rng.uniform(0.85, 1.05), 0.3, 1.2))
        cue(a - 0.05, f'whoosh.{fam}', 'bg', WHOOSH[fam](rng, dur), 0.25 * d, prio=1)
        cues[-1]['semis'] = 2.5

# ---- on-screen elements ----
for x in C.get('pops', []): cue(x, 'pop.card', 'support', pop_soft(rng), rng.uniform(-0.15, 0.15), 2)
for (a, d) in C.get('fills', []): cue(a, 'fill.bar', 'bg', fill_rise(rng, d, 63 + int(rng.integers(0, 2)) * 2), rng.uniform(-0.2, 0.2), 1)
for k, x in enumerate(C.get('nodes', [])): cue(x, 'blip.node', 'support', blip(rng, KEY[3 + 2 * k]), (k - 1) * 0.3, 2)
for k, x in enumerate(C.get('steps', [])): cue(x, 'blip.step', 'support', blip(rng, KEY[2 + k]), 0, 2)
for (a, d, v) in C.get('counters', []):          # key numbers are punchlines: fewer ticks, support level (viewer feedback)
    for j, (tt, sg) in enumerate(ticker(rng, a, d, n_ticks=8)): cue(tt, 'tick.counter', 'support', sg, 0.1 * np.sin(j), 1)   # fewer, clearer ticks
for x in C.get('arc', []): cue(x, 'fill.arc', 'bg', fill_rise(rng, 0.8, 70), 0, 1)
for k, x in enumerate(sorted(C.get('ticks', []))):          # checkmarks: a gesture, not a machine gun
    cue(x + rng.uniform(-0.008, 0.008), 'click.check', 'bg', click_wood(rng, 1 + 0.015 * k) * (1.0 if k % 5 == 0 else 0.7), (k % 5 - 2) * 0.12, 1)
for x in C.get('strips', []): cue(x, 'blip.strip', 'bg', blip(rng, KEY[5]), 0, 1)
for x in C.get('question', []):
    cue(x, 'thud.question', 'accent', thud_muted(rng), 0, 3); cues[-1]['gain'] = 3
    cue(x + 0.05, 'chime.question', 'support', chime(rng, [70, 75], 0.14, 1.2), 0, 3); cues[-1]['gain'] = 2
for x in C.get('end', []): cue(x, 'chime.resolve', 'support', chime(rng, [75, 79, 82]), 0, 3)
PAL = json.load(open(os.path.join(os.path.dirname(__file__), 'palette.json')))
if os.path.exists('reel/palette.json'): PAL.update(json.load(open('reel/palette.json')))   # per-video overrides
BUILTIN = {'pops', 'fills', 'nodes', 'steps', 'counters', 'arc', 'ticks', 'strips', 'question', 'end', 'quiet', 'punch', 'words'}
for kind, times in C.items():                                 # every other cue type: the palette decides the sound
    name = PAL.get(kind)
    if kind in BUILTIN or kind.startswith('_') or not name or name not in SOUNDS: continue
    gen, role, _ = SOUNDS[name]
    for x in times: cue(x[0] if isinstance(x, list) else x, name, role, gen(rng), rng.uniform(-0.2, 0.2), 2)

# ---- real recordings (optional, never shipped): a sound with files in ~/.blogbuster/sfx/<name>/ uses them instead ----
LIB = {'pop.card': 'pop.soft', 'fill.bar': 'fill.rise', 'fill.arc': 'fill.rise', 'blip.node': 'blip', 'blip.step': 'blip', 'blip.strip': 'blip',
       'tick.counter': 'click.soft', 'click.check': 'click.wood', 'thud.question': 'thud.muted'}
pool = Pool(rng); swapped = 0
for c in cues:
    lib = LIB.get(c['name'], c['name'])
    if sample_files(lib):
        y = pool.get(lib, max_dur=max(0.15, c['sig'].size / SR * 1.5), semis=c.get('semis', 0.8))
        if y is not None and y.size: c['sig'], c['src'], c['file'] = y, 'recording', os.path.basename(pool.last[lib]); swapped += 1

# ---- rules ----
def in_attack(t):                                            # the first 90 ms of a word is where a click hurts most
    for s, e in WORDS:
        if s - 0.01 <= t < s + 0.09: return s
    return None
moved = 0
for c in cues:
    if c['sig'].size < 0.1 * SR:                             # transients only: slide into the gap before the word if there is room
        s = in_attack(c['t'])
        if s is not None:
            prev_end = max([e for _, e in WORDS if e <= s] or [0])
            if s - prev_end > 0.08 and c['t'] - (s - 0.05) < 0.12: c['t'] = s - 0.05; moved += 1
            else: c['gain'] = c.get('gain', 0) - 3
cues.sort(key=lambda c: c['t']); kept = []
for c in cues:                                               # density: at most 5 non-gesture cues in any 2 s window
    win = [k for k in kept if k['t'] > c['t'] - 2 and k['name'] not in ('click.check', 'tick.counter')]
    if c['name'] not in ('click.check', 'tick.counter') and len(win) >= 5 and c['prio'] < 3: continue
    kept.append(c)
out = np.zeros((N, 2))
for c in kept:
    sg = c['sig'] / (np.abs(c['sig']).max() + 1e-12) * 10 ** ((ROLE_DB[c['role']] + c.get('gain', 0) + A.gain_db) / 20)
    i = int(c['t'] * SR); sg = sg[:max(0, N - i)]; l, r = np.cos((c['pan'] + 1) * np.pi / 4), np.sin((c['pan'] + 1) * np.pi / 4)
    out[i:i + len(sg), 0] += sg * l * np.sqrt(2); out[i:i + len(sg), 1] += sg * r * np.sqrt(2); c['dur'] = len(sg) / SR
n = int(0.3 * SR); irr = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR / 0.06)[:, None]; irr[:int(0.008 * SR)] = 0
for ch in range(2):                                          # same small room as the voice
    wet = np.fft.irfft(np.fft.rfft(out[:, ch], 2 * N) * np.fft.rfft(irr[:, ch], 2 * N), 2 * N)[:N]; out[:, ch] += wet / np.sqrt(np.sum(irr[:, ch] ** 2)) * 10 ** (-17 / 20)
out = out[:int(DUR * SR)]
os.makedirs(os.path.dirname(A.out), exist_ok=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', A.out], input=out.tobytes(), check=True)
json.dump([{k: v for k, v in c.items() if k != 'sig'} for c in kept], open(os.path.splitext(A.out)[0] + '_cues.json', 'w'), indent=0)
fam = {}
for c in kept: fam[c['name']] = fam.get(c['name'], 0) + 1
print(f'sound design: {len(kept)} cues ({swapped} from recordings, {len(cues) - len(kept)} dropped for density, {moved} nudged off word attacks): ' + ', '.join(f'{k} x{v}' for k, v in fam.items()))
