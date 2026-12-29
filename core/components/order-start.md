<!-- The starting order: what the first order of a new series is drafted from (python3 src/order.py new <code>-short1). It holds start values that suit most series, and blanks where a series decides for itself. Not an order of any series: no program makes anything from it. -->

# The starting order (what a new series' first order is drafted from)

```json
{
  "type": "order",
  "id": "start",
  "for": "season",
  "version": "1.0",
  "shared": {
    "purpose": {"run": "<test | real>", "goal": "views"},
    "episodes": {"format": "short@1.0", "count": 6, "spares": 2, "length_s": [12, 20]},
    "platforms": ["tt@0.1"],
    "audience": "easy-english-kids@0.1",
    "tone": "easy-english-kids@0.1",
    "language": {"text": "en", "theme": "easy-english-kids@0.1"},
    "setting": "<the setting of this series>",
    "characters": "<the character page of this series>",
    "character_looks": "<the character page of this series>",
    "voice": "none",
    "look": "storybook-paint@1.1",
    "music": "none",
    "rules": "rules@1.1",
    "references": "none",
    "product": "none"
  },
  "video_production": {
    "style": "painted-2d@1.0",
    "engine": "canvas-2d@1.0",
    "outside_assets": "none",
    "file": "short@1.0",
    "machine": "this computer: the needs are on the engine card"
  }
}
```

> **What this is:** the house's start values for a series of short videos: the audience and the tone (the theme), the look card, the style sheet, the engine, the format, the platforms, the fixed rules; no voice, no music, no product. A new series takes them as its first draft and may change any of them on its own order: another theme, another look, a longer format.
> **What is never here:** a series' own inputs: its setting, its character, its kit, its story. `src/order.py new` leaves those as blanks to fill, or fills them from the series' own pages when they are written.
> **Who changes it:** whoever updates the core, when the house's choices change (a new look card, a new engine). A change here changes no order that is written.
