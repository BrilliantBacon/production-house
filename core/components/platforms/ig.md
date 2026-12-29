<!-- Platform fit component: Instagram. v0.1 = starting values from research; tune them from your own numbers. -->

# Platform fit: Instagram (`ig`), draft

```json
{
  "type": "platform_fit",
  "id": "ig",
  "version": "0.1",
  "status": "draft",
  "platform": "Instagram",
  "short": {
    "story": {"vibe": "warmer and a little slower than the theme's tone, made to share", "target_s": [15, 30], "hook_by_s": 2.0, "max_texts": 4, "end_style": "button", "safe": null},
    "finish": {"music": "none", "cover": "frame0", "end_card": false}
  },
  "photo": {
    "story": {"vibe": "warm and relatable, made to share", "aspect": "4x5", "panels": [1, 4]},
    "finish": {"cover": "panel1"}
  }
}
```

> **What this is:** how a piece is fitted to Instagram: Reels and photo posts.
> **How it is used:** as in `tt.md`.
> - Its `short` and `photo` blocks are the same as Facebook's at v0.1, so the two share one cut (the "Meta cut") and one photo piece.
> - `story` and `finish` decide the sharing.
>
> **What goes with a post is not here:** the caption, the hashtags, the title, the AI label, a sound added in the app, the "made for kids" answer. That is the work of whoever posts the film, in their own project. What they need to know of the film is on the facts page of the output (`output/<season>/facts.md`).
>
> **Status:** v0.1. Tagged lines are facts that were looked up; the values are starting choices, until numbers of real posts speak.
> Numbers live in the theme and format headers, and in this header; if an example here differs, the headers win.

## 1. What we know about Instagram
- Reels have their own discovery feed for non-followers, and "Trial Reels" show a reel to non-followers first `[⚠ medium confidence; looked up in June 2026]`.
- Reach is weighted toward sends by direct message (DM) and watch time `[⚠ medium confidence]`. So: made to share.
- Repeated images can trigger spam detection `[⚠ medium confidence]`. Many give it a different first frame from the TikTok upload `[⚠ common practice, not verified]`: the Meta cut is already a different cut from the TikTok one.
- The profile grid shows covers cropped to 3:4 `[⚠ changes often]`.

## 2. Short video (`short` format)
**Story:**
- **Vibe:** warmer and a little slower than the theme's tone, and made to share.
- **Length:** `target_s`. **Hook:** clear by `hook_by_s`. **Text:** at most `max_texts`.
- **End style:** `button` (the warm button after the payoff).
- **Safe zones:** no change (`safe: null`). `[⚠]` Confirm with one private test post.

**Finish:**
- **Music:** none baked in. Whoever posts may add in-app audio.
- **Cover:** frame 0, with the main character inside the centre 3:4 area, so the grid tile still shows it.
- **End card:** none.

## 3. Photo (`photo` format)
- **Story:** warm and relatable, made to share. Aspect 4:5; 1–4 panels; key content inside the centre 3:4 area (the photo format's `grid_safe_x`).
- **Finish:** the first panel is the cover.

## 4. Don't
- Don't put key content outside the centre 3:4 area of a cover or a photo.
- No other platform's name or mark in the picture.

## 5. Tune from data
The numbers that can tune this card come from whoever posts: sends, saves, watch time and completion on Instagram. A value is changed in an update of the core, one at a time, with the evidence on the changelog line. If Instagram and Facebook start to need different values, their files split, and the Meta cut becomes two cuts automatically.

## Changelog
- 0.1 (draft): starting values, until the first posts are measured.
