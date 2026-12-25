#!/bin/sh
# Build the material table with both compiler back ends, require the same text from each, and write it for the shaders.
# With --check, only say whether the committed table is current.
set -e
H=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$H/build"; R=$(cd "$H/../.." && pwd); S=$(python3 "$H/sources.py" materials); cd "$R"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$H/build/materials-native" $S; chmod +x "$H/build/materials-native"
build/capstanc build --strict --release --root . -o "$H/build/materials.c" $S; cc -O2 -std=gnu11 -Iruntime "$H/build/materials.c" -o "$H/build/materials-c"
"$H/build/materials-native" > "$H/build/materials.glsl"; "$H/build/materials-c" | cmp - "$H/build/materials.glsl"
if [ "$1" = --check ]; then cmp "$H/build/materials.glsl" "$H/shaders/materials.glsl" && echo "PASS: the material table is current, and the same from both back ends"; else cp "$H/build/materials.glsl" "$H/shaders/materials.glsl"; fi
