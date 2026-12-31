<!-- Working rules: the machine. How a picture, a sound and a finished file are made. Read by the film maker and the two drawers, section by section, when they need it. The steps of the work are in maker-checklist.md; this page says how each tool is started and what it does. -->

# The runbook: rendering, sound, captions and the finish

> **Start every render through the one door:** `python3 src/prod/render.py <flags>`, from the project folder. It finds the season's engine, Node.js, Chrome and the folder by itself. Never start `node` by hand. `python3 src/prod/render.py --check-machine` says what is missing.
> Names in `<…>` come from what you were given: the order, the kit card and its manual, the storyboard, `piece.md`.

## 1. What is on the machine
| Piece | Where |
|---|---|
| The engine (p5.js, p5.brush, puppeteer) | `src/anim/`; its card: `components/engines/canvas-2d.md` |
| Node.js and Google Chrome: the way to the graphics card | where the programs run; a computer that needs another way: below |
| FFmpeg with libass (and NVENC, when the card has it) | on the shell's search path |
| The sound library | `src/anim/audio/`: `sfxlib.py`, `palettelib.py` (what every palette is built on), `sound_template.py` |
| Python with numpy and scipy | the house's own, in `core/.venv`: `python3 src/house.py python` makes it from `core/requirements.txt`; every program finds it by itself |
| The finish | `src/video/`: `finish.sh` (with `loudness.py`, `measure.py`), `still.sh`; for real footage `reframe.py`, `shake.py` |
| Python with a graphics card (real footage only) | an environment of its own with torch, torchvision, opencv, numpy and scipy; `<venv>` in §8 is its folder |

If the engine's `node_modules` are missing: `cd src/anim && npm ci`. If a program says that numpy or scipy is not there: `python3 src/house.py python`.

**When Chrome draws without the graphics card** (`--check-machine` says so, and a render stops with these words): no picture is judged or measured from that. In software it is another picture, and many times slower. Chrome has other ways to a card: `node src/anim/gpu_probe.mjs <the path of Chrome>` says which card each of them finds, and with which flag (the one time that `node` is started by hand); `--chrome=<path>` names another Chrome. When none of them names your card, its driver is missing, or Chrome cannot reach the card from where it runs (a container, for example): that is mended first (`nvidia-smi` names an NVIDIA card whose driver is there). `--soft-gl` draws without a card, for flat scenes of a short only.

**The browser starts and ends with its render.** Nobody opens Chrome for the house by hand, and nobody has to close it: every render starts one of its own, which cannot be seen, and it ends when the render ends, also when that fails, is stopped or is killed. (The render holds it by a pipe. It opens no port of the computer, so no other program can speak to it.) **At the end of a day's work one command makes sure: `python3 src/prod/render.py --left-open`.** It closes the browser of a render that is gone and takes its temporary files away; `--check-machine` does the same at the start. Ours are known by two things: they have no window, and the folder they keep their files in is called `production-house-…`. One that is at work stays, and your own Chrome is never touched.

**What only one computer needs is written down once, outside the house:** in `~/.config/production-house/machine.py` (another place: the variable `HOUSE_MACHINE`). Most computers need no such file. It is an input like the others: it tells of a computer and not of films, so nothing of it stands in the core. It holds only what is needed, each thing for itself; then `--check-machine` again:

| In the file | What it gives |
|---|---|
| `FLAGS = ["--gpu-angle=vulkan"]` | flags that every render gets on this computer |
| `PLACES = 8` | how many pages draw at the same time (14 when nothing is said). Too many fill the card's memory, and then none comes to an end: a small card takes fewer |
| `def command(line, args, folder)` | the command that runs `node <line> <args>` in that folder, when the engine is started in another way (in a container, on another computer): `(the command as a list, the folder it is started from, or None)`; `(None, why)` when it cannot |
| `def path(file)` | a file as the engine is to be given it there (`render.py --path=<file>` prints it) |
| `PROGRAMS = ["…", "…"]` | the command that lists the programs there, one on each line: its number, then its command. Only for a computer that has no `ps`; `--left-open` looks through the list |
| `def needs()` | more rows of `--check-machine`: `[(is it there, what, what was found)]` |

## 2. Render
The whole list of flags is at the top of `src/anim/render.mjs`; what each tells you about a picture is in the engine card §4.

| To | Flags |
|---|---|
| look at chosen moments | `--piece=<content_id> --sheet=0.5,1.5,2.5 --cols=4 --w=270 --out=keys.jpg` |
| look at every picture of a motion (or at one every quarter of a second: `--strip=4.6:9:.25`) | `--piece=<content_id> --strip=4.6:5.3 --cols=8 --w=200 --out=strip.jpg` |
| look at a detail | `… --crop=x,y,w,h`, or `… --zoom=<actor>` (each picture whole and, beside it, that part enlarged) |
| draw the film | `--piece=<content_id> --frames --workers=4` |
| draw full-size pictures | `--piece=<content_id> --stills=1.2,3.4`; a photo piece: `--stills` |
| draw a part of the kit alone | `--brand=<code> --loop=<name> --sheet=…` (add `--canvas=1920x1080` for a 16:9 season); before its hand-in also `--desk=<season_id>/<lot>` |
| measure | `--piece=<content_id> --probe=<times> --actors=<names>`; `--light=…`, `--see=…` |

- **With `--piece`,** the length, the frame rate, the canvas and the brand come from `piece.md`, and a bare `--out` name goes into the piece's `checks/`.
- **`--frames` goes on after a stop:** pictures that are there are not drawn again. **After a change of the scene or the kit give the same command again: it draws only the pictures that the change makes others, and says at which seconds they are** (when somebody else has handed something into the kit since: look at your film there). Each picture has a number made of all that is painted in it; the frames whose number is still the old one stay, and some of them are drawn once more to prove it. When it says of a picture that it depends on what was drawn before it, the frames stay: write the sentence down for the kit (a store that rounds: `maker-checklist.md` §8, 1). So mend in as many rounds as the film needs. (`--whole` draws all of them; when a setting or the renderer changed, all are drawn by themselves.)
- **Other renders are none of your business:** a render waits for its place at the graphics card (engine card §2). `INFO render waits for its place` is not a fault; starting it again makes it wait longer.
- **It stops (exit 1)** on a page error and on a file that does not load. Warnings `WebGL: INVALID_OPERATION … uniform1i/uniform3f` (five, once per page) are harmless.
- **`NOTE the graphics card dropped page …`** The card let a page go in the middle of the film. There is nothing to do: another browser goes on, and no empty picture is kept. When it stops with these words, start the same command again: the frames that are drawn stay.
- **The same scene gives the same picture** on the graphics card; soft light may differ by a few steps of 255 from run to run, which no eye sees. A software render differs a little more: compare those by PSNR or SSIM.
- **To see a piece move in Chrome:** `--piece=<content_id> --url` prints the page's address.

## 3. The scene
How a scene is written: `src/anim/ANIMATION_GUIDE.md`. What holds here:
- A scene holds **no colour, no drawing of a place and no text.** Colours come from the kit (`BRAND`, `PAL`), the place from the kit's own call, the words go on afterwards (§5).
- **Watercolour `fill`** only on the graphics card: in software it takes about 20 seconds a picture.
- **The first picture** shows what the format's rule for frame 0 asks (the format card). An opening iris is centred on the main character's middle and starts at the larger of two numbers: the format's `first_frame.min_iris_radius_px`, and the radius that holds him whole in that framing (the kit's manual).
- **The same scene code serves both canvas shapes:** the kit's named cameras have a table for each. The same `push` is a bigger move at a smaller zoom. A 16:9 picture shows far more of the place to the left and right: something that comes from outside starts beyond the camera's own edge, never at a number that was right for 9:16.
- A straight line of two points needs a curve of 0 (`inkLine(pts, sw, colour, brush, 0)`) in a kit without `wholeLines` (engine card, "Known limit").

## 4. Sound
1. **`sound.py`** in the piece folder is a copy of `src/anim/audio/sound_template.py`. It takes the length from `piece.md` and writes `renders/sound.wav`. Every sound stands at the second of its picture, with the storyboard's row behind it (`# S12`), and is panned to where its cause is on the screen. The sounds are the kit's palette, which the copy has loaded already (its functions and levels are in the kit's manual), and its last line writes the list of cues that the check reads; `sfxlib.py` is what a palette is built from.
2. `python3 <the piece folder>/sound.py` runs from any folder.
3. **Check without ears** (nobody here can hear; the owner judges the taste): `ffmpeg -i <piece>/renders/sound.wav -filter_complex "showwavespic=s=1800x220:split_channels=1" -frames:v 1 <piece>/checks/wave.png`: each event stands at its time and side. `showspectrumpic` tells tones from noise.
4. **Balance.** A pure tone stays at a gain of .25 or less: one loud sine pushes everything else down. **Mind the loudest hits:** the finish brings the file to its loudness with one gain and cuts only the peaks that go over. Its line says by how much (`sound.peak_cut_db`). Above about 6 dB it warns (`sound.warn`: copy the sentence into the report): turn that hit down in `sound.py` and finish again. Above 15 dB, or outside the format's band, it makes nothing and says why: then the mix is wrong, not the tool. **A film with quiet beds:** the quieter they are, the more the finish lifts the whole, and its limiter then pulls every hit down, though none of them stands out alone: `m.points()` of the sound library, once, before `m.write(…)`, rounds the highest points of the whole mix off (a bell comes after it), and the limiter has nothing left to do.
5. **Only sound that may be sold.** The finish refuses a file, or a `sound.py`, that comes from or names a model or a folder whose licence forbids commercial use (fixed rule; check M12), also in a comment.

## 5. Captions
`python3 src/prod/sb2ass.py <storyboard> <piece>/captions.ass` writes them from the storyboard's text rows. What it obeys, and what to know when you look:
- **The style file of the kit for the format** (`caption_style_files` in the kit card): the styles, the sizes, the fonts. The text block with its outline stays inside the format's zones (`zones` in the format card).
- **Lines are broken by hand** (`\N`): there is no automatic wrap. At most `max_chars_line` characters and `max_lines` lines (the format card).
- **Captions only through libass, never through ffmpeg's `drawtext`** (it knows none of our styles, zones and line breaks). The font of a second language may have its own letters only: Latin letters, digits and punctuation inside such a line switch to a Latin style and back (`{\rSub}2{\rSecond}`; `sb2ass.py` does it when the kit card names the letters, `"second_letters"`). Look at every caption of a second language at full size.
- **Measured, not guessed:** `capcheck.py` (the height of the letters), `safebox.py` (the zones drawn on the finished picture).

## 6. The finish
(All the steps from the finished motion to the checked file, in their order, with one command: `python3 src/prod/closing.py <content_id>`.)
`python3 src/prod/finish.py <content_id>` makes the final file and the textless master, and writes `checks/finish.json`. It runs `src/video/finish.sh <pictures> <sound.wav | -> <captions.ass | -> <out.mp4> [fps]`:
- **Picture:** H.264, yuv420p, on the graphics card (NVENC); when that does not work it says so and uses libx264.
- **Sound** (`src/video/loudness.py`): measured, moved to −14 LUFS with one fixed gain, only the peaks cut that would go over; then a trial copy in AAC is measured, because the encoder adds peaks of its own (.2 to 1.5 dB; up to 7 at a hard hit, or where a broad noise begins all at once), and it is done again until the copy holds. What the encoder adds at a few places is taken back at these places alone, for some hundredths of a second (`sound.dips` in the finish line: from, to, dB): no sound has to be bent for the encoder's sake. AAC, 192 kb/s, 48 kHz stereo; padded or cut to the length of the picture.
- **Its line** (JSON, one line; the finish report holds it): `duration_s`, `frames`, `fps`, `size`, `bytes`; `lufs`, `tp_db` (check M8: −15 to −13 LUFS, true peak at most −1 dBTP); `frame0`, `median`, `frame0_ratio`, `frame0_pass` (check M10: the first picture is at least half as bright as the middle one); `encoder`, `captions`, `fontsdir`; `sound` (what the loudness step measured and did).
- `python3 src/video/measure.py <file.mp4>` measures any finished file the same way.

## 7. A photo, panel by panel
1. `python3 src/prod/render.py --piece=<content_id> --stills`: `still.js` draws panel k at t = k seconds, on a 9:16 canvas, into `renders/stills/p01.png`, `p02.png` …
2. `src/video/still.sh <panel.png> <captions.ass | -> <out_base> 1080:1350:0:<y>`: crops to 4:5 **before** the text goes on, burns the captions, and writes the PNG (the master) and the JPG (the upload copy). `<y>` lies inside the range `sbcheck.py` prints for that panel. The caption file's size must be the cropped size.
3. **Readable small?** `ffmpeg -i <panel>.jpg -vf scale=360:-1 <piece>/checks/p01_360.png`.

## 8. Real footage (a phone video to 9:16)
```bash
# stabilize, in two passes
ffmpeg -i in.mp4 -vf "vidstabdetect=shakiness=8:accuracy=15:result=t.trf" -f null -
ffmpeg -i in.mp4 -vf "vidstabtransform=input=t.trf:smoothing=60:optzoom=1:interpol=bicubic,unsharp=5:5:0.6" -c:v h264_nvenc -cq 20 -an stab.mp4
<venv>/bin/python -I src/video/shake.py in.mp4 stab.mp4              # measure it
# 16:9 to 9:16, following the animal or the person; then LOOK at debug.jpg
<venv>/bin/python -I src/video/reframe.py stab.mp4 v916.mp4 debug.jpg detect
# slow motion, three times, with pictures in between (slow: about 14 s for each second)
ffmpeg -ss <from> -t <length> -i v916.mp4 -vf "setpts=3*PTS,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -c:v h264_nvenc -cq 19 slow.mp4
```
- Where the cuts are: `ffmpeg -i in.mp4 -vf scdet=threshold=10 -an -f null - 2>&1 | grep scd.time`.
- **Somebody else's footage:** its licence is honoured (CC BY and BY-SA: a credit one can see). It lies in a folder of its own, and Python reads it with `-I`.

## 9. How long things take
Every computer has its own times. These say what goes at once, and what is started in the background.

| Job | About |
|---|---|
| a flat painted picture, on the graphics card | less than a tenth of a second when it draws alone; more beside others |
| a picture full of watercolour | ten times as long |
| a sheet | some seconds |
| the soundtrack of a short | a second |
| the finish of a short; of a long film | some seconds; some minutes, most of them for the loudness |
| all the closing steps (`closing.py`) after a small mend in a film of some minutes | a quarter of an hour and more: in the background |
| stabilizing or following real footage | a little longer than the footage |

## 10. The limits
| What | The limit |
|---|---|
| Sound | nobody here can hear: levels, times and sides are measured; whether it is good is for the owner |
| A line in a second language | by hand: where it breaks |
| The safe zones | the platforms publish none; the numbers in the format cards come from guides that disagree. A private test post decides |
| The peaks | the encoder's overshoot jumps with tiny changes (.2 to 1.5 dB; up to 7 where a broad noise begins all at once): the finish measures the encoded copy, and turns down the places where it does |
| Real footage | motion blur stays; a fast or half hidden subject is missed by the follower: look at the debug sheet |
| AI sound and AI video | not used: open sound models forbid commercial use; the style is drawn by code |
