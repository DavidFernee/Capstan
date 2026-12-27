#!/bin/sh
# The Halyard example as WebAssembly, build/halyard-viewer.wasm.
# Capstan to C by capstanc (make build/capstanc), C to WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../.."; H=lib/halyard; E=examples/halyard; mkdir -p build
./build/capstanc build --strict -o build/halyard-viewer.c $H/picture.cap $H/inflate.cap $H/png_read.cap $H/jpeg_read.cap $H/gif_read.cap $H/still.cap $H/sound.cap $H/flac_read.cap $H/pack.cap $H/png_write.cap $H/jpeg_write.cap $H/flac_write.cap $H/rebuild.cap $H/video.cap $H/vp9_tables.cap $H/vp9_bits.cap $H/vp9_head.cap $H/vp9_turn.cap $H/vp9_guess.cap $H/vp9_block.cap $H/vp9_smooth.cap $H/vp9_read.cap $H/webm_read.cap $H/opus_tables.cap $H/opus_bits.cap $H/opus_shape.cap $H/opus_bands.cap $H/opus_share.cap $H/opus_turn.cap $H/opus_tones.cap $H/voice_tables.cap $H/voice_read.cap $H/voice_form.cap $H/voice_sound.cap $H/opus_mix.cap $H/opus_read.cap $H/pace.cap $H/film.cap $E/viewer.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -DCAP_PROGRAM_ENTRY= -I $E/web -I build -o build/halyard-viewer.wasm $E/web/door.c -Wl,--strip-all
