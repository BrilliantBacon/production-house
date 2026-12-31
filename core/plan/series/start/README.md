# {{name}} (`{{code}}`): a project of the production house

One series, one project. This folder holds everything of the series `{{code}}`: its input, its work and its output, and nothing of any other series. The programs, the rule pages, the agent roles and the shared library are the core's, once for every project: `src`, `plan/story`, `components/looks` and the like are links to `../../core`.

| Folder | What lies there |
|---|---|
| `input/` | what is asked for: `character.md`, who the main character is (once, before anything else); then one page for a story and one for each season (`python3 src/order.py new {{code}}-short1` writes the first, with its blanks) |
| `output/` | what comes out: for each season its script and its films, with their covers and their facts, each film as soon as it is finished. Only the programs write here |
| `plan/` | where the work stands (`state.md`), every decision (`log.md`), the agent runs, the tool limits, the lessons, the faults of the core that were met (`core-bugs.md`) |
| `components/` | its character, its settings, its kit, its stories (plans and scripts) |
| `content/` | the work on its films: storyboards, scenes, sounds, reviews, renders |
| `ref/` | pictures and notes it was given, if any (pictures of the character are named on `input/character.md`) |

- **Start here:** the house's start page, `../../CLAUDE.md` (how the work goes, for every project), then `plan/state.md` (where this one stands).
- **Nothing of the core is changed from here.** A fault in it goes into `plan/core-bugs.md`.
- **Check the project:** `python3 src/house.py verify`.

Made on {{date}} with the core at version `{{version}}`.
