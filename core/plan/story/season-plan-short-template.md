<!-- Template: the season plan of a SHORT season (the gag list). Function SW4 plan_season (plan/story/story-writer.md); the craft: plan/story/story-process.md (§7, §8). The producer copies it to components/stories/<story_id>/<season_id>/plan.md and fills in the header's IDs. The writer writes the rest, and the header's title. Checked by src/story/storycheck.py <season_id>. -->

# Season <season_id>: <title> (short; story `<story_id>`, season <n>)

```json
{
  "type": "season_plan",
  "id": "<season_id>",
  "process": 3,
  "draft": 1,
  "story": "<story_id>",
  "season_no": 1,
  "format": "short",
  "title": null,
  "made_by": "SW4 plan_season",
  "made_from": {"brief": "components/stories/<story_id>/<season_id>/brief.md", "story": "components/stories/<story_id>/story.md"}
}
```

> **Rules for this page** (the program checks them):
> - Fill every cell. No "…" and no "TBD". Replace every `<…>` note.
> - Keep the section headings and the table head rows exactly as they are.
> - One line per idea and per episode: this is the backbone, not the outline. No beats, times or shots.
> - Plain English, short sentences. No `|` inside a table cell.
> - "draft" is 1; each rewrite adds 1. The page has no status: `src/story/approve.py` records the approval.
> - The numbers (episodes, spares, length, platforms) are on the season's order page, `input/<season_id>.md`. After a rewrite, add a last section, headed Changes (second level), that answers the reader's notes by their numbers.

## 1. The ideas
<At least 20 (a season of few films: three for each film and each spare), one line each. Start from the story plan's ideas for this season: keep the strong ones, sharpen or replace the weak ones, add new ones. "Kind" = the kind of twist. "Main prop" = the one thing the gag turns on: an element ID where there is one.>

| # | Situation | The viewer expects | The twist | Kind | Main prop |
|---|---|---|---|---|---|
| 1 | <what the first frame shows> | <what the viewer thinks will happen> | <what happens> | <kind> | <prop> |

## 2. The episodes
<The best ideas, in release order: as many numbered rows as the order's episode count, then its spares (Ep = "spare"). "Idea" = its # in section 1. The two strongest are first and last, and the last is the season's special. Neighbours differ in kind and in main prop. "In one breath" = the episode as one sentence: "He …, but …". "First frame" = what the very first picture shows. "Who shares it" = who sends it to whom, and why.>

| Ep | Idea | Title | In one breath | First frame | Who shares it |
|---|---|---|---|---|---|
| 1 | <#> | <title> | <He …, but …> | <the first picture> | <who sends it to whom, and why> |

## 3. The new things
<Every element this season brings: the story plan's "New" for this season, and any you add in section 5. "First seen" = an episode number. "Used in" = episode numbers with commas; each element is used in at least two episodes, in different ways (a story of one film: in that one; a season of one film with others after it: there and in a later one, "1, season 2").>

| Element | First seen | Used in | What it decides |
|---|---|---|---|
| <element ID> | <episode> | <episodes> | <what the element makes happen in the story> |

## 4. The season's line
| Field | Text |
|---|---|
| Logline | <the season in one sentence> |
| Running gag | <the gag, and the episodes it appears in> |
| Thread step | <this season's small step of the story's slow thread, and where it shows> |
| One frame | <what one frame shows that tells a viewer which season this is> |

## 5. Element changes
<New elements the story plan didn't have, and changes to an element's rule or limit. One row each. "Change" = "new", or what changed. If there are none, leave only the head row and write "None." under the table.>

| ID | Kind | Name | What it is | Rule | Limit | Change |
|---|---|---|---|---|---|---|
