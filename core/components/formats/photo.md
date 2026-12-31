<!-- Format component: photo (still image or carousel for Facebook and Instagram). -->

# Format: photo (still or carousel)

```json
{
  "type": "format",
  "id": "photo",
  "version": "1.1",
  "status": "active",
  "for_both": ["aspect", "platforms", "max_chars_line", "max_lines"],
  "kind": "still",
  "aspect": "4x5",
  "canvas": [1080, 1350],
  "render_canvas": [1080, 1920],
  "fps": 24,
  "panels": [1, 4],
  "platforms": ["fb", "ig"],
  "safe": {"top": 60, "bottom": 60, "left": 60, "right": 60},
  "grid_safe_x": [34, 1046],
  "zones": {"top": [60, 380], "bottom": [970, 1290]},
  "text_min_cap_px": {"hook": 45, "other": 35},
  "max_chars_line": 20,
  "max_lines": 2,
  "readable_width_px": 360,
  "file": {"master": "png", "upload": "jpg", "jpg_qscale": 2, "color": "sRGB"}
}
```

> **What this is:** the spec for still images: a single-panel gag (key art), or a comic strip of 2–4 panels posted as a carousel.
> **Platforms:** Facebook and Instagram (`platforms`). Their fit files have a `photo` block.
>
> Numbers live in the theme and format headers; if an example here differs, the headers win.

> **For both modules** (input 2, the episode plan): the keys named in `"for_both"`: `aspect`, `platforms`, `max_chars_line`, `max_lines`. **For Video production only** (input 26, the file numbers): every other number of this page. The Story writer is given the first group and nothing else.

## 1. Size and how it's made
- **Aspect:** 4:5, `canvas` 1080×1350 (the default feed post).
  - `1x1` and `9x16` photos are allowed later: add their zones in a version bump the first time one is planned.
- **Render at 9:16, then crop** (`render_canvas`): until the sets are placed relative to the canvas size, the maker renders at 1080×1920 and crops to 1080×1350 (`crop=1080:1350:0:<y>`).
  - The crop offset `y` can be 0 to 570 (the `render_canvas` height − the `canvas` height). The framing bands in the kit's manual (`capabilities.md`) are on the 9:16 render, so on the photo they move up by `y`.
  - The storyboard plans each panel so that some `y` keeps its text zone clear of the face band and keeps the whole head band in the photo (`sbcheck` prints that range). The maker picks `y` in the range so that the whole main character fits too.
  - If they can't both fit, plan the panel in the `wide` framing.
- `[⚠]` Platform photo sizes and profile-grid crops change often. In 2025 the Instagram grid moved to a 3:4 crop, so keep key content inside the centre 3:4 area: x 34–1046 on a 4:5 image (`grid_safe_x`).

## 2. Panels
- `panels`: 1–4 per piece. A carousel is **one** content piece.
- Each panel is either:
  - `still`: a pose made for the photo (`still.js`; panel k is drawn at t = k s, k = 1, 2, …, as `render.mjs --piece=<id> --stills` reads it);
  - `grab:<storyboard_id>@<seconds>`: a frame taken from the **textless master** (`master.mp4`) of the finished piece made from that storyboard.
- A photo with grabbed panels waits until its video piece is finished.

## 3. Text
- **Margins:** `safe`, 60 px on every side.
- **Zones** (`zones`, on the 1080×1350 image):
  - `top` = y 60–380;
  - `bottom` = y 970–1290.
- **Size:** the same minimum cap heights as `short` (`text_min_cap_px`: hook ≥ 45 px, other ≥ 35 px). A feed photo is shown at the same width as a short: the full phone width.
- **Readable small:** every text must still be readable when the image is shrunk to `readable_width_px` (360 px) wide, about the size of a profile-grid tile. The maker checks a 360-px copy.
- Lines: at most `max_chars_line` characters and `max_lines` lines; words per text: the theme's `max_words`.
- At most one text per panel.
- Caption styles: `style/captions-photo.ass` in the brand folder. One ASS file per panel, with every event starting at 0:00:00.00.

## 4. Files
- A PNG master and a JPG for upload, per panel: `renders/p01.png`, `renders/p01.jpg`, `p02`…
- sRGB; JPG quality about 95 (`ffmpeg -q:v 2`, `jpg_qscale`).
- `src/video/still.sh` burns the ASS text and writes both files, one command per panel.

## 5. Checks (the maker's photo checks)
- the full-size image;
- a 360-px-wide copy: is the text still readable?
- the safe margins and the zones drawn on;
- the centre 3:4 crop;
- nothing forbidden; licences listed.

The owner only **looks** at a photo (there is no sound).

## Changelog
- 1.1: a photo with grabbed panels waits for its video to be finished, not for a word of the owner. Nothing looks different.
- 1.0: the first version in use.
