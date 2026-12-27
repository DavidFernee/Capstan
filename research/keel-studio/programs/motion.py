#!/usr/bin/env python3
"""Measures what programs/motion prints: how fast each joint goes, how suddenly, and whether a foot goes through the floor.   motion.py FILE"""
import sys
import numpy as np
a = np.loadtxt([l for l in open(sys.argv[1]) if not l.startswith("    face ")])  # a face being made for the first time says how it went
mm = a[:, 1:] / 32; dt = .02; ok = True
names = 'hips chest head elbow wrist knee ankle barre-wrist barre-knee'.split()
print(f"{'':12} {'fastest':>9} {'accel 95%':>10} {'greatest':>9}  shake over 5 Hz")
for i, n in enumerate(names):
    p = mm[:, i * 3:i * 3 + 3]; v = np.gradient(p, dt, axis=0); g = np.gradient(v, dt, axis=0)[3:-3]; s = np.linalg.norm(g, axis=1)
    f = np.fft.rfft(p - p.mean(0), axis=0); w = np.fft.rfftfreq(len(p), dt); d = np.linspace(p[0], p[-1], len(p)); f = np.fft.rfft(p - d, axis=0); f[w < 5] = 0
    shake = np.sqrt((np.fft.irfft(f, len(p), axis=0) ** 2).sum(1).mean())
    print(f"{n:12} {np.linalg.norm(v, axis=1).max():7.0f}/s {np.percentile(s, 95):10.0f} {s.max():9.0f}  {shake:.2f} mm"); ok &= s.max() < 40000
low = mm[a[:, 0] % 100 == 0][:, -4:-2]; k = mm[:, 18:21]
print(f"barre wrist wanders {np.linalg.norm(np.ptp(mm[:, 21:24], axis=0)):.2f} mm"); print(f"lowest of the left sole {low[:, 0].min():.1f} to {low[:, 0].max():.1f} mm, of the right {low[:, 1].min():.1f} mm")
i = np.linalg.norm(np.gradient(np.gradient(k, dt, axis=0), dt, axis=0), axis=1)[3:-3].argmax() + 3; print('ankle most sudden at', a[i, 0], 'ms'); ok &= low.min() > -3
j = mm[:, -2].argmin(); print(f'right arm clear of the legs by {mm[j, -2]:.0f} mm at least, at {a[j, 0]:.0f} ms'); ok &= mm[j, -2] > 0
j = mm[:, -1].argmin(); print(f'working foot and shin clear of the other leg by {mm[j, -1]:.0f} mm at least, at {a[j, 0]:.0f} ms'); ok &= mm[j, -1] > -4
sys.exit(not ok)
