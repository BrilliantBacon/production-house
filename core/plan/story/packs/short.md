<!-- A format pack of the Story writer (plan/story/story-writer.md §1). The programs read the JSON header (src/story/packlib.py). -->

# The Story writer's pack: the short format

```json
{
  "type": "story_pack",
  "format": "short",
  "version": "1.2",
  "pages": {
    "craft": "plan/story/story-process.md, section 7 (the short track); plan/story/story-guide.md",
    "questions": "plan/story/story-process.md, section 7: S1, S2, S3",
    "outline_episode": "not used: the outline and the script are one page"
  },
  "story_plan": {
    "template": "plan/story/story-plan-short-template.md",
    "fields": {"heading": "The engine", "rows": ["Engine", "Flaw", "Want", "Thread"]},
    "rules": {"heading": "The rules of the show", "least": 5, "most": 9},
    "season_cols": ["No", "Title", "Theme", "New", "Gags it opens", "Running gag", "Special"],
    "season_lists": [{"col": "Gags it opens", "least": 5, "sep": ";"}],
    "summary": {"heading": "The show in three sentences", "most": 3},
    "page": ["The engine", "The rules of the show", "The seasons", "The new elements", "The show in three sentences"],
    "ideas": {"heading": "Twenty ideas for season 1", "cols": ["#", "Situation", "The viewer expects", "The twist", "Kind"], "least": 20, "each": 3,
              "number_col": "#", "kind_col": "Kind", "of": "twist", "kinds_warn": 4, "share_warn": 0.4}
  },
  "season_plan": {
    "template": "plan/story/season-plan-short-template.md",
    "ideas": {"heading": "The ideas", "cols": ["#", "Situation", "The viewer expects", "The twist", "Kind", "Main prop"], "number_col": "#", "least": 20, "each": 3},
    "episodes": {"heading": "The episodes", "cols": ["Ep", "Idea", "Title", "In one breath", "First frame", "Who shares it"],
                 "number_col": "Ep", "title_col": "Title", "idea_col": "Idea", "spares": 2,
                 "says": [{"col": "In one breath", "word": "but", "ask": "is there a twist?"}]},
    "variety": [{"col": "Kind", "unit": "kind", "of": "twist", "least": 4},
                {"col": "Main prop", "unit": "main prop", "strip": "`"}],
    "line": {"heading": "The season's line", "rows": ["Logline", "Running gag", "Thread step", "One frame"]}
  },
  "script": {
    "template": "plan/story/script-short-template.md",
    "fields": ["In one line", "The story", "First frame", "Twist", "Topper", "Loop", "Elements", "He moves", "Texts", "Sounds", "Tags"],
    "story_sentences": [3, 6],
    "kinds": ["hook", "build", "turn", "pause", "twist", "topper", "loop"],
    "pace": {"max_beat_s": 2.0, "twist_at": [0.65, 0.85], "after_last_laugh": 0.15, "min_but": 2, "min_builds": 2, "then_share": 0.2},
    "rules": [
      {"rule": "first", "check": "hook", "kind": "hook", "by_fit": true},
      {"rule": "longest_beat", "check": "pace", "most": "max_beat_s"},
      {"rule": "next", "check": "pace", "kind": "pause", "next": "twist", "most": 1},
      {"rule": "turns", "check": "turns", "least": "min_but", "kind": "turn"},
      {"rule": "chain", "check": "chain", "most_then": "then_share"},
      {"rule": "count", "check": "twist", "kind": "twist", "exactly": 1, "stop": true},
      {"rule": "place", "check": "twist", "kind": "twist", "at": "twist_at"},
      {"rule": "before", "check": "builds", "kind": "build", "anchor": "twist", "least": "min_builds"},
      {"rule": "after", "check": "topper", "kind": "topper", "anchor": "twist", "why": "the second, smaller laugh"},
      {"rule": "tail", "check": "end", "kind": "topper", "anchor": "twist", "name": "the last laugh", "most": "after_last_laugh"},
      {"rule": "last", "check": "loop", "kind": "loop"},
      {"rule": "info", "check": "pace", "say": "{length:g} s, {beats}, {turns}, the twist at {twist_at:.0%}, {tail:.1f} s after the last laugh"}
    ],
    "tags": {"hook_type": ["picture", "statement", "question", "sound"], "ending": ["punch", "warmth", "loop"]}
  },
  "lock": {"show": "story_plan.summary", "rules": "story_plan.rules", "line": "season_plan.line"}
}
```

> **What this is.** The Story writer is one list of functions for every format (`plan/story/story-writer.md`). What a short story looks like is on this page, not in the programs: the shape of each page, the rules of an episode's beats, and their numbers. The format itself is an input on the order page (input 2, the episode plan); this page is the Story writer's rule page for it, a page of the core like `story-process.md`.
> **Who reads it.** The programs read the header (`storycheck.py`, `lockscript.py`). The writer and the reader read the craft pages it names.

## In plain words
**A short story is one gag that stands alone.** Any episode can be the first one a viewer sees.

- **The story plan** is a show plan: the engine (what makes a new gag every time), five to nine rules of the show, four or five seasons (the order says how many) that each bring something new and open at least five gags, and twenty ideas (for few films fewer: `"each"` for each film and spare of all its seasons).
- **The season plan** is a gag list: at least twenty ideas (for few films fewer: `"each"` for each film and spare), the best kept as episodes with two spares, or as many as the order says. The episodes use at least four kinds of twist, and neighbours share neither the kind of twist nor the main prop.
- **The script** has, for each episode, eleven fields and a table of beats. The outline and the script are one page.

**The rules of an episode's beats** (the list in the header, in order):
1. The first beat is the hook, and it ends by the hook time of the platform fit.
2. No beat is longer than 2 s: something new at least every 2 s.
3. At most one pause, and only right before the twist.
4. At least two turns (a "but" link). A beat of the kind "turn" has the link "but".
5. At most one link in five is "then", and never two in a row.
6. Exactly one twist. It starts between 65% and 85% of the length.
7. At least two builds before the twist.
8. A topper after the twist: the second, smaller laugh.
9. After the last laugh, at most 15% of the length is left.
10. The last beat is the loop.

**The tags of an episode** are four, by name the same for every format (`hook_type`, `gag_type`, `topic`, `ending`). The words two of them may be are this pack's (`"tags"`): the hook is a picture, a statement, a question or a sound; the ending is a punch, warmth or a loop. The other two are free words.

**The numbers a season may change** are the six under `"pace"`. The producer changes one for a season with a "pace" block in the season brief; a script draft never sets its own. A value no rule could use (a word where a number belongs) is one plain finding, and so is a name that is not one of the six (the finding names the nearest one). Both are said at the brief's own check, before the season plan is written.

## How a pack is written (the same for every pack)
- **A name stands once.** A heading, a column, a row, a field or a kind of beat that this page names is read from this page by the programs; no program types it. So it can be changed here (and on the template), and the checks follow. A test changes every such name and expects the same findings.
- **The core is not the pack's to change.** Every format's story plan has the sections "The seasons" (with the columns "No" and "New") and "The new elements"; every format's episode has the fields "In one line", "The story", "Elements", "He moves", "Texts", "Sounds" and "Tags". The canon, the lock and Video production read these by name. A pack that leaves one out is refused. The same for every format too, and in the programs: four or five seasons; the three pitches; the links "so", "but", "then"; the columns of a beat; the tags; the movie script's own headings.
- **The pack is checked whole when it is loaded** (`python3 src/story/packlib.py` checks every pack). A missing key, a key nothing reads, a kind that is not in `"kinds"`, a number name that is not in `"pace"`, a column that is not in its table: each is one plain finding that names the place, and nothing is checked with a half-read pack.
- **A rule that measures from a kind** (`place`, `before`, `after`, `tail`) comes after a `count` rule of that kind with `"stop": true`, so the kind is there when the rule runs. The `info` line names only what the rules before it counted.
- **The lock** names the blocks whose sections it copies into the movie script (`"story_plan.summary"`, `"story_plan.rules"`, `"season_plan.line"`); the heading itself stands in that block.
