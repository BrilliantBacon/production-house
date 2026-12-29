<!-- Format component: short (vertical video). -->

# Format: short (vertical video)

```json
{
  "type": "format",
  "id": "short",
  "version": "1.0",
  "status": "active",
  "for_both": ["aspect", "length_s", "platforms", "max_chars_line", "max_lines", "extra_s", "pacing"],
  "kind": "video",
  "aspect": "9x16",
  "canvas": [1080, 1920],
  "fps": 24,
  "length_s": [10, 45],
  "platforms": ["tt", "fb", "ig"],
  "safe": {"top": 270, "bottom": 480, "left": 130, "right": 140},
  "zones": {"top": [270, 560], "bottom": [1150, 1440]},
  "text_min_cap_px": {"hook": 45, "other": 35},
  "max_chars_line": 20,
  "max_lines": 2,
  "extra_s": 0.5,
  "timing": {"first_read_by_s": 0.5, "hook_text_by_s": 0.3, "min_read_s": 0.3, "short_read_s": 0.5, "end_hold_s": 0.6, "maker_shift_max_s": 0.2},
  "pacing": {"max_gap_s": 1.5},
  "first_frame": {"min_ratio": 0.5, "measure_scale": [270, 480], "min_iris_radius_px": 600},
  "loudness": {"target_lufs": -14, "target_tp_db": -2, "pass_lufs": [-15, -13], "max_tp_db": -1},
  "file": {"container": "mp4", "vcodec": "h264", "pix_fmt": "yuv420p", "acodec": "aac", "audio_hz": 48000, "channels": 2, "duration_tol_frames": 1}
}
```

> **What this is:** the deliverables spec for vertical video: the file, the allowed length, the safe box, the text zones, the text size, the timing values, the first frame and the loudness.
> **Platforms:** TikTok, Facebook Reels and Instagram Reels (`platforms`). A short that is posted as a YouTube Short is the same file: it needs no fit of its own. A cut of its own for YouTube needs a `short` block in the YouTube fit and `yt` in `platforms`: ask for it in your project's `plan/core-bugs.md`.
> **What is not here:** the target length, the hook time, the amount of text, the end style, the music and the cover are chosen per platform, in `components/platforms/<code>.md`.
>
> Numbers live in the theme and format headers; if an example here differs, the headers win. Checklists and agent files name the values (for example `format.max_chars_line`) instead of copying the numbers.

> **For both modules** (input 2, the episode plan): the keys named in `"for_both"`: `aspect`, `length_s`, `platforms`, `max_chars_line`, `max_lines`, `extra_s`, `pacing`. **For Video production only** (input 26, the file numbers): every other number of this page. The Story writer is given the first group and nothing else.

## 1. File
- `canvas` 1080×1920 (9:16) at `fps` 24.
- H.264 yuv420p video and AAC 48 kHz stereo sound (`file`).
- The final file is named by its content ID: `<content_id>.mp4`.
- A textless master (`master.mp4`, the same picture and sound with no captions) is always kept, so new cuts are cheap.

## 2. Length
- Allowed range: `length_s`.
- Each platform's target (`target_s`) is in its fit file and sits inside this range.
- Length is a test parameter: a test changes it inside the range.
- A season that is wanted shorter or longer says why on its order (`length_why`, beside `length_s`): then its films keep to the order's length, and to no other.

## 3. Safe box and text zones
- **Safe box:** margins `safe` (top 270, bottom 480, left 130, right 140), so x 130–940 and y 270–1440.
  - Text and the main character's face stay inside it during key reads.
- **Text zones** (`zones`): every text has one.
  - `top` = y 270–560;
  - `bottom` = y 1150–1440.
- A text's zone must be clear of the main character's face in **every shot the text is on screen in**. The face band of each framing is in the kit's manual (`capabilities.md`) (Framings).
- The zones hold at most `max_lines` lines of the hook style. The brand's caption styles are sized so they do.
- `[⚠]` The safe box is a conservative mix of 2025–26 safe-zone guides for organic TikTok, Reels and Shorts posts (not ads). The guides disagree:
  - one Shorts guide gives a 200 px top margin, another 380 px;
  - Meta's guidance for Reels ads keeps the bottom 35% clear;
  - a long post caption pushes TikTok's bottom zone higher.

  Confirm with one private test post per platform, then fix the numbers in a version bump.

## 4. Text size and lines
- **Minimum cap height** (the height of a capital letter, in pixels on the 1920-tall frame), `text_min_cap_px`:
  - hook ≥ 45 px;
  - other text ≥ 35 px.
- Cap height, not font size, because fonts differ: Lilita One at ASS size 68 has a cap height of 42 px, another font at the same size 29 px `[✓ measured]`.
- The brand's caption styles are sized from these minimums. The maker measures them (maker check M6).
- At most `max_chars_line` characters per line and `max_lines` lines per text. The theme limits the words per text.
- **Reading time:** each text stays on screen at least the theme's `sec_per_word` × words + `extra_s`, and at least the theme's `min_text_s`.

## 5. Timing values (`timing`)
| Name | Meaning |
|---|---|
| `first_read_by_s` | The first story read starts by this time. |
| `hook_text_by_s` | A hook text, if there is one, is on screen by this time. |
| `min_read_s` | A story read shorter than this blocks the review, unless it is anticipated. |
| `short_read_s` | A story read shorter than this gets advice. |
| `end_hold_s` | The last read ends at least this long before the out-transition starts. |
| `maker_shift_max_s` | The maker may move a read by at most this much without a new storyboard. |

The time by which the situation must be clear (`hook_by_s`) is per platform, in the fit files.

**Pacing** (`pacing`), so no moment is dead (story guide §8):
| Name | Meaning |
|---|---|
| `max_gap_s` | The longest gap between two story reads, when there is nothing new to notice. `sbcheck` warns about a longer gap (review check B10); a planned beat is explained under the storyboard's "Assumptions". |

`[craft]` A starting value (a short has a new beat every second or so). Tune it from the owner's notes and, later, from retention data.

## 6. First frame (frame 0)
Frame 0 is the default cover and the scroll-stop moment.

**Rule:**
> Frame 0 shows the set with the main character's whole head and body. Allowed openings: a camera push already moving at frame 0; an iris that starts at radius ≥ 600 px (`first_frame.min_iris_radius_px`), centred on the main character's middle, and at least the first framing's whole-body radius (the kit's manual (`capabilities.md`), `frame0_iris`); a wipe already more than half open. No fade or iris from black, and no iris from face size.

- So the first shot uses a framing with the whole body in frame (the brand's framing table).
- **Measure it (maker check M10):** frame 0's mean brightness must be at least `first_frame.min_ratio` × the median frame's. Use this one command, with `measure_scale` as the size:

```bash
ffmpeg -v error -i <final.mp4> -vf "scale=270:480:flags=area:in_range=tv:out_range=pc,format=gray" -f rawvideo - \
| python3 -c "import sys,statistics as s;b=sys.stdin.buffer.read();n=129600;m=[sum(b[i:i+n])/n for i in range(0,len(b)-n+1,n)];print('frame0',round(m[0],1),'median',round(s.median(m),1),'pass',m[0]>=s.median(m)/2)"
```

- (A clip that opens on black fails it: `frame0 12.0 median 160.0 pass False`.)
- Where the 600 px come from: a circle with a radius of 600 px lights 52 % of the frame, one of 450 px only 31 %, and frame 0 has to be at least half as bright as the film's middle frame (`min_ratio`). A film that starts at its brightest place passes with less, one that starts in a dark corner needs more. How much the whole of him needs in each framing is the kit's to say (`frame0_iris` in its manual).
- `finish.sh` prints the same numbers in its JSON summary line (`frame0_ratio`).

## 7. Loudness
- `finish.sh` aims at −14 LUFS / −2 dBTP. **Pass: −15 to −13 LUFS, true peak ≤ −1 dBTP** (`loudness`).

## 8. Ending
- No long black tail.
- The end style (`loop` or `button`) comes from the platform fit.

## 9. Captions file
- The brand's style file for this format (`style/captions-short.ass`), plus one event per text row of the storyboard.
- `src/prod/sb2ass.py` puts each text into its place (zone → alignment and margins):
  - zone `top`: top-centre, with the top edge at the start of the top zone;
  - zone `bottom`: bottom-centre, with the bottom edge at the end of the bottom zone;
  - side margins: `safe.left` and `safe.right`.
- Text only ever goes through ASS/libass, never ffmpeg `drawtext`.

## Changelog
- 1.0: the first version in use. No number of the header has changed since a video was first made with it.
