#!/bin/bash
# dioramacast setup.
#   setup.sh check            what is installed and what is missing (changes nothing)
#   setup.sh install          installs what is missing: Blender, the MPFB character add-on, the free CC0 MakeHuman
#                             packs (bodies, skins, hair, clothes), ffmpeg, a Python environment, the map shapes
#   setup.sh new 001-title    a new film folder, ready to work in, with a ./dc command
#   setup.sh demo             renders look stills of the example film (proves the install works)
#   setup.sh doctor           check, then the demo's first still
# Shared things live in ~/.dioramacast (Python, downloaded assets). Films live in $DIORAMACAST_VIDEOS
# (default ~/dioramacast-videos), one folder each. Nothing here needs an account.
set -e
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
SHARED="${DIORAMACAST_HOME:-$HOME/.dioramacast}"; VENV="$SHARED/venv"
FILMS="${DIORAMACAST_VIDEOS:-$HOME/dioramacast-videos}"
ok() { printf "  OK       %s\n" "$1"; }
no() { printf "  MISSING  %s\n" "$1"; MISSING=1; }
have() { command -v "$1" >/dev/null 2>&1; }
mkdir -p "$SHARED"
MH="https://files.makehumancommunity.org"
PACKS="asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip asset_packs/skins01/skins01_cc0.zip asset_packs/skins02/skins02_cc0.zip"

blender_bin() {
  for b in "${BLENDER:-}" "$(cat "$SHARED/blender" 2>/dev/null)" /Applications/Blender.app/Contents/MacOS/Blender \
           "$HOME/Applications/Blender.app/Contents/MacOS/Blender" "$(command -v blender 2>/dev/null)"; do
    [ -n "$b" ] && [ -x "$b" ] && { echo "$b"; return; }
  done
}
bver() { "$1" -b --version 2>/dev/null | awk '/^Blender/{print $2; exit}'; }
mpfb_data() { "$1" -b --python-expr "import bpy,os;print('MPFBDATA', os.path.join(bpy.utils.extension_path_user('bl_ext.blender_org.mpfb', create=True), 'data'))" 2>/dev/null | awk '/^MPFBDATA/{print substr($0,10)}'; }
pybin() {
  for p in python3.12 python3.11 python3.13 python3.10 python3; do
    if have $p && $p -c 'import sys; exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then echo $p; return; fi
  done
}

check() {
  MISSING=0; echo "dioramacast check ($(uname -s) $(uname -m))"
  B=$(blender_bin)
  if [ -n "$B" ]; then
    V=$(bver "$B"); M=${V%%.*}
    if [ "$M" -ge 5 ]; then ok "Blender $V ($B)"; echo "$B" > "$SHARED/blender"; else no "Blender 5.0 or newer (found $V)"; fi
    if "$B" -b --python-expr "import bl_ext.blender_org.mpfb;print('HASMPFB')" 2>/dev/null | grep -q HASMPFB; then ok "MPFB character add-on"; else no "MPFB character add-on"; fi
    D=$(mpfb_data "$B")
    if [ -d "$D/skins" ] && [ -d "$D/clothes" ]; then ok "MakeHuman CC0 packs"; else no "MakeHuman CC0 packs (bodies, skins, hair, clothes)"; fi
  else no "Blender 5.0 or newer"; no "MPFB character add-on"; no "MakeHuman CC0 packs"; fi
  have ffmpeg && ok "ffmpeg" || no "ffmpeg"
  if [ -x "$VENV/bin/python" ] && "$VENV/bin/python" -c "import numpy, PIL, faster_whisper" 2>/dev/null; then ok "Python packages (numpy, pillow, faster-whisper)"; else no "Python packages in $VENV"; fi
  [ -f "$SHARED/assets/maps/ne_50m_admin_0_countries.geojson" ] && ok "map shapes (Natural Earth)" || no "map shapes (Natural Earth)"
  echo "  films: $FILMS"
  [ "$MISSING" = 0 ] && echo "Everything is ready." || echo "Run: setup.sh install"
}

install_blender() {
  [ -n "$(blender_bin)" ] && return
  REL=$(curl -sfL https://download.blender.org/release/ | grep -oE 'Blender[0-9]+\.[0-9]+/' | sort -uV | tail -1)
  ARCH=$([ "$(uname -m)" = arm64 ] && echo arm64 || echo x64)
  F=$(curl -sfL "https://download.blender.org/release/$REL" | grep -oE "blender-[0-9.]+-macos-$ARCH\.dmg" | sort -uV | tail -1)
  [ -n "$F" ] || { echo "Could not find a Blender download. Install it from https://www.blender.org/download/ and run this again."; exit 1; }
  echo "downloading $F from download.blender.org (about 400 MB)"
  T=$(mktemp -d); curl -fL --progress-bar -o "$T/$F" "https://download.blender.org/release/$REL$F"
  SUM=$(curl -sfL "https://download.blender.org/release/$REL$(echo $F | sed -E 's/-macos.*//').sha256" | grep "$F" | cut -d' ' -f1)
  [ -n "$SUM" ] && [ "$SUM" = "$(shasum -a 256 "$T/$F" | cut -d' ' -f1)" ] && echo "checksum OK" || { echo "checksum does not match: stopping"; exit 1; }
  hdiutil attach -nobrowse -quiet "$T/$F" -mountpoint "$T/mnt"
  DEST=/Applications; [ -w /Applications ] || DEST="$HOME/Applications"; mkdir -p "$DEST"
  cp -R "$T/mnt/Blender.app" "$DEST/"; hdiutil detach -quiet "$T/mnt"; rm -rf "$T"
  echo "$DEST/Blender.app/Contents/MacOS/Blender" > "$SHARED/blender"
}

install() {
  [ "$(uname -s)" = Darwin ] || { echo "dioramacast is built and tested on a Mac only."; exit 1; }
  if ! have ffmpeg || [ -z "$(pybin)" ]; then
    if ! have brew; then
      echo "Homebrew is needed for ffmpeg and Python. It asks for your Mac password, so run it yourself:"
      echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
      echo "then run setup.sh install again."; exit 1
    fi
    have ffmpeg || brew install ffmpeg
    [ -n "$(pybin)" ] || brew install python@3.12
  fi
  install_blender
  B=$(blender_bin); echo "$B" > "$SHARED/blender"; echo "Blender: $B"
  "$B" -b --python-expr "import bl_ext.blender_org.mpfb;print('HASMPFB')" 2>/dev/null | grep -q HASMPFB || {
    echo "installing the MPFB character add-on from extensions.blender.org"
    "$B" --online-mode -c extension sync >/dev/null
    "$B" --online-mode -c extension install -s -e mpfb | tail -1; }
  D=$(mpfb_data "$B"); mkdir -p "$D"
  if ! { [ -d "$D/skins" ] && [ -d "$D/clothes" ]; }; then
    T=$(mktemp -d)
    for p in $PACKS; do echo "downloading MakeHuman pack $(basename $p) (CC0)"; curl -fL --progress-bar --retry 3 -o "$T/$(basename $p)" "$MH/$p"; unzip -qo "$T/$(basename $p)" -d "$D"; done
    rm -rf "$T"
  fi
  [ -x "$VENV/bin/python" ] || { echo "creating the Python environment in $VENV"; "$(pybin)" -m venv "$VENV"; }
  "$VENV/bin/python" -m pip install -q --upgrade pip
  "$VENV/bin/python" -m pip install -q numpy pillow faster-whisper
  "$VENV/bin/python" "$SKILL/scripts/fetch.py" maps
  check
}

helper() { sed "s#SKILLDIR#$SKILL#" "$SKILL/scripts/dc" > "$1/dc"; chmod +x "$1/dc"; }

new() {
  [ -n "$1" ] || { echo "usage: setup.sh new 001-title"; exit 1; }
  D="$FILMS/$1"; [ -e "$D" ] && { echo "$D already exists"; exit 1; }
  mkdir -p "$D"/{voice,data,out}
  cp -R "$SKILL/templates/project/." "$D/"
  helper "$D"; echo "$D"
}

demo() {
  D="$FILMS/000-demo"
  if [ ! -e "$D" ]; then mkdir -p "$D/voice" "$D/out"; cp -R "$SKILL/examples/banco-central/." "$D/"; mv "$D/script.txt" "$D/voice/"; helper "$D"; fi
  "$VENV/bin/python" "$SKILL/scripts/fetch.py" list "$D/assets.json" >/dev/null
  "$D/dc" stills 0.6 "$@"
  echo "open $D/out/sheet-01.jpg"
}

case "$1" in
  check) check;; install) install;; new) new "$2";; demo) shift; demo "$@";;
  doctor) check; demo 01_hole 19_avenue;;
  *) sed -n '2,11p' "$0";;
esac
