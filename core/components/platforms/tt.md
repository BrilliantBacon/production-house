<!-- Platform fit component: TikTok. v0.1 = starting values from research; tune them from your own numbers. -->

# Platform fit: TikTok (`tt`), draft

```json
{
  "type": "platform_fit",
  "id": "tt",
  "version": "0.1",
  "status": "draft",
  "platform": "TikTok",
  "short": {
    "story": {"vibe": "faster and punchier than the theme's tone", "target_s": [10, 20], "hook_by_s": 2.0, "max_texts": 3, "end_style": "loop", "safe": null},
    "finish": {"music": "none", "cover": "frame0", "end_card": false}
  }
}
```

> **What this is:** how a piece is fitted to TikTok. One brand everywhere, and content fitted to each platform: not the same clip everywhere.
> **How it is used:**
> - Platforms whose `story` blocks are equal share one storyboard. Platforms whose `story` **and** `finish` blocks are both equal share one piece.
> - The writer and the reviewer follow `story` for every storyboard with `tt` in `for_platforms`.
> - The film maker follows `finish`.
> - Every piece records this file's version in `uses.platforms` (for example `"tt@0.1"`).
>
> **What goes with a post is not here:** the caption, the hashtags, the title, the AI label, a sound added in the app, the "made for kids" answer. That is the work of whoever posts the film, in their own project. What they need to know of the film is on the facts page of the output (`output/<season>/facts.md`).
>
> **Status:** v0.1. Tagged lines are facts that were looked up; the values are starting choices, until numbers of real posts speak.
> Numbers live in the theme and format headers, and in this header; if an example here differs, the headers win.

## 1. What we know about TikTok
- New accounts get reach from the For You feed. The early signals are said to be the 3-second hook, completion (over about 70%) and shares and saves `[⚠ creator guides, not official; looked up in June 2026]`.
- New videos go first to viewers in the account's own country and language `[⚠ widely reported, not an official rule]`.
- Fitting content to each platform also avoids TikTok's penalty for reused clips `[✓]`.
- TikTok cuts the reach of videos that send viewers elsewhere to buy `[✓]`: nothing in the picture or the text does that.
- Many add a trending sound in the app when they post `[⚠ common practice, not verified]`: so no music is baked in.

## 2. Short video (`short` format)
**Story** (this shapes the storyboard):
- **Vibe:** faster and punchier than the theme's tone. A quick setup, short beats, an early payoff. The manner of the beats (playful, eager, shy) is the character's: his page says it.
- **Length:** `target_s` (inside the format's range). A short piece is easier to watch to the end.
- **Hook:** the situation is clear by `hook_by_s`.
- **Amount of text:** at most `max_texts` texts in the whole piece. The picture carries the joke.
- **End style:** `loop`. The last shot comes back to the frame-0 pose and framing, and the out-transition doesn't end on black, so a replay looks continuous.
- **Safe zones:** no change from the format (`safe: null`). `[⚠]` Confirm with one private test post.

**Finish** (this shapes the piece, not the storyboard):
- **Music:** none baked in (`music: none`). Whoever posts may add an in-app sound.
- **Cover:** frame 0 (`frame0`). Whoever posts may pick another frame in the app.
- **End card:** none.

## 3. Don't
- Don't end on a black frame or a long hold: it breaks the loop.
- Don't bake in music: it gets in the way of the in-app sound.
- Don't send viewers off TikTok: no "link in bio" and no other platform's name or mark in the picture.

## 4. Tune from data
The numbers that can tune this card come from whoever posts: the 3-second retention, the completion rate, replays and shares on TikTok. A value is changed in an update of the core, one at a time, with the evidence on the changelog line.

## Changelog
- 0.1 (draft): starting values, until the first posts are measured.
