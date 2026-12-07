/* Scene for one article. Write the beat sheet here first: narration sentence → camera shot → pop-out.
   FLY (engine/flyover.js) already typesets page.js, aligns the narration to it, highlights words and flies the camera.
   You only decide: beats (by phrase), camera shots, pop-outs. Every visual lands on a phrase, never on typed seconds. */
(function () {
const { P, pr, vis, lerp, clamp, END, OUTRO_START, $, pop, endCardTrack, run } = FLY;

// 1. beats: the word each change lands on (P('phrase', n) = onset of the n-th occurrence)
const B = {
  first: FLY.W[0].s,
  // example: idea: P('the key phrase'),
};

// 2. camera shots: [from, zoom, screen y of the reading line (≈500 when a pop-out is below, 700–760 otherwise)]
//    Zoom is capped so the block being read always fits on screen; ask for ≥ 1.2 on a punchline and the rest of the page dims.
//    [from, zoom, y, {img: 'name'}] frames a page image; [END + 0.4, 0, 0, 'map'] pulls out to the whole article.
const SH = [
  [0, 1.0, 0, 'top'],   // first frame: the page from its top edge (headline whole, nothing sliced); keep it through the hook
  // [B.idea, 1.1, 500],
  [OUTRO_START ?? END + 0.4, 0, 0, 'map'],
];

// End all pop-outs before OUTRO_START (if set), so the end card is unobstructed.
// 3. pop-outs: element id → track (FLY.pop(in, out) = rise below the reading line, then fade + blur out)
const TR = {
  popExample: { base: { y: 400, o: 0 }, moves: [] /* pop(B.idea, B.next) */ },
  endCard: endCardTrack(),
};

// 4. per-frame drawing for pop-out contents (SVG strings, counters, ticks). Pure function of t.
function frame(t) {
  // $('popExampleSvg').innerHTML = `<text x="0" y="40" style="font-size:28px;fill:#f6eedd">${...}</text>`;
}

// 5. sound cues (only used when the micro-effects mix is chosen; harmless otherwise). Times in seconds, from beats.
//    node tools/render.mjs --events  ->  python3 tools/sound/design.py  (see references/sound-design.md for the palette)
window.__sfx = {
  pops: [],        // a pop-out card arrives (use the same time as its pop(in, ...))
  fills: [],       // [start, duration] a bar or progress fills
  nodes: [],       // a node / box / chip appears in a diagram
  steps: [],       // a numbered step or list item lights up
  counters: [],    // [start, duration, value] a number rolls up
  ticks: [],       // checkmarks appearing (a gesture: many small clicks)
  arc: [],         // a connecting arrow or line draws
  strips: [],      // a row of frames/items lights up
  question: [],    // an open question / mystery appears
  punch: [],       // emotional beats: the music dips before these (BED_DIPS) — no sound of their own
  end: [OUTRO_START ?? END + 0.4],
  quiet: [OUTRO_START ?? END],
};
run({ shots: SH, tracks: TR, frame });
})();
