<!-- Production rule: the storyboard of a short episode (functions VP3 stage_season and VP10 storyboard of plan/production/video-production.md). For a season made from a movie script. The form of the file is the one of storyboard-template.md, so sbcheck.py, sb2ass.py and newpiece.py read it; this page says what is different, and is all the director needs to read about the format. -->

# The storyboard of a short episode

```json
{
  "type": "storyboard_rules",
  "format": "short",
  "version": "1.4",
  "draft": {
    "script_notes": [["The {page}'s first frame", "First frame"], ["The twist", "Twist"], ["The topper", "Topper"], ["The loop", "Loop"]],
    "opening": "the opening: frame 0 already shows the scene and all of him; for example a camera push that is already moving",
    "closing": "the loop: the last frame matches frame 0",
    "shots_out": "the loop"
  },
  "episode": {"punchline": "Twist"},
  "claims": {"kinds": ["turn", "twist"], "min": 4, "say": "say what a viewer must see at the hook, at each turn, at the twist and at the last frame"},
  "segments": false
}
```

> **The header is what the programs read of this page** (`prodlib.rules_of`): what a drafted storyboard shows of the script (`sbdraft.py`), which field of the script is an episode's punchline (`seasonsetup.py`), which kinds of beat must carry a claim (`sbcheck.py`), and whether a video is made in segments. The format is a parameter of Video production's functions, and this page is its value for the short; `storyboard-long.md` is the long's. A format has a page like this one, or Video production opens no season for it.
>
> **Four rules are for every format and stand once, in `storyboard-long.md`,** because the long needed them first; where a program names that page for a short, it is meant. The moments (§7a: a second that more than one page needs stands once, by its name), the film's layout (§7: a scene kit proved by the whole film) and the events (§7c: the picture says what touches what) are there for a short that wants them. The needs list (§7b: every shot tried with the kit before anybody blocks) is asked for when a format's header says `"needs_list": true`; the short's does not.

## 1. What a storyboard is
- **The story is finished.** The movie script (`components/stories/<story_id>/<season_id>/script.md`, locked) fixes every beat, its order and its seconds. A storyboard never changes them.
- **A storyboard stages the script:** where everything is, what the camera shows, which sound lands on which beat, and what a viewer must see.
- **It gives no positions in pixels.** It says what must be seen, in words and as claims. The film maker places things on real frames, and a program (`src/prod/probe.py`) measures whether each claim holds.
- **The build is done before the storyboards:** every thing the script needs exists and is in the kit's manual (the kit card, `components/kits/<kit>/kit.md`, names it; with "Season builds"). Stage with what is there.
- **One director stages the whole season:** the season's staging sheet first (before the build), then one storyboard per episode (after it).

**If a beat cannot be staged as the script says, don't change it.** Write it under "Assumptions and notes", and tell the producer: it becomes a script revision request, and the Story writer changes the script.

## 2. The files
| File | Who starts it | What the director does |
|---|---|---|
| `content/<season_id>/staging.md` | the director, from `staging-template.md` | writes it (§3) |
| `content/<season_id>/<episode_id>/<episode_id>-short-sb1.md` | a program (`sbdraft.py`): the header, the sections, one read row per beat, the script's story in section 1 | fills every `<…>`, restages each read row, adds the shots, the sounds and the claims |

## 3. The season's staging sheet (`staging.md`, one page)
What stays the same in every episode, so the videos look like one show. Its sections are in `staging-template.md`:
- **the places:** where the hero is at home, and where each thing that comes back lives; in words: left of him, right of him, behind him, on the wall, near, far (always the viewer's left and right);
- **the other characters:** from which side each one comes, and how near;
- **the camera:** the home framing; when it may push in or cut; how the first frame opens; how the loop closes;
- **the season's signatures, staged once:** how each looks, and its hero sound;
- **the sounds:** what is under everything, the hero sound of each signature, and what is never heard.

The set drawer builds the home layout and the signatures from this sheet, so every film starts from the same places.

## 4. The header
The draft fills it. The director sets:
- `tags`: they are the script's; leave them;
- `scene_actors`: the names of the things this storyboard claims that are **not** element IDs: a thing the scene builds from parts (`"windmill"`, `"seesaw"`) or a single part (`"oar"`, `"saddle"`); and a part of a built thing that the kit does not name and the film maker will tag (`"<thing>.<part>"`). The film maker tags its drawing with the same name;
- `written_by`: `"director/<model name>"`.

`"process"`, `"script"` and `"script_revision"` stay as drafted.

## 5. The sections
1. **Script:** the script's "The story", word for word. The draft puts it there; don't edit it.
2. **World and look notes:** where everything is at frame 0, in words; what changes place during the episode.
   - **His looks by the second,** only when the season draws the hero in new views (a build order lists `views`: a side, a pose, another look): a table a program reads, under a heading of its own, one row for each look, from 0 to the last frame:

     ```
     ### 2a. His looks by the second
     | From | To | His look |
     |---|---|---|
     | 0.00 | 18.40 | plain |
     | 18.40 | 96.50 | <another look> |
     ```

     A look has the same word here, in the order's table of the new views ("Its looks …") and in the lot's `views.json` (`"look"`). **Then each shot line names the stills he is drawn from:** `he: …; view side-left`, or `views kneel, then handstand`; a shot without him says `he: not in the picture`; one that shows too little of him for a still says why (`no still: only the top of his head`). The still of another character stands behind its own name (`<his name>: view <ID>-sitting`): it is held to its own pass, and his looks say nothing about it. When a look says more than its first word, and that has a still of its own, name that still behind the look, in brackets (`clean, his rucksack full of flour (flour-pack)`): a still drawn "clean" then gives the pose, and `flour-pack` what is on him. `sbcheck.py` (S10) holds each pair of a view and a look to the stills that passed: a pair nobody drew is an error here, on paper. `python3 src/prod/stills.py <storyboard_id>` lists every pair with its seconds, the longest first: the producer makes the order's list of new views from it.
3. **Shots:** one line per shot: `- <letter> <start>–<end> [in: <transition>] <framing> (face <third>); event: …; reaction: …; camera: …`. **The shots' letters are `A`, `B`, `C` … without `P`, `R`, `S`, `T`, `V` and `X`, which name the claims, the reads, the sounds, the texts, the voice and the transitions; after `Z` come `AA`, `AB`, `AC` …** (`sbcheck.py`, H2: a shot's ID never looks like a row's). The framings are the kit's named ones: the names in the header of the kit's manual, `framings` (for example `wide`, `medium`, `close`; a season may need one more, which its staging sheet names and its build measures). The first shot shows all of him.
   - **A camera or a helper of the kit is written as its call, in backticks,** its name and its words as the kit's manual has them: `` `<the camera>('<framing>', { <option>: '<value>' })` ``. `sbcheck.py` **runs each call in the kit, without a picture** (S9; one by hand: `python3 src/prod/drycall.py <storyboard_id> "<call>"`): a call that would stop the picture is an error with the kit's own words, a camera of a name the kit does not have is an error, and a word nothing in the kit looks at is a warning. What only the film maker knows stands in the call as `…` or `<his way along the pier>`. A pose told in words is not looked for.
   - **What is ordered and not there yet is waited for.** A storyboard may be written while the build goes on (a film's layout is even made from it). A framing that the approved staging sheet orders is no error then, and nothing is that the order of an open lot **gives as a name**: a call, a word given to one (`{ <option>: '<value>' }`), a view, a thing or a part in a claim (`<thing>.<part>`). `INFO … waits for the lot <lot>: …`, one line for each. An order gives a name in its header, in its tables' columns of names ("Name in the kit", "Parts with a name", "View" …), as code in backticks, or in the table of names that several lots share (`| Call | Whose | …`, on a page of the season that the order names). **What nobody ordered is an error at once,** and a word in an order's prose orders nothing. A lot that has passed is in, whatever the letter of its order. A lot whose order says which episodes wait for it (`"episodes"`) is waited for by their pages only. The page is approved when nothing is waited for (`accept.py storyboard`), or with the views that only the director still owes, and with `--ahead` when a lot still makes what this film does not show (`video-production.md` §5a, step 11).
   - **What the page needs of the scene kit and no order names yet** (a camera, a hold, a way, a shared helper) stands in the page's own table, under "Assumptions and notes" (point 7); then the page waits for it, and the producer orders the scene kit's next round from these tables. A new camera is named after what it looks at. That another lot builds a place of that name is no camera at it: ask for the camera.
   - **A shot's call stands here and nowhere else, and so do an episode's seconds.** The kit's manual says what a call does, not which shot uses it. When a lot comes in that gives a shot its call, or a later round a better one, the build report says so once, in the table "Shots that should follow" (`| Episode | Shot | The call | Instead of |`), and **a program enters it**: `python3 src/prod/shotcalls.py <storyboard_id> <lot>`. It runs each call first, puts it in the place of the shot's call of the same function (or of the one under "Instead of"), touches no other word, and prints what it changed; a call the line did not have stands at its end ("Also: …"). Don't write "asked for" beside a call: the check says which calls wait, and for which lot.
4. **Timing sheet** (§6).
5. **Sound plan:** the hero sound; where it is quiet; and the loudest moment, as one line a program reads: `- **The loudest moment:** S12, <what it is>.` The sound row's ID comes first; write `none` when nothing in the episode is loud. `sbcheck.py` asks for the line (S7: a sound row of the timing sheet, or `none`), `vcheck.py` holds the finished file to it (that row is still the loudest after the limiter), and `cuecheck.py` shows it to the film maker.
6. **New assets:** "None": the season's build made them. A thing the kit does not have is a note for the producer (a kit request), not a new asset.
7. **Assumptions and notes for the producer.** Here stands the table "Asked of the scene kit", when the page needs something of it that is not there (above, point 3): `| What | Shots | What it must do | New, or a change of |`, a row for each, its call in backticks as the shot lines write it.
8. **Must be seen** (§7).
9. **Rulings after the blocking:** empty at first. After a look at a blocking (VP16) you write here a ruling that changes no shot, beat, sound row or claim ("R5: the snowball lands on the haystack, not on the barn; the story fact holds"). No scene is made from this section, so writing here makes neither a blocking nor the storyboard's approval old.

## 6. The timing sheet
Columns: `| id | start | end | track | what |`. Times in seconds, two decimals.

| Track | Rule |
|---|---|
| `read` | **One row per beat of the script: `R1` … `Rn`, with the script's start and end.** Rewrite `what` as staged action: who does what, where (in words), and the pose or look that sells it. One or two sentences. Never add, drop, merge or move a read |
| `shot` | The shots cover the whole length with no gap. `what` starts `<framing> (face <third>):`. Cut or push in where it makes the beat read faster. **A push or a pull says where it ends** (the framing, or the zoom as a number); a short of 15 s rarely needs more than five shots |
| `transition` | One at 0.00 (frame 0 already shows the scene and all of him: no fade, no iris from black), one over every shot boundary (a straight cut is a one-frame row: `4.93`–`4.97`), one ending at the length (the loop: the last frame matches frame 0) |
| `camera` | An extra camera move, if it isn't in the shot's line |
| `sfx` | One row per sound: what it is, and its side (left, centre, right). Its second is the moment the ear should hear it: put its start on the frame the action lands. When the sound starts before it touches (a throw: the swish, then the hit), write the span and name the contact: `… two snowballs burst on the barn, contact 8.87 and 9.13; left` (two hits, two contacts; a longer list is read to its end: `contact 42.18, 42.61 and 43.07`). A second behind the word contact that no program can read (`8.87 or 9.13`), or that lies outside the row, is an error (S7). **A sound whose second only the picture can know** (an oar that meets the lake, the steps of a walk) names the picture's event instead of a contact: ``event `oar.dip` ``, or ``each event `step` `` when every one of them is to be heard (`storyboard-long.md` §7c); the row's seconds are then the plan. A bed is one row over its whole span. A program holds the film's cues to these rows (`cuecheck.py`: within 0.25 s of each contact named, or of the event in the picture, else of the row's start) |
| `text:<style>@<zone>` | Only if the script's "Texts" field has a text. The rules of `storyboard-template.md` §5 then apply |

No `voice` rows and no `music` rows when the season's voice mode and music are `none`.

## 7. Must be seen
What a viewer must see, as claims that a program checks on the real frames. Columns: `| id | at | who | must |`.

| Field | What to write |
|---|---|
| `id` | `P1`, `P2` … |
| `at` | a time in seconds; or a read's id (the middle of that read); or `R7 start`, `R7 end`, `R7 all` (three times through the read); or `R7 sweep` (about every 0.1 s through the read, at most 16 times: for a claim about something that moves) |
| `who` | one actor, or two with a comma. An actor is an element ID that is built (the hero's ID, a thing's ID …), a part of one (`<hero>.head`), or a name from `scene_actors`. A thing or a part that an open lot's order names waits for that lot (§5, point 3): write the claim by the order's ID, and never put it under `scene_actors`. **Two of a kind in one picture** (two ladders) have one name, and a claim can't say which it means: give each one a name of its own, as a part in the lot's order (`ladder.near`, `ladder.far`) or in `scene_actors`. **`python3 src/prod/assets.py parts <season_id>` lists the parts, with the size of each and the most of it that ever shows: read it before you write the claims** |
| `must` | see below |

| `must` | It means |
|---|---|
| `seen` | a viewer sees it, inside the safe box (at least 0.7 of it; `seen 0.5` sets another share) |
| `whole` | all of it is on the frame and inside the safe box |
| `hidden` | a viewer does not see it |
| `apart <px>` | the two don't touch, with at least this gap between them |
| `touch` | the two touch or overlap |
| `left of`, `right of`, `above`, `below` | the first actor against the second: `\| P3 \| R4 \| <hero>, ladder \| left of \|` says that he is left of the ladder. (`apart` and `touch` name two in the same way) |
| `clear of top`, `clear of bottom` | it stays out of that text zone |

**Three rules a program checks:**
1. **Every turn and the twist has a claim** (a beat whose kind in the script is `turn` or `twist`): at that beat, the thing that turns or goes wrong must be seen.
2. **A gap claim carries the number the story needs.** "Still out of reach" is `apart 90`; "far away at the start" is `apart 300`; "they only must not touch" is `apart 8`. `apart` with no number is an error.
   - **A number on paper is your best guess, made before anything is drawn.** Write the number the story needs, from the kit's sizes. At the blocking, when the picture is right and a claim fails on its number, you accept that claim ("accept P4: the close's framing, the lid reads"): the pass sets the number from the measured frame, and the finished scene is held to it. **Don't edit the storyboard to change a number.**
3. **Nothing of the draft is left:** every `<…>` is filled.

**And two a program cannot check:**
- **Name the one thing you mean.** An element that is on the frame many times is measured as all of it together. For the one of them that acts, claim its part (`<thing>.<part>`: the film maker tags it), not the thing. A part can also hold more than its name says (a part named for a hand that is the whole arm): the list shows the size of each.
- **Claim what the joke needs:** the first frame (who is `whole`); the thing the hook is about; the topper; the last frame. And what must **not** happen: two characters `apart`; him `hidden` where he hides. Six to ten claims an episode. A video can pass weak claims and still not tell its story.
- **What the story hangs on is planned large enough.** The moment that explains the film gets the nearer shot, not a corner of the widest one: a phone shows a thing under a fortieth of the frame's longer side as a dot, and a change of it (another colour, another number, upside down) needs three or four times that. `seecheck.py` names each thing a claim wants seen that is smaller, or that melts into what lies behind it.
- **Two things of one colour in one shot** (a green melon on a green lawn): the shot's line says how a viewer tells them apart (how strong each is, a hard or a soft edge, a light behind, another place). Else the one reads as the other.

## 8. The check and the approval
- `python3 src/prod/sbcheck.py <storyboard file>`: 0 errors. It takes the storyboard's ID too. It holds the reads to the script (S4: the beats, the seconds, section 1, the revision), parses the claims (S5, with the rules above), warns about positions in pixels (S6; a size is none), finds unfilled places and seconds nobody can read (S7), runs the kit's calls (S9) and holds his views and looks to the stills (S10), besides the header, the shots and the transitions. **What it does not understand, it says:** a heading that looks like a section a program reads is an error, never an empty section. **A claim that can never pass is found here** (S5): a part the kit does not name, or a share that no panel of the part's model sheet ever showed, because other drawings lie over it. While a framing is not registered yet, one line says whom it waits for, and one what was not checked because of it: run the check again after the registration. Explain any warning you leave under "Assumptions and notes".
- **The producer reads each storyboard once and approves it by a record** (`python3 src/prod/accept.py storyboard <storyboard_id> --by producer`). There is no review run.
- **A storyboard changed after its approval is no longer approved:** the record carries the file's content hash. A claim whose number was a guess is not changed: the director accepts it at the blocking pass, and the pass holds it to the measured number (§7, rule 2). A claim that names the wrong thing or the wrong time is changed by the director, never by the producer or the film maker: only its own function changes an output. Then the check and the approval run again, and the scene is blocked against it again. The reads, shots and sounds change by a new version.
- **A new script revision sends back only the storyboards of the episodes it changed.** The script's revision notes name them, and the programs read those notes: `sbcheck.py` gives an error for a changed episode's storyboard (and `newpiece.py` and `accept.py` stop its pieces); a storyboard of an untouched episode keeps its approval, with its older `"script_revision"`. For a changed episode the page is drafted again by the program: `python3 src/prod/sbdraft.py <season> --episodes <n> --revision`. The old page is set aside (`old/<storyboard_id>-rev-A.md`). A beat that kept its words keeps yours, and every row, shot line, contact, moment and claim in it moves to its new second; what hangs on a beat that is new, changed or of another length carries `<revision B: …>`, and its seconds are a guess. Stage those rows, take the marks out (S7 finds one that is left), and read the whole page once: a program moves seconds, it doesn't see a picture. The checks count in full on a page drafted again, also the ones that only warned on the old one. The producer approves it again. A change outside the episodes (the notes say "the show or the cast") counts for an episode only when a rule of the show changed, or the row of a character, a thing or a place it names; the program that drafts the page again says which, because no beat says it: look again at the shots it is seen in.
- **So that a program can move it, a second is written with its decimals** (`18.40`, `26.0`, `whoosh(64.0)`), a length has its unit or stands behind its start (`1.6 s`; `33.70, 1.60` in the moments), and a beat is called a beat (`beat 25`, `R25`). A bare "at 37" or "longest at 25" stays as it is.
- **The header cannot switch a check off.** In a season made from a movie script, `"process"` is 3 and `"script_revision"` is there (the draft has both); the check takes the process from the season's movie script (a season that has one is held to it, whatever a header says), and a typed review file approves nothing.
- **The order is held:** `accept.py storyboard` refuses while the staging sheet is not approved, or a build lot is not approved and registered.
