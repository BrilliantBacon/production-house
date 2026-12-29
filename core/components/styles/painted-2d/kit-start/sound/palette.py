"""palette.py: the sound palette of the series {{brand}}. No sound yet: the build's sound lot fills it.

Every sound of the series as one function at one fixed level, so a video's sound.py is a short list of cues and the
episodes sound like one show. Synthesized with numpy and the core's sound library only (src/anim/audio/sfxlib.py,
palettelib.py): no samples, no recordings, no AI audio. Whether the character has a voice is on the character page
and on the order ("voice").

How a video uses it: its sound.py starts as a copy of src/anim/audio/sound_template.py, which finds this
folder by itself ({{sound}}, the "sound" of the kit card):
    m = Mix(dur=piece_duration(__file__), voice=brand_voice(__file__))
    s = Palette(m)
    ...                                 # one call per cue
    m.write(piece_wav(__file__))
    s.save_cues(__file__)               # the list cuecheck.py holds against the storyboard

Rules of a palette (the same for every series; palettelib.py holds them):
- One function per sound. Its level is fixed (LEVELS below); a call never takes a gain.
- One video may turn a hit DOWN, never up, and never a bed: s.trim("<sound>", -3.0) before the first cue.
- Every sound is seeded by its name (and `var`): the same call always makes the same sound.
- pan: -1 left … +1 right.
"""
import sys
from pathlib import Path

for _p in Path(__file__).resolve().parents:
    if (_p / "src/anim/audio/sfxlib.py").is_file():
        sys.path.insert(0, str(_p / "src/anim/audio"))
        break
from palettelib import PaletteBase  # noqa: E402

# the fixed level of each sound (the gain of its peak-1 signal in the Mix)
LEVELS = {}


class Palette(PaletteBase):
    LEVELS = LEVELS
    BEDS = ()                           # the names of the beds (a brook, the wind): a bed is never trimmed


# the sounds of the palette, in the order a demo plays them: (name, call(palette, at), plain words)
CATALOGUE = []
