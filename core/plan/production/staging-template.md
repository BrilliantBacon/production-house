<!-- Template: the staging sheet of a season (function VP3 stage_season, plan/production/video-production.md; the rules: storyboard-short.md §3). The director copies the part below the line to content/<season_id>/staging.md and fills it. One page. Left and right are always the viewer's. In a season whose format gives each episode its own staging page (the long one: storyboard-long.md §3; staging-episode-template.md), this sheet holds only what is true for every episode: what changes from beat to beat, who is where and how he looks, stands on the episode's page. -->

---

# Staging sheet: season <season_id>, "<title>"

```json
{
  "type": "staging",
  "id": "<season_id>",
  "script_revision": "<the script's revision letter>",
  "kit_lot": <true | false: does the season need a scene-kit lot (a new home layout, a new signature, a new scene helper)? true when section 6 is not "None">,
  "written_by": "director/<model name>",
  "written_at": "<YYYY-MM-DD>"
}
```

<How many videos, and what makes them one show. **Left and right mean screen left and screen right.**>

## 1. The places
<The set of each episode. Where the hero is at home in it. Where each thing that comes back lives: left of him, right of him, behind him, on the wall, near, far. Which side the action happens on. What "within reach" and "far" mean on this floor. **How the hero faces and turns** (what the viewer sees, never how it is drawn: "side-on, his face three quarters toward us", not "the front head on a side body")**:** which way he faces at rest, how much of his face is toward us, and what a turn does to a mark that is on one side of him (a new character's first season settles this before his build; later seasons keep it). Say each one-sided mark twice, by the screen (near or far, as he faces at rest) and by his own side as the character page names it, and check one against the other: facing screen right he shows us his own right side; facing screen left, his own left. If the side the character page names would hide the mark at rest, stage him facing the other way, or say so in section 7: never change the side.>

## 2. The other characters
<Each one that comes into the picture: where it comes in, how large it is beside him, what it does to him.>

## 3. The camera
<The home framing. Frame 0. When a cut or a push is allowed, and how many shots an episode has at most. The loop: how the last frame meets frame 0.>

**The season's sizes** (every build lot is made and proved at these; `video-production.md`, rule 8):
| Framing | How big he is (his height on the 1920 canvas, or the kit's scale) | What must still read in it |
|---|---|---|
| <the widest framing of the season; a framing the kit's manual does not have yet is named here, and the build measures it> | <about **240 px** (sitting: 200); 160 where the whole place is the story (2: 12): the first number counts in every shot, a later one only in the beats it names, episode: beat (`seecheck.py` reads it so)> | <the smallest thing a beat depends on: a medal, a biscuit> |
| <the closest framing> | <…> | <…> |

## 4. The signatures
| Signature | How it looks | Its sound (hero sound) |
|---|---|---|
| <name> (<how long; which episodes>) | <what a viewer sees, the same every time> | <one sound, in plain words> |

## 5. The sounds
<What is under everything. The loudest moment's rule. What is never heard.>

## 6. For the scene kit
<What the builder must make once for every episode, and only that: the home layout (the places, as data a scene may change; frame 0), the cameras, each signature as a helper, the loop's camera. One line each, with what it must show. A big thing that one episode uses is a thing of a things lot, built as a part with handles; where it stands in a shot is the film maker's.>

**Built things that need a new state.** <The breakdown lists a thing the brand already has as "used as it is" when the script did not change its canon row. Name here each new state this season needs of such a thing (by its element ID, for example `<thing>`: covered in flour; `<thing>`: half painted), or "None". The producer orders each one in a things lot under that ID (VP4).>

## 7. Notes for the producer
<Every guess. Anything in the script that will be hard to stage. A tool limit you met (video-production.md, rule 7): which program or rule, what it could not do or wrongly refused, and what you did instead; the producer logs it.>
