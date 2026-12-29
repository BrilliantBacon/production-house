# `src/anim/`: the painted-2D engine

The program that draws: p5.js and p5.brush scenes, picture by picture, in a headless Chrome on the graphics card. It is started only through `python3 src/prod/render.py` (the one door; `plan/production/runbook.md`). Its card, with what it can do and its limits: `components/engines/canvas-2d.md`.

It is adapted from the MIT-licensed [Claude Animation Base](https://github.com/JohnHeibel/ClaudeAnimationBase) (`LICENSE`).

| Path | What it is |
|---|---|
| [ANIMATION_GUIDE.md](ANIMATION_GUIDE.md) | how a scene is drawn: the craft, and every call of the engine |
| [render.mjs](render.mjs) | the renderer: sheets, strips, enlarged parts, stills, all pictures of a film, the probe. Every flag is described at its top |
| [studio.html](studio.html) | the page it opens: the engine, one kit's drawings, one piece |
| [src/](src/) | the engine: `core.js` (painting, time, motion, camera, light, paper), `fx.js` (painted marks), `shapes.js`, `seen.js`, `timeline.js` (shots, loops, the wipe), `prints.js` (a number for each picture, made of all that is painted in it: after a change only the others are drawn again), `config.js` (the page's settings) |
| [audio/](audio/) | the sound library: `sfxlib.py`, `palettelib.py` (what every palette is built on), `sound_template.py` (a piece's `sound.py` starts as a copy) |
| [waited.mjs](waited.mjs) | is anybody still waiting for this render? When the program that started it is gone, it ends |
| [gpu_probe.mjs](gpu_probe.mjs) | which graphics card a set of Chrome flags gets |

**What it draws comes from outside:** a kit's drawings (`components/brands/<code>/rig/`, named by the kit card) and a piece (`content/<season>/<episode>/<content_id>/`). Nothing of a series is in this folder.
