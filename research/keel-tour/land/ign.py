"""Asks France's mapping agency (IGN, data.geopf.fr, Licence Ouverte 2.0) for a square of the ground. box: metres of UTM 32N, west, south, east, north."""
import io, time, urllib.parse, urllib.request
import numpy as np
from PIL import Image


def ask(layer, box, w, h, kind):
    q = urllib.parse.urlencode(dict(SERVICE='WMS', VERSION='1.3.0', REQUEST='GetMap', LAYERS=layer, STYLES='', CRS='EPSG:32632', BBOX=','.join(map(str, box)), WIDTH=w, HEIGHT=h, FORMAT=kind))
    for n in range(5):
        try: return urllib.request.urlopen('https://data.geopf.fr/wms-r/wms?' + q, timeout=120).read()
        except OSError as e: wrong = e; time.sleep(2 + 3 * n)
    raise wrong


def heights(layer, box, w, h):
    b = ask(layer, box, w, h, 'image/x-bil;bits=32')
    if len(b) != w * h * 4: raise ValueError(b[:300])
    return np.frombuffer(b, '<f4').reshape(h, w)


def colours(layer, box, w, h): return np.array(Image.open(io.BytesIO(ask(layer, box, w, h, 'image/jpeg'))).convert('RGB'))
