// words.js: which words of a film's calls change nothing in the picture? FOR ASKING ONLY, like shapes.js and seen.js: no page
// loads this file by itself; render.mjs --words puts it into pages of its own, after the scene (src/prod/wordcheck.py says it in words).
//
// Why: a drawing takes any word. One that a view does not know, one that is spelled otherwise, one that stands a bracket too
// far out, a place [x, y] that is spread into the words: each is taken without a sound, and the picture simply lacks the thing.
// How: the film's own calls of the kit's functions are met on their way (who calls is read from the stack), and a word of a call is
// left out, or given another value. The picture's number (prints.js: all that is painted, without painting it) says whether
// anything came of it. Many words can be asked at once: when the picture stays as it is, none of them does anything in it.
//
//   WD.wrap(names, tables)       meet these functions of the kit, and the functions in these tables of it
//   await WD.note(t)             the picture's number and the film's calls in it: { print, calls: [[function, place, [[way, others, value] …]] …] }
//                                place: where the film calls, line by line ("seg-1.js:138:22 < seg-1.js:140:5"); way: which word
//                                ("2.him.elbowOut": of the third argument; "2.oars[].deep": of each entry of a list); others: the words
//                                beside it that are texts (view: 'side'), because what a view knows is asked view by view (key, the name
//                                of a line's own chance, says nothing of it). What the kit itself gave back (a place, a whole figure) is not the film's words
//   await WD.other(t, [[function, place, way, how] …])      the picture's number when these words are otherwise: how 'out' (left out), 'far' (a number
//                                that is clearly another one), 'turn' (0 for a number, 1 for 0; a flag turned; a text nobody knows); 'stopped'
//                                when the drawing stops at it
(() => {
  const WD = window.WD = {}, plain = x => !!x && typeof x === 'object' && Object.getPrototypeOf(x) === Object.prototype;
  const SCENE = PROJECT.sceneSrc.replace(/^(\.\.?\/)+/, ''), FILM = [...document.scripts].map(s => s.src || '').find(u => u.endsWith('/' + SCENE)).replace(/[^/]*$/, ''), DEEP = 4, LONG = 60;
  // what the kit gave back to the film in this picture: a figure, a place, with all that is in it, and what the functions in it give back
  let given = new WeakSet(), whole = [];
  function mark(x, deep = 0) {
    if (!x || (typeof x !== 'object' && typeof x !== 'function') || given.has(x) || deep > DEEP) return; given.add(x);
    if (!plain(x)) { if (Array.isArray(x) && x.length <= LONG) for (const v of x) mark(v, deep + 1); return; }
    if (Object.keys(x).length > 2) whole.push(x);
    for (const [k, v] of Object.entries(x)) if (typeof v === 'function' && !v.__met && !Object.isFrozen(x)) { const f = function (...a) { const r = v.apply(this, a); if (calls) mark(r); return r; }; f.__met = true; given.add(x[k] = Object.assign(f, v)); } else mark(v, deep + 1);
  }
  // the words of an object that came with such a thing, spread into it: { ...him, tall: 5 }
  const spread = x => { const out = new Set(); for (const g of whole) { const k = Object.keys(g), same = k.filter(q => q in x && Object.is(g[q], x[q])); if (same.length > 2 && same.length * 2 > k.length) for (const q of same) out.add(q); } return out; };
  let calls = null, other = null;                                              // while a picture is noted; while words of it are other ones: call → [[way, how] …]

  // who calls: the lines of the film on the way here, when it is the film itself that calls; '' when it is the kit
  const lines = (from, n) => {
    const was = [Error.stackTraceLimit, Error.prepareStackTrace], o = {}; Error.stackTraceLimit = n; Error.prepareStackTrace = (_, s) => s;
    try { Error.captureStackTrace(o, from); return o.stack; } finally { [Error.stackTraceLimit, Error.prepareStackTrace] = was; }
  };
  const film = s => String(s.getFileName() || '').startsWith(FILM);
  const place = from => { const s = lines(from, 1); if (!s.length || !film(s[0])) return ''; return lines(from, LONG).filter(film).map(q => `${q.getFileName().slice(FILM.length)}:${q.getLineNumber()}:${q.getColumnNumber()}:${q.getFunctionName() || ''}`).join(' < '); };

  // the words of an argument
  const texts = x => Object.entries(x).filter(([k, v]) => typeof v === 'string' && k !== 'key').map(([k, v]) => `${k}: '${v}'`);
  const brief = (_, q) => typeof q === 'number' ? +q.toFixed(3) : typeof q === 'function' ? 'a function' : q;
  const written = v => { try { return JSON.stringify(v, brief); } catch { return 'a thing (it holds itself)'; } };      // (the state of a room that knows its own parts, and they it)
  const shown = v => typeof v === 'function' ? 'a function' : typeof v === 'number' ? String(+v.toFixed(3)) : v === undefined ? 'undefined' : written(v);
  function walk(x, way, others, out, deep) {
    if (given.has(x)) return;
    if (Array.isArray(x)) { if (x.length <= LONG) for (const v of x) if (v && typeof v === 'object') walk(v, way + '[]', others, out, deep + 1); return; }
    if (!plain(x) || deep > DEEP) return;
    const mine = texts(x), its = spread(x);
    for (const [k, v] of Object.entries(x)) {
      if (its.has(k) || v && given.has(v)) continue;
      const at = `${way}.${k}`, beside = [...others, ...mine.filter(w => !w.startsWith(k + ':'))];
      const inner = plain(v) || (Array.isArray(v) && v.length <= LONG && v.some(q => plain(q) || (Array.isArray(q) && q.some(plain))));
      if (inner && deep < DEEP) walk(v, at, beside, out, deep + 1); else out.push([at, beside.join(', '), v]);
    }
  }
  // another value than this one (a list of numbers: each of them)
  const turned = (v, how) => typeof v === 'number' ? (how === 'turn' ? (v ? 0 : 1) : Math.abs(v) > .5 ? v * .4 : v + .6) : typeof v === 'boolean' ? !v : typeof v === 'string' ? '~' : Array.isArray(v) && v.length <= LONG ? v.map(q => turned(q, how)) : v;
  // the same argument with one word of it left out, or with another value; only what lies on the way there is copied
  function cut(x, way, how) {
    if (!way.length) return x;
    const [k, ...rest] = way;
    if (k === '[]') return Array.isArray(x) ? x.map(v => cut(v, rest, how)) : x;
    if (!plain(x) || !(k in x)) return x;
    const y = { ...x };
    if (rest.length) y[k] = cut(x[k], rest, how); else if (how === 'out') delete y[k]; else y[k] = turned(x[k], how);
    return y;
  }
  const steps = way => { const [n, ...rest] = way.split(/\.|(?=\[\])/); return [+n, rest]; };

  const meet = (name, was) => {
    if (was.__met) return was;
    const g = function (...a) {
      if (!calls && !other) return new.target ? Reflect.construct(was, a) : was.apply(this, a);
      const at = place(g);
      if (at && calls) { const key = name + ' ' + at; let q = calls.get(key); if (!q) calls.set(key, q = [name, at, new Map()]); a.forEach((x, i) => { const out = []; walk(x, String(i), [], out, 0); for (const [way, beside, v] of out) { const w = way + '|' + beside; const had = q[2].get(w); if (!had || !had[2]) q[2].set(w, [way, beside, v]); } }); }
      if (at && calls && !new.target) { const r = was.apply(this, a); mark(r); return r; }
      if (at && other) for (const [way, how] of other.get(name + ' ' + at) || []) { const [n, rest] = steps(way); if (n < a.length) a[n] = cut(a[n], rest, how); }
      return new.target ? Reflect.construct(was, a) : was.apply(this, a);
    };
    g.__met = true;
    return Object.assign(g, was);
  };
  WD.wrap = (names, tables) => {
    let n = 0;
    for (const k of names) if (typeof window[k] === 'function' && !window[k].__met) { window[k] = meet(k, window[k]); n++; }
    for (const k of tables) { let o; try { o = (0, eval)(k); } catch { continue; } if (!plain(o) || Object.isFrozen(o)) continue; for (const [m, f] of Object.entries(o)) if (typeof f === 'function' && !f.__met) { try { o[m] = meet(`${k}.${m}`, f); n++; } catch { /* a table that is not to be changed */ } } }
    return n;
  };
  WD.note = async t => {
    calls = new Map(); given = new WeakSet(); whole = [];
    try { const print = await PR.print(t); return { print, calls: [...calls.values()].map(([fn, at, words]) => [fn, at, [...words.values()].map(([way, beside, v]) => [way, beside, shown(v).slice(0, 80), typeof v, !v || v === 'none'])]) }; } finally { calls = null; }
  };
  WD.other = async (t, list) => {
    other = new Map();
    for (const [fn, at, way, how] of list) { const key = fn + ' ' + at; if (!other.has(key)) other.set(key, []); other.get(key).push([way, how]); }
    try { return await PR.print(t); } catch (e) { return 'stopped'; } finally { other = null; }
  };
})();
