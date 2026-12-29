#!/usr/bin/env python3
"""needs.py: the needs list of a storyboard: what every shot asks for, held against the kit, before anybody blocks
(function VP11a list_needs; plan/production/storyboard-long.md §7b).

usage: python3 src/prod/needs.py <storyboard_id | file>
       python3 src/prod/needs.py <storyboard_id | file> --looked B,AK | all       these shots were looked at beside their rows again
       with either: --desk=<season_id>/<lot>     while the lot is open: the kit's code as it is with that lot's desk laid over it (desk.py)

A storyboard may ask for a pose, a camera or a thing the kit does not have. Met by a maker in the middle of a film it costs
stand-ins, and lots that are opened again after the blocking. So the
list is made while it is still paper: somebody draws every shot roughly with the kit as it is, looks, and writes one row
for each thing the storyboard asks. A film that was laid out with its scene kit (layout.py) has the rough picture already:
the list is made on the layout, as soon as it stands, and there it also finds what the kit can do and the layout does not
show:

  content/<season>/<episode>/<episode>-<format>-needs.md, section "The needs":
  | # | Shot | Second | What the storyboard asks | The kit | How, or what to build | Answer |

  The kit:  has      it draws this today: "How" names the call and the values that do it, in backticks: a function of the kit or the
                     engine (`aCartwheel`), an option with its value (`elbowOut: .4`), a word their code looks for (`juggle`); nothing to answer (-)
            unused   (a film that is laid out) the kit can do it and the layout does not: "How" names the call and the values
                     that were tried, in backticks, and what the layout shows now
            near     it draws something like it: "How" says what is wrong
            missing  it has nothing for it
  Answer:   build <lot>: …   it stands in that lot's build order under its number, with its episode (e002 N12): every episode's
                             list begins at N1, and the orders are the season's
            stage: …         the storyboard asks for something the kit can draw instead
            leave: …         a viewer does not see the difference, or the layout's own way is better, and why (stage and leave: a sentence)
            layout: `…`      (unused) what goes into the layout, in backticks: the call or the values (`turn: .6, high: 1`)

The program holds the list whole: every shot has a row, every row its second and what the storyboard asks, no row is of a shot that is
gone, what the kit has is named by a call that is there, every gap has its answer, what is to be built stands in its order, and
what goes into the layout stands in that shot of it (layout.py, lacks). It warns of a shot with fewer rows than it shows beats (an honest
list has about three rows a beat). accept.py asks for it before a storyboard is approved when the format's rules say
so ("needs_list": true in storyboard-<format>.md), until the video's blocking has passed. It cannot tell whether the list is
right: the stills do.
The list knows the words it was made on: the first run keeps a short hash of each shot's line in the list's header ("shots"). When
the words of a shot change after that, its rows are asked for again, by its letter; --looked says that somebody looked. The calls in
backticks and the seconds are not among the words: programs enter and move those (shotcalls.py, sbdraft.py --revision). A list
without the hashes was made before, and is asked for nothing.
A film has one layout that counts (layout.py, find): the newer lot's. When two lots have one and nothing says which, the list
says on which one it was made, in a line above its table: **The layout:** <lot>.
Output: one line per finding, 'ERROR N<n> <row> <message>'; the last line is JSON.
"""
import sys

sys.dont_write_bytecode = True

import hashlib                               # noqa: E402
import json                                  # noqa: E402
import re                                    # noqa: E402
from pathlib import Path                     # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
import assets as AS                          # noqa: E402
import drycall as DC                         # noqa: E402
import header as H                           # noqa: E402
import kitlib as K                           # noqa: E402
import layout as LY                          # noqa: E402
import lots as LO                            # noqa: E402
import prodlib as P                          # noqa: E402
import records as R                          # noqa: E402
import waive as WV                           # noqa: E402

TITLE = "The needs"
COLS = ["#", "shot", "second", "what the storyboard asks", "the kit", "how, or what to build", "answer"]
KIT = ("has", "unused", "near", "missing")
SEEN = .3                                    # seconds: a beat that runs on into the next shot for less than this is not one of its beats
ANSWER_RE = re.compile(r"^(?:build (?P<lot>[a-z][a-z0-9-]*)|(?P<paper>stage|leave|layout)) *: *(?P<why>\S.*)$", re.S)


def file_of(sb_path):
    """The list of a storyboard: <episode>-<format>-needs.md beside it (one per episode and format, whatever the storyboard's number)."""
    sb_path = Path(sb_path)
    return sb_path.with_name(re.sub(r"-sb[0-9]+$", "", sb_path.stem) + "-needs.md")


def blocked(sb_path):
    """True when a video made from this storyboard has passed its blocking once. A page that was drafted again for a new revision of
    the script (sbdraft.py --revision) is another page: what was blocked from the one before it does not count."""
    sb_path = Path(sb_path)
    mine = [r for r in R.load(sb_path) if r.get("output") == P.rel(sb_path)]
    again = max((i for i, r in enumerate(mine) if r.get("function") == P.SB_REDRAFT), default=0)
    before = {r.get("hash") for r in mine[:again]}                              # the page as it was approved until then
    for _, _, d in P.pieces_in(sb_path.parent):
        h, _ = P.read_header(d / "piece.md") if (d / "piece.md").is_file() else (None, None)
        if (h or {}).get("storyboard") == sb_path.stem and any(
                r.get("function") == "VP16 approve_blocking" and r.get("verdict") == "pass" for r in R.load(d / "checks")):
            try:
                of = json.loads((d / "checks" / "blocking.json").read_text(encoding="utf-8")).get("storyboard_sha1")
            except (OSError, ValueError):
                of = None
            if of not in before:
                return True
    return False


def asked(sb_path):
    """True when the storyboard's format wants the list (its rules page's header, "needs_list") and no video made from this
    page has passed the blocking yet: the list serves the blocking. A ruling written on the page after it asks for no list:
    else an approval for one ruling would cost a new list of every shot."""
    m = re.search(r"-([a-z][a-z0-9]*)-sb[0-9]+$", Path(sb_path).stem)
    return bool(m) and P.rules_of(m.group(1)).get("needs_list") is True and not blocked(sb_path)


def told(sb_path):
    """The lot on whose layout the list was made, when the page says it ("**The layout:** <lot>", above the table), or ""."""
    f = file_of(sb_path) if sb_path else None
    said = re.search(r"(?m)^\W*The layout:\W*([a-z][a-z0-9-]*)", f.read_text(encoding="utf-8")) if f and f.is_file() else None
    return said.group(1) if said else ""


def words_of(sb_path):
    """{shot: a short hash of the words of its line in the section "Shots"}, without what programs change in it: a call, the note that
    it was asked for, a call added behind the line (shotcalls.py), and the seconds (redraft.py)."""
    from shotcalls import ASKED_RE, shot_lines
    page, out = Path(sb_path).read_text(encoding="utf-8"), {}
    lines = page.split("\n")
    for shot, (i, _, _) in shot_lines(page).items():
        text = re.sub(r"^\W*[A-Z]{1,2}\W+[\d.]+\s*[–-]\s*[\d.]+", "", lines[i])
        text = ASKED_RE.sub("", re.sub(r"\.? Also: `[^\n]*`\.$", "", text))
        text = re.sub(r"\d+\.\d+", "", re.sub(r"`[^`]*`", "", text))
        out[shot] = hashlib.sha1(" ".join(re.findall(r"\w+", text.lower())).encode("utf-8")).hexdigest()[:8]
    return out


def kept_words(sb_path):
    """{shot: hash} as the list's header has them: the words of the lines its rows were made on. {} for a list without them."""
    head, problem = P.read_header(file_of(sb_path))
    shots = None if problem else head.get("shots")
    return shots if isinstance(shots, dict) else {}


def keep_words(sb_path, looked=()):
    """Write into the list's header what the words of its shots are now: of those that have rows and stand there without them, and of these
    (looked). -> the letters written."""
    f, now, kept = file_of(sb_path), words_of(sb_path), kept_words(sb_path)
    try:
        rowed = {next((v.strip() for k, v in r.items() if k.lower() == "shot"), "") for r in H.table(f, TITLE, strict=True)}
    except ValueError:
        return []
    new = [s for s in now if s in rowed and (s not in kept or s in looked)]
    if new:
        text, head = f.read_text(encoding="utf-8"), P.read_header(f)[0]
        block = "```json\n" + P.dump_header({**(head or {"type": "needs", "id": Path(sb_path).stem}), "shots": {s: now[s] if s in new else kept[s] for s in now if s in new or s in kept}}) + "\n```"
        title = re.match(r"\s*(?:<!--.*?-->\s*)?#[^\n]*\n", text, re.S)
        at = title.end() if title else 0
        text = re.sub(r"```json\n.*?\n```", lambda m: block, text, count=1, flags=re.S) if head else f"{text[:at]}\n{block}\n{text[at:]}"
        f.write_text(text, encoding="utf-8")
    return new


NAMED = re.compile(r"(?<![A-Za-z0-9])(?:[a-z][a-z0-9]*-s\d+)?e(\d{1,3})(?![A-Za-z0-9])|(?<![A-Za-z0-9])(N\d+)(?![A-Za-z0-9])")


def named(text):
    """{(episode, "N12")}: the needs that a page names, each with the episode of its line (or its row of a table): "e002 N12", "N12 (e002)";
    None: the line names no episode. When a line names several, a number goes with the episode before it; in a line that begins with a number,
    with the one behind it."""
    out = set()
    for line in text.split("\n"):
        said = [(int(m.group(1)) if m.group(1) else None, m.group(2)) for m in NAMED.finditer(line)]
        turned = bool(said) and said[0][0] is None
        now = next((e for e, _ in reversed(said) if e is not None), None) if turned else None
        for ep, n in reversed(said) if turned else said:
            now = ep if ep is not None else now
            out |= {(now, n)} if n else set()
    return out


def not_ordered(order, ep, n, day):
    """"", or why a build order does not hold need n of episode ep. A number without an episode is of the one episode that was open on the
    day of the order (prodlib.whose)."""
    there = named(order.read_text(encoding="utf-8"))
    alone = P.whose(order.parent.parent.name, day, P.ROOT) if (None, n) in there else None
    if (ep, n) in there or alone == ep:
        return ""
    bare = "" if (None, n) not in there else f" (it has {n} without an episode)" if alone is None else f" (it has {n} without an episode: that is episode {alone}'s)"
    return f"{P.rel(order)} does not name e{ep:03d} {n}: what is to be built stands in the order under its number, with its episode{bare}"


def names_of(season):
    """What the season's kit and the engine that draws it know by name (assets.Names): (their calls and tables; what their code calls besides;
    the options it reads and the words it looks for). None when there is no kit, or its code is not read here."""
    try:
        names = AS.Names(K.of_season(season, P.ROOT), K.DESK or P.ROOT)
    except K.KitError:
        return None
    options = {w for code in names.code.values() for w in re.findall(r"\.([A-Za-z_$][\w$]*)", code)}
    return (set(names.code) | names.sounds, names.used, names.all() | options) if names.reads else None


def draws(known, code):
    """True when a piece of code names something that draws: it begins with a call or a table of the kit, or with an option that the kit's code
    reads and its value (`chestOut: 1`), or it is a word that code looks for (`juggle`; one or two letters, `x`, say nothing)."""
    said = re.match(r"""[\s{'"\[(]*([A-Za-z_$][\w$-]*)['"]?\s*([(:]?)""", code)
    if not said:
        return False
    (own, used, words), (word, sign) = known, said.groups()
    return word in own or word in (used if sign == "(" else words) and (sign == ":" or len(word) > 2)


def call_problem(how, known):
    """None, or why "How" of a thing the kit has names nothing that draws it: one piece in backticks that does is enough."""
    said = [c for c in re.findall(r"`([^`]+)`", how) if re.search(r"[A-Za-z_$]", c)]
    if not said:
        return "says the kit has it, and not by which call (in backticks, as the kit's manual has it)"
    if known is None or any(draws(known, c) for c in said):
        return None
    return (f"names {', '.join(f'`{c[:40]}`' for c in said[:3])}: the kit's code has no such name. In backticks stands what draws it: a function of the kit, an option with "
            "its value, or a word that a call takes, as the kit's manual has them")


def thin(sb_path, rows):
    """[(shot, its rows, its beats)]: the shots of a list with fewer rows than the shot shows beats."""
    sheet = H.table(sb_path, "Timing sheet", strict=True)
    beats = [(r["id"], float(r["start"]), float(r["end"])) for r in sheet if r["track"] == "read"]
    out = []
    for r in sheet:
        if r["track"] == "shot":
            a, b, n = float(r["start"]), float(r["end"]), sum(row["shot"] == r["id"] for row in rows)
            shown = [i for i, x, y in beats if min(b, y) - max(a, x) > min(SEEN, (y - x) / 2)]
            out += [(r["id"], n, shown)] if 0 < n < len(shown) else []
    return out


def read(sb_path):
    """([(code, row, message)], {verdict: how many}): what is wrong with a storyboard's needs list, and its counts."""
    bad, counts, _ = whole(sb_path)
    return bad, counts


def whole(sb_path):
    """read(), and the list's rows (their columns in small letters; [] when there is no table to read)."""
    sb_path, f = Path(sb_path), file_of(sb_path)
    counts, films = {k: 0 for k in KIT}, LY.find(sb_path.stem, P.ROOT)
    if not f.is_file():
        rough = f"every shot of the layout ({P.rel(films[0])}) is looked at beside the storyboard's words" if films else "every shot is drawn roughly with the kit as it is"
        return [("N1", "-", f"no needs list of {sb_path.stem} ({P.rel(f)}): before anybody blocks, {rough} and what is missing is listed (storyboard-long.md §7b)")], counts, []
    try:
        rows = H.table(f, TITLE, strict=True)
    except ValueError as e:
        return [("N1", "-", f"{P.rel(f)}: {e}")], counts, []
    if not rows or [c.lower() for c in rows[0]] != COLS:
        return [("N1", "-", f'{P.rel(f)}: the section "{TITLE}" must be a table with the columns {", ".join(COLS)}')], counts, []
    rows = [{k.lower(): v.strip() for k, v in r.items()} for r in rows]
    bad, seen = [], set()
    shots = [r["id"] for r in H.table(sb_path, "Timing sheet", strict=True) if r["track"] == "shot"]
    this = H.parse_id(sb_path.stem) or {}
    season, ep = this.get("series", "-"), int(this.get("ep") or 0)
    build, known = P.ROOT / "content" / season / "build", names_of(season)
    film = LY.Layout(films[0]) if len(films) == 1 and any(r["the kit"].lower() == "unused" for r in rows) else None
    for r in rows:
        n, kit = r["#"], r["the kit"].lower()
        if not re.fullmatch(r"N[0-9]+", n) or n in seen:
            bad.append(("N2", n or "-", "every row has its own number: N1, N2 …"))
        seen.add(n)
        if r["shot"] not in shots:
            bad.append(("N2", n, f'the storyboard has no shot "{r["shot"]}": the list is of an older storyboard'))
        empty = [f'"{c.capitalize()}"' for c, there in ((COLS[2], r[COLS[2]].strip(" -–—")), (COLS[3], WV.words(r[COLS[3]]))) if not there]
        if empty:
            bad.append(("N2", n, f"{' and '.join(empty)}: nothing stands there. A need is one thing the storyboard's words ask for, at its second: look at the shot beside its words"))
        if kit not in KIT:
            bad.append(("N3", n, f'"the kit" is one of {", ".join(KIT)}, not "{r["the kit"]}"'))
            continue
        counts[kit] += 1
        if kit in ("has", "unused"):
            why = call_problem(r["how, or what to build"], known)
            if why:
                bad.append(("N3", n, why))
        if kit == "has":
            if r["answer"] not in ("", "-"):
                bad.append(("N4", n, f'the kit has it, and there is an answer ("{r["answer"][:60]}"): ' + ('when the picture does not use what the kit has, the word is "unused"; else the answer is -' if films else
                            "the answer is -, and the call or the values go into the shot's line of the storyboard")))
            continue
        if kit == "unused" and not films:
            bad.append(("N3", n, "the film is not laid out, so nothing is unused: the call or the values go into the shot's line of the storyboard, and the word is \"has\""))
            continue
        if r["how, or what to build"] in ("", "-"):
            bad.append(("N3", n, "says there is a gap, and not what it is"))
        m = ANSWER_RE.match(r["answer"])
        if not m:
            bad.append(("N4", n, f'the kit is "{kit}": answer it with "build <lot>: …", "stage: …" or "leave: …"' + (", or \"layout: `<the call or the values>`\"" if kit == "unused" else "")))
        elif m.group("paper") in ("stage", "leave") and not WV.sentence(m.group("why")):
            bad.append(("N4", n, f'"{m.group("paper")}: {m.group("why")[:60]}" is no reason: ' + ("what the storyboard asks instead" if m.group("paper") == "stage" else
                        "why a viewer does not see it, or why the layout's own way is the better one") + f", in a sentence of {WV.WORDS} words at least"))
        elif m.group("paper") == "layout":
            bad += [(c, n, msg) for c, msg in into_layout(kit, r["shot"], m.group("why"), films, film, told(sb_path))]
        elif m.group("lot"):
            order = build / f"order-{m.group('lot')}.md"
            gone = LO.replaced(build, m.group("lot"))
            if not order.is_file():
                bad.append(("N5", n, f"there is no build order of a lot {m.group('lot')} ({P.rel(order)})"))
            elif gone:
                bad.append(("N5", n, f"lot {m.group('lot')} is replaced by {LO.by(gone)}: when the kit draws it now, the row says so (\"has\", with its call, and - for the answer); when it is still to be "
                            "built, it stands in the order of a lot that is still built, and the answer names that one"))
            else:
                why = not_ordered(order, ep, n, LO.header(build, m.group("lot")).get("ordered_at"))
                bad += [("N5", n, why)] if why else []
    kept, now = kept_words(sb_path), words_of(sb_path)
    other = [s for s in dict.fromkeys(shots) if s in kept and s in now and kept[s] != now[s]]
    if other:
        which = f"shot {other[0]} changed since its" if len(other) == 1 else f"the shots {', '.join(other)} changed since their"
        bad.append(("N7", "-", f"the words of {which} needs were listed: look at {'it' if len(other) == 1 else 'each'} beside its rows again, mend them, and then say so: "
                    f"python3 src/prod/needs.py {sb_path.stem} --looked {','.join(other)}"))
    gone = [s for s in dict.fromkeys(shots) if s not in {r["shot"] for r in rows}]
    if gone:
        bad.append(("N2", "-", f"{len(gone)} shots have no row: {', '.join(gone)}"))
    return bad, counts, rows


def into_layout(kit, shot, why, films, film, lot=""):
    """[(code, message)]: what is wrong with an answer "layout: …": the layout has it when its shot has the call or the values."""
    if kit != "unused":
        return [("N4", f'the kit is "{kit}": the layout cannot use what the kit does not have; when the kit can do it with other values, the word is "unused"')]
    said = re.findall(r"`([^`]+)`", why)
    if not said:
        return [("N4", "says what goes into the layout in backticks, the call or the values (`turn: .6, high: 1`): so a program sees when it is in")]
    if film is None or film.bad:
        return [("N6", "more than one layout counts: " + ", ".join(P.rel(f) for f in films) + (f" (the list says {lot}: that lot has none of this film)" if lot else "")
                 + ": " + LY.ONCE.replace("the film's needs list says", "this list says") if film is None else f"the layout does not read ({film.bad[0]}): python3 src/prod/layout.py")]
    if shot not in {s[0] for s in film.shots}:
        return [("N6", f"{P.rel(film.path)} has no shot {shot}")]
    lost = [w for code in said for w in LY.lacks(film, shot, code)]
    return [("N6", f"shot {shot} of the layout has no {', no '.join(lost)}: the builder takes it in ({P.rel(film.path)}); when it is done another way, the answer names that way")] if lost else []


def main(argv=None):
    argv, looked = list(sys.argv[1:] if argv is None else argv), None
    desk = DC.desk_in(argv)
    if "--looked" in argv[1:]:
        i = argv.index("--looked")
        looked = argv[i + 1] if len(argv) > i + 1 else ""
        del argv[i:i + 2]
    if len(argv) != 1 or argv[0].startswith("-") or looked == "":
        print(__doc__.strip())
        return 0 if argv in (["-h"], ["--help"]) else 2
    sb = P.id_path(argv[0]) if not argv[0].endswith(".md") else Path(argv[0])
    if sb is None or not Path(sb).is_file():
        print(f"ERROR N1 - no storyboard {argv[0]}")
        print(json.dumps({"errors": 1}))
        return 1
    why = DC.sit(desk) if desk is not None else ""
    if why:
        print(f"ERROR N1 - {why}")
        print(json.dumps({"errors": 1}))
        return 1
    if not asked(sb) and not file_of(sb).is_file():
        print(f"INFO N1 - no needs list is asked of {Path(sb).stem} (its format asks for none, or its video has passed its blocking)")
        print(json.dumps({"errors": 0, "needs": 0}))
        return 0
    unknown = []
    if asked(sb) and file_of(sb).is_file():
        now = words_of(sb)
        letters = list(now) if looked == "all" else [s.strip() for s in (looked or "").split(",") if s.strip()]
        unknown = [s for s in letters if s not in now]
        new = keep_words(sb, set(letters))
        if new:
            print(f"INFO N7 - the words of {P.plural(len(new), 'shot')} ({', '.join(new) if len(new) < 9 else 'every shot' if len(new) == len(now) else ', '.join(new[:8]) + ' …'}) are kept in "
                  f"the list's header: when they change, the rows are asked for again")
    bad, counts, rows = whole(sb)
    bad = [("N7", "-", f"the storyboard has no shot line {', '.join(unknown)}")] * bool(unknown) + bad
    for code, row, msg in bad:
        print(f"ERROR {code} {row} {msg}")
    for shot, n, beats in thin(sb, rows):
        print(f"WARN N8 - shot {shot} has {P.plural(n, 'row')} and shows {len(beats)} beats ({beats[0]}{' to ' if len(beats) > 2 else ', '}{beats[-1]}): every beat asks for something. Look at the shot beside its words again")
    print(json.dumps({"errors": len(bad), "needs": sum(counts.values()), **counts}))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
