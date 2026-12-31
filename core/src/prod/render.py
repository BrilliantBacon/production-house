#!/usr/bin/env python3
"""render.py: the one door to the engine, for a person or an agent (it finds the engine and the machine by itself).

usage: python3 src/prod/render.py --piece=<content_id> --sheet=0.5,1,1.5 --cols=4 --w=270 --out=keys.jpg
       python3 src/prod/render.py --piece=<content_id> --frames --workers=4
       python3 src/prod/render.py --brand=<code> --loop=<name> --sheet=0,1 --out=<file>
       python3 src/prod/render.py --brand=<code> --eval='<words of the kit>'      (a value of the kit as JSON: a helper's times)
       python3 src/prod/render.py --desk=<season_id>/<lot> --brand=<code> --loop=<name> --sheet=0,1 --out=<file>
                                                                  (the kit with that lot's desk laid over it: desk.py)
       python3 src/prod/render.py --check-machine [--brand=<id>]  (is everything here that the engine needs? It draws
                                                                   one frame of that brand's kit, or of the first kit)
       python3 src/prod/render.py --left-open                     (did a render leave its browser open? It is closed, and its
                                                                   temporary files go. Every render closes its own by itself;
                                                                   this makes sure, at the end of a day's work)
       python3 src/prod/render.py --path=<file>                   (that file's path as the owner opens it on this computer)

Every flag goes to the engine of the season as it is: for the 2D engine, the list is at the top of
src/anim/render.mjs. The lines come out as the engine writes them; the exit code is the engine's.
A film (--frames) is drawn from a copy of the kit and of the film's own files made when it starts, in the computer's temp
folder, gone when the program ends: other lots may hand in while it runs, the next mend may be typed, and nothing of it comes
into it. What drew it is written down (renderrec.py). After a change the same command draws only
the pictures that look otherwise now (src/anim/src/prints.js); --whole draws all of them.
Run it from anywhere. Where a picture lands: with --piece, a bare --out name goes into the piece's checks/; every other
--out that is not a whole path is counted from the folder you stand in.
"""
import sys

sys.dont_write_bytecode = True

import contextlib                        # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import renderlib                         # noqa: E402

FILM, PICTURES = {"--frames", "--encode", "--clip"}, {"--sheet", "--strip", "--stills", "--png"}
WHOLE_PATH = re.compile(r"^(?:/|[A-Za-z]:|\\\\)")      # as any system writes one


def out_path(arg, piece=True):
    """--out as the engine reads it. An --out that is not a whole path is counted from the folder the caller stands in: the
    engine would count it from its own folder and write beside the programs. One exception: with a piece, a bare name (no
    folder in it) is left as it is, and the engine puts it into the piece's checks/."""
    to = arg[6:] if arg.startswith("--out=") else ""
    bare = piece and not re.search(r"[\\/]", to)
    if to and not bare and not WHOLE_PATH.match(to):
        arg = "--out=" + str(Path.cwd() / to)
    return "--out=" + renderlib.there(arg[6:]) if arg.startswith("--out=/") else arg


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 2
    asked = next((x.split("=", 1)[1] for x in args if x.startswith("--path=")), None)
    if asked is not None:
        print(renderlib.there(Path(asked).resolve()))
        return 0
    if "--left-open" in args:
        ok, said = renderlib.left_open()
        print(f"{'OK' if ok else 'ERROR'} browsers of renders: {said}")
        print(json.dumps({"errors": 0 if ok else 1}))
        return 0 if ok else 1
    if "--check-machine" in args:
        rows = renderlib.check_machine(next((x.split("=", 1)[1] for x in args if x.startswith("--brand=")), None))
        for ok, what, said in rows:
            print(f"{'OK' if ok else 'ERROR'} machine {what}: {said}")
        bad = sum(1 for r in rows if not r[0])
        print(json.dumps({"errors": bad}))
        return 1 if bad else 0
    piece = any(a.startswith("--piece=") for a in args)       # with a piece, a bare --out name goes into its checks/
    seat = next((a.split("=", 1)[1] for a in args if a.startswith("--desk=")), None)
    if seat is not None:
        import desk
        import kitlib
        args, draws = [a for a in args if not a.startswith("--desk=")], {a.split("=", 1)[0] for a in args}
        try:
            if draws & FILM:
                raise desk.Stop("a film is drawn by the kit, never from a desk")
            if draws & PICTURES and "--out" not in draws:
                raise desk.Stop("--out says where the picture goes: a desk has no folder of its own for it")
            desk.sit(seat)
        except kitlib.KitError as e:
            print(f"ERROR desk {e}")
            return 1
        piece = False                                         # a bare name is counted from the caller's folder: the desk's copy of the piece is gone in a moment
    video, before = piece and "--frames" in args, None
    if video:
        try:
            args, before = from_a_copy(args)
        except (renderlib.K.KitError, OSError) as e:
            print(f"ERROR render - the film was not started: {e}")
            return 1
    with renderlib.film(piece_of(args).name) if video else contextlib.nullcontext():
        code = renderlib.run_render([out_path(a, piece) for a in args], timeout=None, live=True)[0]
    if code == 0 and video:
        note_render(args, before)
    return code


def piece_of(args):
    import prodlib as P
    name = next(a.split("=", 1)[1] for a in args if a.startswith("--piece="))
    return Path(name) if Path(name).is_dir() else P.id_path(name)


def from_a_copy(args):
    """(the flags, the scene and the kit that will draw it: renderrec.now, with "scripts": the copy) of a film: from here on this
    program draws from a copy of the kit as it is now (desk.bench) and of the piece's own files (scene.js, its parts, the moments).
    The piece is the real one, by its whole path: there the frames go."""
    import desk
    import kitlib as K
    import renderrec as RR
    pdir = piece_of(args)
    if pdir is None or not (pdir / "piece.md").is_file():
        raise K.KitError(f"there is no piece {next(a for a in args if a.startswith('--piece='))[8:]} (its folder with its piece.md)")
    pdir = pdir.resolve()
    K.DESK = desk.bench(K.of_season(pdir.name), pdir / "no desk")               # nothing is laid over the kit's files
    renderlib.ANIM = K.DESK / "src/anim"
    scripts = K.DESK / "piece" / pdir.name
    scripts.mkdir(parents=True)
    for f in [f for f in pdir.iterdir() if f.is_file()]:                        # (copies: the bench has only second names of the same files)
        shutil.copyfile(f, scripts / f.name)
    before = {**RR.now(scripts), "scripts": scripts}
    print(f"NOTE render: drawn from a copy of the kit as it is now ({before['rig_sha1']}) and of the film's own files: what is changed meanwhile does not come into it", flush=True)
    return [f"--piece={pdir}" if a.startswith("--piece=") else a for a in args] + [f"--scripts=piece/{pdir.name}"], before


def note_render(args, before):
    """The frames of a video are made: write down which scene and which kit drew them, and how its beats look (renderrec.py).
    Never fails a render: without the record `accept.py piece` refuses the video and says so."""
    import blocking as BL
    import prodlib as P
    import renderrec as RR
    val = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in args if "=" in a}
    try:
        pdir = piece_of(args)
        a, _, b = val.get("--range", "").partition(":")
        sb, problem = BL.storyboard_of(pdir)
        beats = [] if problem else BL.beat_times(sb)
        rec = RR.note(pdir, (float(a), float(b)) if b else None, beats, before=before)
        last = rec["renders"][-1]
        print(f"NOTED render {P.rel(pdir / 'checks' / RR.RECORD)}: scene {last['scene_sha1']}, kit {last['rig_sha1']}")
        if RR.now(pdir)["scene_sha1"] != last["scene_sha1"]:
            print("NOTE render: a file of the film was changed while it was drawn. These are the pictures of the film as it was at the "
                  "start; the same command draws what looks otherwise now")
    except Exception as e:                                    # a note that cannot be written is said, and the frames stand
        print(f"WARN render - the render's record was not written ({type(e).__name__}: {e})")


if __name__ == "__main__":
    sys.exit(main())
