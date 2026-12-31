#!/usr/bin/env python3
"""newpiece.py: make the next content-piece folder and its piece.md (function VP13 open_piece;
plan/production/producer.md §4).

usage: python3 src/prod/newpiece.py <storyboard_id> --platforms <codes> [--change-type <type>]
           [--parent <content_id>] [--changed a,b] [--note "<text>"] [--sources <content_ids>]

Who runs it: the producer (step 4), once per finish group, after the storyboard is approved.
It writes ONE new folder content/<series>/<episode>/<content_id>/ with piece.md, and never overwrites.
It refuses (ERROR, nothing written) when:
- the storyboard's review isn't "approved";
- a platform isn't in the storyboard's for_platforms;
- the platforms' "finish" blocks differ (they are not one finish group);
- a photo with grab: panels has no finished video piece for the grabbed storyboard;
- a version of the same film is being made already (a season made from a script): what is to be mended goes into that one.
The version = the highest v of that episode and format + 1. The header follows the piece template of
producer.md §4: uses (copied from the storyboard; the fit files of --platforms), render (canvas and fps from the
format; duration_s from the storyboard), settings (from the brief), renderer, ai_parts, effort, owner, files.
change_type, by default: if the storyboard has a piece for the same platforms already, "fix" of the newest one that was not dropped
(the same film once more: it is mended), else "cut" (parent = the storyboard's first piece); without one, "derived" for a
photo with grabs (parent = the finished video piece); "cut" for a text-only storyboard (derived_as text) and "variant" for
another length (derived_as length), with the parent storyboard's first piece as parent; else "new". --change-type and --parent override it.
It never records the git commit: the maker does that at the final render.
A video made in segments (the format's storyboard rules say "segments": true, and the storyboard has segment lines):
the folder also gets scene.js, which only loads the segments' part files and which nobody edits, and one part file
per segment, seg-<n>.js, an empty start that is written over. The scene is all of them together
(prodlib.scene_sha1), and each part registers its shots at the storyboard's own times.
A video of a script-made season whose parent is of the same storyboard goes on from the parent's own files: its scene (the part files)
and its sound.py are copied, with the new ID in them: nothing that is animated is animated again. Only when the film was laid out again since (layout.start_of) do the parts start from that layout.
**A version of a film that is finished already begins as that film** (as_finished): with its blocking pack and the pass of the look at it, its
review with every answer, its drawn pictures and its report. (A finished film stands in the output and is never changed, so every mend of it is a new
version: a FIX of the owner, too.) So a small mend costs what it changes: the pictures that look otherwise are drawn,
and the one who reviewed the film looks at the places that differ (closing.py runs the steps). Nothing of it is a new approval: a page that
changes loses its pass, as everywhere, and the new file is accepted only when it was looked at.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import layout as LY                      # noqa: E402
import moments as MO                     # noqa: E402
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import renderrec as RR                   # noqa: E402
import review as RV                      # noqa: E402
import toollimit as TL                   # noqa: E402

# the piece template's fields, in order (producer.md §4; a test of the core keeps them equal)
FIELDS = ["type", "id", "episode", "storyboard", "format", "aspect", "status", "change_type", "parent", "changed",
          "change_note", "sources", "uses", "render", "settings", "renderer", "ai_parts", "panels", "batch",
          "experiment_id", "arm", "engine", "files", "measured", "effort", "owner", "review", "made", "made_by"]
CHANGE_TYPES = ["new", "fix", "cut", "variant", "derived", "compilation"]       # what each one is: plan/production/producer.md §4
NEEDS_PARENT = {"fix", "cut", "variant", "derived"}
GRAB_RE = re.compile(r"^grab:(?P<sb>[^@\s]+)@(?P<t>[0-9]+(?:\.[0-9]+)?)$")
ENGINE_CONFIG = "src/anim/src/config.js"
# `changed` (when --changed isn't given): the header fields that differ from the parent, by their data names
CHANGED_FIELDS = [
    ("storyboard_id", lambda h: h.get("storyboard")),
    ("aspect", lambda h: h.get("aspect")),
    ("duration_s", lambda h: (h.get("render") or {}).get("duration_s")),
    ("voice_mode", lambda h: (h.get("settings") or {}).get("voice_mode")),
    ("voice_source", lambda h: (h.get("settings") or {}).get("voice_source")),
    ("music", lambda h: (h.get("settings") or {}).get("music")),
    ("text_lang", lambda h: (h.get("settings") or {}).get("text_lang")),
    ("platform_cut", lambda h: sorted((h.get("settings") or {}).get("platform_cut") or [])),
    ("for_platforms", lambda h: sorted((h.get("settings") or {}).get("for_platforms") or [])),
]


def segment_files(content_id, sb_id, segs, moments=False):
    """[(file name, text)]: the scene file of a video made in segments, and the empty start of each part file.
    moments: the storyboard has a table of moments, so the scene file loads them first (src/prod/moments.py)."""
    names = [P.SEGMENT_FILE.format(n=g["n"]) for g in segs]
    scene = P.loader_text(content_id, sb_id, ([P.MOMENTS_JS] if moments else []) + names)
    out = [("scene.js", scene)]
    for g, name in zip(segs, names):
        a, b = g["a"] / 100, g["b"] / 100
        out.append((name,
                    f"// {name}: segment {g['n']}, \"{g['name']}\" ({a:.2f}-{b:.2f}), of {content_id}. From the storyboard {sb_id}.\n"
                    f"// {P.SEGMENT_STUB}, so the other segments can be rendered.\n"
                    f"// The maker of segment {g['n']} writes this file: every shot of the segment, registered at the storyboard's\n"
                    f"// own times. Nothing outside {a:.2f}-{b:.2f} is drawn here.\n"
                    f"(() => {{\n"
                    f"  shots([[{a:g}, () => {{ /* segment {g['n']} is not made yet: plain paper */ }}]]);\n"
                    f"}})();\n"))
    return out


OWN_FILES = ["scene.js", "still.js", "sound.py", "captions*.ass", "thumbnail*.ass"]        # what a maker writes in a piece's folder, beside the part files


def renamed(text, parent, new):
    """A text of the older version, with the new ID in the place of the older one's."""
    return re.sub(rf"(?<![\w-]){re.escape(parent)}(?![0-9])", new, text)


def go_on(parent, new, parts):
    """Copy what the parent's maker wrote into the new piece's folder, with the new ID in the place of the parent's: the scene
    (parts: the part files of the new piece, whose scene.js only loads them; [] for a scene of one file), the sound, the texts.
    Returns the names of what was copied; a part that nobody made (an empty start) is none."""
    out = []
    for f in [parent / n for n in parts] + sorted({f for g in OWN_FILES for f in parent.glob(g) if not (parts and f.name == "scene.js")}):
        text = f.read_text(encoding="utf-8") if f.is_file() else P.SEGMENT_STUB
        if P.SEGMENT_STUB in text:
            continue
        (new / f.name).write_text(renamed(text, parent.name, new.name), encoding="utf-8")
        out.append(f.name)
    return out


def as_finished(parent, new, parent_h, sb_path, note=None, root=P.ROOT):
    """The next version of a finished film begins as that film. Returns (what went along, what did not and why): lists of text.
    The pack goes along only when it is of the storyboard as it is now: what was staged otherwise since is looked at anew."""
    went, not_ = [], []
    checks, old = new / "checks", parent / "checks"
    checks.mkdir(exist_ok=True)

    def text(f, to):
        to.write_text(renamed(f.read_text(encoding="utf-8"), parent.name, new.name), encoding="utf-8")

    # the pack, and the pass of the look at it
    pack = old / "blocking.json"
    if R.state(pack, P.BLOCK_APPROVE, root) == "pass" and P.made_from(RR.read(parent, "blocking.json"), sb_path):
        for f in sorted(old.glob("blocking*")):
            if "-look" not in f.name:                       # (those are the looks before the pass)
                text(f, checks / f.name) if f.suffix == ".json" else shutil.copyfile(f, checks / f.name)
        R.carry(R.latest(pack, P.BLOCK_APPROVE, root), checks / pack.name, root)
        went.append("its blocking pack, with the pass of the look at it")
    else:
        not_.append("its blocking pack: the storyboard was staged otherwise since its pass, or it has none (blocking.py, and the look of VP16)")
    # the drawn pictures, with their numbers: the engine draws only those that look otherwise
    if any((parent / "renders" / "frames").glob("f*.jpg")) and (old / RR.PRINTS).is_file():
        shutil.copytree(parent / "renders" / "frames", new / "renders" / "frames")
        for name in (RR.RECORD, RR.PRINTS):
            text(old / name, checks / name)
        other = (RR.read(parent) or {}).get("rig_sha1") not in (None, RR.now(parent, root)["rig_sha1"])
        went.append("its drawn pictures" + (" (the kit is another one now: what it draws otherwise is drawn again, and review.py --again names each such place)" if other else ""))
    else:
        not_.append("its drawn pictures: they are not there any more, so all are drawn again")
    if (parent / "renders" / "thumbnail.jpg").is_file():
        (new / "renders").mkdir(exist_ok=True)
        shutil.copyfile(parent / "renders" / "thumbnail.jpg", new / "renders" / "thumbnail.jpg")
        went.append("its thumbnail (when a mend changes that picture, it is made again)")
    # the review, about the very film that went out, which is laid beside the mended one (review.py --again)
    page, final = parent / "review.md", parent / str((parent_h.get("files") or {}).get("final"))
    if page.is_file() and final.is_file() and (P.read_header(page)[0] or {}).get("file_sha1") == P.sha1_of(final):
        text(page, new / page.name)
        looked = checks / "review"
        looked.mkdir(exist_ok=True)
        shutil.copyfile(final, looked / f"looked-{P.sha1_of(final)}{final.suffix}")
        for name, to in (("hits.json", f"looked-{P.sha1_of(final)}-hits.json"), ("review/asked.json", "asked.json")):       # what was measured of its sounds; what the page asked
            if (old / name).is_file():
                text(old / name, looked / to)
        last = {r.get("by"): r for r in R.load(page) if r.get("function") == RV.FUNCTION}       # the last word of each who looked
        for rec in last.values():
            R.carry(rec, new / page.name, root)
        went.append("its review, with every answer")
    elif parent_h.get("review"):
        not_.append("its review: it has none of the film as it is now (review.py, the whole recipe)")
    # the report: what the maker said of the film; who mends it now, and when, is still to be written
    report = parent / "report.md"
    head, problem = P.read_header(report)
    if not problem:
        body = renamed(report.read_text(encoding="utf-8"), parent.name, new.name)
        limits = P.section(body, TL.SECTION)
        if limits and limits.strip():                       # they are in the register already, by the older version's name
            body = body.replace(limits, f"\nNone new. Those met at `{parent.name}` stand in its own report, and in the register.\n\n", 1)
        head = {**head, "piece": new.name, "goes_on_from": parent.name, "effort": {"fix_loops": None, "make_minutes": None}, "made": None, "made_by": None}
        block = (f"```json\n{P.dump_header(head)}\n```\n\n## What this version mends\nIt goes on from `{parent.name}`, a finished film. {note or '<what is mended>'}\n\n"
                 f"(Whoever makes the mends writes here what became of each, and in the header who made this version, and when. All that stands below is the report of `{parent.name}`.)")
        body = re.sub(r"```json\n.*?\n```", lambda m: block, body, count=1, flags=re.S)
        P.write_new(new / report.name, body)
        went.append("its report (the header still asks who makes this version, and when)")
    return went, not_


def piece_header(content_id):
    d = P.id_path(content_id)
    if d is None:
        return None, None, f'"{content_id}" is not a content id (<episode>-<format>-v<n>)'
    h, problem = P.read_header(d / "piece.md")
    return h, d, problem


def pieces_of_storyboard(ep_dir, sb_id):
    """[(n, folder, header)] of the pieces made from this storyboard, by version."""
    out = []
    for f, n, d in P.pieces_in(ep_dir):
        h, _ = P.read_header(d / "piece.md")
        if h and h.get("storyboard") == sb_id:
            out.append((n, d, h))
    return out


def first_piece(pieces):
    """The storyboard's first piece: its change_type "new" one, else the lowest version."""
    for n, d, h in pieces:
        if h.get("change_type") == "new":
            return d.name, h
    return (pieces[0][1].name, pieces[0][2]) if pieces else (None, None)


def engine_fps(rep):
    """The engine's default fps (src/anim/src/config.js DEFAULTS), for a format header that has no fps."""
    try:
        m = re.search(r"DEFAULTS\s*=\s*\{[^}]*\bfps:\s*([0-9]+)", (P.ROOT / ENGINE_CONFIG).read_text(encoding="utf-8"))
    except OSError:
        m = None
    if not m:
        P.die(rep, "fps", "-", f"the format header has no fps, and {ENGINE_CONFIG} has no DEFAULTS fps: add \"fps\" to "
                               f"the format file")
    return int(m.group(1))


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="newpiece.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Make the next content-piece folder of an APPROVED storyboard and write its piece.md, as\n"
                    "producer.md §4 says. Who runs it: the producer (step 4), once per finish group.\n"
                    "Never overwrites, never records the git commit. Prints the path of the new piece.md.",
        epilog="examples:\n"
               "  python3 src/prod/newpiece.py <code>-s01e001-short-sb1 --platforms tt\n"
               "  python3 src/prod/newpiece.py <code>-s01e001-short-sb2 --platforms fb,ig")
    ap.add_argument("storyboard", help="the storyboard id (or its .md file)")
    ap.add_argument("--platforms", required=True, help="the platforms of this piece (one finish group), e.g. fb,ig")
    ap.add_argument("--change-type", choices=CHANGE_TYPES, help="override the default change_type")
    ap.add_argument("--parent", help="the parent content id (fix, cut, variant, derived)")
    ap.add_argument("--changed", help="the field names that differ from the parent, comma-separated "
                                      "(default for a cut or variant: computed from the parent)")
    ap.add_argument("--note", help="change_note: one line, what changed")
    ap.add_argument("--sources", help="the content ids of a compilation, comma-separated")
    args = ap.parse_args(argv)
    rep = P.Report()

    # ---------- the storyboard, its review, the brief ----------
    arg = args.storyboard
    sb_path = Path(arg) if arg.endswith(".md") else P.id_path(arg)
    if sb_path is None:
        P.die(rep, "storyboard", arg, "not a storyboard id (<episode>-<format>-sb<n>) or a .md file")
    sb, problem = P.read_header(sb_path)
    if problem:
        P.die(rep, "storyboard", arg, problem)
    sb_id = sb.get("id")
    p = H.parse_id(sb_id or "")
    if not p or not p["sb"] or sb_path.name != f"{sb_id}.md":
        P.die(rep, "storyboard", arg, f"the header id {sb_id!r} is not a storyboard id matching the file name")
    ep_dir = sb_path.parent
    ep_id = f"{p['series']}e{p['ep']}"
    fmt_name = p["format"]
    photo = fmt_name == "photo"
    review = P.review_of(sb_path) or {}
    process3 = P.season_process(p["series"]) == 3      # a season made from a movie script: approved by a record, the maker writes report.md
    verdict = P.verdict_of(sb_path)
    if verdict is None:
        P.die(rep, "review", sb_id, f"no review {P.rel(P.review_path(sb_path))}, and no pass record on the storyboard as it "
                                    f"is now (src/prod/accept.py storyboard {sb_id}): only an approved storyboard gets pieces")
    if verdict == "stale":
        P.die(rep, "review", sb_id, "the storyboard's approval no longer counts: the file changed after it, or the script has a new "
                                    f"revision (python3 src/prod/sbcheck.py {P.rel(sb_path)}; then accept.py storyboard again)")
    if verdict != "approved":
        P.die(rep, "review", sb_id, f'the storyboard\'s verdict is {json.dumps(verdict)}, not "approved"')
    brief, problem = P.read_header(ep_dir / "episode.md")
    if problem:
        P.die(rep, "brief", ep_id, problem)

    # ---------- the platforms: one finish group ----------
    plats = list(dict.fromkeys(c.strip() for c in args.platforms.split(",") if c.strip()))
    fp = sb.get("for_platforms") or []
    for c in plats:
        if c not in fp:
            P.die(rep, "platforms", c, f"{c} is not in the storyboard's for_platforms ({', '.join(fp)})")
    if not plats:
        P.die(rep, "platforms", "-", "give at least one platform")
    used = {}
    for ref in (sb.get("uses") or {}).get("platforms") or []:
        try:
            code, ver = P.parse_ref(ref)
            used[code] = ver
        except P.ComponentError:
            pass
    finishes, fit_refs = {}, []
    for c in plats:
        try:
            fit, fit_path = P.load_component("platform", c)
        except P.ComponentError as e:
            P.die(rep, "platforms", c, str(e))
        block = fit.get(fmt_name)
        if not isinstance(block, dict) or "finish" not in block:
            P.die(rep, "platforms", c, f'{P.rel(fit_path)} has no "{fmt_name}" finish block')
        finishes[c] = json.dumps(block["finish"], sort_keys=True)
        ver = used.get(c)
        if ver is None:
            rep.warn("uses", c, f"uses.platforms of the storyboard has no {c}: recorded at the current {fit.get('version')}")
            ver = fit.get("version")
        elif P.version_tuple(fit.get("version")) and P.version_tuple(ver) and \
                P.version_tuple(fit.get("version")) > P.version_tuple(ver):
            rep.warn("uses", c, f"{c}'s fit file is newer now ({fit.get('version')}) than the storyboard's {c}@{ver}: "
                                f"check its changelog")
        fit_refs.append(f"{c}@{ver}")
    cover = json.loads(next(iter(finishes.values()))).get("cover") if finishes else None   # "thumbnail": yt long
    if len(set(finishes.values())) > 1:
        P.die(rep, "finish", "-", f"the finish blocks of {', '.join(plats)} differ: they are not one finish group "
                                  f"(make one piece per finish group)")
    uses = dict(sb.get("uses") or {})
    for kind in ("brand", "theme", "series", "format"):
        try:
            cid, ver = P.parse_ref(uses.get(kind))
            ch, cpath = P.load_component(kind, cid)
        except P.ComponentError as e:
            P.die(rep, "uses", kind, f"the storyboard's uses.{kind}: {e}")
        if P.version_tuple(ch.get("version")) and P.version_tuple(ver) and \
                P.version_tuple(ch.get("version")) > P.version_tuple(ver):
            rep.warn("uses", kind, f"{P.rel(cpath)} is newer now ({ch.get('version')}) than the storyboard's {cid}@{ver}")
        if kind == "brand":
            brand_id = cid
        if kind == "format":
            fmt = ch
    if fmt.get("id") != fmt_name:
        P.die(rep, "uses", "format", f'the storyboard\'s uses.format is "{fmt.get("id")}", but its id says "{fmt_name}"')
    uses["platforms"] = fit_refs

    # ---------- the pieces that exist ----------
    pieces = P.pieces_in(ep_dir)
    n = max([k for f, k, d in pieces if f == fmt_name], default=0) + 1
    content_id = f"{ep_id}-{fmt_name}-v{n}"
    own = pieces_of_storyboard(ep_dir, sb_id)

    # grabs: each grabbed storyboard needs a finished video piece
    grab_parents = []
    if photo:
        try:
            rows = H.table(sb_path, "Panels", strict=True)
        except ValueError as e:
            P.die(rep, "grab", sb_id, f"the Panels table doesn't parse: {e}")
        for r in rows:
            g = GRAB_RE.match(r.get("source", ""))
            if not g:
                continue
            ok = [d.name for k, d, h in pieces_of_storyboard(ep_dir, g.group("sb")) if h.get("status") == "approved" or OUT.is_finished(d, h)]
            if not ok:
                P.die(rep, "grab", r.get("id"), f"{g.group('sb')} has no finished video piece yet: a photo with grabbed "
                                                f"panels waits until its video is finished")
            if ok[-1] not in grab_parents:                   # (the newest one: it is the film people see)
                grab_parents.append(ok[-1])

    # ---------- change_type and parent ----------
    def ancestor_first_piece():
        seen, cur = set(), sb
        while cur and cur.get("derived_from") and cur["derived_from"] not in seen:
            seen.add(cur["derived_from"])
            anc = P.id_path(cur["derived_from"])
            if anc is None:
                return None
            pid, _ = first_piece(pieces_of_storyboard(anc.parent, cur["derived_from"]))
            if pid:
                return pid
            cur, _ = P.read_header(anc)
        return None

    same = [q for q in own if sorted((q[2].get("settings") or {}).get("platform_cut") or []) == sorted(plats)]           # the versions of this very film
    same = [q for q in same if q[2].get("status") != "dropped"] or same
    work = (OUT.films_of(ep_dir).get((fmt_name, "-".join(sorted(plats)))) or {}).get("work") if process3 else None
    if work and work[1].get("storyboard") == sb_id and not args.change_type:
        P.die(rep, "version", sb_id, f"{work[0].name} is being made already: what is to be mended goes into that one (its piece.md, \"change_note\"), and no other version is opened. "
                                     f"When the owner does not want that one: python3 src/prod/accept.py owner {work[0].name} DROP --note \"<the owner's words>\". When it went "
                                     "wrong and is given up for another one: --change-type fix --parent <the content id it begins as>")
    why = None
    if args.change_type:
        ctype, parent = args.change_type, args.parent
        if ctype in ("cut", "variant") and not parent:
            parent = first_piece(own)[0] or ancestor_first_piece()
        if ctype == "derived" and not parent and grab_parents:
            parent = grab_parents[0]
    else:
        if same:
            ctype, parent, why = "fix", same[-1][1].name, f"the storyboard has a piece for {', '.join(plats)} already: this one mends it"
        elif own:
            ctype, parent, why = "cut", first_piece(own)[0], "the storyboard has a piece already"
        elif grab_parents:
            ctype, parent, why = "derived", grab_parents[0], "a photo with grabbed panels"
        elif sb.get("derived_as") in ("text", "length"):
            ctype = "cut" if sb["derived_as"] == "text" else "variant"
            parent, why = ancestor_first_piece(), f'the storyboard is derived_as "{sb["derived_as"]}"'
            if not parent:
                P.die(rep, "change_type", sb_id, f"{why}, but no storyboard it derives from has a piece: give "
                                                 f"--parent <content_id>, or --change-type new")
        else:
            ctype, parent = "new", None
        if args.parent:
            if ctype == "new":
                P.die(rep, "change_type", "-", "--parent with a new piece: add --change-type (fix, cut, variant or derived)")
            parent = args.parent
    if len(grab_parents) > 1 and ctype == "derived":
        rep.warn("parent", "-", f"the panels grab from several pieces ({', '.join(grab_parents)}): parent is {parent}")
    if ctype == "new" and parent:
        P.die(rep, "change_type", "-", "a new piece has no parent")
    if ctype in NEEDS_PARENT and not parent:
        P.die(rep, "parent", "-", f"a {ctype} piece needs --parent <content_id>")
    parent_h = None
    if parent:
        parent_h, _, problem = piece_header(parent)
        if problem:
            P.die(rep, "parent", parent, problem)
        if parent_h.get("status") == "dropped":
            rep.warn("parent", parent, "the parent piece is dropped")
    sources = [s.strip() for s in (args.sources or "").split(",") if s.strip()]
    for s in sources:
        sh, _, problem = piece_header(s)
        if problem:
            P.die(rep, "sources", s, problem)
        if sh.get("status") != "approved" and not OUT.is_finished(P.id_path(s), sh):
            rep.warn("sources", s, f'the source piece is {json.dumps(sh.get("status"))}, not finished')
    if ctype == "compilation" and not sources:
        P.die(rep, "sources", "-", "a compilation piece needs --sources <content_ids>")
    if why:
        rep.info("change_type", content_id, f"{ctype}" + (f", parent {parent}" if parent else "") + f": {why}")

    # ---------- the header (producer.md §4) ----------
    if photo:
        canvas = fmt.get("render_canvas") or fmt.get("canvas")
        duration = sb.get("panels")
    else:
        canvas = fmt.get("canvas")
        duration = sb.get("duration_s")
    fps = fmt.get("fps")
    if fps is None:
        fps = engine_fps(rep)
        rep.warn("fps", "-", f'the {fmt_name} format header has no "fps": render.fps = {fps}, the engine default '
                             f"({ENGINE_CONFIG}); add \"fps\" to components/formats/{fmt_name}.md to set it")
    if not P.is_number(duration) or duration <= 0:
        P.die(rep, "storyboard", sb_id, f"the storyboard has no {'panels' if photo else 'duration_s'} for render.duration_s")
    test = brief.get("test") or {}
    if photo:                          # a photo has no sound
        voice_mode, voice_source, music = "none", "none", "none"
    else:
        voice_mode, voice_source, music = brief.get("voice_mode"), brief.get("voice_source"), brief.get("music")
    ai_parts = ["script", "visuals"] + ([] if photo else ["sfx"])
    if voice_mode == "talk" and isinstance(voice_source, str) and (voice_source == "synth" or voice_source.startswith("ai:")):
        ai_parts.append("voice")
    if isinstance(music, str) and (music == "synth" or music.startswith("ai:")):
        ai_parts.append("music")
    line, seen, cur = [sb_path], {sb_id}, sb          # the revision line: derived_as revision, back to its start
    while cur.get("derived_as") == "revision" and cur.get("derived_from") and cur["derived_from"] not in seen:
        prev = ep_dir / f"{cur['derived_from']}.md"
        cur, problem = P.read_header(prev)
        if problem:
            rep.warn("effort", "-", f"the revision line stops: {problem}")
            break
        seen.add(cur.get("id"))
        line.append(prev)
    rounds = sum(1 for x in line if P.review_of(x))
    if isinstance(review.get("round"), int) and review["round"] != rounds:
        rep.warn("effort", sb_id, f"the review says round {review['round']}, but the line has {rounds} reviews: "
                                  f"review_rounds = {rounds}")
    h = {
        "type": "piece", "id": content_id, "episode": ep_id, "storyboard": sb_id, "format": fmt_name,
        "aspect": sb.get("aspect"), "status": "planned", "change_type": ctype, "parent": parent,
        "changed": [], "change_note": args.note, "sources": sources, "uses": uses,
        "render": {"brand": brand_id, "canvas": canvas, "fps": fps, "duration_s": duration},
        "settings": {"voice_mode": voice_mode, "voice_source": voice_source, "music": music,
                     "text_lang": brief.get("text_lang"), "platform_cut": plats, "for_platforms": plats},
        "renderer": "still" if photo else "anim", "ai_parts": ai_parts, "panels": None,
        "batch": brief.get("batch"), "experiment_id": test.get("experiment_id"), "arm": test.get("arm"),
        "engine": {"core": None, "commit": None, "dirty": None, "source_sha1": None, "kit_sha1": None},
        "files": {"final": "renders/p01.jpg", "master": None} if photo else
                 {"final": f"renders/{content_id}.mp4", "master": "renders/master.mp4",
                  **({"thumbnail": "renders/thumbnail.jpg"} if cover == "thumbnail" else {})},
        "measured": {"duration_s": None, "frames": None, "fps": None, "size": None, "lufs": None, "tp_db": None,
                     "frame0_ratio": None},
        "effort": {"review_rounds": rounds, "fix_loops": None, "make_minutes": None},
        "owner": {"rounds": 0, "verdict": None, "date": None, "fix_reasons": [], "minutes": None},
        "review": True if process3 and not photo else None,       # accepted only with the review of the finished film (VP24a, review.py)
        "made": None, "made_by": None,
    }
    assert list(h) == FIELDS
    if args.changed is not None:
        h["changed"] = [c.strip() for c in args.changed.split(",") if c.strip()]
    elif ctype in ("cut", "variant") and parent_h:
        changed = [name for name, get in CHANGED_FIELDS if get(h) != get(parent_h)]
        try:                               # a finish-only cut: the finish keys that differ (music, cover, end_card)
            pfits = [P.parse_ref(r)[0] for r in (parent_h.get("uses") or {}).get("platforms") or []]
            pblock = P.load_component("platform", pfits[0])[0].get(parent_h.get("format"), {}).get("finish", {})
            nblock = json.loads(finishes[plats[0]])
            changed += [k for k in dict.fromkeys(list(pblock) + list(nblock))
                        if pblock.get(k) != nblock.get(k) and k not in changed]
        except (P.ComponentError, IndexError, AttributeError):
            pass
        h["changed"] = changed
        rep.info("changed", content_id, f"computed from the parent {parent}: {json.dumps(changed)} (give --changed to set it)")
        if not changed:
            rep.warn("changed", content_id, f"nothing differs from the parent {parent}: is a new piece needed?")

    # ---------- write ----------
    d = ep_dir / content_id
    try:
        d.mkdir()
    except FileExistsError:
        P.die(rep, "folder", content_id, f"{P.rel(d)} already exists: never overwritten")
    if process3:
        body = (f"<!-- The piece's record. Only programs write this file: src/prod/newpiece.py makes it; src/prod/accept.py "
                f"copies the maker's numbers into it (accept.py piece) and writes the owner's words (accept.py owner). "
                f"The maker's notes are in report.md. -->\n\n"
                f"# Piece {content_id}\n\n```json\n{P.dump_header(h)}\n```\n\n## Owner notes\n")
    else:
        body = (f"# Piece {content_id}\n\n```json\n{P.dump_header(h)}\n```\n\n"
                "## Build notes\n## Self-check\n## Listening notes\n## Licences\n## Owner notes\n")
    try:
        P.write_new(d / "piece.md", body)
    except FileExistsError:
        P.die(rep, "folder", content_id, f"{P.rel(d / 'piece.md')} already exists: never overwritten")
    print(f"wrote {P.rel(d / 'piece.md')}")
    segs = P.segments_of(sb_path) if process3 and not photo and P.rules_of(fmt_name).get("segments") else []
    if segs:
        for name, text in segment_files(content_id, sb_id, segs, moments=bool(P.moments_of(sb_path)[0])):
            P.write_new(d / name, text)
        for line in MO.refresh(d, sb_path):
            print(line)
        print(f"wrote {P.rel(d / 'scene.js')} and {len(segs)} part files ({P.SEGMENT_FILE.format(n=segs[0]['n'])} … "
              f"{P.SEGMENT_FILE.format(n=segs[-1]['n'])}): the film maker makes them one after the other")
    laid = LY.start_of(h, sb_id) if process3 else None
    kept, passed = [], None
    if photo and parent_h and ctype == "fix" and parent_h.get("storyboard") == sb_id:          # the next version of a photo begins as that photo
        kept, drawn = go_on(P.id_path(parent), d, []), P.id_path(parent) / "renders" / "stills"
        if drawn.is_dir():
            shutil.copytree(drawn, d / "renders" / "stills")
        print(f"CARRIED {content_id}: this version begins as {parent}: {', '.join(kept) or 'none of its files'}" + ("; its drawn panels, before their text (renders/stills/)" if drawn.is_dir() else ""))
    if process3 and not photo and parent_h and parent_h.get("storyboard") == sb_id:
        parts = [P.SEGMENT_FILE.format(n=g["n"]) for g in segs]
        if laid:
            print(f"INFO parts {content_id}: they start from the layout, which is newer than {parent}'s: that one's own files stay where they are, to be read")
        else:
            kept = go_on(P.id_path(parent), d, parts)
            empty = [n for n in parts if n not in kept]
            if kept:
                print(f"wrote {', '.join(kept)}: {parent}'s own, with this piece's ID in them" + (f". Still an empty start, for {parent} has none: {', '.join(empty)}" if empty else ""))
            if kept and not empty and ctype == "fix" and (parent_h.get("status") == "approved" or OUT.went_out(P.id_path(parent)) or OUT.is_finished(P.id_path(parent), parent_h)):
                passed, new_again = as_finished(P.id_path(parent), d, parent_h, sb_path, args.note)
                print(f"CARRIED {content_id}: {parent} is finished, so this version begins as that film: " + "; ".join(passed or ["nothing"]))
                for line in new_again:
                    print(f"INFO not carried: {line}")
    if laid:
        print(f"next: python3 src/prod/layout.py {content_id}: the film is laid out already ({P.rel(laid)}): its shots become the "
              "picture's files (VP14), then the pack: no maker blocks them again")
    elif passed is not None and (d / "checks" / "blocking.json").is_file():
        print(f"next: only what is to be mended is changed, each thing by the function that owns it (video-production.md §5c step 2); each mend is a row of "
              f"review.md's last table. Then python3 src/prod/closing.py {content_id}: all the steps up to the finished film beside the one before it")
    elif photo and kept:
        print("next: only what is to be mended is changed; then every panel is made anew from its drawn picture and its text (src/video/still.sh; plan/production/maker-checklist.md §4)")
    elif [n for n in kept if n.endswith(".js")]:
        print(f"next: the film stands here as {parent} is: only what is to be mended is changed, each thing by the function that owns it "
              f"(video-production.md §5c step 2). Then python3 src/prod/blocking.py {content_id}, and on as for every video (§5b step 3)")
    elif segs:
        print(f"next: the film maker, with {P.rel(d / 'piece.md')}: the segments one after the other, each blocked and looked at (blocking.py --segment <n>)")
    else:
        print(f"next: the film maker, with {P.rel(d / 'piece.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
