#!/usr/bin/env python3
"""lots.py: the build lots of a season: is a lot, or one thing of it, replaced by a newer lot? And which lot is the scene
kit's? One answer for every program that asks (functions VP4 to VP9; plan/production/video-production.md). A library: it only
reads. assets.py writes the records (`register`, `retire`).

Why: when something is drawn again by a new lot, the old drawing has to be retired: else the check of the orders finds the
thing twice, a claim can measure a part that only the old drawing has, the old lot's pictures are still drawn and held, and
the manual tells a maker how to call the old one first.

How a lot is named, in an order's "replaces" and on the command line: `<lot>` (the whole lot); `<lot>/<thing>` (one thing of
it, by the ID that its order gives it); with its season in front when that is an earlier one: `<season>/<lot>/<thing>`.

A lot is replaced in two steps:
- announced: the new lot's order says it ("replaces": [...]). A thing may then stand in both orders. The old drawing still
  counts: it is the one the kit has.
- replaced: the new lot has passed and is registered. That is a record on the old lot's order (function "VP9 retire_lot"): by
  the program, from the new lot's order; or by the producer, with a sentence, for lots that were registered before (an order
  that is edited opens its lot again). From then on the old drawing counts nowhere: who still asks for it is a video that was
  made with it, and its calls live on in the kit's code for that.
A later lot that names what an older one made, or that is its next round by its name (`<lot>-r1` of `<lot>`), and says neither: that is
asked (made_again), until the old one is retired or a record says that both count.
"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import scriptlib as SL                   # noqa: E402

RETIRE, REGISTER, BOTH = "VP9 retire_lot", "VP9 register_assets", "VP9 both_count"
SEASON_RE = re.compile(r"[a-z]{2,4}-s[0-9]+")


def build_of(season, root=P.ROOT):
    return Path(root) / "content" / season / "build"


def split(entry, season):
    """(season, lot, thing or None) of a lot's name as it is written, or None when it is no such name."""
    parts = [p.strip() for p in str(entry).split("/")]
    if len(parts) > 1 and SEASON_RE.fullmatch(parts[0]):
        season, parts = parts[0], parts[1:]
    return (season, parts[0], parts[1] if len(parts) > 1 else None) if len(parts) < 3 and all(parts) else None


def header(build, lot):
    return P.read_header(Path(build) / f"order-{lot}.md")[0] or {}


def things(build, lot):
    """The IDs a lot's order gives what it builds: the script's elements first, then its helpers."""
    h = header(build, lot)
    return [str(t) for key in ("elements", "helpers") if isinstance(h.get(key), list) for t in h[key]]


def lots(build):
    return [f.name[len("order-"):-3] for f in sorted(Path(build).glob("order-*.md"))]


def say(names, tick=""):
    """'lot a-r1', 'lots a-r1 and a-r2', 'lot b of <code>-s05' (a lot of another season is written <code>-s05/b); tick: what stands
    round each name."""
    words = [" of ".join(f"{tick}{n}{tick}" for n in reversed(str(name).split("/"))) for name in names]
    return ("lot " if len(words) == 1 else "lots ") + (words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1])


def by(rec, tick=""):
    """Who replaces, from a record: 'lot a-r1'."""
    return say(rec["replaced_by"], tick)


def told(gone):
    """What of a lot is replaced, in words: '<thing>, <thing>: replaced by lot <lot>-r1'. gone: from retired()."""
    groups = {}
    for thing, rec in gone.items():
        if thing:
            groups.setdefault(by(rec), []).append(thing)
    return "; ".join(f"{', '.join(names)}: replaced by {new}" for new, names in groups.items())


# ---------- replaced: the records ----------
def said(build, lot):
    """What the records say of a lot: {the thing's ID, or None for the whole lot: the record that it is replaced}."""
    out = {}
    for r in R.load(Path(build)):
        if r.get("function") == RETIRE and r.get("lot") == lot:
            for t in r.get("things") or [None]:
                out[t] = r if r.get("verdict") == "pass" else None          # a retirement that was taken back
    return {t: r for t, r in out.items() if r}


def retired(build, lot):
    """What of a lot is replaced: {the thing's ID: its record}, with the key None when nothing of the lot is left: the whole lot
    was replaced, or each of its things was."""
    out, mine = said(build, lot), things(build, lot)
    if None not in out and mine and all(t in out for t in mine):
        out[None] = {**out[mine[-1]], "replaced_by": list(dict.fromkeys(n for t in mine for n in out[t]["replaced_by"]))}
    return out


def replaced(build, lot, thing=None):
    """THE question: the record that says this lot (or this thing of it) is replaced, or None while it counts."""
    out = retired(build, lot)
    return out.get(None) or (out.get(thing) if thing else None)


# ---------- made again, and nobody said what becomes of the old one ----------
def made_again(build):
    """{a registered lot that counts: {a later lot that counts: the things both orders name, or [] when only its name says that it is
    the next round}}, while nobody has said whether the later one took its place (its order's "replaces", a retirement, or the record
    that both count: assets.py retire … --both). Until then the old drawing can be claimed, its pictures are drawn at every check and
    its text stands in the manual. Of a later lot that is still open only its helpers are
    named here: one thing of the script in two orders is an error of its own (breakdown.py --orders)."""
    build, came, kept, out = Path(build), {}, {}, {}        # came: when each lot was first registered; kept: when a retirement of it was taken back
    records, every = R.load(build), lots(build)
    for i, r in enumerate(records):
        if r.get("function") == REGISTER and r.get("verdict") == "pass":
            came.setdefault(Path(str(r.get("output"))).stem.removeprefix("report-"), i)
        elif r.get("function") == RETIRE and r.get("verdict") != "pass":
            kept[r.get("lot")] = i
    both = {(r.get("lot"), new) for r in records if r.get("function") == BOTH for new in r.get("beside") or []}
    for old in [n for n in sorted(came, key=came.get) if n in every and not replaced(build, n)]:
        mine = [t for t in things(build, old) if not replaced(build, old, t)]
        told = {n for r in said(build, old).values() for n in r.get("replaced_by") or []} | {n for t in [None, *mine] for n in announced(build, old, t)}
        for new in every:                                   # told: something of the old lot was given to these, so the rest was looked at, and counts
            when = came.get(new, len(records))
            if new == old or (old, new) in both or replaced(build, new) or when < max(came[old], kept.get(old, 0)):
                continue
            its = things(build, new) if new in came else [str(t) for t in header(build, new).get("helpers") or []]
            same = [t for t in mine if t in its and new not in announced(build, old, t)]
            if same or new not in told and re.fullmatch(rf"{re.escape(old)}-r[0-9]+", new):
                out.setdefault(old, {})[new] = same
    return out


def retire_command(build, old, later, more='--why "<what was made again>"'):
    """How it is said that a lot was replaced by these later ones ({lot: the things both name}): whole, or only those things of it."""
    season, same = Path(build).parent.name, list(dict.fromkeys(t for names in later.values() for t in names))
    left = [t for t in things(build, old) if not replaced(build, old, t) and t not in same]
    what = " ".join(f"{old}/{t}" for t in same) if same and left else old
    return f"python3 src/prod/assets.py retire {season} {what} --by-lot {' '.join(later)} {more}"


def in_register(build, lot, root=P.ROOT):
    """Whether a lot is registered, on its report as it is now."""
    return R.state(Path(build) / f"report-{lot}.md", REGISTER, root) == "pass"


def not_said(build, old, later, root=P.ROOT):
    """What is asked of a lot of made_again(), in words, with the commands that answer it."""
    came, out = [n for n in later if in_register(build, n, root)], []
    for some in (came, [n for n in later if n not in came]):
        if not some:
            continue
        those, one = {n: later[n] for n in some}, len(some) == 1
        same = list(dict.fromkeys(t for names in those.values() for t in names))
        what = ", ".join(same[:4]) + (f" and {len(same) - 4} more" if len(same) > 4 else "")
        verb = "made" if some == came else "is to make" if one else "are to make"
        who = say(some) + (f" {verb} {what} again" if same else " is by its name the next round of it" if one else " are by their names the next rounds of it")
        if some == came:
            out.append(f"{who}, and this lot still counts beside {'it' if one else 'them'}. It is replaced: {retire_command(build, old, those)}. Both are in use: the same with --both")
        else:
            says = json.dumps([f"{old}/{t}" for t in same] or [old])
            why = '--both --why "<what each of them is used for>"'
            out.append(f"{who}, and {'its order does' if one else 'their orders do'} not say what becomes of this lot's. It takes the old one's place: \"replaces\": {says} "
                       f"in {'its' if one else 'their'} order. Both are in use: {retire_command(build, old, those, why)}")
    return ". And ".join(out)


# ---------- announced: the orders ----------
def announced(build, lot, thing=None, season=None):
    """The lots of this build folder whose orders say they replace a lot (or this thing of it), registered or not. season: the
    old lot's, when it is another one."""
    home = Path(build).parent.name
    season, out = season or home, []
    for new in lots(build):
        said = [split(e, home) for e in header(build, new).get("replaces") or [] if isinstance(e, str)]
        if (season, new) != (home, lot) and any(s and s[:2] == (season, lot) and s[2] in (None, thing) for s in said):
            out.append(new)
    if not out and thing is None and season == home:                         # the whole lot: also when each of its things is
        each = [announced(build, lot, t) for t in things(build, lot)]
        out = list(dict.fromkeys(n for names in each for n in names)) if each and all(each) else []
    return out


def coming(build, lot):
    """'lot a-r1 is made in its place' for a lot whose replacement is ordered, or ""."""
    new = announced(build, lot)
    return f"{say(new)} {'is' if len(new) == 1 else 'are'} made in its place" if new else ""


def lays_out(build, lot):
    """The films a lot lays out (its order's "layout": the storyboards' IDs; storyboard-long.md §7), or []."""
    said = header(build, lot).get("layout")
    return [s for s in said if isinstance(s, str)] if isinstance(said, list) else []


def only_lays_out(build, lot):
    """True for a lot that makes nothing of the kit: its order lists no thing, no view and no framing, only a film to lay out."""
    head = header(build, lot)
    return bool(lays_out(build, lot)) and not any(head.get(k) for k in ("elements", "helpers", "views", "framings"))


def films_wrong(build, lot):
    """What is wrong with an order's "layout", or "": each entry is a storyboard of this season, laid out by one lot. A lot that
    does nothing else says whose it is ("episodes"): without the line every storyboard of the season waits for it."""
    head, build = header(build, lot), Path(build)
    said, root = head.get("layout"), build.parents[2]
    if said is None:
        return ""
    if not isinstance(said, list) or not said or len(lays_out(build, lot)) < len(said):
        return '"layout" is a list of the storyboards this lot lays out (["<storyboard_id>"]); when it lays out none, take the line out'
    for sb_id in said:
        name, page = H.parse_id(sb_id) or {}, P.id_path(sb_id, root)
        if "-sb" not in sb_id or page is None or not page.is_file() or build.parent not in page.parents:
            return f'"layout": there is no storyboard {sb_id} in this season'
        more = [o for o in lots(build) if o != lot and sb_id in lays_out(build, o) and not replaced(build, o) and not {(o, lot), (lot, o)} & {
            (a, b) for a in (o, lot) for b in announced(build, a)}]
        if more:
            return f'"layout": {say(more)} {"lays" if len(more) == 1 else "lay"} out {sb_id} too: a film has one layout (a lot that does it again says "replaces")'
        no, by_episode = int(name.get("ep") or 0), P.rules_of((P.read_header(page)[0] or {}).get("format"), root).get("episode_staging")
        if by_episode and only_lays_out(build, lot) and no not in (head.get("episodes") or []):
            return f'"episodes" does not name the episode of {sb_id}: "episodes": [{no}] (every storyboard of the season waits for a lot without it)'
    return ""


def wrong(build, lot):
    """What is wrong with what an order says of other lots and of films, or "": every entry of "replaces" names a lot that was
    ordered, or a thing of its order; every entry of "layout" a storyboard of the season (films_wrong)."""
    build = Path(build)
    said, home = header(build, lot).get("replaces"), build.parent.name
    films = films_wrong(build, lot)
    if films:
        return films
    if said is None:
        return ""
    if not isinstance(said, list):
        return '"replaces" is a list of what this lot draws again: whole lots ("<lot>"), or single things of one ("<lot>/<thing>")'
    for entry in said:
        why = names_no_lot(entry, lot, home, build.parents[2])
        if why:
            return f'"replaces": {why}'
    return ""


def names_no_lot(entry, new, season, root):
    """Why a name on the list of what lot `new` of a season replaces is none, or ""."""
    if str(entry).startswith("<"):
        return "the template's words still stand there: name what this lot draws again, or take the line out"
    s = split(entry, season)
    if s is None:
        return f'"{entry}" names a lot as <lot>, <lot>/<thing>, or with an earlier season in front: <season>/<lot>/<thing>'
    old = build_of(s[0], root)
    if (s[0], s[1]) == (season, new):
        return f'"{entry}" is the lot itself'
    if not (old / f"order-{s[1]}.md").is_file():
        return f'"{entry}" names lot {s[1]}, and there is no build order of a lot {s[1]} (content/{s[0]}/build/order-{s[1]}.md)'
    if s[2] and s[2] not in things(old, s[1]):
        return f'"{entry}": the order of lot {s[1]} has no {s[2]} (it has: {", ".join(things(old, s[1])) or "nothing"})'
    return ""


# ---------- the meeting: do the lots of a season fit together? ----------
MEETING = "meeting.md"
MEETING_COLS = ["#", "Where", "What is seen", "Goes back to", "State"]
SHEETS, SHEET_COLS = "The sheets", ["Sheet", "What stands on it"]
HANDED = "handed-in.json"                # beside a lot's sheets: when its files first came into the kit, and last (desk.py)
HAND_INS = "hand-ins.jsonl"              # in the build folder: every hand-in of every lot, in order: {"at", "lot", "files", "was", "rig_sha1"} (desk.py)
SHARED = {"brand.js"}                    # the list of the kit's files: nearly every hand-in adds a name to it
OTHERS = ("director", "producer")        # who else a row can go back to: the staging, the order


def handed_in(build, lot):
    """What desk.py wrote down of a lot's hand-ins: {"first", "last" (times), "files", "rig_sha1"}, or {}."""
    f = Path(build) / lot / HANDED
    try:
        got = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except json.JSONDecodeError:
        got = {}
    return got if isinstance(got, dict) else {}


def since(build, state, now):
    """The hand-ins between a state of the kit and the one it has now (two hashes: kitlib.rig_sha1), oldest first. None: they are not
    the whole way (somebody wrote into the kit's folder without a desk, or the state is no state the kit ever had: a desk's)."""
    f, way = Path(build) / HAND_INS, []
    for r in reversed([json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()] if f.is_file() else []):
        if now == state or r["rig_sha1"] != now:
            break
        way, now = [r, *way], r["was"]
    return way if now == state else None


def too_old(build, lot, state, now):
    """Why what was measured of a lot in this state of the kit no longer holds in the one it has now, or "". It holds as long as the
    files are the same that this lot has made: with many lots at work somebody hands in every few minutes, and a pass that wanted
    the newest state for all three reports could be given to nobody."""
    way, own = since(build, state, now), set(handed_in(build, lot).get("files") or []) - SHARED
    if way is None:
        return f"the kit changed after the check ({state}; now {now})"
    return next((f"lot {r['lot']} handed in {', '.join(sorted(own & set(r['files'])) or r['files'])} at {r['at'][11:16]}, after the check" for r in way
                 if r["lot"] == lot or own & set(r["files"])), "")


def other_marks(build, lot, mark, now):
    """One line for each report of a lot that no longer holds. mark: the state this check measured; now: the one the kit has."""
    out = []
    for name in ("check", "handles", "hero"):
        f = Path(build) / f"{name}-{lot}.json"
        try:
            was = json.loads(f.read_text(encoding="utf-8")).get("rig_sha1") if f.is_file() else None
        except ValueError:
            continue
        why = was and was != mark and too_old(build, lot, was, now)
        if why:
            out.append(f"next: {f.name} is of an older state of the kit: {why}. Run that check again too")
    return out


def unshown(build, lot, rows, where):
    """Why the table "The sheets" does not show this lot, or "": each of its things and views (its order's "elements", "helpers" and
    "views"; a lot that names none: the lot itself) stands by its ID in the row of a sheet that is there, and that was drawn after the
    lot's files had come into the kit. So a later round of a lot, with new things in its order, is asked for them again."""
    head = header(build, lot)
    mine = list(dict.fromkeys(things(build, lot) + [str(v) for v in head.get("views") or [] if isinstance(v, str)])) or [lot]
    on = {name: [r["Sheet"].strip().strip("`") for r in rows if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", r["What stands on it"])] for name in mine}
    lost = [name for name, sheets in on.items() if not sheets]
    if lost:
        return f'{where}: {", ".join(lost)} of this lot {"stands" if len(lost) == 1 else "stand"} on no sheet (the table "{SHEETS}": {" | ".join(SHEET_COLS)}, each thing and view by its ID)'
    first = str(handed_in(build, lot).get("first") or "")
    for sheet in dict.fromkeys(s for sheets in on.values() for s in sheets):
        f = next((p for p in (build / sheet, build.parents[2] / sheet) if sheet and p.is_file()), None)
        if f is None:
            return f"{where}: the sheet {sheet or '(no name)'} is not there"
        drawn = datetime.datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec="seconds")
        if first and drawn < first:
            return f"{where}: the sheet {sheet} was drawn at {drawn}, and this lot's files first came into the kit at {first} (desk.py): it cannot show them"
    return ""


def not_met(build, lot):
    """Why a lot that draws may not pass yet, because the lots of its season have not met; or None. The scene kit's builder
    lays them out together while the others are still at work (VP6, its first job; video-production.md §5a, step 5), and the
    page <season>/build/meeting.md says which lots stand on those sheets, what of them each sheet shows, and what goes back to
    whom. Nothing is asked of a season without a scene-kit lot, nor of the scene kit itself, nor of a new character's own first
    lot, `hero`, which is built alone, before the other orders are written (lots
    that never stood side by side fit by chance)."""
    build = Path(build)
    if (P.read_header(build.parent / "staging.md")[0] or {}).get("kit_lot") is not True or lot == "hero" or scene_kit(build / f"order-{lot}.md"):
        return None
    page = build / MEETING
    where = f"content/{build.parent.name}/build/{MEETING}"
    if not page.is_file():
        at_work = [k for k in scene_kits(build) if R.state(build / f"report-{k}.md", P.BUILD_APPROVE) != "pass"]
        who = (f"the builder of the scene kit ({say(at_work)}) lays them out together first" if at_work else
               "the builder of the scene kit lays them out together first, and no lot of this season makes a scene kit now (VP4 orders one)")
        return (f"the lots of this season have not met: {who}, on the real places, in the real light ({where}; plan/production/video-production.md §5a, step 5)")
    h, problem = P.read_header(page)
    if problem or h.get("type") != "meeting" or not isinstance(h.get("lots"), list):
        return f'{where}: ' + (problem or 'its header says "type": "meeting" and "lots": [the lots whose parts stand on the sheets]')
    if lot not in h["lots"]:
        return f"{where} shows {say(h['lots']) if h['lots'] else 'no lot'}, and not this one: its things have to stand on the sheets before the pass"
    try:
        sheets, rows = H.table(page, SHEETS, strict=True), H.table(page, "What does not fit", strict=True)
    except ValueError as e:
        return f"{where}: {str(e).split(': ', 1)[-1]}"
    for name, cols, got in ((SHEETS, SHEET_COLS, sheets), ("What does not fit", MEETING_COLS, rows)):
        if got and [c for c in cols if c not in got[0]]:
            return f'{where}: the table "{name}" has the columns {" | ".join(cols)}'
    unseen = unshown(build, lot, sheets, where)
    if unseen:
        return unseen
    to = {r["#"]: re.split(r"[\s,;`]+", r["Goes back to"]) for r in rows}
    known = {*lots(build), *OTHERS}
    nobody = [f'{r["#"]} ("{r["Goes back to"].strip()}")' for r in rows if not known & set(to[r["#"]])]
    if nobody:
        return f"{where}: {', '.join(nobody)} {'goes' if len(nobody) == 1 else 'go'} back to nobody: name the lot by its ID (order-<lot>.md), or {' or '.join(f'`{o}`' for o in OTHERS)}"
    mine = [r for r in rows if lot in to[r["#"]] and not re.match(r"(mended|stays\s*:\s*\S)", r["State"].strip(), re.I)]
    if mine:
        return f"{where}: {', '.join(r['#'] for r in mine)} {'goes' if len(mine) == 1 else 'go'} back to this lot and {'is' if len(mine) == 1 else 'are'} open (mended, or \"stays: <why>\")"
    return None


# ---------- what a lot is ----------
def scene_kits(build):
    """The lots that make a season's scene kit (VP6), in their names' order: every one that nothing replaces, built or not. The one
    answer to "has the scene kit its order?": a file of the name order-kit.md is none, when its lot was replaced."""
    return [lot for lot in lots(build) if (lot == "kit" or scene_kit(Path(build) / f"order-{lot}.md")) and not replaced(build, lot)]


def scene_kit(order):
    """True for the build order of a season's scene kit (VP6), whatever its lot is called: its section "The scene kit" names a
    helper to build. (Any other order leaves the section out, or leaves the template's row as it is.)"""
    inside, body = False, []
    for line in Path(order).read_text(encoding="utf-8").split("\n") if Path(order).is_file() else []:
        if line.startswith("#"):
            inside = "the scene kit" in line.lower()
        elif inside:
            body.append(line)
    named = [next((v.strip() for k, v in r.items() if k != "#"), "") for _, rows in SL.tables_in(body) for r in rows]        # its first column
    return any(n and not n.startswith("<") for n in named)
