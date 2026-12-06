"""ElevenLabs TTS with character timestamps -> voice_raw.mp3 + words_raw.json.
usage: python3 engine/tts.py reel [voice_id]
Reads script.txt. Key: ELEVENLABS_API_KEY in the project .env (git-ignored). Default voice: Adam.
Env: TTS_MODEL (default eleven_v4; eleven_v4 / eleven_v3 understand inline delivery tags such as
[excited] [curious] [thoughtful] placed before a line), TTS_SPEED (default 1.0; 0.7-1.2), TTS_STABILITY, TTS_STYLE.
Tags are directions, not words: they are removed from words_raw.json, so page alignment is unaffected.
Older models would read tags aloud, so with them the tags are stripped from the text before synthesis."""
import base64, json, os, re, sys, urllib.error, urllib.request
from pathlib import Path

D = Path(sys.argv[1])
VOICE = (sys.argv[2] if len(sys.argv) > 2 else '') or os.environ.get('WORDREEL_VOICE') or 'pNInz6obpgDQGcFmaJgB'
env = Path(__file__).resolve().parent.parent / '.env'
if env.exists():
    for line in env.read_text().splitlines():
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1); os.environ.setdefault(k.strip(), v.strip().strip(chr(34) + chr(39)))
key = os.environ.get('ELEVENLABS_API_KEY')
if not key: sys.exit('ELEVENLABS_API_KEY missing (the project .env)')

MODEL = os.environ.get('TTS_MODEL', 'eleven_v4'); TAGS = MODEL.startswith(('eleven_v3', 'eleven_v4'))
TAG = re.compile(r'\[[^\]]*\]\s*')
text = (D / 'script.txt').read_text().strip()
if not TAGS: text = TAG.sub('', text)               # v2 would speak the tags
vs = {'stability': float(os.environ.get('TTS_STABILITY', 0.5 if TAGS else 0.4)), 'similarity_boost': 0.8,
      'use_speaker_boost': True, 'speed': float(os.environ.get('TTS_SPEED', 1.0))}
if not TAGS: vs['style'] = float(os.environ.get('TTS_STYLE', 0.3))
body = json.dumps({'text': text, 'model_id': MODEL, 'voice_settings': vs}).encode()
req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128',
                             data=body, headers={'xi-api-key': key, 'Content-Type': 'application/json'})
try:
    d = json.load(urllib.request.urlopen(req, timeout=120))
except urllib.error.HTTPError as e:
    sys.exit(f'ElevenLabs HTTP {e.code}; check API permissions, selected voice and credits (response body suppressed)')
(D / 'voice_raw.mp3').write_bytes(base64.b64decode(d['audio_base64']))
al, words, cur = d['alignment'], [], ''
for c, a, b in zip(al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']):
    if c.isspace():
        if cur: words.append({'w': cur, 's': s, 'e': pe}); cur = ''
        continue
    if not cur: s = a
    cur += c; pe = b
if cur: words.append({'w': cur, 's': s, 'e': pe})
out, depth = [], 0                                    # drop [tag] tokens if the alignment includes them
for w in words:
    if w['w'].startswith('[') or depth: depth = 0 if w['w'].endswith(']') else 1; continue
    out.append(w)
words = out
(D / 'words_raw.json').write_text(json.dumps(words))
print(f'{MODEL}: {len(words)} words, {words[-1]["e"]:.1f}s raw, {len(text)} characters billed')
