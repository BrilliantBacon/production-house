// core.js: constants, helpers, paper, paint wrapper, compositing and render hooks.
// Length and rhythm come from PROJECT in config.js.
// Canvas size comes from PROJECT (w, h); 1920×1080 by default, 1080×1920 for vertical shorts.
const W = PROJECT.w || 1920, H = PROJECT.h || 1080;
const BPM = PROJECT.bpm, BEAT = 60 / BPM, OFF = PROJECT.offset || 0, BOIL = 12, DUR = PROJECT.duration;
const TAU = Math.PI * 2;
const PAL = {
  paper: '#F3EBDC', ink: '#2B2233',
  night: '#1F2550', indigo: '#2F3C7A', rose: '#E27A92', ochre: '#E8AA38', sap: '#6E9F58',
  teal: '#3A9C98', violet: '#7B5CA8', cream: '#FFF5E2', sky: '#8EC3E6'
};

const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, x) => a + (b - a) * x;
const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
// The second of the first picture that shows the second t. What is struck at t leaves from shownAt(t): struck between two pictures, it is
// on its way already in the first one after the blow, no picture shows the two touching, and the eye sees a miss.
const shownAt = t => Math.ceil(t * PROJECT.fps - 1e-6) / PROJECT.fps;
const easeOut = x => 1 - Math.pow(1 - clamp(x), 3);
const backOut = x => { x = clamp(x); const s = 1.9; return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
const hash = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const bpOf = t => { const x = (t - OFF) / BEAT, n = Math.round(x * 2) / 2; return Math.abs(x - n) < 1e-9 ? n : x; };   // (a beat that falls on a picture is that beat, not a hair before it)
// Seeded by the boil frame, so linework "boils" at BOIL fps like hand-drawn animation.
const jit = a => (random() * 2 - 1) * a;
// Each boil drawing holds for several frames, so whatever isn't moving must draw the same until the next one. But a moving
// thing uses a different amount of randomness each frame, which shifts the stream for everything drawn after it and makes
// that re-boil every frame (jitter). boilSeed(key) restarts the stream from the boil frame and a key (any string or
// number) that's the same every frame: call it before each separate element. A character rig (the brand's own drawing function)
// does this for itself and its parts. CHAR_N: per-frame counter a rig may use for default boil keys.
let BOILN = 0, CHAR_N = 0;
const boilSeed = key => { let h = 2166136261; for (const c of key + '|' + BOILN) h = Math.imul(h ^ c.charCodeAt(0), 16777619); randomSeed(h >>> 0); };

// ---------- timing helpers (everything is a pure function of t; no state survives between frames) ----------
const seg = (t, a, b) => clamp((t - a) / (b - a));                 // 0..1 progress of t through [a, b]
const frac = x => x - Math.floor(x);
const beatN = t => Math.floor(bpOf(t));                            // integer beat index
const pulse = (t, k = 6) => Math.exp(-frac(bpOf(t)) * k);          // 1 exactly on each beat, decays after
const pulse2 = (t, k = 6) => Math.exp(-frac(bpOf(t) * 2) * k);     // same on eighth notes
const wob = (t, f = 1, ph = 0) => Math.sin((t * f + ph) * TAU);
const easeIn = x => Math.pow(clamp(x), 3);
const elasticOut = x => { x = clamp(x); return x === 0 || x === 1 ? x : Math.pow(2, -10 * x) * Math.sin((x * 10 - .75) * (TAU / 3)) + 1; };
// keyframes: kf(t, [[t0, v0], [t1, v1], ...], easeFn). Values may be numbers or arrays of numbers.
function kf(t, keys, e = ease) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t < keys[i][0]) {
      const [a, va] = keys[i - 1], [b, vb] = keys[i], k = e((t - a) / (b - a));
      return Array.isArray(va) ? va.map((v, j) => lerp(v, vb[j], k)) : lerp(va, vb, k);
    }
  }
  return keys[keys.length - 1][1];
}
// hex color mix
function mixCol(a, b, k) {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16), c = i => Math.round(lerp((pa >> i) & 255, (pb >> i) & 255, clamp(k)));
  return '#' + ((1 << 24) + (c(16) << 16) + (c(8) << 8) + c(0)).toString(16).slice(1);
}
// small deterministic camera shake, changes at 24 fps
const shakeXY = (t, amt) => { const f = Math.floor(t * 24); return [(hash(f * 1.7) - .5) * 2 * amt, (hash(f * 2.3 + 9) - .5) * 2 * amt]; };

// ---------- motion principles, as pure functions of t ----------
// Damped spring kicked at t0: 0 before, then a wobble that dies away. Use it for secondary motion and settles: a body
// after landing, a hat that jiggles, a stack that sways, a scarf that drags. k = damping, w = wobble speed (rad/s).
const spring = (t, t0, k = 6, w = 18) => t < t0 ? 0 : Math.exp(-k * (t - t0)) * Math.sin(w * (t - t0));
const ring = (t, evs, k = 6, w = 18) => evs.reduce((s, e) => s + spring(t, e, k, w), 0);    // one kick per event time
// Hold each drawing for two frames (12 drawings a second), like hand-drawn animation "on twos". Wrap a shot's t in it.
const onTwos = t => Math.floor(t * 12 + 1e-6) / 12;
// Point on a thrown or jumping arc from p0 to p1, peaking h px above the straight line; k = 0..1 along the flight.
const arcPt = (p0, p1, h, k) => [lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k) - h * 4 * k * (1 - k)];
// A hop that takes off at t0 and lands at t1, h body units high: crouch (anticipation), stretch on takeoff,
// round at the top, squash on landing and spring back. Returns { dy, sq } to spread into a character's options.
function jump(t, t0, t1, h = 3) {
  if (t < t0 - .12) return { dy: 0, sq: 0 };
  if (t < t0) return { dy: 0, sq: .18 * ease(seg(t, t0 - .12, t0)) };
  if (t < t1) { const k = (t - t0) / (t1 - t0); return { dy: -h * 4 * k * (1 - k), sq: -.16 * Math.abs(1 - 2 * k) }; }
  const a = t - t1; return { dy: 0, sq: .22 * Math.exp(-8 * a) * Math.cos(20 * a) };
}
// A surprise "take" peaking at t0: a quick squash, then a big stretch up that springs back. amt scales it.
function take(t, t0, amt = 1) {
  if (t < t0 - .1) return { sq: 0, dy: 0 };
  if (t < t0) return { sq: .12 * amt * ease(seg(t, t0 - .1, t0)), dy: 0 };
  const a = t - t0; return { sq: -.26 * amt * Math.exp(-6 * a) * Math.cos(16 * a), dy: -1.2 * amt * Math.exp(-7 * a) * Math.max(0, Math.cos(9 * a)) };
}
// Walk from x0 to x1 (px) between t0 and t1, for a character of unit u: eases in and out, faces the way it's
// going in 3/4 view, and faces front when it stops. Returns { x, walk, view, flip, dy } for a character with views.
function stroll(t, t0, t1, x0, x1, u) {
  const x = lerp(x0, x1, ease(seg(t, t0, t1))), d = Math.abs(x - x0) / (4 * u), moving = t > t0 && t < t1;
  return { x, walk: d, view: moving ? 'q' : 'front', flip: x1 < x0, dy: moving ? -Math.abs(Math.sin(d * Math.PI)) * .5 : 0 };
}

// ---------- camera ----------
// camBegin(cx, cy, zoom, rot): world point (cx, cy) lands at screen centre. Letters queued while a camera is
// active are placed through it automatically (pass {screen:true} to opt out). One level only: always pair with camEnd().
// LAST_CAM stays set after camEnd(), until the next frame: renderSheet's crops that follow a world point use it.
// ---------- actors and the probe (process v2: positions are measured on real frames, not worked out by hand) ----------
// actor(name, fn): everything fn paints belongs to the actor `name`: an element ID of the brand's library ('hero',
// 'friend', 'box'), a part ('hero.head'), or a thing a scene builds from parts ('windmill'). Actors nest.
// A brand tags its rig functions once: BRAND.actors = { hero: 'heroRig', gate: 'gateRig' } (studio.html calls tagActors).
// Inside a rig function, actorBegin(name) … actorEnd() marks a part.
// The probe: with PROBE = { name, solo } the actor `name` is painted flat in PROBE_KEY (with solo: nothing else is
// painted), so its pixels can be counted. Only window.probeAt sets it (render.mjs --probe; src/prod/probe.py reads
// the numbers). A normal render never has PROBE set, and is unchanged.
// A rig that draws with p5 directly (a multiply or an add over the whole frame) must skip that when PROBE is set.
const ACTORS = [], PROBE_KEY = '#FF00FF';
let PROBE = null;
function actorBegin(name) { ACTORS.push(name); }
function actorEnd() { ACTORS.pop(); }
function actor(name, fn) { ACTORS.push(name); try { return fn(); } finally { ACTORS.pop(); } }
// Draw something that is NOT part of the actors being drawn now (what a hero holds or wears: a basket, a backpack).
// No pixel changes; a thing with its own tag inside still measures as itself.
function untagged(fn) { const was = ACTORS.splice(0); try { return fn(); } finally { ACTORS.push(...was); } }
function tagActors(map) {
  for (const [name, fns] of Object.entries(map)) for (const f of [].concat(fns)) {
    const g = window[f];
    if (typeof g !== 'function') throw new Error(`tagActors: no rig function "${f}" for the actor "${name}"`);
    window[f] = function (...a) { return actor(name, () => g.apply(this, a)); };
  }
}
// 0: paint as usual · 1: paint flat in the key colour (the probed actor) · -1: paint nothing (solo, another actor); with
// PROBE.clean the probed actor keeps its own colours (seen.js: what lies on him in the film, and how far the light moves him)
const probeMode = () => !PROBE ? 0 : ACTORS.includes(PROBE.name) ? (PROBE.clean ? 0 : 1) : PROBE.solo ? -1 : 0;

let CAM = null, LAST_CAM = null;
function camBegin(cx = W / 2, cy = H / 2, zoom = 1, rot = 0) { push(); translate(W / 2, H / 2); rotate(rot); scale(zoom); translate(-cx, -cy); CAM = LAST_CAM = { cx, cy, zoom, rot }; }
function camEnd() { pop(); CAM = null; }
function toScreen(x, y, cam = CAM) {
  if (!cam) return [x, y];
  const c = Math.cos(cam.rot), s = Math.sin(cam.rot), dx = (x - cam.cx) * cam.zoom, dy = (y - cam.cy) * cam.zoom;
  return [W / 2 + dx * c - dy * s, H / 2 + dx * s + dy * c];
}

// ---------- full-frame effects (call outside a camera, in screen space) ----------
function flash(k, col = '#FFFDF6') { if (k > .01) paint(rectPts(-60, -60, W + 120, H + 120), { wash: col, washOp: 255 * clamp(k), ink: null }); }
// Light: glow(x, y, r, col, a) ADDS a soft halo of light for anything that shines (stars, lamps, fireflies, magic).
// p5.brush mixes every colour like pigment, so yellow painted over blue turns green and light can't be painted; this
// is the one non-paint mark in the kit. It lands on what's painted so far, under anything painted after it, follows
// the camera, and boils a little. Keep a = 1 on dark grounds; on light grounds it barely shows (as light would).
function glow(x, y, r, col = '#FFC766', a = 1) {
  if (a <= 0 || r < 1 || PROBE) return;          // light is not body: the probe leaves it out
  flushBrush();
  const c = color(col), rr = r * (1 + jit(.03));
  push(); blendMode(ADD); tint(red(c), green(c), blue(c), 150 * clamp(a)); image(glowTex, x - rr, y - rr, 2 * rr, 2 * rr); noTint(); blendMode(BLEND); pop();
}
function makeGlowTex() {
  const g = createGraphics(256, 256); g.pixelDensity(1); const c = g.drawingContext, gr = c.createRadialGradient(128, 128, 0, 128, 128, 128);
  [[0, 1], [.18, .8], [.45, .32], [.75, .08], [1, 0]].forEach(([s, a]) => gr.addColorStop(s, `rgba(255,255,255,${a})`));
  c.fillStyle = gr; c.fillRect(0, 0, 256, 256);
  return g;
}
// Paint everything OUTSIDE a star-shaped hole (irises, mouth-shaped reveals, keyholes).
function irisShape(pts, col = PAL.ink, far = 4000) {
  const n = pts.length; let cx = 0, cy = 0; for (const p of pts) { cx += p[0]; cy += p[1]; } cx /= n; cy /= n;
  const out = p => { const dx = p[0] - cx, dy = p[1] - cy, d = Math.hypot(dx, dy) || 1; return [cx + dx / d * far, cy + dy / d * far]; };
  for (let i = 0; i < n; i++) {
    const a = pts[i], b = pts[(i + 1) % n], ex = (b[0] - a[0]) * .06, ey = (b[1] - a[1]) * .06;
    const a2 = [a[0] - ex, a[1] - ey], b2 = [b[0] + ex, b[1] + ey];
    paint([a2, b2, out(b2), out(a2)], { wash: col, washOp: 255, ink: null });
  }
}
function iris(cx, cy, r, col = PAL.ink) { if (r < 4) paint(rectPts(-60, -60, W + 120, H + 120), { wash: col, ink: null }); else irisShape(ellPts(cx, cy, r, r, 40), col); }

let T = 0, paperG = null, grainC = null, letG = null, glowTex = null, outC = null, outX = null;
let LETTERS = [];

// ---------- geometry ----------
function rectPts(x, y, w, h, j = 0) {
  return [[x + jit(j), y + jit(j)], [x + w / 2 + jit(j), y + jit(j) * .5], [x + w + jit(j), y + jit(j)],
          [x + w + jit(j) * .5, y + h / 2], [x + w + jit(j), y + h + jit(j)], [x + w / 2 + jit(j), y + h + jit(j) * .5],
          [x + jit(j), y + h + jit(j)], [x + jit(j) * .5, y + h / 2]];
}
function ellPts(cx, cy, rx, ry, n = 28, j = 0, rot = 0) {
  const p = []; for (let i = 0; i < n; i++) { const a = rot + i / n * TAU; p.push([cx + Math.cos(a) * rx + jit(j), cy + Math.sin(a) * ry + jit(j)]); } return p;
}
function rrPts(x, y, w, h, r, j = 0) {
  const p = [], seg = 5, corner = (cx, cy, a0) => { for (let i = 0; i <= seg; i++) { const a = a0 + i / seg * Math.PI / 2; p.push([cx + Math.cos(a) * r + jit(j), cy + Math.sin(a) * r + jit(j)]); } };
  corner(x + w - r, y + r, -Math.PI / 2); corner(x + w - r, y + h - r, 0); corner(x + r, y + h - r, Math.PI / 2); corner(x + r, y + r, Math.PI);
  return p;
}
function starPts(cx, cy, r, inner = .38, n = 4, rot = -Math.PI / 2) {
  const p = []; for (let i = 0; i < n * 2; i++) { const a = rot + i * Math.PI / n, q = i % 2 ? r * inner : r; p.push([cx + Math.cos(a) * q, cy + Math.sin(a) * q]); } return p;
}
// Smooth curve through the points (Catmull-Rom), n samples per span.
function through(P, n = 6) {
  if (P.length < 3) return P.slice();
  const out = [];
  for (let i = 0; i < P.length - 1; i++) {
    const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)];
    for (let k = 0; k < n; k++) {
      const u = k / n, u2 = u * u, u3 = u2 * u;
      out.push([0, 1].map(d => .5 * (2 * p1[d] + (p2[d] - p0[d]) * u + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * u2 + (3 * p1[d] - p0[d] - 3 * p2[d] + p3[d]) * u3)));
    }
  }
  out.push(P[P.length - 1]);
  return out;
}
// Tapered ribbon around a path (w0 wide at the start, w1 at the end), as one closed outline for paint().
// Ribbons, tentacles, noodly arms, painted glyphs: one shape with one outline, so nothing looks glued on.
function ribbon(P, w0, w1 = w0) {
  const C = through(P), n = C.length, L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = C[Math.max(0, i - 1)], b = C[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1, w = lerp(w0, w1, i / Math.max(1, n - 1)) / 2;
    L.push([C[i][0] - dy / d * w, C[i][1] + dx / d * w]); R.push([C[i][0] + dy / d * w, C[i][1] - dx / d * w]);
  }
  return L.concat(R.reverse());
}

// ---------- paint wrapper ----------
// One call = one painted shape: optional flat wash, optional watercolor fill, optional hatch, optional ink outline.
// p5.brush 2.2.3 loses strokes drawn far from the origin under a zoomed camera (from zoom ~2, an outline or a line
// leaves only a dot at its first vertex), so every shape and line is drawn around its own centre.
function centred(pts, draw) {
  if (!pts.length) return;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of pts) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  push(); translate(cx, cy); draw(pts.map(([x, y]) => [x - cx, y - cy])); pop();
}
// p5.brush goes along a curved outline (curv) in steps of one unit, to fill it and to draw it, and it stands still for good
// at the first point more than half a canvas outside the frame. It counts that in the units of the shape itself: a locomotive
// 4,000 units long, drawn at a third of its size, was "outside" from its first point though it is in the picture, and came
// out as a stray line without its wash. A curve of less than three steps gives no shape at all.
// curveLost(pts, curv): true in exactly those two cases. A shape well inside is never asked about; for the others the
// library itself goes along the curve, with nothing to paint.
function curveLost(pts, curv) {
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of pts) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  const goes = (x, y) => new brush.Position(x + W / 2, y + H / 2).isIn(), slip = 8 + .05 * (x1 - x0 + y1 - y0);
  if (goes(x0 - slip, y0 - slip) && goes(x1 + slip, y1 + slip) && x1 - x0 + y1 - y0 > 3) return false;
  brush.noWash(); brush.noFill(); brush.noHatch(); brush.noStroke();
  brush.beginShape(curv); for (const p of pts) brush.vertex(p[0], p[1]);
  const way = brush.endShape(true), V = way.genPol(way.origin[0], way.origin[1], 1, 0).vertices;
  return V.length < 3 || V.some((v, i) => i && v.x === V[i - 1].x && v.y === V[i - 1].y);                      // (two alike: it stood still)
}
// Such a curve is painted in px of the frame instead: the same shape, at the same place, and there the library goes along it
// whole, in one stroke. When it cannot there either (the shape reaches far outside the frame, or is only a dot), it is
// painted as points, its corners rounded as the library rounds them, and its outline in short strokes (inkPieces).
function paintInPx(pts, o) {
  const at = (x, y) => { push(); translate(x, y); const p = new brush.Position(0, 0); pop(); return [p.mx, p.my]; };       // a point of the shape, in px from the middle of the frame
  const [cx, cy] = at(0, 0), [ax, ay] = at(1000, 0).map((v, i) => (v - [cx, cy][i]) / 1000), [bx, by] = at(0, 1000).map((v, i) => (v - [cx, cy][i]) / 1000);
  const P = pts.map(([x, y]) => [cx + x * ax + y * bx, cy + x * ay + y * by]), px = Math.sqrt(Math.abs(ax * by - ay * bx));   // px: how many of them one unit is
  const O = { ...o, sw: (o.sw ?? 1) * px, hatch: o.hatch && { ...o.hatch, d: o.hatch.d * px, w: (o.hatch.w || 1) * px } };
  push(); resetMatrix();
  if (curveLost(P, o.curv || 0)) paintAt(o.curv ? roundPts(P, o.curv) : P, { ...O, curv: 0, pieces: true }); else centred(P, (Q) => paintAt(Q, O));
  pop();
}
// the closed outline pts with its corners rounded: an arc that leaves one side and joins the next at curv/2 of the shorter
// side from the corner
function roundPts(pts, curv) {
  const out = [], n = pts.length;
  for (let i = 0; i < n; i++) {
    const a = pts[(i + n - 1) % n], b = pts[i], c = pts[(i + 1) % n], d1 = Math.hypot(b[0] - a[0], b[1] - a[1]), d2 = Math.hypot(c[0] - b[0], c[1] - b[1]);
    const r = clamp(curv) * Math.min(d1, d2) / 2, ux = (b[0] - a[0]) / d1, uy = (b[1] - a[1]) / d1, vx = (c[0] - b[0]) / d2, vy = (c[1] - b[1]) / d2;
    const turn = Math.atan2(ux * vy - uy * vx, ux * vx + uy * vy);
    if (!(r > 0) || !(Math.abs(turn) > .02)) { out.push(b); continue; }
    const R = r / Math.tan(Math.abs(turn) / 2), side = Math.sign(turn), m = Math.ceil(Math.abs(turn) / .15);
    for (let j = 0; j <= m; j++) { const f = Math.abs(turn) * j / m, s = R * Math.sin(f), q = side * R * (1 - Math.cos(f)); out.push([b[0] - r * ux + s * ux - q * uy, b[1] - r * uy + s * uy + q * ux]); }
  }
  return out;
}
// a closed outline (in px from the middle of the frame) in short strokes, end to end, those in the frame only. One long stroke
// would leave the edge: the library rounds the direction of a stroke to a quarter of a degree, 4 px in a thousand. Each is
// drawn by the brush's even twin, as thick as the one long stroke is at that place, so that no join shows.
function inkPieces(pts, o) {
  const most = Math.min(W, H) / 6, name = o.br || 'ink', own = INKS[name], size = pts.map((p, i) => { const q = pts[(i + 1) % pts.length]; return Math.hypot(q[0] - p[0], q[1] - p[1]); }), all = size.reduce((s, d) => s + d, 0);
  let run = [pts[0]], len = 0, gone = 0;
  const draw = () => {
    if (run.some(([x, y]) => Math.abs(x) < .6 * W && Math.abs(y) < .6 * H)) {
      brush.set(own ? name + '-even' : name, o.ink || PAL.ink, (o.sw ?? 1) * (own ? lerp(...own.pressure, (gone - len / 2) / all) ** 2 : 1));
      centred(run, (P) => { brush.beginShape(0); for (const p of P) brush.vertex(p[0], p[1]); brush.endShape(false); });
    }
    run = [run[run.length - 1]]; len = 0;
  };
  pts.forEach((a, i) => {
    const b = pts[(i + 1) % pts.length], m = Math.ceil(size[i] / most);
    for (let j = 1; j <= m; j++) { run.push([lerp(a[0], b[0], j / m), lerp(a[1], b[1], j / m)]); len += size[i] / m; gone += size[i] / m; if (len >= most) draw(); }
  });
  if (run.length > 1) draw();
}
// The same happens to the outline of a shape with straight corners: it is filled whole, and its line stops where the walk
// stops (a long wall, a plank: no line, or part of one); and a line of two points with a curve (inkLine's default) is not
// drawn at all. A kit that says BRAND.wholeLines = true gets every line it asks for. It is a choice of the kit, because it changes the frames of the videos that are made: a new kit starts with it, an
// older one turns it on with its next round of drawings (and keeps its old frames anew: src/prod/rigcheck.py).
const wholeLines = () => typeof BRAND !== 'undefined' && BRAND.wholeLines === true;
function paint(pts, o = {}) {
  const asked = o.curv || (o.ink !== null && wholeLines());
  centred(pts, (P) => asked && P.length > 2 && curveLost(P, o.curv || 0) ? paintInPx(P, o) : paintAt(P, o));
}
function paintAt(pts, o) {
  if (PROBE) {
    const m = probeMode(); if (m < 0) return;
    if (m > 0) {
      // faint paint (a shadow, steam, glass) and hatching are light or texture, not body: left out of the actor's shape,
      // unless the call itself says it is one (body: true): a see-through part that a scene wants measured
      const body = o.body ? o.wash || o.fill : (o.wash && (o.washOp ?? 255) >= 128) || (o.fill && (o.fillOp ?? 170) >= 100);
      if (!body && o.ink === null) return;
      o = { wash: body ? PROBE_KEY : null, washOp: 255, ink: o.ink === null ? null : PROBE_KEY, sw: o.sw, br: o.br, curv: o.curv, pieces: o.pieces };
    }
  }
  if (o.wash || o.fill || o.hatch) {
    if (o.wash) brush.wash(o.wash, o.washOp ?? 255); else brush.noWash();
    if (o.fill) { brush.fill(o.fill, o.fillOp ?? 170); brush.fillBleed(o.bleed ?? .1); brush.fillTexture(o.tex ?? .4, o.border ?? .35); } else brush.noFill();
    if (o.hatch) { brush.hatch(o.hatch.d, o.hatch.a, o.hatch.o || { rand: .15 }); brush.hatchStyle(o.hatch.b || 'HB', o.hatch.c || PAL.ink, o.hatch.w || 1); } else brush.noHatch();
    brush.noStroke();
    if (o.curv) { brush.beginShape(o.curv); for (const p of pts) brush.vertex(p[0], p[1]); brush.endShape(true); }
    else brush.polygon(pts);
  }
  // the outline is one continuous tapered stroke, not a stroke per side
  if (o.ink !== null) {
    brush.noWash(); brush.noFill(); brush.noHatch();
    if (o.pieces) return inkPieces(pts, o);
    brush.set(o.br || 'ink', o.ink || PAL.ink, o.sw ?? 1);
    brush.beginShape(o.curv || 0); for (const p of pts) brush.vertex(p[0], p[1]); brush.endShape(true);
  }
}
function inkLine(pts, sw = 1, col = PAL.ink, br = 'ink', curv = .5) {
  if (PROBE) { const m = probeMode(); if (m < 0) return; if (m > 0) col = PROBE_KEY; }
  centred(pts, (P) => { brush.noFill(); brush.noWash(); brush.noHatch(); brush.set(br, col, sw); brush.spline(P, P.length < 3 && wholeLines() ? 0 : curv); });      // (the library draws nothing of a line of two points with a curve)
}

// ---------- lettering (drawn on the 2D compositor, under the paper grain) ----------
// Use sparingly: see "No text" in ANIMATION_GUIDE.md. The emotes (fx.js) are painted and never need these.
// Production pieces never paint text: captions are burned in afterwards with ASS (src/video/finish.sh).
function letter(txt, x, y, size, color, o = {}) {
  if (CAM && !o.screen) { [x, y] = toScreen(x, y); size *= CAM.zoom; o = { ...o, rot: (o.rot || 0) + CAM.rot }; if (o.font) o.font = o.font.replace(/(\d+(\.\d+)?)px/, (m, v) => (v * CAM.zoom) + 'px'); }
  LETTERS.push({ txt, x, y, size, color, ...o });
}
// Comic sound effect: pops in at age 0, wobbles, fades by `life` seconds.
function sfx(txt, x, y, size, color, age, o = {}) {
  const life = o.life ?? 1.2; if (age < 0 || age > life) return;
  letter(txt, x, y, size, color, { pop: age * 5, rot: (o.rot ?? -.08) + Math.sin(age * 20) * .03 * (1 - age / life), alpha: 1 - seg(age, life - .25, life), ...o });
}
function drawLetters(c) {
  for (const L of LETTERS) {
    const k = L.pop != null ? backOut(L.pop) : 1; if (k <= .01) continue;
    c.save(); c.translate(L.x, L.y); c.rotate(L.rot || 0); c.scale(k, k); c.globalAlpha = L.alpha ?? 1;
    c.font = L.font || `${L.size}px "Permanent Marker", "Comic Sans MS", cursive`;
    c.textAlign = L.align || 'center'; c.textBaseline = 'middle';
    if (L.stroke) { c.lineJoin = 'round'; c.lineWidth = L.size * .12; c.strokeStyle = L.stroke; c.strokeText(L.txt, 0, 0); }
    if (L.ink !== false) { c.fillStyle = PAL.ink; c.fillText(L.txt, L.size * .045, L.size * .055); }
    c.fillStyle = L.color; c.fillText(L.txt, 0, 0);
    c.restore();
  }
}

// p5.brush defers washes and strokes into a mask layer; a (tiny, off-screen) watercolor fill forces it to composite
// now, so everything painted before this call really lands under whatever p5 draws next (letters, glow).
function flushBrush() {
  push(); resetMatrix(); translate(-W / 2, -H / 2);
  brush.noStroke(); brush.noHatch(); brush.noWash(); brush.fill('#000000', 1); brush.fillBleed(0); brush.fillTexture(0, 0);
  brush.polygon([[-50, -50], [-40, -50], [-40, -40]]); brush.noFill(); pop();
}
// Paint the queued lettering into the scene itself, so later layers (wipes) cover it. drawWorld calls this after each
// frame; call it yourself before a wipe or iris if the shot has lettering, or the letters will sit on top of it.
function flushLetters() {
  if (!LETTERS.length) return;
  letG.clear(); drawLetters(letG.drawingContext); LETTERS = [];
  flushBrush();
  // Letters are already in screen space, so composite them with the base transform even inside camBegin().
  push(); resetMatrix(); translate(-W / 2, -H / 2); image(letG, 0, 0); pop();
}

// ---------- paper ----------
function lcg(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
function makePaper() {
  const g = createGraphics(W, H); g.pixelDensity(1); const c = g.drawingContext, rnd = lcg(11);
  c.fillStyle = PAL.paper; c.fillRect(0, 0, W, H);
  for (let i = 0; i < 70; i++) { const x = rnd() * W, y = rnd() * H, r = 120 + rnd() * 380, gr = c.createRadialGradient(x, y, 0, x, y, r), a = .045 * rnd(); gr.addColorStop(0, `rgba(160,125,80,${a})`); gr.addColorStop(1, 'rgba(160,125,80,0)'); c.fillStyle = gr; c.fillRect(x - r, y - r, 2 * r, 2 * r); }
  c.lineWidth = 1;
  for (let i = 0; i < 1400; i++) { const x = rnd() * W, y = rnd() * H, l = 6 + rnd() * 26, a = rnd() * TAU; c.strokeStyle = `rgba(110,88,60,${.035 + rnd() * .06})`; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + Math.cos(a + .6) * l * .5, y + Math.sin(a + .6) * l * .5, x + Math.cos(a) * l, y + Math.sin(a) * l); c.stroke(); }
  return g;
}
// Static grain + vignette, multiplied over the painted frame so pigment sits "in" the paper. The vignette is sized from
// the canvas's long side, so a 16:9 frame gets the same soft corners as a 9:16 one (E11; 9:16 is unchanged).
function makeGrain() {
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const c = cv.getContext('2d'), rnd = lcg(5);
  const id = c.createImageData(W, H), d = id.data;
  for (let i = 0; i < d.length; i += 4) { const v = 255 - (rnd() < .55 ? rnd() * rnd() * 34 : 0); d[i] = v; d[i + 1] = v - 1; d[i + 2] = v - 3; d[i + 3] = 255; }
  c.putImageData(id, 0, 0);
  const L = Math.max(W, H);
  const g = c.createRadialGradient(W / 2, H / 2, L * .45, W / 2, H / 2, L * 1.05); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(1, 'rgba(120,95,70,.35)');
  c.fillStyle = g; c.fillRect(0, 0, W, H);
  return cv;
}

// ---------- custom brushes ----------
const INKS = {
  ink: { type: 'default', weight: 5, scatter: .25, sharpness: .8, grain: 40, opacity: 235, spacing: .2, pressure: [1.15, .75], rotate: 'natural', noise: .15 },
  inkfine: { type: 'default', weight: 2.6, scatter: .15, sharpness: .85, grain: 40, opacity: 230, spacing: .2, pressure: [1.1, .8], rotate: 'natural', noise: .1 },
  dry: { type: 'default', weight: 14, scatter: 3, sharpness: .3, grain: 6, opacity: 90, spacing: .6, pressure: [1, .6], rotate: 'natural', noise: .4 },
};
// each with its even twin, "<name>-even": the same brush without the taper (for an outline drawn in pieces: inkPieces)
function defineBrushes() { for (const [name, b] of Object.entries(INKS)) { brush.add(name, { ...b }); brush.add(name + '-even', { ...b, pressure: [1, 1] }); } }

// ---------- frame ----------
async function setup() {
  createCanvas(W, H, WEBGL); pixelDensity(1); noLoop();
  brush.scaleBrushes(5); defineBrushes();
  paperG = makePaper(); grainC = makeGrain(); glowTex = makeGlowTex(); letG = createGraphics(W, H); letG.pixelDensity(1);
  outC = document.getElementById('out'); outC.width = W; outC.height = H; outX = outC.getContext('2d');
  await document.fonts.load('100px "Permanent Marker"');
  window.ready = true;
  if (!location.search.includes('render')) devUI();
}
function draw() {
  if (!window.ready) return;
  LETTERS = []; CAM = LAST_CAM = null;
  push(); translate(-W / 2, -H / 2);
  // The first line of a session: p5.brush makes its line program then, without telling p5, and the wash that waits just
  // before that line is lost. So the first drawing of a session, the one that is thrown away (drawAt), begins with a
  // line off the frame; otherwise the loss falls on the first later frame that has a line.
  if (!WARMED) { brush.set('ink', PAL.ink, 1); brush.line(-60, -60, -20, -60); }
  BOILN = Math.floor(T * BOIL); CHAR_N = 0; boilSeed('frame'); noiseSeed(77);
  image(paperG, 0, 0);
  drawWorld(T);
  pop();
}
function composite(t) {
  const c = outX;
  c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1;
  c.drawImage(drawingContext.canvas, 0, 0, W, H);
  if (PROBE) return;                              // the probe counts flat colour: no letters, no grain
  drawLetters(c);
  c.globalCompositeOperation = 'multiply'; c.drawImage(grainC, 0, 0);
  c.globalCompositeOperation = 'source-over';
}
// The first frame a page draws loses its first wash: p5.brush sets up its blend shader on first use, and the wash
// that starts it is not painted (a hollow shape, always in the first cell of a sheet). So the first frame of a session is drawn twice, and the second drawing is whole.
// Every later frame was always whole, and so is every frame whose first wash is painted over.
let WARMED = false;
// The card may drop a page in the middle of a film (its driver starts anew, too much is asked of it): from then on nothing is painted, no call fails, and
// the page hands out its last picture again, darker each time. So every drawing asks whether the card is still there. The answer comes with the
// page's next task at the earliest: the picture before the one that hears of it is not sure either (render.mjs, --frames, draws it again).
async function fromTheCard(picture) {
  await new Promise(r => setTimeout(r));
  if (drawingContext.isContextLost?.()) throw Object.assign(new Error('the graphics card dropped this page: what it draws from now on is empty; nothing is wrong with the drawing, start again'), { card: true });
  return picture;
}
async function drawAt(t) { T = t; await redraw(); if (!WARMED) { WARMED = true; await redraw(); } await fromTheCard(); }
window.renderAt = async (t, type = 'image/png', q = .92) => { await drawAt(t); composite(t); return fromTheCard(outC.toDataURL(type, q)); };
// Contact sheet of several times, for visual checks: returns { url, ms[] }. crop = [x, y, w, h] fills each cell with just
// that region of the frame, at full resolution (for checking faces, hands and contacts up close). at = [x, y, w, h]
// instead crops w × h around the WORLD point (x, y), wherever each frame's camera put it (a foot, a splash, a prop on
// a moving shot); x and y may be expressions evaluated in the page.
// Two things a sheet can carry besides (both off by default: the sheet is then what it always was):
//   labels  the words of each cell, one per time ('' for none), or true: the titles the loop gives (LOOPS.x.titles: one per
//           whole second, or a function of the time). They stand under the picture, never on it, at a size that can be read
//           whatever the cell's width (wrapped to it)
//   zoom    [x, y, w, h] of the frame, or an actor's name: beside each whole frame the same frame's cut, enlarged; a thin
//           box shows on the whole frame where the cut is. An actor's cut follows it from cell to cell
window.renderSheet = async (times, cols = 3, w = 640, crop = null, at = null, { labels = null, zoom = null } = {}) => {
  if (at) at = at.map((v) => typeof v === 'string' ? (0, eval)(v) : v);
  const [, , cw, ch] = at || crop || [0, 0, W, H], h = Math.round(w * ch / cw), rows = Math.ceil(times.length / cols), sc = document.createElement('canvas');
  const follow = typeof zoom === 'string', k = !zoom ? 0 : follow ? Math.min(w, h) : Math.min(w / zoom[2], h / zoom[3]);
  const zw = !zoom ? 0 : follow ? k : Math.round(zoom[2] * k), zh = !zoom ? 0 : follow ? k : Math.round(zoom[3] * k), cell = zoom ? w + 4 + zw : w;
  const c = sc.getContext('2d'), ms = [], said = labels ? sheetWords(c, times, labels, cell, cols) : null, top = i => Math.floor(i / cols) * h + (said ? said.above[Math.floor(i / cols)] : 0);
  sc.width = cols * cell; sc.height = rows * h + (said ? said.above[rows] : 0);
  if (said) { c.fillStyle = '#fff'; c.fillRect(0, 0, sc.width, sc.height); }
  for (let i = 0; i < times.length; i++) {
    const t0 = performance.now(), x = (i % cols) * cell, y = top(i);
    const b = follow ? ((await window.probeAt(times[i], [zoom])).actors[zoom] || {}).bbox : null, side = b && Math.max(24, 1.4 * Math.max(b[2] - b[0], b[3] - b[1]));
    const cut = !follow ? zoom : b ? [(b[0] + b[2] - side) / 2, (b[1] + b[3] - side) / 2, side, side] : null;
    await drawAt(times[i]); composite(times[i]); ms.push(Math.round(performance.now() - t0));
    const [cx, cy] = at ? toScreen(at[0], at[1], LAST_CAM).map((v, j) => v - (j ? ch : cw) / 2) : crop || [0, 0];
    intoCell(c, [cx, cy, cw, ch], x, y, w, h);
    if (cut) {
      const q = w / cw; c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); c.lineWidth = 1.5; c.strokeStyle = '#FF2FA0';
      c.strokeRect(x + (cut[0] - cx) * q - 1, y + (cut[1] - cy) * q - 1, cut[2] * q + 2, cut[3] * q + 2); c.restore();
      intoCell(c, cut, x + w + 4, y, zw, zh);
    } else if (zoom) { c.font = '15px sans-serif'; c.fillStyle = said ? '#222' : '#fff'; c.fillText(`${zoom}: not on this frame`, x + w + 10, y + 17); }
    c.fillStyle = 'rgba(0,0,0,.65)'; c.fillRect(x, y, 84, 24); c.fillStyle = '#fff'; c.font = '15px sans-serif'; c.fillText(times[i].toFixed(2) + 's', x + 6, y + 17);
    if (said) { c.fillStyle = '#111'; c.font = said.font; said.lines[i].forEach((l, j) => c.fillText(l, x + 6, y + h + (j + 1) * said.step)); }
  }
  return { url: sc.toDataURL('image/jpeg', .9), ms };
};
// A part of the finished picture painted into a cell. Into a small one by halves: a browser that makes a picture small in one go leaves
// pixels out (whatever quality it is asked for), and rain, thin lines and outlines break up into dots that no phone would show.
const HALVES = [];
function intoCell(c, [sx, sy, sw, sh], x, y, w, h) {
  let from = outC;
  for (let i = 0; sw >= 2 * w && sh >= 2 * h; i++) {
    const half = HALVES[i] ||= document.createElement('canvas'), hw = sw / 2, hh = sh / 2; half.width = Math.ceil(hw); half.height = Math.ceil(hh);
    half.getContext('2d').drawImage(from, sx, sy, sw, sh, 0, 0, hw, hh); [from, sx, sy, sw, sh] = [half, 0, 0, hw, hh];
  }
  c.drawImage(from, sx, sy, sw, sh, x, y, w, h);
}
// The words of a sheet's cells, wrapped to a cell's width: { font, step (px from line to line), lines [per cell], above
// [the px the words take above each row of cells; the last one: all of them] }.
function sheetWords(c, times, labels, cell, cols) {
  const own = window.LOOP && window.LOOP.titles;
  if (labels === true && !own) throw new Error('--labels without words takes the titles of the loop (LOOPS.<name>.titles: one per second, or a function of the time), and none are given here');
  if (labels === true) labels = times.map(t => typeof own === 'function' ? own(t) : own[clamp(Math.floor(t + 1e-6), 0, own.length - 1)]);
  const size = Math.max(15, Math.min(Math.round(cols * cell / 96), Math.round(cell / 16))), step = Math.round(size * 1.3), font = `${size}px sans-serif`;
  c.font = font;
  const wrap = text => {
    const out = []; let line = '';
    // a word that is wider than the cell breaks between its letters
    for (const word of String(text ?? '').split(/\s+/).filter(Boolean)) for (const [i, piece] of (c.measureText(word).width > cell - 12 ? word.match(/\P{M}\p{M}*/gu) || [] : [word]).entries()) {
      const more = line + (line && !i ? ' ' : '') + piece;
      if (line && c.measureText(more).width > cell - 12) { out.push(line); line = piece; } else line = more;
    }
    return line ? [...out, line] : out;
  };
  const lines = times.map((_, i) => wrap(labels[i])), above = [0];
  for (let r = 0; r * cols < times.length; r++) { const n = Math.max(...lines.slice(r * cols, (r + 1) * cols).map(l => l.length)); above.push(above[r] + (n ? n * step + Math.round(size * .6) : 0)); }
  return { font, step, lines, above };
}
// the pixels of the frame as it is now that have the probe's key colour (1 per px of the frame)
function keyed() {
  const d = outX.getImageData(0, 0, W, H).data, m = new Uint8Array(W * H);
  for (let i = 0, j = 0; j < m.length; i += 4, j++) if (d[i] > 190 && d[i + 2] > 190 && d[i + 1] < 100) m[j] = 1;
  return m;
}
// The probe (process v2): where the actors really are on the frame at time t, in screen pixels.
//   names  actors to measure;  safe  [x0, y0, x1, y1] the format's safe box (screen px)
// Per actor: area (px of its whole shape, alone on the frame), bbox [x0, y0, x1, y1] of that shape, edge (true if the
// shape touches the frame's edge: part of it is outside), seen (the share of the shape a viewer sees: not hidden by
// what is painted over it), seen_safe (the share seen inside the safe box), seen_bbox. Per pair: gap (px between the
// two whole shapes; 0 if they overlap) and overlap (px they share).
window.probeAt = async (t, names, safe = [0, 0, W, H]) => {
  const grab = async (name, solo) => { PROBE = { name, solo }; await drawAt(t); composite(t); return keyed(); };
  const box = (m, keep = null) => {
    let n = 0, x0 = W, y0 = H, x1 = -1, y1 = -1, ins = 0;
    for (let y = 0, j = 0; y < H; y++) for (let x = 0; x < W; x++, j++) if (m[j] && (!keep || keep[j])) {
      n++; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      if (x >= safe[0] && x < safe[2] && y >= safe[1] && y < safe[3]) ins++;
    }
    return { n, ins, bbox: n ? [x0, y0, x1 + 1, y1 + 1] : null };
  };
  const rim = m => {                                // the shape's outline pixels, every 2nd row and column
    const P = [];
    for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) { const j = y * W + x; if (m[j] && (x < 2 || y < 2 || x >= W - 2 || y >= H - 2 || !m[j - 2] || !m[j + 2] || !m[j - 2 * W] || !m[j + 2 * W])) P.push(x, y); }
    return P;
  };
  const out = { t, actors: {}, pairs: {} }, solo = {};
  try {
    for (const name of names) {
      const s = solo[name] = await grab(name, true), a = box(s);
      if (!a.n) { out.actors[name] = { area: 0 }; continue; }
      const v = box(await grab(name, false), s);
      let edge = false; for (let x = 0; x < W && !edge; x++) edge = !!(s[x] || s[(H - 1) * W + x]); for (let y = 0; y < H && !edge; y++) edge = !!(s[y * W] || s[y * W + W - 1]);
      out.actors[name] = { area: a.n, bbox: a.bbox, edge, seen: +(v.n / a.n).toFixed(3), seen_safe: +(v.ins / a.n).toFixed(3), seen_bbox: v.bbox };
    }
    for (let i = 0; i < names.length; i++) for (let k = i + 1; k < names.length; k++) {
      const A = solo[names[i]], B = solo[names[k]]; if (!out.actors[names[i]].area || !out.actors[names[k]].area) continue;
      let ov = 0; for (let j = 0; j < A.length; j++) if (A[j] && B[j]) ov++;
      let best = Infinity;
      if (!ov) { const P = rim(A), Q = rim(B); for (let a = 0; a < P.length; a += 2) for (let b = 0; b < Q.length; b += 2) { const dx = P[a] - Q[b], dy = P[a + 1] - Q[b + 1], d = dx * dx + dy * dy; if (d < best) best = d; } }
      out.pairs[names[i] + '|' + names[k]] = { gap: ov ? 0 : Math.round(Math.sqrt(best)), overlap: ov };
    }
  } finally { PROBE = null; }
  return out;
};
// The light: what a viewer sees at a place, on the finished frame (washes, glow, grain; no captions). The probe above
// measures bodies; a light has none (a glow, a neon sign, the lamp of a lighthouse).
//   times   seconds; the first is the one the others are held against
//   places  an actor's name (its own shape, as far as it is seen), or [x, y, w, h] in px of the frame
// Per time and place: px (how many were measured), bright (their mean lightness as an eye sees it, L*: 0 black, 100
// white), rgb (their mean colour), bright_px (how many of them are in its bright part: at least nine tenths of the
// brightest this place ever is at these times: `level`). Against the first time: change (how far the picture at the place
// has changed: the mean colour distance per px, CIE76; about 2 is the least an eye sees), up and down (the share of the
// px that are brighter, or darker, by 10 or more). An actor's place, for that, is a box round its middle that goes with
// it, as large as it is at either time.
window.lightAt = async (times, places) => {
  const lin = Float64Array.from({ length: 256 }, (_, v) => (v /= 255) <= .04045 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4)), q = v => v > .008856 ? Math.cbrt(v) : 7.787 * v + 16 / 116;
  const lab = (d, i) => { const R = lin[d[i]], G = lin[d[i + 1]], B = lin[d[i + 2]], y = q(.2126 * R + .7152 * G + .0722 * B); return [116 * y - 16, 500 * (q((.4124 * R + .3576 * G + .1805 * B) / .95047) - y), 200 * (y - q((.0193 * R + .1192 * G + .9505 * B) / 1.08883))]; };
  const out = { level: {}, frames: [] }, first = {}, light = [];
  for (const t of times) {
    const at = {}, row = { t, places: {} }, L = {};
    for (const p of places) {
      if (typeof p !== 'string') { at[p] = { x: p[0] + p[2] / 2, y: p[1] + p[3] / 2, w: p[2] / 2, h: p[3] / 2, keep: null }; continue; }
      let solo, seen, x0 = W, y0 = H, x1 = -1, y1 = -1;
      try { PROBE = { name: p, solo: true }; await drawAt(t); composite(t); solo = keyed(); PROBE = { name: p, solo: false }; await drawAt(t); composite(t); seen = keyed(); } finally { PROBE = null; }
      for (let y = 0, j = 0; y < H; y++) for (let x = 0; x < W; x++, j++) { if (solo[j]) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } else seen[j] = 0; }
      if (x1 >= 0) at[p] = { x: (x0 + x1 + 1) / 2, y: (y0 + y1 + 1) / 2, w: (x1 + 1 - x0) / 2, h: (y1 + 1 - y0) / 2, keep: seen };
    }
    await drawAt(t); composite(t);
    const d = outX.getImageData(0, 0, W, H).data;
    for (const p of places) {
      const a = at[p], sum = [0, 0, 0, 0], hist = L[p] = new Uint32Array(1001); let n = 0;
      if (a) for (let y = Math.max(0, Math.round(a.y - a.h)); y < Math.min(H, Math.round(a.y + a.h)); y++) for (let x = Math.max(0, Math.round(a.x - a.w)); x < Math.min(W, Math.round(a.x + a.w)); x++) {
        const j = y * W + x; if (a.keep && !a.keep[j]) continue;
        const l = lab(d, 4 * j)[0]; n++; sum[0] += d[4 * j]; sum[1] += d[4 * j + 1]; sum[2] += d[4 * j + 2]; sum[3] += l; hist[Math.round(10 * l)]++;
      }
      const r = row.places[p] = n ? { px: n, bright: Math.round(sum[3] / n), rgb: sum.slice(0, 3).map(v => Math.round(v / n)) } : { px: 0 };
      if (!n) continue;
      out.level[p] = Math.max(out.level[p] || 0, .9 * hist.findLastIndex(Boolean) / 10);
      if (!first[p]) { if (t === times[0]) first[p] = { ...a, d }; continue; }
      const f = first[p], w = Math.max(a.w, f.w), h = Math.max(a.h, f.h), dx = Math.round(f.x - a.x), dy = Math.round(f.y - a.y); let m = 0, e = 0, up = 0, down = 0;
      for (let y = Math.round(a.y - h); y < Math.round(a.y + h); y++) for (let x = Math.round(a.x - w); x < Math.round(a.x + w); x++) {
        if (x < 0 || y < 0 || x >= W || y >= H || x + dx < 0 || y + dy < 0 || x + dx >= W || y + dy >= H) continue;
        const u = lab(d, 4 * (y * W + x)), v = lab(f.d, 4 * ((y + dy) * W + x + dx)); m++; e += Math.hypot(u[0] - v[0], u[1] - v[1], u[2] - v[2]); if (u[0] - v[0] >= 10) up++; else if (v[0] - u[0] >= 10) down++;
      }
      if (m) Object.assign(r, { change: +(e / m).toFixed(1), up: +(up / m).toFixed(2), down: +(down / m).toFixed(2) });
    }
    light.push(L); out.frames.push(row);
  }
  out.frames.forEach((row, i) => { for (const p in row.places) if (row.places[p].px) { let n = 0; for (let k = Math.ceil(10 * out.level[p] - 1e-6); k <= 1000; k++) n += light[i][p][k]; row.places[p].bright_px = n; } });
  for (const p in out.level) out.level[p] = Math.round(out.level[p]);
  return out;
};
window.gpuInfo = () => { const gl = drawingContext, e = gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER); };

function devUI() {
  const s = document.getElementById('scrub'), lab = document.getElementById('tt'); s.max = window.LOOP ? window.LOOP.len : DUR;
  let busy = false, want = null;
  const go = async () => { if (busy) return; busy = true; while (want != null) { const t = want; want = null; const t0 = performance.now(); await window.renderAt(t); lab.textContent = `${t.toFixed(2)}s  ·  ${Math.round(performance.now() - t0)} ms/frame`; } busy = false; };
  s.addEventListener('input', () => { want = +s.value; go(); });
  want = +(new URLSearchParams(location.search).get('t') || 0); s.value = want; go();
}
