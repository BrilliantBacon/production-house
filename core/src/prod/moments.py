#!/usr/bin/env python3
"""moments.py: one clock for the picture and the sound (functions VP10, VP14, VP17, VP19; plan/production/storyboard-long.md §7a).

usage: python3 src/prod/moments.py <content_id | piece folder>

Why: a second that is typed again by hand in the kit, the scene or the sound is wrong the day the storyboard moves. A studio
has one exposure sheet: the animator and the sound editor read the same frame numbers from it.

The storyboard's section "The moments" (optional) names every second that more than one page needs, once:

    | Moment | Seconds | What happens |
    |---|---|---|
    | kettle | 2.4, 9.6 | the kettle boils (beats 1 and 4) |
    | door.shut | 141.3 | the door falls shut (beat 41) |

This program writes it into the piece folder, for the two readers:
- moments.js: `const MOMENTS = {…}`, loaded before every part of the scene: `MOMENTS.kettle[0]`, `MOMENTS.door.shut`;
  a kit's helper takes the episode's moments as an argument and holds no second of an episode itself;
- moments.json: the soundtrack reads it: `from sfxlib import piece_moments`, then `M = piece_moments(__file__)`.
Nobody edits the two files: newpiece.py writes them, and blocking.py writes them again when the table changed.
Then it lists every moment that a part of the scene or the sound still types by hand ("COPY …"): a copy goes wrong the
day the storyboard moves. A copy is a warning, not an error: two things may happen at the same second by chance.

Output: 'MADE|COPY|ERROR moments …' lines, then JSON: {"errors": n, "moments": n, "copies": n}.
"""
import sys

sys.dont_write_bytecode = True

import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import prodlib as P                      # noqa: E402

HEAD = "// moments.js: written by src/prod/moments.py from the storyboard's table \"The moments\"; nobody edits it.\n"


def flat(moments):
    """[(name, second)] of every second in the table."""
    out = []

    def walk(name, v):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(f"{name}.{k}" if name else k, x)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(f"{name}[{i}]", x)
        else:
            out.append((name, v))
    walk("", moments)
    return out


def refresh(pdir, sb_path):
    """Write the two files when the storyboard's table says something else than they do, and let the scene file load them
    (a piece that was opened before the storyboard had the table). Returns the lines to print."""
    pdir = Path(pdir)
    got, bad = P.moments_of(sb_path)
    if not got:                                      # no table; or one that does not read: said, never taken for none
        return [f"WARN moments - {msg}: the two files stay as they were" for msg in bad]
    lines, data = [], json.dumps(got)
    for name, text in ((P.MOMENTS_JS, f"{HEAD}const MOMENTS = {data};\n"), (P.MOMENTS_JSON, data + "\n")):
        f = pdir / name
        if not f.is_file() or f.read_text(encoding="utf-8") != text:
            f.write_text(text, encoding="utf-8")
            lines.append(f"MADE moments {name}: {len(flat(got))} seconds of {Path(sb_path).name[:-3]}")
    scene, sb_id = pdir / "scene.js", Path(sb_path).name[:-3]
    parts = [P.SEGMENT_FILE.format(n=g["n"]) for g in P.segments_of(sb_path)]
    if parts and scene.is_file() and scene.read_text(encoding="utf-8") == P.loader_text(pdir.name, sb_id, parts):
        scene.write_text(P.loader_text(pdir.name, sb_id, P.loader_names(sb_path)), encoding="utf-8")
        lines.append("MADE moments scene.js loads them first")
    return lines


def copies(pdir, sb_path, only=None):
    """[(file, line number, the number as typed, the moment's name)]: seconds of the table that a part of the scene or the
    sound script types by hand. only: the one file to read."""
    names = {}
    for name, v in flat(P.moments_of(sb_path)[0]):
        names.setdefault(round(v, 2), name)
    out = []
    files = [*P.scene_parts(pdir), *(f for f in [Path(pdir) / "sound.py"] if f.is_file())]
    for f in files:
        if only and f.name != only:
            continue
        mark = "#" if f.suffix == ".py" else "//"
        inside = False                                     # a doc text or a block comment types no second of the picture
        for no, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            fence = line.count('"""') if f.suffix == ".py" else 0
            if inside or fence:
                inside = inside ^ (fence % 2 == 1)
                continue
            for m in re.finditer(r"(?<![\w.])\d+\.\d+(?![\w.])", line.split(mark)[0]):
                if round(float(m.group(0)), 2) in names:
                    out.append((f.name, no, m.group(0), names[round(float(m.group(0)), 2)]))
    return out


def main(argv=None, root=P.ROOT):
    args = sys.argv[1:] if argv is None else list(argv)
    if len(args) != 1 or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args and args[0] in ("-h", "--help") else 2
    from cuecheck import storyboard_of
    pdir = Path(args[0]) if Path(args[0]).is_dir() else P.id_path(args[0], root)
    sb, problem = storyboard_of(pdir, root)
    got, bad = ({}, [problem]) if problem else P.moments_of(sb, ((P.read_header(sb)[0] or {}).get("duration_s")))
    for msg in bad:
        print(f"ERROR moments - {msg}")
    if bad:
        print(json.dumps({"errors": len(bad), "moments": 0, "copies": 0}))
        return 1
    for line in refresh(pdir, sb):
        print(line)
    found = copies(pdir, sb)
    for f, no, typed, name in found:
        print(f"COPY moments {f}:{no} types {typed}: it is {name} of the storyboard; read it from the table")
    print(json.dumps({"errors": 0, "moments": len(flat(got)), "copies": len(found)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
