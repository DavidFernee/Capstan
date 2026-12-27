#!/bin/sh
# Redoutable's topsails, all the frames of her last minute: build/redcloth0.k7 and on. After build_packs.py has made build/pack.c.
set -eu
cd "$(dirname "$0")/../build"
sed -E 's/^static (cv_St_Hung\*|cv_St_Log_\*) (cv_fn_sails_hung|cv_fn_founder)(\(.*\));$/static \1 \2\3;static \1 \2_afresh\3;/;t
s/^static (cv_St_Hung\*|cv_St_Log_\*) (cv_fn_sails_hung|cv_fn_founder)(\(.*\))$/static \1 \2_afresh\3/' pack.c > pack_cloth.c
cc -O2 -std=gnu11 -w -I../../../runtime -I. -o topsails ../tests/topsails.c && ./topsails "${1:-0}" "${2:-1296}"
