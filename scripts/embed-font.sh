#!/bin/sh
# Writes src/pages/css/font.css: Archivo cut to the weights, widths and characters the site uses, built into
# every page so the first visit shows it. Run it again after changing a weight, a width or the characters below.
# Needs fontTools with Brotli: python3 -m venv /tmp/font && /tmp/font/bin/pip install fonttools brotli
# Usage: PATH="/tmp/font/bin:$PATH" scripts/embed-font.sh
set -eu
cd "$(dirname "$0")/../src/pages"

characters="U+20-7E,U+A0,U+A9,U+AB,U+AE,U+B7,U+BB,U+D7,U+2013-2014,U+2018-2019,U+201C-201D,U+2022,U+2026,U+2122,U+2191,U+2193,U+2212"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

fonttools varLib.instancer fonts/archivo-latin-variable.woff2 wght=400:700 wdth=100:116 -o "$work/cut.ttf" -q
pyftsubset "$work/cut.ttf" --unicodes="$characters" --flavor=woff2 --output-file="$work/cut.woff2"

cat > css/font.css <<CSS
/* Written by scripts/embed-font.sh. Do not edit by hand. */
@font-face {
  font-family: "Archivo";
  src: url("data:font/woff2;base64,$(base64 < "$work/cut.woff2" | tr -d '\n')") format("woff2");
  font-style: normal;
  font-weight: 400 700;
  font-stretch: 100% 116%;
  font-display: block;
  unicode-range: $characters;
}
CSS
