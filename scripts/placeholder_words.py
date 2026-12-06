"""Placeholder word timings from script.txt (~170 wpm) so the scene can be built before the voice exists.
Replaced by tools/voice.sh (ElevenLabs + tighten_soft.py). usage: python3 tools/placeholder_words.py"""
import json, re
from pathlib import Path

R = Path(__file__).resolve().parent.parent / 'reel'
text = re.sub(r'\[[^\]]*\]\s*', '', (R / 'script.txt').read_text()).strip()   # [delivery tags] are not words
words, t = [], 0.6
for para in re.split(r'\n\s*\n', text):
    for w in para.split():
        letters = len(re.sub(r'[^A-Za-z0-9]', '', w))
        d = 0.08 + 0.052 * letters
        words.append({'w': w, 's': round(t, 3), 'e': round(t + d, 3)})
        t += d + (0.34 if re.search(r'[.?!]["”]?$', w) else 0.14 if w.endswith(',') else 0.03)
    t += 0.25
(R / 'words.js').write_text('window.WORDS=' + json.dumps(words) + ';window.WORDS_PLACEHOLDER=true;\n')
(R / 'reel.json').write_text(json.dumps({'slug': R.parent.name, 'duration': round(words[-1]['e'] + 1.6, 2), 'fps': 30}) + '\n')
print(len(words), 'words, placeholder narration ends at', words[-1]['e'])
