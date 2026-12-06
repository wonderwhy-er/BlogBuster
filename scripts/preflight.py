"""Non-billable BlogBuster preflight. Run before scene or script work.
python3 scripts/preflight.py --env-file /path/to/.env [--voice-id ID]
python3 scripts/preflight.py --project /path/to/project [--voice-id ID]
Use --runtime-only to check dependencies during scaffolding; not a full preflight.
Browser access to the actual article is a separate manual/agent gate.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--project', type=Path)
p.add_argument('--env-file', type=Path)
p.add_argument('--voice-id', default=os.environ.get('WORDREEL_VOICE') or 'pNInz6obpgDQGcFmaJgB')
p.add_argument('--runtime-only', action='store_true')
p.add_argument('--probe-tts', action='store_true', help='User-approved billable test with the selected voice/model')
p.add_argument('--confirmed-tts', action='store_true', help='Same credential/voice/model recently verified by a successful TTS request; document evidence')
p.add_argument('--confirmed-credits', type=int, help='User-confirmed available credits when subscription endpoint is restricted')
p.add_argument('--estimate', type=int, default=1800, help='Estimated credits needed for one take, default 1800')
a = p.parse_args()
failures, warnings = [], []

def check(label, ok, detail='', warn=False):
    print(('PASS' if ok else 'WARN' if warn else 'FAIL') + '  ' + label + (': ' + detail if detail else ''), flush=True)
    if not ok:
        (warnings if warn else failures).append(label)

def run(args, cwd=None, timeout=20):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, type(e).__name__

for cmd in ('bash', 'node', 'npm', 'npx', 'python3', 'ffmpeg', 'ffprobe', 'curl'):
    check(cmd, bool(shutil.which(cmd)), shutil.which(cmd) or 'install or add to PATH')
ok, out = run(['node', '-p', 'process.versions.node'])
check('Node >=20', ok and out.split('.')[0].isdigit() and int(out.split('.')[0]) >= 20, out)
check('Python >=3.9', sys.version_info >= (3, 9), sys.version.split()[0])
ok, out = run([sys.executable, '-c', 'import numpy; print(numpy.__version__)'])
check('NumPy', ok, out if ok else 'install with python3 -m pip install numpy (use a venv if required)')
if shutil.which('ffmpeg'):
    ok, out = run(['ffmpeg', '-hide_banner', '-encoders'])
    check('FFmpeg encoders', ok and 'libx264' in out and ' aac ' in out, 'libx264 + AAC required')
    ok, out = run(['ffmpeg', '-hide_banner', '-filters'])
    needed = ('drawtext', 'loudnorm', 'ebur128', 'acompressor', 'tile', 'scale', 'apad', 'amix', 'adeclick', 'deesser', 'equalizer', 'bass', 'treble', 'highpass', 'alimiter', 'aresample')
    missing = [f for f in needed if f not in out]
    check('FFmpeg filters', ok and not missing, 'missing ' + ', '.join(missing) if missing else 'required filters present')
    ok, out = run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=64x64:d=0.1', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', '0.1', '-c:v', 'libx264', '-c:a', 'aac', '-f', 'null', '-'])
    check('FFmpeg smoke encode', ok, 'H.264 + AAC')
font = Path(os.environ.get('FLYOVER_FONT', '/System/Library/Fonts/Supplemental/Arial.ttf'))
check('Contact-sheet font', font.is_file(), str(font) + (' (set FLYOVER_FONT if needed)' if not font.is_file() else ''))
target = (a.project or Path.cwd()).resolve()
while not target.exists():
    target = target.parent
free = shutil.disk_usage(target).free / 1024**3
check('Working disk space', free >= 2, f'{free:.1f} GiB free; 2 GiB recommended minimum')
root = Path(__file__).resolve().parent.parent

if a.project:
    project = a.project.resolve()
    # Use the same Chromium discovery rules as the renderer.
    js = """import {chromium} from 'playwright-core';
import {existsSync,readdirSync} from 'node:fs';
import {join} from 'node:path'; import {homedir} from 'node:os';
let exe; for(const base of [join(homedir(),'Library/Caches/ms-playwright'),join(homedir(),'.cache/ms-playwright'),join(process.env.LOCALAPPDATA||'','ms-playwright')]) {
if(!existsSync(base))continue; for(const d of readdirSync(base).filter(x=>x.startsWith('chromium_headless_shell-')).sort().reverse()) {for(const sub of readdirSync(join(base,d)))for(const name of ['chrome-headless-shell','chrome-headless-shell.exe']){const f=join(base,d,sub,name);if(existsSync(f)){exe=f;break;}}if(exe)break;}if(exe)break;}
const b=await chromium.launch({executablePath:exe});try{const p=await b.newPage({viewport:{width:1080,height:1920}});await p.setContent('<h1>Preflight</h1>');await p.screenshot();console.log('Chromium screenshot OK');}finally{await b.close();}"""
    ok, out = run(['node', '--input-type=module', '-e', js], cwd=project, timeout=45)
    check('Playwright / Chromium launch', ok, '1080x1920 screenshot' if ok else 'install playwright-core@1.64.1 and chromium-headless-shell; check OS libraries')
else:
    print('INFO  Playwright launch is checked after lightweight scaffold with --project.')

if not a.runtime_only:
    env_file = a.env_file or (a.project / '.env' if a.project else None)
    key = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if env_file and env_file.is_file() and not key:
        for line in env_file.read_text().splitlines():
            if line.startswith('ELEVENLABS_API_KEY='):
                key = line.partition('=')[2].strip().strip('"\'')
                break
    check('ElevenLabs key configured', bool(key), 'never print the key; configure a private .env or environment variable')
    if key:
        def api(path, body=None):
            headers = {'xi-api-key': key}
            if body is not None:
                headers['Content-Type'] = 'application/json'
            req = urllib.request.Request('https://api.elevenlabs.io/v1/' + path,
                                         data=json.dumps(body).encode() if body is not None else None,
                                         headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=30) as response:
                    return response.status, json.load(response), ''
            except urllib.error.HTTPError as e:
                try:
                    detail = json.load(e).get('detail', {})
                    code = detail.get('status') if isinstance(detail, dict) else None
                except (ValueError, TypeError):
                    code = None
                # Never print arbitrary response bodies or credentials.
                allowed = ('missing_permissions', 'invalid_api_key', 'unauthorized',
                           'quota_exceeded', 'authentication_failed', 'invalid_permissions',
                           'voice_not_found', 'model_not_found')
                return e.code, {}, code if code in allowed else 'unclassified'
            except (OSError, ValueError):
                return 0, {}, 'network/TLS error'
        status, data, code = api('user/subscription')
        restricted = status == 401 and code == 'missing_permissions'
        check('ElevenLabs subscription access', status == 200,
              f'HTTP {status} {code}'.strip() if status else code, warn=restricted)
        remaining = None
        if status == 200:
            try:
                remaining = int(data['character_limit']) - int(data['character_count'])
            except (KeyError, ValueError, TypeError):
                pass
        elif restricted:
            remaining = a.confirmed_credits
        check('ElevenLabs credits', remaining is not None and remaining >= a.estimate + (6 if a.probe_tts else 0),
              f'{remaining} remaining; estimated {a.estimate + (6 if a.probe_tts else 0)} required' if remaining is not None else
              'balance unavailable: ask user to verify allowance and supply --confirmed-credits')
        status, data, code = api('voices/' + urllib.parse.quote(a.voice_id, safe=''))
        restricted = status == 401 and code == 'missing_permissions'
        check('ElevenLabs selected voice metadata', status == 200,
              f'HTTP {status} {code}'.strip() if status else code, warn=restricted)
        if a.probe_tts and not failures:
            status, data, code = api('text-to-speech/' + urllib.parse.quote(a.voice_id, safe='') +
                                     '/with-timestamps?output_format=mp3_44100_128',
                                     {'text': 'Hello.', 'model_id': 'eleven_multilingual_v2'})
            check('ElevenLabs real TTS probe', status == 200 and bool(data.get('audio_base64')) and bool(data.get('alignment')),
                  f'HTTP {status} {code}; short billable probe'.strip())
        elif a.confirmed_tts:
            check('ElevenLabs recent TTS evidence', True, 'same key/voice/model previously successful; not a new API test')
        else:
            check('ElevenLabs TTS readiness', False, 'read-only GET does not prove synthesis permission; obtain approval for --probe-tts or document recent successful TTS with --confirmed-tts')
        print('INFO  GET checks do not consume TTS credits. Only --probe-tts makes a billable request.')

else:
    print('INFO  Runtime only: ElevenLabs and article access not checked.')
print('MANUAL  Verify complete article in an authorized browser and agree on ending style before production.')
print('RESULT  ' + ('BLOCKED: ' + ', '.join(failures) if failures else 'automated checks passed; complete manual gates'))
sys.exit(1 if failures else 0)
