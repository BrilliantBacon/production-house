#!/usr/bin/env python3
"""newepisode.py: make the next episode folder and its brief, episode.md (plan/production/producer.md §2).

usage: python3 src/prod/newepisode.py <series_id> --seed "<text>" [--formats short,photo]
           [--targets short=tt,fb,ig] [--voice-mode none] [--test <experiment_id>:<parameter>:<arm>]
           [--batch b001] [--name <episode_id> …]

Who runs it: the producer (step 1). It writes ONE new folder content/<series_id>/<episode_id>/ with
episode.md, and never overwrites anything.
- The episode number = the highest number among the episode folders of content/<series_id>/, compared as
  numbers, + 1. A dropped episode keeps its number (its folder stays).
- formats: --formats (default: short). Targets: each format file's "platforms", unless --targets says
  otherwise. groups: within a format, the targets whose fit files have equal "story" blocks share one storyboard.
- voice_mode: --voice-mode, or the season's voice_mode, or the brand's voice.default_mode; voice_source: the
  brand's voice.source; music: the season's music, or "none"; text_lang "en"; status "planned", kind "general";
  title, logline, punchline null.
- A season (producer.md §1a): if content/<series_id>/season.md exists, its header gives the one format (another
  --formats is an error), the default targets, voice_mode, music and batch; the brief names its plan row (= the
  episode number; the season's backbone), which the writer outlines first (a long episode: its beat map); the season file and its latest approved season review
  (season-r<n>.review.md, with its notes for the storyboards) join the read list after the series files.
- read: the exact Read list of producer.md §2 step 7 (brand, theme, series, the season file, formats, fits, the
  production files, then the episode.md and approved storyboards of the last 5 episodes that have one, and every
  --name episode).
Then add the episodes.md row (or run python3 src/prod/index.py <series_id>).
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402

# the brief template's fields, in order (producer.md §2; a test of the core keeps them equal)
FIELDS = ["type", "id", "series", "episode_no", "status", "kind", "title", "logline", "punchline", "seed",
          "parent_episode", "sources", "promo_product", "formats", "groups", "target_s", "voice_mode",
          "voice_source", "music", "text_lang", "test", "must_have", "batch", "read", "created_at"]
PRODUCTION_FILES = ["plan/production/storyboard-template.md", "plan/production/review-checklist.md",
                    "plan/story/story-guide.md", "src/anim/ANIMATION_GUIDE.md"]
# what a script-made season's episode names instead: the director's rules, not the story's (Video production never
# reads the Story writer's craft pages)
PRODUCTION_FILES_3 = ["plan/production/storyboard-template.md", "plan/production/storyboard-short.md",
                      "plan/production/editing-guide.md", "src/anim/ANIMATION_GUIDE.md"]
SEASON_FILE = "season.md"    # content/<series_id>/season.md: the season's production file (made by seasonsetup.py)
SEASON_REVIEW_RE = re.compile(r"^season-r([0-9]+)\.review\.md$")
PLAN_READY = ("plan_approved", "storyboards", "making", "owner_review", "passed", "adjust")
PAST_EPISODES = 5            # "the last 5 episodes that have one" (producer.md §2 step 7)
SEED_LOOKBACK = 10           # review check F1: a seed that repeats one of the last 10 episodes' seeds escalates
BATCH_RE = re.compile(r"^b[0-9]+$")
EXPERIMENT_RE = re.compile(r"^x[0-9]+-[a-z0-9-]+$")
CODE_RE = re.compile(r"^[a-z]{2}$")


def approved_storyboards(ep_dir, formats_order=None):
    """The approved storyboard files of an episode (their review's verdict is 'approved')."""
    out = [(f, n, p) for f, n, p in P.storyboards_in(ep_dir) if P.verdict_of(p) == "approved"]
    if formats_order:
        rank = {f: i for i, f in enumerate(formats_order)}
        out.sort(key=lambda x: (rank.get(x[0], len(rank) + P.FORMATS.index(x[0])), x[1]))
    return [p for _, _, p in out]


def parse_targets(values, rep):
    out = {}
    for v in values or []:
        m = re.match(r"^([a-z]+)=([a-z,]+)$", v.replace(" ", ""))
        if not m:
            P.die(rep, "args", "-", f'--targets "{v}": write <format>=<codes>, e.g. short=tt,fb,ig')
        codes = [c for c in m.group(2).split(",") if c]
        if m.group(1) in out:
            P.die(rep, "args", "-", f"--targets names {m.group(1)} twice")
        out[m.group(1)] = list(dict.fromkeys(codes))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="newepisode.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Make the next episode folder of a series and write its brief (episode.md), as producer.md §2 says.\n"
                    "Who runs it: the producer (step 1). Never overwrites. Prints the path of the new episode.md.",
        epilog='example:\n  python3 src/prod/newepisode.py ab-s01 --seed "he says no, then yes" --batch b001')
    ap.add_argument("series", help="the series id, e.g. ab-s01")
    ap.add_argument("--seed", required=True, help="the story seed (from the series' ideas.md)")
    ap.add_argument("--formats", help="formats, comma-separated (default: the season's format, else short)")
    ap.add_argument("--targets", action="append", metavar="FORMAT=CODES",
                    help="target platforms of a format, e.g. short=tt,fb,ig (default: the season's targets, else the "
                         "format file's platforms); repeat it for each format")
    ap.add_argument("--voice-mode", help="none, own_sounds or talk (default: the season's voice_mode, else the "
                                         "brand's voice.default_mode)")
    ap.add_argument("--test", metavar="EXPERIMENT:PARAMETER:ARM",
                    help="the brief's one test, e.g. x01-length:target_s:20 (default: no test)")
    ap.add_argument("--batch", help="the batch id, e.g. b001")
    ap.add_argument("--name", action="extend", nargs="+", default=[], metavar="EPISODE_ID",
                    help="past episodes the writer must also read (their episode.md and approved storyboards)")
    args = ap.parse_args(argv)
    rep = P.Report()
    root = P.ROOT

    # ---------- the series and its components ----------
    try:
        series, series_path = P.load_component("series", args.series)
        brand, brand_path = P.load_component("brand", series.get("brand"))
        theme, theme_path = P.load_component("theme", series.get("theme"))
    except P.ComponentError as e:
        P.die(rep, "series", args.series, str(e))
    if not re.match(r"^[a-z]{2,4}-s[0-9]+$", args.series) or series.get("id") != args.series:
        P.die(rep, "series", args.series, f'the series id must be {{brand}}-s{{nn}} and match {P.rel(series_path)}')

    if not args.seed.strip():
        P.die(rep, "args", "-", "--seed is empty: give the story seed")

    # ---------- the season (producer.md §1a), if the series has a season file ----------
    season_path = root / "content" / args.series / SEASON_FILE
    season = None
    if season_path.exists():
        season, problem = P.read_header(season_path)
        if problem:
            P.die(rep, "season", args.series, problem)
        if season.get("type") != "season" or season.get("id") != args.series:
            P.die(rep, "season", args.series, f'{P.rel(season_path)}: the header must have "type": "season" and '
                                             f'"id": "{args.series}"')
        if season.get("format") not in P.FORMATS:
            P.die(rep, "season", args.series, f'{P.rel(season_path)}: "format" must be short, long or photo')
        if season.get("process") != 3 and season.get("status") not in PLAN_READY:
            rep.warn("season", args.series, f'the season plan is not approved yet (status '
                                            f'{json.dumps(season.get("status"))}): briefs follow an approved plan')
    if args.formats is None:
        formats = [season["format"]] if season else ["short"]
    else:
        formats = list(dict.fromkeys(f.strip() for f in args.formats.split(",") if f.strip()))
        if season and formats != [season["format"]]:
            P.die(rep, "season", args.series, f'a season has one format: {P.rel(season_path)} says '
                                             f'{season["format"]}, not {", ".join(formats)}')
    targets = parse_targets(args.targets, rep)
    if season and not targets and season.get("targets"):
        targets = {season["format"]: list(season["targets"])}
    for f in formats:
        if f not in P.FORMATS:
            P.die(rep, "args", "-", f'format "{f}": use short, long or photo')
        if f not in (series.get("formats") or []):
            P.die(rep, "format", f, f"the series bible {P.rel(series_path)} has no format {f} (formats: "
                                   f"{', '.join(series.get('formats') or [])})")
    for f in targets:
        if f not in formats:
            P.die(rep, "args", "-", f"--targets names {f}, which is not in --formats ({', '.join(formats)})")
    fmt_headers, fmt_paths = {}, {}
    for f in formats:
        try:
            fmt_headers[f], fmt_paths[f] = P.load_component("format", f)
        except P.ComponentError as e:
            P.die(rep, "format", f, str(e))

    # ---------- targets and groups ----------
    fmt_targets, groups, fit_paths = {}, {}, {}
    for f in formats:
        codes = targets.get(f, fmt_headers[f].get("platforms") or [])
        if not codes:
            P.die(rep, "format", f, f"no target platforms: {P.rel(fmt_paths[f])} has no platforms (give --targets)")
        default = fmt_headers[f].get("platforms") or []
        stories = []
        for c in codes:
            if not CODE_RE.match(c):
                P.die(rep, "args", c, f'platform code "{c}": use tt, fb, ig or yt')
            try:
                fit, fit_path = P.load_component("platform", c)
            except P.ComponentError as e:
                P.die(rep, "fit", c, str(e))
            block = fit.get(f)
            if not isinstance(block, dict) or "story" not in block:
                P.die(rep, "fit", c, f'{P.rel(fit_path)} has no "{f}" block: {c} gets no {f} pieces')
            if c not in default:
                rep.warn("fit", c, f"{c} is not in the {f} format's platforms ({', '.join(default)})")
            fit_paths.setdefault(c, fit_path)
            stories.append((c, json.dumps(block["story"], sort_keys=True)))
        fmt_targets[f] = codes
        gs = []
        for c, s in stories:                      # equal story blocks (JSON equality) share one storyboard
            for g in gs:
                if g[0] == s:
                    g[1].append(c)
                    break
            else:
                gs.append((s, [c]))
        groups[f] = [g[1] for g in gs]

    # ---------- voice and the test ----------
    voice = brand.get("voice") or {}
    modes = voice.get("modes") or list(P.VOICES)
    voice_mode = args.voice_mode or (season or {}).get("voice_mode") or voice.get("default_mode") or "none"
    test = None
    if args.test:
        parts = args.test.split(":")
        if len(parts) != 3 or not all(parts):
            P.die(rep, "args", "-", f'--test "{args.test}": write <experiment_id>:<parameter>:<arm>, e.g. x01-length:target_s:20')
        if not EXPERIMENT_RE.match(parts[0]):
            P.die(rep, "args", "-", f'experiment id "{parts[0]}": use x{{nn}}-{{slug}}, e.g. x01-length')
        test = {"experiment_id": parts[0], "parameter": parts[1], "arm": parts[2]}
        if parts[1] == "voice_mode":
            if args.voice_mode and args.voice_mode != parts[2]:
                P.die(rep, "args", "-", f"--voice-mode {args.voice_mode} disagrees with the test arm {parts[2]}")
            voice_mode = parts[2]
    if not P.voice_in(voice_mode, modes):
        P.die(rep, "args", "-", f'voice_mode "{voice_mode}": use one of {", ".join(modes)} (brand voice.modes)')
    batch = args.batch or (season or {}).get("batch")
    if batch and not BATCH_RE.match(str(batch)):
        P.die(rep, "args", "-", f'batch "{batch}": use b{{nnn}}, e.g. b001 (--batch, or the season header\'s batch)')

    # ---------- the episode number and the past episodes ----------
    eps = P.episode_dirs(args.series)
    n = (max(k for k, _ in eps) + 1) if eps else 1
    ep_id = f"{args.series}e{n:03d}"
    planned = (season or {}).get("episodes_planned")
    if season and isinstance(planned, int) and n > planned:
        rep.warn("season", ep_id, f"the season plans {planned} episodes; this is episode {n} (a plan change is the "
                                  f"producer's: a line under the season brief's Notes)")
    past = []
    for k, d in reversed(eps):
        if len(past) == PAST_EPISODES:
            break
        if approved_storyboards(d):
            past.append(d)
    past.reverse()
    named = []
    for nm in args.name:
        if not P.EPISODE_RE.match(nm):
            P.die(rep, "args", nm, "--name takes episode ids, e.g. ab-s01e001")
        d = P.episode_dir(nm)
        if not (d / "episode.md").is_file():
            P.die(rep, "args", nm, f"no episode {P.rel(d / 'episode.md')}")
        if d not in past and d not in named:
            named.append(d)
    for k, d in eps[-SEED_LOOKBACK:]:
        eh, _ = P.read_header(d / "episode.md")
        if eh and isinstance(eh.get("seed"), str) and eh["seed"].strip().lower() == args.seed.strip().lower():
            rep.warn("seed", d.name, f'the same seed as {d.name}: the reviewer escalates a seed that repeats one of '
                                     f'the last {SEED_LOOKBACK} episodes (check F1)')

    # ---------- the Read list (producer.md §2 step 7) ----------
    try:
        kit = K.of_season(args.series)
    except K.KitError as e:
        P.die(rep, "kit", args.series, str(e))
    read = [P.rel(brand_path), P.rel(K.card(kit)), kit["manual"]]
    sheet, fallback = kit.get("model_sheet"), kit.get("model_sheet_fallback")
    if sheet and (root / sheet).is_file():
        read.append(sheet)
    elif fallback:
        rep.warn("read", "-", f"no model sheet {sheet}: the read list has the fallback {fallback}")
        read.append(fallback)
    else:
        rep.warn("read", "-", f"no model sheet {sheet} and no model_sheet_fallback in {P.rel(K.card(kit))}")
    read += [P.rel(theme_path), theme.get("word_list")]
    sdir = series_path.parent
    read += [P.rel(series_path)] + [P.rel(sdir / x) for x in ("canon.md", "ideas.md", "episodes.md")]
    read.append(series.get("word_list"))
    if season and season.get("process") == 3:       # the production file of the season, and its movie script
        read += [P.rel(season_path), season.get("script")]
    elif season:
        read.append(P.rel(season_path))
        approved = []
        for f in season_path.parent.iterdir():
            m = SEASON_REVIEW_RE.match(f.name)
            if m and f.is_file():
                rh, _ = P.read_header(f)
                if rh and rh.get("verdict") == "approved":
                    approved.append((int(m.group(1)), f))
        if approved:
            read.append(P.rel(max(approved)[1]))
        elif season.get("status") in PLAN_READY:
            rep.warn("season", args.series, "no approved season review (season-r<n>.review.md): the writer misses "
                                            "the reviewer's notes for the storyboards")
    read += [P.rel(fmt_paths[f]) for f in formats]
    read += [P.rel(p) for p in fit_paths.values()]
    read += PRODUCTION_FILES_3 if season and season.get("process") == 3 else PRODUCTION_FILES
    for d in past + named:
        read.append(P.rel(d / "episode.md"))
        eh, _ = P.read_header(d / "episode.md")
        read += [P.rel(p) for p in approved_storyboards(d, list((eh or {}).get("formats") or {}))]
    read = [r for r in dict.fromkeys(read) if r]
    for r in read:
        if not (root / r).exists():
            rep.warn("read", "-", f"missing file in the read list: {r} (the writer will stop on it)")

    # ---------- write ----------
    h = {
        "type": "episode", "id": ep_id, "series": args.series, "episode_no": n, "status": "planned",
        "kind": "general", "title": None, "logline": None, "punchline": None, "seed": args.seed,
        "parent_episode": None, "sources": [], "promo_product": None, "formats": fmt_targets, "groups": groups,
        "target_s": {}, "voice_mode": voice_mode, "voice_source": voice.get("source"),
        "music": (season or {}).get("music") or "none",
        "text_lang": "en", "test": test, "must_have": [], "batch": batch, "read": read,
        "created_at": datetime.date.today().isoformat(),
    }
    assert list(h) == FIELDS
    groups_text = "; ".join(
        f"{f}: {len(groups[f])} storyboard{'s' if len(groups[f]) > 1 else ''} "
        f"({', '.join(' + '.join(g) for g in groups[f])})" for f in formats)
    test_text = "none." if not test else f"{test['experiment_id']}: {test['parameter']} = {test['arm']}."
    length_text = ("inside each group's fit `target_s` (and the plan row's length, if it gives one)." if season
                   else "inside each group's fit `target_s` (no length test).")
    beat = ((" For a long episode, the outline is its beat map: the cold open, the segments with their times and "
             "payoffs, the midpoint, the finale and the end screen. If the plan already has one for this row (older "
             "plans do), follow it: the same segments in the same order.")
            if (season or {}).get("format") == "long" else "")
    season_text = "" if not season else (
        f"- **The story:** episode {n} of the movie script `{season.get('script')}`, as it is locked now (its revision is in the season's file). "
        f"Production stages it; it does not change it.\n") if season.get("process") == 3 else (
        f"- **Season plan:** row {n} of `{P.rel(season_path)}`, the season's backbone. Grow it into this episode: "
        f"first the outline (the beat sheet), then the storyboard.{beat} Keep the row's hook, payoff, thread step "
        f"and assets (review check B9).\n")
    body = f"""# Episode {ep_id}

```json
{P.dump_header(h, expand=("read",))}
```

## Brief (producer)
- **Seed:** {args.seed}
{season_text}- **Formats and targets:** {groups_text} (see `groups`).
- **Length:** {length_text}
- **Voice:** {voice_mode}, source {voice.get("source")}.
- **Test:** {test_text}
- **Must-haves:** none.
- **Notes:** none.

## Story (writer)
### Beat sheet
### New canon facts
### Assumptions
"""
    d = root / "content" / args.series / ep_id
    try:
        d.parent.mkdir(parents=True, exist_ok=True)
        d.mkdir()
    except FileExistsError:
        P.die(rep, "folder", ep_id, f"{P.rel(d)} already exists: never overwritten")
    try:
        P.write_new(d / "episode.md", body)
    except FileExistsError:
        P.die(rep, "folder", ep_id, f"{P.rel(d / 'episode.md')} already exists: never overwritten")
    print(f"wrote {P.rel(d / 'episode.md')}")
    print(f"next: add the episodes.md row, or run: python3 src/prod/index.py {args.series}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
