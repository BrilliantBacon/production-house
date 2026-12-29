#!/usr/bin/env bash
# still.sh: ONE photo panel: picture (PNG) + captions (ASS) → PNG master + JPG for upload. One command per panel.
# usage: src/video/still.sh <picture.png> <captions.ass | -> <out_base> [crop=W:H:X:Y]
#   writes <out_base>.png (the master, text burned in) and <out_base>.jpg (the upload copy: sRGB, quality ≈ 95).
#   crop: cut the picture BEFORE the text goes on, e.g. 1080:1350:0:300 = a 4:5 frame from a 9:16 render.
#   The captions file's PlayResX × PlayResY must equal the (cropped) picture size (else libass would rescale the text):
#   use components/brands/<brand>/style/captions-photo.ass (1080×1350). Every event starts at 0:00:00.00.
#   Fonts: $FONTSDIR, else the captions file's "Brand: <id>" line → components/brands/<id>/fonts. '-' = no text.
#   Prints one JSON line (it parses with json.loads): png, jpg, size, crop, captions, fontsdir, jpg_quality.
# example (a photo piece; picture from: node render.mjs --piece=<id> --stills):
#   src/video/still.sh <piece>/renders/stills/p01.png <piece>/captions-p01.ass <piece>/renders/p01 1080:1350:0:300
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
[[ $# -ge 3 ]] || { sed -n '2,12p' "$0"; exit 1; }
IN=$1; ASS=$2; OUT=$3; CROP=${4:-}
[[ -f $IN ]] || die "no picture: $IN"
IFS=x read -r W H < <(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$IN")
vf=()
if [[ -n $CROP ]]; then
  [[ $CROP =~ ^([0-9]+):([0-9]+):([0-9]+):([0-9]+)$ ]] || die "crop must be W:H:X:Y, e.g. 1080:1350:0:300"
  cw=${BASH_REMATCH[1]}; ch=${BASH_REMATCH[2]}; cx=${BASH_REMATCH[3]}; cy=${BASH_REMATCH[4]}
  (( cx + cw <= W && cy + ch <= H )) || die "crop $CROP is outside the ${W}x${H} picture"
  vf+=("crop=$cw:$ch:$cx:$cy"); W=$cw; H=$ch
fi
FD=""
if [[ $ASS != - ]]; then
  [[ -f $ASS ]] || die "no captions file: $ASS"
  read -r PX PY < <(play_res "$ASS")
  [[ $PX == "$W" && $PY == "$H" ]] || die "$ASS has PlayRes ${PX}x${PY}, but the picture is ${W}x${H}: use the captions header made for this size"
  FD=$(fontsdir "$ASS"); filter_path_ok "$ASS"; [[ -z $FD ]] || filter_path_ok "$FD"
  vf+=("ass=filename=$ASS${FD:+:fontsdir=$FD}")
fi
mkdir -p "$(dirname "$OUT")"
fx=(); if ((${#vf[@]})); then fx=(-vf "$(IFS=,; echo "${vf[*]}")"); fi
ffmpeg -hide_banner -loglevel error -y -i "$IN" "${fx[@]}" -frames:v 1 -update 1 -pix_fmt rgb24 "$OUT.png"
# JPG: full-range YCbCr 4:4:4 (sharp coloured text edges), no colour profile = sRGB. -q:v 2 measured ≈ IJG quality 94.
ffmpeg -hide_banner -loglevel error -y -i "$OUT.png" -frames:v 1 -update 1 -q:v 2 -pix_fmt yuvj444p "$OUT.jpg"
python3 -c 'import json,sys; a=sys.argv; print(json.dumps({"png": a[1], "jpg": a[2], "size": [int(a[3]), int(a[4])], "crop": a[5] or None, "captions": None if a[6] == "-" else a[6], "fontsdir": a[7] or None, "jpg_quality": "ffmpeg -q:v 2 (about IJG 94)"}))' \
  "$OUT.png" "$OUT.jpg" "$W" "$H" "$CROP" "$ASS" "$FD"
