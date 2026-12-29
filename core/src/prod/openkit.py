#!/usr/bin/env python3
"""openkit.py: open the empty kit of a character in a style (function VP0 open_kit; plan/production/video-production.md
§5a step 0; plan/operating-new-series.md §3).

usage: python3 src/prod/openkit.py <brand> [--style <style>] [--format short]

Once per character and style, before its first season. Nothing is drawn here: the kit is opened so that the order can
name it, and the first season's build fills it (the lot `hero` first). One general step for every series: it reads
the character page, the style sheet and the engine card, and writes the same files for any brand.

It writes, and never overwrites:
- the kit card            components/kits/<brand>-<style>/kit.md, version 0.1
- the asset register      an empty table (only src/prod/assets.py writes rows)
- the manual              its header (the canvas, no framing yet: the build of the character measures them) and its
                          empty sections
- the list of old frames  rig/regress.json, empty (src/prod/rigcheck.py)
- what a kit in this style starts with (components/styles/<style>/kit-start/): the caption styles, the fonts with
  their licences, a sound palette with no sound.
Where the files lie: the 2D engine finds the drawing code at components/brands/<brand>/rig/, so a kit of that engine
keeps its files beside the character page; a kit of another engine keeps them in its own kit folder.

Output: 'MADE …' lines, then JSON: {"errors": n, "kit": "<id>", "made": [...]}. Exit code 1 on an error.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import shutil                            # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import prodlib as P                      # noqa: E402

FUNCTION = "VP0 open_kit"
BESIDE_THE_CHARACTER = ("canvas-2d",)    # engines that find the drawing code at components/brands/<brand>/rig/
TEXT = (".py", ".md", ".js", ".json", ".txt", ".ass")


def home_of(brand, style, engine):
    return f"components/brands/{brand}" if engine in BESIDE_THE_CHARACTER else f"components/kits/{brand}-{style}"


def card_text(kit_id, brand, name, style, home, formats, styles, date):
    h = {"type": "kit", "id": kit_id, "version": "0.1", "brand": brand, "style": style,
         "rig": f"{home}/rig", "regress": f"{home}/rig/regress.json", "manual": f"{home}/capabilities.md",
         "register": f"{home}/assets.md", "model_sheet": f"{home}/model-sheet.jpg",
         "caption_style_files": {f: f"{home}/style/captions-{f}.ass" for f in formats},
         "caption_styles": styles, "caption_top_pad_px": 10, "fonts": f"{home}/fonts/", "sound": f"{home}/sound/"}
    lines = json.dumps(h, indent=2, ensure_ascii=False)
    return f"""<!-- Kit card (Video production's input 21): the brand {brand}, built in the style {style}. It says where every drawing file of the kit is; every production program finds them through this card (src/prod/kitlib.py). Opened empty by src/prod/openkit.py (VP0 open_kit) on {date}. -->

# Kit: {name} in the style `{style}` (`{kit_id}`)

```json
{lines}
```

> **What a kit is:** one brand, built in one style: the drawn character, the things and places drawn so far, the colours, the letters and the sounds.
> **Who reads it:** Video production only. The Story writer is never given it: what today's drawings can't do is no limit on a story.
> - The manual (`manual`) is what the director, the builder and the maker read: every call, range and measured framing.
> - The register (`register`) lists what is drawn, by the story canon's IDs. Only `src/prod/assets.py` writes it.

## 1. The character, as drawn
He is drawn by the first season's build, first of all (the lot `hero`; `plan/production/video-production.md` §5a, step 0). Whether that is done is in the register (`register`): while it does not list him, nothing is drawn. Once it does, the model sheet (`model_sheet`) is rendered from the rig, and "on model" means the rig's shapes and colours as on that sheet.

## 2. Colours, letters and caption styles
- The palette is written by the build of the character (the code copy in the rig wins).
- The caption styles and the fonts are the starting ones for this style (`components/styles/{style}/kit-start/`), now this kit's own files.

## Changelog
- {date}: v0.1, opened empty (VP0 `open_kit`).
"""


def register_text(brand):
    return f"""<!-- Brand component: the asset register of brand {brand} (Video production's file). What is drawn, and under which drawing names. Only src/prod/assets.py writes this file. -->

# Assets: brand `{brand}`

```json
{json.dumps({"type": "assets", "brand": brand, "states": ["built", "retired"]}, indent=2)}
```

> **What this is:** every element of the story canon (`elements.md` beside the character page) that Video production has drawn, joined to the canon by the ID.
> - "Built as" = the drawing names in the rig; how to use each is in the manual.
> - "Since" = the season whose build made it.
> - An element of a script's cast that is not in this list has to be built: `src/prod/breakdown.py` lists those for a season.

## The assets
| ID | State | Built as | Since |
|---|---|---|---|
"""


def manual_text(brand, kit_id, canvas, home):
    h = {"type": "capabilities", "brand": brand, "canvas": canvas, "framings": {},
         "asset_sizes": {"S": "a simple new prop", "M": "a new set", "L": "a new rig ability"}}
    return f"""<!-- The manual of the kit {kit_id}: what the rig and the asset library can do today, and where the character's face sits in each framing. Opened empty by src/prod/openkit.py (VP0 open_kit). -->

# Capabilities: brand `{brand}`

```json
{json.dumps(h, indent=2)}
```

> **Not a limit on stories:** this file says what is drawn today. A story may ask for more; it arrives here when it is built.
>
> **What this is:** what the kit's rig and asset library can do **today**. The maker builds only with what is listed here.
> **Part of the kit `{kit_id}`:** this file has no version of its own. A change raises the version of the kit card (a season's build does it by program).
> **Where the code is:** `{home}/rig/`.

## 0. What today's drawings can't do yet
Nothing is drawn yet: the first season's build makes the character (the lot `hero`), then its things, places and sounds.

## 1. The character
Not built yet.

## 2. Props
None yet.

## 3. Sets
None yet.

## 4. Framings (where the face sits on screen)
A storyboard names the framing of every shot. The face band says where text must **not** go.
- **Face band** = from the top of the brows to the bottom of the mouth. **Head band** = from the top of the head (or of what stands up on it) to the chin.
- The table is the `"framings"` of this file's header: measured by the build of the character, on real renders, and written there by `src/prod/assets.py register` from the build report's "Framings" block. Empty until then: a storyboard cannot pass its check before the character is built.

## Changelog
"""


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("brand")
    ap.add_argument("--style", default="painted-2d")
    ap.add_argument("--format", default="short", help="the format whose canvas the manual starts with")
    ap.add_argument("--date")
    a = ap.parse_args(argv)
    root, rep = Path(root), P.Report()
    date = a.date or datetime.date.today().isoformat()
    try:
        brand, _ = P.load_component("brand", a.brand, root)
        style, _ = P.load_component("style", a.style, root)
        engine, _ = P.load_component("engine", str(style.get("engine")), root)
        fmt, _ = P.load_component("format", a.format, root)
    except P.ComponentError as e:
        P.die(rep, "kit", a.brand, f"{e}. The character page comes first (plan/operating-new-series.md §2)")
    kit_id = f"{a.brand}-{a.style}"
    card = root / f"components/kits/{kit_id}/kit.md"
    if card.exists():
        P.die(rep, "kit", kit_id, f"{P.rel(card, root)} is there: a kit is opened once")
    home = home_of(a.brand, a.style, engine.get("id"))
    start = root / f"components/styles/{a.style}/kit-start"
    made = []
    # what a kit in this style starts with: copied once, then the series' own
    values = {"brand": a.brand, "home": home, "sound": f"{home}/sound", "kit": kit_id}
    for src in sorted(start.rglob("*")) if start.is_dir() else []:
        rel = src.relative_to(start)
        if not src.is_file() or "__pycache__" in src.parts or str(rel) == "README.md":
            continue
        dest = root / home / rel
        if dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in TEXT:
            text = src.read_text(encoding="utf-8")
            for key, value in values.items():
                text = text.replace("{{" + key + "}}", value)
            dest.write_text(text, encoding="utf-8", newline="\n")
        else:
            shutil.copy2(src, dest)
        made.append(P.rel(dest, root))
    formats = sorted(p.stem.split("-", 1)[1] for p in (root / home / "style").glob("captions-*.ass"))
    styles = {}
    for f in sorted((root / home / "style").glob("captions-*.ass")):
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("Style:"):
                name = line.split(":", 1)[1].split(",")[0].strip()
                styles.setdefault(name.lower(), name)
    pages = [(root / home / "assets.md", register_text(a.brand)),
             (root / home / "capabilities.md", manual_text(a.brand, kit_id, fmt.get("canvas"), home)),
             (root / home / "rig/regress.json", json.dumps({"brand": a.brand, "frames": []}, indent=1) + "\n"),
             (card, card_text(kit_id, a.brand, brand.get("name") or a.brand, a.style, home, formats, styles, date))]
    for path, text in pages:
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        P.write_new(path, text)
        made.append(P.rel(path, root))
    for path in made:
        print(f"MADE kit {path}")
    print(f"next: name the kit on the first season's order ({kit_id}@0.1: kit, sound, captions); its build makes the character first "
          f"(the lot hero). Check: python3 src/prod/rigcheck.py {kit_id}")
    print(json.dumps({"errors": 0, "function": FUNCTION, "kit": kit_id, "version": "0.1", "home": home, "made": made}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
