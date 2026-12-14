#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
: >build/clips.txt
for s in {00..31}; do
    test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 build/scenes/$s.mp4)" = 360
    echo "file 'scenes/$s.mp4'" >>build/clips.txt
done
ffmpeg -nostdin -loglevel warning -y -f concat -safe 0 -i build/clips.txt -i build/master.wav -f ffmetadata -i build/chapters.ffmeta -map 0:v:0 -map 1:a:0 -map_metadata 2 -map_chapters 2 -c:v copy -c:a aac -b:a 192k -ar 48000 -metadata:s:a:0 language=zho -movflags +faststart build/Cangjie-1.0.6.mp4
