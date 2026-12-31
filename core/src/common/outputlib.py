#!/usr/bin/env python3
"""outputlib.py: the output of a season: its finished films, in one folder that any other project may read. A library; the command for a person
is src/output.py, and the acceptance of a finished film (src/prod/accept.py piece) fills the folder by itself.

The folder is output/<season_id>/ in the project, the other end of the input page (input/<season_id>.md):
    script.md                  the movie script, as the Story writer locked it
    <episode_id>.mp4           one film for each episode: its newest finished version
    <episode_id>-cover.jpg     its cover: the film's thumbnail, or its first picture
    facts.md                   what a user of the films has to know: a JSON header for a program, a table for a person
(An episode with films for different platforms or in two formats has one of each: <episode_id>-<format>-<platforms>.mp4.)

The rules:
- only this library writes there, and only finished films: every check and every look of the house has passed them, and the producer's acceptance is
  on the record. Nothing waits for the owner: this is where they watch the films, and the page says of which one they have said OK;
- a film that is sent back (the owner's FIX, or a "revise" of the producer) or dropped (DROP) goes out at once, whatever else is wrong in the season. Its
  next version comes in when it is finished; until then an older one counts again only when the owner has said OK to it. A version that is dropped while
  it is being made changes nothing here: it never was the film;
- every file is a copy, held against its source by its hash. The work files stay where they are; when one was cleared away, the copy here stands for it;
- a film is the very file that was accepted: its hash stands in the record (in the finish report, for a film of before). What stood here is never
  changed: a mend is the next version;
- a file that somebody changed there by hand is never written over: it is named, and stays until it is moved away;
- what is wrong with one film holds up no other one: it is named (an error), and the others go in;
- a user needs nothing else of the project: the facts page says all that is known of a film (its lengths, its languages, what made it).
"""
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import header as H
import orderlib as O
import prodlib as P
import projectlib as PL
import records as R
import scriptlib as SL

FOLDER, FACTS, SCRIPT = "output", "facts.md", "script.md"
ACCEPTED, OWNER = "VP24 accept_piece", "VP26 route_notes"        # the functions that write the acceptance and the owner's word (src/prod/accept.py)
FINISHED = ("ready_for_owner", "approved")       # the status of a finished film: before, and after an OK of the owner
LOOKED = ' --looked "<panel by panel: what is seen>"'                      # no program measures a photo: its acceptance says what was looked at
# what the facts page takes over from a film's own header (piece.md), as it stands there
FROM_THE_FILM = ("format", "aspect", "measured", "settings", "uses", "ai_parts", "renderer", "engine", "storyboard", "change_type", "parent", "changed",
                 "change_note", "sources",
                 "effort", "made", "made_by")
IN_WORDS = {"visuals": "pictures", "sfx": "sounds"}                          # what a film's page calls its parts, for the reader of the facts


class OutputError(Exception):
    """Nothing is written: why."""


def folder_of(season_id, root=P.ROOT):
    return Path(root) / FOLDER / season_id


def page_of(season_id, root=P.ROOT):
    return folder_of(season_id, root) / FACTS


def sha1_of(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def read(season_id, root=P.ROOT):
    """The header of a season's facts page, or None."""
    page = page_of(season_id, root)
    h, problem = P.read_header(page) if page.is_file() else (None, None)
    return h if h and not problem and h.get("type") == "output" else None


def written(facts):
    """{name of a file the facts page names: its hash}: what this library put there the last time."""
    out = {}
    for film in (facts or {}).get("films") or []:
        out.update({f["file"]: f["sha1"] for f in film.get("files") or []})
    script = (facts or {}).get("script") or {}
    if script.get("file"):
        out[script["file"]] = script.get("sha1")
    return out


# ---------------------------------------------------------------- which films are finished
def report_of(film):
    """The page an acceptance is given to: the maker's report. A photo has none: its piece.md says it all."""
    page = Path(film) / "report.md"
    return page if page.is_file() else Path(film) / "piece.md"


def accepted(film, root=P.ROOT):
    """The record by which the producer accepted a film as finished, or None. It names the film's file; one of before names none, and holds as long as
    the maker's report is the one it was given to."""
    report = report_of(film)
    rec = R.latest(report, ACCEPTED, root)
    return rec if rec and rec.get("verdict") == "pass" and (rec.get("file_sha1") or R.passed(report, ACCEPTED, root)) else None


def panels_of(final):
    """{name: hash} of the panels of a photo (final: the first of them), which are all of it. (The hashes of records are the short ones, prodlib.sha1_of.)"""
    return {p.name: P.sha1_of(p) for p in sorted(Path(final).parent.glob("p[0-9]*.jpg"))}


def mark_of(film, header, root=P.ROOT):
    """What a record says of the film it is about: the hash of its file, and of a photo the hash of every panel. Of a film that was finished it is the file that went out,
    whatever lies there now. (When the file was cleared away: what the acceptance, or the finish report, said of it.)"""
    went = went_out(film, root)
    if went:
        return {key: went[key] for key in ("file_sha1", "panels") if went.get(key)}
    final = Path(film) / str((header.get("files") or {}).get("final"))
    if not final.is_file():
        said = the_file(Path(film), R.latest(report_of(film), ACCEPTED, root))
        return {"file_sha1": said} if said else {}
    return {"file_sha1": P.sha1_of(final), **({"panels": panels_of(final)} if header.get("format") == "photo" else {})}


def is_marked(film, header, rec):
    """True when a film is still the very file, and a photo still the very panels, that a record names."""
    final = Path(film) / str((header.get("files") or {}).get("final"))
    return final.is_file() and rec.get("file_sha1") == P.sha1_of(final) and rec.get("panels") in (None, panels_of(final))


def went_out(film, root=P.ROOT):
    """The last record that names the file which was finished as this film: its acceptance, or a word of the owner about it. None for a film that
    was never finished. That file is never changed any more: it stood in the output, and somebody may have taken it. (Records of before say less. An
    acceptance named no file: one that came after a word that sent the film back was given to the film as it was mended, under its own name, and no
    record says which file that is. And a DROP named the file of a version that nobody had accepted.)"""
    took, word, hit = (P.rel(report_of(film), root), ACCEPTED), (P.rel(Path(film) / "piece.md", root), OWNER), None
    was_accepted = P.season_process(P.series_of(Path(film).parent.name), root) != 3          # (a season without a locked script has no acceptances)
    for r in R.read(Path(film) / "piece.md"):
        about, verdict = (r.get("output"), r.get("function")), r.get("verdict")
        was_accepted = was_accepted or about == took and verdict == "pass"
        if about == took and verdict == "pass" and not r.get("file_sha1") and hit and hit.get("verdict") == "revise":
            hit = None
        elif about in (took, word) and r.get("file_sha1") and (was_accepted or verdict != "fail"):
            hit = r
    return dict(hit) if hit else None


def words_about(film, root=P.ROOT):
    """What was said against a finished film since it was last called good, oldest first: each FIX of the owner, each "revise" of the producer, as {"piece", "line" (of its
    records.jsonl), "who", "words", "date", "made"}. An OK or a DROP of the owner settles all of them; the acceptance of the same file once more settles the producer's own.
    (Before the records named the file, a film was mended under its own name: its next acceptance is the answer.)"""
    said, page, report = [], P.rel(Path(film) / "piece.md", root), P.rel(report_of(film), root)
    for line, r in enumerate(R.read(Path(film) / "piece.md"), 1):
        about, verdict = (r.get("output"), r.get("function")), r.get("verdict")
        who = "the owner" if about == (page, OWNER) else "the producer" if about == (report, ACCEPTED) else None
        if who == "the owner" and verdict != "revise":
            said = []
        elif who == "the producer" and verdict == "pass":
            said = [w for w in said if "answers" in r and w["who"] != who and not answered(w, [r])]
        elif who == "the owner" or who and r.get("file_sha1"):          # (a "revise" of a film that was not finished yet names no file: it is no word about a finished one)
            said.append({"piece": Path(film).name, "line": line, "who": who, "words": r.get("note"), "date": r.get("date"), "made": r.get("made") or {}})
    return said


def taken_back(film, header, root=P.ROOT):
    """Why a film that was finished is out of the output while its next version is owed: ("the owner" | "the producer", their last words), or None."""
    if header.get("status") != "in_progress":
        return None
    said = words_about(film, root)
    if said:
        return said[-1]["who"], said[-1]["words"]
    return ("the owner", None) if (header.get("owner") or {}).get("verdict") == "FIX" else None                 # (typed, before there were records)


def answered(word, accepted_after):
    """True when a newer version is the answer to a word: its acceptance names it ("answers"). (An acceptance of before names none: it answers what was said on an earlier day.)"""
    return any((word["piece"], word["line"]) in {(a.get("piece"), a.get("line")) for a in r["answers"]} if "answers" in r else str(r.get("date")) > str(word["date"])
               for r in accepted_after)


def in_words(words):
    """The words that are owed, one after the other, as they are told; numbered when there is more than one."""
    told = [f'{w["who"]} sent {w["piece"]} back ("{str(w["words"] or "-")[:300]}")' for w in words]
    return told[0] if len(told) == 1 else "; ".join(f"{n}: {t}" for n, t in enumerate(told, 1))


def owed_by(film, header, root=P.ROOT):
    """The words that this version has to answer: what its acceptance asks. Those about older versions (films_of, "back"); and those about itself only when no
    record names its file (it was sent back before the records did, and is mended under its own name)."""
    last = number_of(film) - bool(went_out(film, root))
    return [w for w in film_of(film, header, root)["back"] if number_of(w["film"]) <= last]


def said_after(words, film, header):
    """Those of the words that were said when this version's film was all made, and it is that very file still: it was not made with them in mind."""
    final = Path(film) / str((header.get("files") or {}).get("final"))
    late = [w for w in words if w["made"].get(Path(film).name)]
    return [w for w in late if w["made"][Path(film).name] == P.sha1_of(final)] if late and final.is_file() else []


def the_ok(film, header, root=P.ROOT):
    """The owner's OK of a film, or None while they have not said it. (An older record may say that an OK was given without a look at the film,
    "unseen": the word is still open then.)"""
    rec = R.latest(Path(film) / "piece.md", OWNER, root)
    if rec:
        return rec if rec.get("verdict") == "pass" and not rec.get("unseen") else None
    said = header.get("owner") or {}
    old = said.get("verdict") == "OK" and P.season_process(P.series_of(Path(film).parent.name), root) != 3      # made before the records
    return {"date": said.get("date"), "note": None} if old else None


def is_finished(film, header, root=P.ROOT):
    """True when a film is finished: a typed status alone proves nothing, the acceptance or the owner's OK is on the record."""
    return header.get("status") in FINISHED and bool(accepted(film, root) or the_ok(film, header, root))


def next_version(header):
    """The command that opens the next version of a film, which begins as this very one: a finished film is never changed, so every mend of it is one."""
    codes = ",".join((header.get("settings") or {}).get("for_platforms") or []) or "<codes>"
    return f"python3 src/prod/newpiece.py {header.get('storyboard')} --platforms {codes} --parent {header.get('id')} --note \"<what is mended>\""


def closed(film, header, root=P.ROOT):
    """Why nothing is made any more in the folder of this version, or None: it was finished, or the owner dropped it. Every program that would write
    there asks this first."""
    film, went = Path(film), went_out(film, root)
    if went or is_finished(film, header, root):
        day = (accepted(film, root) or went or the_ok(film, header, root) or {}).get("date")
        return (f"{film.name} was finished on {day}, and a finished film is never changed: it stood in the output, and somebody may have taken it. What is mended is "
                f"the next version, which begins as this film: {next_version(header)}")
    if header.get("status") == "dropped":
        word = R.latest(film / "piece.md", OWNER, root) or {}
        return (f"{film.name} was dropped by the owner on {word.get('date') or '-'} (\"{str(word.get('note') or '-')[:120]}\"): nothing is made of it any more. When they want it "
                f"after all, a new version goes on from it: {next_version(header)}")
    return None


def films_of(ep_dir, root=P.ROOT):
    """{(format, platforms): how that film of the episode stands}: an episode has one film for each format and each group of platforms (in whatever
    order somebody typed them), and each film has its versions. Every program that asks "is it finished", "what is owed" or "which version" asks here:
        "out"    (folder, header) of the version that counts: the newest finished one;
        "work"   (folder, header) of the newest version, while it is being made;
        "back"   the words that are still owed an answer, oldest first: each FIX of the owner and each "revise" of the producer about a finished version
                 (words_about, with its "film" and "header"), until a newer version is accepted that names it (answered);
        "typed"  (folder, header) of a version that says it is finished while no record does;
        "newest" (folder, header) of the newest version, whatever became of it;
        "dropped" the name of the version that was dropped after it had been finished.
    (None for what there is not; "back" is a list.) A version that was sent back, or dropped after it had been finished, turns the older ones down: they
    count again only with the owner's OK. One that was dropped while it was being made says nothing about the others."""
    out, passes = {}, {}
    for fmt, _, film in reversed(P.pieces_in(ep_dir)):
        h = P.read_header(film / "piece.md")[0]
        if not h:
            continue
        which = (fmt, "-".join(sorted((h.get("settings") or {}).get("for_platforms") or [])))
        at = out.setdefault(which, {**dict.fromkeys(("out", "work", "typed", "newest", "dropped")), "back": []})
        newer = passes.setdefault(which, [])                 # the acceptances of its newer versions, each with whether that version was dropped
        at["newest"] = at["newest"] or (film, h)
        if at["out"]:
            continue
        down, status = at["back"] or at["dropped"], h.get("status")
        if status == "dropped":
            at["dropped"] = at["dropped"] or (film.name if went_out(film, root) else None)
        elif taken_back(film, h, root):                      # (the words about an older version were said later: the newer one had answered what was said before it)
            said = words_about(film, root) or [{"piece": film.name, "line": 0, "who": "the owner", "words": None, "date": (h.get("owner") or {}).get("date"), "made": {}}]
            owed = any(not answered(w, [r for r, _ in newer]) for w in said)        # then its mend begins as this film, and what only a dropped version had answered is owed again
            at["back"] += [{**w, "film": film, "header": h} for w in said if owed and not answered(w, [r for r, gone in newer if not gone])]
        elif status in FINISHED:
            if the_ok(film, h, root) if down else is_finished(film, h, root):
                at["out"] = (film, h)
            elif not down:
                at["typed"] = at["typed"] or (film, h)
        elif not down:
            at["work"] = at["work"] or (film, h)
        page = P.rel(report_of(film), root)
        newer += [(r, status == "dropped") for r in R.read(film / "piece.md") if (r.get("output"), r.get("function"), r.get("verdict")) == (page, ACCEPTED, "pass")]
    return out


def asked_of(at):
    """The folder of the version of a film (films_of) that is asked for something now: the one that is being made; the one that was sent back last; the one whose acceptance is
    missing; else the one that counts, or the newest."""
    return at["work"][0] if at["work"] else at["back"][-1]["film"] if at["back"] else (at["typed"] or at["out"] or at["newest"])[0]


def film_of(film, header, root=P.ROOT):
    """How the film stands that this version is one of (films_of)."""
    return films_of(Path(film).parent, root)[(Path(film).name.split("-")[-2], "-".join(sorted((header.get("settings") or {}).get("for_platforms") or [])))]


def number_of(film):
    """3 of <episode>-<format>-v3."""
    return int(Path(film).name.rsplit("-v", 1)[1])


def the_file(film, *records):
    """The beginning of the hash of the file that was accepted, or None when nothing wrote it down."""
    said = next((rec["file_sha1"] for rec in records if rec and rec.get("file_sha1")), None)
    if said:
        return said
    f = film / "checks/finish.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("sha1") if f.is_file() else None
    except json.JSONDecodeError:
        return None


def files_of(film, header, name):
    """[(name in the output, the source, "copy" or "first picture")] of one film."""
    said = header.get("files") or {}
    final, thumb = film / str(said.get("final")), film / str(said.get("thumbnail"))
    if header.get("format") == "photo":                                             # a photo piece is all its panels
        return [(f"{name}-{p.name}", p, "copy") for p in sorted(final.parent.glob("p[0-9]*.jpg"))]
    cover = (f"{name}-cover.jpg", thumb, "copy") if said.get("thumbnail") and thumb.is_file() else (f"{name}-cover.jpg", final, "first picture")
    return [(f"{name}{final.suffix}", final, "copy"), cover]


def finished(season_id, root=P.ROOT):
    """([one dict for each film that counts, by episode], [what says it is finished, and no record does]). The newest finished version of each film
    counts (films_of). An episode that the locked script no longer has is no part of the season."""
    root, films, bad = Path(root), [], []
    by_record, script = P.season_process(season_id, root) == 3, SL.read_script(season_id, root)
    has = set(script["episodes"]) if script and script["lock"] == "locked" else None
    for no, ep_dir in P.episode_dirs(season_id, root):
        if has is not None and no not in has:
            continue
        ep = (P.read_header(ep_dir / "episode.md")[0] or {}) if (ep_dir / "episode.md").is_file() else {}
        there = films_of(ep_dir, root)
        for at in there.values():
            film, h = at["typed"] or (None, {})
            if film and (by_record or h.get("status") == "approved"):             # (of a season made before the records, it is known: they come in with the OK)
                bad.append(f"{film.name} says \"{h['status']}\", and neither its acceptance (python3 src/prod/accept.py piece {film.name} --by producer"
                           f"{LOOKED if h.get('format') == 'photo' else ''}) "
                           "nor an OK of the owner is on the record: it is left out")
        best = {key: at["out"] for key, at in there.items() if at["out"]}
        # while one of two films of an episode is mended, the other keeps its long name; a photo and a video never share one
        photo = [key[0] == "photo" for key, at in there.items() if at["out"] or at["back"] or at["dropped"]]
        for (fmt, group), (film, h) in sorted(best.items()):
            word, took, alone = the_ok(film, h, root), accepted(film, root), photo.count(fmt == "photo") < 2
            films.append({"no": no, "episode": ep_dir.name, "title": ep.get("title"), "logline": ep.get("logline"), "piece": film.name,
                          "dir": film, "header": h, "ok": word, "finished": (took or {}).get("date") or h.get("made"), "sha1": the_file(film, word, took),
                          "panels": next((r["panels"] for r in (word, took) if r and r.get("panels")), None),
                          "files": files_of(film, h, ep_dir.name if alone else "-".join(x for x in (ep_dir.name, fmt, group) if x))})
    return films, bad


# ---------------------------------------------------------------- the folder
def _same_film(film, sha):
    if film["panels"] and film["panels"] != panels_of(film["files"][0][1]):
        now = panels_of(film["files"][0][1])
        raise OutputError(f"{film['piece']}: {', '.join(sorted(n for n in {*now, *film['panels']} if now.get(n) != film['panels'].get(n)))} is not as it was accepted. A photo that went "
                          "out is never changed: bring those panels back (the output holds a copy of each), and what is mended becomes the next version (src/prod/newpiece.py)")
    if film["sha1"] and not sha.startswith(film["sha1"]):
        raise OutputError(f"{film['piece']}: {film['files'][0][1].name} is not the file that was accepted ({sha[:12]}; the record is about "
                          f"{film['sha1'][:12]}). A film that went out is never changed: bring that file back (the output holds a copy of it), and what is mended becomes "
                          "the next version (src/prod/newpiece.py)")


def _free(dest, want, was):
    """True when the file may be written; False when it is there already, as it should be."""
    if not dest.exists():
        return True
    have = sha1_of(dest)
    if have == want:
        return False
    if have != was:
        raise OutputError(f"{FOLDER}/{dest.parent.name}/{dest.name} was changed by hand, or somebody else put it there: move it away first")
    return True


def _plan(film, folder, was, row, root):
    """{name: (its source, how, the hash it must have, is it there already)} of one film; nothing is written yet. None: the film's work file was cleared
    away, and the copy that is here is the accepted file: it stays, with its row of the facts page. OutputError: why it cannot stand there."""
    if not film["files"] or not film["files"][0][1].is_file():
        said = {f["file"]: f["sha1"] for f in (row or {}).get("files") or []} if (row or {}).get("piece") == film["piece"] else {}
        name = next(iter(said), None)
        if name and (folder / name).is_file() and sha1_of(folder / name) == said[name] and said[name].startswith(film["sha1"] or said[name]):
            return None
        raise OutputError(f"{film['piece']} is finished, and its file is not there: {P.rel(film['files'][0][1] if film['files'] else film['dir'], root)}")
    out, sha = {}, sha1_of(film["files"][0][1])
    _same_film(film, sha)
    for name, src, how in film["files"]:
        if how == "copy":
            want = sha if src == film["files"][0][1] else sha1_of(src)
            out[name] = (src, how, want, not _free(folder / name, want, was.get(name)))
        else:                                                # a picture made from the film: it has no hash of its own before it is made
            there = not _free(folder / name, was.get(name), was.get(name))
            out[name] = (src, how, was.get(name) if there else None, there and (row or {}).get("piece") == film["piece"])
    return out


def _go_out(folder, files, got, left):
    """Our own copies that have no place here any more. One that somebody changed by hand is left, and named (left: what is said of it)."""
    for name, sha in files.items():
        f = folder / name
        if f.is_file() and sha1_of(f) == sha:
            f.unlink()
            got["took_out"].append(name)
        elif f.is_file():
            left(name)


def _put(dest, want, make):
    """Write a file whole or not at all: beside its place first, then held against its hash, then in one move."""
    part = dest.with_name(dest.name + ".part")
    try:
        make(part)
        got = sha1_of(part)
        if want and got != want:
            raise OutputError(f"the copy of {dest.name} is not the same as its source")
        os.replace(part, dest)
    finally:
        part.unlink(missing_ok=True)
    return got


def first_picture(video, to):
    """The first picture of a film as a JPG (the cover of a format whose cover is its first picture)."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", str(video), "-frames:v", "1", "-vf", P.AS_DRAWN, "-pix_fmt", "yuvj420p", "-q:v", "2",
                        "-f", "image2", str(to)],
                       capture_output=True, text=True)
    if r.returncode or not Path(to).is_file():
        raise OutputError(f"no first picture of {Path(video).name}: {(r.stderr.strip().splitlines() or ['ffmpeg wrote nothing'])[-1]}")


def fill(season_id, root=P.ROOT, day=None):
    """Write output/<season_id>/ as the films stand now. Returns {"films", "wrote", "took_out", "kept", "told", "bad"}: "bad" says what is not as it should be,
    and why; it holds up nothing else. A season with no finished film and no output yet stays without a folder."""
    root, folder, before = Path(root), folder_of(season_id, root), read(season_id, root)
    films, bad = finished(season_id, root)
    got = {"films": len(films), "wrote": [], "took_out": [], "kept": [], "told": [], "bad": bad}
    if not films and before is None:
        return got
    # what was sent back or dropped goes out first, whatever else is wrong: the page that is there loses its row
    gone = [f for f in (before or {}).get("films") or [] if _is_gone(f.get("piece"), root)]
    if gone:
        _go_out(folder, {x["file"]: x["sha1"] for f in gone for x in f.get("files") or []}, got,
                lambda name: bad.append(f"{FOLDER}/{season_id}/{name} was sent back or dropped, and somebody changed it by hand: it still stands there. Move it away"))
        before = {**before, "films": [f for f in before["films"] if f not in gone], "written": day or datetime.date.today().isoformat()}
        page_of(season_id, root).write_text(words(before), encoding="utf-8", newline="\n")
    script = SL.read_script(season_id, root)
    if script and script["lock"] != "locked":
        bad.append(f"the movie script of {season_id} is not locked as it stands: {SL.CHANGED if script['lock'] == 'changed' else 'its lock comes first'}. Nothing more is written until then")
        return {**got, "films": len((before or {}).get("films") or [])}
    was, rows = written(before), (before or {}).get("films") or []
    folder.mkdir(parents=True, exist_ok=True)
    wanted, stays = {}, {}                                   # name: (its source, how, the hash it must have, is it there already); a film: its row as it stood
    for film in films:                                       # first look, then write
        there = next((f for f in rows if f.get("episode") == film["episode"] and _one_film(f) == _one_film(film["header"])), None)
        try:
            plan = _plan(film, folder, was, there, root)
        except OutputError as e:
            bad.append(str(e))
            if there:                                        # what stands there for it stays: this version, or the one before it
                stays[film["piece"]] = there
            continue
        if plan is None:
            stays[film["piece"]] = {**there, "ok": _ok_of(film)}
            got["told"].append(f"{film['piece']}: its work file was cleared away; the copy here is the accepted film")
        else:
            wanted.update(plan)
    page = SL.script_path(season_id, root)
    if page:
        sha = sha1_of(page)
        try:
            wanted[SCRIPT] = (page, "copy", sha, not _free(folder / SCRIPT, sha, was.get(SCRIPT)))
        except OutputError as e:
            bad.append(str(e))
    have = {x["file"]: x["sha1"] for row in stays.values() for x in row.get("files") or []}
    if page and SCRIPT not in wanted and was.get(SCRIPT):
        have[SCRIPT] = was[SCRIPT]
    got["kept"] += list(have)
    for name, (src, how, sha, there) in wanted.items():
        if there:
            have[name] = sha
            got["kept"].append(name)
            continue
        try:
            have[name] = _put(folder / name, sha if how == "copy" else None,
                              (lambda to, src=src: shutil.copyfile(src, to)) if how == "copy" else (lambda to, src=src: first_picture(src, to)))
            got["wrote"].append(name)
        except OutputError as e:
            if how == "copy":
                raise
            got["told"].append(str(e))                       # a film without a cover is still the film
    _go_out(folder, {name: sha for name, sha in was.items() if name not in wanted and name not in have}, got,                   # an older name, an episode that was dropped
            lambda name: got["told"].append(f"{name} is no longer part of the output, and was changed by hand: it is left there"))
    known = {FACTS, *wanted, *have, *was, *(x["file"] for f in gone for x in f.get("files") or [])}
    other = sorted(p.name for p in folder.iterdir() if p.name not in known)
    if other:
        got["told"].append(f"not written by this program: {', '.join(other)}")
    films = [f for f in films if f["piece"] in stays or f["files"] and f["files"][0][0] in have]
    head = facts_of(season_id, films, have, script, root, day, stays)
    page_of(season_id, root).write_text(words(head), encoding="utf-8", newline="\n")
    return {**got, "films": len(films), "took_out": [name for name in got["took_out"] if name not in got["wrote"]]}          # (another version took its place)


def _is_gone(piece, root):
    """True when a film that stands on the facts page was sent back or dropped since."""
    film = P.id_path(str(piece), root)
    h = (P.read_header(film / "piece.md")[0] or {}) if film else {}
    return h.get("status") == "dropped" or bool(film and taken_back(film, h, root))


def _one_film(said):
    """Which film of its episode a header, or a row of the facts page, is about: (its format, its platforms)."""
    return said.get("format"), sorted((said.get("settings") or {}).get("for_platforms") or [])


def _ok_of(film):
    """What the facts page says of the owner's word: None, or {"date", "words", "rounds", "fix_reasons"}."""
    return {"date": film["ok"].get("date"), "words": film["ok"].get("note"), **{k: (film["header"].get("owner") or {}).get(k) for k in ("rounds", "fix_reasons")}} if film["ok"] else None


def check(season_id, root=P.ROOT):
    """[what is not as it should be] of a season's output: every file against its source, by its hash. Empty: whole."""
    films, bad = finished(season_id, root)
    facts, folder = read(season_id, root), folder_of(season_id, root)
    if facts is None:
        return bad + ([f"{FOLDER}/{season_id}/ is not written yet: {P.plural(len(films), 'finished film')}"] if films else [])
    was, out = written(facts), list(bad)
    said = state(season_id, root)
    if said and said[0] != "made":
        out.append(said[1])
    for name, sha in was.items():
        f = folder / name
        if not f.is_file():
            out.append(f"{name} is not there")
        elif sha1_of(f) != sha:
            out.append(f"{name} is not the file that was put there")
    for film in films:
        name, src, _ = film["files"][0] if film["files"] else (None, None, None)
        if not src or not src.is_file():                     # its work file was cleared away: the copy is held against the record
            row = next((f for f in facts.get("films") or [] if f.get("piece") == film["piece"]), None)
            if row and film["sha1"] and not row["files"][0]["sha1"].startswith(film["sha1"]):
                out.append(f"{row['files'][0]['file']} is not the file that was accepted")
            continue
        sha = sha1_of(src)
        if film["sha1"] and not sha.startswith(film["sha1"]) or film["panels"] and film["panels"] != panels_of(src):
            out.append(f"{film['piece']}: its work file is not the one that was accepted")
        elif was.get(name) and was[name] != sha:
            out.append(f"{name} is not the same as its source, {P.rel(src, root)}")
    return list(dict.fromkeys(out))


def state(season_id, root=P.ROOT):
    """(state, what is to be said) for the season's view (src/pipeline.py), or None while no film is finished. Quick: it compares names,
    lengths, the owner's words and the script; check() reads every file whole."""
    films, bad = finished(season_id, root)
    facts, folder = read(season_id, root), folder_of(season_id, root)
    if not films and not bad and facts is None:
        return None
    if bad:
        return "revise", bad[0]
    if facts is None:
        return "missing", f"{P.plural(len(films), 'finished film')}, not in the output yet"
    then = {f.get("piece"): f for f in facts.get("films") or []}
    now = [f["piece"] for f in films]
    if set(then) != set(now):
        new, gone = [p for p in now if p not in then], [p for p in then if p not in now]
        return "stale", "; ".join(x for x in (f"not in it yet: {', '.join(new)}" if new else "", f"sent back, dropped, or an older version: {', '.join(gone)}" if gone else "") if x)
    said = lambda ok: None if not ok or ok.get("unseen") else ok.get("words", ok.get("note"))                                    # noqa: E731
    late = [f["piece"] for f in films if said(then[f["piece"]].get("ok")) != said(f["ok"])]
    if late:
        return "stale", f"the owner's word on {', '.join(late)} is not on its page yet"
    for f in facts.get("films") or []:
        for one in f.get("files") or []:
            p = folder / one["file"]
            if not p.is_file() or p.stat().st_size != one.get("bytes"):
                return "stale", f"{one['file']} is not there as it was written"
    page = SL.script_path(season_id, root)
    if page and sha1_of(page) != (facts.get("script") or {}).get("sha1"):
        return "stale", "the script has a newer revision"
    planned = facts.get("episodes") or len(then)
    done, still = len({f["no"] for f in films}), sum(not f["ok"] for f in films)
    return "made", (f"{done} of {planned} episodes" if done < planned else P.plural(len(films), "film")) + (f"; {no_word_yet(still)}" if still else "")


def no_word_yet(n):
    """What is said of films the owner has not answered: a fact, and nothing waits for it."""
    return f"no word of the owner on {n} of them yet"


# ---------------------------------------------------------------- the facts page
def story_end(film, root=P.ROOT):
    """The second at which the story is over, for a film that closes on a calm end screen for the platform's own buttons (the platform fits it was
    made for say how long that is); None for a film that is story to its last picture, or whose fit has another version by now."""
    fits = {}
    for ref in (film.get("uses") or {}).get("platforms") or []:
        cid = O.id_of(ref)
        try:
            card = P.load_component("platform", cid, root)[0]
        except P.ComponentError:
            continue
        if ref == f"{cid}@{card.get('version')}":
            fits[cid] = (card.get(film.get("format")) or {}).get("story")
    tail, total = P.end_screen_of(fits), (film.get("measured") or {}).get("duration_s")
    return round(total - tail[0], 3) if tail and isinstance(total, (int, float)) else None


def shown(film):
    """What kind of film it is, and what a viewer sees in it, as its storyboard says: the tags (the hook, the gag, the topic, the ending), the
    captions in their order, the number of shots. Whoever posts films and counts which ones work needs them, and opens no storyboard."""
    h = film["header"]
    page = film["dir"].parent / f"{h.get('storyboard')}.md"
    if not page.is_file():
        return {"tags": None, "captions": None, "shots": None}
    in_quotes = lambda cell: next(iter(re.findall(r"[\"“](.*)[\"”]", cell or "", re.S)), (cell or "").strip())                      # noqa: E731
    try:
        rows = H.table(page, "Panels" if h.get("format") == "photo" else "Timing sheet")
    except ValueError:
        rows = []
    if h.get("format") == "photo":
        says = [{"at": n, "style": "panel", "text": in_quotes(r.get("text"))} for n, r in enumerate(rows, 1)]
        says, shots = [x for x in says if x["text"] not in ("", "-")], len(rows)
    else:
        track = lambda r: (r.get("track") or "").strip()                                                                             # noqa: E731
        says = [{"at": r.get("start"), "style": track(r)[5:].split("@")[0], "text": in_quotes(r.get("what"))} for r in rows if track(r).startswith("text:")]
        shots = sum(track(r) == "shot" for r in rows)
    return {"tags": (P.read_header(page)[0] or {}).get("tags"), "captions": says, "shots": shots or None}


def platform_name(ref, root=P.ROOT):
    """The name people use for an app ("TikTok"), from its card; the card's id when it says none."""
    try:
        return P.load_component("platform", O.id_of(ref), root)[0].get("platform") or O.id_of(ref)
    except P.ComponentError:
        return O.id_of(ref)


def theme_name(ref, root=P.ROOT):
    """A theme in words ("easy English for kids"), from the title of its card, or None (a season made without an order names no theme)."""
    try:
        page = P.component_path("theme", O.id_of(ref), root)
    except P.ComponentError:
        return None
    m = re.search(r"^# Theme: (.+?) \(`", page.read_text(encoding="utf-8"), re.M) if page.is_file() else None
    return m.group(1) if m else None


def heard(film):
    """The different sounds of a finished film, in the order they first come (their names in the sound script: "harp_string"), or None when no list is there."""
    try:
        cues = json.loads((film / "checks/cues.json").read_text(encoding="utf-8")).get("cues") or []
    except (OSError, ValueError, AttributeError):
        return None
    return list(dict.fromkeys(str(c.get("name")) for c in cues if isinstance(c, dict) and c.get("name")))


def facts_of(season_id, films, have, script, root, day=None, stays=None):
    """The header of the facts page. stays: {a film: its row as it stood}, of those whose copy here is left as it is."""
    root = Path(root)
    order, head = O.read(season_id, root)[0], (script or {}).get("header") or {}
    season = (P.read_header(root / "content" / season_id / "season.md")[0] or {}) if (root / "content" / season_id / "season.md").is_file() else {}
    told = lambda key: O.value(order, "shared", key) if order else (head.get("inputs") or {}).get(key)      # noqa: E731
    rows = []
    for f in films:
        if f["piece"] in (stays or {}):
            rows.append(stays[f["piece"]])
            continue
        h = f["header"]
        rows.append({"no": f["no"], "episode": f["episode"], "title": f["title"], "logline": f["logline"],
                     "files": [{"file": name, "sha1": have[name], "bytes": (folder_of(season_id, root) / name).stat().st_size}
                               for name, _, _ in f["files"] if name in have],
                     "finished": f["finished"],
                     "ok": _ok_of(f),                            # (null: the owner has not said OK yet)
                     "story_ends_s": story_end(h, root), **shown(f), "piece": f["piece"],
                     **{k: h.get(k) for k in FROM_THE_FILM}, "sounds": heard(f["dir"]),
                     "cover": {"copy": "a picture made for it", "first picture": "the film's first picture"}.get(next((how for name, _, how in f["files"] if name.endswith("-cover.jpg")), None))})
        settings = rows[-1].get("settings")
        if isinstance(settings, dict) and settings.get("voice_mode") == "none":              # (the way a voice would be made says nothing of a film without one)
            rows[-1]["settings"] = {**settings, "voice_source": "none"}
    lang, apps = told("language"), told("platforms") or head.get("platforms")
    return {"type": "output", "id": season_id, "title": head.get("title") or season.get("title"), "logline": season.get("logline"),
            "series": (PL.series(root) or {}).get("name"), "brand": O.brand_of(season_id), "story": head.get("story") or season.get("story"),
            "format": head.get("format") or season.get("format"), "asked_as": (told("purpose") or {}).get("run") or season.get("purpose"), "platforms": apps,
            "platform_names": [platform_name(x, root) for x in apps or []],
            "language": (lang or {}).get("text") if isinstance(lang, dict) else head.get("language"),
            "audience": told("audience") or head.get("theme"), "audience_name": theme_name(told("audience") or head.get("theme") or "-", root), "voice": told("voice") or head.get("voice"), "music": told("music") or season.get("music"),
            "product": told("product"), "outside_assets": O.value(order, "video_production", "outside_assets"),
            "script": {"file": SCRIPT, "revision": head.get("revision"), "sha1": have[SCRIPT]} if SCRIPT in have else None,
            "episodes": head.get("episodes") or season.get("episodes_planned"), "films": rows,
            "core": PL.version().get("version"), "written": day or datetime.date.today().isoformat()}


def _json(head):
    """The header with one fact per line: people read it too."""
    def flat(v):
        return json.dumps(v, ensure_ascii=False)
    lines = []
    for k, v in head.items():
        if k == "films":
            films = ",\n".join("    {\n" + ",\n".join(f"      {flat(a)}: {flat(b)}" for a, b in f.items()) + "\n    }" for f in v)
            lines.append(f'  "films": [\n{films}\n  ]' if v else '  "films": []')
        else:
            lines.append(f"  {flat(k)}: {flat(v)}")
    return "{\n" + ",\n".join(lines) + "\n}"


def clock(seconds):
    if not isinstance(seconds, (int, float)):
        return "-"
    s = int(round(seconds))
    return f"{s} s" if s < 60 else f"{s // 60}:{s % 60:02d}"


def version_of(film):
    """"v2" of <episode>-<format>-v2."""
    return str(film.get("piece") or "-").rsplit("-", 1)[-1]


def words(head):
    """The whole page: the header, and the same for a person."""
    films = head["films"]
    done = {f["no"] for f in films}
    rows = []
    for f in films:
        names = [x["file"] for x in f["files"]]
        cover = next((n for n in names if n.endswith("-cover.jpg")), None)
        rest = [n for n in names if n != cover]
        size = (f.get("measured") or {}).get("size") or []
        rows.append(f"| {f['no']} | {', '.join(f'`{n}`' for n in rest)} | {f['title'] or '-'} | {clock((f.get('measured') or {}).get('duration_s'))} "
                    f"| {' x '.join(str(x) for x in size) or '-'} | {f'`{cover}`' if cover else '-'} | {version_of(f)} | {('OK, ' + (f['ok']['date'] or '-')) if f['ok'] else 'none yet'} |")
    planned = head.get("episodes")
    left = [str(n) for n in range(1, (planned or 0) + 1) if n not in done]
    ai = [IN_WORDS.get(p, p) for p in dict.fromkeys(p for f in films for p in f.get("ai_parts") or [])]
    who = f"{head['audience_name']} (`{head['audience']}`)" if head.get("audience_name") else head["audience"]
    apps = [f"{name} (`{ref}`)" for name, ref in zip(head.get("platform_names") or head["platforms"] or [], head["platforms"] or [])]
    talk = [str(f["no"]) for f in films if f.get("captions")]
    known = [f"- **On screen:** the language is {head['language'] or 'not said'}; captions: {('in film ' + ', '.join(talk)) if talk else 'none'}; voice: {head['voice'] or 'not said'}; music: {head['music'] or 'not said'}.",
             f"- **Made for:** {', '.join(apps) or 'not said'}; the audience: {who or 'not said'}.",
             f"- **Made with AI:** {', '.join(ai) or 'not said'}. Say so where a platform asks for it.",
             f"- **From outside the house:** {head['outside_assets'] or 'not said'}. **A product or a link in it:** {head['product'] or 'not said'}."]
    if any(f.get("sounds") for f in films):
        known.append("- **What one hears:** the sounds of each film stand below by their names (`\"sounds\"`), and what the story asked for in `script.md`, the lines \"Sounds\".")
    first = [str(f["no"]) for f in films if f.get("cover") == "the film's first picture"]
    if first:
        known.append(f"- **The cover** is the film's own first picture{'' if len(first) == len(films) else ' in film ' + ', '.join(first) + '; else a picture made for it'}.")
    ends = [f for f in films if f.get("story_ends_s")]
    if ends:
        known.append(f"- **The end screen:** the story ends at {', '.join(clock(f['story_ends_s']) + ' (film ' + str(f['no']) + ')' for f in ends)}. After that comes a calm "
                     "picture for the platform's own buttons. For a platform without them, use a copy that is cut there.")
    for f in films:
        if f.get("change_type") == "fix" and f.get("parent"):
            known.append(f"- **Film {f['no']} is version {version_of(f)[1:]}.** What it mends: {str(f.get('change_note') or 'not said').rstrip('.')}.")
    still = [str(f["no"]) for f in films if not f["ok"]]
    if still:
        known.append(f"- **No word of the owner yet:** film {', '.join(still)}. Nothing waits for it: a film comes here when every check and every look of the house has passed it. "
                     "But Claude cannot hear: whoever uses such a film before the owner has watched it listens to it first.")
    if head.get("asked_as") == "test":
        known.append("- **Asked for as a test** (the input page says so). Its films were made with the same care as any other's.")
    if left:
        known.append(f"- **Not here:** episode {', '.join(left)}: no film of it is finished, or it was sent back and its next version is not finished yet.")
    of = f"{len(done)} of {planned} episodes are here" if planned and len(done) <= planned else f"{P.plural(len(films), 'film')} here"       # (more than planned: a newer revision of the script has fewer)
    return (f"<!-- The output of season {head['id']}. Written by src/output.py: a film comes in when it is finished, a newer version in the place of the older one, and one "
            f"that the owner sends back goes out. Nobody edits it. Another project takes what it needs from this folder, and reads nothing else of this project. -->\n\n"
            f"# Output: season `{head['id']}`" + (f", \"{head['title']}\"" if head.get("title") else "") + "\n\n"
            f"**{of}.** {head.get('logline') or ''}\n\n"
            f"| # | Film | Title | Length | Picture | Cover | Version | The owner's word |\n|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n\n"
            + ("The movie script, as it was locked: `" + head["script"]["file"] + f"` (revision {head['script']['revision'] or '-'}).\n\n" if head.get("script") else "")
            + "## What a user has to know\n" + "\n".join(known) + "\n\n## The same for a program\n\n```json\n" + _json(head) + "\n```\n")
