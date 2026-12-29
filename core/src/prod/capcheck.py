#!/usr/bin/env python3
"""capcheck.py: measure the cap height of every Latin caption style a captions file uses (maker check M6:
plan/production/maker-checklist.md §5).

usage: python3 src/prod/capcheck.py <captions.ass> <format_id> [--kit <kit_id>]

Who runs it: the maker, on the piece's captions.ass (photo: each captions-pNN.ass).
For every Latin style used (an event's Style, or a {\\r<style>} inside a text), it renders "HHHH" with
{\\bord0\\shad0\\1c&HFFFFFF&} on a black frame of the format's canvas with libass and the kit's fonts, and
counts the lit rows (the M6 command). The hook style must reach the format's text_min_cap_px.hook, the other
styles text_min_cap_px.other. The kit is that of the piece the file is in; else the kit of the file's "Brand: <id>" line (or --kit).
A style whose font need not have these capitals (the second language's, when the kit card names its letters; one whose encoding is
that of other letters, Greek or Hebrew for example) is listed as a WARN, to check by eye on a full-resolution crop.
Prints one line per style (OK or ERROR), then the JSON {style: cap_px}. Exit code 1 if a style fails.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
import tempfile                          # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402

PROBE = r"{\bord0\shad0\1c&HFFFFFF&}HHHH"     # the M6 command's test text
LIT = 128                                     # a row is lit when its brightest pixel is above this
BAD_FILTER_CHARS = set(":,;'[]\\")
# An ASS style's "Encoding" (the numbers of Windows) that has the Latin capitals: Western, the default, any, Mac, Turkish, Vietnamese, Baltic,
# Middle European, the system's own. Every other one is of other letters (161 Greek, 177 Hebrew, 204 Russian …).
LATIN_ENCODINGS = ("", "0", "1", "-1", "77", "162", "163", "186", "238", "255")


def parse_ass(text):
    """(script_info lines, styles {name: fields}, events [(style, text)], head lines up to [Events])."""
    lines = text.replace("\r\n", "\n").split("\n")
    sec, style_fmt = None, None
    info, styles, events, head = [], {}, [], []
    for l in lines:
        s = l.strip()
        if s.startswith("[") and s.endswith("]"):
            sec = s.lower()
            if sec == "[events]":
                head.append(l)
                break
        head.append(l)
        if sec == "[script info]":
            info.append(s)
        elif sec in ("[v4+ styles]", "[v4 styles]"):
            if s.lower().startswith("format:"):
                style_fmt = [x.strip().lower() for x in s.split(":", 1)[1].split(",")]
            elif s.lower().startswith("style:") and style_fmt:
                vals = [x.strip() for x in s.split(":", 1)[1].split(",", len(style_fmt) - 1)]
                styles[vals[0]] = dict(zip(style_fmt, vals))
    in_events, ev_fmt = False, None
    for l in lines:
        s = l.strip()
        if s.lower() == "[events]":
            in_events = True
            continue
        if not in_events:
            continue
        if s.lower().startswith("format:"):
            ev_fmt = [x.strip().lower() for x in s.split(":", 1)[1].split(",")]
        elif s.lower().startswith("dialogue:") and ev_fmt:
            vals = [x.strip() for x in s.split(":", 1)[1].split(",", len(ev_fmt) - 1)]
            ev = dict(zip(ev_fmt, vals))
            events.append((ev.get("style", ""), ev.get("text", "")))
    return info, styles, events, head


def cap_px(head, style, w, h, fontsdir, tmp):
    f = Path(tmp) / f"cap_{re.sub(r'[^A-Za-z0-9_-]', '_', style)}.ass"
    f.write_text("\n".join(head) + "\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                 f"Dialogue: 0,0:00:00.00,0:00:01.00,{style},,0,0,0,,{PROBE}\n", encoding="utf-8")
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=black:s={w}x{h}:d=1",
                        "-vf", f"ass=filename={f}:fontsdir={fontsdir}", "-frames:v", "1", "-f", "rawvideo",
                        "-pix_fmt", "gray", "-"], capture_output=True)
    if r.returncode:
        return None, r.stderr.decode("utf-8", "replace").strip()
    b = r.stdout
    rows = [y for y in range(len(b) // w) if max(b[y * w:(y + 1) * w]) > LIT]
    return (rows[-1] - rows[0] + 1 if rows else 0), None


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="capcheck.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Measure the cap height of every Latin caption style used in an ASS file (maker check M6), and\n"
                    "check it against the format's text_min_cap_px. Who runs it: the maker.\n"
                    "Prints one OK or ERROR line per style, then the JSON {style: cap_px}.",
        epilog="example:\n  python3 src/prod/capcheck.py content/ab-s01/ab-s01e001/ab-s01e001-short-v1/captions.ass short")
    ap.add_argument("captions", help="the captions file (.ass)")
    ap.add_argument("format", help="the format id: short, long or photo")
    ap.add_argument("--kit", "--brand", dest="kit", help="the kit (or its brand), if the file is in no piece and has no 'Brand:' line")
    args = ap.parse_args(argv)
    rep = P.Report()
    path = Path(args.captions)
    if not path.is_file():
        P.die(rep, "file", "-", f"no file {path}")
    info, styles, events, head = parse_ass(path.read_text(encoding="utf-8-sig"))
    try:
        fmt, _ = P.load_component("format", args.format)
    except P.ComponentError as e:
        P.die(rep, "format", args.format, str(e))
    piece = path.resolve().parent.name if (path.resolve().parent / "piece.md").is_file() else None
    name = args.kit or next((l.split(":", 1)[1].strip() for l in info if l.lower().startswith("brand:")), None)
    if not name and not piece:
        P.die(rep, "kit", "-", f"{path.name} is in no piece and has no 'Brand: <id>' line: give --kit <kit_id>")
    try:
        kit = K.of_season(piece) if piece and not args.kit and K.season_of(piece) else K.find(name)
    except K.KitError as e:
        P.die(rep, "kit", name, str(e))
    fontsdir = (K.path(kit, "fonts") or P.ROOT / "no-fonts").resolve()
    if not fontsdir.is_dir():
        P.die(rep, "kit", kit["id"], f"no fonts folder {P.rel(fontsdir)} (the kit card's \"fonts\")")
    res = {}
    for l in info:
        m = re.match(r"^(playresx|playresy)\s*:\s*([0-9]+)$", l.lower())
        if m:
            res[m.group(1)] = int(m.group(2))
    w, h = fmt["canvas"]
    if [res.get("playresx"), res.get("playresy")] != [w, h]:
        P.die(rep, "file", "-", f"{path.name} has PlayRes {res.get('playresx')}x{res.get('playresy')}, but the "
                                f"{args.format} canvas is {w}x{h}: use the kit's style file for this format")
    used = []
    for st, text in events:
        for name in [st] + [n.strip() for blk in re.findall(r"\{([^}]*)\}", text) for n in re.findall(r"\\r([^\\]*)", blk)]:
            if name and name not in used:
                used.append(name)
    if not used:
        P.die(rep, "file", "-", f"{path.name} has no Dialogue events: nothing to measure")
    names = kit.get("caption_styles") or {}
    by_ass = {v: k for k, v in names.items()}
    mins = fmt.get("text_min_cap_px") or {}
    for p in [str(path.resolve().parent), str(fontsdir)]:
        if BAD_FILTER_CHARS & set(p):
            P.die(rep, "file", "-", f"the path has a character ffmpeg filters can't take: {p}")
    caps = {}
    with tempfile.TemporaryDirectory(prefix="capcheck-") as tmp:
        if BAD_FILTER_CHARS & set(tmp):
            P.die(rep, "file", "-", f"the temp folder has a character ffmpeg filters can't take: {tmp}")
        for st in used:
            if st not in styles:
                rep.error("M6", st, f"style {st} is used, but {path.name} has no 'Style: {st}' line")
                continue
            if by_ass.get(st) == "second" and kit.get("second_letters") or styles[st].get("encoding", "").strip() not in LATIN_ENCODINGS:
                rep.warn("M6", st, "a font that need not have Latin capitals: check this style by eye on a full-resolution crop")
                continue
            px, err = cap_px(head, st, w, h, fontsdir, tmp)
            if px is None:
                rep.error("M6", st, f"ffmpeg/libass failed: {err}")
                continue
            caps[st] = px
            kind = "hook" if by_ass.get(st) == "hook" else "other"
            need = mins.get(kind)
            if need is None:
                rep.warn("M6", st, f"the {args.format} format header has no text_min_cap_px.{kind}: cap {px} px not checked")
            elif px < need:
                rep.error("M6", st, f"cap height {px} px, below text_min_cap_px.{kind} {need} ({args.format}): make the "
                                    f"style bigger")
            else:
                print(f"OK M6 {st} cap height {px} px (at least text_min_cap_px.{kind} {need})")
    print(json.dumps(caps))
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
