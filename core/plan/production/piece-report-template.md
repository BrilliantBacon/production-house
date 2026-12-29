<!-- Template: the maker's report of one video (function VP23 report_piece, plan/production/video-production.md). The maker copies the part below the line to <piece folder>/report.md. The maker never edits piece.md: `src/prod/accept.py piece` fills it from the finish report, from git and from this header. -->

---

# Report: <content_id>, "<episode title>"

```json
{
  "type": "report",
  "piece": "<content_id>",
  "storyboard": "<storyboard_id>",
  "effort": {"fix_loops": <how many fix loops, both calls together>, "make_minutes": <minutes of work>},
  "render": "<GPU | software>",
  "made": "<YYYY-MM-DD>",
  "made_by": "maker/<model name>"
}
```

## Build notes
<What you built and the choices you made. Any timing shift of a read (at most the format's `maker_shift_max_s`). Any sound made outside the palette.>

## What was looked at
| What | The file | What it shows |
|---|---|---|
| One frame per beat | `checks/blocking.jpg` | <approved by the director at blocking; what changed since, if anything> |
| The key motions | `checks/strip-….jpg` | <the twist, the signatures, the loop's seam> |
| The finished video, one frame per beat | `checks/final.jpg` | <the same beats, from the finished frames> |
| The sound | `checks/wave.png`, `checks/spectrum.png` | <the cues against the storyboard's rows> |

The programs' reports are in `checks/`: `probe.json` (the claims), `cuecheck.json` (the cues), `finish.json` (the file's numbers), `vcheck.json` (the video check). Don't retype their numbers; explain any warning.

## Listening notes
<Each sound at its time, in plain words, for the owner, who listens: `0.0 s  a fairground, far off (right), all the way through`. Mark the loudest moment. Name every trim (`s.trim`): which sound, how many dB, and why (the order, or the limiter's cut). Never say you heard the audio.>

## Licences
<Every non-code asset: path, source, licence. "All synthesized here; no samples." when that is true.>

## Tool limits
<A program, the engine, a template or a rule that could not do something, could not measure it, or refused something that is right (video-production.md, rule 7). You went on in the craft way: say what you did. One row each; the producer logs them and signs a failing check off after a look at the real frames. "None" if none.>

| # | Program or rule | The limit | What I did instead | Evidence |
|---|---|---|---|---|
| 1 | <for example: probe.py, claim P2 R4> | <what it could not do or measure, or what it refused> | <the craft way you took: left the staging as the storyboard has it, measured by eye on the sheet, …> | <where to look: checks/final.jpg frame R4, a number, a log line> |

## Requests
<A thing the kit lacks, a helper that is wrong, a sound the palette lacks (the producer files a kit request). A beat that could not be made as written (the producer files a script revision request). "None" if none.>
