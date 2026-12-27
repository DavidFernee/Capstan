#!/bin/sh
# Browser build: the host's own C core and shaders, compiled to WebAssembly.
set -eu
cd "$(dirname "$0")"; python3 tools/embed.py; mkdir -p build/web
emcc -O3 -o build/web/k7web.js web/k7_web.c host/k7_core.c host/k7_admit.c -s MIN_WEBGL_VERSION=2 -s MAX_WEBGL_VERSION=2 -s SINGLE_FILE=1 -s MODULARIZE=1 -s EXPORT_NAME=K7 -s INITIAL_MEMORY=67108864 -s ALLOW_MEMORY_GROWTH=1 -s ENVIRONMENT=web -s EXPORTED_FUNCTIONS=_malloc,_free,_main -s EXPORTED_RUNTIME_METHODS=GL,UTF8ToString
cp web/index.html build/web/
for s in enterprize alma westgate bay; do python3 tools/shrink.py build/$s.k7 | gzip -9n | base64 -w 120 > build/web/$s.k7.txt; done
