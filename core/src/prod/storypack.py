#!/usr/bin/env python3
"""storypack.py: the owner's pages of a season: its story pack and, with --videos, the list of its videos (function VP25
deliver; plan/production/producer.md §5).

Who runs it: the producer, once every episode of the season has an approved storyboard. It also runs
earlier and marks what is missing. It writes content/<season_id>/story-pack.md, the file the owner reads for
the season's story review (the videos get their own review):
- the season: its title, format, logline, and the plan's "Season logline, story and thread" section (a process-2
  season: the plan's "The season's line" table);
- per episode, in order:
  - its title, logline and punchline;
  - the approved storyboard (id, length, review round) and the video made from it, if any;
  - the storyboard's §1 Script (the story in plain words);
  - the writer's beat sheet from episode.md (the parts and their rough times); a process-2 season: the
    approved outline's beats, second for second, with its twist, topper and loop;
  - every on-screen text with its exact time and zone, from the timing sheet.
One storyboard per episode: the newest approved one in the season's format. A platform version
(derived_as "platform") tells the same story, so the main version is used.

With --videos it writes content/<season_id>/video-list.md instead, for the owner's production review (it also carries
what the programs know about each video: the finish's and the video check's warnings, every sound turned down, every
check signed off on the record; and the producer's own points from content/<season_id>/video-notes.md, one
"## <content_id>" section per video, when that file is there): per
episode, the newest video made from that storyboard (a piece folder with its final file; while the storyboard is worked on for a
better version, the newest video that was accepted or that the owner has seen), its path as the owner opens it on this
computer, its length and loudness, and the maker's listening notes from piece.md. Never overwrites without --force.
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
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import renderlib as RL                   # noqa: E402
import review as RV                      # noqa: E402
import scriptlib as SL                   # noqa: E402
from sb2ass import TEXT_TRACK_RE         # noqa: E402

THREAD = "Season logline, story and thread"
# Plain words for the kit's caption styles (the kit card, §2). A style that is not named here is another character's.
WHO = {"sub": "the main character or a narrator", "hook": "a hook title", "punch": "a punchline title",
       "second": "the same in the film's second language"}


def approved_storyboard(ep_dir, fmt):
    """(path, header, review header) of the episode's storyboard for the pack, or None."""
    ok = []
    for f, n, path in P.storyboards_in(ep_dir):
        if f != fmt or P.verdict_of(path) != "approved":
            continue
        h, problem = P.read_header(path)
        if not problem:
            ok.append((n, path, h))
    main = [x for x in ok if x[2].get("derived_as") != "platform"] or ok
    if not main:
        return None
    n, path, h = max(main, key=lambda x: x[0])
    return path, h, P.review_of(path) or {}


def pieces_of(ep_dir, sb_id):
    """[(piece id, status)] of the piece folders made from a storyboard."""
    out = []
    for _, _, folder in P.pieces_in(ep_dir):
        h, problem = P.read_header(folder / "piece.md")
        if not problem and h.get("storyboard") == sb_id:
            out.append((folder.name, h.get("status")))
    return out


def texts_of(sb_path):
    rows = H.table(sb_path, "Timing sheet", strict=True)
    out = []
    for r in rows:
        m = TEXT_TRACK_RE.match(r.get("track", ""))
        if m:
            out.append((P.hs(r["start"]), P.hs(r["end"]), m.group("style"), m.group("zone"),
                        r.get("what", "").strip()))
    return sorted(out, key=lambda t: (t[0], t[1]))


def clean(block):
    return (block or "").strip("\n").rstrip()


def mmss(cs):
    s = cs / 100
    return f"{int(s // 60)}:{s % 60:05.2f}"


def minutes(seconds):
    """A length in words, rounded once and as a whole: 119.6 s is "2 min 0 s" (never "1 min 60 s")."""
    m, s = divmod(int(seconds + .5), 60)
    return f"{m} min {s} s"


def episode_part(rep, no, ep_dir, fmt):
    ep_id = ep_dir.name
    eh, problem = P.read_header(ep_dir / "episode.md")
    if problem:
        rep.warn("episode", ep_id, f"episode.md: {problem}")
        eh = {}
    title = eh.get("title") or "(no title yet)"
    out = [f"## Episode {no}: \"{title}\"", ""]
    got = approved_storyboard(ep_dir, fmt)
    if not got:
        rep.warn("storyboard", ep_id, f"no approved {fmt} storyboard yet: the episode is listed, but without its story")
        out += ["**Not ready yet:** this episode has no approved storyboard.", ""]
        return out, 0, False
    sb_path, sh, rv = got
    sb_id = sb_path.name[:-3]
    length = sh.get("duration_s")
    videos = pieces_of(ep_dir, sb_id)
    out += [
        f"- **In one line:** {eh.get('logline') or '-'}",
        f"- **The punchline:** {eh.get('punchline') or '-'}",
        f"- **Length:** {length} s" if length is not None else "- **Length:** -",
        f"- **Storyboard:** `{sb_id}` (approved in review round {rv.get('round', '?')})",
        "- **Video:** " + (", ".join(f"`{v}` ({s})" for v, s in videos) if videos else "not made yet"),
        "",
    ]
    text = sb_path.read_text(encoding="utf-8")
    script = clean(P.section(text, "Script"))
    if not script:
        rep.warn("script", sb_id, "the storyboard has no §1 Script section")
    out += ["### The story", "", script or "(no script section)", ""]
    outline = None
    if sh.get("process") in (2, 3):                 # the beats are the story's (the script, or a process-2 outline), second for second
        import scriptlib as SL
        outline = SL.episode_of(P.series_of(ep_id), no, P.ROOT)
    if outline and outline["beats"]:
        rows = ["| Seconds | What happens | Then |", "|---|---|---|"]
        for b in outline["beats"]:
            rows.append(f"| {float(b['start']):.1f}–{float(b['end']):.1f} | {b['what']} | {b['kind']} |")
        f = outline["fields"]
        out += ["### Beat by beat (the approved outline; the video keeps these seconds)", "", *rows, "",
                f"- **The twist:** {f.get('Twist', '-')}", f"- **The topper:** {f.get('Topper', '-')}",
                f"- **The loop:** {f.get('Loop', '-')}", ""]
    else:
        beats = clean(P.section((ep_dir / "episode.md").read_text(encoding="utf-8"), "Beat sheet"))
        if beats:
            out += ["### Part by part (the writer's outline; the times are close, not exact)", "", beats, ""]
        else:
            rep.warn("beats", ep_id, "episode.md has no beat sheet")
    try:
        texts = texts_of(sb_path)
    except ValueError as e:
        rep.warn("texts", sb_id, f"the timing sheet doesn't parse: {e}")
        texts = []
    out += ["### On-screen texts (exact times)", ""]
    if texts:
        out += ["| # | Time | Text | Who | Where |", "|---|---|---|---|---|"]
        for k, (a, b, style, zone, what) in enumerate(texts, 1):
            out.append(f"| {k} | {mmss(a)}–{mmss(b)} | {what} | {WHO.get(style, 'another character')} | {zone} |")
    else:
        out.append("No on-screen text.")
    out.append("")
    return out, (length or 0), True


def build(rep, season_id, root=P.ROOT):
    season_dir = Path(root) / "content" / season_id
    sh, problem = P.read_header(season_dir / "season.md")
    if problem:
        P.die(rep, "season", season_id, f"content/{season_id}/season.md: {problem}")
    fmt = sh.get("format")
    if sh.get("process") == 3:
        P.die(rep, "season", season_id, f"a season made from a movie script has no story pack: the owner's story review "
                                        f"reads the script itself ({sh.get('script')})")
    plan = (season_dir / "season.md").read_text(encoding="utf-8")
    if sh.get("process") == 2:                      # process v2: the season's line is a table of the season plan
        import seasonsetup as SS
        line = {r["Field"]: r["Text"] for r in SS.rows(plan, "The season's line")}
        thread = "\n".join(f"- **{k}:** {line[k]}" for k in ("Logline", "Running gag", "Thread step", "One frame") if line.get(k))
        if sh.get("story"):
            thread += (f"\n- **The show:** season {sh.get('season_no')} of the story plan `components/stories/{sh['story']}/story.md` "
                       f"(the engine, the rules, and the seasons after this one).")
        if not line:
            rep.warn("season", season_id, 'the season plan has no "The season\'s line" table')
    else:
        thread = clean(P.section(plan, THREAD))
        if not thread:
            rep.warn("season", season_id, f'the season plan has no "{THREAD}" section')
    eps = P.episode_dirs(season_id, root)
    if not eps:
        P.die(rep, "season", season_id, f"content/{season_id}/ has no episode folders")
    body, total, ready = [], 0, 0
    for no, ep_dir in eps:
        part, length, ok = episode_part(rep, no, ep_dir, fmt)
        body += part
        total += length
        ready += ok
    planned = sh.get("episodes_planned")
    if planned and len(eps) != planned:
        rep.warn("season", season_id, f"the plan has {planned} episodes, and content/{season_id}/ has {len(eps)}")
    title = sh.get("title") or season_id
    head = [
        f"# Story pack: \"{title}\" ({season_id})",
        "",
        "> **For the owner's story review** (the first of two reviews; the videos get their own). "
        "Read the season first, then each episode, and judge the story only: does each episode hold "
        "up alone (a hook, then a better and better middle, then a payoff), and does the whole season hold up "
        "together? Notes per episode: OK / FIX (what) / DROP; for the season: pass / adjust.",
        ">",
        "> Made by `src/prod/storypack.py` from the approved storyboards: the stories are their §1 Scripts, "
        "and the texts and times come from their timing sheets. Don't edit this file by hand; run the tool again.",
        "",
        "## The season",
        "",
        f"- **Format:** {fmt}, {P.plural(len(eps), 'episode')} ({ready} with an approved storyboard), "
        f"about {minutes(total)} in all",
    ]
    if "**Logline:**" not in thread:
        head.append(f"- **Logline:** {sh.get('logline') or '-'}")
    head += [
        "",
        thread or "(the plan has no season story section)",
        "",
    ]
    return "\n".join(head + body).rstrip("\n") + "\n", ready, len(eps)


def video_shown(ep_dir, fmt):
    """(folder, piece header, the newer version that is in work or None) of the video the owner is shown of an episode, or None: the
    one that stands in the output; else the newest one made from its approved storyboard. While that page is worked on for a better version, the newest
    one that was accepted or that the owner has seen: a finished video is not "not made yet" because somebody makes a better one."""
    by_record = P.season_process(P.series_of(ep_dir.name)) == 3                  # (of a season made before the records, the list stays as it was)
    out = [at["out"][0] for (f, _), at in OUT.films_of(ep_dir).items() if f == fmt and at["out"]] if by_record else []
    got, pieces = approved_storyboard(ep_dir, fmt), []
    for f, n, folder in P.pieces_in(ep_dir):
        h, problem = P.read_header(folder / "piece.md")
        if f == fmt and not problem:
            final = (h.get("files") or {}).get("final")
            pieces.append((n, folder, h, bool(final) and (folder / final).is_file()))
    made = [q for q in pieces if q[3] or q[1] in out]                             # (a finished film whose work file was cleared away stands in the output)
    made = [q for q in made if q[2].get("status") != "dropped"] or made if by_record else made
    best = max([q for q in made if q[1] in out] or [q for q in made if got and q[2].get("storyboard") == got[0].name[:-3]]
               or [q for q in made if q[2].get("status") in ("ready_for_owner", "approved") or (q[2].get("owner") or {}).get("verdict") == "FIX"], key=lambda q: q[0], default=None)
    newer = max((q for q in pieces if best and q[0] > best[0] and not (by_record and q[2].get("status") == "dropped")), key=lambda q: q[0], default=None)
    return best and (best[1], best[2], newer and newer[1].name)


def where_it_stands(folder, header, root=P.ROOT):
    """The state of a film in the owner's words."""
    if OUT.taken_back(folder, header, root):
        return "sent back: the next version mends it"
    return {"ready_for_owner": "finished", "approved": "finished, with your OK"}.get(header.get("status"), header.get("status"))


def in_the_output(season_id, folder, header, root=P.ROOT):
    """The film as it stands in the output, or, when it is not there, its work file."""
    films = (OUT.read(season_id, root) or {}).get("films") or []
    name = next((f["files"][0]["file"] for f in films if f.get("piece") == Path(folder).name and f.get("files")), None)
    there = OUT.folder_of(season_id, root) / name if name else None
    return there if there and there.is_file() else Path(folder) / header["files"]["final"]


def from_the_checks(folder):
    """What the programs know about a finished video, in plain lines for the owner's ear and eye: the finish's
    warnings, the video check's warnings, every sound turned down, every check signed off on the record."""
    checks, out = Path(folder) / "checks", []

    def load(name):
        try:
            return json.loads((checks / name).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
    for w in (load("finish.json").get("sound") or {}).get("warn") or []:
        out.append(f"- The finish: {w}.")
    for f in load("vcheck.json").get("findings") or []:
        if len(f) >= 3 and f[0] in ("WARN", "ERROR"):
            out.append(f"- The video check ({f[1]}): {f[2]}.")
    for name, db in sorted((load("cues.json").get("trims") or {}).items()):
        out.append(f"- The mix turned `{name}` down by {abs(db):g} dB for this video.")
    rec_file = checks / "records.jsonl"
    last = {}
    for line in rec_file.read_text(encoding="utf-8").splitlines() if rec_file.is_file() else []:
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("function") == "VP31 waive_check":
            last[r.get("check")] = r
    for check, r in sorted(last.items(), key=lambda kv: str(kv[0])):
        target = checks / Path(str(r.get("output") or "-")).name
        if r.get("verdict") == "pass" and target.is_file() and R.file_hash(target) == r.get("hash"):
            out.append(f"- Signed off on the record ({check} check, {r.get('errors')} finding(s), {r.get('limit')}): {r.get('note')}")
    return out


def from_the_review(folder):
    """What our own review found in a finished video and what became of it, for the owner: nothing we saw is hidden."""
    page = Path(folder) / "review.md"
    if not page.is_file():
        return []
    found, _ = RV.findings(page)
    out = [f"- Our own review found {P.plural(len(found), 'thing')}; {sum(1 for q in found if q['state'] == 'mended')} of them mended before you see it."] if found else []
    return out + [f"- {when(q['second'])}: {q['what']} ({q['said']})." for q in found if q["state"] != "mended"]


def when(second):
    """The cell "Second" of a finding, as its sentence begins: "At 7.5 s", "At 31.0 to 40.5 s". What names no second ("the whole
    file") is told in its own words."""
    if re.fullmatch(r"(?:[\d\s.,:;–-]|to|and)*\d", second):
        return f"At {second} s"
    return second[0].upper() + second[1:] if re.search(r"\w", second) else "Without a second"


def producer_notes(season_dir):
    """{content id: text} of content/<season_id>/video-notes.md: the producer's own points for the owner, one
    '## <content_id>' section per video (optional; written by hand)."""
    page = Path(season_dir) / "video-notes.md"
    if not page.is_file():
        return {}
    out, cur = {}, None
    for line in page.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+(\S+)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur and not line.startswith("# "):
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items() if "\n".join(v).strip()}


def build_videos(rep, season_id, root=P.ROOT):
    season_dir = Path(root) / "content" / season_id
    sh, problem = P.read_header(season_dir / "season.md")
    if problem:
        P.die(rep, "season", season_id, f"content/{season_id}/season.md: {problem}")
    fmt = sh.get("format")
    eps = P.episode_dirs(season_id, root)
    if not eps:
        P.die(rep, "season", season_id, f"content/{season_id}/ has no episode folders")
    rows, body, made, total = [], [], 0, 0.0
    own = producer_notes(season_dir)
    script = SL.read_script(season_id, root)
    for no, ep_dir in eps:
        eh, _ = P.read_header(ep_dir / "episode.md")
        title = (eh or {}).get("title") or "(no title yet)"
        if script is not None and no not in script["episodes"]:        # a newer revision of the script dropped it
            rep.warn("video", ep_dir.name, f"episode {no} is not in the script's revision {script['header'].get('revision')}: left out")
            rows.append(f"| {no} | {title} | - | dropped from the script (revision {script['header'].get('revision')}) |")
            continue
        video = video_shown(ep_dir, fmt)
        if not video:
            rep.warn("video", ep_dir.name, "no video made yet")
            rows.append(f"| {no} | {title} | - | not made yet |")
            body += [f"## Episode {no}: \"{title}\"", "", "**Not made yet.**", ""]
            continue
        folder, h, newer = video
        m = h.get("measured") or {}
        length = m.get("duration_s")
        total += length or 0
        made += 1
        passed = P.with_the_ok(ep_dir, h)                 # this one is a better version of a film with the owner's OK
        rows.append(f"| {no} | {title} | {length} s | {where_it_stands(folder, h, root)}{'; a newer version is in work' if newer else ''} |")
        page = folder / ("report.md" if (folder / "report.md").is_file() else "piece.md")   # the maker's report (VP23)
        notes = clean(P.section(page.read_text(encoding="utf-8"), "Listening notes"))
        if not notes:
            rep.warn("notes", folder.name, f"{page.name} has no listening notes")
        body += [
            f"## Episode {no}: \"{title}\" ({length} s)",
            "",
            f"- **Film:** `{RL.there(in_the_output(season_id, folder, h, root).resolve())}`",
            f"- **Piece:** `{folder.name}` ({where_it_stands(folder, h, root)}), made {h.get('made') or '-'}; "
            f"loudness {m.get('lufs')} LUFS, true peak {m.get('tp_db')} dBTP",
            *([f"- **A newer version** of `{h['parent']}`. What it mends: {h.get('change_note') or '-'}"] if h.get("change_type") == "fix" and h.get("parent") else []),
            *([f"- **The film with your OK:** `{RL.there((ep_dir / passed['id'] / passed['files']['final']).resolve())}`"] if passed else []),
            *([f"- **In work:** a newer version, `{newer}`. This is the last finished one."] if newer else []),
            "",
            "### Listen for (the maker's notes)",
            "",
            notes or "(no listening notes)",
            "",
        ]
        known = from_the_checks(folder)
        if known:
            body += ["### From the checks (what the programs measured; your ear decides)", "", *known, ""]
        ours = from_the_review(folder)
        if ours:
            body += ["### What we saw ourselves, and what we left", "", *ours, ""]
        if own.get(folder.name):
            body += ["### The producer's note", "", own[folder.name], ""]
    title = sh.get("title") or season_id
    head = [
        f"# Video list: \"{title}\" ({season_id})",
        "",
        "> **For the owner: the films, and what to listen for** (the story has its own page: "
        + (f"the movie script, `{sh.get('script')}`" if sh.get("process") == 3 else "`story-pack.md`") + f"). The finished films stand in `{OUT.FOLDER}/{season_id}/`; "
        "**nothing waits for an answer.** Claude can't hear audio, so your ears are the only check of the sound. A word on a film is welcome at any time, "
        "in any language: OK / FIX (what, and where) / DROP.",
        ">",
        "> To open a film, paste its path into your file browser. Made by "
        "`src/prod/storypack.py --videos`; don't edit this file by hand.",
        "",
        f"**{made} of {len(eps)} videos made, about {minutes(total)} in all.**",
        "",
        "| # | Episode | Length | Status |",
        "|---|---|---|---|",
        *rows,
        "",
    ]
    return "\n".join(head + body).rstrip("\n") + "\n", made, len(eps)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="storypack.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Write a season's story pack for the owner's story review; --videos: the list of its videos (function VP25 deliver).\n"
                    "Who runs it: the producer. Never overwrites without --force.",
        epilog="example:\n  python3 src/prod/storypack.py ab-s91")
    ap.add_argument("season_id", help="the season (= series) id, e.g. ab-s91")
    ap.add_argument("--videos", action="store_true", help="write the video list (video-list.md) instead")
    ap.add_argument("--out", help="the file to write (default: content/<season_id>/story-pack.md or video-list.md)")
    ap.add_argument("--force", action="store_true", help="replace the file if it exists")
    args = ap.parse_args(argv)
    rep = P.Report()
    if args.videos:
        text, ready, n = build_videos(rep, args.season_id)
    else:
        text, ready, n = build(rep, args.season_id)
    name = "video-list.md" if args.videos else "story-pack.md"
    out = Path(args.out) if args.out else P.ROOT / "content" / args.season_id / name
    if out.exists() and not args.force:
        P.die(rep, "file", "-", f"{P.rel(out)} already exists: never overwritten (add --force to replace)")
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {P.rel(out)} ({ready} of {n} episodes ready)" if not args.videos else
          f"wrote {P.rel(out)} ({ready} of {n} videos made)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
