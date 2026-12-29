<!-- Production rule: the storyboard of a long episode (functions VP3 stage_season and VP10 storyboard of plan/production/video-production.md). For a season made from a movie script. The file format is the one of storyboard-template.md and storyboard-short.md; this page says what a long episode adds and what is different. A format has a page like this one, or Video production opens no season for it. -->

# The storyboard of a long episode

```json
{
  "type": "storyboard_rules",
  "format": "long",
  "version": "1.4",
  "draft": {
    "script_notes": [["The want", "Want"], ["The question", "Question"], ["The end hook", "End hook"], ["The thumbnail", "Thumbnail"]],
    "opening": "the opening: frame 0 already shows the place and all of him",
    "closing": "the end of the end screen: a hold on the last picture",
    "shots_out": "the end of the end screen"
  },
  "episode": {"punchline": "End hook"},
  "claims": {"kinds": ["turn", "climax", "end"], "min": 20, "say": "say what a viewer must see at the hook, at each turn, at the climax, at the end, and on the first frame of each segment"},
  "segments": true,
  "needs_list": true,
  "fresh_review": true,
  "episode_staging": true
}
```

> **The header is what the programs read of this page** (`prodlib.rules_of`): what a drafted storyboard shows of the script, which field of the script is an episode's punchline, which kinds of beat must carry a claim, that a long video is made in segments, that its storyboard is approved only with its needs list (§7b), that a fresh eye reviews the finished video before the producer does (`review-recipe.md` §3), and that each episode has a staging page of its own (§3). Everything else on this page is for the director, the film maker and the producer. **The header is checked whole** when a program reads it (`prodlib.rules_problems`): a key that is missing, typed wrong or of the wrong kind stops the program, and the format counts as not built until the page is mended.
>
> **Read `storyboard-short.md` first.** Its §1 (what a storyboard is), §4 (the header), §6 (the timing sheet), §7 (the claims) and §8 (the check and the approval) hold for a long episode word for word, except where this page says otherwise. The numbers below are starting numbers.
>
> **Where this page and `storyboard-template.md` differ, this page holds:** the segments are numbered from 1, the last one holds the end screen, every segment begins on a cut, and the thumbnail is one line under "World and look notes" (§7).

## 1. What is different in a long episode
| | A short episode | A long episode |
|---|---|---|
| The length | 10 to 45 seconds, 12 to 20 beats | 3 to 10 minutes, at least 15 beats a minute (none is longer than 4 s) |
| The place | one place, the whole season | several places, one after the other; an episode may bring a new one |
| The end | a loop: the last frame matches frame 0 | **an end screen**: the story ends, then a calm closing shot (§4) |
| How the video is made | in one scene | **in segments,** one part file each, one after the other by the same film maker, and one run that puts the whole video together (§5, §7) |
| When the storyboards are written | one director run for the season | **one episode at a time**; the first is the pilot, and the others wait for the owner's review of it (§8) |
| The build | once for the season | **per episode**: the breakdown covers the episodes that are being made (`breakdown.py --episodes`), and an order names the episodes whose storyboards wait for its lot (§8) |

The story is still the movie script's, beat for beat and second for second. A beat that cannot be staged goes back as a script revision request.

## 2. The files
| File | Who starts it | What the director does |
|---|---|---|
| `content/<season_id>/staging.md` | the director, from `staging-template.md` | writes it (§3) |
| `content/<season_id>/<episode_id>/<episode_id>-staging.md` | the director, from `staging-episode-template.md` | writes it (§3) |
| `content/<season_id>/<episode_id>/<episode_id>-long-sb1.md` | a program (`sbdraft.py <season> --episodes <n>`): the header, the sections, one read row per beat, the end screen's rows, the first segment line | fills every `<…>`, restages each read row, adds the segments, the shots, the sounds and the claims |

## 3. The season's staging sheet
The template is the same (`staging-template.md`). For a long season its sections mean:
- **1. The places:** every place the episodes that are being made go through, in the order he comes to them, each in two or three lines: what it is, what is on its left and right, where he enters and leaves, what is far behind it. One line says how the places join (which way out of the first leads into the second; where the goal lies). A viewer must always know where he is and which way is forward: **he travels one way across the screen toward the goal, and back the other way.** Say which.
- **3. "The camera":** the home framing of each place; how a new place is opened (the first shot of a place shows the whole of it, and him in it); how the end screen looks. There is no loop.
- **The season's sizes** are given for the widest and the closest framing the season uses, as in a short season. A far thing a beat depends on (a canoe on the lake, a lighthouse) has its smallest size named, so the build proves it reads.
- **6. "For the scene kit":** each place as a layout (its parts as data a scene may change), its cameras, and what comes back in every episode. A thing only one episode uses is a thing of a things lot.
- **What changes over the season is written once** (a wall that is painted bit by bit, a medal he has won): its state at the start and at the end of each episode, as one table.

**Each episode has a page of its own beside the sheet** (`staging-episode-template.md`): what changes in it, beat by beat, as one table that everybody who draws for this episode works from; its first half minute; his way; what must be understood without a word; what the build must make for it; where it divides. The sheet keeps what is true for every episode. Whoever works on an episode reads the sheet and that one page, and nothing about another film. `python3 src/prod/staging.py <season_id>` says what each page still owes (every beat of the script has its row; a row is one stretch of his way, at most a quarter of the beats, and says something; the seconds behind its beats are the script's, so a beat that a revision put in is seen, and named); `accept.py staging` records the season's sheet first, then each page; the storyboard of an episode waits for both.

## 4. The length and the end screen
- **The video is the story plus the end screen.** When the platform's fit closes on an end screen (`end_style: end_screen`, `end_screen_s`), `duration_s` is the script's last second plus that many seconds. The draft sets it; `sbcheck.py` holds it (S4).
- **The end screen is production's:** a calm closing shot of the last picture, with small life in it (a blink, a windmill that turns far off). No story read, no text, no new event: nothing happens in it that the script does not say. Its sound is the ambience only, and it fades.
- **It belongs to the last segment.** No beat lies in it, so no beat's frame shows it: **one claim (who is `whole` or `seen`) must lie inside it** (`sbcheck.py`, S8), and the pack's joins sheet shows its first frame, its middle and the video's last frame (§7).
- **The first frame:** frame 0 shows the place and all of him. The first read ends inside the platform's `hook_by_s`.

## 5. The segments
A long video is made in segments: each is one stretch of work and one part file. In the Shots section, above the shots of each segment, one line:

`**Segment <n>: <name> (<start>–<end>; payoff: <the small payoff it ends on>)**`

- **Numbered 1, 2, 3 … in order.** The first starts at 0.00; each starts where the one before ends; **the last ends at the end of the video** (it holds the end screen).
- **A segment is one place and one try:** it begins where the place or the plan changes, and it ends on its own small payoff. A beat is in one segment, and every segment holds at least one beat.
- **The shots' letters** are the short's (`storyboard-short.md` §5: no `P`, `R`, `S`, `T`, `V` or `X`; after `Z` come `AA`, `AB` …), and run on through the segments (a film of three to four minutes has 45 to 60 shots). The draft names the end screen's shot `Z`: keep it, and go from `Y` to `AA`. **Never a digit:** a shot that is cut into more pictures later takes free letters beside its own (`N`, `NB`, `NC`); no program reads `N2`.
- **What comes back gets another picture each time it comes back.** The same try in the same framing is told twice, and a viewer who knows it leaves. Take another size, another side, another part of the place, or stand where he will come by and let him come; the way he goes, the beats and the seconds stay. The very same picture once more is right only when that is the joke: nothing has changed. Read the shot lines for it from above: **no stretch of more than about ten seconds shows one place at one size.** A cut to nearly the same picture is no change. On the rough film a program counts it (`python3 src/prod/stays.py <content_id>`), and asks; the answer is another framing between the same events, or the reason why the film stays there.
- **A segment begins on a cut:** a shot starts on its first frame. Say in the first shot's line how the segment opens (a straight cut inside one moment; a wipe when time passes or the place changes).
- **At most `format.pacing.max_segment_s` seconds** (a warning: explain a longer one under "Assumptions"). **As few segments as that allows:** each border is a join that must fit. Five or six in an episode of three to four minutes.
- **What a segment hands to the next:** under the shots of every segment but the last, one line: `- hand-over: <the last frame of this segment>`. Say everything that must be true of the first frame after the cut, so that the two fit: **where he is on the screen and which way he faces, his pose, how he looks (the name of the look), the framing (wide, medium, close; what is at the edges), the weather and the light, and where every thing that goes on is.** When the border is a cut inside one moment, the two frames must match; when it is a wipe (time passes, the place changes), say what the first frame after it shows. The two sides are drawn at different times; this line keeps them together, and the pack's joins sheet shows both to the director.

`sbcheck.py` holds the lines (S8, errors that are never signed off): the numbers, no gap and no overlap, the end, a cut at each start, no beat across a border, a beat in every segment, **the hand-over line of every segment but the last, a claim on the first frame of every segment, and a claim inside the end screen.**

## 6. The claims
As in `storyboard-short.md` §7, with these differences:
- **A claim for every turn, the climax and the end** (the header's `claims.kinds`): what turns or goes wrong must be seen.
- **A claim on the first frame of every segment** (at the segment's start time, in seconds): who is `whole` or `seen`. It is the frame where two parts of the film meet. An error when it is missing.
- **A claim inside the end screen:** who is `whole` or `seen` there.
- **A far thing the story turns on has a claim with a number** (`seen 0.9` and, where it must be apart from something, `apart <px>`).
- 20 to 40 claims an episode. A claim is measured with the segment its time lies in.

## 7. How the video is made (for the film maker and the producer)
- `newpiece.py` writes the piece folder with **`scene.js`, which only loads the part files and which nobody edits**, and one part file per segment, `seg-<n>.js`.
- **The part files are written from the film's layout by a program** (below); without a layout the film maker blocks them one after the other. A part registers its shots at the storyboard's own times (the seconds of the whole video), draws nothing outside its segment, and takes every place, thing and look from the kit and the staging sheet. Its working sheet: `python3 src/prod/blocking.py <content_id> --segment <n>` (`checks/work-seg<n>.jpg`: the segment's first frame, one frame per beat, its last frame; and the claims inside it).
- **Every part is loaded into one page, so a part is held to three rules, read by a program before every sheet** (`src/prod/partcheck.js`, without the engine): it parses; **the whole part is inside one function, `(() => { … })();`, as the empty start was written** (a name declared at the top level of one part would replace the same name of another); and its shots lie inside its own segment, the first one on the segment's first frame. The folder is held too: every segment line has its part file, no other `seg-*.js` lies there, and `scene.js` is the file the program wrote.
- **The gates are the whole video's**, as for a short: one blocking pack (`blocking.py <content_id>`, when every segment is blocked), the director's one look, one final sheet, one acceptance. **The pack of a video made in segments has more sheets, all of the same scene** (the pack's JSON names them under `views`): the sheet of every beat (`blocking.jpg`: the overview, and what `blockdiff.py` compares); one larger sheet per segment (`blocking-seg<n>.jpg`: what the director judges the beats on; a shot in which no beat's middle falls stands on it with its own middle); and **the joins sheet** (`blocking-joins.jpg`): for every border the last frame before it and the first frame after it, side by side, then the end screen. After the animation the same three kinds come from `--final` (`final.jpg`, `final-seg<n>.jpg`, `final-joins.jpg`).
- **One run puts the video together** after the segments are animated: the render of the whole length, the sound of the whole length (one soundtrack: the ambience runs through every cut), the finish, the checks, the report, and the thumbnail.
- **The thumbnail** (`files.thumbnail`): one frame of the textless master at the time the storyboard names under "World and look notes" (`- **The thumbnail's time:** <seconds>`: the draft has the line when a target's cover is a thumbnail, and `sbcheck.py` holds it to a second inside the story, S7), scaled to 1280×720, with no words (the script has no texts).

### The film's layout: the rough film, made of the kit (a long video; any format may ask for it)
The best proof of a kit is the film itself: every shot, played at every second, made of the kit's own helpers and the storyboard's moments and nothing else. **It is a lot of its own for each film, the film maker's,** and draws nothing new (`build-order-template.md`, `layout`). It starts when the film's storyboard is filled, with a stand-in for each thing the drawers are still at work on (a line `// WAITS: <what, and which lot brings it>` in that shot; when the drawing has come, the call is changed to it and the line goes), and it is whole when no stand-in is left. What two or more films use is the stage's; a camera or a signature of one film alone is made by the film maker (the same page, "Who makes what"). **It is the blocking, and nobody blocks the film a second time.** **And it is the meeting of the lots:** when it is whole, every new thing has been seen beside every other one, in its own shot (`video-production.md` §5a step 5). A film without a layout is blocked as above.
- **Where:** `content/<season>/build/<lot>/layout-<storyboard_id>.js`, beside the lot's sheets. It is the film's, not the kit's: a helper the film needs twice belongs in the kit. **One layout counts:** when a lot is made again (the new order's `"replaces"`, or `assets.py retire`), the newer lot's layout is the film's, for every program. When two lots have one and nothing says which, the film's needs list does, in a line above its table: `**The layout:** <lot>`.
- **Its form,** so that a program can divide it:
  - **one function for each shot**, `(t, sec)` → the whole picture at that second of the film, with the shot's words in the comment above it (`// H 11.25–14.75 medium: <the shot's words>`);
  - **one table of the shots, in their order:** `['H', 11.25, 14.75, layH, 13]`: letter, from, to (the storyboard's), its function, the second that shows it best (for the still on the lot's sheet);
  - what several shots share is a small helper: a function or a constant with its comment. What belongs to single shots stands in a table by their letters (`{ F: …, 'C skate': … }`): each part gets its own rows. A table whose name ends in `EVENTS` says what touches what in each shot (§7c): the hero's legs are counted from it before anybody animates them;
  - nothing else at the top level: no `let`, nothing that does something when the file is loaded. The seconds come from `MOMENTS` (§7a);
  - its first comment names the loop of the kit that plays it (`// … played by LOOPS.<name>`): a second of the loop is a second of the film, its titles are the shots' letters, and `layout.py <storyboard_id> --sheets` draws the running sheets from it.
- **The film maker's check,** before the lot is handed in: `python3 src/prod/layout.py <storyboard_id>`: 0 errors. **While the film's own cameras and helpers lie on the lot's desk,** with the desk laid over the kit: `layout.py <storyboard_id> --desk=<season_id>/<lot>`, as `render.py` does. It holds the form, the letters and the seconds to the storyboard, and runs every shot at its first and last frame, its middle and its best second, without a picture or the graphics card (about half a second a shot).
- **VP14 is then a program and the pack:** `newpiece.py`, then `python3 src/prod/layout.py <content_id>`: each segment's part file gets its shots, word for word, with the helpers and the rows they use, and every shot is held to what the layout paints. Then `blocking.py <content_id>`, the director's look, and **the motion begins** (VP17). A part that was worked in is never written over. **A version that mends another one** goes on from that one's parts, which are animated: `newpiece.py` copies them, and the sound script; when the film was laid out again since, it starts from the new layout (the program says which).
- **When the layout changes after its shots were put into the parts** (a note of the director's is mended in it, a value of the needs list goes in), the parts are of the older one. `blocking.py` and the view name the shots that are otherwise now; a comment is no change. While nobody has worked in the parts, `layout.py <content_id>` writes them again, and `blocking.py` makes no pack before that. When somebody has, that work stays, in this version and in the next one: each changed shot is brought in by hand, and `layout.py <content_id> --brought A,K` says that it is.

## 7a. The moments: one clock for the picture and the sound (any format)
A second that is typed in two places goes wrong in one of them the day it moves. A studio has one exposure sheet, and the animator and the sound editor both read it. So has a long video:

- **In the storyboard, one section, "The moments"** (after the timing sheet): every second that more than one page needs, once, by name. The draft has the section, with one open row (`sbdraft.py`). The director writes it with the shots; the timing sheet and the shots use the same seconds.

  | Moment | Seconds | What happens |
  |---|---|---|
  | kettle | 2.4, 9.6 | the kettle boils (beats 1 and 4) |
  | door.shut | 141.3 | the door falls shut (beat 41) |
  | nearer | 71, 78 | the brass band comes nearer: from, to (beat 22) |

  A name is one word, or group.word. The seconds are one number, a list, or a list of lists (`60.2, 60.8; 61.5, 62`). The section's heading may carry any number (`## 4.1 The moments`, `## 4a. The moments`), but its name is these two words: a heading or a table that only looks like it is an error (`sbcheck.py`, S7; `moments.py`), and so is a call of the page that takes a moment the table does not have (`MOMENTS.drop`).
- **What belongs in it:** a moment a helper of the kit plays, a moment with a sound on it, a moment two shots share, a change of the light, the weather or his look. A step inside one shot that nobody else needs stays in the part.
- **The programs carry it:** `newpiece.py` and `blocking.py` write `moments.js` (loaded before every part: `MOMENTS.kettle[0]`, `MOMENTS.door.shut`) and `moments.json` (the sound reads it: `M = piece_moments(__file__)`, then `M["door"]["shut"]`). Nobody edits the two files.
- **A kit holds no second of an episode.** A helper that plays an episode's moments takes them as an argument, or reads `MOMENTS`; a table of an episode's seconds inside the kit is the copy that goes wrong. `MOMENTS` is always there: a film whose page has no moment has an empty table. A helper that can do without a moment plays without it; one that needs it stops, in the browser as in every check without a picture, and the check says which moment the table lacks.
- **The sound of a helper that has its own clock** (a row of skittles that goes down one after the other) is cued from times the picture says: the helper gives them out as data, and the scene hands them over as events (§7c); they are not worked out a second time. A value that is no contact is asked from the picture itself: `renderlib.value("--piece=<content_id>", "<the helper's list>")` in the sound script, or `python3 src/prod/render.py --piece=<content_id> --eval="<the helper's list>"` by hand.
- **`python3 src/prod/moments.py <content_id>`** lists the seconds of the table that a part or the sound still types by hand. The film maker reads the list before each hand-back and takes them from the table; a number that is there by chance is left.
- **To move a moment** the director changes its row (and the shot's line and the sound row that say it), and the picture and the sound follow at the next run. After the render that is a step back: the blocked pack, the render, the sound and the finish are made again (the programs refuse the old ones).

**The limit:** a shared moment that is not in the table does not follow when the table moves.

## 7b. The needs list: every shot looked at beside the storyboard's words (function VP11a; any format whose header asks for it)
A storyboard may ask for a pose, a camera or a thing the kit does not have. A studio finds that in the rough layout, before the motion begins.

**When:** as soon as the film's layout stands (`layout.py <storyboard_id>`: 0 errors), before the storyboard's approval (VP12). What the list finds goes to its drawer or into the layout in one round. **Who:** the producer, who looks through the whole film anyway.

1. **Look at every shot:** the whole layout in running sheets, a picture every half second, twenty on a sheet (`python3 src/prod/layout.py <storyboard_id> --sheets`), the storyboard's words beside it; a shot you doubt, large. (A film without a layout: one scratch scene with every shot's named calls, two or three stills each.) Reading alone misses too much: what covers his face, and what lies outside the frame, is seen only in the picture.
2. **One row for each thing the storyboard asks** (a pose, a look, a part of him, a thing and its state, the camera; how each was done is written as the call, in backticks: a function of the kit, an option with its value, or a word that a call takes; the program looks it up in the kit's code; **words the shot uses together stand together in one call and are tried together:** two that are each good in a view can break it as a pair, a raised chin and a turned head), at its second, in `<episode>-long-needs.md` beside the storyboard, under `## The needs`:

   | # | Shot | Second | What the storyboard asks | The kit | How, or what to build | Answer |
   |---|---|---|---|---|---|---|
   | N1 | H | 31.6 | he turns his head to the sound | has | `<his pose>('listen', { turn: .4 })` | - |
   | N2 | G | 26.2 | his backpack flies up behind him as he runs | near | `<his run>(sec)`: the backpack lies flat on him | build hero-2: a loose backpack as an option |
   | N3 | M | 52.5 | the goal is not yet in view | near | it is in frame at this zoom | stage: the shot's words changed |
   | N4 | Q | 77.4 | he blows the trumpet, and one sees his cheeks | unused | `<his trumpet>(sec)` takes `turn: .6` (tried); as laid out the trumpet covers his face | layout: `turn: .6`, the whole shot long |

   "The kit" is one of four words: `has` (nothing to answer), `near`, `missing`; and, for a film that is laid out, **`unused`: the kit can do what the storyboard asks, and the layout does not show it** (a part of him in the way, a thing that is missing, a light nobody sees). Its row names the call and the values that were tried, and what is seen now.

3. **A second pass over the gaps:** try each `near` and `missing` with the options the kit already has. Most gaps close this way: a kit can do more than anybody has written down. Those values go into the storyboard's shot lines, as calls (a film that is laid out: into a row `unused`).
4. **The producer answers each gap that is left:** `build <lot>: …` (it goes into that lot's order under its number with its episode, `e002 N121`, which opens the lot again: one round for the whole video, before the blocking), `stage: …` (the director asks for something the kit can draw), or `leave: …` (a viewer does not see it). **An `unused` is answered too:** ``layout: `…` `` with what goes in, in backticks (the call, or its values), or `leave: …` when the layout's own way is the better one. These rows are the film maker's list: no letter beside them. **Every episode's list begins at N1, and the orders are the season's:** wherever a need leaves its own list (an order, a letter, the storyboard of another episode), its episode stands in the same line.
5. **The check:** `python3 src/prod/needs.py <storyboard_id>` (while the lot is open, with `--desk=<season_id>/<lot>`: what lies on its desk is known too): every shot has a row, every row its second and what the storyboard asks there, every gap its answer (a `stage` and a `leave` give their reason in a sentence), what is to be built stands in its order, and what goes into the layout stands in that shot of it (a program reads the shot; when the film maker found another way, the answer names that way). `accept.py storyboard` asks for it. It warns of a shot with fewer rows than it shows beats: every beat asks for something (a good list has about three rows a beat). **The list knows the words it was made on:** the first run keeps a short hash of each shot's line in the list's header (nobody edits it). When the words of a shot change later, the check asks for its rows again, by its letter; whoever looked says so: `needs.py <storyboard_id> --looked B,AK`. A call that came in and a second that moved are no change of the words. After a revision of the script the list is of the older page: `sbdraft.py --revision` names the shots whose rows are looked at again, and the approval asks for the list again, also when a film of the older page was made already.

**What it does not do:** movement at speed, sound, and the numbers of the claims.

## 7c. The events: what touches what, said by the picture (optional; any format)
The sound needs the second of every contact, the ground under each foot and the side of the screen. The storyboard plans them; the picture has them. Read off drawn pictures and typed into the sound script, they stay where they are when the picture moves. So the picture hands them over:

- **In the scene, one entry for each shot, made of the same numbers that move the picture** (in a part file; a film's layout has them in its table `…EVENTS`, by the shots' letters: `{ F: () => …, 'C skate': () => … }`):

  ```js
  (window.EVENTS = window.EVENTS || []).push(
    { shot: 'F', of: () => way.steps().map(p => ({ name: 'step', t: p.sec, foot: p.foot, way: 'walk', on: 'gravel', at: [p.x, p.y] })) },
    { shot: 'H', of: () => [{ name: 'oar.dip', t: MOMENTS.row[2], on: 'lake', at: OAR }] });
  ```

  | Word | What it says |
  |---|---|
  | `name` | what it is: one word, or a group and a word (`step`, `oar.dip`), as a moment's |
  | `t`, `to` | the second of the film at which it touches; the second at which it ends, when it lasts (a canoe pushed over gravel) |
  | `on` | the ground or the thing it touches, one word (`gravel`, `sand`): the sound script chooses its sound by it |
  | `at`, or `x` | where, as a point of the world: the program asks the shot's own camera where that is on the screen. Or the place on the screen itself: -1 the left edge, 1 the right |
  | `foot`, `way`, `who` | for a footfall: which foot; how he goes (a way of the table in `editing-guide.md` §2a: `walk`, `run` …; none for a turn on the spot); who it is, when it is not the main character |

- **A blow is seen when a picture shows the two touching:** what is struck leaves from `shownAt(<the event's second>)` (the engine: the second of the first picture that shows it), never from the bare second, which lies between two pictures. And what strikes reaches it: in that picture the two lie at each other, before everything else that is there, not behind his head. `filmcheck.py` names a blow after which the thing is already on its way in the first picture, and one at which the two are apart in it; whether one can see them, the eye says.
- **Who writes them:** a helper of the kit that touches something gives its contacts as data (a way its `steps()`, each with its second, its foot and its place); the film maker names them shot by shot. A scene without events is made and heard as before.
- **`python3 src/prod/events.py <content_id>`** asks the scene, without drawing it (a few seconds for a whole film), and writes `events.json` beside the moments. It says which entry is wrong, leaves out what lies outside a shot's own seconds, and **counts the hero's legs**: how many pictures one stride has, against the table in `editing-guide.md` §2a. A stride under its way's number is a warning; a walk in which nobody would see a step is an error.
- **The sound script asks by name:** `E = piece_events(__file__)`, then `E.one("oar.dip")` or `E.all("step", shot="F")`; each has its `t`, its `on` and its `x`. When the picture has moved since, the script stops and says what moved: run `events.py`, then `sound.py`, and the sound has followed.
- **A sound row names the event, not a second,** when only the picture can know it: ``the oar goes in; event `oar.dip` ``, or ``each event `clap` `` when every one of them is to be heard. The row's own seconds are then the plan. `cuecheck.py` holds the cue to the second the picture gives (up to a second away from the row: the first of that name inside its span, or else the nearest; with `each`, every one inside its span, and only when none lies there every one up to a second away: the steps before it are the row before's). One row names an event or a contact, not both.

## 8. The pilot first
- **A long season is made one episode at a time.** `python3 src/prod/breakdown.py <season> --episodes 1` breaks down only the pilot; only its things are built; `sbdraft.py <season> --episodes 1` drafts only its storyboard. The view shows the other episodes as `waits`, and `accept.py` refuses their storyboards.
- **After the owner's review of the pilot** the breakdown is widened (`--episodes all --force`, or the next number: `--episodes 2 --force` adds episode 2, and the pilot stays in), and the next episodes' things are their own build lots. `sbdraft.py` without `--episodes` drafts the episodes the breakdown covers, and refuses one outside it. An opened season is never made smaller.
- **Each episode goes its own way.** A storyboard waits only for what its own episode needs: its staging page (an older storyboard may have none), the things to build or change that it shows (the breakdown's column "Episodes"), and the lots whose orders name it: `"episodes": [2, 3]` in the order's header; without that line every storyboard waits for the lot. The view gives each episode its own next step (`also: episode 3: …`). One film is made after the other (`producer.md` §1c); while one is animated, the next may be staged and built for.

## 9. Not built yet
- **A timed picture draft** (each beat's frame held for its seconds, as a film): no agent can watch time, so it would be for the owner's eyes only, and the owner reviews the finished video. Not built.
- **A pass for one segment.** The director's pass is on the whole video's pack, so a mend in one segment makes the whole pack again (the programs compare it beat by beat, and only the changed beats are looked at again). The render after a change in one segment is the whole video's too.
- **A place added to the staging sheet for a later episode** has no program that looks whether the lines the older storyboards were staged by are still the same: the producer reads the change (the sheet is approved again; the approved storyboards keep their approval; `video-production.md` §5b-1).
- **The thumbnail has no check by program** beyond its time, and no words.
- **A part rendered alone.** A segment's working sheet loads the whole scene, because the engine loads a piece's `scene.js` and has no flag for one part. A part that does not parse therefore stops the sheets of the other segments until it is mended; the part check names it.
- **The joins are shown, not measured:** a claim holds who is seen on a segment's first frame, and the joins sheet shows both sides of every border to the director. No program compares the two sides.
