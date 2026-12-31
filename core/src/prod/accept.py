#!/usr/bin/env python3
"""accept.py: record an approval of Video production, after checking by program what must be true first
(plan/production/video-production.md: the approvals VP3, VP8, VP12, VP16, VP24, and the owner's verdict, VP26).

usage:
    python3 src/prod/accept.py staging    <season_id | episode_id>    --by producer
    python3 src/prod/accept.py build      <season_id> <lot>           --by director   [--not-met "<why it needs no meeting>"]
    python3 src/prod/accept.py storyboard <storyboard_id | file>      --by producer   [--ahead "<why this film may begin before its lots are finished>"]
    python3 src/prod/accept.py blocking   <content_id>                --by director   [--accept-failed "P8: <why>; P20: <why>"]
    python3 src/prod/accept.py blocking   <content_id>                --by director --verdict revise --note "<the notes>" --change "R4, R7"
    python3 src/prod/accept.py blocking   <content_id>                --by producer --second-look --note "<each note, and the beat that answers it>"
    python3 src/prod/accept.py piece      <content_id>                --by producer   [--looked "P7 at 21.50: <what is seen there>"]
    python3 src/prod/accept.py owner      <content_id> OK|FIX|DROP    --note "<the owner's words>" [--reason sound,timing,…]
  every form but `owner`: [--verdict pass|revise] (default pass) [--note "<text>"] [--date YYYY-MM-DD]
                          [--own-work "<why nobody else looks at it>"]   with --by producer | maker: who passes it made it himself

What each one checks before a pass:
- staging:    content/<season_id>/staging.md was made from the script's revision as it is now.
              An episode's own page (a format whose rules say "episode_staging"): the season's sheet has its pass; the page is of
              the episode as the script has it now, has nothing left to fill in, and its table of what changes names every beat.
- build:      build/report-<lot>.md exists; build/check-<lot>.json (rigcheck.py --report) has no error; and
              build/handles-<lot>.json (kitcheck.py) has no error and is of the kit and of the lot's handles file
              (build/<lot>/handles.md) as they are now: every drawn part can be measured, placed and sized by a scene,
              or the handles file says why it has no handle. In a season with a scene-kit lot, its things stood on the
              meeting sheet beside the others (build/meeting.md, lots.py), and what went back to it is mended;
              --not-met "<why>" for a lot that needs no meeting. A lot that draws nothing is asked for its hits alone. A film
              that a lot lays out (its order's "layout", or a layout in its folder) holds with 0 errors of layout.py; a lot that
              does nothing else is asked for nothing of the drawing kit.
- storyboard: sbcheck.py prints 0 errors on the file as it is now; and the staging, the build orders and the build stand: of the
              whole season, or, in a season that is made episode by episode, of what the storyboard's own episode needs; and no
              lot owes what a newer revision of the script changed of it (pre_production_open). A page whose video has passed its
              blocking, and that changed since only in its rulings, its moments, its contacts or its numbers, is asked for nothing
              of the build (settled_page).
              --ahead: a film that is laid out begins when all that it uses itself is ready, and not when the last lot has made
              the last thing for the other films. The proof is the film's own: no line of its page waits for a call, a
              camera, a still or a sound; its needs list has no open gap; its layout holds, with no stand-in left. The lots that
              are still open are written into the record, and `piece` asks for their pass before the film goes out.
- blocking:   checks/blocking.json (blocking.py) is of the scene as it is now, and every claim holds (probe.py). When
              the picture is right and a claim's number on paper was a guess, the director accepts the claim:
              --accept-failed "P8: <why the picture is right>", each claim by its id, a colon and what is seen. A failing claim
              that is not named so is not accepted, and the pass is refused. The pass sets each accepted claim's
              number from the measured frame (claims.hold) and writes it in the record ("held"): the finished scene is
              held to it (blocking.py --final), and the storyboard is not edited. A failed claim no number can hold (two
              things that touch at 0 px, a thing that is not on the frame, left of, clear of …) is listed as "not_held":
              it is held by a look, on the finished scene too (`piece`, below).
              A `revise` keeps the sheets the director saw (checks/blocking-look<n>.jpg, -beside.jpg, .json). A claim whose
              picture is right is accepted at this look too: --accept-failed "P8: <why the picture is right>" (each claim
              by its id and a colon). The record keeps it as a pass does, and the mended pack is judged by it
              (probe.py), so nobody is called a second time for it; when the mend changes that claim's beat, the
              acceptance is void and the claim fails again. A failing claim that is not accepted is named with WARN.
              --change "R4, R7", or the notes' own last line "Change: R4, R7" (or one such line per segment), says which beats
              the mend has to change; the notes may name other beats too (to keep, to compare with). Without either every beat
              the notes name has to change.
              The second look, at the maker's mend, may be the producer's (--by producer --second-look): only after the
              director's `revise`, with blockdiff.py's report of the pack as it is now against that last look, with no
              failed claim, and with a note that names each of the director's notes and the beat that answers it. The
              storyboard must be the one the director saw (not restaged since), and the beats that changed must be
              exactly the ones the director asked to change. Anything else is the director's look again.
- piece:      the blocking was passed; the claims, the cue check and the video check (probe.json, cuecheck.json,
              vcheck.json) have no error; the maker's report.md is there; the final file exists and is the one
              finish.sh measured (checks/finish.json). It is not the file the owner sent back, and a film that went into the
              output before is still that very file (what is mended is the next version); it was mixed from the last
              frames and the last soundtrack; its frames were drawn with the scene and the kit as they are now, and its
              soundtrack made with the script, the moments and the palette as they are now (checks/rendered.json and
              sound.json, renderrec.py). A claim the director accepted and no number can hold is looked at
              on the finished scene (checks/final-looks.jpg, or the video at that second), and what is seen there is
              said: --looked "<claim> at <second>: <what is seen there>"; the record keeps it.
              A version that answers words of the owner (or a finished film that the producer took back) says what became of each of
              them: --mended "<what is seen now, at which second>", and its record names the words it answers. A version that the
              owner dropped is refused.
              A photo: no program measures one. Its panels are all there, its piece.md says who made them, and --looked says what is
              seen on each (maker-checklist.md §4); its record stands on piece.md, and names every panel.
              Then it fills the piece.md header: `measured` from the finish report, `engine` from git and the piece's
              own source files, `effort`, `made` and `made_by` from the maker's report; and it sets the status
              `ready_for_owner`: the film is finished.
              Then it writes the season's output (output/<season_id>/, src/common/outputlib.py): the script, the newest finished
              film of each episode, its cover, the facts page. That folder is what another project takes, and where the owner
              watches the films. Nothing waits for them. A fault that is found later: --verdict revise --note "<what>" takes the film
              out again, and the next version mends it.
- owner:      nothing: the owner's word is the verdict, whenever it comes. It writes the words into piece.md ("Owner notes")
              and sets the status: OK -> approved, DROP -> dropped, FIX -> in_progress. The record names the file the owner saw.
              The output follows: an OK stands on its facts page; a film that is sent back or dropped goes out at once. The mend of
              a FIX is the next version, which begins as this film (newpiece.py) and goes into the output when it is finished; when a
              newer version is being made already, the words go into that one (its piece.md, "change_note"). A FIX of a version that a newer
              finished one has replaced is refused: the owner watches the film that stands in the output.
The programs serve the work (video-production.md, rule 7): when a check fails because the tool cannot measure
something that is right, the limit is logged (toollimit.py, VP30) and the check is signed off (waive.py, VP31);
`storyboard` and `piece` then take the signed-off errors as settled and name the limit in their record. `build` and
`piece` refuse while the report names a tool limit that is not in the register yet.
A record names who really looked. Where nobody but the maker can (a very small crew), the pass says so (--own-work), and the
season's view shows it: a record "by director" that no director gave is worth less than none.
A record is one line in `records.jsonl` beside the page (src/common/records.py). A pass carries the page's content
hash: a storyboard changed after its approval is no longer approved. Nobody types a status by hand.

Output: 'PASS|REVISE <what> <id> …' or 'ERROR accept …'; the last line is JSON.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import shutil                            # noqa: E402
import hashlib                           # noqa: E402
import json                              # noqa: E402
import os                                # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
import textwrap                          # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import assets as AS                      # noqa: E402
import blockdiff as BD                   # noqa: E402
import blocking as BL                    # noqa: E402
import breakdown as BR                   # noqa: E402
import claims as C                       # noqa: E402
import cuecheck as CC                    # noqa: E402
import desk as DK                        # noqa: E402
import events as EV                      # noqa: E402
import header as H                       # noqa: E402
import herocheck as HC                   # noqa: E402
import hitcheck as HI                    # noqa: E402
import kitcheck as KC                    # noqa: E402
import kitlib as K                       # noqa: E402
import layout as LY                      # noqa: E402
import lots as LO                        # noqa: E402
import needs as ND                       # noqa: E402
import outputlib as OUT                  # noqa: E402
import renderrec as RR                   # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import rigcheck                          # noqa: E402
import review as RV                      # noqa: E402
import scriptlib as SL                   # noqa: E402
import staging as SG                     # noqa: E402
import toollimit as TL                   # noqa: E402
import waive as WV                       # noqa: E402

FUNCTIONS = {"staging": "VP3 approve_staging", "build": P.BUILD_APPROVE, "storyboard": P.SB_APPROVE,
             "blocking": "VP16 approve_blocking", "piece": "VP24 accept_piece", "owner": "VP26 route_notes"}
OWNER_STATUS = {"OK": "approved", "DROP": "dropped", "FIX": "in_progress"}
FIX_REASONS = ("sound", "timing", "visual", "text", "story", "voice", "music", "length", "other")
BY = {"staging": "producer", "build": "director", "storyboard": "producer", "blocking": "director", "piece": "producer"}
OWN = ("producer", "maker")                                          # who may pass his own work, and says so (--own-work)
MEASURED = ("duration_s", "frames", "fps", "size", "lufs", "tp_db", "frame0_ratio")   # from checks/finish.json
NOT_SOURCE = ("renders", "checks", "__pycache__")                 # folders of a piece that are not its source
NOT_SOURCE_FILES = ("piece.md", "report.md", "review.md", "records.jsonl")


HINT = ("; if the work is right and the tool cannot measure it, that is a tool limit: log it (toollimit.py) and sign the "
        "check off (waive.py): plan/production/video-production.md, rule 7")


class Refuse(Exception):
    pass


def limits_logged(report):
    """A report's "Tool limits" rows must be in the register before the report is approved (VP30): every limit an
    agent met is recorded, none is lost in a report."""
    try:
        new = TL.unlogged(report)
    except ValueError as e:
        raise Refuse(str(e))
    if new:
        raise Refuse(f"{P.rel(report)} names {P.plural(len(new), 'tool limit')} that {'is' if len(new) == 1 else 'are'} not in the "
                     f"register yet: python3 src/prod/toollimit.py from-report … (VP30)")
    return TL.of_report(report)


def read_json(path, what):
    if not Path(path).is_file():
        raise Refuse(f"no {what} ({P.rel(path)})")
    return json.loads(Path(path).read_text(encoding="utf-8"))


def set_header(path, changes):
    """Rewrite fields of a file's JSON header (its first ```json block), keeping the rest of the file."""
    text = Path(path).read_text(encoding="utf-8")
    m = re.search(r"```json\n(.*?)\n```", text, re.S)
    h = json.loads(m.group(1))
    h.update(changes)
    Path(path).write_text(text[:m.start(1)] + P.dump_header(h) + text[m.end(1):], encoding="utf-8")
    return h


def git(*args):
    """What git says of the project, or None when it says nothing or is not there."""
    r = subprocess.run(["git", "-C", str(P.ROOT), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def is_source(rel):
    """Whether a file of a piece's folder (its path in there) is the piece's own source: nothing that is made from it, or written about it."""
    return rel.parts[0] not in NOT_SOURCE and "__pycache__" not in rel.parts and rel.name not in NOT_SOURCE_FILES


def not_in_git(pdir):
    """(the files a film is made from that the project's last commit does not hold as they are now, those of them that .gitignore leaves out), by their
    paths in the project: what is changed or new under src/ and components/, and the piece's own source files, a bought sound beside them too."""
    def unlike(where, *more):                                                # (-z: the names as they are)
        out = "\0".join(git(*q, "-z", "--", where) or "" for q in (("diff", "--name-only", "--relative", "HEAD"), ("ls-files", "--others", *more)))
        return [q for q in out.split("\0") if q]
    there = os.path.relpath(Path(pdir).resolve(), Path(P.ROOT).resolve())
    own = [q for q in unlike(there) if is_source(Path(os.path.relpath(q, there)))]
    names = sorted({q for where in ("src", "components") for q in unlike(where, "--exclude-standard")} | set(own))
    return names, [q for q in own if git("check-ignore", "-q", "--", q) is not None]


def engine_state(pdir):
    """{"core", "commit", "dirty", "source_sha1", "kit_sha1"}: the version of the core that made it, the project's own commit, whether that commit
    lacks something the film is made from (not_in_git), one hash of the piece's own source files (the scene, the sound script …) and one
    of what it takes from its kit (kitlib.made_with)."""
    commit = git("rev-parse", "--short", "HEAD")
    dirty = None if commit is None else bool(not_in_git(pdir)[0])
    sha = hashlib.sha1()
    for f in sorted(p for p in Path(pdir).rglob("*") if p.is_file()):
        rel = f.relative_to(pdir)
        if is_source(rel):
            sha.update(str(rel).encode("utf-8") + b"\0" + f.read_bytes())
    try:
        kit = K.made_with(K.of_season(Path(pdir).name))
    except K.KitError:                                                       # (no kit card is found any more: the owner's word is written all the same)
        kit = None
    return {"core": P.PL.version().get("version"), "commit": commit, "dirty": dirty, "source_sha1": sha.hexdigest()[:12], "kit_sha1": kit}


def held_since(pdir, engine):
    """The project's commit, when it holds all that the film was made from, else None: nothing waits for a commit, and the film's own files and its kit are
    those of its acceptance (engine: its record of that day). The kit goes on for the next film: then the commit of today holds other
    drawings, and the film's record must not name it."""
    now = engine_state(pdir)
    same = all(engine.get(k) and engine[k] == now[k] for k in ("source_sha1", "kit_sha1"))
    return now["commit"] if same and now["dirty"] is False else None


def piece_dir(cid):
    d = Path(cid) if Path(cid).is_dir() else P.id_path(cid)
    if not d or not (Path(d) / "piece.md").is_file():
        raise Refuse(P.no_piece(cid))
    return Path(d)


def sb_file(target):
    """A storyboard id, or its file -> the file."""
    return Path(target) if str(target).endswith(".md") else Path(P.id_path(str(target)) or f"{target}.md")


def storyboard_of(pdir):
    """The storyboard of a piece. In a season made from a movie script it must still be approved: the file as it was
    approved, made from the script's revision as it is now (a new revision sends the storyboard back first)."""
    piece, _ = P.read_header(pdir / "piece.md")
    sb = sb_file(piece.get("storyboard") or "-")
    if not sb.is_file():
        raise Refuse(f"no storyboard {piece.get('storyboard')}")
    if scripted(pdir) and P.verdict_of(sb) != "approved":
        raise Refuse(f"the storyboard {sb.name[:-3]} is not approved as it is now ({P.verdict_of(sb) or 'no approval'}): it changed, or "
                     f"the script has a new revision; check and approve the storyboard first")
    return sb


def of_storyboard(pdir, blocking=None):
    """"" when a piece's blocking pack was made from its storyboard as it is now; else the reason the piece is stale
    (the storyboard was restaged or changed after the blocking: the scene is blocked against it again). Only for a
    season made from a movie script."""
    if not scripted(pdir):
        return ""
    if blocking is None:
        f = Path(pdir) / "checks" / "blocking.json"
        try:
            blocking = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        except json.JSONDecodeError:
            blocking = {}
    piece, _ = P.read_header(Path(pdir) / "piece.md")
    sb = sb_file((piece or {}).get("storyboard") or "-")
    if not P.made_from(blocking, sb):
        return (f"the blocking pack of {Path(pdir).name} is of an older storyboard (a shot, a beat, a sound row or a claim "
                f"changed after the scene was blocked): block the scene against it again (blocking.py --again), and the "
                f"director looks again")
    return ""


def scripted(pdir):
    """True for a piece of a season made from a movie script (the season's production file says "process": 3)."""
    p = H.parse_id(Path(pdir).name)
    return bool(p) and P.season_process(p["series"]) == 3


# ---------- what must be true before each pass: returns (the file the record is about, a short basis text) ----------
def check_staging(a):
    season, n = SG.of(a.target)
    f = P.staging_page(season, P.ROOT, n)
    if n is not None:
        sheet = P.staging_page(season, P.ROOT)
        if R.state(sheet, FUNCTIONS["staging"]) != "pass":
            raise Refuse(f"the season's staging sheet has no pass as it is now ({P.rel(sheet)}): an episode's page rests on it, so it comes first")
        owed = SG.owed(season, n, P.ROOT)
        if owed:
            raise Refuse(owed)
        return f, f"script revision {P.read_header(f)[0].get('script_revision')}; every beat of episode {n} has its row"
    h, problem = P.read_header(f)
    if problem or h.get("type") != "staging":
        raise Refuse(problem or f'{P.rel(f)}: the header must have "type": "staging"')
    s = SL.read_script(a.target)
    if s is not None and s["lock"] == "changed":
        raise Refuse(SL.CHANGED)
    if s is None or s["lock"] != "locked":
        raise Refuse(f"no locked movie script of {a.target}")
    if h.get("script_revision") != s["header"].get("revision"):
        raise Refuse(f"the staging sheet was made from script revision {h.get('script_revision')}; the script is now "
                     f"revision {s['header'].get('revision')}")
    if not isinstance(h.get("kit_lot"), bool):
        raise Refuse('the staging sheet\'s header must say "kit_lot": true or false (does this season need a scene-kit '
                     'lot: a new home layout, a new signature, a new scene helper?)')
    return f, f"script revision {h.get('script_revision')}; scene-kit lot: {'yes' if h['kit_lot'] else 'no'}"


BOOKKEEPING = ("script_revision", "version", "derived_from", "derived_as", "change_note", "written_by", "written_at")


def asks(text):
    """What a storyboard asks of the build, as a text to compare: the page without its rulings, its table of moments and its
    header's bookkeeping; without the contacts and the events its sound rows name; and with every number (a second, a place, a size) as
    the same sign: what a number moves is there already."""
    m = re.search(r"```json\n(.*?)\n```", text, re.S)
    try:
        head = {k: v for k, v in json.loads(m.group(1)).items() if k not in BOOKKEEPING} if m else {}
    except (ValueError, AttributeError):
        head = {}
    out, skip = [json.dumps(head, sort_keys=True)], False
    for line in (text[m.end():] if m else text).splitlines():
        if re.match(r"#{1,2}\s", line):
            skip = H.heading_name(line.lstrip("# ")) in (P.RULINGS, P.MOMENTS_TITLE.lower())
        if not skip:
            out.append(CC.EVENT_RE.sub("", CC.CONTACT_RE.sub("", line)))
    return [line for line in (re.sub(r"\d+(?:\.\d+)?", "#", " ".join(re.sub(r"[,;]", " ", line).split())) for line in out) if line]


def settled_page(sb, root=None):
    """True for a storyboard whose video has passed its blocking, when the page asks nothing of the build that it did not ask at an
    earlier pass (the page as it was then is read from the project's git): a ruling, a moment, a contact or a number was mended. Its
    picture stands, and what is being built now is for others."""
    root = Path(root or P.ROOT)
    passes = {r.get("hash") for r in R.load(sb) if r.get("output") == P.rel(sb, root) and r.get("function") == FUNCTIONS["storyboard"] and r.get("verdict") == "pass"}
    blocked = any((P.read_header(d / "piece.md")[0] or {}).get("storyboard") == sb.name[:-3]
                  and any(r.get("function") == FUNCTIONS["blocking"] and r.get("verdict") == "pass" for r in R.load(d / "checks")) for _, _, d in P.pieces_in(sb.parent))
    if not passes or not blocked:
        return False
    now = asks(sb.read_text(encoding="utf-8"))
    return R.file_hash(sb) in passes or any(h in passes and asks(text) == now for h, text in R.versions(sb, root))


def still_open(sb, season_id, episode, root=None, later=None):
    """What a storyboard's approval waits for before it (pre_production_open), or [] for a page that asks nothing new (settled_page)."""
    still = pre_production_open(season_id, root, episode, later)
    if (still or later) and settled_page(sb, root):
        del (later if later is not None else [])[:]
        return []
    return still


def begun_ahead(sb, root=None):
    """What is still open of the build of a film that was begun ahead of it (--ahead), or []."""
    root, p = Path(root or P.ROOT), H.parse_id(sb.name[:-3])
    if not p or not any(r.get("ahead") for r in R.load(sb) if r.get("output") == P.rel(sb, root) and r.get("function") == FUNCTIONS["storyboard"]):
        return []
    return pre_production_open(p["series"], root, int(p["ep"]))


def page_waits(sb):
    """How many things a storyboard still waits for, by its own check: (views, cameras and calls; things that the kit draws already and
    whose lot has not passed; of the first, the views that wait for the director's look alone)."""
    r = subprocess.run([sys.executable, P.program("sbcheck.py"), str(sb)], capture_output=True, text=True)
    last = json.loads(r.stdout.strip().splitlines()[-1])
    drawn = last.get("drawn") or 0
    return (last.get("waits") or 0) - drawn, drawn, last.get("looks") or 0


def own_open(sb, root=None):
    """Of a film that was begun ahead of its build: (what holds it from its acceptance, what is open only for the other films). A film
    passes when all that it shows itself has passed: the lot that lays it out, the views of him it shows, the cameras and
    the calls it uses, no stand-in left. What a lot still makes for another film does not hold it: a thing of such a lot that this film shows
    is in its key pictures, which the director has passed (VP16), and the film's own pictures are held from then on (rigcheck.py --add)."""
    root = Path(root or P.ROOT)
    if not begun_ahead(sb, root):
        return [], []
    p, later, sb_id = H.parse_id(sb.name[:-3]), [], sb.name[:-3]
    held = pre_production_open(p["series"], root, int(p["ep"]), later)
    mine = [re.compile(rf"\bbuild lot {re.escape(f.parent.name)}(?![\w-])") for f in LY.find(sb_id, root)]
    own = [w for w in later if any(lot.search(w) for lot in mine)]
    others = [w for w in later if w not in own]
    held += own
    if not held:                                     # its lot has passed: what the page and the layout themselves still wait for
        waits, why = page_waits(sb)[0], all_there(sb, root)
        held += ([f"its page waits for {P.plural(waits, 'thing')} that it shows itself (the INFO lines of sbcheck.py {sb_id})"] if waits > 0 else []) + ([why] if why else [])
    return held, others


def not_met(build, lot, root=None):
    """Why a lot may not pass because the season's lots have not met (lots.not_met), or None. A lot that is ordered for films that are laid
    out has met the others there: every shot of a layout shows what this lot made beside all the rest, in the film's own light, and the
    director looks at nothing else (producer.md §1c: one lot per drawer and film, then the film)."""
    apart = LO.not_met(build, lot)
    return None if apart and in_its_films(build, lot, root) else apart


def in_its_films(build, lot, root=None):
    """True when every episode that a lot's order names ("episodes") is laid out, and no stand-in is left in it."""
    build, root = Path(build), Path(root or P.ROOT)
    said, there = LO.header(build, lot).get("episodes"), dict(P.episode_dirs(build.parent.name, root))
    if not isinstance(said, list) or not said:
        return False
    for no in said:
        boards = sorted(there[no].glob("*-sb*.md"), key=lambda f: int((re.search(r"-sb(\d+)", f.name) or [0, 0])[1])) if no in there else []
        films = LY.find(boards[-1].name[:-3], root) if boards else []
        if len(films) != 1 or not films[0].is_file() or stand_ins(films[0].read_text(encoding="utf-8")):
            return False
    return True


def stand_ins(text):
    """What a layout says it still waits for: [(line, words)] of its `WAITS: …` comments (build-order-template.md), without the page's
    own head, which only explains the word."""
    head = re.match(r"(?:[ \t]*(?://[^\n]*)?\n)*", text).end()
    return [(n, line.split("WAITS:", 1)[1].strip() or "?") for n, line in enumerate(text[head:].split("\n"), text[:head].count("\n") + 1)
            if re.search(r"\bWAITS:", line)]


def said_of(left, build):
    """The stand-ins in words, each with its line, and whether the lot it names has handed in since. A program cannot tell that the call
    beside the line draws the thing itself by now: the line is taken out by whoever has changed the call."""
    came = [(lot, str(LO.handed_in(build, lot).get("last") or "")) for lot in LO.lots(build)]
    said, any_came = [], False
    for n, words in left:
        here = [f"{lot} has handed in" + (f", {at[:10]} {at[11:16]}" if at else "") for lot, at in came
                if LO.handed_in(build, lot) and re.search(rf"(?<![\w-]){re.escape(lot)}(?![\w-])", words)]
        any_came = any_came or bool(here)
        said.append(f"{textwrap.shorten(words, 70, placeholder=' …')} ({'; '.join([f'line {n}', *here])})")
    return "; ".join(said[:6]) + (" …" if len(said) > 6 else "") + (
        ". Where the lot has handed in: change the call to the drawing itself and take the line out" if any_came else "")


def all_there(sb, root=None):
    """Why a film cannot begin ahead of its build, or "": it is laid out, its layout holds, and no shot of it has a stand-in left.
    (What its page and its needs list say is asked where the page is asked: check_storyboard.)"""
    root, sb_id = Path(root or P.ROOT), sb.name[:-3]
    films = LY.find(sb_id, root)
    if len(films) != 1 or not films[0].is_file():
        return ("it is not laid out, and its layout is the proof that all it uses is there" if not films else
                "more than one layout counts: " + ", ".join(P.rel(f, root) for f in films))
    left = stand_ins(films[0].read_text(encoding="utf-8"))
    if left:
        return f"its layout ({P.rel(films[0], root)}) has {P.plural(len(left), 'stand-in')} left: {said_of(left, sb.parents[1] / 'build')}"
    r = subprocess.run([sys.executable, P.program("layout.py"), sb_id], capture_output=True, text=True)
    try:
        bad = json.loads(r.stdout.strip().splitlines()[-1]).get("errors")
    except (ValueError, IndexError):
        bad = None
    return "" if bad == 0 else f"its layout does not hold (python3 src/prod/layout.py {sb_id}" + ("" if bad is None else f": {P.plural(bad, 'error')}") + ")"


def pre_production_open(season_id, root=None, episode=None, later=None):
    """What is still open before a storyboard may be approved, in a season made from a movie script: [] when the
    staging sheet is approved (of the script's revision), every build lot is approved and registered, and none of them owes
    what a newer revision of the script changed (breakdown.since). The order of the class (VP1 … VP9, then the storyboards)
    is held here, not only on paper.
    episode: the episode of the storyboard. A breakdown made for a part of the season (a pilot first) covers only
    its episodes: nothing was broken down or built for another one, so its storyboard waits.
    In a season that is made episode by episode (its format's rules say so) a storyboard waits for what its own episode needs:
    its staging page (not asked of an episode whose storyboard passed before the season had such pages), the things to build
    or change that it shows, and the lots whose orders do not leave it out ("episodes").
    later: a list, for a film that begins ahead of its build (--ahead): what may be finished while the film is made (a lot that is
    ordered and has not passed, a thing that is not in the register) goes there, and does not hold the storyboard."""
    root = Path(root or P.ROOT)
    cdir = root / "content" / season_id
    s = SL.read_script(season_id, root)
    rev = s["header"].get("revision") if s else None
    out = []
    wait = out if later is None else later
    st = cdir / "staging.md"
    sh, problem = P.read_header(st)
    if problem or R.state(st, FUNCTIONS["staging"], root) != "pass":
        return [f"the staging sheet is not approved (content/{season_id}/staging.md; VP3)"]
    if sh.get("script_revision") != rev:
        return [f"the staging sheet is of script revision {sh.get('script_revision')}; the script is now revision {rev} (VP3)"]
    bh, problem = P.read_header(cdir / "breakdown.md")
    if problem or bh.get("script_revision") != rev:
        return [f"no breakdown of script revision {rev} (python3 src/prod/breakdown.py {season_id}; VP2)"]
    if episode is not None and isinstance(bh.get("episodes"), list) and episode not in bh["episodes"]:
        return [f"the breakdown covers only episode {', '.join(str(n) for n in bh['episodes'])}: nothing is broken "
                f"down or built for episode {episode} (python3 src/prod/breakdown.py {season_id} --episodes all --force; VP2)"]
    alone = episode is not None and BR.by_episode(s, root)
    page = P.staging_page(season_id, root, episode) if alone else None
    if alone and (page.is_file() or not P.once_approved(season_id, episode, root)):
        owed = SG.owed(season_id, episode, root)
        if owed or R.state(page, FUNCTIONS["staging"], root) != "pass":
            return [f"{owed or P.rel(page, root) + ' is not approved'} (VP3: accept.py staging {page.parent.name})"]
    try:
        built = {r["ID"].strip().strip("`") for r in H.table(K.path(K.of_season(season_id, root), "register", root), "The assets")
                 if r.get("State", "").strip() == "built"}
    except (OSError, ValueError, K.KitError):
        built = set()
    season, shown = BR.Season(season_id, root), BR.used_in(s) if alone else {}
    to_build, changed = ([e for e in bh.get(k) or [] if not alone or episode in shown.get(e, [])] for k in ("to_build", "changed"))
    no_order = season.in_no_order(to_build, changed, built)
    if no_order:
        out.append(f"{P.plural(len(no_order), 'thing')}{f' of episode {episode}' if alone else ''} to build or change {'is' if len(no_order) == 1 else 'are'} "
                   f"in no build order ({', '.join(no_order)}; VP4: python3 src/prod/breakdown.py {season_id} --orders)")
    unbuilt = [e for e in to_build if e not in built and e not in no_order]
    if unbuilt:
        wait.append(f"not built yet, by the asset register: {', '.join(unbuilt)} (VP5 to VP9)")
    if sh.get("kit_lot") and not LO.scene_kits(cdir / "build"):
        out.append(f"the staging sheet asks for the scene-kit lot, and no order of one counts (content/{season_id}/build/order-kit.md, or its next lot's; VP4)")
    for lot in season.lots:                                      # (a lot that a newer one replaced is none of them: that one is asked)
        rep = cdir / "build" / f"report-{lot}.md"
        if alone and not BR.serves(cdir / "build", lot, episode):
            continue                                             # other episodes' work
        if not rep.is_file() or R.state(rep, FUNCTIONS["build"], root) != "pass":
            wait.append(f"build lot {lot} is not approved (VP5 to VP8)")
        elif P.order_changed(cdir / "build", lot, root):
            wait.append(f"the order of build lot {lot} changed after the lot passed: what was added is not built (VP5 to VP8 again)")
        elif R.state(rep, "VP9 register_assets", root) != "pass":
            wait.append(f"build lot {lot} is not registered (python3 src/prod/assets.py register {season_id} {lot}; VP9)")
        else:
            owed = BR.since(season_id, lot, root, episode, season)
            if owed and owed[0]:
                out.append(f"build lot {lot}, {owed[1]}")
    return out


def laid_out(build, lot):
    """What a pass says of the films a lot lays out: those its order asks for ("layout"), and every layout of a storyboard that
    stands in its folder, which is the film's for every program. Each holds with 0 errors of layout.py on the storyboard and the
    kit as they are now. "" for a lot that lays out none."""
    there = [f.stem[len("layout-"):] for f in sorted((build / lot).glob("layout-*.js"))]
    said = []
    for sb_id in dict.fromkeys(LO.lays_out(build, lot) + [n for n in there if "-sb" in n and P.id_path(n) and P.id_path(n).is_file()]):
        f = build / lot / f"layout-{sb_id}.js"
        if not f.is_file():
            raise Refuse(f"{P.rel(f)} is not there: the order asks this lot to lay out {sb_id} (plan/production/storyboard-long.md §7)")
        r = subprocess.run([sys.executable, P.program("layout.py"), sb_id, "--file", str(f)], capture_output=True, text=True)
        last = json.loads(r.stdout.strip().splitlines()[-1])
        if last.get("errors"):
            first = next((line[len("ERROR "):] for line in r.stdout.splitlines() if line.startswith("ERROR ")), "")
            raise Refuse(f"the layout of {sb_id} has {P.plural(last['errors'], 'error')} (python3 src/prod/layout.py {sb_id}): {first}")
        said.append(f"{sb_id} ({P.plural(last['shots'], 'shot')}, held to the storyboard and run)")
    return f"; it lays out {' and '.join(said)}" if said else ""


def hits_heard(a, build, order, kit):
    """A lot whose order asks for sounds: each hit was laid over the bed it plays on (hitcheck.py). Returns the basis text."""
    if not HI.asked(order):
        return ""
    got = read_json(build / f"hits-{a.extra}.json", f"report of its hits over their beds: run hitcheck.py {a.target} {a.extra}")
    page, palette = build / a.extra / "hits.py", K.path(kit, "sound") / "palette.py"
    if not page.is_file() or got.get("hits_hash") != R.file_hash(page) or not palette.is_file() or got.get("palette_sha1") != P.sha1_of(palette):
        raise Refuse(f"build/hits-{a.extra}.json is of an older palette or an older list (build/{a.extra}/hits.py): run hitcheck.py again")
    if not R.same_order(got.get("order_hash"), order):
        raise Refuse(f"build/hits-{a.extra}.json is of an older order: run hitcheck.py again (every sound of the order is in the list)")
    if got.get("errors") != 0:
        raise Refuse(f"{got.get('errors')} hits are too quiet over the bed they play on, or are in no list (hitcheck.py): a video may only turn "
                     f"a sound down, so the palette's level goes up here, or the list says why the hit is meant to be quiet")
    return (f"; hits over their beds: {len(got.get('rows') or [])} heard" + (f", {got['meant']} of them meant to be quiet" if got.get("meant") else ""))


def registrable(build, a, report, order):
    """A lot's report as the programs after the pass will read it: its tool limits are in the register (returned), and its table "Built"
    is one that the registration can take. Asked before the pass: a report that is mended after it has none any more."""
    logged = limits_logged(report)
    if not LO.only_lays_out(build, a.extra):         # a film's layout alone is nothing of the kit: nothing of it is registered
        try:
            wrong = AS.built_wrong(AS.read_built(report), order, P.read_header(order)[0] or {}, SL.read_script(a.target))
        except ValueError as e:
            raise Refuse(str(e)) from None
        if wrong:
            raise Refuse(f"{P.rel(report)}: {wrong[0] + ' ' if wrong[0] else ''}{wrong[1]}")
    return logged


def check_build(a):
    d = P.ROOT / "content" / a.target / "build"
    report = d / f"report-{a.extra}.md"
    h, problem = P.read_header(report)
    if problem or h.get("type") != "build_report":
        raise Refuse(problem or f'{P.rel(report)}: the header must have "type": "build_report"')
    try:
        AS.read_framings(report)                     # a framing the registration would refuse is refused before the pass
    except ValueError as e:
        raise Refuse(str(e)) from None
    try:
        kit = K.of_season(a.target)
    except K.KitError as e:
        raise Refuse(str(e)) from None
    order = d / f"order-{a.extra}.md"
    a.draws = not KC.draws_nothing(order, kit)
    laid = laid_out(d, a.extra)
    if not a.draws:                                  # a lot of sounds, or a film's layout: what other lots draw meanwhile is nothing to it
        logged = registrable(d, a, report, order)
        basis = ("it makes no part of the drawing kit" if laid else "it draws nothing") + ": no drawing check is asked of it" + laid + hits_heard(a, d, order, kit)
        a.record_extra = {"order_hash": R.order_hash(order)}
        return report, basis + (f"; tool limits: {', '.join(r['ID'] for r in logged)}" if logged else "")
    left = [n for n in DK.changed(DK.place(a.target, a.extra, P.ROOT)) if not DK.is_lab(n)]        # (the lot's scratch stays there: --hand-in says so)
    if left:
        raise Refuse(f"the lot's desk still holds {', '.join(left)}: what passes is what is in the kit. The builder hands them in "
                     f"(python3 src/prod/desk.py {a.target} {a.extra} --hand-in), or takes away what is not wanted")
    apart = not_met(d, a.extra)                      # Lots that never stood side by side fit by chance
    if apart and not a.not_met:
        raise Refuse(f"{apart}. When the sheets are not needed for this lot: --not-met \"<why: what of it was seen beside the others, and where>\"")
    if a.not_met and not (apart and HI.reason(a.not_met)):
        raise Refuse("--not-met says in at least three words why this lot needs no meeting" if apart else "--not-met: the lots of this season have met; take it out")
    got = read_json(d / f"check-{a.extra}.json", "rig check report: run rigcheck.py <kit> --report <this file>")
    if got.get("kit", kit["id"]) != kit["id"]:
        raise Refuse(f"build/check-{a.extra}.json is of the kit {got['kit']}, and this season is built in {kit['id']}")
    def older(state):
        return LO.too_old(d, a.extra, state, K.rig_sha1(kit))
    again = f"python3 src/prod/rigcheck.py {kit['id']} --report {P.rel(d / f'check-{a.extra}.json')}"
    if older(got.get("rig_sha1")):                   # how old it is comes first: what an old report counts is not the kit's state
        raise Refuse(f"build/check-{a.extra}.json is of an older drawing kit: {older(got.get('rig_sha1'))}. Run rigcheck.py again: {again}")
    if got.get("mode") != "check":
        raise Refuse(f"build/check-{a.extra}.json is not a plain check (mode {json.dumps(got.get('mode'))}): a run with --update or "
                     f"--add stores frames, it does not prove the old ones are unchanged. Run it again: {again}")
    if got.get("errors"):
        olds = rigcheck.list_of(kit)
        if got.get("list_sha1") not in (None, rigcheck.list_sha1(olds)):
            raise Refuse(f"build/check-{a.extra}.json ({got['at'][11:16]}) counts {got['errors']} changed old frames, but {P.rel(olds)}, the list it held "
                         f"them to, was changed after it: that number holds no longer. Run it again: {again}")
        raise Refuse(f"the rig check{' of ' + got['at'][:16].replace('T', ' ') if got.get('at') else ''} has {got['errors']} changed old frames: a build must "
                     f"not change old videos. (After the mend, or if the list of old frames was renewed since: {again})")
    logged = registrable(d, a, report, order)        # the report's own faults first; then the checks made of it
    hd = read_json(d / f"handles-{a.extra}.json", f"handles report: run kitcheck.py {a.target} {a.extra} (every drawn part can be "
                                                    f"measured, placed and sized by the scene that uses it)")
    page = d / a.extra / "handles.md"
    why = older(hd.get("rig_sha1"))
    if why or not page.is_file() or hd.get("handles_hash") != R.file_hash(page):
        raise Refuse(f"build/handles-{a.extra}.json is of an older drawing kit or an older handles file (build/{a.extra}/handles.md"
                     f"{'; ' + why if why else ''}): run kitcheck.py again")
    if not order.is_file() or not R.same_order(hd.get("order_hash"), order):
        raise Refuse(f"build/handles-{a.extra}.json is of an older build order (build/order-{a.extra}.md changed after the check): "
                     f"run kitcheck.py again")
    if not isinstance(hd.get("errors"), int) or isinstance(hd.get("errors"), bool) or hd.get("measured") is not True:
        raise Refuse(f"build/handles-{a.extra}.json is not a measured report of kitcheck.py (made with --from, or by hand): run it again")
    if hd["errors"]:
        raise Refuse(f"the handles check has {hd['errors']} errors (kitcheck.py): a part that a scene cannot measure, place or size "
                     f"is a set piece, and every maker will draw its own copy. The builder gives it handles, or the handles "
                     f"file says why it has none")
    unsaid = HC.views_unsaid(a.target, a.extra)
    if unsaid:
        raise Refuse(f"build/order-{a.extra}.md: {unsaid}")
    heard = laid + hits_heard(a, d, order, kit)
    unseen = HC.not_seen(d, a.extra, older)
    if unseen:
        raise Refuse("a new view of a character is looked at large before anything is built on it (plan/production/hero-drawing.md): " + "; ".join(unseen))
    ask = getattr(a, "verdict", None) == "pass" and HC.owners_yes(a.target, a.extra)
    if ask:
        raise Refuse(f"a new character is the owner's to approve, and nothing here says that they did: {ask}")
    more = HC.unlooked(d, a.extra, HC.other_characters(a.target))
    if more and getattr(a, "verdict", None) == "pass":
        print(f"WARN accept {a.target} lot {a.extra}: {P.plural(len(more), 'still')} its order does not name, and nobody has looked at: {', '.join(more)} "
              f"(build/{a.extra}/proof/<name>.jpg). Look at them with the lot's sheets, and name them in the note")
    new_views = HC.order_views(d, a.extra)
    if new_views:
        apart, others = HC.in_pieces(d, a.extra), HC.other_characters(a.target)
        drawn = [w or "the hero" for w in sorted({HC.whose(v, others) for v in new_views})]
        heard += (f"; new views of {' and of '.join(drawn)}, passed on their large frames: {', '.join(new_views)}; each one body"
                  + "".join(f", but {v} (in pieces on purpose: {why})" for v, why in apart))
    a.record_extra = {"order_hash": hd["order_hash"]}        # the order this pass is of: what is added to it later is not built
    fixed = "; ".join(f"{r.get('id')}: {str(r.get('said') or '')[len('no handle: '):]}" for r in hd.get("results") or []
                      if r.get("check") == "K5" and r.get("ok"))
    moves = [str(r.get("said") or "") for r in hd.get("results") or [] if r.get("check") == "K7" and r.get("ok")]
    lacks = [f"{m.split(': ')[0]}: {', '.join(no)}" for m in moves if (no := re.findall(r"no handle: ([^;]+)", m))]
    acts = f"; moves: {len(moves)}, their weight, what trails and the eyes" + (f" (without: {'; '.join(lacks)})" if lacks else "") if moves else ""
    held = f", {got['sheets']} sheets of its last pass unchanged" if got.get("sheets") else ""
    news = rigcheck.renewed(d, a.extra) if held else ""
    held += f", but for those the producer renewed after a look: {news}" if news else ""
    for other, names in (got.get("others") or {}).items():               # a word, no refusal: the lot that changed them looked
        held += f"; {P.plural(len(names), 'picture')} of lot {other}, which passed, otherwise with this lot's files ({', '.join(names[:3])}{', …' if len(names) > 3 else ''})"
    if a.not_met:
        heard += f"; its things did not stand on the meeting sheet: {a.not_met.strip()}"
    others = list(dict.fromkeys(r["lot"] for state in (got.get("rig_sha1"), hd.get("rig_sha1")) for r in LO.since(d, state, K.rig_sha1(kit))))
    heard += f"; handed in since these checks, none of it a file of this lot: {', '.join(others)}" if others else ""
    return report, (f"rigcheck: {got.get('frames')} old frames unchanged{held} (kit {got.get('rig_sha1')}); handles: "
                    f"{hd.get('rows')} parts, {hd.get('fixed')} fixed with a reason" + (f" ({fixed})" if fixed else "") + acts + heard
                    + (f"; tool limits: {', '.join(r['ID'] for r in logged)}" if logged else ""))


def not_ready(sb, root=None):
    """Of a film that was begun ahead of its build: [(lot, why the director could not pass it as it stands)], of the lots this episode waits
    for. Asked when the pack for the look is made (blocking.py): a lot whose drawer was stopped has no report, no handles page and no
    check of its own, and that is said here, not when the look is over. Nothing is recorded."""
    root, p = Path(root or P.ROOT), H.parse_id(sb.name[:-3])
    if not begun_ahead(sb, root):
        return []
    build, said = root / "content" / p["series"] / "build", []
    for lot in BR.Season(p["series"], root).lots:
        if not BR.serves(build, lot, int(p["ep"])) or R.state(build / f"report-{lot}.md", FUNCTIONS["build"], root) == "pass":
            continue
        try:
            check_build(argparse.Namespace(target=p["series"], extra=lot, not_met=None))
        except Refuse as e:
            said.append((lot, str(e)))
    return said


def draw_sheets(a):
    """A lot that passes: the pictures its report names are kept (rigcheck.py), so that a second round of the lot is held to
    them. One that is kept already stays as it was: this pass did not look at it again (a change ordered for it was looked at
    and renewed before the check). The new ones are drawn before the pass is written, and stored after it: a run that is cut
    off leaves no pass and no other sheets.
    Returns (what is stored, the lines to print). A sheet that cannot be drawn stops no pass: it is said, with the command
    that keeps it."""
    kit = K.of_season(a.target)
    try:
        data, lines, problem = rigcheck.draw_kept(kit, a.target, a.extra, P.ROOT)
    except (SystemExit, OSError, ValueError) as e:
        return None, [f"WARN sheet {a.target}/{a.extra}: its sheets could not be kept ({' '.join(str(e).split())[:300]}). Before a second round of "
                      f"this lot: python3 src/prod/rigcheck.py {kit['id']} --keep {a.target} {a.extra}"]
    return data, lines + ([f"WARN sheet {a.target}/{a.extra}: {problem}: nothing holds these sheets through a second round"] if problem else [])


def check_storyboard(a):
    f = sb_file(a.target)
    if not f.is_file():
        raise Refuse(f"no storyboard {a.target}")
    r = subprocess.run([sys.executable, P.program("sbcheck.py"), str(f)], capture_output=True, text=True)
    last = json.loads(r.stdout.strip().splitlines()[-1])
    signed = ""
    if last.get("errors"):
        stand, waived, rec = WV.left_over(f)         # a finding that is a tool limit may be signed off (VP31)
        if stand or not rec:
            names = ", ".join(sorted({f"{c}:{row}" for c, row, _ in stand})) if rec else ""
            raise Refuse(f"sbcheck.py finds {last['errors']} errors in {f.name}" + (f" ({names} not signed off)" if names else "") + HINT)
        signed = f"; {len(waived)} errors signed off ({rec['limit']}: {', '.join(rec.get('codes') or [])})"
    waits, ahead = last.get("waits") or 0, a.ahead is not None and a.verdict == "pass"
    if ahead:                                        # a claim's thing that the kit draws is there; its lot's pass is asked for with the film
        waits -= (last.get("drawn") or 0) + (last.get("looks") or 0)        # the director looks at his new views in the film (check_blocking)
        if not WV.sentence(a.ahead):
            raise Refuse("--ahead says in a sentence what the open lots still make, and that this film shows none of it")
    if waits and a.verdict == "pass":                # a framing or a call of a lot that is not in: written ahead, not approved ahead
        raise Refuse(f"{f.name} waits for {P.plural(waits, 'thing')} that {'is' if waits == 1 else 'are'} not in the kit yet (the INFO lines of sbcheck.py name each one: the open "
                     f"lot that brings it, or that it is only asked for on the page and in no order yet): it is approved when they are there")
    p = H.parse_id(f.name[:-3])
    if ahead and not (p and P.season_process(p["series"]) == 3):
        raise Refuse("--ahead is for a film of a season that has build lots")
    if p and P.season_process(p["series"]) == 3 and a.verdict == "pass":
        later = [] if ahead else None
        still = still_open(f, p["series"], int(p["ep"]), later=later)
        if still:
            open_, only = [], []
            if not ahead and not waits and LY.find(f.name[:-3]):
                only = pre_production_open(p["series"], None, int(p["ep"]), open_)
            raise Refuse("the storyboards come after the staging and the build: " + "; ".join(still)
                         + ('. When all that this laid-out film uses itself is ready, and the lots only work on for the other films: --ahead "<why>"' if open_ and not only else ""))
        why = all_there(f) if later else ""
        if why:
            raise Refuse(f"it cannot begin ahead of its build: {why}")
        if ND.asked(f):                              # the format wants every shot tried with the kit before anybody blocks
            bad, _ = ND.read(f)
            if bad:
                raise Refuse("the needs list (python3 src/prod/needs.py " + a.target + "): " + "; ".join(m for _, _, m in bad[:3])
                             + (f"; and {len(bad) - 3} more" if len(bad) > 3 else ""))
        page = P.staging_page(p["series"], P.ROOT, int(p["ep"]))
        a.record_extra = {"staging_sha1": P.staging_sha1(f)}       # the page without its rulings: a ruling asks for no new approval (records.holds)
        if page.is_file():                           # the episode's own page: the record names it as it is now (staging_changed)
            a.record_extra["staging_hash"] = R.file_hash(page)
        if later:
            a.record_extra = {**(getattr(a, "record_extra", None) or {}), "ahead": {"why": a.ahead.strip(), "open": later}}
            signed += f"; begun ahead of its build, with {P.plural(len(later), 'thing')} open"
    return f, f"sbcheck: {last.get('errors') or 0} errors, {last.get('warnings', 0)} warnings{signed}"


def staging_changed(sb, root=None):
    """What is said when an episode's own staging page is another one than its storyboard was approved with, or "". Nothing is asked
    of an approval that names no page (an old one), nor because of the season's sheet, which is every episode's."""
    root, p = Path(root or P.ROOT), H.parse_id(sb.name[:-3])
    was = (R.latest(sb, FUNCTIONS["storyboard"], root) or {}).get("staging_hash")
    page = P.staging_page(p["series"], root, int(p["ep"])) if p and was else None
    if page is None or not page.is_file() or R.file_hash(page) == was:       # (no page: the episode is staged by the season's sheet alone)
        return ""
    return (f"{P.rel(page, root)} changed after this storyboard was approved: look at the changed rows, mend the storyboard where they touch it, "
            f"then approve it again (python3 src/prod/accept.py storyboard {sb.name[:-3]} --by producer)")


def blocking_pack(a):
    """The blocking pack of a piece, when it is of the scene and of the storyboard as they are now: (the piece's folder,
    the pack's file, the pack, its claims' result)."""
    pdir = piece_dir(a.target)
    storyboard_of(pdir)                              # the storyboard is still the approved one
    f = pdir / "checks" / "blocking.json"
    got = read_json(f, "blocking pack: run blocking.py first")
    if got.get("scene_sha1") != BL.scene_hash(pdir):
        raise Refuse("the blocking pack is of an older scene.js: run blocking.py again")
    stale = of_storyboard(pdir, got)
    if stale:
        raise Refuse(stale)
    probe = got.get("probe") or {}
    if probe.get("errors") is None:
        raise Refuse("the blocking pack has no claims result (it was made with --no-render)")
    return pdir, f, got, probe


def check_blocking(a):
    moved = staging_changed(storyboard_of(piece_dir(a.target)))
    if moved:                                            # the director would pass the picture of a page that no longer holds
        raise Refuse(moved)
    pdir, f, got, probe = blocking_pack(a)
    sb = storyboard_of(pdir)
    if begun_ahead(sb) and page_waits(sb)[2]:            # his new views get their pass in the film: in this same look, and first
        raise Refuse(f"it shows him on stills that wait for the director's look (the S10 lines of sbcheck.py {sb.name[:-3]}): that pass is given "
                     f"with this look, and first: herocheck.py <season> <lot> --seen pass|revise --views … --by director --note \"…\"")
    basis = f"{len(got.get('beats') or [])} beats, {probe.get('claims')} claims, {probe['errors']} failed"
    before = R.latest(f, FUNCTIONS["blocking"]) or {}
    lost = RV.unsearched(pdir, P.read_header(pdir / "piece.md")[0])
    if lost:                                            # the search that finds what three people passed (review-recipe.md §2)
        print(f"WARN accept {a.target} before this look nobody had made: {lost}. Do it before the motion is animated on it (video-production.md §5b, step 2a)")
        basis += f"; not looked at before: {lost}"
    if a.second_look:
        basis += "; " + second_look(a, pdir, f, probe)
    if probe["errors"] and not a.accept_failed:
        raise Refuse(f"{probe['errors']} claims fail on the blocking frames (checks/probe.json). Change the picture; or, when the "
                     f"picture is right and the number on paper was a guess, the director accepts them: --accept-failed "
                     f"\"P8: <why the picture is right>\", each claim by its id (the pass then sets their numbers from the measured frames)")
    if not probe["errors"] and not settled(before):
        return f, basis
    verdicts = claims_of(pdir, probe)
    failing = [v for v in verdicts if fails(v)]
    mine = accepted_in(failing, a.accept_failed)
    still = [key_of(v) for v in failing if v not in mine]
    if still:
        raise Refuse(f"{', '.join(still)} {'fails' if len(still) == 1 else 'fail'} on this pack and --accept-failed does not name "
                     f"{'it' if len(still) == 1 else 'them'} (each claim by its id and a colon: \"{still[0].split('@')[0]}: <why the picture is "
                     f"right>\"): change the picture, or accept {'it' if len(still) == 1 else 'each'} by name")
    if probe["errors"] > len(failing):
        raise Refuse(f"{probe['errors'] - len(failing)} errors of the claims report are no measured claim (a row of the storyboard's table "
                     f"that does not read): probe.py names them; the storyboard is mended first")
    held, loose = held_numbers(mine)                                    # the pass sets the numbers of the claims it accepts
    old, old_loose = still_settled(verdicts, before)                    # and keeps what the look before it accepted
    a.record_extra = {"held": {**old, **held} or None, "not_held": old_loose + loose or None}
    return f, basis + (f" (accepted: {a.accept_failed}{numbers(held, loose, 'numbers set at this pass')})" if held or loose else "") \
        + (f" (kept from the look before{numbers(old, old_loose, 'numbers')})" if old or old_loose else "")


def settle_at_revise(a, f):
    """What a look that sends a blocking back settles: the failing claims the director accepts at it (--accept-failed "P8:
    <why the picture is right>"), as a pass does, and what an earlier look accepted and still stands. The record keeps
    them, and probe.py judges the mended pack by them. Returns the record's basis. A failing claim nobody accepts is
    named: it fails on the mended pack again. Without --accept-failed nothing is refused: a "revise" needs no check."""
    try:
        pdir, _, _, probe = blocking_pack(a)
        verdicts = claims_of(pdir, probe)
    except Refuse:
        if a.accept_failed:
            raise
        return "notes"
    failing = [v for v in verdicts if fails(v)]
    mine = accepted_in(failing, a.accept_failed)
    if a.accept_failed and not mine:
        raise Refuse(f"--accept-failed names no claim that fails on this pack, by its id and a colon (\"P8: <why the picture is right>\"): "
                     f"{', '.join(key_of(v) for v in failing) or 'none'} {'fails' if len(failing) == 1 else 'fail'}")
    held, loose = held_numbers(mine)
    old, old_loose = still_settled(verdicts, R.latest(f, FUNCTIONS["blocking"]) or {})
    a.record_extra = {"held": {**old, **held} or None, "not_held": old_loose + loose or None}
    still = [key_of(v) for v in failing if v not in mine]
    if still:
        fail, are = ("fails", "is") if len(still) == 1 else ("fail", "are")
        print(f"WARN accept {a.target} {', '.join(still)} {fail} on this pack and {are} not accepted: right when the notes ask for "
              f"another picture there; when the picture is right as it is, accept it at this look (--accept-failed "
              f"\"{still[0].split('@')[0]}: <why>\"), or the director is called again for it")
    return "notes" + (f"; accepted at this look: {a.accept_failed}{numbers(held, loose, 'numbers set')}" if mine else "") \
        + (f"; kept from the look before{numbers(old, old_loose, 'numbers')}" if old or old_loose else "")


def accepted_in(failing, words):
    """The failing claims that --accept-failed accepts: each is named by its id, straight before a colon, and what follows
    says why ("P8: <why the picture is right>"; "P8 at 9.40: …", "P8 (the harp): …"). A claim the words only mention
    ("P3 is not good yet: …") is not accepted, nor one with nothing said ("P3: P8: …")."""
    ids = "|".join(sorted((re.escape(str(v["id"])) for v in failing), key=len, reverse=True))
    if not ids or not words:
        return []
    marks = list(re.finditer(rf"(?<![\w.])({ids})[*`]*(?:\s*@\s*[\d.]+|\s+at\s+[\d.]+(?:\s*s)?|\s*\([^()]*\))?[\s*`]*:", words))
    why = {m.group(1): words[m.end():after.start() if after else None] for m, after in zip(marks, marks[1:] + [None])}
    return [v for v in failing if len(WV.words(why.get(str(v["id"]), ""))) > 1]


CHANGE_RE = re.compile(r"\b(?i:changes?)\**:\**\s*(?=(?:beats?\s+)?R\d)(.*?)(?:\.(?=\s|$)|$)", re.M)      # "Change: R3, R9 (the telescope)."


def beats_of(line):
    """The beats a list names: "R4, R7", "R4 and R7", and "R4 to R7", which is every beat from the one to the other."""
    got = set(re.findall(r"\bR\d+\b", line or ""))
    for a, b in re.findall(r"\bR(\d+)\s*(?:-|–|to)\s*R(\d+)\b", line or ""):
        got |= {f"R{n}" for n in range(int(a), int(b) + 1)}
    return got


def to_change(a, f):
    """The beats a `revise` asks the mend to change: --change "R4, R7", or the notes' own last line "Change: R4, R7", or,
    without either, every beat the notes name. Kept in the record: the second look holds the mend to them. A sentence
    cannot say it to a program ("keep R12 as it is", "R9: keep the camera, but turn the telescope to the barn"), so the director does."""
    text = note_text(a.note)
    lines = CHANGE_RE.findall(text)
    named, asked = beats_of(CHANGE_RE.sub("", text)) if a.change or lines else noted_beats({"note": a.note}), beats_of(a.change)
    order = lambda s: ", ".join(sorted(s, key=beat_no))                                      # noqa: E731
    if lines:
        said = set().union(*map(beats_of, lines))                    # one line for the whole video, or one per segment
        if a.change is not None and asked != said:
            raise Refuse(f"--change says {order(asked) or 'no beat'}, and the notes' own line \"Change:\" says {order(said)}: which ones change?")
        a.change, asked = a.change or order(said), said
    if a.change is None:
        if named:
            print(f"WARN accept {a.target} the notes name {order(named)}: the mend has to change every one of them. When a beat stays as it "
                  f"is, say which ones change: --change \"{order(named)}\" without it")
        return sorted(named, key=beat_no) or None
    beats = {b["read"] for b in json.loads(Path(f).read_text(encoding="utf-8")).get("beats") or []}
    if not asked or asked - beats:
        where = 'the notes\' line "Change:"' if lines else "--change"
        raise Refuse(f"{where} names beats of the blocking pack (R1, R2 …): {order(asked - beats) if asked else 'it names none'}")
    if asked - named:
        raise Refuse(f"the notes do not say what to change at {order(asked - named)}: a note names its beat")
    print(f"INFO accept {a.target} the mend has to change {order(asked)}, and no other beat")
    return sorted(asked, key=beat_no)


def second_look(a, pdir, pack, probe):
    """What must be true before the producer takes the second look at a mended blocking:
    returns the basis text."""
    if a.by.split("/")[0] != "producer":
        raise Refuse("--second-look is the producer's: the director passes with a plain --by director")
    last = R.latest(pack, FUNCTIONS["blocking"])
    if not last or last.get("verdict") != "revise" or (last.get("by") or "").split("/")[0] != "director":
        raise Refuse("a second look follows the director's first look with notes (a `revise` record by the director): "
                     "the first look at a blocking is always the director's")
    if probe["errors"]:
        raise Refuse(f"{probe['errors']} claims fail on the mended frames: accepting a failed claim is the director's call "
                     f"(resume the director){void_words(pdir)}")
    if not a.note:
        raise Refuse('a second look says what was looked at: --note "<each of the director\'s notes, and the beat that answers it>"')
    diff = read_json(pdir / "checks" / "blockdiff.json", "report of the changed beats: run blockdiff.py first")
    if diff.get("errors") or diff.get("blocking_hash") != R.file_hash(pack):
        raise Refuse("checks/blockdiff.json is not of the blocking pack as it is now (or it could not compare the sheets): "
                     "run blockdiff.py again; when the beats changed, the director looks again")
    n = BD.last_look(pdir / "checks")[0]
    if diff.get("look") != n:                    # it compares with an earlier look: what changed since the last one is not known
        raise Refuse(f"checks/blockdiff.json compares the pack with look {diff.get('look')}, and the director's last look is look {n}: "
                     f"run blockdiff.py again")
    if not diff.get("changed"):
        raise Refuse("no beat changed since the director's look: the notes are not answered")
    noted, changed = set(last.get("change") or noted_beats(last)), set(diff["changed"])
    if not noted:
        raise Refuse("the director's notes name no beat (R<n>), so a program cannot tell which beats were to change: "
                     "the director looks again")
    if changed - noted:
        raise Refuse(f"the mend changed {', '.join(sorted(changed - noted, key=beat_no))}, which the director did not ask for "
                     f"({', '.join(sorted(noted, key=beat_no))}): the director looks again")
    loose = unnoted(pdir, diff.get("reworded") or [], noted)
    if loose:
        raise Refuse(f"the storyboard's words changed since the director's look at {', '.join(loose)}, where no note names a beat: the director looks again")
    if noted - changed:
        raise Refuse(f"the director asked for a change of {', '.join(sorted(noted - changed, key=beat_no))}, and that beat did not "
                     f"change: the note is not answered (or the change is too small to measure: the director looks again)")
    words = f"; the director put {', '.join(diff['reworded'])} into other words at that look" if diff.get("reworded") else ""
    return (f"second look by the producer after the director's notes: beats changed {', '.join(diff['changed'])}, the ones "
            f"the director asked for; {len(diff.get('same') or [])} the same{words}")


def unnoted(pdir, reworded, noted):
    """Of the storyboard's words that changed since the look (blockdiff.py), the ones no note of the director answers for: a shot, a beat, a claim
    is answered for by a noted beat of its shot. (The director puts a mended picture into its words in the look itself. A sound
    row changes no picture.)"""
    sb = storyboard_of(pdir)
    spans = {f"{r['track']} {r['id']}": (float(r["start"]), float(r["end"])) for r in H.table(sb, "Timing sheet", strict=True)}
    for r in H.table(sb, "Must be seen", strict=True):
        beat, second = re.match(r"R\d+", r["at"]), re.match(r"\d+(?:\.\d+)?", r["at"])
        spans[f"claim {r['id']}"] = spans.get(f"read {beat.group()}") if beat else (float(second.group()),) * 2 if second else None
    meet = lambda a, b: bool(a and b) and a[0] < max(b[1], b[0] + .01) and b[0] < max(a[1], a[0] + .01)                 # noqa: E731
    mine = [q for k, q in spans.items() if k.startswith("shot ") and any(meet(q, spans.get(f"read {n}")) for n in noted)]
    return [k for k in reworded if not k.startswith("sfx ") and not any(meet(spans.get(k), q) for q in mine)]


def beat_no(read):
    return int(re.sub(r"\D", "", read) or 0)


def note_text(note):
    """The words of the director's notes: the note itself, and the notes file it names."""
    text = str(note or "")
    for word in text.split():
        f = P.ROOT / word.strip("`'\".,;:()")
        if "/" in word and os.path.isfile(f):               # (a word of a note that is too long for a file name is no error)
            text += "\n" + f.read_text(encoding="utf-8")
    return text


def noted_beats(record):
    """The beats (R<n>) the director's notes name: in the record's note, or in the notes file the note names."""
    return set(re.findall(r"\bR\d+\b", note_text(record.get("note"))))


def keep_look(pack):
    """Keep the sheets and the pack the director sent back, as checks/blocking-look<n>.jpg, -beside.jpg and .json
    (blockdiff.py)."""
    checks = Path(pack).parent
    n = 1 + len(list(checks.glob("blocking-look*.json")))
    for end in (".jpg", "-beside.jpg", ".json"):
        if (checks / f"blocking{end}").is_file():
            shutil.copyfile(checks / f"blocking{end}", checks / f"blocking-look{n}{end}")


def claims_of(pdir, probe):
    """The verdicts of a blocking pack's claims (checks/probe.json), when that report is the pack's own."""
    pj = read_json(Path(pdir) / "checks" / "probe.json", "claims report: run blocking.py")
    if pj.get("scene_sha1") != BL.scene_hash(pdir):
        raise Refuse("checks/probe.json is of an older scene.js: run blocking.py again")
    if pj.get("errors") != probe["errors"]:
        raise Refuse(f"checks/probe.json has {pj.get('errors')} errors and the pack has {probe['errors']}: it is not the pack's own "
                     f"claims report: run blocking.py again")
    return pj.get("verdicts") or []


def void_words(pdir):
    """Why an acceptance of the look before no longer counts, for the claims of a mended pack (probe.py "void")."""
    f = Path(pdir) / "checks" / "probe.json"
    pj = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    return "".join(f"; {key_of(v)}: {v['void']}, so its acceptance is void" for v in pj.get("verdicts") or [] if v.get("void"))


def key_of(v):
    return f"{v.get('id')}@{float(v.get('t') or 0):.2f}"


def fails(v):
    """A verdict that is an error: the claim does not hold, and no look settled it (probe.py)."""
    return not v.get("ok") and not v.get("by_look")


def settled(record):
    """True when a look's record settled a claim, by a number or by the look itself."""
    return bool(record.get("held") or record.get("not_held"))


def held_numbers(verdicts):
    """Failing claims, as a look that accepts them holds them: ({"<id>@<t>": {"must", "paper", "got", "held", "edge"?}},
    [the ones with no number to hold])."""
    held, loose = {}, []
    for v in verdicts:
        number = C.hold(v.get("must"), v["got"], v.get("paper")) if v.get("got") is not None else None
        if number is None:
            loose.append(key_of(v))
            continue
        held[key_of(v)] = {"must": v.get("must"), "paper": v.get("paper"), "got": v["got"], "held": number,
                           **({"edge": True} if v.get("edge") else {})}
    return held, loose


def still_settled(verdicts, before):
    """What the look before (its record) accepted and still stands in this pack, as probe.py judged it: (held, not_held)."""
    if before.get("verdict") != "revise":
        return {}, []
    stands = {key_of(v) for v in verdicts if v.get("set_at_look")}
    return ({k: h for k, h in (before.get("held") or {}).items() if k in stands},
            [k for k in before.get("not_held") or [] if k in stands])


def numbers(held, loose, word):
    """The words of a record's basis for the claims a look settled."""
    said = "; ".join(f"{k.split('@')[0]} {v['got']:g} for {v['paper']:g}, held to {v['held']:g}" for k, v in sorted(held.items()))
    return (f"; {word}: {said}" if held else "") + (f"; not held, for a look on the finished scene: {', '.join(loose)}" if loose else "")


def dropped(pdir, header):
    """Why a version that the owner dropped is accepted no more, and the way on."""
    word = R.latest(pdir / "piece.md", FUNCTIONS["owner"]) or {}
    return (f"{pdir.name} was dropped by the owner on {word.get('date') or '-'} (\"{str(word.get('note') or '-')[:120]}\"). " + (
        f"When the owner takes the word back: python3 src/prod/accept.py owner {pdir.name} OK --note \"<the owner's words>\"" if OUT.went_out(pdir) else
        f"When the owner wants it after all, a new version goes on from it: {OUT.next_version(header)}"))


def owed_words(a, pdir, ph):
    """What this version has to answer: each word that was said about an older one and that no version has answered yet (outputlib.films_of, "back"). Whoever
    accepts it has looked for every one of them, and says what became of it (--mended). -> the words of the basis; the record names what it answers."""
    owed, photo = OUT.owed_by(pdir, ph), ph.get("format") == "photo"
    a.record_extra = {**(getattr(a, "record_extra", None) or {}), "answers": [{key: w[key] for key in ("piece", "line", "words")} for w in owed]}
    if not owed:
        return []
    said, late = a.mended or "", OUT.said_after(owed, pdir, ph)
    unsaid = [str(n) for n in range(1, len(owed) + 1) if len(owed) > 1 and not re.search(rf"(?:^|[;\n])\s*{n}\s*[:)]\s*\S", said)]        # (a second, "to 2: …", is no number of a word)
    problem = WV.reason_problem(said, None if photo else pdir) or (f"says nothing of {', '.join(unsaid)}" if unsaid else None)
    if problem:
        form = "; ".join(f"{n}: <what is seen now, at which second>" for n in range(1, len(owed) + 1)) if len(owed) > 1 else "<what is seen now, at which second>"
        raise Refuse(f"{OUT.in_words(owed)}, and this version is the answer: look at the finished film for {'each of them' if len(owed) > 1 else 'it'} (of a sound: what the checks measure "
                     f"there now; the owner is told to listen for it), and say what became of {'them' if len(owed) > 1 else 'those words'}: --mended \"{form}\""
                     + (f" (it {problem})" if said else "")
                     + (f". Its film was all made before {OUT.in_words(late)}, and is that very file still: what it does not have right yet is mended first, each thing by the function that "
                        f"owns it, then python3 src/prod/closing.py {pdir.name}" if late else ""))
    a.record_extra["mended"] = said
    return [f"it answers {P.plural(len(owed), 'word')} about {', '.join(dict.fromkeys(w['piece'] for w in owed))}"]


def check_photo(a, pdir, ph):
    """A photo. No program measures one (maker-checklist.md §4): its panels are all there, its page says who made them, and whoever accepts it has looked at
    every one of them and says what is there. The record stands on piece.md, and names every panel's file."""
    storyboard_of(pdir)
    final, want = pdir / str((ph.get("files") or {}).get("final")), (ph.get("render") or {}).get("duration_s")
    have, went = sorted((pdir / "renders").glob("p[0-9]*.jpg")), OUT.went_out(pdir)
    if went and not OUT.is_marked(pdir, ph, went):
        raise Refuse(OUT.closed(pdir, ph))
    back = sent_back(pdir, ph)
    if back:
        raise Refuse(back)
    if not final.is_file() or len(have) != want:
        raise Refuse(f"{P.plural(want or 0, 'panel')} planned, and {len(have)} in {P.rel(pdir / 'renders')}/ (p01.jpg, p02.jpg …: src/video/still.sh, one command for each)")
    lost = [key for key in ("made", "made_by") if not ph.get(key)]
    if lost:
        raise Refuse(f"{P.rel(pdir / 'piece.md')} has no {' and no '.join(lost)}: a photo's page is filled in by whoever made it (maker-checklist.md §4)")
    if not WV.sentence(a.looked or ""):
        raise Refuse("no program looks at a photo: open every panel, and its copy of 360 px, and say what is seen on them: --looked \"<panel by panel>\"")
    basis = [f"{P.plural(len(have), 'panel')}, each looked at", *owed_words(a, pdir, ph)]
    a.fill, a.record_extra = {}, {**a.record_extra, "looked": a.looked, **OUT.mark_of(pdir, ph)}
    return pdir / "piece.md", "; ".join(basis)


def check_piece(a):
    pdir = piece_dir(a.target)
    ph, _ = P.read_header(pdir / "piece.md")
    if ph.get("status") == "dropped":
        raise Refuse(dropped(pdir, ph))
    if ph.get("format") == "photo":
        return check_photo(a, pdir, ph)
    sb = storyboard_of(pdir)
    left, others = own_open(sb)
    if left:
        raise Refuse(f"the film was begun ahead of its build (VP12, --ahead), and what it shows itself is not finished: {'; '.join(left)}")
    sh, _ = P.read_header(sb)
    report = pdir / "report.md"
    rh, problem = P.read_header(report)
    if problem or rh.get("type") != "report" or rh.get("piece") != pdir.name:
        raise Refuse(problem or f'{P.rel(report)}: the header must have "type": "report" and "piece": "{pdir.name}"')
    if rh.get("goes_on_from") and not (rh.get("made") and rh.get("made_by")):       # it came along with the finished film before it (newpiece.py)
        raise Refuse(f'{P.rel(report)} is still the report of {rh["goes_on_from"]}: write what became of each mend under "What this version mends", and in the header '
                     f'"made", "made_by" and "effort" of this version')
    if scripted(pdir) and R.state(pdir / "checks" / "blocking.json", FUNCTIONS["blocking"]) != "pass":
        raise Refuse("the blocking has no pass record: the director looks at the blocking before a video is finished")
    stale = of_storyboard(pdir)
    if stale:
        raise Refuse(stale)
    final = (ph.get("files") or {}).get("final")
    if not final or not (pdir / final).is_file():
        raise Refuse(f"the final file is missing ({final})")
    strict = scripted(pdir)                 # a season made from a movie script: every report names what it measured

    def same(name, got, key, path, again):
        """A report must be of the file as it is now: its hash of what it measured equals the file's hash (a scene:
        the hash of the scene, which for a scene made in segments covers every part file)."""
        if got.get(key) is None and not strict:
            return                                      # a report of an older season carries no hash
        measured = {"scene_sha1": BL.scene_hash, "sound_sha1": P.sound_sha1}.get(key)      # with the parts and the moments they read
        now = None if not Path(path).is_file() else measured(pdir) if measured else P.sha1_of(path)
        if now is None or got.get(key) != now:
            raise Refuse(f"checks/{name} is not of {Path(path).name} as it is now (it changed after the check, or the report "
                         f"names no \"{key}\"): {again}")

    def errors_of(name, got, what):
        """A report says how many errors it found: a whole number. A report without that number proves nothing."""
        n = got.get("errors")
        if not isinstance(n, int) or isinstance(n, bool):
            raise Refuse(f'checks/{name} has no "errors" number: it is not a report of its program (run it again)')
        if not n:
            return ""
        rec = WV.waiver(pdir / "checks" / name)      # errors that are a tool limit, signed off on this very report (VP31)
        if not rec or rec.get("errors") != n:
            raise Refuse(what.format(n=n) + HINT)
        return f"{n} errors signed off ({rec['limit']})"

    basis = []
    back = sent_back(pdir, ph)
    if back:
        raise Refuse(back)
    went = OUT.went_out(pdir)
    if went and went["file_sha1"] != P.sha1_of(pdir / final):
        raise Refuse(f"{pdir.name} was finished on {went['date']}, and {Path(final).name} is another file now. A finished film is never changed (it stood in the output, and somebody "
                     f"may have taken it): what is mended is the next version, which begins with what stands here: {OUT.next_version(ph)}")
    limits_logged(report)
    basis += owed_words(a, pdir, ph)
    got = read_json(pdir / "checks" / "probe.json", "claims report")
    signed = errors_of("probe.json", got, "the claims has {n} errors (checks/probe.json)")
    same("probe.json", got, "scene_sha1", pdir / "scene.js", "run blocking.py --final on the finished scene")
    if strict and not P.made_from(got, sb):
        raise Refuse("checks/probe.json measured the claims of an older storyboard: run blocking.py --final again")
    looks = looked_at(a, pdir, got.get("looks") or [])
    basis.append(f"claims: {signed or '0 errors'}{looks}")
    if strict:
        if not (pdir / "checks" / "final.jpg").is_file():
            raise Refuse("no checks/final.jpg: run blocking.py --final (the finished video's frame per beat, and the claims again)")
        fin = read_json(pdir / "checks" / "final.json", "report of the final sheet: run blocking.py --final")
        same("final.json", fin, "scene_sha1", pdir / "scene.js", "run blocking.py --final on the finished scene")
        older = RR.stale(pdir, fin)              # the frames are of the scene and the kit as they are now (renderrec.py)
        if older:
            raise Refuse(older)
        stays = RR.word(pdir, fin)               # … or somebody said why a change that no beat shows needs no new render
        if stays:
            basis.append(f'the scene changed after the render, and the film stays: "{stays["why"]}"')
    finish = read_json(pdir / "checks" / "finish.json", "finish report: run src/prod/finish.py")
    if Path(str(finish.get("out"))).name != Path(final).name:
        raise Refuse(f"checks/finish.json is of another file ({finish.get('out')}), not {final}")
    same("finish.json", finish, "sha1", pdir / final, "run src/prod/finish.py again")
    lost = [k for k in MEASURED if finish.get(k) is None]
    if lost:
        raise Refuse(f"checks/finish.json has no {', '.join(lost)}: it is not the report src/prod/finish.py writes (run it again)")
    older = RR.older_mix(pdir, finish)
    if older:
        raise Refuse(older)
    got = read_json(pdir / "checks" / "vcheck.json", "video check report")
    signed = errors_of("vcheck.json", got, "the video check has {n} errors (checks/vcheck.json)")
    same("vcheck.json", got, "file_sha1", pdir / final, "run vcheck.py again")
    basis.append(f"video check: {signed or '0 errors'}")
    unseen = RV.owed(pdir, ph) if strict else None
    if unseen:
        raise Refuse(unseen)
    if strict and ph.get("review"):
        rec = R.latest(pdir / "review.md", RV.FUNCTION)
        basis.append(f"review: {P.plural(rec.get('findings') or 0, 'finding')}, {rec.get('open') or 0} open")
    if any(r["track"] == "sfx" for r in H.table(sb, "Timing sheet", strict=True)):
        got = read_json(pdir / "checks" / "cuecheck.json", "cue check report: run cuecheck.py")
        signed = errors_of("cuecheck.json", got, "{n} sound rows have no cue, or the soundtrack is an older one (checks/cuecheck.json)")
        same("cuecheck.json", got, "sound_sha1", pdir / "sound.py", "run the piece's sound.py and cuecheck.py again")
        older = RR.older_sound(pdir)
        if older and got.get("older") != older:       # (what the cue check itself found is one of its errors, settled above)
            raise Refuse(older)
        basis.append(f"cues: {signed or '0 missing'}")
    if (pdir / "checks" / EV.REPORT).is_file():       # his feet (events.py): a few pictures short is told; a shot where he flickers is an error
        signed = errors_of(EV.REPORT, read_json(pdir / "checks" / EV.REPORT, "count of his strides: run events.py"),
                           "{n} of the shots he walks in give him too few pictures a stride: he flickers there (checks/" + EV.REPORT + ")")
        basis += [f"his strides: {signed}"] if signed else []
    basis.append(EV.legs_line(pdir))
    if others:
        a.record_extra = {**(getattr(a, "record_extra", None) or {}), "alone": others}
        basis.append(f"passed while the build goes on for other films ({'; '.join(others)}): all that it shows itself has passed. Its pictures are kept "
                     f"before the next hand-in: {rigcheck.add_command(K.of_season(H.parse_id(pdir.name)['series']), pdir, ph)}")
    for key in ("made", "made_by"):
        if not rh.get(key):
            raise Refuse(f'the report\'s header has no "{key}"')
    a.record_extra = {**(getattr(a, "record_extra", None) or {}), "file_sha1": P.sha1_of(pdir / final)}
    a.fill = {"engine": engine_state(pdir), "measured": {k: finish.get(k) for k in MEASURED},
              "effort": {**(ph.get("effort") or {}), **(rh.get("effort") or {})}, "made": rh["made"], "made_by": rh["made_by"]}
    return report, "; ".join(basis)


def looked_at(a, pdir, looks):
    """The claims of a finished piece that are held by a look (probe.py "looks"): whoever accepts the piece has looked at
    them, and says what is there (--looked). Returns the words for the basis; the record keeps what was said."""
    a.record_extra = {**(getattr(a, "record_extra", None) or {}), "looked": a.looked}
    if not looks:
        return ""
    unsaid = [k for k in looks if not re.search(rf"(?<![\w.]){re.escape(k.split('@')[0])}\b", a.looked or "")]
    problem = f"nothing is said of {', '.join(unsaid)}" if unsaid else WV.reason_problem(a.looked, pdir)
    if problem:
        cid, t = looks[0].split("@")
        raise Refuse(f"{', '.join(looks)} {'is' if len(looks) == 1 else 'are'} held by a look, not by a number (accepted by the director at "
                     f"the blocking pass; no number can hold it): look at that second of the finished scene (checks/final-looks.jpg, or "
                     f"the video) and say what is seen there: --looked \"{cid} at {t}: <what is seen>\"" + (f" ({problem})" if a.looked else ""))
    return f", {len(looks)} held by a look ({', '.join(looks)})"


CHECKS = {"staging": check_staging, "build": check_build, "storyboard": check_storyboard, "blocking": check_blocking,
          "piece": check_piece}


def sent_back(pdir, ph):
    """Why this version is not accepted once more, or None: the last word of the owner about it is a FIX (or a DROP), and the film is byte for byte the one they
    saw. (An old FIX does not name the file: it is then the one of the finish of that time, which does not say what it was mixed from.)"""
    last = R.latest(Path(pdir) / "piece.md", FUNCTIONS["owner"]) or {}
    if last.get("owner_verdict") not in ("FIX", "DROP"):
        return None
    if not last.get("file_sha1"):
        f = Path(pdir) / "checks" / "finish.json"
        finish = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        last = {**last, "file_sha1": None if finish.get("from") else finish.get("sha1")}
    if not OUT.is_marked(pdir, ph, last):
        return None
    return (f"{(ph.get('files') or {}).get('final')} is the very file the owner sent back on {last['date']} (\"{str(last.get('note') or '')[:80]}\"): "
            f"what the owner named is mended in the next version: {OUT.next_version(ph)}. When the owner takes the word back: accept.py owner {pdir.name} OK --note \"<the owner's words>\"")


def goes_into(pdir, who, words, date):
    """What comes next when a finished film was sent back: its next version. When a newer one is being made already, the words go into that one
    (its "change_note"), and nobody opens another."""
    h = P.read_header(pdir / "piece.md")[0]
    work = OUT.film_of(pdir, h)["work"]
    if not work:
        return f"the version that mends it, which begins as this film: {OUT.next_version(h)}"
    said = f"{who} sent {pdir.name} back on {date}: \"{words}\""
    set_header(work[0] / "piece.md", {"change_note": "; ".join(x for x in (work[1].get("change_note"), said) if x)})
    made = " Its film was all made before them: it is mended before it is accepted" if made_already(pdir, h) else ""
    return (f"{work[0].name}, which is being made already: these words stand in its piece.md now (\"change_note\"), it mends them too, and its acceptance asks what became of them "
            f"(--mended). No other version is opened.{made}")


def made_already(pdir, h):
    """{the version that is being made: the hash of its film}, when that film was all made before a word about this one was said, or None. The word keeps it: as
    long as it is that very file, nobody has mended it with those words in mind (outputlib.said_after)."""
    work = None if h.get("format") == "photo" else OUT.film_of(pdir, h)["work"]               # (a photo is several files, and no program can say which of them was mended)
    final = work and work[0] / str((work[1].get("files") or {}).get("final"))
    return {work[0].name: P.sha1_of(final)} if work and OUT.number_of(work[0]) > OUT.number_of(pdir) and final.is_file() else None


def stands(film):
    """How the version that counts is spoken of: it stands in the output, unless something held it up."""
    season = P.series_of(Path(P.id_path(film)).parent.name)
    there = any(f.get("piece") == film for f in (OUT.read(season) or {}).get("films") or [])
    return f"{film} stands in the output" if there else f"{film} is finished, and is the one that counts (it is not in the output yet: python3 src/output.py {season} says why)"


def elsewhere(pdir, verdict, date):
    """What the owner's OK or DROP leaves as it is, when it was said of a version that is not the only one: one line, or None."""
    at, me = OUT.film_of(pdir, P.read_header(pdir / "piece.md")[0]), OUT.number_of(pdir)
    word = lambda film, what: f"python3 src/prod/accept.py owner {film} {what} --note \"<the owner's words>\""                        # noqa: E731
    out, work, back = at["out"] and at["out"][0].name, at["work"] and at["work"][0].name, at["back"] and at["back"][0]["piece"]
    if out and out != pdir.name:
        return stands(out) + (f", and this OK changes nothing there. When the owner wants {pdir.name} back: their DROP of the newer one, {word(out, 'DROP')}" if verdict == "OK" else "")
    if work and OUT.number_of(work) > me:
        return f"{work} is being made, and takes its place when it is finished. When the owner does not want that one: {word(work, 'DROP')}"
    if verdict == "OK" and back and OUT.number_of(back) > me:
        return (f"{back} was sent back before, and its mend is still owed: it takes the place of {pdir.name} when it is finished. When the owner is content with {pdir.name} and does not want "
                f"it any more: {word(back, 'DROP')}")
    if verdict == "DROP" and back:
        return f"{back} was sent back before, and its mend is still owed. When the owner does not want that film at all: {word(back, 'DROP')}. When it is good as it is: {word(back, 'OK')}"
    if verdict == "DROP" and any(OUT.number_of(film) < me and OUT.went_out(film) for fmt, _, film in P.pieces_in(pdir.parent) if fmt == pdir.name.split("-")[-2]):
        return f"nothing stands in the output for it now. An older version comes back with the owner's OK: {word('<its content id>', 'OK')}"
    return None


def owner_verdict(a, date):
    verdict = (a.extra or "").upper()
    if verdict not in OWNER_STATUS:
        raise Refuse("the owner's verdict is OK, FIX or DROP")
    if not a.note:
        raise Refuse('give the owner\'s words: --note "<word for word>"')
    reasons = [x.strip() for x in (a.reason or "").split(",") if x.strip()]
    bad = [x for x in reasons if x not in FIX_REASONS]
    if bad:
        raise Refuse(f"--reason {', '.join(bad)}: one of {', '.join(FIX_REASONS)}")
    pdir = piece_dir(a.target)
    f = pdir / "piece.md"
    h, _ = P.read_header(f)
    final = pdir / str((h.get("files") or {}).get("final"))
    went, at = OUT.went_out(pdir), OUT.film_of(pdir, h)
    if verdict != "DROP":                    # the owner may drop a film at any time; OK and FIX are about a finished one
        if h.get("status") == "dropped" and not went and scripted(pdir):
            raise Refuse(f"it never was finished: {dropped(pdir, h)}")
        if h.get("status") in ("planned", "in_progress") and not went and not sent_back(pdir, h):       # (one that was sent back or taken back was finished once)
            raise Refuse(f'the owner speaks of a finished film: {pdir.name} has the status "{h.get("status")}" (accept.py piece comes first)')
        newer = at["out"] and at["out"][0].name
        if verdict == "FIX" and newer and OUT.number_of(newer) > OUT.number_of(pdir):
            raise Refuse(f"{stands(newer)}, in the place of {pdir.name}: when that is the film the owner watched, the word is about it (accept.py owner {newer} FIX …). When they "
                         f"want the older one, mended: first their DROP of the newer one (accept.py owner {newer} DROP …), then this word again")
        # a typed status proves nothing: the acceptance is a record. The word is about the file the owner watched, whatever the script or the storyboard have become since
        if scripted(pdir) and not OUT.accepted(pdir) and not went:
            raise Refuse(f"{pdir.name} has no acceptance record on its report as it is now (accept.py piece comes first)")
        if went and not OUT.is_marked(pdir, h, went):
            raise Refuse(f"{final.name} is not the file that was finished as {pdir.name} on {went['date']}, and the owner watched that one: bring it back first (the output holds "
                         f"a copy of it)" if h.get("format") != "photo" else
                         f"a panel of {pdir.name} is not the file that was finished on {went['date']}, and the owner saw that one: bring it back first (the output holds a copy of each)")
    owner = dict(h.get("owner") or {})
    owner.pop("unseen", None)                # (an older version kept an OK that was given without a look: it is a real one now)
    owner.update(rounds=int(owner.get("rounds") or 0) + 1, verdict=verdict, date=date, fix_reasons=list(owner.get("fix_reasons") or []) + reasons)
    engine = h.get("engine") or {}
    held = held_since(pdir, engine) if engine.get("dirty") else None             # (the producer commits after the acceptance: that commit holds the film)
    set_header(f, {"status": OWNER_STATUS[verdict], "owner": owner, **({"engine": {**engine, "commit": held, "dirty": False}} if held else {})})
    text = f.read_text(encoding="utf-8").rstrip("\n")
    if not re.search(r"^## Owner notes\s*$", text, re.M):
        text += "\n\n## Owner notes"
    text += f"\n- Owner round {owner['rounds']} ({date}): \"{a.note}\" → {verdict}\n"
    f.write_text(text, encoding="utf-8")
    was_finished = went or OUT.is_finished(pdir, h) or not scripted(pdir) and h.get("status") in OUT.FINISHED        # (one that is dropped while it is being made has no file that anybody watched)
    R.add(f, FUNCTIONS["owner"], "owner", "pass" if verdict == "OK" else ("fail" if verdict == "DROP" else "revise"), a.note, date=date, owner_verdict=verdict,
          **(OUT.mark_of(pdir, h) if was_finished else {}), made=made_already(pdir, h) if verdict == "FIX" else None)
    print(f"{verdict} owner {pdir.name} status {OWNER_STATUS[verdict]}")
    season = P.series_of(pdir.parent.name)
    there = [x["file"] for q in (OUT.read(season) or {}).get("films") or [] if q.get("piece") == pdir.name for x in q.get("files") or []]
    out = to_output(season)
    still = [n for n in there if verdict != "OK" and (OUT.folder_of(season) / n).is_file() and n not in OUT.written(OUT.read(season))]
    if verdict == "FIX":
        print(f"next: the page that owns the note first (video-production.md §5c); then {goes_into(pdir, 'the owner', a.note, date)}")
    elif elsewhere(pdir, verdict, date):
        print(f"NOTE {elsewhere(pdir, verdict, date)}")
    if still:
        print(f"ERROR accept {pdir.name} the word is on the record (do not give it again), but {', '.join(still)} still stands in the output: somebody changed it by hand. Move it away")
    print(json.dumps({"errors": len(still), "piece": pdir.name, "status": OWNER_STATUS[verdict], "output": out}))
    return 1 if still else 0


def to_output(season_id):
    """The season's output, written as its films stand now (src/common/outputlib.py). The acceptance, or the owner's word, is on the record already:
    what stops the copying is named, and stops nothing else."""
    try:
        got = OUT.fill(season_id, P.ROOT)
    except (OUT.OutputError, OSError) as e:
        print(f"WARN output {season_id} - {e}; when that is put right: python3 src/output.py {season_id}")
        return None
    where = f"{OUT.FOLDER}/{season_id}/"
    for wrong in got["bad"]:
        print(f"WARN output {season_id} - {wrong}; when that is put right: python3 src/output.py {season_id}")
    if got["wrote"] or got["took_out"]:
        print(f"OUTPUT {where}: " + "; ".join(x for x in (f"written: {', '.join(got['wrote'])}" if got["wrote"] else "",
                                                          f"taken out: {', '.join(got['took_out'])}" if got["took_out"] else "") if x))
    for told in got["told"]:
        print(f"NOTE output {season_id} - {told}")
    return where if got["films"] else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("what", choices=sorted(FUNCTIONS))
    ap.add_argument("target")
    ap.add_argument("extra", nargs="?")
    ap.add_argument("--by")
    ap.add_argument("--verdict", choices=("pass", "revise"), default="pass")
    ap.add_argument("--note")
    ap.add_argument("--reason")
    ap.add_argument("--accept-failed", action="append", dest="accept_failed",
                    help="blocking, the director: the failing claims whose picture is right, each with why (\"P8: <why>\"); with a pass or a revise")
    ap.add_argument("--change", help="blocking, with a revise: the beats the mend has to change (\"R4, R7\"); without it, every beat the notes name")
    ap.add_argument("--looked", action="append", help="piece: what is seen on the finished scene at each claim that is held by a look (\"P7 at 48.30: <what>\"); one text for all of them, or once for each. A photo: what is seen on its panels")
    ap.add_argument("--mended", help="piece, a version that answers a film that was sent back: what became of those words (\"<what is seen now, at which second>\"; several: \"1: …; 2: …\")")
    ap.add_argument("--ahead", help="storyboard: why this film may begin before its lots are finished: what they still make, and that it shows none of it")
    ap.add_argument("--not-met", dest="not_met", help="build: why this lot may pass although its things never stood on the season's meeting sheet (lots.py)")
    ap.add_argument("--second-look", dest="second_look", action="store_true",
                    help="blocking: the producer's look at a mend, after the director's notes (needs blockdiff.py)")
    ap.add_argument("--own-work", dest="own_work", help="with --by producer | maker: whoever passes it made it himself; why nobody else looks at it")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    a = ap.parse_args(argv)
    a.looked = " ".join(a.looked) if a.looked else None                  # said once for each claim, or in one text: all of it counts
    a.accept_failed = "; ".join(a.accept_failed) if a.accept_failed else None
    try:
        if a.what == "owner":
            return owner_verdict(a, a.date)
        if not a.by:
            raise Refuse("say who approves: --by producer | director")
        if a.second_look and a.what != "blocking":
            raise Refuse("--second-look is for a blocking")
        if a.ahead is not None and a.what != "storyboard":
            raise Refuse("--ahead goes with the approval of a storyboard")
        if a.mended is not None and (a.what != "piece" or a.verdict != "pass"):
            raise Refuse("--mended goes with the acceptance of a finished film (piece)")
        if a.change is not None and (a.what != "blocking" or a.verdict != "revise"):
            raise Refuse("--change goes with the notes on a blocking (--verdict revise)")
        if a.own_work is not None and (a.verdict != "pass" or a.second_look or a.by.split("/")[0] not in OWN or not WV.sentence(a.own_work)):
            raise Refuse(f"--own-work goes with a plain pass by the one who made it (--by {' | '.join(OWN)}), and says in a sentence why nobody else looks at it")
        if a.by.split("/")[0] != BY[a.what] and a.own_work is None and not (a.what == "blocking" and a.second_look and a.verdict == "pass"):
            raise Refuse(f"{FUNCTIONS[a.what]} is the {BY[a.what]}'s: --by {BY[a.what]} (the one whose look or check this record stands for). Never sign for "
                         f"somebody who did not look: where nobody but its maker can, --by {' | '.join(OWN)} --own-work \"<why nobody else looks at it>\"")
        if a.what == "build" and not a.extra:
            raise Refuse("a build approval names the lot: accept.py build <season_id> <lot>")
        if a.verdict == "revise":                       # a "revise" needs no check: it records the notes' place
            if not a.note:
                raise Refuse('a "revise" says what to change: --note "<the notes, or the notes file>"')
            target = {"staging": lambda: P.staging_page(SG.of(a.target)[0], P.ROOT, SG.of(a.target)[1]),
                      "build": lambda: P.ROOT / "content" / a.target / "build" / f"report-{a.extra}.md",
                      "storyboard": lambda: sb_file(a.target),
                      "blocking": lambda: piece_dir(a.target) / "checks" / "blocking.json",
                      "piece": lambda: OUT.report_of(piece_dir(a.target))}[a.what]()
            if not target.is_file():
                raise Refuse(f"no {P.rel(target)}")
            if a.what == "piece":
                film, h = target.parent, P.read_header(target.parent / "piece.md")[0] or {}
                if h.get("status") == "dropped":
                    raise Refuse(dropped(film, h))
                if OUT.the_ok(film, h):
                    raise Refuse(f"the owner has said OK to {film.name}: it stays as it is. What is better is its next version, which takes its place when it is finished: {OUT.next_version(h)}")
                newer = OUT.film_of(film, h)["out"]
                if newer and OUT.number_of(newer[0]) > OUT.number_of(film):
                    raise Refuse(f"{stands(newer[0].name)}, in the place of {film.name}: when the fault is in that one too, the word is about it")
            basis = "notes"
            if a.what == "blocking":
                change = to_change(a, target)           # the beats the mend is held to (the second look)
                basis = settle_at_revise(a, target)     # the claims it accepts, for the mended pack (probe.py)
                a.record_extra = {**(getattr(a, "record_extra", None) or {}), "change": change}
                keep_look(target)                       # the sheets the director saw, for blockdiff.py
        else:
            target, basis = CHECKS[a.what](a)
    except Refuse as e:
        print(f"ERROR accept {a.target} {e}")
        print(json.dumps({"errors": 1, "accepted": False}))
        return 1
    pdir = target.parent
    was = (P.read_header(pdir / "piece.md")[0] or {}) if a.what == "piece" else {}
    back = a.what == "piece" and a.verdict == "revise" and (was.get("status") in OUT.FINISHED or bool(OUT.went_out(pdir)))        # the producer takes a finished film back
    if a.what == "piece" and a.verdict == "pass":                       # (the same file once more, with the owner's OK on it: that word stays)
        set_header(pdir / "piece.md", {**a.fill, "status": "approved" if OUT.the_ok(pdir, was) else "ready_for_owner"})
    elif back:                                                          # the word names its file, which is never changed
        a.record_extra = {**(getattr(a, "record_extra", None) or {}), **OUT.mark_of(pdir, was), "made": made_already(pdir, was)}
        set_header(pdir / "piece.md", {"status": "in_progress"})
    if a.own_work:
        a.record_extra = {**(getattr(a, "record_extra", None) or {}), "own_work": a.own_work.strip()}
    kept, said = draw_sheets(a) if a.what == "build" and a.verdict == "pass" and a.draws else (None, [])
    rec = R.add(target, FUNCTIONS[a.what], a.by, a.verdict, a.note, date=a.date, basis=basis, **(getattr(a, "record_extra", None) or {}))
    print(f"{a.verdict.upper()} {a.what} {rec['output']} ({basis})")
    if kept:
        rigcheck.store_kept(kept, a.target, a.extra, P.ROOT)
    for line in said:
        print(line)
    if a.what == "piece" and a.verdict == "pass" and (a.fill.get("engine") or {}).get("dirty"):
        names, out = not_in_git(pdir)
        print(f"NOTE {pdir.name}: its record names the commit before it (\"dirty\"), for git does not hold yet what it was made from: {', '.join(names[:6])}"
              + (f" and {len(names) - 6} more" if len(names) > 6 else "") + ". Commit it now, before the kit goes on for another film, and give this command again: the "
              "record then names the commit that holds it" + (f" (.gitignore leaves out {', '.join(out)}: git add -f)" if out else ""))
    folder = None
    if back or a.what == "piece" and a.verdict == "pass":               # taken back: it goes out of the output; finished: it goes into it
        folder = to_output(P.series_of(pdir.parent.name))
        if a.verdict != "pass":
            print(f"next: {goes_into(pdir, 'the producer', a.note, a.date)}")
        elif scripted(pdir) and was.get("format") != "photo":           # the kit is held to it from now on
            print(f"next: hold the kit to this film: {rigcheck.add_command(K.of_season(K.season_of(pdir.name)), pdir, was)}")
    print(json.dumps({"errors": 0, "accepted": a.verdict == "pass", "function": FUNCTIONS[a.what], "output": rec["output"], **({"folder": folder} if a.what == "piece" else {})}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
