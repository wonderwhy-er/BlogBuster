// wordreel runtime: deterministic, seekable. Every visual state is a pure function of t.
// Spec: ../SPEC.md (measured from @speedy_devv reels).
(function () {
  const E = {
    linear: (p) => p,
    outCubic: (p) => 1 - Math.pow(1 - p, 3),
    outQuint: (p) => 1 - Math.pow(1 - p, 5),
    outExpo: (p) => (p >= 1 ? 1 : 1 - Math.pow(2, -10 * p)),
    inOutCubic: (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2),
    outBack: (p) => { const c1 = 1.4, c3 = c1 + 1; return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2); },
    inCubic: (p) => p * p * p,
  };
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, p) => a + (b - a) * p;
  const prog = (t, start, dur, ease = 'outCubic') => E[ease](clamp((t - start) / dur));

  // A track: base props + ordered moves [start, dur, props, ease]. Unspecified props hold.
  const DEF = { x: 0, y: 0, s: 1, r: 0, o: 1, b: 0 };
  function sample(track, t) {
    let cur = Object.assign({}, DEF, track.base);
    for (const [st, du, to, ez] of track.moves) {
      if (t <= st) break;
      const p = E[ez || 'outCubic'](clamp((t - st) / du));
      const next = Object.assign({}, cur);
      for (const k in to) next[k] = lerp(cur[k], to[k], p);
      cur = p >= 1 ? Object.assign({}, cur, to) : next;
    }
    return cur;
  }
  // Apply with automatic motion blur from velocity (his entries/moves blur while travelling).
  function apply(el, track, t, opts = {}) {
    const a = sample(track, t), z = sample(track, t - 1 / 60);
    const v = Math.hypot(a.x - z.x, a.y - z.y) + Math.abs(a.s - z.s) * (opts.size || 400) * 0.5;
    const mb = opts.noMotionBlur ? 0 : Math.min(6, v * 0.14);
    el.style.transform = `translate(-50%,-50%) translate(${a.x}px,${a.y}px) scale(${a.s}) rotate(${a.r}deg)`;
    el.style.opacity = a.o;
    const blur = a.b + mb;
    el.style.filter = (blur > 0.15 ? `blur(${blur.toFixed(2)}px)` : 'none') + (opts.extraFilter ? ' ' + opts.extraFilter : '');
    el.style.visibility = a.o < 0.004 ? 'hidden' : 'visible';
    return a;
  }
  // Standard entry/exit moves (SPEC §7).
  // enter(t0, from, to): from = offset start state, to = resting state (defaults to y 0, s 1)
  const enter = (t0, from = {}, to = {}) => [[t0, 0.001, Object.assign({ o: 0, b: 16, y: 160 }, from), 'linear'], [t0 + 0.001, 0.28, Object.assign({ o: 1, b: 0, y: 0, s: 1 }, to), 'outQuint']];
  const exit = (t0, extra = {}) => [[t0, 0.2, Object.assign({ o: 0, b: 12 }, extra), 'outCubic']];

  // ---------- captions (SPEC §5) ----------
  // lines: [{words:[{w,s,key?}], start}], rendered into #caption
  function Captions(root, lines) {
    this.root = root; this.lines = lines; this.cache = new Map(); window.__lines = lines; // render.mjs --qa reads this
  }
  Captions.prototype.build = function (i) {
    if (this.cache.has(i)) return this.cache.get(i);
    const line = this.lines[i];
    const box = document.createElement('div'); box.className = 'cap-line';
    const spans = line.words.map((w) => { const s = document.createElement('span'); s.className = 'w'; s.textContent = w.w; box.appendChild(s); box.appendChild(document.createTextNode(' ')); return s; });
    const sel = document.createElement('div'); sel.className = 'sel'; sel.innerHTML = '<i class="h tl"></i><i class="h br"></i>';
    box.appendChild(sel);
    const o = { box, spans, sel }; this.cache.set(i, o); return o;
  };
  Captions.prototype.seek = function (t) {
    let li = -1; for (let i = 0; i < this.lines.length; i++) if (t >= this.lines[i].start) li = i;
    if (li < 0) { this.root.replaceChildren(); return; }
    const { box, spans, sel } = this.build(li);
    if (this.root.firstChild !== box) this.root.replaceChildren(box);
    const words = this.lines[li].words;
    let latest = -1; words.forEach((w, k) => { if (t >= w.s) latest = k; });
    let keyIdx = -1;
    words.forEach((w, k) => {
      const sp = spans[k];
      if (t < w.s) { sp.style.opacity = 0; sp.style.filter = 'none'; return; }
      const p = clamp((t - w.s) / 0.1);
      sp.style.opacity = p; sp.style.filter = p < 1 ? `blur(${(8 * (1 - p)).toFixed(2)}px)` : 'none';
      const on = k === latest || w.key; // keyword stays white bold
      sp.classList.toggle('on', on);
      if (w.key) keyIdx = k;
    });
    if (keyIdx >= 0 && t >= words[keyIdx].s + 0.07) {
      const sp = spans[keyIdx];
      const p = prog(t, words[keyIdx].s + 0.07, 0.08, 'outCubic');
      sel.style.display = 'block';
      sel.style.left = sp.offsetLeft - 8 + 'px'; sel.style.top = sp.offsetTop + 4 + 'px';
      sel.style.width = sp.offsetWidth + 16 + 'px'; sel.style.height = sp.offsetHeight - 6 + 'px';
      sel.style.opacity = p; sel.style.transform = `scale(${lerp(0.94, 1, p)})`;
    } else sel.style.display = 'none';
  };

  // Group timed words into caption lines. spec: [[firstWordIndex, keywordWordIndex|null], ...]
  // merge: {index: replacementText, mergeNext: n} lets "thirty percent" read as "30%".
  function buildLines(words, breaks, opts = {}) {
    const tok = words.map((w, i) => ({ w: w.w, s: w.s, i }));
    (opts.merge || []).forEach(({ at, n, text }) => { tok[at].w = text; for (let k = 1; k < n; k++) tok[at + k].skip = true; });
    return breaks.map(([from, key], li) => {
      const to = li + 1 < breaks.length ? breaks[li + 1][0] : tok.length;
      const ws = tok.slice(from, to).filter((x) => !x.skip).map((x) => ({ w: x.w, s: x.s, key: x.i === key }));
      return { start: ws[0].s, words: ws };
    });
  }

  // Find a phrase in the word list -> index of its first word. nth = which occurrence (0-based).
  const norm = (w) => w.toLowerCase().replace(/[^a-z0-9.%]/g, '').replace(/\.$/, '');
  function finder(words) {
    const N = words.map((w) => norm(w.w));
    return (phrase, nth = 0, from = 0) => {
      const p = phrase.split(/\s+/).map(norm); let hit = -1, k = 0;
      for (let i = from; i <= N.length - p.length; i++) if (p.every((x, j) => N[i + j] === x)) { if (k++ === nth) { hit = i; break; } }
      if (hit < 0) throw new Error('phrase not found: ' + phrase + ' #' + nth);
      return hit;
    };
  }
  // Auto caption lines (SPEC §5): break on sentence/clause punctuation or at `max` words; keyword = first word
  // matching `keys` (regex or list), else the longest word of 6+ letters, else none.
  function autoLines(words, opts = {}) {
    const max = opts.max || 4, keys = opts.keys, breakBefore = new Set((opts.breakBefore || []).map(norm));
    const isKey = (w) => keys instanceof RegExp ? keys.test(w) : Array.isArray(keys) ? keys.map(norm).includes(norm(w)) : false;
    const breaks = []; let start = 0;
    const flush = (end) => { if (end <= start) return; const idx = [...Array(end - start).keys()].map((k) => start + k);
      let key = idx.find((i) => isKey(words[i].w)); if (key === undefined) { const long = idx.filter((i) => norm(words[i].w).length >= 6).sort((a, b) => norm(words[b].w).length - norm(words[a].w).length); key = long.length ? long[0] : null; }
      breaks.push([start, key]); start = end; };
    words.forEach((w, i) => { if (i > start && breakBefore.has(norm(w.w))) flush(i);
      const n = i - start + 1; if (/[.?!]$/.test(w.w) || (/,$/.test(w.w) && n >= 2) || n >= max) flush(i + 1); });
    flush(words.length);
    return buildLines(words, breaks, opts);
  }

  window.WR = { finder, autoLines, E, clamp, lerp, prog, sample, apply, enter, exit, Captions, buildLines };
})();
