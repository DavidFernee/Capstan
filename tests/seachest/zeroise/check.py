#!/usr/bin/env python3
"""Seachest zeroisation, observed in the process's memory.

zeroise.cap opens a known-answer handle (so its DRBG state is computable), imports an HMAC
key and an AES-256 key and uses each, then pauses twice, blocked reading standard input.
While it is blocked, this test reads every writable mapping of the process through
/proc/<pid>/mem and looks for each secret, both as the program holds bytes (one 64-bit word
per byte) and packed:

- at the first pause, the module's own copies (the HMAC key, the AES key, the DRBG's Key
  and V) must be found, which shows the search works; the entropy input and nonce, held
  only by the caller's lists, which are garbage by then, must not be, because the runtime
  wipes every block it frees;
- at the second pause, after seachest_mac_key_zeroise, seachest_aead_key_zeroise and
  seachest_zeroise and one collection, none of them may be found anywhere, nor the HMAC
  key's padded forms (key XOR ipad and opad).

The native build and the C build are both checked. The C build's collector scans the machine
stack conservatively, so a stale word there can keep a caller's freed list alive: for it, only
the module's own copies are checked (the native collector is precise, and Seachest's
validated build is native). Linux only (it reads /proc).

Usage: check.py <capstanc> <cc> [cflags...]
"""
import hashlib
import hmac
import os
import platform
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def pattern(n, mul, add):
    return bytes((i * mul + add) & 255 for i in range(n))


MAC_KEY = pattern(32, 73, 41)
AEAD_KEY = pattern(32, 101, 13)
ENTROPY = pattern(48, 29, 7)
NONCE = pattern(16, 53, 3)
PERSO = b"Seachest known-answer test handle"


def drbg_instantiate(seed):
    """SP 800-90A HMAC_DRBG (SHA-512, as lib/seachest/drbg.cap) instantiate: (Key, V)."""
    key, v = bytes(64), b"\x01" * 64
    key = hmac.new(key, v + b"\x00" + seed, hashlib.sha512).digest()
    v = hmac.new(key, v, hashlib.sha512).digest()
    key = hmac.new(key, v + b"\x01" + seed, hashlib.sha512).digest()
    v = hmac.new(key, v, hashlib.sha512).digest()
    return key, v


DRBG_KEY, DRBG_V = drbg_instantiate(ENTROPY + NONCE + PERSO)


def forms(secret):
    """The secret as a Capstan List<int> of bytes holds it (a 64-bit word each), and packed."""
    return [b"".join(b.to_bytes(8, "little") for b in secret), secret]


MODULE_HELD = {"the HMAC key": MAC_KEY, "the AES-256 key": AEAD_KEY, "the DRBG's Key": DRBG_KEY, "the DRBG's V": DRBG_V}
CALLER_ONLY = {"the entropy input": ENTROPY, "the nonce": NONCE}
DERIVED = {"the HMAC key XOR ipad": bytes(b ^ 0x36 for b in MAC_KEY), "the HMAC key XOR opad": bytes(b ^ 0x5C for b in MAC_KEY)}


def scan(pid, secrets):
    """The names of the secrets found in any readable, writable mapping of the process, in
    any form, and the number of bytes searched. Only pages the process has touched are read
    (/proc/<pid>/pagemap: present or swapped); the rest of a reservation is all zero."""
    needles = [(name, f) for name, secret in secrets.items() for f in forms(secret)]
    overlap = max(len(f) for _, f in needles)
    hits, searched = set(), 0
    page = os.sysconf("SC_PAGE_SIZE")
    with open("/proc/%d/maps" % pid) as maps, open("/proc/%d/mem" % pid, "rb", 0) as mem, \
            open("/proc/%d/pagemap" % pid, "rb", 0) as pm:
        for line in maps:
            parts = line.split()
            lo, hi = (int(x, 16) for x in parts[0].split("-"))
            if parts[1][0] != "r" or parts[1][1] != "w":
                continue
            # Runs of touched pages, read in pieces of at most 16 MiB with an overlap.
            npages = (hi - lo) // page
            pm.seek(8 * (lo // page))
            entries = pm.read(8 * npages)
            run = None
            runs = []
            for i in range(npages + 1):
                touched = i < npages and (int.from_bytes(entries[8 * i:8 * i + 8], "little") >> 62) != 0
                if touched and run is None:
                    run = i
                elif not touched and run is not None:
                    runs.append((lo + run * page, lo + i * page))
                    run = None
            tail = b""
            for a0, a1 in runs:
                at = a0
                tail = b""
                while at < a1:
                    n = min(16 << 20, a1 - at)
                    try:
                        mem.seek(at)
                        buf = mem.read(n)
                    except OSError:
                        break
                    searched += len(buf)
                    window = tail + buf
                    for name, f in needles:
                        if f in window:
                            hits.add(name)
                    tail = window[-overlap:]
                    at += n
    return hits, searched


def wait_blocked(p):
    """Wait until the process is blocked reading standard input (read on descriptor 0)."""
    deadline = time.time() + 300
    while time.time() < deadline:
        if p.poll() is not None:
            return False
        try:
            with open("/proc/%d/syscall" % p.pid) as f:
                call = f.read().split()
        except OSError:
            call = []
        if len(call) >= 2 and call[0] == "0" and int(call[1], 16) == 0:
            return True
        time.sleep(0.05)
    return False


def check(exe, what, precise):
    p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        if not wait_blocked(p):
            return "FAIL %s: did not reach its first pause: %s" % (what, p.communicate(timeout=60))
        hits, first = scan(p.pid, {**MODULE_HELD, **CALLER_ONLY})
        missing = [n for n in MODULE_HELD if n not in hits]
        if missing:
            return "FAIL %s: before zeroisation, %s not found in memory (the search cannot be trusted)" % (what, ", ".join(missing))
        stale = [n for n in CALLER_ONLY if n in hits] if precise else []
        if stale:
            return "FAIL %s: %s still in memory after its list was freed and collected" % (what, ", ".join(stale))
        p.stdin.write(b"go\n")
        p.stdin.flush()
        if not wait_blocked(p):
            return "FAIL %s: did not reach its second pause: %s" % (what, p.communicate(timeout=60))
        hits2, second = scan(p.pid, {**MODULE_HELD, **(CALLER_ONLY if precise else {}), **DERIVED})
        left = sorted(hits2)
        if left:
            return "FAIL %s: after the zeroise services and a collection, %s still in memory" % (what, ", ".join(left))
        out, err = p.communicate(b"end\n", timeout=60)
        if p.returncode != 0 or out.decode().splitlines() != ["done false"]:
            return "FAIL %s: the program did not finish as expected (exit %d): %s %s" % (what, p.returncode, out[-300:], err[-300:])
        return "%s: %d and %d bytes searched" % (what, first, second)
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    if platform.system() != "Linux":
        print("seachest zeroise: not run (reads /proc; Linux only)")
        return 0
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "zeroise.cap")
    results = []
    with tempfile.TemporaryDirectory() as d:
        c, cexe = os.path.join(d, "z.c"), os.path.join(d, "zc")
        r = subprocess.run([capstanc, "build", "--strict", "-o", c, api, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL C build:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        r = subprocess.run([cc] + flags + [c, "-o", cexe, "-lm"], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL C compile:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        results.append(check(cexe, "C build", False))
        if platform.machine() == "x86_64":
            exe = os.path.join(d, "zn")
            r = subprocess.run([capstanc, "native", "-o", exe, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), api, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL native build:\n" + (r.stdout + r.stderr)[-1500:])
                return 1
            os.chmod(exe, 0o700)
            results.append(check(exe, "native build", True))
    for res in results:
        if res.startswith("FAIL"):
            print(res)
            return 1
    print("seachest zeroise: the HMAC key, AES-256 key and DRBG Key and V are in memory while in use and nowhere after "
          "the zeroise services and a collection; freed entropy and nonce lists are wiped (" + "; ".join(results) + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
