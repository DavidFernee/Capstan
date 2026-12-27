"""Draws a page with Mainmast, to be looked at.   shot.py PAGE.html OUT.png [WIDTH HEIGHT DOTS]     (needs Pillow and build/shot)"""
import os, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOP = os.path.dirname(os.path.dirname(HERE))
page, out = sys.argv[1:3]; width, height, dots = (list(map(int, sys.argv[3:])) + [1000, 1400, 1][len(sys.argv) - 3:])
data = open(page, 'rb').read()
with tempfile.TemporaryDirectory() as folder:
    r = subprocess.run([TOP + '/bin/capstan-launch', TOP + '/build/shot', folder, TOP + '/lib/mainmast/fonts', 'shot', str(width), str(height), str(dots), str(len(data))], input=data, stdout=subprocess.PIPE)
    print(r.stdout.decode(errors='replace').replace('\n', ' '), 'exit', r.returncode)
    bands = [Image.open(f'{folder}/shot-{k}.png').convert('RGB') for k in range(len(os.listdir(folder)))]
    whole = Image.new('RGB', (width * dots, height * dots))
    for k, b in enumerate(bands): whole.paste(b, (0, k * 400 * dots))
    whole.save(out)
