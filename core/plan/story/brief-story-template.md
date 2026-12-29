<!-- Template: the brief of a STORY (function SW1 write_brief; plan/story/story-writer.md). The producer copies it to components/stories/<story_id>/brief.md and writes it. It holds the words that go with the story's order page (input/<story_id>.md, which comes first); the writer never changes either. Checked by src/story/storycheck.py <story_id> --brief. -->

# Brief: story `<story_id>` (<long | short>)

```json
{
  "type": "brief",
  "for": "story",
  "id": "<story_id>",
  "order": "input/<story_id>.md",
  "written_by": "producer",
  "date": "<YYYY-MM-DD>"
}
```

> **The named inputs are on the order page** (the format, the number of seasons, the platforms, the characters, the theme, the setting, the look …), and nowhere else: don't copy them here.

## What this is
<The kind of show, the format's job (how a viewer arrives, what the show must make them do), how many seasons, how many episodes a season has and how long an episode is. Then the idea of the order page ("The idea"), word for word, as the words of whoever asked for the films.>

## The hero
<Who the hero is, from the brand's file. What stays (his look, his character) and what the story must give him (a want, something to chase, a cost).>

## Why this plan exists
<The owner's or the viewers' words that this story answers, word for word, and what went wrong before.>

## What is fixed
<Any rule for this story only. The rules every story follows are in `components/rules.md` §1, and the theme's, the voice's and the setting's rules are on their own pages: name them, don't copy them.>

## What is free
<Everything else (story process §8a). Say it plainly, so the writer does not hold back.>

## What to read
<The exact files and sections: story-process.md (the format's step 1, §8, §9), and the order's files (`python3 src/order.py files <story_id> --part story`): the brand's file, the story canon, the theme, the setting, the look card, the rules. Never a kit, a style sheet or a manual.>
