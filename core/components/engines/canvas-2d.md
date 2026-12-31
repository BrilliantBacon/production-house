<!-- Engine card (Video production's input 22). It describes the engine as it is; the code is src/anim/. -->

# Engine: painted 2D in a browser (`canvas-2d`)

```json
{
  "type": "engine",
  "id": "canvas-2d",
  "version": "1.0",
  "program": "src/anim/render.mjs",
  "door": "src/prod/render.py",
  "dimensions": 2,
  "needs": ["Node.js, with src/anim/node_modules", "Google Chrome", "a graphics card Chrome can use", "FFmpeg with libass"]
}
```

> **What an engine is:** the program that turns a scene into frames, and measures them. A style sheet names its engine. Every production program starts an engine through one door, `src/prod/renderlib.py` (the command for a person or an agent: `python3 src/prod/render.py <flags>`), never by itself.
> A second engine (Blender, for 3D) is a second card and a second entry in `renderlib.py`. Nothing else in the module names the program that draws.

## 1. What it is
p5.js and p5.brush scenes, drawn frame by frame in a headless Chrome on the graphics card. The flags: the top of `src/anim/render.mjs`. How to write a scene: `src/anim/ANIMATION_GUIDE.md`.

## 2. The machine (input 27)
- `python3 src/prod/render.py --check-machine` says what is there and what is missing, before any render.
- The door looks for Node.js and Chrome where the programs run. A computer on which that way does not lead to the card has a small file of its own, outside the house, that says how (runbook §1). Without the card nothing is drawn, unless `--soft-gl` asks for it.
- Another graphics card may draw a pixel differently. The frames a kit is checked against carry the card's name.
- **A render waits for its place.** At most 14 pages of the engine draw at the same time on one computer, for all projects, all agents and all trial copies together (a film takes as many places as it has workers, and never more than half). Whoever finds the places taken stands in line; after 15 seconds the render says so (`INFO render waits for its place`): nothing is wrong, and starting it again makes it wait longer. The waiting is not counted in the drawing's own time, but it is in a limit you put around the command (`timeout …`): give a long check room, or start it in the background. **Fewer or more places, while everybody works:** `echo 10 > /tmp/studio-renders/places` (delete the file, and it is 14 again; for good: `PLACES` in the computer's own file, runbook §1). Why: with many at once the card's memory is full, none comes to an end, and no new page opens.
  - **A single picture goes past the long jobs.** What takes minutes in the background (the kit's loops at a hand-in, the old frames, a film with its workers) stands in a line of its own and holds at most 60 of 100 places, all together (`renderlib.LONG`): a still, a strip or a sheet finds a place beside them.
  - **A render nobody waits for ends by itself.** Whoever stops a render, by a time limit or by hand, stops only its starter. The render looks every five seconds whether its starter is still there, and closes its browser when it is not (`src/anim/waited.mjs`): a job that was cut off is over, and its places at the card are free.
- **The browser starts and ends with its render** (`src/anim/browser.mjs`): it is held by a pipe, so it ends too when the render is killed, and it opens no port of the computer. Nobody starts or closes one by hand; `python3 src/prod/render.py --left-open` makes sure that none was left (runbook §1).

## 3. What an engine must give Video production
Every engine gives Video production the same eight things. Where this one gives them:

| # | What | Here |
|---|---|---|
| 1 | draw one frame at any second | `--stills=<times>` |
| 2 | make a sheet of chosen frames | `--sheet=<times>`; a stretch of motion: `--strip=<from>:<to>` |
| 3 | draw every frame at the format's size and rate, able to go on after a stop | `--frames --workers=4` |
| 4 | draw the same frame twice the same way | yes; proved by `src/prod/rigcheck.py` |
| 5 | say where each named thing is, and how much of it is seen | `--probe=<times> --actors=<names>` (a see-through part is measured when its own paint call says `body: true`) |
| 6 | show one part at rest, moved and scaled | a model loop: `--brand=<id> --loop=<name>` |
| 7 | say exactly which files a picture was made from | `--info`; the stamp in the frames folder |
| 8 | run from a command and say if it failed | yes; it also refuses a page that loads a forbidden file |

## 4. What it says about a picture
All of it through the door, `python3 src/prod/render.py …`; the exact form of each flag is at the top of `src/anim/render.mjs`.

| To see or to know | Flag |
|---|---|
| each frame whole and, beside it, a part of it enlarged (a box, or a named thing, which it follows) | `--sheet=… --zoom=x,y,w,h` or `--zoom=<actor>` |
| words under each cell, readable at any cell width: given, or the titles the model loop gives (`LOOPS.<name>.titles`) | `--sheet=… --labels='one\|two'` or `--labels` |
| a short event, never missed: the times come from the kit's own helper | `--sheet='<helper>(…)'`, also in `--stills`, `--probe` and `--at` |
| a value of the kit or of a scene, as JSON, for a sound or a storyboard: never copied by hand | `--eval='<helper>(…)'` |
| how bright and what colour a place is on the finished frame, and how far it changes from one time to another | `--light='<actor>\|x,y,w,h' --at=<times>`; in words: `python3 src/prod/probe.py <content_id> --light <place> … --at <times>` |
| where a picture goes | `--out`: a bare name goes to the piece's `checks/`; a path with folders is counted from the folder you stand in; never the engine's folder |
| what stopped a render | the first line: the error, with its file and line |

## Known limit
- The engine finds a brand's 2D drawings at `components/brands/<brand>/rig/`. One brand has one 2D kit today. A second 2D style of the same brand needs the kit's own folder passed to the engine: a small change, made when it is needed.
- **Units.** p5.brush counts in the units of the shape itself, one step a unit. A long shape with straight corners (`paint` without `curv`; longer than one to two canvases in its own units, by where it stands, and drawn at a small scale) is filled but gets no outline: give it a small `curv` (.05), then it is drawn whole. A curved shape of only a few units, drawn at a large scale, comes out as a coarse polygon with a dotted outline: draw it in units near a px. **A kit that says `wholeLines: true` in its `brand.js` needs neither:** every outline it asks for is drawn (a new kit starts with it; an older one turns it on with its next round of drawings, because its old frames change).
- A line of two points (`inkLine`) draws nothing while its curve is above 0, and the default is .5: give it `0` as the last value (a kit with `wholeLines` gets it drawn).

## Changelog
- 1.0: the first version. Flags and mends that came later change no picture of a finished video, so the version stays.
