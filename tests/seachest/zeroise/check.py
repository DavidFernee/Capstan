#!/usr/bin/env python3
"""Seachest zeroisation, observed in the process's memory.

zeroise.cap opens a known-answer handle (so its DRBG state is computable), imports an HMAC
key, an AES-256 key and a secret handle, derives a second secret from it, uses each, then
pauses twice, blocked reading standard input.
While it is blocked, this test reads every writable mapping of the process through
/proc/<pid>/mem and looks for each target, both as the program holds bytes (one 64-bit word
per byte) and packed:

- at the first pause, the module's own copies (the HMAC key, the AES key, the DRBG's Key
  and V) must be found, which shows the search works; the entropy input and nonce, held
  only by the caller's lists, which are garbage by then, must not be, because the runtime
  wipes every block it frees;
- at the second pause, after seachest_mac_key_zeroise, seachest_aead_key_zeroise and
  seachest_zeroise and one collection (the two secret handles, one imported and one derived
  from it inside the module, are wiped by seachest_zeroise alone), none of them may be found anywhere, nor values
  derived from the HMAC key that would let a holder compute tags: K0 XOR ipad and opad (as
  bytes and as SHA-256's big-endian message words) and the inner and outer chaining values.
  A control HMAC context held by the program shows at the first pause that the search finds
  chaining values in the form Seachest holds them.

What it does not search for: AES-256's bitsliced round keys, GCM's hash key H, and the
SHA-512 HMAC states inside the DRBG. Those are held only for one call and freed (and so
wiped) after it; this test does not show it.

The native build and the C build are both checked. The C build's collector scans the machine
stack conservatively, so a stale word there can keep a caller's freed list alive: for it, only
the module's own copies are checked (the native collector is precise, and Seachest's
validated build is native). Linux only (it reads /proc).

Usage: check.py <capstanc> <cc> [cflags...]
"""
import fcntl
import hashlib
import hmac
import os
import platform
import struct
import subprocess
import sys
import tempfile
import termios
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def pattern(n, mul, add):
    return bytes((i * mul + add) & 255 for i in range(n))


MAC_BYTES = pattern(32, 73, 41)
AEAD_BYTES = pattern(32, 101, 13)
SECRET_BYTES = pattern(48, 97, 19)
# seachest_hmac_secret binds the output's usage and length (docs/seachest/GUIDE.md): message
# 0x02, then "Seachest secret v1", Chain (2), 48 as two bytes, index 0.
CHAIN_BYTES = hmac.new(SECRET_BYTES, b"\x02" + b"Seachest secret v1" + bytes([2, 0, 48, 0]), hashlib.sha384).digest()
ENTROPY = pattern(48, 29, 7)
NONCE = pattern(16, 53, 3)
PERSO = b"Seachest known-answer test handle"


def drbg_instantiate(seed):
    """SP 800-90A CTR_DRBG (AES-256, derivation function, as lib/seachest/drbg.cap)
    instantiate: (Key, V), over pyca/cryptography's AES."""
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    # The block cipher as the modes CTR_DRBG uses it (no ECB): BCC is CBC-MAC, the
    # derivation function's output chain is CBC over zero blocks with X as the IV, and
    # Update encrypts V+1, V+2, V+3, which is CTR mode.
    def cbc(key, iv, data):
        e = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
        return e.update(data) + e.finalize()

    # Block_Cipher_df (§10.3.2) to seedlen = 48 bytes.
    s = len(seed).to_bytes(4, "big") + (48).to_bytes(4, "big") + seed + b"\x80"
    while len(s) % 16:
        s += b"\x00"
    k, temp, i = bytes(range(32)), b"", 0
    while len(temp) < 48:
        temp += cbc(k, bytes(16), i.to_bytes(4, "big") + bytes(12) + s)[-16:]
        i += 1
    material = cbc(temp[:32], temp[32:48], bytes(48))
    # CTR_DRBG_Update (§10.2.1.2) from Key = 0^256, V = 0^128.
    e = Cipher(algorithms.AES(bytes(32)), modes.CTR((1).to_bytes(16, "big"))).encryptor()
    temp = e.update(bytes(48)) + e.finalize()
    temp = bytes(a ^ b for a, b in zip(temp, material))
    return temp[:32], temp[32:]


DRBG_KB, DRBG_VB = drbg_instantiate(ENTROPY + NONCE + PERSO)

M32, M64 = (1 << 32) - 1, (1 << 64) - 1
K256 = [int(x, 16) for x in """
428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5 d807aa98 12835b01 243185be 550c7dc3
72be5d74 80deb1fe 9bdc06a7 c19bf174 e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967 27b70a85 2e1b2138 4d2c6dfc 53380d13
650a7354 766a0abb 81c2c92e 92722c85 a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3 748f82ee 78a5636f 84c87814 8cc70208
90befffa a4506ceb bef9a3f7 c67178f2""".split()]
H256 = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]


def sha256_block(h, block):
    """FIPS 180-4 SHA-256 compression of one 64-byte block from chaining value h."""
    def rotr(x, n):
        return ((x >> n) | (x << (32 - n))) & M32
    w = [int.from_bytes(block[4 * i:4 * i + 4], "big") for i in range(16)]
    for t in range(16, 64):
        s0 = rotr(w[t - 15], 7) ^ rotr(w[t - 15], 18) ^ (w[t - 15] >> 3)
        s1 = rotr(w[t - 2], 17) ^ rotr(w[t - 2], 19) ^ (w[t - 2] >> 10)
        w.append((w[t - 16] + s0 + w[t - 7] + s1) & M32)
    a, b, c, d, e, f, g, hh = h
    for t in range(64):
        t1 = (hh + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + K256[t] + w[t]) & M32
        t2 = ((rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) & M32
        a, b, c, d, e, f, g, hh = (t1 + t2) & M32, a, b, c, (d + t1) & M32, e, f, g
    return [(x + y) & M32 for x, y in zip(h, (a, b, c, d, e, f, g, hh))]


# The model checked against hashlib: one block holding "abc", padded.
assert b"".join(x.to_bytes(4, "big") for x in sha256_block(H256, b"abc\x80" + bytes(52) + (24).to_bytes(8, "big"))) \
    == hashlib.sha256(b"abc").digest()


def words(values, size):
    """Word values as Capstan holds them (a 64-bit integer each), and packed big-endian."""
    return [b"".join(v.to_bytes(8, "little") for v in values), b"".join(v.to_bytes(size, "big") for v in values)]


def forms(target):
    """The forms searched for: a byte string as a Capstan List<int> of bytes holds it (a
    64-bit word each) and packed; a tuple (values, size) of 32- or 64-bit words as words()
    gives them."""
    if isinstance(target, tuple):
        return words(*target)
    return [b"".join(b.to_bytes(8, "little") for b in target), target]


MAC_IPAD = bytes(b ^ 0x36 for b in MAC_BYTES.ljust(64, b"\0"))
MAC_OPAD = bytes(b ^ 0x5C for b in MAC_BYTES.ljust(64, b"\0"))


MODULE_HELD = {"the HMAC key": MAC_BYTES, "the AES-256 key": AEAD_BYTES, "the DRBG's Key": DRBG_KB, "the DRBG's V": DRBG_VB,
               "a secret handle's bytes": SECRET_BYTES, "a secret derived into a handle": CHAIN_BYTES}
CALLER_ONLY = {"the entropy input": ENTROPY, "the nonce": NONCE}
# Key-equivalent values derived from the HMAC key: K0 XOR ipad and opad, as bytes and as the
# big-endian 32-bit message words SHA-256 reads, and the inner and outer chaining values
# after their block (ScHmac.inner and .outer), any of which lets a holder compute tags.
DERIVED = {
    "the HMAC key XOR ipad": MAC_IPAD[:32],
    "the HMAC key XOR opad": MAC_OPAD[:32],
    "the HMAC key XOR ipad as message words": ([int.from_bytes(MAC_IPAD[i:i + 4], "big") for i in range(0, 64, 4)], 4),
    "the HMAC key XOR opad as message words": ([int.from_bytes(MAC_OPAD[i:i + 4], "big") for i in range(0, 64, 4)], 4),
    "the HMAC inner chaining value": (sha256_block(H256, MAC_IPAD), 4),
    "the HMAC outer chaining value": (sha256_block(H256, MAC_OPAD), 4),
}
# The chaining values, held by zeroise.cap's control context at the first pause: finding them
# there shows the search sees words in the form ScHmac holds them.
CONTROL = {n: DERIVED[n] for n in ("the HMAC inner chaining value", "the HMAC outer chaining value")}


READ_SYSCALL = {"x86_64": 0, "aarch64": 63}


def vma_flags(pid, lo):
    """The VmFlags line of the mapping starting at lo, from /proc/<pid>/smaps, or why not."""
    try:
        with open("/proc/%d/smaps" % pid) as smaps:
            inside = False
            for line in smaps:
                head = line.split()
                if head and "-" in head[0] and len(head) >= 5 and not head[0].endswith(":"):
                    inside = int(head[0].split("-")[0], 16) == lo
                elif inside and line.startswith("VmFlags:"):
                    return line.strip()
    except OSError as e:
        return "smaps unreadable: %s" % e
    return "the mapping is gone from smaps"


def scan(pid, targets):
    """The names of the targets found in any readable, writable mapping of the process, in
    any form, and the number of bytes searched. Only pages the process has touched are read
    (/proc/<pid>/pagemap: present or swapped); the rest of a reservation is all zero. Every
    touched page of every such mapping is read; one that cannot be is reported, with its
    mapping, the error and the mapping's VmFlags, and fails the scan."""
    needles = [(name, f) for name, target in targets.items() for f in forms(target)]
    overlap = max(len(f) for _, f in needles)
    hits, searched, unread = set(), 0, []
    page = os.sysconf("SC_PAGE_SIZE")
    with open("/proc/%d/maps" % pid) as maps:
        lines = maps.read().splitlines()
    with open("/proc/%d/mem" % pid, "rb", 0) as mem, open("/proc/%d/pagemap" % pid, "rb", 0) as pm:
        for line in lines:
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
            for a0, a1 in runs:
                at = a0
                tail = b""
                while at < a1:
                    n = min(16 << 20, a1 - at)
                    try:
                        mem.seek(at)
                        buf = mem.read(n)
                        if not buf:
                            raise OSError("end of file")
                    except OSError as e:
                        # This page cannot be read: record exactly where, then go on with the
                        # next page, so that every unreadable page is named and every other is
                        # still searched.
                        unread.append((at, line, str(e)))
                        at += page
                        tail = b""
                        continue
                    searched += len(buf)
                    window = tail + buf
                    for name, f in needles:
                        if f in window:
                            hits.add(name)
                    tail = window[-overlap:]
                    at += len(buf)      # a short read goes on from where it stopped
    if unread:
        regions = {}
        for at, line, err in unread:
            regions.setdefault((line, err), []).append(at)
        detail = "; ".join("%d page(s) from %#x in [%s] (%s; %s)" % (len(pages), pages[0], line, err,
                                                                     vma_flags(pid, int(line.split("-")[0], 16)))
                           for (line, err), pages in regions.items())
        raise RuntimeError("%d bytes of touched, writable memory could not be read: %s" % (page * len(unread), detail))
    return hits, searched


def reads_done(pid):
    """The read system calls the process has completed (syscr in /proc/<pid>/io). The kernel
    counts a read when it returns (vfs_read), not while it is blocked."""
    with open("/proc/%d/io" % pid) as f:
        for line in f:
            if line.startswith("syscr:"):
                return int(line.split()[1])
    raise OSError("no syscr in /proc/%d/io" % pid)


def wait_blocked(p, after=None):
    """Wait until the process is blocked reading standard input at a pause: asleep in read on
    descriptor 0, with nothing left in the pipe (FIONREAD on its write end), and, given after
    (what this returned at the previous pause), having completed a read since then. Returns
    the number of reads completed, or None if the process ended or the wait timed out.

    /proc/<pid>/syscall alone does not show which read it is. Just after this test writes
    "go" to wake the program from the first pause, the program can still be seen inside that
    read (the kernel is waking it: /proc/<pid>/stat shows it running), and taking that for
    the second pause let the second scan run while the program was still zeroising and
    collecting, unmapping memory as it went: the pages it unmapped failed to read with EIO
    (CI on #1172 and #1185; reproduced locally in about one run in four on two CPUs). Now the program must have finished the read that the previous pause
    was in (syscr has grown), and consumed everything written to it, and be asleep (state S)
    in another read of descriptor 0; it reads standard input only at its pauses, so that read
    is the next pause."""
    deadline = time.time() + 300
    while time.time() < deadline:
        if p.poll() is not None:
            return None
        try:
            with open("/proc/%d/syscall" % p.pid) as f:
                call = f.read().split()
            done = reads_done(p.pid)
            with open("/proc/%d/stat" % p.pid) as f:
                state = f.read().rsplit(")", 1)[1].split()[0]
        except PermissionError:
            raise
        except OSError:
            call, done, state = [], None, ""
        pending = struct.unpack("i", fcntl.ioctl(p.stdin.fileno(), termios.FIONREAD, b"\0\0\0\0"))[0]
        if (len(call) >= 2 and call[0] == str(READ_SYSCALL[platform.machine()]) and int(call[1], 16) == 0
                and state == "S" and pending == 0 and done is not None and (after is None or done > after)):
            return done
        time.sleep(0.05)
    return None


def check(exe, what, precise):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CAPSTAN_")}
    p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    try:
        paused = wait_blocked(p)
        if paused is None:
            return "FAIL %s: did not reach its first pause: %s" % (what, p.communicate(timeout=60))
        hits, first = scan(p.pid, {**MODULE_HELD, **CONTROL, **CALLER_ONLY})
        missing = [n for n in {**MODULE_HELD, **CONTROL} if n not in hits]
        if missing:
            return "FAIL %s: before zeroisation, %s not found in memory (the search cannot be trusted)" % (what, ", ".join(missing))
        stale = [n for n in CALLER_ONLY if n in hits] if precise else []
        if stale:
            return "FAIL %s: %s still in memory after its list was freed and collected" % (what, ", ".join(stale))
        p.stdin.write(b"go\n")
        p.stdin.flush()
        if wait_blocked(p, paused) is None:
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
    if platform.system() != "Linux" or platform.machine() not in READ_SYSCALL:
        print("seachest zeroise: not run (reads /proc; Linux on x86-64 or AArch64 only)")
        return 0
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "zeroise.cap")
    results = []
    with tempfile.TemporaryDirectory() as d:
        c, cexe = os.path.join(d, "z.c"), os.path.join(d, "zc")
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c, api, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL C build:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        r = subprocess.run([cc] + flags + [c, "-o", cexe, "-lm"], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL C compile:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        try:
            results.append(check(cexe, "C build", False))
        except PermissionError:
            print("seachest zeroise: not run (this environment forbids reading a child's memory, e.g. ptrace_scope 3)")
            return 0
        except RuntimeError as e:
            results.append("FAIL C build: %s" % e)
        if platform.machine() == "x86_64":
            exe = os.path.join(d, "zn")
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", exe, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), api, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL native build:\n" + (r.stdout + r.stderr)[-1500:])
                return 1
            os.chmod(exe, 0o700)
            try:
                results.append(check(exe, "native build", True))
            except RuntimeError as e:
                results.append("FAIL native build: %s" % e)
    for res in results:
        if res.startswith("FAIL"):
            print(res)
            return 1
    print("seachest zeroise: the HMAC key, AES-256 key, DRBG Key and V and two secret handles are in memory while in use; after the zeroise "
          "services and a collection, none of them, nor the HMAC key's padded forms and chaining values, is in memory in "
          "the forms searched; freed entropy and nonce lists are wiped (" + "; ".join(results) + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
