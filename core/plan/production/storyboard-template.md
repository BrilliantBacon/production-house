<!-- Working rules: the form of a storyboard, for a video and a photo. src/prod/sbcheck.py checks against it. -->

# Storyboard template (video and photo)

> **Who uses this:** every storyboard is written this way, and `src/prod/sbcheck.py` checks against it. In a season made from a movie script a program drafts the storyboard (`sbdraft.py`), the `director` fills it, and the producer approves it by a record (the format's own rules: `storyboard-short.md`, `storyboard-long.md`).
>
> Numbers live in the theme and format headers; if an example here differs, the headers win. The rules below name the values (for example `theme.max_words`, `format.timing.min_read_s`, `fit.max_texts`) instead of copying the numbers.
>
> **"No text":** in this project, "no text" means no text painted into the scene. Captions planned in the timing sheet are required.

## 1. The file
- **Path:** `content/<series_id>/<episode_id>/<storyboard_id>.md`.
- **ID:** `{episode}-{format}-sb{n}`, for example `<code>-s01e001-short-sb1`. `n` is the next free number for this episode and format. Platform versions, revisions and other lengths all take the next number.
- **Parts:** Markdown, plus one JSON header (the first ```` ```json ```` block), plus one table: the **Timing sheet** (video) or the **Panels** table (photo).
- **A storyboard that is changed after its approval is no longer approved** (the record holds the file's hash): the check and the approval run again. Another set of platforms, another length or other texts are a new version.
- Table cells never contain `|`. Inside on-screen text, ` / ` is a line break.

## 2. Header fields
| Field | What it holds | Example |
|---|---|---|
| `type` | always `"storyboard"` | `"storyboard"` |
| `id` | the storyboard ID (= the file name) | `"<code>-s01e001-short-sb1"` |
| `episode` | the episode ID | `"<code>-s01e001"` |
| `format` | `short` / `long` / `photo` | `"short"` |
| `aspect` | from the format: `9x16` / `16x9` / `4x5` | `"9x16"` |
| `version` | the `n` of `sb{n}` | `1` |
| `for_platforms` | the platforms this storyboard is for: one group from the brief's `groups` | `["tt"]` |
| `duration_s` | video only: the planned length. Inside the format's `length_s` and every target fit's `target_s` | `14.5` |
| `panels` | photo only: the number of panels | `2` |
| `uses` | the current version of each component, as `id@version`; `platforms` = the fit files of `for_platforms` | see §6 |
| `derived_from` | `null` on the first version. On **every** later version: the version it comes from | `"<code>-s01e001-short-sb1"` |
| `derived_as` | `null`, or why it was derived: `revision` (after a review), `platform` (for other target platforms), `length` (another length), `text` (only the text rows change, for a finish cut), `remake` (a new episode re-making an old one) | `"revision"` |
| `change_note` | `null`, or one line: what changed (derived versions) | `"T1 longer; X0 opens wide"` |
| `voice_mode` | from the brief: `none` / `own_sounds` (the main character's own sounds, no words) / `talk` | `"none"` |
| `tags` | values from the series' tag vocabulary only | see §6 |
| `new_assets` | a list of `{"name", "size", "what"}`; size `S` or `M` (an `L` stops the writer) | `[]` |
| `written_by` | who wrote it, and the model: `"director/<model name>"` | `"director/<model name>"` |
| `written_at` | the date written | `"<YYYY-MM-DD>"` |

- There is **no status field.** A storyboard's state is its record (`accept.py storyboard`); a photo's, the verdict of its review file (`review-checklist.md` §4).
- The title, logline and punchline are in the **episode's** header, not here.

## 3. Sections, in this order
0. **Changes from sb<n>** (derived versions only): the platform or length changes, or the answer to every required change of a review, by its number.
1. **Script:** what happens, in a few plain sentences.
2. **World and look notes:** the set, the props, any colour arc or motif.
3. **Shots:** one line per shot (§4).
4. **Timing sheet** (video) or **Panels** (photo): the table (§5, §8).
5. **Sound plan** (video): the voice mode, music or none, the loudest moment.
6. **New assets:** "None", or each one with its size.
7. **Assumptions and notes for the producer:** every guess, and every sbcheck warning you leave, with the reason.
8. **Thumbnail** (long videos only; review check C8): the frame time (or a still pose), 1–4 words from the word lists, and the zone.

## 4. Shots
- **Shots section:** `- <letter> <start>–<end> [in: <transition>] <framing> (face <third>); event: …; reaction: …; camera: …`. Say which text zones the shot leaves free.
- **Shot rows** in the timing sheet start their `what` with `<framing> (face <third>):`, for example `medium (face middle): …`. **A framing in which the main character is not seen says `(face none)`:** nothing of it is measured, so the page waits for no lot because of it.
  - The framings, and where the face sits in each one, are in the brand's `capabilities.md` (Framings): the 9:16 table (`framings`) for short videos and photo renders, the 16:9 table (`framings_16x9`) for long videos. The names are the same.
  - The first shot uses a framing with the whole body in frame (the frame-0 rule).
  - In a framing where the top zone covers the face band (the kit's manual says in which), text goes in the bottom zone only.
  - **A shot without the main character** (an object, the empty spot): name the framing of the camera it uses, and write "he is not in the picture" in its `what`. The zone checks then stay as strict as for that framing.
- **Long videos: segments.** In the Shots section, put a line `**Segment <n>: <name> (<start>–<end>; payoff: …)**` above each segment's shots. Number the cold open `Segment 0`; mark every part up to the end screen (the midpoint and the finale too), with no gaps. `sbcheck` checks that the lines cover the episode up to the end screen and that each lasts at most `format.pacing.max_segment_s` (review checks B9, B10; story guide §4).

## 5. Timing sheet rules
**Columns:** `| id | start | end | track | what |`. Times in seconds, with two decimals.

**Tracks:**
- `shot`: a shot (§4). The shots cover the whole length, with no gaps.
- `read`: one thing the viewer must notice and understand.
- `transition`: in, between shots, and out (from `capabilities.md`).
- `camera`: an extra camera move, if it isn't in the shot line.
- `sfx`: a sound effect, with its side (left, centre or right).
- `voice`: a sound of the main character in `[brackets]`; spoken words in `"quotes"` (talk mode only).
- `music`: only if the piece bakes in music (the fit's `finish.music` isn't `none`).
- `text:<style>@<zone>`: on-screen text. Style: one of the names in the kit card's `caption_styles`; a new kit has `hook`, `punch`, `sub` (the main character or a narrator), `other` (another character). A film with a second language has one more, `second` (`producer.md`, "Version with a second language"). Zone: one of the format's `zones`. The words go in `"quotes"`.

**Reads:**
- The first story read starts by `format.timing.first_read_by_s`. At least one read ends by the fit's `hook_by_s` (the smallest among the target platforms): the situation is clear by then.
- A read is at least `format.timing.min_read_s` long. A shorter one must be anticipated: write `(anticipated)` in its `what`. Under `format.timing.short_read_s`, expect advice.
- Story reads never overlap. Cause comes before reaction.
- The last read ends at least `format.timing.end_hold_s` before the out-transition starts.
- **A season that is wanted shorter than its format** (`length_why` on the order): a time above that the film is too short for holds as far as the film allows. Say under "Assumptions" which one, and what you gave it instead.
- **No dead time:** no gap between story reads longer than `format.pacing.max_gap_s` (`sbcheck` warns: B10). A planned beat (a held silence) is explained under "Assumptions".

**Texts:**
- **A caption is a read:** it may overlap only the read it labels. So no other read starts while a text is on screen.
- At most `theme.max_words` words, `format.max_chars_line` characters per line and `format.max_lines` lines.
- Each text stays on screen at least `theme.sec_per_word` × words + `format.extra_s`, and at least `theme.min_text_s`.
- One text at a time: texts never overlap.
- A hook text, if any, is on screen by `format.timing.hook_text_by_s`.
- At most `fit.max_texts` texts in the piece (the smallest among the target platforms).
- The zone is clear of the face band in every shot the text is on screen in.
- Every word is on the theme's or the series' word list, by its base form (theme §3). At most `theme.max_new_words` new word per episode, and the picture must show its meaning.
- Anything the main character says in words also appears as a text row.

**Transitions:** one at time 0 (the format's frame-0 rule), one across every shot boundary, and one ending at `duration_s` (the fit's `end_style`: `loop` comes back to the frame-0 pose and framing and never ends on black; `end_screen`, in a long video, ends on a calm closing shot of `fit.end_screen_s`, with no story read and no text).
- **A straight cut** between shots is a one-frame transition row: `| X5 | 52.00 | 52.04 | transition | Cut. |`. Use it inside one moment (a cut to the reaction); use a wipe or an iris when time passes or a segment changes. A quick-fire montage cuts straight between its beats (smash cuts): the montage itself says that time passes. **Exception:** when a segment line falls inside one continuous moment (the action carries across the seam), keep the moment: a straight cut, or no transition; the segment's sound cue still marks the change.
- **Chapter cards** (long, optional): a `text:sub@top` row of 1–3 words, on screen with the segment's first read (a caption: it may overlap only that read). In the `middle` zone his face stands in most framings on 16:9, and the `hook` style is only for the opening.

## 6. The form, with neutral values
A program drafts a season's storyboards in this form (`sbdraft.py`). `<…>` is filled by whoever stages the episode; the words in quotes and brackets show where words go, not which.

~~~md
# Storyboard <code>-s01e001-short-sb1: "<title>"

```json
{
  "type": "storyboard",
  "id": "<code>-s01e001-short-sb1",
  "episode": "<code>-s01e001",
  "format": "short",
  "aspect": "9x16",
  "version": 1,
  "for_platforms": ["tt"],
  "duration_s": 14.5,
  "uses": {"brand": "<code>@1.0", "theme": "<theme>@0.1", "series": "<code>-s01@0.1", "format": "short@1.0", "platforms": ["tt@0.1"]},
  "derived_from": null,
  "derived_as": null,
  "change_note": null,
  "voice_mode": "none",
  "tags": {"hook_type": "<…>", "gag_type": "<…>", "topic": "<…>", "ending": "loop", "recurring": []},
  "new_assets": [],
  "written_by": "director/<model name>",
  "written_at": "<YYYY-MM-DD>"
}
```

## 1. Script
<What happens, in a few plain sentences.>

## 2. World and look notes
<The set, the props, any colour arc or motif.>

## 3. Shots
- A 0.00–6.00 [in: an iris that opens from a wide circle; frame 0 already shows all of him] wide (face middle);
  event: <…>; reaction: <…>; camera: a slow push in. Zones free: top and bottom.
- B 6.00–14.50 [in: a brush wipe] medium (face middle); event: <…>; reaction: <…>; camera: <…>. Zone free: bottom only.
- [out: the iris closes to the circle it opened from, so the last frame matches frame 0 and the video loops]

## 4. Timing sheet
| id | start | end | track | what |
|---|---|---|---|---|
| X0 | 0.00 | 0.30 | transition | Iris opens from a wide circle (radius ≥ 600 px, centred on his middle) to the full frame. |
| A | 0.00 | 6.00 | shot | wide (face middle): <…>; slow push in. |
| A1 | 0.00 | 2.00 | read | <One thing the viewer must notice and understand.> |
| T1 | 0.00 | 2.00 | text:hook@top | "<words from the word lists>" |
| X1 | 5.75 | 6.25 | transition | Brush wipe; the cut at 6.00 is under full cover. |
| B | 6.00 | 14.50 | shot | medium (face middle): <…> |
| B1 | 6.25 | 7.45 | read | <…> |
| X2 | 14.20 | 14.50 | transition | Iris closes to the circle of frame 0. |
| S1 | 0.00 | 14.50 | sfx | <The bed under everything>, centre. |
| S2 | 2.00 | 2.50 | sfx | <A sound on the frame its action lands>, right. |
| V1 | 3.10 | 3.50 | voice | [a short, surprised sound] |

## 5. Sound plan
<The voice mode; music or none; the loudest moment.>

## 6. New assets
None.

## 7. Assumptions and notes for the producer
- <Every guess; every warning that stays, and why.>
~~~

**A long video** has, besides, a segment line above each segment's shots, chapter cards when it wants them, and a thumbnail:

~~~md
**Segment 0: Cold open (0.00–12.00; payoff: <what sets the goal>)**
- A 0.00–12.00 [in: a camera push already moving at frame 0] wide (face middle); event: <…>; reaction: <…>. Zones free: top and bottom.

**Segment 1: <name> (12.00–42.00; payoff: <…>)**
- B 12.00–28.00 [in: cut] medium (face middle); …

| T4 | 42.30 | 44.30 | text:sub@top | "<a chapter card of 1–3 words>" |

## 8. Thumbnail
- **Frame:** 171.50 (<what it shows>).
- **Words:** "<1–4 words, all on the word lists>".
- **Zone:** top (clear of the face in `wide`).
~~~

## 7. A derived version
When the target platforms need more than one storyboard (their fit files have different `story` blocks), the first group's is written in full, then each other group's as a derived version, whole again: `"derived_from": "<the first one's ID>"`, `"derived_as": "platform"`, `"change_note": "<what is different, in one line>"`, and a section 0 that lists the changes:

~~~md
## 0. Changes from sb1 (a platform version for <platforms>)
1. Length 14.5 → 17 s (the fit's `target_s`): <which beats hold longer>.
2. <A text more, or another ending, and what that moves.>
3. The same shots, framings and sound cues otherwise; the times move as the holds grow.
~~~

A **revision** looks the same, with `"derived_as": "revision"`, and its section 0 answers the required changes by number. Its number is the next free one of the episode, whatever was derived before it.

## 8. Photo storyboards
A photo storyboard uses the same file and chain, with these changes.

**Header:** `"format": "photo"`, `"aspect": "4x5"`, `"panels": <n>` (instead of `duration_s`), `"voice_mode": "none"`.

**Sections:** Script, World and look notes, **Panels**, New assets, Assumptions. There is no shots list, timing sheet or sound plan.

**The Panels table:** `| id | source | framing | pose and acting | style | text | zone |`
- `id`: `P1`, `P2`, … in reading order.
- `source`:
  - `still`: a pose made for the photo (better composition and room for text);
  - `grab:<storyboard_id>@<seconds>`: a frame from the textless master of the finished piece made from that storyboard (the cheapest). The frame at that time must show the pose you need: check its timing sheet.
- `framing`: as for shots, `<framing> (face <third>)`. For a grab, the framing at that time.
- `pose and acting`: what the characters do. Plan the empty space for the text here: text zones can't be left to chance.
- `style`, `text`, `zone`: one text per panel at most; the photo format's zones; the same word rules as video. `-` for no text.

**Rules:**
- One setup and one punch: a single panel holds both; a strip goes setup → punch, in order.
- Every text must stay readable at the photo format's `readable_width_px` (the maker checks the pixels).
- **The crop:** a photo is rendered at 9:16 and cropped (the photo format), so on the photo the framing's bands move up by
  the crop offset y. Plan each panel so that some y keeps its text zone clear of the face band and keeps the whole head band
  in the photo. `sbcheck` prints that range of y; the maker picks y inside it.
- Panels: inside the photo format's `panels` and the fit's `panels`.
- A photo with grabbed panels is made only after its video piece is finished.

**The form:**

~~~md
## 3. Panels
| id | source | framing | pose and acting | style | text | zone |
|---|---|---|---|---|---|---|
| P1 | still | wide (face middle) | <The setup: what he does, and where the empty space for the text is.> | hook | "<words>" | top |
| P2 | grab:<storyboard_id>@10.70 | wide (face middle) | <The punch: the pose the frame at that second shows.> | punch | "<words>" | bottom |
~~~
