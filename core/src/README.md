# src/: the programs

They are the core's, once for every project of the house: a project reaches them through its link `src`. **Run a program from the project's folder** (`python3 src/order.py …`): it works on the project it was called from. In the core itself no season can be made. **No program posts anything to any platform.**

| Folder or program | What it is | Who runs it | Read |
|---|---|---|---|
| `order.py` | **The input:** the order page of a season or a story, `input/<id>.md`: every input of both modules, by name and version (`new`, `check`, `show`, `files`) | whoever asks for the films, the producer | its `--help`, `plan/production/producer.md` §1b |
| `pipeline.py` | The main program's view: where a story or a season stands, function by function, and the next step. It only reads | the producer | its `--help` |
| `output.py` | **The output:** `output/<season_id>/`, the script, the finished films, their covers and the facts page. A film's acceptance fills it by itself (`prod/accept.py piece`); this program fills it again or checks it (`--check`) | the producer | its `--help`, `plan/production/producer.md` §8 |
| `house.py` | The projects and the core: `list`, `verify`, `new` (a new project), `links`, `python` (the house's own Python with its libraries), and `release` (a new version of the core: only in an update of the core) | the producer; whoever updates the core | its `--help`, the house's start page |
| `setupreview.py` | The review of a new series' first set-up, once per series, before its first story plan: `pack` (the pages a fresh reviewer reads), `check` (the program's part), `approve` (the record: every finding answered, every must finding checked by the reviewer) | the producer | its `--help`, `plan/series/setup-review.md`, `plan/operating-new-series.md` §2a |
| `tokens.py` | What the agents of a work step really used, counted from the harness's records of every call: new, carried again, written | the producer | its `--help`, `plan/production/producer.md` §3 |
| `story/` | **The Story writer's programs:** `storycheck` (a page by program), `approve` (the approval record), `elements` (the story canon), `lockscript` (writes the movie script), `packlib` (the format packs) | the producer; the writer and the reader run `storycheck` | `src/story/README.md`, `plan/story/story-writer.md` |
| `prod/` | **Video production's programs:** from `seasonsetup` and `breakdown` to `render` (the one door to the engine), `finish`, `vcheck` and `accept` (the approval records) | the producer; the director, the two drawers and the film maker run the checks | `src/prod/README.md`, `plan/production/video-production.md` |
| `anim/` | The drawing engine: p5.js and p5.brush scenes rendered in headless Chrome, on the graphics card; and the sound library (`anim/audio/`). Adapted from the MIT-licensed ClaudeAnimationBase. A film is rendered only through `prod/render.py` | the film maker and the drawers, through the programs of `prod/` | `src/anim/README.md`, `src/anim/ANIMATION_GUIDE.md` |
| `video/` | Finishing: `finish.sh` (frames + sound + captions → an upload-ready MP4, −14 LUFS), `still.sh` (photo panels), `measure.py`, `loudness.py`; `reframe.py` and `shake.py` for real footage. Started through `prod/finish.py`, which writes the finish report | the film maker | `plan/production/runbook.md` |
| `common/` | What both modules share: the readers of a page's header, a script, an order; the records; the output; the door of every program (which project it works in, whether the core is whole) | no one by hand | `src/common/README.md` |

- **How the parts fit together:** `plan/production/producer.md` (the main program), which names the two class pages.
- **To change a program:** `core/CLAUDE.md` (never while films are being made).
