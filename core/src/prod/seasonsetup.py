#!/usr/bin/env python3
"""seasonsetup.py: receive a season's movie script and set the season up for production (function VP1 receive_script;
plan/production/video-production.md).

usage: python3 src/prod/seasonsetup.py <season_id>
       python3 src/prod/seasonsetup.py <season_id> --revision      (the script has a new revision, or the order changed)

Who runs it: the producer, once, when the Story writer has locked the season's movie script.
Inputs, both by name and nothing typed on the command line:
- the locked script (components/stories/<story_id>/<season_id>/script.md, read through src/common/scriptlib.py);
- the season's order page (input/<season_id>.md, read through src/common/orderlib.py): the purpose, the
  music, the style, the kit, the engine. Its production part is checked first.
The script carries the shared inputs it was written with. An input the story obeys (the setting, the length, the
voice …) that differs from the order stops this program: the script goes back to the Story writer, or the order is put
right. An input the story was only told (the look, the music) is a warning.
Outputs, never overwritten (run it again after a change: it only adds what is missing, and says what it skipped):
- content/<season_id>/season.md: the production file of the season. Its header holds production's settings (the
  platforms, the voice mode, the music, the purpose, the style, the kit, the engine) and names the order and the
  script with its revision. The story is NOT here.
- components/series/<season_id>/series.md: a thin season file for the tools (the brand, the theme, the format,
  the word list, the tag words, taken from the script's "Tags"). Plus an empty words.txt, canon.md, ideas.md and
  episodes.md.
- one folder per episode, content/<season_id>/<episode_id>/, with episode.md (made by newepisode.py): the title, the
  logline (the script's "In one line") and the punchline (the script's "Twist").

--revision: when the Story writer has locked a new revision of the script, the files above are this program's own
outputs and follow it: season.md takes the new revision letter and the script's numbers; an episode file takes its
title, logline and punchline; a new episode gets its folder; an episode the script no longer has is named, and its
folder is left. Without --revision, a season file of an older revision is an error. Then run breakdown.py --force,
and sbcheck.py names the storyboards made from the older revision.

A season made before the script existed (process 2: content/<season_id>/season.md is its season plan) is set up from
that plan, with the episodes read from its script, or from its approved outlines when it has no script.

Output: one line per thing made, updated or skipped, then JSON: {"errors": n, "made": n, "skipped": n, "updated": n}.
Exit 1 on an error.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import kitlib as K                       # noqa: E402
import newepisode                        # noqa: E402
import orderlib as O                     # noqa: E402
import prodlib as P                      # noqa: E402
import scriptlib as SL                   # noqa: E402

TOPICS = ["cooking", "family", "food", "friends", "games", "holidays", "music", "school", "sport", "travel", "weather", "work"]        # a start: a season adds its own
PLAN_READY = ("plan_approved", "in_production", "done")
PAGES = [("VP2 break_down", "breakdown.md"), ("VP3 stage_season", "staging.md"), ("VP4 plan_build", "build/order-<lot>.md"),
         ("VP5 to VP9, the build", "build/"), ("VP10 to VP12, the storyboards", "<episode>/<episode>-<format>-sb1.md"),
         ("VP13 to VP24, each video", "<episode>/<episode>-<format>-v1/"), ("VP25 deliver", "video-list.md"),
         ("VP26 and VP27, the notes", "notes.md")]


def rows(text, heading):
    """The rows of the first table under a heading, as dicts by column name."""
    body = P.section(text, heading) or ""
    lines = [ln for ln in body.split("\n") if ln.strip().startswith("|")]
    if len(lines) < 3:
        return []
    cols = [c.strip() for c in lines[0].strip().strip("|").split("|")]
    out = []
    for ln in lines[2:]:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) == len(cols):
            out.append(dict(zip(cols, cells)))
    return out


def set_header(path, changes):
    """Rewrite fields of a file's JSON header (the first ```json block), keeping the rest of the file. Returns the header."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"```json\n(.*?)\n```", text, re.S)
    h = json.loads(m.group(1))
    h.update(changes)
    path.write_text(text[:m.start(1)] + P.dump_header(h, expand=("read",)) + text[m.end(1):], encoding="utf-8")
    return h


def settings_of(order):
    """Production's settings, from the order page: the season's production file holds them."""
    def val(block, key):
        return O.value(order, block, key)
    return {"purpose": (val("shared", "purpose") or {}).get("run"), "music": val("shared", "music"),
            "order": f"{O.FOLDER}/{order['id']}.md", "style": val("video_production", "style"), "kit": val("video_production", "kit"),
            "engine": val("video_production", "engine")}


def same_setting(key, a, b):
    """A kit grows with every season's build: its version may go up inside a season. An order is the page with the season's ID, wherever the
    house keeps it (a season set up before the input had a folder of its own names the older place). Everything else is the same or not."""
    if key == "order":
        return Path(str(a)).name == Path(str(b)).name
    return O.id_of(a) == O.id_of(b) if key == "kit" else a == b


def moved_inputs(season, order):
    """The settings the order changed since the season's production file was made from it (the pipeline asks too)."""
    if not (season and order and season.get("order")):        # (a season set up before the order page existed has none)
        return []
    return [k for k, v in settings_of(order).items() if not same_setting(k, season.get(k), v)]


def tag_words(episodes, kinds=()):
    """The season's tag words: the fixed lists, plus what the script's episodes say in their "Tags". The words a tag
    may be are the Story writer's (its format's pack), and the locked script was checked against them: a word the
    script uses is a word of the season (a long episode ends on "loss" or "threat", which no short does)."""
    words = {"hook_type": list(SL.TAG_VALUES["hook_type"]), "topic": list(TOPICS), "ending": list(SL.TAG_VALUES["ending"]),
             "gag_type": list(kinds), "recurring": []}
    for ep in episodes:
        t = SL.tags_of(ep["fields"].get("Tags", ""))
        for key in ("hook_type", "ending", "gag_type", "topic"):
            if t.get(key) and t[key] not in words[key]:
                words[key].append(t[key])
        for x in [x.strip() for x in (t.get("recurring") or "").split(",") if x.strip()]:
            if x not in words["recurring"]:
                words["recurring"].append(x)
    words["gag_type"] = words["gag_type"] or ["reversal"]
    return words


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("season")
    ap.add_argument("--revision", action="store_true",
                    help="the script has a new revision, or the order changed: take it into the season's production file and the episode files")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    a = ap.parse_args(argv)
    sid = a.season
    made = skipped = errors = updated = 0
    root = Path(root)
    sdir = root / "content" / sid
    script = SL.read_script(sid, root)
    locked = script is not None and script["lock"] == "locked"
    if script is not None and script["lock"] == "changed":
        print(f"ERROR script {sid} {SL.CHANGED}")
        return 1
    season, problem = P.read_header(sdir / "season.md") if (sdir / "season.md").is_file() else (None, None)
    if problem:
        print(f"ERROR season {sid} {problem}")
        return 1
    # an older season: its season.md is a season plan of process 2 (a season with a script: only when the script itself
    # says it was made from that plan; a typed "process" in season.md decides nothing then)
    legacy = season is not None and season.get("process") == 2 and (script is None or P.season_process(sid, root) == 2)
    kinds, plan_rows, line = [], {}, {}
    if legacy:                                        # a process-2 season: season.md is its season plan
        if season.get("status") not in PLAN_READY:
            print(f"ERROR season {sid} content/{sid}/season.md must be an approved season plan (status plan_approved)")
            return 1
        plan_text = (sdir / "season.md").read_text(encoding="utf-8")
        plan_rows = {r["Ep"]: r for r in rows(plan_text, "The episodes") if r.get("Ep", "").isdigit()}
        kinds = sorted({r.get("Kind", "") for r in rows(plan_text, "The ideas") if r.get("Kind")})
        line = {r["Field"]: r["Text"] for r in rows(plan_text, "The season's line")}
        numbers = range(1, int(season.get("episodes_planned") or 0) + 1)
    else:
        if not locked:
            print(f"ERROR script {sid} no locked movie script of {sid}: the Story writer locks it first (src/story/lockscript.py)")
            return 1
        if season is not None and (season.get("process") != 3 or season.get("type") != "season"):
            print(f"ERROR season {sid} content/{sid}/season.md is not this season's production file (it must say \"type\": \"season\", "
                  f"\"process\": 3: this program wrote it so; bring it back with git, or remove it and run this again)")
            return 1
        line = script["show"]["line"]
        numbers = sorted(script["episodes"])
    eps = {n: SL.episode_of(sid, n, root) for n in numbers}
    missing = [n for n, e in eps.items() if e is None or not e["ready"]]
    if missing:
        print(f"ERROR story {sid} no {'locked script' if script else 'approved outline'} of episode {', '.join(map(str, missing))}")
        return 1
    sh = script["header"] if script else {}
    story_id = sh.get("story") or (season or {}).get("story")
    story = {}
    if legacy:              # only a season made before the script existed reads its story plan's header (brand, theme)
        story, _ = P.read_header(root / "components" / "stories" / str(story_id) / "story.md")
        story = story or {}
    fmt = sh.get("format") or season["format"]
    if not legacy and not P.production_built(fmt, root):     # the door: a format Video production has not built
        print(f"ERROR format {sid} {P.not_built_text(fmt, root)}")
        print(json.dumps({"errors": 1, "made": 0, "skipped": 0, "updated": 0}))
        return 1
    title = sh.get("title") or season.get("title")
    script_rel = P.rel(script["path"], root) if script else None

    # --- the order: production's inputs, checked, and the same ones the script was written with ---
    settings = {}
    if not legacy:
        order, problem = O.read(sid, root)
        if order is None and (season is None or season.get("order")):
            print(f"ERROR order {sid} {problem}")
            print(json.dumps({"errors": 1, "made": 0, "skipped": 0, "updated": 0}))
            return 1
        if order is not None:                         # (a season set up before the order page existed may have none)
            rep = P.Report()
            O.check(order, rep, root, "production", opening=season is None)
            obeyed, told = O.compare(sh, order)
            if obeyed:
                rep.error("order", sid, f"the script was written with other inputs than the order has now ({O.said(obeyed)}). The story "
                                        f"obeys them: a new script revision (plan/story/story-writer.md §5c), or put the order right")
            if O.not_compared(sh):
                rep.warn("order", sid, f"the script was locked before the order page existed: nothing compares its {', '.join(O.not_compared(sh))}")
            if told:
                rep.warn("order", sid, f"the story was told something else ({O.said(told)}): no check fails on it")
            if rep.errors:
                print(json.dumps({"errors": rep.errors, "made": 0, "skipped": 0, "updated": 0}))
                return 1
            settings = settings_of(order)

    # --- the production file of the season (process 3) ---
    if not legacy:
        moved = moved_inputs(season, order)
        if season is not None and (season.get("script_revision") != sh.get("revision") or moved):
            was = season.get("script_revision")
            if not a.revision:
                print(f"ERROR season {sid} content/{sid}/season.md was made from script revision {was}; the script is now revision "
                      f"{sh.get('revision')}: run again with --revision" if was != sh.get("revision") else
                      f"ERROR season {sid} the order changed after content/{sid}/season.md was made ({', '.join(moved)}): run again with --revision")
                print(json.dumps({"errors": 1, "made": 0, "skipped": 0, "updated": 0}))
                return 1
            # the season's production file is this program's own output: it takes the new revision's numbers
            season = set_header(sdir / "season.md", {
                "episodes_planned": sh.get("episodes"), "targets": sh.get("platforms") or [], "length_s": sh.get("length_s"),
                "voice_mode": sh.get("voice") or "none", "title": title, "logline": line.get("Logline"), "script": script_rel,
                "script_revision": sh.get("revision"),
                **({k: settings[k] for k in moved} if season.get("order") else {})})
            text = (sdir / "season.md").read_text(encoding="utf-8")
            (sdir / "season.md").write_text(re.sub(r"The movie script, revision [A-Z]+:", f"The movie script, revision {sh.get('revision')}:", text),
                                            encoding="utf-8")
            print(f"UPDATED season {sid} content/{sid}/season.md: script revision {was} -> {sh.get('revision')}"
                  + (f"; from the order: {', '.join(moved)}" if moved else ""))
            updated += 1
        elif season is not None:
            print(f"SKIP season {sid} content/{sid}/season.md exists")
            skipped += 1
        else:
            head = {"type": "season", "id": sid, "process": 3, "story": story_id, "season_no": sh.get("season_no"), "format": fmt,
                    "episodes_planned": sh.get("episodes"), "purpose": settings["purpose"], "targets": sh.get("platforms") or [],
                    "length_s": sh.get("length_s"), "voice_mode": sh.get("voice") or "none", "music": settings["music"], "pilot": False,
                    "batch": None, "title": title, "logline": line.get("Logline"), "order": settings["order"],
                    "style": settings["style"], "kit": settings["kit"], "engine": settings["engine"], "script": script_rel,
                    "script_revision": sh.get("revision"), "made_by": "VP1 receive_script (src/prod/seasonsetup.py)",
                    "created_at": a.date}
            pages = "\n".join(f"| {fn} | `content/{sid}/{out}` |" for fn, out in PAGES)
            body = (f"<!-- The production file of season {sid}. Made by src/prod/seasonsetup.py (VP1 receive_script). The header holds "
                    f"production's settings, from the order page. The story is not here: it is the movie script. -->\n\n"
                    f"# Season `{sid}` in production: \"{title}\"\n\n```json\n{P.dump_header(head)}\n```\n\n"
                    f"## The story\nThe movie script, revision {sh.get('revision')}: `{script_rel}`. Production reads the story only "
                    f"there (through `src/common/scriptlib.py`), and never changes it: a beat that cannot be staged goes back as a "
                    f"script revision request (`content/{sid}/requests/`).\n\n"
                    f"## Production's pages, in the order they are made\n| Function | Output |\n|---|---|\n{pages}\n")
            sdir.mkdir(parents=True, exist_ok=True)
            P.write_new(sdir / "season.md", body)
            season = head
            print(f"MADE season {sid} content/{sid}/season.md (script revision {sh.get('revision')})")
            made += 1

    # --- the thin season file for the tools ---
    cdir = root / "components" / "series" / sid
    if (cdir / "series.md").exists():
        print(f"SKIP series {sid} components/series/{sid}/series.md exists")
        skipped += 1
    else:
        cdir.mkdir(parents=True, exist_ok=True)
        words = tag_words(eps.values(), kinds)
        process = 2 if legacy else 3
        try:
            register = K.of_season(sid, root)["register"]
        except K.KitError as e:
            print(f"ERROR kit {sid} {e}")
            return 1
        head = {
            "type": "series", "id": sid, "version": "0.1", "status": "test" if season.get("purpose") == "test" else "active",
            "purpose": season.get("purpose"), "process": process, "title": title,
            "premise": line.get("Logline") or season.get("logline"), "kind": "episodic",
            "brand": str(sh.get("brand") or story.get("brand") or sid.split("-")[0]).split("@")[0],
            "theme": sh.get("theme") or story.get("theme"),
            "story": story_id, "season_no": sh.get("season_no") or season.get("season_no"),
            "parent_series": None, "merged_into": None, "started_at": None, "formats": [fmt],
            "word_list": f"components/series/{sid}/words.txt",
            "running_gags": words["recurring"][:2],
            "tags": {k: words[k] for k in ("hook_type", "topic", "ending", "gag_type", "recurring")},
        }
        where = (f"> - every episode, beat by beat: the movie script, `{script_rel}`;\n" if script else
                 f"> - the season plan: `content/{sid}/season.md`;\n> - every episode, beat by beat: `content/{sid}/outlines.md`;\n")
        body = (f"<!-- Season file of {sid} for the production tools. Made by src/prod/seasonsetup.py (VP1 receive_script). -->\n\n"
                f"# Season `{sid}`: \"{title}\"\n\n```json\n{P.dump_header(head)}\n```\n\n"
                f"> **The story is not in this file.**\n{where}"
                f"> - what is drawn: the kit's asset register, `{register}`.\n"
                f">\n> This file gives the tools what they read from a season: the brand, the theme, the format, the word list and the tag words (from the script's \"Tags\").\n\n"
                f"## Changelog\n- 0.1: made by `seasonsetup.py` from the {'movie script, revision ' + str(sh.get('revision')) if script else 'approved season plan and outlines'}.\n")
        (cdir / "series.md").write_text(body, encoding="utf-8")
        for name, text in (("words.txt", ""), ("canon.md", f"# Canon: {sid}\n\nFacts set by finished episodes. (Empty: nothing is finished yet.)\n"),
                           ("ideas.md", f"# Ideas: {sid}\n\nThe season's ideas are the Story writer's: see the season plan.\n"),
                           ("episodes.md", f"# Episodes: {sid}\n\nRun `python3 src/prod/index.py {sid}` to fill this index.\n\n## Episodes\n")):
            if not (cdir / name).exists():
                (cdir / name).write_text(text, encoding="utf-8")
        print(f"MADE series {sid} components/series/{sid}/series.md")
        made += 1

    # --- the episodes ---
    punch = (P.rules_of(fmt, root).get("episode") or {}).get("punchline")     # the script's field that is an episode's punchline
    for n in sorted(eps):
        ep, ep_id = eps[n], f"{sid}e{int(n):03d}"
        ep_dir = sdir / ep_id
        one_line = ep["fields"].get("In one line") or (plan_rows.get(str(n)) or {}).get("In one breath")
        if (ep_dir / "episode.md").exists():
            eh, _ = P.read_header(ep_dir / "episode.md")
            new = {"title": ep["title"], "logline": one_line, "punchline": ep["fields"].get(punch) if punch else None}
            if a.revision and not legacy and eh and any(eh.get(k) != v for k, v in new.items()):
                set_header(ep_dir / "episode.md", new)           # the three fields that are the script's
                print(f"UPDATED episode {ep_id} \"{ep['title']}\": its title, logline or punchline follow the script")
                updated += 1
            else:
                print(f"SKIP episode {ep_id} exists")
                skipped += 1
            continue
        code = newepisode.main([sid, "--seed", f"{ep['title']}: {one_line or ep['title']}"])      # the next number = this episode's
        if code != 0 or not (ep_dir / "episode.md").exists():
            print(f"ERROR episode {ep_id} newepisode.py did not make it")
            errors += 1
            continue
        source = {"script": f"{ep['path']}#episode-{n}"} if ep["source"] == "script" else {"outline": f"{ep['path']}#episode-{n}"}
        set_header(ep_dir / "episode.md", {"title": ep["title"], "logline": one_line,
                                           "punchline": ep["fields"].get(punch) if punch else None, **source})
        print(f"MADE episode {ep_id} \"{ep['title']}\"")
        made += 1
    if not legacy:                                    # an episode the script no longer has: its folder stays, and is named
        for no, ep_dir in P.episode_dirs(sid, root):
            if no not in {int(n) for n in eps}:
                print(f"WARN episode {ep_dir.name} is not in the script's revision {sh.get('revision')}: its folder is left as it is")
    print(json.dumps({"errors": errors, "made": made, "skipped": skipped, "updated": updated}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
