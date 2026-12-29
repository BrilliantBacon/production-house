#!/usr/bin/env bash
# finish.sh: picture + sound (+ captions) → platform-ready MP4: H.264 yuv420p, AAC 48 kHz stereo, faststart.
# usage: src/video/finish.sh <video.mp4 | frames/f%05d.jpg> <audio.wav | -> <captions.ass | -> <out.mp4> [fps=24]
#        src/video/finish.sh - <audio.wav> - <out.m4a>       the sound alone, as it will sound in the film (finish.py --sound-only)
#   A frames pattern (contains %) reads an image sequence at [fps]. '-' skips the sound (silent file) or the captions.
#   Picture: NVENC on the GPU when it works here, else libx264 on the CPU. ENCODER=libx264 or ENCODER=h264_nvenc
#            forces one.
#   Sound:   src/video/loudness.py: −14 LUFS with the true peak ≤ −2 dBTP by one fixed gain (linear), plus a
#            true-peak limiter when the gain alone would push the peaks over; it checks an AAC copy made with the
#            settings below. The sound is padded with silence or cut to the picture's length (the picture wins).
#            Refused first (exit 1, nothing made) when it is non-commercial: from a folder whose name says NONCOMMERCIAL
#            (or a copy), or the piece's sound.py names such a folder or a non-commercial model (common.sh sound_guard).
#   Colours: BT.709, named in the file (matrix, primaries, transfer, range).
#   Captions: burned in with libass, with the brand's fonts: components/brands/<id>/fonts from the captions file's
#            "Brand: <id>" line ($FONTSDIR wins). Every word only through ASS (never drawtext).
# Output: notes on stderr; ONE JSON line on stdout (src/video/measure.py): out, duration_s, frames, fps, size, bytes,
#   lufs, tp_db, frame0, median, frame0_ratio, frame0_pass, then encoder, colour, captions, fontsdir, sound{…}.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
[[ $# -ge 4 && $# -le 5 ]] || die "usage: finish.sh <video.mp4 | frames/f%05d.jpg> <audio.wav | -> <captions.ass | -> <out.mp4> [fps=24]"
IN=$1; AUD=$2; ASS=$3; OUT=$4; FPS=${5:-24}
[[ $FPS =~ ^[0-9]+([./][0-9]+)?$ ]] || die "fps \"$FPS\": a number, e.g. 24"
[[ $IN == *%* || -f $IN || ( $IN == - && $AUD != - && $OUT == *.m4a ) ]] || die "no picture: $IN"
sound_guard "$AUD" "$OUT"   # before anything reads the sound
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

# the sound alone: the same loudness and the same AAC as in the film (an AAC sound without a picture needs no padding)
if [[ $IN == - ]]; then
  [[ -f $AUD ]] || die "no sound file: $AUD"
  SOUND=$(python3 "$ROOT/src/video/loudness.py" "$AUD" "$TMP/sound.wav") || die "loudness.py failed on $AUD"
  ffmpeg -hide_banner -loglevel error -y -i "$TMP/sound.wav" -vn -c:a aac -b:a 192k -aac_pns 0 -ar 48000 -ac 2 -movflags +faststart "$OUT"
  echo "finish.sh: wrote $OUT (the sound alone)" >&2
  printf '{"out": "%s", "sound": %s}\n' "$OUT" "$SOUND"
  exit 0
fi

# picture
inv=(); [[ $IN == *%* ]] && inv=(-framerate "$FPS"); inv+=(-i "$IN")
ENC=${ENCODER:-}
if [[ -z $ENC ]]; then
  if ffmpeg -hide_banner -v error -f lavfi -i color=c=black:s=256x256:r=24:d=0.2 -c:v h264_nvenc -f null - 2>/dev/null
  then ENC=h264_nvenc; else ENC=libx264; echo "finish.sh: NVENC is not working here: using libx264" >&2; fi
fi
case $ENC in
  h264_nvenc) venc=(-c:v h264_nvenc -preset p7 -cq 19) ;;
  libx264)    venc=(-c:v libx264 -preset slow -crf 18) ;;
  *) die "ENCODER=$ENC: use h264_nvenc or libx264" ;;
esac

# sound
ina=(); outa=(-an); SOUND=""
if [[ $AUD != - ]]; then
  [[ -f $AUD ]] || die "no sound file: $AUD"
  SOUND=$(python3 "$ROOT/src/video/loudness.py" "$AUD" "$TMP/sound.wav") || die "loudness.py failed on $AUD"
  ina=(-i "$TMP/sound.wav")
  # the AAC settings must stay the same as AAC in loudness.py (its check predicts this encode sample for sample)
  outa=(-map 0:v:0 -map 1:a:0 -af apad -c:a aac -b:a 192k -aac_pns 0 -ar 48000 -ac 2 -shortest)
fi

# colours: the drawn pictures come in the matrix of a JPEG (BT.601). An HD player that does not read the tag takes BT.709 for
# granted and shows the colours a little otherwise than they were drawn. So the file is made in BT.709, and
# says so: matrix, primaries, transfer and range (vcheck.py looks at them).
colour="scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p"
tags=(-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv)

# captions
vf=(-vf "$colour"); FD=""; CAP=""
if [[ $ASS != - ]]; then
  [[ -f $ASS ]] || die "no captions file: $ASS"
  CAP=$ASS; FD=$(fontsdir "$ASS")
  filter_path_ok "$ASS"; [[ -z $FD ]] || filter_path_ok "$FD"
  vf=(-vf "ass=filename=$ASS${FD:+:fontsdir=$FD},$colour")   # before the colours: libass paints in the drawn pictures' own matrix
fi

ffmpeg -hide_banner -loglevel error -y "${inv[@]}" "${ina[@]}" "${outa[@]}" "${vf[@]}" \
  "${venc[@]}" -pix_fmt yuv420p "${tags[@]}" -movflags +faststart "$OUT"
echo "finish.sh: wrote $OUT ($ENC)" >&2
python3 "$ROOT/src/video/measure.py" "$OUT" encoder="$ENC" colour=bt709 captions="$CAP" fontsdir="$FD" sound="$SOUND"
