<!-- Template: the story plan of a SHORT story (the show plan). Function SW3 write_story_plan (plan/story/story-writer.md); the craft: plan/story/story-process.md (§7, §8, §9). The producer copies it to components/stories/<story_id>/story.md and fills in the header's IDs. The writer writes the rest, after the pitches (pitches.md). Checked by src/story/storycheck.py. -->

# Story plan: <title> (`<story_id>`, short)

```json
{
  "type": "story",
  "id": "<story_id>",
  "process": 3,
  "draft": 1,
  "format": "short",
  "brand": "<brand_id>",
  "theme": "<theme_id>",
  "title": "",
  "pitch_chosen": "",
  "made_by": "SW3 write_story_plan",
  "made_from": {"brief": "components/stories/<story_id>/brief.md", "pitches": "components/stories/<story_id>/pitches.md"}
}
```

> **Rules for this page** (the program checks them):
> - Fill every cell. No "…" and no "TBD". Replace every `<…>` note.
> - Keep the section headings and the table head rows exactly as they are.
> - Sections 1–4 and 6 together stay under 900 words: this is one page, plus the ideas.
> - Plain English, short sentences. No `|` inside a table cell.
> - "draft" is 1; each rewrite adds 1. The page has no status: `src/story/approve.py` records the approval.
> - The brief is its own file (`brief.md`), and so are the three pitches (`pitches.md`). After a rewrite, add a last section, headed Changes (second level), that answers the reader's notes by their numbers.

## 1. The engine
| Field | Text |
|---|---|
| Engine | <the pattern every short follows, in one sentence> |
| Flaw | <the hero's comic flaw: what makes him funny> |
| Want | <what he always wants> |
| Thread | <a slow thread across the seasons: a bonus, never needed to enjoy an episode> |

## 2. The rules of the show
<5 to 9 numbered lines of "always" and "never". Each is something a viewer would notice.>

1. <rule>

## 3. The seasons
<As many rows as the order's `seasons` says (4 or 5; one film alone: 1). "New" = element IDs from section 4 or from the brand's element library, with commas between them. "Gags it opens" = five kinds of gag the new thing makes possible, with ";" between them.>

| No | Title | Theme | New | Gags it opens | Running gag | Special |
|---|---|---|---|---|---|---|
| 1 | <title> | <the season's theme> | <element IDs> | <gag 1; gag 2; gag 3; gag 4; gag 5> | <the season's running gag> | <the season's last and biggest episode> |

## 4. The new elements
<Every new character, place, item and ability. ID: small letters, digits and "-". Kind: character, place, item or ability. Don't repeat an element that is already in the library: name its ID in "New".>

| ID | Kind | Name | What it is | Rule | Limit | Season |
|---|---|---|---|---|---|---|
| <id> | <kind> | <name> | <one line> | <how it works> | <what it can't do, or what it costs> | <the season it first appears in> |

## 5. Twenty ideas for season 1
<(The heading stays as it is, also when there are fewer: a program finds the table by it.) At least 20 (an order for few films: three for each film and each spare of all its seasons, when that is less), one line each, made from the engine alone. Kind = the kind of twist: reversal, escalation, misdirection, callback, role swap, scale, or your own word.>

| # | Situation | The viewer expects | The twist | Kind |
|---|---|---|---|---|
| 1 | <what the first frame shows> | <what the viewer thinks will happen> | <what happens> | <kind> |

## 6. The show in three sentences
<The show, as you would tell it to a friend. At most three sentences.>
