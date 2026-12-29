// prints.js: a number for every picture of a film, made of all that is painted in it, without painting it. ONLY FOR A RENDER'S
// QUIET PASS: render.mjs --frames puts this file before all others into pages of their own, and no picture of a film is drawn by them.
//
// Why: a frame is a pure function of its time. After a mend, a picture whose number is still the one it had when it was drawn is
// the same picture; only the others are drawn again. So a mend of one second costs the drawing of one second, not of the film.
// How: whatever is painted goes through two doors of the browser, its 2D brush and WebGL. Every call there is worked into the
// running number of the surface it paints on (a canvas, a texture, a buffer) together with the numbers of all it reads (another
// canvas, a gradient, a shader, its points); then the painting itself is left out. A surface that is cleared as a whole begins
// anew, and so does one that a picture paints on for the first time: what an earlier picture left there cannot be seen in this one, or a
// frame would depend on what was drawn before it. So a number says how a surface was made and not when: a page that drew other pictures
// before comes to the same one. (A surface a picture only reads, a texture made once for all, keeps its number.)
// What this file does not know is named (PR.unknown), and then the numbers count for nothing: the whole film is drawn.
//
//   await PR.print(t)         the number of the picture at t, as text
(() => {
  const PR = window.PR = { unknown: new Set() }, { imul, floor, min, max } = Math;

  // ---------- a running number: twice 32 bits ----------
  const f = new Float64Array(1), u = new Int32Array(f.buffer), A0 = 0x2545F491, B0 = 0x4F6CDD1D;
  let now = 0;                                                                 // which picture it is: s.now says in which one a surface was begun
  const start = s => { s.a = A0; s.b = B0; s.now = now; return s; }, touch = s => s.now === now ? s : start(s), sink = () => start({ a: 0, b: 0 });
  const mix = (s, v) => { let a = imul(s.a ^ v, 0x9E3779B1); a ^= a >>> 16; let b = imul((s.b ^ (v << 13 | v >>> 19)) + a | 0, 0x85EBCA6B); b ^= b >>> 15; s.a = a; s.b = b; };
  const num = (s, x) => { f[0] = x; mix(s, u[0] ^ imul(u[1], 0x27D4EB2F)); }, pull = (s, q) => { mix(s, q.a); mix(s, q.b); };
  const words = new Map(), word = x => { let v = words.get(x); if (v === undefined) { const s = sink(); for (let i = 0; i < x.length; i++) mix(s, x.charCodeAt(i)); if (words.size > 2e5) words.clear(); words.set(x, v = s.a ^ imul(s.b, 5)); } return v; };
  const bytes = (s, x) => {
    const at = x.byteOffset, n = x.byteLength, whole = at % 4 ? 0 : n >> 2; mix(s, n);
    if (whole) { const v = new Int32Array(x.buffer, at, whole); let a = s.a, b = s.b; for (let i = 0; i < whole; i++) { a = imul(a ^ v[i], 0x9E3779B1); a ^= a >>> 15; b = imul(b + v[i] | 0, 0x85EBCA6B) ^ a; } s.a = a; s.b = b; mix(s, whole); }
    if (n > whole * 4) { const v = new Uint8Array(x.buffer, at + whole * 4, n - whole * 4); for (let i = 0; i < v.length; i++) mix(s, v[i]); }
  };
  const strange = what => { PR.unknown.add(what); };
  const isCanvas = x => x instanceof HTMLCanvasElement || (window.OffscreenCanvas && x instanceof OffscreenCanvas);
  function any(s, x) {
    if (typeof x === 'number') return num(s, x);
    if (typeof x === 'string') return mix(s, word(x));
    if (x == null || typeof x === 'boolean') return mix(s, x == null ? 11 : x ? 13 : 17);
    if (x.__s) return pull(s, x.__s);                                          // a surface, a gradient, a pattern, a path: its own number
    if (isCanvas(x)) { mix(s, 19); mix(s, x.width); return mix(s, x.height); }     // one that nobody painted on
    if (ArrayBuffer.isView(x)) return bytes(s, x);
    if (x instanceof ArrayBuffer) return bytes(s, new Uint8Array(x));
    if (x instanceof ImageData) { mix(s, x.width); return bytes(s, x.data); }
    if (Array.isArray(x)) { mix(s, x.length); for (const v of x) any(s, v); return; }
    if (window.DOMMatrixReadOnly && x instanceof DOMMatrixReadOnly) { for (const k of 'abcdef') num(s, x[k]); return; }
    if (Object.getPrototypeOf(x) === Object.prototype) { for (const k of Object.keys(x)) { mix(s, word(k)); any(s, x[k]); } return; }        // a transform written as { a, b, … }
    strange((x.constructor && x.constructor.name) || typeof x);              // a picture file, a film: its name does not say what is in it
  }
  // what comes back when somebody reads pixels: nothing was painted, so points that follow from the surface's number, each another one
  // (what is worked out from them and painted again carries the number on)
  const pattern = (s, x) => { const v = new Int32Array(x.buffer, x.byteOffset, x.byteLength >> 2), q = s.a ^ imul(s.b, 3); for (let i = 0; i < v.length; i++) { const z = imul(i ^ q, 0x9E3779B1); v[i] = z ^ z >>> 15; } };

  // ---------- the 2D brush ----------
  // c.__s: the number of its canvas; c.__p: of its open path; c.__v: how the brush stands (c.__w: those that were put by with save). What is
  // painted takes in of the brush only what it paints with: a line's width that an earlier picture left there says nothing about a filled shape
  const link = cv => cv.__s || (cv.__s = sink());
  const one = x => { const s = sink(); any(s, x); return s.a ^ imul(s.b, 5); };
  const LINE = ['lineWidth', 'lineCap', 'lineJoin', 'miterLimit', 'lineDashOffset', 'dash', 'm'], TEXT = ['font', 'textAlign', 'textBaseline', 'direction', 'letterSpacing', 'wordSpacing', 'fontKerning', 'fontStretch', 'fontVariantCaps', 'textRendering', 'lang'];
  const IMAGE = ['m', 'imageSmoothingEnabled', 'imageSmoothingQuality'], SHADOW = ['shadowColor', 'shadowBlur', 'shadowOffsetX', 'shadowOffsetY'], NONE = one('rgba(0, 0, 0, 0)'), STYLE = /^(fill|stroke)Style$/;
  const turned = c => { const m = c.getTransform(), s = sink(); num(s, m.a); num(s, m.b); num(s, m.c); num(s, m.d); num(s, m.e); num(s, m.f); c.__v.m = s.a ^ imul(s.b, 5); mix(c.__p, c.__v.m); };
  const styled = x => typeof x === 'string' ? word(x) : x;                                    // (a gradient stays itself: it may get its stops later)
  const fresh = c => { c.__v = { clip: 0, dash: one(c.getLineDash()), fillStyle: styled(c.fillStyle), strokeStyle: styled(c.strokeStyle) }; for (const k of ['globalAlpha', 'globalCompositeOperation', 'filter', ...LINE.slice(0, 5), ...TEXT, ...IMAGE.slice(1), ...SHADOW]) c.__v[k] = one(c[k]); c.__w = []; turned(c); };
  const own = c => { if (!c.__v) { c.__s = link(c.canvas); c.__p = sink(); c.canvas.__c = c; fresh(c); } return c.__v; };
  const anew = c => { own(c); const s = start(c.__s); mix(s, c.canvas.width); mix(s, c.canvas.height); return s; };
  // something is painted: on which surface, with which call, through which cut
  const onto = (c, id) => { const v = own(c); if (c.__s.now !== now || (!v.clip && c.globalCompositeOperation === 'copy')) anew(c); const s = c.__s; mix(s, id); mix(s, v.clip); mix(s, v.globalAlpha); mix(s, v.globalCompositeOperation); mix(s, v.filter); if (v.shadowColor !== NONE) for (const k of SHADOW) mix(s, v[k]); return s; };
  const by = (s, v, x) => { if (typeof x === 'number') mix(s, x); else { any(s, x); mix(s, v.m); } }, all = (s, v, names) => { for (const k of names) mix(s, v[k]); };
  const whole = (c, x, y, w, h) => { const m = c.getTransform(); if (m.b || m.c || c.__v.clip) return false; const p = m.a * x + m.e, q = m.a * (x + w) + m.e, i = m.d * y + m.f, j = m.d * (y + h) + m.f; return min(p, q) <= 0 && max(p, q) >= c.canvas.width && min(i, j) <= 0 && max(i, j) >= c.canvas.height; };
  const LOOK = /^(getTransform|getLineDash|measureText|createImageData|getContextAttributes|isContextLost)$/, MOVES = /^(translate|scale|rotate|transform|setTransform|resetTransform)$/, PATH = /^(quadraticCurveTo|bezierCurveTo|arc|arcTo|ellipse|rect|roundRect|closePath)$/;
  const PAINT = {
    fill: (s, c, v, a) => { by(s, v, v.fillStyle); pull(s, c.__p); }, stroke: (s, c, v, a) => { by(s, v, v.strokeStyle); all(s, v, LINE); pull(s, c.__p); }, clearRect: (s, c, v) => { mix(s, v.m); },
    fillRect: (s, c, v) => { by(s, v, v.fillStyle); mix(s, v.m); }, strokeRect: (s, c, v) => { by(s, v, v.strokeStyle); all(s, v, LINE); }, drawImage: (s, c, v) => { all(s, v, IMAGE); },
    fillText: (s, c, v) => { by(s, v, v.fillStyle); mix(s, v.m); all(s, v, TEXT); }, strokeText: (s, c, v) => { by(s, v, v.strokeStyle); all(s, v, LINE); all(s, v, TEXT); }, putImageData: () => {},
  };
  function brush2(P) {
    for (const k of Object.getOwnPropertyNames(P)) {
      const d = Object.getOwnPropertyDescriptor(P, k), id = word('2d.' + k), was = d.value, paints = PAINT[k];
      // what the brush does not take (a colour that is none) it does not take here either: the value is read back
      if (d.set) { const style = STYLE.test(k); Object.defineProperty(P, k, { ...d, set(v) { own(this); d.set.call(this, v); const got = d.get.call(this); this.__v[k] = style ? styled(got) : one(got); } }); continue; }
      if (typeof was !== 'function' || k === 'constructor' || LOOK.test(k)) continue;
      P[k] = k === 'moveTo' || k === 'lineTo' ? function (x, y) { own(this); const p = this.__p; mix(p, id); num(p, x); num(p, y); }              // (nearly all calls are these)
        : PATH.test(k) ? function (...a) { own(this); const p = this.__p; mix(p, id); for (const x of a) any(p, x); }
        : k === 'beginPath' ? function () { mix(start(this.__p || (own(this), this.__p)), this.__v.m); }
        : MOVES.test(k) ? function (...a) { own(this); was.apply(this, a); turned(this); }
        : k === 'clearRect' ? function (x, y, w, h) { own(this); if (whole(this, x, y, w, h)) { anew(this); return; } const s = onto(this, id); mix(s, this.__v.m); num(s, x); num(s, y); num(s, w); num(s, h); }
        : k === 'putImageData' ? function (d, x, y, ...a) { const cv = this.canvas; own(this); if (!a.length && x <= 0 && y <= 0 && x + d.width >= cv.width && y + d.height >= cv.height) anew(this); else if (this.__s.now !== now) anew(this); const s = this.__s; mix(s, id); any(s, d); num(s, x); num(s, y); for (const v of a) any(s, v); }
        : paints ? function (...a) { const s = onto(this, id); paints(s, this, this.__v, a); for (const x of a) any(s, x); }
        : k === 'clip' ? function (...a) { const v = own(this), q = sink(); mix(q, v.clip); pull(q, this.__p); for (const x of a) any(q, x); v.clip = (q.a ^ imul(q.b, 5)) || 1; }
        : k === 'save' ? function () { own(this); this.__w.push({ ...this.__v }); was.call(this); }
        : k === 'restore' ? function () { own(this); if (this.__w.length) { this.__v = this.__w.pop(); mix(this.__p, this.__v.m); } was.call(this); }
        : k === 'reset' ? function () { was.call(this); own(this); start(this.__p); fresh(this); anew(this); }
        : k === 'setLineDash' ? function (a) { own(this); was.call(this, a); this.__v.dash = one(this.getLineDash()); }
        : k === 'getImageData' ? function (x, y, w, h) { own(this); const d = new ImageData(w, h), q = sink(); pull(q, this.__s); num(q, x); num(q, y); pattern(q, d.data); return d; }
        : /^create(Linear|Radial|Conic)Gradient$|^createPattern$/.test(k) ? function (...a) { const g = was.apply(this, a); if (g) { g.__s = sink(); mix(g.__s, id); for (const x of a) any(g.__s, x); } return g; }
        : function (...a) { strange('2d.' + k); return was.apply(this, a); };
    }
  }
  const O2 = window.OffscreenCanvasRenderingContext2D; brush2(CanvasRenderingContext2D.prototype); if (O2) brush2(O2.prototype);
  // what goes on being made after it was handed out: a gradient's stops, a pattern's turn, a path of its own
  const goesOn = (T, names) => { for (const k of names) if (T && typeof T.prototype[k] === 'function') { const was = T.prototype[k], id = word(k); T.prototype[k] = function (...a) { const s = this.__s || (this.__s = sink()); mix(s, id); for (const x of a) any(s, x); return was.apply(this, a); }; } };
  goesOn(window.CanvasGradient, ['addColorStop']); goesOn(window.CanvasPattern, ['setTransform']);
  if (window.Path2D) { goesOn(Path2D, ['addPath', 'moveTo', 'lineTo', 'quadraticCurveTo', 'bezierCurveTo', 'arc', 'arcTo', 'ellipse', 'rect', 'roundRect', 'closePath']); const Was = Path2D; window.Path2D = class extends Was { constructor(...a) { super(...a); const s = sink(); for (const x of a) any(s, x); this.__s = s; } }; }
  for (const T of [HTMLCanvasElement, window.OffscreenCanvas].filter(Boolean)) {
    const get = T.prototype.getContext; T.prototype.getContext = function (...a) { const c = get.apply(this, a); if (c && a[0] !== '2d' && !/webgl/.test(a[0])) strange('getContext ' + a[0]); link(this); return c; };
    for (const k of ['width', 'height']) { const d = Object.getOwnPropertyDescriptor(T.prototype, k); Object.defineProperty(T.prototype, k, { ...d, set(v) { d.set.call(this, v); const s = start(link(this)), c = this.__c; mix(s, this.width); mix(s, this.height); if (c) { start(c.__p); fresh(c); } } }); }
  }
  if (window.createImageBitmap) { const was = window.createImageBitmap; window.createImageBitmap = async (x, ...a) => { const s = sink(); any(s, x); for (const v of a) if (typeof v === 'number') num(s, v); else if (v) any(s, JSON.stringify(v)); const b = await was.call(window, x, ...a); b.__s = s; return b; }; }

  // ---------- WebGL ----------
  // Its state is kept beside it as values (never as a history), its buffers as bytes: at a draw all that the draw reads is worked into one
  // number, and that into the number of what it paints on.
  const [COLOR, DEPTH, STENCIL] = [0x4000, 0x100, 0x400], BLEND = 0x0BE2, SCISSOR = 0x0C11, DEPTHTEST = 0x0B71, STENCILTEST = 0x0B90, CULL = 0x0B44, ARRAY = 0x8892, ELEMENT = 0x8893, SAMPLERS = new Set([0x8B5E, 0x8B5F, 0x8B60, 0x8B62, 0x8DC1, 0x8DC4, 0x8DC5, 0x8DCA, 0x8DCB, 0x8DCC, 0x8DCF, 0x8DD2, 0x8DD3, 0x8DD4, 0x8DD7]);
  const SIZE = { 0x1400: 1, 0x1401: 1, 0x1402: 2, 0x1403: 2, 0x140B: 2, 0x1404: 4, 0x1405: 4, 0x1406: 4 }, vaoNew = () => ({ at: [], el: null }), px = o => o.__s || (o.__s = sink());
  const kept = gl => gl.__g || (gl.__g = { gl, main: { color: link(gl.canvas), depth: sink(), w: () => gl.canvas.width, h: () => gl.canvas.height }, draw: null, read: null, unit: 0, tex: [], arr: null, bufs: {}, vao: vaoNew(), base: null, prog: null, v: {}, cap: { 0x0BD0: true }, store: {}, rb: null });
  const colours = (g, fb) => fb ? Object.keys(fb.__a || {}).filter(k => k >= 0x8CE0 && k < 0x8CF0).map(k => px(fb.__a[k])) : [g.main.color];
  const depthOf = (g, fb) => { if (!fb) return g.main.depth; const a = fb.__a || {}, o = a[0x821A] || a[0x8D00] || a[0x8D20]; return o ? o.__d || (o.__d = sink()) : null; };
  const sizeOf = (g, fb) => { if (!fb) return [g.main.w(), g.main.h()]; const o = Object.values(fb.__a || {})[0]; return o && o.__w ? [o.__w, o.__h] : [Infinity, Infinity]; };
  const texAt = (g, target) => { if (target !== 0x0DE1) strange('a texture that is not flat'); return g.tex[g.unit]; };
  const span = (g, buf, from, to) => {                                         // the number of these bytes of a buffer
    if (!buf || !buf.__b) return 0; from = max(0, from); to = min(to, buf.__b.length); const key = from + ':' + to; let v = buf.__m.get(key);
    if (v === undefined) { const s = sink(); if (to > from) { if (from % 4) bytes(s, buf.__b.slice(from, to)); else bytes(s, buf.__b.subarray(from, to)); } buf.__m.set(key, v = s.a ^ imul(s.b, 5)); }
    return v;
  };
  const put = (o, key, a) => { const s = sink(); mix(s, word(String(key))); for (const x of a) any(s, x); const m = o.__v || (o.__v = new Map()), old = m.get(key); o.__va = (o.__va | 0) + s.a - (old ? old.a : 0) | 0; o.__vb = (o.__vb | 0) + s.b - (old ? old.b : 0) | 0; m.set(key, s); };
  function drawn(g, id, args, first, count, index) {
    const s = sink(), p = g.prog, v = g.v; mix(s, id); for (const x of args) num(s, x); if (!p) return;
    pull(s, px(p)); mix(s, p.__va | 0); mix(s, p.__vb | 0);
    for (const n of p.__samplers || []) { const t = g.tex[(p.__units && p.__units.get(n)) || 0]; mix(s, word(n)); if (t) { pull(s, px(t)); mix(s, t.__va | 0); mix(s, t.__vb | 0); } }
    let lo = first, hi = first + count;
    if (index) { const [type, off] = index, el = g.vao.el, n = SIZE[type], b = el && el.__b; lo = Infinity; hi = 0; if (b) { const L = new (n === 4 ? Uint32Array : n === 2 ? Uint16Array : Uint8Array)(b.buffer, off, min(count, floor((b.length - off) / n))); for (let i = 0; i < L.length; i++) { if (L[i] < lo) lo = L[i]; if (L[i] >= hi) hi = L[i] + 1; } mix(s, span(g, el, off, off + count * n)); } }
    for (let i = 0; i < g.vao.at.length; i++) { const q = g.vao.at[i]; if (!q) continue; mix(s, i); if (!q.on) { if (q.v) any(s, q.v); continue; } const step = q.stride || q.size * (SIZE[q.type] || 4), end = q.size * (SIZE[q.type] || 4); mix(s, q.size); mix(s, q.type); mix(s, step); mix(s, q.norm ? 1 : 0); mix(s, q.div | 0); mix(s, q.div ? span(g, q.buf, q.off, Infinity) : span(g, q.buf, q.off + lo * step, q.off + (hi - 1) * step + end)); }
    const on = (cap, ...names) => { mix(s, g.cap[cap] ? 1 : 0); if (g.cap[cap]) for (const n of names) any(s, v[n]); };
    on(BLEND, 'blendFunc', 'blendEquation', 'blendColor'); on(SCISSOR, 'scissor'); on(DEPTHTEST, 'depthFunc', 'depthMask', 'depthRange'); on(CULL, 'cullFace', 'frontFace'); on(STENCILTEST, 'stencilFunc', 'stencilOp', 'stencilMask'); any(s, v.viewport); any(s, v.colorMask); any(s, v.polygonOffset);
    const z = (g.cap[DEPTHTEST] || g.cap[STENCILTEST]) && depthOf(g, g.draw); if (z) { pull(s, touch(z)); pull(z, s); }
    for (const c of colours(g, g.draw)) pull(touch(c), s);
  }
  const values = (...names) => Object.fromEntries(names.map(n => [n, (g, a) => { g.v[n] = [...a]; }])), partly = g => g.cap[SCISSOR] || (g.v.colorMask && g.v.colorMask.some(x => !x));
  const DO = {                                                                  // what a call does to the numbers; a call that returns false is not made
    ...values('blendColor', 'colorMask', 'depthFunc', 'depthMask', 'depthRange', 'cullFace', 'frontFace', 'polygonOffset', 'stencilFunc', 'stencilOp', 'stencilMask', 'viewport', 'scissor', 'clearColor', 'clearDepth', 'clearStencil', 'lineWidth', 'sampleCoverage'),
    blendFunc: (g, a) => { g.v.blendFunc = [a[0], a[1], a[0], a[1]]; }, blendFuncSeparate: (g, a) => { g.v.blendFunc = [...a]; }, blendEquation: (g, a) => { g.v.blendEquation = [a[0], a[0]]; }, blendEquationSeparate: (g, a) => { g.v.blendEquation = [...a]; },
    enable: (g, a) => { g.cap[a[0]] = true; }, disable: (g, a) => { g.cap[a[0]] = false; }, pixelStorei: (g, a) => { g.store[a[0]] = +a[1]; },
    shaderSource: (g, a) => { a[0].__src = a[1]; }, attachShader: (g, a) => { (a[0].__sh || (a[0].__sh = [])).push(a[1]); }, bindAttribLocation: (g, a) => { any(px(a[0]), a[1] + ':' + a[2]); }, useProgram: (g, a) => { g.prog = a[0]; },
    activeTexture: (g, a) => { g.unit = a[0] - 0x84C0; }, bindTexture: (g, a) => { if (a[0] !== 0x0DE1) strange('a texture that is not flat'); g.tex[g.unit] = a[1]; }, texParameteri: (g, a) => { const t = texAt(g, a[0]); if (t) put(t, a[1], [a[2]]); }, texParameterf: (g, a) => { const t = texAt(g, a[0]); if (t) put(t, a[1], [a[2]]); },
    texImage2D: (g, a) => { const t = texAt(g, a[0]); if (!t) return; const s = px(t), x = a.length > 6 ? a[8] : a[5]; if (a[1] === 0) { start(s); t.__w = a.length > 6 ? a[3] : x.width; t.__h = a.length > 6 ? a[4] : x.height; } for (const v of a) any(s, v); for (const k in g.store) mix(s, k * 7 + g.store[k]); return x == null; },
    texSubImage2D: (g, a) => { const t = texAt(g, a[0]); if (!t) return; const s = px(t), x = a.length > 7 ? a[8] : a[6], w = a.length > 7 ? a[4] : x.width, h = a.length > 7 ? a[5] : x.height; if (a[1] === 0 && a[2] === 0 && a[3] === 0 && w >= t.__w && h >= t.__h) start(s); touch(s); for (const v of a) any(s, v); for (const k in g.store) mix(s, k * 7 + g.store[k]); return false; },
    texStorage2D: (g, a) => { const t = texAt(g, a[0]); if (!t) return; const s = start(px(t)); for (const v of a) any(s, v); t.__w = a[3]; t.__h = a[4]; }, generateMipmap: (g, a) => { const t = texAt(g, a[0]); if (t) mix(px(t), 29); return false; },
    copyTexImage2D: (g, a) => { const t = texAt(g, a[0]), c = colours(g, g.read)[0]; if (!t) return; const s = a[1] ? px(t) : start(px(t)); for (const v of a) any(s, v); if (c) pull(s, c); t.__w = a[5]; t.__h = a[6]; }, copyTexSubImage2D: (g, a) => { const t = texAt(g, a[0]), c = colours(g, g.read)[0]; if (!t) return; for (const v of a) any(px(t), v); if (c) pull(px(t), c); return false; },
    bindFramebuffer: (g, a) => { if (a[0] !== 0x8CA8) g.draw = a[1]; if (a[0] !== 0x8CA9) g.read = a[1]; }, bindRenderbuffer: (g, a) => { g.rb = a[1]; },
    framebufferTexture2D: (g, a) => { const fb = a[0] === 0x8CA8 ? g.read : g.draw; if (fb) (fb.__a || (fb.__a = {}))[a[1]] = a[3]; if (fb && !a[3]) delete fb.__a[a[1]]; }, framebufferRenderbuffer: (g, a) => { const fb = a[0] === 0x8CA8 ? g.read : g.draw; if (fb) (fb.__a || (fb.__a = {}))[a[1]] = a[3]; if (fb && !a[3]) delete fb.__a[a[1]]; },
    renderbufferStorage: (g, a) => { if (g.rb) { const s = start(px(g.rb)); for (const v of a) any(s, v); g.rb.__w = a[2]; g.rb.__h = a[3]; } }, renderbufferStorageMultisample: (g, a) => { if (g.rb) { const s = start(px(g.rb)); for (const v of a) any(s, v); g.rb.__w = a[3]; g.rb.__h = a[4]; } },
    bindBuffer: (g, a) => { if (a[0] === ELEMENT) g.vao.el = a[1]; else if (a[0] === ARRAY) g.arr = a[1]; else g.bufs[a[0]] = a[1]; }, bindVertexArray: (g, a) => { g.base = g.base || g.vao; g.vao = a[0] ? a[0].__vao || (a[0].__vao = vaoNew()) : g.base; },
    bufferData: (g, a) => { const b = a[0] === ELEMENT ? g.vao.el : a[0] === ARRAY ? g.arr : g.bufs[a[0]], x = a[1]; if (!b) return; b.__m = new Map(); if (typeof x === 'number' || x == null) { b.__b = new Uint8Array(x || 0); return false; } const n = x.BYTES_PER_ELEMENT || 1, from = (a[3] || 0) * n, all = ArrayBuffer.isView(x) ? new Uint8Array(x.buffer, x.byteOffset, x.byteLength) : new Uint8Array(x); b.__b = all.slice(from, a[4] ? from + a[4] * n : undefined); return false; },
    bufferSubData: (g, a) => { const b = a[0] === ELEMENT ? g.vao.el : a[0] === ARRAY ? g.arr : g.bufs[a[0]], x = a[2]; if (!b || !b.__b) return false; b.__m = new Map(); const n = x.BYTES_PER_ELEMENT || 1, from = (a[3] || 0) * n, all = ArrayBuffer.isView(x) ? new Uint8Array(x.buffer, x.byteOffset, x.byteLength) : new Uint8Array(x); b.__b.set(all.subarray(from, a[4] ? from + a[4] * n : undefined), a[1]); return false; },
    vertexAttribPointer: (g, a) => { const q = g.vao.at[a[0]] || (g.vao.at[a[0]] = {}); Object.assign(q, { buf: g.arr, size: a[1], type: a[2], norm: a[3], stride: a[4], off: a[5] }); }, vertexAttribIPointer: (g, a) => { const q = g.vao.at[a[0]] || (g.vao.at[a[0]] = {}); Object.assign(q, { buf: g.arr, size: a[1], type: a[2], norm: 2, stride: a[3], off: a[4] }); },
    enableVertexAttribArray: (g, a) => { (g.vao.at[a[0]] || (g.vao.at[a[0]] = {})).on = true; }, disableVertexAttribArray: (g, a) => { (g.vao.at[a[0]] || (g.vao.at[a[0]] = {})).on = false; }, vertexAttribDivisor: (g, a) => { (g.vao.at[a[0]] || (g.vao.at[a[0]] = {})).div = a[1]; },
    clear: (g, a) => { const s = sink(); mix(s, 31); if (a[0] & COLOR) { any(s, g.v.clearColor); const q = partly(g); if (q) { any(s, g.v.scissor); any(s, g.v.colorMask); } for (const c of colours(g, g.draw)) pull(q ? touch(c) : start(c), s); } if (a[0] & (DEPTH | STENCIL)) { const z = depthOf(g, g.draw); if (z) { if (!g.cap[SCISSOR] && (!g.v.depthMask || g.v.depthMask[0])) start(z); touch(z); mix(z, a[0]); any(z, g.v.clearDepth); any(z, g.v.clearStencil); } } return false; },
    blitFramebuffer: (g, a) => { if (!(a[8] & COLOR)) return false; const s = sink(), from = colours(g, g.read)[0], [w, h] = sizeOf(g, g.draw), all = min(a[4], a[6]) <= 0 && min(a[5], a[7]) <= 0 && max(a[4], a[6]) >= w && max(a[5], a[7]) >= h && !g.cap[SCISSOR]; mix(s, 37); for (const v of a) any(s, v); if (g.cap[SCISSOR]) any(s, g.v.scissor); if (from) pull(s, from); for (const c of colours(g, g.draw)) pull(all ? start(c) : touch(c), s); return false; },
    readPixels: (g, a) => { const q = sink(), c = colours(g, g.read)[0]; if (c) pull(q, c); for (let i = 0; i < 6; i++) num(q, a[i]); if (ArrayBuffer.isView(a[6])) pattern(q, new Uint8Array(a[6].buffer, a[6].byteOffset, a[6].byteLength & ~3)); else strange('gl.readPixels into a buffer'); return false; },
    drawArrays: (g, a, id) => { drawn(g, id, [a[0], a[2]], a[1], a[2]); return false; }, drawArraysInstanced: (g, a, id) => { drawn(g, id, [a[0], a[2], a[3]], a[1], a[2]); return false; },
    drawElements: (g, a, id) => { drawn(g, id, [a[0], a[1], a[2]], 0, a[1], [a[2], a[3]]); return false; }, drawElementsInstanced: (g, a, id) => { drawn(g, id, [a[0], a[1], a[2], a[4]], 0, a[1], [a[2], a[3]]); return false; },
  };
  const AFTER = {                                                               // what is known only when the call was made
    linkProgram: (gl, a) => { const p = a[0], s = px(p); for (const q of p.__sh || []) any(s, q.__src || ''); p.__samplers = []; for (let i = 0, n = gl.getProgramParameter(p, 0x8B86) || 0; i < n; i++) { const q = gl.getActiveUniform(p, i); if (q && SAMPLERS.has(q.type)) p.__samplers.push(q.name.replace(/\[0\]$/, '')); } p.__units = new Map(); },
    getUniformLocation: (gl, a, loc) => { if (loc) { loc.__p = a[0]; loc.__n = String(a[1]).replace(/\[0\]$/, ''); } },
  };
  const PLAIN = /^(get(Parameter|Error|Extension|SupportedExtensions|ContextAttributes|Shader\w*|Program\w*|Active(Attrib|Uniform)|AttribLocation|FramebufferAttachmentParameter|RenderbufferParameter|TexParameter|VertexAttrib\w*|InternalformatParameter|SyncParameter)|is[A-Z]\w*|create\w+|delete\w+|compileShader|detachShader|validateProgram|checkFramebufferStatus|hint|finish|flush|fenceSync|clientWaitSync|waitSync|invalidateFramebuffer|drawBuffers|readBuffer|makeXRCompatible)$/;
  for (const T of [window.WebGL2RenderingContext, window.WebGLRenderingContext].filter(Boolean)) {
    const P = T.prototype;
    for (const k of Object.getOwnPropertyNames(P)) {
      const d = Object.getOwnPropertyDescriptor(P, k), was = d.value, id = word('gl.' + k); if (typeof was !== 'function' || k === 'constructor' || PLAIN.test(k)) continue;
      const to = DO[k], after = AFTER[k];
      P[k] = to ? function (...a) { if (to(kept(this), a, id) === false) return; return was.apply(this, a); }
        : after ? function (...a) { const r = was.apply(this, a); after(this, a, r); return r; }
        : /^uniform(Matrix)?[1-4]/.test(k) ? function (loc, ...a) { if (!loc) return; const p = loc.__p, n = loc.__n; if (!p) return strange('a uniform nobody asked for by name'); if ((p.__samplers || []).includes(n)) p.__units.set(n, a[0].length ? a[0][0] : a[0]); else put(p, n, a); }
        : /^vertexAttrib[1-4]/.test(k) ? function (i, ...a) { const g = kept(this); (g.vao.at[i] || (g.vao.at[i] = {})).v = a.map(x => typeof x === 'number' ? x : [...x]); return was.call(this, i, ...a); }
        : function (...a) { strange('gl.' + k); return was.apply(this, a); };
    }
  }

  // ---------- one picture ----------
  // The frame's own canvas and the finished one begin anew with every picture: the engine covers both from edge to edge
  const hex = v => (v >>> 0).toString(16).padStart(8, '0');
  PR.print = async t => {
    if (!WARMED) await drawAt(t);                                               // a page draws its first picture twice (core.js, drawAt)
    now++;
    const main = kept(drawingContext).main; start(main.color); start(main.depth); anew(outX);
    await drawAt(t); composite(t);
    return hex(outX.__s.a) + hex(outX.__s.b);
  };
})();
