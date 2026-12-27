#!/usr/bin/env python3
"""Turns what keel-physics' programs/plash_sound worked out, from the rows of programs/heard, into the page's sound files.      sound.py ROWS HEARD OUT.mp3

  ROWS   what heard wrote: its first line is how long the clip goes on and how long its lead in is, ms
  HEARD  what plash_sound wrote of the rest: left and right, 48,000 pairs a second, in millionths of a pascal

One loudness for every file: full scale is LOUDEST, 0.3 of a pascal, so a dive is louder than a stroke by as much as it is louder. A clip with a lead in goes round: 0.2 s of it are put before and after, and its end gives way to the lead in. Needs ffmpeg.
"""
import sys, subprocess, numpy as np
LOUDEST, HZ, EAR, OVER = 300000, 48000, 9600, 9600
long, lead = (int(v) * HZ // 1000 for v in open(sys.argv[1]).readline().split()); x = np.array(open(sys.argv[2]).read().split(), float).reshape(-1, 2) / LOUDEST
x = np.pad(x, ((0, max(0, lead + long + HZ - len(x))), (0, 0)))
if lead:
    q = x[lead:lead + long].copy(); f = np.linspace(0, 1, OVER)[:, None]; q[-OVER:] = q[-OVER:] * np.sqrt(1 - f) + x[lead - OVER:lead] * np.sqrt(f); x = np.concatenate([q[-EAR:], q, q[:EAR]])
else: x = x[:long + HZ].copy(); x[-HZ // 4:] *= np.linspace(1, 0, HZ // 4)[:, None]
print(sys.argv[3], 'loudest', round(abs(x).max(), 2))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(HZ), '-ac', '2', '-i', '-', '-map_metadata', '-1', '-b:a', '96k', sys.argv[3]], input=np.round(np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(), check=True)
