#!/bin/sh
# Make the two reference files the generators read, using macOS's built-in `sips`.
# Usage: ./prepare.sh path/to/sunflowers-reference.jpg
# The reference is the National Gallery's photograph of Van Gogh's Sunflowers (1888), 1400×1775 or larger.
set -e
cd "$(dirname "$0")"
[ -f "$1" ] || { echo "usage: $0 path/to/sunflowers-reference.jpg" >&2; exit 1; }
mkdir -p build
sips -z 710 560 -s format bmp "$1" --out build/ref560.bmp >/dev/null
sips -z 284 224 -s format jpeg -s formatOptions 80 "$1" --out build/ref_thumb.jpg >/dev/null
echo "wrote build/ref560.bmp and build/ref_thumb.jpg"
