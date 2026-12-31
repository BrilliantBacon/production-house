<!-- Working rules: how to make a 2D season of a series, in its project, for a Claude that starts cold, from the input page to the output folder. One page; every step points to the page that rules it. -->

# Make a 2D season: start here

> **Who this is for:** the Claude that makes a season of one series, in that series' project folder, while other series are made in theirs. You are the **producer** of this series: you run every function, talk to the owner and commit.
>
> **Where you are:** in the project (`series.json` says which series; `plan/state.md` where it stands). Every path on this page is counted from that folder. The programs, the rule pages, the agents and the library in it are links to the core, one for every project: never edit them (the house's start page, `CLAUDE.md` at its top).
>
> **What this page is:** the order of the steps and the commands. The rules are in the pages it names; they win over this one.
>
> **A series with a new main character** starts on another page: `plan/operating-new-series.md` (its project and its first set-up). It also says how several series are made at the same time (its §5).

## 1. Read first (in this order)
1. The house's start page (`CLAUDE.md` at the top of the house), then `plan/state.md`.
2. `plan/production/producer.md` §0, §1, §1a, §1b, §1c: you, the order page, and the crew (the seven agents of a season).
3. `plan/story/story-writer.md` and `plan/production/video-production.md`: the two modules. Read §1 to §4 of each now, and their §5 when you reach it (long pages: read them by section).
4. The lessons: `plan/lessons-story.md`, `plan/lessons-production.md`.

## 2. Is everything here? (five minutes)
```
git status --short                                        # nothing
python3 src/house.py verify                               # this project is whole, and the core is as it was released
python3 src/prod/render.py --check-machine                # 0 errors
python3 src/prod/rigcheck.py <the series' kit>            # 0 errors: every old frame draws as before
```
The programs' tests belong to the core: they ran before it got its version. A fault in the core is not yours to repair: write it down (§5) and tell the owner.

## 3. The season, step by step
**After every step: `python3 src/pipeline.py <season_id>`.** Its line `next:` names the next function and its command. When it and this table differ, it is right.

| # | Step | Command or agent | The page that rules it |
|---|---|---|---|
| 1 | **The input:** the order page of the season, `input/<season>.md` | `python3 src/order.py new <season> --from <the last season of that kind, short or long>` (a story's first season: `--from <the story>`) | `producer.md` §1b |
| 2 | It is filled in by whoever asks for the films, or by you with them: a test or a real season, who watches, the app, how many and how long, the idea in their own words. Ask only what is still open | `python3 src/order.py check <season>` (0 errors) | `producer.md` §1b |
| 3 | **The Story writer:** brief → season plan → the story reviewer → approval → (a long season: the outline, the same way) → script draft → the cold reader → approval → **lock** | the writer, the story reviewer, and one fresh cold reader for the script (`producer.md` §1c); `storycheck.py`, `approve.py`, `elements.py`, `lockscript.py` | `story-writer.md` §5b |
| 4 | Production receives the script | `python3 src/prod/seasonsetup.py <season>`, then `python3 src/prod/breakdown.py <season>` | `video-production.md` §5a |
| 5 | The staging sheet (a long season: and a page for each episode), the build orders, the build, the storyboards. **A new view of the hero** (a side, a pose or a look no accepted drawing shows) is a design job of its own: large stills, looked at by the film reviewer, then by the director in the film's own shots. A long video is also laid out, shot by shot, from the scene kit, and its storyboard gets its needs list | the director, the character drawer, the set drawer, the film maker (a long video's layout), the film reviewer (a new view); `herocheck.py`, `accept.py`, `rigcheck.py`, `kitcheck.py`, `assets.py`, `sbdraft.py`, `sbcheck.py`, `layout.py`, `needs.py` | `video-production.md` §5a; `hero-drawing.md`; `storyboard-long.md` §7b |
| 6 | **The pilot** (episode 1): block → the director looks → animate → sound → finish → check → **the review of the finished film, and the mends it asks for** → accept: by that it is in the output | the film maker; the director's one look; `review.py`; for a long film the film reviewer first, then the producer | `video-production.md` §5b; `review-recipe.md` |
| 7 | The other episodes, one after the other | the same agents, resumed | `video-production.md` §5b |
| 8 | **The output:** `output/<season>/`, with the script, the finished films, their covers and the facts page. Each film went in when it was accepted (steps 6 and 7); you look that the folder is whole | `python3 src/output.py <season> --check` (0 errors) | `producer.md` §8 |
| 9 | **The owner is told** that the films are there, and what to listen for (the video list). No OK is asked for, and nothing waits for one. What they say of a film is recorded whenever it comes; a mend is the film's next version | `storypack.py <season> --videos`; `accept.py owner <content_id> OK\|FIX\|DROP --note "<the owner's words>"` | `video-production.md` §5c |
| 10 | The lessons of the season, and the faults of the core it met | `plan/lessons-story.md`, `plan/lessons-production.md`, `plan/core-bugs.md`; `toollimit.py list --state open` | `video-production.md` §5c |

- **The next season ID** is the highest one in `components/stories/` plus 1. The numbers `s98` and `s99` belong to the programs' tests.
- **The agents are the season's crew** (`producer.md` §1c; for one short film alone it is three, the same section): seven, each started once and resumed for every later job of its role; at most three at the same time. Each call runs on Opus 5.6 at max effort, gets file names and not their content, has a number of steps, and is logged in `plan/run-log.md` with its counted tokens (`python3 src/tokens.py --crew <season>`).
- **The story is never changed by production.** A beat that cannot be made goes back as a request.
- **Commit after every step,** in this series' own git, locally. Never push. Log every decision in `plan/log.md`, and keep `plan/state.md` up to date.

## 4. What you get from the order, and what you never read
`python3 src/order.py files <season> --part story` and `--part production` list the files of each module. The Story writer is never given a kit, a style sheet or a manual: what today's drawings can't do is no limit on a story.

## 5. Your project, the core, and the other projects
| | Your project | The core | Another project |
|---|---|---|---|
| Folder | the folder you work in, its own git | `core/` in the house (`../../core`), in the house's git | its own folder in `projects/` |
| You write | this series' own files: `input/`; `components/brands/<code>/`, `settings/<code>-…`, `kits/<code>-…/`, `stories/<code>-…/`, `series/<code>-s…/`; `content/<code>-s…/` (the kit and its register by the builder and `assets.py`; the story canon by `elements.py`); `plan/state.md`, `plan/log.md`, `plan/run-log.md`, `plan/tool-limits.md` (by `toollimit.py`), `plan/core-bugs.md`, the two lessons pages | nothing while films are made | nothing |
| By program only | `output/` (a film's acceptance), every `records.jsonl` | `version.json` | |

- **A program or a rule stands in your way:** go on in the craft way and write it down: what a tool cannot do, `python3 src/prod/toollimit.py add …` (`video-production.md`, rule 7); what is wrong in a program or a rule page, one row in `plan/core-bugs.md`. **Never mend the core from here:** every program stops as soon as one of its files was changed without a new version, in every project.
- **A fault that stops the season:** tell the owner. They stop the other Claudes, and the core is updated (the house's start page, "Update the core"). Then you go on where you were: what was approved keeps its approval, and the season's view names what the new version asks for.
- **A thing another series has** (a prop, a place, a sound) is built again here, by an order, into this series' kit.
- **The graphics card is shared:** if a render is much slower than usual, another project is rendering. Wait, or tell the owner.
