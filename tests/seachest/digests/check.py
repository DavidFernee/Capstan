#!/usr/bin/env python3
"""Seachest's digest-only handle (seachest_open_digests), the handle the compiler hashes with.

    check.py CAPSTANC CC [CFLAGS...]

Decision 12 (docs/architecture/DECISIONS-2026-12-13.md): the compiler hashes through Seachest's
public interface, on a handle that runs the integrity test and the digest self-tests and refuses
every service needing randomness. digests.cap uses only the public interface, so it is built with
no test option, as a C build and (on Linux x86-64) natively, and every line must equal the
expected line:

- the handle's digests equal hashlib's (the known answers, and what the internal functions give,
  which the compiler used before), approved only in the native build, whose integrity test
  verified the sealed image;
- every service needing randomness (random bytes, every key generation, encapsulation, sealing,
  GMAC, signing) refuses it with the handle's reason, and so does every other service but the
  digests, each without putting the module in the error state;
- the module stays operational, another handle keeps its DRBG, and zeroisation ends the handle.

stop.cap, one of Seachest's pinned tests (built with --seachest-tests, so CAPSTANC is the test
compiler), runs the compiler's own compiler/digests.cap, unchanged, after a SHA-256 self-test
failure made process-wide: the compiler's digest must stop the program with Seachest's error,
whether its handle was opened before the failure or is opened after it.

Then, natively, the compiler itself: the production native compiler carries Seachest, so its first
digest runs Seachest's integrity test over its own image. With one byte changed in a Seachest
function it never calls before that test (located with the symbol map of a native build of the
compiler), it must stop with Seachest's error instead of computing any digest.
"""
import hashlib, os, platform, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REASON = ("digest-only handle (seachest_open_digests): it serves only seachest_sha256 and "
          "seachest_digest; it has no DRBG and makes no keys")
VERIFIED = "verified"
NOT_APPLICABLE = "not applicable: a C build carries no sealed code block (only the native executable is the validated module)"
STOP = "error: Seachest refused a SHA-256 digest the compiler needs (error state: integrity test failed"
REFUSED = ["random", "mac-key-generate", "cmac-key-generate", "aead-key-generate", "wrap-key-generate",
           "signing-key-generate-p256", "signing-key-generate-p384", "signing-key-generate-mldsa",
           "signing-key-generate-hybrid", "kem-key-generate-p256", "kem-key-generate-p384",
           "kem-key-generate-mlkem", "kem-key-generate-hybrid", "kem-encapsulate-p256",
           "kem-encapsulate-mlkem", "kem-encapsulate-aead-p256", "aead-seal", "gmac", "sign",
           "mac-key-import", "cmac-key-import", "aead-key-import", "wrap-key-import", "kdf", "hkdf",
           "pbkdf2", "verify-p256", "rsa-verify", "aead-open", "gmac-verify", "mac", "mac-verify",
           "cmac", "cmac-verify", "kem-decapsulate", "kem-decapsulate-aead", "aead-key-wrap",
           "aead-key-unwrap", "wrap-key-wrap", "wrap-key-unwrap"]
SRC = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap", "compiler/ranges.cap",
       "compiler/codegen.cap", "compiler/native.cap", "compiler/seachest_embed.cap", "lib/seachest/api.cap",
       "compiler/digests.cap", "compiler/seachest_pin.cap", "compiler/privileged_pin.cap", "build/privileged_table.cap",
       "compiler/authority_production.cap", "compiler/main.cap"]
CAST_STOP = "error: Seachest refused a SHA-256 digest the compiler needs (error state: "
BROKEN = "broken error state: SHA-256 self-test failed"


def fill(n, v):
    return bytes((v + i) & 255 for i in range(n))


def expected(native):
    a = "true" if native else "false"
    integrity = VERIFIED if native else NOT_APPLICABLE
    st = f"operational=true random=false approved={a} integrity={integrity} [{REASON}]"
    h = lambda name, data: hashlib.new(name, data).hexdigest() + " " + a
    out = [f"status-open {st}",
           "sha256-abc " + h("sha256", b"abc"),
           "digest-sha256-abc " + h("sha256", b"abc"),
           "digest-sha384-abc " + h("sha384", b"abc"),
           "digest-sha512-abc " + h("sha512", b"abc"),
           "digest-sha3-256-abc " + h("sha3_256", b"abc"),
           "digest-sha3-512-abc " + h("sha3_512", b"abc"),
           "sha256-empty " + h("sha256", b""),
           "sha256-1000 " + h("sha256", fill(1000, 7)),
           "sha256-not-bytes error input is not a list of bytes"]
    out += [f"{name} refused {REASON}" for name in REFUSED]
    out += [f"status-after-refusals {st}",
            "sha256-abc-again " + h("sha256", b"abc"),
            f"self-test operational=true [{REASON}]",
            "other-handle-random served",
            "after-zeroise error zeroised"]
    return out


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=600, **kw)


def compare(what, got, want):
    lines = got.splitlines()
    for i, w in enumerate(want):
        g = lines[i] if i < len(lines) else "<missing>"
        if g != w:
            print(f"FAIL {what}, line {i + 1}:\n  got:  {g}\n  want: {w}")
            sys.exit(1)
    if len(lines) != len(want):
        print(f"FAIL {what}: {len(lines)} lines, expected {len(want)}")
        sys.exit(1)


def file_offset(image, addr):
    """The file offset of virtual address addr in a 64-bit ELF (its PT_LOAD segments)."""
    phoff, = struct.unpack_from("<Q", image, 32)
    phentsize, phnum = struct.unpack_from("<HH", image, 54)
    for i in range(phnum):
        o = phoff + i * phentsize
        ptype, _, offset, vaddr, _, filesz = struct.unpack_from("<IIQQQQ", image, o)
        if ptype == 1 and vaddr <= addr < vaddr + filesz:
            return offset + (addr - vaddr)
    raise ValueError(f"address {addr:#x} is not in a loaded segment")


def cast_failure_stops(label, exe):
    """stop.cap: after a SHA-256 self-test failure, the compiler's digest stops the program."""
    for arg, before in (([], ["before 32"]), (["first"], [])):
        r = run([exe] + arg)
        lines = r.stdout.splitlines()
        if (r.returncode != 1 or lines[:len(before) + 1] != before + [BROKEN] or len(lines) != len(before) + 2
                or not lines[-1].startswith(CAST_STOP) or "not stopped" in r.stdout):
            print(f"FAIL {label} stop.cap {' '.join(arg)}: the compiler's digest did not stop after a SHA-256 self-test failure "
                  f"(exit {r.returncode}):\n{r.stdout[-1200:]}{r.stderr[-400:]}")
            sys.exit(1)


def compiler_stops(capstanc, d):
    """A native production compiler with one byte of a Seachest function changed stops at its first
    digest, with Seachest's error; unchanged, it compiles the same program."""
    src = [os.path.join(ROOT, f) for f in SRC]
    if not all(os.path.exists(f) for f in src):
        return "skipped (the privileged table is not built)"
    cn, cmap = os.path.join(d, "capn"), os.path.join(d, "capn.map")
    r = run([capstanc, "native", "-o", cn, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), "--map", cmap] + src)
    if r.returncode != 0:
        print("FAIL native build of the compiler:\n" + (r.stdout + r.stderr)[-1500:])
        sys.exit(1)
    os.chmod(cn, 0o755)
    target = None
    for line in open(cmap):
        parts = line.split()
        if len(parts) >= 2 and parts[-1] == "sc_mldsa_verify_mu":
            target = int(parts[0], 16)
    if target is None:
        print("FAIL the compiler's symbol map has no sc_mldsa_verify_mu")
        sys.exit(1)
    # A program whose loading needs a digest: it imports Seachest, whose files the compiler pins.
    prog = [os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "digests.cap")]
    r = run([cn, "check"] + prog)
    if r.returncode != 0:
        print("FAIL the unchanged native compiler did not check digests.cap:\n" + (r.stdout + r.stderr)[-1500:])
        sys.exit(1)
    image = bytearray(open(cn, "rb").read())
    at = file_offset(image, target + 8)
    image[at] ^= 0x01
    bad = os.path.join(d, "capn-bad")
    open(bad, "wb").write(image)
    os.chmod(bad, 0o755)
    r = run([bad, "check"] + prog)
    if r.returncode != 1 or STOP not in r.stdout:
        print(f"FAIL the native compiler with a changed Seachest byte did not stop (exit {r.returncode}):\n" + (r.stdout + r.stderr)[-1500:])
        sys.exit(1)
    # A program that needs no digest is still checked: the module is opened on the first digest.
    plain = os.path.join(d, "plain.cap")
    open(plain, "w").write("int main() { return 0; }\n")
    r = run([bad, "check", plain])
    if r.returncode != 0:
        print(f"FAIL the changed native compiler refused a program that needs no digest (exit {r.returncode}):\n" + r.stdout[-800:])
        sys.exit(1)
    return "the native compiler with one Seachest byte changed stops at its first digest"


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    prog = [os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "digests.cap")]
    with tempfile.TemporaryDirectory() as d:
        c, cexe = os.path.join(d, "d.c"), os.path.join(d, "dc")
        r = run([capstanc, "build", "--strict", "-o", c] + prog)
        if r.returncode != 0:
            print("FAIL C build:\n" + (r.stdout + r.stderr)[-1500:])
            sys.exit(1)
        r = run([cc] + flags + [c, "-o", cexe])
        if r.returncode != 0:
            print("FAIL cc:\n" + r.stderr[-1500:])
            sys.exit(1)
        r = run([cexe])
        if r.returncode != 0:
            print(f"FAIL C run (exit {r.returncode}):\n" + (r.stdout + r.stderr)[-1500:])
            sys.exit(1)
        compare("C build", r.stdout, expected(False))
        stop = [os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(ROOT, "compiler/digests.cap"), os.path.join(HERE, "stop.cap")]
        sc, scexe = os.path.join(d, "s.c"), os.path.join(d, "sc")
        r = run([capstanc, "build", "--seachest-tests", "-o", sc] + stop)
        if r.returncode != 0:
            print("FAIL C build of stop.cap (CAPSTANC must be the test compiler):\n" + (r.stdout + r.stderr)[-1500:])
            sys.exit(1)
        r = run([cc] + flags + [sc, "-o", scexe])
        if r.returncode != 0:
            print("FAIL cc stop.cap:\n" + r.stderr[-1500:])
            sys.exit(1)
        cast_failure_stops("C", scexe)
        note = "native: skipped (not Linux x86-64)"
        if platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64"):
            n = os.path.join(d, "dn")
            r = run([capstanc, "native", "-o", n, "--rt", os.path.join(ROOT, "lib/native/rt.cap")] + prog)
            if r.returncode != 0:
                print("FAIL native build:\n" + (r.stdout + r.stderr)[-1500:])
                sys.exit(1)
            os.chmod(n, 0o755)
            r = run([n])
            if r.returncode != 0:
                print(f"FAIL native run (exit {r.returncode}):\n" + (r.stdout + r.stderr)[-1500:])
                sys.exit(1)
            compare("native build", r.stdout, expected(True))
            sn = os.path.join(d, "sn")
            r = run([capstanc, "native", "--seachest-tests", "-o", sn, "--rt", os.path.join(ROOT, "lib/native/rt.cap")] + stop)
            if r.returncode != 0:
                print("FAIL native build of stop.cap:\n" + (r.stdout + r.stderr)[-1500:])
                sys.exit(1)
            os.chmod(sn, 0o755)
            cast_failure_stops("native", sn)
            note = "native: approved after the integrity test; " + compiler_stops(capstanc, d)
    print(f"seachest digest-only handle: digests equal hashlib's, {len(REFUSED)} other services refused "
          f"without entering the error state; the compiler's digest stops after a SHA-256 self-test failure; {note}")


if __name__ == "__main__":
    main()
