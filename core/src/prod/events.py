#!/usr/bin/env python3
"""events.py: what touches what in the picture, for the sound and for his legs (functions VP14, VP17, VP19;
plan/production/storyboard-long.md §7c).

usage: python3 src/prod/events.py <content_id | piece folder>                      ask the scene, write events.json beside the moments
       python3 src/prod/events.py <season_id | storyboard_id> --of "<call>"        a way of the kit on its own, before any shot uses it
                                          [--desk=<season_id>/<lot>]              the kit with that lot's desk laid over it (desk.py)

Why: the sound needs the second of every contact in the picture, the ground under each foot and the side of the screen. Read
off drawn pictures and typed into sound.py they do not follow when somebody moves something. And his legs have to be counted:
a whole stride in 1 to 4 pictures is a flicker, and no walk.

What the scene gives (optional: a scene without it is made and heard as before): a list on the page, EVENTS, with one entry
for each shot, made of the same numbers that move the picture:
    (window.EVENTS = window.EVENTS || []).push(
      { shot: 'F', of: () => way.steps().map(p => ({ name: 'step', t: p.sec, foot: p.foot, way: 'walk', on: 'wood', at: [p.x, p.y] })) },
      { shot: 'H', of: () => [{ name: 'oar.dip', t: ROW.dip, on: 'lake', at: OAR }] });
  name   one word, or a group and a word (oar.dip), as a moment's
  t      the second of the film at which it touches; to: the second at which it ends, when it lasts (a canoe pushed over gravel)
  on     the ground or the thing it touches, one word: the sound script chooses its sound by it (may be missing)
  at     where, as a point of the world: the shot's own camera says where that is on the screen. Or x: -1 the left edge, 1 the right
  foot   whose foot, for a footfall; way: how he goes (a way of the table "Legs": walk, run …); who: who it is, when it is not the main character
An event outside its shot's own seconds is not seen and is left out.
The scene is loaded without a picture (drycall.py): the program needs no browser and no graphics card.

What it writes: <piece>/events.json, the events in their order (the sound script reads them: `E = piece_events(__file__)`, then
E.one("oar.dip"), E.all("step", shot="F")); and checks/events.json: which scene and which kit they are of, and the legs.
The legs: a stride is the time from one landing of a foot to its next. The table "Legs" in plan/production/editing-guide.md
says how many pictures a stride has at least, by the way he goes: a stride under it is a warning. When half the strides of a
way are under the lowest number of the table, nobody sees him step: an error. Footfalls that name no way (a turn on the spot,
a landing) are counted and told, and held to no number.

Output: 'ERROR|WARN|INFO events …' lines, then JSON: {"errors", "warnings", "events", "left_out", "strides", "short"}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import math                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import drycall as DC                     # noqa: E402
import header as H                       # noqa: E402
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402

REPORT = "events.json"                   # in the piece's checks/
KEYS = ("shot", "name", "t", "to", "on", "at", "x", "foot", "way", "who")
WORD = re.compile(r"^[A-Za-z][\w-]*$")
LEGS_PAGE, LEGS = "plan/production/editing-guide.md", "Legs"
READ = """(list => {
  const out = [], add = (e, shot) => {
    if (typeof e === 'function') { let got; try { got = e(); } catch (x) { if (x instanceof ReferenceError) throw x; out.push({ shot, error: String((x && x.message) || x) }); return; } add(got, shot); }
    else if (Array.isArray(e)) e.forEach(x => add(x, shot));
    else if (e && typeof e === 'object' && 'of' in e) add(e.of, e.shot || shot);
    else out.push(e && typeof e === 'object' ? { shot, ...e } : { shot, error: `${JSON.stringify(e)} is no event: { name, t, … }` });
  };
  add(list); return out;
})(%s)"""


# Where points of the world are on the screen, from left (-1) to right (1), at the seconds of one shot: [[second, [points]], …]. The shot is
# drawn whole once and once only as far as its camera; when that is the same camera, the camera is enough for the other seconds.
PLACES = """(list => {
  const look = (t, stop) => { LAST_CAM = null; window.__atCam = stop; try { drawWorld(t); } catch (e) { if (!stop || e !== stop) throw e; } finally { window.__atCam = null; } return LAST_CAM; };
  const a = look(list[0][0]), b = look(list[0][0], {}), same = a && b && ['cx', 'cy', 'zoom', 'rot'].every(k => Math.abs(a[k] - b[k]) < 1e-6);
  return list.map(([t, points]) => { const cam = look(t, same ? {} : null); return points.map(p => toScreen(p[0], p[1], cam)[0] / W * 2 - 1); });
})(%s)"""


def floors(root=P.ROOT):
    """{way: the pictures one stride has at least}: the table on the rule page, the only place these numbers stand."""
    try:
        out = {r["Way"].strip().lower(): int(r["Pictures in one stride"]) for r in H.table(Path(root) / LEGS_PAGE, LEGS, strict=True)}
        if out:
            return out
        why = "it is empty"
    except (OSError, ValueError, KeyError) as e:
        why = str(e).split(": ", 1)[-1]
    raise SystemExit(f'ERROR events - the table "{LEGS}" in {LEGS_PAGE} (| Way | Pictures in one stride |) does not read: {why}')


def settings(sb_path, root=P.ROOT):
    """(canvas, pictures a second, the film's length) of a storyboard."""
    head = P.read_header(sb_path)[0]
    fmt, _ = P.load_component("format", head["format"], root)
    return fmt.get("canvas") if isinstance(fmt.get("canvas"), list) else [1920, 1080], fmt.get("fps") or 24, float(head.get("duration_s") or 10)


def spans_of(sb_path):
    """{shot: (from, to)} of a storyboard."""
    return {r["id"]: (float(r["start"]), float(r["end"])) for r in H.table(sb_path, "Timing sheet", strict=True) if r["track"] == "shot"}


def ask(kit, sb_path, files, source="window.EVENTS || []", root=P.ROOT, places=True):
    """What a scene (its files) says touches what: ([event], [(shot, what is wrong)], {shot: how many lie outside its seconds}).
    source: the words of the page that give the list. places: turn each `at` into x, through the camera its shot has there."""
    canvas, fps, length = settings(sb_path, root)
    moments, spans = P.moments_of(sb_path)[0], spans_of(sb_path)

    def run(calls):
        return DC.run(kit, calls, canvas, fps, length, moments, files=files, root=root, want="values")
    got, more = run([{"code": READ % source, "names": [], "at": [0], "span": [0, length]}])
    if got is None:
        return [], [("-", f"the scene was not asked: {more}")], {}
    bad = [(Path(name).name, f"does not load without a picture: {DC.words(why)}") for name, why in more if name in {Path(f).name for f in files}]
    if bad or got[0]["state"] != "runs":
        return [], bad or [("-", f"the scene's EVENTS do not read: {DC.words(got[0]['message'])}")], {}
    out, left = [], {}
    for e in got[0]["values"][0] or []:
        shot, name = str(e.get("shot") or "-"), e.get("name")
        what = f"{name} at {e.get('t')}" if name else "an event"
        problems = [f"its events do not read: {DC.words(e['error'])}"] if e.get("error") else [
            *([f"{what}: {k} is no word of an event (it has {', '.join(KEYS)})" for k in e if k not in KEYS]),
            *([] if isinstance(name, str) and P.MOMENT_NAME.match(name) else [f"an event's name is one word, or a group and a word (oar.dip), not {json.dumps(name)}"]),
            *([] if number(e.get("t")) else [f"{what}: its second (t) is no number"]),
            *([f"{what}: to is the second at which it ends, after t"] if e.get("to") is not None and not (number(e["to"]) and number(e.get("t")) and e["to"] > e["t"]) else []),
            *([f"{what}: {k} is one word, not {json.dumps(e[k])}" for k in ("on", "foot", "way", "who") if e.get(k) is not None and not (isinstance(e[k], str) and WORD.match(e[k]))]),
            *([f"{what}: at is a point of the world, [x, y]"] if e.get("at") is not None and not (isinstance(e["at"], list) and len(e["at"]) == 2 and all(map(number, e["at"]))) else []),
            *([f"{what}: x is a number, -1 the left edge of the screen, 1 the right"] if e.get("x") is not None and not number(e["x"]) else []),
            *([f"{what}: the storyboard has no shot {shot}"] if shot != "-" and shot not in spans else []),
            *([f"{what}: the film ends at {length:g}"] if shot == "-" and number(e.get("t")) and not 0 <= e["t"] <= length else [])]
        if problems:
            bad += [(shot, m) for m in problems]
        elif shot != "-" and not spans[shot][0] - 1e-6 <= e["t"] < spans[shot][1] - 1e-6:
            left[shot] = left.get(shot, 0) + 1                            # his way goes on after the cut: nobody sees it
        else:
            out.append({k: round(e[k], 3) if k in ("t", "to") else e[k] for k in KEYS if e.get(k) is not None})
    out.sort(key=lambda e: e["t"])
    many = {}                                                              # ten steps with one fault are one line
    for shot, msg in bad:
        many.setdefault((shot, re.sub(r"-?\d+(\.\d+)?", "#", msg)), []).append(msg)
    bad = [(shot, msgs[0] + (f" (and {len(msgs) - 1} more like it)" if len(msgs) > 1 else "")) for (shot, _), msgs in many.items()]
    if places and not bad:
        want = {}
        for e in out:
            if "at" in e and "x" not in e:
                shot = e.get("shot") or next((s for s, (a, b) in spans.items() if a <= e["t"] < b), "-")
                want.setdefault(shot, []).append(e)
        seen, _ = run([{"code": PLACES % json.dumps([[e["t"], [e["at"]]] for e in es]), "names": [], "at": [es[0]["t"]], "span": [0, length]} for es in want.values()]) if want else ([], [])
        for (shot, es), g in zip(want.items(), seen or []):
            if g["state"] != "runs":
                bad.append((shot, f"does not run at {es[0]['t']:g} s, so where {es[0]['name']} is on the screen is not known: {DC.words(g['message']) or 'it takes too long'}"))
                continue
            for e, xs in zip(es, g["values"][0]):
                e["x"] = round(xs[0], 2) if number(xs[0]) else 0
    for e in out:
        e.pop("at", None)
    return out, bad, left


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def legs(events, fps, floor):
    """The strides in the events that name a foot: [{"shot", "who", "way", "feet": n, "strides": n, "least", "half" (half of them
    have fewer), "most" (pictures), "floor", "short": [[foot, from, to, pictures]]}], in the order of the film. A stride is
    between two landings of one foot in one shot on one way: where he begins to run, a new count begins."""
    rows, last = {}, {}
    for e in events:
        if not e.get("foot"):
            continue
        at = (e.get("shot", "-"), e.get("who", ""))
        row = rows.setdefault((*at, e.get("way", "")), {"shot": at[0], "who": at[1], "way": e.get("way", ""), "feet": set(), "all": [], "short": []})
        row["feet"].add(e["foot"])
        was = last.get((*at, e.get("way", ""), e["foot"]))
        last[(*at, e.get("way", ""), e["foot"])] = e["t"]
        if was is not None and e["t"] - was > 1e-6:
            n = round((e["t"] - was) * fps, 1)
            row["all"].append(n)
            if n < floor.get(row["way"].lower(), 0) - .05:
                row["short"].append([e["foot"], was, e["t"], n])
    return [{**{k: r[k] for k in ("shot", "who", "way")}, "feet": len(r["feet"]), "strides": len(r["all"]), "least": min(r["all"], default=None),
             "half": sorted(r["all"])[len(r["all"]) // 2] if r["all"] else None, "most": max(r["all"], default=None), "floor": floor.get(r["way"].lower()), "short": r["short"]} for r in rows.values()]


def said_of(strides, floor):
    """[(level, shot, message)] about the legs."""
    out, least = [], min(floor.values())
    for r in strides:
        who = f"{r['who']}: " if r["who"] else ""
        if r["way"] and r["floor"] is None:
            out.append(("WARN", r["shot"], f'{who}no floor for the way "{r["way"]}": the table "{LEGS}" in {LEGS_PAGE} has {", ".join(floor)}'))
        if not r["short"]:
            continue
        foot, a, b, n = min(r["short"], key=lambda s: s[3])
        lost = r["half"] < least - .05
        out.append(("ERROR" if lost else "WARN", r["shot"], f"{who}{r['way']}: {len(r['short'])} of {P.plural(r['strides'], 'stride')} "
                    f"{'have' if len(r['short']) > 1 else 'has'} fewer pictures than {r['floor']} (the shortest: {n:g}, {foot} from {a:.2f} to {b:.2f})"
                    + (f": he does not walk there, he flickers: under {least} nobody sees a step" if lost else "")))
    return out + ([("INFO", "-", f"a short stride: a longer one, a faster way, a camera that goes with him, or a cut ({LEGS_PAGE}, \"{LEGS}\")")] if any(r["short"] for r in strides) else [])


def not_given(asked, events):
    """The events the sound rows name ({name: [rows]}) and the picture does not give, in words."""
    lost = {name: rows for name, rows in asked.items() if name not in {e["name"] for e in events}}
    return ", ".join(f"{name} ({', '.join(rows)})" for name, rows in lost.items())


def legs_line(pdir):
    """What an acceptance says of his legs, from the report of the last run. Legs that nobody counted are told as that: a line that
    is not there looks like a good one."""
    f = Path(pdir) / "checks" / REPORT
    rows = [r for r in (json.loads(f.read_text(encoding="utf-8")).get("strides") or [] if f.is_file() else []) if r["floor"] and r["strides"]]
    if not rows:
        return "legs: not counted, " + ("no event names a foot and its way" if f.is_file() else "the scene does not say what touches what (EVENTS)")
    short = sum(len(r["short"]) for r in rows)
    return f"legs: {short} of {sum(r['strides'] for r in rows)} strides have fewer pictures than their way asks for" + (f" ({', '.join(r['shot'] for r in rows if r['short'])})" if short else "")


def scene_files(pdir):
    return P.scene_parts(pdir) or [f for f in [Path(pdir) / "scene.js"] if f.is_file()]


def kept(pdir):
    """The events as they were written last, or None."""
    f = Path(pdir) / P.EVENTS_JSON
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def older(pdir, root=P.ROOT):
    """What moved in the picture since events.json was written, or "". The same scene and the same kit: nothing. Otherwise the
    picture is asked again: a change that moved no contact makes no soundtrack old. A scene that names its events and was never
    asked is said too; a scene that names none is not."""
    pdir, was = Path(pdir), kept(pdir)
    if was is None:
        names = any("window.EVENTS" in f.read_text(encoding="utf-8", errors="replace") for f in scene_files(pdir))
        return f"the picture names what touches what (EVENTS), and nobody has read it: run python3 src/prod/events.py {pdir.name}, then the piece's sound.py" if names else ""
    sb = P.id_path(str((P.read_header(pdir / "piece.md")[0] or {}).get("storyboard")), root)
    kit, f = K.of_season(sb.name[:-3], root), pdir / "checks" / REPORT
    rec = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    if (rec.get("scene_sha1"), rec.get("rig_sha1")) == (P.scene_sha1(pdir), K.rig_sha1(kit, root)):
        return ""
    now, bad, _ = ask(kit, sb, scene_files(pdir), root=root)
    again = f"run python3 src/prod/events.py {pdir.name}, then the piece's sound.py"
    if bad:
        return f"the picture changed after its events were read, and they do not read now ({bad[0][0]}: {bad[0][1]}): {again}"

    def key(e):
        return (e["name"], e.get("shot", ""), e.get("foot", ""), e.get("who", ""))
    pairs = {}
    for side, events in ((0, was), (1, now)):
        for e in events:
            pairs.setdefault(key(e), ([], []))[side].append(e)
    moved = []
    for k, (a, b) in pairs.items():
        if len(a) != len(b):
            moved.append((min(e["t"] for e in a + b), f"{k[0]}{f' in {k[1]}' if k[1] else ''} comes {len(b)} times, it was {len(a)}"))
        else:
            moved += [(x["t"], f"{k[0]} at {x['t']:.2f} is at {y['t']:.2f} now" if abs(x["t"] - y["t"]) > .02 else f"{k[0]} at {x['t']:.2f} is somewhere else on the screen or on another ground now")
                      for x, y in zip(a, b) if abs(x["t"] - y["t"]) > .02 or abs(x.get("x", 0) - y.get("x", 0)) > .1 or x.get("on") != y.get("on")]
    moved.sort()
    return f"the picture moved after its events were read ({'; '.join(m for _, m in moved[:3])}{f'; and {len(moved) - 3} more' if len(moved) > 3 else ''}): {again}" if moved else ""


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("id", help="a content ID or a piece folder; with --of a season or a storyboard")
    ap.add_argument("--of", help="words of the kit that give events: <a way of his>.steps().map(p => ({ name: 'step', t: p.sec, … }))")
    ap.add_argument("--desk", metavar="SEASON/LOT", help="with --of: the kit as it is with this lot's desk laid over it (desk.py)")
    a = ap.parse_args(argv)
    n = {"errors": 0, "warnings": 0}

    def say(level, rid, msg):
        print(f"{level} events {rid} {msg}")
        n["errors"] += level == "ERROR"
        n["warnings"] += level == "WARN"

    def done(**more):
        print(json.dumps({**n, **more}))
        return 1 if n["errors"] else 0
    floor = floors(root)
    if a.desk:
        why = DC.sit(a.desk, root) if a.of else "--desk goes with --of: a video's events are of the kit as it is, so the lot hands in first (desk.py)"
        if why:
            say("ERROR", "-", why)
            return done()
    if a.of:
        try:
            kit = K.of_season(a.id, root)
        except K.KitError as e:
            say("ERROR", "-", str(e))
            return done()
        page = P.id_path(a.id, root) if "-sb" in a.id else None
        fmt = ((P.read_header(page)[0] if page else P.read_header(Path(root) / "content" / a.id / "season.md")[0]) or {}).get("format")
        fps = (P.load_component("format", fmt, root)[0] if fmt else {}).get("fps") or 24
        got, more = DC.run(kit, [{"code": READ % a.of, "names": [], "at": [0], "span": [0, 1]}], fps=fps, moments=P.moments_of(page)[0] if page else None, root=root, want="values")
        if got is None or got[0]["state"] != "runs":
            say("ERROR", "-", f"{a.of}: {DC.words(more if got is None else got[0]['message'])}")
            return done()
        events = sorted((e for e in got[0]["values"][0] if number(e.get("t")) and not e.get("error")), key=lambda e: e["t"])
        if len(events) < len(got[0]["values"][0]) or not events:
            say("ERROR", "-", f"{a.of}: {len(got[0]['values'][0]) - len(events)} of {len(got[0]['values'][0])} are no events: {{ name: 'step', t: <second>, foot: '…', way: 'walk' }}")
    else:
        from cuecheck import event_names, storyboard_of
        pdir = Path(a.id) if Path(a.id).is_dir() else P.id_path(a.id, root)
        sb, problem = storyboard_of(pdir, root) if pdir else (None, f"{a.id} is no content ID")
        if problem:
            say("ERROR", "-", problem)
            return done()
        _, fps, _ = settings(sb, root)
        kit, was = K.of_season(sb.name[:-3], root), kept(pdir)
        events, bad, left = ask(kit, sb, scene_files(pdir), root=root)
        for shot, msg in bad:
            say("ERROR", shot, msg)
        if bad:
            return done()
        asked = event_names(sb)
        if not events:
            say("ERROR" if asked or was else "INFO", "-", "the scene gives none (EVENTS)" + (f", and the storyboard's sound rows name {', '.join(sorted(asked))}" if asked else
                ", and events.json is of an older one: delete the file when the sound names none" if was else ": its sound script takes its seconds from the moments and the storyboard, as before"))
            return done(events=0)
        lost = not_given(asked, events)
        if lost:
            say("WARN", "-", f"events the sound rows name and no shot gives: {lost}: the picture has {', '.join(sorted({e['name'] for e in events}))}")
        text = "[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n]\n"
        f = pdir / P.EVENTS_JSON
        new = not f.is_file() or f.read_text(encoding="utf-8") != text
        if new:
            f.write_text(text, encoding="utf-8")
        by = {}
        for e in events:
            by.setdefault(e["name"], []).append(e)
        for name, es in by.items():
            print(f"INFO events {name} {len(es)}: " + ", ".join(f"{e['t']:.2f}" for e in es[:6]) + (" …" if len(es) > 6 else ""))
        for shot, k in left.items():
            print(f"INFO events {shot} {k} outside its own seconds: not seen, left out")
    strides = legs(events, fps, floor)
    for level, shot, msg in said_of(strides, floor):
        say(level, shot, msg)
    for r in strides:
        if r["strides"]:
            print(f"INFO events {r['shot']} {r['who'] + ' ' if r['who'] else ''}{r['way'] or 'no way named'}: {P.plural(r['strides'], 'stride')} of {r['least']:g} to {r['most']:g} pictures"
                  + (f" (at least {r['floor']})" if r["floor"] else "" if r["way"] else " (a turn, a landing: held to no number)"))
    if not a.of:
        out = pdir / "checks" / REPORT
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps({"piece": pdir.name, "scene_sha1": P.scene_sha1(pdir), "kit": kit["id"], "rig_sha1": K.rig_sha1(kit, root), "events": len(events),
                                   "left_out": left, "strides": strides, **n}) + "\n", encoding="utf-8")
        print(f"INFO events - {P.EVENTS_JSON} {'is written' if new else 'is as it was: no contact moved'}" + ("; run the piece's sound.py again" if new and was is not None else ""))
    return done(events=len(events), left_out=sum(left.values()) if not a.of else 0, strides=sum(r["strides"] for r in strides), short=sum(len(r["short"]) for r in strides))


if __name__ == "__main__":
    sys.exit(main())
