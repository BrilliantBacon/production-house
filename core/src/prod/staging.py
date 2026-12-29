#!/usr/bin/env python3
"""The staging pages of a season (VP3 stage_season): what a program can see on them before anybody approves them.

    python3 src/prod/staging.py <season_id | episode_id> [<episode_id> ...]

A season has one staging sheet, content/<season_id>/staging.md. In a format whose rules say "episode_staging" (the header of
plan/production/storyboard-<format>.md) each episode has a page of its own beside it, <episode_id>/<episode_id>-staging.md
(plan/production/staging-episode-template.md): the sheet holds what is true for every episode, the page what is only this
episode's, so whoever works on an episode reads two short pages and not the staging of the whole season.

What is looked at on an episode's page: it is of the episode as the locked script has it now (a revision that did not change the
episode leaves its page alone); nothing of its template is left to fill in; its table "What changes, beat by beat" has a row for
every beat of the script, because every maker draws from it. A row is one stretch of his way: it holds at most a quarter of the
episode's beats, and it counts for them when at least one of its other cells says something. The seconds behind its beats are the
script's: a revision that puts a beat in moves every number after it, and a page whose rows were not numbered anew says every later
thing one beat too early. Then the program says which revision the rows are of, and which beats are new, gone or moved since. (A beat
put in that is as long as its neighbours leaves some rows with the right seconds and the wrong beats: so this program also says what moved
since the revision of the page's last pass, when nothing else is wrong.)
A season of a format without such pages is asked for none; nor is an episode that the season's breakdown has not opened yet.
Whether the staging is good is the producer's to read. The approval is accept.py staging; the storyboard of an episode waits for it.
"""
import sys

sys.dont_write_bytecode = True

import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
import breakdown as BD                   # noqa: E402
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import redraft as RD                     # noqa: E402
import scriptlib as SL                   # noqa: E402

EPISODE = re.compile(r"(.+)e([0-9]{3})")                          # an episode's id: <season_id>e<number>
CHANGES = "What changes, beat by beat"                            # the table every maker draws from
LEFT = re.compile(r"<[^<>\n|!/\s][^<>\n|]*>")                     # what the template asks to fill in
SAYS = re.compile(r"[^\W_]{2,}")                                  # a word or a number; a dash or three dots say nothing
SPAN = re.compile(r"\(\s*([0-9]+(?:\.[0-9]+)?)\s*(?:[–-]|to)\s*([0-9]+(?:\.[0-9]+)?)[^()]*\)")       # the seconds of a row: "12–14 (36.5–47.5)"


def of(target):
    """(season id, episode number or None) of what a command names: a season, or an episode of it."""
    m = EPISODE.fullmatch(target)
    return (m.group(1), int(m.group(2))) if m else (target, None)


def beats_named(cells):
    """The beats that the first cells of a table name: "1–3 (0.0–10.5)" is 1, 2 and 3; "5, 7" is 5 and 7."""
    out = set()
    for cell in cells:
        for m in re.finditer(r"([0-9]+)(?:\s*[–-]\s*([0-9]+))?", cell.split("(")[0]):
            out |= set(range(int(m.group(1)), int(m.group(2) or m.group(1)) + 1))
    return out


def stretches(rows, beats, n):
    """What the rows of the table hold of an episode's beats (their numbers): ({the beats a row says something about}, [the first cells
    of the rows that say nothing], what is wrong with a row or "")."""
    held, silent, most = set(), [], max(3, len(beats) // 4)
    for r in rows:
        first, *rest = [str(c).strip() for c in r.values()] or [""]
        named = beats_named([first])
        if named - beats:
            return held, silent, (f'the row "{first}" names beats that episode {int(n)} does not have: the first cell names beats ("1–3"), and the seconds '
                                  f"stand behind them in brackets")
        if len(named) > most:
            return held, silent, (f'the row "{first}" holds {len(named)} of the {len(beats)} beats: a row is one stretch of his way, at most {most} beats '
                                  f"here; where he is, how he looks, the light or a thing changes, a new row begins")
        if any(SAYS.search(c) for c in rest):
            held |= named
        elif named:
            silent.append(first)
    return held, silent, ""


def misplaced(rows, beats):
    """{a row's first cell: (its seconds as they stand there or None, where the beats it names lie in the script)} of each row whose
    seconds are not the script's. They are held as exactly as they are written: 33.5 is 33.48. Behind the last beat a row may go on (the
    end screen); a row that names a beat the episode does not have lies nowhere (None)."""
    at = {int(b["n"]): (float(b["start"]), float(b["end"])) for b in beats if b["n"].isdigit()}
    fits = lambda said, second: abs(float(said) - second) <= .5 / 10 ** len(said.partition(".")[2]) + .001        # noqa: E731
    out = {}
    for r in rows:
        first = str(next(iter(r.values()), "")).strip()
        named, m = sorted(beats_named([first])), SPAN.search(first)
        if not named:
            continue
        if not set(named) <= set(at):
            out[first] = (m and m.group(0), None)
            continue
        a, b = at[named[0]][0], at[named[-1]][1]
        if not m or not fits(m.group(1), a) or not (fits(m.group(2), b) or named[-1] == max(at) and float(m.group(2)) > b):
            out[first] = (m and m.group(0), (a, b))
    return out


def of_revision(season_id, script, n, rows, off, root=P.ROOT):
    """(the letter, that episode's beats, [the rows that lie there]) of the older revision that most of the rows in off (misplaced) are of,
    the newest first; (None, None, []) when they are of none."""
    letters, best = [r["Revision"].strip() for r in script["revisions"]], (None, None, [])
    now = script["header"].get("revision")
    for letter in reversed(letters[:letters.index(now)] if now in letters else letters):
        beats = (((SL.older(season_id, letter, root) or {}).get("episodes") or {}).get(int(n)) or {}).get("beats")
        there = [x for x in off if off[x][0] and x not in misplaced(rows, beats)] if beats else []
        best = (letter, beats, there) if len(there) > len(best[2]) else best
    return best


def owed(season_id, n, root=P.ROOT):
    """What the page of episode n still owes ("" when a program finds nothing)."""
    f, s = P.staging_page(season_id, root, n), SL.read_script(season_id, root)
    ep = ((s or {}).get("episodes") or {}).get(int(n))
    if ep is None:
        return f"the script of {season_id} has no episode {int(n)}"
    name = P.rel(f, root)
    if not f.is_file():
        return f"no staging page of episode {int(n)} ({name}, from plan/production/staging-episode-template.md)"
    h, problem = P.read_header(f)
    if problem or h.get("type") != "staging-episode" or h.get("id") != f.parent.name or h.get("of") != season_id:
        return problem or f'{name}: the header must have "type": "staging-episode", "id": "{f.parent.name}" and "of": "{season_id}"'
    later = SL.changed_since(s, h.get("script_revision"), int(n))
    if later:
        was = ((SL.older(season_id, h.get("script_revision"), root) or {}).get("episodes") or {}).get(int(n))
        told = RD.beats_told(was["beats"], ep["beats"]) if was else ""
        return f"{name} was made from script revision {h.get('script_revision')}; episode {int(n)} changed in revision {', '.join(later)}" + (f": {told}" if told else "")
    left = LEFT.findall(re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.S))
    if left:
        return f"{name}: {P.plural(len(left), 'place')} of the template {'is' if len(left) == 1 else 'are'} not filled in ({left[0][:60]})"
    try:
        rows = H.table(f, CHANGES)
    except (KeyError, ValueError):
        rows = []
    beats = [int(b["n"]) for b in ep["beats"] if b["n"].isdigit()]
    held, silent, wrong = stretches(rows, set(beats), n)
    off = misplaced(rows, ep["beats"])
    letter, before, there = of_revision(season_id, s, n, rows, off, root) if off else (None, None, [])
    if letter:
        more = f" and {len(there) - 1} more" if len(there) > 1 else ""
        return (f'{name}: rows of the table "{CHANGES}" have the beats and the seconds of script revision {letter} still ("{there[0]}"{more}), and in revision '
                f'{s["header"].get("revision")} {RD.beats_told(before, ep["beats"])}. Number every row behind the change anew, with the seconds of the script, and say in a row what is new')
    if wrong:
        return f'{name}: the table "{CHANGES}": {wrong}'
    if off:
        first, (said, (a, b)) = next(iter(off.items()))                    # (a row that lies nowhere is said above)
        more = f" ({P.plural(len(off) - 1, 'row')} more like it: {', '.join(chr(34) + x + chr(34) for x in list(off)[1:4])}{' …' if len(off) > 4 else ''})" if len(off) > 1 else ""
        return (f'{name}: the table "{CHANGES}": the row "{first}" ' + (f"does not lie where its beats lie in the script: ({a:.1f}–{b:.1f})" if said else
                f"names beats without their seconds: they stand behind the beats in brackets, ({a:.1f}–{b:.1f})") + f"{more}. A revision that puts a beat in or takes one out moves "
                f"the rows after it: only their seconds show it")
    lost = [b for b in beats if b not in held]
    if lost:
        empty = ", ".join(f'"{x}"' for x in silent[:3]) + (f" and {len(silent) - 3} more" if len(silent) > 3 else "")
        return (f'{name}: the table "{CHANGES}" has no row for {"beat" if len(lost) == 1 else "beats"} {", ".join(map(str, lost))} ('
                + (f'the row{"" if len(silent) == 1 else "s"} {empty} {"says" if len(silent) == 1 else "say"} nothing in {"its" if len(silent) == 1 else "their"} '
                   f'other cells, so {"it does" if len(silent) == 1 else "they do"} not count; ' if silent else "")
                + "every maker draws from it; one row may hold several beats: 4–6)")
    return ""


def since_its_pass(season_id, n, root=P.ROOT):
    """What the script did to the episode's beats since the revision its page was last approved for, in words; "" for nothing."""
    page, s = P.staging_page(season_id, root, n), SL.read_script(season_id, root)
    said = [m.group(1) for r in R.load(page) if r.get("output") == P.rel(page, root) and r.get("verdict") == "pass"
            for m in [re.match(r"script revision (\w+)", str(r.get("basis") or ""))] if m]
    if not said or said[-1] == s["header"].get("revision"):
        return ""
    was = ((SL.older(season_id, said[-1], root) or {}).get("episodes") or {}).get(int(n))
    told = RD.beats_told(was["beats"], s["episodes"][int(n)]["beats"]) if was else ""
    return f"since script revision {said[-1]}, the one of its last pass, {told}: have all rows and all their beats moved with it?" if told else ""


def main(argv=None):
    targets = list(sys.argv[1:] if argv is None else argv)
    if not targets or targets[0].startswith("-"):
        print(__doc__.strip())
        return 0 if {"-h", "--help"} & set(targets) else 2
    bad = 0
    for t in targets:
        season, n = of(t)
        script = SL.read_script(season, P.ROOT)
        if script is None:
            print(f"ERROR staging {t} no movie script of {season}")
            bad += 1
            continue
        if not BD.by_episode(script, P.ROOT):
            print(f"INFO staging {t} the format {script['header'].get('format')} has no staging page for each episode: the season's one sheet is all (accept.py staging {season})")
            continue
        asked, opened = [n] if n is not None else sorted(script["episodes"]), BD.scope_of(season, P.ROOT)
        later = [no for no in asked if opened and no in script["episodes"] and no not in opened]
        if later:
            print(f"INFO staging {t} episode{'s' if len(later) > 1 else ''} {BD.eps_text(later)} {'are' if len(later) > 1 else 'is'} not opened yet (the breakdown covers {BD.eps_text(opened)}): "
                  "no page is asked for")
        for no in [x for x in asked if x not in later]:
            said = owed(season, no, P.ROOT)
            bad += bool(said)
            print(f"ERROR staging {season}e{no:03d} {said}" if said else f"OK staging {season}e{no:03d}")
            moved = "" if said else since_its_pass(season, no, P.ROOT)
            if moved:
                print(f"INFO staging {season}e{no:03d} {moved}")
    print(json.dumps({"errors": bad}))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
