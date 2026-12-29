"""renderrec.py: the render's record. Which scene and which kit were the frames of a finished video drawn with, and which
script and which palette made its sound?

A library, for four programs (functions VP18 render, VP21 mix_master, VP22 qc, VP24 accept_piece):
- render.py, after a --frames render of a piece: `note` writes <piece>/checks/rendered.json (each render: its range, the
  scene's hash, the kit's hash) and <piece>/checks/rendered-prints.json: the small print (pictures.py) of one picture per
  beat, drawn at once at its full size, from the very kit that drew the frames;
- finish.py: `made_from` names the frames and the soundtrack the final file was mixed from (checks/finish.json "from");
- blocking.py --final: `compare` draws those pictures again, when the scene or the kit is another one now, and says which
  beats look otherwise, and where;
- accept.py piece: `stale` refuses a video whose frames are older than the scene or the kit, when it can be seen, and one
  whose render nobody recorded; `older_mix` one that was mixed before the last render or the last soundtrack;
- vcheck.py and hitcheck.py: `older_final`, the same question before they measure the finished file;
- accept.py piece, filmcheck.py and the season's view: `mended` finds a scene that was changed beside a film that was never
  drawn again: the piece's own files are others than those that drew the film;
- cuecheck.py and accept.py piece: `older_sound` refuses a soundtrack that is older than its script, the storyboard's
  moments or the kit's palette (the sound library writes <piece>/checks/sound.json when it writes the soundtrack).
Why: a finished video has to say which drawings it was made with, or an old file passes again after the kit has changed. An
addition to the kit that no beat of this video shows costs no new render: the pictures look the same. **That holds for the kit
alone.** Whoever changes the piece's own files means this very film, and one picture a beat does not show what was mended in the
middle of a turn: the film is rendered again, or somebody says why it stays (blocking.py --same).
One record is always of one scene and one kit: after a change the engine (its .stamp, its .prints) keeps only the frames that the new
scene and the new kit draw as before, number by number, and draws all the others again.

**The kit and the film may move while a film is rendered:** a film takes a quarter of an hour, the other lots hand in when they are
ready, and its maker mends the next line. So render.py draws it from a copy of the kit and of the piece's own files made when it
starts, and the record names that state.
**"Otherwise" is what an eye could see** (pictures.py, the measure rigcheck.py has too), on the pictures themselves, not on a
sheet of small ones: a sheet is a JPEG, and its packing makes more of the graphics card's noise than there is, so it calls
beats another drawing that are the same. The pictures at full size, unpacked, call none; and they find what is small and
real: a thin line left out, a colour three steps of 255 lighter, a part 8 px higher at its tip.
"""
import sys

sys.dont_write_bytecode = True

import json                              # noqa: E402
import tempfile                          # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import kitlib as K                       # noqa: E402
import pictures as PC                    # noqa: E402
import prodlib as P                      # noqa: E402

RECORD, PRINTS, SOUND = "rendered.json", "rendered-prints.json", "sound.json"
HASHES = ("scene_sha1", "rig_sha1")      # what a frame is drawn with
AGAIN = "render the video again (python3 src/prod/render.py --piece={} --frames), then finish.py, vcheck.py and blocking.py --final"
STAYS = "python3 src/prod/blocking.py {} --same \"<what was changed, and where you looked: a second, a beat, a file>\""


def now(pdir, root=P.ROOT):
    """What a frame of this piece is drawn with at this moment: the scene's hash, and the drawing kit's."""
    kit = K.of_season(Path(pdir).name, root)
    return {"scene_sha1": P.scene_sha1(pdir), "kit": kit["id"], "rig_sha1": K.rig_sha1(kit, root)}


def own_files(pdir):
    """{name: hash} of what the scene's hash is made of: the scene, its parts, the storyboard's moments. So a change has a name."""
    files = [Path(pdir) / "scene.js", *P.scene_parts(pdir), Path(pdir) / P.MOMENTS_JS]
    return {f.name: P.sha1_of(f) for f in files if f.is_file()}


def read(pdir, name=RECORD):
    try:
        return json.loads((Path(pdir) / "checks" / name).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None                      # rendered before this record existed, or not rendered


def in_range(row, t):
    """Whether a render drew the picture at this second."""
    return not row.get("range") or row["range"][0] <= t < row["range"][1]


def pictures(pdir, beats, scripts=None):
    """{read id: the small print of its picture}, drawn now at full size. beats: [(read id, t)]; scripts: the copy of the piece's own
    files that they are drawn from (note). RuntimeError, with the engine's words, when they cannot be drawn."""
    import rigcheck as RG                                        # (late: whoever only reads a record needs no drawing)
    with tempfile.TemporaryDirectory(prefix="rendered-") as tmp:
        try:
            files, _ = RG.render([f"--piece={Path(pdir).resolve()}", *([f"--scripts=piece/{Path(scripts).name}"] if scripts else [])], [t for _, t in beats], tmp)
        except SystemExit as e:
            raise RuntimeError(str(e)) from None
        return dict(zip((r for r, _ in beats), RG.each(lambda b: PC.small_print(PC.pixels(files[b[1]])), beats)))


def note(pdir, span, beats, root=P.ROOT, before=None, draw=pictures):
    """After a --frames render. span: None for the whole video, or (from, to) in seconds; beats: [(read id, t)]; before: now(),
    as it was when the render began, with "scripts": the folder of the copy that drew it (render.py), or without: then the piece's own
    files drew it, and when they are others now nobody knows which drew which frame. Returns the record."""
    checks = Path(pdir) / "checks"
    checks.mkdir(exist_ok=True)
    stamp = Path(pdir) / "renders" / "frames" / ".stamp"                          # the engine's own mark of what drew the frames
    scripts = (before or {}).get("scripts")
    drew = {k: v for k, v in before.items() if k != "scripts"} if scripts else now(pdir, root)
    row = {"range": list(span) if span else None, **drew, "stamp": stamp.read_text(encoding="utf-8").strip() if stamp.is_file() else None,
           "files": own_files(scripts or pdir)}
    if before and any(before.get(k) != row[k] for k in HASHES):                    # nobody knows which drew which frame
        row["changed_during"] = True
    rec, prints = read(pdir), read(pdir, PRINTS) or {}
    kept = span and rec and all(r.get(k) == row[k] for r in rec.get("renders") or [] for k in (*HASHES, "stamp"))
    if not kept:                         # a render of the whole, or a part after a change: the frames outside it may be missing now
        rec, prints = {"piece": Path(pdir).name, "renders": [], "beats": [{"read": r, "t": t} for r, t in beats]}, {}
    rec["renders"].append(row)
    (checks / PRINTS).unlink(missing_ok=True)
    (checks / RECORD).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    mine = [] if row.get("changed_during") else [(r, t) for r, t in beats if in_range(row, t)]
    prints.update((draw(pdir, mine, scripts) if scripts else draw(pdir, mine)) if mine else {})
    (checks / PRINTS).write_text("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v)}" for k, v in prints.items()) + "\n}\n", encoding="utf-8")
    return rec


def compare(pdir, beats, root=P.ROOT, draw=pictures):
    """The beats that the scene and the kit draw otherwise now than they drew the finished frames: {read id: where, in words},
    {} when none does; None when there is nothing to compare with (no record, other beats, or a beat without its small print),
    and while the scene goes on and no final file is mixed from these frames: the film is drawn again anyway (the blocked film
    is drawn once too, before the director looks). Nothing is drawn while the scene and the kit are the ones that drew the
    frames. A beat that differs is drawn a second time before it counts."""
    rec, old = read(pdir), read(pdir, PRINTS) or {}
    if not rec or not rec.get("renders") or rec.get("beats") != beats:
        return None
    is_now = now(pdir, root)
    if all(rec["renders"][-1].get(k) == is_now[k] for k in HASHES):
        return {}
    mixed = ((read(pdir, "finish.json") or {}).get("from") or {}).get("rendered")
    if any(b["read"] not in old for b in beats) or rec["renders"][-1].get("scene_sha1") != is_now["scene_sha1"] and mixed != made_from(pdir)["rendered"]:
        return None
    odd = [(b["read"], b["t"]) for b in beats]
    for _ in range(2):
        new = draw(pdir, odd) if odd else {}
        places = {r: PC.differs(old[r], new[r]) for r, _ in odd}
        odd = [(r, t) for r, t in odd if places[r]]
    return {r: PC.where(places[r]) for r, _ in odd}


def stale(pdir, final, root=P.ROOT):
    """What is wrong with the finished frames, or "". final: checks/final.json as it is (blocking.py --final)."""
    rec, again = read(pdir), AGAIN.format(Path(pdir).name)
    if not rec or not rec.get("renders"):
        h, _ = P.read_header(Path(pdir) / "piece.md")
        if ((h or {}).get("owner") or {}).get("verdict") == "OK":
            return ""                    # the owner passed it before this record existed
        return f"nothing says which scene and which kit drew the finished frames (no checks/{RECORD}): {again}"
    if any(r.get("changed_during") for r in rec["renders"]):
        return f"a file of the scene was changed while the video was being rendered: {again}"
    cur, beats = now(pdir, root), final.get("beats") or []
    lost = [b for b in beats if not any(in_range(r, b["t"]) for r in rec["renders"])]
    if lost:
        return f"{names(lost)} was not rendered since the last change of the scene or the kit (the engine took the older frames away): {again}"
    last = rec["renders"][-1]
    if all(last.get(k) == cur[k] for k in HASHES):
        return ""                        # drawn from the scene and the kit as they are
    if any(final.get(k) != cur[k] for k in HASHES):
        return ("the scene or the drawing kit changed after this video was rendered: run blocking.py --final again "
                "(it says which beats are drawn otherwise now)")
    unlike = final.get("unlike_render")
    if unlike is None:                   # no pictures of the render, or other beats than it had
        return f"the scene or the drawing kit changed after this video was rendered, and no picture of that render can be compared: {again}"
    bad = [b for b in beats if b["read"] in unlike]
    if bad:
        return f"the finished video shows older drawings: the scene or the kit draws {names(bad, unlike)} otherwise now: {again}"
    return ": ".join(mended(pdir, final))


def mended(pdir, final):
    """(what is wrong, what to do) when the piece's own files are others than those that drew its film, or (). A change of the kit
    alone is none. final: checks/final.json, as it is. When it is of this scene and says that no beat is drawn otherwise, the change
    may still lie between two of them, for its comparison is one picture a beat; then a word can settle it, too (word)."""
    last, scene, cid = last_render(pdir), P.scene_sha1(pdir), Path(pdir).name
    if last.get("scene_sha1") in (None, scene) or word(pdir, final):
        return ()
    was, is_now = last.get("files") or {}, own_files(pdir)
    odd = [n for n in dict.fromkeys([*is_now, *was]) if was.get(n) != is_now.get(n)] if was else []
    what, again = "the scene's own files changed after this video was rendered" + (f" ({', '.join(odd)})" if odd else ""), AGAIN.format(cid)
    if final.get("scene_sha1") != scene or final.get("unlike_render") != {}:
        return what, again
    return (f"{what}, and no beat's picture shows what: it may lie between two of them, and then the film does not have it",
            f"{again}; or say why the film stays: {STAYS.format(cid)}")


def last_render(pdir):
    return ((read(pdir) or {}).get("renders") or [{}])[-1]


def word(pdir, final):
    """Why a film stays although its scene's own files changed after the render ({"why", …}: blocking.py --same), while it is said of
    this scene and of that render; else None."""
    said = final.get("same") or {}
    return said if said.get("scene_sha1") == P.scene_sha1(pdir) and said.get("rendered") == last_render(pdir).get("scene_sha1") else None


def names(beats, where=(), most=12):
    """The beats in words: 'R4 (12.35 s)', and, when the comparison said where, 'R4 (12.35 s, at x 600-720, y 0-120)'."""
    said = [f"{b['read']} ({b['t']:g} s{', at ' + where[b['read']] if isinstance(where, dict) and where.get(b['read']) else ''})" for b in beats[:most]]
    return ", ".join(said) + (f" and {len(beats) - most} more" if len(beats) > most else "")


def made_from(pdir):
    """What a final file is mixed from, as it is now: {"rendered": the hash of the render's record, "sound": of the soundtrack}."""
    files = {"rendered": Path(pdir) / "checks" / RECORD, "sound": Path(pdir) / "renders" / "sound.wav"}
    return {k: P.sha1_of(f) if f.is_file() else None for k, f in files.items()}


def older_mix(pdir, finish):
    """What was made again after the final file was mixed, or "". finish: checks/finish.json."""
    was, is_now = finish.get("from"), made_from(pdir)
    if not was and (is_now["rendered"] or (Path(pdir) / "checks" / SOUND).is_file()):      # an old finish
        return ("checks/finish.json does not say what the final file was mixed from: it is older than the last render or the last "
                "soundtrack: run finish.py, then vcheck.py")
    words = {"rendered": "the frames were rendered", "sound": "the soundtrack was made"}
    odd = [words[k] for k in words if was and is_now[k] and was.get(k) != is_now[k]]
    return f"{' and '.join(odd)} again after the final file was mixed: run finish.py, then vcheck.py" if odd else ""


def older_final(pdir):
    """older_mix of the piece's own report, or "" when finish.py never made one: for whoever measures the finished file (vcheck.py,
    hitcheck.py): the numbers of the film before are no numbers of the film as it is."""
    finish = read(pdir, "finish.json")
    return older_mix(pdir, finish) if finish else ""


def older_sound(pdir, root=P.ROOT):
    """What changed since the soundtrack was made, or "". A video with a render's record has a soundtrack that says what
    made it (sfxlib.py note_soundtrack); an older one has no such record and is not asked. The words name each file's hash
    as it is now: a sign-off on them (cuecheck.py's error, VP31) stands for this change only."""
    pdir, again = Path(pdir), "run the piece's sound.py again, then cuecheck.py (and finish.py and vcheck.py when it sounds otherwise)"
    wav, f = pdir / "renders" / "sound.wav", pdir / "checks" / SOUND
    if not wav.is_file():
        return ""
    try:
        rec = json.loads(f.read_text(encoding="utf-8"))
        made = dict(rec["made_from"])
    except (OSError, ValueError, KeyError, TypeError):
        return f"nothing says which script and which palette made the soundtrack (no checks/{SOUND}): {again}" if read(pdir) else ""
    if rec.get("wav") != P.sha1_of(wav):
        return f"renders/sound.wav is not the one the sound script wrote last (it is {P.sha1_of(wav)} now): {again}"
    for name in ("sound.py", P.MOMENTS_JSON, P.EVENTS_JSON):    # a table of moments that came after the soundtrack counts too
        if (pdir / name).is_file():
            made.setdefault(name, None)
    at = {name: (Path(root) if name.startswith("components/") else pdir) / name for name in made}
    is_now = {name: P.sha1_of(p) if p.is_file() else None for name, p in at.items()}
    odd = [f"{name} ({is_now[name] or 'gone'} now)" for name in made if made[name] != is_now[name]]
    import events as EV                                         # (late: only a piece whose picture names its events is asked)
    return f"{' and '.join(odd)} changed after the soundtrack was made: {again}" if odd else EV.older(pdir, root)
