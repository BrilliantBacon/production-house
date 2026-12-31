# `src/prod/`: the production tools

Small command-line tools of **Video production**, one of the two main modules. The class, its
functions and the producer's steps are in `plan/production/video-production.md`; this file says how each tool is run.
The first part ("The tools at a glance" to "Limits and open points") describes the file-format tools; **the tools of
the class's functions are in the last section.**

## Before you start
- Run the commands from the project folder. The paths in the examples start there; `<code>` is the series' brand code.
- Python 3.12 or newer. The programs that measure pictures and sounds take numpy and scipy, each in one exact version (`core/requirements.txt`): `python3 core/src/house.py python` puts them into the house's own Python, once on each computer, and every program finds it by itself (`src/common/ownpython.py`).
- `safebox.py` and `capcheck.py` also need `ffmpeg` and `ffprobe` with libass. They use only the `ass` filter and
  `drawbox`, never `drawtext` (it knows none of our styles, zones and line breaks).
- **Every number comes from the component headers** in `components/`: canvas, zones, timing, word limits, framing
  bands, caption styles. The tools don't keep their own copies. Change a header, and the tools follow it.
- `--help` on any tool shows how to use it, with an example.

## What the tools print
- A problem is one line: `ERROR <check> <row id> <message>` or `WARN <check> <row id> <message>`.
  - `<check>` is the review-checklist item (`H1`, `C3`, `M6`, …) or a short word (`file`, `args`, `parent`, …).
  - `<row id>` is the timing-sheet or panel row (`T1`, `P2`, …), or `-` when no row fits.
- `INFO` lines give extra facts, for example a photo's crop range.
- **Exit code:** `0` = no ERROR (warnings are allowed). `1` = at least one ERROR, or the tool refused and wrote
  nothing. `2` = wrong command-line arguments.

## The tools at a glance
| Tool | Who runs it | When | What it writes |
|---|---|---|---|
| `newepisode.py` | producer | step 1: a new episode | a new episode folder with `episode.md` |
| `index.py` | producer | after a brief, a storyboard approval, the acceptance of a film or a word of the owner | the table in `components/series/<series_id>/episodes.md` |
| `sbcheck.py` | the director; `accept.py` before an approval (the maker reads a photo's crop range from it) | before the hand-off; at the approval | nothing |
| `newpiece.py` | producer | step 4: once per finish group of an approved storyboard | a new piece folder with `piece.md` |
| `sb2ass.py` | maker | the captions | `captions.ass` (photo: `captions-p01.ass`, …) |
| `safebox.py` | maker | check M5 | `checks/zones_<t>.png` |
| `capcheck.py` | maker | check M6 | nothing |

`header.py` (reads headers, tables and IDs) and `prodlib.py` (shared code) are libraries, in `src/common/` (shared with the Story writer's programs). You don't run them.

## One episode, in commands
```bash
python3 src/prod/newepisode.py <code>-s01 --seed "<the seed, in one line>" --batch b001    # producer, step 1
python3 src/prod/index.py <code>-s01                                                       # producer
# the director fills content/<code>-s01/<code>-s01e001/<code>-s01e001-short-sb1.md, then:
python3 src/prod/sbcheck.py content/<code>-s01/<code>-s01e001/<code>-s01e001-short-sb1.md
# after its approval (accept.py storyboard):
python3 src/prod/newpiece.py <code>-s01e001-short-sb1 --platforms tt                       # producer, step 4
P=content/<code>-s01/<code>-s01e001/<code>-s01e001-short-v1
python3 src/prod/sb2ass.py content/<code>-s01/<code>-s01e001/<code>-s01e001-short-sb1.md $P/captions.ass   # maker
# the maker renders and runs src/video/finish.sh, then:
python3 src/prod/safebox.py $P/renders/<code>-s01e001-short-v1.mp4 short 1.0,8.0,11.0 $P/checks    # maker, M5
python3 src/prod/capcheck.py $P/captions.ass short                                              # maker, M6
python3 src/prod/index.py <code>-s01                                                                # producer
```

## The tools, one by one

### `newepisode.py`: make the next episode and its brief
- **Who:** the producer (`plan/production/producer.md` §2, step 1).
- **Example:** `python3 src/prod/newepisode.py <code>-s01 --seed "<the seed, in one line>" --batch b001`
  - More options: `--formats short,photo`; `--targets short=tt,fb,ig` (once for each format); `--voice-mode talk`;
    `--test x01-length:target_s:20`; `--name <code>-s01e003` (a past episode the writer must also read).
- **What it does:**
  - The new number = the highest episode number in `content/<series_id>/` + 1, compared as numbers
    (`e099` → `e100`). A dropped episode keeps its folder, so it keeps its number.
  - It fills the brief header as `producer.md` §2 says:
    - `formats`: each format file's `platforms`, or `--targets`;
    - `groups`: targets whose fit files have the same `story` block share one storyboard;
    - `voice_mode`: the brand's `voice.default_mode`; `voice_source`: the brand's
      `voice.source`; `music: none`; `text_lang: en`;
    - `test`, `batch`, `created_at` (today), `status: planned`, `kind: general`;
    - `title`, `logline` and `punchline` stay `null` (the writer's job).
  - The `read` list, in the §2 order: the brand, theme, series, format and fit files, the storyboard template,
    the review checklist, the animation guide, and the brief and approved storyboards of the last 5 episodes that
    have one (plus every `--name` episode).
  - WARN when the model sheet is missing (the list then has `model_sheet_fallback`), when a file in the list is
    missing, or when the seed is the same as one of the last 10 episodes' seeds.
- **Reads:** the series, brand, theme, format and platform-fit headers; the past episodes in `content/<series_id>/`
  (their briefs, storyboards and reviews).
- **Writes:** one new folder `content/<series_id>/<episode_id>/` with `episode.md`. **It never overwrites:** if the
  folder is there already, it stops with an ERROR.
- **Next:** add the row to `episodes.md`, or run `index.py`.

### `index.py`: rebuild the episode index
- **Who:** the producer, after a brief, a storyboard approval, the acceptance of a film or a word of the owner.
- **Example:** `python3 src/prod/index.py <code>-s01` (only look: `python3 src/prod/index.py <code>-s01 --check`).
- **What it does:** one row per episode folder, sorted by episode number (as numbers):
  `episode | status | title | logline | punchline | seed | tags | storyboards | pieces`.
  - `status` to `seed`: from `episode.md`;
  - `tags`: from the first approved storyboard: `hook:<…> gag:<…> topic:<…> end:<…> gags:<a+b>`;
  - `storyboards`: the approved storyboard IDs, joined with `+`;
  - `pieces`: each piece with its status, e.g. `<code>-s01e001-short-v1 (approved)`, joined with `+`.
  - A `|` inside a value becomes `/` (with a WARN), so the table never breaks.
- **Reads:** `content/<series_id>/*/episode.md`, the storyboards, their `.review.md` files and the `piece.md` files.
- **Writes:** only the table under `## Episodes` in `components/series/<series_id>/episodes.md`. The rest of the
  file stays as it is, and nothing is written when the table is already right. With `--check` it writes nothing:
  it prints the differences and exits with 1 if there are any.

### `sbcheck.py`: check one storyboard
- **Who:** the director (before the hand-off) and `accept.py` (before an approval). The
  maker takes a photo's crop range from it.
- **Example:** `python3 src/prod/sbcheck.py <code>-s01e001-short-sb1` (the storyboard's ID), or its file:
  `python3 src/prod/sbcheck.py content/<code>-s01/<code>-s01e001/<code>-s01e001-short-sb1.md`
- **What it checks** (with the names of the review checklist): the header (H1), the timing sheet
  or the Panels table (H2), the length (D1, D5), the shots (B3, D1), frame 0 (B2, D3), the transitions (B6), the
  reads (B2, B4, B5), the text rows (C2–C5, D5), the words (C1), no links or ads (L1, L2), the voice (A4); and for a
  photo, the panels, the grabs and the crop.
- **What it takes as said:** a word the line denies is not in the picture ("no fade, no iris from black"), and a call in
  backticks is neither the draft's text nor a position. While a framing is not one of the kit's, one WARN line (B3; C5 for a
  photo) names what was not checked because of it.
- **A check that came later** (H2 for a shot's letter, S5 for a part, S9) is an ERROR; on a storyboard first approved before
  they came it is a WARN: a piece is made from that page.
- **Output:** the findings, then one JSON line, e.g. `{"errors": 0, "warnings": 0, "text_words": 7, "shots": 3}`.
  - A photo also gets `"crop_y"`, e.g. `{"P1": [[0, 260]], "P2": [[24, 458]]}`, and one INFO line per panel:
    `INFO C5 P1 crop offset y 0-260: …`. The maker picks the crop's `y` inside that range: it is the last number of
    the crop argument of `src/video/still.sh` (`1080:1350:0:<y>`).
- **Reads:** the storyboard; the components in its `uses` (the brand header, the kit card, its manual and, for a claim's part or
  a call, its drawing code, its sounds and the handles reports of its builds; the theme and its
  word list, the series with its word list and tag lists, the format, each platform fit); the other storyboards of
  the episode (for `grab:` panels).
- **Writes:** nothing.

### `newpiece.py`: make the next content piece
- **Who:** the producer (`producer.md` §4, step 4), once per finish group, after the storyboard is approved.
- **Examples:**
  - `python3 src/prod/newpiece.py <code>-s01e001-short-sb1 --platforms tt`
  - `python3 src/prod/newpiece.py <code>-s01e001-short-sb2 --platforms fb,ig`
- **It refuses** (ERROR, nothing written) when:
  - the storyboard's latest review isn't `approved`;
  - a platform isn't in the storyboard's `for_platforms`;
  - the platforms' `finish` blocks differ (they aren't one finish group);
  - a photo with `grab:` panels has no finished video piece of the grabbed storyboard;
  - a version of the same film is being made already (a season made from a script): what is to be mended goes into that one.
- **What it does:**
  - The version = the highest `v` of that episode and format + 1 (`v9` → `v10`).
  - It fills every field of the piece template (`producer.md` §4): the IDs; `status: planned`; `uses` (from the
    storyboard, with the fit files of `--platforms`); `render` (the brand, and the canvas and fps from the format;
    `duration_s` from the storyboard; a photo: `render_canvas` and the number of panels); `settings` (from the
    brief); `renderer`; `ai_parts`; `batch`, `experiment_id`, `arm` (from the brief); `effort.review_rounds`;
    `owner`; `files`. `engine`, `measured`, `panels`, `made` and `made_by` stay empty for the maker.
  - `change_type`, by default:
    - `fix` if the storyboard has a piece for the same platforms already (parent = the newest one that was not dropped; `--parent` names another one);
    - `cut` if it has one for other platforms only (parent = its first piece);
    - `derived` for a photo with grabbed panels (parent = the finished video piece);
    - `cut` for a text-only storyboard (`derived_as: text`), `variant` for another length (`derived_as: length`),
      with the first piece of the storyboard it comes from as parent;
    - otherwise `new`.
    - `--change-type` and `--parent` change it. `--note` sets `change_note`; `--sources` lists a compilation's pieces.
  - For a `cut` or a `variant`, it works out `changed` (the fields that differ from the parent) and prints it as an
    INFO line. `--changed a,b` sets it by hand.
  - **It never records the git commit:** the maker does that at the final render.
- **Reads:** the storyboard and its review; the episode's `episode.md`; the components in `uses`; the other pieces of
  the episode; for a photo, the engine's default fps in `src/anim/src/config.js` (see "Limits").
- **Writes:** one new folder `content/<series_id>/<episode_id>/<content_id>/` with `piece.md`. It never overwrites.

### `sb2ass.py`: captions from a storyboard
- **Who:** the maker (maker checklist §3.3, "Captions"; for a photo, §4).
- **Examples:**
  - `python3 src/prod/sb2ass.py content/<code>-s01/<code>-s01e001/<code>-s01e001-short-sb1.md content/<code>-s01/<code>-s01e001/<code>-s01e001-short-v1/captions.ass`
  - A photo: give the piece folder:
    `python3 src/prod/sb2ass.py content/<code>-s01/<code>-s01e001/<code>-s01e001-photo-sb1.md content/<code>-s01/<code>-s01e001/<code>-s01e001-photo-v1`
- **What it does:**
  - It copies the kit's style file for the format (`caption_style_files` in the kit card) up to the
    `[Events]` `Format:` line, and checks that its PlayRes is the format's canvas.
  - It writes one `Dialogue` per text row, in time order, e.g.
    `Dialogue: 0,0:00:00.00,0:00:02.00,Hook,,0,0,280,,{\an8}<the line>`
    - zone `top` → `{\an8}`, MarginV = the top zone's start + the brand's `caption_top_pad_px`;
    - zone `bottom` → `{\an2}`, MarginV = the canvas height − the bottom zone's end;
    - zone `middle` (long only) → `{\an5}`, MarginV 0;
    - ` / ` in the text → a line break (`\N`).
  - A film with a second language: a `text:second` row with the same start, end and zone as a row of the first joins it as one
    event, `<the first>\N{\rSecond}<the second>`. When the kit card names the letters its font has (`"second_letters"`), the
    other characters in it (Latin letters, digits, punctuation) switch back to the first row's style.
  - A photo: one file per panel with text (`captions-p01.ass`, …); each event runs from `0:00:00.00` to `0:00:10.00`.
- **Reads:** the storyboard; the kit card and its style file; the format header.
- **Writes:** the `.ass` file (photo: the `captions-pNN.ass` files). It doesn't overwrite unless you add `--force`.

### `safebox.py`: draw the safe box and the zones (check M5)
- **Who:** the maker, on the final file (with captions), at the time of each text event.
- **Examples:**
  - `P=content/<code>-s01/<code>-s01e001/<code>-s01e001-short-v1`
    `python3 src/prod/safebox.py $P/renders/<code>-s01e001-short-v1.mp4 short 1.0,8.0,11.0 $P/checks`
  - A photo panel: `python3 src/prod/safebox.py <piece>/renders/p01.png photo - <piece>/checks`
- **What it does:** for each time, it takes that frame and draws the safe box (red) and every text zone (yellow),
  from the format header, with ffmpeg `drawbox` (the M5 command). For a photo it also draws the centre 3:4 area
  (`grid_safe_x`, cyan). Look at each image: every caption must sit inside its yellow band and inside the red box.
  A file whose size isn't the format's canvas, or a time outside the file, is an ERROR.
- **Reads:** the file (with `ffprobe`); the format header.
- **Writes:** `<out_dir>/zones_<t>.png` (t with 2 decimals, e.g. `zones_8.00.png`; a photo panel: `zones_p01.png`).
  It replaces its own old images of the same name.

### `capcheck.py`: measure the caption sizes (check M6)
- **Who:** the maker, on the piece's `captions.ass` (photo: each `captions-pNN.ass`).
- **Example:** `python3 src/prod/capcheck.py content/<code>-s01/<code>-s01e001/<code>-s01e001-short-v1/captions.ass short`
- **What it does:** for every Latin style the file uses (an event's style, or a `{\r<style>}` inside a text), it
  renders "HHHH" with libass and the brand fonts and counts the lit rows (the M6 command). The hook style must
  reach the format's `text_min_cap_px.hook`, the other styles `text_min_cap_px.other`. It prints one `OK` or
  `ERROR` line per style, then the JSON, e.g. `{"Hook": 52, "Sub": 42, "Punch": 50}`. A style for other letters has no Latin
  capitals: it gets a WARN, so look at it on a full-resolution crop.
- **Reads:** the captions file (the kit is the piece's; outside a piece, the kit of its `Brand:` line, or `--kit <kit_id>`); the format and brand
  headers; the brand fonts.
- **Writes:** nothing (its test files go into a temp folder, which is deleted).

### Not in this folder
- The maker fills `measured` in `piece.md` from the JSON line that `src/video/finish.sh` prints, or from
  `python3 src/video/measure.py <final.mp4>`. See `plan/production/runbook.md` §6.


## Limits and open points
- **Photo fps:** `newpiece.py` reads `fps` from the photo format header. A format without it falls back to the
  engine's default (`src/anim/src/config.js`), with a WARN.
- **The frame-0 iris radius:** `sbcheck.py` reads the format header's `first_frame.min_iris_radius_px`. A video format
  without it gets a WARN, then the number in the rule's text, then `sbcheck.py`'s own number.
- **Long format, 1-line captions:** two lines of a `Hook` or a `Punch` fill the long zones to the edge or leave them, so `long.md` has `max_lines` 1 and `sbcheck.py` blocks 2-line long texts. In short
  and photo, 2 lines fit.
- **The framing bands are for the 9:16 canvas only.** In a long (16:9) storyboard, the zone-vs-face check is
  skipped, with a WARN.
- **Rows of a second language:** no word count and no word-list check (the lists are of the first). The line length counts every
  character.
- **Two process numbers** are not in any header, so they are constants in `newepisode.py`:
  the last 5 episodes in the read list and the last 10 for the seed WARN (review check F1). The no-ads word
  list and the platform names stand in `sbcheck.py`.
- The pairing of two languages in `sb2ass.py` is checked by burning test frames.

## The tools of class `VideoProduction`
One row per function that a program runs (`plan/production/video-production.md` §2). The story is read only through
`src/common/scriptlib.py`; no tool here imports a tool of `src/story/`.

| Function | Tool | What it does |
|---|---|---|
| VP1 `receive_script` | `seasonsetup.py <season_id>` | From the locked movie script: the season's production file, the series file, one folder and `episode.md` per episode. The purpose, the music, the batch, the style, the kit and the engine come from the order page. Refuses a script that is not locked, a season with no order, and an order whose obeyed inputs are not the script's. Never overwrites `--revision`: the script has a new revision; the production file and the episode files follow it. A script counts as locked only by the lock's record (a hand-edited script is refused). |
| VP2 `break_down` | `breakdown.py <season_id> [--force]` | `content/<season_id>/breakdown.md`: what to build, what the season changes, what is built, the hero's moves, the texts, the sounds. Written whole by the program |
| VP3 `stage_season`, a long season | `staging.py <season_id \| episode_id>` | In a season whose format gives each episode a staging page of its own (`"episode_staging"` in the header of `storyboard-<format>.md`): is it there, of the episode as the script has it now, with no place of the template left open, does its table name every beat, and are the seconds behind the beats the script's? After a revision that put a beat in or took one out it says which revision the rows are of and which beats are new, gone or moved. A format without such pages, and an episode the breakdown has not opened, are asked for none. `accept.py staging <episode_id>` asks it, and the episode's storyboard waits for that approval |
| VP4's check | `breakdown.py <season_id> --orders`; `… --still-holds <lot> --why "…"`; `… --revision <lot>` | Every thing to build or change is in exactly one build order (`build/order-<lot>.md`); a lot that another one replaces is not counted. In a season made episode by episode: an order's `episodes` leave out none that needs the lot. For an order written from an older revision of the script: has the script changed what its lot builds since? (Item by item; each item is asked of one lot: `breakdown.Season`.) The older script is read from the project's git (only the very page that was locked), else the script's revision notes are asked. `--still-holds` is the producer's look at such a lot: a record on its order, which stands until a later revision changes the same thing; the order itself, and the lot's pass, stay as they are. An open order whose tables name beats (`2: 12, 17 to 20`) by the numbers of an older revision is named (a WARN); `--revision` writes the numbers as the script counts them now, each printed, and the new letter. **An old lot that a later one made again, while nothing says what becomes of it, is named with the command that says it** (`lots.made_again`: a WARN; it goes on counting till then) |
| VP10, VP11 | `ordered.py` (a library) | **Which names do the build orders of a season give?** A storyboard is written while its season is built; `sbcheck.py` waits for a call, a word, a view, a thing or a part only when the order of an open lot gives it as a name: in its header, in its tables' columns of names, as code in backticks, or in the table of names the lots share (`\| Call \| Whose \| …`). Prose orders nothing. It reads the page's own table "Asked of the scene kit" too, and says which functions of the kit are the scene kits' own |
| VP4 to VP9 | `lots.py` (a library) | **Is this lot, or this thing of it, replaced by a newer one?** One answer for every program that asks (`breakdown.py`, `assets.py`, `rigcheck.py`, `accept.py`, `pipeline.py`), from the records on the old lot's order; what an order's `"replaces"` names; which lot is the scene kit's |
| VP5, VP6 (lots built at the same time) | `desk.py <season_id> <lot> [--take <file> … \| --hand-in]` | **A lot's own desk:** the files of the kit it is changing (`build/<lot>/checks/desk/`, not in git), until they go over together. `render.py --desk=<season_id>/<lot>` and the three checks with `--desk` draw them over a copy of the kit, so nobody sees a half-changed file, and nobody's change comes in while a check draws. `--hand-in`: another lot's change of the same file is merged (`git merge-file`; a line both changed word by word, and it is named; the same words are settled by the lot), a name others still use is not taken away, the kit loads, every loop draws at up to 8 places, shared out to three browsers (about a minute), then all files go over at once. **The files are tried on a copy, so other lots don't wait;** when another lot handed in meanwhile, all is done once more with its files. It says which checks of the lot still hold |
| VP7 `check_build` | `rigcheck.py <kit> [--report <file.json>]` | Old frames must not change: renders the frames of `rig/regress.json` and compares them by what an eye could see (`pictures.py`: the file's hash as the quick test, a small print of the picture when the hash differs). With `--report …/build/check-<lot>.json` it also holds the lot's own pictures of its last pass, shows a changed one old beside new (`build/<lot>/checks/changed/`), and says which rows of the report's sheet table no loop can draw (a replaced lot's are not drawn: one line says so); and, when nothing of that is an error, it draws the pictures of the other lots that passed and whose files this lot changes (their kept sheets, and the large stills of the views they drew): a WARN names each that looks otherwise, old beside new in `build/<lot>/checks/others/` (in the report: `"others"`) |
| VP8 (the pass does it) | `rigcheck.py <kit> --keep <season_id> <lot>` | Keeps the lot's pictures (every time its report names, on the loop of its row: `build/<lot>/regress.json` and `regress-prints.json`; the pictures themselves in `<lot>/checks/kept/`, not in git), so that a second round inside the season is held to them. What is kept already stays as it is |
| VP7 `renew_pictures` | `rigcheck.py <kit> --renew <season_id> <lot> --times <t,…\|all> --by producer --note "…"` | After the producer's look at old beside new: keeps the new picture of those seconds alone, with a record on the lot's report. For what a round was ordered to change |
| VP7, VP8: a new view of the hero, or of another character that acts | `herocheck.py <season_id> <lot>`; `… --look --by reviewer\|director`; `… --seen pass\|revise --views … --by "…" --note "…"` | `plan/production/hero-drawing.md`: renders each new view of the order (`views`) as one whole frame with him large (`build/<lot>/proof/<view>.jpg`) and as a black shape, and measures that he is whole on it and **one body** (a leg that is not joined, a hand without its arm, a neck with a gap in it are errors with their place). `--look` sets the pictures aside as they are when a look begins (`<lot>/checks/look-<n>/`), and `--seen` records the verdict on those pictures, whatever was drawn since; `--known <view> --by producer --note "…"` names the accepted drawing once, for the looks of every lot (of a new character it is the owner's yes, with their words as the note: no lot passes before it); `accept.py build` refuses a new view without both passes on its picture as it is now |
| VP24: the screening | `screening.py <content_id>`, then `… --seen pass\|revise --note "…"` | Up to 10 whole frames of the finished file in which he is largest, at least one of each segment. `accept.py piece` asks for the look when the season drew the hero in a new view |
| VP9 `register_assets` | `assets.py register <season_id> <lot>` | From an approved build report: the kit's asset register, its manual's "Season builds", its version. Also `assets.py list`, `assets.py set`, and **`assets.py parts <season_id>`: the parts a storyboard's claim may name**, each with its size, its share of the whole thing and the most of it that ever shows (from the handles reports, VP7). A framing whose `face_third` is not `upper`, `middle` or `lower` is refused. `register` leaves a record on the report. It holds every "Built" row to the lot's build order: an ID of the order's `elements` is registered, an ID of its `helpers` (a scene helper, a move) is left out of the register, and an ID the order does not list (or an ordered ID that is missing) is refused before anything is written. `set` is the change by hand: it needs `--why` and leaves a record. **A lot that draws something again:** `register` retires what its order `replaces`; for lots that are registered already it is a command: `assets.py retire <season_id> <lot>[/<thing>] … --by-lot <new lot> … --why "…"` (`--undo --why "…"` takes it back; `--both --why "…"` says that the two are used side by side). Both leave a record on the old order and one line in the manual where its text stood, and `parts` counts the old drawing no more |
| VP10 `storyboard` (the draft) | `sbdraft.py <season_id> [--episodes 1,2] [--revision [--whole]]` | One storyboard draft per episode: the header, the sections, one read row per beat, the script's story in section 1. Never overwrites. **`--revision`:** the script has a new revision that changed an episode whose storyboard is there: the old page is set aside (`<episode>/old/<storyboard_id>-rev-A.md`) and carried over (`redraft.py`). The beats are compared by their words, with the script of the older revision out of the project's git: a beat that kept its words keeps the director's, and everything in it moves to its new second; what hangs on a beat that is new, changed or of another length is marked `<revision B …>`; what lay in a beat that is gone is dropped and named. `--whole`: nothing is carried over |
| VP10 `storyboard`, when a lot is in | `shotcalls.py <storyboard_id> <lot> [--show]` | The kit's calls come into the shot lines, from the table "Shots that should follow" of the lot's report (`\| Episode \| Shot \| The call \| Instead of \|`; refused without the episode when more than one has a storyboard; words without a table are told). Each call is run first (`drycall.py`): one that would stop the picture is not entered. It takes the place of the shot's call of the same function, inside its backticks; no other word is touched, only a "(asked for …)" right behind it goes out; a call the line did not have is added at its end. Prints each change, and the words of a cell that are no call. `sbcheck.py` says when a report has calls that are not entered yet |
| VP11 `check_storyboard` | `sbcheck.py <storyboard_id or file>` | Besides the checks above: S4 (the reads are the script's beats, second for second; section 1 is the script's; the revision), H2 (a shot's letter never looks like a row's: no `P`, `R`, `S`, `T`, `V`, `X`), S5 (the claims parse; every turn and the twist has a claim; a gap claim has its number; an actor is a built thing, a part of one, or a name of `scene_actors`; **a claim that can never pass**: a part the kit does not name, or a share its model sheet never showed), S6 (no position in pixels), S7 (nothing of the draft is left), S9 (a call of the kit in backticks is run, `drycall.py`: one that would stop the picture says the kit's own words, a camera of a name the kit does not have is an error, a word nothing in the kit looks at a warning). **What an open lot will bring is waited for** (an `INFO … waits for the lot <lot>: …` line, `"waits": n`): a framing, a call or a word of one, a view, a thing or a part in a claim, when the lot's order gives it as a name (`ordered.py`) or the page's own table "Asked of the scene kit" asks for it. No error while the page is written, and `accept.py storyboard` refuses the page until it is in. What nobody ordered is an error at once |
| VP10, VP11, VP14: does the kit take this call? | `drycall.py <season_id or storyboard_id> "<call>" … [--at <second>] [--desk=<season_id>/<lot>]` | Loads the engine's own files and the kit's in Node (`drycall.js`), as the page loads them, with nothing to paint on, and runs each call at a second: it runs, it stops the picture (the kit's own words), or it holds a word the kit does not look at. `--desk`: with that lot's desk laid over the kit, before the hand-in (`layout.py`, `events.py --of` and `needs.py` take it too). A moment, no graphics card. `sbcheck.py` runs every call of a storyboard with it |
| VP4, VP10, VP11: his views and his looks | `stills.py <storyboard_id>` | In which view and in which look each shot shows the hero, held to the large stills that passed: the storyboard's table "His looks by the second" and the stills its shot lines name (`view side-left`) against every lot's `views.json` (`"look"`) and the order's table of its views (known by its columns "View" and "Its looks …"; the looks stand first in their cell; `breakdown.py --orders` refuses an order whose `views` have no such row). A look that says more names the still that shows it in brackets. Another character's still stands behind its own name and is held to its pass alone; behind "he:" it is an error. Words of an order that name no look are told, and are no error. One line per pair, the longest on the screen first: the list an order's `views` is made from. `sbcheck.py` says the same faults (S10) |
| VP11a `list_needs` | `needs.py <storyboard_id> [--desk=<season_id>/<lot>]` | Holds the needs list of a storyboard (`<episode>-<format>-needs.md`) whole: every shot has a row, every row its second and what the storyboard asks, behind `has` stands a call, an option with its value or a word of the kit, every gap (`near`, `missing`) has its answer (a `stage` and a `leave` in a sentence), what is to be built stands in that lot's order under its number, and what the kit can do and the layout did not show (`unused`, answered ``layout: `…` ``) stands in that shot of the layout now. A shot with fewer rows than beats is a warning. The list's header keeps a hash of each shot's words: a shot whose words changed is asked for again (`--looked B,AK` when somebody looked). `accept.py storyboard` asks for it when the format's rules say `"needs_list": true` (the long format) |
| VP3, VP8, VP12, VP16, VP24, VP26 | `accept.py staging\|build\|storyboard\|blocking\|piece\|owner …` | **The approvals, by record:** runs what must be true first, then writes one line in `records.jsonl` with the page's content hash. `piece` fills `piece.md` from the finish report, git and the maker's report, and puts the film into the season's output; `owner` writes the owner's words and verdict, whenever they come, and the output follows. Each record is signed by the one who looked (`--by producer` or `--by director`); who passes his own work says so (`--own-work "<why>"`). `storyboard` refuses while the staging sheet or a build lot is open, while a thing to build or change is in no build order, or while a thing to build is not built in the register. `build` refuses a rig check that is not a plain check of the kit as it is. `blocking` and `piece` refuse when the storyboard is no longer the approved one, or when the blocking pack was made from an older storyboard; `blocking` also when the episode's own staging page is another one than the storyboard was approved with (its record names that page's hash; a record without one is asked nothing); `piece` refuses a report that is not of the scene, the sound script or the final file as it is now, or that lacks its numbers. `blocking --accept-failed "P8: <why the picture is right>"` settles a claim at that look, with a pass or with `--verdict revise` (the mended pack is then judged by it); a claim no number can hold is held by a look, and `piece` asks what was seen there on the finished scene (`--looked "P7 at 48.30: <…>"`). A film that was finished once is never changed: `piece` refuses another file under its name and gives the command of the next version, and `--verdict revise` takes a finished film out of the output again. `owner`: OK and FIX need the acceptance record on the report and the very file that was accepted; DROP works at any time. |
| VP13 `open_piece` | `newpiece.py <storyboard_id> --platforms <codes>` | The piece folder and `piece.md`. A storyboard approved by a record counts only while the file is as it was approved |
| VP15's claims | `claims.py` (read by `probe.py`, `blocking.py`) | `at` may be `R7 sweep`: about every 0.1 s through the read, at most 16 times, for a claim about something that moves |
| VP5, VP6, VP23 (the report) | `filereport.py build <season_id> <lot> --from <file>` \| `piece <content_id> --from <file>` | **Files a report an agent handed back as text**, word for word (rule 7): `<file>` is the agent's message as it came; the report is taken out of it from its title line on. Refuses a text a later program could not read (the header, the "Built", "For the manual", "Tool limits" and "Listening notes" parts); never writes over a report that says something else without `--replace`; leaves a record (of a build report: VP6 when the lot's order has the scene kit, else VP5) |
| VP7 `check_build` (the handles) | `kitcheck.py <season_id> <lot>` | **Parts with handles, not set pieces** (`video-production.md`, rule 8): reads the lot's order (its IDs) and `build/<lot>/handles.md`, measures each part on the builder's model loop (on the canvas of the season's format) at rest, moved and scaled (the probe on a loop, on the GPU), and writes `build/handles-<lot>.json`. A lot of sounds alone draws nothing and is asked for nothing here. Every ID of the order and every part the order names has a row; a part is its element or `<element>.<part>`; one part proves one ID. `accept.py build` asks for the report: 0 errors, measured, of the kit, the order and the handles file as they are now. It cannot tell a call's own options from a loop that moves the canvas. **The moves** (the table "Moves"): each move of the order gives its weight, what trails him and his eyes as handles of their own, or says why not; two seconds of the loop show the weight up and down, and the parts that carry him must stay. **The named cameras** (the table "Cameras" of the same page): at the given seconds of the model loop the hero (a whole framing) or his head (a closer one) lies inside the format's safe box; an ID that says it is a camera needs a row there. **It keeps, for each part,** its size, the size of the whole thing and the most of it that shows on any panel (`parts` in the report): `assets.py parts` lists them and `sbcheck.py` holds a claim to them |
| VP16 `approve_blocking`, the second look | `blockdiff.py <content_id>` | After the director sent a blocking back and the maker mended it: which beats changed since the director's look, and where: each beat at its middle, near its start and near its end, and at the other seconds its claims are about (PSNR of each tile against `checks/blocking-look<n>.jpg` and `-beside.jpg`, which `accept.py blocking --verdict revise` keeps); and which lines of the storyboard say something else than at that look (REWORDED). It writes `checks/blockdiff.json`; `accept.py blocking --by producer --second-look --note "…"` needs it |
| VP14 `block_scene`, VP15 `check_claims` | `blocking.py <content_id> [--final \| --again]`; `blocking.py <content_id> --same "<why>"` | One frame per beat (`checks/blocking.jpg`, on the GPU), the frames beside them for the comparison of a mended pack (`checks/blocking-beside.jpg`), and the claims measured (`probe.py`: `checks/probe.json`). `--final`: the finished scene's sheet (`checks/final.jpg`, and `checks/final.json` naming its scene; the frames of the claims held by a look, large: `checks/final-looks.jpg`), leaving the approved blocking as it is; and, when the scene or the kit is another one than the film was rendered with, the beats they draw otherwise now (`renderrec.py`: the pictures at full size, by their small prints). A scene whose own files changed after the render while no beat shows it (a mend between two of them) needs a new render, or `--same`: why the film stays, for this scene and that render only; `accept.py piece`, `filmcheck.py` and the view ask for it. `blocking.json` names the scene and the storyboard it was made from. A film whose layout changed after its parts were made from it: the shots are named, and no pack is made while `layout.py` can still write the parts again |
| VP6, VP14 `block_scene`, a film that was laid out with its scene kit | `layout.py <storyboard_id> [--desk=<season_id>/<lot>]` (the builder: is the layout whole?); `layout.py <content_id>` (then the parts are written) `[--file <layout.js>]` | Reads `build/<lot>/layout-<storyboard_id>.js` (one function a shot; its form: `plan/production/storyboard-long.md` §7), holds it to the storyboard (shots that a revision moved all alike are one line, with how far) and runs every shot at four seconds in Node (`drycall.js`); then writes each segment's part file: its shots word for word, with the helpers and the table rows they use, and holds what each shot paints to what the layout paints. Never writes over a part a maker has changed. Its report, `checks/layout.json`, keeps a hash of each shot's code: when the layout changes later, `blocking.py`, `newpiece.py` and the view know which shots are otherwise (`--brought A,K \| all`: they were brought into a maker's parts by hand) |
| VP14, VP15, a video made in segments | `blocking.py <content_id> --segment <n>`; `partcheck.js` (run by `blocking.py`, in Node) | One segment's working sheet (`checks/work-seg<n>.jpg`: its first frame, its beats, its last frame) and the claims inside it, judged as the pack or, after the pass, as the final run judges them. The pack and `--final` of such a video also make one sheet per segment and the joins sheet (`blocking-joins.jpg`). Before every sheet the part files are read without the engine: each parses, is inside one function, registers its shots inside its own segment; the folder holds exactly the storyboard's parts |
| VP10, VP14, VP17, VP19: one clock | `moments.py <content_id>` | The storyboard's optional table "The moments" (`plan/production/storyboard-long.md` §7a), written for the picture (`moments.js`, loaded before every part: `MOMENTS.door.shut`) and for the sound (`moments.json`: `piece_moments(__file__)` in `sfxlib.py`). `newpiece.py` and `blocking.py` run it; by itself it also lists every second of the table that a part or the sound still types by hand (`COPY …`, a warning). `sbcheck.py` holds the table (S7) |
| VP17, VP19: what touches what, and his legs | `events.py <content_id>`; `events.py <season_id or storyboard_id> --of "<call>" [--desk=<season_id>/<lot>]` | The scene's optional list `EVENTS` (`plan/production/storyboard-long.md` §7c: a name, its second, the ground, the place, whose foot), asked in Node without a picture and written to `events.json` for the sound (`piece_events(__file__)` in `sfxlib.py`: `E.one("oar.dip")`, `E.all("step", shot="F")`), with the side of the screen from the shot's own camera. It counts the pictures of every stride against the table "Legs" (`plan/production/editing-guide.md` §2a). When the picture moved since, the sound script, `cuecheck.py` and `accept.py piece` say what moved. `--of`: one way of the kit, before any shot uses it |
| VP15 | `probe.py <content_id>`, `claims.py` (a library) | A storyboard's "Must be seen" claims, judged on real frames (`render.mjs --probe`): by the storyboard's number, or by the one the director's look set. A claim the director accepted and no number can hold is a `LOOK` line, not an error |
| any time | `probe.py <content_id> --light <place> … --at <times>` (or `probe.py <brand> --loop <model loop> …`) | Light, which has no body to probe: how bright and what colour a place is on the finished frame, and how far it changes from the first time. Hold a light against a dark moment beside it, in one camera. It measures and says; it judges nothing |
| VP19's check | `cuecheck.py <content_id>` | Every sound row of the storyboard has a cue within 0.25 s of its second (`checks/cues.json`, written by the palette's `save_cues`): its start, or the contact the row names (`contact 8.87`, for a move that starts before it touches; `contact 8.87 and 9.13` for two hits, each with its own cue), or the event the row names (``event `oar.dip` ``, ``each event `step` ``: the second the picture gives, `events.json`). The report names the sound script it checked. One cue stands for one row (the bed's cue at 0.00 does not stand for every sound that starts there); in a looping piece the distance is taken round the loop. It also tells the storyboard's loudest moment and every trim of this video (the palette's `s.trim`: a hit turned down, 0 to −6 dB), and refuses a trim outside that range. |
| VP20 `make_captions` | `sb2ass.py` | (above) |
| VP21 `mix_master` | `finish.py <content_id>`; `… --sound-round` | Runs `src/video/finish.sh` on the piece's frames, soundtrack and captions: the final video, the textless master, and `checks/finish.json` (the measured numbers, the hundredths of a second that were turned down because the encoder overshoots there, and the final file's hash), which `accept.py piece` reads. Nobody types the numbers. `--sound-round`: one round of the sound by itself, before there is a film: the script, the soundtrack as it would be finished, and both checks of it (only the rows whose neighbourhood changed are measured again) |
| VP22 `qc` | `vcheck.py <piece \| --season <season_id>>` | A finished video by program (never one that is older than its last render or its last soundtrack): the file, loudness, true peak, frame 0, flashes, the loop's seam, the background level against a reference piece (bed by bed, each where it plays alone, when one of the two has a mix of places), and the loudness order (`order`: the sound row the storyboard names as its loudest moment is still the loudest in the finished file, in 50 ms windows, measured where the row's cue landed and round the loop; ERROR when another sound is louder, WARN under `--lead` 3 dB; it cannot tell two sounds inside one long row apart). Writes `checks/vcheck.json` The report names the file it measured. |
| VP5, VP7: the hits of a sound lot; VP19, VP22, VP24a: the hits of a film | `hitcheck.py <season_id> <lot>`; `hitcheck.py <content_id> [--sound-only]` | Is each hit there **on a phone**, over what plays at that second: clear, there, faint or lost. A lot's hits over the beds its list names (`build/<lot>/hits.py`; `accept.py build` asks for it); a film's in its mix, row by row, each on the sound the sound script says is the row's (`# S12` behind the sound), at the second the picture gives (`checks/hits.json`), and which hits the finish pulls down for a few high points (`m.rounded` of the sound library keeps them). `hearlib.py` is the ear (a library) |
| VP14 to VP18, VP24a: every picture | `filmcheck.py <content_id> [--frames <folder>]`; `filmcheck.py --brand <id> --loop <name> --out <folder>` | Looks at every picture of a film, finished or only drawn, or of a builder's loop, and lays it out in `checks/filmcheck/`. **First what the scene itself finds odd** (`first-<n>.jpg`: GONE a thing that lay there, HAND a thing that is in another hand and elsewhere, EDGE a strip of a figure at a side, BLOW and MISS a blow of which no picture shows the touch), then the two sides of every cut (`cuts-<n>.jpg`), then what is sudden: a thing that is there or gone or elsewhere from one picture to the next, with the function of the kit that made it, a place that changes while nothing moves there (`rows-<n>.jpg`), and every fast move as five pictures (`moves-<n>.jpg`). It judges nothing: a cut or a strike of lightning is meant |
| VP15, VP17: does every word do something? | `wordcheck.py <content_id>` | Takes each word of a film's own calls out once, and gives it another value, without painting: a word that changes no picture is named, with its line (`checks/words.json`). A drawing takes any word in silence, and what was asked for is simply not there. ERROR is a number as a word; NOTHING is answered by a look at the picture |
| VP16, VP24a: can one see him? | `seecheck.py <content_id> [--at 12.5,#300]` | In every shot: how large he is against the staging sheet, what covers his face, how much of his outline stands off the ground behind him (the colours on both sides are compared, not the ink line between them: a pale thing on a pale ground is named, and only the eye says whether its dark line carries it); whether the outline of the cast's other characters stands off, and how large each thing is that a claim wants seen (`checks/seen.json`). SMALL, COVERED, MELTS and TINY are questions, answered by the director or in the review |
| VP24a `review_film`, VP24b `polish` | `review.py <content_id> [--make \| --close … \| --check \| --again]`; `… --seen pass\|revise --by <who> --note "…"` | **The review of a finished video** (`plan/production/review-recipe.md`): runs the searches above, makes the sheets to look at, drafts `<piece>/review.md` with a place for every answer, says what is not answered, compares the mended film with the one that was looked at, and writes the verdict on the record of that very file. `accept.py piece` asks for its pass |
| VP25 `deliver` | `storypack.py <season_id> --videos`; `index.py <season_id>` | The owner's video list (each video's path in the output, as the owner opens it, its length, loudness, the maker's listening notes; an episode the script's revision dropped is named and left out); the episode index |

| VP30 `log_tool_limit` | `toollimit.py from-report <content_id>` \| `from-report <season_id> <lot>` \| `add …` \| `list` \| `set <TL-n> fixed\|accepted --note …` | **The register of tool limits** (`plan/tool-limits.md`; rule 7): every case where a program, the engine, a template or a rule could not do or measure something, or refused something that was right, and what the agent did instead. It reads the "Tool limits" tables of a maker's or a builder's report. A row is known by its words, not by its number; `--new 4,7` adds rows that only look like old ones. Only this program writes the register. `accept.py build` and `accept.py piece` refuse a report whose limits are not logged |
| VP31 `waive_check` | `waive.py <content_id> claims\|cues\|video --limit <TL-n> --by producer --why "…"`; `waive.py <storyboard_id> storyboard --codes B3,C2:R4 --limit … `; `--dry-run` | **The sign-off on a check that a tool limit makes fail:** a record on the check's report (or on the storyboard), tied to that one result and naming the limit. `--why` is a sentence that names what was looked at (a file of the piece, a second, a beat's frame) and what is there; `--dry-run` checks everything and records nothing. `accept.py piece` and `accept.py storyboard` then count the errors as settled and say so. Never signed off: `sbcheck.py` H1, H2, S4, L1, L2; a missing report; a report of another file; a limit that is `fixed` |

**`render.py <flags>` is the one door to the engine** for a person or an agent (`render.py --check-machine`: is everything
here that it needs? A computer with a way of its own to the graphics card: runbook §1. `render.py --left-open`: did a render leave its browser open?). A film (`--frames`) is drawn from a copy of the kit made when it starts: a hand-in while it runs does not
come into it. After a change of the scene or the kit only the pictures that it makes others are drawn again (each has a number made of
all that is painted in it, `src/anim/src/prints.js`; `--whole` draws all). `renderlib.py` (the same door for the programs; a second engine is a second runner there; and
`renderlib.value("--brand=<id>", "<words of the kit>")` gives a program, for example a sound script, a value of the kit; and it gives each render its place at the graphics card: 14 pages at once on the whole computer, the others wait in line; the long jobs in the background, a hand-in, the old frames or a film, have a line of their own and leave four in ten places to the single pictures) and
`kitlib.py` (the kit of a season: the one place that finds a drawing file) are libraries. `storypack.py <season_id>` without
`--videos` is the story pack of an older season (first flow, process v2); a season made from a movie script has
none: the owner reads the script itself.

**Where the Story writer's programs are:** `src/story/` (`storycheck.py`, `approve.py`, `elements.py`,
`lockscript.py`).
