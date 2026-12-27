#!/usr/bin/env python3
"""Shroud keyboard: the XKB keymap reader against libxkbcommon, golden digests and hostile input.

    python3 tests/shroud/check_xkb.py <capstanc> <cc> [cflags...] [--update]

1. tests/shroud/xkb_keyboard.cap: key and text events, repeat, hostile keymaps and
   malformed wl_keyboard frames (assertions inside the program).
2. tests/shroud/xkb_dump.cap prints the keysym for every key of the four keymaps in
   tests/shroud/xkb/ (US, German, French, US+Russian; serialized by libxkbcommon 1.6
   from xkeyboard-config) under 14 modifier masks and 2 layouts, plus the repeat
   flag. The output's SHA-256 must match tests/shroud/xkb/expected.txt.
3. Where libxkbcommon is installed, the same table is computed with
   xkb_state_key_get_one_sym and xkb_keymap_key_repeats and compared entry by
   entry. Three known differences are allowed and counted:
   - keysyms in the evdev range 0x10081000..0x10081FFF that are newer than the X11
     headers the name table was generated from read as NoSymbol in Shroud;
   - libxkbcommon 1.6 upper-cases MICRO SIGN to the raw value 0x39C, which is not a
     keysym; Shroud gives Greek_MU (0x7CC, U+039C);
   - libxkbcommon 1.6 upper-cases LATIN SMALL LETTER LONG S to the Unicode-form
     keysym 0x1000053; Shroud gives the canonical keysym S (0x53), the same character.
4. Where the installed X11 keysym headers (/usr/include/X11, or $X11_INCLUDE) have
   the SHA-256 values recorded in lib/shroud/xkb_keysyms.cap, the table must be
   exactly what tests/shroud/gen_xkb_keysyms.py generates from them. Other headers
   give a notice (a failure where XKB_REQUIRE_PINNED_HEADERS=1): regenerate the table.
5. 300 seeded mutations of the keymaps (truncation, byte flips, insertions,
   deletions, duplicated spans) must each be accepted or rejected cleanly: exit 0
   with "ok" or "rejected", never a runtime stop, under the given flags (the test
   suite also runs this under UBSan in trap mode).
"""
import ctypes, ctypes.util, hashlib, os, random, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Decision 18: a program reaches the files its command line names only through the directories
# bin/capstan-launch opens and passes.
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
LIB = sorted(os.path.join("lib/shroud", f) for f in os.listdir(os.path.join(ROOT, "lib/shroud")) if f.endswith(".cap"))
LAYOUTS = ["us", "de", "fr", "us_ru"]
EXPECTED = os.path.join(ROOT, "tests/shroud/xkb/expected.txt")
MASKS = [0, 1, 2, 3, 4, 8, 16, 17, 128, 129, 130, 12, 32, 64]  # must match xkb_dump.cap


def build(capstanc, cc, cflags, tmp, main, name):
    c = os.path.join(tmp, name + ".c")
    exe = os.path.join(tmp, name)
    r = subprocess.run([capstanc, "build", "--strict", "-o", c] + LIB + [main], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{main}: capstanc failed:\n{r.stdout}{r.stderr}")
    r = subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe, "-lm"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{main}: {cc} failed:\n{r.stdout}{r.stderr}")
    return exe


def dump(exe, path):
    r = subprocess.run(LAUNCH + [exe, path], cwd=ROOT, capture_output=True, text=True, timeout=120)
    return r


def libxkbcommon():
    name = ctypes.util.find_library("xkbcommon") or "libxkbcommon.so.0"
    try:
        x = ctypes.CDLL(name)
    except OSError:
        return None
    V = ctypes.c_void_p
    x.xkb_context_new.restype = V
    x.xkb_context_new.argtypes = [ctypes.c_int]
    x.xkb_keymap_new_from_string.restype = V
    x.xkb_keymap_new_from_string.argtypes = [V, ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
    x.xkb_state_new.restype = V
    x.xkb_state_new.argtypes = [V]
    x.xkb_state_update_mask.argtypes = [V] + [ctypes.c_uint32] * 6
    x.xkb_state_key_get_one_sym.argtypes = [V, ctypes.c_uint32]
    x.xkb_state_key_get_one_sym.restype = ctypes.c_uint32
    x.xkb_keymap_key_repeats.argtypes = [V, ctypes.c_uint32]
    x.xkb_state_unref.argtypes = [V]
    x.xkb_keymap_unref.argtypes = [V]
    x.xkb_context_unref.argtypes = [V]
    return x


def differential(x, path, lines):
    ctx = x.xkb_context_new(0)
    with open(path, "rb") as f:
        km = x.xkb_keymap_new_from_string(ctx, f.read(), 1, 0)
    if not km:
        sys.exit(f"xkb: libxkbcommon rejects {path}")
    st = x.xkb_state_new(km)
    compared = tolerated = 0
    bad = []
    for line in lines:
        f = line.split()
        kc = int(f[0])
        ref_rep = "r" if x.xkb_keymap_key_repeats(km, kc) else "-"
        if ref_rep != f[1]:
            bad.append(f"key {kc}: repeat {f[1]}, libxkbcommon {ref_rep}")
        i = 2
        for layout in (0, 1):
            for m in MASKS:
                x.xkb_state_update_mask(st, m, 0, 0, 0, 0, layout)
                ref = x.xkb_state_key_get_one_sym(st, kc)
                mine = int(f[i])
                i += 1
                compared += 1
                if ref == mine:
                    continue
                if mine == 0 and 0x10081000 <= ref <= 0x10081FFF:
                    tolerated += 1
                    continue
                if mine < 0x100 and ref == mine + 0x01000000:
                    tolerated += 1
                    continue
                if ref == 0x39C and mine == 0x7CC:
                    tolerated += 1
                    continue
                bad.append(f"key {kc} layout {layout} mask {m:#x}: Shroud {mine:#x}, libxkbcommon {ref:#x}")
    x.xkb_state_unref(st)
    x.xkb_keymap_unref(km)
    x.xkb_context_unref(ctx)
    if bad:
        sys.exit(f"xkb: {path} differs from libxkbcommon in {len(bad)} places:\n" + "\n".join(bad[:20]))
    return compared, tolerated


def mutate(data, rng):
    b = bytearray(data)
    op = rng.randrange(5)
    if op == 0:
        return bytes(b[: rng.randrange(len(b))])
    if op == 1:
        for _ in range(rng.randrange(1, 8)):
            b[rng.randrange(len(b))] = rng.randrange(256)
        return bytes(b)
    if op == 2:
        at = rng.randrange(len(b))
        return bytes(b[:at] + bytes(rng.choice(b"{}[]()<>;,=+\"/*#\x00\xff") for _ in range(rng.randrange(1, 40))) + b[at:])
    if op == 3:
        at = rng.randrange(len(b))
        return bytes(b[:at] + b[at + rng.randrange(1, 2000):])
    at = rng.randrange(len(b))
    span = b[at: at + rng.randrange(1, 4000)]
    return bytes(b[:at] + span * rng.randrange(2, 6) + b[at:])


def check_table():
    """The table must be exactly what the generator makes from the pinned headers.

    The headers' SHA-256 values are recorded in lib/shroud/xkb_keysyms.cap. Where the
    installed headers have those hashes, the table is regenerated and compared byte
    for byte. Where they differ (the runner image updated x11proto), ordinary runs
    report it as a notice, so pull requests do not depend on the image; with
    XKB_REQUIRE_PINNED_HEADERS=1 (ci.yml's full runs: the nightly, merge trains and a dispatch
    with full: true) they fail so that someone regenerates.
    """
    headers = os.environ.get("X11_INCLUDE", "/usr/include/X11")
    names = ("keysymdef.h", "XF86keysym.h", "Sunkeysym.h")
    if not all(os.path.isfile(os.path.join(headers, h)) for h in names):
        return "X11 keysym headers not installed: generated-table check skipped"
    table = os.path.join(ROOT, "lib/shroud/xkb_keysyms.cap")
    with open(table) as f:
        current = f.read()
    pinned = dict(re.findall(r"^// source sha256 (\S+) ([0-9a-f]{64})$", current, re.M))
    if sorted(pinned) != sorted(names):
        sys.exit("xkb: lib/shroud/xkb_keysyms.cap does not record the SHA-256 of its three source headers; regenerate it")
    changed = []
    for h in names:
        with open(os.path.join(headers, h), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != pinned[h]:
                changed.append(h)
    if changed:
        notice = "X11 headers changed upstream (" + ", ".join(changed) + "): regenerate the table with tests/shroud/gen_xkb_keysyms.py; generated-table check skipped"
        # Only XKB_REQUIRE_PINNED_HEADERS decides: ci.yml sets it from its full-run condition,
        # so the nightly and every merge train fail here alike (never the event name alone).
        if os.environ.get("XKB_REQUIRE_PINNED_HEADERS") == "1":
            sys.exit("xkb: " + notice)
        return notice
    r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tests/shroud/gen_xkb_keysyms.py"), headers], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"xkb: gen_xkb_keysyms.py failed:\n{r.stderr}")
    if current != r.stdout:
        sys.exit("xkb: lib/shroud/xkb_keysyms.cap differs from what tests/shroud/gen_xkb_keysyms.py generates from the pinned headers; regenerate it")
    return "generated keysym table matches the pinned X11 headers"


def main():
    args = [a for a in sys.argv[1:] if a != "--update"]
    update = "--update" in sys.argv
    if len(args) < 2:
        sys.exit(__doc__)
    capstanc = os.path.abspath(args[0]) if os.path.exists(args[0]) else args[0]
    cc, cflags = args[1], args[2:]
    if not any(f.startswith("-O") for f in cflags):
        cflags = ["-O2"] + cflags
    report = [check_table()]
    with tempfile.TemporaryDirectory() as tmp:
        beh = build(capstanc, cc, cflags, tmp, "tests/shroud/xkb_keyboard.cap", "xkb-keyboard")
        r = subprocess.run([beh], cwd=ROOT, capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            sys.exit(f"xkb keyboard behaviour: exit {r.returncode}:\n{r.stdout}{r.stderr}")
        report.append(r.stdout.strip())

        exe = build(capstanc, cc, cflags, tmp, "tests/shroud/xkb_dump.cap", "xkb-dump")
        digests = []
        outputs = {}
        for name in LAYOUTS:
            path = os.path.join("tests/shroud/xkb", name + ".xkb")
            r = dump(exe, path)
            if r.returncode != 0 or not r.stdout.startswith("ok\n"):
                sys.exit(f"xkb: {path}: exit {r.returncode}:\n{r.stdout[:400]}{r.stderr}")
            outputs[name] = r.stdout.splitlines()[1:]
            digests.append(f"{name} {len(outputs[name])} {hashlib.sha256(r.stdout.encode()).hexdigest()}")
        keys = sum(len(v) for v in outputs.values())
        report.append(f"golden keysym tables: {len(LAYOUTS)} keymaps, {keys} keys x {2 * len(MASKS)} states")

        x = libxkbcommon()
        if x is None:
            report.append("libxkbcommon not installed: differential comparison skipped (golden digests still checked)")
        else:
            compared = tolerated = 0
            for name in LAYOUTS:
                c, t = differential(x, os.path.join(ROOT, "tests/shroud/xkb", name + ".xkb"), outputs[name])
                compared += c
                tolerated += t
            report.append(f"libxkbcommon agrees on {compared - tolerated} of {compared} keysyms and every repeat flag ({tolerated} documented differences)")

        if update:
            with open(EXPECTED, "w") as f:
                f.write("# layout, keys, SHA-256 of tests/shroud/xkb_dump.cap's output. Regenerate with\n")
                f.write("# python3 tests/shroud/check_xkb.py build/capstanc cc --update (checked against libxkbcommon first).\n")
                f.write("\n".join(digests) + "\n")
        with open(EXPECTED) as f:
            want = [l for l in f.read().splitlines() if l and not l.startswith("#")]
        if want != digests:
            sys.exit("xkb: keysym tables changed:\n  want " + "\n  want ".join(want) + "\n  got  " + "\n  got  ".join(digests))
        rng = random.Random(int(os.environ.get("XKB_FUZZ_SEED", "20261201")))
        sources = []
        for name in LAYOUTS:
            with open(os.path.join(ROOT, "tests/shroud/xkb", name + ".xkb"), "rb") as f:
                sources.append(f.read())
        accepted = rejected = 0
        path = os.path.join(tmp, "mutant.xkb")
        for i in range(300):
            data = mutate(rng.choice(sources), rng)
            with open(path, "wb") as f:
                f.write(data)
            r = dump(exe, path)
            first = r.stdout.split("\n", 1)[0]
            if r.returncode != 0 or first not in ("ok", "rejected"):
                keep = os.path.join(ROOT, "build", f"xkb-mutant-{i}.xkb")
                os.makedirs(os.path.dirname(keep), exist_ok=True)
                with open(keep, "wb") as f:
                    f.write(data)
                sys.exit(f"xkb fuzz: mutant {i} (kept in {keep}): exit {r.returncode}:\n{r.stdout[:200]}{r.stderr[:2000]}")
            if first == "ok":
                accepted += 1
            else:
                rejected += 1
        report.append(f"300 hostile mutations handled cleanly ({rejected} rejected, {accepted} still well-formed)")
    print("; ".join(report))


if __name__ == "__main__":
    main()
