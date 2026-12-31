// The browser of a render: how it is started, how it ends, and what becomes of one that was left open. The programs of the engine
// (render.mjs, gpu_probe.mjs) start theirs here and nowhere else; nobody starts one by hand, and nobody has to close one.
//   - It is held by a pipe, not by a port of the computer. When its render is gone, for whatever reason, the pipe ends and the browser ends with
//     it; and no other program can speak to it. (A browser with an update waiting puts it in and starts itself anew. The render knows
//     nothing of the new one: with a port it stood there, hidden, until somebody found it.)
//   - It keeps its files in a folder of its own among the computer's temporary files, with our mark and the number of its render in the name:
//     production-house-<number>-XXXXXX. The folder goes when the browser has ended; what a render left that was cut off, the next one takes away.
//   node browser.mjs --left-open      ends what a render left open, and says it. python3 src/prod/render.py --left-open runs this.
//     --list=["…", "…"]               the command that lists the programs of this computer, when it has no `ps` (its own file says it: runbook §1)
import puppeteer from 'puppeteer-core';
import { spawnSync } from 'node:child_process';
import { readdirSync } from 'node:fs';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { whileWaited } from './waited.mjs';

const OURS = /^production-house-(\d+)-\w{6}$/, open = [];            // open: this render's own: { browser, folder }
const there = number => { try { process.kill(number, 0); return true; } catch (e) { return e.code !== 'ESRCH'; } };
const takeAway = folder => rm(folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 }).then(() => 1, () => 0);

// The folders of renders that are gone; returns how many it took away (one that a browser still holds may stay: next time)
async function sweep() {
  const old = readdirSync(tmpdir()).filter(name => { const m = name.match(OURS); return m && !there(+m[1]); });
  return (await Promise.all(old.map(name => takeAway(join(tmpdir(), name))))).reduce((a, b) => a + b, 0);
}

export async function openBrowser(chrome, args) {
  if (!open.length) {                                                  // the first one of this program
    whileWaited(() => closeBrowsers());                                        // a render nobody waits for ends by itself (waited.mjs)
    for (const [signal, code] of [['SIGINT', 130], ['SIGTERM', 143], ['SIGHUP', 129]]) process.on(signal, () => closeBrowsers().then(() => process.exit(code)));
    sweep().catch(() => { });
  }
  const mine = { folder: await mkdtemp(join(tmpdir(), `production-house-${process.pid}-`)) };
  open.push(mine);
  mine.browser = await puppeteer.launch({ executablePath: chrome, headless: true, pipe: true, protocolTimeout: 0, userDataDir: mine.folder, args, handleSIGINT: false, handleSIGTERM: false, handleSIGHUP: false });
  return mine.browser;
}

// All browsers of this program: closed, or ended when they do not close within eight seconds (a page in the middle of a drawing)
export async function closeBrowsers(patience = 8000) {
  await Promise.all(open.splice(0).map(async ({ browser, folder }) => {
    if (browser) {
      let late;
      await Promise.race([browser.close().catch(() => { }), new Promise(ok => { late = setTimeout(ok, patience); })]);
      clearTimeout(late);
      if (browser.process()?.exitCode === null) browser.process().kill('SIGKILL');
    }
    await takeAway(folder);
  }));
}

// ---------- what was left open ----------
// All programs of this computer: their number → { said: their command, by: the number of the one that started them (0: a list of its own does not say it) }
function programs() {
  const own = process.argv.find(a => a.startsWith('--list=')), [name, ...said] = own ? JSON.parse(own.slice(7)) : ['ps', '-axww', '-o', 'pid=,ppid=,args='];
  const got = spawnSync(name, said, { encoding: 'utf8', maxBuffer: 1 << 28, windowsHide: true });
  if (got.status !== 0) throw new Error(`the programs of this computer could not be listed (${name}: ${got.error?.message || got.stderr.trim().split('\n')[0]})`);
  return new Map(got.stdout.split(/\r?\n/).map(l => l.match(own ? /^\s*(\d+)() (.*)$/ : /^\s*(\d+)\s+(\d+) (.*)$/)).filter(Boolean).map(m => [+m[1], { by: +m[2], said: m[3] }]));
}

// The number of the render a browser was started for, or 0 when it is nobody's of ours (a person's own browser is never touched). It is one without a window, and
// the folder it keeps its files in, that very folder and nothing else on its line, has our name. (A part of a browser is no browser: it ends with it.)
function renderOf(said) {
  const folder = said.match(/--user-data-dir=((?:(?!\s(?:[\\/"-]|\w+:))[^"])*)/)?.[1] || '';          // up to a quote, or to a blank with the next word of the command behind it
  return / --headless/.test(said) && !/ --type=/.test(said) ? +(folder.split(/[\\/]/).pop().trim().match(OURS)?.[1] || 0) : 0;
}

// The browsers of our renders: those whose render still runs draw, and stay: the number in the name is a render's, or whoever started the browser is one (a
// render in a box with numbers of its own). The others are ended (their parts end with them).
async function leftOpen() {
  const all = programs(), runs = number => /node/i.test(all.get(number)?.said || ''), of = number => renderOf(all.get(number)?.said || '');
  const found = [...all].map(([number, p]) => ({ number, by: p.by, render: of(number) })).filter(p => p.render && of(p.by) !== p.render);       // (a part that has just begun has its browser's own command still)
  const left = found.filter(p => !runs(p.render) && !runs(p.by));
  for (const { number } of left) for (const whom of [-number, number]) try { process.kill(whom, 'SIGKILL'); break; } catch { /* no group of its own: itself */ }
  for (let i = 0; i < 30 && left.some(p => there(p.number)); i++) await new Promise(ok => setTimeout(ok, 100));
  const stay = left.filter(p => there(p.number)).map(p => p.number);
  return { draw: found.length - left.length, ended: left.length - stay.length, stay, folders: await sweep() };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url) && process.argv.includes('--left-open')) {
  try { console.log('LEFT-OPEN ' + JSON.stringify(await leftOpen())); } catch (e) { console.error('browser.mjs: ' + e.message); process.exit(1); }
}
