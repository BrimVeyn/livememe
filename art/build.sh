#!/bin/sh
# ./build.sh pigeon|brigitte: renders every frame and packs them into app/<name>.webp,
# 8 columns of 384 px cells, clips in the order below (KINDS in app/src/pest.ts reads the
# same layout). One to two minutes on a Mac.
set -e
cd "$(dirname "$0")"
case "$1" in
  pigeon) clips="walk idle fly dead feather" ;;
  brigitte) clips="walk smoke dead butt" ;;
  *) echo "usage: $0 pigeon|brigitte"; exit 1 ;;
esac
out=$(mktemp -d)
blender -b -P "$1.py" -- "$out" "" 384 > "$out/log" 2>&1
set -- "$1" $(for c in $clips; do ls "$out/${c}"_*.png; done)
name=$1; shift
magick montage "$@" -background none -geometry 384x384+0+0 -tile 8x "$out/sheet.png"
magick "$out/sheet.png" -quality 88 -define webp:method=6 "../app/$name.webp"
echo "$name: $# frames"
rm -r "$out"
