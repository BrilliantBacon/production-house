<!-- Template: the script draft of a LONG season: every episode, in one file. Function SW5 write_script (plan/story/story-writer.md); the craft: plan/story/story-process.md (§6 step 4, §8c). The producer copies it to components/stories/<story_id>/<season_id>/script-draft.md and fills in the header's IDs. The writer writes the rest. Checked by src/story/storycheck.py <season_id> --script. When it is approved, src/story/lockscript.py writes the movie script from it. -->

# Script draft: "<title>" (`<season_id>`, long), draft 1

```json
{
  "type": "script_draft",
  "id": "<season_id>",
  "story": "<story_id>",
  "season_no": 1,
  "format": "long",
  "process": 3,
  "draft": 1,
  "title": "<the season's title>",
  "made_by": "SW5 write_script",
  "made_from": {
    "brief": "components/stories/<story_id>/<season_id>/brief.md",
    "plan": "components/stories/<story_id>/<season_id>/plan.md",
    "outline": "components/stories/<story_id>/<season_id>/outline.md",
    "story": "components/stories/<story_id>/story.md"
  }
}
```

> **Rules for this page** (the program checks them):
> - One section per episode of the season plan, in its order, each under a heading of the second level (two `#`): Episode <n>: <title>. Then the two sections that close the page, as they stand below: Element changes, and Changes from the plan.
> - Fill every cell. No "…" and no "TBD". Replace every `<…>` note. Keep the table head rows exactly as they are. No `|` inside a table cell.
> - **This is the story, not the storyboard:** what the viewer sees and hears happen, beat by beat, with seconds. No cameras, no positions, no drawing names, no build sizes, no build list.
> - **It is written from the approved outline:** every gag of the outline is here, in its order, and ends in a beat of the kind `payoff` (the last one: `climax`). A gag you cut or change is said under "Changes from the plan".
> - **A beat** is one new thing the viewer sees happen. Start = the end of the beat before; the first starts at 0. Seconds with one decimal.
> - **Link** = how the beat follows the one before: `so` (because of it), `but` (against it), `then` (only after it). The first beat has "—".
> - **Kind** = `hook`, `setup`, `build`, `turn`, `payoff`, `topper`, `pause`, `clue`, `climax` or `end`. The first beat is the hook; one climax per episode; the last beat is the end.
> - **The numbers are fences, not targets:** each episode sets its own shape. The pace numbers are the producer's: they come from the format's pack and the season brief. This page sets none (a `"pace"` block here is an error); if a story needs another number, say so in your report.
> - "draft" is 1; each rewrite adds 1. The page has no status: `src/story/approve.py` records the approval. After a rewrite, add a last section, headed Changes (second level), that answers the reader's notes by their numbers.

## Episode 1: <title>
| Field | Text |
|---|---|
| In one line | <the episode as one sentence: "He wants …, but …, so …"> |
| The story | <the story in plain words, as you would tell it to a friend: four to eight sentences> |
| Want | <what he wants in this episode, and the picture that shows it in the first seconds> |
| Question | <the episode's own question, and how his own action answers it> |
| End hook | <the last picture, and what it opens for the next episode> |
| Thumbnail | <the one picture that sells the episode; it is in the episode> |
| Elements | <element IDs from the story canon, with commas: everything the episode shows> |
| He moves | <every way the hero moves in this episode, with ";" between them> |
| Texts | <each on-screen text in "quotes", and when; or "none"> |
| Sounds | <the sounds that tell the story, in order> |
| Tags | hook_type: <picture, statement, question or sound>; gag_type: <the kind of gag the episode runs on>; topic: <one word>; ending: <threat, reveal, loss, promise or warmth>; recurring: <the running gags in it, with commas> |

| # | Start | End | What happens | Link | Kind |
|---|---|---|---|---|---|
| 1 | 0.0 | <end> | <what the viewer sees happen> | — | hook |
| 2 | <start> | <end> | <what the viewer sees happen> | <so, but or then> | <kind> |

## Element changes
<New elements the plan didn't have, and changes to an element's rule or limit: the last chance. One row each. "Change" = "new", or what changed. If there are none, leave only the head row and write "None." under the table.>

| ID | Kind | Name | What it is | Rule | Limit | Change |
|---|---|---|---|---|---|---|

## Changes from the plan
<What differs from the approved season plan and from the approved outline, and why. "None." if nothing does.>
