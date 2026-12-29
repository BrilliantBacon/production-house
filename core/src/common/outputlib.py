#!/usr/bin/env python3
"""outputlib.py: the output of a season: what the owner has passed, in one folder that any other project may read. A library; the command
for a person is src/output.py, and the owner's OK (src/prod/accept.py owner) fills the folder by itself.

The folder is output/<season_id>/ in the project, the other end of the input page (input/<season_id>.md):
    script.md                  the movie script, as the Story writer locked it
    <episode_id>.mp4           one film for each episode: the newest version with the owner's OK
    <episode_id>-cover.jpg     its cover: the film's thumbnail, or its first picture
    facts.md                   what a user of the films has to know: a JSON header for a program, a table for a person
(An episode with films for different platforms or in two formats has one of each: <episode_id>-<format>-<platforms>.mp4.)

The rules:
- only this library writes there, and only what the owner has passed. A film without the OK is never in it; one that loses the OK goes out;
- every file is a copy, held against its source by its hash. The work files stay where they are and may go on changing;
- a film is the very file the owner saw: its hash stands in the owner's record (in the finish report, for a film of before);
- an OK that was given before anybody could watch the film, or that was passed on, is said to be that ("unseen"), here and on the page;
- a file that somebody changed there by hand is never written over: it is named, and nothing is written until it is moved away;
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
OWNER = "VP26 route_notes"                       # the function that writes the owner's word (src/prod/accept.py)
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


# ---------------------------------------------------------------- what the owner has passed
def the_ok(film, header, root):
    """(the owner's record of a film, None), or (None, why its status proves nothing)."""
    rec = R.latest(film / "piece.md", OWNER, root)
    if rec and rec.get("verdict") == "pass":
        return rec, None
    said = header.get("owner") or {}
    if rec is None and said.get("verdict") == "OK" and P.season_process(P.series_of(film.parent.name), root) != 3:      # made before the records
        return {"date": said.get("date"), "note": None}, None
    return None, f"{film.name} says \"approved\", and the owner's OK is not on the record (python3 src/prod/accept.py owner {film.name} OK --note …)"


def seen(film, rec):
    """The beginning of the hash of the file the owner saw, or None when nothing wrote it down."""
    if rec.get("file_sha1"):
        return rec["file_sha1"]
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


def passed(season_id, root=P.ROOT):
    """([one dict for each film with the owner's OK, by episode], [what is wrong with one of them]). The newest version counts, for each
    format and each group of platforms of an episode."""
    root, films, bad = Path(root), [], []
    for no, ep_dir in P.episode_dirs(season_id, root):
        best = {}
        for fmt, _, film in P.pieces_in(ep_dir):
            h = P.read_header(film / "piece.md")[0] or {}
            if h.get("status") == "approved":
                best[(fmt, "-".join((h.get("settings") or {}).get("for_platforms") or []))] = (film, h)
        ep = (P.read_header(ep_dir / "episode.md")[0] or {}) if (ep_dir / "episode.md").is_file() else {}
        for (fmt, group), (film, h) in sorted(best.items()):
            rec, why = the_ok(film, h, root)
            files = files_of(film, h, ep_dir.name if len(best) == 1 else "-".join(x for x in (ep_dir.name, fmt, group) if x))
            if not why and (not files or not files[0][1].is_file()):
                why = f"{film.name} has the owner's OK, and its file is not there: {P.rel(files[0][1] if files else film, root)}"
            if why:
                bad.append(why)
                continue
            films.append({"no": no, "episode": ep_dir.name, "title": ep.get("title"), "logline": ep.get("logline"), "piece": h.get("id"),
                          "dir": film, "header": h, "ok": rec, "seen": seen(film, rec) if fmt != "photo" else None, "files": files})
    return films, bad


# ---------------------------------------------------------------- the folder
def _same_film(film, sha):
    if film["seen"] and not sha.startswith(film["seen"]):
        raise OutputError(f"{film['piece']}: {film['files'][0][1].name} is not the file the owner saw ({sha[:12]}; the owner's OK is about "
                          f"{film['seen']}). The owner sees it as it is now, or the file is brought back")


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
    """Write output/<season_id>/ as the owner's word stands now. Returns {"films", "wrote", "took_out", "kept", "told"}. OutputError: nothing
    more is written, and why. A season with no film passed and no output yet stays without a folder."""
    root, folder, before = Path(root), folder_of(season_id, root), read(season_id, root)
    films, bad = passed(season_id, root)
    if bad:
        raise OutputError("; ".join(bad))
    got = {"films": len(films), "wrote": [], "took_out": [], "kept": [], "told": []}
    if not films and before is None:
        return got
    script = SL.read_script(season_id, root)
    if script and script["lock"] != "locked":
        raise OutputError(f"the movie script of {season_id} is not locked as it stands: {SL.CHANGED if script['lock'] == 'changed' else 'its lock comes first'}")
    was = written(before)
    folder.mkdir(parents=True, exist_ok=True)
    same = {film.get("piece") for film in (before or {}).get("films") or []}
    wanted, shas = {}, {}                                    # name: (its source, how, the hash it must have, is it there already)
    for film in films:                                       # first look, then write: a file changed by hand stops everything
        for name, src, how in film["files"]:
            if src not in shas:
                shas[src] = sha1_of(src)
            if how == "copy":
                wanted[name] = (src, how, shas[src], not _free(folder / name, shas[src], was.get(name)))
            else:                                            # a picture made from the film: it has no hash of its own before it is made
                there = not _free(folder / name, was.get(name), was.get(name))
                wanted[name] = (src, how, was.get(name) if there else None, there and film["piece"] in same)
        _same_film(film, shas[film["files"][0][1]])
    page = SL.script_path(season_id, root)
    if page:
        sha = sha1_of(page)
        wanted[SCRIPT] = (page, "copy", sha, not _free(folder / SCRIPT, sha, was.get(SCRIPT)))
    have = {}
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
    for name, sha in was.items():                            # a film that lost its OK, an older name: our own copy goes out
        f = folder / name
        if name not in wanted and f.is_file():
            if sha1_of(f) == sha:
                f.unlink()
                got["took_out"].append(name)
            else:
                got["told"].append(f"{name} is no longer part of the output, and was changed by hand: it is left there")
    other = sorted(p.name for p in folder.iterdir() if p.name not in wanted and p.name != FACTS and p.name not in was)
    if other:
        got["told"].append(f"not written by this program: {', '.join(other)}")
    head = facts_of(season_id, films, have, script, root, day)
    page_of(season_id, root).write_text(words(head), encoding="utf-8", newline="\n")
    return got


def check(season_id, root=P.ROOT):
    """[what is not as it should be] of a season's output: every file against its source, by its hash. Empty: whole."""
    films, bad = passed(season_id, root)
    facts, folder = read(season_id, root), folder_of(season_id, root)
    if facts is None:
        return bad + ([f"{FOLDER}/{season_id}/ is not written yet: {len(films)} films have the owner's OK"] if films else [])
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
        name, src, _ = film["files"][0]
        sha = sha1_of(src)
        if film["seen"] and not sha.startswith(film["seen"]):
            out.append(f"{film['piece']}: its work file is not the one the owner saw")
        elif was.get(name) and was[name] != sha:
            out.append(f"{name} is not the same as its source, {P.rel(src, root)}")
    return list(dict.fromkeys(out))


def state(season_id, root=P.ROOT):
    """(state, what is to be said) for the season's view (src/pipeline.py), or None while nothing has the OK. Quick: it compares names,
    lengths and the script; check() reads every file whole."""
    films, bad = passed(season_id, root)
    facts, folder = read(season_id, root), folder_of(season_id, root)
    if not films and not bad and facts is None:
        return None
    if bad:
        return "revise", bad[0]
    if facts is None:
        return "missing", f"{P.plural(len(films), 'film')} with the owner's OK, not in the output yet"
    then = {f.get("piece"): f for f in facts.get("films") or []}
    now = [f["piece"] for f in films]
    if set(then) != set(now):
        new, gone = [p for p in now if p not in then], [p for p in then if p not in now]
        return "stale", "; ".join(x for x in (f"not in it yet: {', '.join(new)}" if new else "", f"no longer passed, or an older version: {', '.join(gone)}" if gone else "") if x)
    for f in facts.get("films") or []:
        for one in f.get("files") or []:
            p = folder / one["file"]
            if not p.is_file() or p.stat().st_size != one.get("bytes"):
                return "stale", f"{one['file']} is not there as it was written"
    page = SL.script_path(season_id, root)
    if page and sha1_of(page) != (facts.get("script") or {}).get("sha1"):
        return "stale", "the script has a newer revision"
    planned = facts.get("episodes") or len(then)
    done, blind = len({f["no"] for f in films}), sum(bool(f["ok"].get("unseen")) for f in films)
    return "made", (f"{done} of {planned} episodes" if done < planned else P.plural(len(films), "film")) + (f"; {blind} not watched by the owner yet" if blind else "")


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
    """A theme in words ("easy English for kids"), from the title of its card."""
    page = P.component_path("theme", O.id_of(ref), root)
    m = re.search(r"^# Theme: (.+?) \(`", page.read_text(encoding="utf-8"), re.M) if page.is_file() else None
    return m.group(1) if m else None


def heard(film):
    """The different sounds of a finished film, in the order they first come (their names in the sound script: "harp_string"), or None when no list is there."""
    try:
        cues = json.loads((film / "checks/cues.json").read_text(encoding="utf-8")).get("cues") or []
    except (OSError, ValueError, AttributeError):
        return None
    return list(dict.fromkeys(str(c.get("name")) for c in cues if isinstance(c, dict) and c.get("name")))


def facts_of(season_id, films, have, script, root, day=None):
    """The header of the facts page."""
    root = Path(root)
    order, head = O.read(season_id, root)[0], (script or {}).get("header") or {}
    season = (P.read_header(root / "content" / season_id / "season.md")[0] or {}) if (root / "content" / season_id / "season.md").is_file() else {}
    told = lambda key: O.value(order, "shared", key) if order else (head.get("inputs") or {}).get(key)      # noqa: E731
    rows = []
    for f in films:
        h = f["header"]
        rows.append({"no": f["no"], "episode": f["episode"], "title": f["title"], "logline": f["logline"],
                     "files": [{"file": name, "sha1": have[name], "bytes": (folder_of(season_id, root) / name).stat().st_size}
                               for name, _, _ in f["files"] if name in have],
                     "ok": {"date": f["ok"].get("date"), "words": f["ok"].get("note"), **{k: (h.get("owner") or {}).get(k) for k in ("rounds", "fix_reasons")},
                            **({"unseen": f["ok"]["unseen"]} if f["ok"].get("unseen") else {})},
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
                    f"| {' x '.join(str(x) for x in size) or '-'} | {f'`{cover}`' if cover else '-'} | {f['ok']['date'] or '-'}{', not watched' if f['ok'].get('unseen') else ''} |")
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
        if f["ok"].get("unseen"):
            known.append(f"- **Not watched yet:** the OK of film {f['no']} was given without a look at it ({f['ok']['unseen']}). Before you use this film, let the owner "
                         "watch it and listen to it: only then is it passed like the others, and this line goes away.")
    if head.get("asked_as") == "test":
        known.append("- **Asked for as a test** (the input page says so). What the owner passed is as good as in any other season.")
    if left:
        known.append(f"- **Not here yet:** episode {', '.join(left)}: no film of it has the owner's OK.")
    of = f"{len(done)} of {planned} episodes have" if planned else f"{P.plural(len(films), 'film')} with"
    return (f"<!-- The output of season {head['id']}. Written by src/output.py from what the owner has passed; it is written again at every OK, so "
            f"nobody edits it. Another project takes what it needs from this folder, and reads nothing else of this project. -->\n\n"
            f"# Output: season `{head['id']}`" + (f", \"{head['title']}\"" if head.get("title") else "") + "\n\n"
            f"**{of} the owner's OK.** {head.get('logline') or ''}\n\n"
            f"| # | Film | Title | Length | Picture | Cover | The owner's OK |\n|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n\n"
            + ("The movie script, as it was locked: `" + head["script"]["file"] + f"` (revision {head['script']['revision'] or '-'}).\n\n" if head.get("script") else "")
            + "## What a user has to know\n" + "\n".join(known) + "\n\n## The same for a program\n\n```json\n" + _json(head) + "\n```\n")
