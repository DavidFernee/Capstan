#!/usr/bin/env python3
"""Holds what programs/steps prints to what was measured of dancers.   steps.py FILE [FROM UPTO]"""
import sys
import numpy as np

a = np.array([[float(x) for x in line.split()] for line in open(sys.argv[1])])
if len(sys.argv) > 3:
    a = a[(a[:, 0] >= int(sys.argv[2])) & (a[:, 0] <= int(sys.argv[3]))]
t = a[:, 0] / 1000
LEG = 16
leg = [a[:, 1 + k * LEG:1 + (k + 1) * LEG] for k in (0, 1)]
rest = a[:, 1 + 2 * LEG:] / 10
hips, off, hand_l, hand_r, head = (rest[:, i:i + 3] for i in (0, 3, 6, 9, 12))


def speed(p):
    return np.linalg.norm(np.gradient(p, t, axis=0), axis=1) / 1000


print("     s   left: knee ankle arch toes heel ball  tip   right: knee ankle arch toes heel ball  tip  slid   off the standing foot, mm")
for i in range(0, len(a), max(1, len(a) // 40)):
    row = f"{t[i]:6.2f} "
    for k in (0, 1):
        g = leg[k][i]
        row += "  " + " ".join(f"{v:5.1f}" for v in g[:4] / 64) + " " + " ".join(f"{v:5.0f}" for v in (g[5], g[8], g[11])) .replace("  ", " ")
        row += "  "
    row += f"{np.linalg.norm((leg[1][i, [13, 15]] - leg[1][0, [13, 15]]) / 10):5.0f}   {off[i, 0]:5.0f} {off[i, 2]:5.0f}"
    print(row)
print(f"most: knee {max(leg[0][:, 0].max(), leg[1][:, 0].max()) / 64:.0f}, ankle up {min(leg[0][:, 1].min(), leg[1][:, 1].min()) / 64:.0f}, ankle down {max(leg[0][:, 1].max(), leg[1][:, 1].max()) / 64:.0f}, toes {max(leg[0][:, 3].max(), leg[1][:, 3].max()) / 64:.0f}")
for name, p in (("left heel", leg[0][:, 4:7] / 10), ("right heel", leg[1][:, 4:7] / 10), ("right toes", leg[1][:, 10:13 - 0] / 10), ("right hand", hand_r), ("head", head), ("hips", hips)):
    v = speed(p)
    print(f"{name}: fastest {v.max():.2f} m/s at {t[v.argmax()]:.2f} s; hardest pull {np.abs(np.gradient(v, t)).max():.1f} m/s2; still (under 5 mm/s) for {100 * (v < .005).mean():.0f}% of the time")
