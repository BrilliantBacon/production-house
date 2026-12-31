# Conventions

## Paths and words
- **A path on any page is counted from the project's folder** (`projects/<code>/`). The core's programs, rule pages, roles and library stand there under the same names, as links: `src/…`, `plan/story/…`, `plan/production/…`, `components/formats/…`.
- **`core/…` is counted from the top of the house.** It names what stands in the core only: how the core is changed, and its tests. No step of the work needs them.
- **"He" and "the hero"** on a page are the main character of any series, whatever it is: an animal, a person or a thing. `input/character.md` says who.
- **The house** is the whole folder; **the core** is what all projects share; **a project** is one series with its input, work and output; **a user** is whoever asks for films. **The inputs** are pages in `input/`: **who the main character is** (`input/character.md`, once for a series; the character page is made from it) and **the order page** of each season and each story (`input/<id>.md`). **The output** is `output/<season_id>/`.

## The house's own book
What is said and decided about the house itself: the owner's words about how it works, word for word and with their date; the decisions about the core; its designs, their reviews, the past cases. **None of it is part of the core:** the core says how the work is done, and it may be given to others. It stands in `plan/house/` of one project (`python3 src/house.py list` names it). No step of the work needs it; it says why. A house without such a folder has no book yet: it is made in the project where the first word is said.

## Which document wins
1. **The owner's words** win over every document; the newest win. About a series they stand in `plan/log.md` and `plan/state.md`; about the house in **the house's own book** (above).
2. Then the **components** in `components/`.
3. Then the working rules in `plan/story/`, `plan/production/` and the code in `src/`.
4. A document with a **"Status (date)" banner** at the top is history. Its banner says what replaced it and what is still valid. Don't follow the replaced parts.

When two documents disagree, follow the higher one, and write the fault down (`plan/core-bugs.md`): the lower one is mended in the next update of the core.

## Tags for a claim
- `[✓]` = verified by a Claude research or review agent, or tested in a session.
- `[G]` = from one outside report only: plausible, but **confirm it before you use it**.
- `[⚠]` = conflicting or uncertain: flag it, don't state it as fact.

A platform's rules, its safe zones and its labels change: say "look it up again" instead of stating them as permanent.

## Rules
- **Log every decision in the same turn:** about the series in `plan/log.md`; about the core in the house's own book. Answers given in question pop-ups are not saved anywhere else.
- **What a project was given** (`ref/`: pictures, notes, sounds) is never edited.
- **Banner rule:** when a document is replaced in full or in part, add a status banner at its top:
  `> **Status (YYYY-MM-DD): SUPERSEDED / PARTLY SUPERSEDED** by <file>. Replaced: … **Still valid:** …`
  Don't delete history documents.
- **Detail designs get an independent review.** A design (a workflow, a new kind of component) is reviewed by a fresh sub-agent before it is built. The review lies beside the design.

## The recipe, and what it is given
The recipe is written once, for every series. What belongs to one series is an input of it; what happened once is a record. The three never stand in one page.

| | What it is | Where it stands |
|---|---|---|
| **The recipe** | how the work is done, for any series: the steps, the roles, the forms, the checks, the craft, the starting numbers | the core's working files: the rule pages (`plan/story/`, `plan/production/`, `plan/operating-*.md`, `plan/series/`), the agent files (`.claude/agents/`), the shared library (`components/formats|platforms|themes|looks|styles|engines`, `components/rules.md`, `components/order-start.md`), the guides beside the programs, and what the programs say |
| **The input** (the context) | what is true of one series, one season, one film, one character, one kit | the project's own pages: who the character is (`input/character.md`), the order page (it names every input), the character page, the canon, the setting, the kit card and its manual, the script, the staging, the storyboard, the brief of a call |
| **The record** | what happened once: a past case, its date, its numbers, the fault that made a rule | the project's log, its lessons, its run log, its reviews; about the core: the house's own book |

- **A recipe page never names** a series, a season, an episode, a character, a thing or a place of one series, a call of one kit, a dated case or the number of a bug. An example is a blank (`<code>-s01e001`, `<the thing>`) or a general one that fits any character.
- **What an agent needs to know of a series reaches it as input:** the order page names it, the brief points to it. If a step seems to need a series' fact inside the recipe, an input is missing: add the input.
- **A rule that comes from a case is written as the rule,** with its reason in general words ("a pose that lasts under three pictures reads as a flicker"). The case itself goes into the decision log or the lessons.
- **A recipe page has no changelog.** What changed, when and why is in git and in the house's own book. (The cards of the shared library keep their version and their changelog, because an order names a card by its version.)
- **Held by a test** of the core, over every page, card and program that makes a version of it.

## Folders of a project
| Folder | What goes in it | Whose |
|---|---|---|
| `input/` | `character.md`: who the main character is (once); the order pages: one for each season, one for each new story | the user's |
| `output/` | one folder for each season with finished films | written by program only |
| `plan/` | `state.md`, `log.md`, `run-log.md`, `tool-limits.md`, `core-bugs.md`, the two lessons pages | the project's |
| `plan/story/`, `plan/production/`, `plan/series/`, this page, the two operating pages | the working rules of the two modules: `story-writer.md` and `video-production.md` (the class pages), `producer.md` (the main program), the forms, the checklists, the craft guides | links to the core |
| `components/` | the character (`brands/`), its settings, its kits, its stories (the Story writer's pages and the locked scripts), its series pages | the project's |
| `components/` `formats`, `platforms`, `themes`, `looks`, `styles`, `engines`, `rules.md`, `order-start.md` | the shared library | links to the core |
| `content/` | what Video production works on: one folder for each season (`season.md`, the breakdown, the staging sheet, the build), with one folder for each episode (the storyboard, one subfolder for each content piece) | the project's |
| `ref/` | what the project was given, for reference only: also drawings of the character | the project's |
| `src/` | the programs: `order.py` (the input), `pipeline.py` (where a season stands), `output.py` (the output), `house.py` (the projects, the core's version), `common/` (shared by both classes), `story/`, `prod/`, `anim/` (the drawing engine and the sound library), `video/` (finishing) | a link to the core |
| `.claude/agents/` | the sub-agents' roles: `writer`, `reader` (the Story writer); `director`, `builder`, `maker`, `reviewer` (Video production). Seven agents make a season: `plan/production/producer.md` §1c | a link to the core |

## Components
- **The order page names them** (`input/<season_id>.md`): every input of both modules, by name and version. The kinds: **brand** (the character), **theme** (the audience, the tone, the words), **format** (short, long, photo), **platform** (how a piece is fitted to it), **setting** (the place and the time), **look** (half a page and a picture), **style** (how a look is built), **kit** (a brand built in a style: where every drawing file is), **engine** (the program that draws), and `components/rules.md` (the fixed rules, once).
- Every component and content file is **Markdown with one ```json header block** (the part tools read).
- Components carry a version, `"version": "major.minor"`, and a **Changelog** at the end.
  - **Major** = changes how new pieces look, sound or read.
  - **Minor** = adds or rewords only.
  - Every change gets a changelog line: what, why, source (owner note + piece ID, a finding from the numbers, or a fix).
- **A season is a series with one format** (`plan/production/producer.md` §1a; its production file is made by `src/prod/seasonsetup.py`). A test that is thrown away uses `s90`–`s97`; a test the owner may keep takes the next number (`s98` and `s99` are kept for the programs' tests).
- A content piece is **frozen when it is finished** (accepted: from then on it stands in the output). Any later change is a new piece with a parent, a mend that the owner asks for too.

## IDs
File and folder names are the IDs. Numbers inside an ID sort as numbers, not as text (e1000 comes after e101).

| Thing | Form | Example | Notes |
|---|---|---|---|
| brand | 2 to 4 small letters | `<code>` | the project's folder has the same name |
| story | `{brand}-long{n}`, `{brand}-short{n}` | `<code>-short1` | a story plan (4 to 5 seasons; one film alone: 1) |
| season (series) | `{brand}-s{nn}` | `<code>-s01` | `s00` = one-off pieces |
| episode | `{season}e{nnn}` | `<code>-s01e003` | 3 digits; a dropped episode keeps its number |
| storyboard | `{episode}-{format}-sb{n}` | `<code>-s01e003-short-sb2` | one ID for each version |
| content piece | `{episode}-{format}-v{n}` | `<code>-s01e003-short-v1` | the folder and the final file. Until the film is accepted, fixes stay inside one version; after that, any change is the next free number |
| setting, kit | `{brand}-{words}` | `<code>-<style>` | a file or a folder of that name |
| component version | `major.minor` | `1.0` | an input names it as `<id>@<version>` |
| version of the core | `core-v{n}` | `core-v1` | a tag in the house's git |

## Git
- Local repositories: one at the top of the house (what everybody shares), one in each project. **Commit at the end of each work step; never push unless the owner asks.**
- Films, sounds and renders are not tracked: they are kept as files on disk, or made again. Owned sound files in `components/brands/*/sound/files/` are the exception.
- Commit messages end with the co-author line given in the session.

## Language
- Write to the owner in plain English: short sentences, no word that only a programmer knows. What else this owner wishes (their language, their hours) stands in the project's `plan/state.md`. The owner's pronouns are they/them, as long as nobody said otherwise.
