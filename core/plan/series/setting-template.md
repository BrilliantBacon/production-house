<!-- Template: the setting of a new series (plan/operating-new-series.md §2, step 5). Copy everything below the cut line (the one with the scissors; it stands once) to components/settings/<code>-<place>-<time>.md and fill in every <…>. An input of both modules (input 7). -->

# The setting: how to write it

- **What it is:** where and when the stories happen, and what exists in that world. **Both modules obey it:** the writer writes nothing the setting does not have, and production draws the things as they look in that place and time.
- **Where it comes from:** the place and the time on `input/character.md`.
- **What it is not:** the look of the film (the look card), or the list of what the stories invent (the story canon).
- **The header:** `"id"` is the file's name without `.md` and starts with the brand code; `"version"` starts at `"1.0"`; `"brand"` is the brand code: it says the setting belongs to this series.
- Keep it short: a place, a time, what exists. A story that goes somewhere else adds that place to the canon.

---8<---
<!-- Setting component (an input of both modules: input 7). The setting of the series <code>. -->

# Setting: <the place, the time> (`<code>-<place>-<time>`)

```json
{
  "type": "setting",
  "id": "<code>-<place>-<time>",
  "version": "1.0",
  "place": "<the place, in a few words>",
  "time": "<today | a year | a season>",
  "brand": "<code>"
}
```

> **What a setting is:** where and when the stories happen, and what exists in that world. **Both modules obey it:** the writer writes nothing the setting does not have, and production draws the things as they look in that place and time.

## 1. The place
- <the place: what is always there>.
- <what changes: the weather, the light, day and night>.
- A story may go to other places. Each place a story adds is in the story canon (`elements.md` of the brand), with its rule.

## 2. The time
- <today; no year or date is named or shown | the year, and what that means>.

## 3. What exists here
- <the ordinary things of this place and time>.
- <what does not exist here>.
- What a single story adds beyond that is in that story's plan, and the canon keeps it.

## 4. Local colour
- Local details are welcome as flavour only: a joke never needs local knowledge.

## Changelog
- <date>: v1.0.
