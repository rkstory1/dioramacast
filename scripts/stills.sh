#!/bin/bash
# stills.sh PROJECT [SCALE] [AT] [SHOT...]   look stills, one Blender at a time. Logs to PROJECT/out/stills.log
D="$(cd "$(dirname "$0")/.." && pwd)"; P="$(cd "$1" && pwd)"; SC="${2:-50}"; AT="${3:-0.6}"; shift 3 2>/dev/null || shift $#
B="$(cat "${DIORAMACAST_HOME:-$HOME/.dioramacast}/blender" 2>/dev/null || cat "$HOME/.realcast/blender" 2>/dev/null || echo /Applications/Blender.app/Contents/MacOS/Blender)"
PY="${DIORAMACAST_HOME:-$HOME/.dioramacast}/venv/bin/python"
ALL="$*"
[ -z "$ALL" ] && ALL="$(grep -oE "\('[0-9]{2}[a-z0-9_]*', " "$P/shots.py" | tr -d "(', ")"
mkdir -p "$P/out/stills"
for s in $ALL; do
  nice -n 5 "$B" -b -P "$D/engine/run.py" -- "$P" "$s" --stills "$AT" --scale "$SC" --samples 12 > "$P/out/stills/$s.log" 2>&1
  if grep -q "^STILL" "$P/out/stills/$s.log"; then grep "^STILL" "$P/out/stills/$s.log" | tail -1; else echo "FAIL $s"; grep -A12 Traceback "$P/out/stills/$s.log" | tail -8; fi
done
echo ALLDONE
