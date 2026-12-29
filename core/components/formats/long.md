<!-- Format component: long (horizontal video for YouTube). -->

# Format: long (horizontal video)

```json
{
  "type": "format",
  "id": "long",
  "version": "1.0",
  "status": "active",
  "for_both": ["aspect", "length_s", "platforms", "max_chars_line", "max_lines", "extra_s", "pacing"],
  "kind": "video",
  "aspect": "16x9",
  "canvas": [1920, 1080],
  "fps": 24,
  "length_s": [180, 600],
  "platforms": ["yt"],
  "safe": {"top": 54, "bottom": 130, "left": 96, "right": 96},
  "zones": {"top": [54, 270], "middle": [390, 690], "bottom": [760, 950]},
  "text_min_cap_px": {"hook": 45, "other": 35},
  "max_chars_line": 20,
  "max_lines": 1,
  "extra_s": 0.5,
  "timing": {"first_read_by_s": 0.5, "hook_text_by_s": 0.3, "min_read_s": 0.3, "short_read_s": 0.5, "end_hold_s": 0.6, "maker_shift_max_s": 0.2},
  "pacing": {"max_gap_s": 4.0, "max_segment_s": 45},
  "first_frame": {"min_ratio": 0.5, "measure_scale": [480, 270], "min_iris_radius_px": 600},
  "loudness": {"target_lufs": -14, "target_tp_db": -2, "pass_lufs": [-15, -13], "max_tp_db": -1},
  "file": {"container": "mp4", "vcodec": "h264", "pix_fmt": "yuv420p", "acodec": "aac", "audio_hz": 48000, "channels": 2, "duration_tol_frames": 1}
}
```

> **What this is:** the deliverables spec for horizontal video, for YouTube.
> **Platform:** YouTube (`platforms`). Its fit file is `components/platforms/yt.md`.
>
> Numbers live in the theme and format headers; if an example here differs, the headers win.

> **For both modules** (input 2, the episode plan): the keys named in `"for_both"`: `aspect`, `length_s`, `platforms`, `max_chars_line`, `max_lines`, `extra_s`, `pacing`. **For Video production only** (input 26, the file numbers): every other number of this page. The Story writer is given the first group and nothing else.

## 1. File
- `canvas` 1920×1080 (16:9) at `fps` 24; the same codecs and loudness as `short` (`file`, `loudness`).
- The final file is `<content_id>.mp4`, and a textless master `master.mp4` is kept.

## 2. Length
- Allowed range: `length_s` (3–10 minutes). The target is in the YouTube fit file.
- `[⚠ re-check]` YouTube treats vertical or square videos of up to 3 minutes as Shorts. A 16:9 video stays a normal video; the 3-minute floor is our choice, so "long" really means long.
- A season that is wanted shorter or longer says why on its order (`length_why`, beside `length_s`): then its films keep to the order's length, and to no other.

## 3. Safe area and text zones
- **Safe area** (`safe`): text inside 5% margins (96 px left and right, 54 px top), and above the bottom 12% (130 px), where the player controls sit.
- **Text zones** (`zones`):
  - `top` = y 54–270;
  - `middle` = y 390–690: title and chapter cards of a compilation only (between the shorts). On 16:9 the main character's face stands there in most framings, so an original episode puts its chapter cards in the `top` zone (`sub` style; story guide §4);
  - `bottom` = y 760–950.
- `[⚠]` Starting values. Check them on the first long piece, then fix them in a version bump.

## 4. Text size and lines
- Minimum cap height on the 1080-tall frame (`text_min_cap_px`): hook ≥ 45 px, other text ≥ 35 px. That is about the size of standard subtitles.
- At most `max_chars_line` characters per line and `max_lines` lines. **One line on `long`**: the zones are low, and two lines of a hook or a punch fill them to the edge or leave them (`[✓ measured]`: 182 px of the 190 with the start letters, more with a taller font). A longer text is split into two texts, one after the other. Reading time as in `short` (theme `sec_per_word` × words + `extra_s`, at least theme `min_text_s`).
- Caption styles: `style/captions-long.ass` in the brand folder.

## 5. First frame
- On YouTube the thumbnail is the cover, but frame 0 still starts playback: **no black or empty frame 0** (maker check M10).
- M10 uses the `short` command with `scale=480:270` (the same pixel count, so `n=129600` stays).
- An iris opening follows the `short` rule (`short.md` §6): it starts at radius ≥ `first_frame.min_iris_radius_px`, centred on the main character's middle. On 16:9 the whole of him usually fits in less (the kit's manual, `framings_16x9`), so the format's 600 px is the start radius. `[✓ measured: with 600 px frame 0 passes M10 with room to spare]`

## 6. Three kinds of long video
| Kind | What | Needs |
|---|---|---|
| **An original episode** | Written for this format, in a long season (`plan/production/producer.md` §1a). The programs and the templates are made for this one. | a long storyboard; the kit's 16:9 staging |
| A compilation | Approved shorts one after the other. Each short sits in the centre at full height (608 px wide), with the brand background on both sides. Short chapter cards (zone `middle`) go between the shorts. | today's engine |
| Shorts staged again | The same stories, staged for 16:9 | the kit's 16:9 staging |

**An original episode:**
- The shape is in the story guide (§4, Long): a cold open, one goal told as segments, a midpoint surprise, a finale and the end screen.
- Pacing: §7.

**A compilation:**
- Use the shorts' **textless masters**, never their finals. Burned-in captions would shrink to about 20 px cap height, below the minimum.
- The compilation storyboard re-times each short's texts on the long timeline, in the long zones and styles.
- The episode is `kind: compilation` with `sources`, and the piece is `change_type: compilation` with `sources`: both list the **content IDs** of the pieces used.

## 7. Pacing (`pacing`)
| Name | Meaning |
|---|---|
| `max_gap_s` | The longest gap between two story reads, when there is nothing new to notice. `sbcheck` warns about a longer gap (review check B10); a planned beat is explained under the storyboard's "Assumptions". |
| `max_segment_s` | The longest segment: a mini-story with its own small payoff (story guide §4; `sbcheck`, review check B10). |

`[craft]` Starting values: a long video can breathe more than a short, but something new still happens every few seconds (on average about one story read every 2–3 s; typical segments 20–40 s). The editing guide asks for a change of framing (or another free tool of the story guide's variety toolkit) about every 10 s. Tune them from the owner's notes and, later, from YouTube's retention graph.

## Changelog
- 1.0: the first version in use. No number of the header has changed since a video was first made with it.
