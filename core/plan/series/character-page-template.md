<!-- Template: the character page of a new series (plan/operating-new-series.md §2, step 3). Copy everything below the cut line (the one with the scissors; it stands once) to components/brands/<code>/brand.md and fill in every <…>. Both modules read the page (inputs 8, 9 and 10). -->

# The character page: how to write it

- **What it is:** who the main character is: his character, his looks in words, his voice, his world, and the rules every piece of this series follows. It is where the series starts; the stories may add to it.
- **Where it comes from:** `input/character.md`, what whoever asks for the series said of the character. Each of its lines has its place here: who it is (§1), its looks and the drawings that were given (§2), what it is like (§3), its voice (§4), its home and the others (§5), what must never be shown (§9). What that page leaves open is yours to write.
- **What is never on it:** how he is drawn. No colour code, no file of a kit and no name of a kit's drawing: those are the kit card's (`components/kits/<code>-<style>/kit.md`). (The pictures that were given do stand on it, §2.) The look in general is the look card; the technique is the style sheet.
- **His looks in words** (§2) are what the builder draws him from, and what the director judges the first model sheet against. Write what must always be true of him: his shape, his colours in plain words, the one or two marks nobody else has. **As exact as somebody needs it who has never seen him and will draw him:** the size of each part against another part ("the eyes are a third of his head"), its shape, its place; never a number of pixels. **These sizes are a first guess until he is drawn once:** where two of them do not fit together, the drawer asks (the read-back), the answer stands in his build order, and the drawing goes by the order. The page is mended after the season, in a new version: a change before that opens the order and the script again. **A mark on one side** (a monocle, one glove): name it by **his own side** (his own left, his own right), never by the screen. A character seen in profile shows the side that is behind him as he walks on: **facing screen right he shows us his own right side; facing screen left, his own left.** Where he is on screen and which way he faces is not this page's: the staging sheet says it.
- **The review rules** (§9) are the checks the reader, the director and the maker hold every page and video to. Keep R1 to R7 in this order; write each for this character. What else must hold in this series (for small children, say) is R8 and on.
- **The header:** `"id"` is the brand code; `"version"` starts at `"1.0"`; `"main_character"` is how the pages call him (his name, or what he is: "the <animal or thing>"), **the very same words as his name in the cast of every script**, for that is how the programs know which one he is; `"elements"` is the path of the story canon; `"voice"` says which voice modes exist and which is the default (the house's default is no voice: `none`).
- The owner reads this page: the character is the brand, and the brand is theirs.

---8<---
<!-- Brand component: <the series' name> (<code>). The character page of the series: who he is. The owner decides brand changes. -->

# Brand: <the series' name>, `<code>`

```json
{
  "type": "brand",
  "id": "<code>",
  "version": "1.0",
  "status": "active",
  "name": "<the series' name>",
  "display_name": null,
  "main_character": "<how the pages call him>",
  "elements": "components/brands/<code>/elements.md",
  "voice": {"modes": ["none"], "default_mode": "none", "source": "synth"}
}
```

> **What this is:** who <the main character> is: his character, his looks in words, his voice, his world, and the rules every piece of this brand follows. **Both modules read it.**
> **What is not here:** how he is drawn. The drawings, the colours, the letters and the sound files are in the kit card; the look in general is the look card; the technical style is the style sheet.
>
> **Not a limit on stories:** this file says where the brand starts. A story plan may add to his world (`plan/story/story-process.md` §8a). He stays this character: his look and his nature. What the stories invent is listed in `elements.md`.
>
> **Sources:** `input/character.md`, <the date>: what was asked for; its lines marked `(proposed)` are the producer's idea.

## 1. Identity
- Name: <name>, `brand_id` = `<code>`.
- The name on the screen is `display_name`. **While it is `null`, no name appears in a film.**
- Openly fictional: a cartoon, never presented as real.

## 2. <The main character> (his looks in words)
- **Look:** <what he is, in one line>:
  - <his shape: the body and the head (or that he is one piece), what he stands and moves on, what he takes hold of things with>;
  - <his colours, in plain words>;
  - <his face at rest: the eyes, the brows, the mouth>;
  - <the one or two marks nobody else has>;
  - <the parts that carry his feeling and his jokes (the eyes, the brows, an arm, a hat: whatever his signature moves use): say each one large and clear enough to read when he is small on a phone, and how far it moves at its biggest ("the brows jump up over the hat")>;
  - <what he looks like from his other side, where a one-sided mark does not show: what is left to know him by>;
  - <each extreme state the stories will use (sunburnt, covered in flour): what it looks like, so that he is still plainly himself>.
- **Drawings that were given:** <none; or each picture in `ref/` by its path, like `ref/front.png`, with what in it counts and what does not>.

## 3. Personality
- <who he is, in one line>.
- <what he wants; what he loves>.
- <what he dislikes or fears>.
- <how he reacts: what is his default, and what is rare and saved for the payoff>.
- Universal, everyday situations only: a joke never needs local knowledge.

## 4. Voice
- Modes: <`none` | `own_sounds` | `talk`>. Default: **`none`** (sound effects carry the story) unless the owner chooses otherwise.
- **With `none`: no sound from his mouth, throat or nose at all.** What stays: the sounds of what he does with things (his feet on gravel, the creak of his chair): what one sees him do is heard.
- Anything said in words appears on screen as text.

## 5. World and cast
- **The home:** <the place where he lives, in two lines>. The place and the time are the setting card's (`components/settings/<code>-<place>-<time>.md`); every place and thing of the stories is in `elements.md`.
- **The other regular characters:** <who else lives there or comes by; for each one, how it looks and what it is to him>.
- Local details are welcome as flavour only.

## 6. Language on screen
- Per the theme the order names (`components/themes/<theme_id>/theme.md`) and its word lists.

## 7. How he looks on screen
Not in this file. The look card tells both modules what the film feels like; the style sheet and the kit card tell Video production how it is drawn.

## 8. Sound
What he may sound like is §4. The sound kit and its levels are in the kit. **No baked-in music by default:** the order says whether a season has music.

## 9. Review rules (the brand-specific checks)
| # | Rule | Used by |
|---|---|---|
| R1 | **On model:** <the looks of §2 that never change>. Production compares with the kit's model sheet. | A1, M1 |
| R2 | **Personality:** <his default: what he is like most of the time; how many big reactions a short may have (one or two), and what counts as one: the whole of him leaves his pose at once (a cartwheel, a faint), or a sign is drawn over his head. A hero who always moves like that: say which of his moves counts>. Small reactions are free: <a look, a shrug, …>. | A2 |
| R3 | **Cast and sets:** only <the cast of §5>, and the places and things of the story canon (`elements.md`). | A3 |
| R4 | **Voice:** as the order's voice mode. Spoken words also appear as text. | A4 |
| R5 | **Real animal care:** nothing harmful to a real <animal of his kind> is shown as fine. Examples: <…>. (A hero who is no animal: the same for every animal in the films, and nothing a child could copy and be hurt by.) | A5 |
| R6 | **No name on screen** while `display_name` is `null`. | A5 |
| R7 | **The fixed rules** (`components/rules.md`), among them F7: never a mascot or a tool's demo character. | L2, M11 |

## 10. Rules for all content of this brand
The fixed rules, `components/rules.md`: no ads, no real brands, original, openly fictional, family-safe, real animal care. They are the same for every brand, so they are not copied here.

## 11. Files of this brand
`brand.md` (this page) and `elements.md` (the story canon) belong to the stories. Everything else in this folder is the drawing kit; the kit card lists it.

## Changelog
- <date>: v1.0. The first version, from <the source>.
