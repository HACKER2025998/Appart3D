#!/usr/bin/env bash
# Convertit les ciels HDR de Poly Haven en images WebP pour la visite 3D (public/sky). Demande ImageMagick 7.
# Usage : studio/skies.sh  (après studio/fetch_assets.py)
set -e
cd "$(dirname "$0")/.."
src="${STUDIO_CACHE:-$HOME/.cache/appart3d-studio}/assets/hdris"
for f in ballito_rocky_beach:1.8 ingwe_beach_sunny:1.9 sunny_rose_garden:1.5; do
  name=${f%%:*} gain=${f##*:}
  magick "$src/$name.hdr" -evaluate multiply "$gain" -clamp -set colorspace RGB -colorspace sRGB -depth 8 -quality 84 "public/sky/$name.webp"
done
