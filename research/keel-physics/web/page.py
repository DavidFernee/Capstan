# Puts the instruments, two rows files and the page in one HTML file.     python3 page.py VIOLIN.txt CLARINET.txt OUT.html
import base64, gzip, os, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); b64 = lambda b: base64.b64encode(b).decode()
def rows(name):
    # Kept as steps from row to row, column by column, which pack small; whole steps of 1/2^14 are finer than any hand.
    r = np.array([l.split() for l in open(name).read().strip().split('\n')[1:]], float); s = np.where(np.abs(r).max(0) > 1e5, 2.0 ** 14, 1); r = np.round(r / s) * s
    return b64(gzip.compress(np.diff(r, axis=0, prepend=0).T.astype('<f4').tobytes(), 9, mtime=0))
s = open(here + '/page.html').read().replace('@WASM@', b64(open(here + '/../build/web/orchestra.wasm', 'rb').read()))
open(sys.argv[3], 'w').write(s.replace('@VIOLIN@', rows(sys.argv[1])).replace('@CLARINET@', rows(sys.argv[2])))
