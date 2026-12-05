"""Lag (ms) of the narration inside an audio/video file relative to a reference voice file, from 5 ms loudness
envelopes (robust to resampling, codecs and music underneath). Positive = narration in <file> is later.
usage: python3 tools/av_lag.py <file> <voice.wav>"""
import subprocess, sys
import numpy as np
SR, W = 16000, 80
dec = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(np.float64)
env = lambda x: np.sqrt((x[:len(x) // W * W].reshape(-1, W) ** 2).mean(1))
a, b = env(dec(sys.argv[1])), env(dec(sys.argv[2]))
def r(l):
    x, y = a[max(l, 0):], b[max(-l, 0):]
    n = min(len(x), len(y))
    return np.corrcoef(x[:n], y[:n])[0, 1]
best = max(range(-60, 61), key=r)
print(f'{best * W / SR * 1000:.0f} ms (r={r(best):.3f})')
