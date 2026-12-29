<!-- Platform fit component: Facebook. v0.1 = starting values from research; tune them from your own numbers. -->

# Platform fit: Facebook (`fb`), draft

```json
{
  "type": "platform_fit",
  "id": "fb",
  "version": "0.1",
  "status": "draft",
  "platform": "Facebook",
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

> **What this is:** how a piece is fitted to Facebook: a Page reel, or a brand photo.
> **How it is used:** as in `tt.md`.
> - Its `short` and `photo` blocks are the same as Instagram's at v0.1, so Facebook and Instagram share one cut (the "Meta cut") and one photo piece.
> - `story` and `finish` decide the sharing.
>
> **What goes with a post is not here:** the caption, the hashtags, the title, the AI label, a sound added in the app, the "made for kids" answer. That is the work of whoever posts the film, in their own project. What they need to know of the film is on the facts page of the output (`output/<season>/facts.md`).
>
> **Status:** v0.1. Tagged lines are facts that were looked up; the values are starting choices, until numbers of real posts speak.
> Numbers live in the theme and format headers, and in this header; if an example here differs, the headers win.

## 1. What we know about Facebook
- Discovery reach to non-followers is now about half of all reach `[⚠ one 2026 article; medium confidence; looked up in June 2026]`.
- Shares drive the spread, in Groups and through Reels `[⚠ medium confidence]`. So: made to share.
- The audience skews older (35+) `[⚠ one practitioner's review, not verified]`.

## 2. Short video (`short` format)
**Story:**
- **Vibe:** warmer and a little slower than the theme's tone, and made to share. Hold the beats a little longer.
- **Length:** `target_s`.
- **Hook:** the situation is clear by `hook_by_s`.
- **Amount of text:** at most `max_texts` texts. A line of another character fits here.
- **End style:** `button`. After the payoff comes the warm button (one small, kind beat), then a clean out-transition.
- **Safe zones:** no change from the format (`safe: null`). `[⚠]` Meta's ad guidance keeps the bottom 35% of Reels clear. Guides for organic Reels give about 430 px, and our 480 px margin covers that. Confirm with one private test post.

**Finish:**
- **Music:** none baked in. Whoever posts may add in-app audio.
- **Cover:** frame 0. Whoever posts may pick another frame.
- **End card:** none.

## 3. Photo (`photo` format)
- **Story:** warm and relatable, made to share. Aspect 4:5; 1–4 panels (`panels`).
- **Finish:** the first panel is the cover (`panel1`).

## 4. Don't
- Don't stretch the character's own rules (`brand.md`) for a "relatable" joke.
- No other platform's name or mark in the picture.

## 5. Tune from data
The numbers that can tune this card come from whoever posts: shares, average watch time and completion on Facebook. A value is changed in an update of the core, one at a time, with the evidence on the changelog line. If Facebook and Instagram start to need different values, their files split, and the Meta cut becomes two cuts automatically.

## Changelog
- 0.1 (draft): starting values, until the first posts are measured.
