<!-- Template: a build order (function VP4 plan_build, plan/production/video-production.md). The producer copies the part below the line to content/<season_id>/build/order-<lot>.md, one per lot. A lot is what ONE of the crew makes for one film: the character drawer's, the set drawer's, the film maker's (plan/production/producer.md §1c). Lots that share no file may run at the same time. `python3 src/prod/breakdown.py <season_id> --orders` checks that every thing to build or change is in exactly one order. -->

---

# Build order: season <season_id>, lot <lot>

```json
{
  "type": "build_order",
  "id": "<season_id>",
  "lot": "<lot: a short name with its number, e.g. hero-2, set-2, film-2>",
  "script_revision": "<the script's revision letter>",
  "elements": ["<element IDs of this lot, from the breakdown's sections 1 and 2>"],
  "helpers": ["<plain IDs for what this lot builds that is NOT an element of the script: the home layout, a signature, a scene helper, a move of the hero (for example home-<season_id>, sig-cartwheel); [] if none>"],
  "views": ["<the new views of each character this lot draws: a side, a pose or a look that no accepted drawing shows. The hero's by their names (side, side-<a look of his>, back), another character's with its ID in front (<character>-<view>); of a new character also its plain view at rest: rest; [] if none>"],
  "no_new_view": "<only when this lot draws a character and `views` has none of it: a sentence that names it and says why nothing of it is new to the eye; else take this line out>",
  "replaces": ["<only when this lot draws something again: the lot it replaces, or <lot>/<thing> for one thing of it (an ID of that order's elements or helpers); else take this line out>"],
  "episodes": ["<only in a season made episode by episode, and only when not every episode needs this lot: the numbers of the episodes whose storyboards wait for it, for example [2, 3]; else take this line out>"],
  "layout": ["<only when this lot lays a film out: the storyboard's ID; else take this line out>"],
  "framings": ["<the framings of the staging sheet (section 3) that the kit's manual has not measured on this canvas, and that this lot measures: usually the lot kit, or the lot hero for a first kit; [] if none>"],
  "files": ["<the files this builder may write>"],
  "not_yours": ["<shared files it must not edit>"],
  "ordered_by": "producer",
  "ordered_at": "<YYYY-MM-DD>"
}
```

> `elements` and `helpers` are read by programs. The builder's report lists each of them once in its "Built" table, by the same ID: an element goes into the asset register, a helper stays in the kit's manual. **`framings` is read too:** a storyboard may name only a framing the kit's manual has measured, so each new framing of the staging sheet is asked for in exactly one order (`breakdown.py --orders` holds it); its drawer measures it and gives it in the report's "Framings" block. An ID in the report that is in neither list is refused (a typing mistake cannot pass as a helper).

> **`views` is read by programs:** each new view of a character is drawn as a still first, by `plan/production/hero-drawing.md`, and `accept.py build` refuses the lot until every one has its two passes on its large frame (`herocheck.py`). A new view that is not listed here is a fault of the order. **Of a new character the first one is `rest`, how he stands when nothing happens:** every other view is held against it. **An order that holds the hero, one of his abilities, or any other row of the script's cast that is a `character`, must answer the question** (`breakdown.py --orders`; `accept.py build`): it lists the new views, or `no_new_view` says why there is none. "A move", "a look" and "a pose" are new views when no accepted drawing shows them. **A character is never ordered as a thing:** it has acting of its own.

> **`layout` is read by programs** (`storyboard-long.md` §7): the lot lays that film out, in `build/<lot>/layout-<storyboard_id>.js`, and `accept.py build` refuses it until the layout is there with 0 errors of `layout.py`. **It is the film maker's lot, one for each film.** Such a lot lists no element, no helper, no view and no framing, names its episode in `episodes`, and its `files` are its own folder `content/<season_id>/build/<lot>/` and nothing of the kit: then no check of drawings is asked of it, and no meeting. What a shot needs and the kit does not have goes on the film's needs list, and is built by the drawer whose it is. Of the sections below it needs only "What this build is for", "The film's layout", "Sounds" (when the palette lacks one) and "Rules".
>
> **Who makes what, when several films share a kit:** what two or more of them use is the stage's, the set drawer's (a camera, a way, a hold, the weather and the hero's looks by the second, an end screen). What only one film uses is made by the film maker, who sees all the film's shots side by side: a signature of one film is a helper in the layout file and goes with the shots into the parts; **the film's own cameras, and a signature that shots of more than one segment use, are a small file of the kit** (`rig/film-e<n>.js`), so that the storyboard's calls find them. Then the order has the section "The scene kit" too, with a row for each, and the lot's `helpers` has their IDs (`cameras-e<n>-<season_id>`, `signatures-e<n>-<season_id>`): it is held to its handles file (the table "Cameras") and to the old frames, and still to no meeting. **`python3 src/prod/asked.py <season_id>` makes both lists from the filled storyboards:** the names two films share, side by side (is it one picture?), and each film's own.
>
> **Such a lot is called twice.** First the rough layout, as soon as the storyboard is filled: the film's cameras, its table by the second, and every shot with what is in the kit, a plain stand-in for what is not (`// WAITS: <the call>` beside it). Then, when the drawers have handed in, the layout with the finished parts, and what the needs list puts into it.

> **`replaces` is read by programs** (`video-production.md` §5d): from the day this lot is registered, the old drawing counts no more: its text leaves the kit's manual, and a new storyboard can't claim a part that only it had. Name a whole lot only when this lot (with the other lots that name it) draws everything of it that is still needed; else name the things. **A thing of the script that is drawn again stands in this order's `elements` too:** then the asset register gets its new calls from the report. Write the line before the lot is built: added after the pass, it opens the lot again.

> **`episodes` is read by programs** (the long format: a season made episode by episode). A storyboard waits for every lot whose order names its episode, and for every lot that names none. An episode is left out only when it needs nothing of this lot, or when its storyboard has passed already: `breakdown.py --orders` holds the list to the episodes that show what the lot draws anew, and to the tables below, where each row says its episodes (the columns "Episodes", "The beats that need it", "Used for"; a beat is written with its episode: `2: 9 to 14; 4: 21`, and counted as the script's `script_revision` counts it: after a newer revision `breakdown.py <season_id> --revision <lot>` writes the new numbers and the new letter).

## What this build is for
<Two or three lines: the season, the format and its canvas, how long a viewer sees each thing (most beats are about a second). Name the script and the staging sheet; don't retype them.>

## The film's layout
*Only for a lot whose header names one in `layout`; else leave this section out.*
- **The storyboard:** <its ID, and the state it is in: 0 errors, and what it still waits for>. **The kit:** <the lots that are in it, by name; the stage's part of the manual>.
- **What the film maker writes:** every shot as one function, in the form of `storyboard-long.md` §7, from the storyboard's own calls (its shot lines) and moments; the contacts of each shot in the table `…EVENTS` (§7c); a sheet with one still of each shot, at the second that shows it best, beside the shot's words.
- **What it does not do:** no new drawing in the layout. What the kit cannot do is a row of the report ("Not as the storyboard says"): the shot, the second, what is asked, what the kit gives.

## The things
| # | Element | Size | Name in the kit | Episodes | It must show | Handles | Parts with a name |
|---|---|---|---|---|---|---|---|
| 1 | <element ID; a move of a character is a row of "The moves" below> | <S / M / L, and its size beside the hero at the season's size (the staging sheet, §3)> | <the function name the storyboards and the probe will use> | <1, 3> | <every state the script uses, in plain words> | <what a scene must be able to set: the place and the size always; a length, an angle, a time where a shot may need another (where its ends are, how long it is, how fast it runs)> | <each part that moves on its own or that a beat names: `<element>.<part>`> |

*Storyboards may be written while this lot is built. They wait for what this page **gives as a name** (`ordered.py`): in the header, in the columns "Name in the kit" and "Parts with a name", as code in backticks. A word in a sentence orders nothing. So every function, every option's word and every part that a storyboard may use stands here so. When several lots are built side by side, one table can hold the names of all of them, on a page of the season that each order names in backticks:* `| Call | Whose | What it is; the words the others count on |` *("Whose": the lot).*

*What an episode's needs list asks of this lot (`storyboard-long.md` §7b) stands here too, one line each, under its number with its episode, because every episode's list begins at N1 (`needs.py` looks for the pair in one line):* `- e002 N14 (shot F, 31.40): <what the viewer must see>`

## The scene kit (the stage: the lot `kit`, and a later lot of the set drawer that adds to it)
*Only what every episode shares: the home layout (the places, as data a scene may change), the cameras, the signatures, the loop. No helper that draws one episode's own big thing in a fixed place: that is a thing of a things lot, and where it stands in a shot is the film maker's (`video-production.md`, rule 8). The lot lists its cameras in its handles file (the table "Cameras"), at each point and in each pose the staging sheet gives them.*

| # | Helper | From the staging sheet | It must show |
|---|---|---|---|
| 1 | <the home layout: frame 0> | §1, §3 | <…> |
| 2 | <a camera, a way or a hold that a storyboard asks for (its table "Asked of the scene kit"), with its call in backticks: `…Cam('near', { of: '<a place>' })`> | the storyboard's row | <what it must do> |
| 3 | <the hero's life in a hold; take the row out when the kit has it already> | - | in every hold he breathes, blinks and now and then moves a small part of himself (a hand, a foot), unevenly, from the shot's own seconds, in every view and look he is held in; a shot that wants him dead still says so |

**The lots meet in the film's layout** (`video-production.md` §5a, step 5), and then this section needs nothing here. **Without a layout** (a short season, or a lot no film shows yet) the set drawer lays the sheet of their meeting: every new thing and every new view of them stands together on the real places, in the real light and weather, in the film's own frame. What is seen there is written on the season's page `content/<season_id>/build/meeting.md`, and a lot that no layout shows gets no pass before it stands there (`accept.py build`):

> ```json
> {"type": "meeting", "id": "<season_id>", "lots": ["<every lot whose things stand on the sheets>"]}
> ```
>
> `## The sheets`
>
> | Sheet | What stands on it |
> |---|---|
> | <`<this lot>/meeting-1.jpg`, counted from the build folder> | <each thing and each view by its ID in backticks, as its lot's order gives it; a lot whose order names none: the lot's name> |
>
> `## What does not fit`
>
> | # | Where | What is seen | Goes back to | State |
> |---|---|---|---|---|
> | 1 | <the sheet and the cell> | <what a viewer sees that is wrong> | <the lot's ID; `director` for the staging, `producer` for an order> | <open; `mended`; or `stays: <why>`> |

**A lot that comes later, or a later round of one, is held to the same page:** `accept.py build` asks for every ID of its order on a sheet that is there and that was drawn after the lot's files first came into the kit (`desk.py` keeps the time). So the page grows: a new sheet, its row, the lot's name in the header.

## Sounds (if this lot has them)
| # | Sound | What a listener hears | Used for | Over which bed |
|---|---|---|---|---|

*"Over which bed": what else sounds at that moment (the weather outside, the hum of a room). The lot proves every hit over its bed before it reports: its list `content/<season_id>/build/<lot>/hits.py`, then `python3 src/prod/hitcheck.py <season_id> <lot>`: 0 errors (`accept.py build` asks for it). Every row of this table is in that list by its number, or is named there as no hit ("a bed"). A video may only turn a sound down, so a hit that drowns is made louder here.*

*A lot of sounds alone draws nothing: its `elements` is [], and its `files` are the palette, the lot's own folder and its report, nothing of the drawing kit. Then no drawing check and no handles file is asked of it (`rigcheck.py`, `kitcheck.py`), and other lots may change the kit while it is checked.*

## The new views (only when `views` is not empty)
*Of the hero and of every other character of the lot. What the viewer must see, never how it is drawn (`hero-drawing.md` §1). Only the looks and the moves the script uses.*

*Programs read this table (`stills.py`: the storyboards are held to it). They know it by its columns "View" and "Its looks …"; every name in `views` has its row, and **the looks stand first in their cell**, with commas between them, in the words that the storyboards' tables use (his plain look first; then each other one by its name); behind a semicolon stands the ground. "The same" is the row above; "as <view>" is that view's row.*

| View | What the viewer must see and feel | The largest framing it is used in | Its looks, and the ground behind it | The beats that need it |
|---|---|---|---|---|
| <side> | <he crosses a crowded table, quick and a little afraid> | <near> | <plain, <another look>; on a pale wall and a dark floor> | <12, 17; in a season made episode by episode with the episode: 2: 12, 17; 3: 4> |
| <<character>-behind> | <known by its back alone, and one sees which way it is about to go> | <medium> | <plain; before a bright sky, and in the dark barn> | <6, 19, 27> |

## The moves (only when this lot builds a move of a character)
*From the breakdown's section 4. What the viewer must see; "Move" is a short name that the drawer's page repeats. **Whatever the move is, it gets three handles of its own,** because they are what an animator acts with: **his weight while the feet that carry him stay** (a breath, a sink before the jump, the give of a landing), **what trails him in its own time** (hair, a scarf, whatever hangs from him: it comes after the body), **his eyes in their own time** (they go first). The drawer lists them in the lot's handles file, in the table "Moves", each with the option that does it, or the reason why this move cannot have it; `kitcheck.py` asks for a row for every move of this table, and measures that the weight moves and the feet stay: standing, kneeling, on stilts.*

| # | Move | What the viewer must see | The beats that need it |
|---|---|---|---|
| 1 | <the walk> | <quick and a little afraid; one sees him stop and listen> | <9, 12, 17> |

## Rules
- **What must be seen, not how to draw it.** An order names what a viewer sees, the size, the looks and the handles. A way of drawing in an order ("his head the front head turned") takes the design away from the one who draws, and a good drawer follows it to the letter.
- Follow `plan/production/maker-checklist.md` §8. Old frames must not change.
- **Parts with handles, not set pieces** (`video-production.md`, rule 8). Every drawn thing takes its place and its size as options of its call, and what the "Handles" column names. Each part of the last column is tagged for the probe under its own name. A thing of several drawings gives them as separate calls or layers. Prove each thing at the season's size, beside the hero. Write the lot's handles file, `content/<season_id>/build/<lot>/handles.md` (the form is in `build-report-template.md`), show each part at rest, moved and scaled in your model loop, and run `python3 src/prod/kitcheck.py <season_id> <lot>` until it prints 0 errors.
- The report: `content/<season_id>/build/report-<lot>.md`, from `build-report-template.md`.
- **Work at your lot's desk, never in the kit's folder** (one file half changed there, and nothing draws for anybody). Take the files you change: `python3 src/prod/desk.py <season_id> <lot> --take <file> …` (a new file is written straight onto the desk, `content/<season_id>/build/<lot>/checks/desk/`). Draw with `render.py --desk=<season_id>/<lot> …`, and run the checks with `--desk`; a film's layout, a way's events and a single call are tried there the same way (`layout.py <storyboard_id>`, `events.py <storyboard_id> --of "<call>"`, `drycall.py <storyboard_id> "<call>"`, each with `--desk=<season_id>/<lot>`): you see your own files and everybody else's finished ones. **Hand in as soon as what you built draws whole, in its place and its size** (a new view: when its still has the film reviewer's pass), and again after every round, your checks then at 0 errors: `--hand-in`. The film shows what lies in the kit, and a hand-in is no pass. It puts all your files into the kit in one step, after every loop of the kit has drawn with them (one to four minutes when many lots work: run it in the background with a limit of 15 minutes; you may go on drawing, and a file you change after the start stays on the desk for the next hand-in); what somebody else changed in the same file is merged with yours (the list of files in `brand.js` name by name; a line you both changed word by word: read it once), or, where you both changed the same words, you settle them: then keep the others' too. It says which of your checks hold and which run again. `rigcheck.py` also names pictures of lots that passed before yours and look otherwise with your files (a WARN; old beside new in `checks/others/`): look at each one; what your order asks for goes into your report, the rest you mend. A page of roughs or tries is a file of your desk whose name ends with `-lab.js`: the desk draws with it, and it never goes into the kit. Keep every scratch file in a folder of your own (`<scratchpad>/<lot>/`), never a shared helper script.
- **If the harness refuses your write of the report file** ("return findings as text"), don't work around it: put the report's full text, in the template's form, at the end of your last message. The producer files it word for word. Write no `|` inside a table cell: the programs read the tables.
