#!/usr/bin/env python3
"""Shackle SH2: COSE keys, DER ECDSA signatures, authenticator data, clientDataJSON, base64url.

    python3 tests/shackle/check_sh2.py <capstanc> <cc> [cflags...]

tests/shackle/sh2_dump.cap runs each parser on hex input. Every case is
checked against an independent reference written here: fixed valid and invalid
cases for each rule (one per rejection reason), then seeded random valid
inputs and mutations of them, where Shackle's verdict and output must equal
the reference's.
"""
import base64, importlib.util, json, os, random, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = ["lib/seachest/api.cap"] + sorted(os.path.join("lib/shackle", f) for f in os.listdir(os.path.join(ROOT, "lib/shackle")) if f.endswith(".cap"))
spec = importlib.util.spec_from_file_location("check_cbor", os.path.join(ROOT, "tests/shackle/check_cbor.py"))
cbor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cbor)
Reject, enc, head = cbor.Reject, cbor.enc, cbor.head

N256 = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
N384 = 0xffffffffffffffffffffffffffffffffffffffffffffffffc7634d81f4372ddf581a0db248b0a77aecec196accc52973


def bl(b):
    return ".".join(str(x) for x in b)


# ---- references ------------------------------------------------------------------------

def ref_cose_value(v):
    if v[0] != "map":
        raise Reject("not a map")
    m = {}
    for k, x in v[1]:
        if k[0] != "int" or k[1] not in (1, 3, -1, -2, -3):
            raise Reject("label")
        m[k[1]] = x
    if any(l not in m for l in (1, 3, -1, -2, -3)):
        raise Reject("missing")
    if m[1] != ("int", 2):
        raise Reject("kty")
    if m[3][0] != "int" or m[3][1] not in (-7, -35):
        raise Reject("alg")
    alg = m[3][1]
    size, crv = (32, 1) if alg == -7 else (48, 2)
    if m[-1] != ("int", crv):
        raise Reject("crv")
    for l in (-2, -3):
        if m[l][0] != "bytes" or len(m[l][1]) != size:
            raise Reject("coord")
    return f"ok alg={alg} x={bl(m[-2][1])} y={bl(m[-3][1])}"


def ref_cose(data):
    return ref_cose_value(cbor.ref_decode(data))


def ref_u2fkey(data):
    if len(data) != 65 or data[0] != 4:
        raise Reject("u2f")
    return f"ok alg=-7 x={bl(data[1:33])} y={bl(data[33:65])}"


def ref_sig(data, size):
    n = N256 if size == 32 else N384
    if len(data) < 8 or len(data) > 2 * size + 8 or data[0] != 0x30:
        raise Reject("seq")
    if data[1] >= 0x80 or data[1] != len(data) - 2:
        raise Reject("len")
    p, vals = 2, []
    for _ in range(2):
        if len(data) - p < 2 or data[p] != 2:
            raise Reject("int")
        ln = data[p + 1]
        if ln >= 0x80 or ln < 1 or ln > len(data) - p - 2:
            raise Reject("intlen")
        b = data[p + 2:p + 2 + ln]
        if b[0] >= 0x80:
            raise Reject("neg")
        if ln > 1 and b[0] == 0 and b[1] < 0x80:
            raise Reject("minimal")
        if b[0] == 0 and ln > 1:
            b = b[1:]
        if len(b) > size:
            raise Reject("big")
        vals.append(int.from_bytes(b, "big"))
        p += 2 + ln
    if p != len(data):
        raise Reject("trailing")
    r, s = vals
    if r == 0 or s == 0 or r >= n or s >= n:
        raise Reject("range")
    return f"ok r={bl(r.to_bytes(size, 'big'))} s={bl(s.to_bytes(size, 'big'))}"


def ref_authdata(b):
    if len(b) < 37 or len(b) > 65536:
        raise Reject("len")
    flags, count = b[32], int.from_bytes(b[33:37], "big")
    line = f"ok rp={bl(b[:32])} flags={flags} count={count}"
    p = 37
    if flags & 0x40:
        if len(b) - p < 18:
            raise Reject("at")
        aaguid = b[p:p + 16]
        n = int.from_bytes(b[p + 16:p + 18], "big")
        p += 18
        if n < 1 or n > 1023 or len(b) - p < n:
            raise Reject("credid")
        cred = b[p:p + n]
        p += n
        ends = []
        key = ref_cose_value(cbor.ref_decode(b, p, True, ends))
        p = ends[0]
        line += f" aaguid={bl(aaguid)} cred={bl(cred)} {key}"
    if flags & 0x80:
        if p >= len(b):
            raise Reject("ed")
        ends = []
        ext = cbor.ref_decode(b, p, True, ends)
        if ext[0] != "map":
            raise Reject("ed map")
        p = ends[0]
        line += f" ext={len(ext[1])}"
    if p != len(b):
        raise Reject("trailing")
    if (flags & 0x10) and not (flags & 0x08):
        line += " inconsistent"
    return line


def ref_b64(text):
    if len(text) % 4 == 1 or any(c not in b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" for c in text):
        raise Reject("b64")
    raw = base64.urlsafe_b64decode(text + b"=" * (-len(text) % 4))
    if base64.urlsafe_b64encode(raw).rstrip(b"=") != text:
        raise Reject("non-canonical")
    return raw


def ref_clientdata(b):
    if len(b) > 4096:
        raise Reject("len")
    try:
        text = b.decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise Reject("utf8")

    def no_constants(name):
        raise Reject("constant")

    top_pairs = []

    def hook(pairs):
        if len(pairs) > 32:
            raise Reject("members")
        return ("obj", pairs)

    try:
        v = json.loads(text, object_pairs_hook=hook, parse_constant=no_constants)
    except (ValueError, RecursionError):
        raise Reject("json")

    def walk(x, depth):
        if isinstance(x, tuple):
            if depth >= 4:
                raise Reject("depth")
            for k, y in x[1]:
                if any(0xD800 <= ord(ch) <= 0xDFFF for ch in k):
                    raise Reject("surrogate")
                walk(y, depth + 1)
        elif isinstance(x, list):
            if depth >= 4:
                raise Reject("depth")
            if len(x) > 32:
                raise Reject("members")
            for y in x:
                walk(y, depth + 1)
        elif isinstance(x, str):
            if any(0xD800 <= ord(ch) <= 0xDFFF for ch in x):
                raise Reject("surrogate")

    if not isinstance(v, tuple):
        raise Reject("not object")
    walk(v, 0)
    names = [k for k, _ in v[1]]
    if len(set(names)) != len(names):
        raise Reject("duplicate")
    m = dict(v[1])
    for k in ("type", "challenge", "origin", "topOrigin"):
        if k in m and not isinstance(m[k], str):
            raise Reject("type")
    if "crossOrigin" in m and not isinstance(m["crossOrigin"], bool):
        raise Reject("crossOrigin")
    if not all(k in m for k in ("type", "challenge", "origin")):
        raise Reject("missing")
    ch = ref_b64(m["challenge"].encode())
    cross = -1 if "crossOrigin" not in m else int(m["crossOrigin"])
    top = bl(m["topOrigin"].encode()) if "topOrigin" in m else "-"
    return f"ok type={bl(m['type'].encode())} challenge={bl(ch)} origin={bl(m['origin'].encode())} cross={cross} top={top}"


REFS = {
    "cose": ref_cose, "u2fkey": ref_u2fkey, "sig256": lambda d: ref_sig(d, 32), "sig384": lambda d: ref_sig(d, 48),
    "authdata": ref_authdata, "clientdata": ref_clientdata, "b64": lambda d: "ok " + bl(ref_b64(d)),
}


def reference(kind, data):
    try:
        return REFS[kind](data)
    except Reject:
        return None


# ---- case generation -------------------------------------------------------------------

def cose_key(rng, alg=-7):
    size = 32 if alg == -7 else 48
    m = {1: ("int", 2), 3: ("int", alg), -1: ("int", 1 if alg == -7 else 2),
         -2: ("bytes", bytes(rng.randrange(256) for _ in range(size))), -3: ("bytes", bytes(rng.randrange(256) for _ in range(size)))}
    return enc(("map", [(("int", k), v) for k, v in m.items()]))


def der_int(v, pad=False):
    b = v.to_bytes(max(1, (v.bit_length() + 7) // 8), "big")
    if b[0] >= 0x80 or pad:
        b = b"\x00" + b
    return bytes([2, len(b)]) + b


def der_sig(r, s):
    body = der_int(r) + der_int(s)
    return bytes([0x30, len(body)]) + body


def authdata(rng, flags, count=None, cred=None, key=None, ext=None, extra=b""):
    out = bytes(rng.randrange(256) for _ in range(32)) + bytes([flags]) + (rng.randrange(2**32) if count is None else count).to_bytes(4, "big")
    if flags & 0x40:
        cred = bytes(rng.randrange(256) for _ in range(rng.choice([16, 32, 64]))) if cred is None else cred
        out += bytes(rng.randrange(256) for _ in range(16)) + len(cred).to_bytes(2, "big") + cred + (cose_key(rng) if key is None else key)
    if flags & 0x80:
        out += enc(("map", [(("text", b"credProtect"), ("int", 2))])) if ext is None else ext
    return out + extra


def clientdata(**over):
    m = {"type": "webauthn.create", "challenge": base64.urlsafe_b64encode(bytes(range(32))).rstrip(b"=").decode(), "origin": "https://example.com", "crossOrigin": False}
    for k, v in over.items():
        if v is None:
            m.pop(k, None)
        else:
            m[k] = v
    return json.dumps(m, separators=(",", ":")).encode()


def fixed_cases(rng):
    c = []
    # COSE keys.
    c += [("cose", cose_key(rng), True), ("cose", cose_key(rng, -35), True)]
    bad_keys = [
        {1: ("int", 3)}, {3: ("int", -257)}, {3: ("int", -8)}, {3: ("int", 7)}, {-1: ("int", 2)}, {1: None},
        {-2: ("bytes", bytes(31))}, {-3: ("bytes", bytes(33))}, {-2: ("text", b"x" * 32)}, {2: ("bytes", b"kid")},
        {-4: ("bytes", bytes(32))}, {3: ("text", b"ES256")},
    ]
    for over in bad_keys:
        m = {1: ("int", 2), 3: ("int", -7), -1: ("int", 1), -2: ("bytes", bytes(32)), -3: ("bytes", bytes(32))}
        for k, v in over.items():
            if v is None:
                m.pop(k)
            else:
                m[k] = v
        c.append(("cose", enc(("map", [(("int", k), v) for k, v in m.items()])), False))
    c.append(("cose", enc(("map", [(("text", b"kty"), ("int", 2))])), False))
    c.append(("cose", enc(("array", [])), False))
    # U2F points.
    c += [("u2fkey", b"\x04" + bytes(64), True), ("u2fkey", b"\x02" + bytes(32), False), ("u2fkey", b"\x04" + bytes(63), False)]
    # DER signatures.
    for size, n in ((32, N256), (48, N384)):
        kind = "sig256" if size == 32 else "sig384"
        c += [(kind, der_sig(1, n - 1), True), (kind, der_sig(n - 1, 1), True), (kind, der_sig(2**(8 * size - 1), 5), True),
              (kind, der_sig(0, 1), False), (kind, der_sig(n, 1), False), (kind, der_sig(1, n), False), (kind, der_sig(n + 5, 1), False)]
        body = der_int(7, pad=True) + der_int(9)
        c.append((kind, bytes([0x30, len(body)]) + body, False))                     # non-minimal zero
        c.append((kind, der_sig(1, 2) + b"\x00", False))                              # trailing byte
        c.append((kind, b"\x30\x81\x06\x02\x01\x01\x02\x01\x01", False))              # long-form length
        c.append((kind, b"\x31\x06\x02\x01\x01\x02\x01\x01", False))                  # not a SEQUENCE
        c.append((kind, b"\x30\x06\x02\x01\x81\x02\x01\x01", False))                  # negative r
        c.append((kind, b"\x30\x07\x02\x01\x01\x02\x01\x01", False))                  # length mismatch
        c.append((kind, b"\x30\x06\x03\x01\x01\x02\x01\x01", False))                  # BIT STRING, not INTEGER
        c.append((kind, b"\x30\x05\x02\x00\x02\x01\x01", False))                      # empty INTEGER
    # Authenticator data.
    c += [("authdata", authdata(rng, 0x01), True), ("authdata", authdata(rng, 0x45), True), ("authdata", authdata(rng, 0xC5), True),
          ("authdata", authdata(rng, 0x81), True), ("authdata", authdata(rng, 0x1D), True), ("authdata", authdata(rng, 0x11), True),
          ("authdata", authdata(rng, 0x45, key=cose_key(rng, -35)), True),
          ("authdata", authdata(rng, 0x01)[:36], False), ("authdata", authdata(rng, 0x01, extra=b"\x00"), False),
          ("authdata", authdata(rng, 0x45, cred=b""), False), ("authdata", authdata(rng, 0x45, cred=bytes(1024)), False),
          ("authdata", authdata(rng, 0x45, key=cose_key(rng)[:-1]), False),
          ("authdata", authdata(rng, 0x45, key=enc(("map", [(("int", 1), ("int", 1))]))), False),
          ("authdata", authdata(rng, 0x81, ext=enc(("array", []))), False), ("authdata", authdata(rng, 0x80, ext=b""), False),
          ("authdata", authdata(rng, 0x45, extra=b"\xa0"), False), ("authdata", authdata(rng, 0x40)[:50], False)]
    # Client data.
    c += [("clientdata", clientdata(), True), ("clientdata", clientdata(crossOrigin=None), True),
          ("clientdata", clientdata(topOrigin="https://top.example"), True),
          ("clientdata", clientdata(other_keys_can_be_added_here="do not compare clientDataJSON against a template"), True),
          ("clientdata", clientdata(tokenBinding={"status": "present", "id": "abc"}), True),
          ("clientdata", clientdata(origin="https://ex\u00e9mple.com"), True),
          ("clientdata", b'{"type":"webauthn.get","challenge":"AA","origin":"\\u0068ttps://a\\ud83d\\ude00"}', True),
          ("clientdata", b' {"type":"t","challenge":"","origin":"o"} ', True),
          ("clientdata", clientdata(type=None), False), ("clientdata", clientdata(challenge=None), False), ("clientdata", clientdata(origin=None), False),
          ("clientdata", clientdata(type=5), False), ("clientdata", clientdata(crossOrigin="false"), False), ("clientdata", clientdata(topOrigin=None, origin=["x"]), False),
          ("clientdata", clientdata(challenge="AAEC="), False), ("clientdata", clientdata(challenge="AAE"), True), ("clientdata", clientdata(challenge="AAF"), False),
          ("clientdata", clientdata(challenge="A+B/"), False),
          ("clientdata", b'{"type":"a","type":"b","challenge":"","origin":"o"}', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"o"} x', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"\\ud800"}', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"\\q"}', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"o\x01"}', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"\xc0\xaf"}', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"o","n":01}', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"o","n":NaN}', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"o","n":[[[[1]]]]}', False),
          ("clientdata", b'{"type":"a","challenge":"","origin":"o","n":[[[1]]]}', True),
          ("clientdata", b'{"type":"a","challenge":"","origin":"o",}', False),
          ("clientdata", b'["type"]', False), ("clientdata", b"", False),
          ("clientdata", json.dumps({"type": "a", "challenge": "", "origin": "o", **{f"k{i}": i for i in range(29)}}).encode(), True),
          ("clientdata", json.dumps({"type": "a", "challenge": "", "origin": "o", **{f"k{i}": i for i in range(30)}}).encode(), False),
          ("clientdata", clientdata(pad="x" * 3900), True), ("clientdata", clientdata(pad="x" * 4100), False)]
    # base64url.
    for n in range(0, 9):
        c.append(("b64", base64.urlsafe_b64encode(bytes(range(n))).rstrip(b"="), True))
    c += [("b64", b"AB==", False), ("b64", b"A", False), ("b64", b"AB", False), ("b64", b"AC", False), ("b64", b"a b", False), ("b64", b"+/", False)]
    return c


def mutate(data, rng):
    b = bytearray(data)
    if not b:
        return bytes([rng.randrange(256)])
    op = rng.randrange(4)
    if op == 0:
        b[rng.randrange(len(b))] = rng.randrange(256)
    elif op == 1:
        del b[rng.randrange(len(b)):]
    elif op == 2:
        at = rng.randrange(len(b) + 1)
        b[at:at] = bytes(rng.randrange(256) for _ in range(rng.randrange(1, 4)))
    else:
        at = rng.randrange(len(b))
        del b[at:at + rng.randrange(1, 4)]
    return bytes(b)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capstanc = os.path.abspath(sys.argv[1]) if os.path.exists(sys.argv[1]) else sys.argv[1]
    cc, cflags = sys.argv[2], sys.argv[3:]
    if not any(f.startswith("-O") for f in cflags):
        cflags = ["-O2"] + cflags
    rng = random.Random(int(os.environ.get("SH2_SEED", "20261202")))
    fixed = fixed_cases(rng)
    for kind, data, ok in fixed:
        if (reference(kind, data) is not None) != ok:
            sys.exit(f"sh2: the reference disagrees with the expected verdict for {kind} {data.hex()[:100]}")
    seeds = [(k, d) for k, d, ok in fixed if ok]
    rand = []
    for _ in range(600):
        rand.append(("authdata", authdata(rng, rng.choice([0x01, 0x05, 0x45, 0x4D, 0x5D, 0xC5, 0x81]), key=cose_key(rng, rng.choice([-7, -35])))))
        size, n = rng.choice([(32, N256), (48, N384)])
        rand.append(("sig256" if size == 32 else "sig384", der_sig(rng.randrange(1, n), rng.randrange(1, n))))
        rand.append(("clientdata", clientdata(type=rng.choice(["webauthn.create", "webauthn.get"]), challenge=base64.urlsafe_b64encode(bytes(rng.randrange(256) for _ in range(rng.randrange(0, 64)))).rstrip(b"=").decode(), origin="https://" + "".join(rng.choice("abcé.-水") for _ in range(rng.randrange(1, 20))))))
    seeds += rand
    mutants = [(k, mutate(d, rng)) for k, d in (rng.choice(seeds) for _ in range(6000))]
    cases = [(k, d) for k, d, _ in fixed] + rand + mutants
    with tempfile.TemporaryDirectory() as tmp:
        c = os.path.join(tmp, "sh2.c")
        exe = os.path.join(tmp, "sh2")
        r = subprocess.run([capstanc, "build", "--strict", "-o", c] + LIB + ["lib/std/text.cap", "tests/shackle/sh2_dump.cap"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"sh2: capstanc failed:\n{r.stdout}{r.stderr}")
        r = subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe, "-lm"], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"sh2: {cc} failed:\n{r.stdout}{r.stderr}")
        # The program compares; it may not print what it computed. The last case is a wrong expectation,
        # which it must tell from a right one.
        wants = [reference(k, d) for k, d in cases]
        wrong = next(i for i, w in enumerate(wants) if w is not None)
        asked = [(k, d, w or "-") for (k, d), w in zip(cases, wants)] + [(*cases[wrong], wants[wrong] + "0")]
        r = subprocess.run([exe], cwd=ROOT, input="".join(f"{k} {d.hex()}\n{w}\n" for k, d, w in asked), capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            sys.exit(f"sh2: driver exit {r.returncode}:\n{r.stderr[-2000:]}")
        got = r.stdout.splitlines()
    if not got or got.pop() != "differs":
        sys.exit("sh2: the program takes a wrong answer for the expected one")
    if len(got) != len(cases):
        sys.exit(f"sh2: {len(got)} results for {len(cases)} inputs")
    accepted = 0
    for (kind, data), want, line in zip(cases, wants, got):
        if want is None:
            if line != "error":
                sys.exit(f"sh2: {kind} {data.hex()[:160]} accepted ({line[:160]!r}); the reference rejects it")
        else:
            accepted += 1
            if line != "same":
                sys.exit(f"sh2: {kind} {data.hex()[:160]}:\n  want {want[:300]}\n  got  {line[:300]}")
    print(f"{len(fixed)} fixed cases (one per rule), {len(rand)} random valid inputs and {len(mutants)} mutations agree with "
          f"the reference ({accepted} accepted in all): COSE ES256/ES384 keys, U2F points, DER ECDSA signatures, "
          f"authenticator data, clientDataJSON, base64url")


if __name__ == "__main__":
    main()
