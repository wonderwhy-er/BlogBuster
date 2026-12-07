"""Calm, podcast-grade audio for a BlogBuster reel, mastered and muxed onto the rendered picture.
Uses only numpy + ffmpeg. Writes --out and stems in <dir of --out>/audio/; never touches anything else.

usage (finish.sh calls it):
  python3 tools/podcast_mix.py --reel reel --video reel/out/video_only.mp4 --out reel/out/<slug>.mp4
    [--bed synth|none] [--music track.mp3] [--bed-db 14] [--turn N] [--turn-dip-db 6] [--key 0]

Design rule: the audio supports the words and never competes with them (ADHD-friendly). So: no sound effects, no
impacts, whooshes or risers, no sudden silences, no lyrics, no level jumps; every change is slow.

Voice: high-pass 75 Hz, -2.5 dB at 280 Hz (mud), +2.5 dB low shelf at 130 Hz (warmth), +2 dB at 3 kHz (presence),
+2.5 dB at 11 kHz (air), de-esser, 3:1 compression, small-room reverb ~19 dB under the dry voice (a TTS voice has no
room and sounds empty without one).
Bed (default "synth"): soft detuned chord pad in a 2.4 s reverb, one chord per script paragraph, following the
story: E-flat minor setup, darker on the problem, a suspended chord before the turn, brighter major chords after it,
a dominant on the last sentence before the sign-off, resolving to E-flat major on the sign-off. Chords crossfade over
1.4 s; brightness rises with the story; an 0.18 Hz swell keeps it alive. It sits --bed-db (14) LU under the voice
in pauses, eases 4 dB down under words (slow, 120 ms look-ahead, no pumping), dips --turn-dip-db (6) dB over ~1 s into the turn, and
fades out from 0.8 s before the last word over 1.8 s so the end card is silent.
--music replaces the pad with a track the user owns or licenses (looped, same level, ducking and fade-out).
--bed none: processed voice only.
Master: light bus compression, two-pass loudnorm to -14 LUFS / -1 dBTP, limiter.
"""
import argparse, json, os, re, subprocess
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--reel', default='reel', help='folder with voice.wav, words.js, script.txt')
ap.add_argument('--video', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--bed', choices=['pulse', 'synth', 'none'], default='pulse')
ap.add_argument('--bpm', type=float, default=100, help='pulse bed tempo')
ap.add_argument('--pulse-style', choices=['pluck', 'keys'], default='pluck')
ap.add_argument('--music', help='use this track (user-owned or licensed) as the bed instead of the pad')
ap.add_argument('--bed-db', type=float, help='bed level under the voice in pauses, LU (default 14 pad, 12 music)')
ap.add_argument('--turn', type=int, help='1-based script paragraph where the story turns (default: ~2/3 in)')
ap.add_argument('--turn-dip-db', type=float, default=6.0, help='gentle dip of the bed into the turn, dB (0 = none)')
ap.add_argument('--sfx', help='stereo wav of sound effects (tools/sound/design.py), mixed relative to the voice')
ap.add_argument('--sfx-db', type=float, default=0.0, help='extra gain for the sfx stem, dB')
ap.add_argument('--bed-dips', default='', help='comma-separated times: the bed eases down 6 dB before each emotional beat and returns over 1.4 s (never a mute)')
ap.add_argument('--key', type=int, default=0, help='transpose the pad by semitones (0 = E-flat minor)')
A = ap.parse_args()
SR = 48000
rng = np.random.default_rng(7)
STEM = os.path.join(os.path.dirname(os.path.abspath(A.out)), 'audio'); os.makedirs(STEM, exist_ok=True)

def ff(args, inp=None):
    return subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], input=inp, capture_output=True, check=True).stdout
def load(path, ch=1, af=None, pre=()):
    x = np.frombuffer(ff([*pre, '-i', path, *(['-af', af] if af else []), '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-']), np.float32).astype(np.float64)
    return x.reshape(-1, ch) if ch > 1 else x
def save(path, x):
    x = x[:, None] if x.ndim == 1 else x
    ff(['-f', 'f32le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-', '-c:a', 'pcm_f32le', path], x.astype(np.float32).tobytes())
def lufs(path):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float([l for l in o.splitlines() if ' I:' in l][-1].split()[1])
def fftconv(x, h):
    n = len(x) + len(h) - 1; N = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(h, N), N)[:len(x)]
def ir(rt60, length, predelay, damp, seed):
    r = np.random.default_rng(seed); n = int(length * SR); t = np.arange(n) / SR; out = []
    for _ in range(2):
        e = r.standard_normal(n) * np.exp(-6.91 * t / rt60)
        k = np.exp(-2 * np.pi * damp / SR)
        e = fftconv(e, (1 - k) * k ** np.arange(int(SR * 0.01))); e[:int(predelay * SR)] = 0
        out.append(e / np.sqrt((e ** 2).sum()))
    return out
def env_follow(x, att, rel, win=0.01):
    w = int(win * SR); n = len(x) // w
    r = np.sqrt((x[:n * w].reshape(n, w) ** 2).mean(1) + 1e-12)
    a, b = np.exp(-win / att), np.exp(-win / rel); y = np.zeros(n); s = 0.0
    for i, v in enumerate(r):
        c = a if v > s else b; s = c * s + (1 - c) * v; y[i] = s
    return np.interp(np.arange(len(x)) / SR, (np.arange(n) + 0.5) * win, y)
def smoothstep(t, a, b): u = np.clip((t - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)

# ---------- story structure from the narration ----------
s = open(f'{A.reel}/words.js').read(); W = json.loads(s[s.index('['):s.rindex(']') + 1])
DUR = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', A.video], capture_output=True, text=True).stdout)
N = int(DUR * SR); t = np.arange(N) / SR; LAST = W[-1]['e']
paras = [p.split() for p in re.sub(r'\[[^\]]*\]\s*', '', open(f'{A.reel}/script.txt').read()).strip().split('\n\n')] if os.path.exists(f'{A.reel}/script.txt') else []
if not paras or sum(map(len, paras)) != len(W):   # fall back: sentences from the timings, ~3 per paragraph
    sents, cur = [], []
    for w in W:
        cur.append(w)
        if re.search(r'[.!?]["”]?$', w['w']): sents.append(cur); cur = []
    if cur: sents.append(cur)
    paras = [sum(sents[i:i + 3], []) for i in range(0, len(sents), 3)]
    paras = [[w['w'] for w in p] for p in paras]
    print(f'script.txt does not match words.js; using {len(paras)} groups of sentences')
idx, i = [], 0
for p in paras: idx.append(i); i += len(p)
starts = [W[k]['s'] for k in idx]; n = len(paras)
if A.turn is not None and not 1 <= A.turn <= n: ap.error(f'--turn must be between 1 and {n}')
T = (A.turn - 1) if A.turn else min(max(2, round(0.66 * n)), max(n - 2, 1))
TURN = starts[T] if n > 2 else LAST + 10

# ---------- voice ----------
vchain = ('adeclick,highpass=f=75,equalizer=f=280:t=q:w=1.0:g=-2.5,bass=g=2.5:f=130:w=0.7,equalizer=f=3000:t=q:w=0.9:g=1,'
          'treble=g=0.5:f=11000:w=0.6,deesser=i=0.6,acompressor=threshold=0.12:ratio=1.8:attack=15:release=200:knee=4:makeup=1.2')
v = load(f'{A.reel}/voice.wav', 1, vchain); v = np.pad(v, (0, max(0, N - len(v))))[:N]
pink = np.cumsum(rng.standard_normal(N)); pink = pink - np.convolve(pink, np.ones(4800) / 4800, 'same'); v = v + pink / (np.std(pink) + 1e-12) * 10 ** (-66 / 20)
room = np.stack([fftconv(v, h) for h in ir(0.38, 0.5, 0.012, 3500, 1)], 1)
voice = np.stack([v, v], 1) + room * 10 ** (-19 / 20) * np.sqrt((v ** 2).sum() / max((room[:, 0] ** 2).sum(), 1e-12))
ve = env_follow(v, 0.15, 0.6); ve = np.r_[ve[int(0.12 * SR):], np.full(int(0.12 * SR), ve[-1])]  # slow, 120 ms look-ahead
duck = 10 ** (-(4 if A.bed == 'pulse' and not A.music else 6) * smoothstep(20 * np.log10(ve + 1e-9), -48, -30) * smoothstep(t, W[0]['s'] + 0.15, W[0]['s'] + 1.2) / 20)
calm = smoothstep(t, 0, max(0.5, 0.7 * W[0]['s'])) * (1 - smoothstep(t, DUR - 1.4, DUR - 0.05))
if A.turn_dip_db > 0 and n > 2:
    calm *= 1 - (1 - 10 ** (-A.turn_dip_db / 20)) * (smoothstep(t, TURN - 1.4, TURN - 0.4) - smoothstep(t, TURN - 0.1, TURN + 1.0))


def pulse_bed(segs, m2f):
    """Light forward motion instead of a drone, in a bright MAJOR loop (the story's minor pad chords read as somber
    under a tech demo): Imaj7 - vi7 - IVmaj7 - V6sus, two bars each. No sustained pad; high-passed at 160 Hz with a
    low-mid dip so it never sits in the voice's range. --pulse-style:
      pluck   (default) soft muted pluck, syncopated 16th pattern with rests, shaker, light kick
      keys    soft electric-piano chord stabs (lo-fi), shaker, light kick
    Layers follow the story: intro = melodic part only; shaker/kick from paragraph 2 (kick out in the suspense
    paragraph before the turn); the sign-off = melodic part only, fading. Melodic part sits ~8 dB under the rhythm."""
    beat = 60 / A.bpm; s16 = beat / 4; bar = 4 * beat
    out = np.zeros((N, 2)); kick = np.zeros(N)
    K = 62 + A.key                                            # D major by default (shift with --key)
    PROG = [[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 4]]   # Imaj7, vi7, IVmaj7, V6 (rel. to K)
    def chord_at(x): return [K + v for v in PROG[int(np.floor((x - x0 + 1e-6) / (2 * bar))) % 4]]
    def para_at(x): return max([j for j, st in enumerate(starts) if st - 0.35 <= x] or [0])
    last_p = lambda j: j >= n - 1 and n > 1
    F0 = W[0]['s']
    def shaker_on(x): j = para_at(x); return 0.55 if x < F0 else 0.0 if j < 1 else 0.6 if last_p(j) else 1.0   # steady lead-in before the voice; softer under the sign-off (no dead air)
    def kick_on(x): j = para_at(x); return float(j >= 1 and not last_p(j) and j != T - 1)
    def ramp(x, f): return sum(f(x - q * s16) for q in range(8)) / 8
    tl = np.arange(int(1.6 * SR)) / SR
    def pluck(f, vel):                                        # muted: almost a sine, very short, no piano harmonics
        y = (np.sin(2 * np.pi * f * tl) + 0.18 * np.sin(4 * np.pi * f * tl) * np.exp(-tl / 0.04)) * np.exp(-tl / 0.11)
        return (y * vel * np.minimum(1, tl / 0.006))[:int(0.6 * SR)]
    def epiano(fs, vel):                                      # soft Rhodes-like stab: sine body + quick tine, slow tremolo
        y = np.zeros(len(tl))
        for f in fs:
            y += (np.sin(2 * np.pi * f * tl) + 0.12 * np.sin(2 * np.pi * 2 * f * tl) * np.exp(-tl / 0.3)
                  + 0.05 * np.sin(2 * np.pi * 7 * f * tl) * np.exp(-tl / 0.025)) * np.exp(-tl / 0.55)
        y *= (1 + 0.12 * np.sin(2 * np.pi * 4.5 * tl)) * vel / len(fs) * np.minimum(1, tl / 0.008)
        return y
    kl = np.arange(int(0.25 * SR)) / SR
    kwave = np.sin(2 * np.pi * (48 * kl + 70 * 0.035 * (1 - np.exp(-kl / 0.035)))) * np.exp(-kl / 0.09) * np.minimum(1, kl / 0.006)   # soft attack: no click
    sl = int(0.06 * SR); st_ = np.arange(sl) / SR
    sh = bandpass_np(rng.standard_normal(sl), 5000, 11000) * np.exp(-st_ / 0.02) * np.minimum(1, st_ / 0.004)   # 4 ms attack: a shaker, not a click
    def add(i, y, pan=0.5):
        e = min(N, i + len(y)); out[i:e, 0] += y[:e - i] * (1 - pan) * 2; out[i:e, 1] += y[:e - i] * pan * 2
    PAT = [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0]   # syncopated 16ths with rests
    ORDER = [0, 2, 1, 3, 2, 0, 3, 1]
    style = A.pulse_style; MEL = 10 ** (-8 / 20)              # melodic part well under the rhythm
    x0 = W[0]['s'] - bar * np.ceil(W[0]['s'] / bar)          # grid shifted so a downbeat lands on the first word
    k = 0; hit = 0
    while (x := x0 + k * s16) < DUR:
        if x < 0: k += 1; continue
        i = int(x * SR); c = chord_at(x); step = k % 16
        mel = x >= F0 - 0.01                                  # the melody starts on the first word, never a rest before it
        if style == 'pluck' and mel and PAT[step]:
            f = m2f(c[ORDER[hit % 8]] + 12); add(i, pluck(f, MEL * rng.uniform(0.8, 1.0) * (1 if step == 0 else 0.75)), 0.5 + 0.15 * np.sin(hit * 0.9)); hit += 1
        if style == 'keys' and mel and step in (0, 6, 10):
            add(i, epiano([m2f(v) for v in c], MEL * 1.6 * (1 if step == 0 else 0.6)), 0.5)
        gs, gk = ramp(x, shaker_on), ramp(x, kick_on)
        if gs > 0.01:
            add(i, sh * (0.35 if k % 4 == 2 else 0.24) * gs * 0.5, 0.5)
        if k % 8 == 0 and gk > 0.01:
            e = min(N, i + len(kwave)); kick[i:e] += kwave[:e - i] * 0.9 * gk
        k += 1
    hp = lambda z: bandpass_np(z, 160, 14000)
    out = np.stack([hp(out[:, 0]), hp(out[:, 1])], 1)
    out[:, 0] -= 0.35 * bandpass_np(out[:, 0], 250, 500); out[:, 1] -= 0.35 * bandpass_np(out[:, 1], 250, 500)   # low-mid dip
    bir = ir(0.9, 1.2, 0.02, 4000, 3); wet = np.stack([fftconv(out[:, c], bir[c]) for c in range(2)], 1)
    out = out + 0.25 * wet * np.sqrt(np.mean(out ** 2) / max(np.mean(wet ** 2), 1e-20))
    out += (bandpass_np(kick, 40, 2000) * 0.8)[:, None]
    print(f'pulse bed: {style}, {A.bpm:g} bpm, major loop I-vi-IV-V, layers by paragraph')
    return out

def bandpass_np(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))

# ---------- bed ----------
bed = None
if A.music:
    m = load(A.music, 2, pre=('-stream_loop', '-1', '-t', f'{DUR:.3f}')); bed = np.zeros((N, 2)); bed[:len(m)] = m[:N]
elif A.bed in ('synth', 'pulse'):
    m2f = lambda m: 440 * 2 ** ((m + A.key - 69) / 12)
    OPEN, HOME, IV, VI = (46, [58, 63, 66, 70], 750, -1), (39, [58, 63, 66, 70], 850, 0), (44, [56, 59, 63, 68], 850, 0), (47, [58, 63, 66, 71], 900, 0)
    SUS, DARK, TENSE = (46, [58, 63, 65, 70], 950, 0), (44, [56, 59, 63, 70], 650, -1), (46, [56, 63, 65, 70], 1000, 0)
    TURNS = [(42, [58, 61, 66, 70], 1500, 1.5), (37, [56, 61, 65, 68], 1400, 1), (47, [58, 63, 66, 71], 1500, 1)]
    DOM, RESOLVE = (46, [58, 62, 65, 70], 1700, 1.5), (39, [58, 63, 67, 70], 1700, 1)
    if n <= 2: plan = [OPEN, RESOLVE][:n]
    else:
        k = max(T - 2, 0); s_n = (k + 1) // 2; p_n = k - s_n          # paragraphs between the opening and the turn
        mid = [[HOME, IV, VI][j % 3] for j in range(s_n)] + [[SUS, HOME, DARK][(j - p_n) % 3] for j in range(p_n)]
        pre = [OPEN] + mid + [TENSE] if T >= 2 else [TENSE][:T]            # setup → problem (darkest last) → suspense
        plan = pre + [TURNS[j % 3] for j in range(n - 1 - T)] + [RESOLVE]
    segs = [(0.0 if j == 0 else starts[j] - 0.35, c) for j, c in enumerate(plan)]
    if n >= 4 and n - 2 >= T:   # dominant on the last sentence before the sign-off
        pw = W[idx[n - 2]:idx[n - 1]]
        ends = [j for j, w in enumerate(pw[:-1]) if re.search(r'[.!?]["”]?$', w['w'])]
        if ends: segs.insert(n - 1, (pw[ends[-1] + 1]['s'] - 0.35, DOM))
    if A.bed == 'pulse': bed = pulse_bed(segs, m2f)
    else:
        XF = 1.4; bed = np.zeros((N, 2)); gain_db = np.zeros(N)
        for j, (t0, (bass, notes, bc, lvl)) in enumerate(segs):
            t1 = segs[j + 1][0] if j + 1 < len(segs) else DUR
            a, b = max(0, int((t0 - XF / 2) * SR)), min(N, int((t1 + XF / 2) * SR)); tt = t[a:b]
            w = smoothstep(tt, t0 - XF / 2, t0 + XF / 2) if j else np.ones(len(tt))
            if j + 1 < len(segs): w = w * (1 - smoothstep(tt, t1 - XF / 2, t1 + XF / 2))
            for ch, det in ((0, (-7, 3)), (1, (7, -3))):
                acc = np.zeros(len(tt))
                for mn in notes:
                    for d in det:
                        f = m2f(mn) * 2 ** (d / 1200)
                        for h in range(1, 9):
                            if h * f > 6000: break
                            acc += np.exp(-h * f / bc) / h ** 1.1 * np.sin(2 * np.pi * h * f * tt + rng.uniform(0, 2 * np.pi))
                fb = m2f(bass); acc += 1.6 * (np.sin(2 * np.pi * fb * tt) + 0.25 * np.sin(2 * np.pi * 2 * fb * tt + 1.0))
                bed[a:b, ch] += acc * w
            gain_db[a:b] += lvl * w
        bed *= ((0.8 + 0.2 * np.sin(2 * np.pi * 0.18 * t)) * 10 ** (gain_db / 20))[:, None]
        bir = ir(2.4, 3.0, 0.03, 2500, 2); wet = np.stack([fftconv(bed[:, c], bir[c]) for c in range(2)], 1)
        bed = 0.6 * bed + 0.8 * wet * np.sqrt(np.mean(bed ** 2) / max(np.mean(wet ** 2), 1e-20))
    print('chords:', ' '.join(f'{x[0]:.1f}s' for x in segs), f'| turn at paragraph {T + 1} ({TURN:.1f}s)')

# ---------- levels & master ----------
if bed is None and os.path.exists(f'{STEM}/bed.wav'): os.remove(f'{STEM}/bed.wav')
save(f'{STEM}/voice.wav', voice); Lv = lufs(f'{STEM}/voice.wav'); mix = voice
if bed is not None:
    if A.bed_dips:
        for x in map(float, A.bed_dips.split(',')):
            calm = calm * (1 - 0.5 * (smoothstep(t, x - 0.65, x - 0.15) - smoothstep(t, x + 0.2, x + 1.6)))   # -6 dB, 1.4 s return
    bed *= (duck * calm)[:, None]
    bdb = A.bed_db if A.bed_db is not None else (12.0 if A.music else 25.0 if A.bed == 'pulse' else 14.0)
    save(f'{STEM}/bed.wav', bed); bed *= 10 ** ((Lv - bdb - 3.5 - lufs(f'{STEM}/bed.wav')) / 20)  # ducked bed reads ~3.5 LU low
    save(f'{STEM}/bed.wav', bed); mix = voice + bed
    json.dump({'type': 'music' if A.music else A.bed, 'bpm': A.bpm if A.bed == 'pulse' and not A.music else None}, open(f'{STEM}/bed.json', 'w'))
if A.sfx:
    fx = load(A.sfx, 2); fx = np.pad(fx, ((0, max(0, N - len(fx))), (0, 0)))[:N]
    mix = mix + fx * 10 ** (A.sfx_db / 20) * 10 ** ((Lv + 14) / 20)   # sfx.py writes levels relative to a -14 LUFS voice
save(f'{STEM}/mix_pre.wav', mix)
bus = 'acompressor=threshold=0.3:ratio=1.3:attack=30:release=300:knee=4'
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{STEM}/mix_pre.wav', '-af', f'{bus},loudnorm=I=-14:TP=-1:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
J = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
ln = (f"loudnorm=I=-14:TP=-1:LRA=9:measured_I={J['input_i']}:measured_TP={J['input_tp']}:measured_LRA={J['input_lra']}:"
      f"measured_thresh={J['input_thresh']}:offset={J['target_offset']}:linear=true")
ff(['-i', A.video, '-i', f'{STEM}/mix_pre.wav', '-filter_complex', f'[1:a]{bus},{ln},aresample={SR},alimiter=limit=0.84:level=false[a]',
    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR), '-t', f'{DUR:.3f}', '-movflags', '+faststart', A.out])
print(f"audio: voice {Lv:.1f} LUFS, bed {'music ' if A.music else ''}{'none' if bed is None else f'{bdb:g} LU under in pauses'}; wrote {A.out}")
