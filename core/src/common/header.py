#!/usr/bin/env python3
"""Read the machine parts of our Markdown files.

Every component and content file is Markdown. Its first fenced block marked ```json is
the header for tools. A storyboard also has one pipe table (the Timing sheet, or Panels
for photos) that people and tools read alike.

Usage:
    python3 src/common/header.py <file.md>                  # print the JSON header
    python3 src/common/header.py <file.md> "Timing sheet"   # print the table rows as JSON
"""
import json
import re
import sys

# \r? : a file saved with Windows line ends (CRLF) still has a header.
HEADER_RE = re.compile(r"^```json[ \t]*\r?\n(.*?)\r?\n```", re.S | re.M)

# brand + series + episode + format + storyboard or piece version.
# Never assume a fixed digit width. [0-9], not \d: \d also matches the digits of other scripts.
ID_RE = re.compile(
    r"^(?P<series>(?P<brand>[a-z]{2,4})-s[0-9]+)e(?P<ep>[0-9]+)-(?P<format>short|long|photo)"
    r"-(?:sb(?P<sb>[0-9]+)|v(?P<v>[0-9]+))$"
)

# a |---|---| line under a table's head row (colons allowed for alignment)
_SEP_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")


def header(path):
    """The first ```json block of a Markdown file, as a dict (None if missing)."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = HEADER_RE.search(text)
    return json.loads(m.group(1)) if m else None


def _cells(line, n=None):
    """The cells of a table's row. n: how many its head row has. A row that has another number is read once more with every '|'
    inside a code word (`a | b`), and every '\\|', taken as text: a list of values is written so."""
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if n is None or len(cells) == n:
        return cells
    text = re.sub(r"`[^`]*`", lambda m: m.group().replace("|", "\0"), line.replace("\\|", "\0"))
    again = [c.strip().replace("\0", "|") for c in text.strip().strip("|").split("|")]
    return again if len(again) == n else cells


# The number before a heading's name, whatever its form: "4.", "4.1", "4a.", "4.1b", "5b-1.", "4)", "(4)", "4 –", "§4". A
# date ("YYYY-MM-DD …"), a size ("16:9 …") and a name ("3D …") are none. The one place where this is written: both
# readers of a page (table here, section in prodlib.py) take a heading's name through heading_name.
_LETTER = r"(?:[a-z]|[A-Z](?=[.)]))"
NUMBER_RE = re.compile(rf"^(?:§\s*)?\(?[0-9]+(?:{_LETTER}(?:-[0-9]+)?)?(?:\.[0-9]+{_LETTER}?)*[.):]*(?:\s+[–—-])?\s+")


def heading_name(text):
    """'4a. The moments' -> 'the moments': the text of a heading without the number before it, in small letters."""
    return NUMBER_RE.sub("", text.strip()).strip().lower()


def _title(line):
    """'## 4. Timing sheet' -> 'timing sheet' (the heading text without its number)."""
    return heading_name(re.sub(r"^#+\s*", "", line).strip().rstrip("#"))


def _heading_index(lines, heading, strict):
    fence = None
    for k, l in enumerate(lines):
        s = l.strip()
        if strict and fence:
            if s.startswith(fence):
                fence = None
            continue
        if strict and (s.startswith("```") or s.startswith("~~~")):
            fence = s[:3]
            continue
        if l.startswith("#") and (_title(l) == heading.lower() if strict else heading in l):
            return k
    return None


def table(path, heading, strict=False):
    """Rows of the first pipe table under the '#… <heading> …' line, as dicts.

    Raises ValueError if the heading or the table is missing.
    strict=True: the heading's text (without a leading '4.') must BE `heading` (any case), fenced
    blocks are skipped, and ValueError is also raised when another heading comes before the table,
    when the |---| line is missing, or when a row has more or fewer cells than the head row (for
    example a '|' inside a cell; inside a code word it is text).
    """
    with open(path, encoding="utf-8") as f:
        lines = f.read().replace("\r\n", "\n").split("\n")
    i = _heading_index(lines, heading, strict)
    if i is None:
        what = "titled" if strict else "containing"
        raise ValueError(f"{path}: no heading {what} {heading!r}")
    rows = []
    for l in lines[i + 1:]:
        if l.startswith("|"):
            rows.append(l)
        elif rows:
            break
        elif strict and l.startswith("#"):
            break
    if len(rows) < 2:
        raise ValueError(f"{path}: no table under {heading!r}")
    n = len(_cells(rows[0]))
    if strict:
        if not _SEP_RE.match(rows[1].strip()):
            raise ValueError(f"{path}: the table under {heading!r} has no |---| line under its head row")
        for r in rows[2:]:
            c = _cells(r, n)
            if len(c) != n:
                raise ValueError(f"{path}: a row of the table under {heading!r} has {len(c)} cells, "
                                 f"not {n} (a '|' inside a cell?): {r.strip()}")
    head, body = _cells(rows[0]), [_cells(r, n) for r in rows[2:]]     # rows[1] is the |---| line
    return [dict(zip(head, r)) for r in body]


def parse_id(content_or_storyboard_id):
    """Split a storyboard or content-piece ID into its parts (None if it doesn't match)."""
    m = ID_RE.match(content_or_storyboard_id)
    return m.groupdict() if m else None


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        print(__doc__)
    elif len(sys.argv) == 2:
        print(json.dumps(header(sys.argv[1]), ensure_ascii=False, indent=2))
    elif len(sys.argv) == 3:
        print(json.dumps(table(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=2))
    else:
        sys.exit(__doc__)
