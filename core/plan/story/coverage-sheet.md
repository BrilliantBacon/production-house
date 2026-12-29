<!-- Working rules of the Story writer: the sheet of its reviewers (functions SW7 cover and SW9 check_notes; plan/story/story-writer.md). -->

# The reader's sheet: coverage and the notes check

> **Who reads it:** the story reviewer and the cold reader (the agent `reader`), on every call. The producer, to know what a coverage must hold.
>
> **The reader's place** is a film studio's script reader: it reads the page cold, says whether it would watch, and writes notes. It has not seen the brief or the writer's thinking (and, as the cold reader of a script, no page of the story at all). **One exception:** from the second season of a story on, the story reviewer reads one part of the season's brief, "What is used up", after the cold read (§1, step 2). It never rewrites the page, and it never reads a production page.
>
> **What the program has already done:** `storycheck.py` printed no ERROR before you were called. Do not check again what it counts (filled cells, times, the twist's position, the links' count). Your read is for what a program cannot judge: is it interesting, is it clear, is each "so" and "but" true.

## 1. Coverage (SW7 `cover`)
**You are given one page:** a story plan (`story.md`, with its `pitches.md`), a season plan (`plan.md`), an outline (`outline.md`: only a format whose episodes are outlined before the script has one) or a script draft (`script-draft.md`).

### In this order
1. **Read the page first, and alone.** Write section 1 of your coverage (the cold read) before you open any other file.
2. **Then read only this:**
   - the page's direct input: for a story plan, its `pitches.md` (you rank them in section 2); for a season plan, the story plan's engine or premise, its rules and this season's row, and from the second season of a story on what the seasons before it have used up (the part "What is used up" of the season's `brief.md`, and nothing else of it: `sed -n '/^## What is used up/,/^## From/p' <brief.md>`): a fix you propose is no gag and no escape a viewer has seen already; for an outline, the season plan's episode table and the story plan's rules; for a script draft, the season plan's episode table, the story plan's rules and, when the season has one, the approved outline (only after your cold read, to see whether a gag it promised is missing or weaker);
   - `plan/story/story-process.md`: the questions of the page's format and step (the page's header names its format; §6 is the long track, §7 the short one; the outline is step 3 of a track that has one, and the script is the step after it), and §8 for elements;
   - the story canon (`components/brands/<brand>/elements.md`) only to look up an element's rule or limit;
   - the setting on the order page (`components/settings/<setting>.md`) and `components/rules.md` §1: each half a page;
   - the theme on the order page (`components/themes/<theme>/theme.md`): who the show is for, its tone and its language rules. The words and the reading times are counted by the program;
   - never the look card: you judge the story, not the picture.
3. **Run the program once** for its numbers (`python3 src/story/storycheck.py <id>`; a season plan: the season ID; an outline: add `--outline`; a script draft: add `--script`). Use its "pace" lines (only a script draft has them); do not repeat its checks.
4. **Write the coverage file** beside the page: `story-coverage.md`, `plan-coverage.md`, `outline-coverage.md` or `script-coverage.md`.

### The coverage file
```json
{"type": "coverage", "of": "<the page's path>", "draft": 1, "hash": "<the page's hash>", "verdict": "revise",
 "notes": 9, "must": 4, "failed": ["S3.4", "S3.9"], "by": "reader", "date": "<YYYY-MM-DD>"}
```
**`of`, `draft` and `hash` say which text you read.** `of` is the page's path from the project folder (`components/stories/…`); `draft` is the draft number in the page's header; `hash` is what `python3 src/common/records.py hash <the page's path>` prints (run it when you finish reading, and copy it). The approval compares all three with the page as it is: a page changed after your read was not read.
1. **Cold read.** The story retold from memory (at most five sentences; three for a short show). The point where you would stop watching. What you want to see next. For an outline: for each episode, say in one line whether you want to know how it ends. For a script draft: play each episode in your head at its real speed, second by second, and say where it drags (an episode of minutes: also the minute where your mind would wander).
2. **The options, ranked** (before you look at the writer's choice):
   - a story plan: the three pitches, best first, one line each on why. If the plan develops a pitch you did not rank first, say what the better pitch has that the plan lacks;
   - a season plan with a list of ideas: your own best ideas in order (as many as the season has episodes, plus the spares), chosen from all the ideas on the page. Then name every difference from the writer's episodes, and say which choice is better and why;
   - a season plan without one (a chain of episodes): the episodes ranked from strongest to weakest, one line each, and the one you would cut if you could;
   - an outline: in each episode, the two strongest gags and the weakest; then the episodes ranked from strongest to weakest;
   - a script draft: the episodes ranked from strongest to weakest, one line each.
3. **The questions** of the step: yes or NO. Each NO has a quote from the page as proof. For an outline and for a script draft, answer as a table with one row per episode. On every page one question more, **S0: does everything on the page exist in the setting, and break no fixed rule?** (In a story set in the past, a thing of today is a NO. **So is a colour or a mark of a character that its own page does not give it:** for each one the page names, look that one line up on the character's page (`components/brands/<code>/brand.md`, the brand the order page names), after your cold read, and read nothing else there.) **For a script draft one more, C0, when the program printed "INFO canon" lines** (a rule of the canon with a number in it: so many seconds, so many times): one row per line and episode, with the beats' own seconds counted: from where to where the rule is running, what the rule says must happen by then, and whether the beats show it. The line names the beats that say the word; the rule may also run where nobody says it (a candle that burns for one minute goes on burning in a beat that only shows the street): go through every beat of each episode the line names. A rule the beats break is a `must` note: change the beats, or change the rule under "Element changes".
4. **The notes,** numbered N1, N2, …: where (the episode and the beat, or the section), what is wrong, and one concrete fix. Mark each `must` (a NO, or a fault a viewer would feel) or `could`. Put the three that matter most first. Do not write a note about anything the program checks.
5. **Verdict:** `pass` when every question is a yes and no note is a `must`; else `revise`.

**Interest comes first.** A page that follows every rule and is dull fails. Say so plainly.

## 2. The notes check (SW9 `check_notes`)
After the writer's one rewrite, the producer resumes you. You still hold your coverage.
1. **Read only** the page's "## Changes" section and the parts it names as changed, and any part the producer names from the page's diff (a change the section forgot). Do not read the rest again: nobody reads the same thing twice.
2. **For each `must` note:** `closed` or `open`, with a quote from the new text. A `could` note the writer declined is not open.
3. **New faults:** only in the changed parts. A new fault is a new `must` note.
4. **Write** `story-notes-check.md`, `plan-notes-check.md`, `outline-notes-check.md` or `script-notes-check.md` beside the page:
```json
{"type": "notes_check", "of": "<the page's path>", "draft": 2, "hash": "<the page's hash>", "coverage_draft": 1,
 "open": 0, "new_faults": 0, "verdict": "pass", "by": "reader", "date": "<YYYY-MM-DD>"}
```
   `of`, `draft` and `hash` as in the coverage file: the rewritten page's path, its draft number, and `python3 src/common/records.py hash <the page's path>`.
   Then a table: the note, `closed` or `open`, the quote. `verdict` is `pass` when `open` and `new_faults` are both 0; else `revise`.
5. **There is no second rewrite round for you to check.** If a note is still open, the producer decides.

## 3. Your report to the producer
**First make sure your file is there:** print its header (`sed -n 1,6p <your file>`) and see the draft number and the hash you meant. A write that a tool refused is not a file, and the approval program will refuse the page.

A few lines: the verdict, the number of `must` notes, the three that matter most, and one line on what you could not judge (for example: you cannot hear, so a sound gag is judged from its words).

## 4. What you never do
- Edit the page, the brief, the canon or any other file than your own coverage or notes check.
- Read storyboards, build pages, the asset register, or any page under `content/`.
- Read the writer's brief before your cold read.
