#!/bin/bash
# Renders the site's pictures and writes the responsive WebP files. See README.md.
#   render/render.sh                 every scene
#   render/render.sh road stage0     only these
#   SKIP_RENDER=1 render/render.sh   only convert the PNGs that are already in $PNG_DIR
set -euo pipefail
cd "$(dirname "$0")/.."
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
png="${PNG_DIR:-render/png}"
out=src/pages/img/scenes
mkdir -p "$png" "$out"

# scene, width, height, samples, WebP widths
while read -r scene width height samples widths; do
  if [ $# -gt 0 ] && [[ " $* " != *" $scene "* ]]; then continue; fi
  if [ -z "${SKIP_RENDER:-}" ]; then
    "$blender" -b --factory-startup --python-exit-code 1 -P render/scenes.py -- "$scene" "$width" "$height" "$samples" "$PWD/$png/$scene.png" > /dev/null
  fi
  for w in $widths; do
    cwebp -quiet -q 80 -alpha_q 85 -m 6 -resize "$w" 0 "$png/$scene.png" -o "$out/$scene-$w.webp"
  done
done <<'SCENES'
road 2880 1215 220 1700 2880
road-tall 1200 1200 200 480 800 1200
stage0 1600 1000 180 600 1000 1600
stage1 1600 1000 180 600 1000 1600
stage2 1600 1000 180 600 1000 1600
stage3 1600 1000 180 600 1000 1600
blend-rules 1200 800 180 600 1200
blend-ai 1200 800 180 600 1200
blend-both 1200 800 180 600 1200
knurl 2880 1080 200 1400 2880
joint 2400 1000 200 800 1400 2400
arches 1600 1000 180 600 1000 1600
table 1600 1000 180 600 1000 1600
bridge 1600 1000 180 600 1000 1600
business-health 1200 800 160 400 800 1200
business-money 1200 800 160 400 800 1200
business-make 1200 800 160 400 800 1200
business-move 1200 800 160 400 800 1200
business-home 1200 800 160 400 800 1200
business-group 1200 800 160 400 800 1200
guide-group 1600 1000 180 600 1000 1600
guide-gap 1600 1000 180 600 1000 1600
guide-beam 1600 1000 180 600 1000 1600
guide-steps 1600 1000 180 600 1000 1600
guide-hub 1600 1000 180 600 1000 1600
guide-copies 1600 1000 180 600 1000 1600
guide-names 1600 1000 180 600 1000 1600
guide-crooked 1600 1000 180 600 1000 1600
guide-fifth 1600 1000 180 600 1000 1600
guide-portion 1600 1000 180 600 1000 1600
guide-train 1600 1000 180 600 1000 1600
leather 2400 900 200 1200 2400
SCENES
