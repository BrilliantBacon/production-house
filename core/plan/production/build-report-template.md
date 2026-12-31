<!-- Template: a build report (functions VP5 build_assets and VP6 build_scene_kit, plan/production/video-production.md). The builder copies the part below the line to content/<season_id>/build/report-<lot>.md. The director approves it (VP8); `src/prod/assets.py register` then reads its "Built" table and its "For the manual" text, word for word (VP9). -->

---

# Build report: season <season_id>, lot <lot>

```json
{
  "type": "build_report",
  "id": "<season_id>",
  "lot": "<lot>",
  "order": "content/<season_id>/build/order-<lot>.md",
  "made_by": "builder/<model name>",
  "made_at": "<YYYY-MM-DD>"
}
```

## Built
One row per thing of the order, with the ID the order gives it: every ID of the order's `elements` and of its `helpers`, each once, spelled the same. "Built as" is the name (or names) in the kit. An element (a thing of the movie script) goes into the asset register as it is written here. A helper (the scene kit's home layout, a signature, a scene helper, a move of the hero) is left out of the register, and "For the manual" holds it. The program refuses an ID that the order does not list, so a typing mistake cannot pass; what you could not build goes under "Not built" and back to the producer before the report is approved.

| ID | Built as | Proof |
|---|---|---|
| <element ID> | <functionName> | <the sheet that proves it: content/<season_id>/build/<lot>/checks/….jpg> |

<A lot that only lays out a film (its order's `layout`) builds nothing of the kit: no row here, one sentence that says so; "For the manual" is then "None", and the report has this section instead:>

## The film's layout
<The last line of `python3 src/prod/layout.py <storyboard_id>`: 0 errors; and the sheet of every shot (one still at its best second, beside the shot's words). Then what is not as the storyboard says: the needs list starts from these rows. "None" when every shot is.>

| Shot | Second | What the storyboard asks | What the kit gives | What I did instead |
|---|---|---|---|---|
| <F> | <24.8> | <one hand raised> | <both hands move together> | <both raised, a little> |

## For the manual
<The text for the kit's manual, ready to be added word for word: each call, its options and their ranges, in the form of that manual. Scene helpers too. What a call does, for every episode: which shot of a storyboard uses it does not belong here (that is the storyboard's, and a copy in the manual is wrong after the next round). When your order says `replaces`, the old lot's text leaves the manual: write here also what you kept of the old drawing and a scene or a sound still needs (a call that gives times or points).>

## Shots that should follow
<Only when a storyboard is written already and this lot gives one of its shots its call, or a better one: a row for each call; a cell may hold several, each in its own backticks. A program enters the rows into the shot lines (`python3 src/prod/shotcalls.py <storyboard_id> <lot>`), tries each call first, and touches no other word; a sentence instead of a row reaches no storyboard. "Episode" always: every episode has its own shot K. "Instead of" (it may stay empty): the function, or the whole call, whose place it takes. What is no call (a place or a size that came out otherwise) stands under "Sizes". "None" if none.>

| Episode | Shot | The call | Instead of |
|---|---|---|---|
| <2> | <K> | <`the call, as the shot should say it now`> | <`the call that goes out`> |

## Framings
<Only for the lot that builds the main character (the lot `hero`), a lot that adds a canvas, or a lot whose order lists `framings`: where he sits in each named camera, measured on real renders, in the form of the kit manual's header. `python3 src/prod/assets.py register` writes this block into the manual's header, and the storyboards are checked against it. `camera` is the camera at the home place of the set; when the order asks for the same framing at another place (the other end of a yard), give it beside it as `camera_<place>` (for example `camera_door`): the program keeps such keys as they are. Leave the section out of any other lot's report.>

<`face_third` is `upper`, `middle` or `lower`: the third of the frame the middle of his face sits in (a storyboard's shot says the same word, and the program takes no other). A framing in which he is not seen has nothing to measure: it gives its `camera`, `"face_third": null`, and no bands.>

```json
{
  "canvas": [1080, 1920],
  "framings": {
    "wide": {"measured": true, "camera": {"cx": 540, "cy": 1000, "zoom": 1.0}, "whole_body": true, "face_third": "middle", "face_y": [<top>, <bottom>], "head_y": [<top>, <bottom>], "measured_face_y": [<top>, <bottom>], "measured_head_y": [<top>, <bottom>], "frame0_iris": {"centre": [<x>, <y>], "min_radius_px": <r>}},
    "medium": {…},
    "close": {…},
    "<a framing without him>": {"measured": true, "camera": {…}, "whole_body": false, "face_third": null}
  },
  "bands_basis": "<how the bands were measured, and how much they were widened>",
  "frame0_iris_basis": "<how the frame-0 iris centre and radius were measured>"
}
```

## Sizes
<Measured sizes a scene needs: how far a hand reaches, how tall a part is, where a thing sits in the `wide` framing.>

## Handles
<The last line of `python3 src/prod/kitcheck.py <season_id> <lot>`: 0 errors. The table itself is in your own folder, `content/<season_id>/build/<lot>/handles.md`, where the program reads it (write that file yourself: it is not a report). Its form:

    # Handles of lot <lot>

    ## Handles
    | ID | Part | Loop | Rest | Moved | Scaled | Shift | Scale | Fixed because |
    |---|---|---|---|---|---|---|---|---|
    | <an ID of the order> | <the name the probe measures> | <your model loop> | <t> | <t> | <t> | <dx, dy> | <k> | - |
    | <an ID with no handle> | - | - | - | - | - | - | - | <why: a sound; a move of the hero; a camera; the set itself> |

One row per drawn part; every ID of the order has at least one row. Your model loop shows each part three times: at Rest (the plain call), Moved (the same call at another place, the same size; Shift is how far, at least 50 px) and Scaled (the same call at another size, the same place; Scale is how many times, 1.2 or more), whole on the frame each time. A thing a scene cannot place or size is a set piece, and somebody will draw it again for the next shot (`video-production.md`, rule 8). A part too small to be judged is not an error: show it closer, by the same call.

A lot that builds moves of a character lists them in the same file. Each move has three handles of its own: his weight while the feet that carry him stay, what trails him (hair, a scarf, whatever hangs from him) in its own time, his eyes in their own time. The model loop shows one moment of the move twice, his weight up and his weight down; the program measures that he sinks and that what carries him stays (a word that pushes the feet out, or pulls the hands off what they hold, is refused):

    ## Moves
    | ID | Move | Weight | Trail | Eyes | Loop | At | Stay |
    |---|---|---|---|---|---|---|---|
    | <an ID of the order> | <the move's name in the order, and its call> | <the option in `backticks`, or why it cannot have one, in three words or more> | <the same> | <the same> | <your model loop> | <two seconds: weight up, weight down> | <the parts that carry or hold him, by their probe names; or, in words, why they cannot be measured> |

A lot that makes named cameras (the scene kit) lists them in the same file, and `kitcheck.py` holds the hero in each one to the format's safe box (at least 98 % of what the camera holds lies inside). An ID whose reason says "a camera" and that has no row here is an error:

    ## Cameras
    | ID | Camera | Loop | At | Holds |
    |---|---|---|---|---|
    | <an ID of the order> | <the camera and its point> | <your model loop> | <the seconds that show the hero through it: each pose a shot uses there, both ends of a push> | <the hero's probe name; for a close one, his head's> |>

## Checks
<The last line of `python3 src/prod/rigcheck.py <kit>`; the pictures of other lots that look otherwise with your files (its WARN lines), each with the line of the order that asks for it; the probe line of each new thing on your model loop.>

**The sheets, cell by cell.** <A sheet can carry words under each cell (`--labels`) and an enlarged cut beside each whole frame (`--zoom=<actor>` or `--zoom=x,y,w,h`). For each sheet file, one line per cell: the time, and what it shows (the call and its values). The director and the producer look at the sheets from this list, not from the rig's code. And one line that you looked at every cell yourself, enlarged where small, at both ends of every control and from both sides. Every state you drew has a cell, also one the order did not name; a thing that says what it is only by what happens with it (a rut in the gravel, a gap in a row of skittles) is shown in that act.>

| Sheet | Loop | Time | What the cell shows |
|---|---|---|---|
| <checks/model-sheet.jpg> | <your model loop> | <0.00, 1.00, 2.50> | <standing at ease, the plain call: facing right; facing left; asleep> |

<**"Loop" and "Time" are read by a program:** the pass keeps these pictures, and your next round is held to them. "Loop" is the model loop that draws the row's cells, by its name in the kit; "Time" is that loop's own second, the number `--stills` takes. When your cells are seconds of the film and the loop counts its own, the film's seconds go into the last column. A row that no loop draws (a strip of a finished video, a copy at phone size) has `-` as its loop. `rigcheck.py … --report …` says which rows it cannot keep (a loop the kit does not have, a second past the loop's end): mend the table before you report.>

## Tool limits
<A program, the engine, a template or a rule that could not do something, could not measure it, or refused something that is right (video-production.md, rule 7). You went on in the craft way: say what you did. One row each. "None" if none. Never a reason to change an old frame of the hero: that check is not signed off.>

| # | Program or rule | The limit | What I did instead | Evidence |
|---|---|---|---|---|
| 1 | <the program or the rule> | <what it could not do or measure, or what it refused> | <what you did instead> | <where to look> |

## Not built
<Anything you could not build, or built smaller than ordered, and why. "None" if all is built.>
