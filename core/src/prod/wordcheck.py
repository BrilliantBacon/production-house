#!/usr/bin/env python3
"""wordcheck.py: which words of a film's calls do nothing in any of its pictures? (functions VP6 build_scene_kit and VP17 animate_scene;
plan/production/video-production.md §5b, steps 2a and 4).

usage: python3 src/prod/wordcheck.py <content_id> [--workers 12]

Why: a drawing takes any word. A word that this view does not know, one that is spelled otherwise, one that stands a bracket too far
out and goes to the thing and not to him, a place [x, y] that was spread into the words: each is taken without a sound, and the
picture simply lacks what was asked for. No other check sees what is not there, and the one who wrote it reads the word and sees the thing.

The film's scene is asked, without painting (render.mjs --words, src/anim/src/words.js): every word that the film itself gives to a
function of the kit is left out, and given another value, in three pictures of each shot and then in six more. A picture that
stays the same to the last line says that the word does nothing in it. What a view knows is asked view by view: a word that is good in
one view may be nothing in another.

Lines, one for each call with words that changed no picture at all:
    ERROR word    a number as a word: a list was spread into the call ({ ...[x, y] }), and what was meant never arrived. It is mended
    NOTHING word  the words with their values, the function and the texts beside them, the shots, the lines they are written in; and where a word
                  of that name does something in this film: in another view or pose of the same function, or in another one, to which it
                  should perhaps have gone
    INFO word     the ones that are only 0, false, null or undefined: they ask for something to be left out. Look at the thing they name.
                  And the clock (`t`) given to a thing that needs none here: nothing is missing
Each NOTHING is answered by a look at its picture: what the word asks for is there all the same (the word says nothing: take it out),
or it is missing (say it as this view has it, or in the right bracket; the kit's handles name each view's words).
What it does not see: a word of a table that the kit reads once, when it is loaded; a word that a helper of the film takes and does not hand on.

It writes <piece>/checks/words.json (it names the scene and the kit it asked), and prints JSON last: {"errors": n, "asked": n,
"nothing": n, "zero": n}. Exit 1 when a number is a word, or when it cannot ask. About five minutes for a film of four.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import renderlib as RL                   # noqa: E402
import renderrec as RR                   # noqa: E402

CLOCK = "t"                                                       # the engine's word for the second: handed over by habit
FIRST, MORE = (.12, .5, .88), (.02, .25, .37, .63, .75, .98)       # where in a shot it asks: every word first, then only what is left
REPORT = "words.json"


def pictures(shots, fps, parts):
    """The numbers of the pictures at these parts of each shot, as render.mjs takes them (#picture)."""
    out = []
    for r in shots:
        a, b = float(r["start"]), float(r["end"])
        out += [min(max(round(a * fps), round(b * fps) - 1), max(round(a * fps), round((a + (b - a) * k) * fps))) for k in parts]
    return ",".join(f"#{n}" for n in dict.fromkeys(out))


def name_of(q):
    """The word itself, of its way: "2.him.look.flour" → flour, "2.oars[].deep" → deep."""
    return q["way"].split(".")[-1].replace("[]", "")


def written(pdir, place, name):
    """The line of the film the word is written in, "seg-1.js:109": of the lines on the way to the call, the first that has it."""
    said = re.compile(r"\.\.\." if name.isdigit() else rf"(?<![\w$.]){re.escape(name)}\s*(?::|[,}}])")
    lines = [tuple(x.split(":")[:2]) for x in place.split(" < ")]
    for f, no in lines[::-1] if name.isdigit() else lines:
        text = (Path(pdir) / f).read_text(encoding="utf-8").splitlines() if (Path(pdir) / f).is_file() else []
        if 0 < int(no) <= len(text) and said.search(text[int(no) - 1]):
            return f"{f}:{no}"
    return ":".join(lines[-1])


def rows_of(got, shots, pdir):
    """The words that changed nothing, as the report has them: a list spread into a call as one row, then the ones with a value, then the zeros;
    the words of one call in one row."""
    rows, known = {}, got.get("known") or {}
    for q in got["nothing"]:
        name = name_of(q)
        number, way = name.isdigit(), q["way"].split(".", 1)[1] if "." in q["way"] else q["way"]
        kind = "number" if number else "zero" if q["zero"] or name == CLOCK else "word"
        word = (way.rsplit(".", 1)[0] + ".…" if "." in way else "…") if number else way
        r = rows.setdefault((kind, q["fn"], word), {"kind": kind, "fn": q["fn"], "word": word, "values": [], "known": known.get(name, []), "beside": [], "shots": [], "lines": [], "seconds": []})
        r["values"] += [q["value"]] if q["value"] not in r["values"] else []
        r["beside"] += [q["beside"]] if q["beside"] and q["beside"] not in r["beside"] else []
        for t, place in q["at"]:
            shot = next((s["id"] for s in shots if float(s["start"]) - 1e-6 <= t < float(s["end"]) - 1e-6), "-")
            line = written(pdir, place, name)
            r["shots"] += [shot] if shot not in r["shots"] else []
            r["lines"] += [line] if line not in r["lines"] else []
            r["seconds"] += [t] if t not in r["seconds"] else []
    calls = {}
    for r in sorted(rows.values(), key=lambda r: (("number", "word", "zero").index(r["kind"]), min(r["seconds"]), r["fn"], r["word"])):
        word = {k: r.pop(k) for k in ("word", "values", "known")}
        calls.setdefault((r["kind"], r["fn"], *r["shots"], *r["lines"]), {**r, "words": []})["words"].append(word)
    return list(calls.values())


def said(r):
    """A row in words."""
    where = f"shot{'s' if len(r['shots']) > 1 else ''} {', '.join(r['shots'][:6])}{' …' if len(r['shots']) > 6 else ''}, {', '.join(r['lines'][:3])}{' …' if len(r['lines']) > 3 else ''}"
    beside = f" ({' or '.join(r['beside'][:3])}{' …' if len(r['beside']) > 3 else ''})" if r["beside"] else ""
    values = [", ".join(v[:60] for v in w["values"][:3]) + (" …" if len(w["values"]) > 3 else "") for w in r["words"]]
    if r["kind"] == "number":
        part = " and ".join(w["word"].rsplit(".", 1)[0] if "." in w["word"] else "the words" for w in r["words"])
        return f"{where}: the numbers {', '.join(values)} stand as words in {part} of {r['fn']}{beside}: a list was spread into the call, and what it was for never arrived (name: list, not ...list)"
    many, known = len(r["words"]) > 1, []
    for w in r["words"]:
        there = [f"another view or pose of {f}" if f == r["fn"] else f for f in sorted(w["known"], key=lambda f: f != r["fn"])[:3]]
        known += [f"{w['word'].split('.')[-1] if many else 'it'} does something in {', '.join(there)}"] if there else []
    words = [f"`{w['word']}: {v}`" for w, v in zip(r["words"], values)]
    return (f"{where}: {', '.join(words[:5])}{f' and {len(words) - 5} more' if len(words) > 5 else ''} given to {r['fn']}{beside} change{'' if many else 's'} no picture"
            + (f"; {'; '.join(known[:3])}" if known else ""))


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--workers", type=int, default=RL.WORKERS["words"])
    a = ap.parse_args(argv)
    from cuecheck import storyboard_of

    def stop(msg):
        print(f"ERROR word - {msg}")
        print(json.dumps({"errors": 1, "asked": 0}))
        return 1
    pdir = P.id_path(a.piece, root)
    if pdir is None or not (Path(pdir) / "piece.md").is_file():
        return stop(P.no_piece(a.piece, root))
    pdir = Path(pdir)
    sb, problem = storyboard_of(pdir, root)
    if problem:
        return stop(problem)
    head, problem = P.read_header(pdir / "piece.md")
    shots = [r for r in H.table(sb, "Timing sheet", strict=True) if r["track"] == "shot"]
    if problem or not shots:
        return stop(problem or "the storyboard's timing sheet has no shot")
    fps, now = float((head.get("render") or {}).get("fps") or 24), RR.now(pdir, root)
    code, lines = RL.run_render([f"--piece={pdir.name}", f"--words={pictures(shots, fps, FIRST)}", f"--more={pictures(shots, fps, MORE)}", f"--workers={a.workers}"])
    got = next((json.loads(x[6:]) for x in lines if x.startswith("WORDS ")), None)
    if code or got is None:
        return stop("the scene could not be asked: " + RL.why(lines)[0])
    rows = rows_of(got, shots, pdir)
    count = {k: sum(len(r["words"]) for r in rows if r["kind"] == k) for k in ("number", "word", "zero")}
    for r in rows:
        print(f"{dict(number='ERROR', word='NOTHING', zero='INFO')[r['kind']]} word {said(r)}")
    print(f"OK word {got['asked']} words of the film's calls in {got['pictures']} pictures, {got['seconds']} s: {got['asked'] - len(got['nothing'])} do something; "
          f"{P.plural(count['number'], 'list')} spread into a call, {P.plural(count['word'], 'word')} without an effect, {count['zero']} that are only zero or the clock; {P.plural(len(rows), 'line')} to look at")
    (pdir / "checks").mkdir(exist_ok=True)
    (pdir / "checks" / REPORT).write_text(json.dumps({"check": "words", "piece": pdir.name, "scene_sha1": P.scene_sha1(pdir), "rig_sha1": now["rig_sha1"], "errors": count["number"], "asked": got["asked"],
                                                      "pictures": got["pictures"], "rows": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"errors": count["number"], "asked": got["asked"], "nothing": count["word"], "zero": count["zero"]}))
    return 1 if count["number"] else 0


if __name__ == "__main__":
    sys.exit(main())
