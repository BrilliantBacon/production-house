<!-- Template: the outline of a LONG season: every episode, in one file. Function SW15 outline_episode (plan/story/story-writer.md); the craft: plan/story/story-process.md (§6 step 3). The producer copies it to components/stories/<story_id>/<season_id>/outline.md and fills in the header's IDs. The writer writes the rest. Checked by src/story/storycheck.py <season_id> --outline. The script is written from it when it is approved. -->

# Outline: "<title>" (`<season_id>`, long), draft 1

```json
{
  "type": "outline",
  "id": "<season_id>",
  "story": "<story_id>",
  "season_no": 1,
  "format": "long",
  "process": 3,
  "draft": 1,
  "title": "<the season's title>",
  "made_by": "SW15 outline_episode",
  "made_from": {
    "brief": "components/stories/<story_id>/<season_id>/brief.md",
    "plan": "components/stories/<story_id>/<season_id>/plan.md",
    "story": "components/stories/<story_id>/story.md"
  }
}
```

> **Rules for this page** (the program checks them):
> - One section per episode of the season plan, in its order, each under a heading of the second level (two `#`): Episode <n>: <title>.
> - Fill every cell. No "…" and no "TBD". Replace every `<…>` note. Keep the table head rows exactly as they are. No `|` inside a table cell.
> - **This is the episode's spine, not its script:** what he wants, and the gags in order. One line per gag. No beats, no seconds, no shots.
> - **Write the payoff first.** A gag is one try at the want: decide what the viewer laughs at, then what sets it up. A gag whose payoff you cannot say in one line is not a gag yet.
> - **It climbs.** Each gag is bigger than the one before, or different in kind. The biggest gag comes late and is the climax: his own action answers the episode's question. One small gag may follow it, as a last laugh.
> - **Enough for the length.** The script needs a payoff for about every 46 seconds. The check here counts against the shortest length the order allows: write the number of gags the length you aim at needs (three minutes: at least four; four minutes: at least six).
> - The number of gags is counted against the episode's length on the order page.
> - "draft" is 1; each rewrite adds 1. The page has no status: `src/story/approve.py` records the approval. After a rewrite, add a last section, headed Changes (second level), that answers the reader's notes by their numbers.

## Episode 1: <title>
| Field | Text |
|---|---|
| Want | <what he wants in this episode: one thing, seen in the first seconds> |
| Obstacle | <who or what is in the way, and why it is hard> |
| The end | <how the episode's question is answered, by his own action: decided before the gags> |
| End hook | <the last picture, and what it opens for the next episode> |

| # | The payoff | The set-up | Bigger because |
|---|---|---|---|
| 1 | <what the viewer laughs at or gasps at> | <what the viewer saw before it, that makes it land> | <the first try: what it costs him> |
| 2 | <the payoff> | <the set-up> | <why this try is bigger than the last, or different in kind> |
