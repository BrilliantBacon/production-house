# common.sh: helpers shared by finish.sh and still.sh (sourced, not run).
# The project they work in: the folder they were called through (a project's link to the core), else the project one stands in (its link must
# lead to these very tools), else the folder they lie in (the core, or a plain copy). The same rule as src/common/projectlib.py here().
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
if [[ ! -f $ROOT/series.json ]]; then
  d=$PWD
  while [[ $d != / && ! ( -f $d/series.json && $d/src -ef $ROOT/src ) ]]; do d=$(dirname "$d"); done
  [[ $d == / ]] || ROOT=$d
fi
die() { echo "$(basename "$0"): $*" >&2; exit 1; }
# The fonts folder for libass: $FONTSDIR if set, else the captions file's "Brand: <id>" line → components/brands/<id>/fonts.
# Prints nothing when neither applies (libass then uses the system fonts).
fontsdir() {
  if [[ -n ${FONTSDIR:-} ]]; then echo "$FONTSDIR"; return; fi
  local b; b=$(sed -n 's/^Brand:[[:space:]]*\([a-z0-9-]*\).*/\1/p' "$1" | head -1)
  if [[ -n $b && -d $ROOT/components/brands/$b/fonts ]]; then echo "$ROOT/components/brands/$b/fonts"; fi
}
# ffmpeg filter options can't take these characters in a path (without escaping): stop early with a clear message.
filter_path_ok() { if [[ $1 == *[:,\;\'\[\]\\]* ]]; then die "path has a character ffmpeg filters can't take: $1"; fi; }
# "PlayResX PlayResY" of an ASS file.
play_res() { echo "$(sed -n 's/^PlayResX:[[:space:]]*\([0-9]*\).*/\1/p' "$1" | head -1) $(sed -n 's/^PlayResY:[[:space:]]*\([0-9]*\).*/\1/p' "$1" | head -1)"; }

# ---------- non-commercial sound never reaches a piece (components/rules.md F8; maker check M12) ----------
# What was only tried lies in a folder ref/<name>-NONCOMMERCIAL/ of the project. These words in a name mean a non-commercial licence.
NC_WORDS='noncommercial|audioldm|musicgen'
# The piece folder (the one with piece.md) that holds a file: its own folder or up to two folders above (renders/…).
piece_of() {
  local d; d=$(cd "$(dirname "$1")" 2>/dev/null && pwd -P) || return 0
  for _ in 1 2 3; do if [[ -f $d/piece.md ]]; then echo "$d"; return 0; fi; d=$(dirname "$d"); done
}
# sound_guard <sound file | -> <out file>: stop (exit 1) when the sound is in a folder whose name says NONCOMMERCIAL (or a
# byte-for-byte copy of a file in ref/<name>-NONCOMMERCIAL/), or when the piece's sound.py (or another .py at the top of the
# piece folder) names such a folder or a non-commercial model: NONCOMMERCIAL, audioldm, musicgen (any case).
sound_guard() {
  local aud=$1 out=$2 real h f p hit why=" Non-commercial sound never goes in a piece (components/rules.md F8; maker check M12)."
  if [[ $aud != - ]]; then
    real=$(realpath -e -- "$aud" 2>/dev/null) || die "no sound file: $aud"
    if [[ ${real,,} == *noncommercial* ]]; then
      die "refused: the sound $aud is from a folder that says NONCOMMERCIAL.$why"
    fi
    h=$(sha1sum < "$real" | cut -c1-40)
    for f in "$ROOT"/ref/*NONCOMMERCIAL*/*; do
      if [[ -f $f && $(sha1sum < "$f" | cut -c1-40) == "$h" ]]; then
        die "refused: the sound $aud is a copy of ${f#"$ROOT"/}.$why"
      fi
    done
  fi
  while IFS= read -r p; do
    [[ -n $p ]] || continue
    for f in "$p"/*.py; do
      [[ -f $f ]] || continue
      hit=$(grep -niE -m1 "$NC_WORDS" "$f" || true)
      [[ -z $hit ]] || die "refused: $f names non-commercial sound (line ${hit%%:*}: ${hit#*:}).$why Remove it, then make the sound again."
    done
  done < <({ [[ $aud != - ]] && piece_of "$aud"; piece_of "$out"; } | sort -u)
}
