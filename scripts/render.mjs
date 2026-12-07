// Parallel, deterministic frame renderer for reel/index.html (every frame is a pure function of t).
// usage (from the scaffolded project directory):
//   node tools/render.mjs                    full render -> reel/out/video_only.mp4 (30 fps, 163.2 s)
//   node tools/render.mjs --align            narrated words that are not on the page (fix before voicing)
//   node tools/render.mjs --framing          first frame not sliced by the top edge; the line being read always fully on screen
//   node tools/render.mjs --events           sound cue sheet (reel/sfx_events.json) for tools/sound/design.py
//   node tools/render.mjs --qa               one still per caption line -> reel/qa/ + reel/qa_sheet.jpg
//   node tools/render.mjs --stills 12.5,80   full-size stills -> reel/stills/
//   node tools/render.mjs --cover            cover mode (index.html?cover=1) -> reel/out/cover.jpg
//   options: --workers 4 --fps 30 --from 0 --to 163.2
import { chromium } from 'playwright-core';
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync, rmSync } from 'node:fs';
import { resolve, join, dirname } from 'node:path';
import { homedir } from 'node:os';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const REEL = join(ROOT, 'reel');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const has = (k) => args.includes('--' + k);
const meta = JSON.parse(readFileSync(join(REEL, 'reel.json'), 'utf8'));
const fps = Number(opt('fps', meta.fps));
const from = Number(opt('from', 0)), to = Number(opt('to', meta.duration));
const workers = Number(opt('workers', 4));

function findChromium() {
  const roots = [join(homedir(), 'Library/Caches/ms-playwright'), join(homedir(), '.cache/ms-playwright'), join(process.env.LOCALAPPDATA || '', 'ms-playwright')];
  for (const base of roots) {
    if (!existsSync(base)) continue;
    const shells = readdirSync(base).filter((d) => d.startsWith('chromium_headless_shell-')).sort().reverse();
    for (const d of shells) for (const sub of readdirSync(join(base, d))) for (const exe of ['chrome-headless-shell', 'chrome-headless-shell.exe']) {
      const p = join(base, d, sub, exe); if (existsSync(p)) return p; }
  }
  return undefined;
}
const run = (cmd, a) => new Promise((ok, no) => { const p = spawn(cmd, a, { stdio: 'inherit' }); p.on('close', (c) => (c ? no(new Error(cmd + ' ' + c)) : ok())); });

const browser = await chromium.launch({ executablePath: findChromium(), args: ['--force-color-profile=srgb', '--disable-lcd-text', '--font-render-hinting=none'] });
async function openPage(query = '') {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', (e) => console.error('PAGE ERROR', e.message));
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.error('console:', m.text()); });
  await page.goto('file://' + join(REEL, 'index.html') + query);
  const fr = await page.evaluate(() => window.FLY ? [FLY.FW, FLY.FH] : null);
  if (fr && (fr[0] !== 1080 || fr[1] !== 1920)) await page.setViewportSize({ width: fr[0], height: fr[1] });
  await page.evaluate(async () => { await document.fonts.ready; });
  await page.waitForFunction(() => window.__ready === true);
  await page.evaluate(() => window.__init && window.__init());
  await page.evaluate(() => Promise.all([...document.images].map((im) => im.decode().catch(() => {}))));
  return page;
}
const seekShot = async (page, t, path, type = 'png') => { await page.evaluate((t) => window.__seek(t), t); return page.screenshot(path ? { path, type } : { type: 'jpeg', quality: 94 }); };

if (has('events') || has('align') || has('framing')) {          // --align: narrated words missing from the page; --events: cue sheet for tools/sound/design.py
  const page = await openPage();
  if (has('align')) {
    const miss = await page.evaluate(() => FLY.W.map((w, i) => (FLY.MAP[i] < 0 && (FLY.OUTRO_START === null || w.s < FLY.OUTRO_START) ? w.w : null)).filter(Boolean));
    console.log(miss.length ? 'narrated words not on the page: ' + miss.join(' ') : 'alignment: every narrated word is on the page');
  }
  if (has('framing')) {          // first frame: nothing sliced by the top edge; every sentence: the line being read fully on screen
    const r = await page.evaluate(() => {
      const out = [], kids = [...document.getElementById('page').children];
      const cut = (el) => { const b = el.getBoundingClientRect(); const H = innerHeight; return b.height < H - 120 && el.textContent.trim() && ((b.top < -4 && b.bottom > 8) || (b.top < H - 8 && b.bottom > H + 4)); };
      const hookEnd = Math.min(4, FLY.SENT.length ? FLY.W[FLY.SENT[0][FLY.SENT[0].length - 1]].e : 3), seen = new Set();
      const ty = (t) => { __seek(t); return +(document.getElementById('page').style.transform.match(/-?[\d.]+/g) || [0, 0])[1]; };
      for (let t = 0; t <= hookEnd; t += 0.25) {                    // the opening seconds work as the thumbnail: no headline sliced by the top edge
        if (t > 0 && Math.abs(ty(t + 0.1) - ty(t)) > 6) continue;    // ...while the camera holds still (a scroll passing the title is not a crop)
        if ([...document.querySelectorAll('.pop')].some((e) => +(e.style.opacity || 0) > 0.1)) continue;   // a visual is the subject then
        __seek(t);
        kids.slice(0, 4).forEach((el) => { const b = el.getBoundingClientRect(), k = el.textContent.trim().slice(0, 40);
          if (k && b.top < -4 && b.bottom > 8 && !seen.has(k)) { seen.add(k); out.push(`t=${t.toFixed(2)} opening slices "${k}" at the top edge`); } }); }
      const starts = FLY.SENT.map((S) => FLY.W[S[0]].s).filter((t) => FLY.OUTRO_START === null || t < FLY.OUTRO_START);
      for (const t0 of starts) { const t = t0 + 0.6; __seek(t); let a = -1; for (let i = 0; i < FLY.W.length && FLY.W[i].s <= t; i++) if (FLY.MAP[i] >= 0) a = i;
        if (a < 0) continue; const w = FLY.PW[FLY.MAP[a]].el, el = kids[FLY.PW[FLY.MAP[a]].b];   // the word being read (its line), not the whole paragraph: caption mode scrolls earlier lines away on purpose
        if (cut(w)) out.push(`t=${t.toFixed(1)} the line being read is cut by the frame edge: "${el.textContent.trim().slice(0, 40)}"`); }
      return out; });
    console.log(r.length ? 'framing problems:\n  ' + r.join('\n  ') : 'framing: clean first frame, every narrated line fully on screen');
  }
  if (has('events')) {
    const ev = await page.evaluate(() => {
      const cam = [];
      for (let t = 0; t <= FLY.DUR; t += 1 / 60) { __seek(t); const m = document.getElementById('page').style.transform.match(/-?[\d.]+/g).map(Number); cam.push([+t.toFixed(4), m[0], m[1], m[2]]); }
      return { cues: window.__sfx || {}, words: FLY.W.map((w, i) => (FLY.MAP[i] >= 0 ? w.s : null)).filter((x) => x !== null),
               wordspans: FLY.W.map((w) => [w.s, w.e]), cam, dur: FLY.DUR };
    });
    writeFileSync(join(REEL, 'sfx_events.json'), JSON.stringify(ev));
    console.log('events: ' + Object.keys(ev.cues).join(', ') + ' -> reel/sfx_events.json');
  }
  await browser.close(); process.exit(0);
}
if (has('qa') || opt('stills', null)) {
  const page = await openPage();
  const out = join(REEL, has('qa') ? 'qa' : 'stills'); mkdirSync(out, { recursive: true });
  const times = has('qa') ? await page.evaluate(() => window.__lines.map((l) => +(l.start + 0.4).toFixed(2))) : opt('stills').split(',').map(Number);
  const files = [];
  for (const t of times.filter((t) => t >= from && t <= to)) { const f = join(out, `t${t.toFixed(2).padStart(6, '0')}.png`); await seekShot(page, t, f); files.push(f); }
  await browser.close();
  if (has('qa')) {
    const cols = 10, list = join(out, 'list.txt');
    writeFileSync(list, files.map((f) => `file '${f}'`).join('\n'));
    await run('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-vf', `scale=-2:384,tile=${cols}x${Math.ceil(files.length / cols)}:padding=4:color=0x333333`, '-frames:v', '1', '-q:v', '3', join(REEL, 'qa_sheet.jpg')]);
    console.log(`qa: ${files.length} stills -> reel/qa_sheet.jpg`);
  } else console.log('stills ->', out);
  process.exit(0);
}

if (has('cover')) {
  const page = await openPage('?cover=1');
  mkdirSync(join(REEL, 'out'), { recursive: true });
  const png = join(REEL, 'out', 'cover.png');
  await seekShot(page, Number(opt('at', 30)), png);
  await browser.close();
  await run('ffmpeg', ['-v', 'error', '-y', '-i', png, '-q:v', '2', join(REEL, 'out', 'cover.jpg')]);
  rmSync(png); console.log('cover -> reel/out/cover.jpg'); process.exit(0);
}

// full render: split frames across workers, each encodes its own segment, then lossless concat
const outDir = join(REEL, 'out'); mkdirSync(join(outDir, 'seg'), { recursive: true });
const n0 = Math.round(from * fps), n1 = Math.round(to * fps), total = n1 - n0;
const per = Math.ceil(total / workers);
const t0 = Date.now(); let done = 0;
const tick = setInterval(() => process.stdout.write(`\r${done}/${total} frames  ${((Date.now() - t0) / 1000).toFixed(0)}s   `), 2000);
const segs = [];
await Promise.all([...Array(workers).keys()].map(async (w) => {
  const a = n0 + w * per, b = Math.min(n1, a + per); if (a >= b) return;
  const seg = join(outDir, 'seg', `seg${String(w).padStart(2, '0')}.mp4`); segs[w] = seg;
  const page = await openPage();
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-r', String(fps), seg], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = a; i < b; i++) {
    const buf = await seekShot(page, i / fps);
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    done++;
  }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r)); await page.close();
}));
clearInterval(tick); await browser.close();
const list = join(outDir, 'seg', 'list.txt');
writeFileSync(list, segs.filter(Boolean).map((s) => `file '${s}'`).join('\n'));
await run('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', join(outDir, 'video_only.mp4')]);
console.log(`\n${total} frames in ${((Date.now() - t0) / 1000).toFixed(0)}s -> reel/out/video_only.mp4`);
