/* BlogBuster engine: the article page is the set, a camera flies over it, narrated words light up.
   Load after words.js, page.js, runtime.js, kit.js. A scene file then calls FLY.run({ shots, tracks, frame }).
   Every frame is a pure function of t (the camera is precomputed), so any frame renders identically.

   window.PAGE  = [[type, text|imgName, caption, aspectRatio], ...]  types: title sub byline h p li quote img
   window.WORDS = [{w, s, e}, ...]  narration word timings (from voice.sh, or placeholder_words.py)
   window.META  = { author, avatar: 'assets/avatar.jpg', cta: 'Read the full article on Medium', tail: 5 } (optional) */
(function () {
const { E, clamp, lerp, prog, apply, finder } = WR;
const $ = (id) => document.getElementById(id);
const META = Object.assign({ author: '', avatar: 'assets/avatar.jpg', cta: 'Read the full article', tail: 1.6 }, window.META || {});
// ---------------- frame: META.aspect '9:16' (default) | '1:1' | '16:9' ----------------
// Scenes are authored for 1080x1920: shot reading-line y and pop-out y are mapped to the chosen frame.
// 16:9 lays the page out 1600 px wide and fills the frame with it (base zoom 1.2, ~66 characters a line). While a pop-out
// is up, the line being read moves toward the top (y 140) and the card is an inset in the bottom-right corner; no veil.
const ASPECTS = { '9:16': { w: 1080, h: 1920, ky: 1, y0: 0, ax: 540, cx: 540 }, '1:1': { w: 1080, h: 1080, ky: 0.5625, y0: 0, ax: 540, cx: 540 },
  '16:9': { w: 1920, h: 1080, ky: 0.5625, y0: 400, ax: 960, cx: 960, pw: 1600, capY: 140, cardTop: 320, cardW: 860 } };
const FR = ASPECTS[META.aspect] || ASPECTS['9:16'], FW = FR.w, FH = FR.h, HW = FW / 2, HH = FH / 2;
{ const r = document.documentElement.style; r.setProperty('--pgw', (FR.pw || 1080) + 'px'); r.setProperty('--W', FW + 'px'); r.setProperty('--H', FH + 'px'); r.setProperty('--cx', FR.cx / (FR.cz || 1) + 'px'); r.setProperty('--cy', HH / (FR.cz || 1) + 'px');   // .pop zoom (cz) also scales left/top
  document.documentElement.classList.add('ar-' + (META.aspect || '9:16').replace(':', 'x')); }
const LY = (y) => HH + (y - 960) * FR.ky;          // a shot's reading-line y (authored for 1920) on this frame
const MY = (y) => (y - FR.y0) * FR.ky;             // a pop-out's y offset (authored for 1920) on this frame
const XC = (pxa, z) => pxa + (HW - FR.ax) / z;     // page x at the frame centre, given the page x wanted at the anchor
const PGW = FR.pw || 1080, ZB = FW / PGW, CARDMODE = FR.capY || 0;   // page width; base zoom (the page fills the frame width); caption mode
let POPV = [];                                      // pop-out visibility at 20 Hz (for the 16:9 card mode)
const W = window.WORDS, F = finder(W), P = (ph, n = 0) => W[F(ph, n)].s;
const pr = (t, a, d, ez = 'outCubic') => prog(t, a, d, ez);
const vis = (t, a, b, fi = 0.3, fo = 0.3) => Math.min(pr(t, a, fi), 1 - pr(t, b, fo));
const nrm = (w) => w.toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9%]/g, '');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
function rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; }
const END = W[W.length - 1].e, DUR = END + META.tail;
// The optional spoken outro is not article text. Validate the exact final words before aligning.
const outroTokens = (META.outro || '').trim().split(/\s+/).map(nrm).filter(Boolean);
let OUTRO_INDEX = W.length;
if (outroTokens.length) {
  let i = W.length - 1;
  for (let j = outroTokens.length - 1; j >= 0; j--) {
    while (i >= 0 && !nrm(W[i].w)) i--;
    if (i < 0 || nrm(W[i].w) !== outroTokens[j]) throw new Error('META.outro must match the final spoken words of script.txt');
    OUTRO_INDEX = i--;
  }
}
const OUTRO_START = OUTRO_INDEX < W.length ? W[OUTRO_INDEX].s : null;
const ARTICLE_END = OUTRO_INDEX > 0 ? W[OUTRO_INDEX - 1].e : END;

// ---------------- typeset the page: every word is a span ----------------
const page = $('page'), PW = [], LIS = [];
PAGE.forEach(([type, a, c, ratio], bi) => {
  let el;
  if (type === 'img') { el = document.createElement('figure'); el.className = 'b-fig'; el.dataset.img = a;
    el.innerHTML = `<img src="assets/${a}.png" style="height:${Math.round(PGW * ratio)}px">${c ? `<figcaption>${esc(c)}</figcaption>` : ''}`; }
  else if (type === 'byline') { el = document.createElement('div'); el.className = 'b-byline'; el.innerHTML = `<img src="${META.avatar}"><span>${esc(a)}</span>`; }
  else {
    el = document.createElement('div'); el.className = 'b-' + type;
    el.innerHTML = (type === 'li' ? '<i class="chk"></i>' : '') + a.replace(/\u00a0/g, ' ').split(' ').map((w) => `<span class="w">${esc(w)} </span>`).join('');
    el.querySelectorAll('.w').forEach((sp) => PW.push({ el: sp, n: nrm(sp.textContent), b: bi }));
    if (type === 'li') LIS.push(el);
  }
  page.appendChild(el);
});

// ---------------- 16:9 side panel: the article's outline, current section lit (META.outline: false to turn off) ----------------
// Fills the right half when no pop-out is up; a pop-out takes the panel over while it is visible.
// Sections the narration skips are tagged "in the article" (a trailer's promise that there is more to read).
const SECS = [], OUT = (FR === ASPECTS['16:9'] && META.outline === true) ? document.createElement('div') : null;   // opt-in (META.outline: true)
PAGE.forEach(([type, a], bi) => { if (type === 'h' && !(SECS.length && SECS[SECS.length - 1].t === a)) SECS.push({ b: bi, t: a }); });   // a repeated heading stays one section
if (OUT && SECS.length >= 2) {
  OUT.id = 'outline';
  const title = (PAGE.find((b) => b[0] === 'title') || [, ''])[1];
  OUT.innerHTML = `<div class="ok">In this article</div><div class="ot">${esc(title)}</div><ol>${SECS.map((x, k) =>
    `<li><i>${k + 1}</i><span>${esc(x.t)}</span><em>in the article</em><b><u></u></b></li>`).join('')}</ol>`;
  ($('stage') || document.body).appendChild(OUT);
}
const OUTLINE = OUT && OUT.parentNode ? OUT : null; let OUT_N = 0;

// ---------------- align narration to the page, sentence by sentence, in reading order ----------------
// For each spoken sentence, try every start position ahead of the previous match; score = 10·hits − gaps,
// so complete AND contiguous matches win (a greedy word-by-word match grabs the wrong "the"/"it").
const SENT = [], SIDX = []; { let cur = [];
  W.forEach((w, i) => { if (i === OUTRO_INDEX && cur.length) { SENT.push(cur); cur = []; } cur.push(i); SIDX[i] = SENT.length; if (/[.?!]["”]?$/.test(w.w)) { SENT.push(cur); cur = []; } }); if (cur.length) SENT.push(cur); }
const MAP = new Array(W.length).fill(-1);
{ let ptr = 0;
  for (const S of SENT) {
    if (S[0] >= OUTRO_INDEX) continue;
    const toks = S.map((i) => nrm(W[i].w)); let best = null;
    for (let p = ptr; p < Math.min(PW.length, ptr + 3000); p++) {
      if (PW[p].n !== toks[0] && PW[p].n !== toks[1]) continue;
      let q = p, m = [], hits = 0, gaps = 0;
      for (const tk of toks) { let f = -1; for (let r = q; r < Math.min(PW.length, q + 12); r++) if (PW[r].n === tk) { f = r; break; }
        m.push(f); if (f >= 0) { hits++; gaps += f - q; q = f + 1; } }
      const score = hits * 10 - gaps;
      if (!best || score > best.score) best = { score, hits, m };
      if (hits === toks.length && gaps === 0) break;
    }
    if (best && best.hits >= Math.ceil(toks.length * 0.5)) { best.m.forEach((f, k) => (MAP[S[k]] = f)); ptr = Math.max(...best.m) + 1; }
    else console.warn('unaligned sentence: ' + S.map((i) => W[i].w).join(' '));
  }
}
const SENT_START = SENT.map((S) => W[S[0]].s);
window.__lines = SENT.map((S) => ({ start: W[S[0]].s }));       // render.mjs --qa: one still per sentence
const UNMAPPED = W.filter((w, i) => i < OUTRO_INDEX && MAP[i] < 0).map((w) => w.w);
if (UNMAPPED.length) console.warn('narrated words not found on the page: ' + UNMAPPED.join(' '));

// ---------------- camera ----------------
// A shot is [fromTime, zoom, screenY of the line being read] or [fromTime, 0, 0, 'map'] (whole article) or
// [fromTime, zoom, screenY, {img: 'name'}] (frame a page image). Zoom is capped so the block being read always fits;
// ask for ≥ 1.2 on a punchline and the rest of the page dims around it.
let TRK = null, inited = false, PAGE_H = 0, CAM = null, FOCUS = null, SHOTS = [], LEAD = 0.4;
const GEO = [], BLK = {}, BLOCK_T = {};
function activeWord(t) { let a = -1; for (let i = 0; i < W.length; i++) { if (W[i].s > t) break; if (MAP[i] >= 0) a = i; } if (a < 0) a = MAP.findIndex((m) => m >= 0); return a; }
function camBase(t0) {
  const t = t0 + LEAD; let sh = SHOTS[0]; for (const s of SHOTS) if (t >= s[0]) sh = s;
  if (sh[3] === 'top') { const z = sh[1] * ZB; return { x: XC(PGW / 2, z), y: (HH - 60) / z, z, sy: HH }; }   // page top 60 px under the frame edge
  if (sh[3] === 'map') { let z = Math.min(0.92 * ZB, (FH - 140) / PAGE_H), y = PAGE_H / 2;
    if (z * PGW < 0.3 * FW) {                       // a long article would shrink to a sliver: pull out to a readable overview of its closing part
      z = 0.3 * FW / PGW; let m = -1; for (let i = 0; i < W.length; i++) if (MAP[i] >= 0 && i < OUTRO_INDEX) m = MAP[i];
      y = clamp((m >= 0 ? GEO[m].y : PAGE_H) - 0.15 * FH / z, HH / z, PAGE_H - HH / z); }
    return { x: PGW / 2, y, z, sy: HH, map: 1 }; }
  const z = sh[1] * ZB;                                          // authored zoom x the frame's base zoom (16:9: the page fills the width)
  if (sh[3] && sh[3].img) { const f = page.querySelector(`figure[data-img="${sh[3].img}"]`); return { x: XC(PGW / 2, z), y: f.offsetTop + f.offsetHeight / 2 - (LY(sh[2]) - HH) / z, z, sy: LY(sh[2]) }; }
  // never crop the block being read: zoom is capped so the whole paragraph/heading fits, centred on it.
  // Shots that ask for more (>= 1.2) get their emphasis from dimming the rest of the page instead (FOCUS).
  const m = MAP[activeWord(t)], g = GEO[m], bl = BLK[PW[m].b], fit = 2 * FR.ax / (bl.x1 - bl.x0 + 90);
  const zz = Math.min(z, Math.max(ZB, fit), FR.pw ? ZB * 1.08 : 9);   // the wide 16:9 page: a punchline zooms 8 % at most (longer lines would crop); dimming carries it
  let y = g.y - (LY(sh[2]) - HH) / zz, xa = PGW / 2;
  if (zz > ZB + 0.001) { const half = FR.ax / zz; xa = clamp((bl.x0 + bl.x1) / 2, half, PGW - half); }
  return { x: XC(xa, zz), y: Math.max(y, HH / zz - 30), z: zz, sy: LY(sh[2]) };
}
// 16:9 caption mode: while a pop-out is up, the camera keeps its zoom and moves the line being read to the top of the frame
// (FR.capY), so the highlighted text reads like a caption and the card has the rest of the frame. Blended by the pop-outs'
// opacity (POPV); the springs smooth it.
function camTarget(t0) {
  const T = camBase(t0); if (!CARDMODE || T.map) return T;
  const p = POPV.length ? POPV[clamp(Math.round((t0 + 0.25) * 20), 0, POPV.length - 1)] : 0; if (p <= 0) return T;
  const m = MAP[activeWord(t0 + LEAD)];                                // the caption is the word being read, whatever the shot
  if (m < 0) return T;
  const bl = BLK[PW[m].b], z = clamp(FW / (bl.x1 - bl.x0 + 90), ZB, ZB * 1.15);   // the caption zooms in as far as its paragraph still fits the width
  const half = HW / z, C = { x: clamp((bl.x0 + bl.x1) / 2, half, PGW - half), y: GEO[m].y - (CARDMODE - HH) / z, z };
  return { x: lerp(T.x, C.x, p), y: lerp(T.y, C.y, p), z: Math.exp(lerp(Math.log(T.z), Math.log(C.z), p)) };
}
function init() {
  if (inited) return; inited = true;
  page.style.transform = 'none';
  const r0 = page.getBoundingClientRect();
  PW.forEach((w, k) => { const r = w.el.getBoundingClientRect(); GEO[k] = { x: r.left + r.width / 2 - r0.left, y: r.top + r.height / 2 - r0.top };
    const b = BLK[w.b] || (BLK[w.b] = { x0: 1e9, x1: -1e9 }); b.x0 = Math.min(b.x0, r.left - r0.left); b.x1 = Math.max(b.x1, r.right - r0.left); });
  MAP.forEach((m, i) => { if (m < 0) return; const b = PW[m].b, o = BLOCK_T[b] || (BLOCK_T[b] = { s: 1e9, e: 0 }); o.s = Math.min(o.s, W[i].s); o.e = Math.max(o.e, W[i].e); });
  PAGE_H = page.offsetHeight;
  if (CARDMODE) document.querySelectorAll('.pop').forEach((el) => {   // caption mode: each card is an inset in the bottom-right corner
    el.style.zoom = 1; const w = el.offsetWidth, h = el.offsetHeight, M = 44;
    const z = Math.min(FR.cardW / w, (FH - FR.cardTop - M) / h, 1.2); el.style.zoom = z.toFixed(3);
    el.style.left = ((FW - M - w * z / 2) / z).toFixed(1) + 'px'; el.style.top = ((FH - M - h * z / 2) / z).toFixed(1) + 'px'; });
  if (CARDMODE && TRK) { const pops = Object.keys(TRK).filter((id) => $(id) && $(id).classList.contains('pop'));   // sample pop-out opacity
    for (let k = 0; k <= Math.ceil(DUR * 20); k++) { let m = 0; for (const id of pops) { apply($(id), TRK[id], k / 20); m = Math.max(m, +($(id).style.opacity || 0)); } POPV.push(m); } }
  SECS.forEach((x, k) => { const b1 = k + 1 < SECS.length ? SECS[k + 1].b : PAGE.length; x.s = 1e9; x.e = 0;
    for (let b = x.b; b < b1; b++) if (BLOCK_T[b]) { x.s = Math.min(x.s, BLOCK_T[b].s); x.e = Math.max(x.e, BLOCK_T[b].e); } x.read = x.e > 0; });
  if (OUTLINE) { const li = OUTLINE.querySelectorAll('li'); SECS.forEach((x, k) => { x.el = li[k]; x.bar = li[k].querySelector('u'); li[k].classList.toggle('skip', !x.read); });
    OUT_N = SECS.length; const show = (n0, n) => SECS.forEach((x, k) => (x.el.style.display = k >= n0 && k < n0 + n ? '' : 'none'));
    show(0, OUT_N); while (OUT_N > 3 && OUTLINE.offsetHeight > FH - 180) show(0, --OUT_N);   // a window of sections that fits
    show(0, OUT_N); OUTLINE._show = show; }
  const DT = 1 / 120, N = Math.ceil(DUR * 120) + 2, wx = 2.6, wy = 6.0, wz = 4.0; CAM = new Float32Array(N * 4); FOCUS = new Float32Array(N); let f = 0, vf = 0;
  let T = camTarget(0), x = T.x, y = T.y, lz = Math.log(T.z), vx = 0, vy = 0, vz = 0;
  for (let k = 0; k < N; k++) {                     // critically damped springs, 120 Hz
    T = camTarget(k * DT); const tz = Math.log(T.z);
    vx += (wx * wx * (T.x - x) - 2 * wx * vx) * DT; x += vx * DT;
    vy += (wy * wy * (T.y - y) - 2 * wy * vy) * DT; y += vy * DT;
    vz += (wz * wz * (tz - lz) - 2 * wz * vz) * DT; lz += vz * DT;
    CAM.set([x, y, lz, vy], k * 4);
    { const tt = k * DT; let sh = SHOTS[0]; for (const q of SHOTS) if (tt >= q[0]) sh = q; const tf = sh[3] ? 0 : sh[1] >= 1.2 ? 1 : 0;
      vf += (25 * (tf - f) - 10 * vf) * DT; f += vf * DT; FOCUS[k] = f; }
  }
  const ec = $('endCard'); if (ec) { ec.querySelector('.t').textContent = (PAGE.find((b) => b[0] === 'title') || [, ''])[1];
    ec.querySelector('b').textContent = META.author; ec.querySelector('span').textContent = META.cta; ec.querySelector('img').src = META.avatar; }
}
function camAt(t) { const f = clamp(t * 120, 0, CAM.length / 4 - 1.001), i = Math.floor(f), u = f - i, A = i * 4, Bq = A + 4;
  return { x: lerp(CAM[A], CAM[Bq], u), y: lerp(CAM[A + 1], CAM[Bq + 1], u), z: Math.exp(lerp(CAM[A + 2], CAM[Bq + 2], u)), vy: lerp(CAM[A + 3], CAM[Bq + 3], u) }; }

// ---------------- marker highlights: swept in on the word, current sentence strong, older ones faint ----------------
function highlights(t) {
  const lit = pr(t, OUTRO_START ?? END + 0.5, 0.8);              // at the end every narrated line lights again (the map)
  for (let i = 0; i < W.length; i++) {
    const m = MAP[i]; if (m < 0) continue; const el = PW[m].el;
    if (t < W[i].s - 0.03) { if (el._h) { el.style.backgroundImage = ''; el._h = 0; } continue; }
    const p = clamp((t - W[i].s + 0.03) / 0.16), next = SENT_START[SIDX[i] + 1] ?? END + 0.2;
    const a = lerp(0.9 - 0.56 * pr(t, next, 0.6), 0.95, lit).toFixed(3);
    el.style.backgroundImage = `linear-gradient(rgba(255,203,80,${a}),rgba(255,203,80,${a}))`;
    el.style.backgroundSize = `${(p * 100).toFixed(1)}% 74%`; el.style.backgroundPosition = '0 72%'; el._h = 1;
  }
}

// ---------------- pop-out helpers ----------------
// Standard pop: rises below the line being read (screen y 960+400), fades + blurs out. o = {a: in, b: out}
const pop = (a, b, y = 400) => [...WR.enter(a - 0.1, { y: y + 90 }, { y }), ...WR.exit(b, { y: y + 70 })];
const endCardTrack = () => ({ base: { y: 470, o: 0 }, moves: [...WR.enter(OUTRO_START ?? END + 1.6, { y: 560 }, { y: 470 })] });
const IMG = (name) => page.querySelector(`figure[data-img="${name}"]`);

function run({ shots, tracks = {}, frame = () => {}, lead = 0.4 }) {
  const mapY = (st) => (st && 'y' in st ? Object.assign({}, st, { y: MY(st.y) }) : st);   // pop-out y authored for 1920 -> this frame
  for (const id in tracks) { const tr = tracks[id]; tracks[id] = Object.assign({}, tr, { base: mapY(tr.base), moves: (tr.moves || []).map((m) => [m[0], m[1], mapY(m[2]), m[3]]) }); }
  if ($('endCard')) $('endCard').style.left = HW + 'px';
  TRK = tracks;
  SHOTS = OUTRO_START === null ? shots : [...shots.filter(s => s[0] < OUTRO_START), [OUTRO_START, 0, 0, 'map']]; LEAD = lead;
  window.__seek = (t) => {
    init();
    const c = camAt(t);
    page.style.transform = `translate(${(HW - c.x * c.z).toFixed(2)}px, ${(HH - c.y * c.z).toFixed(2)}px) scale(${c.z.toFixed(4)})`;
    const blur = Math.min(4, Math.abs(c.vy * c.z) / 30 * 0.12) / c.z;      // vertical motion blur while flying
    if (blur > 0.35) { $('vblurSd').setAttribute('stdDeviation', `0 ${blur.toFixed(2)}`); page.style.filter = 'url(#vblur)'; } else page.style.filter = 'none';
    highlights(t);
    { const fo = FOCUS[Math.min(FOCUS.length - 1, Math.round(t * 120))];
      [...page.children].forEach((el, b) => { const o = BLOCK_T[b], lit = o ? pr(t, o.s - 0.2, 0.25) * (1 - pr(t, o.e + 0.15, 0.3)) : 0;
        const op = 1 - 0.62 * clamp(fo) * (1 - lit); el.style.opacity = op < 0.999 ? op.toFixed(3) : ''; }); }
    $('progressBar').style.width = (FW * clamp((t - W[0].s) / (END - W[0].s))) + 'px';
    for (const id in tracks) apply($(id), tracks[id], t);
    frame(t, c);
    { const dim = $('dim'); if (dim && !window.__dimByScene) {   // the page steps back (dim + blur below the reading band) while a pop-out is up
        let m = 0; document.querySelectorAll('.pop').forEach((e) => (m = Math.max(m, +(e.style.opacity || 0)))); dim.style.opacity = (CARDMODE ? 0 : 0.55 * m).toFixed(3); } }   // 16:9: no veil, the whole article stays visible
    if (OUTLINE) {
      let m = 0; document.querySelectorAll('.pop').forEach((e) => (m = Math.max(m, +(e.style.opacity || 0))));
      const end = OUTRO_START ?? END + 0.4;
      OUTLINE.style.opacity = (pr(t, 0.2, 0.8) * (1 - pr(t, end - 0.5, 0.6)) * (1 - m) * (1 - clamp((c.z - 1.03) / 0.12))).toFixed(3);
      OUTLINE.style.transform = `translateY(calc(-50% + ${(24 * m).toFixed(1)}px))`;
      const aw = activeWord(t), blk = t < W[0].s ? -1 : PW[MAP[aw]] ? PW[MAP[aw]].b : -1;
      let cur = -1; SECS.forEach((x, k) => { if (x.b <= blk) cur = k; });
      if (OUT_N < SECS.length) OUTLINE._show(clamp(cur - 1, 0, SECS.length - OUT_N), OUT_N);   // keep one done section above the current one
      SECS.forEach((x, k) => { x.el.classList.toggle('now', k === cur); x.el.classList.toggle('done', k < cur && x.read);
        x.bar.style.width = (100 * (k < cur ? 1 : k === cur && x.read ? clamp((t - x.s) / Math.max(0.5, x.e - x.s)) : 0)).toFixed(1) + '%'; });
    }
    $('fade').style.opacity = pr(t, DUR - 0.9, 0.9, 'inOutCubic');
  };
  window.__init = init; window.__ready = true;
}

window.FLY = { FW, FH, ASPECT: META.aspect || '9:16', W, P, pr, vis, rng, clamp, lerp, E, $, END, ARTICLE_END, OUTRO_START, DUR, LIS, IMG, PW, MAP, SENT, UNMAPPED, pop, endCardTrack, run };
})();
