"""Estimate how long the whole article would take to narrate, and offer length options for the video.
usage (from the project folder): python3 tools/estimate_length.py [--wpm 180] [--json] [--minutes 5]
Reads reel/page.js (the verbatim article). Narratable blocks: title, sub, h, p, li, quote (not byline, images, code).

Prints the estimated full-read duration and a menu built from the allowed lengths 1, 2, 3, 5, 10, 20, 60 min:
  short (~1 min trailer), medium, long, full (the whole article), custom (any allowed length up to full).
For each option: the word budget for script.txt, ElevenLabs characters (~credits on v4), render time, disk, and the
recommended aspect ratio (9:16 up to 3 min; 16:9 from 5 min; 1:1 for feed posts on LinkedIn/X).
--minutes N prints only that option (the budget to write the script against)."""
import argparse, json, re, subprocess, sys
from pathlib import Path

ALLOWED = [1, 2, 3, 5, 10, 20, 60]
NARRATED = {'title', 'sub', 'h', 'p', 'li', 'quote'}
ap = argparse.ArgumentParser()
ap.add_argument('--reel', default='reel')
ap.add_argument('--wpm', type=float, default=180, help='effective rate incl. breaths after tighten_soft; measured 180 (Rory, eleven_v4, speed 1.0, Dec 2026)')
ap.add_argument('--minutes', type=float)
ap.add_argument('--json', action='store_true')
a = ap.parse_args()
R = Path(a.reel)

js = "global.window={};require(process.argv[1]);console.log(JSON.stringify({page:window.PAGE,meta:window.META||{}}))"
try:
    d = json.loads(subprocess.run(['node', '-e', js, str((R / 'page.js').resolve())], capture_output=True, text=True, check=True).stdout)
except Exception as e:
    sys.exit(f'could not read {R}/page.js with node: {e}')
text = [b[1] for b in d['page'] if b and b[0] in NARRATED and isinstance(b[1], str)]
words = sum(len(t.split()) for t in text)
chars = sum(len(t) + 1 for t in text)
paras = len(text)
cpw = chars / max(words, 1)
outro = d['meta'].get('outro') or 'Check out the full article. The link is in the comment.'
ow = len(outro.split())
sent = sum(len(re.findall(r'[.!?](\s|$)', t)) for t in text)

# timing model: lead 0.6 s + spoken words at the effective rate (breaths and paragraph pauses included) + tail 1.6 s
def total_s(nw, npara=0, nsent=0):
    return 0.6 + (nw + ow) / a.wpm * 60 + 1.6
full_s = total_s(words, paras, sent)
full_min = full_s / 60
wpp, wps = words / max(paras, 1), words / max(sent, 1)      # this article's words per paragraph / sentence

def option(minutes, label):
    if label == 'full':
        budget, secs = words, full_s
    else:   # largest word count whose estimated duration fits the target
        per_word = 60 / a.wpm
        budget = int((minutes * 60 - total_s(0, 0, 0)) / per_word)
        budget = max(20, min(budget, words))
        secs = total_s(budget, budget / wpp, budget / wps)
    ch = int((budget + ow) * cpw * 1.04)       # +4 % for delivery tags
    return {'label': label, 'minutes': round(secs / 60, 1), 'target': round(minutes, 1), 'words': budget, 'chars': ch,
            'share_of_article': round(budget / max(words, 1), 2),
            'aspect': '9:16' if secs <= 185 else '16:9',
            'render_min': round(secs * 1.8 / 60, 1), 'disk_mb': int(secs / 60 * 45 * 1.1),
            'tts_requests': max(1, -(-ch // 2500))}

opts = []
cands = [m for m in ALLOWED if m < full_min * 0.85]
if cands:
    opts.append(option(cands[0], 'short'))
    mid = [m for m in cands if cands[0] < m <= max(3, full_min * 0.35)]
    if mid: opts.append(option(mid[-1], 'medium'))
    lng = [m for m in cands if (mid[-1] if mid else cands[0]) < m <= full_min * 0.7]
    if lng: opts.append(option(lng[-1], 'long'))
opts.append(option(full_min, 'full'))
custom = [m for m in ALLOWED if m <= full_min * 1.05]

if a.minutes:
    o = option(min(a.minutes, full_min), 'full' if a.minutes >= full_min * 0.95 else 'custom')
    print(json.dumps(o) if a.json else
          f"{o['target']:g} min → write ~{o['words']} words of article text (+ the {ow}-word outro), "
          f"~{o['chars']} characters (~credits on v4), {o['tts_requests']} TTS request(s), aspect {o['aspect']}, "
          f"render ~{o['render_min']:g} min")
    sys.exit()

if a.json:
    print(json.dumps({'article_words': words, 'blocks': paras, 'full_minutes': round(full_min, 1), 'wpm': a.wpm,
                      'options': opts, 'custom_allowed': custom}, indent=1)); sys.exit()

print(f'Article: {words} narratable words in {paras} blocks → full read ≈ {full_min:.1f} min at {a.wpm:g} wpm\n')
print(f"{'option':8} {'length':>7} {'words':>6} {'of art.':>7} {'chars~credits':>13} {'aspect':>6} {'render':>7} {'disk':>7}")
for o in opts:
    print(f"{o['label']:8} {o['minutes']:>5.1f} m {o['words']:>6} {int(o['share_of_article']*100):>6}% {o['chars']:>13} "
          f"{o['aspect']:>6} {o['render_min']:>5.1f} m {o['disk_mb']:>5} MB")
print(f"custom   any of {', '.join(str(m) for m in custom) or '1'} min (capped at full)")
print('\nAspect: 9:16 for Shorts/Reels/TikTok (≤ 3 min), 16:9 for YouTube long-form (≥ 5 min), 1:1 for LinkedIn/X feeds.')
