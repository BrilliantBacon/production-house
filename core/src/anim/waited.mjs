// Is anybody still waiting for this render?
// The program that started it may be gone before it is done: an agent's time limit, a stopped check. What it has started need not end
// with it, and the browser keeps its part of the graphics card: such a render draws for nobody, for hours. So the render looks every few seconds whether its starter is there, and stops when it is not.
const starter = process.ppid;

export function gone() {
  if (process.ppid !== starter) return true;                                   // Linux, macOS: whose starter ended belongs to another one
  try { process.kill(starter, 0); return false; } catch (e) { return e.code === 'ESRCH'; }          // elsewhere: its number stays, but nobody has it
}

export function whileWaited(stop, every = 5000) {
  const look = setInterval(async () => {
    if (!gone()) return;
    clearInterval(look);
    console.error('render.mjs: nobody waits for this render any more (the program that started it has ended): it stops');
    setTimeout(() => process.exit(3), 10000);                                  // a page that is busy drawing may not let the browser close
    try { await stop(); } catch { /* it ends all the same */ }
    process.exit(3);
  }, every);
  look.unref();
}
