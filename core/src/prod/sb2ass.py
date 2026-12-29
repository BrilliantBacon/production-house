#!/usr/bin/env python3
"""sb2ass.py: turn a storyboard's text rows into an ASS captions file (function VP20 make_captions; plan/production/storyboard-template.md §5).

usage: python3 src/prod/sb2ass.py <storyboard.md> <out.ass> [--force]        (video: one file)
       python3 src/prod/sb2ass.py <photo storyboard.md> <out_dir> [--force]  (photo: captions-p01.ass, … per panel with text)

Who runs it: the maker (maker checklist §3 step 5, §4 step 3).
- The file starts as the kit's style file for the format (kit card, caption_style_files[format]), up to
  and including the [Events] Format: line. Its PlayResX/Y must be the format's canvas.
- One Dialogue per text row, in time order: Dialogue: 0,<start>,<end>,<ASS style>,,0,0,<MarginV>,,<zone tag><text>
  zone top -> {\\an8}, MarginV = zones.top[0] + the kit's caption_top_pad_px;
  zone bottom -> {\\an2}, MarginV = canvas height - zones.bottom[1]; zone middle (long) -> {\\an5}, MarginV 0.
  ' / ' in a text becomes \\N.
- A film with a second language: a text:second row with the same start, end and zone as a row of the first joins it:
  <the first>\\N{\\rSecond}<the second>. The kit card names its style ("caption_styles": {"second": "Second"}). When its font has
  its own letters only, the card names those ("second_letters": "0370-03FF, 1F00-1FFF"): every run of other
  characters in the line (Latin letters, digits, punctuation) is then put in the first row's style.
- Photo: one file per panel that has text; each event runs 0:00:00.00-0:00:10.00.
It never overwrites a file unless you add --force. Exit code 1 on an ERROR (then nothing is written).
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402

EVENT_FORMAT = ["Layer", "Start", "End", "Style", "Name", "MarginL", "MarginR", "MarginV", "Effect", "Text"]
TEXT_TRACK_RE = re.compile(r"^text:(?P<style>[^@\s]+)@(?P<zone>\S+)$")
PANEL_ID_RE = re.compile(r"^P([0-9]+)$")
ZONE_TAG = {"top": r"{\an8}", "bottom": r"{\an2}", "middle": r"{\an5}"}
SECOND = "second"            # the caption style of a film's second language
PHOTO_END_CS = 1000          # photo events run 0:00:00.00-0:00:10.00


def letters_of(kit):
    """The letters the font of the second language has, from the kit card ("second_letters": "0370-03FF, 1F00-1FFF", the
    numbers of Unicode, or a list of such words): [(first, last)]; [] when the card names none (the font has all it needs)."""
    said = kit.get("second_letters") or []
    words = said if isinstance(said, list) else re.split(r"[,\s]+", str(said))
    out = []
    for w in [str(w).strip() for w in words if str(w).strip()]:
        m = re.fullmatch(r"(?:U\+)?([0-9A-Fa-f]{2,6})(?:-(?:U\+)?([0-9A-Fa-f]{2,6}))?", w)
        if not m:
            raise ValueError(f'the kit card\'s "second_letters": {w!r} is no block of letters (write "0370-03FF")')
        first, last = int(m.group(1), 16), int(m.group(2) or m.group(1), 16)
        if last < first:
            raise ValueError(f'the kit card\'s "second_letters": {w!r} ends before it begins (write "0370-03FF")')
        out.append((first, last))
    return out


def runs(text, first_style, second_style, letters):
    """A line of the second language that begins in its own style, each run of characters its font does not have wrapped as
    {\\r<first style>}…{\\r<second style>}. letters: see letters_of."""
    own = lambda ch: not letters or ch.isspace() or any(a <= ord(ch) <= b for a, b in letters)      # noqa: E731
    out, inside = [], True
    for ch in text:
        if own(ch) != inside:
            inside = not inside
            out.append("{\\r%s}" % (second_style if inside else first_style))
        out.append(ch)
    return "".join(out)


def style_header(path, rep):
    """The style file up to and including the [Events] 'Format:' line, and its PlayRes and style names."""
    text = Path(path).read_text(encoding="utf-8-sig")
    lines = text.replace("\r\n", "\n").split("\n")
    try:
        ev = next(i for i, l in enumerate(lines) if l.strip().lower() == "[events]")
        fm = next(i for i in range(ev + 1, len(lines)) if lines[i].strip().lower().startswith("format:"))
    except StopIteration:
        P.die(rep, "style", "-", f"{P.rel(path)} has no [Events] section with a Format: line")
    fields = [f.strip() for f in lines[fm].split(":", 1)[1].split(",")]
    if fields != EVENT_FORMAT:
        P.die(rep, "style", "-", f"{P.rel(path)}: the [Events] Format line must be: {', '.join(EVENT_FORMAT)}")
    res = {}
    styles = set()
    for l in lines[:ev]:
        m = re.match(r"^(PlayResX|PlayResY)\s*:\s*([0-9]+)\s*$", l.strip())
        if m:
            res[m.group(1)] = int(m.group(2))
        m = re.match(r"^Style\s*:\s*([^,]+),", l.strip())
        if m:
            styles.add(m.group(1).strip())
    return "\n".join(lines[: fm + 1]) + "\n", (res.get("PlayResX"), res.get("PlayResY")), styles


class Build:
    def __init__(self, sb_path, rep):
        self.path = Path(sb_path)
        self.rep = rep
        h, problem = P.read_header(self.path)
        if problem:
            P.die(rep, "file", "-", problem)
        self.h = h
        self.format = h.get("format")
        if self.format not in P.FORMATS:
            P.die(rep, "file", "-", f'"format" {h.get("format")!r}: use short, long or photo')
        uses = h.get("uses") or {}
        try:
            bid, _ = P.parse_ref(uses.get("brand"))
            fid, _ = P.parse_ref(uses.get("format"))
            self.brand, _ = P.load_component("brand", bid)
            self.fmt, _ = P.load_component("format", fid)
            self.kit = K.load(uses["kit"]) if uses.get("kit") else K.of_season(h.get("id"))
        except (P.ComponentError, K.KitError) as e:
            P.die(rep, "file", "-", f"uses: {e}")
        if self.fmt.get("id") != self.format:
            P.die(rep, "file", "-", f'uses.format is "{self.fmt.get("id")}", but "format" is "{self.format}"')
        try:
            self.style_file = K.caption_style_file(self.kit, self.format)
        except K.KitError as e:
            P.die(rep, "style", "-", str(e))
        if self.style_file is None:
            P.die(rep, "style", "-", f'the kit card has no caption_style_files["{self.format}"]')
        if not self.style_file.is_file():
            P.die(rep, "style", "-", f"no style file {P.rel(self.style_file)}")
        self.head, res, self.ass_styles = style_header(self.style_file, rep)
        self.canvas = list(self.fmt.get("canvas") or [])
        if list(res) != self.canvas:
            P.die(rep, "style", "-", f"{P.rel(self.style_file)} has PlayRes {res[0]}x{res[1]}, but the format's canvas "
                                     f"is {'x'.join(map(str, self.canvas))}")
        self.styles = self.kit.get("caption_styles") or {}
        try:
            self.letters = letters_of(self.kit)
        except ValueError as e:
            P.die(self.rep, "kit", "-", str(e))
        self.zones = self.fmt.get("zones") or {}
        self.pad = self.kit.get("caption_top_pad_px", 0)
        self.fx = self.kit.get("caption_fx") or {}      # optional effects: none by default

    def ass_style(self, rid, style):
        name = self.styles.get(style)
        if not name:
            self.rep.error("style", rid, f'text style "{style}" is not in the kit\'s caption_styles ({", ".join(self.styles)})')
        elif name not in self.ass_styles:
            self.rep.error("style", rid, f'the style file {P.rel(self.style_file)} has no "Style: {name}" line')
        return name

    def margin_v(self, rid, zone):
        if zone not in self.zones or zone not in ZONE_TAG:
            self.rep.error("zone", rid, f'zone "{zone}" is not in the format\'s zones ({", ".join(self.zones)})')
            return None
        if zone == "top":
            return self.zones["top"][0] + self.pad
        if zone == "bottom":
            return self.canvas[1] - self.zones["bottom"][1]
        return 0                                  # middle: centred on the screen = the middle of the zone

    def text_of(self, rid, cell):
        if len(cell) < 2 or cell[0] != '"' or cell[-1] != '"' or '"' in cell[1:-1]:
            self.rep.error("text", rid, 'the text must be ONE string in double quotes, e.g. "Not now."')
            return None
        t = cell[1:-1]
        bad = [c for c in "{}\\|" if c in t]
        if bad:
            self.rep.error("text", rid, f"the text has a character captions can't take: {' '.join(bad)}")
            return None
        if not t.strip():
            self.rep.error("text", rid, "the text is empty")
            return None
        return t.replace(" / ", "\\N")

    def event(self, a, b, ass_style, mv, zone, body):
        return f"Dialogue: 0,{P.ass_time(a)},{P.ass_time(b)},{ass_style},,0,0,{mv},,{ZONE_TAG[zone]}{body}"

    def fx_prefix(self, style):
        fx = self.fx.get(style)
        return fx if isinstance(fx, str) else ""

    # ---------- video ----------
    def video(self):
        try:
            rows = H.table(self.path, "Timing sheet", strict=True)
        except ValueError as e:
            P.die(self.rep, "file", "-", f'the "Timing sheet" table is missing or doesn\'t parse: {str(e).split(": ", 1)[-1]}')
        texts = []
        for k, r in enumerate(rows):
            m = TEXT_TRACK_RE.match(r.get("track", ""))
            if not m:
                continue
            rid = r.get("id") or "-"
            try:
                a, b = P.hs(r["start"]), P.hs(r["end"])
            except (ValueError, KeyError):
                self.rep.error("text", rid, "start or end is not a number of seconds")
                continue
            if a >= b:
                self.rep.error("text", rid, f"start {P.secs(a)} is not before end {P.secs(b)}")
                continue
            texts.append({"id": rid, "k": k, "a": a, "b": b, "style": m.group("style"), "zone": m.group("zone"),
                          "what": r.get("what", "")})
        name = self.styles.get(SECOND)
        first = [t for t in texts if t["style"] != SECOND]
        second = [t for t in texts if t["style"] == SECOND]
        for t in texts:
            t["text"] = self.text_of(t["id"], t["what"])
            t["mv"] = self.margin_v(t["id"], t["zone"])
            t["ass"] = self.ass_style(t["id"], t["style"]) if t["style"] != SECOND else None
        if second and (not name or name not in self.ass_styles):
            self.rep.error("style", second[0]["id"], f'no caption style for the second language (the kit card\'s caption_styles["{SECOND}"], and a '
                                                     f'"Style:" line in {P.rel(self.style_file)})')
        if self.rep.errors:
            return None
        partner = {}
        for t in second:
            m = next((e for e in first if e["a"] == t["a"] and e["b"] == t["b"] and e["zone"] == t["zone"]
                      and id(e) not in partner), None)
            if m:
                partner[id(m)] = t
            else:
                t["alone"] = True
        events = []
        for t in sorted(first + [t for t in second if t.get("alone")], key=lambda t: (t["a"], t["b"], t["k"])):
            if t["style"] == SECOND:
                sub = self.styles.get("sub", name)
                self.rep.warn("second", t["id"], "this row of the second language has no row of the first with the same start, end and zone: "
                                                 "it is its own event" + (f", with other characters in {sub}" if self.letters else ""))
                events.append(self.event(t["a"], t["b"], name, t["mv"], t["zone"], runs(t["text"], sub, name, self.letters)))
                continue
            body = self.fx_prefix(t["style"]) + t["text"]
            th = partner.get(id(t))
            if th:
                body += "\\N{\\r%s}" % name + runs(th["text"], t["ass"], name, self.letters)
            events.append(self.event(t["a"], t["b"], t["ass"], t["mv"], t["zone"], body))
        if not events:
            self.rep.warn("text", "-", "the storyboard has no text rows: the file has no events")
        return self.head + "".join(e + "\n" for e in events)

    # ---------- photo ----------
    def photo(self):
        try:
            rows = H.table(self.path, "Panels", strict=True)
        except ValueError as e:
            P.die(self.rep, "file", "-", f'the "Panels" table is missing or doesn\'t parse: {str(e).split(": ", 1)[-1]}')
        files = {}
        for k, r in enumerate(rows, 1):
            rid = r.get("id") or f"row{k}"
            if r.get("text", "").strip() in ("-", ""):
                continue
            m = PANEL_ID_RE.match(rid)
            if not m:
                self.rep.error("text", rid, "a panel id is P1, P2, … (it names the file captions-p01.ass, …)")
                continue
            style = r.get("style", "")
            text = self.text_of(rid, r["text"])
            mv = self.margin_v(rid, r.get("zone", ""))
            if style == SECOND:
                name = self.styles.get(SECOND)
                body = runs(text or "", self.styles.get("sub", name), name, self.letters)
            else:
                name = self.ass_style(rid, style)
                body = self.fx_prefix(style) + (text or "")
            if text is None or mv is None or not name:
                continue
            files[f"captions-p{int(m.group(1)):02d}.ass"] = \
                self.head + self.event(0, PHOTO_END_CS, name, mv, r["zone"], body) + "\n"
        if self.rep.errors:
            return None
        if not files:
            self.rep.warn("text", "-", "no panel has text: no captions files to write")
        return files


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="sb2ass.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Turn a storyboard's text rows into ASS captions (function VP20 make_captions).\n"
                    "Who runs it: the maker. Video: one .ass file. Photo: a folder that gets\n"
                    "captions-p01.ass, captions-p02.ass, ... (one per panel with text). Never overwrites without --force.",
        epilog="examples:\n"
               "  python3 src/prod/sb2ass.py content/ab-s01/ab-s01e001/ab-s01e001-short-sb1.md \\\n"
               "          content/ab-s01/ab-s01e001/ab-s01e001-short-v1/captions.ass\n"
               "  python3 src/prod/sb2ass.py content/ab-s01/ab-s01e001/ab-s01e001-photo-sb1.md \\\n"
               "          content/ab-s01/ab-s01e001/ab-s01e001-photo-v1")
    ap.add_argument("storyboard", help="the storyboard file (<storyboard_id>.md)")
    ap.add_argument("out", help="video: the .ass file to write; photo: the folder for captions-pNN.ass")
    ap.add_argument("--force", action="store_true", help="replace files that already exist")
    args = ap.parse_args(argv)
    rep = P.Report()
    b = Build(args.storyboard, rep)
    out = Path(args.out)
    if b.format == "photo":
        files = b.photo()
        if files is None:
            return 1
        if out.exists() and not out.is_dir():
            P.die(rep, "file", "-", f"{out} is a file: a photo storyboard needs a folder")
        exist = [n for n in files if (out / n).exists()]
        if exist and not args.force:
            P.die(rep, "file", "-", f"{', '.join(exist)} already in {out}: never overwritten (add --force to replace)")
        out.mkdir(parents=True, exist_ok=True)
        for n, text in files.items():
            (out / n).write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {out / n}")
        return 0
    text = b.video()
    if text is None:
        return 1
    if out.is_dir():
        P.die(rep, "file", "-", f"{out} is a folder: give the .ass file to write, e.g. <piece>/captions.ass")
    if out.exists() and not args.force:
        P.die(rep, "file", "-", f"{out} already exists: never overwritten (add --force to replace)")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out} ({P.plural(text.count(chr(10) + 'Dialogue:'), 'event')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
