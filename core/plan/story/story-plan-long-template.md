<!-- Template: the story plan of a LONG story (the saga plan). Function SW3 write_story_plan (plan/story/story-writer.md); the craft: plan/story/story-process.md (§6, §8, §9). The producer copies it to components/stories/<story_id>/story.md and fills in the header's IDs. The writer writes the rest, after the pitches (pitches.md). Checked by src/story/storycheck.py. -->

# Story plan: <title> (`<story_id>`, long)

```json
{
  "type": "story",
  "id": "<story_id>",
  "process": 3,
  "draft": 1,
  "format": "long",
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
> - Sections 1–5 together stay under 900 words: this is one page.
> - Plain English, short sentences. No `|` inside a table cell.
> - "draft" is 1; each rewrite adds 1. The page has no status: `src/story/approve.py` records the approval.
> - The brief is its own file (`brief.md`), and so are the three pitches (`pitches.md`). After a rewrite, add a last section, headed Changes (second level), that answers the reader's notes by their numbers.

## 1. The premise
| Field | Text |
|---|---|
| Dream | <what the hero wants most, in one sentence; episode 1 shows it> |
| Opponent | <who or what wants the opposite, and why it is hard to beat> |
| Stake | <what he loses if he fails> |
| Long question | <the question planted in season 1 and answered in the last season> |
| Answer | <its answer> |
| Ending | <the last scene of the last season. Write it first> |

## 2. The rules of the world
<3 to 5 numbered lines: what is possible, and what things cost.>

1. <rule>

## 3. The seasons
<As many rows as the order's `seasons` says (4 or 5; one film alone: 1). "New" = element IDs from section 4 or from the brand's element library, with commas between them. Only the last season's "Last hook" may be "—".>

| No | Title | Goal | New | Main event | Can lose | Changed for good | Last hook | Clue |
|---|---|---|---|---|---|---|---|---|
| 1 | <title> | <what he wants this season> | <element IDs> | <the one big scene> | <what he loses if he fails> | <what is different afterwards, for good> | <the last scene's open question> | <this season's clue to the long question> |

## 4. The new elements
<Every new character, place, item and ability. ID: small letters, digits and "-". Kind: character, place, item or ability. Don't repeat an element that is already in the library: name its ID in "New".>

| ID | Kind | Name | What it is | Rule | Limit | Season |
|---|---|---|---|---|---|---|
| <id> | <kind> | <name> | <one line> | <how it works> | <what it can't do, or what it costs> | <the season it first appears in> |

## 5. The story in five sentences
<The whole saga, as you would tell it to a friend. At most five sentences.>
