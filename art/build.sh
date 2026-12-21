#!/bin/sh
# Renders the pigeon and packs every frame into app/pigeon.webp:
# 8 columns of 384 px cells, clips in the order walk 16, idle 24, fly 12, dead 1, feather 1
# (app/src/pest.ts reads the same layout). About 3 minutes on a Mac.
set -e
cd "$(dirname "$0")"
out=$(mktemp -d)
blender -b -P pigeon.py -- "$out" "" 384 > "$out/log" 2>&1
ls "$out"/walk_*.png "$out"/idle_*.png "$out"/fly_*.png "$out"/dead_*.png "$out"/feather_*.png > /dev/null
magick montage "$out"/walk_*.png "$out"/idle_*.png "$out"/fly_*.png "$out"/dead_*.png "$out"/feather_*.png \
  -background none -geometry 384x384+0+0 -tile 8x "$out/sheet.png"
magick "$out/sheet.png" -quality 88 -define webp:method=6 ../app/pigeon.webp
rm -r "$out"
