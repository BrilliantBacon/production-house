// render.mjs: renders studio.html in headless Chrome. Length, fps and canvas come from the page settings (src/config.js),
// which this script fills in: for a content piece, from its piece.md header ("render" block).
//
//   WHAT to render (pick one):
//     --piece=<content_id>   a content piece, e.g. --piece=ab-s01e001-short-v1 → content/ab-s01/ab-s01e001/ab-s01e001-short-v1/
//                            (or --piece=<path to the piece folder>). Loads its scene.js (still.js for a photo piece) and
//                            the brand from its header. Frames go to <piece>/renders/frames, check images to <piece>/checks/.
//     --scripts=<folder>     with --piece: its scene.js and what that loads are read from this folder (a copy of the piece's own files,
//                            counted from the root of the project that draws), so that a change made meanwhile does not come in.
//     --scene=<name>         a test scene that is not a content piece (src/scenes/<name>.js), with --brand and --dur. Frames → out/frames.
//     --brand=<id> --canvas=WxH --dur=<s> --fps=<n>   settings for --scene / loops (a piece takes them from its header)
//     --project=<folder>     the project whose content/ and components/ are drawn, by its real place (src/prod/render.py gives it)
//
//   Look at it (open the images with your image viewer / Read tool). With --piece, a bare --out name goes into <piece>/checks/:
//     node render.mjs --sheet=0.5,1,1.5,2 [--cols=4] [--w=480] --out=keys.jpg                  contact sheet of chosen times
//     node render.mjs --strip=2.0:2.5 [--cols=6] [--w=320] --out=strip.jpg                     EVERY frame in a stretch (motion); 2:6:.25: one every quarter of a second
//     node render.mjs --sheet='hitTimes()' --out=tops.jpg      times asked from the page: a helper of the kit that gives a list
//         of seconds, alone or among numbers (--sheet, --stills and --probe): a short event is then never missed
//     node render.mjs --sheet=2.1,2.2 --crop=760,300,400,400 --w=600 --out=face.jpg            full-res crops (details)
//     node render.mjs --strip=2.0:2.5 --crop-at=960,780,500,400 --out=feet.jpg                 crops that follow a WORLD point
//         (x,y in world px, may be page expressions like MARK.x; w,h in screen px) through each frame's camera
//     … --solo=hero.head     only that actor, flat, in the probe's colour (with --sheet, --strip or --stills): his bare shape
//     … --sheet=2.1,2.2 --zoom=760,300,400,400 (or --zoom=hero.head)  each frame whole and, beside it, that part of it enlarged:
//         a box in px of the frame, or a named actor, which it follows from cell to cell
//     … --sheet=0.5,1.5 --labels="at rest|moved 150, 100"   the words of each cell, under its picture (one per cell, | between
//         them); --labels alone: the titles the loop gives (LOOPS.<name>.titles: one per second, or t => '…')
//     node render.mjs --stills=1.2,3.4 [--out=dir]                full-res PNGs (piece: <piece>/renders/stills/t1_20.png …)
//         a picture of the film by its number: --stills=#236,#237 → f00236.png … (also for --sheet, --probe and --light --at):
//         exactly the film's own picture. A second is taken as a picture's when it is within a thousandth of a second of it
//     node render.mjs --piece=<photo id> --stills                 a photo piece's panels: t = 1, 2, … → renders/stills/p01.png …
//   Make the video:
//     node render.mjs --frames [--range=0:8] --workers=4          JPEG frames (parallel, resumable). When the scene, the rig, the settings or
//         the renderer changed, the old frames that are drawn otherwise now are cleared by themselves, and only they are drawn again: every
//         picture has a number made of all that is painted in it (src/prints.js), and some of the kept frames are drawn once more to prove it.
//         --whole draws all of them; --browsers=<n>, --quiet=<n>: how many browsers draw, how many pages number the pictures
//     node render.mjs --prints=1,2.5,#300 [--twice]               those numbers (--twice: asked in two orders; ANOTHER NUMBER = a fault)
//     node render.mjs --encode --out=out/video.mp4                frames → MP4 (needs ffmpeg beside Node.js)
//     node render.mjs --profile=12,45.5 [--paint=no] [--top=24]   which functions take the time of these pictures: own and whole ms, file
//                                                                 and line (--paint=no: the scene's own reckoning alone, nothing painted)
//     node render.mjs --clip [--range=0:4] --out=out/video.mp4    straight to MP4, one worker (needs ffmpeg beside Node.js)
//   Standalone loops (LOOPS in the page): add --loop=<name> to any of the above (times are then loop times), or
//     node render.mjs --loop=<name> --png --out=out/loop_x        one cycle as PNGs (for GIFs)
//     node render.mjs --brand=<code> --loop=model --sheet=…       a brand's model sheet (see its rig/model-sheet.js)
//   Measure it (process v2): node render.mjs --piece=<id> --probe=1.2,3.4 --actors=hero,friend,hero.head [--safe=130,270,940,1440]
//     prints, per time, where each actor really is on the frame: its box, how much of it a viewer sees, the gaps
//     between actors (core.js probeAt). src/prod/probe.py checks a storyboard's "Must be seen" claims with it.
//     node render.mjs --light='aquarium|610,220,60,60' --at=4.1,2.9            how bright and what colour each place is, as a viewer
//         sees it, and how far the picture there changes from the first time (src/prod/probe.py --light says it in words)
//     node render.mjs --see=hero,hero.head --at=12.5,#300         can one see him in the finished picture: his size, what lies on his face,
//         whether his outline stands off the ground (src/prod/seecheck.py asks it for every shot)
//     node render.mjs --brand=<code> --eval='hitTimes()'          prints a value of the kit (or, with --piece, of a scene) as JSON
//   Check the page: --url prints the dev-page URL with these settings (open it in Chrome to scrub);
//     --log passes the page's console.log lines too (debugging a scene; warnings and errors always pass).
//     --info prints the settings, the GPU and every script the page loaded (alone, with no piece and no brand: the engine's own page).
//   Other flags: --audio=<file> (muxed into --clip/--encode; non-commercial sound is refused, as in finish.sh),
//     --chrome=<path to Chrome/Chromium>, --soft-gl, --gpu-angle=….
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, existsSync, statSync, renameSync, readdirSync, readFileSync, unlinkSync, realpathSync } from 'node:fs';
import { dirname, resolve, join, relative, basename, isAbsolute, sep } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { homedir } from 'node:os';
import { createHash } from 'node:crypto';
import { openBrowser, closeBrowsers } from './browser.mjs';

const args = Object.fromEntries(process.argv.slice(2).map(a => { const [k, ...v] = a.replace(/^--/, '').split('='); return [k, v.length ? v.join('=') : true]; }));
const die = m => { console.error('render.mjs: ' + m); process.exit(1); };
const HERE = dirname(fileURLToPath(import.meta.url));          // src/anim
// the project one draws for: src/prod/renderlib.py names its folder (--project); a copy of a project that holds the engine too: that copy
const ROOT = args.project && args.project !== true ? resolve(String(args.project)) : resolve(HERE, '..', '..');
// content IDs: never assume a fixed digit width; digits are [0-9], as in every ID pattern
const ID_RE = /^(?<series>(?<brand>[a-z]{2,4})-s[0-9]+)e(?<ep>[0-9]+)-(?<format>short|long|photo)-(?:sb(?<sb>[0-9]+)|v(?<v>[0-9]+))$/;

// ---------- the piece: folder, header, settings ----------
function findPiece(arg) {
  const m = arg.match(ID_RE);
  if (m) {
    if (m.groups.sb) die(`"${arg}" is a storyboard id; a content piece id ends in -v<n>`);
    return join(ROOT, 'content', m.groups.series, `${m.groups.series}e${m.groups.ep}`, arg);
  }
  const tries = [resolve(arg), resolve(ROOT, arg)];
  return tries.find(d => existsSync(join(d, 'piece.md'))) || tries[0];
}
// the first ```json block of a Markdown file (the same rule as src/common/header.py)
function jsonHeader(file) {
  const m = readFileSync(file, 'utf8').match(/^```json[ \t]*\r?\n([\s\S]*?)\r?\n```/m);
  if (!m) die(`${file}: no \`\`\`json header block`);
  try { return JSON.parse(m[1]); } catch (e) { die(`${file}: the json header doesn't parse: ${e.message}`); }
}
function pieceSettings(dir) {
  const id = basename(dir), m = id.match(ID_RE), file = join(dir, 'piece.md');
  if (!existsSync(file)) die(`no piece.md in ${dir}`);
  if (!m || !m.groups.v) die(`folder "${id}" is not a content piece id (<series>e<n>-short|long|photo-v<n>)`);
  const h = jsonHeader(file), r = h.render;                     // only "id" and "render" are read
  if (h.id !== id) die(`piece.md says id "${h.id}", but the folder is "${id}"`);
  if (!r) die('piece.md header has no "render" block, e.g. "render": {"brand": "ab", "canvas": [1080, 1920], "fps": 24, "duration_s": 12.0}');
  const bad = [];
  if (!/^[a-z]{2,4}$/.test(r.brand || '')) bad.push('brand (2-4 lowercase letters)');
  if (!Array.isArray(r.canvas) || r.canvas.length !== 2 || !r.canvas.every(v => Number.isInteger(v) && v > 0 && v % 2 === 0)) bad.push('canvas ([width, height], even whole numbers)');
  if (!(r.fps > 0)) bad.push('fps');
  if (!(r.duration_s > 0)) bad.push('duration_s');
  if (bad.length) die(`piece.md "render" block: bad or missing ${bad.join(', ')}`);
  if (!existsSync(join(ROOT, 'components', 'brands', r.brand, 'rig', 'brand.js'))) die(`no brand module: components/brands/${r.brand}/rig/brand.js`);
  const script = m.groups.format === 'photo' ? 'still.js' : 'scene.js';
  if (!existsSync(join(dir, script))) die(`no ${script} in ${dir}`);
  return { id, dir, format: m.groups.format, script, brand: r.brand, w: r.canvas[0], h: r.canvas[1], fps: r.fps, dur: r.duration_s };
}
// non-commercial sound never goes in a piece (components/rules.md F8; maker check M12): --audio (muxed by --clip and
// --encode) may not come from a folder that says NONCOMMERCIAL or name a non-commercial model, by its path or, through a
// link, its real path. finish.sh checks the same (and copies too).
const NONCOMMERCIAL = /noncommercial|audioldm|musicgen/i;
const ncSound = p => { const a = resolve(String(p)); let r = a; try { r = realpathSync(a); } catch { } return NONCOMMERCIAL.test(a) || NONCOMMERCIAL.test(r); };
if (args.audio && ncSound(args.audio)) die(`--audio ${args.audio}: refused: non-commercial sound (a NONCOMMERCIAL folder, AudioLDM, MusicGen) never goes in a piece (components/rules.md F8; maker check M12)`);
const PIECE = args.piece ? pieceSettings(findPiece(String(args.piece))) : null;
if (PIECE && args.scene) die('--piece cannot be combined with --scene');
// where the piece's own scripts are read from: its folder, or a copy of it (--scripts: src/prod/render.py). What is made goes to the piece.
const SCRIPTS = PIECE && (args.scripts && args.scripts !== true ? resolve(ROOT, String(args.scripts)) : PIECE.dir);
if (PIECE && !existsSync(join(SCRIPTS, PIECE.script))) die(`no ${PIECE.script} in ${SCRIPTS}`);
if (PIECE) for (const k of ['brand', 'canvas', 'dur', 'fps']) if (args[k] !== undefined) console.log(`note: --${k} ignored: a piece takes its settings from its piece.md header`);
const fps = PIECE ? PIECE.fps : +(args.fps || 24);
const FRAMES_DIR = PIECE ? join(PIECE.dir, 'renders', 'frames') : 'out/frames';
// where outputs go: a piece keeps everything in its own folder (a bare --out name: in its checks/, whatever is rendered);
// otherwise paths are relative to the current folder
const OUT = args.out && PIECE && !/[\\/]/.test(args.out) ? join(PIECE.dir, 'checks', args.out) : args.out;
const checkOut = def => OUT || (PIECE ? join(PIECE.dir, 'checks', def) : `out/${def}`);
const renderOut = def => OUT || (PIECE ? join(PIECE.dir, 'renders', def) : `out/${def}`);

// ---------- the page ----------
const PAGE = resolve(HERE, 'studio.html');
const fromPage = dir => { const rel = relative(dirname(PAGE), dir).split(sep).join('/'); return isAbsolute(rel) || /^[a-zA-Z]:/.test(rel) ? pathToFileURL(dir).href : rel.split('/').map(encodeURIComponent).join('/'); };
function pageQuery() {
  const q = new URLSearchParams();
  if (args.project) q.set('project', fromPage(ROOT));
  if (PIECE) {
    let rel = relative(dirname(PAGE), SCRIPTS).split(sep).join('/');
    if (isAbsolute(rel) || /^[a-zA-Z]:/.test(rel)) rel = pathToFileURL(SCRIPTS).href;   // on another drive: a full file URL
    else if (!/^[\w./-]*$/.test(rel)) rel = rel.split('/').map(encodeURIComponent).join('/');   // a folder with a space in its name (a film drawn from a copy of the kit has the whole way to its piece in here)
    q.set('piece', rel); q.set('format', PIECE.format); q.set('script', PIECE.script); q.set('brand', PIECE.brand);
    q.set('w', PIECE.w); q.set('h', PIECE.h); q.set('dur', PIECE.dur); q.set('fps', PIECE.fps);
  } else {
    if (args.scene) q.set('scene', args.scene);
    if (args.brand) q.set('brand', args.brand);
    if (args.canvas) { const [w, h] = String(args.canvas).split('x').map(Number); if (!(w > 0 && h > 0)) die('--canvas=WxH, e.g. --canvas=1080x1350'); q.set('w', w); q.set('h', h); }
    if (args.dur) q.set('dur', args.dur);
    if (args.fps) q.set('fps', args.fps);
  }
  return q.toString();
}
if (args.stills === true && !(PIECE && PIECE.format === 'photo')) die('--stills needs times (e.g. --stills=1.2,3.4), except for a photo piece');
if (args.url) {
  const q = pageQuery();
  console.log(pathToFileURL(PAGE).href + '?' + q);
  process.exit(0);
}

const CHROMES = [args.chrome, process.env.CHROME_PATH, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  ...playwrightChromes()];
// Chromium builds Playwright downloaded (~/.cache/ms-playwright/chromium-NNNN), newest first
function playwrightChromes() {
  const dir = `${homedir()}/.cache/ms-playwright`;
  if (!existsSync(dir)) return [];
  return readdirSync(dir).filter(n => /^chromium-\d+$/.test(n)).sort((a, b) => b.split('-')[1] - a.split('-')[1])
    .map(n => `${dir}/${n}/chrome-linux64/chrome`);
}
const CHROME = CHROMES.find(p => p && existsSync(p));
if (!CHROME) die('Chrome not found: pass --chrome=<path> or set CHROME_PATH');
const run = (cmd, a) => new Promise((ok, bad) => { const p = spawn(cmd, a, { stdio: 'inherit' }); p.on('close', c => c ? bad(new Error(cmd + ' exited ' + c)) : ok()); });
const times = s => String(s).split(',').map(Number);
const span = s => String(s).split(':').map(Number);
// comma-separated fields, keeping commas inside brackets ('PLK.MX(1.38),PLK.WL,500,300'); numbers stay numbers
const fields = s => { const out = []; let d = 0, cur = ''; for (const ch of String(s)) { if (ch === ',' && !d) { out.push(cur); cur = ''; continue; } d += '([{'.includes(ch) ? 1 : ')]}'.includes(ch) ? -1 : 0; cur += ch; } out.push(cur); return out.map(v => isNaN(+v) ? v.trim() : +v); };

if (args.encode) {
  const out = OUT || (PIECE ? join(PIECE.dir, 'renders', 'frames.mp4') : 'out/video.mp4'), n = readdirSync(FRAMES_DIR).filter(f => f.endsWith('.jpg')).length, audio = args.audio;
  console.log(`encoding ${n} frames → ${out}${audio ? ' with ' + audio : ''}`);
  await run('ffmpeg', ['-y', '-loglevel', 'error', '-stats', '-framerate', String(fps), '-i', `${FRAMES_DIR}/f%05d.jpg`,
    ...(audio ? ['-i', audio, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest'] : []),
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]);
  console.log('wrote ' + out);
  process.exit(0);
}

// --soft-gl: no GPU on this machine; render WebGL in software (SwiftShader), which Chrome only allows when asked. Some systems
// give it a software card without being asked: then a picture stops with these words (openPage), for it is another one, and takes 25 times as long.
// --gpu-angle=vulkan|gl-egl: headless Linux on an NVIDIA GPU (e.g. a cloud or cluster node); plain --use-gl=angle gets
// no WebGL context there. Check which GPU Chrome actually lands on with gpu_probe.mjs.
const ANGLE = { vulkan: ['--use-angle=vulkan', '--enable-features=Vulkan'], 'gl-egl': ['--use-angle=gl-egl'] };
if (args['gpu-angle'] && !ANGLE[args['gpu-angle']]) die(`--gpu-angle must be one of ${Object.keys(ANGLE)}`);
const gpu = args['soft-gl'] ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']
  : args['gpu-angle'] ? ANGLE[args['gpu-angle']]
  : process.platform === 'win32' ? ['--use-angle=d3d11'] : process.platform === 'darwin' ? ['--use-angle=metal'] : ['--use-gl=angle'];
// Ubuntu 23.10+ blocks Chrome's user-namespace sandbox; headless rendering of local files doesn't need it.
const sandbox = process.platform === 'linux' ? ['--no-sandbox'] : [];
// How a browser is started and how it ends: browser.mjs. Whoever leaves this program closes them first (closeBrowsers).
const launch = () => openBrowser(CHROME, [...sandbox, '--allow-file-access-from-files', '--ignore-gpu-blocklist', ...gpu, '--enable-gpu-rasterization', '--window-size=1920,1080', '--disable-renderer-backgrounding', '--disable-background-timer-throttling']);
const browser = await launch(), browsers = [browser];         // (a film is drawn by several: --frames)
// ---------- an error of the page: its own words, the drawing file and the line ----------
// A rig file or a scene that fails stops the render. The first line printed is the error itself, with the place in the
// drawing files; then the frame it was drawing and the way there. (An error that rose when a rig file drew used to come
// back as the stack of this script, and one that rose when the file loaded named no file.)
const urlText = u => { try { return decodeURIComponent(u); } catch { return u; } };
const TOPS = [ROOT, resolve(HERE, '..', '..')].map(dir => urlText(pathToFileURL(dir).href) + '/');       // the project, and the core beside it
const inProject = url => { const u = urlText(url), top = TOPS.find(t => u.startsWith(t)); return top ? u.slice(top.length) : u; };
const placesOf = stack => String(stack || '').split('\n').map(l => l.match(/^\s*at (?:async )?(?:(.+?) \()?(file:.+?):(\d+):\d+\)?\s*$/)).filter(Boolean)
  .map(m => ({ fn: m[1], file: inProject(m[2]), line: +m[3] })).filter(p => !p.file.includes('node_modules/'));
let stopping = false;
async function stop(errors) {                        // errors: [{ message, stack, file, line, t }], the first one first
  if (stopping) return new Promise(() => {});         // another page's error is stopping this render already (--workers)
  stopping = true;
  for (const [i, e] of errors.entries()) {
    const way = placesOf(e.stack), ours = way.filter(p => !p.file.startsWith('src/anim/'));
    const at = ours[0] || way[0] || (e.file ? { file: inProject(e.file), line: e.line } : null);
    console.error(`${i ? '  then: ' : 'render.mjs: '}${String(e.message).split('\n')[0]}${at ? ` (${at.file}, line ${at.line})` : ''}`);
    if (i) continue;
    if (e.t != null) console.error(`  while it drew the frame at ${+(+e.t).toFixed(3)} s`);
    for (const p of way.slice(0, ours.length ? way.lastIndexOf(ours[ours.length - 1]) + 1 : way.length).slice(0, 8)) console.error(`  ${p.file}, line ${p.line}${p.fn ? `, in ${p.fn}` : ''}`);
  }
  await closeBrowsers(); process.exit(1);
}
// run fn in the page with these arguments; an error in there stops the render with its own words
async function inPage(page, fn, ...a) {
  let got;
  try {
    got = await page.evaluate(async (src, a) => {
      try { return { out: await (0, eval)(`(${src})`)(...a) }; } catch (e) { return { error: { message: String((e && e.message) || e), stack: String((e && e.stack) || ''), t: T } }; }
    }, String(fn), a);
  } catch (e) { if (stopping) return new Promise(() => {}); throw e; }
  if (got.error) await stop([got.error]);
  return got.out;
}
// the times of --sheet, --stills or --probe: numbers, and words of the page that give a time or a list of times (a helper of
// the kit: fireflyTimes()), so an event of one or two frames is on the sheet
// A picture can be asked for by its number (#236). A second typed with few decimals (9.8333) lies a hair before the picture's
// own, and the hand-drawn line, which changes 12 times a second, would still be the one before: within a thousandth of a
// second of a picture's own it is that picture.
const onPicture = t => { const n = Math.round(t * fps); return Math.abs(t * fps - n) < .001 * fps ? n / fps : t; };
async function timesOf(page, flag) {
  const out = [];
  for (const v of fields(args[flag])) {
    if (/^#[0-9]+$/.test(String(v).trim())) { out.push(+String(v).trim().slice(1) / fps); continue; }
    const list = [].concat(typeof v === 'number' ? v : await inPage(page, v => (0, eval)(`(${v})`), v));
    if (!list.length || !list.every(Number.isFinite)) await stop([{ message: `--${flag}: ${v} gives no times (a second of the scene, or a list of them)` }]);
    out.push(...list.map(onPicture));
  }
  return out;
}
// a stretch of seconds, as the pictures of the film it stands for: the first one, and how many. From the picture nearest to its beginning up to the one
// nearest to its end, that one not (--frames, --png and --clip: what they draw are pictures of the film, never something between two of them)
const picturesOf = (a, b) => { const first = Math.round(a * fps); return [first, Math.round(b * fps) - first]; };
const PRINTS_JS = () => readFileSync(join(HERE, 'src', 'prints.js'), 'utf8');
const PAINTS = ['sheet', 'strip', 'stills', 'png', 'frames', 'clip', 'probe', 'light', 'see'], SOFTWARE = /swiftshader|llvmpipe|softpipe|software|basic render/i;
async function openPage(tag = '', from = browser, first = null, more = 2) {
  const page = await from.newPage(), lost = [], thrown = [];
  let open = false;
  page.on('console', m => { if (['error', 'warn'].includes(m.type()) || args.log) console.log(`[page${tag}]`, m.text()); });   // --log: console.log lines too (debugging a scene)
  page.on('pageerror', e => { if (open) console.log(`[page error${tag}]`, e.message); else thrown.push({ message: e.message, stack: e.stack }); });
  page.on('requestfailed', r => { if (!/fonts\.(googleapis|gstatic)\.com/.test(r.url())) lost.push({ message: `could not load ${inProject(r.url())}` }); });
  // the page itself notes where each error was: the browser tells this script no file for a file that does not parse
  await page.evaluateOnNewDocument(() => {
    window.PAGE_ERRORS = [];
    const note = (e, file, line) => window.PAGE_ERRORS.push({ message: String((e && e.message) || e), stack: String((e && e.stack) || ''), file, line });
    addEventListener('error', e => note(e.error || e.message, e.filename, e.lineno));
    addEventListener('unhandledrejection', e => note(e.reason));
  });
  if (first) await page.evaluateOnNewDocument(first);   // a script of ours, before all others (the quiet pass: src/prints.js)
  // a page on a full computer opens late: two minutes, and then its own words (not a stack of the browser's driver)
  const slip = await page.goto(pathToFileURL(PAGE).href + '?render&' + pageQuery(), { waitUntil: 'networkidle0', timeout: 120000 }).then(() => null, e => e);
  // a browser that opens many pages at once can lose one on the way: a fresh one, at most twice (two minutes of waiting are not asked for again)
  if (slip && more && slip.name !== 'TimeoutError') { await page.close().catch(() => { }); return openPage(tag, from, first, more - 1); }
  if (slip) await stop([{ message: `the page did not open (${String(slip.message).split('\n')[0]}): this says nothing about the drawing; the computer is full, wait and start again` }]);
  await page.waitForFunction('window.ready === true || window.PAGE_ERRORS.length > 0', { timeout: 120000 }).catch(e => { if (!lost.length && !thrown.length) lost.push({ message: 'the page did not get ready: ' + e.message }); });
  // a broken scene or rig must stop the render, not quietly give blank frames
  const noted = await page.evaluate(() => window.PAGE_ERRORS), errors = [...lost, ...(noted.length ? noted : thrown)];
  if (errors.length) await stop(errors);
  if (!args['soft-gl'] && PAINTS.some(k => args[k])) {
    const card = await page.evaluate(() => window.gpuInfo());
    if (SOFTWARE.test(card)) await stop([{ message: `Chrome draws without the graphics card here (${card}): such a picture is another one, and takes much longer. What to do: plan/production/runbook.md §1; --soft-gl when it is meant` }]);
  }
  open = true;
  if (args.loop) {
    const ok = await page.evaluate(name => { if (!LOOPS[name]) return false; window.LOOP = LOOPS[name]; return true; }, args.loop);
    if (!ok) { console.error(`render.mjs: no loop named "${args.loop}"`); await closeBrowsers(); process.exit(1); }
  } else if (!args.info && !args.eval && await page.evaluate(() => SHOTS.length === 0)) {
    console.error('render.mjs: the scene registered no shots (does it end with shots([...])?)'); await closeBrowsers(); process.exit(1);
  }
  return page;
}
// --solo=<actor> (with --sheet, --strip or --stills): only that actor is painted, flat, in the probe's colour: his shape on the
// frame, for measuring and for the eye (is he one body, does the pose read as a black shape? src/prod/herocheck.py)
const solo = page => args.solo ? page.evaluate(name => { PROBE = { name, solo: true }; }, String(args.solo)) : null;
const frameOf = async (page, t, type, q) => {
  const url = await inPage(page, (t, type, q) => window.renderAt(t, type, q), t, type, q);
  return Buffer.from(url.slice(url.indexOf(',') + 1), 'base64');
};
// the length of whatever is being rendered: a loop's .len, or the video's duration
const lengthOf = page => page.evaluate(() => window.LOOP ? window.LOOP.len : DUR);
// what the numbers of the quiet pass do not see: the page's settings, the card and the browser that paint, and the way the numbers are made
const groundStamp = async page => createHash('sha256').update([pageQuery().replace(/(^|&)(piece|scene|brand|audio|dur)=[^&]*/g, ''), await page.evaluate(() => window.gpuInfo() + document.fonts.check('100px "Permanent Marker"')), await browser.version(), PRINTS_JS()].join('|')).digest('hex').slice(0, 16);
// The quiet pass: { number of the picture: its print } of these pictures, or null when they cannot be told (somebody paints in a way
// src/prints.js does not know: then the whole film is drawn). It paints nothing, so it needs no card: more pages at once.
// A picture with two numbers depends on what was drawn before it (ORDER). That is a fault of the kit or of the film, and it is said; but such
// a picture is at worst drawn again for nothing: a number that goes otherwise by the order never keeps a picture that is no longer the same
const ORDER = 'it depends on what was drawn before it (a store in the kit or in the film that keeps a shape under a rounded value, or the last state): write it down for the kit; the other frames stay';
async function quietPass(list) {
  const pages = Math.min(+(args.quiet || 12), Math.ceil(list.length / 20)), at = {}, start = Date.now(), many = Math.ceil(pages / 3), odd = new Set(), queue = [...list].sort((p, q) => p - q); let next = 0, two = null;
  const word = Math.max(500, Math.ceil(list.length / 4)); let done = 0;                       // a long film takes minutes: it says how far it is
  if (list.length > word) console.log(`numbering ${list.length} pictures (their numbers, not their paint: a later change then draws only what it changes)`);
  while (browsers.length < many) browsers.push(await launch());
  await Promise.all(Array.from({ length: pages }, async (_, w) => {
    const page = await openPage(' quiet ' + w, browsers[w % many], PRINTS_JS()), print = n => inPage(page, t => PR.print(t), n / fps); let first = null;
    while (next < queue.length) { const n = queue[next++]; at[n] = await print(n); if (first === null) first = n; if (++done % word === 0 && done < list.length) console.log(`numbered ${done}/${list.length}  ${((Date.now() - start) / 1000).toFixed(0)} s`); }
    if (first !== null && await print(first) !== at[first]) two = first;        // its first picture once more, now that it has drawn many others
    for (const k of await page.evaluate(() => [...PR.unknown])) odd.add(k);
    await page.close();
  }));
  const took = `${list.length} pictures numbered in ${((Date.now() - start) / 1000).toFixed(0)} s`;
  if (odd.size) { console.log(`${took}, but the numbers count for nothing (not known to src/prints.js: ${[...odd].join(', ')}): after a change the whole film is drawn`); return null; }
  console.log(took); if (two !== null) console.log(`WARN the picture at ${(two / fps).toFixed(3)} s has two numbers: ${ORDER}`); return at;
}
// The proof of the quiet pass: some of the frames it would keep, those beside what changed and a few of all the others, are drawn once more
// and laid over the files. Returns the first picture that looks otherwise ({ n, far }), or null. (One that looks otherwise only because its page
// had drawn other pictures before it is no such picture: byOrder.) Two drawings of one picture are never the
// same bytes (soft light on the card, a JPEG's colours in blocks): far is the mean of the part of 16 x 16 px that is farthest apart, in
// steps of 255. The same scene drawn twice comes to 3 at most; one thin dark line more on a light ground comes to 16
// The pictures of a film as stretches of seconds, in words (a picture or two left out between them make no new stretch)
function stretches(ns) {
  const all = []; for (const n of ns.sort((p, q) => p - q)) { const last = all.at(-1); if (last && n - last[1] <= 3) last[1] = n; else all.push([n, n]); }
  return all.map(([p, q]) => (p / fps).toFixed(2) + (q > p ? ` to ${(q / fps).toFixed(2)}` : ''));
}
async function notAsKept(kept, gone, numbers) {
  const some = (list, most) => list.length <= most ? list : Array.from({ length: most }, (_, i) => list[Math.floor(i * list.length / most)]);
  const all = [...kept].sort((p, q) => p - q), beside = all.filter(n => gone.has(n - 1) || gone.has(n + 1)), queue = [...new Set([...some(beside, 48), ...some(all, 24)])], pages = Math.min(3, queue.length);
  let next = 0, most = 0; const odd = [], drawn = Array.from({ length: pages }, () => []);
  await Promise.all(Array.from({ length: pages }, async (_, w) => {
    const page = await openPage(' proof ' + w);
    while (next < queue.length) {
      const n = queue[next++], far = await inPage(page, async (file, t) => {
        const read = async b64 => {
          const b = await createImageBitmap(new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], { type: 'image/jpeg' })), x = new OffscreenCanvas(b.width, b.height).getContext('2d', { willReadFrequently: true });
          x.drawImage(b, 0, 0); return x.getImageData(0, 0, b.width, b.height);
        };
        const url = await window.renderAt(t, 'image/jpeg', .94), p = await read(file), q = await read(url.slice(url.indexOf(',') + 1)), k = 16, cols = Math.ceil(p.width / k);
        if (p.width !== q.width || p.height !== q.height) return 255;
        const sum = new Float64Array(cols * Math.ceil(p.height / k) * 3), many = new Uint32Array(sum.length / 3); let far = 0;
        for (let y = 0, i = 0; y < p.height; y++) for (let x = 0, r = (y / k | 0) * cols; x < p.width; x++, i += 4) { const c = r + (x / k | 0); many[c]++; for (let j = 0; j < 3; j++) sum[c * 3 + j] += p.data[i + j] - q.data[i + j]; }
        for (let c = 0; c < sum.length; c++) far = Math.max(far, Math.abs(sum[c]) / many[c / 3 | 0]);
        return far;
      }, readFileSync(frameFile(n)).toString('base64'), n / fps);
      drawn[w].push(n); if (far > SAME) odd.push({ n, far, w }); else most = Math.max(most, far);
    }
    await page.close();
  }));
  const by = await byOrder(odd, drawn, numbers), left = odd.filter(q => !by.has(q)).sort((p, q) => p.n - q.n);
  for (const q of by) console.log(`WARN the picture at ${(q.n / fps).toFixed(3)} s looks otherwise than its file (${q.far.toFixed(1)} of 255), and it has more than one number: ${ORDER}`);
  if (!left.length) console.log(`${queue.length} of the kept frames drawn once more: the same (the farthest part ${most.toFixed(2)} of 255 apart; ${SAME} would be another picture)`);
  return left[0] || null;
}
// Is it only the order? A picture that depends on what its page drew before has more than one number. So the quiet pass is asked for it alone in a
// page of its own, after pictures of the five seconds before it (a shape kept in a slow move may be seconds old), after the 24 behind it, and in the
// order in which the page of the proof drew it: one other number than the one it is kept by, and the numbers have missed nothing. (Its file was
// drawn in an order nobody wrote down. More than twelve at once are no matter of the order.)
async function byOrder(odd, drawn, numbers) {
  const by = new Set();
  await Promise.all(odd.slice(0, 12).map(async q => {
    const { n, w } = q, row = (many, step) => Array.from({ length: many }, (_, i) => n + (many - i) * step).filter(m => numbers[m]);
    for (const before of [[], row(40, -3), row(24, 1), drawn[w].slice(0, drawn[w].indexOf(n))]) {
      const page = await openPage(' order', browser, PRINTS_JS()), print = m => inPage(page, t => PR.print(t), m / fps);
      for (const m of before) await print(m);
      const got = await print(n); await page.close(); if (got !== numbers[n]) { by.add(q); return; }
    }
  }));
  return by;
}
const SAME = 4, frameFile = n => join(FRAMES_DIR, `f${String(n).padStart(5, '0')}.jpg`);
// a fingerprint of what makes the frames: the page settings, every script the page loaded (engine, brand rig, scene),
// and the renderer (GPU and software frames differ slightly, so they must never be mixed). Each script by its name in the
// project or in the piece, not by the folder it was read from: every film is drawn from a copy of the kit of its own
// (src/prod/render.py), and a render that goes on after a stop, or with its next stretch, must know the frames it finds
async function sourceStamp(page) {
  const { srcs, gl } = await page.evaluate(() => ({ srcs: [...document.scripts].map(s => s.src).filter(Boolean), gl: window.gpuInfo() }));
  const q = new URLSearchParams(pageQuery()), own = PIECE ? urlText(pathToFileURL(SCRIPTS).href) + '/' : null;
  q.delete('project');
  if (PIECE) q.set('piece', PIECE.id);
  const h = createHash('sha256').update(q + '|' + gl + '|' + (args.loop || '')), named = s => { const u = urlText(s); return own && u.startsWith(own) ? 'piece/' + u.slice(own.length) : inProject(u); };
  for (const s of srcs) { h.update(named(s)); let p = null; try { p = fileURLToPath(s); } catch { } h.update(p && existsSync(p) ? readFileSync(p) : 'not a local file'); }
  return h.digest('hex').slice(0, 16);
}

if (args.info) {
  const page = await openPage();
  const info = await page.evaluate(() => ({ settings: PROJECT, W, H, DUR, shots: SHOTS.length, loops: Object.keys(LOOPS), gpu: window.gpuInfo(),
    scripts: [...document.scripts].map(s => s.src).filter(Boolean).map(s => decodeURIComponent(s)) }));
  console.log(JSON.stringify(info, null, 1));
  if (PIECE) console.log(`piece ${PIECE.id}: frames → ${FRAMES_DIR}, checks → ${join(PIECE.dir, 'checks')}`);
} else if (args.sheet || args.strip) {
  const page = await openPage(), out = checkOut(args.strip ? 'strip.jpg' : 'sheet.jpg'); mkdirSync(dirname(out), { recursive: true });
  await solo(page);
  let ts;
  if (args.strip) {
    const [a, b, by = 1 / fps, more] = span(args.strip); ts = [];
    if (![a, b, by].every(Number.isFinite) || by <= 0 || b < a || more !== undefined) await stop([{ message: `--strip=${args.strip}: <from>:<to> in seconds (every picture between them), or <from>:<to>:<seconds from one picture to the next>` }]);
    for (let i = Math.round(a * fps); i <= Math.round(b * fps); i += Math.max(1, Math.round(by * fps))) ts.push(i / fps);
  }
  else ts = await timesOf(page, 'sheet');
  const crop = args.crop ? times(args.crop) : null, at = args['crop-at'] ? fields(args['crop-at']) : null;
  const zoom = args.zoom ? fields(args.zoom) : null, labels = args.labels === true ? true : args.labels ? String(args.labels).split('|').map(s => s.trim()) : null;
  if (zoom && !(zoom.length === 1 ? typeof zoom[0] === 'string' : zoom.length === 4 && zoom.every(Number.isFinite) && zoom[2] > 0 && zoom[3] > 0)) await stop([{ message: '--zoom=x,y,w,h (px of the frame) or --zoom=<an actor\'s name>' }]);
  if (Array.isArray(labels) && labels.length !== ts.length) await stop([{ message: `--labels: ${labels.length} for ${ts.length} cells (one per cell, with | between them; an empty one for none)` }]);
  // the columns when none are given: 3 (a strip: 6; whole frames with their cuts beside them: 2), never more than there are cells
  const cols = +(args.cols || Math.min(args.strip ? 6 : zoom ? 2 : 3, ts.length));
  const { url, ms } = await inPage(page, (ts, c, w, crop, at, more) => window.renderSheet(ts, c, w, crop, at, more), ts, cols, +(args.w || (args.strip ? 320 : 640)), crop, at,
    { labels, zoom: zoom && (zoom.length === 1 ? zoom[0] : zoom) });
  writeFileSync(out, Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'));
  console.log(`${out}  (${ts.length} frames)  ms/frame: ${ms.join(' ')}`);
} else if (args.probe) {
  // --probe=<times> --actors=<a,b,…> [--safe=x0,y0,x1,y1]: where the actors really are on those frames (core.js
  // probeAt). One line "PROBE <json>" per time. src/prod/probe.py runs this and checks a storyboard's claims with it.
  if (!args.actors || args.actors === true) die('--probe needs --actors=<a,b,…> (element IDs, parts such as hero.head, or a scene\'s own actors)');
  const page = await openPage(), names = String(args.actors).split(',').map(s => s.trim()).filter(Boolean);
  const safe = args.safe && args.safe !== true ? String(args.safe).split(',').map(Number) : null;
  if (safe && !(safe.length === 4 && safe.every(Number.isFinite))) die('--safe=x0,y0,x1,y1 (screen pixels)');
  for (const s of await timesOf(page, 'probe')) console.log('PROBE ' + JSON.stringify(await inPage(page, (t, n, sf) => window.probeAt(t, n, sf || undefined), s, names, safe)));
} else if (args.light != null) {
  // --light=<place>|<place>… --at=<times>: how bright and what colour each place is on the finished frame (core.js lightAt;
  // src/prod/probe.py --light says it in words). A place: an actor's name, or x,y,w,h in px of the frame
  const places = args.light === true ? [] : String(args.light).split('|').map(fields).map(f => f.length === 1 && typeof f[0] === 'string' ? f[0] : f);
  if (args.at == null || args.at === true) die('--light needs --at=<seconds>: the first one is what the others are held against');
  if (!places.length || !places.every(p => typeof p === 'string' ? p : p.length === 4 && p.every(Number.isFinite) && p[2] > 0 && p[3] > 0)) die("--light=<places>, | between them: an actor's name, or x,y,w,h in px of the frame");
  const page = await openPage(), at = await timesOf(page, 'at');
  console.log('LIGHT ' + JSON.stringify(await inPage(page, (t, p) => window.lightAt(t, p), at, places)));
} else if (args.see) {
  // --see=<actor>[,<his face>] --at=<times> [--also=<another actor>@<time>,…] [--workers=4]: can one SEE him in the finished picture
  // (src/anim/src/seen.js)? How large he is, what lies on his face (rain, drops), whether his outline stands off the ground. One line
  // "SEEN <json>" per time, then one per other actor, which has its name in it; src/prod/seecheck.py runs it for every shot of a video
  // and for what the claims name, and says it in words.
  const [name, face] = String(args.see).split(',').map(v => v.trim()), code = readFileSync(join(HERE, 'src', 'seen.js'), 'utf8');
  if (args.see === true || !name || args.at == null || args.at === true) die('--see=<actor>[,<his face>] needs an actor and --at=<seconds or #picture numbers>');
  const also = args.also ? String(args.also).split(',').map(v => v.split('@')).map(([who, t]) => ({ who, t: +t })) : [];
  if (!also.every(q => q.who && Number.isFinite(q.t))) die('--also=<actor>@<seconds>,… needs a time with every name');
  const page = await openPage('#0'), looks = [...(await timesOf(page, 'at')).map(t => ({ t })), ...also], got = []; let next = 0;
  const pages = [page, ...await Promise.all(Array.from({ length: Math.min(+(args.workers || 4), looks.length) - 1 }, (_, i) => openPage('#' + (i + 1))))];
  await Promise.all(pages.map(async page => { await page.evaluate(code); while (next < looks.length) { const i = next++, { t, who } = looks[i], g = await inPage(page, (t, n, f) => SEE.at(t, n, f), t, who || name, who ? null : face || null); got[i] = who ? { who, ...g } : g; } }));
  for (const g of got) console.log('SEEN ' + JSON.stringify(g));
} else if (args.eval) {
  // --eval=<words of the page>: a value of the kit or of a scene as JSON, on one line "EVAL <json>" (a helper's list of times, a
  // camera, a table): what the storyboard and the sound take from it is then not a copy made by hand (renderlib.value)
  const page = await openPage(), v = await inPage(page, async src => JSON.stringify(await (0, eval)(`(${src})`)), String(args.eval));
  if (v == null) await stop([{ message: `--eval: ${args.eval} gives nothing that can be written as JSON` }]);
  console.log('EVAL ' + v.replace(/[\u007f-\uffff]/g, ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4, '0')));
} else if (args.cams) {
  // --cams[=a:b[:step]] --places=<name>,… [--workers=4]: where the camera stands every half second (or step), and in which place of the
  // canon, asked of the scene's shapes without painting: CAMS [[t, x, y, zoom, place], …]. src/prod/stays.py reads it.
  const code = readFileSync(join(HERE, 'src', 'shapes.js'), 'utf8'), measured = async tag => { const page = await openPage(tag); await page.evaluate(code); return page; };
  const [a0, b0, step = '.5'] = args.cams === true ? [] : String(args.cams).split(':'), first = await measured('#0'), len = await lengthOf(first), out = [], times = [];
  for (let t = +(a0 || 0); t < Math.min(len, +(b0 || len)) - 1e-6; t += +step) times.push(onPicture(t));
  const pages = [first, ...await Promise.all(Array.from({ length: Math.min(+(args.workers || 4), Math.ceil(times.length / 40)) - 1 }, (_, i) => measured('#' + (i + 1))))], places = args.places ? String(args.places).split(',') : [];
  let next = 0;
  await Promise.all(pages.map(async page => { while (next < times.length) { const part = times.slice(next, next += 20); out.push(...await inPage(page, (ts, p) => ts.map(t => SH.cam(t, p)), part, places)); } }));
  console.log('CAMS ' + JSON.stringify(out.sort((p, q) => p[0] - q[0])));
} else if (args.pops) {
  // --pops[=a:b] [--hero=<actor>] [--places=<name>,…] [--workers=12]: what is sudden from one picture to the next? Asked of the scene's shapes
  // (src/anim/src/shapes.js), without painting: it takes the processor, not the graphics card. Prints POPS <json>: each place with who
  // painted it and which function made it (--places: names that are scenery and are left out, and so is what has no name), and, with
  // --hero, how far the most lively point of him came in each picture ("moves"); "cams": how far the camera took the corners of the
  // frame; "live": the cells of the frame (24 px, one bit each, base64) that the outline of something passes which moves, comes or goes;
  // "fast": who goes 30 px or more from one picture to the next: [picture, actor or named part, px, box, px one picture earlier]; "hands": a thing that is drawn by
  // another hand, and elsewhere, from one picture to the next; "strips": a figure of which only a strip is in the picture, at its side;
  // "pairs": who is in the last picture before each cut and in the first one after it; --touch=<seconds>: "touch": who is where in the first
  // picture that shows each of these moments (they are written down with three decimals: one may stand half a thousandth after its picture).
  // src/prod/filmcheck.py runs this, looks for each place in the film's own pictures, and says it in words.
  const code = readFileSync(join(HERE, 'src', 'shapes.js'), 'utf8'), measured = async tag => { const page = await openPage(tag); await page.evaluate(code); await page.evaluate(p => { SH.places = p; }, args.places ? String(args.places).split(',') : null); return page; };
  const first = await measured('#0'), len = await lengthOf(first), [a, b] = args.pops === true ? [0, len] : span(args.pops), hero = args.hero ? String(args.hero) : null;
  const lo = Math.round(a * fps), end = Math.min(Math.ceil(len * fps - 1e-6), Math.round(b * fps)), start = Date.now(), shot = t => Math.ceil(t * fps - 1e-6);
  const cuts = args.loop ? [] : (await first.evaluate(() => SHOTS.map(s => s[0]))).map(shot), edges = [lo, ...cuts.filter(n => n > lo && n < end), end], parts = [];
  // a part begins two pictures before the part before it ends (what a picture shows is told by the two around it), never across a cut
  edges.slice(1).forEach((to, i) => { for (let n = edges[i]; n < to - 1 || n === edges[i]; n += 32) parts.push([n, Math.min(to, n + 34), n === edges[i] ? 0 : n + 1, n + 33, edges[i]]); });
  const pops = [], moves = new Map(), cams = new Map(), live = new Map(), fast = new Map(), hands = new Map(), strips = new Map(), sides = cuts.filter(n => n > lo && n < end), pairs = [], touch = []; let next = 0, side = 0, met = 0;
  const contacts = [...new Set((args.touch ? String(args.touch).split(',') : []).map(t => shot(+t - .0005)))].filter(n => n > lo && n < end);
  const pages = [first, ...await Promise.all(Array.from({ length: Math.min(+(args.workers || 12), parts.length) - 1 }, (_, i) => measured('#' + (i + 1))))];
  await Promise.all(pages.map(async page => {
    while (next < parts.length) {
      const [n0, n1, from, to, begins] = parts[next++], got = await inPage(page, (a, b, f, h, s) => SH.scan(a, b, f, h, s), n0, n1, fps, hero, begins);
      const mine = got.pops.filter(p => p.n > from && p.n <= to).map(p => ({ ...p, at: p.j >= 0 ? p.n : p.n - 1, k: p.j >= 0 ? p.j : p.i }));
      for (const n of new Set(mine.map(p => p.at))) {            // who made them: one drawing per picture for all of it
        const all = mine.filter(p => p.at === n), stacks = await inPage(page, (t, k) => SH.made(t, k), n / fps, all.map(p => p.k));
        all.forEach(({ at, k, ...p }, i) => pops.push({ ...p, made: placesOf(stacks[i]).filter(q => !/shapes\.js$/.test(q.file)).slice(0, 5).map(q => `${q.fn || '?'} (${q.file}:${q.line})`) }));
      }
      for (const [n, d] of got.moves) moves.set(n, d);
      for (const [n, d] of got.cams) cams.set(n, d);
      for (const [n, q] of got.live) live.set(n, q);
      for (const q of got.fast) if (q[0] > from && q[0] <= to) fast.set(q[0] + ' ' + q[1], q);      // (the first picture of a part does not know the way before it)
      for (const q of got.hands) hands.set(q[0] + ' ' + q[1], q);
      for (const q of got.strips) strips.set([q[0], q[1], q[2], q[4][1] >> 6].join(' '), q);
    }
    while (side < sides.length) { const n = sides[side++]; pairs.push([n, await inPage(page, t => SH.who(t), (n - 1) / fps), await inPage(page, t => SH.who(t), n / fps)]); }
    while (met < contacts.length) { const n = contacts[met++]; touch.push([n, await inPage(page, t => SH.who(t), n / fps)]); }
  }));
  console.log('POPS ' + JSON.stringify({ from: lo, to: end, fps, cuts, pops: pops.sort((p, q) => p.n - q.n), moves: [...moves].sort((p, q) => p[0] - q[0]), cams: [...cams].sort((p, q) => p[0] - q[0]), live: Object.fromEntries(live), fast: [...fast.values()].sort((p, q) => p[0] - q[0]), hands: [...hands.values()].sort((p, q) => p[0] - q[0]), strips: [...strips.values()].sort((p, q) => p[0] - q[0]), touch, pairs: pairs.sort((p, q) => p[0] - q[0]), seconds: Math.round((Date.now() - start) / 1000) }));
} else if (args.words) {
  // --words=<times> [--more=<times>] [--workers=12]: which words of the film's own calls change nothing in its pictures (src/anim/src/words.js)?
  // At <times> every word is written down: the kit's function it goes to, with the texts beside it (what a view knows is asked view by view). Each is
  // given another value at one of its places: most are known then. What is left is asked picture by picture, all of it at once (left out, and with
  // another value): a picture that stays as it is clears them all, one that changes is halved until the word is found. Then the same at --more's times.
  // Prints WORDS <json>: { asked, pictures, seconds, functions, fixed: [the kit's functions the page cannot meet], known: { a name of these: [the functions it does something in] }, nothing: [{ fn, way, beside, value, type, zero, at: [[second, place] …] } …] }.
  // src/prod/wordcheck.py says it in words.
  if (!PIECE || args.words === true) die('--words=<seconds or #picture numbers> asks a film: it needs --piece');
  const rig = join(ROOT, 'components', 'brands', PIECE.brand, 'rig'), code = readFileSync(join(HERE, 'src', 'words.js'), 'utf8'), start = Date.now(), count = Math.max(1, +(args.workers || 12));
  while (browsers.length < Math.ceil(count / 3)) browsers.push(await launch());
  const opened = async w => { const page = await openPage(' words ' + w, browsers[w % browsers.length], PRINTS_JS()); await page.evaluate(code); return page; };
  const first = await opened(0), kit = (await first.evaluate(() => BRAND.files)).map(f => readFileSync(join(rig, f), 'utf8')), named = re => [...new Set(kit.flatMap(s => [...s.matchAll(re)].map(m => m[1])))];
  const names = named(/^(?:async )?function ([A-Za-z_$][\w$]*)/gm), tables = named(/^const ([A-Za-z_$][\w$]*) = \{/gm), fixed = named(/^const ([A-Za-z_$][\w$]*) = (?:async )?(?:\([^)]*\)|[A-Za-z_$][\w$]*) =>/gm);
  const met = async w => { const page = w ? await opened(w) : first; await page.evaluate((n, o) => WD.wrap(n, o), names, tables); return page; }, pages = await Promise.all(Array.from({ length: count }, (_, w) => met(w)));
  const words = new Map(), prints = new Map(), by = async (list, one) => { let next = 0; await Promise.all(pages.map(async (_, w) => { while (next < list.length) await one(w, list[next++]); })); };
  // the words of these pictures: each by its function, its way and the texts beside it, with its places
  const noted = list => by(list, async (w, t) => {
    const got = await inPage(pages[w], t => WD.note(t), t); prints.set(t, got.print);
    for (const [fn, at, all] of got.calls) for (const [way, beside, value, type, zero] of all) {
      const key = [fn, way, beside, type === 'string' ? value : ''].join('|'), q = words.get(key) || (words.set(key, { fn, way, beside, value, type, zero, at: [], known: false }), words.get(key));
      q.at.push([t, at]); if (q.zero && !zero) { q.zero = false; q.value = value; q.type = type; }
    }
  });
  // of these, the ones that the film itself writes down (a word that came with a thing the kit gave back, spread into a call, is not its own)
  const own = readdirSync(SCRIPTS).filter(f => f.endsWith('.js')).map(f => readFileSync(join(SCRIPTS, f), 'utf8')).join('\n'), writes = new Set([...own.matchAll(/([A-Za-z_$][\w$]*)\s*(?=[:,}])/g)].map(m => m[1]));
  const kept = () => { for (const [k, q] of words) { const name = q.way.split('.').pop().replace('[]', ''); if (!/^\d+$/.test(name) && !writes.has(name)) words.delete(k); } };
  // is the picture another one with these words otherwise? (A drawing that stops half way leaves its page as it is: that page is opened anew.)
  let drawn = 0, stops = 0;
  const differs = async (w, t, list, how) => {
    drawn++; const got = await inPage(pages[w], (t, list) => WD.other(t, list), t, list.flatMap(q => q.at.filter(p => p[0] === t).map(p => [q.fn, p[1], q.way, how || (/number|boolean/.test(q.type) ? 'far' : 'out')])));
    if (got === 'stopped') { stops++; await pages[w].close(); pages[w] = await met(w || count); }
    return got !== prints.get(t);
  };
  const halved = async (w, t, list, how) => { if (!list.length || !await differs(w, t, list, how)) return; if (list.length === 1) { list[0].known = true; return; } const m = list.length >> 1; await halved(w, t, list.slice(0, m), how); await halved(w, t, list.slice(m), how); };
  const left = () => [...words.values()].filter(q => !q.known), word = what => console.log(`${what}  ${Math.round((Date.now() - start) / 1000)} s`);
  const asked = list => by(list, async (w, t) => { for (const how of ['turn', 'out']) await halved(w, t, left().filter(q => q.at.some(p => p[0] === t)), how); });
  const ts = await timesOf(first, 'words'), more = (args.more && args.more !== true ? await timesOf(first, 'more') : []).filter(t => !ts.includes(t));
  await noted(ts); kept(); word(`${words.size} words of the film's calls in ${ts.length} pictures`);
  await by([...words.values()], async (w, q) => { q.known = await differs(w, q.at[q.at.length >> 1][0], [q]); }); word(`${words.size - left().length} are known (${drawn} pictures asked, ${stops} stopped)`);
  await asked(ts); word(`${left().length} are left (${drawn} asked, ${stops} stopped)`);
  if (more.length && left().length) { const all = new Set(words.keys()); await noted(more); for (const k of [...words.keys()]) if (!all.has(k)) words.delete(k); await asked(more); word(`${left().length} are left (${drawn} asked, ${stops} stopped)`); }
  // where a word of that name does something: { nose: ['heroFront', …] }
  const last = q => q.way.split('.').pop().replace('[]', ''), known = {}; for (const q of words.values()) if (q.known && left().some(p => last(p) === last(q))) { const at = known[last(q)] || (known[last(q)] = []); if (!at.includes(q.fn)) at.push(q.fn); }
  console.log('WORDS ' + JSON.stringify({ asked: words.size, pictures: prints.size, seconds: Math.round((Date.now() - start) / 1000), functions: names.length, fixed, known, nothing: left().map(({ fn, way, beside, value, type, zero, at }) => ({ fn, way, beside, value, type, zero, at: at.map(([t, p]) => [+t.toFixed(3), p]).sort((a, b) => a[0] - b[0]) })) }));
} else if (args.prints) {
  // --prints=<times>: the number of each picture (src/prints.js), as the quiet pass of --frames has it; nothing is painted. --twice: a
  // second time in the other order, with another page: a number that depends on what a page drew before is no number
  const page = await openPage('', browser, PRINTS_JS()), ts = await timesOf(page, 'prints'), got = [], t0 = Date.now();
  for (const t of ts) got.push(await inPage(page, t => PR.print(t), t));
  const ms = (Date.now() - t0) / ts.length, odd = await page.evaluate(() => [...PR.unknown]);
  if (args.twice) { const other = await openPage(' again', browser, PRINTS_JS()); for (const [i, t] of [...ts.entries()].reverse()) { const v = await inPage(other, t => PR.print(t), t); if (v !== got[i]) console.log(`ANOTHER NUMBER at ${t} s: ${got[i]} ${v}`); } }
  console.log('PRINTS ' + JSON.stringify({ ms: Math.round(ms), unknown: odd, at: Object.fromEntries(ts.map((t, i) => [t, got[i]])) }));
} else if (args.profile) {
  // --profile=<times> [--paint=no|numbers]: which functions take the time of these pictures: each one's own time (without what it calls) and its
  // whole time, the dearest first, with its file and line. A kit is made quicker where the time really goes. --paint=no: without the painting;
  // --paint=numbers: of the quiet pass (src/prints.js)
  const dry = args.paint === 'no', quiet = args.paint === 'numbers', page = await openPage('', browser, quiet ? PRINTS_JS() : null), ts = await timesOf(page, 'profile'), cdp = await page.createCDPSession();
  if (dry) await page.evaluate(readFileSync(join(HERE, 'src', 'shapes.js'), 'utf8'));
  const one = async t => dry ? inPage(page, t => { SH.at(t); }, t) : quiet ? inPage(page, t => PR.print(t), t) : frameOf(page, t, 'image/jpeg', .94);
  await one(ts[0]); await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 400 }); await cdp.send('Profiler.start');
  const t0 = Date.now(); for (const t of ts) await one(t);
  const ms = Date.now() - t0, { profile: { nodes, samples, timeDeltas } } = await cdp.send('Profiler.stop'), byId = new Map(nodes.map(n => [n.id, n])), took = new Map(), rows = new Map(), up = new Map();
  samples.forEach((id, i) => took.set(id, (took.get(id) || 0) + timeDeltas[i] / 1000));
  for (const n of nodes) for (const c of n.children || []) up.set(c, n.id);
  const nameOf = ({ callFrame: c }) => `${c.functionName || '(no name)'}${c.url ? ` (${inProject(c.url).replace(/^.*node_modules\//, '')}:${c.lineNumber + 1})` : ''}`;
  for (const [id, t] of took) {
    const row = k => rows.get(k) || (rows.set(k, { own: 0, all: 0 }), rows.get(k)), seen = new Set(); row(nameOf(byId.get(id))).own += t;
    for (let i = id; i != null; i = up.get(i)) { const k = nameOf(byId.get(i)); if (!seen.has(k)) { seen.add(k); row(k).all += t; } }
  }
  console.log(`${ts.length} pictures, ${(ms / ts.length).toFixed(0)} ms each${dry ? ' (nothing painted)' : quiet ? ' (their numbers)' : ''}. Own time and whole time of a function, ms a picture:`);
  for (const [k, r] of [...rows].filter(([k]) => !/^\((idle|root|program)\)/.test(k)).sort((p, q) => q[1].own - p[1].own).slice(0, +(args.top || 24))) console.log(`${(r.own / ts.length).toFixed(1).padStart(7)} ${(r.all / ts.length).toFixed(1).padStart(7)}  ${k}`);
} else if (args.stills) {
  const page = await openPage(), out = renderOut('stills'); mkdirSync(out, { recursive: true });
  await solo(page);
  console.log('GPU:', await page.evaluate(() => window.gpuInfo()));
  // a photo piece with no times: every panel, panel k at t = k (k = 1 … duration_s) → p01.png, p02.png, …
  const panels = args.stills === true;
  const list = panels ? Array.from({ length: Math.round(PIECE.dur) }, (_, i) => i + 1) : await timesOf(page, 'stills');
  const numbered = panels ? new Set() : new Set(fields(args.stills).map(v => String(v).trim()).filter(v => /^#[0-9]+$/.test(v)).map(v => +v.slice(1) / fps));
  for (const [i, s] of list.entries()) {
    const t0 = Date.now(), buf = await frameOf(page, s, 'image/png');
    const f = join(out, panels ? `p${String(i + 1).padStart(2, '0')}.png` : numbered.has(s) ? `f${String(Math.round(s * fps)).padStart(5, '0')}.png` : `t${s.toFixed(2).replace('.', '_')}.png`); writeFileSync(f, buf);
    console.log(`${f}  ${Date.now() - t0} ms`);
  }
} else if (args.png) {
  // PNG sequence (for GIFs): a loop's full cycle (frame n equals frame 0, so it isn't rendered), or --range=a:b.
  const probe = await openPage(), len = await lengthOf(probe); await probe.close();
  const [first, n] = picturesOf(...(args.range ? span(args.range) : [0, len]));
  const out = renderOut(args.loop ? 'loop_' + args.loop : 'png'), workers = +(args.workers || 3); mkdirSync(out, { recursive: true });
  let next = 0; const start = Date.now();
  await Promise.all(Array.from({ length: workers }, async (_, w) => {
    const page = await openPage('#' + w);
    while (next < n) { const i = next++; writeFileSync(`${out}/f${String(i).padStart(4, '0')}.png`, await frameOf(page, (first + i) / fps, 'image/png')); }
  }));
  console.log(`${n} frames → ${out}  (${((Date.now() - start) / n).toFixed(0)} ms/frame)`);
} else if (args.frames) {
  // Parallel and resumable: each worker pulls the next missing frame; files are written atomically. The .stamp file in the frames folder
  // records the source: scene, rig, settings, renderer. When it is another one now, the frames that the new source draws otherwise are
  // cleared first; the others stay. Which they are says the quiet pass: every picture has a number, made of all that is painted in it
  // (src/prints.js), and .prints keeps the numbers the frames were drawn with. No numbers, another machine, or --whole: all are cleared.
  const probe = await openPage(), len = await lengthOf(probe), stamp = await sourceStamp(probe), ground = await groundStamp(probe), card = await probe.evaluate(() => window.gpuInfo()); await probe.close();
  const [a, b] = args.range ? span(args.range) : [0, len], workers = +(args.workers || 4);
  mkdirSync(FRAMES_DIR, { recursive: true });
  const stampFile = join(FRAMES_DIR, '.stamp'), old = existsSync(stampFile) ? readFileSync(stampFile, 'utf8').trim() : null;
  const files = () => readdirSync(FRAMES_DIR).filter(f => /^f\d+\.jpg(\.tmp)?$/.test(f)), stale = files(), printsFile = join(FRAMES_DIR, '.prints'), total = Math.round(len * fps);
  const told = (() => { try { const q = JSON.parse(readFileSync(printsFile, 'utf8')); return q.ground === ground ? q.at : null; } catch { return null; } })();
  const keep = at => writeFileSync(printsFile, JSON.stringify({ ground, at }) + '\n');
  let numbers = old === stamp ? told : null;                    // the pictures' numbers under this source, as far as they are known
  if (stale.length && old !== stamp) {
    const here = stale.filter(f => f.endsWith('.jpg')).map(f => +f.slice(1, 6)).filter(n => n < total), known = told && !args.whole ? here.filter(n => told[n]) : [];
    if (known.length) numbers = await quietPass(known);
    const same = new Set(numbers ? known.filter(n => numbers[n] === told[n]) : []), odd = same.size ? await notAsKept(same, new Set(here.filter(n => !same.has(n))), numbers) : null;
    if (odd) {
      console.log(`WARN the picture at ${(odd.n / fps).toFixed(3)} s has its old number and is drawn otherwise now (${odd.far.toFixed(1)} of 255): src/prints.js missed something (write it down as a tool limit); the whole film is drawn`);
      same.clear(); numbers = null;
    }
    const gone = stale.filter(f => !f.endsWith('.jpg') || !same.has(+f.slice(1, 6)));
    for (const f of gone) unlinkSync(join(FRAMES_DIR, f));
    const at = stretches(gone.filter(f => f.endsWith('.jpg')).map(f => +f.slice(1, 6)));
    console.log(same.size ? `kept ${same.size} frames in ${FRAMES_DIR}: the scene or the rig changed, and draws them as before; cleared ${gone.length}${at.length ? `, at ${at.slice(0, 12).join(', ')} s${at.length > 12 ? ` and at ${at.length - 12} places more` : ''}` : ''}`
      : `cleared ${gone.length} old frames in ${FRAMES_DIR}: the scene, rig, settings or renderer changed since they were made`);
    if (numbers) keep(numbers); else if (existsSync(printsFile)) unlinkSync(printsFile);
  }
  writeFileSync(stampFile, stamp + '\n');
  const [first, n] = picturesOf(a, b), last = Math.min(total, first + n) - 1;
  const todo = []; for (let i = first; i <= last; i++) { const f = frameFile(i); if (!existsSync(f) || statSync(f).size < 1000) todo.push(i); }
  console.log(`${todo.length} frames to render (${last - first + 1 - todo.length} already done), ${workers} workers → ${FRAMES_DIR}`);
  // All pages of one browser share one process that speaks to the card, and that process is what a film waits for: so a film is drawn by
  // several browsers (--browsers), three pages each
  let next = 0, done = 0; const start = Date.now(), many = Math.max(1, Math.min(+(args.browsers || Math.ceil(workers / 3)), workers, todo.length));
  browsers.push(...await Promise.all(Array.from({ length: many - 1 }, launch)));
  // A page that the card drops (core.js, renderAt) is left: another browser goes on with that picture, after the one before it, which may be empty too
  await Promise.all(Array.from({ length: workers }, async (_, w) => {
    let page = await openPage('#' + w, browsers[w % many]), before = null, drops = 0;
    const draw = async i => {
      const url = await inPage(page, async t => { try { return await window.renderAt(t, 'image/jpeg', .94); } catch (e) { if (e.card) return null; throw e; } }, i / fps), f = frameFile(i);
      if (url) { writeFileSync(f + '.tmp', Buffer.from(url.slice(url.indexOf(',') + 1), 'base64')); renameSync(f + '.tmp', f); } return !!url;
    };
    while (next < todo.length) {
      const i = todo[next++];
      while (!await draw(i)) {
        if (before !== null && existsSync(frameFile(before))) unlinkSync(frameFile(before));
        if (++drops > 3) await stop([{ message: `the graphics card dropped page #${w} ${drops} times: something is wrong with the card or its driver, not with the drawing; the frames that are drawn stay, start again later`, t: i / fps }]);
        console.log(`NOTE the graphics card dropped page #${w} at ${(i / fps).toFixed(3)} s: another browser goes on there (nothing to do)`);
        const from = await launch(); browsers.push(from); page = await openPage('#' + w, from); const now = await page.evaluate(() => window.gpuInfo());
        if (now !== card) await stop([{ message: `the graphics card dropped page #${w}, and the new one is painted by another (${now} instead of ${card}): the frames that are drawn stay, start again later` }]);
        if (before !== null) await draw(before);
      }
      before = i;
      if (++done % 24 === 0 || done === todo.length) {
        const el = (Date.now() - start) / 1000;
        console.log(`frame ${done}/${todo.length}  ${(el / done * 1000).toFixed(0)} ms/frame effective  eta ${((todo.length - done) * el / done / 60).toFixed(1)} min`);
      }
    }
    await page.close();
  }));
  // the numbers of what has none yet: so that the next change draws only what it changes
  const nameless = files().filter(f => f.endsWith('.jpg')).map(f => +f.slice(1, 6)).filter(n => n < total && !(numbers && numbers[n]));
  if (nameless.length) { const got = await quietPass(nameless); if (got) keep({ ...numbers, ...got }); }
  // (when a file of the source was changed meanwhile, nobody knows what drew which frame, and the numbers are of neither)
  const again = await openPage(); if (await sourceStamp(again) !== stamp && existsSync(printsFile)) { unlinkSync(printsFile); console.log('a file of the scene or the rig was changed while the film was drawn: its numbers are thrown away'); }
} else if (args.clip) {
  const page = await openPage(), len = await lengthOf(page);
  const [first, n] = picturesOf(...(args.range ? span(args.range) : typeof args.clip === 'string' ? span(args.clip) : [0, len]));
  const audio = args.audio || await page.evaluate(() => PROJECT.audio || '');
  if (audio && ncSound(audio)) { console.error(`render.mjs: audio ${audio}: refused: non-commercial sound never goes in a piece (components/rules.md F8; maker check M12)`); await closeBrowsers(); process.exit(1); }
  const out = renderOut('clip.mp4'); mkdirSync(dirname(out), { recursive: true });
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    ...(audio ? ['-ss', String(first / fps), '-t', String(n / fps), '-i', audio, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest'] : []),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const start = Date.now();
  for (let i = 0; i < n; i++) {
    const buf = await frameOf(page, (first + i) / fps, 'image/jpeg', .93);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 24 === 0 || i === n - 1) console.log(`frame ${i + 1}/${n}  ${((Date.now() - start) / (i + 1)).toFixed(0)} ms/frame`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  console.log(`wrote ${out}`);
} else {
  console.log('nothing to do: see the usage notes at the top of render.mjs');
}
if (args.loop && !PIECE && !args.canvas && (args.stills || args.sheet)) console.log('note: a loop says no canvas of its own: it was drawn upright, 1080x1920; a loop of a wide film needs --canvas=1920x1080');
await closeBrowsers();
