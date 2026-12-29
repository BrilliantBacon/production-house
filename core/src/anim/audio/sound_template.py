"""sound.py for ONE content piece. Copy this file into the piece folder as sound.py, then place the sounds.
Run it from anywhere:  python3 content/<series>/<episode>/<content_id>/sound.py    → <piece>/renders/sound.wav
Times come from the storyboard's timing sheet (the same times as scene.js). **Write the storyboard's row behind each sound,
`# S12`** (behind the first line of a loop: for all of it): the checks and the review measure a row on the sound that is
its own, and without the note on the nearest one, which may be another. The sounds are the kit's palette, one call each at its
fixed level (`s.<sound>(<second>)`; the kit's manual lists them). Pan each sound to where it is on screen
(what comes from the right: pan=0.8). A contact (a foot, a landing) comes from the picture itself when the scene names
its events (plan/production/storyboard-long.md §7c): run src/prod/events.py first. Keep pure tones at gain <= 0.25 (runbook §4). Check without ears:
  ffmpeg -i <piece>/renders/sound.wav -filter_complex "showwavespic=s=1800x220:split_channels=1" -frames:v 1 <piece>/checks/wave.png
The character's own sounds (voice_mode own_sounds) are the brand's one synthesized voice: m.utter(at, "<call>", "<the voice row's words>").
Only commercially safe sound (maker check M12): finish.sh refuses a sound.py that names a folder of non-commercial sound
or an AI model with a non-commercial licence (runbook §4), so don't name them here, even in a comment.
"""
import sys
from pathlib import Path

# make src/anim/audio (sfxlib) importable from anywhere inside the repo: a piece folder, src/anim/audio itself, ...
for _p in Path(__file__).resolve().parents:
    if (_p / "src/anim/audio/sfxlib.py").is_file():
        sys.path.insert(0, str(_p / "src/anim/audio"))
        break
else:
    sys.exit(f"sound.py: can't find src/anim/audio/sfxlib.py above {Path(__file__).resolve().parent}")
from sfxlib import Mix, brand_voice, kit_sounds, piece_duration, piece_events, piece_wav  # noqa: E402
sys.path.insert(0, kit_sounds(__file__))        # the folder of the kit's palette (the kit card names it)
from palette import Palette  # noqa: E402

# the length comes from piece.md ("render": {"duration_s": ...}); the voice from the kit card ("voice_synth")
m = Mix(dur=piece_duration(__file__), voice=brand_voice(__file__))
s = Palette(m)                          # the kit's sounds (the names below are only examples)
E = piece_events(__file__)              # what touches what in the picture (empty when the scene names nothing)
# s.trim("splash", -3.0)                # one video may turn a hit down, never up, and never a bed: before the first cue
# s.brook()                             # S1   e.g. a brook, as the bed under everything
# s.splash(1.20, pan=-0.6)              # S2   e.g. 1.20 s: a snowball falls into it, on the left
# for e in E.all("step", shot="F"): s.step(e["t"], pan=.6 * e.get("x", 0))   # S3   e.g. his steps, where he is; e["on"]: the ground
# m.utter(3.10, "hum", "a short, surprised hum")       # e.g. voice row V1 [a short, surprised hum]: the calls are the kit's

# m.points()                            # a film with quiet beds, or a finish that says it cut the peaks (runbook §4): once, here
m.write(sys.argv[1] if len(sys.argv) > 1 else piece_wav(__file__))
s.save_cues(__file__)                   # the list that cuecheck.py holds against the storyboard: always the last line
