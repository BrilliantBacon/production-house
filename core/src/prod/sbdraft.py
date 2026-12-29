#!/usr/bin/env python3
"""sbdraft.py: draft a season's storyboards from its movie script (the first half of function VP10 storyboard;
plan/production/video-production.md).

usage: python3 src/prod/sbdraft.py <season_id> [--episodes 1,2,…] [--revision [--whole]]

Who runs it: the producer, after seasonsetup.py and the build, before the director's storyboard run.
Input: the season's locked movie script, read through src/common/scriptlib.py (a process-2 season without a script:
its approved outlines), and the production file of the season (content/<season_id>/season.md).
For every episode it writes content/<season_id>/<episode_id>/<episode_id>-<format>-sb1.md, and never overwrites:
- the header, filled in (the IDs, the component versions, the length = the script's, the script and its revision);
- the sections of the format's storyboard rules (plan/production/storyboard-<format>.md), with <…> where the director
  writes; what the draft shows of the script, and the words of its opening and closing, are that page's (prodlib.rules_of);
- §1 Script = the script's "The story", word for word (sbcheck.py holds it to the script);
- the timing sheet with one read row per beat of the script (R1 … Rn: the same seconds, the script's words),
  one shot row and the opening and closing transition rows as a start; when a target platform closes on an end
  screen, the length is the script's plus the end screen, with its own shot row; when the format's videos are made
  in segments, the first segment line;
- the "Must be seen" table with its first row;
- when an order of the season draws the hero in new views: the table of his looks by the second, and a place for his still in
  the shot line (stills.py holds the two to the stills that passed).
The director then stages it: where everything is, the shots and camera, the sounds, the claims. The story (the
beats, their order and their seconds) is not production's to change: sbcheck.py holds the reads to the script.

--revision: the script has a new revision that changed an episode whose storyboard is there. The old page is set aside
(old/<storyboard_id>-rev-A.md, in the episode's folder) and carried over (redraft.py): what the script did not change keeps
the director's words, at its new seconds; what hangs on a beat that is new, changed or of another length is marked
"<revision B …>" for the director. --whole: nothing is carried over, the page is drafted new (a season that is staged from
nothing again).

Output: one line per file made or skipped, then JSON: {"errors": n, "made": n, "skipped": n}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import filmcheck as FC                   # noqa: E402
import kitlib as K                       # noqa: E402
import needs as ND                       # noqa: E402
import ordered as OD                     # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import redraft as RD                     # noqa: E402
import scriptlib as SL                   # noqa: E402
import seasonsetup as SS                 # noqa: E402
import stills as ST                      # noqa: E402


def t2(x):
    return f"{float(x):.2f}"


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("season")
    ap.add_argument("--episodes", help="episode numbers, e.g. 1,2 (default: all)")
    ap.add_argument("--revision", action="store_true", help="draft again what a new revision of the script changed")
    ap.add_argument("--whole", action="store_true", help="with --revision: carry nothing over")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    a = ap.parse_args(argv)
    if a.whole and not a.revision:
        ap.error("--whole goes with --revision: a storyboard is drafted again only when the script has a new revision")
    sid = a.season
    sdir = Path(root) / "content" / sid
    season, problem = P.read_header(sdir / "season.md")
    if problem or season.get("process") not in (2, 3):
        print(f"ERROR season {sid} content/{sid}/season.md is not the season's production file: run seasonsetup.py first")
        return 1
    series, _ = P.load_component("series", sid, root)
    fmt_id = season["format"]
    fmt, _ = P.load_component("format", fmt_id, root)
    brand, _ = P.load_component("brand", series["brand"], root)
    theme, _ = P.load_component("theme", series["theme"], root)
    fits = [P.load_component("platform", c, root)[0] for c in season.get("targets") or []]
    rules = P.rules_of(fmt_id, root)                 # the format's own words and fields (storyboard-<format>.md)
    dr = rules.get("draft") or {}
    opening = dr.get("opening") or "the opening: frame 0 already shows the scene and all of him"
    closing, shots_out = dr.get("closing") or "the last frame", dr.get("shots_out") or "the last frame"
    tail = P.end_screen_of({f["id"]: (f.get(fmt_id) or {}).get("story") for f in fits})      # (seconds, code), or None
    try:
        kit = K.of_season(sid, root)
        style = K.style_of(kit, root)
    except K.KitError as e:
        print(f"ERROR kit {sid} {e}")
        return 1
    plan_text = (sdir / "season.md").read_text(encoding="utf-8")       # a process-2 season: its plan gives the kind of gag
    plan_rows = {r["Ep"]: r for r in SS.rows(plan_text, "The episodes") if r.get("Ep", "").isdigit()}
    ideas = {r["#"]: r for r in SS.rows(plan_text, "The ideas")}
    bh, bproblem = P.read_header(sdir / "breakdown.md") if (sdir / "breakdown.md").is_file() else ({}, None)
    scope = sorted(bh["episodes"]) if not bproblem and isinstance(bh.get("episodes"), list) and bh["episodes"] else None
    want = [int(x) for x in a.episodes.split(",")] if a.episodes else scope or range(1, int(season.get("episodes_planned") or 0) + 1)
    if scope and [n for n in want if n not in scope]:        # a pilot first: only what is broken down gets a storyboard
        print(f"ERROR storyboard {sid} the breakdown covers only episode {', '.join(str(n) for n in scope)}: nothing is broken down "
              f"or built for episode {', '.join(str(n) for n in want if n not in scope)} (python3 src/prod/breakdown.py {sid} --episodes <n> --force)")
        print(json.dumps({"errors": 1, "made": 0, "skipped": 0}))
        return 1
    looks = ST.Stills(kit, sid, root).asked              # he is drawn in new views: the page names his stills (stills.py)
    hero = FC.cast(brand["id"], root)[0] or "<the main character's ID in the canon>"         # whom the first claim is about
    thumb = P.wants_thumbnail([(f.get(fmt_id) or {}).get("finish") for f in fits])       # a target's cover is a thumbnail
    made = skipped = errors = 0
    for n in want:
        ep_id = f"{sid}e{n:03d}"
        sb_id = f"{ep_id}-{fmt_id}-sb1"
        path = sdir / ep_id / f"{sb_id}.md"
        o = SL.episode_of(sid, n, root)
        if o is None or not o["beats"] or not o["ready"]:
            print(f"ERROR storyboard {sb_id} no locked script (or, a process-2 season, approved outline) of episode {n}")
            errors += 1
            continue
        if not path.parent.is_dir():
            print(f"ERROR storyboard {sb_id} no episode folder: run seasonsetup.py first")
            errors += 1
            continue
        old = P.read_header(path)[0] if path.exists() else None
        was = (old or {}).get("script_revision")
        behind = o["source"] == "script" and bool(was) and bool(o["changed_since"](was))        # the script changed this episode since the page was made
        if path.exists() and not (a.revision and behind):
            print(f"SKIP storyboard {sb_id} exists" + ("" if not a.revision and not behind else f": the script has changed episode {n} since revision {was}; "
                  "--revision sets the page aside and carries it over" if behind else f": it is made from revision {was}, and the script has not changed episode {n} since"))
            skipped += 1
            continue
        aside, before = path.parent / "old" / f"{sb_id}-rev-{was}.md", None
        if behind and aside.exists():
            print(f"ERROR storyboard {sb_id} {P.rel(aside, root)} is there already: a page of revision {was} was set aside before. Move that one first")
            errors += 1
            continue
        if behind and not a.whole:
            script, why = RD.older_script(sid, was, root)
            before = SL.episodes_in(script).get(n) if script else None
            if before is None or not before["beats"]:
                print(f"ERROR storyboard {sb_id} nothing can be carried over: {why or f'revision {was} has no episode {n}'}. "
                      "Draft it new with --revision --whole: the old page is set aside all the same")
                errors += 1
                continue
        E = float(o["beats"][-1]["end"])                   # the story ends here
        D = E + (float(tail[0]) if tail else 0)            # the video: the story, then the platform's end screen
        f = o["fields"]
        told = SL.tags_of(f.get("Tags", ""))               # the script's tags; an outline has none
        kind = told.get("gag_type") or (ideas.get((plan_rows.get(str(n)) or {}).get("Idea", "")) or {}).get("Kind") \
            or (series["tags"]["gag_type"] or [None])[0]
        story = ({"script": f"{o['path']}#episode-{n}", "script_revision": o["revision"]} if o["source"] == "script"
                 else {"outline": f"{o['path']}#episode-{n}"})
        page_of = "script" if o["source"] == "script" else "outline"
        head = {
            "type": "storyboard", "id": sb_id, "episode": ep_id, "format": fmt_id, "aspect": fmt["aspect"], "version": 1,
            "process": season["process"], **story,
            "for_platforms": season.get("targets") or [], "duration_s": D,
            "uses": {"brand": f"{brand['id']}@{brand['version']}", "style": f"{style['id']}@{style['version']}", "kit": K.ref(kit), "theme": f"{theme['id']}@{theme['version']}",
                     "series": f"{sid}@{series['version']}", "format": f"{fmt_id}@{fmt['version']}",
                     "platforms": [f"{f['id']}@{f['version']}" for f in fits]},
            "derived_from": None, "derived_as": None, "change_note": None,
            "voice_mode": season.get("voice_mode") or "none",
            "tags": {"hook_type": told.get("hook_type") or "picture", "gag_type": kind, "topic": told.get("topic") or "other",
                     "ending": told.get("ending") or "loop",
                     "recurring": [x.strip() for x in (told.get("recurring") or "").split(",") if x.strip()]},
            **{k: (old or {}).get(k) or [] if before else [] for k in ("scene_actors", "new_assets")},
            "written_by": "director/<model name>", "written_at": a.date,
        }
        rows = ["| id | start | end | track | what |", "|---|---|---|---|---|",
                f"| X0 | 0.00 | 0.30 | transition | <{opening}> |",
                f"| A | 0.00 | {t2(E)} | shot | wide (face middle): <the shot: what the camera shows and how it moves. Split it into more shot rows where the camera cuts> |"]
        for b in o["beats"]:
            rows.append(f"| R{b['n']} | {t2(b['start'])} | {t2(b['end'])} | read | {b['what']} |")
        if tail:
            rows.append(f"| X8 | {t2(E)} | {t2(E + 0.04)} | transition | <into the end screen> |")
            rows.append(f"| Z | {t2(E)} | {t2(D)} | shot | wide (face middle): <the end screen ({tail[0]:g} s, {tail[1]}): a calm closing shot of the last picture; no story read, no text> |")
        rows.append(f"| X9 | {t2(D - 0.04)} | {t2(D)} | transition | <{closing}> |")
        notes = "\n".join(f"- **{label.format(page=page_of)}:** {f.get(field, '')}" for label, field in dr.get("script_notes") or [])
        if thumb:
            notes += ("\n" if notes else "") + "- **The thumbnail's time:** <the second of the finished video the thumbnail is cut from: a number>"
        own = f", and this episode's own page, content/{sid}/{ep_id}/{ep_id}-staging.md (what changes, beat by beat)" if rules.get("episode_staging") else ""
        him = " he: view <the still he is drawn from; or, without him: he: not in the picture>;" if looks else ""
        shot_lines = [f"- A 0.00–{t2(E)} [in: <the opening>] wide (face middle); event: <…>; reaction: <…>;{him} camera: <…>"]
        if rules.get("segments"):
            shot_lines.insert(0, f"**Segment 1: <name> (0.00–<end>; payoff: <the small payoff this segment ends on>)**")
            shot_lines.append("- hand-over: <the last frame of this segment, for the maker of the next one: where he is and which way "
                              "he faces, how he looks, the framing, the weather and the light, and where every thing that goes on is>")
        if tail:
            shot_lines.append(f"- Z {t2(E)}–{t2(D)} [in: <into the end screen>] wide (face middle); the end screen: <…>;{him}" if him else
                              f"- Z {t2(E)}–{t2(D)} [in: <into the end screen>] wide (face middle); the end screen: <…>")
        shot_lines.append(f"- [out: <{shots_out}>]")
        rows.append("| S1 | 0.00 | 0.50 | sfx | <each sound: what it is, and its side (left, centre, right)> |")
        moments = f"""## 4.1 {P.MOMENTS_TITLE}
<Every second that more than one page needs, once, by its name (storyboard-long.md §7a): a moment that a helper of the kit plays, one with a sound on it, one that two shots share, a change of the light, the weather or his look. When the film has none, the row goes out and the head stays.>

| Moment | Seconds | What happens |
|---|---|---|
| <kettle> | <2.4, 9.6> | <the kettle boils (beats 1 and 4)> |

""" if rules.get("segments") else ""
        table = f"""
### 2a. {ST.TITLE}
| {" | ".join(ST.COLS)} |
|---|---|---|
| 0.00 | {t2(D)} | <how he looks, in the word of the orders and the stills (in overalls, in pyjamas, in the raincoat): one row for each look, in order, without a gap> |
""" if looks else ""
        asks = f"""
**{OD.ASKED}:** each camera, hold, way or shared helper that this page needs and the kit does not have yet, its call in backticks (storyboard-short.md §5). The page waits for what stands here; the table may stay empty.

{OD.ASKED_FORM}
|{"---|" * len(OD.ASKED_COLS)}
""" if rules.get("segments") else ""
        text = f"""# Storyboard {sb_id}: "{o['title']}"

```json
{P.dump_header(head)}
```

## 1. Script
{f.get('The story') or '<The story as a viewer sees it, in three to five plain sentences.>'}

## 2. World and look notes
<Where everything is, in words: left of him, right of him, behind him, on the wall, near or far. What is on screen at frame 0. Follow the season's staging sheet, content/{sid}/staging.md{own}.>

{notes}
{table}
## 3. Shots
{chr(10).join(shot_lines)}

## 4. Timing sheet
{chr(10).join(rows)}

{moments}## 5. Sound plan
<Voice mode: none. Music: none. The hero sound of this episode; where it is quiet.>
- **The loudest moment:** <the sound row's ID first: "S9, the goat lands on the tractor."; or "none" when nothing in this episode is loud. vcheck.py holds the finished file to it>

- **The {page_of}'s sounds:** {f.get('Sounds', '')}

## 6. New assets
None: the season's build made them (`content/{sid}/build/`).

## 7. Assumptions and notes for the producer
<Every guess; every sbcheck warning you leave, with the reason; any beat that cannot be staged as the {page_of} says (the producer sends it back as a script revision request).>
{asks}
## 8. Must be seen
| id | at | who | must |
|---|---|---|---|
| P1 | 0.00 | {hero} | whole |

## 9. Rulings after the blocking
None yet. After a look at a blocking (VP16) the director writes here a ruling that changes no shot, beat, sound row or claim. No scene is made from this section: writing here makes neither a blocking nor this page's approval old.
"""
        carried = None
        if behind:
            page = path.read_text(encoding="utf-8")
            if before:
                carried = RD.Carry(page, text, RD.Clock(before["beats"], o["beats"], float(old.get("duration_s") or before["beats"][-1]["end"]), D), was, o["revision"],
                                   [label.format(page=page_of) for label, _ in dr.get("script_notes") or []] + [f"The {page_of}'s sounds"])
                text = carried.page()
            aside.parent.mkdir(exist_ok=True)
            P.write_new(aside, page)
            path.unlink()
        P.write_new(path, text)
        print(f"MADE storyboard {sb_id} ({len(o['beats'])} beats, {t2(D)} s)")
        if behind:                                         # a page drafted again is a new page: every check counts in full from here (sbcheck.py, late)
            R.add(path, P.SB_REDRAFT, "program", "pass", f"drafted again from revision {o['revision']} of the script; the page of revision {was}: {P.rel(aside, root)}", root, date=a.date)
            print(f"  the page of revision {was} is set aside: {P.rel(aside, root)}")
            for line in carried.told() if carried else ["nothing was carried over (--whole)"]:
                print(f"  {line}")
            outside = SL.frame_since(SL.read_script(sid, root), was, n) if carried else None
            if outside:                                    # a thing's own row, a rule of the show: no beat says it, so no mark stands on the page
                print(f"  changed outside the beats: {'; '.join(outside)}. The director looks again at the shots it is seen in")
            needs, look = ND.file_of(path), carried.to_stage() if carried else []
            if needs.is_file():
                print(f"  the needs list {P.rel(needs, root)} is of that page: " + (f"look again at its rows of the shot{'s' if len(look) > 1 else ''} {', '.join(look)}, and at every second it names" if look else
                      "look again at every second it names" if carried else "it is made again"))
        made += 1
    print(json.dumps({"errors": errors, "made": made, "skipped": skipped}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
