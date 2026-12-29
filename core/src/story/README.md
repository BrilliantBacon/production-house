# src/story: the Story writer's programs

The functions of the Story writer that a program runs (`plan/story/story-writer.md` §2). They read and write only
the Story writer's pages (`components/stories/…`) and the story canon (`components/brands/<brand>/elements.md`).
They import `src/common/` and nothing from `src/prod/`.

**Their inputs come from the order page** (`input/<id>.md`, read through `src/common/orderlib.py`): only its
shared inputs and the Story writer's own. They never open a style sheet, a kit, an engine card or a page under `content/`.

| Program | Function | What it does |
|---|---|---|
| `packlib.py` | (read by SW6 and SW12) | The format packs (`plan/story/packs/<format>.md`): reads a pack's header, checks it whole (`check_pack`: one plain finding for a half-written pack), and runs its rules of the beats, each one of 14 general rule types. Run alone, it lists the packs and checks each. **No program here names a format, or types a name that is a pack's own:** what a format's pages look like is its pack's; the few names every format shares are the core (`CORE` there, `CORE_FIELDS` in `scriptlib.py`) |
| `storycheck.py <story_id \| season_id> [--brief \| --outline \| --script \| --outlines]` | SW6 `check_story` | Checks one page by program: a brief, a story plan, a season plan, an outline (SW15's page; only a format whose pack has one), a script draft (an older season: its outlines). Counts what can be counted; the reader judges the rest. "Approved" is one rule (`elements.is_approved`): a page under `components/stories/` only by its pass record. |
| `changes.py <story_id \| season_id> [--script \| --outline] [--since <commit>]` | SW8, SW9 (rule 6b) | What a rewrite changed in the words of a page, against the page as it was committed last: beats are known by their words, so the shifted numbers and seconds are left out. It judges nothing. |
| `approve.py <story_id \| season_id> [--outline \| --script] --by producer` | SW10 `approve` | Runs the check, looks for the reader's coverage (or its notes check), and writes a pass record with the page's content hash (and the hashes of the brief, of the order's obeyed inputs and of the pages above it: the season plan, the outline). `--no-coverage` never stands against the reader's "revise", said in a coverage or in a notes check. The reader's file must name this page, this draft and this content (its hash). `--no-coverage` only for a revision of an approved page, and never against a reader's "revise" (`next_step()` says which function is owed; `src/pipeline.py` shows it). The record keeps the hash of the brief the page was approved against. `--by` is the producer. |
| `elements.py list \| add <story_id> \| plan <season_id> [--script] \| set <id> <state>` | SW11 `update_canon` | The story canon: an approved page's new elements and changes. An element a page added follows that page when the page is revised and approved again; a row another page changed since is left as it is. States: `idea`, `used`, `retired`. `set` is the change by hand: it needs `--why` and leaves a record. |
| `lockscript.py <season_id> [--note …] [--request …]` | SW12 `lock_script` | Writes the movie script (`script.md`) from the approved draft, the plan, the story plan and the canon (its header also names the outline the draft was made from); the next revision letter when the draft changed. Run on a locked script that was edited by hand, it writes the file again only when the result is exactly what the lock wrote (restored); otherwise it refuses and names `git checkout`. It never builds a revision on a changed file. |

Shared with production, in `src/common/`: `scriptlib.py` (the one reader of a movie script), `records.py` (the pass
records), `header.py`, `prodlib.py`.
