"""Render every sound in the arsenal (3 variations each) into a folder with an HTML page to audition them.
usage: python3 tools/sound/audition.py [out-dir]   (default reel/out/sound-palette)"""
import os, subprocess, sys, html, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from synth import SOUNDS, SR
OUT = sys.argv[1] if len(sys.argv) > 1 else 'reel/out/sound-palette'; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(3); rows = []
LEVEL = {'bg': -18, 'support': -14, 'accent': -10}          # audition level: louder than in a mix, so details are audible
for name, (gen, role, use) in SOUNDS.items():
    gap = np.zeros(int(0.45 * SR)); parts = []
    for _ in range(3):
        x = gen(rng); parts += [x / (np.abs(x).max() + 1e-12) * 10 ** (LEVEL[role] / 20), gap]
    y = np.concatenate([np.zeros(int(0.1 * SR))] + parts); f = os.path.join(OUT, name + '.m4a')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '160k', f], input=y.tobytes(), check=True)
    rows.append(f'<tr><td><b>{name}</b><br><span>{role}</span></td><td>{html.escape(use)}<br><audio controls preload="none" src="{name}.m4a"></audio></td></tr>')
open(os.path.join(OUT, 'index.html'), 'w').write('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BlogBuster sound arsenal</title>'
    '<style>body{font-family:-apple-system,Arial;background:#111;color:#eee;padding:14px}td{padding:10px 6px;border-bottom:1px solid #333;vertical-align:top}span{color:#888;font-size:12px}audio{width:100%;margin-top:6px}</style>'
    '<h2>BlogBuster sound arsenal</h2><p style="color:#aaa">Each plays 3 variations (every render differs). Played louder than in a mix. Roles: bg (felt), support (heard), accent (rare).</p><table>' + ''.join(rows) + '</table>')
print(f'{len(rows)} sounds -> {OUT}/index.html')
