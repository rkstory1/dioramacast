#!/bin/bash
# film.sh PROJECT   the whole film from a finished plan: every frame (resumable), the sound, the grade and labels, one
# file with sound, a phone copy, a flash check. Long: start it as  nohup film.sh PROJECT > PROJECT/out/film.log 2>&1 &
set -e
D="$(cd "$(dirname "$0")/.." && pwd)"; P="$(cd "$1" && pwd)"
PY="${DIORAMACAST_HOME:-$HOME/.dioramacast}/venv/bin/python"
mkdir -p "$P/out"
"$D/scripts/render.sh" "$P"
"$PY" "$D/scripts/sound.py" "$P"
"$PY" "$D/scripts/finish.py" "$P"
ffmpeg -v error -y -i "$P/out/picture.mp4" -i "$P/out/mix.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart "$P/out/film-1080p.mp4"
ffmpeg -v error -y -i "$P/out/film-1080p.mp4" -vf scale=1280:-2 -c:v libx264 -preset slow -crf 25 -maxrate 2600k -bufsize 5200k -c:a aac -b:a 128k -movflags +faststart "$P/out/film-phone.mp4"
"$PY" "$D/scripts/flicker.py" "$P/out/film-1080p.mp4"
ls -lh "$P/out/film-1080p.mp4" "$P/out/film-phone.mp4"
echo FILMDONE
