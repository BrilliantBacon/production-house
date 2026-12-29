#!/usr/bin/env python3
"""asked.py: what do a season's storyboards ask of the scene kit? (function VP4 plan_build, when several films share one)

usage: python3 src/prod/asked.py <season_id> [--episodes 2,3] [--all]

Why: when several storyboards are written side by side while their season is built, each names new cameras and ways. Which of
them do two films share, and which name stands for two different pictures? In the kit a name is one picture.

Input: the newest storyboard of each episode (its shot lines, "## 3. Shots"), and the kit as it is now. A name is a function and the
words in quotes it is given: aCam 'near' 'door'. Every call is run without a picture (drycall.py): does the kit take it?
What it says:
    SHARED  a new name that two or more films use: the scene kit builds it. Under it each film's shots with what the line says of it.
            READ THEM SIDE BY SIDE: is it one picture? If not, one of the two gets another name before anybody builds it
    OWN     the new names of one film: they are made by the lot that lays that film out (build-order-template.md, "Who makes what")
    KIT     with --all: the names the kit has, and who uses them
Next: the scene kit's order, and one for each film that is laid out. An INFO line names a page that is not filled yet.

Output: those lines, then JSON: {"errors", "pages", "new", "shared", "own": {episode: n}, "in_kit", "not_run"}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import drycall as DC                     # noqa: E402
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402
import shotcalls as SH                   # noqa: E402

SAYS = 230                               # how much of a line is repeated


def parts(line):
    """A shot line cut at its semicolons; one inside backticks cuts nothing."""
    return [p.strip() for p in re.split(r";(?=(?:[^`]*`[^`]*`)*[^`]*$)", line) if p.strip()]


def short(text):
    text = " ".join(text.split())
    return text if len(text) <= SAYS else text[:SAYS].rsplit(" ", 1)[0] + " …"


def uses(page):
    """[(shot, (function, its words), the whole code in backticks, what the line says of it)] of a storyboard's shot lines."""
    from sbcheck import calls
    text, out = page.read_text(encoding="utf-8"), []
    lines = text.split("\n")
    for shot, (i, *_) in SH.shot_lines(text).items():
        said = parts(lines[i])
        he = next((p for p in said if p.startswith("he: ")), "")
        for part in said:
            for code in SH.SPAN_RE.findall(part):
                for fn, words in calls(f"`{code}`"):
                    if words:
                        out.append((shot, (fn, tuple(words)), code, "; ".join(x for x in (he if he != part else "", part) if x)))
    return out


def lacking(got, fn, words, kit):
    """What is known about one name of a call: True the kit does not have it (its function, or a word it takes), False it has, None it
    could not be run. kit: what the kit's code knows by name (assets.Names)."""
    if fn not in kit.code and fn not in kit.used or got["state"] == "stops":
        return True
    if got["state"] != "runs":
        return None
    return any(name == fn and word in words for name, _, word in got.get("idle") or [])


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("season")
    ap.add_argument("--episodes", default="", metavar="2,3")
    ap.add_argument("--all", action="store_true", help="the names the kit has already too")
    a = ap.parse_args(argv)
    try:
        kit = K.of_season(a.season, root)
    except K.KitError as e:
        print(f"ERROR asked - {e}")
        return 1
    only = {int(n) for n in re.findall(r"\d+", a.episodes)}
    pages = {n: P.storyboards_in(d)[-1][2] for n, d in P.episode_dirs(a.season, root) if (not only or n in only) and P.storyboards_in(d)}
    if not pages:
        print(f"ERROR asked - no storyboard of {a.season}{' in these episodes' if only else ''}: sbdraft.py drafts them")
        return 1
    fmt = P.load_component("format", (P.read_header(next(iter(pages.values())))[0] or {}).get("format"), root)[0]
    import assets as AS
    known, canvas, names, wrong = AS.Names(kit, root), fmt.get("canvas") or [1080, 1920], {}, []           # names: {(function, words): {"lacks", "camera", "at": {episode: [(shot, said)]}}}
    for n, page in pages.items():
        found = uses(page)
        if not found:
            print(f"INFO asked {n}: {P.rel(page, root)} calls nothing of the kit in its shot lines yet")
            continue
        codes, head = list(dict.fromkeys(code for _, _, code, _ in found)), P.read_header(page)[0] or {}
        length = head.get("duration_s") or 10
        ran, why = DC.run(kit, [{"code": c, "names": sorted({f for _, (f, _), code, _ in found if code == c}), "at": [length / 2], "span": [0, length]} for c in codes],
                          canvas, fmt.get("fps") or 24, length, P.moments_of(page)[0], root=root)
        if ran is None:
            wrong.append(f"the calls of episode {n} were not run: {why}")
            ran = [{"state": "unread"}] * len(codes)
        got = dict(zip(codes, ran))
        for shot, name, code, said in found:
            it = names.setdefault(name, {"lacks": [], "camera": False, "at": {}})
            it["lacks"].append(lacking(got[code], *name, known))
            it["camera"] |= bool(got[code].get("camera")) or bool(re.search(r"cam", name[0], re.I))
            it["at"].setdefault(n, []).append((shot, said))
    for why in wrong:
        print(f"WARN asked - {why}")
    new = {k: v for k, v in names.items() if any(x is True for x in v["lacks"])}
    unread = [k for k, v in names.items() if k not in new and all(x is None for x in v["lacks"])]
    order = lambda k: (not names[k]["camera"], k)                                                         # noqa: E731    cameras first
    say = lambda k: f"{k[0]} " + " ".join(f"'{w}'" for w in k[1])                                         # noqa: E731
    shared = sorted((k for k, v in new.items() if len(v["at"]) > 1), key=order)
    for k in shared:
        at = new[k]["at"]
        print(f"SHARED asked {say(k)}: episodes {', '.join(map(str, at))}: is it one picture?")
        for n, rows in at.items():
            for words in dict.fromkeys(said for _, said in rows):
                print(f"    {n} {', '.join(dict.fromkeys(s for s, said in rows if said == words))}: {short(words)}")
    own = {}
    for k in sorted((k for k in new if k not in shared), key=order):
        (n, rows), = new[k]["at"].items()
        own.setdefault(n, []).append(f"{say(k)} ({', '.join(dict.fromkeys(s for s, _ in rows))})")
    for n in sorted(own):
        print(f"OWN asked {n}: {P.plural(len(own[n]), 'new name')}: " + "; ".join(own[n]))
    had = sorted((k for k in names if k not in new and k not in unread), key=order)
    for k in had if a.all else []:
        print(f"KIT asked {say(k)}: " + "; ".join(f"{n}: {', '.join(dict.fromkeys(s for s, _ in rows))}" for n, rows in names[k]["at"].items()))
    if unread:
        print("INFO asked -: not run, so nobody can say whether the kit has them: " + "; ".join(map(say, sorted(unread, key=order))))
    print(json.dumps({"errors": 0, "pages": len(pages), "new": len(new), "shared": len(shared), "own": {str(n): len(v) for n, v in sorted(own.items())}, "in_kit": len(had), "not_run": len(unread)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
