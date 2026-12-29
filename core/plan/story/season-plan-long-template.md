<!-- Template: the season plan of a LONG season (one arc: a chain of episodes). Function SW4 plan_season (plan/story/story-writer.md); the craft: plan/story/story-process.md (§6 step 2, §8). The producer copies it to components/stories/<story_id>/<season_id>/plan.md and fills in the header's IDs. The writer writes the rest, and the header's title. Checked by src/story/storycheck.py <season_id>. -->

# Season <season_id>: <title> (long; story `<story_id>`, season <n>)

```json
{
  "type": "season_plan",
  "id": "<season_id>",
  "process": 3,
  "draft": 1,
  "story": "<story_id>",
  "season_no": 1,
  "format": "long",
  "title": null,
  "made_by": "SW4 plan_season",
  "made_from": {"brief": "components/stories/<story_id>/<season_id>/brief.md", "story": "components/stories/<story_id>/story.md"}
}
```

> **Rules for this page** (the program checks them):
> - Fill every cell. No "…" and no "TBD". Replace every `<…>` note.
> - Keep the section headings and the table head rows exactly as they are.
> - One line per episode: this is the backbone, not the outline. No gags, beats, times or shots.
> - Plain English, short sentences. No `|` inside a table cell.
> - "draft" is 1; each rewrite adds 1. The page has no status: `src/story/approve.py` records the approval.
> - The numbers (episodes, length, platforms) are on the season's order page, `input/<season_id>.md`. After a rewrite, add a last section, headed Changes (second level), that answers the reader's notes by their numbers.

## 1. The episodes
<One row per episode of the order's count, in order: a chain. Each episode follows from the one before with "so" or "but"; take one out and the season breaks. "Goal" = what he wants in this episode, seen in its first seconds. "Obstacle" = who or what is in the way. "Turn" = what goes against his plan, and what he does then. "End hook" = his question of this episode is answered, and the last picture opens the next one. "Feeling" = one word (funny, tense, warm, surprising, sad …): neighbours differ. "Thumbnail" = the one picture that makes a viewer click, and that the episode delivers.>

| Ep | Title | Goal | Obstacle | Turn | End hook | Feeling | Thumbnail |
|---|---|---|---|---|---|---|---|
| 1 | <title> | <what he wants> | <what is in the way> | <what goes against his plan> | <what the last picture opens> | <one word> | <the picture that sells it> |

## 2. Setups and payoffs
<At least three (a story of one film: none, and "None." stands here instead of the table). What one episode plants, a later episode pays off: a thing, a habit, a fear, a clue. "Planted in" = one episode number. "Paid off in" = a later episode number of this season, or "season <number>" when the story plan keeps it for a later season. Every payoff of the finale has its setup here.>

| Setup | Planted in | Paid off in | How it pays off |
|---|---|---|---|
| <what is planted> | <episode> | <a later episode, or "season <number>"> | <what it does there> |

## 3. The new things
<Every element this season brings: the story plan's "New" for this season, and any you add in section 5. "First seen" = an episode number. "Used in" = episode numbers with commas; each element is used in at least two episodes, in different ways (a story of one film: in that one; a season of one film with others after it: there and in a later one, "1, season 2").>

| Element | First seen | Used in | What it decides |
|---|---|---|---|
| <element ID> | <episode> | <episodes> | <what the element makes happen in the story> |

## 4. The season's line
| Field | Text |
|---|---|
| Logline | <the season in one sentence> |
| Question | <the season's question: asked in episode 1, answered in the finale> |
| Middle turn | <the episode that turns the plan upside down, and how> |
| Low point | <the episode where he is furthest from the goal, and why> |
| Finale | <how he wins or loses it, with the season's new thing used inside its limit; what it opens> |
| One frame | <what one frame shows that tells a viewer which season this is> |

## 5. Element changes
<New elements the story plan didn't have, and changes to an element's rule or limit. One row each. "Change" = "new", or what changed. If there are none, leave only the head row and write "None." under the table.>

| ID | Kind | Name | What it is | Rule | Limit | Change |
|---|---|---|---|---|---|---|
