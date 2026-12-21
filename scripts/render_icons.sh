#!/usr/bin/env bash
# render the icon (docs/media/icon.svg and icons/mudita-maskable.svg) to the
# png sizes used by web, linux desktop, and legacy android launchers.
set -euo pipefail
cd "$(dirname "$0")/.."

render() {
  if command -v magick >/dev/null 2>&1; then
    magick -background none -density 384 "$1" -resize "${2}x${2}" "$3"
  else
    inkscape "$1" --export-type=png --export-width="$2" --export-height="$2" \
      --export-filename="$3" > /dev/null 2>&1
  fi
  echo "wrote $3"
}

render docs/media/icon.svg 32 web/favicon.png
render docs/media/icon.svg 192 web/icons/Icon-192.png
render docs/media/icon.svg 512 web/icons/Icon-512.png
render icons/mudita-maskable.svg 192 web/icons/Icon-maskable-192.png
render icons/mudita-maskable.svg 512 web/icons/Icon-maskable-512.png
render docs/media/icon.svg 256 linux/runner/resources/mudita.png
render icons/mudita-maskable.svg 48 android/app/src/main/res/mipmap-mdpi/ic_launcher.png
render icons/mudita-maskable.svg 72 android/app/src/main/res/mipmap-hdpi/ic_launcher.png
render icons/mudita-maskable.svg 96 android/app/src/main/res/mipmap-xhdpi/ic_launcher.png
render icons/mudita-maskable.svg 144 android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png
render icons/mudita-maskable.svg 192 android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png
