"""Joins what programs/court_sound and programs/hall_answer wrote into shoes.mp3, shoes.json and hall.mp3 for shoes.js.     pack.py FOLDER OUT      needs numpy and ffmpeg
FOLDER holds one file for each sound, named as it was asked for (0_slide_26_2000_3.txt), and hall.txt."""
import json, os, subprocess, sys
import numpy as np
RATE, GAP = 48000, 0.12
# In the clips of real courts the squeak stands well above the footfalls; worked out here it is far softer than they are. So every squeak is raised by the same amount: chosen by comparing, not worked out.
SQUEAK_UP = 45.0

def mp3(x, name, rate='96k'):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-b:a', rate, name], input=(np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(), check=True)

def no_rumble(x, below=70.0):
    # What small loudspeakers cannot give, taken out so that it does not eat into the rest.
    f = np.fft.rfft(np.append(x, np.zeros(RATE // 5))); h = np.fft.rfftfreq(len(x) + RATE // 5, 1 / RATE); return np.fft.irfft(f * (h / below) ** 4 / (1 + (h / below) ** 4))[:len(x)]

def main(folder, out):
    found = []
    for n in sorted(os.listdir(folder)):
        part = n[:-4].split('_')
        if len(part) != 5: continue
        if os.path.getsize(os.path.join(folder, n)) < 200: continue
        lines = open(os.path.join(folder, n)).read().split('\n'); x = np.array([int(v) for v in lines[1:] if v], float) / 1e6
        kind = part[1]; x = no_rumble(x) if kind == 'step' else x * SQUEAK_UP
        loud = np.nonzero(abs(x) > abs(x).max() / 300)[0]
        if not len(loud): continue
        x = x[:loud[-1] + 1]; x[-240:] *= np.linspace(1, 0, 240) if len(x) > 240 else 1
        found.append((dict(shoe=int(part[0]), kind=kind, speed=int(part[2]) / 10, push=int(part[3])), x))
    top = max(abs(x).max() for _, x in found); parts, at, index = [np.zeros(int(RATE * GAP))], GAP, []
    for d, x in found:
        # Too soft to have been called a squeak: it slid without one.
        if d['kind'] != 'step' and abs(x).max() < top / 40: continue
        d['at'] = round(at, 4); d['long'] = round(len(x) / RATE, 4); index.append(d); parts += [x / top * .9, np.zeros(int(RATE * GAP))]; at += len(x) / RATE + int(RATE * GAP) / RATE
    mp3(np.concatenate(parts), os.path.join(out, 'shoes.mp3')); hall = np.loadtxt(os.path.join(folder, 'hall.txt')) / 1e6; most = abs(hall).max(); mp3(hall / most * .9, os.path.join(out, 'hall.mp3'))
    json.dump(dict(full=float(round(top / .9, 5)), hall=float(round(most / .9, 5)), sounds=index), open(os.path.join(out, 'shoes.json'), 'w'), separators=(',', ':'))
    for k in ('slide', 'turn', 'step'): print(k, sum(d['kind'] == k for d in index), 'peak', round(max(abs(x).max() for d, x in found if d['kind'] == k), 3))

if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
