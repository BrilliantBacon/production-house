<!-- Platform fit component: YouTube (long video). v0.1 = starting values from research; tune them from your own numbers. -->

# Platform fit: YouTube (`yt`), draft

```json
{
  "type": "platform_fit",
  "id": "yt",
  "version": "0.1",
  "status": "draft",
  "platform": "YouTube",
  "long": {
    "story": {"vibe": "calm and binge-friendly: the same humour as the shorts, one goal told as short segments, each with its own small payoff", "target_s": [180, 480], "hook_by_s": 5.0, "max_texts": null, "end_style": "end_screen", "end_screen_s": 15, "safe": null},
    "finish": {"music": "none", "cover": "thumbnail", "end_card": false}
  }
}
```

> **What this is:** how a piece is fitted to YouTube. This card is for the **long video**. A short that is posted as a YouTube Short is the same file as on the other platforms (`components/formats/short.md`).
> **How it is used:** as in `tt.md`.
>
> **What goes with a post is not here:** the caption, the hashtags, the title, the AI label, a sound added in the app, the "made for kids" answer. That is the work of whoever posts the film, in their own project. What they need to know of the film is on the facts page of the output (`output/<season>/facts.md`).
>
> **Status:** v0.1. Tagged lines are facts that were looked up; the values are starting choices, until numbers of real posts speak.
> Numbers live in the theme and format headers, and in this header; if an example here differs, the headers win.

## 1. What we know about YouTube
- Long videos grow through search and recommendations, more slowly but for longer than short feeds `[G; looked up in June 2026]`.
- `[⚠ re-check]` YouTube treats vertical or square videos of up to 3 minutes as Shorts; our long videos are 16:9.
- **"Made for kids"** `[✓ official YouTube Help]`:
  - a made-for-kids video loses comments, personalized ads, notifications, end screens and save-to-playlist;
  - YouTube can count a video as made for kids when it emphasizes kids' characters or themes, even if kids aren't the main audience.

  The setting is chosen truthfully, for each post, by whoever posts. This is general information, not legal advice.

## 2. Long video (the `long` format)
**Story:**
- **Vibe:** calm and binge-friendly: the same humour as the shorts. One goal is told as short segments, each with its own small payoff (story guide §4); short chapter cards may name the segments. No hype intro.
- **Length:** `target_s` (3–8 minutes).
- **Hook:** the cold open makes the episode's goal clear by `hook_by_s`. No long intro.
- **Amount of text:** no extra limit (`max_texts: null`). Each text still follows the theme and format rules.
- **End style:** `end_screen`. The last `end_screen_s` (15 s) are a calm closing shot with no story read and no text (`sbcheck` checks it: B5), so YouTube's end-screen elements can stand on top. Keep the main character calm and not too big (`wide`, moved a little off centre if it fits), and leave most of the frame quiet for YouTube's elements `[⚠ re-check the end-screen layout when posting]`. `[⚠]` End screens don't work on made-for-kids videos; the shot is still a calm ending.
- **Safe zones:** the `long` format's (`safe: null`).

**Finish:**
- **Music:** none baked in at v0.1 (no commercially safe music source has been chosen yet).
- **Cover:** a custom thumbnail (`thumbnail`). The storyboard's "Thumbnail" section plans it: a frame time (or a still pose), 1–4 easy words, and the zone. The maker makes it from the textless master plus one ASS line in the hook style, at 1280×720 (under 2 MB) `[⚠ re-check YouTube's size and limit]`, as `renders/thumbnail.jpg`, and checks it at 320 px wide (maker check M16). `[⚠]` Custom thumbnails may need a verified YouTube account.
- **End card:** none.

## 3. Don't
- Don't stretch a video with filler to pass a length.
- Don't use the shorts' finals (with captions) inside a compilation: use their textless masters (`long` format, §6).

## 4. Tune from data
The numbers that can tune this card come from whoever posts: the average view duration, the share of the video watched, and the click-through on the thumbnail. A value is changed in an update of the core, one at a time, with the evidence on the changelog line.

## Changelog
- 0.1 (draft): starting values, until the first posts are measured.
