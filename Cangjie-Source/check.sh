#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build tests
cjc --version 2>&1 | tee tests/compiler.txt
grep -q '1\.0\.6 ' tests/compiler.txt
for demo in hello counter list index grid twice cell cube; do
    args=("examples/$demo.cj")
    if [[ $demo == cube ]]; then args=(-p examples/cube); fi
    cjc "${args[@]}" -o "build/$demo"
    "build/$demo" > "tests/$demo.out"
    head -n 12 "tests/$demo.out"
done
python3 film/check.py
