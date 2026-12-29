<!-- Template: the brief of a SEASON (function SW1 write_brief; plan/story/story-writer.md). The producer copies it to components/stories/<story_id>/<season_id>/brief.md and writes it. It holds the words that go with the season's order page (input/<season_id>.md, which comes first); the writer never changes either. Checked by src/story/storycheck.py <season_id> --brief. -->

# Brief: season `<season_id>` (story `<story_id>`, season <n>)

```json
{
  "type": "brief",
  "for": "season",
  "id": "<season_id>",
  "story": "<story_id>",
  "season_no": 1,
  "order": "input/<season_id>.md",
  "pace": {},
  "written_by": "producer",
  "date": "<YYYY-MM-DD>"
}
```

> **The numbers and the named inputs are on the order page** (how many episodes, how long, the platforms, the language, the voice, the setting, the look …), and nowhere else: don't copy them here. `"pace"` is empty unless the producer changes a pace number for this season (for example `{"max_beat_s": 2.5}`; the numbers and their names are in the format's pack, `plan/story/packs/`, under `"pace"`, and in `story-process.md` §7; a name that is not there is an error at this page's own check): the script check reads it from here, never from the writer's draft. **A season that was passed is the floor of the next one:** the check of this page counts how fast the last locked season of the same story went in its slowest episode, and warns for every number that lets this one go more than a tenth slower; it names the number to write here. A season that is meant to go slower says why under "What is fixed".
> Only what the order can't say in a name and a version belongs on this page.

## What this is
<Which season of which show, in two lines. What a viewer has seen before it, if anything. Then the idea of the order page ("The idea"), word for word, as the words of whoever asked for the films.>

## The season's job in the story
<What this season must do for the show: from the story plan's row of this season.>

## What is used up
<From the second season of a story on: the big gags, the escapes and the tricks the seasons before this one have shown, one line each (the writer's own page has them). The writer may bring one back changed or bigger, never the same again; the reader sees this list after its cold read. A first season: "nothing yet".>

## From the story plan
<What the writer takes from it: the engine or the premise, the rules, this season's row, its ideas. Name the sections. And what the plan of a season before this one keeps for it: the rows of its tables that say "season <n>".>

## From the last review
<What the owner or the reader said that this season must answer, word for word where it is the owner's.>

## What is fixed
<The show's own rules (name the story plan's section), and any ruling for this season only. The rules every story follows are in `components/rules.md` §1: name it, don't copy it.>

## What is free
<Everything else (story process §8a).>

## What to read
<The files are the order's: `python3 src/order.py files <season_id> --part story` lists them. Here only: which sections matter most, for the season plan and for the script. Never a kit, a style sheet or a manual.>
