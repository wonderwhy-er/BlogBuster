"""ElevenLabs TTS with character timestamps -> voice_raw.mp3 + words_raw.json.
usage: python3 engine/tts.py reel [voice_id]
Reads script.txt. Key: ELEVENLABS_API_KEY in the project .env (git-ignored). Default voice: Adam.
Env: TTS_MODEL (default eleven_v4; eleven_v4 / eleven_v3 understand inline delivery tags such as
[excited] [curious] [thoughtful] placed before a line), TTS_SPEED (default 1.0; 0.7-1.2), TTS_STABILITY, TTS_STYLE.
Tags are directions, not words: they are removed from words_raw.json, so page alignment is unaffected.
Older models would read tags aloud, so with them the tags are stripped from the text before synthesis.
Long scripts (5-60 min videos) are synthesized in chunks of whole paragraphs (TTS_CHUNK characters, default 2500,
inside every model's per-request limit); the audio is joined and the word times offset, so downstream is unchanged.
Spend guard: a script over 5000 characters needs TTS_CONFIRM_CHARS=<at least its length> (the approved spend)."""
import base64, json, os, re, subprocess, sys, urllib.error, urllib.request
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
if len(text) > 5000 and int(os.environ.get('TTS_CONFIRM_CHARS', 0)) < len(text):
    sys.exit(f'{len(text)} characters (~credits). Get the user\'s approval for this spend, then re-run with TTS_CONFIRM_CHARS={len(text)}')

LIMIT = int(os.environ.get('TTS_CHUNK', 2500))
paras, chunks, cur = [p for p in text.split('\n') if p.strip()], [], ''
for para in paras:                                  # whole paragraphs; a giant paragraph is split at sentences
    parts = [para] if len(para) <= LIMIT else re.split(r'(?<=[.!?])\s+', para)
    for part in parts:
        if cur and len(cur) + 1 + len(part) > LIMIT: chunks.append(cur); cur = ''
        cur = (cur + '\n' + part) if cur else part
if cur: chunks.append(cur)

def synth(i, chunk):
    req = {'text': chunk, 'model_id': MODEL, 'voice_settings': vs}
    if len(chunks) > 1 and not TAGS:                 # request stitching keeps prosody continuous across chunks
        if i: req['previous_text'] = chunks[i - 1][-1000:]
        if i + 1 < len(chunks): req['next_text'] = chunks[i + 1][:1000]
    r = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128',
                               data=json.dumps(req).encode(), headers={'xi-api-key': key, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(r, timeout=300))
    except urllib.error.HTTPError as e:
        sys.exit(f'ElevenLabs HTTP {e.code} on chunk {i + 1}/{len(chunks)}; check API permissions, selected voice and credits (response body suppressed)')

def words_of(al, off):
    words, cur = [], ''
    for c, a, b in zip(al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']):
        if c.isspace():
            if cur: words.append({'w': cur, 's': s + off, 'e': pe + off}); cur = ''
            continue
        if not cur: s = a
        cur += c; pe = b
    if cur: words.append({'w': cur, 's': s + off, 'e': pe + off})
    return words

SR, words, pcm, off = 44100, [], [], 0.0
for i, ch in enumerate(chunks):
    d = synth(i, ch)
    mp3 = base64.b64decode(d['audio_base64'])
    words += words_of(d['alignment'], off)
    if len(chunks) == 1:
        (D / 'voice_raw.mp3').write_bytes(mp3); break
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], input=mp3, capture_output=True, check=True).stdout
    pcm.append(raw); off += len(raw) / 2 / SR           # offset = the decoded length of this chunk
    print(f'  chunk {i + 1}/{len(chunks)}: {len(ch)} chars, {len(raw) / 2 / SR:.1f}s', flush=True)
if len(chunks) > 1:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '192k',
                    str(D / 'voice_raw.mp3')], input=b''.join(pcm), check=True)
out, depth = [], 0                                    # drop [tag] tokens if the alignment includes them
for w in words:
    if w['w'].startswith('[') or depth: depth = 0 if w['w'].endswith(']') else 1; continue
    out.append(w)
words = out
(D / 'words_raw.json').write_text(json.dumps(words))
print(f'{MODEL}: {len(words)} words, {words[-1]["e"]:.1f}s raw, {len(text)} characters billed in {len(chunks)} request(s)')
