// wordreel kit: reusable scene parts (pair with components.css). Load after runtime.js.
// Everything is drawn in code. Real photos only for real people and source documents.
(function () {
  const { clamp, lerp, prog } = WR;
  const $ = (id) => document.getElementById(id);
  const fmt = (n) => n.toLocaleString('en-US');

  // Footnotes (SPEC §4): [[time, text], ...]; crossfade 200 ms, one visible at a time.
  function footnotes(FEET, top = 1585) {
    const root = document.createElement('div'); document.getElementById('stage').appendChild(root);
    FEET.forEach(([, txt]) => { const d = document.createElement('div'); d.className = 'foot'; d.style.top = top + 'px'; d.textContent = txt; root.appendChild(d); });
    return (t) => [...root.children].forEach((d, i) => { const a = FEET[i][0], b = i + 1 < FEET.length ? FEET[i + 1][0] : 1e9; d.style.opacity = Math.min(prog(t, a, 0.2), 1 - prog(t, b - 0.1, 0.2)); });
  }

  // SVG snippets for the #lines overlay
  const svg = {
    lead: (x1, y1, x2, y2, p, dot = true) => p <= 0 ? '' : `<line x1="${x1}" y1="${y1}" x2="${lerp(x1, x2, p)}" y2="${lerp(y1, y2, p)}"/>` + (dot && p > 0.9 ? `<circle cx="${x2}" cy="${y2}" r="7"/>` : ''),
    // Figma-style selection box (his keyword look) around any rect
    select: (x, y, w, h, o = 1) => `<g opacity="${o}"><rect x="${x}" y="${y}" width="${w}" height="${h}" style="fill:none;stroke:#2f78f2;stroke-width:3"/><circle cx="${x}" cy="${y}" r="11" style="fill:#2f78f2;stroke:#fff;stroke-width:3"/><circle cx="${x + w}" cy="${y + h}" r="11" style="fill:#2f78f2;stroke:#fff;stroke-width:3"/></g>`,
    ring: (x, y, r, col = '#2f78f2', w = 3, o = 1) => `<circle cx="${x}" cy="${y}" r="${r}" opacity="${o}" style="fill:none;stroke:${col};stroke-width:${w}"/>`,
    arrowAxis: (x1, y1, x2, y2, p) => { if (p <= 0) return ''; const x = lerp(x1, x2, p), y = lerp(y1, y2, p); const ang = Math.atan2(y2 - y1, x2 - x1);
      const h = (a) => `${x - 14 * Math.cos(ang + a)} ${y - 14 * Math.sin(ang + a)}`;
      return `<line class="ax" x1="${x1}" y1="${y1}" x2="${x}" y2="${y}"/>` + (p > 0.95 ? `<path class="ax" d="M ${h(0.5)} L ${x} ${y} L ${h(-0.5)}"/>` : ''); },
    strike: (x0, x1, y, p, col = '#ff453a') => p <= 0 ? '' : `<line x1="${lerp((x0 + x1) / 2, x0, p)}" y1="${y}" x2="${lerp((x0 + x1) / 2, x1, p)}" y2="${y}" style="stroke:${col};stroke-width:6"/><circle cx="${(x0 + x1) / 2}" cy="${y}" r="${46 * p}" style="fill:${col};stroke:none"/><path d="M ${(x0 + x1) / 2 - 18 * p} ${y - 18 * p} L ${(x0 + x1) / 2 + 18 * p} ${y + 18 * p} M ${(x0 + x1) / 2 + 18 * p} ${y - 18 * p} L ${(x0 + x1) / 2 - 18 * p} ${y + 18 * p}" style="stroke:#fff;stroke-width:7;stroke-linecap:round"/>`,
  };

  // Animated wave path: kind 'm' smooth (music/signal), 'n' jagged (noise)
  function wavePath(x0, x1, y, t, kind) {
    let d = ''; const a = Math.min(x0, x1), b = Math.max(x0, x1);
    for (let x = a; x <= b; x += 6) { const u = (x - a) / (b - a);
      const v = kind === 'm' ? Math.sin(x * 0.045 - t * 9) * 34 + Math.sin(x * 0.11 - t * 14) * 10 : (Math.sin(x * 1.7 + t * 31) * Math.sin(x * 0.37 - t * 7) + Math.sin(x * 2.9 - t * 23) * 0.6) * 22;
      d += (d ? 'L' : 'M') + x.toFixed(1) + ' ' + (y + v * Math.sin(u * Math.PI) ** 0.6).toFixed(1); }
    return d;
  }

  // Deterministic cover art / brand tile (CSS background) for fictional items
  const cover = (i) => { const h = (i * 47 + 200) % 360, h2 = (h + 140) % 360, x = 20 + (i * 37) % 60, y = 20 + (i * 53) % 60;
    return `radial-gradient(circle at ${x}% ${y}%, hsla(${h2},90%,72%,.95) 0 17%, transparent 18%), radial-gradient(circle at ${100 - x}% ${100 - y}%, hsla(${h},80%,85%,.35) 0 30%, transparent 31%), linear-gradient(135deg, hsl(${h},70%,48%), hsl(${(h + 50) % 360},75%,18%))`; };

  // Live counter text: value eased between a and b over [t0, t0+d]
  const count = (t, t0, d, a, b, f = (v) => fmt(Math.round(v))) => f(lerp(a, b, prog(t, t0, d, 'outCubic')));

  // Phone markup (iPhone 15 Pro look). Put screen content in `inner`. Style: components.css .phone
  const phoneHTML = (id, inner) => `<div id="${id}" class="abs phone">
    <i class="btn" style="left:-4px;top:170px;height:42px"></i><i class="btn" style="left:-4px;top:240px;height:76px"></i><i class="btn" style="left:-4px;top:330px;height:76px"></i><i class="btn" style="right:-4px;top:260px;height:120px"></i>
    <div class="bezel"><div class="screen"><div class="island"></div>
      <div class="sb"><span>9:41</span><span class="ic">
        <svg width="30" height="20" viewBox="0 0 30 20"><rect x="0" y="13" width="5" height="7" rx="1.5" fill="#fff"/><rect x="8" y="9" width="5" height="11" rx="1.5" fill="#fff"/><rect x="16" y="5" width="5" height="15" rx="1.5" fill="#fff"/><rect x="24" y="0" width="5" height="20" rx="1.5" fill="#fff"/></svg>
        <svg width="26" height="20" viewBox="0 0 26 20"><path d="M13 18.5l3.6-4.2a5.4 5.4 0 00-7.2 0z" fill="#fff"/><path d="M5.6 10.4a10.9 10.9 0 0114.8 0l-2 2.3a7.9 7.9 0 00-10.8 0z" fill="#fff"/><path d="M1.6 5.9a16.6 16.6 0 0122.8 0l-2 2.3a13.6 13.6 0 00-18.8 0z" fill="#fff"/></svg>
        <svg width="40" height="20" viewBox="0 0 40 20"><rect x="1" y="2" width="33" height="16" rx="5" fill="none" stroke="rgba(255,255,255,.5)" stroke-width="2"/><rect x="4" y="5" width="24" height="10" rx="2.5" fill="#fff"/><rect x="36" y="7" width="3" height="6" rx="1.5" fill="rgba(255,255,255,.5)"/></svg>
      </span></div>${inner}</div></div></div>`;

  window.KIT = { $, fmt, footnotes, svg, wavePath, cover, count, phoneHTML };
})();
