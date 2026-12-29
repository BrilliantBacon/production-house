#!/usr/bin/env node
// partcheck.js: read the part files of a video made in segments WITHOUT the engine (Video production, functions VP14
// and VP15; plan/production/storyboard-long.md §7). src/prod/blocking.py runs it before every sheet (prodlib.check_parts).
//
// usage: node src/prod/partcheck.js <piece folder> <part file>:<start s>:<end s> [<part file>:<start s>:<end s> …]
// prints one JSON object: {"errors": [[file, message], …], "warnings": [[file, message], …]}; always exit 0.
//
// Why: every part file is loaded into one page. A part that does not parse stops every maker's sheet; a name declared
// at the top level of one part silently replaces the same name of another; a shot registered at a time inside another
// segment silently takes that segment's frames. None of the three is seen on the part's own maker's sheet.
// What it holds, per part:
//   1. it parses;
//   2. it declares no name at its top level: the whole part is inside one function, (() => { … })();, as the empty
//      start was written;
//   3. it registers at least one shot; every shot's time lies inside the part's own segment; the first one is the
//      segment's first frame.
// How: the part runs in an empty sandbox where every name it does not define (the kit, the engine, the page) is a
// stand-in that can be called and read and does nothing, and shots() only writes the times down. A time that depends
// on a stand-in cannot be read (a warning, not an error): the check is against a slip, and never judges a picture.
const vm = require('vm'), fs = require('fs'), path = require('path');

const [dir, ...specs] = process.argv.slice(2);
const errors = [], warnings = [];
const g = t => String(+(+t).toFixed(2));

function standIn() {
  const U = new Proxy(function () {}, {
    get: (t, k) => k === Symbol.toPrimitive ? () => NaN : k === Symbol.iterator ? function* () {} : k === 'then' ? undefined : U,
    apply: () => U, construct: () => U, has: () => true, set: () => true, deleteProperty: () => true,
  });
  return U;
}
const REAL = { Math, Number, String, Array, Object, JSON, Boolean, Symbol, Map, Set, Date, RegExp, Error, parseFloat, parseInt, isFinite, isNaN,
  Infinity, NaN, undefined };

for (const spec of specs) {
  const m = spec.match(/^(.+):([0-9.]+):([0-9.]+)$/);
  if (!m) { warnings.push(['-', `"${spec}" is not <file>:<start>:<end>`]); continue; }
  const file = m[1], a = +m[2], b = +m[3];
  let src;
  try { src = fs.readFileSync(path.join(dir, file), 'utf8'); } catch (e) { errors.push([file, 'the file cannot be read']); continue; }
  // 1. it parses (as the page would read it: a classic script)
  let script;
  try { script = new vm.Script(src, { filename: file }); } catch (e) {
    const where = String(e.stack || '').split('\n')[0].match(/:(\d+)$/);
    errors.push([file, `does not parse${where ? ` (line ${where[1]})` : ''}: ${e.message}. While it stands, no sheet of this video renders`]);
    continue;
  }
  // 2. no name at the top level: var and function names become names of the page; let, const and class names collide
  const ctx = vm.createContext({});
  const before = new Set(Object.getOwnPropertyNames(vm.runInContext('this', ctx)));
  try { script.runInContext(ctx, { timeout: 5000 }); } catch (e) { /* the kit is not here: only the declarations matter */ }
  const names = Object.getOwnPropertyNames(vm.runInContext('this', ctx)).filter(k => !before.has(k));
  let again = '';
  try { script.runInContext(ctx, { timeout: 5000 }); } catch (e) { if (e && e.name === 'SyntaxError') again = e.message; }
  const lexical = again.match(/Identifier '([^']+)' has already been declared/);
  if (names.length || lexical) {
    errors.push([file, `declares ${[...names, ...(lexical ? [lexical[1]] : [])].slice(0, 4).join(', ')} at its top level: put the whole part inside one ` +
      `function, (() => { … })();, as the empty start was written (every part is loaded into one page, and a name of one part would ` +
      `replace the same name of another)`]);
    continue;
  }
  // 3. its shots: inside its own segment, the first on the segment's first frame
  const times = [], U = standIn();
  const shots = list => { try { for (const s of list) times.push(Number(s && s[0])); } catch (e) { times.push(NaN); } };
  const store = {};
  const scope = new Proxy(store, {
    has: (t, k) => typeof k === 'string',
    get: (t, k) => k === Symbol.unscopables ? undefined : k === 'shots' ? shots : k in t ? t[k] : k in REAL ? REAL[k] : U,
    set: (t, k, v) => { t[k] = v; return true; },
  });
  let threw = '';
  try { vm.runInNewContext('with (__scope) {\n' + src + '\n}', { __scope: scope }, { timeout: 5000 }); } catch (e) { threw = String((e && e.message) || e); }
  const known = times.filter(Number.isFinite);
  if (threw) { warnings.push([file, `could not be read without the engine (${threw.slice(0, 120)}): its shots' times were not checked`]); continue; }
  if (!times.length) { errors.push([file, `registers no shot: a part registers its shots with shots([[<the segment's start>, (t, lt, len) => { … }], …])`]); continue; }
  if (known.length < times.length) warnings.push([file, `${times.length - known.length} of its shots' times could not be read without the engine: not checked`]);
  const out = known.filter(t => t < a - 1e-6 || t >= b - 1e-6);
  if (out.length) errors.push([file, `registers a shot at ${out.map(g).join(', ')}, outside its own segment (${g(a)} to ${g(b)}): a part draws only ` +
    `its own segment (the times are the storyboard's, the seconds of the whole video)`]);
  else if (known.length === times.length && Math.abs(Math.min(...known) - a) > 1e-6)
    errors.push([file, `its first shot starts at ${g(Math.min(...known))}, not on the segment's first frame, ${g(a)}: the frames from ${g(a)} on ` +
      `would be drawn by the segment before`]);
}
console.log(JSON.stringify({ errors, warnings }));
