# src/common: what both classes share

Libraries that the Story writer's programs (`src/story/`) and Video production's programs (`src/prod/`) both import.
Nothing here knows a rule of either class; neither class imports the other's folder (a test
holds that).

| File | What it is |
|---|---|
| `header.py` | Reads a page's JSON header and its tables; parses the IDs (`[0-9]`, never `\d`). |
| `prodlib.py` | Small shared code: the project's root folder, the findings report (`ERROR|WARN|INFO <check> <row> <message>`), components by `id@version`, sections of a page, episode and piece folders, a storyboard's verdict, a season's process (`season_process`: from its movie script, not from a typed field) |
| `scriptlib.py` | **The one reader of a movie script** (the page that crosses from the Story writer to Video production): the show, the cast, each episode's fields and beats, the revision. `python3 src/common/scriptlib.py <season_id> [--json]` prints it. For a season of process v2 without a script it reads the approved outlines `lock_state`: a script is locked only when the lock's record is on the file as it is (a hand edit gives "changed", and every tool stops). `changed_since`: which revisions changed an episode, read from the script's own revision notes (so only the changed episodes' storyboards go back). `older`: the script as an earlier revision locked it, from the project's git, or nothing when git has no such page. |
| `records.py` | **The pass records:** one line per approval in `records.jsonl` beside the page, with the page's content hash. A page is approved when its last record from the approving function is a pass on the page as it is now. `python3 src/common/records.py list <folder>` `python3 src/common/records.py hash <file>` prints a page's content hash (a reader's file names it). The records are honest bookkeeping, not a lock against forgery: a line typed by hand with the right hash is taken as real, and git shows who changed the file. |
| `orderlib.py` | **The one reader of an order page** (`input/<id>.md`): the list of the 28 inputs and what each module does with each one, the check, the comparison of a script's inputs with the order, the files a module reads |
| `outputlib.py` | **The one writer of the output** (`output/<season_id>/`): the script, the finished films, their covers, the facts page; what is missing or old in it; and the one place that says when a film is finished, sent back, or no longer the file that went out (`python3 src/output.py <season_id>`) |
| `ownpython.py` | The house's own Python (`core/.venv`), with the libraries of `core/requirements.txt`: every program starts again with it by itself, whatever Python the command names. A file that takes numpy reads this one first |
| `projectlib.py` | Which project a program works in; the door every program goes through; the links; a new project and its first input, `input/character.md`; the version of the core (`python3 src/house.py`) |
| `privatelib.py` | What may not stand in the part of the house that can be given to anybody (`src/house.py`, `verify` and `release`) |

The main program's view is one level up: `python3 src/pipeline.py <story_id | season_id>` lists every function's
output of both classes (missing, made, approved, stale) and names the next step. It only reads.
