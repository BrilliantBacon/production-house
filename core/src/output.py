#!/usr/bin/env python3
"""output.py: the output of a season: output/<season_id>/, what any other project takes from this house (the main program's last job;
plan/production/producer.md §8; the rules: src/common/outputlib.py).

usage: python3 src/output.py <season_id>            write the folder as the owner's word stands now
       python3 src/output.py <season_id> --check    write nothing: every file there against its source, by its hash

In the folder: script.md (the movie script as it was locked), <episode_id>.mp4 (the newest version with the owner's OK),
<episode_id>-cover.jpg, and facts.md (title, length, language, what made it, the owner's OK: for a person and for a program).

Who runs it: nobody has to. The owner's OK writes it (python3 src/prod/accept.py owner <content_id> OK); this command is for what the season's
view names (python3 src/pipeline.py <season_id>, the row "the output"), and for a look at it. Only what the owner passed goes in.
Output: 'WROTE|KEPT|OUT|NOTE …' lines or 'ERROR output …'; the last line is JSON {"errors": n, "films": n, "folder": …}; exit 1 on an error.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent / "common"))
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import projectlib as PL                  # noqa: E402


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("season_id")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    root = Path(root)
    why = PL.guard_id(root, a.season_id) or (None if (root / "content" / a.season_id).is_dir() else f"no season content/{a.season_id}/ in this project")
    if why:
        print(f"ERROR output {a.season_id} - {why}")
        print(json.dumps({"errors": 1}))
        return 1
    where = f"{OUT.FOLDER}/{a.season_id}/"
    if a.check:
        bad = OUT.check(a.season_id, root)
        for b in bad:
            print(f"ERROR output {a.season_id} - {b}")
        films = (OUT.read(a.season_id, root) or {}).get("films") or []
        n, blind = len(films), sum(bool((f.get("ok") or {}).get("unseen")) for f in films)
        if not bad:
            print(f"OK output {where} {P.plural(n, 'film')}, each the file the owner {'saw' if not blind else f'said OK to; {blind} not watched by the owner yet'}" if n else f"OK output {a.season_id}: no film has the owner's OK yet")
        print(json.dumps({"errors": len(bad), "films": n, "folder": where}))
        return 1 if bad else 0
    try:
        got = OUT.fill(a.season_id, root)
    except (OUT.OutputError, OSError) as e:
        print(f"ERROR output {a.season_id} - {e}")
        print(json.dumps({"errors": 1, "folder": where}))
        return 1
    for word, key in (("WROTE", "wrote"), ("KEPT", "kept"), ("OUT", "took_out")):
        for name in got[key]:
            print(f"{word} {where}{name}")
    for told in got["told"]:
        print(f"NOTE {told}")
    if not got["films"]:
        print(f"no film of {a.season_id} has the owner's OK" + ("" if OUT.page_of(a.season_id, root).is_file() else ": there is no output yet"))
    print(json.dumps({"errors": 0, "films": got["films"], "folder": where}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
