"""Cuts one actor's recording into spoken captions for the page. The recordings, and what this writes, are not in the repository.
   voices.py CUTS.txt OUT-FOLDER      each line of CUTS: NAME RECORDING FROM TO HOW   (seconds; HOW is whisper, low, say or shout)
A clip is called by its caption's number; see speak() in web/field.js."""
import json, subprocess, sys
import numpy as np
SR = 48000
LEVEL = {'whisper': -25.0, 'low': -21.5, 'say': -18.5, 'shout': -14.5}   # how loud the speech itself is, in dB
def sound(path):
    # Read without rounding, since a shout goes over the top; mend what the microphone cut off; take out rumble and a little of the room.
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-af', 'volume=-8dB,adeclip=threshold=4:arorder=10,highpass=f=75,afftdn=nr=8:nf=-52', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<f4').astype(float)
def loud(x):
    f = np.sqrt((x[:len(x) // 960 * 960].reshape(-1, 960) ** 2).mean(1)); f = f[f > f.max() * .1]; return 20 * np.log10(np.sqrt((f ** 2).mean()))
have, reel, listing, at = {}, [], [], 0
for line in open(sys.argv[1]):
    if not line.strip() or line[0] == '#': continue
    name, path, a, b, how = line.split(); x = have.setdefault(path, sound(path) if path not in have else None)
    c = x[max(0, int((float(a) - .07) * SR)):int((float(b) + .16) * SR)].copy(); c *= 10 ** ((LEVEL[how] - loud(c)) / 20)
    top = .55; over = np.abs(c) > top; c[over] = np.sign(c[over]) * (top + (.88 - top) * np.tanh((np.abs(c[over]) - top) / (.88 - top)))
    n, m = int(.02 * SR), int(.09 * SR); c[:n] *= np.linspace(0, 1, n); c[-m:] *= np.linspace(1, 0, m) ** 2
    listing.append([f'say {name}', at, len(c)]); reel += [c, np.zeros(SR // 5)]; at += len(c) + SR // 5
x = (np.concatenate(reel) * 32767).astype('<i2').tobytes()
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '80k', sys.argv[2] + '/voices.mp3'], input=x, check=True)
json.dump(listing, open(sys.argv[2] + '/voices.json', 'w')); print(len(listing), 'lines', round(at / SR, 1), 'seconds')
