#!/bin/bash
# render.sh PROJECT [SHOT...]   every frame, one Blender at a time, skipping what is already on disk. Safe to stop and
# start again. Run it as:  nohup render.sh PROJECT > PROJECT/out/render.log 2>&1 &
D="$(cd "$(dirname "$0")/.." && pwd)"; P="$(cd "$1" && pwd)"; shift
H="${DIORAMACAST_HOME:-$HOME/.dioramacast}"
B="$(cat "$H/blender" 2>/dev/null || cat "$HOME/.realcast/blender" 2>/dev/null || echo /Applications/Blender.app/Contents/MacOS/Blender)"
SC="${SCALE:-100}"; SM="${SAMPLES:-12}"
ALL="$*"
[ -z "$ALL" ] && ALL="$(sed -n "s/^    ('\([0-9][0-9a-z_]*\)'.*/\1/p" "$P/shots.py")"
mkdir -p "$P/out/frames"
START=$(date +%s)
for s in $ALL; do
  for try in 1 2; do
    nice -n 5 "$B" -b -P "$D/engine/run.py" -- "$P" "$s" --scale "$SC" --samples "$SM" > "$P/out/frames/$s.log" 2>&1
    grep -q "^DONE" "$P/out/frames/$s.log" && break
    echo "retry $s"
  done
  grep "^DONE" "$P/out/frames/$s.log" || { echo "FAIL $s"; grep -A12 Traceback "$P/out/frames/$s.log" | tail -8; }
  echo "elapsed $(( ($(date +%s) - START) / 60 )) min"
done
echo ALLDONE
