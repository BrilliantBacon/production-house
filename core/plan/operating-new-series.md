<!-- Working rules: how to start a new series (a new main character), and how several series are made at the same time without touching each other. One page; every step points to the page that rules it. -->

# Start a new series: start here

> **Who this is for:** the producer who starts a series with a new main character. §5 is for every producer: how several series are made at the same time.
>
> **What this page is:** the first set-up, step by step, and the rules about a series' own files. Once the first season's order passes its check, the season is made as on `plan/operating-2d-season.md`. The rules are in the pages this one names; they win over this one.

## 1. What a series is
A series is **one main character with its stories, its seasons and its kit.** Its name in every ID is its **brand code**, `<code>`: 2 to 4 small letters. Every ID of a series starts with it: the story `<code>-short1`, the season `<code>-s03`, the video `<code>-s03e001-short-v1`.

**A series works in its own project folder,** `projects/<code>/` in the house, with its own git. That folder holds the series' own files, and links to the core's working files. It holds nothing of any other series.

| A series owns: its code is in the path | The core's: reached through links, never edited from a project |
|---|---|
| the character page and the story canon: `components/brands/<code>/brand.md`, `elements.md` | the formats: `components/formats/` |
| its setting: `components/settings/<code>-….md`, with the line `"brand": "<code>"` | the platform fits: `components/platforms/` |
| its kit: `components/kits/<code>-<style>/kit.md`, and the files that card names | the themes and their word lists: `components/themes/` |
| its stories and scripts: `components/stories/<code>-short1/…` | the look cards, the style sheets (with what a new kit starts with), the engine cards: `components/looks/`, `styles/`, `engines/` |
| its inputs: `input/character.md` (who the main character is), `input/<code>-….md`; its seasons and its outputs: `components/series/<code>-s…`, `content/<code>-s…/`, `output/<code>-s…/` | the fixed rules and the starting order: `components/rules.md`, `components/order-start.md` |
| its pages in `plan/`: `state.md`, `log.md`, `run-log.md`, `tool-limits.md`, `core-bugs.md`, `lessons-story.md`, `lessons-production.md` | the programs, the engine and the sound library (`src/`); the rule pages (`plan/story/`, `plan/production/`); the agents (`.claude/agents/`) |

**A new series writes new pages on the left, and only names the pages on the right.** A new look, theme or style is a new page of the shared library: it is made in an update of the core, and then every project has it.

## 2. The first set-up, in order
**The main character is an input,** like everything a module works with: the house has none of its own. Whoever asks for the series says who it is on one page, `input/character.md` (step 2), and steps 3 to 5 make of it the pages that both modules read. The Story writer needs only the character page, the canon and the setting. The kit is Video production's.

| # | Step | Who | How | Done when |
|---|---|---|---|---|
| 1 | **The brand code and the project** | the producer | in `core/`: `python3 src/house.py new <code> --name "<the series' name>"`. It makes the project folder with its first pages, its links to the core and its own git. The code stays for good: it is in every ID. **No name yet?** Take a working name from what was said; it stands on the page of step 2 and can change until the first film is finished (`series.json`, and the character page). **Every step from here on is done in that folder** | `python3 src/house.py verify` there: whole |
| 2 | **The input: who the main character is,** `input/character.md` | whoever asks for the series; the producer holds the pen | The page is there since step 1, with its blanks. Their words go in, word for word; drawings of the character that they give go into `ref/`. Ask once, in one message, for what is theirs to say (who it is, how it looks, what it is like). A line they leave open is the producer's to propose: it is written in and marked `(proposed)`. They cannot answer now? Propose, go on, and keep the questions in `plan/state.md`. **Is he new?** (`components/rules.md`, F2, F3 and F7) Look up once, in plain words, whether a known character has this name, or this shape with this mark; one that comes too near gets another name or another mark. What was looked up and found goes into `plan/log.md` (this session has no search? Ask whoever wants the series to look, or write "not looked up" there and into `plan/state.md`: it is done before a film is shown to anybody) | no `<…>` is left, and they have seen what the producer proposed: nowhere is it cheaper to change who the character is. (A yes in advance: step 3) |
| 3 | **The character page:** who he is, how he behaves, his looks in words, his voice, the rules of all his content | the producer | `components/brands/<code>/brand.md`, from `input/character.md` and the template `plan/series/character-page-template.md`, version 1.0. **Each picture that was given (`ref/…`) stands on it by its path, with what in it counts:** whoever draws him is given only those. No file of a kit and no name of a kit's drawing: those are the kit card's | the owner has read it and says OK: the character is the brand, and the brand is theirs. No program records this OK: their words go into `plan/log.md`, word for word (it may be read with his first large stills, step 11). **An OK given in advance ("you decide, I look at it later"), or without a look, is written down as that:** who said it, when, and that they have not seen him; and `plan/state.md` keeps it open, so that he is shown to them before the next film |
| 4 | **The story canon,** with what exists before any story | the producer | `python3 src/story/elements.py start <code> --id <his id> --kind character --name "<his name, as the pages call him>" --what "…" --rule "…" --limit "…"`: it opens `components/brands/<code>/elements.md` and enters the main character (called again: every other character, place and thing that the character page names, such as his best friend or his home). The rule says what it does in every story, the limit what it can never do ("it waters its plant every morning"; "it must not get wet itself"). A row the review (step 7) wants otherwise is written again by the same command with `--why "<what the review found>"`, until a story plan is approved (it is read against the canon). The Story writer fills the rest (`elements.py add`, `plan`) | `python3 src/story/elements.py list` shows him |
| 5 | **The setting:** the place, the time, what exists in that world | the producer | `components/settings/<code>-<place>-<time>.md`: the place and the time of `input/character.md`, in the form of `plan/series/setting-template.md`, with `"brand": "<code>"` | the file is there |
| 6 | **The story's order,** `input/<code>-short1.md` (a long story: `<code>-long1`) | whoever asks for the series, with the producer | `python3 src/order.py new <code>-short1`: drafted from the starting order (`components/order-start.md`), with this series' character page named. Fill in every `<…>`; a line that nobody spoke of stays as it is. **A card that the house has not got** (a theme for small children, another app, another look): name the nearest one, say under "The idea" and in the character page's rules what is different, and ask for the card in `plan/core-bugs.md`. Then `python3 src/order.py check <code>-short1` | 0 errors |
| 7 | **The set-up review** (`review_setup`): the pages of steps 3 to 6 are read once, cold, and then held against what was asked for (step 2), before anything is made from them | one fresh general agent (Opus 5.6, max effort; not the role `reviewer`, which looks at films), started by the producer; the producer answers and mends | `plan/series/setup-review.md` (the reviewer's sheet): `python3 src/setupreview.py check`; the reviewer writes `components/brands/<code>/setup-review.md`; the producer answers every finding and mends the pages; the reviewer, resumed, checks the mends that must be made; `python3 src/setupreview.py approve --by producer` (§2a) | the record is a pass; `python3 src/pipeline.py <code>-short1` names the story brief next |
| 8 | **The story plan** (as many seasons as its order says: 4 or 5, or one film alone) | the Story writer | `plan/story/story-writer.md` §5a | the plan is approved by its record |
| 9 | **The empty kit** (VP0 `open_kit`) | the producer | `python3 src/prod/openkit.py <code>` (§3) | `python3 src/prod/rigcheck.py <code>-<style>`: 0 errors, 0 frames |
| 10 | **The first season's order** | the producer | `python3 src/order.py new <code>-s01 --from <code>-short1`: the style, the engine and the file come from the starting order, the kit is the one just opened. Fill in every `<…>`, then `python3 src/order.py check <code>-s01`. Read its production lines against the sheet's part D (`plan/series/setup-review.md` §3) | 0 errors |
| 11 | **The first season** | both modules | `plan/operating-2d-season.md` §3, from its step 3. Its build makes the character first: §4 | the videos |

- **A new series' first order is never copied from another series.** In its own project there is none to copy; `order.py new` drafts it from the starting order.
- **The season IDs** of a series start at `<code>-s01`. The numbers `s98` and `s99` belong to the programs' tests.
- **Log every decision** in the series' `plan/log.md`, and keep `plan/state.md` up to date.

## 2a. The set-up review (step 7)
**Why:** the set-up is written once per series, and everything is made from it. A mistake in it (a mark whose side is said two ways, a part too small for the jokes that hang on it) is written, drawn and animated before anybody sees it. So somebody who did not write the set-up reads it, carefully, before anything is drawn from it.

**It is one step, a function of the main program:** `review_setup`.

| | |
|---|---|
| **Input** | the set-up pack (`python3 src/setupreview.py pack`): the character page, the story canon, the setting, the story's order, and every page that order names; read last: what was asked for, `input/character.md` |
| **Output** | `components/brands/<code>/setup-review.md`: the reviewer's cold read and its numbered findings, each with the producer's answer and, where it must be mended, the reviewer's check; and its record |
| **Who** | one fresh reviewer: a general agent that had no part in writing the pack (Opus 5.6, max effort), briefed with the project folder and the sheet only: `plan/series/setup-review.md`. It is resumed once, to check the mends. The producer answers and mends |
| **Held by** | `python3 src/setupreview.py approve --by producer` writes the record only when every finding has an answer and every `must` finding has the reviewer's `ok` (or is the owner's); `python3 src/pipeline.py` names the step before the story brief, for every series that has no locked script yet |

- **What the producer may mend, and what is the owner's:** a slip of words, a gap, two pages that disagree: the producer mends them (a new version of the page, a line in its changelog). Who the character is, how he looks, his name, a fixed rule: the owner's. Such a finding is answered `owner: <the question>`, and the question goes into the series' `plan/state.md`.
- **The second careful look is the one at his first drawing** (§4, step 3): his large stills go to the film reviewer, the director, you and the owner, in this order, before a move is built; then his model sheet goes to the director and you, with questions of its own (`plan/production/video-production.md` §5a, step 7).
- **Log the run** in the series' run log, like every agent run.

## 3. The empty kit (VP0 `open_kit`)
Once per character and style: `python3 src/prod/openkit.py <code> [--style painted-2d]`. Nothing is drawn here: the kit is opened so that the order can name it, and the first season's build fills it. It is one general step for every series.

| It writes | What it is | Read by |
|---|---|---|
| `components/kits/<code>-<style>/kit.md` | the card, version 0.1: the brand, the style, and where each file below is | every production program, through `src/prod/kitlib.py` |
| the asset register | an empty table | `breakdown.py`, `assets.py` |
| the manual | its header (the canvas, no framing yet) and its empty sections; the build of the character fills the framings (§4) | `sbcheck.py`; the director, the builder, the maker |
| the list of old frames | `rig/regress.json`, empty | `rigcheck.py` |
| the caption styles and the fonts | the starting ones for this style (`components/styles/<style>/kit-start/`), with the fonts' licences; from now on this kit's own files | `sb2ass.py`, `capcheck.py`, `finish.py` |
| the sound palette | a `palette.py` with no sound, built on the shared `src/anim/audio/palettelib.py`; the build's sound lot fills it | each video's `sound.py` |

- **Where the files lie.** The 2D engine finds the drawing code at `components/brands/<code>/rig/`. So a painted-2D kit keeps its files beside the character page, and the card names them. A kit of another engine keeps them in its own kit folder.
- **A brand's one kit needs no mark.** `"for_seasons_without_an_order"` is only for a brand with two kits (a second style).

## 4. The first build: the character himself
The first season's breakdown (VP2) lists the main character under "To build", because the kit's register is empty. He is built by the season's usual build (`plan/production/video-production.md` §5a, step 0), with three differences:

1. **His build order is the lot `hero`, and it runs alone and first** (`breakdown.py --orders` refuses him in any other lot while nobody knows a drawing of him). Every other lot is proved beside him at the season's size. So at VP4 only his order is written; the other orders (his cycles of motion, the things, the scene kit, the sounds) are written after his framings are measured and the owner has seen him. Until then `python3 src/prod/breakdown.py <season> --orders` names the things that are in no order yet, and `python3 src/pipeline.py <season>` shows them as waiting and names his build as the next step. (The storyboards wait for every order anyway.) **His lot is the model:** the character on model with the poses and the controls a maker needs to block any beat as one frame, and his measured framings.
1a. **He is drawn from every side the first season shows, not only from the front** (`plan/production/hero-drawing.md`): a film studio's model sheet is a turnaround. His order lists his `views`, made from the script (§1 there): a season of several films usually shows the front, three quarters or side-on, from behind, and lying down. Each one is drawn as a large still, and each one passes the on-model look before any move is built. A sheet that shows only his front, when the films show his side and his back, leaves these to be invented inside the season, in a hurry. **One film alone may show him from one side only:** then that side is drawn, and the others come with the season that needs them (each drawn view costs about as much as a small film).
2. **He is ordered from words:** his looks on the character page, the look card, the style sheet, and the moves the breakdown's section 4 lists. **Drawings of him that were given** (`ref/…`; the character page names them beside his looks, with what in them counts) go into his order too: they show who he is, the words say what must always be true of him, and the style sheet says how he is built here. He is drawn anew in this style; no given picture goes into a film. The order also asks for his measured framings: how big he is in each camera and where his face is. The builder's report carries them in a "Framings" block, and `python3 src/prod/assets.py register` writes them into the manual's header; the storyboards are checked against them.
3. **The first approval sets the model.** The director judges him against the looks in words, the given drawings (if any), the look card and the style sheet, **and checks each one-sided mark against the character page by his own side** (facing screen right he shows his own right side; no program can check a side, only this look and the owner's). **This is the second careful look of a new series** (the first is the set-up review, §2a): who looks at him, in which order, and the six questions of this look stand in `plan/production/video-production.md` §5a, step 7. **The owner sees his large stills as soon as they have passed, before a move and before any other lot is built,** and their yes goes in by program: `python3 src/prod/herocheck.py <season> hero --known <his plain view> --by producer --note "<their words>"` (`pipeline.py` names it as the next step; `accept.py build` asks for it). This is the one place where production waits for the owner, once per character and style (a yes given in advance goes in the same way, and the note says so: §2, step 3). From then on his look never changes: `python3 src/prod/rigcheck.py <kit> --add <content_id>:<times>` stores frames of his first finished video, and every later build is held to them.

## 5. Many series at the same time
**The danger:** an agent of one series reads, uses or changes a file of another, or changes a tool under another's feet.

**Wall 1: a project holds nothing of another series.** Held by the folders and by programs.
- **Each series has its own project folder and its own git.** No path inside it leads to another project.
- **The door:** a program started in a project stops when anything it is given names another series: a season, an episode, a video or a story (in any case, also inside a longer text), a brand or a kit, or a path that lies in another project. It stops, too, when a file of another series lies in this series' places, or a link leads anywhere but to the core. In the core, no program works on any season (`src/common/projectlib.py`).
- **`python3 src/house.py verify`** looks at every file of the project: each is this series' own in one of its places, or a link to the core. It finds a name that carries another series' ID at any depth, a setting whose header names another brand, and a link that leads elsewhere.
- **A page names only paths inside the project:** a kit card or an order that names a path with `..`, a path from the top of the disk or a link out is refused (`kitlib.py`, the order check).
- **What these do not hold:** a page of another series copied in under this series' own name and code, which only a reader of the page can see; and somebody who means to get round them.
- **The order names one series:** the check refuses an order whose story, characters, setting, canon, brief, script or kit belongs to another brand code.
- **A video's own files name no file of another series** (`vcheck.py`, check `series`).

**Wall 2: a thing of another series is never used where it lies.** A rule, with a program behind it.
- When a story needs something another series has drawn, it is in this script's cast like any thing. The breakdown lists it under "To build", and the builder draws it into this series' kit.
- An agent never opens another series' project folder, not even as an example (the rule is in every agent file). Each agent is told its project folder in its brief and works only inside it.

**Wall 3: the core is not changed while films are made.** Held by programs.
- The programs, the rule pages, the agents and the library are the core's, once, for every project, with the hash of each file in the core's `version.json`. Every program stops, in every project, when one was changed without a new version, or when a file was added beside the programs or the agents; it names the file.
- When one stands in the way, the project writes it down (a tool limit, or `plan/core-bugs.md`) and goes on in the craft way if it can. An update of the core mends it for every project (the house's start page, "Update the core").

**One Claude, one project.**
- **A producer works in one project folder** at a time, and starts there. A second series at the same time is a second producer in the second folder.
- **A Claude that was started elsewhere** names the project's folder in every command and in every agent's brief, and never works on two series in one step.
- **The graphics card is shared.** Two whole videos rendered at the same time come out the same as alone, frame for frame; each only takes longer.
