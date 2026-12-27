#!/usr/bin/env python3
"""Measures the made guns against a real one (sound/nps-cannon-0.ogg). usage: compare_sound.py
For each: how fast it rises, how soon it has fallen 10, 20 and 30 dB, and in eight bands its share of the sound and how long that share takes to die."""
import numpy as np
from scipy.signal import butter, fftconvolve, sosfiltfilt
import mix
R = mix.RATE; BANDS = [(20, 60), (60, 125), (125, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 7500)]
def measure(x):
    e = np.abs(x); a = int(np.argmax(e > .15 * e.max())); y = x[a:a + int(2.4 * R)]; k = int(.02 * R); env = np.sqrt(np.convolve(y * y, np.ones(k) / k, "same")); top = int(env.argmax()); db = 20 * np.log10(env / env.max() + 1e-9)
    fall = [next((i / R for i in range(top, len(db), 48) if db[i:i + R // 20].max() < q), np.nan) for q in (-10, -20, -30)]; share, last = [], []
    for band in BANDS:
        z = sosfiltfilt(butter(4, band, "band", fs=R, output="sos"), y); share.append(np.sum(z[:R] ** 2)); c = np.cumsum(z[::-1] ** 2)[::-1]; c = 10 * np.log10(c / c[0] + 1e-12); last.append(4. * (np.argmax(c < -20) - np.argmax(c < -5)) / R)
    return top / R, fall, 10 * np.log10(np.array(share) / sum(share)), last
def show(name, x):
    rise, fall, share, last = measure(x); print(f"{name}: rises in {rise * 1000:.0f} ms, falls 10, 20, 30 dB in " + ", ".join(f"{f:.2f}" for f in fall) + " s"); print("  share dB " + " ".join(f"{s:6.1f}" for s in share)); print("  dies  s  " + " ".join(f"{s:6.2f}" for s in last))
def alone(y, send): y = np.concatenate([np.zeros(R // 10), y, np.zeros(3 * R)]); return y + fftconvolve(y * send / 1.41, mix.ROOM[0])[:len(y)] * .8
if __name__ == "__main__":
    print("bands Hz   " + " ".join(f"{a:>6}" for a, _ in BANDS)); show("real", mix.clip(mix.CANNON))
    for s in (3, 10, 17, 24, 31): show(f"gun {s}", alone(mix.gun(60, 157, s), .17))
