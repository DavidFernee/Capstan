#!/bin/sh
# Makes OUT.wav, the charge going over somebody who stands in its way, from what programs/hoofbeats.cap prints:  hoofbeats.sh PROGRAM GROUND LASTS OUT.wav
# Capstan has no module here that may write a sound file (lib/halyard/wave_write.cap is in draft #1247), so Python packs the numbers. It changes nothing but
# their size: 2.5 pascals is full scale on every ground, so one ground can be compared with another.
set -eu
python3 -I -S "$(dirname "$0")/../../../bin/capstan-launch" "$1" "$2" "$3" | python3 -I -c '
import array, sys, wave
v = array.array("h")
for line in sys.stdin:
    for x in line.split():
        p = round(int(x) * 32767 / 2500000)
        if abs(p) > 32767: sys.exit("too loud for the file")
        v.append(p)
if not v: sys.exit("the program printed no sound")
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(v.tobytes()); w.close()' "$4"
