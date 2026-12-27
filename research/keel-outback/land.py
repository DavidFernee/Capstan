"""Real country for The Big Wet. land.py FOLDER, where FOLDER is what research/keel-flight/web/land made from kimberley.json.

Writes country.cap (heights) and land-near.jpg and land-far.jpg (colours). Only these outputs are kept in the repository. The game turns the piece so that x
runs east and z south. The base, the track and the creek laid on it are invented. Needs numpy and Pillow."""
import gzip, json, os, sys
import numpy as np
from PIL import Image
D = sys.argv[1]; G = os.path.dirname(os.path.abspath(__file__)); L = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
raw = gzip.open(os.path.join(D, 'land.bin')).read(); cut = raw.index(b'\n'); kind, n, at, x0, z0, step, w, h, low = json.loads(raw[:cut])['heights']
high = np.frombuffer(raw[cut + 1 + at:cut + 1 + at + n * 2], '<i2').reshape(h, w)                    # tenths of a metre; rows go west, columns south
high = high[::-1].T                                                                                 # now rows go south, columns east
half = (w - 1) // 2
def words(a):
    v = np.clip(a.round().astype(int) + 1024, 0, 4095).ravel(); s = ''.join(L[i >> 6] + L[i & 63] for i in v)
    return ''.join(f'    l.push("{s[i:i + 180]}");\n' for i in range(0, len(s), 180))
near = high[half - 25:half + 26, half - 25:half + 26]                                               # 2 km square, 40 m apart
far = high[::3, ::3]                                                                                # 12 km square, 120 m apart
with open(os.path.join(G, 'country.cap'), 'w') as f:
    f.write('''// The Big Wet: country. Real heights of a plain in the Kimberley, written by land.py; do not edit by hand. The base, track and creek on it are invented.
// Heights: Copernicus DEM, (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA;
// all rights reserved. Two letters a height, tenths of a metre over -102.4 m, row by row southwards.
export const int NEAR_SIDE=%d;export const int NEAR_STEP=40000;export const int FAR_SIDE=%d;export const int FAR_STEP=120000;
export string near_heights(){List<string> l=new List<string>();
%s    return join(l,"");}
export string far_heights(){List<string> l=new List<string>();
%s    return join(l,"");}
''' % (near.shape[0], far.shape[0], words(near), words(far)))
for name, out, size, q in (('field', 'land-near', 1024, 82), ('far', 'land-far', 2048, 78)):
    im = Image.open(os.path.join(D, name + '.jpg')).convert('RGB').transpose(Image.Transpose.FLIP_TOP_BOTTOM).transpose(Image.Transpose.TRANSPOSE)
    im.resize((size, size), Image.Resampling.LANCZOS).save(os.path.join(G, out + '.jpg'), quality=q)
print(near.min(), near.max(), far.min(), far.max())
