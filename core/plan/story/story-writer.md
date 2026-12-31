<!-- Working rules: the Story writer, one of the two main modules: the class, its functions, its files and the producer's steps. v2.4. -->

# The Story writer: the class and its functions

> **Who reads it:** the producer (`plan/production/producer.md`), who runs every function. The writer and the story reviewer get what they need from their agent files (`writer`, `reader`) and from the brief of each call.
>
> **The crew** (`plan/production/producer.md` §1c): **one writer** writes every page of a story and all its seasons, and **one story reviewer** reads them all; both are resumed, never started anew for the next page. Only the finished script draft is read by somebody who has seen nothing of the story: **the cold reader.** Where this page says "the reader", it is the story reviewer, and for the script draft the cold reader.
>
> **What this file is:** the functions, their inputs and outputs, the files and the steps. The craft (what a good page holds, the questions it must pass) is in `story-process.md`; the reader's sheet is `coverage-sheet.md`.
>
> **The other module** is Video production (`plan/production/video-production.md`). Improve one module at a time: a change here does not touch a rule, a tool or an agent of the other.

## 1. The class in one picture
```
class StoryWriter
  input:   the order page, input/<id>.md: 18 inputs, each by name and version
             15 shared (Video production gets the same ones)      3 of its own (the brief, the canon, the last review)
           the main character is one of them: the order names its character page, which is made from input/character.md
  output:  the movie script of a season: one locked file, with a revision letter
           (and the story canon: what each invented thing is, its rule, its limit)

  a story:    write_brief → pitch → write_story_plan → [check → cover → rewrite → check_notes → approve] → update_canon
  a season:   write_brief → plan_season              → [check → cover → rewrite → check_notes → approve] → update_canon
                          → outline_episode          → [check → cover → rewrite → check_notes → approve]      (only a format whose pack has an outline)
                          → write_script             → [check → cover → rewrite → check_notes → approve] → update_canon
                          → lock_script  ⇒  THE MOVIE SCRIPT  ⇒  Video production
  later:      revise_script (answers a request from production) · story_notes (the lessons)
```
- **The script is locked first; everything after the lock is production** (a film studio's order).
- **One list of functions for every format.** A format's pack says which it uses. The short's pack does not use `outline_episode`: its outline and its script are one page (`write_script`). The long's pack uses it: the gags of every episode are written and read before any beat is timed, and the script is held to them.
- **The owner reviews the final product:** the movie script, then the videos. No function waits for the owner; the owner can read any page at any time.

### The format is a parameter; its value is a pack
- **The parameter is the format.** It is on the order page (input 2, the episode plan). Nothing else about a format is an input.
- **Its value is a pack:** `plan/story/packs/<format>.md`, one rule page per format, a page of the core like every rule page here. Its JSON header is read by the programs (`src/story/packlib.py`); its text says the same in plain words.

| The pack holds | Read by |
|---|---|
| `"story_plan"`, `"season_plan"`: each page's template, its sections, its tables and their columns, how many rules, ideas, spares, and what must vary between neighbours. A season plan may have a stock of ideas its episodes are chosen from (`"ideas"`), or none (a chain of episodes); it may have a table of setups and payoffs (`"setups"`) | SW6 `check_story` |
| `"outline"` (only a format that outlines an episode before its script): its template, the fields of an episode, the table of steps and how many of them a minute of the episode takes | SW6 `check_story`; the main program (the outline's row) |
| `"script"`: the fields of an episode, the kinds of beat, **the rules of the beats** (a list; each rule is one of the general rule types of `packlib.py`), the `"pace"` numbers those rules use, the words a tag may be (`"tags"`), and the kinds of beat that close a step of the outline (`"step_kinds"`) | SW6 `check_story` |
| `"lock"`: the blocks of the two plans whose sections the movie script copies (the show, its rules, the season's line) | SW12 `lock_script` |
| `"pages"`: where the craft and the review questions of this format are, and whether it uses `outline_episode` | the producer, for the briefs (§6) |

- **A page a pack does not hold is not built for that format:** the programs say "not built yet" and stop. `python3 src/story/packlib.py` lists the packs and what each has.
- **To change a rule of a format, change its pack** (a number, a rule taken out or added, a heading, a column, a field of its own), with a test, in an update of the core. The numbers a single season may change are the pack's `"pace"` numbers, through the season brief, as before.
- **A name stands once.** A name a pack holds is read from the pack; no program types it (two tests hold it: one reads the programs, one gives every such name another name and expects the same findings and a working lock).
- **The core is the same for every format, and it is not a pack's to change:** a story plan's sections "The seasons" (columns "No", "New") and "The new elements"; an episode's fields "In one line", "The story", "Elements", "He moves", "Texts", "Sounds", "Tags" (both modules read them by name); four or five seasons; the three pitches; the links `so`, `but`, `then`; the columns of a beat; the four tags by name (`hook_type`, `gag_type`, `topic`, `ending`: the words a tag may be are the pack's); the size of a page; the movie script's own headings. A pack that leaves a core name out is refused.
- **A pack is checked whole when it is loaded** (`packlib.check_pack`): a missing key, a key nothing reads, a kind no list has, a number name no `"pace"` has, a rule that measures from a kind no rule before it makes sure of. Each is one plain finding (`ERROR pack`), and nothing is checked with a half-read pack. A broken pack of another format does not stop this format's work.
- **A rule no rule type can say** gets a new general rule type in `packlib.py`, with a test. A line for one format is never written into a program: a test of the core fails on it.
- **The movie script's core is the same for every format:** the header, the show, the cast, the episodes (a table of fields, a table of beats: start, end, what happens, link, kind), the revisions. Which fields and which kinds are the pack's.

### The inputs, exactly
The module reads what the order names, its own rule pages, and nothing else. **`python3 src/order.py files <id> --part story`** lists the files.

| What the story does with it | Inputs |
|---|---|
| **obey** (a check may fail on it; when one changes, the pages are approved again) | the episode plan, the platforms, the audience, the tone, the language, **the setting**, the characters, the voice, the fixed rules, the product ("none": rule F1); the brief; the canon |
| **know** (it is told, so that it writes better; nothing fails on it) | the purpose, the characters' looks, **the look card**, the music, the references; the last review |
| **not given** | the style sheet, the kit, the engine, the file numbers, and what today's drawings can't do |

- **The main character is an input; the module has none of its own.** Whoever asks for the series says who it is on `input/character.md`. The first set-up makes the character page of it, once (`plan/operating-new-series.md` §2), and every order names that page twice: as `characters` (who the character is and how it behaves: obeyed) and as `character_looks` (known). **In the cast of every script its name is the very same as on that page** (`"main_character"` in its header): by that name the programs of Video production know which one of the cast it is.
- **One series, one canon.** A series is one character (a brand code, `<code>`) with its stories and its seasons. The canon the order names is this series' own: the character's page and canon (`components/brands/<brand>/`) and its own story plans and scripts (`components/stories/<brand>-…/`). The order check refuses a page of another series (`src/common/orderlib.py`), and the `writer` and the `reader` never read one, not even as an example. Two series share the theme, the format, the platform fits, the look card and the fixed rules, and nothing else. The first order of a new series is its story's order (`python3 src/order.py new <brand>-short1`, drafted from the starting order, which holds only those shared inputs): `plan/operating-new-series.md`.
- **The setting and the look are two things.** "It is 1990" is the setting: the writer obeys it (no smartphone). "It looks like a 1990 cartoon" is the look: the writer is told it, and the picture is production's.
- **The script's header carries the shared inputs** it was written with (`"inputs"`). Video production compares them with the order when it receives the script, and stops if an obeyed one differs.

## 2. The functions
Each function has a named input, one named output that a program can check, and nothing hidden. A function is not an agent run: one run may do two functions, and a program or the producer does most.

| # | Function | Input | Output | Who runs it |
|---|---|---|---|---|
| SW1 | `write_brief` | **the order page**; the owner's words; for a season: the approved story plan and the last review | `brief.md` (of the story, or of the season): the words that go with the order | the producer, from a template |
| SW2 | `pitch` | the story brief | `pitches.md`: three pitches | the writer |
| SW3 | `write_story_plan` | the story brief, the pitches | `story.md`, draft 1 | the writer (the same run as SW2) |
| SW4 | `plan_season` | the season brief, the approved story plan, the canon | `<season_id>/plan.md`, draft 1 | the writer |
| SW5 | `write_script` | the season brief, the approved season plan, the approved outline (a format that has one), the story plan's engine and rules, the canon | `<season_id>/script-draft.md`, draft 1 | the writer (resumed: it holds the plan) |
| SW6 | `check_story` | one page | findings, 0 errors to pass | a program: `storycheck.py` |
| SW7 | `cover` | one page, its direct input, the coverage sheet | `<page>-coverage.md`: a verdict and numbered notes; its header names the page, the draft and the page's content hash | the reader: the story reviewer, the same one for every page of the story; for the script draft the cold reader |
| SW8 | `rewrite` | the page, the coverage | the page, next draft, with "## Changes" answering the notes by number | the writer (resumed), once |
| SW9 | `check_notes` | the coverage, the page's "## Changes" and its changed parts | `<page>-notes-check.md`: each `must` note closed or open | whoever wrote the coverage (resumed) |
| SW10 | `approve` | the page; the results of SW6, SW7 and SW9 | a pass record in `records.jsonl` | the producer, with `approve.py` (it approves only the text the reader read: the reader's file must name this page, this draft and this content) |
| SW11 | `update_canon` | an approved page | rows of the story canon, `elements.md` | a program: `elements.py` (`add`, `plan`; a change by hand, `set`, needs `--why` and leaves a record) |
| SW12 | `lock_script` | the approved script draft, the season plan, the outline (when the draft was made from one), the story plan, the canon, the order | `<season_id>/script.md`: **the movie script**, revision A | a program: `lockscript.py` |
| SW13 | `revise_script` | a script revision request from Video production; the script draft | the script draft, next draft; then SW6, SW10, SW12 give revision B | the writer; or the producer, for a change that only makes a fact exact |
| SW14 | `story_notes` | the owner's notes on the story; each review's three numbers | lines in `plan/lessons-story.md` | the producer |
| SW15 | `outline_episode` | the season brief, the approved season plan, the story plan's rules, the canon | `<season_id>/outline.md`, draft 1: every episode's want, obstacle and end, and its steps in order (the long's: its gags, the payoff first) | the writer (resumed: it holds the plan). **Only a format whose pack has an outline;** it runs between SW4 and SW5 (it is numbered last so that the older records keep their names) |

**The checks and approvals of a page** (SW6 → SW7 → SW8 → SW9 → SW10) are the same five functions for the story plan, the season plan, the outline and the script draft. A page that passes its coverage at draft 1 skips SW8 and SW9.

## 3. The files
Everything is under `components/stories/<story_id>/`. One function writes each file; nobody else changes it.

| File | Written by | What it is |
|---|---|---|
| `brief.md` | SW1 | the words that go with the story's order page (`input/<story_id>.md`): the idea, copied from that page word for word; the format's job; what is free |
| `pitches.md` | SW2 | three pitches; the reader ranks all three |
| `story.md` | SW3 (SW8 for the next draft) | the story plan: as many seasons as its order says (a series: 4 or 5; one film alone: 1) |
| `story-coverage.md`, `story-notes-check.md` | SW7, SW9 | the reader's pages about the story plan |
| `records.jsonl` | SW10 | the pass records of this folder's pages |
| `<season_id>/brief.md` | SW1 | the words that go with the season's order page (`input/<season_id>.md`): the idea, copied from that page word for word; the season's job, the last review, what is free. **No number of the order is repeated here**; only the pace block is the brief's own |
| `<season_id>/plan.md` | SW4 (SW8) | the season plan |
| `<season_id>/plan-coverage.md`, `plan-notes-check.md` | SW7, SW9 | the reader's pages about the plan |
| `<season_id>/outline.md` | SW15 (SW8) | only a format with an outline: every episode's steps, before any beat is timed. One page for the season, one gate |
| `<season_id>/outline-coverage.md`, `outline-notes-check.md` | SW7, SW9 | the reader's pages about the outline |
| `<season_id>/script-draft.md` | SW5 (SW8, SW13) | the writer's page of the script: every episode, beat by beat |
| `<season_id>/script-coverage.md`, `script-notes-check.md` | SW7, SW9 | the reader's pages about the script draft |
| `<season_id>/script.md` | SW12 | **the movie script**: written whole by the program; the only page Video production reads |
| `<season_id>/owner-notes.md` | the producer | the owner's words on this season's story, word for word, with the date |
| `<season_id>/records.jsonl` | SW10, SW12 | the pass records of the season's pages |

- **The story canon:** `components/brands/<brand>/elements.md` (SW11). What is drawn is not here: that is Video production's asset register.
- **The lessons of the class:** `plan/lessons-story.md` (SW14), in the project.
- **The templates:** `plan/story/`: `brief-story-template.md`, `brief-season-template.md`, `pitches-template.md`, and the format's own, which its pack names (`"template"` under each page): today `story-plan-long-template.md`, `season-plan-long-template.md`, `outline-long-template.md`, `script-long-template.md`; `story-plan-short-template.md`, `season-plan-short-template.md`, `script-short-template.md`.
- **The packs:** `plan/story/packs/<format>.md` (§1).
- **The programs:** `src/story/` (`README.md` there). They share `src/common/` with production and import nothing from `src/prod/`.

## 4. The rules of every function
1. **One job, one output file.** The brief is an input file, not a section of the output.
2. **The header says what the page was made from** (`made_by`, `made_from`), and its draft number. A process-3 page has no `status`.
3. **Nobody types a status.** A page is approved when `approve.py` has written a pass record that carries the page's content hash. Change one word afterwards and the approval no longer counts: the page is checked and approved again. This holds for every page under `components/stories/`, whatever its header says: a typed `"status": "approved"` approves nothing, and a header that calls the page an older one (`"process": 2`) switches no check off.
3a. **A page is approved against the pages above it, as they were.** The approval record of an outline keeps the hash of its season plan; that of a script draft keeps the hash of its season plan and of its outline. When a page above changes and is approved again, the page below was not read against it: the script's check says so of the outline, the main program's view shows the page as stale and names the approval that is owed, and the lock refuses the draft, until the producer has read the page against the changed one and approved it again (`--note "<what changed>"`), or the writer has revised it. A page above that is gone comes back from git first: a page of a season is never deleted.
4. **Only its own function changes an output.** The producer does not correct a writer's page by hand, not even one word: a fault goes back as a note, and the writer writes the next draft. The locked script is written only by `lockscript.py` and changed only by a revision (§5c): every tool reads it through `src/common/scriptlib.py`, which counts it as locked only while the lock's record is on the file as it is. A script that was edited by hand is brought back: `lockscript.py <season>` writes it again only when the result is exactly the file the lock wrote; when the header or the revision notes were changed too, it refuses, and the file comes back from git (`git checkout -- <the script>`). A new revision is never built on a changed file.
5. **The program runs before any reader.** A reader's attention is never spent on what can be counted.
6. **One coverage, one rewrite, one notes check.** If a `must` note is still open after that, the producer decides, on the record (`approve.py --accept-open "<why>"`), or changes the brief, or goes back one level. `--no-coverage "<why>"` is only for a revision of a page that was approved before (§5c): never for a first draft, and never against the reader's "revise" (on this draft, or on any draft the reader read after the last approval: a higher draft number does not clear it, only the reader's notes check does). `python3 src/pipeline.py <id>` names the function that is next (the reader, the rewrite, the notes check, the producer's decision, the approval), and it asks `approve.py` itself, so it never names an approval the program would refuse (also when an approval is owed again because the brief or a page above changed: a page last approved without the reader, or with an open note accepted, is approved again the same way).
6b. **A rewrite is seen by git, not only by its own "## Changes".** Before a rewrite (SW8, a revision, a mend after a notes check) the producer commits the page in the series' git; after it, `python3 src/story/changes.py <id> [--script | --outline]` shows what changed in its words (git's own comparison of a long page is nearly all shifted beat numbers and seconds). A changed part that "## Changes" does not name is named to the reader with the notes check. The writer mends the page itself, in place: a mend made in the page and not in a working copy comes back undone when the page is built again from that copy.
6a. **The pace numbers are the producer's.** They live in the format's pack (`plan/story/packs/<format>.md`, under `"pace"`); a season may change them only with a `"pace"` block in its brief. A script draft that carries its own `"pace"` block is an error. **A new season is measured against the last one:** from the second season of a story on, the brief's own check counts how fast the last locked season went (in its slowest episode, from its script) and warns for every pace number that lets the new season go more than a tenth slower. The producer takes the number it names into the brief, or writes there why this season goes slower. The format's own numbers are only where a first season starts. **A `"pace"` block that is wrong is one plain finding** (`ERROR pace`): a name the pack does not have (the finding names the nearest real one), a value no rule could use. It is said at the brief's own check (`storycheck.py <season> --brief`), before the season plan is written, and again at the script's check. The brief and the order are the producer's files: the approval record of a page keeps the brief's hash and a hash of the order's obeyed inputs. When one of them changed after the season plan was approved, the script check is an error until the producer approves the plan again (`approve.py <season> --by producer --note "<what changed>"`), or sends it back to the writer. An input the story is only told (the look card, the music) changes nothing. The writer and the reader never edit a brief or an order.
7. **No function names a brand, a show or an element.** Those come from the order, the brief and the canon.
8. **No limits on the story:** the writer never drops an idea because it is not drawn yet. It never reads the asset register or the kit. **A limit in the canon is a limit of the thing in the story** ("it holds three cups and no more"), never of its picture ("drawn from its left side only"): the checks warn about the second kind.
9. **Nothing is read that the order does not name.** An input that is missing from the order is put on the order first.

## 5. The producer's steps
`<story>` = the story ID (`<code>-short1`); `<season>` = the season ID (`<code>-s03`). Every command runs from the series' project folder.

### 5a. A new story plan
| Step | Function | Do |
|---|---|---|
| A0 | the main program | The story's order page: `python3 src/order.py new <story> --from <the last order of this series>` (a new series' first story: `python3 src/order.py new <story>`, drafted from the starting order), fill it in, `python3 src/order.py check <story>` (`producer.md` §1b). |
| A1 | SW1 | Copy `brief-story-template.md` to `components/stories/<story>/brief.md` and write it. `python3 src/story/storycheck.py <story> --brief` prints no ERROR. |
| A2 | — | Copy `pitches-template.md` to `pitches.md` and the format's story-plan template (its pack names it) to `story.md`; fill in the IDs in the headers. |
| A3 | SW2, SW3 | The writer's first call: the pitches, then the plan of the strongest. The writer runs `storycheck.py <story>` itself until it prints no ERROR. |
| A4 | SW6 | `python3 src/story/storycheck.py <story>`: no ERROR. |
| A5 | SW7 | The story reviewer's first call: `story-coverage.md`. |
| A6 | SW8, SW9 | Only when the verdict is `revise`: resume the writer (draft 2, with "## Changes"), run SW6 again, then resume the story reviewer (`story-notes-check.md`). |
| A7 | SW10 | Read the page once. `python3 src/story/approve.py <story> --by producer`. |
| A8 | SW11 | `python3 src/story/elements.py add <story>`: the new elements enter the canon as `idea`. |

### 5b. A season: from the order to the locked script
| Step | Function | Do |
|---|---|---|
| B0 | the main program | The season's order page: `python3 src/order.py new <season> --from <the last season of this story>` (its first season: `--from <the story>`), fill it in, `python3 src/order.py check <season>`: no ERROR (`producer.md` §1b). |
| B1 | SW1 | Copy `brief-season-template.md` to `components/stories/<story>/<season>/brief.md`; write it. The numbers stay on the order page. `python3 src/story/storycheck.py <season> --brief` (it checks the order's story part too): no ERROR, and each "pace" warning answered (rule 6a: no slower than the last season without a reason). |
| B2 | — | Copy the format's season-plan template (its pack names it; the short's: `season-plan-short-template.md`) to `<season>/plan.md`; fill in the IDs. |
| B3 | SW4 | Resume the writer (they hold the story plan; nobody to resume: a new one, `producer.md` §1c, rule 1): the season plan. The writer runs `storycheck.py <season>` itself. |
| B4 | SW6 | `python3 src/story/storycheck.py <season>`: no ERROR. |
| B5 | SW7 | Resume the story reviewer: `plan-coverage.md`. |
| B6 | SW8, SW9 | Only on `revise`: resume the writer, run SW6, resume the story reviewer (`plan-notes-check.md`). |
| B7 | SW10 | Read the plan once. `python3 src/story/approve.py <season> --by producer`. |
| B8 | SW11 | `python3 src/story/elements.py plan <season>`: the plan's element changes enter the canon; its new things become `used`. |
| B8a–B8e | SW15, SW6–SW10 | **Only a format whose pack has an outline** (`python3 src/pipeline.py <season>` shows the row "SW15 outline_episode" for it and names the template). Copy the outline template to `<season>/outline.md`; fill in the IDs. Resume the writer: the outline (the writer runs `storycheck.py <season> --outline`). `python3 src/story/storycheck.py <season> --outline`: no ERROR. Resume the story reviewer: `outline-coverage.md`. Only on `revise`: resume the writer, check, resume the story reviewer (`outline-notes-check.md`). Read the outline once: **this is the cheapest place to stop a dull episode.** `python3 src/story/approve.py <season> --outline --by producer`. The outline adds no element (an element change is the plan's or the script's), so SW11 has nothing to do here. |
| B9 | — | Copy the format's script template (its pack names it; the short's: `script-short-template.md`) to `<season>/script-draft.md`; fill in the IDs and the title. |
| B10 | SW5 | Resume the writer: the script draft. The writer runs `storycheck.py <season> --script` itself. |
| B11 | SW6 | `python3 src/story/storycheck.py <season> --script`: no ERROR. Read its "pace" lines. With an outline: the draft's header names it under `"made_from"`, the outline is approved as it is, and a warning names an episode that pays off fewer steps than its outline has. |
| B12 | SW7 | **The cold reader:** `script-coverage.md`. A cold read matters most here, so this one has seen nothing of the story before. (Later seasons of the same story: another cold reader each time.) |
| B13 | SW8, SW9 | Only on `revise`: commit the draft first (rule 6b), resume the writer, run SW6, look at the diff, resume the cold reader (`script-notes-check.md`). |
| B14 | SW10 | Read the script draft once: this is the producer's one full read of the story. `python3 src/story/approve.py <season> --script --by producer`. |
| B15 | SW11 | `python3 src/story/elements.py plan <season> --script`: the last element changes enter the canon. The season's element list is frozen. |
| B16 | SW12 | `python3 src/story/lockscript.py <season>`: the movie script, revision A. |

**Then the script passes to Video production:** its first function is `python3 src/prod/seasonsetup.py <season>` (VP1 `receive_script`). A format Video production has no storyboard rules for stops here: the view shows VP1 as `waits`, and `seasonsetup.py` refuses the script.

**A long page and the writer's output limit.** A long season's script draft is many times a short one's. The writer writes it one episode per edit and checks after each; when one run cannot finish the page, the producer resumes the writer for the next episodes. It is still one page, one coverage and one approval.

### 5b-1. Back one level (before the lock)
Rule 6 gives the producer three ways when a reader's `must` note cannot be closed on its own page. This is the third: **the note can only be answered by changing an approved page above** (the outline's note by the season plan; the script's note by the outline or the season plan). A writers' room does the same: the outline stage sends a note up, and the season document is changed before the outline is written again.
1. **The producer says so on the run log** (which note, which page above), and resumes the writer **for the page above only**: a new draft of it (the draft number goes up by 1; its "## Changes" gets a part that names the lower page's coverage and its note). The lower page is not touched yet: its check fails while the page above is not approved.
2. **SW6:** `storycheck.py` on the page above.
3. **SW9:** a changed story goes to that page's own reader first, resumed. It reads the new part of "## Changes" and the parts it names, says of each of its `must` notes whether it is still closed, and looks for new faults in the changed parts only. Its file replaces its earlier notes check (git keeps the earlier one). If it says "revise", the writer mends and the reader checks again: only the reader's check clears its "revise" (rule 6), here too.
4. **SW10, SW11:** `approve.py` (the plain approval: the reader read this draft), then `elements.py plan <season>` again. An element the page itself added follows the page; a row another page changed since (the script after the plan, or a change by hand) is left as it is: it is the later page's.
5. **Then the lower page's one rewrite (SW8)** against the page above as it is now, and its notes check (SW9). A page below that was approved already is shown as stale (rule 3a).

**The same way, before the season's brief, when the user's idea is not what the story plan has for this season** (`producer.md` §1b): the page above is then the story plan, and the idea on the order stands in the place of the note. The writer gives the season's row the idea (its title, what it opens, its new things; a thing that no season brings any more goes to a later row, or out), the story reviewer reads the changed rows, then `approve.py <story> --by producer` and `elements.py add <story>`. The seasons that are finished stay as they are. (A story plan of the older form gets the class's form with it: the story's order page, and its brief and its pitches in files of their own.)

`python3 src/pipeline.py <season>` names each of these steps in turn. Only a small change with no change of the story, read by the producer, is approved with `--no-coverage`.

### 5c. A revision after the lock
Video production may not change the story. When a beat cannot be staged as written, or a fact is missing, it files a request: `content/<season>/requests/script-r<n>.md` (VP28).
1. **SW13:** the writer (resumed) changes `script-draft.md`: the draft number goes up by 1, and "## Changes" gets a line that names the request. Every change is the writer's, a small one too (a missing prop, what a thing looks like): a short call. The producer does not edit the draft (rule 4).
2. **SW6:** `storycheck.py <season> --script`.
3. **SW10:** `approve.py <season> --script --by producer --no-coverage "<why>"` when the producer read the changed episodes (the program allows it because the page was approved before, and the record says so); a changed story (a beat, a twist, the order) goes to the reader first.
4. **SW11** if an element changed: `elements.py plan <season> --script`.
5. **SW12:** `python3 src/story/lockscript.py <season> --note "<what changed, and why>" --request content/<season>/requests/script-r<n>.md`: the next revision letter, with the changed episodes named in the revision notes. Video production reads those notes: only the storyboards of the changed episodes go back (a change of the show's rules counts for every episode, a changed row of the cast for the episodes that name it); `video-production.md` §5d has its steps.

### 5d. After the owner's story review
1. Copy the owner's words, with the date, into `components/stories/<story>/<season>/owner-notes.md`, word for word.
2. A FIX to an episode's story is a revision (§5c). A DROP removes the episode in the next revision.
3. **SW14:** write what the notes teach into `plan/lessons-story.md`: the lesson, the function it belongs to, and the change it asks for (a rule, a question, a number). A change that holds for every series is also a row in `plan/core-bugs.md`: it is made in the next update of the core, one module at a time.

## 6. What the producer tells each agent
A brief for an agent call is short and names files; it never retypes them. It starts with the series' project folder. **The sections of the craft page a brief names are the format's:** its pack says where they are (`"pages"`), and the brief names them by number, so an agent never has to know a format by name. **For the writer,** the files are those of `python3 src/order.py files <id> --part story`, plus the page of the call. **For the reader, the brief names the page and the sheet, and nothing else:** the order's list is the writer's (it holds the look card, which a reader never opens, and the brief, of which the story reviewer reads one part); what a reader may open after its cold read is in `coverage-sheet.md` §1.

| Call | The message names |
|---|---|
| writer, SW2 + SW3 | the function names; `brief.md`, `pitches.md`, `story.md`; the sections of `story-process.md` for the format's step 1, §8 and §9; the order's files (the brand, the canon, the theme, the setting, the look card, `components/rules.md` §1) |
| writer, SW4 | `<season>/brief.md`, `<season>/plan.md`; `story-process.md` (the format's step 2, §8); the order's files (the story plan, the earlier scripts, the canon, the brand, the setting, the look card, the rules) |
| writer, SW15 | `<season>/outline.md`, the approved plan; `story-process.md` (the format's outline step: its number is in the pack, `"pages"`) |
| writer, SW5 | `<season>/script-draft.md`, the approved plan and, with an outline, the approved `outline.md`; `story-process.md` (the format's script step) |
| writer, SW8 | the coverage file; "one rewrite; answer every `must` note by its number under ## Changes; add 1 to the draft" |
| reader, SW7 | the one page to cover; `coverage-sheet.md`; nothing else (the sheet says what else to read, after the cold read) |
| reader, SW9 | "check your own notes": the page's "## Changes" and the changed parts only |

Every agent call passes the model and the effort that the agent file names.

## 7. Each review is measured
After every reader run, add a line to the run log: **its tokens, what it caught** (the `must` notes that were real and were fixed), **and what it missed** (a story fault found later: by the producer, by production's requests, or by the owner). A review that catches nothing for two seasons is merged or cut; a fault found late moves its question earlier or into the program.

## 8. What the Story writer never does
- It never reads or writes a production page: no storyboard, no build list, no asset register, no piece.
- It never reads the style sheet, the kit card or the kit's manual: what our drawings can't do yet is no limit on a story.
- It never says how to show a beat: no camera, no positions, no drawing names, no build sizes.
- It never decides what is built or what it costs: production's breakdown does, from the locked script.

## 9. Not built yet
- **What Video production cannot make yet of a long season** is listed in `plan/production/storyboard-long.md` §9.
- **A long season is one page at each step** (one plan, one outline, one script draft, each read at one gate). A draft split by episode, each with its own gate, is not built; the writer writes the page in steps and may be resumed.
- **The long's numbers are starting numbers** (`plan/story/packs/long.md`, "What is not known"): they come from research, not from a season somebody watched. A season tunes them through its brief first.
- **Outside this module, five programs still name the two formats** in an ID pattern or a list (`src/order.py`, `src/pipeline.py`, `src/common/projectlib.py`, `src/common/header.py`, `src/common/prodlib.py`): a third format would have to be written into them.
- **Three names of the core carry the short's words:** the tag key `gag_type`, the movie script's heading "The rules of the show" (a long story's rules of the world stand under it), and the field name "He moves". They are in the movie script, which Video production reads by those names for every format: a rename is a change of the script's core, for both modules at once. (The words a tag may be are the pack's.)
- **`src/common/scriptlib.py` still holds one list of tag words** (`TAG_VALUES`, the short's) for Video production's programs; the Story writer does not read it. A season's words are that list plus every word its locked script uses.
- `pipeline.py`'s part for this class is a status view only (`python3 src/pipeline.py <season>`); it does not write the briefs.
