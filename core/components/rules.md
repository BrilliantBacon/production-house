<!-- The fixed rules: one file that both modules obey (input 13). Only the owner changes a rule; the producer writes the change. A page that needs a rule names this file and does not copy it. -->

# The fixed rules

```json
{
  "type": "rules",
  "id": "rules",
  "version": "1.1",
  "links_open": false
}
```

> `"links_open"`: `false` means that no film of the house advertises, and every order says `"product": "none"` (checked by `src/order.py`).

## 1. For both modules: what a story and a video never do
| # | Rule |
|---|---|
| F1 | **No ads:** no link, shop, price, product or "buy" in any story or video while `links_open` is `false`. An episode of the kind `general` never advertises. |
| F2 | **No real brands,** logos, products or real people. |
| F3 | **Original work:** no character, name, plot or design copied from an existing work. Learning how a work tells its story is fine. |
| F4 | **Openly fictional:** a cartoon that never pretends to be real. |
| F5 | **Family-safe:** anyone can watch. No swearing, no politics, nobody is laughed at for being weak; no cruelty to animals; no unsafe act a child could copy. |
| F6 | **Real animal care:** nothing that harms a real animal is shown as fine (food that is poison to it; hurting it for a laugh; tying it up). |

## 2. For Video production only: what a file never holds
| # | Rule |
|---|---|
| F7 | **Never Clawd** (Anthropic's mascot), and no other mascot or demo character of a tool or a company. |
| F8 | **Only licensed assets:** every sound, font, model, texture or picture we did not make has its source, licence and date written down. Never a non-commercial one: no AudioLDM2 or MusicGen output, no ElevenLabs free tier, no CC-BY-NC, nothing from a folder whose name says NONCOMMERCIAL. |
| F9 | **Every word on the screen goes through ASS/libass,** never ffmpeg `drawtext`: it knows none of the house's styles, zones and line breaks. |
| F10 | **No tool posts anything.** Posting is always by hand, by the owner. |

## Changelog
- 1.1: F6 speaks of a real animal of any kind. (Later, in words only: F1, F6 and F9 say the same more plainly.)
- 1.0: gathered in one place; no rule was changed.
