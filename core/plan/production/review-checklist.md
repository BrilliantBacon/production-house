<!-- Working rules: what each check of a storyboard means. -->

# What the storyboard checks mean

> **Who uses this:** `src/prod/sbcheck.py` prints the codes of this page beside what it finds (H1, B2, C3 …); whoever stages a storyboard looks them up here, and answers those that only eyes can judge. A season's storyboards are approved by a record after the check (`accept.py storyboard`); nobody runs this page as a review. A photo's storyboard is read by the producer against §2 and §3, and its verdict stands in a file (§4).
>
> Numbers live in the theme and format headers; if an example here differs, the headers win. The items name the values (for example `theme.max_words`); look them up in the files the storyboard's `uses` names. The codes S4 to S10 (a storyboard held to its movie script, its claims, the kit's calls, his looks) stand in `storyboard-short.md` §8.
>
> **"No text":** in this project, "no text" means no text painted into the scene. Captions planned in the timing sheet are required.

## 1. Kinds of check
- **block:** must pass for an approval;
- **advice:** a note only;
- **escalate:** the producer decides.

## 2. The checklist
| # | Check | Kind |
|---|---|---|
| **A. Brand, theme, series** | | |
| A1 | On model, per `brand.md` (Review rules) and the model sheet (or its fallback). | block |
| A2 | Personality per `brand.md` (Review rules), including its limit on big reactions, and what it counts as one (where it says nothing: the whole of him leaves his pose at once, or a sign is drawn over his head). | block |
| A3 | Only the sets and cast that `brand.md` and the series bible allow. Nothing breaks `canon.md`. | block |
| A4 | The voice matches the brief's `voice_mode`. Spoken words are easy English and are also shown as text. | block |
| A5 | Openly fictional; never pretends to be real. Family-safe: no swearing, politics, cruelty to animals, or unsafe acts a child could copy. The brand's own safety rules (`brand.md` Review rules) hold. Flash safety: at most three flashes in any one second, and no full-frame white or red flash (editing guide §3). | block |
| A6 | Theme: a standalone episode (no cliffhanger); follows the theme as written; invents no theme rules. | block |
| **B. Story and timing** | | |
| B1 | The logline (episode header) is one sentence with a want, an obstacle and a payoff. | block |
| B2 | Hook: frame 0 follows the format's frame-0 rule (and the series template); the first read starts by `format.timing.first_read_by_s`; the situation is clear by the fit's `hook_by_s` (the smallest among the target platforms); a hook text, if any, is on screen by `format.timing.hook_text_by_s`. | block |
| B3 | Every shot has an event; cause comes before reaction; every setup pays off. | block |
| B4 | Reads: block if a story read is shorter than `format.timing.min_read_s` and isn't anticipated; advice if it is shorter than `format.timing.short_read_s`. No two story reads overlap. A caption is a read: it may overlap only the read it labels. | block (advice in the short band) |
| B5 | Ending: the last read ends at least `format.timing.end_hold_s` before the out-transition starts. The end follows the fit's `end_style`: `loop` or `button` (shorts), or `end_screen` (long: the last `fit.end_screen_s` is a calm closing shot with no story read and no text; `sbcheck` checks it). | block |
| B6 | A transition at every seam (in, between shots, out), from `capabilities.md`. Between shots, a straight cut (a one-frame `Cut.` row) is fine; the opening follows the frame-0 rule. | block |
| B7 | Pacing: no padding, no rushing. | advice |
| B8 | Sound plan: the cues sit on the reads; no cue hides a voice line. | advice |
| B9 | In a season: the storyboard follows its movie script beat for beat, at the script's seconds. Long: it keeps the script's segments in the same order, each at most `format.pacing.max_segment_s` long and with its own payoff, and the end screen after them. | block |
| B10 | No dead time (story guide §8): no gap between story reads longer than `format.pacing.max_gap_s` (`sbcheck` lists them as WARN B10), unless "Assumptions" explains it as a planned beat. Long: the segment lines cover the episode up to the end screen, and every segment has its own payoff and lasts at most `format.pacing.max_segment_s` (`sbcheck` warns, B10). | block |
| **C. On-screen text and easy English** | | |
| C1 | Every word is on the theme's or the series' `words.txt`. A word counts as listed if its base form is listed (-s, -es, -ed, -ing; theme §3). At most `theme.max_new_words` new word per episode, and the picture must show its meaning. | block |
| C2 | At most `theme.max_words` words per text, `format.max_chars_line` characters per line and `format.max_lines` lines. | block |
| C3 | Each text stays on screen at least `theme.sec_per_word` × words + `format.extra_s`, and at least `theme.min_text_s`. | block |
| C4 | One text at a time: texts never overlap. | block |
| C5 | The planned layout: each text's zone is clear of the face band in every shot it is on screen in (the framing table in `capabilities.md` for the storyboard's canvas: `framings` for 9:16, `framings_16x9` for 16:9), and of the key action. | block |
| C6 | Correct spelling and grammar; the simple present; no idioms, slang or word play that needs advanced English. | block |
| C7 | Picture first: the story is clear with the text hidden; the text adds the joke. | block |
| C8 | Long: the "Thumbnail" section plans the YouTube thumbnail: a frame time (or a still pose), 1–4 words that pass C1, C2 and L1, and a zone clear of the face. | block |
| **D. Format, platform fit and safe areas** | | |
| D1 | Canvas, aspect, fps and length match the format file (the length: or the order's own, when the order says why it is another, `length_why`). | block |
| D2 | Text zones come from the format. The main character's face stays inside the safe box in every shot where it is in frame (the standard framings do; check any other placement); a cutaway that leaves it out on purpose says so in its shot line (storyboard template §4). So does **the key action**: the prop or the movement the joke depends on, and any emote on it (the app's buttons cover the edges). A prop the joke depends on stays mostly inside the safe box while it matters: more than half of it, and always its action point (where it is hit, touched, opened or splashed). Measure the half on the part a viewer could see: a part cut off by the frame's edge counts as outside; a part hidden inside or behind another object (his own body included) is left out. Measure it on the drawn outlines in the rig, not on the prop's own box. Only its entrance or exit may cross further. Of a part that does something, the end that does it is always inside (the strings of a guitar, the mouth of a trumpet that plays); the rest of it may cross the edge. | block |
| D3 | No long black or empty frames at the start or the end. | block |
| D4 | The shots leave room for text (the composition plans the text zones). | advice |
| D5 | Follows the fit file of **every** target platform (`for_platforms`): its vibe, `target_s` (but for a season whose order says why its length is another), `hook_by_s`, `max_texts`, `end_style`, and its "Don't" list. | block |
| **L. No links, no ads (rule F1)** | | |
| L1 | No link, "link in bio", shop, product, price, discount, QR code or "buy", in the picture, the text or the voice. | block |
| L2 | No real brands, logos, products, real people or other creators' characters; no mascot or demo character of a tool (F7). | block |
| L3 | The episode's `kind` is not `promo`, unless `links_open` on the rules page is `true`. | block |
| L4 | So no disclosure (#ad) is used or needed. | block |
| **F. Originality** | | |
| F1 | Not the same premise + punchline as an earlier episode (`episodes.md`). **The seed** is the producer's choice: if it repeats one of the last 10 episodes' seeds, escalate it; don't fail the writer for it. | block (seed: escalate) |
| F2 | Running gags only as `series.md` allows. | block |
| F3 | Nothing copied from the animation kit's demo or from known videos of other creators. | block |
| **G. The engine can make it** | | |
| G1 | Uses only what `capabilities.md` lists. Anything else is under "New assets", with a size (S prop, M set, L rig ability). | block |
| G2 | New assets are S or M only. | escalate (if L) |
| G3 | No text painted in the scene; no 3D; one camera level; transitions from `capabilities.md`; no watercolour fills unless the maker renders on the GPU. | block |
| G4 | The render cost is fair for the length. | advice |
| **H. The storyboard file** | | |
| H1 | The header is complete and right (the template's fields; the IDs; `derived_from` on every version after the first; tags from the series vocabulary). | block |
| H2 | The timing sheet (or the Panels table) parses. `sbcheck.py` passes, or each remaining warning is explained under "Assumptions". | block |
| H3 | A revision answers every required change it was made for. | block |

## 3. Photo storyboards
The same checklist, with these changes:
- **B is replaced by:**
  - **P1:** one setup and one punch (a single panel holds both; a strip goes setup → punch, in order);
  - **P2:** every panel's text is short enough to read at the photo format's `readable_width_px`. Whoever makes the photo checks the pixels.
- **C2** applies to each panel's text. **C3** is n.a. **C4** becomes "at most one text per panel".
- **C5** uses each panel's framing.
- **D** uses the photo format: the margins, the zones, and the centre 3:4 area (`grid_safe_x`).
- **Grabs:** a `grab:<storyboard_id>@<seconds>` source names a storyboard of this episode, and its timing sheet shows the needed pose at that time.
- **D5** uses each fit file's `photo` block.

## 4. A photo's verdict
`newpiece.py` opens a photo only when `<storyboard_id>.review.md` lies beside its storyboard and says `approved` (no block item fails). `revise`: block items fail, each with the exact fix. `escalate`: the components disagree, or something outside the storyboard is missing.

~~~md
# Review of <storyboard_id> (round 1)

```json
{"type": "review", "storyboard": "<storyboard_id>", "round": 1, "verdict": "<approved | revise | escalate>", "blocking": <how many block items fail>,
 "reviewed_by": "producer/<model name>", "date": "<YYYY-MM-DD>", "note": "<one short line, or null>"}
```

## Required changes
1. <"T2: 6 words need 3.5 s on screen; it has 1.8 s. Make it 3.5 s long, or cut it to 2 words.">
~~~
