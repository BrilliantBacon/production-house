// shapes.js: the scene's shapes, written down instead of painted. FOR MEASURING ONLY: no page loads this file by itself;
// render.mjs --pops puts it into pages of its own (src/prod/filmcheck.py), after the scene. A film is never drawn by such a page.
//
// Why: a frame is a pure function of its time, so what jumps can be found exactly, where it is made, without looking at a
// single picture: a studio's animator looks for a pop in the curves, not on the screen. Between two pictures of the film
// every shape goes some way. A move gets shorter and shorter when the two times come closer; a jump stays as long as it is.
//
//   SH.at(t)                  the shapes at t: [{ who (the actors' names), kind, col, op, P (px of the frame), x0 … y1, size }]
//   SH.scan(from, to, fps)    the pictures from … to - 1 of one shot, each against the one before it: { pops, moves, cams, live, fast, hands, strips }
//   SH.cam(t, places)         where the camera stands at t, and in which place: [t, x, y, zoom, place]
//   SH.who(t)                 who is in the picture at t: { every actor and every part with a name: [px, box, { colour: px }] }
//   SH.seen(a, b)             two drawings, at a and at b, compared: what a viewer sees of it (this one paints)
// The hand-drawn line's wobble is held in all of them: it is meant, and it would hide everything.
(() => {
  const SH = window.SH = {}, { abs, min, max, hypot, sqrt, round, floor, ceil } = Math;
  const SMALL = 60;                       // px of the frame, at full strength: what is smaller is not seen
  const LEAST = 30;                       // what is smaller than this is not even written down (a shape that grows is noted before it counts)
  const THIN = 3.5;                       // px: thinner than this on the average is a line
  const STEP = 5;                         // px: a shape that goes less far from one picture to the next is not asked about
  let list = null, held = null, trace = null;

  const world = window.drawWorld;
  window.drawWorld = function (t) { if (held !== null) { BOILN = held; boilSeed('frame'); } return world.call(this, t); };

  // ---------- writing down ----------
  // Q: the points in the px of whoever painted them, m: the way from there to the px of the frame. size: how many px of the
  // frame it covers, times how strong it is: what a viewer can see of it at most
  let who = '', whoN = -1, whoL = null, whoF = null, scenery = false;
  const named = () => { const n = ACTORS.length, l = ACTORS[n - 1], f = ACTORS[0]; if (n !== whoN || l !== whoL || f !== whoF) { who = ACTORS.join('>'); whoN = n; whoL = l; whoF = f; scenery = !!SH.places && !ACTORS.some(a => !SH.places.includes(a.split('.')[0])); } return who; };
  const idle = () => { named(); return scenery; };       // when the places are named, only what another actor paints is asked about
  function note(kind, Q, m, col, op, line) {
    const n = Q.length >> 1; if (n < 2 || !(op > 4)) return;
    const [a, b, c, d, e, f] = m; let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, area = 0, way = 0, u = Q[2 * n - 2] * a + Q[2 * n - 1] * c + e, v = Q[2 * n - 2] * b + Q[2 * n - 1] * d + f;
    for (let i = 0; i < n; i++) {
      const p = Q[2 * i], q = Q[2 * i + 1], x = p * a + q * c + e, y = p * b + q * d + f;
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      area += u * y - x * v; if (i && line) way += hypot(x - u, y - v); u = x; v = y;
    }
    if (!(x1 >= 0 && y1 >= 0 && x0 <= W && y0 <= H)) return;                   // outside the frame (or no number)
    const inside = (min(x1, W) - max(x0, 0) + 1) * (min(y1, H) - max(y0, 0) + 1) / ((x1 - x0 + 1) * (y1 - y0 + 1)), size = (line ? way * line : abs(area) / 2) * min(1, inside) * op / 255;
    if (size < LEAST) return;
    if (kind.startsWith('destination') || (kind === 'drawn' && 255 * size / op / inside < THIN * hypot(x1 - x0, y1 - y0))) return;       // a mask; a thin mark of the browser's brush: rain, spray, the pen's lines on walls
    const P = new Float32Array(2 * n); for (let i = 0; i < 2 * n; i += 2) { P[i] = Q[i] * a + Q[i + 1] * c + e; P[i + 1] = Q[i] * b + Q[i + 1] * d + f; }
    const s = { who: named(), kind, col, op, P, x0, y0, x1, y1, size, key: '' };
    if (trace && trace.has(list.length)) s.stack = new Error().stack;
    list.push(s);
  }
  // p5's px (whatever push, translate, scale are open) as px of the frame
  const way5 = () => { const at = (x, y) => { push(); translate(x, y); const p = new brush.Position(0, 0); pop(); return [p.mx + W / 2, p.my + H / 2]; }, o = at(0, 0), a = at(1000, 0), b = at(0, 1000);
    return [(a[0] - o[0]) / 1000, (a[1] - o[1]) / 1000, (b[0] - o[0]) / 1000, (b[1] - o[1]) / 1000, o[0], o[1]]; };
  const flat = pts => { const Q = new Float32Array(pts.length * 2); for (let i = 0; i < pts.length; i++) { Q[2 * i] = pts[i][0]; Q[2 * i + 1] = pts[i][1]; } return Q; };
  const scaleOf = m => sqrt(abs(m[0] * m[3] - m[1] * m[2]));

  // ---------- the engine's own brush, p5's, and the browser's ----------
  const instead = (where, name, fn) => { const was = where[name]; if (typeof was !== 'function') return; where[name] = function (...a) { return list ? fn.apply(this, a) : was.apply(this, a); }; };
  instead(window, 'paint', (pts, o = {}) => {
    if (idle()) return;
    const m = way5(), P = flat(pts);
    if (o.wash || o.fill) note('shape', P, m, o.wash || o.fill, o.wash ? o.washOp ?? 255 : o.fillOp ?? 170);
    else if (o.ink !== null) note('line', P, m, o.ink || PAL.ink, 255, 5 * (o.sw ?? 1) * scaleOf(m));
  });
  // whoever asks whether the brush would lose his line (a kit that draws its own, long ones) hears no: here it is written down, and the
  // brush that core.js would try it with is the one below, which draws nothing and gives nothing back
  instead(window, 'curveLost', () => false);
  instead(window, 'inkLine', (pts, sw = 1, col = PAL.ink) => { if (idle()) return; const m = way5(); note('line', flat(pts), m, col, 255, 5 * sw * scaleOf(m)); });
  instead(window, 'glow', (x, y, r, col = '#FFC766', a = 1) => { if (a > 0 && r >= 1 && !idle()) note('glow', new Float32Array([x - r / 2, y, x, y - r / 2, x + r / 2, y, x, y + r / 2]), way5(), col, 100 * min(1, a)); });
  instead(window, 'flushBrush', () => {});
  let tone = 255, paintCol = '', paintOp = 255, run = null;
  const lastOf = a => a.length === 4 ? a[3] : a.length === 2 ? a[1] : 255;
  instead(window, 'tint', (...a) => { tone = lastOf(a); });
  instead(window, 'noTint', () => { tone = 255; });
  instead(window, 'fill', (...a) => { paintCol = a.slice(0, a.length === 4 ? 3 : 1).join(); paintOp = lastOf(a); });
  instead(window, 'noFill', () => { paintOp = 0; });
  instead(window, 'image', (g, x = 0, y = 0, w = g.width, h = g.height) => idle() || note('image', new Float32Array([x, y, x + w, y, x + w, y + h, x, y + h]), way5(), 'image', tone));
  instead(window, 'beginShape', () => { run = []; });
  instead(window, 'vertex', (x, y) => { if (run) run.push(x, y); });
  instead(window, 'endShape', () => { if (run && run.length > 4 && !idle()) note('p5', run, way5(), paintCol, paintOp); run = null; });
  instead(window, 'rect', (x, y, w, h = w) => idle() || note('p5', [x, y, x + w, y, x + w, y + h, x, y + h], way5(), paintCol, paintOp));
  const round5 = (x, y, w, h = w) => { if (idle()) return; const Q = []; for (let i = 0; i < 12; i++) Q.push(x + w / 2 * Math.cos(i * TAU / 12), y + h / 2 * Math.sin(i * TAU / 12)); note('p5', Q, way5(), paintCol, paintOp); };
  instead(window, 'ellipse', round5); instead(window, 'circle', round5);
  for (const f of ['line', 'triangle', 'quad', 'background', 'clear', 'blendMode', 'stroke', 'noStroke', 'strokeWeight', 'flushLetters']) instead(window, f, () => {});
  // a kit that calls the brush itself (brush.set, beginShape, vertex, endShape, polygon, spline)
  let ink = ['', 1], wash = null, path = null;
  const B = (name, fn) => { try { instead(brush, name, fn); } catch (e) { SH.brushClosed = true; } };
  B('set', (name, col, w = 1) => { ink = [String(col), w]; }); B('wash', (col, op = 255) => { wash = [String(col), op]; }); B('noWash', () => { wash = null; });
  for (const f of ['fill', 'noFill', 'hatch', 'noHatch', 'hatchStyle', 'noStroke', 'fillBleed', 'fillTexture', 'stroke']) B(f, () => {});
  const brushed = Q => { if (idle()) return; const m = way5(); if (wash) note('shape', Q, m, ...wash); else note('line', Q, m, ink[0], 255, 5 * ink[1] * scaleOf(m)); };
  B('beginShape', () => { path = []; }); B('vertex', (x, y) => { if (path) path.push(x, y); }); B('endShape', () => { if (path && path.length > 3) brushed(path); path = null; });
  B('polygon', pts => brushed(flat(pts))); B('spline', pts => brushed(flat(pts))); B('line', (x0, y0, x1, y1) => brushed([x0, y0, x1, y1]));

  // the browser's brush, on whatever surface: its px are the frame's when the surface is as big as the frame
  const C = window.CanvasRenderingContext2D ? CanvasRenderingContext2D.prototype : {}, form = C.getTransform;       // (the tests' browser has none)
  const now = c => { const m = form.call(c); return [m.a, m.b, m.c, m.d, m.e, m.f]; };
  const styles = new Map(), read = style => { if (typeof style !== 'string') return ['blend', 200]; let q = styles.get(style); if (!q) { const m = style.match(/^rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?\)$/); q = m ? [m.slice(1, 4).join(), 255 * (m[4] === undefined ? 1 : +m[4])] : [style, 255]; if (styles.size > 5000) styles.clear(); styles.set(style, q); } return q; };
  const mark = (c, Q, style, line) => { if (idle()) return; const [col, op] = read(style), m = c.__form || now(c), how = c.globalCompositeOperation; note(how === 'source-over' ? 'drawn' : how, Q, m, col, op * c.globalAlpha, line && line * scaleOf(m)); };
  const add = (c, ...q) => { (c.__path || (c.__path = [])).push(...q); };
  instead(C, 'beginPath', function () { this.__path = []; this.__form = now(this); });
  instead(C, 'moveTo', function (x, y) { add(this, x, y); }); instead(C, 'lineTo', function (x, y) { add(this, x, y); });
  instead(C, 'quadraticCurveTo', function (a, b, x, y) { const p = this.__path || [], n = p.length; if (n > 1) add(this, .25 * p[n - 2] + .5 * a + .25 * x, .25 * p[n - 1] + .5 * b + .25 * y); add(this, x, y); });
  instead(C, 'bezierCurveTo', function (a, b, c, d, x, y) { const p = this.__path || [], n = p.length; if (n > 1) add(this, .125 * p[n - 2] + .375 * a + .375 * c + .125 * x, .125 * p[n - 1] + .375 * b + .375 * d + .125 * y); add(this, x, y); });
  const arc = (c, x, y, rx, ry, rot, a0, a1) => { const co = Math.cos(rot), si = Math.sin(rot); for (let i = 0; i <= 10; i++) { const a = a0 + (a1 - a0) * i / 10, u = rx * Math.cos(a), v = ry * Math.sin(a); add(c, x + u * co - v * si, y + u * si + v * co); } };
  instead(C, 'arc', function (x, y, r, a0, a1) { arc(this, x, y, r, r, 0, a0, a1); }); instead(C, 'ellipse', function (x, y, rx, ry, rot, a0, a1) { arc(this, x, y, rx, ry, rot, a0, a1); });
  instead(C, 'rect', function (x, y, w, h) { add(this, x, y, x + w, y, x + w, y + h, x, y + h); }); instead(C, 'roundRect', function (x, y, w, h) { add(this, x, y, x + w, y, x + w, y + h, x, y + h); });
  instead(C, 'closePath', function () {}); instead(C, 'clip', function () {}); instead(C, 'clearRect', function () {}); instead(C, 'putImageData', function () {});
  instead(C, 'fill', function () { if (this.__path && this.__path.length > 5) mark(this, this.__path, this.fillStyle); });
  instead(C, 'stroke', function () { if (this.__path && this.__path.length > 3) mark(this, this.__path, this.strokeStyle, this.lineWidth); });
  instead(C, 'fillRect', function (x, y, w, h) { this.__form = now(this); mark(this, [x, y, x + w, y, x + w, y + h, x, y + h], this.fillStyle); });
  instead(C, 'drawImage', function (g, ...a) { const [x, y, w, h] = a.length > 4 ? a.slice(4) : [a[0], a[1], a[2] ?? g.width, a[3] ?? g.height]; this.__form = now(this); mark(this, [x, y, x + w, y, x + w, y + h, x, y + h], '#image'); });

  SH.at = (t, want = null) => { const was = [T, held]; list = []; held = 0; trace = want; T = t; try { draw(); return list; } finally { list = null; trace = null; [T, held] = was; } };

  // who is in the picture at t: { every actor and every part with a name: [how many px of the frame, its box, { colour: px }] }
  SH.who = t => {
    const out = {};
    for (const s of SH.at(t)) for (const a of new Set(s.who.split('>'))) if (a) {
      const q = out[a] || (out[a] = [0, [Infinity, Infinity, -Infinity, -Infinity], {}]), b = q[1], c = rgb(s.col);
      q[0] += s.size; b[0] = min(b[0], s.x0); b[1] = min(b[1], s.y0); b[2] = max(b[2], s.x1); b[3] = max(b[3], s.y1);
      if (c) { const k = '#' + c.map(v => max(0, min(255, round(v))).toString(16).padStart(2, '0')).join(''); q[2][k] = (q[2][k] || 0) + s.size; }
    }
    for (const q of Object.values(out)) { q[0] = round(q[0]); q[1] = q[1].map(round); q[2] = Object.fromEntries(Object.entries(q[2]).sort((x, y) => y[1] - x[1]).slice(0, 12).map(([k, v]) => [k, round(v)])); }
    return out;
  };

  // where the camera stands at t, and in which of these places (names of the canon: the one that covers most of the frame): [t, x, y, zoom, place]
  SH.cam = (t, places) => {
    const was = SH.places, by = new Map(); SH.places = null; whoN = -1;
    try { for (const s of SH.at(t)) { const a = s.who.split('>').find(a => places.includes(a.split('.')[0])); if (a) by.set(a, (by.get(a) || 0) + s.size); } } finally { SH.places = was; whoN = -1; }
    const cam = LAST_CAM || { cx: W / 2, cy: H / 2, zoom: 1 }, most = [...by].sort((p, q) => q[1] - p[1])[0];
    return [round(t * 1000) / 1000, round(cam.cx), round(cam.cy), round(cam.zoom * 1000) / 1000, most ? most[0] : ''];
  };

  // ---------- the same shape in two pictures ----------
  const strong = s => s.key || (s.key = s.who + '|' + s.kind + '|' + s.col + '|' + round(s.op) + '|' + s.P.length), weak = s => s.who + '|' + s.kind;
  const away = (p, q) => max(abs(p.x0 - q.x0), abs(p.x1 - q.x1), abs(p.y0 - q.y0), abs(p.y1 - q.y1));
  // at[i]: which shape of B is shape i of A, or -1. First those that are alike in everything but their place (as many of them
  // in both: in the order of painting; else the nearest), then what is left, by the actor and the kind
  function pairs(A, B) {
    const at = new Int32Array(A.length).fill(-1), group = (L, key, free) => { const m = new Map(); L.forEach((s, i) => { if (free(i)) { const k = key(s), q = m.get(k); q ? q.push(i) : m.set(k, [i]); } }); return m; };
    const near = (I, J, far) => {                              // the nearest first: each is weighed against those not farther away than 240 px
      const all = [], cell = 80, grid = new Map(), spot = s => [floor((s.x0 + s.x1) / 2 / cell), floor((s.y0 + s.y1) / 2 / cell)];
      for (const j of J) { const k = spot(B[j]).join(), q = grid.get(k); q ? q.push(j) : grid.set(k, [j]); }
      for (const i of I) { const p = A[i], [u, v] = spot(p); for (let y = v - 3; y <= v + 3; y++) for (let x = u - 3; x <= u + 3; x++) for (const j of grid.get(x + ',' + y) || []) { const q = B[j], d = away(p, q) + (p.col === q.col ? 0 : 40) + 60 * abs(Math.log((p.size + 20) / (q.size + 20))); if (d < far) all.push([d, i, j]); } }
      const gone = new Set(); for (const [, i, j] of all.sort((p, q) => p[0] - q[0])) if (at[i] < 0 && !gone.has(j)) { at[i] = j; gone.add(j); }
    };
    let left = group(B, strong, () => true);
    for (const [k, I] of group(A, strong, () => true)) { const J = left.get(k); if (!J) continue; if (I.length === J.length && (I.length === 1 || I.every((i, r) => away(A[i], B[J[r]]) < 12))) I.forEach((i, r) => { at[i] = J[r]; }); else near(I, J, 1e9); }
    const taken = new Uint8Array(B.length); for (const j of at) if (j >= 0) taken[j] = 1;
    left = group(B, weak, j => !taken[j]);
    for (const [k, I] of group(A, weak, i => at[i] < 0)) { const J = left.get(k); if (J) near(I, J, 400); }
    return at;
  }
  // how far the outline of p lies from that of q, at most (24 points of p, each to the nearest side of q)
  const off = (p, q) => {
    const A = p.P, B = q.P, n = A.length / 2, m = B.length / 2, every = max(1, floor(n / 24)); let far = 0;
    for (let i = 0; i < n; i += every) {
      const x = A[2 * i], y = A[2 * i + 1]; let near = Infinity;
      for (let j = 0; j < m && near > far; j++) {
        const k = j ? j - 1 : m - 1, u = B[2 * k], v = B[2 * k + 1], dx = B[2 * j] - u, dy = B[2 * j + 1] - v, l = dx * dx + dy * dy, f = l ? max(0, min(1, ((x - u) * dx + (y - v) * dy) / l)) : 0, d = hypot(x - u - f * dx, y - v - f * dy);
        if (d < near) near = d;
      }
      if (near > far) far = near;
    }
    return far;
  };
  // how far the shape came: point by point when it has as many; when that is far, its outline (the points may have run round it)
  const came = (p, q) => {
    let far = Infinity; if (p.P.length === q.P.length) { far = 0; for (let i = 0; i < p.P.length; i += 2) { const d = hypot(p.P[i] - q.P[i], p.P[i + 1] - q.P[i + 1]); if (d > far) far = d; } }
    return far < STEP ? far : min(far, max(off(p, q), off(q, p)));
  };
  const rgb = c => { const m = String(c).match(/^#([0-9a-f]{6})/i); if (m) { const n = parseInt(m[1], 16); return [n >> 16, n >> 8 & 255, n & 255]; } const q = String(c).split(',').map(Number); return q.length === 3 && q.every(Number.isFinite) ? q : null; };

  // what is otherwise in B than in A: [{ what, who, kind, size, d, box, i, j }]
  //   on, off  it is there only in one of them · far  it went d px · tone  its colour or strength changed by d of 255
  //   over     it lies above what it lay under, or under what it lay above
  function changes(A, B, come = null) {
    const at = pairs(A, B), inB = new Uint8Array(B.length), out = [], tell = (what, s, d, i, j) => out.push({ what, who: s.who, kind: s.kind, size: s.size, d, box: [round(s.x0), round(s.y0), round(s.x1), round(s.y1)], i, j });
    const big = [];
    for (let i = 0; i < A.length; i++) {
      const j = at[i], p = A[i]; if (j < 0) { if (p.size >= SMALL) tell('off', p, p.size, i, -1); continue; }
      inB[j] = 1; const q = B[j], d = came(p, q); if (come) come[j] = d;
      if (max(p.size, q.size) < SMALL) continue;
      if (d >= STEP && max(p.size, q.size) >= 4 * SMALL) tell('far', q, d, i, j);       // (a drop on its way is no jump)
      const a = rgb(p.col), b = rgb(q.col), tone = max(a && b ? max(...a.map((v, k) => abs(v - b[k]))) * min(p.op, q.op) / 255 : p.col === q.col ? 0 : 60, abs(p.op - q.op));
      if (tone >= 24 && min(p.size, q.size) >= 4 * SMALL) tell('tone', q, tone, i, j);
      if (p.size >= 5 * SMALL) big.push([i, j]);
    }
    B.forEach((s, j) => { if (!inB[j] && s.size >= SMALL) tell('on', s, s.size, -1, j); });
    // the order of painting: whoever is not in the longest run that kept its order has changed its layer; it counts when the two meet
    const ends = [], from = new Int32Array(big.length).fill(-1), last = [];
    big.forEach(([, j], r) => { let a = 0, b = ends.length; while (a < b) { const m = (a + b) >> 1; if (big[ends[m]][1] < j) a = m + 1; else b = m; } from[r] = a ? ends[a - 1] : -1; ends[a] = r; });
    if (ends.length < big.length) {
      const kept = new Set(); for (let r = ends[ends.length - 1]; r >= 0; r = from[r]) kept.add(r);
      big.forEach(([i, j], r) => { if (kept.has(r)) return; const s = B[j]; if (big.some(([u, v]) => (u - i) * (v - j) < 0 && B[v].x0 < s.x1 && B[v].x1 > s.x0 && B[v].y0 < s.y1 && B[v].y1 > s.y0)) tell('over', s, s.size, i, j); });
    }
    out.at = at;
    return out;
  }

  // ---------- one shot ----------
  // From picture to picture: what is there at once, or gone at once, in another colour or layer at once; and what went far in
  // one picture though it hardly moved in the one before and in the one after. (Whether it leapt or ran that way makes no
  // difference to the eye: nothing was seen of the way.) What belongs together on the frame is told together.
  const met = (p, q, m = 30) => p[0] - m < q[2] && p[2] + m > q[0] && p[1] - m < q[3] && p[3] + m > q[1];
  function told(n, got) {
    const out = [];
    for (const q of got.sort((p, r) => r.size - p.size)) {
      const actor = q.who.split('>').find(a => !(SH.places || []).includes(a.split('.')[0])) || '', home = out.find(e => e.actor === actor && met(e.box, q.box));
      if (!home) { out.push({ n, actor, box: q.box.slice(), size: q.size, lay: q.lay ? q.size : 0, far: q.what === 'far' ? q.d : 0, first: q, all: [q], count: { [q.what]: 1 } }); continue; }
      home.box = [min(home.box[0], q.box[0]), min(home.box[1], q.box[1]), max(home.box[2], q.box[2]), max(home.box[3], q.box[3])];
      home.all.push(q); home.size += q.size; home.lay += q.lay ? q.size : 0; if (q.what === 'far') home.far = max(home.far, q.d); home.count[q.what] = (home.count[q.what] || 0) + 1;
    }
    return out;
  }
  // it came in from outside the frame, or went out
  const edge = b => b[0] <= 1 || b[1] <= 1 || b[2] >= W - 1 || b[3] >= H - 1;
  SH.changes = changes; SH.places = null;
  // the cells of 24 px that an outline passes which moves, comes or goes: one bit each, row by row, as base64. A search in the
  // film's pictures leaves these out: there the scene itself says why it changes
  const CELL = 24, wide = ceil(W / CELL), high = ceil(H / CELL);
  const cells = shapes => {
    const bits = new Uint8Array(ceil(wide * high / 8));
    for (const s of shapes) {
      const P = s.P, n = P.length / 2;
      for (let j = 0; j < n; j++) {
        const k = j ? j - 1 : n - 1, u = P[2 * k], v = P[2 * k + 1], dx = P[2 * j] - u, dy = P[2 * j + 1] - v, steps = max(1, min(400, ceil(hypot(dx, dy) / 16)));
        for (let q = 1; q <= steps; q++) { const x = floor((u + dx * q / steps) / CELL), y = floor((v + dy * q / steps) / CELL); if (x >= 0 && y >= 0 && x < wide && y < high) { const c = y * wide + x; bits[c >> 3] |= 1 << (c & 7); } }
      }
    }
    return btoa(String.fromCharCode(...bits));
  };
  // how far the camera took the corners of the frame, in px, from one picture to the next (from a camera to none: far)
  const swung = (p, q) => {
    if (!p || !q) return p === q ? 0 : 1e4;
    const co = Math.cos(p.rot), si = Math.sin(p.rot); let far = 0;
    for (const [x, y] of [[0, 0], [W, 0], [0, H], [W, H]]) { const u = (x - W / 2) / p.zoom, v = (y - H / 2) / p.zoom, [X, Y] = toScreen(p.cx + u * co + v * si, p.cy - u * si + v * co, q); far = max(far, hypot(X - x, Y - y)); }
    return far;
  };
  // who goes fast: the middle way of all the shapes of an actor, or of a part with a name, from one picture to the next, and the way the
  // same shapes went one picture earlier: [n, name, px, box, px before]
  const FAST = 30;
  const fast = (n, A, B, at, way) => {
    const by = new Map();
    at.forEach((j, i) => { if (j < 0) return; const p = A[i], q = B[j], d = hypot(p.x0 + p.x1 - q.x0 - q.x1, p.y0 + p.y1 - q.y0 - q.y1) / 2;
      for (const a of new Set(q.who.split('>'))) if (a && !(SH.places || []).includes(a.split('.')[0])) (by.get(a) || by.set(a, []).get(a)).push([d, q, way[i]]); });
    const out = [], mid = some => some.sort((p, q) => p - q)[(some.length - 1) >> 1];
    for (const [a, some] of by) {
      const d = mid(some.map(e => e[0])); if (d < FAST) continue;
      const box = [Infinity, Infinity, -Infinity, -Infinity]; for (const [, q] of some) { box[0] = min(box[0], q.x0); box[1] = min(box[1], q.y0); box[2] = max(box[2], q.x1); box[3] = max(box[3], q.y1); }
      out.push([n, a, round(d), box.map(round), round(mid(some.map(e => e[2])))]);
    }
    return out;
  };
  const place = a => (SH.places || []).includes(a.split('.')[0]), holder = s => s.who.split('>').find(a => a && !place(a)) || '';
  const figures = (L, parts = false) => { const by = new Map(); L.forEach((s, i) => { for (const a of new Set(s.who.split('>'))) if (a && (parts || !a.includes('.')) && !place(a)) (by.get(a) || by.set(a, []).get(a)).push(i); }); return by; };
  const around = (L, I) => { const b = [Infinity, Infinity, -Infinity, -Infinity]; let size = 0; for (const i of I) { const s = L[i]; b[0] = min(b[0], s.x0); b[1] = min(b[1], s.y0); b[2] = max(b[2], s.x1); b[3] = max(b[3], s.y1); size += s.size; } return [b, size]; };
  // a thing that is in another hand from one picture to the next (it lay in the basket, his hand has it), and is somewhere else at once:
  // every shape of it is new, so no shape of it "went" anywhere: [n, thing, px, box, who had it, who has it]. (He himself leaping, with
  // all that hangs on him, is another matter: the holder is the same, and goes with it; and so is his own hand that is drawn otherwise)
  const LEAP = 12;
  const own = (a, s) => a.includes('.') && s.who.split('>').includes(a.split('.')[0]);        // a part that hangs on its own figure: a head is in nobody's hand
  const hands = (n, A, B, at) => {
    const inB = figures(B, true), all = [];
    for (const [a, I] of figures(A, true)) {
      const J = inB.get(a); if (!J || I.some(i => at[i] >= 0 && J.includes(at[i]))) continue;
      const [p, u] = around(A, I), [q, v] = around(B, J), d = hypot(p[0] + p[2] - q[0] - q[2], p[1] + p[3] - q[1] - q[3]) / 2;
      if (d >= LEAP && min(u, v) >= SMALL && max(u, v) < 3 * min(u, v) && !edge(p) && !edge(q)) all.push([n, a, round(d), [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])].map(round), holder(A[I[0]]), holder(B[J[0]]), own(a, A[I[0]]) && own(a, B[J[0]])]);
    }
    const went = new Set(all.map(q => q[1])), out = [];
    for (const q of all.filter(([, a,,, had, has, its]) => !its && (had !== has || (a !== had && !a.includes('.') && !went.has(had)))).sort((p, q) => p[1].includes('.') - q[1].includes('.'))) if (!out.some(e => met(e[3], q[3], 0))) out.push(q.slice(0, 6));
    return out;
  };
  // a figure of which only a strip is in the picture, at one of its sides: [n, figure, side, px, box]. What hangs together with it counts as it
  const STRIP = 40;
  const strips = (n, L) => {
    const out = [];
    for (const [a, I] of figures(L)) for (const [side, out0, far, lo, hi] of [['left', s => s.x0 < 0, s => s.x1, s => s.y0, s => s.y1], ['right', s => s.x1 > W, s => W - s.x0, s => s.y0, s => s.y1], ['top', s => s.y0 < 0, s => s.y1, s => s.x0, s => s.x1], ['bottom', s => s.y1 > H, s => H - s.y0, s => s.x0, s => s.x1]]) {
      const seen = s => s.x1 > 0 && s.y1 > 0 && s.x0 < W && s.y0 < H, mine = I.map(i => L[i]).filter(seen);
      for (const s of mine.filter(s => out0(s) && far(s) <= STRIP && far(s) > 1)) {
        let u = lo(s), v = hi(s), w = far(s), size = 0, on = true; const had = new Set();
        while (on && w <= STRIP) { on = false; for (const q of mine) if (!had.has(q) && lo(q) <= v + 2 && hi(q) >= u - 2 && (side === 'left' ? q.x0 : side === 'right' ? W - q.x1 : side === 'top' ? q.y0 : H - q.y1) <= w + 2) { had.add(q); u = min(u, lo(q)); v = max(v, hi(q)); w = max(w, far(q)); size += q.size; on = true; } }
        if (w > STRIP || size < 6 * SMALL || out.some(e => e[1] === a && e[2] === side && e[5] <= v && e[6] >= u)) continue;
        out.push([n, a, side, round(w), (side === 'left' ? [0, u, w, v] : side === 'right' ? [W - w, u, W, v] : side === 'top' ? [u, 0, v, w] : [u, H - w, v, H]).map(round), u, v]);
      }
    }
    return out.map(e => e.slice(0, 5));
  };
  // did what went off at n lie there (its middle within a few px for a quarter of a second: a dropped handkerchief settles, it never quite stands),
  // and is it gone whole? Not a line of a face that goes on without it: nothing of its actor is left at its place, or it was a small thing
  // of many shapes among others (one of a heap)
  const LAIN = 6, SETTLES = 5, MANY = 5;
  const lay = (gone, actor, A, B, old) => {
    const was = around(A, gone)[0], x = (was[0] + was[2]) / 2, y = (was[1] + was[3]) / 2, w = (was[2] - was[0]) / 4, h = (was[3] - was[1]) / 4;
    let size = 0, still = 0; for (const s of gone.map(i => A[i])) { size += s.size; if (old.some(q => weak(q) === weak(s) && q.col === s.col && abs(q.x0 + q.x1 - s.x0 - s.x1) <= 2 * SETTLES && abs(q.y0 + q.y1 - s.y0 - s.y1) <= 2 * SETTLES)) still += s.size; }
    if (still < .8 * size) return false;
    return gone.length >= MANY || !B.some(s => s.who.split('>').includes(actor) && s.x0 < x + w && s.x1 > x - w && s.y0 < y + h && s.y1 > y - h);
  };
  SH.scan = (from, to, fps = PROJECT.fps, hero = null, begins = from) => {
    const cams = [], live = [], quick = [], given = [], edges = [];
    const pops = [], moves = []; let A = SH.at(from / fps), cam = LAST_CAM, way = new Float32Array(A.length), wait = [];
    for (let n = from + 1; n < to; n++) {
      const B = SH.at(n / fps), now = LAST_CAM; cams.push([n, round(10 * swung(cam, now)) / 10]); cam = now;
      const come = new Float32Array(B.length), got = changes(A, B, come), next = new Map();      // next: where a shape of A is in B
      got.at.forEach((j, i) => { if (j >= 0) next.set(i, j); });
      // the far ones of the picture before: do they go on?
      if (wait.length) { const still = wait.filter(q => { const j = q.what === 'far' ? next.get(q.j) : undefined; return q.what !== 'far' || j === undefined || q.d > 2.5 * come[j] + 6; }); pops.push(...told(n - 1, still)); }
      wait = got.filter(q => q.what === 'far' ? q.d > 2.5 * way[q.i] + 6 : !((q.what === 'on' || q.what === 'off') && edge(q.box)));
      const off = n - LAIN >= begins ? told(n, wait.filter(q => q.what === 'off')) : [], old = off.length ? SH.at((n - LAIN) / fps) : null;
      for (const e of off) if (lay(e.all.map(q => q.i), e.actor, A, B, old)) for (const q of e.all) q.lay = true;
      given.push(...hands(n, A, B, got.at)); edges.push(...strips(n, B));
      const lively = [], had = new Set(got.at);
      got.at.forEach((j, i) => { if (j < 0) lively.push(A[i]); else if (come[j] > .3) lively.push(A[i], B[j]); }); B.forEach((s, j) => { if (!had.has(j)) lively.push(s); });
      live.push([n, cells(lively)]); quick.push(...fast(n, A, B, got.at, way));
      if (hero) { let far = 0, k = 0; B.forEach((s, j) => { if (s.who.split('>').includes(hero)) { k++; if (come[j] > far) far = come[j]; } }); moves.push([n, k ? round(far * 10) / 10 : -1]); }
      A = B; way = come;
    }
    pops.push(...told(to - 1, wait));
    return { pops: pops.map(({ first, all, ...e }) => ({ ...e, size: round(e.size), lay: e.lay >= .8 * e.size && !e.count.on && !e.count.far, far: round(e.far), who: first.who, kind: first.kind, what: first.what, i: first.i, j: first.j })), moves, cams, live, fast: quick, hands: given, strips: edges, cell: CELL };
  };
  // who made it: the functions of the kit and the scene that painted these shapes at t, the innermost first
  SH.made = (t, indexes) => { const L = SH.at(t, new Set(indexes)); return indexes.map(i => L[i] && L[i].stack || ''); };

  // ---------- what a viewer sees of it ----------
  SH.seen = async (a, b, { long = 960, least = 14 } = {}) => {
    const k = long / max(W, H), w = round(W * k), h = round(H * k), cv = document.createElement('canvas'); cv.width = w; cv.height = h;
    const c = cv.getContext('2d', { willReadFrequently: true }), F = []; c.imageSmoothingQuality = 'high'; held = 0;
    try { for (const t of [a, b]) { await drawAt(t); composite(t); c.drawImage(outC, 0, 0, w, h); F.push(c.getImageData(0, 0, w, h).data); } } finally { held = null; }
    const D = new Uint8Array(w * h), seen = new Uint8Array(w * h), out = []; let all = 0;
    for (let i = 0; i < D.length; i++) { const j = 4 * i, d = max(abs(F[0][j] - F[1][j]), abs(F[0][j + 1] - F[1][j + 1]), abs(F[0][j + 2] - F[1][j + 2])); D[i] = d; if (d >= least) all++; }
    for (let s = 0; s < D.length; s++) if (D[s] >= least && !seen[s]) {        // in pieces
      const todo = [s]; seen[s] = 1; let n = 0, sum = 0, x0 = w, y0 = h, x1 = 0, y1 = 0;
      while (todo.length) { const i = todo.pop(), x = i % w, y = (i - x) / w; n++; sum += D[i]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
        for (let v = max(0, y - 2); v <= min(h - 1, y + 2); v++) for (let u = max(0, x - 2); u <= min(w - 1, x + 2); u++) { const q = v * w + u; if (!seen[q] && D[q] >= least) { seen[q] = 1; todo.push(q); } } }
      if (n / k / k >= SMALL) out.push({ box: [x0, y0, x1 + 1, y1 + 1].map(v => round(v / k)), area: round(n / k / k), strength: round(sum / n) });
    }
    return { area: round(all / k / k), pieces: out.sort((p, q) => q.area * q.strength - p.area * p.strength).slice(0, 5) };
  };
})();
