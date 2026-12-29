<!-- Working rules of the Story writer: story and comedy craft, per format. -->

# Story guide: episodes people don't scroll past

> **`story-process.md` wins over this guide where they differ.** In particular:
> - **No limits:** nothing here limits an idea to what is drawn today. A new need is listed as an element (story process §8a).
> - **Pace is counted in story turns,** not reads (story process §3).
> - **§1 and §7** (every episode works alone; the thread is never needed) hold for short stories. A long episode answers its own question and may then open the next.
>
> **The guide speaks of no series.** It is the house's craft, for any hero. What is funny about one hero, and the hooks that fit him, are that series' own: its character page, its story plan, its season plans.
>
> **Who reads it:** the writer, for story plans, season plans and script drafts; the story reviewer and the cold reader, whose sheet points here; the producer.
>
> **What it is:** craft rules for story and comedy, per format. The components still win:
> - the brand: who the hero is (the character page);
> - the theme: easy English, family-safe, standalone episodes;
> - the season bible: the story engine and the running gags;
> - the format and fit files: the numbers.
>
> This guide says how to use them well. Numbers live in the theme, format and fit headers; this guide names them (for example `fit.hook_by_s`).
> **Tags:**
> - `[craft]`: common practice in animation and short video, not measured;
> - `[skill]`: from an outside guide on short clips, not checked;
> - `[data]`: what the numbers of this series' own films said (none at the start).

## 1. The rule above all: every episode works alone
Most viewers meet the show through **one random episode in a feed**. So each episode needs:
- its **own hook**, its **own escalation** and its **own payoff**;
- to make sense to someone who has seen nothing else. `[craft]`

The season adds a light **thread** for people who watch more (§7), but missing the thread never spoils an episode. This keeps the theme's rule of no cliffhangers: an episode never ends with its own main question open.

## 2. Film and TV words we use
| Term | Meaning here |
|---|---|
| **Season** | one format, a planned set of episodes (for example 7 shorts), written and made together |
| **Season plan** (season outline) | the whole season on a few pages: the thread, one row per episode, the clues, the new assets |
| **Logline** | one sentence: who wants what, what's in the way, how it turns out |
| **Hook** | the first moment that stops the scroll and opens a question |
| **Open loop** | a question the viewer wants answered ("Will he get it back?") |
| **Cold open** | (long) a short funny scene at the very start that sets the episode's goal |
| **Beat** | one small story step the viewer notices. In the timing sheet, a `read` |
| **Escalation** | each try is bigger, cleverer or riskier than the last |
| **Turn** (twist) | the moment the situation changes direction |
| **Payoff** (punch) | the joke or surprise that answers the open loop |
| **Plant and payoff** | show something early, use it later |
| **Callback** | an earlier joke comes back, changed |
| **Button** | a small last beat after the payoff (a look, a shrug) |
| **Take** | the big reaction: eyes wide, a jump |
| **Slow burn** | a long, still look that gets funnier the longer it holds (planned: 2–3 s in a short, up to about 5 s in a long video, with a small beat about every second) |
| **Running gag** | a joke that returns across episodes (the season bible) |
| **Segment** | (long) a mini-story inside a long episode, with its own small payoff |
| **Chapter card** | (long, optional) 1–3 easy words that name a segment, at its start |
| **Retention** | how long viewers keep watching. A dead moment loses them |

## 3. The hook (every episode, not only the first)
- **Frame 0 already shows the situation:** the hero and the thing that will cause trouble, in one picture. The format's frame-0 rule says how to open; the hook is what we show. `[craft]`
- **Open a question by `fit.hook_by_s`:** something the viewer wants answered. The hook types (`hook_type`):
  - **picture**: a strange or tense picture (something creeps toward the hero, who has not seen it);
  - **statement**: a short text that sets a challenge ("Do not open.");
  - **question**: a text the picture will answer ("Who did this?");
  - **sound**: a sound that makes the viewer look (an alarm, a crash), with its cause on screen at once.
- **No warm-up:** no logo, no name, no "hello", no slow scenery before the question. Start in the middle of the situation.
- **A hook is a promise.** The episode must pay it off. A hook that the episode never answers is a cheat, and viewers stop trusting the show.

## 4. Story shape per format
**Every episode, every format: name both wants.** The hero wants something (his character page says what he always wants); whoever or whatever stands against him wants something too. The clash between the two wants drives the story, for free.

### Short (length: the fit's `target_s`)
- **Setup → turn → payoff**, then a **button** or a **loop** (the fit's `end_style`).
- **The rule of three:** try, try harder, then the twist. Short videos have time for two or three tries at most. `[craft]`
- One situation, one place, one joke idea. Cut everything else.
- **The last second matters.** On a loop ending, the last frame flows into frame 0, so a second viewing feels natural.
- **A quick-fire montage** (a few tries, each a short shot with its own sound, every one shorter than the last) is the cheapest escalation.

### Long (length: the fit's `target_s`; pacing numbers: the format's `pacing`)
- **Cold open** (the goal is clear by `fit.hook_by_s`): a quick, funny problem that sets the episode's goal.
- **One goal for the whole episode**, said in one line (who wants what). It is told as **segments**:
  - each segment is a mini-story of at most `format.pacing.max_segment_s`, with its own small payoff;
  - each segment escalates the goal: a new plan, or a bigger obstacle.
- **Chain the segments with "but…" and "so…".** Each segment's payoff opens the next try (the button shows the next plan coming). Then no payoff feels like the end before the finale, and viewers stay.
- **Vary the segment shapes:** a 10 s quick gag, a 40 s set piece, a quick-fire montage. Typical segments are 20–40 s; `format.pacing.max_segment_s` is the ceiling.
- **Keep the beats coming:** about one story read every 2–3 s on average; `format.pacing.max_gap_s` is only the ceiling.
- **One hero prop per episode, used three ways** (one wheelbarrow as a bed, then as a sledge, then as a stage) gets the most story out of one new thing.
- **Midpoint surprise:** about halfway, something changes the game (the hero's plan backfires; a new object arrives).
- **Finale:** the biggest attempt and the best payoff, then a warm button. Plant the finale's prop in the cold open.
- **End screen:** the fit's calm closing shot (`end_style: end_screen`, `end_screen_s` long).
- **Big reactions:** the season bible's rule for long episodes (the brand's R2 limit is written for shorts).
- **Chapter cards** (optional): 1–3 easy words in the `sub` style, in the **top** zone, on screen with the segment's first read. (The `middle` zone is for compilations: on 16:9 it may cover the hero's face. The `hook` style is only for the first 0.3 s.)

### Photo (not in the first test)
- One panel holds the setup and the punch; or a 2–4 panel strip goes setup → … → the punch in the last panel.

- **Outline first.** In a season, the episode writer grows the episode from its plan row: first the outline (the beat sheet in `episode.md`; for a long episode, the beat map), then the storyboard. An example of a long episode's beat map (the shape only; never copy its content):

~~~markdown
#### Episode 1: <title> (260 s)
- **Cold open (0–14):** <the problem arrives, in one funny picture>. Goal: <what the whole episode is about, in one line>. Plant: <a thing in the background that the finale will use>.
- **Segment 1, <its name> (14–55):** <the first plan, and how it goes wrong>. Payoff: <a small surprise that ends this plan>. But… <why the goal is still open>.
- **Segment 2, <its name> (55–104):** <a new plan that grows from the last payoff>. Payoff: <…>. So… <the next plan>.
- **Midpoint (104–118):** <something changes the game>.
- **Segment 3 (118–170) …, Segment 4 (170–220) …**
- **Finale (220–245):** <the biggest try; the plant of the cold open comes back and decides it>. Warm button: <one small last beat>.
- **End screen (245–260):** a calm closing shot, no text.
~~~

## 5. Comedy from character
- **Picture first, like silent comedy.** With the voice mode `none`, the joke is in the action and the reaction; the text only sharpens it.
- **The comedy comes from who the hero is.** His character page says what his default is and what is rare for him. The default carries the episode; the rare thing is saved for the turn or the payoff, so it lands when it comes (the brand's rule R2 says how often).
- **Hold lengths:** a reaction hold is 0.5–1.5 s. A planned slow burn is 2–3 s in a short and up to about 5 s in a long video, with a small beat (a blink, a hiccup) about every second. Plan it as one read, so it is not dead time.
- **Timing:** setup → a short pause (the beat) → the punch → hold the reaction. Don't rush the pause, and don't stay after the joke is over.
- **Reversal:** the viewer expects A, and the hero does B. B is always in character (his character page, §3).
- **Escalate, don't repeat.** The same joke twice at the same size is boring. Make the second one bigger, or flip it.
- **Point of view:** the viewer is on the hero's side, also when he loses.

## 6. Plant and pay off
- Anything special shown early must come back: the thing on the shelf, the open window.
- **The best payoffs surprise but feel fair.** The viewer could have guessed, and laughs because they didn't.
- In a season plan, list every plant and payoff in the **clue register**, including callbacks across episodes.
- The strongest ending shape reuses something planted earlier. `[skill]`

## 7. The season: thread, order and variety
- **The thread:** one small ongoing situation that moves one step per episode and pays off in the finale. For example, a snowman gets one more piece of clothing in each episode, and walks off in the last one.
  - Each step is a small extra, in the background or the button. It is never needed to understand the episode.
  - **In a short,** the thread step and the loop share the last seconds: put the step in the payoff or just before the return to the frame-0 picture, and keep it small, so the last frame still matches frame 0.
- **Episode 1 is the strongest and the clearest.** It shows the hero's personality in a situation anyone gets. A new series' first episode usually gets the most views. `[skill]`
- **The finale** pays off the thread and calls back earlier jokes.
- **Variety:**
  - neighbouring episodes differ in gag type or topic;
  - the endings vary (the season bible's tag vocabulary);
  - running gags appear only as the season bible allows.
- **A tease** (optional): after an episode's own payoff, the button may hint at the next situation. It never leaves this episode's question open.
- **Release order:** the plan proposes one (by default, the episode order). When a film is posted is the choice of whoever asked for it.

## 8. What makes viewers leave (avoid)
- a slow start, or a logo or a name first;
- nothing new to notice for longer than `format.pacing.max_gap_s` (`sbcheck` lists these gaps);
- a joke that only works if you read the text;
- the same beat repeated at the same size;
- (long) a segment with no payoff, or one longer than `format.pacing.max_segment_s`;
- an ending that fades out, or one that explains the joke.

## 9. A hook bank, and variety
*What the drawing kit can and can't do, and what a new thing costs, is no story rule: production's kit has its own manual, and the Story writer does not read it.*

**Variety without anything new:** where he is, what time of day it is, the weather, where a sound comes from, what is already there at frame 0, who acts first.

**A hook bank** (frame 0 to the fit's `hook_by_s`). These are shapes, for any hero; the hooks that fit one hero are written in that series' own plans:
| Hook | Type |
|---|---|
| Something rolls, slides or floats toward a place where it must not go, and nobody has seen it yet | picture |
| Two of them want the same thing, and there is only one | picture |
| A clock runs down, and he is not ready | picture + sound |
| He holds up a sign with one sentence, and waits | statement |
| Somebody asks him something, and he answers with the wrong thing at once | question |
| A far sound comes nearer, and nobody has moved yet | sound |
| He does an everyday thing in a place where nobody does it | picture |
| He opens something that is not his | picture |
| Frame 0 is already wrong: the hero is somewhere, or in a state, he should not be | picture |

- Everyday home situations work everywhere. In one channel's data, the daily life of the viewers' own country beat foreign settings. `[skill]`

## 10. Easy English, family-safe, no ads
- The theme's language and reading rules hold: word lists, words per text, reading time.
- No links, shops, prices, products or "buy" (`components/rules.md` §1).
