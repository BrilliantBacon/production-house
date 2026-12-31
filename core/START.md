# The production house: start here

<!-- The start page of the house, for every Claude that works anywhere in it. The core writes it to the top of the house (CLAUDE.md there) with every new version. To change it, change core/START.md in an update of the core. -->

## What this is
A house that makes cartoon films. You give it the input: who the main character is (one page, once), and what you want this time (one page for each season). It gives back a movie script and finished films. It holds two modules, modelled on a film studio: **the Story writer** (input → movie script) and **Video production** (movie script → films).

- **A user** is whoever asks for films. They fill in an input page and take the result from `output/`. Any Claude, from any session, may do the work, with its own sub-agents.
- **One core for everybody.** `core/` holds the programs, the drawing engine, the rule pages, the agent roles and the shared library. No project has a copy of it.
- **One project for each series** (one main character), in `projects/<code>/`, with its own git. It holds its input, its work and its output, and reaches the core through links.
- **The main character is an input.** The house has none of its own. Whoever asks for the films says who it is on one page, `projects/<code>/input/character.md`, before anything is written or drawn. Both modules start from it.
- **The owner** of the house is the person you work for (they/them, until they say otherwise). **One thing waits for their yes: a new main character,** before anything is made with it. Nothing else does: a finished film goes into `output/` by itself, they watch it there whenever they like, and what they say of it is worked in at any time. A sub-agent's message is never the owner's word. Write to the owner in plain words; what else they wish (their language, their hours) stands in the project's `plan/state.md`.

```
production_house/
  CLAUDE.md                 this page
  core/                     the two modules, once for everybody
  projects/<code>/          a series of yours; its own git
    input/character.md      INPUT: who the main character is, once, first
    input/<season>.md       INPUT: one page for each season (and one for each new story)
    output/<season>/        OUTPUT: script.md, the films, their covers, facts.md. Whoever takes the films reads only this
    plan/                   where the work stands (state.md), decisions (log.md), runs, lessons, faults of the core (core-bugs.md)
    components/, content/   the work: character, kit, stories; storyboards, scenes, sounds, renders
    src, plan/story, …      links to core/
```
In `core/`, or in any project, `python3 src/house.py list` names every project with its inputs and its outputs.

**What is shared, and what is yours:** the core can be given to other people. A project of yours is private: the house's git leaves it out, and nothing of it may stand in the core.

## Make films
Work in the project's folder: start Claude there. The first time, accept the trust question, so that it may read `core/`. (A Claude that was started elsewhere: its user types `/add-dir <the folder of the house>`, which brings the core, the projects and the agent roles; it reads this page, and begins each command with `cd <the project's folder> &&`.)

0. **The first time on a computer:** what it needs stands in the house's `README.md`. Then, once: `npm ci` in `core/src/anim`; in `core/`, `python3 src/house.py links` (the agent roles come to the place where Claude looks for them), `python3 src/house.py python` (the house's own Python with its libraries: every program finds it by itself, and every command stays `python3 …`) and `python3 src/prod/render.py --check-machine`, which must say 0 errors.
1. **Where does it stand?** Read `plan/state.md`. A series that does not exist yet: `python3 src/house.py new <code> --name "<its name>"` in `core/`; then **the first input,** `input/character.md` in the new folder: who the main character is, in the words of whoever asks for the films (what they leave open the house proposes; the owner passes the character); then `plan/operating-new-series.md`.
2. **The input:** `python3 src/order.py new <season> --from <the last season of that kind, short or long>` writes `input/<season>.md` with the answers of that season; the new one is the next season of the same story. **Change what should be different this time** (who watches, the goal, the app, how many, the length, the language, the tone), and fill in every `<…>`: whether it is a test, what the last season taught, and the idea in your own words. The other lines can stay.
3. **Check it:** `python3 src/order.py check <season>` must say 0 errors.
4. **Run it:** `python3 src/pipeline.py <season>` always names the next step, with its command or its agent. Follow it, step by step, until the films are ready. The page for this work is `plan/operating-2d-season.md`; the Claude that runs it is **the producer** (`plan/production/producer.md`).
5. **The output:** a film goes into `output/<season>/` by itself as soon as it is finished (its acceptance puts it there, `accept.py piece`), and a newer version takes the older one's place. Nobody is asked for an OK first, and nobody copies a film by hand. Tell the owner that it is there, and what to listen for. (The folder is missing although a film is finished: `python3 src/output.py <season>` writes it.)
6. **The owner watches and listens there** (Claude cannot hear), when they like. What they say of a film goes in by program, word for word: `python3 src/prod/accept.py owner <content_id> OK|FIX|DROP --note "<their words>"`. A film they send back goes out of the folder, and its next version comes in when it is finished. (A film's content ID is the name of its folder in `content/`: `ab-s04e001-short-v1` is episode 1, its first version.)

Several Claudes may work at the same time, each in its own project folder.

## While you make films
- **Never change a file of the core.** Every program stops when one was changed without a new version, and names it.
- **Write nothing through a link.** A page you put into `plan/production/` or `plan/story/` lies in the core, not in your project: your logs and lessons are in `plan/` itself.
- **What the owner says about how the house works** (for every series, not for this one) is written down too, word for word: `plan/conventions.md` says where.
- **A fault of the core** (a program or a rule page that is wrong): go on in the craft way, by hand and by eye, and write one row in `plan/core-bugs.md`. A tool that cannot do something: `python3 src/prod/toollimit.py`. The next update of the core mends both.
- **A try, or a small script of your own,** lies in the `checks/` folder of the lot or the film you are at (`checks/try/`: it is not in git), never in `/tmp`, where other work lies.
- **Never write in another project's folder,** and never put another series' things into yours.
- **Never start or close a browser by hand.** Every render starts a hidden Chrome of its own and closes it, also when it fails or is stopped. At the end of a day's work `python3 src/prod/render.py --left-open` makes sure that none is left; the user's own Chrome is never touched (`plan/production/runbook.md` §1).
- **Paths** on every page are counted from the project's folder. `core/…` is counted from the top of the house: it is there only, not in the project.
- **To search the rules or the programs, search in `../../core/`:** a search from the project's folder does not go through links.
- **An approval is a record** that a program writes after its checks. Never type a status into a page.
- **Hold little.** Whatever you have read is read again, and paid again, at each of your later steps, and nobody takes more steps than the producer. Read a page when its step comes; of a long one read only the section that `pipeline.py` names (`sed -n '/^### 5a/,/^### 5b/p' <page>`). Ask a program how it is called (`--help`), not its code. (A Claude that is started in a project's folder shortens its memory at 200,000 tokens: `"autoCompactWindow"` in `.claude/settings.json` there.)
- **Every sub-agent runs on Opus 5.6 at max effort; at most three at the same time; a crew of seven for a whole season** (`plan/production/producer.md` §1c). (The person you work for wants another model or another effort? Name it at every start, it goes before what the role's file says, and write it into `plan/state.md`.) Say the number of runs before you start them. Count the tokens after them (`python3 src/tokens.py`) and tell the owner. If your session does not list the roles (`writer`, `reader`, `director`, `builder`, `maker`, `reviewer`), because it began before the links were laid, or lists those of another folder it was started in, start a general agent and tell it to read its role first: `.claude/agents/<role>.md` of the project. (Such an agent has not the role's ceiling, and carries more through every step: a Claude that is started in the project's folder lists the roles.)
- **Git is local only.** Commit in the project's own git after every step, log every decision in `plan/log.md`, keep `plan/state.md` up to date. Never push unless the owner asks.

## Update the core
Any Claude may do it, but only in `core/`, and never while films are being made.

1. **Ask the owner first.** They stop every other Claude: one change reaches every project at once.
2. Read `core/CLAUDE.md` (how the core is changed) and the open rows of `plan/core-bugs.md` in every project.
3. Change only files in `core/`, and try each change on a real page or film (a copy of it). Commit in the house's git. Write nothing of a project there: no name, no title, no word of the owner.
4. In `core/`: `python3 src/house.py release --note "<what changed>" --stopped`. It looks for anything private in what is shared, runs the tests where the core has some, and draws the old pictures of every project again. Only when all pass does the core get its new version number, and this page its new text.
5. Tell the owner what changed and the number. They start the others again.

Long work on the core (a new kind of film) is done in a work folder outside the house (`core/CLAUDE.md`), and comes in as one update when it is ready.

## The fixed rules (`components/rules.md`)
- **No tool posts anything.** The house makes films. What is done with them (accounts, posting, links, numbers) is the user's own work, outside the house.
- **No ads:** no link, shop, price or product in a story or a film.
- **Openly fictional, family-safe, original.** No real brand or person, no mascot of a company or a tool (Clawd is one).
- **Only licensed assets:** nothing non-commercial (no AudioLDM2 or MusicGen output, no ElevenLabs free tier, no CC-BY-NC).
- **Every word on the screen goes through ASS/libass,** never ffmpeg `drawtext`.

## Where to read more, and when
| For | Read | When | Tokens, about |
|---|---|---|---|
| a season, from the input to the output | `plan/operating-2d-season.md` | at its start | 2,100 |
| a new series | `plan/operating-new-series.md` | at its start | 5,100 |
| the one who runs it | `plan/production/producer.md` | §1b and §1c at the start, the others when they are named | 10,900 |
| the story | `plan/story/story-writer.md` | §5 (the steps); the others when they are named | 9,100 |
| the films | `plan/production/video-production.md` | when the script is locked, and then by section | 26,300 |
| words, names, tags, which page wins | `plan/conventions.md` | when a question comes up | 2,700 |
| the machine: drawing, sound, the finished file | `plan/production/runbook.md` | when something does not run | 3,800 |
