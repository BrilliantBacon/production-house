<!-- A format pack of the Story writer (plan/story/story-writer.md §1). The programs read the JSON header (src/story/packlib.py). -->

# The Story writer's pack: the long format

```json
{
  "type": "story_pack",
  "format": "long",
  "version": "1.0",
  "pages": {
    "craft": "plan/story/story-process.md, section 6 (the long track); plan/story/story-guide.md",
    "questions": "plan/story/story-process.md, section 6: L1 (the story plan), L2 (the season plan), L3 (the outline), L4 (the script)",
    "outline_episode": "used: one page for the season (outline.md), after the season plan and before the script"
  },
  "story_plan": {
    "template": "plan/story/story-plan-long-template.md",
    "fields": {"heading": "The premise", "rows": ["Dream", "Opponent", "Stake", "Long question", "Answer", "Ending"]},
    "rules": {"heading": "The rules of the world", "least": 3, "most": 5},
    "season_cols": ["No", "Title", "Goal", "New", "Main event", "Can lose", "Changed for good", "Last hook", "Clue"],
    "last_row_open": ["Last hook"],
    "summary": {"heading": "The story in five sentences", "most": 5},
    "page": ["The premise", "The rules of the world", "The seasons", "The new elements", "The story in five sentences"]
  },
  "season_plan": {
    "template": "plan/story/season-plan-long-template.md",
    "episodes": {"heading": "The episodes", "cols": ["Ep", "Title", "Goal", "Obstacle", "Turn", "End hook", "Feeling", "Thumbnail"],
                 "number_col": "Ep", "title_col": "Title", "spares": 0},
    "variety": [{"col": "Feeling", "unit": "feeling", "from": "episodes"}],
    "setups": {"heading": "Setups and payoffs", "cols": ["Setup", "Planted in", "Paid off in", "How it pays off"],
               "from_col": "Planted in", "to_col": "Paid off in", "least": 3},
    "line": {"heading": "The season's line", "rows": ["Logline", "Question", "Middle turn", "Low point", "Finale", "One frame"]}
  },
  "outline": {
    "template": "plan/story/outline-long-template.md",
    "fields": ["Want", "Obstacle", "The end", "End hook"],
    "steps": {"cols": ["#", "The payoff", "The set-up", "Bigger because"], "number_col": "#", "unit": "gag", "per_min": [1.3, 3.0]}
  },
  "script": {
    "template": "plan/story/script-long-template.md",
    "fields": ["In one line", "The story", "Want", "Question", "End hook", "Thumbnail", "Elements", "He moves", "Texts", "Sounds", "Tags"],
    "story_sentences": [4, 8],
    "kinds": ["hook", "setup", "build", "turn", "payoff", "topper", "pause", "clue", "climax", "end"],
    "pace": {"max_beat_s": 4.0, "turns_per_min": 5, "max_s_without_turn": 20, "payoffs_per_min": 1.3, "max_s_without_laugh": 45,
             "then_share": 0.2, "climax_at": [0.7, 0.92], "after_last_laugh": 0.15},
    "rules": [
      {"rule": "first", "check": "hook", "kind": "hook", "by_fit": true},
      {"rule": "longest_beat", "check": "pace", "most": "max_beat_s"},
      {"rule": "turns", "check": "turns", "least": 1, "kind": "turn"},
      {"rule": "rate", "check": "turns", "name": "turn", "link": "but", "least": "turns_per_min"},
      {"rule": "gap", "check": "turns", "name": "turn", "link": "but", "most": "max_s_without_turn"},
      {"rule": "chain", "check": "chain", "most_then": "then_share"},
      {"rule": "rate", "check": "gags", "name": "payoff", "kinds": ["payoff", "climax"], "least": "payoffs_per_min"},
      {"rule": "gap", "check": "gags", "name": "laugh", "kinds": ["payoff", "topper", "climax"], "most": "max_s_without_laugh"},
      {"rule": "count", "check": "climax", "kind": "climax", "exactly": 1, "stop": true},
      {"rule": "place", "check": "climax", "kind": "climax", "at": "climax_at"},
      {"rule": "tail", "check": "end", "kinds": ["payoff", "topper"], "anchor": "climax", "name": "the last laugh", "most": "after_last_laugh"},
      {"rule": "last", "check": "end", "kind": "end"},
      {"rule": "info", "check": "pace", "say": "{length:g} s, {beats}, {turns} ({turns_per_min:.1f} a minute), {payoffs}, the climax at {climax_at:.0%}, at most {longest_without_laugh:.0f} s without a laugh"}
    ],
    "tags": {"hook_type": ["picture", "statement", "question", "sound"], "ending": ["threat", "reveal", "loss", "promise", "warmth"]},
    "step_kinds": ["payoff", "climax"]
  },
  "lock": {"show": "story_plan.summary", "rules": "story_plan.rules", "line": "season_plan.line"}
}
```

> **What this is.** The Story writer's rule page for the long format (`plan/story/packs/short.md` says what a pack is and how one is written). The Story writer is one list of functions for every format; what a long story looks like is on this page, not in the programs.
> **Who reads it.** The programs read the header (`storycheck.py`, `lockscript.py`, the main program for the next step). The writer and the reader read the craft pages it names.
> **Where its numbers come from.** Research into how studios write, and the long track of `story-process.md` §6. They are starting numbers, not studio rules: a season tunes them, through its brief first.

## In plain words
**A long story is a chain.** Episodes are made to be watched in order. Each episode answers its own question and opens a new one. **One episode is a climb of gags on one want:** the viewer knows at once what the hero wants, every gag is a new try at it, each try is bigger or different in kind, and the biggest one, late in the episode, is the climax. A small last laugh may follow it.

- **The story plan** is a saga plan: the premise (the dream, the opponent, the stake, the long question, its answer, the ending), three to five rules of the world, and four or five seasons (the order says how many) that each bring something new. The last season's row may leave "Last hook" open.
- **The season plan** is one arc:
  - one row per episode: its goal, its obstacle, its turn, the hook at its end, its feeling, and the thumbnail picture that sells it. No spares: a chain has no episode to swap in;
  - neighbours never share a feeling;
  - at least three setups, each planted in one episode and paid off in a later one, or marked for a later season (a story of one film: none);
  - the season's line: its logline, its question, the middle turn, the low point, the finale, and the one frame that says which season this is.
- **The outline** comes before the script, one page for the season. For each episode: what he wants, what is in the way, how it ends (decided first), the hook at the end; then **the gags in order, one line each, the payoff written before the set-up**, and why each is bigger than the one before. An episode of three minutes takes at least four gags, and a longer one more: the script needs a payoff for every 46 seconds of its length, so an outline with too few gags fails later, at the script.
- **The script** has, for each episode, eleven fields and a table of beats, as in every format. It is made from the approved outline: a gag of the outline is closed by a beat of the kind "payoff" or "climax", and the check says when the script has fewer of them than the outline has gags.

**The kinds of beat:** the hook (the want, at once); a set-up, a build and a turn (a try that goes wrong); a payoff (the laugh that closes a gag); a topper (a second, smaller laugh); a pause; a clue (it plants or pays something of the season's setups); the climax (the biggest payoff: the episode's question is answered by the hero's own action); the end (the last picture, which opens the next episode).

**The rules of an episode's beats** (the list in the header, in order):
1. The first beat is the hook, and it ends by the hook time of the platform fit.
2. No beat is longer than 4 s: something new at least every 4 s.
3. A beat of the kind "turn" has the link "but" (the check warns when it has another).
4. At least five turns a minute (a "but" link), and no stretch over 20 s without one.
5. At most one link in five is "then", and never two in a row.
6. At least 1.3 payoffs a minute (about four in three minutes), and no stretch over 45 s without a laugh (a payoff, a topper or the climax).
7. Exactly one climax. It starts between 70% and 92% of the length.
8. After the last laugh (the climax, or a payoff or a topper that follows it), at most 15% of the length is left.
9. The last beat is the end.

**The numbers a season may change** are the eight under `"pace"`. The producer changes one for a season with a "pace" block in the season brief, as for every format.

**The tags.** The four names are the same for every format (the data and Video production read them). The tag "ending" takes this format's own words. They say how the episode's last picture opens the next one: a threat, a reveal, a loss, a promise, or warmth.

## What is not known
- **Whether these numbers make a story that does not bore** no research says: it gives a shape and questions, and no studio states a number for gags or turns a minute.
- **A long season is one page at each step.** A season of many long episodes makes a very large script draft; the writer writes it one episode at a time, and the reader reads it whole. A draft split into one page per episode is not built.
