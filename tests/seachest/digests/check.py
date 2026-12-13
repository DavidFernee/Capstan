#!/usr/bin/env python3
"""Seachest's digests without a DRBG: the handle-free digest the compiler uses, and the
digest-only handle.

    check.py CAPSTANC CC [CFLAGS...]

Decisions 12 and 13 (docs/architecture/DECISIONS-2026-12-13.md): the compiler hashes through
Seachest's public interface, with seachest_sha256_unapproved (lib/seachest/sha256_public.cap): no
handle, no DRBG, no integrity test, and its result is never approved. Programs that want approved
digests without a DRBG use the digest-only handle, seachest_open_digests() (api.cap).

- public.cap, an ordinary program built with sha256_public.cap alone and no option: the digest is
  hashlib's (FIPS 180-4 known answers), never approved, and invalid input is refused, in a C build
  and natively.
- A program may call the public digest without privilege, but not what lies behind it: sc_sha256,
  the checks in sha256_kat.cap, and the failure-test service (without --seachest-tests, or from a
  file whose text is not a pinned Seachest test) are refused; so is ignoring the error.
- One implementation: the public digest and the compiler's helper hold no SHA-256 code of their
  own; the public digest calls sc_sha256, and only sha256.cap in lib/seachest/ holds SHA-256's
  round constants and compression function.
- stop.cap, one of Seachest's pinned tests (built with --seachest-tests, so CAPSTANC is the test
  compiler), runs the compiler's own compiler/digests.cap, unchanged: after the public digest's own
  known-answer test is made to fail, or after a handle's SHA-256 self-test fails process-wide, the
  compiler's next digest stops the program with Seachest's error, in a C build and natively.
- ready.cap, a pinned Seachest test: seachest_ready refuses the digest-only handle even when a
  service asks for no self-test or digest self-tests only; only the digest services opt in.
- sha256_kat.cap's copies of the error-state bit, the 64 MiB bound and the known answer equal
  api.cap's and selftest.cap's.
- digests.cap: the digest-only handle's digests equal hashlib's, approved only in the native
  build, whose integrity test verified the sealed image; every other service (randomness first)
  refuses it with the handle's reason, without putting the module in the error state.
"""
import hashlib, os, platform, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REASON = ("digest-only handle (seachest_open_digests): it serves only seachest_sha256 and "
          "seachest_digest; it has no DRBG and makes no keys")
VERIFIED = "verified"
NOT_APPLICABLE = "not applicable: a C build carries no sealed code block (only the native executable is the validated module)"
REFUSED = ["random", "mac-key-generate", "cmac-key-generate", "aead-key-generate", "wrap-key-generate",
           "signing-key-generate-p256", "signing-key-generate-p384", "signing-key-generate-mldsa",
           "signing-key-generate-hybrid", "kem-key-generate-p256", "kem-key-generate-p384",
           "kem-key-generate-mlkem", "kem-key-generate-hybrid", "kem-encapsulate-p256",
           "kem-encapsulate-mlkem", "kem-encapsulate-aead-p256", "aead-seal", "gmac", "sign",
           "mac-key-import", "cmac-key-import", "aead-key-import", "wrap-key-import", "kdf", "hkdf",
           "pbkdf2", "verify-p256", "rsa-verify", "aead-open", "gmac-verify", "mac", "mac-verify",
           "cmac", "cmac-verify", "kem-decapsulate", "kem-decapsulate-aead", "aead-key-wrap",
           "aead-key-unwrap", "wrap-key-wrap", "wrap-key-unwrap"]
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


def cast_failure_stops(label, exe):
    """stop.cap: after a SHA-256 self-test failure, the compiler's digest stops the program."""
    for arg in ("own", "handle"):
        r = run([exe, arg])
        lines = r.stdout.splitlines()
        if (r.returncode != 1 or lines[:2] != ["before 32", BROKEN] or len(lines) != 3
                or not lines[-1].startswith(CAST_STOP) or "not stopped" in r.stdout):
            print(f"FAIL {label} stop.cap {arg}: the compiler's digest did not stop after a SHA-256 self-test failure "
                  f"(exit {r.returncode}):\n{r.stdout[-1200:]}{r.stderr[-400:]}")
            sys.exit(1)


def public_expected():
    h = lambda data: hashlib.sha256(data).hexdigest()
    return ["abc " + h(b"abc"), "empty " + h(b""), "448 " + h(fill(56, 0)), "1000 " + h(fill(1000, 7)),
            "not-bytes error input is not a list of bytes", "negative error input is not a list of bytes",
            "abc-again " + h(b"abc")]


# Programs that must not compile beside sha256_public.cap: they reach behind the public digest,
# or ignore its error.
MUST_FAIL = {
    "internal-sha256": ("void main() { println(to_text(sc_sha256(new List<int>()).len())); }",
                        "error[CWE-284]: sc_sha256() is internal to Seachest"),
    "internal-checks": ("void main() { println(sc_sha256_unapproved_refusal(new List<int>(), true)); }",
                        "error[CWE-284]: sc_sha256_unapproved_refusal() is internal to Seachest"),
    "internal-constant": ("void main() { println(to_text(SC_SHA256_MAX_INPUT)); }",
                          "is internal to Seachest"),
    "failure-service": ("void main() { match (seachest_sha256_unapproved_for_failure_test(new List<int>())) { case Ok(d) { println(to_text(d.len())); } case Error(w) { println(w); } } }",
                        "error[CWE-489]: seachest_sha256_unapproved_for_failure_test() is for Seachest's own tests"),
    "ignore-error": ("void main() { match (seachest_sha256_unapproved(new List<int>())) { case Ok(d) { println(to_text(d.len())); } } }",
                     "CWE-478"),
}


def must_fail(capstanc, d):
    public = os.path.join(ROOT, "lib/seachest/sha256_public.cap")
    for name, (src, want) in MUST_FAIL.items():
        f = os.path.join(d, name + ".cap")
        open(f, "w").write(src + "\n")
        for opts in ([], ["--seachest-tests"]) if name == "failure-service" else ([],):
            r = run([capstanc, "check"] + opts + [public, f])
            if r.returncode == 0 or want not in r.stdout:
                print(f"FAIL {name} {' '.join(opts)}: not refused with {want!r} (exit {r.returncode}):\n{r.stdout[-800:]}")
                sys.exit(1)


def one_implementation():
    """No second SHA-256: only sha256.cap holds its round constants and compression function; the
    public digest calls sc_sha256 and the compiler's helper calls the public digest."""
    strip = lambda t: re.sub(r"//[^\n]*", " ", t)
    holders = []
    seachest = os.path.join(ROOT, "lib/seachest")
    for n in sorted(os.listdir(seachest)):
        if n.endswith(".cap"):
            text = strip(open(os.path.join(seachest, n)).read())
            # SHA-256's round constants, and a compression function over them, exist once.
            if re.search(r"0x428a2f98\b", text, re.I) or re.search(r"void sc_sha256_compress\(", text):
                holders.append(n)
    if holders != ["sha256.cap"]:
        print(f"FAIL SHA-256's round constants or compression are in {holders}, not in sha256.cap alone")
        sys.exit(1)
    public = strip(open(os.path.join(seachest, "sha256_public.cap")).read())
    helper = strip(open(os.path.join(ROOT, "compiler/digests.cap")).read())
    if public.count("sc_sha256(msg)") != 2 or re.search(r"sc_sha256_(block|compress|k)\b", public):
        print("FAIL sha256_public.cap does not take its digest from sc_sha256 alone")
        sys.exit(1)
    if "seachest_sha256_unapproved(bytes)" not in helper or re.search(r"sc_sha256|0x[0-9a-f]{8}", helper, re.I):
        print("FAIL compiler/digests.cap does not take its digest from seachest_sha256_unapproved alone")
        sys.exit(1)


def kat_constants():
    """sha256_kat.cap cannot import api.cap or selftest.cap, so its copies must equal theirs: the
    error-state bit, the 64 MiB bound and SHA-256's known answer."""
    read = lambda f: open(os.path.join(ROOT, "lib/seachest", f)).read()
    const = lambda text, name: int(re.search(r"^const int " + name + r" = (\d+);", text, re.M).group(1))
    api, kat, selftest = read("api.cap"), read("sha256_kat.cap"), read("selftest.cap")
    pairs = [("SEACHEST_PROCESS_FAILED", const(api, "SEACHEST_PROCESS_FAILED"), const(kat, "SC_SHA256_PROCESS_FAILED")),
             ("SEACHEST_MAX_DIGEST_INPUT", const(api, "SEACHEST_MAX_DIGEST_INPUT"), const(kat, "SC_SHA256_MAX_INPUT"))]
    cast = re.search(r'bool sc_cast_sha256\(bool corrupt\) \{\s*List<int> want = sc_kat\("([0-9a-f]{64})"', selftest).group(1)
    mine = re.search(r'string want = "([0-9a-f]{64})";', kat).group(1)
    pairs.append(("SHA-256 known answer", cast, mine))
    pairs.append(("SHA-256 known answer (hashlib)", hashlib.sha256(b"abc").hexdigest(), mine))
    for what, theirs, ours in pairs:
        if theirs != ours:
            print(f"FAIL sha256_kat.cap's copy of {what} is {ours}, not {theirs}")
            sys.exit(1)


READY = [f"{h} {c} {'true' if h == 'full' else 'false'}" for h in ("full", "digests") for c in (0, 1, 2, 4, 7)] + ["digests sha256 32"]


def build_run(capstanc, cc, flags, d, name, files, opts=(), native=False, check=True):
    exe = os.path.join(d, name)
    if native:
        r = run([capstanc, "native"] + list(opts) + ["-o", exe, "--rt", os.path.join(ROOT, "lib/native/rt.cap")] + files)
    else:
        c = exe + ".c"
        r = run([capstanc, "build"] + list(opts) + ["-o", c] + files)
        if r.returncode == 0:
            r = run([cc] + flags + [c, "-o", exe])
    if r.returncode != 0:
        print(f"FAIL build of {name}:\n" + (r.stdout + r.stderr)[-1500:])
        sys.exit(1)
    os.chmod(exe, 0o755)
    return exe


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    public = [os.path.join(ROOT, "lib/seachest/sha256_public.cap"), os.path.join(HERE, "public.cap")]
    handle = [os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "digests.cap")]
    stop = [os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(ROOT, "lib/seachest/sha256_public.cap"),
            os.path.join(ROOT, "compiler/digests.cap"), os.path.join(HERE, "stop.cap")]
    one_implementation()
    kat_constants()
    ready = [os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "ready.cap")]
    with tempfile.TemporaryDirectory() as d:
        must_fail(capstanc, d)
        for label, nat in (("C", False), ("native", True)) if native else (("C", False),):
            exe = build_run(capstanc, cc, flags, d, "public-" + label, public, native=nat)
            r = run([exe])
            if r.returncode != 0:
                print(f"FAIL public.cap {label} (exit {r.returncode}):\n" + (r.stdout + r.stderr)[-1500:])
                sys.exit(1)
            compare(f"public.cap {label}", r.stdout, public_expected())
            exe = build_run(capstanc, cc, flags, d, "stop-" + label, stop, opts=["--seachest-tests"], native=nat)
            cast_failure_stops(label, exe)
            exe = build_run(capstanc, cc, flags, d, "ready-" + label, ready, opts=["--seachest-tests"], native=nat)
            r = run([exe])
            if r.returncode != 0:
                print(f"FAIL ready.cap {label} (exit {r.returncode}):\n" + (r.stdout + r.stderr)[-1500:])
                sys.exit(1)
            compare(f"ready.cap {label}", r.stdout, READY)
            exe = build_run(capstanc, cc, flags, d, "handle-" + label, handle, native=nat)
            r = run([exe])
            if r.returncode != 0:
                print(f"FAIL digests.cap {label} (exit {r.returncode}):\n" + (r.stdout + r.stderr)[-1500:])
                sys.exit(1)
            compare(f"digests.cap {label}", r.stdout, expected(nat))
    print(f"seachest digests without a DRBG: the public handle-free digest agrees with hashlib, is never approved, "
          f"and needs no privilege, while {len(MUST_FAIL)} programs reaching behind it or ignoring its error are refused; "
          f"SHA-256 has one implementation and sha256_kat.cap's constants equal api.cap's and selftest.cap's; the digest-only handle is refused by seachest_ready even for no self-test or digest self-tests only; the compiler's digest stops after a known-answer failure (its own or a handle's); "
          f"the digest-only handle agrees with hashlib (approved natively) and {len(REFUSED)} other services refuse it "
          f"without entering the error state ({'C and native' if native else 'C only: not Linux x86-64'})")


if __name__ == "__main__":
    main()
