"""lib/net/roots.cap against another reader of certificates.

    python3 tests/net/roots.py BUNDLE

Every elliptic curve root in the bundle is in the file with the name, key and last day that Python's
cryptography reads, and nothing else is.
"""
import os
import re
import sys

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
want = set()
for c in x509.load_pem_x509_certificates(open(sys.argv[1], "rb").read()):
    k = c.public_key()
    if isinstance(k, ec.EllipticCurvePublicKey) and k.curve.name in ("secp256r1", "secp384r1"):
        n, p = k.curve.key_size // 8, k.public_numbers()
        want.add((str(n * 8), c.not_valid_after_utc.strftime("%Y%m%d%H%M%S"), c.subject.public_bytes().hex(), (p.x.to_bytes(n, "big") + p.y.to_bytes(n, "big")).hex()))
with open(os.path.join(ROOT, "lib/net/roots.cap"), encoding="ascii") as f:
    got = re.findall(r'net_root\((\d+), (\d+), bytes\("([0-9a-f]+)"\),\s+bytes\("([0-9a-f]+)"\)\)', f.read())
assert len(got) == len(set(got)) and set(got) == want, (len(got), len(want), want ^ set(got))
print(f"{len(got)} roots, each as another reader has it")
