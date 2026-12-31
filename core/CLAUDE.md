# CLAUDE.md: the core of the production house

This page is for a Claude that **changes the core**. To make films, do not work here: read the house's start page (`CLAUDE.md`, one folder up; its text is `START.md` here) and work in a project.

## What the core is
The two modules of the house, once, for every project: the programs and the drawing engine (`src/`), the rule pages (`plan/story/`, `plan/production/`, `plan/series/`, the two operating pages, `plan/conventions.md`), the agent roles (`agents/`; a project has them as `.claude/agents/`, where Claude looks for them) and the shared library (`components/`). A project has no copy: it reaches all of it through links with the same names (`core.json` lists them). **One change here reaches every project at once.** The core holds no series, and no season can be made here: the programs refuse.

**The core can be given to anybody, and no character goes with it:** who the films are about is an input (`input/character.md` of a project). So nothing private may stand in the core, on the pages at the top of the house or in the words of a commit: no name, title, ID, drawing or story of a project, no word of the owner, no decision, no past case, nothing about one computer (its system, its card, its paths: what only one computer needs is an input, `plan/production/runbook.md` §1). All of that belongs to a project, and `plan/conventions.md` says on which page.

## Before a change
1. **The owner says yes, and stops every other Claude.** Then you are the only one at work in the house.
2. **Read what the projects wrote down:** the open rows of `plan/core-bugs.md` and of `plan/tool-limits.md` in every project (`python3 src/house.py list` names the projects and counts the faults), and their two lessons pages.
3. **Read the newest words of the owner about the house,** when some were written down (`python3 src/house.py list` says where). They win over every page; the newest win. Which page wins after that: `plan/conventions.md`.

## The change
- **The model is a film studio.** The two modules are the Story writer (`plan/story/story-writer.md`) and Video production (`plan/production/video-production.md`), each a class of functions: every step has a named input and a named output, and the output of one is the input of the next. A design question is decided by how a film studio works.
- **One module at a time.** Say which module and which function a change belongs to. The same process is the same function; another way of thinking is a parameter of it (a format is a pack: `plan/story/packs/`). There is never a function for one series: what a new series needs is an object that a general step makes.
- **Three kinds of faults:** inside one function; from its input; between two functions. The kind says where the mend belongs.
- **A fault is mended in the process,** never by hand in the work of a series.
- **Every mend is really tried before it is claimed:** on the real page or film (a copy of it), and a drawing is looked at large. Where the core has tests (`src/tests/`), a change brings one of its own, written as their page says; a test alone is no trial.
- **What is finished stays the same.** After a change of a module the finished formats still come out as they were. An approval that was given stays valid.
- **One fresh agent looks at a version that changes what may pass,** before its release: it gets the whole difference to the last version, and not your reasons. It asks what passes now that must not. And it reads every added line for what tells something of a project: whoever has just worked on a story writes its things and its seconds into an example without noticing, and no program finds that.
- **The recipe names nothing of one series:** no series, season, film, character, thing or place, no call of one kit, no dated case, no bug number, in any rule page, agent file, card or program's words. What is true of one series is its input; what happened once is a record.
- **A picture of the core shows places and things only, and nobody in it:** a character is somebody's, an invented one too. No program sees who is in a picture, so it is looked at large.
- **Paths in a working page** are counted from a project's folder. A place that is in the core only is written `core/…`.
- **Every input of a module is on the order page** (`INPUTS` in `src/common/orderlib.py`). A module reads nothing else. The one input that comes before the first order is the main character: `input/character.md`, of which the set-up makes the pages that the orders name.
- **A program serves the work:** it never stops something that is right without a way on (a tool limit, a sign-off after a look at the real thing). Never signed off: the story, the fixed rules, the licences, the loudness.
- **The libraries and the Python** (`requirements.txt`, `src/anim/package-lock.json`): a newer version comes in with an update of the core only, one library at a time, and when every test passes with it, every old picture is the same, and the sounds of finished films are the same file. Python: the tests pass on the oldest one that the house's `README.md` names, and on the newest one.
- **A card of the library** gets a new version when it changes how a film looks, sounds or reads; an order names a card by its version. A change of words keeps the version.
- **A new kind of page or program** is also a line in `core.json` (`files`: what makes a version; `links`: what a project has a link to; then `python3 src/house.py links` before the commit).
- **A design** (a new workflow, a new kind of component) is written down and read by a fresh sub-agent before it is built. Which model, how many at once, and what is counted: the house's start page.
- **Log every decision** in the same turn, where `plan/conventions.md` says. In the core stays one line for each version: the note you give it. Write to the owner in plain words.

## The new version
Commit in the house's git (never push unless the owner asks). A commit's words go out with it: they name nothing private either. Then:
```
python3 src/house.py release --note "<what changed, in one line>" --stopped
```
It looks for private words in all that is shared and in what was committed since the last version, runs the tests where the core has some, draws the old pictures of every project again (this takes some minutes: run it in the background), and only when all pass writes the new number (`version.json`, a tag `core-v<n>`), the start page at the top of the house, and the links a project lacks. Until then every program of every project stops: a core that was changed has no number. (Was this house downloaded, and changed here? Take in the newer versions from there first, `git pull`, then release: the numbers go on from theirs.)

Then write the version into the state of the rows you mended (`plan/core-bugs.md` in the projects; `python3 src/prod/toollimit.py set … fixed`, run in the project), and tell the owner what changed: they start the others again. **A session that stayed open keeps the agent roles it began with:** it is closed and started anew.

**Long work** (a new kind of film) is done in a work folder outside the house, on its own branch, and comes in as one update: `git worktree add <a folder outside the house> -b <name>`. A copy like that works on no real project.

**Words of a project that must never stand here:** `release` and `verify` know a project's code, its IDs, its name, its titles, its canon, its kit's own calls, its sounds' names and the captions of its films by themselves. (They know words, not scenes: a scene is for whoever writes the example.) Any other word goes into its `series.json`: `"private_words": ["…"]`. A word of it that is an ordinary one, and may stand here: `"public_words": ["…"]`.

## What lies where
```
core.json, version.json   what the core is made of; its version (written by house.py release only)
START.md                  the start page of the house (its copy at the top of the house is what every Claude reads)
agents/                   the six roles
plan/story/, production/, series/, conventions.md, operating-*.md     the working rules
components/               the shared library
src/                      house.py, order.py, pipeline.py, output.py, setupreview.py, tokens.py; common/, story/, prod/, anim/ (the 2D engine, the sound library), video/
```

## What the house can make
Seasons of short films; seasons of long ones, episode by episode (what is not built there: the end of `plan/production/storyboard-long.md`); photo posts (`plan/production/maker-checklist.md` §4). All of it is drawn by one 2D engine.
- **Another format** needs its pack, its storyboard rules and its card.
- **Another engine** needs its card and its entry in `src/prod/renderlib.py` (`components/engines/canvas-2d.md` says what it must give).
