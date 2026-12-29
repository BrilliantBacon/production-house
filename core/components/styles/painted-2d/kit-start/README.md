# What a new kit in the style `painted-2d` starts with

`python3 src/prod/openkit.py <brand>` (VP0 `open_kit`) copies these files into the new kit, once. From then on they are that series' own files: a series changes its own copy, never this folder.

| File | What it is |
|---|---|
| `style/captions-short.ass`, `captions-long.ass`, `captions-photo.ass` | the caption styles of the three formats (the style names `Hook`, `Sub`, `Punch`, `Other`): a start. A series that wants its own letters changes the font, the sizes and the colours in its own copy |
| `fonts/` | the font those styles name: Lilita One, under the SIL Open Font Licence (`OFL-LilitaOne.txt`; from the Google Fonts collection, December 2026): free to use in a video. It has the letters of the languages of Western and Central Europe; a language it has no letters for brings its own font |
| `sound/palette.py` | a sound palette with no sound yet, built on the shared `src/anim/audio/palettelib.py`. The build's sound lot fills it |

The card, the asset register, the manual and the list of old frames are written by the program itself (they carry the brand's code).
