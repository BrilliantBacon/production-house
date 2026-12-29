# The production house

A house that makes cartoon films, run by Claude Code. You say who your character is and what you want; it gives back a movie script and finished films. It has two modules, modelled on a film studio:

- **the Story writer:** input → movie script;
- **Video production:** movie script → films, vertical (9:16, 10 to 45 seconds) or horizontal (16:9, a few minutes).

Everything is made by code: the pictures are painted one by one with p5.js and p5.brush, the sound is computed, the captions are burned in. No AI pictures, no AI sound, no samples. **It posts nothing anywhere.**

## Start
1. Download it, and let it lay its links (once):
   ```
   git clone <the address of this page> production_house
   cd production_house
   python3 core/src/house.py links
   ```
   Then open Claude Code in that folder and say what you want, for example: *"Make a new series about a small robot who waters one cactus. Make one short film of ten seconds."* Claude reads `CLAUDE.md` and goes on from there.
2. **Your character is the first input: this house has none of its own.** What you say about it stands on one page, `projects/<code>/input/character.md`: who it is, how it looks, what it is like, where it lives. One sentence for each is enough, and drawings of your own can be added. What you leave open Claude proposes, and you say yes or change it.
3. Your series gets a folder of its own, `projects/<code>/`, with its own git. **It is yours:** this repository leaves it out.
4. You watch the finished film and say OK, FIX or DROP. An OK puts it into `projects/<code>/output/`.

**A newer version of the house:** `git pull` in `production_house`, then `python3 core/src/house.py links` once more. It says what it changed in a series of yours; that is committed there.

## What it needs
Claude Code; Python 3.12 with numpy and scipy; Node.js 22.12 or newer; Google Chrome; FFmpeg with libass; a graphics card. Once, in `core/src/anim`: `npm ci`. Then, in `core/`: `python3 src/prod/render.py --check-machine` says what is missing, and whether Chrome reaches the graphics card (when it does not: `core/plan/production/runbook.md` §1).

It was made and is used on Ubuntu 24.04 and an NVIDIA card. The programs know macOS too, but nobody has tried them there yet.

## Licence
MIT (`LICENSE`). The drawing engine is adapted from the MIT-licensed [Claude Animation Base](https://github.com/JohnHeibel/ClaudeAnimationBase) (`core/src/anim/LICENSE`). The font (Lilita One) is under the SIL Open Font Licence; its text lies beside it.
