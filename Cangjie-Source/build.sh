#!/usr/bin/env bash
# Full build by default. Scene selection, e.g. bash build.sh 0 31, uses the existing other scenes.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p build
if [ "${CHECK_CJ:-0}" = 1 ]; then bash check.sh; else python3 film/check.py; fi
g++ -O3 -ffast-math -std=c++17 -fPIC -shared film/optic.cpp -o build/optic.so
python3 film/sound.py
ffmpeg -loglevel error -y -i build/premaster.wav -af "loudnorm=I=-15:TP=-3.5:LRA=9" -ar 48000 -c:a pcm_s24le build/master.wav
python3 film/render.py "$@"
bash mux.sh
