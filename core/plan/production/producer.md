<!-- Working rules: the producer, the main program that runs the two classes. Required reading for every session that makes content. -->

# Producer: the main program

> **v3.0** (2026-12-26). This page holds what belongs to neither class alone, for any series. Its history and the cases behind its rules are no part of it.
>
> **Who:** the Claude that was asked for the films is the **producer**: a session, or an agent that was given the whole order and can start agents of its own. A season has one producer, who:
> - runs every function of both classes (calls the agents of the crew, §1c, runs the programs, records the approvals). **An agent of the crew starts no agent:** who is called, with which page, and what it cost is known to one;
> - is the only one who talks to the owner (a producer who is an agent himself: through whoever started him, word for word);
> - is the only one who commits to git;
> - fills in the order page (§1b), the inputs of both modules, with whoever asks for the films.
>
> **The two classes:**
> - **the Story writer** returns the movie script: `plan/story/story-writer.md` (its functions SW1–SW15, its steps in §5);
> - **Video production** takes the movie script and returns the finished videos: `plan/production/video-production.md` (its functions VP0–VP31, its steps in §5).
>
> **Where a season stands:** `python3 src/pipeline.py <season_id>` lists every function's output: made, approved, out of date, or missing; and names the next step.
> **Improve one class at a time:** for any change, say which class and which function it belongs to, and don't change the other class in the same step.
> **It ends with the output** (§8): the folder the films are taken from. Accounts, posting and numbers are no work of the house (§9).
> The owner's words win over this file (`plan/conventions.md`).
>
> **Fixed rules for every step:**
> - **No tool posts anything,** and no link, shop, price or product is in a story or a film (`components/rules.md`, F1).
> - The owner reviews **only the final product**: the movie script (the story), then the finished films (watching **and listening**), in the output, whenever they like. **No OK is asked for, and nothing waits for one,** but for one thing: the first drawing of a new character (`video-production.md` §5a, step 7).
> - Every sub-agent runs on Opus 5.6 at max effort, or on what the owner asked for instead: then you name it at every start (it goes before what the role's file says), and it stands in `plan/state.md`.
>
> Numbers live in the theme and format headers; if an example here differs, the headers win.

## 0. Before a season
0. **The project** (the house's start page): a series is made in its own project folder. You are the producer of the series whose folder you work in (`series.json`); where it stands is `plan/state.md`. Every path on this page is counted from that folder. The programs, the rule pages, the agents and the library in it are links to the core, which is the same for every project: nobody changes them while films are made. **Every agent's brief starts with the project folder** (an absolute path), and the agent works only inside it.
1. **Tools and git:** `python3 src/house.py verify` says that the project is whole and that the core is as it was released, and `git status --short` prints nothing. Commit first if it does. (The programs' tests belong to the core: they run before a version gets its number.)
2. **Read:** the lessons of the class you are about to run (`plan/lessons-story.md` or `plan/lessons-production.md`); the open owner notes in `plan/state.md`.
3. **The order page** (§1b): nothing starts without it.
   **A series with a new main character** has its own first set-up before that (its project, **who the character is: `input/character.md`**, the character page, the canon, the setting, the story's order, **the set-up review**, the empty kit): `plan/operating-new-series.md`. The set-up review (`python3 src/setupreview.py`; the sheet `plan/series/setup-review.md`) is owed once per series, before its first story plan; `pipeline.py` names it. A season uses its own series' files and the shared library, never a file of another series (the same page, §5).
4. **`python3 src/pipeline.py <season_id>`** (or `<story_id>`): start from the step it names.

## 1. Give out IDs
| Thing | Rule |
|---|---|
| Episode | `{series}e{nnn}`, e.g. `<code>-s01e001`. Next = the highest episode number in `content/<series_id>/` + 1, **compared as numbers** (e1000 > e101). A dropped episode keeps its number forever. |
| Storyboard | `{episode}-{format}-sb{n}`: the next free `n` for that episode and format. The writer takes it. |
| Piece | `{episode}-{format}-v{n}`: the next free `n` for that episode and format. Until a film is accepted (VP24) its fixes stay inside one version. Then it is finished and is never changed again: every mend, one that the owner asks for too, makes the next version, which begins as that film (`video-production.md` §5b step 1). |

- **One-off pieces** outside any series go in the series `{brand}-s00`, whose `series.md` has `"kind": "oneoffs"`. Every other series is `"kind": "episodic"`.
- Tools write ID patterns with `[0-9]`, never `\d` (`src/common/header.py` holds the pattern).
- The file names are the IDs. A film in the output has its episode's name; the facts page beside it says which piece it is.

## 1a. Seasons (the production unit)
A **season** is one format and a planned number of episodes, written and made together. In the files, a season is a series: `{brand}-s{nn}`. Its story is one season of a story plan (`components/stories/<story_id>/<season_id>/`); its production is `content/<season_id>/`.

**A season runs through both classes, in this order:**

| Stage | Class | Where the steps are | It ends with |
|---|---|---|---|
| The story | Story writer | `plan/story/story-writer.md` §5a (a new story plan), §5b (a season) | the locked movie script, `script.md` |
| The owner's story review (may come at any time; nothing waits for it) | Story writer | `story-writer.md` §5d | notes, or nothing |
| Pre-production: the breakdown, the staging, the build, the storyboards | Video production | `plan/production/video-production.md` §5a | approved storyboards |
| The videos: episode 1 first (the pilot), then the others. **A long season is made one episode at a time:** the pilot is broken down, built, storyboarded and made alone, and the others start when it is finished, so that they learn from it | Video production | `video-production.md` §5b; a long video: §5b-1 | each film finished (`ready_for_owner`) and in the output |
| The owner's review of the films, in the output (may come at any time; nothing waits for it) | Video production | `video-production.md` §5c | OK, FIX or DROP for a film, or nothing |
| The lessons | each class its own | `story-writer.md` §5d, `video-production.md` §5c | lines in `plan/lessons-story.md`, `plan/lessons-production.md` |

- **A test season** (the order's `"purpose": {"run": "test"}`) goes through the same steps; the facts page of its output says that it was asked for as a test. Its ID: a test of the programs that is thrown away takes `s90`–`s97`; a test that somebody asks for, or that the owner may keep, takes the next number. Its lessons change the rules like any other notes. **`s98` and `s99` are never given out:** the programs' tests use them for their made-up seasons, so a real season's folder never lands inside a test.
- **A season drops** only by the owner's decision, or the producer's with a reason in `plan/log.md`.

## 1b. The order page: the input of both modules
`input/<season_id>.md` (for a new story plan: `input/<story_id>.md`). It is the call of the two functions with all their arguments: **28 inputs, each by name and version**, 15 for both modules, 3 for the Story writer only, 10 for Video production only. The page itself says what each one is, and which module obeys it. **Who wants the films fills it in:** who watches, the goal, the app, how many and how long, the language, the tone, and the idea in their own words; the other lines are filled in already. You help them, and ask only what the page leaves open.

1. `python3 src/order.py new <season_id> --from <the last season of the same kind, short or long>`: the same inputs, the next season of the same story. (From another series' order it refuses: an order names the things of one series only, and the check holds every line to it.) What is this season's own (its brief, the script's path) is filled in; the rest is copied, to be looked at; what must be said anew is a `<…>`.
2. Change what the owner decided for this season. Each input is there; an empty one says `"none"`. A new component (a setting, a look, a style, a kit) is a new card first, then its name here.
3. `python3 src/order.py check <season_id>`: no ERROR. A warning about a newer version means: read that card's changelog, and take the new version or keep the old one, on purpose.
4. Commit it, then start the Story writer (`story-writer.md` §5b).

- **Neither module changes its own inputs.** Only the producer writes the page, or the person who asks for the films.
- **A season has a place in its story's plan,** and `order.py new` and `check` say which: its title, and the new things it brings. **The user's idea wins over the plan;** you decide how, and tell the user in one line:
  - it can be told with the things that season brings: go on, and the brief says so;
  - it cannot: the season's row of the story plan is changed first (`story-writer.md` §5b-1);
  - it is another show (another want, another world), or a kind of film this series has no story for (short, long): a new story, `python3 src/order.py new <code>-short2 --from <an order of this series>`, then `story-writer.md` §5a.
- **A story's order names what was asked for already:** a number of films and a length go beside its `seasons`, and the first season's order takes them over, with the purpose. **One film alone** (`"seasons": [1, 1], "count": 1, "spares": 0`): the pages are the same and much shorter, one season, three ideas for each film, no spare episode.
- **The idea** stands on the page under "The idea", in the user's own words. The brief (SW1) takes it over word for word, and adds what the Story writer needs beside it. "The story plan decides" and "the writer proposes" are answers too.
- **A change after the start:** an input the story obeys sends the story's pages back (the check says so); one the story is only told does not. Then `python3 src/prod/seasonsetup.py <season_id> --revision` takes it into production.
- **"obey" and "know":** `python3 src/order.py show <season_id>` prints what each module does with each input.

## 1c. The crew: seven agents for a whole season
**One agent, one concept.** Who has understood something does every job that needs that understanding; only the one who looks as a stranger is somebody else. So a season has seven agents, each started once and resumed for every later job:

| Who | Agent file | Its concept | Its functions | Its own page |
|---|---|---|---|---|
| **the writer** | `writer` | the story | SW2 to SW5, SW8, SW13, SW15 | `components/stories/<story_id>/crew/writer.md` |
| **the story reviewer** | `reader` | reading the story as a stranger | SW7, SW9 (the story plan, every season plan, every outline) | `components/stories/<story_id>/crew/reviewer.md` |
| **the director** | `director` | how the story is shown | VP3, VP8, VP10, VP16 | `content/<season_id>/crew/director.md` |
| **the character drawer** | `builder` | the main character's body: every view, look, pose and move | VP5 | `content/<season_id>/crew/character-drawer.md` |
| **the set drawer** | `builder` | everything else one sees: things, places, light, the other characters, the stage and its cameras | VP5, VP6 | `content/<season_id>/crew/set-drawer.md` |
| **the film maker** | `maker` | the film itself | VP6 (the film's layout) or VP14, VP5 (new sounds), VP17 to VP23, VP24b | `content/<season_id>/crew/film-maker.md` |
| **the film reviewer** | `reviewer` | looking at finished things as a stranger | VP8 (the on-model look), VP24a | `content/<season_id>/crew/reviewer.md` |

- **And one fresh run, the cold reader** (agent `reader`), for the finished script of a season (SW7, then SW9 on its own notes): the story reviewer knows the plan by then and no longer reads as a stranger.
- **Without an agent, by the producer:** the needs list (VP11a), all programs and records, the second look at a mend, the screening; the frames, the finish and the checks once the motion stands; and **the small mends of a film** (a few lines of a part, a trim, a second): tried on stills first, old beside new, and looked at by the one who found the fault (`review-recipe.md` §1, rule 9), never by you alone. In an update of the core: the mends of the programs and the rules, with one fresh checker only before a version that changes what may pass.

**The rules of a call**
1. **Started once, then resumed.** `content/<season_id>/crew.md` is the list, one table: `| Who | Agent | Since | Why a new one |`. The agent's ID goes in at once. (The writer and the story reviewer start before any season is there: their rows stand in `components/stories/<story_id>/crew.md`, and `python3 src/tokens.py --crew <story_id>` counts them.) **A second agent for the same concept** only when two rounds on the same point have failed (it takes that point, not the role), when the first cannot be resumed, or when a reviewer has lost the distance (was asked about the very film); its row says why. **Nobody on the list for a concept** (a story from before the list, a session that is closed): a new agent begins, and reads its concept's own page first, when there is one.
2. **At most three agents at the same time, and one film after the other.** Two films of a season are made side by side only when the owner asks for it: one director stages and looks at both, each film has its own film maker, and each its own film reviewer who has seen nothing of it. One whole film is drawn at a time (`render.py` says when another one is being drawn), and the kit changes only when both film makers know.
3. **Every call is a page of the project (§3, rule 2) with a number of steps:** a look 30, a page 50, a drawing or film job 80. When they are used up, the agent stops at a whole place and hands back, and the producer decides.
4. **An agent stays light,** because every step carries all that it holds: the agent files set a ceiling (`autoCompactWindow`; it holds for an agent that is started by its role, not for a general agent that was told to read the role's page), a brief names sections and never whole pages, and the kit's manual and code are searched by name. **You, the producer, most of all:** nobody takes more steps, and all that you hold goes through each of them. A producer who reads every rule page at the start, and again each time the memory was shortened, can need more than all the agents together. So read a page when its step comes, and of a long one the section that `pipeline.py` names; print few lines (`| tail -5`, `cut -c1-300`); look at one sheet instead of ten pictures. A Claude that is started in the project's folder has a ceiling, too (`autoCompactWindow` in `.claude/settings.json`: 200,000; its agents inherit it). What must outlive a shortened memory stands on the pages: `plan/state.md`, `crew.md`, the logs, and what `pipeline.py` says.
5. **Few steps:** several commands in one, sheets instead of single pictures, no step that only waits.
6. **Two rounds on the same drawing or the same fault, then somebody else looks at it.**
7. **Each agent leaves its own page at the end of every call** (at most 30 lines: what stands, what it knows, what is left) and reads it first in the next: its memory may be cut, and another one could take over at any time.
8. **The tokens are counted after every call** (`python3 src/tokens.py --crew <season_id>`), go into the run log, and are told to the owner after every film: **its whole cost,** with what was drawn or written for it earlier and its share of what the season shares, not only the last part.

**One long film, call by call** (about ten calls)
1. **The director:** the episode's staging page, then its storyboard.
2. *The producer:* the orders, from the breakdown and the storyboard: one lot for each drawer, one for the film maker.
3. **The character drawer and the set drawer, side by side:** only what this film needs and the kit does not have. **The film maker:** the rough film, first with stand-ins.
4. **The film reviewer:** the new drawings of the hero, large.
5. *The producer:* looks through the rough film, writes the needs list, approves the storyboard ahead of the build, opens the piece, makes the pack, runs the two searches.
6. **The director:** one look at everything: the new views in their shots, every new thing, the film, the notes for the motion.
7. **The film maker:** the notes, the motion, the sound, the finished file.
8. **The film reviewer:** the finished film.
9. **The film maker:** one round of small mends. *The producer:* the last look and the acceptance, which puts the film into the output; then the owner is told that it is there.

**One short film alone, or two or three** (a try, a single idea; the kit has what they need, but for small things) need the same looks and fewer hands (the order says so: §1b). **The producer makes them:** the pages of the story, the staging, the storyboard, the small things of the kit, the film. **Three agents look,** each started once and resumed for its own mends, each cold at what it looks at first:

| Who | Agent file | Looks at |
|---|---|---|
| the story reviewer | `reader` | the story plan, the season plan, the outline (SW7, SW9) |
| the cold reader | `reader` | the script (SW7, SW9) |
| the director | `director` | the rough film, of which it has seen nothing before (VP16); then the finished film, beside its own notes (`review.py`, `--by director`), before the producer's last word |

- **The look at the rough film is the one that is left out first, and it is the cheapest of all:** what is wrong there costs a line, and later the whole finish. A look that really nobody else can give is recorded as what it is: `accept.py … --by producer --own-work "<why nobody else looks at it>"`, never under another name.
- **A new view or pose of the main character, or of another one that acts,** is still the character drawer's (one more agent), and it is looked at large by the film reviewer (one more: `accept.py build` asks for this pass) and by the director. A new character: the order of the looks is in `video-production.md` §5a, step 7. Whoever draws somebody passes nothing of them.
- The rules of a call hold here too: the list `crew.md`, a page for each call, the tokens counted and told.

**A season of short videos** has the same crew as every season: the orders and the storyboards are for all its videos at once, the film maker makes them one after the other, the pilot first, and the producer reviews them (`review-recipe.md`).

## 2. The episode file (`episode.md`)
**In a season made from a movie script, `seasonsetup.py` (function VP1) makes every episode file; nobody runs `newepisode.py` by hand, and the title, the logline and the punchline come from the script.** The rest of this section is the file's form, which the tools read, and the tool's own rules for a one-off episode outside a season: **the numbered steps and the read list below are that older, one-episode flow** (its agents no longer exist; a one-off episode is redesigned as functions when one is first needed).

Run `python3 src/prod/newepisode.py <series_id> --seed "<seed>" [--formats short,photo] [--targets <format>=<codes>] [--voice-mode <mode>] [--test <experiment_id>:<parameter>:<arm>] [--batch b<nnn>]`, e.g. `python3 src/prod/newepisode.py <code>-s01 --seed "<one line>" --batch b001`. It does steps 1–7 below; check its result against them. Step 8 is `python3 src/prod/index.py <series_id>` (add `--check` to only look). By hand, only if the tool can't be used:
1. Make the folder `content/<series_id>/<episode_id>/`.
2. Write `episode.md` from the template below.
3. **Formats and target platforms:** for each format, the target platforms default to that format file's `platforms`:
   - `short` → `tt`, `fb`, `ig`;
   - `long` → `yt`;
   - `photo` → `fb`, `ig`.
4. **Groups:** within a format, platforms whose fit files have **equal `story` blocks** share one storyboard. Today (fits v0.1):
   - `short` → `[tt]`, `[fb, ig]`;
   - `photo` → `[fb, ig]`;
   - `long` → `[yt]`.
5. **Voice:**
   - `voice_mode`: the season's `voice_mode`, else the brand's `voice.default_mode`. Another mode is a test: change it only as the brief's one test;
   - `voice_source`: `synth`.
6. **Test:** at most one, as `{"experiment_id": "x01-length", "parameter": "target_s", "arm": "20"}`, or `null`. (Whoever asked for the films keeps the list of the tests.)
7. **Read list** (`read`): exact paths, in this order:
   1. `brand.md`, the kit card and its manual, the model sheet (or its fallback, if the sheet doesn't exist yet);
   2. the theme's `theme.md` and `words.txt`;
   3. the series' `series.md`, `canon.md`, `ideas.md`, `episodes.md` and `words.txt`; then the season file `content/<series_id>/season.md` (and, for a season made from a movie script, the script);
   4. the format file of each format in the brief;
   5. the fit file of each target platform;
   6. `plan/production/storyboard-template.md`, `plan/production/review-checklist.md`, `plan/story/story-guide.md`, `src/anim/ANIMATION_GUIDE.md`;
   7. past episodes: the `episode.md` and the approved storyboards of the **last 5** episodes that have one, plus any episode the brief names. To find approved storyboards: `grep -l '"verdict": "approved"' content/<series_id>/*/*.review.md`.
8. Add the episode's row to `episodes.md` (status `planned`, the seed).
9. **By hand (the tool doesn't):** in `ideas.md`, set the seed's status to `planned: <episode_id>`.

**The brief template** (what `newepisode.py` writes for the first episode of a series; a test holds the two together):
~~~markdown
# Episode <code>-s01e001

```json
{
  "type": "episode",
  "id": "<code>-s01e001",
  "series": "<code>-s01",
  "episode_no": 1,
  "status": "planned",
  "kind": "general",
  "title": null,
  "logline": null,
  "punchline": null,
  "seed": "<the seed, in one line>",
  "parent_episode": null,
  "sources": [],
  "promo_product": null,
  "formats": {"short": ["tt", "fb", "ig"]},
  "groups": {"short": [["tt"], ["fb", "ig"]]},
  "target_s": {},
  "voice_mode": "none",
  "voice_source": "synth",
  "music": "none",
  "text_lang": "en",
  "test": null,
  "must_have": [],
  "batch": "b001",
  "read": [
    "components/brands/<code>/brand.md",
    "components/kits/<kit>/kit.md",
    "components/brands/<code>/capabilities.md",
    "components/brands/<code>/model-sheet.jpg",
    "components/themes/<theme>/theme.md",
    "components/themes/<theme>/words.txt",
    "components/series/<code>-s01/series.md",
    "components/series/<code>-s01/canon.md",
    "components/series/<code>-s01/ideas.md",
    "components/series/<code>-s01/episodes.md",
    "components/series/<code>-s01/words.txt",
    "components/formats/short.md",
    "components/platforms/tt.md",
    "components/platforms/fb.md",
    "components/platforms/ig.md",
    "plan/production/storyboard-template.md",
    "plan/production/review-checklist.md",
    "plan/story/story-guide.md",
    "src/anim/ANIMATION_GUIDE.md"
  ],
  "created_at": "<YYYY-MM-DD>"
}
```

## Brief (producer)
- **Seed:** <the idea in one sentence, and where it comes from>
- **Formats and targets:** <each format with its platforms; one storyboard for each group (see `groups`)>
- **Length:** <inside each group's fit `target_s`, or the length a test asks for>
- **Voice:** <the mode, in words>
- **Test:** <none, or the one thing this episode tests>
- **Must-haves:** none.
- **Notes:** none.

## Story (writer)
### Beat sheet
### New canon facts
### Assumptions
~~~

**Header fields** that need a word:
- `kind`: `general` / `promo` / `compilation` / `special`. `promo` (a film that shows a product) only when `links_open` on the rules page is `true`.
- `title`, `logline`, `punchline`: `null` in the brief. The **writer** fills them in (the only header fields it may change).
- `sources`: the **content IDs** of the pieces a compilation uses (`kind: compilation`), e.g. the approved short cuts. `promo_product`: only for `promo`.
- `target_s`: `{}`, or a planned length per format (e.g. `{"short": 15}`) when length is the test. It must sit inside the fits.
- `status`: `planned` → `in_progress` (when the writer starts) → `done` (every planned piece finished or dropped) or `dropped`. The episode status lives **only** here.
- The brief may be corrected until the first storyboard is approved. Say what changed under "Notes".

## 3. Run the functions
The steps are in the class files (§1a's table). Three rules hold for every call:
1. **Programs first.** Run the function's check before anyone reads its output; never ask an agent a question a program answers.
2. **A brief is written into the project before the agent is called** (`content/<season_id>/briefs/<date>-<function>-<lot or video>.md`; the Story writer's brief is a page of its own, `brief.md` beside the season's script), so a restart takes nothing and a later reader can see what an agent was told; the call is one line that names it, and ends: "Hand your result over as your role's page says." **It is short and names files;** it never retypes them, and it never sets a rule: a new ruling goes on its page first, and the brief names the page. An approved page wins over a brief. What each call names: `story-writer.md` §6, `video-production.md` §6.
3. **An approval is a record,** written by a program (`src/story/approve.py`, `src/prod/accept.py`) after its checks pass. Never type a status into a page.

After every call, add its line to the run log of the series (`plan/run-log.md`): who of the crew, the function, fresh or resumed, its steps and tokens; for a review also what it caught and what it missed.

**The tokens are counted by program:** `python3 src/tokens.py --crew <season_id>` for the whole crew, `--agent <id> --calls` for each call of one agent, in the words of the run log. **Copy a number from there, never type one before it is counted:** a guess stays in the log as a fact. It sums every step of an agent: *new* (read for the first time), *again* (what it holds already, carried through each of its steps: nearly all of it), *written*. The number the harness shows when a run ends is only what the agent holds then, and far too small.

**When the Story writer locks a new revision of a script that is already in production,** follow `python3 src/pipeline.py <season_id>`: it names each step in order (`seasonsetup.py --revision`, `breakdown.py --force`, the staging sheet, then only the storyboards of the changed episodes, and the videos that are being made from them: each is blocked against the new storyboard again. A finished one is asked for nothing; `video-production.md` §5d). **Nobody edits a locked script:** every tool stops on one that was changed by hand. `python3 src/story/lockscript.py <season_id>` writes it again only when the result is exactly the file that was locked; when it refuses, bring the file back with `git checkout -- <the script>`. **Nobody types an approval or a status:** every page of the Story writer and every page of a script-made season is approved by a record, and a typed field switches no check off. **When you change a season brief after its plan was approved,** approve the plan again against it (`approve.py <season_id> --by producer --note "<what changed>"`): the script check refuses until then.

**When a tool limits a Video production agent** (`video-production.md`, rule 7): the programs serve the work. The agent goes on in the craft way and writes the limit in its report's "Tool limits" table. You then (1) log it: `python3 src/prod/toollimit.py from-report <content_id>` (a build lot: `<season_id> <lot>`; the director's or your own: `toollimit.py add …`); (2) for a check that the limit makes fail, look at the real frame or file yourself, and sign it off only when the work is right: `python3 src/prod/waive.py <content_id | storyboard_id> claims|cues|video|legs|storyboard --limit TL-n --by producer --why "<what you looked at>"`; (3) at the season's end go through the open rows (`toollimit.py list --state open`) and fix the tool or keep the limit (VP27). Put the line "if a program or a rule stands in the way of work that is right, go on in the craft way and write it under 'Tool limits'" at the end of every brief but the film reviewer's. Never signed off: the story, the fixed rules, the licences, the loudness, a missing report, the hero's old frames.

## 4. The piece file (`piece.md`)
**In a season made from a movie script, `piece.md` is written only by programs** (`video-production.md` §4 rule 4): `newpiece.py` makes it (VP13), `accept.py piece` fills the maker's fields from the finish report, git and the maker's `report.md` (VP24), and `accept.py owner` writes the owner's words (VP26). The body then has one section, "Owner notes". The rest of this section is the file's form; the facts page of the output (§8) takes its numbers from here.

- **One piece per finish group:** inside a storyboard's `for_platforms`, platforms whose fit files have equal `finish` blocks share one piece. Today each storyboard has one finish group, so one piece.
- **`change_type`:**
  - the first piece of a storyboard is `new`;
  - another piece of the same storyboard for other platforms (a finish-only cut) is `cut`, with the first piece as `parent`;
  - another piece for the same platforms is a `fix` of the newest one that was not dropped, and goes on from its files (`video-production.md` §5b step 1). `--parent <content_id>` names the one it begins as: the command that a program prints always says it, for the film that was sent back need not be the newest;
  - `variant`: a version made to test one thing (another voice, music or length), beside its `parent`; `derived`: made out of another piece's film (a photo from a frame, a short cut out of a long film); `compilation`: put together from finished pieces, its `sources`.
- **A photo with grabbed panels** is created only after its video piece is finished: `change_type: derived`, `parent` = that video piece.
- Run `python3 src/prod/newpiece.py <storyboard_id> --platforms <codes>`, e.g. `python3 src/prod/newpiece.py <code>-s01e001-short-sb1 --platforms tt`. A mend of a finished film: add `--note "<what is mended>"`. A compilation (a long video from finished pieces): add `--change-type compilation --sources <content_id>,<content_id>,…`. It makes the folder `content/<series_id>/<episode_id>/<content_id>/` and fills `piece.md` as the table below says; check it. By hand, only if the tool can't be used: write `piece.md` from the template below.

**How to fill the header:**
| Field | Value |
|---|---|
| `id`, `episode`, `storyboard`, `format`, `aspect` | the IDs; the aspect from the storyboard |
| `status` | `planned` |
| `change_type`, `parent`, `changed`, `change_note`, `sources` | as above. `changed` is a **list** of the field names that differ from the parent (`[]` for `new`). `sources` = the content IDs of a compilation. |
| `uses` | copied from the storyboard. `platforms` = the fit files of this piece's platforms |
| `render` | `brand` = the brand ID; `canvas` and `fps` from the format file (photo: `render_canvas`); `duration_s` = the storyboard's `duration_s` (photo: the number of panels) |
| `settings` | `voice_mode`, `voice_source`, `music`, `text_lang` from the brief; `platform_cut` and `for_platforms` = this piece's platforms (a list) |
| `renderer` | `anim` (photo: `still`; real footage: `footage` or `mixed`) |
| `ai_parts` | `["script", "visuals", "sfx"]`. Add `"voice"` when the main character talks with a synthesized or AI voice (synthesized animal sounds count as `sfx`); add `"music"` when music is synthesized or AI-made. |
| `batch`, `experiment_id`, `arm` | from the brief (`test`) |
| `effort.review_rounds` | the number of reviews in the storyboard's line |
| `owner` | `rounds: 0`, `verdict: null`, `date: null`, `fix_reasons: []`, `minutes: null` |
| `review` | `true` for a video made from a movie script: it is accepted only with the review of the finished film (`review-recipe.md` §3); else `null`. An older piece without the field is accepted without it |
| `engine`, `measured`, `panels`, `made`, `made_by` | `null` at the start. In a season made from a movie script `accept.py piece` fills them, from the finish report, git and the maker's report; nobody types them. (An older piece: the maker filled them at the final render.) |

**The piece template:**
~~~markdown
# Piece <code>-s01e001-short-v1

```json
{
  "type": "piece",
  "id": "<code>-s01e001-short-v1",
  "episode": "<code>-s01e001",
  "storyboard": "<code>-s01e001-short-sb1",
  "format": "short",
  "aspect": "9x16",
  "status": "planned",
  "change_type": "new",
  "parent": null,
  "changed": [],
  "change_note": null,
  "sources": [],
  "uses": {"brand": "<code>@1.0", "theme": "<theme>@0.1", "series": "<code>-s01@0.1", "format": "short@1.0", "platforms": ["tt@0.1"]},
  "render": {"brand": "<code>", "canvas": [1080, 1920], "fps": 24, "duration_s": 14.5},
  "settings": {"voice_mode": "none", "voice_source": "synth", "music": "none", "text_lang": "en", "platform_cut": ["tt"], "for_platforms": ["tt"]},
  "renderer": "anim",
  "ai_parts": ["script", "visuals", "sfx"],
  "panels": null,
  "batch": "b001",
  "experiment_id": null,
  "arm": null,
  "engine": {"core": null, "commit": null, "dirty": null, "source_sha1": null, "kit_sha1": null},
  "files": {"final": "renders/<code>-s01e001-short-v1.mp4", "master": "renders/master.mp4"},
  "measured": {"duration_s": null, "frames": null, "fps": null, "size": null, "lufs": null, "tp_db": null, "frame0_ratio": null},
  "effort": {"review_rounds": 1, "fix_loops": null, "make_minutes": null},
  "owner": {"rounds": 0, "verdict": null, "date": null, "fix_reasons": [], "minutes": null},
  "review": null,
  "made": null,
  "made_by": null
}
```

## Build notes
## Self-check
## Listening notes
## Licences
## Owner notes
~~~

- `render` is the block `render.mjs --piece=<content_id>` reads (with `id`, and nothing else).
- For photos: `files.final` is `renders/p01.jpg` (the first panel), and there is no `master`.

Then call the **film maker** (`video-production.md` §5b), one film after the other (§1c).

## 5. The owner's review
- **The story:** the owner reads the movie script (`components/stories/<story_id>/<season_id>/script.md`) whenever they like. Notes: `story-writer.md` §5d.
- **The films:** each one is in `output/<season_id>/` as soon as it is finished (§8). **Never ask for an OK, and never wait for one.** Tell the owner that the film is there, and what to listen for (`review-recipe.md` §5); for a whole season the video list says it (`python3 src/prod/storypack.py <season_id> --videos`). Then go on with the next step.
- **Their word may come at any time,** about any film, in any language (typed: Claude can't hear voice messages). **Copy it word for word.** For a film: `python3 src/prod/accept.py owner <content_id> OK|FIX|DROP --note "<the words>" [--reason sound,timing,visual,text,story,voice,music,length,other]`. For the season: into `plan/log.md`. A word about how the house works, for every project: also into the house's own book (`plan/house/` of the project that has it, `plan/conventions.md`), as a new section with its date.
- **What it does:** an OK stands beside the film on the facts page. A FIX takes the film out of the output at once, and its next version comes in when it is finished (`video-production.md` §5c). A DROP takes it out for good. (They like an older version better: DROP for the newer one, OK for the older one, and the older one is back. With "but mend this": DROP for the newer one, FIX for the older one.)
- **Which film do they mean? The one that stands in the output.** Its file carries only the name of the episode; the facts page says which version it is. A FIX of an older one is refused while a newer one stands there. **A newer version is being made already?** The word is still about the film they watched; the program writes it into the newer version's `piece.md` too, and that one mends it. A DROP of a version that is still being made takes nothing out: the finished one stays.
- **Nobody says OK for the owner.** A film without a word of theirs has none, and its facts page says so: that is no fault, and nothing has to be done about it. Words that were said before anybody could watch the film ("fine, just make it") are none about this film either.

## 6. Route the owner's notes
| Note type | Example | Goes to | Effect |
|---|---|---|---|
| Fix this video | "The creak is too loud." | Video production: a fix order to the function that owns it (`video-production.md` §5c) | this piece only |
| Fix this story | "The joke isn't clear." | the Story writer: a script revision (`story-writer.md` §5c), then the storyboard and the video again | this episode |
| **A rule for the future** | "Text too small." "Too slow." | the lessons page of its class (`plan/lessons-story.md`, `plan/lessons-production.md`); then this series' own page it belongs to, or, when it holds for every series, a row in `plan/core-bugs.md` (§11) | **every later season** |
| An idea | "Make one about the kitchen." | the story brief of the next story plan or season | a future seed |
| A test request | "Try a 10-second version." | the next season brief | a later test |

- **Tell the owner** in the next message: "Your note 'X' is now a rule for all episodes."
- **After a rule change:** look at the films that stand in the output. One breaks the new rule: a small mend is made at once, as its next version; what costs more is put to the owner, with its cost: a new version, or as it is.

## 7. A film is finished
- **`accept.py piece`** (VP24) fills `piece.md` from the reports, sets the status (`ready_for_owner`: finished), and writes the output (§8). A version that answers words of the owner says what became of each: `--mended "<what is seen now, at which second>"` (the program asks for it, and names the words; of a sound you say what was measured, and tell the owner to listen for it). A photo: `--looked "<what is seen, panel by panel>"`, for no program measures one; its record names every panel. **From then on the film is never changed:** it stood in the output, and somebody may have taken it. A later change is a new piece; `blocking.py`, `finish.py` and `closing.py` refuse to work in its folder. (You find a grave fault yourself, afterwards: `accept.py piece <content_id> --by producer --verdict revise --note "<what>"` takes the film out of the output until its next version is finished.)
- **`accept.py owner`** (VP26) sets the status (`approved` / `dropped`; a FIX: `in_progress`), the owner's verdict, date and round, and writes the words under "Owner notes".
- **The episode index:** `python3 src/prod/index.py <season_id>` rebuilds `episodes.md` from the headers.
- **The output** (§8) is written by those same two commands.
- **Commit** (§10).

## 8. The output
The acceptance of a finished film writes `output/<season_id>/` by itself (`accept.py piece`), and every word of the owner brings it up to date (`accept.py owner`). The rules: `src/common/outputlib.py`.

| File | What it is |
|---|---|
| `script.md` | the movie script, as it was locked |
| `<episode_id>.mp4` | one film for each episode: its newest finished version. (An episode with two films, for different platforms or in two formats, has one of each: `<episode_id>-<format>-<platforms>.mp4`, the platforms in the order of the alphabet, e.g. `…-short-fb-ig.mp4`. A photo has a file for each panel: `<episode_id>-p01.jpg` …) |
| `<episode_id>-cover.jpg` | its cover: the film's thumbnail, or its first picture |
| `facts.md` | what a user has to know: title, logline, length, where the story ends (a film with an end screen), picture size, language, captions, voice, music, platforms, the audience, what kind of film it is (the storyboard's tags, the number of shots), whether it was asked for as a test, what made it, which version it is and what that one mends, the owner's OK and words when there are any, the version of the core; for a person, and as a JSON block for a program |

- **Only finished films are in it,** and every finished film is: nobody is asked first. A newer version takes the older one's place as soon as it is finished. A film that is sent back or dropped goes out; an older version of it comes back only when the owner has said OK to that one. A film is copied only when it is the very file that was accepted.
- **Nobody copies, renames or edits a file there by hand.** The season's view has the output as its last row, and names the command when something is missing or old: `python3 src/output.py <season_id>` (`--check`: every file against its source). What is wrong with one film (its work file is another one now, somebody changed the copy by hand) is an ERROR of its own and holds up no other film; what was sent back goes out before anything else is looked at.
- **Whoever takes the films reads `output/` and nothing else of this project.** What they have to know stands on the facts page. A question the page leaves open is a fault of the core (`plan/core-bugs.md`).
- **The work files stay where they are,** every older version too (`content/<season_id>/<episode_id>/<content_id>/`): when the owner wants to see one again, give them its path.

## 9. What is not done here
Accounts, the words that go with a post (captions, titles, hashtags), posting, the numbers after it, tests of one version against another on a platform, links and products: all of it is the work of whoever asked for the films, outside the house. No program of the house posts, signs in or reads a platform's numbers.

What they learn comes back as an input: on the next season's page (what the viewers said, the idea), or as a change of a platform card or a rule (§11).

## 10. Git
- **Commit at the end of each work step**, or when the owner asks:
  - after each stage of a season (§1a's table);
  - **before a film is accepted** (what it is made from: the record then names the commit that holds it), and after it, as after every word of the owner (`piece.md`, the records, the series files, the output's script and facts page);
  - after a change of one of the series' own components (with its changelog line).
- Add only the files of that step (`git add <paths>`).
- Renders, films and check images are not tracked: `.gitignore` covers them.
- The message says what and which IDs, and ends with the co-author line given in the session.
- **Never push** unless the owner asks.
- **Each project has its own git;** the house (the core and the pages at its top) has its own. A commit holds one project's files. A decision about the series goes into `plan/log.md`; a decision about a program, a rule or the library goes into the house's own book, in the update that makes it.

## 11. Change a component (a rule for the future)
**Whose is it?** The series' own pages (the character page, the setting, the canon, the kit and its manual) are changed here, by the steps below. The shared library (theme, format, platform card, look, style, engine), the rules of a class and the agent files are the core's, the same for every project: write what should change as a row in `plan/core-bugs.md`; it is changed in the next update of the core (the house's start page, "Update the core"), by the same steps.

1. Edit the right file. One class per step.
2. Raise the component's version:
   - **major** if it changes how new pieces look, sound or read;
   - **minor** if it only adds or rewords.
3. Add a changelog line: what changed, why, and the source (the owner's note with the piece ID, a finding from the user's numbers, or a fix).
4. Tell the owner in the next hand-off: "Your note 'X' is now a rule for all episodes."
5. Check the films that are being made against the new rule, and look at those that stand in the output (§6).
6. **A finding from the numbers** becomes a rule only when it holds for more than one film: one good or bad film is a chance. The project that has the numbers says how many it looked at.

## 12. Less common jobs
*None of these jobs is written as functions of the two classes yet; each is redesigned when it is first needed.*

| Job | Writer | Reviewer | Maker | What the owner is told to look at |
|---|---|---|---|---|
| **Finish-only cut** (same picture; other music, cover, end card) | skip | skip | finish only, from the parent's `master.mp4` | quick look + listen |
| **Finish-only cut with different text** | a text-only version (`derived_as: text`: only the text rows change) | sections C, D, L only | captions + finish only, from the parent's `master.mp4` | look |
| **Platform-shaped version** (a fit changes the story's shape) | a derived version (`derived_as: platform`) | full | full; most of `scene.js` reused | watch + listen |
| **Different length** | a new version (`derived_as: length`) | B, C, D, G | re-render | watch + listen |
| **Different voice or music** | only if spoken words change | only the changed rows (A4, B8, C) | sound (and the mouth flap if needed) | **listen** |
| **Version with a second language** (`en+<its code>`) | adds `text:second` rows (`derived_as: text`): the same second, end and zone as the row they stand under; the kit card names the style and the font's letters first (`"caption_styles": {"second": …}`, `"second_letters"`) | C, D | captions only | look |
| **Photo from an episode** | a photo storyboard (often grabs) | the photo checklist | still export | look |
| **Long compilation** (`components/formats/long.md` §6) | a compilation storyboard: order, chapter cards, re-timed texts (the template has no example of one: write it with the first) | full, with the `long` format | assemble from the textless masters | watch + listen |
| **Remake** (same idea, new hook or punchline) | a new episode with `parent_episode`; its storyboard `derived_as: remake` | full | full | watch + listen |
| **Brand swap** (owner decides) | a new series bible; a pilot episode | full | a new rig + pilot | his first large stills (their yes: `video-production.md` §5a, step 7), then the pilot in the output |
