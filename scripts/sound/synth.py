"""Sound families for BlogBuster, synthesized (no samples, no licences). Every call takes an rng, so the same family
never renders the same waveform twice: pitch, length, filter and texture vary within a narrow, on-brand range.
All sounds are band-limited to roughly 150 Hz - 9 kHz so they survive phone speakers and stay out of the voice's way."""
import numpy as np
SR = 48000

def env(n, att, dec, hold=0.0):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(att, 1e-4)) * np.exp(-np.maximum(t - att - hold, 0) / max(dec, 1e-4))
def band(x, lo, hi, order=4):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** order) / np.sqrt(1 + (f / hi) ** order); return np.fft.irfft(X, len(x))
def sweep_noise(rng, n, f0, f1, q=1.6, step=0.02):
    """noise through a band that glides from f0 to f1 (log) — the core of every whoosh/swipe"""
    x = rng.standard_normal(n + int(step * SR)); y = np.zeros(n); k = int(step * SR)
    for j in range(0, n, k):
        fc = f0 * (f1 / f0) ** (j / max(n - 1, 1)); seg = band(x[j:j + 2 * k], fc / q, fc * q)[:k]
        win = np.hanning(2 * k)[:k] if j else np.ones(k); y[j:j + k] = seg[:len(y[j:j + k])]
    return y
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
KEY = [63, 65, 67, 70, 72, 75, 77, 79, 82, 84, 87]       # E-flat major pentatonic, the pad's key

def bell(f, dur=0.5, bright=0.3, rng=None):
    n = int(dur * SR); t = np.arange(n) / SR; ph = rng.uniform(0, 6) if rng is not None else 0
    x = np.sin(2 * np.pi * f * t + ph) * np.exp(-t / (dur * 0.42)) + bright * np.sin(2 * np.pi * 4.0 * f * t) * np.exp(-t / (dur * 0.07)) \
        + 0.1 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / (dur * 0.14))
    return x * np.minimum(1, t / 0.003)

# ---------- transitions: four whoosh families, never the same one twice in a row ----------
def whoosh_air(rng, dur):
    """soft air: band glides up, asymmetric swell (rises faster than it falls)"""
    n = int(dur * SR); u = np.arange(n) / n; p = rng.uniform(0.4, 0.6)
    x = sweep_noise(rng, n, rng.uniform(350, 600), rng.uniform(1800, 3200), 1.8)
    return x * np.where(u < p, (u / p) ** 1.5, ((1 - u) / (1 - p)) ** 2.0)
def whoosh_paper(rng, dur):
    """a page sliding: grainy, mid-high, slight flutter"""
    n = int(dur * SR); t = np.arange(n) / SR; x = band(rng.standard_normal(n), 1400, 7000)
    flutter = 1 + 0.35 * np.sin(2 * np.pi * rng.uniform(14, 24) * t + rng.uniform(0, 6))
    grains = (rng.random(n) < 0.002) * rng.uniform(0.5, 1.5, n); grains = np.convolve(grains, np.exp(-np.arange(200) / 30), 'same')
    return (x * flutter + 0.6 * band(grains * rng.standard_normal(n), 2000, 8000)) * np.sin(np.pi * np.clip(t / (n / SR), 0, 1)) ** 1.4
def whoosh_swipe(rng, dur):
    """UI swipe: short, clean, a little tonal"""
    n = int(min(dur, 0.45) * SR); t = np.arange(n) / SR; f = rng.uniform(500, 700) * (1 + 1.2 * t / (n / SR))
    tone_ = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    return (sweep_noise(rng, n, 900, rng.uniform(3500, 5000), 1.4) + tone_) * env(n, n / SR * 0.55, n / SR * 0.18)
def whoosh_breath(rng, dur):
    """very soft low breath, for small moves"""
    n = int(dur * SR); t = np.arange(n) / SR
    return sweep_noise(rng, n, rng.uniform(220, 320), rng.uniform(800, 1200), 2.2) * np.sin(np.pi * np.clip(t / (n / SR), 0, 1)) ** 2
WHOOSH = {'air': whoosh_air, 'paper': whoosh_paper, 'swipe': whoosh_swipe, 'breath': whoosh_breath}

# ---------- micro sounds for on-screen elements ----------
def click_soft(rng, pitch=1.0):
    n = int(0.045 * SR); t = np.arange(n) / SR
    return band(rng.standard_normal(n), 1800 * pitch, 6500) * env(n, 0.0004, 0.004) * 0.8 + np.sin(2 * np.pi * 1300 * pitch * t) * env(n, 0.0008, 0.012) * 0.6
def click_wood(rng, pitch=1.0):
    n = int(0.07 * SR); t = np.arange(n) / SR; f = rng.uniform(650, 820) * pitch
    return np.sin(2 * np.pi * f * t) * env(n, 0.0006, 0.018) + 0.4 * np.sin(2 * np.pi * 2.3 * f * t) * env(n, 0.0004, 0.006) + 0.25 * band(rng.standard_normal(n), 1500, 5000) * env(n, 0.0003, 0.003)
def pop_soft(rng):
    n = int(0.2 * SR); t = np.arange(n) / SR; f0 = rng.uniform(340, 420); f = f0 + f0 * 1.1 * (1 - np.exp(-t / rng.uniform(0.02, 0.04)))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.005, 0.055) + 0.12 * band(rng.standard_normal(n), 2500, 7000) * env(n, 0.001, 0.01)
def blip(rng, note):
    return bell(mtof(note), rng.uniform(0.3, 0.42), 0.25, rng)
def fill_rise(rng, dur, note0=63):
    """a bar filling: soft tone gliding up a fifth, with a little air"""
    n = int(dur * SR); t = np.arange(n) / SR; u = t / (n / SR); f = mtof(note0) * 2 ** (7 / 12 * u ** 0.7)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(2 * np.pi * np.cumsum(2 * f) / SR) + 0.25 * band(rng.standard_normal(n), 1500, 5000)
    return x * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8 * np.minimum(1, (1 - u) * 6)
def ticker(rng, start, dur, n_ticks=14, pitch0=1.0):
    """a counter rolling up: ticks follow the outCubic easing (fast, then settling) -> list of (time, signal)"""
    out = []; vals = 1 - (1 - np.linspace(0, 1, 200)) ** 3; last = -1
    for k, u in enumerate(np.linspace(0, 1, 200)):
        step = int(vals[k] * n_ticks)
        if step != last and step < n_ticks: out.append((start + u * dur, click_soft(rng, pitch0 * (1 + 0.012 * step)) * (0.85 - 0.3 * step / n_ticks))); last = step
    out.append((start + dur, click_wood(rng, 1.15)))       # the settle
    return out
def thud_muted(rng):
    n = int(0.5 * SR); t = np.arange(n) / SR; f = 95 + 60 * np.exp(-t / 0.03)      # >= 90 Hz so phones still hear it
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.11) + 0.5 * np.sin(2 * np.pi * np.cumsum(2 * f) / SR) * env(n, 0.002, 0.06) + 0.15 * band(rng.standard_normal(n), 600, 3000) * env(n, 0.001, 0.015)
def chime(rng, notes, spread=0.1, dur=1.6):
    n = int((dur + spread * len(notes)) * SR); x = np.zeros(n)
    for j, m in enumerate(notes):
        b = bell(mtof(m), dur, 0.22, rng); i = int(j * spread * SR); x[i:i + len(b)] += b * (0.9 ** j)
    return x
def room_tone(rng, n, level_db=-66):
    p = np.cumsum(rng.standard_normal(n)); p -= np.convolve(p, np.ones(4800) / 4800, 'same'); return p / (np.std(p) + 1e-12) * 10 ** (level_db / 20)

# ---------- the wider arsenal (opt-in per event type through palette.json) ----------
def riser_soft(rng, dur=0.9):
    """section change: air plus a quiet tone gliding up a fourth, ends on the beat (no drop, no impact)"""
    n = int(dur * SR); u = np.arange(n) / n; f = mtof(KEY[3]) * 2 ** (5 / 12 * u ** 1.5)
    x = sweep_noise(rng, n, 400, 2600, 1.8) * 0.8 + 0.35 * np.sin(2 * np.pi * np.cumsum(f) / SR)
    return x * u ** 1.8 * np.minimum(1, (1 - u) * 25)
def shimmer(rng):
    """a reveal: three high pentatonic glints, quick and light"""
    x = np.zeros(int(0.9 * SR)); base = int(rng.integers(6, 8))
    for j in range(3):
        b = bell(mtof(KEY[min(base + j, 10)] + 12), 0.5, 0.35, rng); i = int(j * rng.uniform(0.05, 0.08) * SR); x[i:i + len(b)] += b * (0.8 ** j)
    return x
def marker_swipe(rng, dur=0.22):
    """a highlighter stroke: short bright sweep, for an emphasised line"""
    n = int(dur * SR); u = np.arange(n) / n
    return sweep_noise(rng, n, 2200, rng.uniform(5000, 6500), 1.5) * np.sin(np.pi * u) ** 0.8
def page_turn(rng):
    """a paper flick: grainy rise and a soft slap"""
    n = int(0.38 * SR); u = np.arange(n) / n; x = band(rng.standard_normal(n), 900, 6500) * u ** 1.2 * np.minimum(1, (1 - u) * 8)
    slap = band(rng.standard_normal(n), 400, 3000) * env(n, 0.001, 0.02); k = int(0.3 * SR)
    x[k:] += slap[: n - k]; return x
def key_thock(rng):
    """a creamy keyboard key (typing): low, rounded, never clacky"""
    n = int(0.06 * SR); t = np.arange(n) / SR
    return band(rng.standard_normal(n), 250, 2600) * env(n, 0.0004, 0.006) + 0.9 * np.sin(2 * np.pi * rng.uniform(90, 125) * t) * env(n, 0.001, 0.014)
def snap(rng):
    """an element locking into place"""
    n = int(0.08 * SR); t = np.arange(n) / SR
    return band(rng.standard_normal(n), 1200, 6000) * env(n, 0.0003, 0.003) + 0.6 * np.sin(2 * np.pi * rng.uniform(170, 210) * t) * env(n, 0.001, 0.02)
def bubble(rng):
    n = int(0.16 * SR); t = np.arange(n) / SR; f = rng.uniform(280, 340) * (1 + 2.0 * (1 - np.exp(-t / 0.025)))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.04)
def ding(rng):
    """notification: two soft bell notes"""
    return chime(rng, [KEY[7], KEY[9]], 0.11, 0.9)
def success(rng):
    """completion: a rising major arpeggio, small"""
    return chime(rng, [70, 74, 77], 0.07, 1.0)
def soft_negative(rng):
    """a problem / cost: a muted falling half step, low-passed (never a buzzer)"""
    a = bell(mtof(62), 0.7, 0.05, rng); b = bell(mtof(61), 0.9, 0.05, rng); x = np.zeros(len(a) + int(0.16 * SR) + len(b))
    x[:len(a)] += a; x[int(0.16 * SR):int(0.16 * SR) + len(b)] += b; return band(x, 150, 1800)
def zoom_tone(rng, dur=0.5, up=True):
    """a punch-in / pull-out: tonal swell gliding a fifth up (in) or down (out)"""
    n = int(dur * SR); u = np.arange(n) / n; f = mtof(KEY[2]) * 2 ** ((7 if up else -7) / 12 * u)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * band(rng.standard_normal(n), 800, 3000)) * np.sin(np.pi * u) ** 1.5
def glass_tap(rng):
    n = int(0.25 * SR); t = np.arange(n) / SR; f = rng.uniform(2300, 2800)
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2.71 * f * t)) * env(n, 0.0005, 0.05)

# name -> (generator(rng), default role, when to use). design.py places these for any cue type listed in palette.json.
SOUNDS = {
    'whoosh.air': (lambda r: whoosh_air(r, 0.6), 'bg', 'camera flight, the default transition'),
    'whoosh.paper': (lambda r: whoosh_paper(r, 0.6), 'bg', 'camera flight, page-like texture'),
    'whoosh.breath': (lambda r: whoosh_breath(r, 0.6), 'bg', 'small camera move'),
    'whoosh.swipe': (lambda r: whoosh_swipe(r, 0.4), 'bg', 'quick UI-like transition'),
    'pop.soft': (pop_soft, 'support', 'a card or label arrives'),
    'bubble': (bubble, 'support', 'a small element appears (lighter than pop)'),
    'snap': (snap, 'support', 'an element locks into place / alignment completes'),
    'click.soft': (click_soft, 'bg', 'checkmark, toggle, tiny UI change'),
    'click.wood': (click_wood, 'bg', 'checkmark grid, settle of a counter'),
    'key.thock': (key_thock, 'bg', 'typing / text appearing letter by letter'),
    'blip': (lambda r: blip(r, KEY[4]), 'support', 'diagram node or step lights up (pitch climbs per step)'),
    'fill.rise': (lambda r: fill_rise(r, 0.9), 'bg', 'a bar fills, an arrow draws'),
    'marker.swipe': (marker_swipe, 'bg', 'a key line gets highlighted / underlined'),
    'page.turn': (page_turn, 'bg', 'jump to a new section of the article'),
    'riser.soft': (riser_soft, 'bg', 'section change that the narration announces'),
    'shimmer': (shimmer, 'support', 'a reveal, a result, an insight'),
    'ding': (ding, 'support', 'a notification-like moment, a message arrives'),
    'success': (success, 'support', 'something completes or works'),
    'soft.negative': (soft_negative, 'support', 'a problem, a cost, something fails (muted, never a buzzer)'),
    'zoom.in': (lambda r: zoom_tone(r, 0.5, True), 'bg', 'punch-in on a key line'),
    'zoom.out': (lambda r: zoom_tone(r, 0.6, False), 'bg', 'pull out to the overview'),
    'glass.tap': (glass_tap, 'bg', 'a precise point, a pin, a number lands'),
    'thud.muted': (thud_muted, 'accent', 'an open question / mystery lands (pair with a chime)'),
    'chime.question': (lambda r: chime(r, [70, 75], 0.14, 1.2), 'support', 'the question rings out'),
    'chime.resolve': (lambda r: chime(r, [75, 79, 82]), 'support', 'end card, story resolves'),
}

# ---------- from the viral-editor kit (Dec 2026 research): practical sounds that fit an explainer ----------
def camera_shutter(rng):
    """photo / screenshot / image reveal: two quick mechanical clicks"""
    n = int(0.16 * SR); x = np.zeros(n)
    for d, g in ((0.0, 1.0), (rng.uniform(0.06, 0.085), 0.7)):
        i = int(d * SR); m = int(0.03 * SR); t = np.arange(m) / SR
        x[i:i + m] += g * (band(rng.standard_normal(m), 1500, 8000) * env(m, 0.0003, 0.004) + 0.5 * np.sin(2 * np.pi * rng.uniform(900, 1200) * t) * env(m, 0.0005, 0.008))
    return x
def mouse_click(rng):
    """a UI action: a short plastic click (two halves, down + up)"""
    n = int(0.09 * SR); x = np.zeros(n); up = int(rng.uniform(0.045, 0.07) * SR)
    for i, g in ((0, 1.0), (up, 0.55)):
        m = int(0.012 * SR); x[i:i + m] += g * band(rng.standard_normal(m), 2500, 9000) * env(m, 0.0002, 0.0025)
    return x
def typing_burst(rng, dur=0.7):
    """a few keystrokes: text being written (soft, irregular, rounded)"""
    n = int(dur * SR); x = np.zeros(n); t0 = 0.0
    while t0 < dur - 0.07:
        k = key_thock(rng) * rng.uniform(0.5, 1.0); i = int(t0 * SR); x[i:i + len(k)] += k[: n - i]; t0 += rng.uniform(0.07, 0.16)
    return x
def cha_ching(rng):
    """money / revenue / a number that matters: a quiet register bell with a coin shimmer (not the loud meme)"""
    b = chime(rng, [79, 84], 0.08, 0.8); n = len(b); t = np.arange(n) / SR
    coins = band(rng.standard_normal(n), 4000, 9000) * env(n, 0.002, 0.12) * 0.35
    return b + coins
def clock_tick(rng, n_ticks=4, gap=0.5):
    """time passing / a long wait: a few soft ticks"""
    x = np.zeros(int((n_ticks * gap + 0.1) * SR))
    for j in range(n_ticks):
        c = click_wood(rng, 1.4 if j % 2 else 1.25) * 0.8; i = int(j * gap * SR); x[i:i + len(c)] += c
    return x
def whoosh_land(rng, dur=0.6):
    """layered transition (editors' recipe: build + fast whoosh + a small landing transient at the visual hit)"""
    w = whoosh_air(rng, dur); land = snap(rng) * 0.6; x = np.zeros(len(w) + len(land)); x[:len(w)] += w
    i = int(len(w) * 0.82); x[i:i + len(land)] += land; return x
SOUNDS.update({
    'camera.shutter': (camera_shutter, 'support', 'an image, screenshot or dashboard is revealed'),
    'mouse.click': (mouse_click, 'bg', 'a UI action on screen: a button, a selection, a step done'),
    'typing.burst': (lambda r: typing_burst(r, 0.7), 'bg', 'text gets written, a prompt is typed'),
    'cha.ching': (cha_ching, 'support', 'money, revenue, a number that matters (quiet, not the meme)'),
    'clock.tick': (clock_tick, 'bg', 'time passing, "a whole day", a wait'),
    'whoosh.land': (whoosh_land, 'bg', 'transition onto a title card or a new section (whoosh with a landing)'),
})
