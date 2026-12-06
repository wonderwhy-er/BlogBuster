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
    el.innerHTML = `<img src="assets/${a}.png" style="height:${Math.round(1080 * ratio)}px">${c ? `<figcaption>${esc(c)}</figcaption>` : ''}`; }
  else if (type === 'byline') { el = document.createElement('div'); el.className = 'b-byline'; el.innerHTML = `<img src="${META.avatar}"><span>${esc(a)}</span>`; }
  else {
    el = document.createElement('div'); el.className = 'b-' + type;
    el.innerHTML = (type === 'li' ? '<i class="chk"></i>' : '') + a.replace(/\u00a0/g, ' ').split(' ').map((w) => `<span class="w">${esc(w)} </span>`).join('');
    el.querySelectorAll('.w').forEach((sp) => PW.push({ el: sp, n: nrm(sp.textContent), b: bi }));
    if (type === 'li') LIS.push(el);
  }
  page.appendChild(el);
});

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
let inited = false, PAGE_H = 0, CAM = null, FOCUS = null, SHOTS = [], LEAD = 0.4;
const GEO = [], BLK = {}, BLOCK_T = {};
function activeWord(t) { let a = -1; for (let i = 0; i < W.length; i++) { if (W[i].s > t) break; if (MAP[i] >= 0) a = i; } if (a < 0) a = MAP.findIndex((m) => m >= 0); return a; }
function camTarget(t0) {
  const t = t0 + LEAD; let sh = SHOTS[0]; for (const s of SHOTS) if (t >= s[0]) sh = s;
  if (sh[3] === 'map') { const z = Math.min(0.92, 1780 / PAGE_H); return { x: 540, y: PAGE_H / 2, z }; }
  const z = sh[1];
  if (sh[3] && sh[3].img) { const f = page.querySelector(`figure[data-img="${sh[3].img}"]`); return { x: 540, y: f.offsetTop + f.offsetHeight / 2 - (sh[2] - 960) / z, z }; }
  // never crop the block being read: zoom is capped so the whole paragraph/heading fits, centred on it.
  // Shots that ask for more (≥ 1.2) get their emphasis from dimming the rest of the page instead (FOCUS).
  const m = MAP[activeWord(t)], g = GEO[m], bl = BLK[PW[m].b], fit = 1080 / (bl.x1 - bl.x0 + 90);
  const zz = Math.min(z, Math.max(1, fit));
  let y = g.y - (sh[2] - 960) / zz, x = 540;
  if (zz > 1.001) { const half = 540 / zz; x = clamp((bl.x0 + bl.x1) / 2, half, 1080 - half); }
  return { x, y: Math.max(y, 960 / zz - 30), z: zz };
}
function init() {
  if (inited) return; inited = true;
  page.style.transform = 'none';
  const r0 = page.getBoundingClientRect();
  PW.forEach((w, k) => { const r = w.el.getBoundingClientRect(); GEO[k] = { x: r.left + r.width / 2 - r0.left, y: r.top + r.height / 2 - r0.top };
    const b = BLK[w.b] || (BLK[w.b] = { x0: 1e9, x1: -1e9 }); b.x0 = Math.min(b.x0, r.left - r0.left); b.x1 = Math.max(b.x1, r.right - r0.left); });
  MAP.forEach((m, i) => { if (m < 0) return; const b = PW[m].b, o = BLOCK_T[b] || (BLOCK_T[b] = { s: 1e9, e: 0 }); o.s = Math.min(o.s, W[i].s); o.e = Math.max(o.e, W[i].e); });
  PAGE_H = page.offsetHeight;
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
  SHOTS = OUTRO_START === null ? shots : [...shots.filter(s => s[0] < OUTRO_START), [OUTRO_START, 0, 0, 'map']]; LEAD = lead;
  window.__seek = (t) => {
    init();
    const c = camAt(t);
    page.style.transform = `translate(${(540 - c.x * c.z).toFixed(2)}px, ${(960 - c.y * c.z).toFixed(2)}px) scale(${c.z.toFixed(4)})`;
    const blur = Math.min(4, Math.abs(c.vy * c.z) / 30 * 0.12) / c.z;      // vertical motion blur while flying
    if (blur > 0.35) { $('vblurSd').setAttribute('stdDeviation', `0 ${blur.toFixed(2)}`); page.style.filter = 'url(#vblur)'; } else page.style.filter = 'none';
    highlights(t);
    { const fo = FOCUS[Math.min(FOCUS.length - 1, Math.round(t * 120))];
      [...page.children].forEach((el, b) => { const o = BLOCK_T[b], lit = o ? pr(t, o.s - 0.2, 0.25) * (1 - pr(t, o.e + 0.15, 0.3)) : 0;
        const op = 1 - 0.62 * clamp(fo) * (1 - lit); el.style.opacity = op < 0.999 ? op.toFixed(3) : ''; }); }
    $('progressBar').style.width = (1080 * clamp((t - W[0].s) / (END - W[0].s))) + 'px';
    for (const id in tracks) apply($(id), tracks[id], t);
    frame(t, c);
    { const dim = $('dim'); if (dim && !window.__dimByScene) {   // the page steps back (dim + blur below the reading band) while a pop-out is up
        let m = 0; document.querySelectorAll('.pop').forEach((e) => (m = Math.max(m, +(e.style.opacity || 0)))); dim.style.opacity = (0.55 * m).toFixed(3); } }
    $('fade').style.opacity = pr(t, DUR - 0.9, 0.9, 'inOutCubic');
  };
  window.__init = init; window.__ready = true;
}

window.FLY = { W, P, pr, vis, rng, clamp, lerp, E, $, END, ARTICLE_END, OUTRO_START, DUR, LIS, IMG, PW, MAP, SENT, UNMAPPED, pop, endCardTrack, run };
})();
