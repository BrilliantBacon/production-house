# The production house

A house that makes cartoon films, run by Claude Code. You say who your character is and what you want; it gives back a movie script and finished films. It has two modules, modelled on a film studio:

- **the Story writer:** input → movie script;
- **Video production:** movie script → films, vertical (9:16, 10 to 45 seconds) or horizontal (16:9, a few minutes).

Everything is made by code: the pictures are painted one by one with p5.js and p5.brush, the sound is computed, the captions are burned in. No AI pictures, no AI sound, no samples. **It posts nothing anywhere.**

## Start
1. Download it, and let it lay its links and its Python (once):
   ```
   git clone <the address of this page> production_house
   cd production_house
   python3 core/src/house.py links
   python3 core/src/house.py python
   ```
   (The second lays the house's own Python with its two libraries beside the programs; they find it by themselves.) Then open Claude Code in that folder and say what you want, for example: *"Make a new series about a small robot who waters one cactus. Make one short film of ten seconds."* Claude reads `CLAUDE.md` and goes on from there.
2. **Your character is the first input: this house has none of its own.** What you say about it stands on one page, `projects/<code>/input/character.md`: who it is, how it looks, what it is like, where it lives. One sentence for each is enough, and drawings of your own can be added. What you leave open Claude proposes, and you say yes or change it.
3. Your series gets a folder of its own, `projects/<code>/`, with its own git. **It is yours:** this repository leaves it out.
4. A finished film lies in `projects/<code>/output/` by itself. Watch it there when you like, and say OK, FIX or DROP: a film you send back goes out, and its next version comes in when it is finished.

**A newer version of the house:** `git pull` in `production_house`, then the same two commands once more: `python3 core/src/house.py links` says what it changed in a series of yours (that is committed there), `python3 core/src/house.py python` does something only when the list of the libraries was changed. And `npm ci` in `core/src/anim`, when the check of the machine (below) says that the engine's packages are not as listed.

## What it needs
Claude Code; Python 3.12 or newer with its part `venv` (some systems keep it in a package of its own, `python3-venv`; numpy and scipy come with the second command above); Node.js 22.12 or newer; Google Chrome; FFmpeg with libass; a graphics card. Once, in `core/src/anim`: `npm ci`. Then, in `core/`: `python3 src/prod/render.py --check-machine` says what is missing, and whether Chrome reaches the graphics card (when it does not: `core/plan/production/runbook.md` §1).

It was made and is used on Ubuntu 24.04 and an NVIDIA card. The programs know macOS too, but nobody has tried them there yet.

## Licence
MIT (`LICENSE`). The drawing engine is adapted from the MIT-licensed [Claude Animation Base](https://github.com/JohnHeibel/ClaudeAnimationBase) (`core/src/anim/LICENSE`). The font (Lilita One) is under the SIL Open Font Licence; its text lies beside it.
