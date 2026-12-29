#!/usr/bin/env python3
"""scriptlib.py: read a season's movie script, the one page that passes from the Story writer to Video production.
A library, and a small command.

usage: python3 src/common/scriptlib.py <season_id | path/to/script.md> [--json]

The movie script of a season is components/stories/<story_id>/<season_id>/script.md:
- the title page: the JSON header ("type": "script", the revision letter, the status, the season's numbers);
- "## 1. The show": the show in a few sentences, "### The rules of the show", "### The season's line";
- "## 2. Cast and things": every element the season uses (written by src/story/lockscript.py from the story canon);
- "## Episode <n>: <title>": a "Field | Text" table and the beats;
- "## Element changes" (the writer's) and "## Revision notes".

Both modules read a script only through this file: the Story writer's checks (src/story/) and every production tool
(src/prod/). No production tool imports a story tool.

A season made before the script existed (process 2) has content/<season_id>/outlines.md instead.
episode_of() reads that page when the season has no script, so its storyboards still check.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402

EPISODE_HEAD_RE = re.compile(r"^##\s+Episode\s+([0-9]+)\s*[:.]?\s*(.*?)\s*$")
FIELD_COLS = ["Field", "Text"]
BEAT_COLS = ["#", "Start", "End", "What happens", "Link", "Kind"]
CAST_COLS = ["ID", "Kind", "Name", "What it is", "Rule", "Limit", "In this season"]
REVISION_COLS = ["Revision", "Date", "Episodes", "What changed"]
# The fields of an episode are the format's (its pack, plan/story/packs/<format>.md; the Story writer checks them). This
# reader takes whatever rows the "Field | Text" table has. THE CORE: every format's episode has these fields, by these
# names, because both modules read them by name; a pack must list them, and the rest of its fields are its own.
CORE_FIELDS = ("In one line", "The story", "Elements", "He moves", "Texts", "Sounds", "Tags")
# The movie script's own headings: the lock writes them, this reader reads them, whatever the plans' headings are.
SCRIPT_HEADINGS = ("The show", "The rules of the show", "The season's line", "Cast and things", "Element changes", "Revision notes")
# A process-2 outline has a script's fields without these three:
NEW_IN_SCRIPT = ("In one line", "The story", "Tags")
TAG_KEYS = ("hook_type", "gag_type", "topic", "ending")
TAG_VALUES = {"hook_type": ("picture", "statement", "question", "sound"), "ending": ("punch", "warmth", "loop")}
STATUSES = ("draft", "in_review", "approved", "locked")
LOCK = "SW12 lock_script"               # the function whose pass record locks a script (src/story/lockscript.py)
CHANGED = ("the movie script is not the file lock_script wrote: it was changed after its lock, or its status was typed by hand "
           "(nobody edits a locked script; run src/story/lockscript.py again to restore it, or revise the draft)")


def lock_state(path, header, root=P.ROOT):
    """'locked': the header says locked AND the lock's record is a pass on the file as it is now (src/common/records.py).
    'changed': the header says locked, but the file is not the one the lock wrote. 'open': not locked."""
    if (header or {}).get("status") != "locked":
        return "open"
    import records as R                  # late: records.py imports prodlib too
    return "locked" if R.state(path, LOCK, root) == "pass" else "changed"
IN_SEASON = ("new", "changed", "used before")


def tables_in(lines):
    """Every pipe table in a list of lines, as (head cells, [row dicts])."""
    out, block = [], []
    for l in list(lines) + [""]:
        if l.startswith("|"):
            block.append(l)
            continue
        if len(block) >= 2 and H._SEP_RE.match(block[1].strip()):
            head = H._cells(block[0])
            out.append((head, [dict(zip(head, H._cells(r))) for r in block[2:] if len(H._cells(r)) == len(head)]))
        block = []
    return out


def ids_in(cell):
    """The element IDs in an "Elements" cell: 'hero, tall-ladder; bucket' -> ['hero', 'tall-ladder', 'bucket']."""
    return [x for x in (re.sub(r"[`*\s]", "", p).lower() for p in re.split(r"[,;]", cell or "")) if x]


def tags_of(cell):
    """A "Tags" cell, 'hook_type: sound; gag_type: mix-up; topic: travel; ending: punch', as a dict."""
    out = {}
    for part in re.split(r";", cell or ""):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().strip("`").lower()] = v.strip().strip("`")
    return out


def episodes_in(text):
    """{episode number: {"n", "title", "fields": {…}, "beats": [{"n", "start", "end", "what", "link", "kind"}]}} of
    a script page or a process-2 outlines page: both use "## Episode <n>: <title>", a Field table and a beat table."""
    lines = text.replace("\r\n", "\n").split("\n")
    ends = [k for k, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
    out = {}
    for k, l in enumerate(lines):
        m = EPISODE_HEAD_RE.match(l)
        if not m:
            continue
        tabs = tables_in(lines[k + 1:min(e for e in ends if e > k)])
        fields = next((rows for head, rows in tabs if head == FIELD_COLS), None) or []
        beats = next((rows for head, rows in tabs if head == BEAT_COLS), None) or []
        out[int(m.group(1))] = {
            "n": int(m.group(1)), "title": m.group(2).strip(),
            "fields": {r["Field"].strip(): r["Text"].strip() for r in fields},
            "beats": [{"n": r["#"].strip(), "start": r["Start"].strip(), "end": r["End"].strip(),
                       "what": r["What happens"].strip(), "link": r["Link"].strip(), "kind": r["Kind"].strip()}
                      for r in beats]}
    return out


def episode_hash(ep):
    """A short hash of one episode's story: its title, its fields and its beats. lockscript.py uses it to tell
    which episodes a revision changed."""
    data = [ep["title"], sorted(ep["fields"].items()), [[b[k] for k in ("n", "start", "end", "what", "link", "kind")]
                                                         for b in ep["beats"]]]
    return hashlib.sha1(json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:10]


def length_of(ep):
    """The episode's length in seconds: the end of its last beat (None if it has none)."""
    try:
        return float(ep["beats"][-1]["end"])
    except (IndexError, KeyError, ValueError):
        return None


def script_path(season_id, root=P.ROOT):
    """components/stories/<story_id>/<season_id>/script.md, or None when the season has no script."""
    hits = sorted((Path(root) / "components" / "stories").glob(f"*/{season_id}/script.md"))
    return hits[0] if hits else None


def season_story_dir(season_id, root=P.ROOT):
    """The Story writer's folder of a season, components/stories/<story_id>/<season_id>/ (None if there is none)."""
    hits = sorted(p for p in (Path(root) / "components" / "stories").glob(f"*/{season_id}") if p.is_dir())
    return hits[0] if hits else None


def plan_path(season_id, root=P.ROOT):
    """The page of a season's plan: plan.md in the Story writer's folder of the season. An older season has it in production's folder
    (content/<season>/season.md): only when that page is there and the other is not. Not written yet: where it will stand."""
    folder, old = season_story_dir(season_id, root), Path(root) / "content" / season_id / "season.md"
    if folder is None and not old.is_file():
        import orderlib as O
        story = (O.read(season_id, root)[0] or {}).get("story") if O.path_of(season_id, root).is_file() else None
        folder = Path(root) / "components" / "stories" / (story or "<story_id>") / season_id
    return folder / "plan.md" if folder is not None and ((folder / "plan.md").is_file() or not old.is_file()) else old


def _numbered(body):
    return [re.sub(r"^\s*[0-9]+[.)]\s+", "", l).strip() for l in (body or "").split("\n") if re.match(r"^\s*[0-9]+[.)]\s+", l)]


def read_script(arg, root=P.ROOT):
    """A whole script as a dict, or None when there is none (or its header does not parse):
    {"path", "header", "lock", "show": {"text", "rules": […], "line": {…}}, "cast": [rows], "episodes": {n: …},
     "changes": [rows], "revisions": [rows]}. "lock" is lock_state(): only "locked" may be used by production.
    `arg` is a season ID or the path of a script.md."""
    path = Path(arg) if str(arg).endswith(".md") else script_path(str(arg), root)
    if path is None:
        return None
    h, problem = P.read_header(path)
    if problem or h.get("type") != "script":
        return None
    text = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
    show = P.section(text, "The show") or ""
    intro = show.split("\n### ", 1)[0]
    line_tab = next((rows for head, rows in tables_in((P.section(text, "The season's line") or "").split("\n"))
                     if head == FIELD_COLS), [])

    def rows_under(title, cols):
        return next((rows for head, rows in tables_in((P.section(text, title) or "").split("\n")) if head == cols), [])

    return {
        "path": Path(path), "root": Path(root), "header": h, "lock": lock_state(path, h, root),
        "show": {"text": " ".join(l.strip() for l in intro.split("\n") if l.strip() and not l.startswith(("<", ">"))),
                 "rules": _numbered(P.section(text, "The rules of the show")),
                 "line": {r["Field"].strip(): r["Text"].strip() for r in line_tab}},
        "cast": rows_under("Cast and things", CAST_COLS),
        "episodes": episodes_in(text),
        "changes": rows_under("Element changes", ["ID", "Kind", "Name", "What it is", "Rule", "Limit", "Change"]),
        "revisions": rows_under("Revision notes", REVISION_COLS),
    }


FRAME = "the show or the cast"              # the lock's words for a change outside the episodes (src/story/lockscript.py)
CAST_SAID = {"What it is": "what it is", "Rule": "its rule", "Limit": "its limit", "In this season": "its place in this season"}


def changed_since(script, made_from, ep_no):
    """The revisions after `made_from` that changed episode `ep_no`, oldest first; [] when the episode is as it was at
    `made_from` (then a page made from that revision still holds, and so does everything made from the page). Read from the
    script's own "Revision notes", which src/story/lockscript.py writes: "Episodes" lists the changed episodes' numbers.
    "The show or the cast" beside them changes an episode only when something it stands on changed (frame_since); any other
    text there (all; the inputs) counts for every episode. A letter the notes do not list counts as a change."""
    now = script["header"].get("revision")
    if made_from == now:
        return []
    letters = [r["Revision"].strip() for r in script["revisions"]]
    if made_from not in letters or now not in letters:
        return [str(now)]
    mine, frame = set(), set()
    for r in script["revisions"][letters.index(made_from) + 1:]:
        said = [x.strip() for x in r["Episodes"].split(";")]
        numbers = [int(n) for x in said if re.fullmatch(r"[0-9]+(\s*,\s*[0-9]+)*", x) for n in re.findall(r"[0-9]+", x)]
        if int(ep_no) in numbers or any(x != FRAME and not re.fullmatch(r"[0-9]+(\s*,\s*[0-9]+)*", x) for x in said):
            mine.add(r["Revision"].strip())
        elif FRAME in said:
            frame.add(r["Revision"].strip())
    if frame and frame_since(script, made_from, ep_no) != []:
        mine |= frame
    return [x for x in letters if x in mine]


def frame_since(script, made_from, ep_no):
    """What an episode stands on outside its own section and that is not as it was at a revision: the rules of the show, and the rows
    of the characters, things and places it names. A list ("barn-key: its rule"), [] when nothing of it changed, or None when the
    older script cannot be read any more."""
    was = older(script["header"].get("id"), made_from, script.get("root") or P.ROOT)
    if was is None:
        return None

    def rows(s):
        return {r["ID"].strip().strip("`"): {col: " ".join(text.split()) for col, text in r.items()} for r in s["cast"]}
    now, then, out = rows(script), rows(was), ["the rules of the show"] if script["show"]["rules"] != was["show"]["rules"] else []
    for i in ids_in((script["episodes"].get(int(ep_no)) or {"fields": {}})["fields"].get("Elements", "")):
        if now.get(i) != then.get(i):
            cols = [CAST_SAID.get(c, c.lower()) for c in CAST_COLS if (now.get(i) or {}).get(c) != (then.get(i) or {}).get(c)]
            out.append(f"{i}: {', '.join(cols)}" if i in now and i in then else f"{i}: {'new in' if i in now else 'gone from'} the cast")
    return out


OLDER = {}                                  # {(a script's path, the hash of a locked page of it): what it said}: such a page never changes


def older(season_id, letter, root=P.ROOT):
    """A season's script as it stood at an older revision, as read_script gives it, or None when it cannot be read any more. The
    lock writes each revision over the one before. What is left of an older one is its lock's record, with the hash of that
    page, and the project's git: the page is taken from there, and only when it is the very page that was locked."""
    import tempfile
    import records as R                  # late: records.py imports prodlib too
    path = script_path(season_id, root)
    was = next((r.get("hash") for r in reversed(R.load(path)) if r.get("function") == LOCK and r.get("revision") == letter), None) if path else None
    text = R.as_it_was(path, was, root) if was and (str(path), was) not in OLDER else None
    if text is not None:
        with tempfile.TemporaryDirectory(prefix="script-") as tmp:
            page = Path(tmp) / "script.md"
            page.write_text(text, encoding="utf-8", newline="\n")
            got = read_script(page, root)
        if got:
            OLDER[str(path), was] = {**got, "path": path}
    return OLDER.get((str(path), was))


def outline_of(season_id, ep_no, root=P.ROOT):
    """One episode of a process-2 season's outlines (content/<season_id>/outlines.md), or None.
    Kept for a season that was made before the script existed."""
    path = Path(root) / "content" / season_id / "outlines.md"
    h, problem = P.read_header(path)
    if problem:
        return None
    ep = episodes_in(path.read_text(encoding="utf-8")).get(int(ep_no))
    if ep is None:
        return None
    return dict(ep, n=str(ep["n"]), status=h.get("status"), source="outlines", revision=None,
                ready=h.get("status") == "approved", path=P.rel(path, root))


def episode_of(season_id, ep_no, root=P.ROOT):
    """One episode's story for production: from the season's movie script, or (a process-2 season without a script)
    from its outlines. {"title", "fields", "beats", "status", "source": "script" | "outlines", "revision", "ready",
    "path"}; None when the episode is in neither. "ready" = production may use it: a script that is locked by its
    record (lock_state), or approved outlines. A script also gives "lock"."""
    s = read_script(season_id, root)
    if s is not None:
        ep = s["episodes"].get(int(ep_no))
        if ep is None:
            return None
        h = s["header"]
        return dict(ep, n=str(ep["n"]), status=h.get("status"), source="script", revision=h.get("revision"),
                    ready=s["lock"] == "locked", lock=s["lock"], path=P.rel(s["path"], root),
                    changed_since=lambda made_from: changed_since(s, made_from, ep_no))
    return outline_of(season_id, ep_no, root)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    as_json = "--json" in args
    args = [a for a in args if a != "--json"]
    if len(args) != 1:
        print(__doc__)
        return 2
    s = read_script(args[0])
    if s is None:
        print(f"ERROR script {args[0]} no movie script found (components/stories/<story_id>/<season_id>/script.md)")
        return 1
    h = s["header"]
    if as_json:
        print(json.dumps({**s, "path": P.rel(s["path"])}, ensure_ascii=False, indent=1))
        return 0
    print(f"{P.rel(s['path'])}: \"{h.get('title')}\", revision {h.get('revision')}, status {h.get('status')}")
    for n, ep in sorted(s["episodes"].items()):
        print(f"  episode {n}: \"{ep['title']}\", {len(ep['beats'])} beats, {length_of(ep)} s, hash {episode_hash(ep)}")
    return 0


if __name__ == "__main__":
    sys.exit(print(__doc__) if {"-h", "--help"} & set(sys.argv[1:]) else main())
