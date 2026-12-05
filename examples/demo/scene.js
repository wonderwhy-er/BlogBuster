(function () {
const { P, END, OUTRO_START, $, pop, endCardTrack, run, pr } = FLY;
const B = { camera: P('A virtual camera'), diagram: P('A diagram appears'), result: P('The result is') };
const SH = [[0, 1.05, 700], [B.camera, 1.06, 500], [B.result, 1.15, 700], [OUTRO_START ?? END + .4, 0, 0, 'map']];
const TR = {popExample: {base:{y:400,o:0}, moves:pop(B.camera,B.result-.2)}, endCard:endCardTrack()};
function frame(t) {
  const a=pr(t,B.diagram,.45);
  $('popExample').querySelector('.pl').textContent='FROM TEXT TO VIDEO';
  $('popExample').querySelector('.ill').textContent='A code-drawn illustration';
  $('popExampleSvg').innerHTML = `<g font-family="Arial" font-size="29" text-anchor="middle" fill="#f6eedd">
  <rect x="10" y="75" width="250" height="130" rx="18" fill="#24443a" stroke="#f6eedd"/>
  <text x="135" y="145">ARTICLE</text>
  <path d="M260 140H310" stroke="#f0b44a" stroke-width="4"/>
  <rect x="310" y="75" width="250" height="130" rx="18" fill="#24443a" stroke="#f0b44a"/>
  <text x="435" y="145">CAMERA</text>
  <g opacity="${a}"><path d="M560 140H610" stroke="#f0b44a" stroke-width="4"/>
  <rect x="610" y="75" width="250" height="130" rx="18" fill="#24443a" stroke="#8fd1ae"/>
  <text x="735" y="145">VIDEO</text></g></g>`;
}
run({shots:SH,tracks:TR,frame});
})();
