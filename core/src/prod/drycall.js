#!/usr/bin/env node
// drycall.js: run calls of the kit WITHOUT a picture (Video production, functions VP10, VP11 and VP14). drycall.py starts it.
//
// It reads one job from stdin: { search, engine: [files], page: [p5's own files], rig: <folder>, files: [more scripts], moments, want,
//                                calls: [{ code, names, at: [seconds], span: [from, to] }] }
// and prints one JSON object: { broken: [[file, message], …], calls: [{ state, message, camera, idle }, …] }; always exit 0.
//
// Why: whether the kit has a camera, a way or a sound of a thing "under that name" is not to be read off its words: `sky`,
// a word may stand somewhere in the kit, and no camera knows it. What a call does is known by
// running it: the engine's own files and the kit's own files are loaded here as the page loads them, only the paint and the
// canvas are stand-ins that take everything and draw nothing.
//   state   runs:    at one of its seconds the call comes to its end
//           stops:   at every second it throws: the picture would stop there (message: the kit's words). With an open place in the call: when
//                    the kit itself says the same words whatever stands there. Or a film's own file (files) uses a name nobody defines
//           unsure:  it throws, but an open place of the call ("…", "<his way up>", a name only its writer knows) may be the reason;
//                    or a file of the kit did not load here (broken), and the call needs it
//           unread:  it is no JavaScript · slow: it is still drawing after LIMIT ms, so it runs
//   camera  true when the call sets a camera, or gives one back
//   by      (stops) [the kit's function that stopped it, its file]: whose it is says who can bring the name that is not there
//   idle    [[function, where, word], …]: a word of the call that changes nothing: neither what the call gives back, nor the camera,
//           nor one stroke of what it draws, at any of the seconds. The kit does not look at it. (A word that is the function's own
//           default changes nothing either, and is right: `yardRoom(t, 'room')`.)
// A job may want something else of its calls instead, for each second at which they run:
//   want: 'painted'  →  painted: [a number made of every stroke it paints]: two calls with the same numbers paint the same (layout.py)
//   want: 'values'   →  values: [what the call gives back] (events.py)
const vm = require('vm'), fs = require('fs'), path = require('path');
const job = JSON.parse(fs.readFileSync(0, 'utf8')), began = Date.now();
const LIMIT = job.want ? 15000 : 1500, WHOLE = job.want ? 150000 : 60000;      // (a call of the kit takes a millisecond, a whole picture half a second)

// ---------- what stands for the paint, the canvas and every name nobody defines ----------
let ink = 0;                                        // a sum over all that is painted: two calls that paint the same have the same
const mark = v => {
  if (typeof v === 'number') ink = (ink * 33 + (Number.isFinite(v) ? v : 7)) % 1000003;
  else if (typeof v === 'string') for (let i = 0; i < v.length; i++) ink = (ink * 33 + v.charCodeAt(i)) % 1000003;
  else if (Array.isArray(v)) v.forEach(mark);
  else if (v && typeof v === 'object') for (const k of Object.keys(v)) { mark(k); mark(v[k]); }
};
const plain = v => typeof v !== 'function' && !(v && v[STAND]);
const STAND = Symbol('stand-in'), body = function () {};
const U = new Proxy(body, {
  get: (t, k) => k === STAND ? true : k === Symbol.toPrimitive ? () => NaN : k === Symbol.iterator ? function* () {} : k === 'then' || k === 'toJSON' ? undefined : U,
  apply: (t, self, a) => { a.filter(plain).forEach(mark); return U; },
  set: (t, k, v) => { if (plain(v)) mark(v); return true; },
  construct: () => U, has: () => true, deleteProperty: () => true,
});
// An ordinary page's global where node can make one: in node's own box every look at Math goes through a guard, and a whole picture
// looks some ten million times: it takes five times as long there.
const box = vm.createContext(vm.constants && vm.constants.DONT_CONTEXTIFY || {});
Object.assign(box, { console: { log() {}, warn() {}, error() {}, info() {} }, URLSearchParams, performance, structuredClone, location: { search: job.search }, document: U, addEventListener() {} });
box.window = box.self = box;
box.random = (a, b) => Array.isArray(a) ? a[0] : b !== undefined ? (a + b) / 2 : a !== undefined ? a / 2 : .5;      // the middle: the same at every call
box.noise = () => .5; box.randomSeed = box.noiseSeed = () => {};
// p5's own arithmetic is arithmetic: a stand-in for abs(x) is no number, and what is reckoned with it was "broken" here and whole in the browser
const { abs, ceil, floor, exp, log, pow, sqrt, hypot, sin, cos, tan, asin, acos, atan, atan2, PI } = Math, flat = a => Array.isArray(a[0]) ? a[0] : a;
const within = (v, a, b) => Math.min(Math.max(v, a), b), map = (v, a, b, c, d, held) => { const to = (v - a) / (b - a) * (d - c) + c; return held ? within(to, Math.min(c, d), Math.max(c, d)) : to; };
Object.assign(box, { abs, ceil, floor, exp, log, pow, sqrt, sin, cos, tan, asin, acos, atan, atan2, map, constrain: within, min: (...a) => Math.min(...flat(a)), max: (...a) => Math.max(...flat(a)),
  round: (v, d = 0) => Math.round(v * 10 ** d) / 10 ** d, sq: v => v * v, lerp: (a, b, k) => a + (b - a) * k, norm: (v, a, b) => (v - a) / (b - a), fract: v => v - Math.floor(v), mag: (x, y) => hypot(x, y),
  dist: (...q) => q.length > 4 ? hypot(q[3] - q[0], q[4] - q[1], q[5] - q[2]) : hypot(q[2] - q[0], q[3] - q[1]), degrees: v => v * 180 / PI, radians: v => v * PI / 180,
  PI, TWO_PI: PI * 2, TAU: PI * 2, HALF_PI: PI / 2, QUARTER_PI: PI / 4 });
const run = (code, ms = 20000) => vm.runInContext(code, box, { timeout: ms });
// A name nobody defines is p5's or the canvas's (a stand-in), or one of the call's own that only its writer knows (own: an open place).
// In a film's own file (a layout, a part) it may be a helper spelled wrong, and there the browser stops: so what the engine and the kit
// don't use, and p5 and the browser don't have, is nobody's (lent: the names that got a stand-in since the kit was loaded).
const BROWSER = new Set(('window self document globalThis navigator screen location history performance crypto console URL Blob Image Path2D ImageData ImageBitmap OffscreenCanvas DOMMatrix '
  + 'DOMPoint DOMRect DOMParser Element Node Event CustomEvent HTMLElement HTMLImageElement HTMLCanvasElement CanvasRenderingContext2D WebGLRenderingContext WebGL2RenderingContext FontFace '
  + 'AudioContext Audio TextEncoder TextDecoder Worker XMLHttpRequest FileReader AbortController fetch localStorage sessionStorage alert atob btoa getComputedStyle matchMedia createImageBitmap '
  + 'requestAnimationFrame cancelAnimationFrame requestIdleCallback queueMicrotask setTimeout clearTimeout setInterval clearInterval devicePixelRatio innerWidth innerHeight PI').split(' '));
const text = files => (files || []).map(f => { try { return fs.readFileSync(f, 'utf8'); } catch (e) { return ''; } }).join('\n');
const lent = new Set(), loaded = []; let film = false, theirs = null, p5 = null;
function nobodys() {
  if (!lent.size) return [];
  theirs = theirs || new Set(text(loaded).replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*/g, ' ').match(/[A-Za-z_$][\w$]*/g));
  const out = [...lent].filter(n => !theirs.has(n) && !BROWSER.has(n) && !(n.length > 2 && new RegExp('(?<![\\w$])' + n.replace(/\$/g, '\\$') + '(?![\\w$])').test(p5 = p5 ?? text(job.page))));
  lent.clear(); for (const n of out) delete box[n];          // the next one that uses it is told too
  return out;
}
const said = names => names.map(n => `${n} is not defined`).join(', ') + ': the kit, the engine and p5 have no such name';
function tolerant(fn, own, put) {
  let was = null; const met = new Set();
  for (let i = 0; i < 300; i++) {
    try { return { value: fn() }; } catch (e) {
      const m = e && e.name === 'ReferenceError' && /^([\w$]+) is not defined$/.exec(e.message);
      // a file that was stopped half way can't be loaded a second time ("already declared"): what stopped it is the reason
      if (was && /has already been declared$/.test(e && e.message)) return { threw: was };
      if (!m || met.has(m[1])) return { threw: e };                  // (met: a stand-in does not help, its file was stopped before it)
      met.add(m[1]); was = was || e;
      if (own && own.names.has(m[1])) { own.open.add(m[1]); box[m[1]] = put; } else { box[m[1]] = U; if (film) lent.add(m[1]); }
    }
  }
  return { threw: new Error('too many names nobody defines') };
}
const broken = [];
const load = f => {
  const r = tolerant(() => new vm.Script(fs.readFileSync(f, 'utf8'), { filename: f }).runInContext(box, { timeout: 20000 }));
  const lost = nobodys();
  if (r.threw || lost.length) broken.push([path.basename(f), r.threw ? String((r.threw && r.threw.message) || r.threw).slice(0, 200) : said(lost)]);
  if (!film) loaded.push(f);
};
job.engine.forEach(load);
const begun = [], paintLess = (...a) => { a.filter(plain).forEach(mark); };
box.__paintLess = paintLess; box.__begun = begun;
run('for (const n of ["paint", "paintAt", "inkLine", "glow", "flash", "flushBrush", "flushLetters", "letter", "sfx"]) if (typeof window[n] === "function") window[n] = __paintLess;'
  + 'if (typeof camBegin === "function") { const begin = camBegin; camBegin = (...a) => { __begun.push(a); const c = begin(...a); if (window.__atCam) throw __atCam; return c; }; }');        // (__atCam: only the camera is asked, events.py)
load(path.join(job.rig, 'brand.js'));
const listed = tolerant(() => run('typeof BRAND === "undefined" ? [] : BRAND.files')).value || [];
for (const f of listed) load(path.join(job.rig, f));
// The page's table of moments, {} when it has none, as in the browser (studio.html): the kit's helpers read it by themselves. A name that is looked up
// and is not there is noted (missed): the kit's own words for it are JavaScript's, "Cannot read properties of undefined".
const missed = new Set();
const watched = (v, name = '') => {
  if (!v || typeof v !== 'object' || Array.isArray(v)) return v;
  for (const k of Object.keys(v)) watched(v[k], name + k + '.');
  return Object.setPrototypeOf(v, new Proxy(Object.getPrototypeOf(v), { get: (t, k, self) => typeof k === 'symbol' || k in t || k === 'toJSON' || k === 'then' ? Reflect.get(t, k, self) : void missed.add(name + k) }));
};
box.MOMENTS = watched(run('(' + JSON.stringify(job.moments || {}) + ')'));
const lacks = e => e && e.name === 'TypeError' && missed.size ? ` (the table "The moments" has no ${[...missed].slice(0, 6).join(', ')})` : '';
film = !!(job.files || []).length;
for (const f of job.files || []) load(f);

// ---------- one call ----------
// Its open places: "k: …" and "<the last haystack>" are one value nobody has written yet, "f(sec, …)" is some more of them.
// "const go = s => aWay(s, 'meadow')" is run as its value, and a function of the second is asked for its second.
function read(code) {
  let open = false, more = false;
  code = code.replace(/^\s*(?:const|let|var)\s+[A-Za-z_$][\w$]*\s*=\s*/, '').replace(/;\s*$/, '').replace(/<[^<>\n]*>/g, () => { open = true; return ' __open '; })
    .replace(/\{\s*…\s*,/g, '{').replace(/,\s*…\s*(?=\})/g, '').replace(/\{\s*…\s*\}/g, '{}')
    .replace(/(:\s*)…/g, (m, a) => { open = true; return a + '__open'; })
    .replace(/…/g, () => { more = true; return '...__more'; });
  return { code, open, more };
}
const show = v => { try { return JSON.stringify(v, (k, x) => x && x[STAND] ? '?' : typeof x === 'function' ? 'f' : typeof x === 'number' ? (Number.isFinite(x) ? +x.toFixed(4) : 'NaN') : x); } catch (e) { return '~'; } };
const cam = v => v && typeof v === 'object' && !v[STAND] && ['cx', 'cy', 'zoom'].every(k => typeof v[k] === 'number');
const outcome = fn => { begun.length = 0; ink = 0; const r = tolerant(fn); return r.threw ? 'threw ' + r.threw.message : [show(r.value), show(begun), ink].join(' '); };
const LABEL = /^(key|tag|name|[a-z]+Name)$/;          // a word the caller makes up: the wobble's key, the probe's name

const inKit = e => {
  const line = String(e && e.stack || '').split('\n').slice(1).find(l => l.includes(job.rig + path.sep)), m = line && /^\s*at (?:(?:Object\.|new )?([\w$]+) \()?.*?([^/\\]+):\d+:\d+\)?$/.exec(line);
  return m ? [m[1] || '', m[2]] : [];
};

function one(c) {
  // the names the call itself uses: not a word under a key ("push: .26"), nor what stands behind a dot (P.at). Such a word is often also the
  // name of something the kit paints with, and an open place put there stopped the picture ("push is not a function")
  const got = read(c.code), names = new Set(c.code.replace(/'[^'\n]*'|"[^"\n]*"/g, '').replace(/\.{3}/g, ' ').replace(/\.\s*[A-Za-z_$][\w$]*/g, ' ')
    .replace(/(?<=[{,]\s*)[A-Za-z_$][\w$]*(?=\s*:)/g, ' ').match(/[A-Za-z_$][\w$]*/g) || []);
  const typed = new Set([...c.code.matchAll(/'([^'\n]*)'|"([^"\n]*)"/g)].map(m => m[1] ?? m[2]));       // the words the page writes (not one a call gives back)
  const arrow = /^\s*(?:[A-Za-z_$][\w$]*|\([\w$\s,]*\))\s*=>/.test(got.code);
  let script; try { script = new vm.Script('with (__with) (' + got.code + '\n)' + (arrow ? '(sec)' : ''), { filename: 'call' }); } catch (e) { return { state: 'unread', message: e.message }; }
  const made = [], wraps = {}; let lost = '';
  for (const n of c.names || []) {
    let f; try { f = run(n); } catch (e) { lost = lost || n; continue; }
    if (typeof f === 'function' && !f[STAND]) wraps[n] = (...a) => { made.push([n, f, a]); return f(...a); };
  }
  box.__with = wraps;
  const own = { names, open: new Set() }, values = [U, .5, c.span || [0, 1]], said = new Set();
  const tries = got.more ? [[], ...[1, 2, 3, 4].flatMap(n => values.map(v => Array(n).fill(v)))] : values.map(v => [v]);
  let camera = false, ran = 0, last = '', kits = true, by = []; const idle = new Map(), wanted = [];
  for (const at of c.at) {
    Object.assign(box, { sec: at, t: at, s: at, lt: at - (c.span || [0])[0], len: c.span ? c.span[1] - c.span[0] : 1 });
    for (const [i, more] of tries.entries()) {
      const v = more.length ? more[0] : U;
      box.__open = v; box.__more = more; for (const n of own.open) box[n] = v;
      made.length = begun.length = 0; ink = 0; missed.clear(); const since = Date.now();
      const r = tolerant(() => script.runInContext(box, { timeout: LIMIT }), own, v);
      if (r.threw && r.threw.code === 'ERR_SCRIPT_EXECUTION_TIMEOUT') { ran = -1; break; }
      if (r.threw) { last = String((r.threw && r.threw.message) || r.threw) + lacks(r.threw); by = inKit(r.threw); said.add(last); kits = kits && !/^(Type|Range|Syntax)Error$/.test(r.threw.name); }      // (the kit's own words, or JavaScript's)
      else {
        ran++; camera = camera || begun.length > 0 || !!cam(r.value);
        if (job.want) { wanted.push(job.want === 'painted' ? ink : JSON.parse(show(r.value) ?? 'null')); break; }
        if (Date.now() - since < LIMIT / 4) words(made.slice(), idle, typed); else idle.clear(), ran = -1;      // (a whole picture: its words are not tried one by one)
        break;
      }
      if (i === 0 && !got.open && !got.more && !own.open.size) break;       // nothing open: one try says it
    }
    if (ran < 0) break;
  }
  for (const n of own.open) delete box[n];
  if (job.want) return { state: ran > 0 ? 'runs' : ran < 0 ? 'slow' : 'stops', message: last || lost, camera, [job.want]: wanted };
  if (broken.length && (lost || !ran)) return { state: 'unsure', message: last || `${lost} stands in a file that did not load`, camera };
  if (!ran) return { state: !(got.open || got.more || own.open.size) || kits && said.size === 1 ? 'stops' : 'unsure', message: last, by, camera };
  return { state: ran < 0 ? 'slow' : 'runs', camera, idle: ran < 0 ? [] : [...idle.values()].filter(x => x.idle).map(x => x.what) };
}
// Each word of each call the page itself writes, in turn put wrong (a word on its own) or left out (a word under a key): is anything different?
function words(made, idle, typed) {
  const seen = new Set(), usual = (f, x) => new RegExp(`(?:[^=!<>]=|\\?\\?|\\|\\|)\\s*['"]${x.replace(/[.]/g, '\\.')}['"]`).test(String(f));      // what it takes anyway
  for (const [n, f, a] of made) {
    const id = n + show(a.map(x => typeof x === 'string' ? x : x && typeof x === 'object' && !Array.isArray(x) && !x[STAND] ? Object.entries(x).filter(e => typeof e[1] === 'string') : 0));
    if (seen.has(id)) continue; seen.add(id);
    let base = null; const same = b => { base = base ?? outcome(() => f(...a)); return outcome(() => f(...b)) === base; };
    a.forEach((x, i) => {
      if (typeof x === 'string' && typed.has(x) && /^[A-Za-z_][\w.-]*$/.test(x) && !usual(f, x)) note(`${id} ${i}`, [n, '', x], () => same(a.map((y, j) => j === i ? 'no-such-word' : y)));
      else if (x && typeof x === 'object' && !Array.isArray(x) && !x[STAND]) for (const k of Object.keys(x)) {
        if (typeof x[k] !== 'string' || !typed.has(x[k]) || LABEL.test(k) || usual(f, x[k])) continue;
        note(`${id} ${i} ${k}`, [n, k, x[k]], () => same(a.map((y, j) => { if (j !== i) return y; const z = { ...y }; delete z[k]; return z; })) && same(a.map((y, j) => j === i ? { ...y, [k]: 'no-such-word' } : y)));
      }
    });
  }
  function note(id, what, test) { const was = idle.get(id); if (!was) idle.set(id, { what, idle: test() }); else if (was.idle) was.idle = test(); }
}
function called(c) {
  if (Date.now() - began > WHOLE) return { state: 'slow', camera: false, idle: [] };
  const got = one(c), lost = nobodys();
  return lost.length ? { ...got, state: 'stops', message: said(lost) } : got;
}
const calls = job.calls.map(called);
process.stdout.write(JSON.stringify({ broken, calls }) + '\n');
