"""Keel people: told. Reads what Keel's programs send out (keel-athletes lib/sender), for lay.py and for whoever packs people for a page."""
from pathlib import Path
import numpy as np

class Text:
    """What one of Keel's programs sent out (keel-athletes lib/sender): whole numbers, one after another. Files from before that hold the same numbers as bytes, the least first, and are read too."""
    def __init__(self, path):
        raw = Path(path).read_bytes(); self.at, self.bytes = 0, raw[:1] == b'K'
        self.l = np.frombuffer(raw, np.uint8) if self.bytes else np.array(raw.split(), np.int64)
    def many(self, sizes, n=1):
        """n rows of numbers that so many bytes hold."""
        k = len(sizes); wide = sum(sizes) if self.bytes else k; a = self.l[self.at:self.at + n * wide].reshape(n, wide).astype(np.int64); self.at += n * wide
        if not self.bytes: return a
        ends = np.cumsum([0] + list(sizes)); return np.stack([sum(a[:, ends[i] + b] << 8 * b for b in range(sizes[i])) for i in range(k)], 1)
    def whole(self, size): return int(self.many([size])[0, 0])
    def named(self, name): return self.whole(4) == int.from_bytes(name, 'little')
