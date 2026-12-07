"""Optional real recordings for the sound arsenal. Nothing is shipped with BlogBuster: you download sounds yourself
(see SOURCES.md), and this keeps them in a local folder outside any repo, with where each one came from.
Folder: $BLOGBUSTER_SFX_DIR or ~/.blogbuster/sfx/<sound-name>/<file>.wav (+ <file>.json provenance)
usage:
  python3 tools/sound/samples.py status                         which sounds have recordings, licence gaps
  python3 tools/sound/samples.py add <file> <sound-name> --source Sonniss --url <page> --license "Sonniss GDC"
  python3 tools/sound/samples.py audition [out-dir]             listen to every installed recording
design.py uses a sound's recordings automatically when that folder has any; otherwise the synthesized version."""
import argparse, json, os, shutil, subprocess, sys, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
SR = 48000
ROOT = os.path.expanduser(os.environ.get('BLOGBUSTER_SFX_DIR', '~/.blogbuster/sfx'))
AUDIO = ('.wav', '.mp3', '.ogg', '.flac', '.aif', '.aiff', '.m4a')
OK_LICENSES = ('cc0', 'pixabay', 'mixkit', 'sonniss', 'kenney', 'youtube audio library', 'royalty-free')

def files(name):
    d = os.path.join(ROOT, name)
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(AUDIO)) if os.path.isdir(d) else []
def load(path):
    """mono 48 kHz, leading/trailing silence trimmed, 4 ms edge fades"""
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).astype(float)
    if not len(x): return x
    e = np.abs(x) > np.abs(x).max() * 0.02; idx = np.where(e)[0]
    x = x[max(0, idx[0] - int(0.005 * SR)): idx[-1] + int(0.03 * SR)]; f = min(int(0.004 * SR), len(x) // 2)
    x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); return x
class Pool:
    """round-robin over a sound's recordings, never the same file twice in a row, small pitch/level variation"""
    def __init__(self, rng): self.rng, self.cache, self.last = rng, {}, {}
    def get(self, name, max_dur=None, semis=0.8):
        fs = files(name)
        if not fs: return None
        choices = [f for f in fs if f != self.last.get(name)] or fs; f = choices[int(self.rng.integers(len(choices)))]; self.last[name] = f
        if f not in self.cache: self.cache[f] = load(f)
        x = self.cache[f]; st = self.rng.uniform(-semis, semis); r = 2 ** (st / 12)      # pitch variation (transitions use +-2.5)
        y = np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x) if len(x) > 2 else x
        if max_dur and len(y) > int(max_dur * SR):
            y = y[: int(max_dur * SR)].copy(); f = min(int(0.03 * SR), len(y) // 3); y[-f:] *= np.linspace(1, 0, f) ** 2   # long takes: cut with a fade
        return y * self.rng.uniform(0.85, 1.0)

def status():
    from synth import SOUNDS
    print(f'sample folder: {ROOT}')
    for name in SOUNDS:
        fs = files(name); gaps = []
        for f in fs:
            j = os.path.splitext(f)[0] + '.json'; lic = json.load(open(j)).get('license', '') if os.path.exists(j) else ''
            if not any(k in lic.lower() for k in OK_LICENSES): gaps.append(os.path.basename(f))
        print(f'  {name:16s} {len(fs):2d} recording(s)' + ('' if fs else '  (synthesized)') + (f'   CHECK LICENCE: {", ".join(gaps)}' if gaps else ''))
def add(path, name, source, url, lic):
    from synth import SOUNDS
    if name not in SOUNDS: sys.exit(f'unknown sound {name}; one of: {", ".join(SOUNDS)}')
    d = os.path.join(ROOT, name); os.makedirs(d, exist_ok=True); dst = os.path.join(d, os.path.basename(path))
    shutil.copy2(path, dst); json.dump({'source': source, 'url': url, 'license': lic, 'original': os.path.abspath(path)}, open(os.path.splitext(dst)[0] + '.json', 'w'), indent=1)
    print(f'added {dst}')
def audition(out):
    os.makedirs(out, exist_ok=True); rows = []
    for name in sorted(os.listdir(ROOT)) if os.path.isdir(ROOT) else []:
        for f in files(name):
            x = load(f); x = x / (np.abs(x).max() + 1e-12) * 10 ** (-14 / 20); o = os.path.join(out, f'{name}__{os.path.splitext(os.path.basename(f))[0]}.m4a')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '160k', o], input=x.tobytes(), check=True)
            j = os.path.splitext(f)[0] + '.json'; meta = json.load(open(j)) if os.path.exists(j) else {}
            rows.append(f'<tr><td><b>{name}</b><br><span>{os.path.basename(f)}<br>{meta.get("source", "?")} · {meta.get("license", "licence unknown")}</span></td><td><audio controls preload="none" src="{os.path.basename(o)}"></audio></td></tr>')
    open(os.path.join(out, 'index.html'), 'w').write('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Installed recordings</title><style>body{font-family:-apple-system,Arial;background:#111;color:#eee;padding:14px}td{padding:8px;border-bottom:1px solid #333}span{color:#888;font-size:12px}audio{width:100%}</style><h2>Installed recordings</h2><table>' + ''.join(rows) + '</table>')
    print(f'{len(rows)} recordings -> {out}/index.html')
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('status'); a = sp.add_parser('add'); a.add_argument('file'); a.add_argument('sound'); a.add_argument('--source', required=True); a.add_argument('--url', default=''); a.add_argument('--license', required=True)
    b = sp.add_parser('audition'); b.add_argument('out', nargs='?', default='reel/out/sample-audition')
    A = ap.parse_args()
    if A.cmd == 'status': status()
    elif A.cmd == 'add': add(A.file, A.sound, A.source, A.url, A.license)
    else: audition(A.out)
