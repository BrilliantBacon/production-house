#!/usr/bin/env python3
"""pipeline.py: where a story or a season stands, function by function, across the two classes (the main program's
view: plan/production/producer.md; the classes: plan/story/story-writer.md, plan/production/video-production.md).

usage: python3 src/pipeline.py <story_id | season_id> [--json]

Who runs it: the producer, before a step and after it.
It only reads. For each function it finds the output file and says one of:
    missing     the file is not there
    made        the file is there (a function with no approval of its own, or one that waits for its approval)
    approved    the last approval record is a pass on the file as it is now (src/common/records.py)
    stale       the file changed after its approval, or was made from an older revision of the script
    revise      the last record sent it back with notes
    older       a page of an older process (its state is in its own header)
    waits       nothing is owed now: the function is not built for this format, the episode comes after the pilot, or a
                request waits for the word, or for the orders, that its "answer" names
    replaced    a build lot that a newer one drew again (src/prod/lots.py): nothing more is asked of it
Then one line, `next:`, names the first function that is not done, with its command or its agent. While the owner's FIX
of a video is open and `next:` names other work, a line `also:` names the video: other work never hides it. In a season that
is made episode by episode (its format's rules say so) each episode has its own next step: `also:` names it while `next:` names
other work, so what one episode waits for holds no other one up.
It starts nothing and writes nothing: the producer runs each function, and nobody else starts an agent.

The first row is the order (input/<id>.md): every input of both modules. A season or a story made before the
order page existed has none, and needs none. While a new series is set up, its first input stands above it: who the main
character is (input/character.md), and the character page that is made from it. The last row is the output (output/<season_id>/): it is there as soon as a film is
finished: its acceptance writes it (accept.py piece), and nothing waits for the owner.

Output: one line per function, `<state> <function> <file> [<note>]`; the last line is JSON:
{"errors": 0, "id": …, "kind": "story"|"season", "next": "<function>"|null, "states": {"<state>": n, …}}.
"""
import sys

sys.dont_write_bytecode = True

import contextlib                        # noqa: E402
import io                                # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent / "common"))        # the libraries both classes share
import orderlib as O                     # noqa: E402
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import projectlib as PL                  # noqa: E402
import records as R                      # noqa: E402
import scriptlib as SL                   # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import setupreview as SR                 # noqa: E402                        the review of a new series' set-up
# The main program knows both modules; neither module knows the other, or this program. A copy of the repo that holds
# only one module still works: the missing module's functions are then named as missing, and nothing else fails.
HERE = Path(__file__).resolve().parent
SA = TL = KL = SS = ND = HC = HI = RV = LO = BD = SG = KC = LY = AC = None
if (HERE / "story" / "approve.py").is_file():
    sys.path.insert(1, str(HERE / "story"))                                # the Story writer's own approval function
    import approve as SA                 # noqa: E402                        says what comes next
if (HERE / "prod" / "toollimit.py").is_file():
    sys.path.insert(2, str(HERE / "prod"))                                 # Video production's register of tool limits,
    import herocheck as HC               # noqa: E402                        the look at a new view of the hero,
    import hitcheck as HI                # noqa: E402                        the hits of a sound lot over their beds,
    import review as RV                  # noqa: E402                        the review of a finished video,
    import breakdown as BD               # noqa: E402                        a finished lot after a revision of the script,
    import layout as LY                  # noqa: E402                        a film that was laid out with its scene kit,
    import lots as LO                    # noqa: E402                        a lot that a newer one replaces,
    import kitcheck as KC                # noqa: E402                        does a lot draw anything,
    import kitlib as KL                  # noqa: E402                        the kit of a season, and its settings
    import needs as ND                   # noqa: E402                        the needs list of a storyboard (VP11a)
    import renderrec as RR               # noqa: E402                        was a film drawn from its scene as it is now
    import seasonsetup as SS             # noqa: E402                        from the order
    import staging as SG                 # noqa: E402                        an episode's own staging page (VP3)
    import toollimit as TL               # noqa: E402
    import accept as AC                  # noqa: E402                        what a storyboard waits for

SW_APPROVE, SW_LOCK = "SW10 approve", "SW12 lock_script"
VP = {"staging": "VP3 approve_staging", "build": "VP8 approve_build", "storyboard": P.SB_APPROVE,
      "blocking": "VP16 approve_blocking", "piece": "VP24 accept_piece"}
DONE = ("approved", "made", "older", "replaced")
BEFORE_RECORDS = "an older film, which comes into the output with the owner's OK"        # its season was made before the records (one that is accepted now is finished like every other)


def after_the_makers(rows):
    """The last line when no function's output is missing: where the films stand and what the owner has said of them so far (VP26; nothing
    waits for it), read from the films' status rows, and what comes after them (VP27)."""
    notes = [note for _, function, _, note in rows if function == "VP24 accept_piece"]
    if not notes:
        return "nothing: every function's output is there"
    word = 'python3 src/prod/accept.py owner <content_id> OK|FIX|DROP --note "<the owner\'s words>"'
    waits = sum(BEFORE_RECORDS in n for n in notes)                   # a season made before the records: only an OK brings its films into the output
    if waits:
        return f"nothing to make: {waits} of {len(notes)} films were made before a film was accepted by record, and come into the output with the owner's OK (VP26): {word}"
    ok, dropped = sum('"approved"' in n for n in notes), sum('"dropped"' in n for n in notes)
    still = len(notes) - ok - dropped
    said = ", ".join(x for x in (f"{ok} with the owner's OK" if ok else "", f"{still} without a word of the owner yet" if still else "", f"{dropped} dropped" if dropped else "") if x)
    return (f"nothing to make: every film is finished ({said}), and the owner watches them in the output, whenever they like: nothing waits for it. What they say of a "
            f"film goes in by {word} (VP26). What is left is VP27: the season's lessons (plan/lessons-production.md) and the open tool limits "
            "(python3 src/prod/toollimit.py list --state open)")


class View:
    def __init__(self, root):
        self.root, self.rows, self.next, self.hint, self.also = Path(root), [], None, None, []
        self.steps, self.at = [], None                   # every step that is owed, with the episode whose rows are written (None: the season's)

    def rel(self, path):
        return P.rel(path, self.root)

    def add(self, state, function, path, note="", todo=None):
        """One row. `todo` is what to do when the row is not done; the first such row becomes `next`."""
        self.rows.append((state, function, self.rel(path) if path else "-", note))
        if state not in DONE and todo:
            self.owe(function, todo)

    def owe(self, function, todo):
        """A step that is owed: the first one is `next`."""
        self.steps.append((self.at, function, todo))
        if self.next is None:
            self.next = (function, todo)

    def by_record(self, function, path, approve, todo_make, todo_approve, note="", todo_stale=None):
        """A page that needs an approval record: missing / made (not approved yet) / approved / stale / revise.
        `next` names the function that is owed: the approval when the page is there (or changed after its approval),
        the making function when it is missing or sent back."""
        if not Path(path).is_file():
            self.add("missing", function, path, note, todo_make)
            return "missing"
        state = {"pass": "approved", "none": "made", "fail": "revise"}.get(R.state(path, approve, self.root), None) \
            or R.state(path, approve, self.root)
        if state == "made":                     # there, but nobody approved it yet: the approval is the next step
            self.add("made", function, path, (note + " not approved yet").strip())
            self.owe(approve, todo_approve)
            return "waiting"
        if state == "revise" and (R.latest(path, approve, self.root) or {}).get("hash") != R.file_hash(path):
            self.add("made", function, path, (note + " made again after it was sent back: not approved yet").strip())
            self.owe(approve, todo_approve)
            return "waiting"
        if state == "stale":                    # changed after its approval: the approval is owed again
            self.add("stale", function, path, (note + " changed after its approval").strip())
            self.owe(approve, todo_stale or todo_approve)
            return "stale"
        own = (R.latest(path, approve, self.root) or {}).get("own_work") if state == "approved" else None
        self.add(state, function, path, (note + f" passed by the one who made it: {own}").strip() if own else note, todo_make)
        return state

    def exists(self, function, path, todo, note=""):
        ok = Path(path).exists()
        self.add("made" if ok else "missing", function, path, note, todo)
        return ok


# ---------------------------------------------------------------- the order (the inputs of both modules)
def order_view(v, oid, needed):
    """The order page's row. `needed`: this season or story cannot start without it (an older one has none)."""
    page = O.path_of(oid, v.root)
    if not page.is_file():
        if needed:
            brand, a_story = O.brand_of(oid), "-short" in oid or "-long" in oid
            frm = ("" if a_story and not any((v.root / O.FOLDER).glob(f"{brand}-*.md")) else    # a new series' first order
                   " --from <the last order of this series>" if a_story else
                   " --from <the last season of its kind, short or long; for a story's first season: the story's ID>")
            v.add("missing", "the order", page, "every input of both modules, by name and version",
                  f"write the order: python3 src/order.py new {oid}{frm}; fill it in; python3 src/order.py check {oid} "
                  f"(plan/production/producer.md §1b)")
        return None
    h, problem = O.read(oid, v.root)
    quiet = P.Report(stream=io.StringIO())
    if h is not None:
        O.check(h, quiet, v.root)
        if O.idea(oid, v.root)[1]:
            quiet.error("order", "words", "no idea")
    if problem or quiet.errors:
        v.add("revise", "the order", page, problem or P.plural(quiet.errors, "error"), f"put the order right: python3 src/order.py check {oid}")
        return h
    v.add("made", "the order", page, f"{len(O.wanted(h.get('for'), 'all'))} inputs")
    return h


def no_module(v, name, folder):
    v.add("missing", name, None, f"these programs have no {folder}: the {name}'s functions cannot run here",
          f"the {name} is not in this copy ({folder})")


# ---------------------------------------------------------------- the set-up of a new series
def scripted(v, brand):
    return any((v.root / "components/stories").glob(f"{brand}-*/*/script.md"))


def character_view(v, any_id):
    """The first input of a new series and the page that is made from it (plan/operating-new-series.md §2, steps 2 and 3). A series that
    has a script is past them; one made before the input page existed has none."""
    brand, got, how = O.brand_of(any_id), PL.first_input(v.root), "plan/operating-new-series.md §2"
    if got is None or (PL.series(v.root) or {}).get("brand") != brand or scripted(v, brand):
        return
    v.add("missing" if got["open"] else "made", "the character", v.root / PL.CHARACTER, f"who the main character is: {got['why']}" if got["open"] else "",
          f"fill in {PL.CHARACTER} with whoever asks for the series: who the main character is; what they leave open is proposed to them ({how}, step 2)")
    v.exists("the character page", v.root / f"components/brands/{brand}/brand.md",
             f"write it from {PL.CHARACTER} and its template; then the story canon and the setting ({how}, steps 3 to 5)")


def setup_view(v, any_id):
    """The row of the set-up review (plan/operating-new-series.md §2; src/setupreview.py). It is owed by a series that
    has no locked script yet: once per series, before its first story plan. A series set up before the step existed
    (it has a locked script and no review) gets no row."""
    brand = O.brand_of(any_id)
    if PL.kind(v.root) != "series" or (PL.series(v.root) or {}).get("brand") != brand:
        return
    review = SR.review_path(v.root, brand)
    if not review.is_file():
        if not scripted(v, brand):
            v.add("missing", SR.FUNCTION, review, "the set-up is read once, cold, before the first story plan",
                  f"python3 src/setupreview.py check; then start one fresh general agent (not the role reviewer: that one looks at films) with {SR.SHEET} "
                  f"(plan/operating-new-series.md §2)")
        return
    approve = "python3 src/setupreview.py approve --by producer"
    state = R.state(review, SR.FUNCTION, v.root)
    if state == "pass":
        moved = SR.changed_since(v.root, brand)
        v.add("approved", SR.FUNCTION, review, ("changed since the review: " + ", ".join(moved)) if moved else "")
        return
    bad = SR.problems_of(review, v.root, brand)
    note = (f"{len(bad)} not settled" if bad else "every finding is settled; no record yet") + (" (changed after its record)" if state == "stale" else "")
    v.add("stale" if state == "stale" else "revise" if bad else "made", SR.FUNCTION, review, note)
    if v.next is None:
        v.next = (SR.FUNCTION, (f"answer every finding in {v.rel(review)} and mend the pages; resume the reviewer on the "
                                f"findings that must be mended ({SR.SHEET} §1); then {approve}") if bad else approve)


# ---------------------------------------------------------------- the Story writer
COPIED = "fill in its IDs; "                              # ends what is to be done before a page of the Story writer is there


def story_page(v, folder, stem, page, make_fn, who, cmd_id, flag=""):
    """One page of the Story writer with its reader files and its approval."""
    path = folder / page
    h, _ = P.read_header(path) if path.is_file() else (None, None)
    if h is not None and h.get("process") != 3:
        # a story plan of the older form is approved by a record too
        if page == "story.md" and SA.SC.approved(path, h, v.root):
            v.add("older", make_fn, path, "the older form of page; approved by its record")
            return True
        v.add("revise", make_fn, path, f'its header says "process": {json.dumps(h.get("process"))}: a page of the Story writer has '
                                       f'"process": 3 and is approved by a record (a typed status approves nothing)',
              f"{who}: the page in the class's form (plan/story/story-writer.md §4)")
        return False
    cov, chk = folder / f"{stem}-coverage.md", folder / f"{stem}-notes-check.md"
    # one reviewer for the season's pages; the finished script goes to one who has seen none of them (producer.md §1c)
    eyes = "a cold reader (a fresh run of the agent reader)" if stem == "script" else "the story reviewer (agent reader)"
    if path.is_file() and R.state(path, SW_APPROVE, v.root) in ("none", "stale"):
        # the program runs before any reader (story-writer.md, rule 5): a page with check errors is the writer's
        quiet = P.Report(stream=io.StringIO())
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                SA.SC.run(path, quiet, v.root)
        except SystemExit:
            quiet.errors = max(quiet.errors, 1)
        if quiet.errors:
            who = who.split(COPIED, 1)[-1]                 # (the page is there: nobody copies the template again)
            v.add("revise", make_fn, path, f"the program check has {P.plural(quiet.errors, 'error')} (SW6 check_story): the page is not written out yet, or it breaks a counted rule",
                  f"{who}; then python3 src/story/storycheck.py {cmd_id}{flag} prints no ERROR (the program passes before any reader)")
            return False
    if path.is_file() and not cov.is_file() and R.state(path, SW_APPROVE, v.root) == "none":
        v.add("made", make_fn, path, "not covered yet")
        if v.next is None:
            v.next = ("SW7 cover", f"{eyes} reads {v.rel(path)} (plan/story/story-writer.md §5)")
        return False
    if cov.is_file():
        v.add("made", "SW7 cover", cov)
    if chk.is_file():
        v.add("made", "SW9 check_notes", chk)
    if path.is_file() and R.state(path, SW_APPROVE, v.root) in ("none", "stale"):
        # not approved as it is now: the Story writer's own approval function says which function is owed
        # (never "approve" before its turn, and never an approval that approve.py would refuse)
        step, text = SA.next_step(path, h, v.root)
        stale = R.state(path, SW_APPROVE, v.root) == "stale"
        todo = {"SW7 cover": f"{eyes} reads {v.rel(path)} (plan/story/story-writer.md §5)",
                "SW8 rewrite": f"resume the writer: one rewrite of {v.rel(path)} from the coverage (the draft number goes up by 1)",
                "SW9 check_notes": f"resume the reader: its own notes on the rewrite of {v.rel(path)}",
                "decide": (f'a note is still open after the one rewrite: the producer decides (python3 src/story/approve.py {cmd_id}{flag} '
                           f'--by producer --accept-open "<why>", or a changed brief, or back one level)')}
        if step in todo:
            v.add("revise" if step in ("SW8 rewrite", "decide") else ("stale" if stale else "made"), make_fn, path, text)
            if v.next is None:
                v.next = ("the producer decides" if step == "decide" else step, todo[step])
            return False
    approve = f"python3 src/story/approve.py {cmd_id}{flag} --by producer"

    def again(what):
        """The approval owed again on a page whose own text did not change (its brief did, or a page above it): the
        command approve.py will take. It is asked itself, so the view never names an approval it would refuse (a page
        last approved without the reader, or with an open note accepted, is approved again the same way)."""
        step, _ = SA.next_step(path, h or {}, v.root)
        note = f'--note "<{what}>"'
        if step == "SW10 approve":
            return f"{approve} {note}"
        if step == "SW10 approve --no-coverage":
            return f'{approve} --no-coverage "<why: the producer read the page against the change>" {note}'
        if step == "decide":
            return f'{approve} --accept-open "<why the open note is still accepted>" {note}'
        return f"{step} first (the reader's files do not stand for this draft of the page), then: {approve} {note}"

    if path.is_file() and R.state(path, SW_APPROVE, v.root) == "pass" and SA.SC.brief_moved(path, h or {}, v.root):
        v.add("stale", make_fn, path, "the brief changed after this page was approved against it",
              f'the producer reads the page against the changed order, then: {again("what changed in the brief")} '
              f"(when the page no longer fits the order: back to the writer)")
        return False
    if path.is_file() and R.state(path, SW_APPROVE, v.root) == "pass":
        how, why = SA.SC.above_state(path, h or {}, v.root)
        if how == "gone":
            v.add("stale", make_fn, path, "a page it was made from is gone", why)
            return False
        if how:
            v.add("stale", make_fn, path, "a page it was made from changed after this page was approved against it",
                  f'{why}: {again("what changed above it")}')
            return False
    # a page changed after its approval: the approval approve.py will take (the reader may have read the change already)
    owed = SA.next_step(path, h or {}, v.root)[0] if path.is_file() and R.state(path, SW_APPROVE, v.root) == "stale" else ""
    state = v.by_record(make_fn, path, SW_APPROVE, f"{who} (plan/story/story-writer.md §5)", approve,
                        todo_stale=(f"{approve} (the reader read this draft: its files stand for the page as it is now)"
                                    if owed == "SW10 approve" else
                                    f'{approve} --no-coverage "<why>" when the producer read the change; a changed story goes to '
                                    f'the reader first (plan/story/story-writer.md §5c)'))
    return state == "approved"


def story_view(v, story_id):
    folder = v.root / "components" / "stories" / story_id
    h, _ = P.read_header(folder / "story.md") if (folder / "story.md").is_file() else (None, None)
    character_view(v, story_id)
    order_view(v, story_id, h is None)
    setup_view(v, story_id)
    if SA is None:
        no_module(v, "Story writer", "src/story/")
        return {}
    if h is None or h.get("process") == 3:          # an older story plan holds its brief and its pitches in the page
        v.exists("SW1 write_brief", folder / "brief.md", "write the story brief from plan/story/brief-story-template.md")
        v.exists("SW2 pitch", folder / "pitches.md", "the writer: SW2 pitch + SW3 write_story_plan")
    ok = story_page(v, folder, "story", "story.md", "SW3 write_story_plan", "the writer: SW2 + SW3", story_id)
    seasons = sorted(d.name for d in folder.iterdir() if d.is_dir() and O.SEASON_ID.match(d.name)) if folder.is_dir() else []     # (crew/ is none)
    if ok and v.next is None:
        v.hint = (f"the story plan is approved: for its next season, write the order (python3 src/order.py new <season_id> --from "
                  f"<the last season; the first season: {story_id}>), then components/stories/{story_id}/<season_id>/brief.md from "
                  f"plan/story/brief-season-template.md (SW1; plan/story/story-writer.md §5b)")
    return {"seasons": seasons}


PACK_ROW = "the format's pack"


def pack_page(v, folder, order, name):
    """One page of the season's format, from the format's pack (the Story writer's; {} when the pack has no such page, or
    the format is not known yet). The format is the order's; an older season without an order has its story plan's."""
    fmt = (O.story_numbers(order) or {}).get("format") if order else None
    if fmt is None and folder is not None:
        fmt = (P.read_header(folder.parent / "story.md")[0] or {}).get("format")
    try:
        return SA.SC.PK.page(fmt, name, v.root) or {}
    except SA.SC.PK.PackError as e:                     # a broken pack: said once, and the season's story part stops here
        if not any(r[1] == PACK_ROW for r in v.rows):
            v.add("revise", PACK_ROW, None, str(e), "the format's pack is a rule page of the core: it is mended in an "
                                                    "update of the core (python3 src/story/packlib.py says what is wrong)")
        return None


def season_story_view(v, season_id):
    """The Story writer's part of a season. Returns the locked script (a scriptlib dict) or None."""
    folder = SL.season_story_dir(season_id, v.root)
    s = SL.read_script(season_id, v.root)
    character_view(v, season_id)
    order = order_view(v, season_id, needed=s is None)
    setup_view(v, season_id)
    if SA is None:                                      # Video production alone: it needs the locked script, nothing else
        if s is None or s["lock"] != "locked":
            no_module(v, "Story writer", "src/story/")
            return None
        v.add("approved", SW_LOCK, folder / "script.md", f"revision {s['header'].get('revision')}, {len(s['episodes'])} episodes, locked")
        return s
    if folder is None:
        if order is None:
            return None
        v.add("missing", "SW1 write_brief", None, f"no season {season_id} yet: no folder components/stories/<story_id>/{season_id}/",
              f"write components/stories/{(order or {}).get('story') or '<story_id>'}/{season_id}/brief.md from plan/story/brief-season-template.md (plan/story/story-writer.md §5b)")
        return None
    if (folder / "plan.md").is_file() or not s:           # a season written by the class from its brief
        v.exists("SW1 write_brief", folder / "brief.md", "write the season brief from plan/story/brief-season-template.md")
        plan_shape = pack_page(v, folder, order, "season_plan")
        if plan_shape is None:
            return s
        template = plan_shape.get("template") or "the format's season-plan template (its pack names it)"
        if not story_page(v, folder, "plan", "plan.md", "SW4 plan_season", f"copy {template} to plan.md and {COPIED}the writer: SW4 plan_season", season_id):
            return s
    path = folder / "script.md"
    locked = s is not None and s["lock"] == "locked"
    outline = pack_page(v, folder, order, "outline")        # a format that outlines each episode before its script
    if outline is None and not locked:
        return s
    if outline and ((folder / "outline.md").is_file() or not locked):
        if not story_page(v, folder, "outline", "outline.md", "SW15 outline_episode",
                          f"copy {outline.get('template')} to outline.md and {COPIED}resume the writer: SW15 outline_episode",
                          season_id, " --outline") and not locked:
            return s
    if s is not None and s["lock"] == "changed":
        v.add("stale", SW_LOCK, path, "the script was changed after its lock: nobody edits a locked script",
              f"python3 src/story/lockscript.py {season_id} (it writes the script again exactly as it was locked; when it "
              f"cannot, bring the file back: git checkout -- {v.rel(path)})")
        return None
    ok = True
    if (folder / "script-draft.md").is_file() or not locked:     # (a locked script whose draft is gone is still the script)
        template = (pack_page(v, folder, order, "script") or {}).get("template") or "the format's script template (its pack names it)"
        ok = story_page(v, folder, "script", "script-draft.md", "SW5 write_script", f"copy {template} to script-draft.md and {COPIED}resume the writer: SW5 write_script",
                        season_id, " --script")
    if not locked:
        v.add("missing", SW_LOCK, path, "", f"python3 src/story/lockscript.py {season_id}" if ok else None)
        return None
    made_from = {m.get("file"): m.get("hash") for m in s["header"].get("made_from") or []}
    draft = folder / "script-draft.md"
    moved = O.compare(s["header"], order)[0] if order else []
    if moved:
        v.add("stale", SW_LOCK, path, f"revision {s['header'].get('revision')} was written with other inputs than the order has now: {O.said(moved)}",
              f"a new script revision (plan/story/story-writer.md §5c), or put the order right ({O.FOLDER}/{season_id}.md)")
    elif draft.is_file() and made_from.get(v.rel(draft)) not in (None, R.file_hash(draft)):
        v.add("stale", SW_LOCK, path, f"revision {s['header'].get('revision')}: the draft changed after the lock",
              f'python3 src/story/lockscript.py {season_id} --note "<what changed, and why>" (after its approval)')
    else:
        v.add("approved", SW_LOCK, path, f"revision {s['header'].get('revision')}, {len(s['episodes'])} episodes, locked")
    return s


# ---------------------------------------------------------------- Video production
def of_revision(h, revision, need=False):
    """"" when a page was made from the script's revision as it is now; else the reason it is stale. `need`: a page
    that must name its revision (a storyboard of a script-made season)."""
    got = (h or {}).get("script_revision")
    if got is None:
        return "names no script revision" if need else ""
    return "" if got == revision else f"made from script revision {got}; the script is now revision {revision}"


def production_view(v, season_id, script):
    rev = script["header"].get("revision")
    cdir = v.root / "content" / season_id
    if TL is None:
        no_module(v, "Video production", "src/prod/")
        return
    try:
        kit = KL.of_season(season_id, v.root)
    except KL.KitError as e:
        v.add("revise", "the order", O.path_of(season_id, v.root), str(e), f"put the order right: python3 src/order.py check {season_id}")
        return
    doc = "plan/production/video-production.md §5"
    season, _ = P.read_header(cdir / "season.md") if (cdir / "season.md").is_file() else (None, None)
    if season is None:
        fmt = script["header"].get("format")
        if not P.production_built(fmt, v.root):         # the door: the locked script is read on paper, nothing is next
            v.add("waits", "VP1 receive_script", cdir / "season.md", P.not_built_text(fmt, v.root))
            return
        v.add("missing", "VP1 receive_script", cdir / "season.md", "", f"python3 src/prod/seasonsetup.py {season_id}")
        return
    older = P.season_process(season_id, v.root) != 3      # from the script, not from a typed field of season.md
    alone = not older and BD.by_episode(script, v.root)    # a season that is made episode by episode
    if not older and season.get("process") != 3:
        v.add("stale", "VP1 receive_script", cdir / "season.md", 'its header no longer says "process": 3: it was changed by hand',
              f"git checkout -- content/{season_id}/season.md (or remove it and run python3 src/prod/seasonsetup.py {season_id})")
        return
    if older:
        v.add("older", "VP1 receive_script", cdir / "season.md",
              f"process {season.get('process')}: made before the two classes; its storyboards are held to the locked script")
    else:
        stale, moved = of_revision(season, rev), SS.moved_inputs(season, O.read(season_id, v.root)[0])
        if not stale and moved:
            stale = f"the order changed since it was made: {', '.join(moved)}"
        v.add("stale" if stale else "made", "VP1 receive_script", cdir / "season.md", stale,
              f"python3 src/prod/seasonsetup.py {season_id} --revision")
    bd = cdir / "breakdown.md"
    bh, _ = P.read_header(bd) if bd.is_file() else (None, None)
    stale = of_revision(bh, rev) if bh else ""
    if bh and not stale and bh.get("kit") and bh["kit"] != kit["id"]:
        stale = f"made for the kit {bh['kit']}; the season's kit is now {kit['id']}"
    v.add("missing" if bh is None else ("stale" if stale else "made"), "VP2 break_down", bd, stale,
          f"python3 src/prod/breakdown.py {season_id}" + (" --force" if bh else ""))
    if not older:
        v.also = open_fixes(season_id, v.root)
        requests_rows(v, cdir)
        st = cdir / "staging.md"
        sh, _ = P.read_header(st) if st.is_file() else (None, None)
        if sh is not None and of_revision(sh, rev):
            v.add("stale", "VP3 stage_season", st, of_revision(sh, rev), f"resume the director: the changed episodes ({doc}a)")
        else:
            v.by_record("VP3 stage_season", st, VP["staging"], f"start the director: VP3 stage_season ({doc}a)",
                        f"python3 src/prod/accept.py staging {season_id} --by producer")
        if alone:                                          # each episode has a page of its own beside it
            episode_pages(v, season_id, script, (bh or {}).get("episodes"), doc)
        lots = BD.Season(season_id, v.root)                # what each lot is asked, and of which lot a changed thing is asked
        need = list((bh or {}).get("to_build") or []) + list((bh or {}).get("changed") or [])
        orders = sorted((cdir / "build").glob("order-*.md")) if (cdir / "build").is_dir() else []
        if need and not orders:
            v.add("missing", "VP4 plan_build", cdir / "build", f"{len(need)} things to build or change, no build order",
                  f"write the build orders from plan/production/build-order-template.md; then python3 src/prod/breakdown.py {season_id} --orders")
        # A new character's first build (the lot `hero`, video-production.md §5a step 0): it runs alone and first, and the
        # other orders are written after it, at his measured size. Until his lot is approved and registered, the orders
        # that are still owed wait, and the next step is his build.
        hero_first = BD.hero_first(cdir / "build", v.root)
        wait = " (waits: the lot hero is built, approved and registered first)" if hero_first else ""
        after_hero = f"{ask}; then " if (ask := HC.owners_yes(season_id, "hero", v.root)) else ""      # (a lot that passed before a program asked for it)
        if (sh or {}).get("kit_lot") and not LO.scene_kits(cdir / "build"):
            there = (cdir / "build" / "order-kit.md").is_file()            # it was replaced, and by no scene kit
            v.add("missing", "VP4 plan_build", cdir / "build" / "order-kit.md",
                  "the staging sheet asks for the scene-kit lot" + (", and this one was replaced by a lot that is none" if there else "") + wait,
                  None if hero_first else f"{after_hero}write {'the order of its next lot, content/' if there else 'content/'}{season_id}/build/"
                                          f"order-kit{'-2' if there else ''}.md from plan/production/build-order-template.md (VP6's order)")
        if need and orders:                       # (beside the row above: both can be owed)
            lost = lots.in_no_order((bh or {}).get("to_build") or [], (bh or {}).get("changed") or [])
            if alone:
                lost = [f"{e} (episode{'s' if len(eps) > 1 else ''} {BD.eps_text(eps)})" for e in lost for eps in [BD.used_in(script).get(e, [])]]
            if lost:
                v.add("missing", "VP4 plan_build", cdir / "build", f"in no build order: {', '.join(lost)}" + wait,
                      None if hero_first else f"{after_hero}add them to a build order; then python3 src/prod/breakdown.py {season_id} --orders (0 errors)")
        twice = lots.made_again()
        if twice:
            v.also.append(f"{P.plural(len(twice), 'old lot')} {'was' if len(twice) == 1 else 'were'} made again and still count{'s' if len(twice) == 1 else ''} ({', '.join(twice)}): "
                          f"python3 src/prod/breakdown.py {season_id} --orders says how that is settled")
        for o in orders:
            lot = o.name[len("order-"):-3]
            rep, gone = cdir / "build" / f"report-{lot}.md", LO.retired(cdir / "build", lot)
            coming = "" if None in gone else LO.coming(cdir / "build", lot)
            if None in gone or coming and not BD.passed(cdir / "build", lot, v.root):       # another lot draws it again, and it is gone, or
                v.add("replaced", "VP4 plan_build", o, coming or f"by {LO.by(gone[None])} ({gone[None]['date']})")       # was never finished
                continue
            unsaid = HC.views_unsaid(season_id, lot, v.root) or LO.wrong(cdir / "build", lot) or lot_and_script(lots, lot)
            whose = LO.header(cdir / "build", lot).get("episodes") if alone else None
            whose = f"for episode{'s' if len(whose) > 1 else ''} {BD.eps_text(whose)}" if isinstance(whose, list) and whose else ""
            v.add("revise" if unsaid else "made", "VP4 plan_build", o, unsaid or "; ".join(x for x in (whose, coming or LO.told(gone)) if x),
                  f"put it right; then python3 src/prod/breakdown.py {season_id} --orders (0 errors)")
            if unsaid and not rep.is_file():                     # no builder starts on it
                continue
            if HC.order_views(cdir / "build", lot):              # new views of a character: the stills first, and the look at them
                stills_row(v, cdir / "build", lot, o, lots.others)
            hand = "the film maker" if KC.draws_nothing(o, kit, v.root) else "its drawer"        # one agent for one concept
            if not rep.is_file():
                v.add("missing", "VP5/VP6 build", rep, "", f"{hand} builds {v.rel(o)} (the crew: plan/production/producer.md §1c; {doc}a)")
                continue
            chk, draws = cdir / "build" / f"check-{lot}.json", not KC.draws_nothing(o, kit, v.root)
            if draws or chk.is_file():
                v.exists("VP7 check_build", chk, f"python3 src/prod/rigcheck.py {kit['id']} --report {v.rel(chk)}")
            hnd = cdir / "build" / f"handles-{lot}.json"
            if hnd.is_file() or draws and R.state(rep, VP["build"], v.root) != "pass":       # a lot approved long ago has none
                v.exists("VP7 check_build", hnd, f"python3 src/prod/kitcheck.py {season_id} {lot}")
            for sb_id in LO.lays_out(cdir / "build", lot):
                v.exists("VP6 build_scene_kit", cdir / "build" / lot / f"layout-{sb_id}.js", f"the film maker: the film's layout "
                         f"(plan/production/storyboard-long.md §7), then python3 src/prod/layout.py {sb_id} (0 errors)")
            if R.state(rep, VP["build"], v.root) != "pass" and HI.asked(o):         # a lot with sounds, before its pass
                v.exists("VP7 check_build", cdir / "build" / f"hits-{lot}.json", f"python3 src/prod/hitcheck.py {season_id} {lot}")
            if P.order_changed(cdir / "build", lot, v.root):                        # what was added after the pass is not built
                kept = (cdir / "build" / lot / "regress.json").is_file()
                v.add("stale", "VP5/VP6 build", rep, "its order changed after the lot passed: what was added is not built",
                      ("" if kept else f"keep the sheets of the round that passed: python3 src/prod/rigcheck.py {kit['id']} --keep {season_id} {lot}; then ")
                      + f"resume the builder of lot {lot} with what {v.rel(o)} asks now ({doc}a); then the checks and the director's look again")
                continue
            limits_row(v, rep, f"python3 src/prod/toollimit.py from-report {season_id} {lot}")
            apart = R.state(rep, VP["build"], v.root) != "pass" and not KC.draws_nothing(o, kit, v.root) and AC.not_met(cdir / "build", lot, v.root)
            if apart:                                    # built, and never seen beside the other lots
                v.add("waits", "VP6 build_scene_kit", cdir / "build" / LO.MEETING, apart,
                      f"the scene kit's builder lays the lots out together ({doc}a step 5), and what does not fit goes back to its lot; then the director's look")
                continue
            state = v.by_record("VP5/VP6 build", rep, VP["build"], f"resume the builder of lot {lot} with the director's notes",
                                f"resume the director on the lot's sheets; then python3 src/prod/accept.py build {season_id} {lot} --by director")
            if state == "approved":                 # registered = the program's own record on the report as it is
                done = R.state(rep, "VP9 register_assets", v.root) == "pass"
                v.add("made" if done else "missing", "VP9 register_assets", v.root / kit["register"],
                      f"lot {lot}" + ("" if done else ": not registered"), f"python3 src/prod/assets.py register {season_id} {lot}")
        kits = LO.scene_kits(cdir / "build") if (sh or {}).get("kit_lot") else []
        apart = [n for n in lots.lots if n not in kits and not BD.passed(cdir / "build", n, v.root)
                 and not KC.draws_nothing(cdir / "build" / f"order-{n}.md", kit, v.root) and AC.not_met(cdir / "build", n, v.root)] if kits else []
        if apart and all(BD.passed(cdir / "build", n, v.root) for n in kits):          # its builder lays the open lots out together
            v.add("missing", "VP4 plan_build", cdir / "build", f"{LO.say(apart)} {'is' if len(apart) == 1 else 'are'} open and {'has' if len(apart) == 1 else 'have'} "
                  f"not met the others, and no scene-kit lot is open: the meeting ({LO.MEETING}) has no builder",
                  f"write the order of the scene kit's next lot from plan/production/build-order-template.md: the meeting is its first job ({doc}a step 5)")
    # the episodes: the storyboard, then the newest piece
    scope = (bh or {}).get("episodes") if isinstance((bh or {}).get("episodes"), list) else None
    for no in sorted(script["episodes"]):
        v.at = no
        ep_id = f"{season_id}e{no:03d}"
        ep_dir = cdir / ep_id
        there = OUT.films_of(ep_dir, v.root)
        if all_finished(there) and not older:       # nothing is asked of it until a new version of it is opened
            done_rows(v, there, script)
            continue
        sbs = [p for _, _, p in P.storyboards_in(ep_dir)]
        if not sbs and scope is not None and no not in scope:      # a pilot first: this episode is not broken down yet
            v.add("waits", "VP10 storyboard", ep_dir, f"episode {no}: the breakdown covers only episode "
                                                      f"{', '.join(str(n) for n in scope)} (a pilot first); nothing is built for this one")
            continue
        if not sbs:
            v.add("missing", "VP10 storyboard", ep_dir, f"episode {no}",
                  f"python3 src/prod/sbdraft.py {season_id} --episodes {no}; then the director fills the storyboard ({doc}a)" if alone else
                  f"python3 src/prod/sbdraft.py {season_id}; then the director fills the storyboards ({doc}a)")
            continue
        for sb in sbs[-1:] if older else list({fmt: p for fmt, _, p in P.storyboards_in(ep_dir)}.values()):       # (the newest page of each format)
            film_rows(v, season_id, script, no, ep_dir, sb, there, rev, older, alone, doc)
    v.at = None
    for no in sorted(script["episodes"]) if alone else []:    # each episode goes on by itself
        mine = next(((function, todo) for at, function, todo in v.steps if at == no), None)
        if mine and mine != v.next:
            v.also.append(f"episode {no}: {mine[0]}: {mine[1]}")
    for no, ep_dir in P.episode_dirs(season_id, v.root):      # a folder of an episode the script no longer has
        if no not in script["episodes"]:
            v.add("older", "VP1 receive_script", ep_dir, f"episode {no} is not in the script's revision {rev}: dropped; its folder "
                                                         f"and its pieces are left, and are not part of the season")
    vl = cdir / "video-list.md"
    v.add("made" if vl.is_file() else "missing", "VP25 deliver", vl, "", f"python3 src/prod/storypack.py {season_id} --videos")
    output_row(v, season_id)
    mine = [r for r in TL.rows(v.root) if r["Where"].startswith(season_id)]      # the tool limits this season met (rule 7)
    if mine:
        still = [r["ID"] for r in mine if r["State"] == "open"]
        v.add("made", "VP30 log_tool_limit", TL.register_path(v.root),
              f"{len(mine)} of this season; open: {', '.join(still) or 'none'} (settled at the season's end, VP27)")


def film_rows(v, season_id, script, no, ep_dir, sb, there, rev, older, alone, doc):
    """The rows of an episode's storyboard and of the films made from it: what each still needs, up to its acceptance."""
    sh, _ = P.read_header(sb)
    stale = of_revision(sh, rev, need=not older)
    if stale and (sh or {}).get("script_revision"):       # an episode the newer revisions did not change still holds
        changed = SL.changed_since(script, sh["script_revision"], no)
        outside = SL.frame_since(script, sh["script_revision"], no) if changed else None
        stale = f"{stale}; episode {no} changed in revision {', '.join(changed)}" + (f" ({'; '.join(outside)})" if outside else "") if changed else ""
    verdict = P.verdict_of(sb, v.root)
    if stale:
        v.add("stale", "VP10 storyboard", sb, stale, f"python3 src/prod/sbcheck.py {v.rel(sb)}; restage the changed beats ({doc}a)" if older else
              f"python3 src/prod/sbdraft.py {season_id} --episodes {no} --revision (it keeps what the script did not change, and marks what the director "
              f"stages again; {doc}d); then python3 src/prod/sbcheck.py {v.rel(sb)} (0 errors), and its approval")
        return
    if verdict != "approved":
        state = R.state(sb, VP["storyboard"], v.root)
        approve = (f"python3 src/prod/sbcheck.py {v.rel(sb)} (0 errors); read it once; "
                   f"python3 src/prod/accept.py storyboard {sb.name[:-3]} --by producer")
        if state in ("none", "stale", "pass"):          # there, and its approval is owed (new, or changed after it)
            held = AC.still_open(sb, season_id, no, v.root) if alone else []
            v.add("made" if state == "none" else "stale", "VP10 storyboard", sb,
                  ("not approved yet" if state == "none" else "changed after its approval") + (f"; it waits: {'; '.join(held)}" if held else ""))
            if ND is not None and ND.asked(sb):         # a format whose rules ask for the list, before the approval
                needs_row(v, sb)
            if not held or v.next is None:              # what holds it has its own row above
                v.owe(VP["storyboard"], approve if not held else f"it waits: {held[0]}")
        else:                                           # sent back: the director fills it again
            v.add("revise", "VP10 storyboard", sb, "", f"resume the director with the notes on {v.rel(sb)} ({doc}a)")
        return
    pieces = [d for _, _, d in P.pieces_in(ep_dir) if P.read_header(d / "piece.md")[0]]
    pieces = [d for d in pieces if P.read_header(d / "piece.md")[0].get("storyboard") == sb.name[:-3]]
    accepted = bool(pieces) and P.read_header(pieces[-1] / "piece.md")[0].get("status") in ("ready_for_owner", "approved", "dropped")
    moved, ahead = AC.staging_changed(sb, v.root), [] if accepted else AC.own_open(sb, v.root)[0]      # (its acceptance has asked for it: the engine need not lay it out again)
    pack = pieces[-1] / "checks" / "blocking.json" if pieces else None
    looked = pack and pack.is_file() and R.state(pack, VP["blocking"], v.root) == "pass"         # the director passed the picture: it stands
    v.add("stale" if moved and not looked else "approved", "VP10 storyboard", sb,
          "; ".join(filter(None, [moved, f"its film was begun ahead of its build, and is accepted only when this is done: {'; '.join(ahead)}" if ahead else ""])), moved)
    if not pieces:
        v.add("missing", "VP13 open_piece", ep_dir, f"episode {no}",
              f"python3 src/prod/newpiece.py {sb.name[:-3]} --platforms <codes>; then what it names ({doc}b)")
        return
    now = [pieces[-1]]
    if not older:                                   # of each film the version that is asked for something: the one that is made, the one that was sent back; else the newest
        now = sorted({OUT.asked_of(at) for at in there.values()} & set(pieces), key=OUT.number_of) or now
    for pdir in now:
        version_rows(v, season_id, no, sb, pdir, older, doc)


def version_rows(v, season_id, no, sb, pdir, older, doc):
    """The rows of one version of a film, from its blocking to its acceptance."""
    ph, _ = P.read_header(pdir / "piece.md")
    status, cid = ph.get("status"), pdir.name
    if not older and OUT.taken_back(pdir, ph, v.root):          # words of the owner are owed (VP26), or a finished film that the producer took back
        v.add("revise", "VP26 route_notes", pdir / "piece.md", OUT.in_words(OUT.film_of(pdir, ph, v.root)["back"] or OUT.words_about(pdir, v.root)),
              f"the note goes to the one function that owns it (the sound to VP19, the motion to VP17, the staging to VP10, the story "
              f"to VP28, how he or a thing is drawn to VP29: the kit, then the frames again; {doc}c); the next version mends it, and begins as this film: "
              f"{OUT.next_version(ph)}")
        return
    done = OUT.is_finished(pdir, ph, v.root)                                      # (another film of this episode is asked for something)
    if older or status == "dropped" or done:
        word = "" if status != "ready_for_owner" else ": finished; no word of the owner yet" if done else f": {BEFORE_RECORDS}"
        v.add("approved" if status == "approved" else ("made" if status in ("ready_for_owner", "dropped") else "missing"),
              "VP24 accept_piece", pdir / "piece.md", f'status "{status}"{word}',
              f"the maker finishes {cid} ({doc}b)")
        return
    if ph.get("format") == "photo":                 # no program makes or measures one: its panels, its page, and a look at each
        owed = OUT.owed_by(pdir, ph, v.root)
        v.add("missing", "VP24 accept_piece", pdir / "piece.md", f'a photo; status "{status}"' + (f"; it answers: {OUT.in_words(owed)}" if owed else ""),
              f"its panels and its piece.md (plan/production/maker-checklist.md §4); then python3 src/prod/accept.py piece {cid} --by producer{OUT.LOOKED}"
              + (' --mended "<what became of each of those words>"' if owed else ""))
        return
    blk = pdir / "checks" / "blocking.json"
    try:
        blocked_from = json.loads(blk.read_text(encoding="utf-8")) if blk.is_file() else None
    except json.JSONDecodeError:
        blocked_from = None
    if blk.is_file() and not P.made_from(blocked_from, sb):   # the storyboard was restaged after this scene was blocked
        v.add("stale", "VP14 block_scene", blk, f"{cid} was blocked from an older storyboard",
              f"resume the maker of {cid}: block the scene against the storyboard as it is now (blocking.py), then the director looks again ({doc}b)")
        return
    parts = P.scene_parts(pdir)                 # a video made in segments: one part file per segment
    laid = LY.start_of(ph, sb.name[:-3], v.root)       # laid out with the scene kit: two programs block it, and nobody does it again
    lost = RV.unsearched(pdir, ph) if blk.is_file() else ""
    back = blk.is_file() and R.state(blk, VP["blocking"], v.root) in ("fail", "revise")
    late, kept = LY.behind(pdir, v.root)        # the layout changed after these parts were made from it; kept: and nobody has worked in them
    write = "the layout changed since its shots were put there" if kept else "" if (pdir / "checks" / LY.REPORT).is_file() else "its shots become the picture's files"
    again = f"python3 src/prod/layout.py {cid} ({write}), then python3 src/prod/blocking.py {cid} ({doc}b)"
    state = v.by_record("VP14 block_scene", blk, VP["blocking"],
                        (f"the director sent the laid-out film back, and the layout was changed since: when every note is in {v.rel(laid)}, {again}") if laid and back and kept else
                        (f"the director sent the laid-out film back: resume the builder of lot {laid.parent.name} with the notes (the shots are mended in "
                         f"{v.rel(laid)}), then python3 src/prod/layout.py {cid} and python3 src/prod/blocking.py {cid} ({doc}b)") if laid and back else
                        (f"the film is laid out ({v.rel(laid)}), so no maker blocks it: "
                         + (f"python3 src/prod/layout.py {cid} ({write}), then " if write else "")
                         + f"the pack: python3 src/prod/blocking.py {cid} ({doc}b)") if laid else
                        (f"a video made in {len(parts)} segments: the film maker blocks one after the other (seg-<n>.js; "
                         f"python3 src/prod/blocking.py {cid} --segment <n>), then the pack of the whole video: "
                         f"python3 src/prod/blocking.py {cid} ({doc}b)") if parts else
                        f"the film maker blocks {cid} ({doc}b)",
                        (f"{again}; then " if kept else "") + (f"before the director looks: {lost}: draw the blocked film once (render.py --piece={cid} --frames), run them, look at what they "
                         f"name ({doc}b, step 2a); then " if lost else "")
                        + f"resume the director on {v.rel(pdir / 'checks' / 'blocking.jpg')}; then python3 src/prod/accept.py blocking {cid} --by director",
                        note=late)
    if state != "approved":
        return
    if laid and (pdir / "checks" / LY.REPORT).is_file():                        # two programs blocked it
        animators = f"the film maker (the shots stand in its file{'s' if parts else ''}, the motion is still to be made)"
    else:
        animators = "resume the film maker"
    limits_row(v, pdir / "report.md", f"python3 src/prod/toollimit.py from-report {cid}")
    final = pdir / str((ph.get("files") or {}).get("final"))
    begun = (P.read_header(pdir / "report.md")[0] or {}) if (pdir / "report.md").is_file() else {}
    if begun.get("goes_on_from") and not final.is_file():      # it begins as the finished film before it (newpiece.py): what it mends is still to be made
        v.add("made", "VP13 open_piece", pdir / "piece.md", f"begun as {begun['goes_on_from']}, which was finished")
        v.owe("VP24b polish", f"what {cid} mends stands in its piece.md (\"change_note\"): each thing by the function that owns it, and as a row of review.md's last table; "
                              f"then python3 src/prod/closing.py {cid} (plan/production/review-recipe.md §4)")
        return
    mended = RR.mended(pdir, RR.read(pdir, "final.json") or {}) if final.is_file() else ()
    if mended:                                  # its scene was changed after the render: before anybody looks at that film
        v.add("stale", "VP18 render", final, *mended)
    owed = OUT.owed_by(pdir, ph, v.root)        # older versions were sent back: this one says what became of each of those words
    accept = (f"python3 src/prod/accept.py piece {cid} --by producer"
              + (' --mended "' + "; ".join(f"{n}: " * (len(owed) > 1) + "<what is seen now, at which second>" for n in range(1, len(owed) + 1)) + '"' if owed else ""))
    unseen = RV.owed(pdir, ph, v.root) if final.is_file() and R.state(pdir / "report.md", VP["piece"], v.root) != "pass" else None
    late = OUT.said_after(owed, pdir, ph)
    if late and not mended:                     # nobody has worked on it since they were said: the mend comes before the look and the acceptance
        v.add("revise", "VP24b polish", final, f"this film was all made before {OUT.in_words(late)}",
              f"what it does not have right yet is mended first, each thing by the function that owns it ({doc}c), then python3 src/prod/closing.py {cid}. When it has all of it right "
              "already, " + (f"the film review comes next all the same: {RV.turn(pdir, ph, v.root)}" if unseen and ph.get("review") else f"its acceptance says so: {accept}"))
        return
    if unseen and ph.get("review"):             # the finished film is looked at before anybody accepts it (review-recipe.md)
        page = pdir / "review.md"
        v.add("made" if page.is_file() else "missing", "VP24a review_film", page, unseen, RV.turn(pdir, ph, v.root))
        if page.is_file():                      # the page is there, the look is still owed: before the piece is accepted
            v.owe("VP24a review_film", RV.turn(pdir, ph, v.root))
    elif unseen:                                # an older piece whose hero was drawn in a new view: the producer looks at him large, first
        v.add("missing", "VP24 screening", pdir / "checks" / "screening.json", unseen, f"python3 src/prod/screening.py {cid}")
    v.by_record("VP23 report_piece", pdir / "report.md", VP["piece"],
                (f"{animators} of {cid}: animate; then one run for the whole video: render, sound, finish, "
                 f"check, report ({doc}b)") if parts else
                f"{animators} of {cid}: animate, render, sound, finish, check, report ({doc}b)",
                f"look at {v.rel(pdir / 'checks' / 'final.jpg')}; then {accept}",
                note=f'piece status "{status}"' + (f"; it answers: {OUT.in_words(owed)}" if owed else ""))


def output_row(v, season_id):
    """The last row, the other end of the order: the finished films, in the one folder another project reads."""
    said = OUT.state(season_id, v.root)
    if said:                                                # (nothing is finished yet: no row)
        todo = f"python3 src/output.py {season_id}"
        v.add(said[0], "the output", OUT.page_of(season_id, v.root), said[1], f"put it right, then {todo}" if said[0] == "revise" else todo)


def episode_pages(v, season_id, script, scope, doc):
    """The staging page of each episode that is broken down (VP3, a format whose rules say "episode_staging"). An episode whose
    storyboard passed without one keeps its staging: it was made before the format had the page (accept.pre_production_open)."""
    for no in sorted(script["episodes"]):
        page, v.at = P.staging_page(season_id, v.root, no), no
        if isinstance(scope, list) and no not in scope or not page.is_file() and P.once_approved(season_id, no, v.root):
            continue
        if all_finished(OUT.films_of(page.parent, v.root)):              # nothing is asked of it now (done_rows)
            if page.is_file():
                v.add("approved" if R.state(page, VP["staging"], v.root) == "pass" else "made", "VP3 stage_season", page, f"episode {no}: its film is finished")
            continue
        said = SG.owed(season_id, no, v.root) if page.is_file() else ""
        if said:
            v.add("stale" if "was made from script revision" in said else "revise", "VP3 stage_season", page, said, f"resume the director with it ({doc}a)")
        else:
            v.by_record("VP3 stage_season", page, VP["staging"], f"start (or resume) the director: the staging page of episode {no} ({doc}a)",
                        f"read it; then python3 src/prod/accept.py staging {page.parent.name} --by producer", note=f"episode {no}")
    v.at = None


def all_finished(there):
    """True when every film of an episode is finished (there: outputlib.films_of): none is being made, sent back or only said to be finished. A new
    version that is opened after it is being made: then everything is asked again."""
    return bool(there) and all(at["out"] and not (at["work"] or at["back"] or at["typed"]) for at in there.values())


def done_rows(v, there, script):
    """The rows of an episode whose films are finished: the storyboard and each film, and one word when the script has moved on
    since (a new row of the cast, a word of the show). A new version starts from the script as it is then."""
    no, seen = v.at, set()
    for pdir, h in sorted((at["out"] for at in there.values()), key=lambda q: OUT.number_of(q[0])):
        sb = pdir.parent / f"{h.get('storyboard')}.md"
        if sb.is_file() and sb not in seen:
            seen.add(sb)
            was = (P.read_header(sb)[0] or {}).get("script_revision")
            moved = SL.changed_since(script, was, no) if was else []
            news = "; ".join(f"revision {r['Revision'].strip()} changed {r['Episodes'].strip()}" for r in script["revisions"] if r["Revision"].strip() in moved)
            held = R.state(sb, VP["storyboard"], v.root) == "pass"          # (verdict_of asks for the script's letter too)
            v.add("approved" if held else "made", "VP10 storyboard", sb,
                  "; ".join(x for x in ("" if held else "changed after its approval", f"the script has moved on since ({news})" if news else "",
                                        "nothing is asked of it until a new version of the film is opened" if news or not held else "") if x))
        ok = h.get("status") == "approved"
        v.add("approved" if ok else "made", "VP24 accept_piece", pdir / "piece.md", f'status "{h.get("status")}"' + ("" if ok else ": finished; no word of the owner yet"))


def lot_and_script(season, lot):
    """What a newer revision of the script asks of a lot, passed or open: what it changed of the things the lot builds, while no newer
    lot and no look of the producer answers it."""
    said = BD.since(season.sid, lot, season.root, season=season)
    return said[1] if said and said[0] else ""


def open_fixes(season_id, root):
    """The films whose fix is owed to the owner, until a version that answers it is finished: [text]."""
    out = []
    for _, ep_dir in P.episode_dirs(season_id, root):
        for at in OUT.films_of(ep_dir, root).values():
            for film, h in {w["film"]: w["header"] for w in at["back"] if w["who"] == "the owner"}.items():
                out.append(f"the owner's FIX of {film.name} is open (round {(h.get('owner') or {}).get('rounds')}, VP26; plan/production/video-production.md §5c)"
                           + (f": {at['work'][0].name}, which is being made, mends it" if at["work"] else ""))
    return out


def answered(answer, root):
    """(True when a request's "answer" settles it, what it still waits for). It names one page or several (a list, or their paths
    in one text), and every one of them has to be there; or the letter of the script's new revision; or "dropped: <why>". Any other
    words say what the request waits for."""
    text = ", ".join(str(a).strip() for a in answer) if isinstance(answer, list) else str(answer or "").strip()
    if re.match(r"(?:script )?(?:revision )?[A-Z](?:$|[ .,(])|dropped: *\S", text) or text and (root / text).is_file():
        return True, ""
    pages = re.findall(r"[\w./-]+\.md\b", text)
    if not pages or re.sub(r"[\w./-]+\.md\b|\band\b|[\s,;+&`]", "", text):
        return False, text
    lost = [p for p in pages if not (root / p).is_file()]
    return not lost, f"not there yet: {', '.join(lost)}" if lost else ""


def requests_rows(v, cdir):
    """VP28, VP29: the requests of the season that have no answer yet. An answer is a build order, or several (their paths), or
    the script's new revision: the lock writes the request it answers into the script (lockscript.py --request), or its letter
    stands in the request."""
    locked = SL.script_path(cdir.name, v.root)
    locked = locked.read_text(encoding="utf-8") if locked else ""
    for f in sorted((cdir / "requests").glob("*-r*.md")) if (cdir / "requests").is_dir() else []:
        if re.search(rf"\(request: `[^`]*requests/{re.escape(f.name)}`\)", locked):
            continue
        h, problem = P.read_header(f)
        settled, answer = answered((h or {}).get("answer"), v.root)
        if settled and not problem:
            continue
        script = f.name.startswith("script-")
        function = "VP28 request_script_revision" if script else "VP29 request_kit_change"
        if problem or answer:
            v.add("revise" if problem else "waits", function, f, problem or answer,
                  "put its header right (plan/production/request-template.md)" if problem else None)
            continue
        v.add("missing", function, f, "no answer yet",
              f"the Story writer's next revision (plan/story/story-writer.md §5c); lockscript.py --request {v.rel(f)} writes the answer" if script else
              "a build order answers it (plan/production/video-production.md §5d; a drawing the owner turned down is a new lot with its "
              "\"views\"); its path is the request's \"answer\" (several orders: a list of their paths). No lot of this season mends it any more: the "
              "\"answer\" says so in words (waits for the next season's build), and the next season's view names it")
    if not (cdir / "breakdown.md").is_file():
        return
    code, _, own = cdir.name.partition("-s")                                   # what an earlier season asked of the kit and no order has answered: this
    for f in sorted(cdir.parent.glob(f"{code}-s*/requests/kit-r*.md")):        # season's build would meet the same fault again
        no = f.parents[1].name.partition("-s")[2]
        if no.isdigit() and own.isdigit() and int(no) < int(own) and not answered((P.read_header(f)[0] or {}).get("answer"), v.root)[0]:
            v.add("waits", "VP29 request_kit_change", f, f"asked for by season {f.parents[1].name}, and no order has answered it: this season's build does (VP4), or its "
                                                  '"answer" says "dropped: <why>"')


def stills_row(v, build, lot, order, others=()):
    """A lot whose order lists new views of a character stops at the stills: they are drawn, looked at large and passed before
    any move is built on them (plan/production/hero-drawing.md)."""
    f, owed = build / f"hero-{lot}.json", HC.not_seen(build, lot)
    if not f.is_file():
        v.add("missing", "VP5 draw the stills", f, "new views of " + "; of ".join(f"{who}: {', '.join(names)}" for who, names in HC.by_whom(HC.order_views(build, lot), others)),
              f"start a builder with {v.rel(order)}: the read-back first, then the stills (plan/production/hero-drawing.md); no move yet")
    elif any(t.startswith("the hero check has") for t in owed):              # not whole, or in pieces: nothing to look at yet
        v.add("revise", "VP5 draw the stills", f, owed[0],
              f"resume the builder: python3 src/prod/herocheck.py {build.parent.name} {lot} names each fault (0 errors before anybody looks)")
    elif owed:
        story = all(HC.DIRECTOR in t for t in owed)                           # well drawn: what is left is the director's question
        v.add("revise" if any("says revise" in t for t in owed) else "missing", "VP8 on_model", f, "; ".join(owed),
              f"begin the look: python3 src/prod/herocheck.py {build.parent.name} {lot} --look --by {'director' if story else 'reviewer'} (it sets the large pictures aside); "
              + ("the director's: does each view read in the story (plan/production/hero-drawing.md §6)" if story else
                 "the film reviewer's, on model (plan/production/hero-drawing.md §5), then the director's (§6)") + "; recorded with --seen pass|revise --views … --note \"…\"")
    else:
        v.add("approved", "VP8 on_model", f)
        ask = HC.owners_yes(build.parent.name, lot, v.root)                   # the one place before the first film where production waits for the owner
        if ask and not BD.passed(build, lot, v.root):
            v.add("missing", "VP8 owners_yes", f, "a new character: the owner has not said yes to him, or nobody has written it down", ask)


def needs_row(v, sb):
    """VP11a: a storyboard's needs list: there, whole and answered, or what it lacks."""
    f, (bad, counts) = ND.file_of(sb), ND.read(sb)
    said = f"{sum(counts.values())} needs, {counts['near'] + counts['missing']} gaps"
    make = (f"write it yourself: every shot drawn roughly with the kit, one row for each thing it asks for (plan/production/storyboard-long.md §7b); "
            f"then python3 src/prod/needs.py {sb.name[:-3]}")
    v.add("made" if not bad else "missing" if not f.is_file() else "revise", "VP11a list_needs", f,
          said + (", each answered" if not bad else f"; {len(bad)} findings, the first: {bad[0][1]} {bad[0][2]}") if f.is_file() else "",
          f"python3 src/prod/needs.py {sb.name[:-3]}: answer what it names" if f.is_file() else make)


def limits_row(v, report, command):
    """A report that names a tool limit which is not in the register yet: logging it is owed before the approval."""
    if not Path(report).is_file():
        return
    try:
        new = TL.unlogged(report, v.root)
    except ValueError as e:
        v.add("revise", "VP30 log_tool_limit", report, str(e), 'the report\'s "Tool limits" table in the template\'s form (its maker or builder)')
        return
    if new:
        v.add("missing", "VP30 log_tool_limit", TL.register_path(v.root), f"{len(new)} tool limits of {v.rel(report)} are not logged", command)


def main(argv=None, root=P.ROOT):
    args = sys.argv[1:] if argv is None else list(argv)
    as_json = "--json" in args
    args = [a for a in args if a != "--json"]
    if len(args) != 1 or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args and args[0] in ("-h", "--help") else 2
    target, root = args[0], Path(root)
    why = PL.guard_id(root, target)                      # one series, one project
    if why:
        print(f"ERROR project {target} {why}")
        print(json.dumps({"errors": 1}))
        return 1
    season = KL.season_of(target) if KL else None        # an episode, a storyboard, a video: what is next is the season's to say
    if season and season != target and not (root / "components" / "stories" / target).is_dir():
        if not as_json:
            print(f"INFO pipeline {target}: the view of its season, {season}")
        target = season
    v = View(root)
    extra = {}
    if (root / "components" / "stories" / target).is_dir() or O.STORY_ID.match(target):          # (a new story has no folder yet: its brief makes it)
        kind = "story"
        extra = story_view(v, target)
    else:
        kind = "season"
        script = season_story_view(v, target)
        if script is not None:
            production_view(v, target, script)
        elif not v.rows:
            print(f"ERROR pipeline {target} not a story plan (components/stories/{target}/) and not a season of one")
            print(json.dumps({"errors": 1}))
            return 1
    states = {}
    for state, function, path, note in v.rows:
        states[state] = states.get(state, 0) + 1
        if not as_json:
            print(f"{state:<9}{function:<24}{path}" + (f"   [{note}]" if note else ""))
    if not as_json:
        if extra.get("seasons"):
            print("seasons: " + ", ".join(extra["seasons"]) + "   (python3 src/pipeline.py <season_id>)")
        print("next: " + (f"{v.next[0]}: {v.next[1]}" if v.next else (v.hint or after_the_makers(v.rows))))
        if v.next and not v.next[0].startswith("VP26"):
            for line in v.also:
                print("also: " + line)
    print(json.dumps({"errors": 0, "id": target, "kind": kind, "next": v.next[0] if v.next else None, "states": states, **extra}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
