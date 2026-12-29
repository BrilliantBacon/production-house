#!/usr/bin/env python3
"""seecheck.py: can one SEE the main character in the finished picture, in every shot, and the others and what must be seen?
(functions VP16 approve_blocking and VP24a review_film; plan/production/review-recipe.md, step 3).

usage: python3 src/prod/seecheck.py <content_id> [--at 12.5,#300] [--workers 6]

Why: the probe measures bodies and leaves rain, light and weather out on purpose. So every claim about him can hold while a cactus
stands in front of his face, or while he is half as tall as the staging sheet asks. This one asks the picture itself.

For each shot of the storyboard, in the middle of its longest beat (or at the times of --at), the scene is drawn as in the film,
and he is drawn alone beside it (src/anim/src/seen.js):
    how large he is     against the staging sheet's table "The season's sizes": the first number of a framing's cell (with those in
                        the brackets behind it: the same size in another pose), and a number of its own for the beats it names:
                        "about 240 px (sitting: 200); 160 where the whole place is the story (2: 12)" is 160 in beat 12 of episode 2 only
    his face            what another body hides of it, and how much of it has something thin across it that is not his own paint
    his outline         how much of it stands off the ground behind it (another colour just outside than just inside)
    the light           how far light and weather move his colours: only told
And in the same way, without --at (a claim measures a body too: grey hippos in a grey river hold theirs, and so does a ferry
as small as a pinhead):
    what a claim wants "seen" or "whole" (the storyboard's table "Must be seen"), at the claim's second: its size and its outline
    the cast's other characters, in the middle of each shot: their outline
Lines: SMALL (under 4 fifths of the sheet's size), COVERED (6 of 100 of his face or more under rain, drops or lines, or 15 behind
a body), MELTS (less than 3 quarters of his outline stands off, or less than half of one side; of a claimed thing less than half
of it, of another character less than 3 tenths), TINY (a claimed thing under 1 fortieth of the picture's long side: a few points on
a phone), OK (one line for all of them). Each of the first four is a question to the reviewer, not a fault: he may hide, a storm may
cover him, and what melts may be meant to. It is answered in the review (review.py), or by the director at the blocking. Written:
<piece>/checks/seen.json (it names the scene it looked at; with --at, seen-part.json: the review reads the look at every shot only).

Output: those lines, then JSON: {"errors": n, "looked": n, "small": n, "covered": n, "melts": n, "tiny": n}. Exit 1 only when it cannot look.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import claims as C                       # noqa: E402
import header as H                       # noqa: E402
import herocheck as HC                   # noqa: E402
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402
import renderlib as RL                   # noqa: E402
import screening as SC                   # noqa: E402

SMALL, OVER, HIDDEN, STANDS, SIDE = .8, .06, .15, .75, .5
TINY, CLAIMED, OTHERS = .025, .5, .3     # of the picture's long side; of the outline of a thing that a claim names, and of another character
NUMBER = re.compile(r"[0-9][0-9,]*")
ADDRESS = re.compile(r"\(\s*([0-9]+)\s*:\s*([0-9][0-9\s,–-]*)\)")                  # (2: 12, 14–15): the episode, its beats


def middles(sb):
    """[(second, shot, framing or None)] of the story's shots: each at the middle of its longest beat."""
    rows = H.table(sb, "Timing sheet", strict=True)
    beats = [(float(r["start"]), float(r["end"])) for r in rows if r["track"] == "read"]
    end = max((b for _, b in beats), default=float("inf"))
    out = []
    for r in rows:
        if r["track"] != "shot":
            continue
        a, b, m = float(r["start"]), min(float(r["end"]), end), SC.FRAMING.match(r["what"])
        if b - a < .05:
            continue
        inside = [(min(y, b) - max(x, a), (max(x, a) + min(y, b)) / 2) for x, y in beats if x < b and y > a]
        out.append((round(max(inside)[1] if inside else (a + b) / 2, 2), r["id"], m.group(1) if m else None))
    return out


def in_px(text):
    return [n for n in (int(n.replace(",", "")) for n in NUMBER.findall(ADDRESS.sub("", text))) if n >= 40]


def asked_sizes(staging):
    """{framing: (px, the cell's words, {(episode, beat): px})}: how tall the staging sheet wants him in it, and the beats it gives
    another size: the table whose first two columns are "Framing" and "How big …" (staging-template.md, "The season's sizes").
    {} when the sheet has none. (A size meant for one beat of one episode counts there alone.)"""
    out, inside = {}, False
    try:
        lines = Path(staging).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(cells) >= 2 and cells[0].lower() == "framing" and cells[1].lower().startswith("how big"):
            inside = True
        elif not cells:
            inside = False
        elif inside:
            name = re.search(r"`([a-z][a-z0-9_-]*)`", cells[0]) or re.match(r"([a-z][a-z0-9_-]*)", cells[0])
            parts = re.split(r";|\.\s", cells[1]) if "px" in cells[1] else []
            main = next((in_px(x) for x in parts if in_px(x) and not ADDRESS.search(x)), None)
            if name and main:
                own = {(int(m[1]), int(b)): in_px(x)[0] for x in parts if in_px(x) for m in ADDRESS.finditer(x) for b in beats_of(m[2])}
                out[name.group(1)] = (min(main), re.sub(r"\s+", " ", cells[1].replace("**", "")), own)
    return out


def beats_of(words):
    """"38, 40–42" -> [38, 40, 41, 42]"""
    out = []
    for x in words.split(","):
        ends = [int(n) for n in re.findall(r"[0-9]+", x)]
        out += range(ends[0], ends[-1] + 1) if ends else []
    return out


def size_at(sizes, framing, episode, beat):
    """(px, the sheet's words) for him in this framing at this beat of this episode, or None."""
    got = sizes.get(framing)
    return (got[2].get((episode, beat), got[0]), got[1]) if got else None


def beat_at(rows, t):
    """The number of the beat that is on at this second (R38 -> 38), or None."""
    row = next((r["id"] for r in rows if r["track"] == "read" and float(r["start"]) - 1e-6 <= t < float(r["end"])), "")
    return int(row[1:]) if re.fullmatch(r"R[0-9]+", row) else None


def judged(q, asked):
    """[(word, what a reader needs to know)] of one look."""
    out, face, line = [], q.get("face"), q.get("outline")
    if asked and q["tall"] < SMALL * asked[0] and not q["edge"]:
        out.append(("SMALL", f"he is {q['tall']} px tall, asked for here: {asked[0]}; the staging sheet: {asked[1]}"))
    if face and (face["over"] >= OVER or face["hidden"] >= HIDDEN):
        out.append(("COVERED", f"{round(100 * face['over'])} of 100 of his face has something across it, {round(100 * face['hidden'])} is behind another body"))
    if line and (line["share"] < STANDS or min(line["sides"].values(), default=1) < SIDE):
        weak = min(line["sides"], key=line["sides"].get) if line["sides"] else "-"
        out.append(("MELTS", f"{round(100 * line['share'])} of 100 of his outline stands off the ground (his {weak} side: {round(100 * line['sides'].get(weak, 0))}); the middle distance of the two colours is {line['off']}"))
    return out


def to_ask(sb, shots, him, others):
    """[(second, shot, who, the claim or None, whether its outline counts)]: what a claim wants seen, and the cast's others in the middle of every shot. A part of
    a figure (a hand) lies on its own body: only its size is asked."""
    rows = H.table(sb, "Timing sheet", strict=True)
    reads = {r["id"]: (float(r["start"]), float(r["end"])) for r in rows if r["track"] == "read"}
    try:
        claims, _ = C.parse(H.table(sb, "Must be seen"), reads, max((b for _, b in reads.values()), default=0))
    except ValueError:                               # a storyboard without that table
        claims = []
    out, there = [], set()
    for q in claims:
        for who in q["who"] if q["must"] in ("seen", "whole") else ():
            for t in q["times"][:3]:                                                      # (a sweep: its first three)
                if who.split(".")[0] != him and (who, round(t, 2)) not in there:
                    there.add((who, round(t, 2)))
                    shot = next((r["id"] for r in rows if r["track"] == "shot" and float(r["start"]) - 1e-6 <= t < float(r["end"])), None)
                    out.append((t, shot, who, q["id"], "." not in who or who.split(".")[0] not in others))
    return out + [(t, shot, who, None, True) for t, shot, _ in shots for who in others]


def judged_other(q, who, claim, line_counts, long_side):
    """[(word, what a reader needs to know)] of one look at a thing a claim names, or at another character."""
    out, line, big = [], q.get("outline") if line_counts else None, max(q["tall"], q.get("wide") or 0)
    named = f"claim {claim} wants {who} seen: " if claim else f"{who}: "
    if claim and big < TINY * long_side:
        out.append(("TINY", f"{named}it is {q['wide']} × {q['tall']} px of the picture's {long_side}: a dot on a phone"))
    if line and not q["edge"] and line["share"] < (CLAIMED if claim else OTHERS):
        weak = min(line["sides"], key=line["sides"].get) if line["sides"] else "-"
        out.append(("MELTS", f"{named}{round(100 * line['share'])} of 100 of its outline stands off the ground (its {weak} side: {round(100 * line['sides'].get(weak, 0))}); the middle distance of the two colours is {line['off']}"))
    return out


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--at")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    from cuecheck import storyboard_of
    root = Path(root)

    def stop(msg):
        print(f"ERROR see - {msg}")
        print(json.dumps({"errors": 1, "looked": 0}))
        return 1
    pdir = P.id_path(a.piece, root)
    if pdir is None or not (Path(pdir) / "piece.md").is_file():
        return stop(P.no_piece(a.piece, root))
    pdir, season = Path(pdir), K.season_of(Path(pdir).name)
    sb, problem = storyboard_of(pdir, root)
    if problem:
        return stop(problem)
    try:
        him = HC.main_elements(season, root)[0]
        shots = middles(sb)
        more = [] if a.at else to_ask(sb, shots, him, HC.other_characters(season, root))
    except (IndexError, KeyError, OSError, ValueError, P.ComponentError, K.KitError) as e:
        return stop(f"the season's main character or the storyboard's shots cannot be read ({e})")
    if a.at:
        named = [(None, None)] * len(a.at.split(","))
        at = a.at
    else:
        named, at = [(s, f) for _, s, f in shots], ",".join(f"{t:g}" for t, _, _ in shots)
    code, lines = RL.run_render([f"--piece={pdir.name}", f"--see={him},{him}.head", f"--at={at}", *([f"--also={','.join(f'{who}@{t:g}' for t, _, who, _, _ in more)}"] if more else []), f"--workers={a.workers}"])
    got = [json.loads(x[5:]) for x in lines if x.startswith("SEEN ")]
    if code or len(got) != len(named) + len(more):
        return stop("the scene could not be looked at: " + RL.why(lines)[0])
    sizes, rows, count = asked_sizes(root / "content" / season / "staging.md"), [], {"SMALL": 0, "COVERED": 0, "MELTS": 0, "TINY": 0}
    sheet, episode = H.table(sb, "Timing sheet", strict=True), int((H.parse_id(pdir.name) or {}).get("ep") or 0)
    for (shot, framing), q in zip(named, got):
        if not q["tall"]:
            rows.append({"t": q["t"], "shot": shot, "framing": framing, "tall": 0})
            continue
        want = size_at(sizes, framing, episode, beat_at(sheet, q["t"]))
        words = judged(q, want)
        rows.append({**q, "t": round(q["t"], 3), "shot": shot, "framing": framing, "asked": want and want[0], "said": [w for w, _ in words]})
        for w, text in words:
            count[w] += 1
            print(f"{w} see {q['t']:.2f} s, shot {shot or '-'} ({framing or '-'}): {text}")
    beside, long_side = [], max((P.read_header(pdir / "piece.md")[0].get("render") or {}).get("canvas") or [1920])
    for (t, shot, who, claim, line_counts), q in zip(more, got[len(named):]):
        words = judged_other(q, who, claim, line_counts, long_side) if q["tall"] else []
        beside += [{**q, "t": round(t, 3), "shot": shot, "who": who, "claim": claim, "said": [w for w, _ in words], "words": [x for _, x in words]}] if q["tall"] else []
        for w, text in words:
            count[w] += 1
            print(f"{w} see {t:.2f} s, shot {shot or '-'}: {text}")
    there = [r for r in rows if r["tall"]]
    fine = [r for r in there if not r["said"]]
    print(f"OK see {len(fine)} of {len(there)} looks at him" + (f"; in {len(rows) - len(there)} more shots he is not in the picture" if len(rows) > len(there) else "")
          + ("" if sizes else "; the staging sheet has no table of his sizes, so his size is only told")
          + (f"; {sum(1 for r in beside if not r['said'])} of {len(beside)} looks at the others and at what the claims name" if beside else ""))
    (pdir / "checks").mkdir(exist_ok=True)
    (pdir / "checks" / ("seen-part.json" if a.at else "seen.json")).write_text(json.dumps({"check": "seen", "piece": pdir.name, "scene_sha1": P.scene_sha1(pdir), "who": him, "rows": rows, "others": beside}, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"errors": 0, "looked": len(there), **{k.lower(): v for k, v in count.items()}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
