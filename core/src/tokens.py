#!/usr/bin/env python3
"""tokens.py: what the agents of a work step really used, counted from the harness's own records of every call.

usage: python3 src/tokens.py [--since "HH:MM" | "YYYY-MM-DD HH:MM"] [--until …] [--agent <id or its beginning>] … [--total] [--session <folder>]
       python3 src/tokens.py --agent <id or its beginning> --calls            each call of one agent by itself, in the words of the run log
       python3 src/tokens.py --crew <season_id> [--since …] [--until …]      the season's agents by their concept (content/<season_id>/crew.md)
       python3 src/tokens.py --crew <story_id>                               the writer and the story reviewer of a story (components/stories/<story_id>/crew.md)

Only the numbers are read, never what an agent wrote. One row per agent, and one for the producer (the main session); three numbers, because
they are three different things:
    new      read for the first time: the brief, the files, the pictures, and everything once more after a long pause
    again    what an agent holds already goes through every one of its steps: 100 steps with 200,000 held are 20 million. This is nearly all of it,
             so few steps and a small load save more than anything else
    written  what it thought and wrote
The number the harness shows when a run ends is only what the agent holds at that moment ("now holds"): an old run log has that
number and is far too small. "fullest" is the most an agent held at one moment: the ceiling of the agent files (autoCompactWindow) shows there.
--calls: an agent that was started once and resumed has one row for each message it got: when, how many minutes, and the tokens as the run log
writes them (plan/run-log.md). Copy it from there: a number that is typed before the count is a guess, and it stays in the log as a fact.
--crew: one row for each concept of the season's list (plan/production/producer.md §1c), whatever session its agent worked in; a concept with
two agents says why, and an agent without a record is named.
--session: the folder of a session (it holds subagents/); without it the one the named agents worked in, or the newest one that was started in
this folder. --total: the last line alone."""
import argparse
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "common"))
import projectlib as PL                  # noqa: E402

HOME, ROOT = Path.home() / ".claude" / "projects", PL.here()


def moment(said):
    """A time as it is typed, today when it has no day."""
    now = datetime.now().astimezone()
    t = datetime.strptime(said if "-" in said else f"{now:%Y-%m-%d} {said}", "%Y-%m-%d %H:%M")
    return t.replace(tzinfo=now.tzinfo)


def used(path, since=None, until=None):
    """(steps, new, again, written, now holds, first, last, fullest) of one record, or None when nothing of it lies between the two times. A
    step is written down once for each block of its answer, always with the same numbers: it counts once."""
    steps, times = {}, []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"usage"' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:                       # (the last line of an agent that is writing it now)
                continue
            m = row.get("message") if row.get("type") == "assistant" else None
            u = m.get("usage") if isinstance(m, dict) else None
            if not isinstance(u, dict) or not row.get("timestamp"):
                continue
            t = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
            if (since and t < since) or (until and t > until):
                continue
            steps[m.get("id")] = [u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")]
            times.append(t)
    if not steps:
        return None
    last = list(steps.values())[-1]
    return (len(steps), sum(v[0] + v[1] for v in steps.values()), sum(v[2] for v in steps.values()), sum(v[3] for v in steps.values()),
            sum(last[:3]), min(times), max(times), max(sum(v[:3]) for v in steps.values()))


def calls(path, since=None, until=None):
    """[(when its message came, the numbers of used())] of one agent, a row for each call: its start, and every message that resumed it (the
    harness marks such a message with where it came from; its own notes to the agent are no call). since, until: only the steps between them."""
    came = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"user"' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            m = row.get("message")
            text = isinstance(m, dict) and (isinstance(m.get("content"), str) or any(isinstance(b, dict) and b.get("type") == "text" for b in m.get("content") or []))
            if row.get("type") == "user" and text and row.get("timestamp") and (not came or row.get("origin")):
                came.append(datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")))
    if not came:                                     # (a record that begins otherwise: all of it is one call)
        n = used(path, since, until)
        return [(n[5], n)] if n else []
    ends = came[1:] + [None]
    got = [(a, used(path, max(filter(None, (a, since))), min(filter(None, (b, until)), default=None))) for a, b in zip(came, ends)]
    return [(a, n) for a, n in got if n]


def show_calls(files, since=None, until=None):
    """The rows of --calls: what each call of an agent took, as the run log writes it."""
    for f in files:
        print(f.stem[6:])
        for k, (came, (s, n, c, o, _, _, last, most)) in enumerate(calls(f, since, until), 1):
            print(f"  call {k}, {came.astimezone():%m-%d %H:%M} to {last.astimezone():%H:%M}, {max(1, round((last - came).total_seconds() / 60))} min: "
                  f"new {short(n)}, again {short(c)}, written {short(o)} = {short(n + c + o)} (counted: `src/tokens.py`; {s} steps)   [at most {short(most)} held]")


def newest(home=HOME, agents=(), root=ROOT):
    """The session that is meant when none is named: the one in which the agents that are named worked; else the newest one that was started in
    this folder (the harness gives its folder the name of the folder it was started in). Several sessions may be at work on one computer,
    and the one that wrote last may be about something else."""
    found = [d.parent for d in Path(home).glob("*/*/subagents")]
    theirs = [s for s in found if any(any((s / "subagents").glob(f"agent-{a}*.jsonl")) for a in agents)]
    folders = [Path(root).resolve(), *([PL.house()] if PL.kind(root) == "series" else [])]      # (a Claude may be started in its project, or at the top of the house)
    here = [s for s in found if s.parent.name in [re.sub(r"[^A-Za-z0-9]", "-", str(f)) for f in folders]]
    if agents and not theirs:
        raise SystemExit(f"tokens.py: no record of the agent{'s' if len(agents) > 1 else ''} {', '.join(agents)} under {home}")
    if not (theirs or here):
        raise SystemExit(f"tokens.py: no session with agents was started in {' or '.join(map(str, folders))}. Name its folder: --session <folder> (under {home})")
    return max(theirs or here, key=lambda d: max((f.stat().st_mtime for f in (d / "subagents").glob("*.jsonl")), default=0))


def rows(session, since=None, until=None, agents=()):
    """[(who, job, numbers)], the largest first: the agents of a session (all, or those named), and the producer when none is named."""
    files = [f for f in sorted((Path(session) / "subagents").glob("agent-*.jsonl"))
             if (not agents or f.stem[6:].startswith(tuple(agents))) and not (since and f.stat().st_mtime < since.timestamp())]
    main = Path(session).with_suffix(".jsonl")
    if not agents and main.is_file():
        files.append(main)
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(used, files, [since] * len(files), [until] * len(files)))
    out = []
    for f, n in zip(files, got):
        if n:
            meta = f.with_suffix(".meta.json")
            job = json.loads(meta.read_text(encoding="utf-8")).get("description") if meta.is_file() else ""
            out.append(("producer" if f == main else f.stem[6:15], "the main session" if f == main else job or "", n))
    return sorted(out, key=lambda r: -sum(r[2][1:4]))


def crew(any_id, root=ROOT):
    """[(who, agent id, why a new one)] of the list of a season, or of a story (its writer and its reviewer, who start before any season is there),
    in its order: a row is written when the agent is started (producer.md §1c)."""
    away = PL.guard_id(root, any_id)
    if away:
        raise SystemExit(f"tokens.py: {away}")
    page = Path(root) / ("components/stories" if re.search("-(long|short)[0-9]+$", any_id) else "content") / any_id / "crew.md"
    if not page.is_file():
        raise SystemExit(f"tokens.py: there is no {page}: the agents are listed there when they are started (plan/production/producer.md §1c)")
    cells = [[c.strip().strip("`*") for c in ln.strip().strip("|").split("|")] for ln in page.read_text(encoding="utf-8").splitlines() if ln.startswith("|")]
    return [(r[0], r[1], r[3] if len(r) > 3 else "") for r in cells if len(r) > 1 and re.fullmatch(r"[0-9a-f]{6,}", r[1])]


def by_crew(season, root=ROOT, home=None, since=None, until=None):
    """([(who, [numbers of its agents])], what is wrong with the list) of a season's crew."""
    out, wrong = {}, []
    for who, agent, why in crew(season, root):
        mine = out.setdefault(who, [])
        files = sorted(Path(home or HOME).glob(f"*/*/subagents/agent-{agent}*.jsonl"))
        if not files:
            wrong.append(f"{who}: no record of the agent {agent} on this computer")
        if mine and why.strip(" -–—") == "":
            wrong.append(f"{who}: {agent} is a second agent for the same concept, and the list does not say why (producer.md §1c)")
        mine.extend(filter(None, (used(f, since, until) for f in files)))
    return list(out.items()), wrong


def short(n):
    return f"{n / 1e6:.2f}M" if n >= 1e5 else f"{n / 1e3:.0f}k"


def line(name, got):
    n = [sum(r[2][i] for r in got) for i in range(4)]
    return f"{name}: {n[0]} steps; new {short(n[1])}, again {short(n[2])}, written {short(n[3])}; together {short(sum(n[1:]))}"


def show_crew(got, wrong):
    print(f"{'who':20} {'agents':>6} {'steps':>6} {'new':>7} {'again':>8} {'written':>7} {'together':>9} {'fullest':>8}")
    every = [n for _, mine in got for n in mine]
    for who, mine in [*got, ("together", every)]:
        n = [sum(x[i] for x in mine) for i in range(4)]
        print(f"{who[:20]:20} {len(mine):6} {n[0]:6} {short(n[1]):>7} {short(n[2]):>8} {short(n[3]):>7} {short(sum(n[1:])):>9} {short(max((x[7] for x in mine), default=0)):>8}")
    for w in wrong:
        print(f"WARN {w}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=PL.about(__doc__))
    ap.add_argument("--since", type=moment)
    ap.add_argument("--until", type=moment)
    ap.add_argument("--agent", action="append", default=[])
    ap.add_argument("--total", action="store_true")
    ap.add_argument("--calls", action="store_true")
    ap.add_argument("--session", type=Path)
    ap.add_argument("--crew", metavar="season_id | story_id")
    a = ap.parse_args(argv)
    if a.crew:
        return show_crew(*by_crew(a.crew, since=a.since, until=a.until))
    if a.calls:
        if not a.agent:
            ap.error("--calls is for an agent: name it with --agent")
        session = Path(a.session or newest(agents=a.agent))
        files = [f for f in sorted((session / "subagents").glob("agent-*.jsonl")) if f.stem[6:].startswith(tuple(a.agent))]
        if not files:
            raise SystemExit(f"tokens.py: no record of the agent {', '.join(a.agent)} in {session}")
        return show_calls(files, a.since, a.until)
    got = rows(a.session or newest(agents=a.agent), a.since, a.until, a.agent)
    if not a.total:
        print(f"{'agent':10} {'job':46} {'steps':>5} {'new':>7} {'again':>8} {'written':>7} {'now holds':>9} {'fullest':>7}  from, to")
        for who, job, (s, n, c, o, z, t0, t1, most) in got:
            print(f"{who:10} {job[:46]:46} {s:5} {short(n):>7} {short(c):>8} {short(o):>7} {short(z):>9} {short(most):>7}  {t0.astimezone():%m-%d %H:%M}, {t1.astimezone():%H:%M}")
    agents = [r for r in got if r[0] != "producer"]
    print(line(f"{len(agents)} agent{'' if len(agents) == 1 else 's'}", agents))
    if len(agents) < len(got):
        print(line("the producer", [r for r in got if r[0] == "producer"]))


if __name__ == "__main__":
    main()
