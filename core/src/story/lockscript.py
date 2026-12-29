#!/usr/bin/env python3
"""lockscript.py: lock a season's approved script draft into the movie script (function SW12 lock_script).

usage: python3 src/story/lockscript.py <season_id> [--note "<what changed, and why>"] [--request <path>] [--date YYYY-MM-DD]

Inputs (all named in the draft's header, "made_from"):
- the script draft, components/stories/<story_id>/<season_id>/script-draft.md, approved (src/story/approve.py);
- the season plan (the season's line) and the brief;
- the order page, input/<season_id>.md: its shared inputs, by name and version, go into the script's header,
  so that Video production can compare them with the order when it receives the script (src/common/orderlib.py);
- the story plan (the show in a few sentences, the rules of the show);
- the story canon, components/brands/<brand>/elements.md (the rows of every element the episodes name).

Output: components/stories/<story_id>/<season_id>/script.md, the movie script: one file, written whole by this
program, with a revision letter. It is the only page Video production reads of the story (src/common/scriptlib.py).
Nobody edits it by hand. A change after the lock is a revision: the writer changes the draft (SW13), it is checked
and approved again, and this program writes revision B with a line in the revision notes that names the changed
episodes (it compares each episode's hash). An input the story obeys that changed on the order (the setting, the
characters …) is a revision too. Without a change it writes nothing: a lock is a snapshot, so a canon row that a later
season changed is no reason to write an older script again.

Output lines: 'MADE script <path> revision <letter> …', or 'SKIP …', or 'ERROR …'; the last line is JSON.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import hashlib                           # noqa: E402
import io                                # noqa: E402
import json                              # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import elements as E                     # noqa: E402
import orderlib as O                     # noqa: E402
import prodlib as P                      # noqa: E402
import packlib as PK                     # noqa: E402
import records as R                      # noqa: E402
import scriptlib as SL                   # noqa: E402
import storycheck as SC                  # noqa: E402

FUNCTION = "SW12 lock_script"
CHANGE_COLS = ["ID", "Kind", "Name", "What it is", "Rule", "Limit", "Change"]


def next_letter(letter):
    return "A" if not letter else chr(ord(letter[-1]) + 1)


def rows_under(text, title, cols):
    return next((rows for head, rows in SL.tables_in((P.section(text, title) or "").split("\n")) if head == cols), [])


def short_hash(obj):
    return hashlib.sha1(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:10]


def episode_blocks(text):
    """{n: the Markdown of '## Episode n: …' up to the next '## '}, as the writer wrote it."""
    lines = text.replace("\r\n", "\n").split("\n")
    heads = [k for k, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
    out = {}
    for a, b in zip(heads, heads[1:]):
        m = SL.EPISODE_HEAD_RE.match(lines[a])
        if m:
            out[int(m.group(1))] = "\n".join(lines[a:b]).rstrip("\n")
    return out


def build(season_id, rep, root=P.ROOT, date=None, note=None, request=None):
    """Returns (path, revision, changed episodes) after writing, (path, revision, None) when nothing changed, or
    None after an ERROR."""
    root = Path(root)
    folder = SL.season_story_dir(season_id, root)
    draft = (folder or root) / "script-draft.md"
    dh, problem = P.read_header(draft)
    if folder is None or problem or dh.get("type") != "script_draft":
        rep.error("draft", season_id, problem or f"no script draft of {season_id} (components/stories/<story_id>/{season_id}/script-draft.md)")
        return None
    fmt = dh.get("format")
    try:
        lock = PK.lock_headings(fmt, root)   # the plans' sections the script copies: the format's pack names them
    except PK.PackError as e:
        rep.error("pack", season_id, str(e))
        return None
    if lock is None:
        rep.error("draft", season_id, f"the script of a {fmt!r} season is not built yet (only: {', '.join(PK.having('lock', root))})")
        return None
    if not R.passed(draft, SC.APPROVE, root):
        rep.error("draft", season_id, f"the draft is not approved as it is now ({R.state(draft, SC.APPROVE, root)}): "
                                      f"run src/story/approve.py {season_id} --script")
        return None
    moved = SC.above_moved(draft, dh, root)
    if moved:
        rep.error("draft", season_id, moved)
        return None
    quiet = P.Report(stream=io.StringIO())
    SC.check_outlines(draft, quiet, root)
    if quiet.errors:
        rep.error("draft", season_id, f"the program check now finds {P.plural(quiet.errors, 'error')} "
                                      f"(src/story/storycheck.py {season_id} --script): the canon or the plan changed")
        return None
    made = dh.get("made_from") or {}
    plan = root / str(made.get("plan"))
    ph, _ = P.read_header(plan)
    story = root / str(made.get("story") or f"components/stories/{dh.get('story')}/story.md")
    sh, problem = P.read_header(story)
    if problem:
        rep.error("story", season_id, problem)
        return None
    brief, numbers = {}, {}                    # `numbers`: the order's; a season older than the order page has them in its plan
    if made.get("brief"):
        brief, problem = O.read(season_id, root)
        if problem:
            rep.error("order", season_id, problem)
            return None
        O.check(brief, rep, root, "story")
        if rep.errors:
            return None
        numbers = O.story_numbers(brief)
    # a lock is a snapshot: nothing it was made from changed, and no input it obeys, so there is nothing to lock
    out = folder / "script.md"
    if out.is_file() and R.state(out, FUNCTION, root) == "pass":
        oh, _ = P.read_header(out)
        sources = [m for m in oh.get("made_from") or [] if not str(m.get("file")).endswith("/brief.md")]
        if sources and all((root / str(m.get("file"))).is_file() and R.file_hash(root / str(m["file"])) == m.get("hash") for m in sources) \
                and not (brief and O.compare(oh, brief)[0]):
            return out, oh.get("revision"), None
    text = draft.read_text(encoding="utf-8").replace("\r\n", "\n")
    plan_text = plan.read_text(encoding="utf-8").replace("\r\n", "\n")
    story_text = story.read_text(encoding="utf-8").replace("\r\n", "\n")
    episodes = SL.episodes_in(text)
    blocks = episode_blocks(text)

    # ---- the show (from the story plan) and the season's line (from the season plan) ----
    show_title, rules_title, line_title = lock["show"], lock["rules"], lock["line"]
    show = " ".join(l.strip() for l in (P.section(story_text, show_title) or "").split("\n") if l.strip() and not l.startswith(("<", ">", "|")))
    rules = SL._numbered(P.section(story_text, rules_title))
    line = rows_under(plan_text, line_title, SL.FIELD_COLS)
    if not show or not rules or not line:
        rep.error("show", season_id, f"the story plan's \"{show_title}\" or \"{rules_title}\", or the season plan's "
                                     f"\"{line_title}\", is missing")
        return None

    # ---- cast and things (from the canon) ----
    brand = E.brand_of(sh.get("brand"))
    lib, problem = E.load(brand, root)
    if problem:
        rep.error("canon", brand, problem)
        return None
    known = {r["ID"]: r for r in lib}
    changes = rows_under(plan_text, "Element changes", CHANGE_COLS) + rows_under(text, "Element changes", CHANGE_COLS)
    changed = {E.clean_id(r["ID"]) for r in changes if r["Change"].strip().lower() != "new"}
    for r in rows_under(text, "Element changes", CHANGE_COLS):
        eid = E.clean_id(r["ID"])
        k = known.get(eid)
        if k is None or any(k[c].strip() != r[c].strip() for c in ("Name", "What it is", "Rule", "Limit")):
            rep.error("canon", eid, f"the draft's element change is not in the canon yet: run src/story/elements.py plan {season_id} --script")
    used = []
    for n in sorted(episodes):
        for eid in SL.ids_in(episodes[n]["fields"].get("Elements", "")):
            if eid not in used:
                used.append(eid)
    mine = (season_id, f"{dh.get('story')} season {dh.get('season_no')}")
    cast = []
    for r in lib:                                   # the canon's order
        if r["ID"] not in used:
            continue
        if r["State"] != "used":
            rep.error("canon", r["ID"], f"the canon has it as `{r['State']}`: run src/story/elements.py plan {season_id}")
        E.warn_drawing(rep, r["ID"], r["Limit"])
        mark = "new" if r["From"].strip() in mine else ("changed" if r["ID"] in changed else "used before")
        cast.append([r["ID"], r["Kind"], r["Name"], r["What it is"], r["Rule"], r["Limit"], mark])
    for eid in used:
        if eid not in known:
            rep.error("canon", eid, "an episode names it, and the canon does not have it")
    if rep.errors:
        return None

    # ---- the revision ----
    old = SL.read_script(out, root) if out.is_file() else None
    hashes = {str(n): SL.episode_hash(episodes[n]) for n in sorted(episodes)}
    frame_hash = short_hash([show, rules, [[r["Field"], r["Text"]] for r in line], cast])
    revisions = [[r[c] for c in SL.REVISION_COLS] for r in (old or {}).get("revisions", [])]
    date = date or datetime.date.today().isoformat()
    rec_date, restore = date, False
    if old:
        oh = old["header"]
        was = oh.get("episode_hashes") or {}
        diff = sorted((set(hashes) | set(was)) - {k for k in hashes if was.get(k) == hashes[k]}, key=int)
        intact = R.state(out, FUNCTION, root) == "pass"       # the file is the one this program wrote
        inputs = [d[0] for d in O.compare(oh, brief)[0]] if brief else []      # the obeyed inputs that changed on the order
        same = not diff and not inputs and oh.get("frame_hash") == frame_hash
        if same and intact:
            return out, oh.get("revision"), None
        if not intact:
            # The file was changed by hand, so its header and its revision notes cannot be trusted as "the old
            # revision". Only one thing is allowed: writing it again exactly as the lock wrote it (checked below
            # against the lock record's hash). A new revision is never built on a changed file.
            if not same:
                rep.error("lock", season_id, f"{P.rel(out, root)} is not the file the lock wrote (it was changed by hand), and the "
                                             f"approved draft differs from it too: bring the script back first (git checkout -- "
                                             f"{P.rel(out, root)}), then lock the revision")
                return None
            restore = True
        if not restore and not note:
            rep.error("revision", season_id, f"the script changed since revision {oh.get('revision')} (episodes: "
                                             f"{', '.join(diff) or ('none; the inputs ' + ', '.join(inputs) if inputs else 'none; the show, the line or the cast')}): give --note \"<what changed, and why>\"")
            return None
        letter = oh.get("revision") if restore else next_letter(oh.get("revision"))
        where = ", ".join(diff)                 # production reads this cell (scriptlib.changed_since): numbers = those
        if oh.get("frame_hash") != frame_hash:  # episodes only; any other words = every episode
            where = (where + "; " if where else "") + "the show or the cast"
        if inputs and not restore:
            where = (where + "; " if where else "") + "the inputs: " + ", ".join(inputs)
    else:
        letter, diff, where = "A", sorted(hashes, key=int), "all"
        note = note or "The first locked script."
    if restore:                                 # the same revision, written again: no new line in the revision notes
        note, where = f"restored: script.md had been changed after its lock (revision {letter} written again from the approved draft)", "none"
        date = oh.get("revision_date") or date
    else:
        if request:
            note = f"{note} (request: `{request}`)"
        revisions.append([letter, date, where, note.replace("|", "/")])

    order = numbers or ph or {}
    head = {
        "type": "script", "id": season_id, "story": dh.get("story"), "season_no": dh.get("season_no"),
        "title": dh.get("title") or (ph or {}).get("title"), "format": fmt, "process": 3,
        "revision": letter, "revision_date": date, "status": "locked",
        "episodes": len(episodes), "length_s": order.get("length_s"),
        "platforms": order.get("platforms") or order.get("targets"),
        "language": order.get("language") or "en", "voice": order.get("voice") or order.get("voice_mode") or "none",
        "brand": sh.get("brand"), "theme": sh.get("theme"),
        **({"order": P.rel(O.path_of(season_id, root), root), "inputs": brief.get("shared")} if brief else {}),
        "made_by": f"{FUNCTION} (src/story/lockscript.py)",
        "made_from": [{"file": P.rel(draft, root), "draft": dh.get("draft"), "hash": R.file_hash(draft)},
                      {"file": P.rel(plan, root), "hash": R.file_hash(plan)},
                      {"file": P.rel(story, root), "hash": R.file_hash(story)}]
        + ([{"file": str(made["outline"]), "hash": R.file_hash(root / str(made["outline"]))}] if made.get("outline") else [])
        + ([{"file": str(made["brief"]), "hash": R.file_hash(root / str(made["brief"]))}] if made.get("brief") else []),
        "frame_hash": frame_hash, "episode_hashes": hashes,
    }
    md = [
        f"<!-- The movie script of season {season_id}. Written whole by src/story/lockscript.py ({FUNCTION}); nobody edits it by hand. "
        f"A change is a revision: the writer changes the script draft, it is checked and approved, and the program writes the next letter. -->",
        "", f"# Movie script: \"{head['title']}\" (`{season_id}`, {fmt}), revision {letter}", "",
        "```json", P.dump_header(head, expand=("made_from", "inputs")), "```", "",
        "> **This is the one page Video production reads of the story.** It says what the viewer sees and hears, in order, with the seconds of each beat.",
        "> It never says how to show it: no camera, no positions, no drawing names, no build sizes, no costs. Those are production's pages.",
        "> A beat production cannot stage as written goes back as a script revision request; production does not change the story.", "",
        "## 1. The show", show, "", "### The rules of the show", *[f"{k}. {r}" for k, r in enumerate(rules, 1)], "",
        "### The season's line", "| Field | Text |", "|---|---|", *[f"| {r['Field']} | {r['Text']} |" for r in line], "",
        "## 2. Cast and things",
        "Every element the episodes name, as the story canon has it now. \"In this season\": `new` (this season brings it), `changed` (this season changes its rule or its limit), `used before`.", "",
        "| " + " | ".join(SL.CAST_COLS) + " |", "|" + "---|" * len(SL.CAST_COLS), *["| " + " | ".join(c) + " |" for c in cast], "",
    ]
    for n in sorted(blocks):
        md += [blocks[n], ""]
    md += ["## Revision notes", "| " + " | ".join(SL.REVISION_COLS) + " |", "|" + "---|" * len(SL.REVISION_COLS),
           *["| " + " | ".join(r) + " |" for r in revisions], ""]
    text = "\n".join(md)
    if restore:                                 # only an exact copy of what the lock wrote counts as restored
        last = R.latest(out, FUNCTION, root)
        if not last or last.get("verdict") != "pass" or last.get("hash") != R.text_hash(text):
            rep.error("lock", season_id, f"{P.rel(out, root)} was changed by hand and cannot be written again as it was locked "
                                         f"(its header or its revision notes were changed too, or the lock has no record): bring "
                                         f"it back with git (git checkout -- {P.rel(out, root)})")
            return None
        out.write_text(text, encoding="utf-8", newline="\n")      # the lock's own record holds again: no new record
        return out, letter, "restored"
    out.write_text(text, encoding="utf-8", newline="\n")
    R.add(out, FUNCTION, "program", "pass", note, root=root, date=rec_date, revision=letter, episodes=where)
    return out, letter, diff


def main(argv=None):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("season")
    ap.add_argument("--note")
    ap.add_argument("--request")
    ap.add_argument("--date")
    a = ap.parse_args(argv)
    rep = P.Report()
    got = build(a.season, rep, date=a.date, note=a.note, request=a.request)
    if got is None:
        print(json.dumps({"errors": rep.errors, "made": 0}))
        return 1
    path, letter, diff = got
    if diff is None:
        print(f"SKIP script {P.rel(path)} is up to date: revision {letter}")
        print(json.dumps({"errors": 0, "made": 0, "revision": letter}))
        return 0
    if diff == "restored":
        print(f"MADE script {P.rel(path)} revision {letter} restored: the file had been changed after its lock")
        print(json.dumps({"errors": 0, "made": 1, "revision": letter, "restored": True, "script": P.rel(path)}))
        return 0
    print(f"MADE script {P.rel(path)} revision {letter} (episodes changed: {', '.join(diff) or 'none'})")
    print(json.dumps({"errors": 0, "made": 1, "revision": letter, "episodes": diff, "script": P.rel(path)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
