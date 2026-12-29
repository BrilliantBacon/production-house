<!-- Working rules: the craft of acting, camera, cutting, timing and sound (functions VP3, VP10, VP14 to VP19). -->

# Editing guide: animation, cutting and sound that keep people watching

> **Who reads it:** the film maker (layout artist, animator and sound designer in one), and the director when they stage a storyboard and look at a film.
> **What it is:** the storyboard says **what** happens and **when**; this guide says **how** to make it feel alive. How a video is made, step by step, and every check (M1 to M16): `maker-checklist.md`.
> **The limit:** craft changes only. You may shift a read by up to `format.timing.maker_shift_max_s`; anything bigger goes back to the producer, as a request in the maker's report.
> **Tags:** `[craft]` = common practice in animation and editing, not measured.

## 1. The first second
- **Frame 0 is the cover and the hook.** The hero is large and clear, the set is lit, and motion is already happening: a push or an opening iris, as the format's frame-0 rule says.
- **The sound starts at 0.** The bed (the sound of the place) is there from the first frame. No silent start.

## 2. Acting `[craft]`
- **Anticipation → action → follow-through.** A small move the other way before a big move, then an overshoot and a settle after it (`backOut`, `spring`).
- **Ease in and out.** Nothing starts or stops at full speed, except a snap. A take snaps in over 2–4 frames, then holds.
- **Holds.** Hold a reaction long enough to read it: a reaction hold lasts 0.5–1.5 s. A planned slow burn lasts 2–3 s in a short and up to about 5 s in a long video, with a small beat (a blink, a small turn of the head) about every second.
  - **Keep the hero alive** (secondary motion): breathing always on, and the small moves his kit has (a blink now and then, never in an even beat; in a hold, one small habit of his own every few seconds).
  - Never a frozen frame.
- **One main action at a time,** so the eye knows where to look.
- **Squash and stretch** (`sq`) on jumps and pops. The face stays on model.

## 2a. Legs
`[craft]` A **stride** is the time from one landing of a foot to the next landing of the same foot. A film has 24 pictures a second: with too few of them for a stride the legs are not seen to step, they flicker. (It happens when a stride is tied to the ground he covers, whatever his speed.) `src/prod/events.py` counts the strides in the picture and reads the floor here; it stands nowhere else:

| Way | Pictures in one stride | In seconds |
|---|---|---|
| creep | 18 | 0.75 |
| walk | 12 | 0.5 |
| trot | 8 | 0.33 |
| run | 6 | 0.25 |

- **Under the lowest number nobody sees a step:** an error, whatever the way. Under the way's own number: a warning; look at a strip of it.
- **He has to be there sooner?** A longer stride, a faster way (a trot for a walk), a camera that goes with him, or a cut. Never the same way with faster legs.
- **Whoever draws a walk counts first:** the distance and the seconds the storyboard gives him, the stride's length, so the pictures of a stride; before he draws it. A way on its own: `python3 src/prod/events.py <season_id> --of "<call>"`.
- **A turn on the spot and a landing are no walk:** their footfalls name no way; the program tells their pictures and holds them to no number.
- The numbers are starting numbers `[⚠]`. A walk of 9 to 11 is named and may stay: the strip decides.

## 3. Camera and cutting
- **Every shot has a reason:** a new framing for a new beat. Cut or push in on the reaction: wide for the situation, medium or close for the face.
- **The camera is never dead,** and it doesn't only push in. Mix the moves: a slow push in, a pull-out (inside the place's limits: the kit's manual), a still frame while something moves in it, a pan to reveal.
- **Transitions carry meaning.** A brush wipe or an iris says "time passes" or "a new segment". A straight cut (a one-frame `Cut.` row in the storyboard) keeps the same moment going. **A quick-fire montage** is the exception: smash cuts between its beats, because the montage itself says that time passes.
- **Flash safety** (for viewers sensitive to flashing light): at most **three flashes in any one second**; no full-frame pure white flash, and never a saturated red one. Lightning is a short brightening of the place, not a white screen. **Every big brightening or darkening counts** toward the limit: lightning, a flickering lamp, the lights going out or coming back (one change is half a flash; off and on again is one). This follows the WCAG "three flashes" rule (2.3.1).
- **Long videos:**
  - change the framing (or another free tool of the story guide's variety toolkit, §9) about every 10 s;
  - use wide, medium and close in turn; don't ping-pong between the same two framings.

## 4. Comedy timing
- **The pause before the punch:** about 0.3–0.6 s of stillness, and near-silence, before the hit.
- **The punch lands on the picture first.** Its caption arrives with it or just after, never before.
- **After the punch,** hold for the laugh, then cut. Leave before the joke goes stale.

## 5. Sound design (of a film without voice and music)
- **Every visible action has a sound,** placed on the frame of contact: a blow, a step, a thing that comes in, a pop.
- **A bed under everything.** The sound of the place (weather, a soft hum) runs through every cut, so there is never digital silence. A planned silence beat is the only exception, and it is short.
- **Signature sounds stay the same across the season.** What a running gag sounds like, it sounds like every time.
- **The loudness shape.** The punch is the loudest moment, so build up to it. Keep the hits even, so `finish.sh`'s limiter cuts less than 6 dB (`peak_cut_db`; above 6 the finish line carries a warning, and above 15 the finish fails): turn the loudest hits down instead.
- **Space.** A sound sits where its cause is: what comes from the right sounds from the right.

## 6. Captions
- `sb2ass` places the captions, and you check them: readable, inside the zone, never over the face or the key action (M5, M6).
- **A text during a fast action can't be read.** Tell the producer: that is a storyboard change.

## 7. Endings
- **Loop** (`end_style: loop`): the last frame matches frame 0, **including the opening transition's state**: the same push position, iris radius or wipe position. A piece that opens on a half-open wipe ends on the same half-open wipe (the wipe closes back to it); one that opens on an iris ends on the same iris circle. A motion may reverse at the loop point (a wipe that closes to frame 0's state, then opens again), as long as the positions match.
  - Check a strip across the loop point: no jump in pose, framing or sound.
  - The bed wraps cleanly.
- **Button:** hold the final look for at least `format.timing.end_hold_s`.
- **End screen** (long): the fit's calm closing shot, `end_screen_s` long.
  - The hero is settled, with ambience only and no text.
  - Keep the hero calm and not too big (`wide`, moved a little off centre if it fits), and leave most of the frame quiet for YouTube's end-screen elements `[⚠ re-check the layout when posting]`.

## 8. Long videos
- **Build and check segment by segment** (`maker-checklist.md` §3.4): it keeps each check small, and a fix touches one segment only.
- Keep the bed continuous across cuts and segments. Change it only with a change of time or place.
- A short sound cue and a transition mark each new segment. When a segment starts inside one continuous moment (the action carries across the seam), keep the moment: a straight cut or no transition, and the sound cue alone marks the change.
- Chapter cards stay short, in the `top` zone (`sub` style), as the storyboard plans them.
- **Make the thumbnail** the storyboard's "Thumbnail" section plans (`cover: thumbnail`; `components/platforms/yt.md` §2): the hero's strongest expression large, the key prop, high contrast, and the planned words. Check it small (maker check M16).

## 9. The boredom check (maker check M15)
1. Make a contact sheet at a fixed step: every 1 s for a short, every 5 s for a long video. Make the waveform too.
2. **A dead spot** is either of these:
   - 3 neighbouring frames with the same framing and pose and nothing new;
   - a stretch over 2 s (short) or 5 s (long) with no sound cue besides the bed, unless it is planned.

   A read planned as a hold or a slow burn, and the end screen, are not dead spots.
3. **Fix it with craft:** acting, a camera move, or a sound, inside the shift limit. If it needs a story change, report it.

## 10. One season, one feel
- Use the season's build. Never redraw a thing inside one episode.
- Keep the same signature sounds, camera habits and pacing feel in every episode of the season.
