#!/usr/bin/env python3
"""Shroud dead keys and Compose: behaviour, golden results and libxkbcommon comparison.

    python3 tests/shroud/check_compose.py <capstanc> <cc> [cflags...] [--update]

1. tests/shroud/compose_keyboard.cap: dead keys through German and French keymaps,
   cancellation, modifiers ignored, reset on leave, no repeat of composed text,
   the Compose key.
2. tests/shroud/compose_dump.cap is fed every sequence of lib/shroud/compose_table.cap,
   every proper prefix of each followed by a breaking keysym, and 3,000 seeded
   random sequences (table keysyms, modifiers and ordinary keys mixed). The
   output's SHA-256 must match tests/shroud/compose_expected.txt.
3. Where the installed X.Org Compose file regenerates lib/shroud/compose_table.cap
   exactly (tests/shroud/gen_compose.py), the generated table is current; and
   where libxkbcommon is installed too, the same input is fed to
   xkb_compose_state_feed with a table built from that file, and every status and
   every composed string must agree.
"""
import ctypes, ctypes.util, hashlib, os, random, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = sorted(os.path.join("lib/shroud", f) for f in os.listdir(os.path.join(ROOT, "lib/shroud")) if f.endswith(".cap"))
EXPECTED = os.path.join(ROOT, "tests/shroud/compose_expected.txt")
COMPOSE = os.environ.get("COMPOSE_FILE", "/usr/share/X11/locale/en_US.UTF-8/Compose")


def build(capstanc, cc, cflags, tmp, main, name):
    c = os.path.join(tmp, name + ".c")
    exe = os.path.join(tmp, name)
    r = subprocess.run([capstanc, "build", "--strict", "--stdlib", "lib/std", "-o", c] + LIB + [main], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{main}: capstanc failed:\n{r.stdout}{r.stderr}")
    r = subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe, "-lm"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{main}: {cc} failed:\n{r.stdout}{r.stderr}")
    return exe


def table_sequences():
    with open(os.path.join(ROOT, "lib/shroud/compose_table.cap"), encoding="utf-8") as f:
        text = f.read()
    seqs = []
    for m in re.finditer(r'parts\.push\("(.*)"\);', text):
        for row in m.group(1).split("\\n"):
            if row:
                seqs.append([int(s, 16) for s in row.split(":")[0].split(",")])
    return seqs


def inputs():
    seqs = table_sequences()
    lines = [seq for seq in seqs]
    for seq in seqs:
        for k in range(1, len(seq)):
            lines.append(seq[:k] + [0xFF51])        # Left arrow breaks the sequence
    syms = sorted({s for seq in seqs for s in seq})
    extra = [0xFFE1, 0xFFE3, 0xFE03, 0xFF51, 0x20, 0x61, 0xFF0D]
    rng = random.Random(20261202)
    for _ in range(3000):
        lines.append([rng.choice(syms if rng.random() < 0.8 else extra) for _ in range(rng.randrange(1, 7))])
    return lines


def libxkbcommon():
    try:
        x = ctypes.CDLL(ctypes.util.find_library("xkbcommon") or "libxkbcommon.so.0")
        x.xkb_compose_table_new_from_buffer
    except (OSError, AttributeError):
        return None
    V = ctypes.c_void_p
    x.xkb_context_new.restype = V
    x.xkb_context_new.argtypes = [ctypes.c_int]
    x.xkb_compose_table_new_from_buffer.restype = V
    x.xkb_compose_table_new_from_buffer.argtypes = [V, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
    x.xkb_compose_state_new.restype = V
    x.xkb_compose_state_new.argtypes = [V, ctypes.c_int]
    x.xkb_compose_state_feed.argtypes = [V, ctypes.c_uint32]
    x.xkb_compose_state_reset.argtypes = [V]
    x.xkb_compose_state_get_status.argtypes = [V]
    x.xkb_compose_state_get_utf8.argtypes = [V, ctypes.c_char_p, ctypes.c_size_t]
    return x


def reference(x, lines):
    ctx = x.xkb_context_new(0)
    with open(COMPOSE, "rb") as f:
        data = f.read()
    table = x.xkb_compose_table_new_from_buffer(ctx, data, len(data), b"en_US.UTF-8", 1, 0)
    if not table:
        sys.exit("compose: libxkbcommon rejects " + COMPOSE)
    st = x.xkb_compose_state_new(table, 0)
    buf = ctypes.create_string_buffer(256)
    out = []
    for seq in lines:
        x.xkb_compose_state_reset(st)
        parts = []
        for sym in seq:
            if x.xkb_compose_state_feed(st, sym) == 0:
                parts.append("4")
                continue
            status = x.xkb_compose_state_get_status(st)
            if status == 2:
                n = x.xkb_compose_state_get_utf8(st, buf, 256)
                parts.append("2:" + ".".join(str(b) for b in buf.raw[:n]))
            else:
                parts.append(str(status))
        out.append(" ".join(parts))
    return out


def plain(line):
    """A line of compose_dump, with the bytes of each composed text in decimal in place of escape_log()'s form of it."""
    def text(m):
        raw = re.sub(rb"\\(\\|x[0-9a-f]{2})", lambda e: b"\\" if e[1] == b"\\" else bytes([int(e[1][1:], 16)]), m[1].encode())
        return "2:" + ".".join(map(str, raw))
    return re.sub(r"2:( |[^ ]+)", text, line)


def main():
    args = [a for a in sys.argv[1:] if a != "--update"]
    update = "--update" in sys.argv
    if len(args) < 2:
        sys.exit(__doc__)
    capstanc = os.path.abspath(args[0]) if os.path.exists(args[0]) else args[0]
    cc, cflags = args[1], args[2:]
    if not any(f.startswith("-O") for f in cflags):
        cflags = ["-O2"] + cflags
    report = []
    with tempfile.TemporaryDirectory() as tmp:
        beh = build(capstanc, cc, cflags, tmp, "tests/shroud/compose_keyboard.cap", "compose-keyboard")
        r = subprocess.run([beh], cwd=ROOT, capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            sys.exit(f"compose behaviour: exit {r.returncode}:\n{r.stdout}{r.stderr}")
        report.append(r.stdout.strip())

        lines = inputs()
        feed = "".join(" ".join(f"{s:x}" for s in seq) + "\n" for seq in lines)
        exe = build(capstanc, cc, cflags, tmp, "tests/shroud/compose_dump.cap", "compose-dump")
        r = subprocess.run([exe], cwd=ROOT, input=feed, capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            sys.exit(f"compose dump: exit {r.returncode}:\n{r.stderr}")
        got = [plain(line) for line in r.stdout.split("\n")[:-1]]
        if len(got) != len(lines):
            sys.exit(f"compose dump: {len(got)} lines for {len(lines)} inputs")

        fresh = False
        if os.path.isfile(COMPOSE):
            g = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tests/shroud/gen_compose.py"), COMPOSE], capture_output=True, text=True)
            with open(os.path.join(ROOT, "lib/shroud/compose_table.cap"), encoding="utf-8") as f:
                fresh = g.returncode == 0 and f.read() == g.stdout
            report.append("generated Compose table matches the installed Compose file" if fresh
                          else "installed Compose file differs from the one the table was generated from: freshness and libxkbcommon comparison skipped")
        else:
            report.append("no X.Org Compose file installed: libxkbcommon comparison skipped")
        x = libxkbcommon() if fresh else None
        if fresh and x is None:
            report.append("libxkbcommon not installed: comparison skipped")
        if x is not None:
            want = reference(x, lines)
            bad = [(seq, a, b) for seq, a, b in zip(lines, got, want) if a != b]
            if bad:
                sys.exit(f"compose: {len(bad)} of {len(lines)} sequences differ from libxkbcommon:\n" +
                         "\n".join(f"  {' '.join(hex(s) for s in seq)}: Shroud {a!r}, libxkbcommon {b!r}" for seq, a, b in bad[:15]))
            report.append(f"libxkbcommon agrees on all {len(lines)} sequences ({sum(len(s) for s in lines)} keysyms fed)")

        digest = hashlib.sha256("".join(line + "\n" for line in got).encode()).hexdigest()
        if update:
            with open(EXPECTED, "w") as f:
                f.write("# SHA-256 of tests/shroud/compose_dump.cap's output for check_compose.py's input.\n")
                f.write("# Regenerate with: python3 tests/shroud/check_compose.py build/capstanc cc --update\n")
                f.write(f"{len(lines)} {digest}\n")
        with open(EXPECTED) as f:
            want_line = [l for l in f.read().splitlines() if l and not l.startswith("#")]
        if want_line != [f"{len(lines)} {digest}"]:
            sys.exit(f"compose: results changed: want {want_line}, got {len(lines)} {digest}")
        report.append(f"golden results for {len(lines)} sequences")
    print("; ".join(report))


if __name__ == "__main__":
    main()
