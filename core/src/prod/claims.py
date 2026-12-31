"""claims.py: a storyboard's "Must be seen" table (function VP15 check_claims): what a viewer must see, checked on real frames.

A storyboard gives no positions in pixels. It says what must be seen, as claims:

    | id | at | who | must |
    |---|---|---|---|
    | P1 | 0.00 | hero | whole |
    | P2 | R4 | box | seen |
    | P3 | R7 end | friend, hero | apart |

- at:   a time in seconds; or a read id (the middle of that read); or "<read id> start", "<read id> end"
        (10% and 90% of the read) or "<read id> all" (15%, 50% and 85%: the claim holds all through).
- who:  one actor, or two (", " between them). An actor is an element ID of the story canon (here: hero, friend,
        box), a part (hero.head; `assets.py parts <season_id>` lists them), or a name the storyboard lists in
        its header's "scene_actors" (a thing the scene builds from parts, such as "windmill").
- must: seen [share]      a viewer sees it inside the safe box (default: at least 0.7 of its shape)
        whole [share]     all of it is on the frame, and inside the safe box (default 0.85 seen there)
        hidden            a viewer doesn't see it (at most 0.15 of its shape), or it isn't on the frame
        apart [px]        two actors don't touch (default: a gap of at least 8 px between their shapes)
        touch [px]        two actors touch or overlap (default: a gap of at most 10 px)
        left of / right of / above / below    the first actor's middle against the second's
        clear of top / clear of bottom         the actor's box stays out of that text zone

sbcheck.py checks that the table parses; probe.py measures the frames (render.mjs --probe) and judges each claim.

A number on paper is the director's guess, made before anything is drawn. When a blocking's picture is right and a
claim's number is not, the director accepts the claim at its pass (accept.py blocking --accept-failed), and the pass
sets the number from the measured frame (hold()): the finished scene is then held to that number, and the storyboard
is not edited.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import prodlib as P                      # noqa: E402

COLS = ["id", "at", "who", "must"]
PAIR = ("apart", "touch", "left of", "right of", "above", "below")
SINGLE = ("seen", "whole", "hidden", "clear of top", "clear of bottom")
DEFAULT = {"seen": 0.7, "whole": 0.85, "hidden": 0.15, "apart": 8, "touch": 10}
MARGIN = 0.05                        # the play of a measured share: a claim is held this much under it
MUST_RE = re.compile(r"^(" + "|".join(PAIR + SINGLE) + r")(?:\s*(?:≥|>=|≤|<=)?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:px)?)?$")
AT_RE = re.compile(r"^(?:(?P<t>[0-9]+(?:\.[0-9]+)?)|(?P<read>[A-Za-z][A-Za-z0-9]*)(?:\s+(?P<part>start|end|all|sweep))?)$")
SHARE = {None: (0.5,), "start": (0.1,), "end": (0.9,), "all": (0.15, 0.5, 0.85)}
SWEEP_STEP, SWEEP_MAX = 0.1, 16      # "R7 sweep": every 0.1 s through the read, at most 16 times (a thing that moves)


def sweep(a, b):
    """The sample times of "<read> sweep": from 5% to 95% of the read, about every SWEEP_STEP s, 3 to SWEEP_MAX times."""
    n = max(3, min(SWEEP_MAX, int((b - a) * 0.9 / SWEEP_STEP) + 1))
    return [round(a + (b - a) * (0.05 + 0.9 * k / (n - 1)), 2) for k in range(n)]


def actors(rows):
    """{an actor of the table: the rows that name it}, in the table's order. Whether there is such an actor: sbcheck.py (S5)."""
    out = {}
    for r in rows:
        for w in [w.strip() for w in (r.get("who") or "").split(",") if w.strip()]:
            out.setdefault(w, []).append((r.get("id") or "").strip() or "-")
    return out


def parse(rows, reads, duration_s):
    """rows: the table's row dicts. reads: {read id: (start s, end s)}. Returns (claims, problems): claims are dicts
    {id, at, times [s], who [names], must, value}; problems are (row id, message)."""
    claims, problems, seen = [], [], set()
    for r in rows:
        rid = (r.get("id") or "").strip() or "-"
        if rid in seen:
            problems.append((rid, "the claim id is used twice"))
        seen.add(rid)
        at = (r.get("at") or "").strip()
        m = AT_RE.match(at)
        times = []
        if not m:
            problems.append((rid, f'at "{at}": a time in seconds, or a read id, or "<read id> start|end|all|sweep"'))
        elif m.group("t") is not None:
            times = [float(m.group("t"))]
            if not (0 <= times[0] <= duration_s):
                problems.append((rid, f"at {at} is outside the video (0 to {duration_s:g} s)"))
                times = []
        elif m.group("read") not in reads:
            problems.append((rid, f'at "{at}": there is no read row "{m.group("read")}"'))
        else:
            a, b = reads[m.group("read")]
            times = sweep(a, b) if m.group("part") == "sweep" else [round(a + (b - a) * k, 2) for k in SHARE[m.group("part")]]
        who = [w.strip() for w in (r.get("who") or "").split(",") if w.strip()]
        must = re.sub(r"\s+", " ", (r.get("must") or "").strip().lower())
        mm = MUST_RE.match(must)
        if not mm:
            problems.append((rid, f'must "{must}": use seen, whole, hidden, apart, touch, left of, right of, above, below, '
                                  f'clear of top or clear of bottom (and a number where one fits)'))
            continue
        kind = mm.group(1)
        if len(who) != (2 if kind in PAIR else 1):
            problems.append((rid, f'"{kind}" takes {"two actors" if kind in PAIR else "one actor"} in "who"; it has {len(who)}'))
            continue
        value = float(mm.group(2)) if mm.group(2) else DEFAULT.get(kind)
        if times:
            claims.append({"id": rid, "at": at, "times": times, "who": who, "must": kind, "value": value})
    return claims, problems


def measure(claim, frame):
    """The number one claim is judged on, on one measured frame: (number, touches the frame's edge). The number is
    the share seen inside the safe box (seen, whole), the share seen (hidden) or the gap in px (apart, touch); None
    when the claim has no number (left of, clear of …) or an actor is not on the frame."""
    kind, who = claim["must"], claim["who"]
    acts = frame.get("actors") or {}
    data = [acts.get(w) or {} for w in who]
    if any(not d.get("area") for d in data):
        return None, False
    if kind in ("seen", "whole"):
        return data[0].get("seen_safe"), bool(kind == "whole" and data[0].get("edge"))
    if kind == "hidden":
        return data[0].get("seen"), False
    if kind in ("apart", "touch"):
        pair = (frame.get("pairs") or {}).get(f"{who[0]}|{who[1]}") or (frame.get("pairs") or {}).get(f"{who[1]}|{who[0]}")
        return (None if pair is None else pair.get("gap")), False
    return None, False


def hold(kind, got, paper=None):
    """The number a claim is held to after the director passed a blocking where it measured `got` against `paper`:
    the measured number less a small margin, so the motion's polish does not fail it (a share: .05; a gap: 15%).
    A "whole" that failed only on the frame's edge keeps its paper number. None when the number would check nothing
    (a share of 0, a hidden share of 1, a gap of 0): such a claim is not held, and is looked at on the finished scene."""
    if kind in ("seen", "whole"):
        if paper is not None and got >= paper:
            return paper
        n = round(got - MARGIN, 2)
        return n if n > 0 else None
    if kind == "hidden":
        n = round(got + MARGIN, 2)
        return n if n < 1 else None
    if kind == "apart":
        return int(got * 0.85) or None
    if kind == "touch":
        return int(got * 1.15 + 0.999)
    return None


def judge(claim, frame, zones=None):
    """One claim on one measured frame (a probeAt result: {"actors": {…}, "pairs": {…}}). Returns (ok, message)."""
    kind, v, who = claim["must"], claim["value"], claim["who"]
    acts = frame.get("actors") or {}
    data = [acts.get(w) or {} for w in who]
    for w, d in zip(who, data):
        if not d.get("area"):
            if kind == "hidden":
                return True, f"{w} is not on the frame"
            return False, f"{w} is not on the frame (or its drawing is not tagged as the actor \"{w}\")"
    a = data[0]

    def share(got, ok):                                       # (where it fails: with the decimals that tell it from the limit)
        return f"{got:.2f}" if ok else P.shown(got, v, 2)
    if kind == "seen":
        ok = a["seen_safe"] >= v
        return ok, f"{who[0]}: {share(a['seen_safe'], ok)} of it is seen inside the safe box (needs at least {v:g})"
    if kind == "whole":
        if a.get("edge") and not claim.get("edge_ok"):
            return False, f"{who[0]} touches the frame's edge: part of it is outside"
        ok = a["seen_safe"] >= v
        return ok, f"{who[0]}: {share(a['seen_safe'], ok)} of it is seen inside the safe box (needs at least {v:g})"
    if kind == "hidden":
        ok = a["seen"] <= v
        return ok, f"{who[0]}: {share(a['seen'], ok)} of it is seen (at most {v:g})"
    if kind.startswith("clear of"):
        zone = (zones or {}).get(kind.split()[-1])
        if not zone:
            return False, f"the format has no \"{kind.split()[-1]}\" text zone"
        box = a.get("seen_bbox") or a["bbox"]
        over = min(box[3], zone[1]) - max(box[1], zone[0])
        return over <= 0, (f"{who[0]} (y {box[1]}–{box[3]}) is clear of the {kind.split()[-1]} zone (y {zone[0]}–{zone[1]})" if over <= 0
                           else f"{who[0]} (y {box[1]}–{box[3]}) is {over} px inside the {kind.split()[-1]} zone (y {zone[0]}–{zone[1]})")
    pair = (frame.get("pairs") or {}).get(f"{who[0]}|{who[1]}") or (frame.get("pairs") or {}).get(f"{who[1]}|{who[0]}")
    if kind in ("apart", "touch"):
        if pair is None:
            return False, f"the pair {who[0]}, {who[1]} was not measured"
        gap = pair["gap"]
        said = f"the gap between {who[0]} and {who[1]} is {gap} px" + (f" (their shapes overlap by {pair['overlap']} px²)" if pair.get("overlap") else "")
        return (gap >= v, f"{said} (needs at least {v:g})") if kind == "apart" else (gap <= v, f"{said} (at most {v:g})")
    b = data[1]
    ax, ay = (a["bbox"][0] + a["bbox"][2]) / 2, (a["bbox"][1] + a["bbox"][3]) / 2
    bx, by = (b["bbox"][0] + b["bbox"][2]) / 2, (b["bbox"][1] + b["bbox"][3]) / 2
    ok = {"left of": ax < bx, "right of": ax > bx, "above": ay < by, "below": ay > by}[kind]
    return ok, f"{who[0]}'s middle is at ({ax:.0f}, {ay:.0f}); {who[1]}'s is at ({bx:.0f}, {by:.0f})"
