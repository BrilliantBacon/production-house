<!-- Working rules of Video production: how a video is made (functions VP14 to VP23), how a photo is made, and how a lot is built (VP5, VP6). -->

# Making a video, a photo and a build lot

> **Who uses this:** the film maker (§3, a video; §8, when a lot is a film's layout or its sounds), the character drawer and the set drawer (§8), and whoever makes a photo (§4). The functions and their order: `video-production.md`; who is who: `producer.md` §1c. Between them stand the programs' checks, the director's one look, the film review, and the owner's watching **and listening**.
>
> **Numbers** live in the theme and format headers; if an example here differs, the headers win. The checks name the values (for example `format.loudness.pass_lufs`).
>
> **How to start a render:** always `python3 src/prod/render.py <flags>`, from the project folder. It finds the season's engine and the machine by itself. Never call `node` by hand. **The flags,** the sound, the finish and the limits of the machine: `runbook.md`; it wins if a command here differs.
>
> *(An order or a brief that names §3b means §3 here; one that names §10b means §8.)*

## 1. What to read
1. `piece.md` in the piece folder: the IDs, `render`, `settings`, `uses`.
2. The storyboard it names: its read rows are the script's beats, second for second; its "Must be seen" table is what a program will check.
3. `content/<season_id>/staging.md`: what stays the same in every episode; in a long season also the episode's own page beside the storyboard, `<episode_id>-staging.md`: what changes, beat by beat.
4. The kit card (`uses.kit`; `components/kits/<kit>/kit.md`): it names the manual (every call, its options, the measured sizes, the sounds), the drawing code, the stage's helpers (`rig/kit.js`), the caption styles, the fonts, the model sheet.
5. `editing-guide.md`: acting, the camera, cutting, comedy timing, sound.

Look things up by name when you need them; nobody reads a manual from end to end (`src/anim/ANIMATION_GUIDE.md` is the engine's reference).

## 2. The folder of a video
```
<content_id>/
├── piece.md          the record; only programs write it
├── scene.js          the picture (made in segments: it only loads the parts, seg-<n>.js); a photo: still.js
├── sound.py          the soundtrack
├── captions.ass      on-screen text, only when the storyboard has text rows (a photo: captions-p01.ass, one per panel)
├── report.md         the film maker's report
├── review.md         the film review
├── checks/           sheets, strips, and the programs' reports (not in git)
└── renders/          frames/, sound.wav, master.mp4, <content_id>.mp4; a photo: p01.png, p01.jpg … (not in git)
```
Write only inside this folder. **No shared file is edited while a video is made:** a helper that is missing or wrong is a request in your report, and the drawer whose it is mends it.

## 3. A video

### 3.1 What holds for every beat
- **Every beat starts on its storyboard time.** The action lands in the beat's first frames and the pose holds; an anticipation is three or four frames, not a pause. Nothing waits for a beat to end.
- **The story must read from the pictures.** At the size of a phone each beat is clear as a still: who, what, and where to look; no two neighbouring beats look alike. Would someone who never read the storyboard get the story from these frames? The thing the story is about (what moves, what is swapped, what is missing) is seen doing it, big enough to follow. If not, restage.
- **What changes, changes in a picture, never at a cut.** What he wears, a mark on him, a shadow over him, what he holds, what lies beside him: the same on both sides, or the viewer sees it happen (a wipe says that time has passed). **What goes from one hand to another has a moment in which both have it.** What has come to rest stays until somebody takes it or the cut takes it out of sight.
- **Where he looks is seen in his pupils.** A look up, down or aside needs the word of the kit that gives them room (the handles page has it), not only the direction. Look at it large: could a stranger say what he looks at?
- **Tag what the storyboard claims:** the kit's functions are tagged already (`BRAND.actors`); wrap each other name of the storyboard's `scene_actors` in `actor('<name>', () => { … })`.
- **A claim measures the real picture.** A failed claim is a staging or a camera fix. Never take something off a machine, shrink the action or move a thing only to pass a number, and don't stop at the number when the picture needs more. If two claims can't both hold, or a claim is wrong, report it: don't edit the storyboard.
- **At most 3 fix loops per problem;** then stop and report, with the evidence.

### 3.2 The rough film (VP14, VP15), then stop
*A staging fault found here costs a sheet; found in a finished video it costs the video.*
1. **`scene.js`, blocked:** start from the season's home layout. Put every thing in its place and pose at every beat. No in-betweens to polish, no sound, no captions yet. (A film with a layout: its shots are written there, `storyboard-long.md` §7, and a program puts them into the piece.)
2. **`python3 src/prod/blocking.py <content_id>`** renders one frame per beat (`checks/blocking.jpg`; a shot in which no beat's middle falls stands on `checks/blocking-shots.jpg`) and measures every claim (`checks/probe.json`). Look at the sheets at their size. Fix and run it again until the story reads and every claim holds. A claim that still fails when the picture is right (its number on paper was a guess, made before anything was drawn): keep the picture, and name the claim and what it measured in your report. The director accepts it at the pass, and the pass sets its number.
3. **Stop and report:** the sheet's path, the program's last line, and what you could not stage as the storyboard says. Don't animate yet.

### 3.3 The finished film (VP17 to VP23)
4. **The director's notes** first: mend the blocking and run `blocking.py` again. The producer looks at the mended beats, with a program's list of what changed.
5. **Animate (VP17),** by the director's motion points. Strips of the key motions (the turn of the story, the signatures, the loop's seam). **His legs:** a stride has at least the pictures its way asks for (`editing-guide.md` §2a). **What touches what:** when the sound rows name an event, or he walks, the scene hands its contacts over (`EVENTS`: `storyboard-long.md` §7c); `python3 src/prod/events.py <content_id>` reads them and counts his strides: 0 errors, and a strip of each walk it names.
6. **`python3 src/prod/blocking.py <content_id> --final`:** the same frames from the finished scene (`checks/final.jpg`), and the claims measured again: every claim still holds. (With `--final` from now on: a passed blocking is never written over. The claims are judged on the numbers the pass set: one the director accepted is held to what it measured on the passed frame, less a small margin.) **Run it again after your last change to the scene:** the claims report names the scene it measured, and the acceptance refuses a report of an older one.
   - **Then the words, still before the pictures:** `python3 src/prod/wordcheck.py <content_id>` names every word of your calls that changes nothing in any picture: spelled as this view does not know it, a bracket too far out, two words that do not go together, a place that was spread into the words. 0 errors; and of each NOTHING, look at its picture: what you asked for is there without it (take the word out), or it is missing (say it as this view has it: the handles page). A film of four minutes takes about five.
   - **The order costs or saves the most here: the moments (`events.py`), the claims (`--final`), the words, and only then the pictures.** Each of the first three takes minutes and can send you back to the scene; the pictures take the longest and are searched by eye.
7. **Render the frames** on the GPU: `python3 src/prod/render.py --piece=<content_id> --frames --workers=4`. **Then a program looks at every one of them, before the sound and the finish:** `python3 src/prod/filmcheck.py <content_id> --frames <piece>/renders/frames`. Open every sheet it writes, in this order: `checks/filmcheck/first-<n>.jpg` (the few things the scene itself finds odd: one that lay there and is gone, one that is in another hand and elsewhere, a strip of somebody who stands at the side, a blow of which no picture shows the touch), `cuts-<n>.jpg` (the two sides of every cut: the same look, light and things on him, in his hands and beside him), `rows-<n>.jpg` (what is there, or gone, from one picture to the next), `moves-<n>.jpg` (every fast move, picture by picture). A row that is no action of the script is a fault: mend it now and give the render command again (it draws only the pictures that the mend changes); later it costs the whole finish. In your report: how many rows, and what you mended. **When the pictures stand, `blocking.py <content_id> --final` once more:** it draws nothing again, it compares the film's own pictures with the scene (a few seconds a beat; `KEPT` in its first line).
   - **A scene that is mended after its film was rendered is rendered again,** also when no beat's picture shows the mend: it lies between two of them, and the film does not have it. Only when no viewer can see the change: `python3 src/prod/blocking.py <content_id> --same "<what was changed, and where you looked>"`.
   - The frames of the finished video are one render of its whole length: after any change of the scene or the kit the engine takes the older frames away, so a part rendered alone leaves holes, and `accept.py piece` refuses it.
   - No GPU? The software fallback (`--soft-gl`) is for flat scenes of a short only, never with watercolour fills. Say so in the report.
8. **Sound (VP19):** `sound.py`, from the brand's palette at the palette's levels.
   - **One cue per sound row of the storyboard,** at its side, on the contact the row names, else on its start. (A sound that touches later than it starts stands in the palette's `CONTACT` table.) The bed's cue at 0.00 does not stand for another sound that starts there.
   - **A contact comes from the picture, never from your eye:** `E = piece_events(__file__)`, then `E.one("oar.dip")`, `E.all("step", shot="F")` (its second, its ground, its place on the screen: `storyboard-long.md` §7c; run `events.py` first, and again when the picture moved). Another value that the kit knows is asked, never copied: `renderlib.value("--piece=<content_id>", "<helper>()")`.
   - **Behind each sound stands its row, `# S12`** (behind the first line of a loop, for all of it): the checks and the review measure a row on the sound that is its own; without the note they take the nearest one, which may be another. End the script with `s.save_cues(__file__)`.
   - `python3 src/prod/cuecheck.py <content_id>`: every sound row has its cue (a row that names an event: at the second the picture gives), and the soundtrack is of the script, the moments, the events and the palette as they are now. After a change of any of them run `sound.py` again, then this check. It also names the storyboard's loudest moment and every trim. Make the waveform and the spectrogram image:
     ```bash
     ffmpeg -v error -i <piece>/renders/sound.wav -filter_complex "showwavespic=s=1800x220:split_channels=1" -frames:v 1 <piece>/checks/wave.png
     ffmpeg -v error -i <piece>/renders/sound.wav -lavfi "showspectrumpic=s=1800x400" <piece>/checks/spectrum.png
     ```
   - **The mix of one video may turn a hit down, never up:** `s.trim("<sound>", -3.0)` before the first cue (0 to −6 dB; never a bed; the palette's levels stay as they are for the season). It is for the loudness order: the storyboard's loudest moment stays the loudest in the finished file, so turn the sound that competes with it down. Name each trim in the listening notes.
   - **A sound the palette lacks** should not happen: the breakdown lists the season's sounds and a lot makes them. If one is still missing, make it in your `sound.py` at the palette's levels, name it in the cue list (`s.save_cues(__file__, extra=[("<name>", <seconds>)])`), and list it under "Requests": so the sound is in the palette before another video needs it.
   - **Last, hear of it before there is a film: one command for one round,** `python3 src/prod/finish.py <content_id> --sound-round`, in the background while the pictures are drawn (two to three minutes for a film of four). It runs your `sound.py`, finishes the soundtrack alone (`--sound-only`), and asks both checks of it: `vcheck.py` (the level, the background, the loudest moment) and `hitcheck.py` (each sound row by itself against everything else at its moment, as a phone plays the two: a "lost" or "faint" one is drowned, and its line says by what; a row that is a change inside a longer sound, the accordion that comes nearer, by how far that sound changes there). The numbers are the finished film's. What drowns: turn down what covers it, or name it in the listening notes with its number; making it louder is a request to the palette.
   - **It also names the hits that the finish pulls down.** The finish lifts the whole film to its loudness, and its limiter lowers a short blow as a whole, by 3 dB and more, for the sake of a few high points. Such a blow is laid through the sound library's `m.rounded(lambda: s.<sound>(…))`: its points are rounded off, its body stays (nothing is turned up). When it names many hits and none of them stands out alone, the beds are quiet: `m.points()`, once, before `m.write(…)`, does the same for the whole mix. `m.over_by(<from>, <to>, lambda: s.<sound>(…))` lets a long sound die away before the moment it would cover.
9. **Captions (VP20),** only when the storyboard has text rows: `python3 src/prod/sb2ass.py <the storyboard's file> <piece>/captions.ass`, then the checks M5 and M6 (§5).
10. **Finish (VP21):** `python3 src/prod/finish.py <content_id>`. It runs `src/video/finish.sh`, and writes the final video, the textless master, and `checks/finish.json` with the measured numbers and the final file's hash. Don't run `finish.sh` by hand for such a piece, and never type the numbers. (`dips` in it: places of some hundredths of a second that it turned down for the encoder's sake. Nothing is to be done about them.) **If it warns that the limiter cuts the loudest peak by more than 6 dB:** in a quiet, sparse piece that is the piece's nature. A trim helps only a little; turning every sound down would be the bed made louder, and the bed's level is the season's. Do not raise the bed and do not add sounds. Check that the loudest moment is still the loudest (step 11), and name the warning in the listening notes: the owner's ear decides.
11. **Check the file (VP22):** `python3 src/prod/vcheck.py <content_id>`: 0 errors (it writes `checks/vcheck.json`, which names the file it measured). Read its warnings. If you finish again, check again. **Its check `order`** holds the finished file to the storyboard's loudest moment: an ERROR means another sound came out louder after the limiter (trim that other sound, then the sound, the finish and this check again); a WARN means the lead is under 3 dB (trim the other sound, or name it in the listening notes). Never raise a sound to win the order.
12. **Report (VP23):** `report.md`, from `piece-report-template.md`. A program fills `piece.md` from the finish report, from git and from your report's header. Then tell the producer, in a few lines: the path of the final file as the owner opens it (`python3 src/prod/render.py --path=<the file>`), the length, the programs' last lines, GPU or software render, and your requests. Never say you heard the audio or watched the video in motion.

### 3.4 A video made in segments (a long one; `storyboard-long.md` §5 and §7, `video-production.md` §5b-1)
The piece folder has `scene.js`, which only loads the part files and which nobody edits, and one part file per segment, `seg-<n>.js`. The film maker makes all of them, one after the other.
- **The part file.** Everything stays inside the one function the empty start has, `(() => { … })();`: every part is loaded into one page, and a name declared at the top level of one part would replace the same name of another. The shots stand at the storyboard's own times (the seconds of the whole video), the first one on the segment's first frame, none outside the segment. A program reads every part before each sheet (`src/prod/partcheck.js`) and stops on a part that breaks this.
- **The joins.** The first frame of a segment is what the hand-over line before it says; its last frame is what its own hand-over line says. Every place, thing and look comes from the kit and the staging pages.
- **The sheet of one segment** is `python3 src/prod/blocking.py <content_id> --segment <n>`: `checks/work-seg<n>.jpg` (its first frame, one frame per beat and of each shot that has none, its last frame) and the claims inside it (`checks/probe-seg<n>.json`). Run it after each segment is animated.
- **Then the whole length,** steps 6 to 12: `blocking.py --final` also makes the joins sheet, `checks/final-joins.jpg` (look at every join and at the end screen); one `sound.py` for the whole length (the ambience runs under every cut and changes only when the place changes; listening notes per segment, the loudest moments only); and the thumbnail, no words on it:
  ```bash
  ffmpeg -v error -ss <the storyboard's thumbnail time> -i <piece>/renders/master.mp4 -frames:v 1 -vf scale=1280:720:flags=lanczos,format=rgb24 -pix_fmt yuvj420p -q:v 2 <piece>/renders/thumbnail.jpg
  ```
  (`format=rgb24` stands there for a reason: without it a red comes out darker than it was drawn. A thumbnail with words: the same picture through one ASS line in the hook style, `-vf "ass=<piece>/thumbnail.ass:fontsdir=components/brands/<brand_id>/fonts,scale=1280:720:flags=lanczos,format=rgb24"`; then the check M16.)

### 3.5 When a tool limits the work (`video-production.md`, rule 7)
A program, the engine, a template or a rule that cannot do something, cannot measure it, or refuses something that is right does not stop the video and does not bend it. Do the step the craft way, look at the real frames, and write the limit in the report's "Tool limits" table (which program or rule, what it could not do, what you did instead, where to look). The producer logs it (`toollimit.py`) and signs a failing check off after its own look (`waive.py`). Not covered: a claim that truly fails, the story, the licences, the loudness.

## 4. A photo
1. **Panels made for the photo** (`still`): write `still.js`, where panel k is drawn at t = k s (k = 1, 2, …), on the render canvas in `render` (9:16). Render: `python3 src/prod/render.py --piece=<content_id> --stills` (no times: every panel, into `renders/stills/p01.png`, `p02.png`, …; the number of panels is `render.duration_s`).
2. **Grabbed panels** (`grab:<storyboard_id>@<seconds>`): take the frame from the **textless master** of the parent piece (the finished piece made from that storyboard):
   ```bash
   ffmpeg -v error -ss <seconds> -i <parent piece>/renders/master.mp4 -frames:v 1 <piece>/renders/stills/p02.png
   ```
3. **Text:** one ASS file per panel (`captions-p01.ass`, …), from the brand's `captions-photo.ass` (1080×1350). Every event starts at `0:00:00.00`.
4. **Crop, burn and export:** `src/video/still.sh`, one command per panel. Its 4th argument crops the 9:16 picture to 4:5 **before** the text goes on:
   ```bash
   src/video/still.sh <piece>/renders/stills/p01.png <piece>/captions-p01.ass <piece>/renders/p01 1080:1350:0:<y>
   ```
   - It writes `renders/p01.png` (the master) and `renders/p01.jpg` (the upload copy), and prints one JSON line.
   - Pick `y` so the text zone stays clear of the face band and the whole main character fits (photo format §1): `python3 src/prod/sbcheck.py <photo storyboard file>` prints the allowed range per panel (`INFO C5 P<n> crop offset y <a>-<b>`, or `crop_y` in its JSON line).
5. **Checks** (§5): M1, M3, M5, M6, M11, M12 and M14, plus:
   - a 360-px-wide copy (`ffmpeg -i <piece>/renders/p01.png -vf scale=360:-1 <piece>/checks/p01_360.png`): the text must still be readable;
   - the centre 3:4 crop (`grid_safe_x`): the main character and the text stay inside it.
6. **No program fills a photo's `piece.md` yet.** Fill in the header: `engine` (`core` = the core's version, the first line of `python3 src/house.py list`; `commit` = `git rev-parse --short HEAD`; `dirty` = whether `git status --porcelain -- src components` prints anything), `measured.size`, `panels`, `effort`, `made`, `made_by`; and the sections of its body: the build notes, the self-check, the licences. The status stays: the acceptance writes it.
7. **The producer finishes it:** no program measures a photo, so they open every panel, and its copy of 360 px, and accept it with what they saw: `python3 src/prod/accept.py piece <content_id> --by producer --looked "P1: <what is seen, and that its text can be read>; P2: …"`. It is in the output then, one file for each panel, and none of them is changed any more: a mend is the photo's next version, which begins with this one's `still.js`, texts and drawn panels (`newpiece.py`), and says what became of the words it answers (`--mended`).

## 5. The checks
**In a video made from a movie script the programs and the director answer most of them:** M1, M3, M13 and M15 with the sheet of one frame per beat; M2 with the strips and `filmcheck.py`; M4 and M5 with `probe.py` (every claim OK) and `cuecheck.py`; M7 with `cuecheck.py` and the two images of the sound; M8, M9, M10 with `vcheck.py`. M6 only when there are text rows. By hand they are made for a photo (§4), and wherever a program cannot look.

| # | Check | How | Pass when |
|---|---|---|---|
| M1 | Key poses | a contact sheet at every read's key time | each read is clear as a still; the main character is big enough and stands out from the background; on model (brand Review rule R1) |
| M2 | Motion | a strip of each key motion and transition | anticipation and follow-through; no pops; still things don't jitter |
| M3 | Faces | crops of the faces that carry the story | the expressions read |
| M4 | Timing | a sheet at a fixed 0.125 s step, read in order like a viewer; count the frames per read (`render.fps` frames = 1 s) | every read gets its time; nothing overlaps |
| M5 | Zones and safe box | frames from the **final** file at each text event, **and at each key action** (the hook's action, the payoff and any emote on a prop or another character, even with no text on screen), with the safe box and the zones drawn (command below) | each text inside its zone band; not on the face or the key action; the key action inside the safe box |
| M6 | Captions | a full-resolution crop of every caption, plus the cap height of every style used (command below) | right words and spelling; nothing clipped; every letter whole; hook style ≥ `format.text_min_cap_px.hook`, others ≥ `.other` |
| M7 | Sound timing | the waveform and the spectrogram | each cue at its planned time and side; no clipping |
| M8 | Loudness | `finish.sh`'s JSON line, or `ffmpeg -i <final> -af ebur128=peak=true -f null -` | integrated loudness inside `format.loudness.pass_lufs`; true peak ≤ `format.loudness.max_tp_db`. (`finish.sh` aims at −14 LUFS / −2 dBTP. Pass: −15 to −13 LUFS, true peak ≤ −1 dBTP.) |
| M9 | File | `ffprobe` (command below) | `canvas`, `fps`, h264 + aac; the duration within `format.file.duration_tol_frames` frame(s) of the storyboard's `duration_s` |
| M10 | First frame | the format's frame-0 command (or `finish.sh`'s JSON line); then look at frame 0 (`python3 src/prod/render.py --piece=<content_id> --stills=0`) | frame 0's mean brightness ≥ `format.first_frame.min_ratio` × the median frame's, **and** the frame-0 still shows the main character's whole head and body (an iris: centred on its middle, at least the radius the format and the framing's `frame0_iris` give) |
| M11 | Forbidden things | look at all the sheets | no mascot or character of somebody else, no painted text, no links, prices, brands or logos |
| M12 | Licences | list every non-code asset (sound file, font, image) with its source and licence in the report | all commercially safe: nothing from a folder whose name says NONCOMMERCIAL, no AudioLDM2 or MusicGen output, no ElevenLabs free tier, no CC-BY-NC, no unknown source. (`finish.sh` refuses sound from such a folder or an exact copy of it, and a piece whose `.py` files name it, AudioLDM or MusicGen: `runbook.md` §4. A re-encoded copy can pass the tool, so this check still applies.) |
| M13 | Matches the storyboard | compare with the timing sheet | every shot, read, text and cue is there; any shift ≤ `format.timing.maker_shift_max_s` |
| M14 | Report | the report (a photo: `piece.md`) | everything the template asks for is filled in |
| M15 | No dead spots (editing guide §9) | a contact sheet of the final file at a fixed step (every 1 s for a short, every 5 s for a long video), read with `checks/wave.png` | no 3 neighbouring frames with the same framing and pose and nothing new; no stretch over 2 s (short) or 5 s (long) without a sound cue besides the bed. A read planned as a hold or a slow burn, and the end screen, are not dead spots. Fix dead spots with craft (acting, camera, sound); report one that needs a story change |
| M16 | Thumbnail (long) | `renders/thumbnail.jpg`, and a 320-px-wide copy (`ffmpeg -i <piece>/renders/thumbnail.jpg -vf scale=320:-1 <piece>/checks/thumb_320.png`) | 1280×720, under 2 MB `[⚠ re-check YouTube's limits]`; words, if any, are the storyboard's, readable at 320 px; the main character's face is big and clear, not under the text |

**M5: zones and safe box on a frame from the final file:** `python3 src/prod/safebox.py <piece>/renders/<content_id>.mp4 <format_id> <t1,t2,…> <piece>/checks` (a photo panel: `python3 src/prod/safebox.py <piece>/renders/p01.png photo - <piece>/checks`). It takes the numbers from the format header. By hand, for the short format, it is this line:
```bash
ffmpeg -v error -ss <t> -i <piece>/renders/<content_id>.mp4 -frames:v 1 -vf "drawbox=x=130:y=270:w=810:h=1170:color=red@0.9:t=4,drawbox=x=130:y=270:w=810:h=290:color=yellow@0.6:t=3,drawbox=x=130:y=1150:w=810:h=290:color=yellow@0.6:t=3" <piece>/checks/zones_<t>.png
```
The safe box is x = `safe.left`, y = `safe.top`, w = width − left − right, h = height − top − bottom. Each zone box spans that width, over the zone's y-range.

**M6: the cap height of every style used:** `python3 src/prod/capcheck.py <piece>/captions.ass <format_id>` (a photo: each `captions-pNN.ass` with `photo`). By hand, for one style (`S` = the style name; the canvas from the format), it renders "HHHH" with no outline on black and counts the rows:
```bash
S=Hook; { sed '/^\[Events\]/q' <piece>/captions.ass; echo "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"; echo "Dialogue: 0,0:00:00.00,0:00:01.00,$S,,0,0,0,,{\\bord0\\shad0\\1c&HFFFFFF&}HHHH"; } > <piece>/checks/cap_$S.ass
ffmpeg -v error -f lavfi -i color=black:s=1080x1920:d=1 -vf "ass=<piece>/checks/cap_$S.ass:fontsdir=components/brands/<brand_id>/fonts" -frames:v 1 -f rawvideo -pix_fmt gray - \
| python3 -c "import sys;b=sys.stdin.buffer.read();W=1080;r=[y for y in range(len(b)//W) if max(b[y*W:(y+1)*W])>128];print('cap_px',r[-1]-r[0]+1 if r else 0)"
```
(Lilita One at size 68 gives `cap_px 42`. Change `W` and the size for other canvases. The style of a second language may have no such capitals: look at it on the full-resolution crop.)

**M9: the file:**
```bash
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames:format=duration -of json <piece>/renders/<content_id>.mp4
```

## 6. Allowed changes
- **Craft only:** poses, acting, camera, and timing shifts of up to `format.timing.maker_shift_max_s` per read that keep the reads.
- **Anything bigger** is a storyboard problem: stop and send it to the producer. That includes the story, the text, the order, the length, or a missing ability.
- **No asset is added while a video is made:** the season's things come from its build (§8). A missing one is a request.
- **Never change** the main character's look or an existing thing.

## 7. Never
- post, upload or schedule anything;
- add links, "link in bio", shops, prices, products, discounts, QR codes, "buy", or #ad;
- use a mascot, a tool's demo character, or anything drawn after one;
- use non-commercial or unlicensed sound, music, fonts or images;
- paint text into the scene, or use ffmpeg `drawtext`;
- edit the storyboard, other pieces, or components;
- say you heard the audio or watched the video.

## 8. A build lot
*For a build ordered by a build order (`content/<season_id>/build/order-<lot>.md`). **A new view of the hero or of another character that acts** (the order's `views`) is drawn by `hero-drawing.md` before anything else: steps 1, 2 and 5 below do not hold for it. A character is never built as a thing.*

1. **Your order is all you build:** its things, with the names it fixes, in the files it names. What each thing must do on screen is in the order's "It must show" and in the movie script the order names (read the episodes listed beside each thing).
   - In the look of the style sheet and the brand's colours (brand Review rule R1).
   - Each thing is a pure function of its arguments: the same call draws the same picture, whatever was drawn before it. **A store in the kit** (an outline that is kept, so that it is not traced again) **is made from the very values it is asked by:** who rounds the key rounds the values first and draws from them. Else the one who asks first decides how all that come near it look, and a film's pictures get two numbers. To see it: `python3 src/prod/render.py --brand=<brand_id> --loop=<your loop> --prints=<times close together> --twice` names every picture that has another number in the other order.
2. **The main character may gain controls and poses** when the order asks. His look never changes: the same shapes, colours and proportions. **Every new control does nothing at its default.**
3. **Parts with handles, not set pieces** (`video-production.md`, rule 8). The film maker stages your thing in every shot. Every drawn thing takes its place and its size as options of its call, and what the order's "Handles" column names. Each part that moves on its own or that a beat names has its own probe name, **and the name says what the part holds** (a part named for a hand is the hand alone; with the arm it is named for the arm): the director writes the claims from the names. A thing of several drawings gives them as separate calls or layers.
   - **A move of a character has three handles of its own, whatever the move is:** his weight while the feet that carry him stay, what trails him (hair, a scarf, whatever hangs from him) in its own time, his eyes in their own time. One row per move in the handles page's table "Moves" (the form is in `build-report-template.md`): the option that does each, or why this move cannot have it; and two seconds of your loop that show his weight up and down while the feet stay, which the program measures.
   - **What a film trips over when it plays your thing in time.** Look for each of these in your loop, five pictures in a row:
     - **a word is never taken in silence:** a word that a view or a state cannot draw is said in its row of the handles page; two words that turn or move the same part are tried together, and a pair that breaks it is refused with a message, or stands there as "not with …";
     - **no word moves another part by itself** (the rucksack comes off, and a foot turns): when it must, the way over takes some pictures, or an option says where the part stays;
     - **a default is the plain thing:** nothing drips, glows, bends or hangs in the air unless the call asks for it;
     - **what is at rest stays as it is:** an edge of light, a fold, a mark comes from the pose, never from the line's wobble;
     - **what a call leaves behind in the world, it draws itself from then on.** When only the scene can draw it, the first line of its row says so;
     - **a plate of pancakes gets emptier only when somebody takes one,** at the second it is taken: a helper with many like pieces counts what was taken, and never runs by the clock;
     - **what changes one way never turns back on the way:** a snowman that melts gets no higher and no rounder in any picture;
     - **a thing that somebody gets into is drawn in two layers** (the far and the near side of a canoe), so that he sits between them; a thing made of parts names the part in the call;
     - **what falls, and what throws a shade, know who stands where:** confetti settles only on what is in front, and the shade under a figure lies where it stands, not under the end of the accordion it carries.
   - Write `content/<season_id>/build/<lot>/handles.md`, show each part at rest, moved and scaled in your model loop, and run `python3 src/prod/kitcheck.py <season_id> <lot>` until it prints 0 errors. A lot with named cameras lists them there too (the table "Cameras").
4. **Make each thing measurable:** add its function to `BRAND.actors` under its element ID. `python3 src/prod/render.py --brand=<brand_id> --loop=<your loop> --probe=<t> --actors=<ids>` prints an `area` above 0 for each.
   - **Light is not measured by the probe** (glows, multiplies and beams are left out on purpose). When a claim needs a lit zone ("the wheelbarrow outside the glow of the campfire"), build the zone as a flat part with its own name, painted only when that part is probed. **To see whether a light reads, measure it:** `python3 src/prod/probe.py <content_id> --light <place> --at <a dark moment>,<the light>` (on a model loop: `probe.py <brand> --loop <loop> …`), both in one camera: at a light the bright part grows. A see-through part that must be measured says `body: true` in its own paint call.
5. **Prove each thing on a model loop** (your lot's own loop file): every state the script uses, at the size it has in a scene (the staging sheet, §3), with the format's safe box drawn, beside the hero where the story puts it there. **The sheet of a character's moves stands on a ground of the season, in its light, with one of the others beside him:** it then shows how he moves and how he fits, in one picture. Render the sheets into your lot's `checks/` folder and look at them: on model, clear at phone size (a 270-px-wide copy), each state different at a glance. **Search your loop picture by picture** for what is switched on or off in one of them: `python3 src/prod/filmcheck.py --brand <brand> --loop <your loop> --out <a folder of yours>` (before the hand-in with `--desk <season>/<lot>`).
6. **Old frames must not change:** a plain `python3 src/prod/rigcheck.py <kit_id>`: 0 errors. A changed frame means an old scene draws differently: fix it. Never `--update`, `--keep` or `--renew`: they would hide the change. (A redraw the owner asked for changes old frames on purpose: `video-production.md` §5d.)
   - **A second round of your lot is held to the first.** The pictures that passed are kept, and `python3 src/prod/rigcheck.py <kit_id> --report content/<season_id>/build/check-<lot>.json` compares them with what your loops draw now: one that looks otherwise is an error, laid old beside new on `build/<lot>/checks/changed/<n>.jpg`. One you were ordered to change: name it in your report (its loop and its second, what changed, which note asked for it), and the producer renews it. One you were not: mend it.
   - **The same check looks at the lots that passed before yours,** when you draw in their files: a WARN names each of their pictures that looks otherwise with your files, old beside new on `build/<lot>/checks/others/<n>.jpg`. What your order asks for: say in your report which of them change, and why. What it does not ask for: mend it.
7. **You work at your lot's desk,** not in the kit's folder (`python3 src/prod/desk.py`; the steps are in your order, "Rules"). The kit gets your files in one step, `--hand-in`: the first time as soon as what you built draws whole, in its place and its size (a new view: when its still has the film reviewer's pass), for the film shows what lies in the kit; and again after every round, your checks then at 0 errors. A lot whose desk still holds files does not pass.
8. **The stage** (the lot `kit`, VP6): from the staging sheet's "For the scene kit", and only what every episode shares: the home layout (the places, as data a scene may change; frame 0 of every episode), the cameras, each signature as a helper, the loop's camera, in `rig/kit.js`. No helper that draws one episode's own big thing in a fixed place. Prove it with a sheet of frame 0 and a strip of each signature: every film starts from it, so it must be right once. **Lots that no film's layout shows** meet on one sheet of the stage first: every new thing and every new view together on the real places, in the season's framings and weather.
9. **Sounds:** synthesized with numpy and `src/anim/audio/sfxlib.py` only; one function per sound, at a fixed level, in the brand's sound palette; a line of plain words per sound (what a listener hears). No samples, and no voice unless the season's `voice_mode` asks for one. **Each hit is proved over the bed it will play on:** write the lot's list `content/<season_id>/build/<lot>/hits.py` from the order's "Sounds" table (each hit with its row number, its beats, its bed; a row that is no hit is named in `NOT_HITS` with why, in three words or more), and run `python3 src/prod/hitcheck.py <season_id> <lot>` until it prints 0 errors. A hit that is too quiet over its bed is made louder in the palette now (the program says by how much): a video may only turn a sound down. A hit that is meant to be quiet says why in its row. **A sound that plays several times in a row is proved in its row:** lay the whole run as the film will play it and look at it as one picture (a spectrogram): each of them must still stand by itself. The program tries each hit alone and cannot hear them melt into one long sound. A lot of sounds alone needs no handles file, no `kitcheck.py` and no `rigcheck.py`: what the film maker can set of each sound stands in its report, "For the manual".
10. **The report** has the form of `build-report-template.md`, gives every number the order asks for, and is your last message; the producer files it as `content/<season_id>/build/report-<lot>.md`. Its "Built" table, its "For the manual" text and the "Loop" and "Time" of its sheet table are read by a program, word for word: write the manual text as it should stand in the kit's manual. In "Built", a row whose ID is an element of the script enters the asset register; a row for a scene helper, a signature or a move stays in the manual only. **You don't edit the manual, `brand.md`, the asset register or the story canon.**
11. **Before the report, in a few lines:** what is built, the `kitcheck` line, the `rigcheck` line, the probe line of each new thing, the sheet paths, and what is not built. Notes come back to you numbered.
