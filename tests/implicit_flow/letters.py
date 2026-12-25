#!/usr/bin/env python3
"""Fixed text beyond ASCII under the rules on choices (IMPLICIT-FLOW-V0.1, R4).

Input may choose fixed text for a LogText again and again only if escape_log() would write that text as
it stands. The checker decides that by itself (ch_letter in compiler/checker.cap), so this test compares
it with escape_log() over every code point: the program that holds all those that escape_log() keeps is
accepted, and prints them unchanged through escape_log(); each of the others is refused, by the rule or,
for those that disguise source text, by the lexer.

Usage: letters.py <capstanc> <C compiler> [C flags]
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# cap_log_hostile() in runtime/capstan_rt.h.
ESCAPED = [*range(0x80, 0xA0), 0x061C, 0x200E, 0x200F, *range(0x2028, 0x202F), *range(0x2066, 0x206A), 0xFEFF]
# What escape_log() keeps and no source file may hold (invisible_name() in compiler/lexer.cap).
INVISIBLE = [0x200B, 0x200C, 0x200D, 0x2060]

# Bytes that are not UTF-8, which escape_log() escapes: a stray byte, one that is cut short, forms that
# are longer than they need to be, a surrogate, and what lies beyond the last code point.
BROKEN = [b"\x80", b"\xc3", b"\xc3(", b"\xc0\xa9", b"\xe0\x9f\xbf", b"\xed\xa0\x80", b"\xed\xbf\xbf", b"\xf0\x8f\xbf\xbf", b"\xf4\x90\x80\x80", b"\xf5\x80\x80\x80", b"\xff"]

PROGRAM = """int main() {
    LogText out = "";
    for (int i = 0; i < 2; i += 1) {
        Tainted p = taint(int_to_str(i));
        if (p == "1") { out = out + "%s"; }
    }
    println(out);
    println(escape_log(taint("%s")));
    return 0;
}
"""


def main():
    compiler, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    kept = [c for c in range(0x80, 0x110000) if not 0xD800 <= c <= 0xDFFF and c not in ESCAPED + INVISIBLE]
    errors = []
    with tempfile.TemporaryDirectory() as work:
        src, c, exe = (os.path.join(work, n) for n in ("p.cap", "p.c", "p"))

        def build(text):
            with open(src, "wb") as f:
                f.write(PROGRAM.encode("ascii").replace(b"%s", text))
            return subprocess.run([compiler, "build", "-o", c, src], capture_output=True)

        text = "".join(map(chr, kept))
        p = build(text.encode("utf-8"))
        if p.returncode == 0:
            p = subprocess.run([cc] + (flags or ["-O1", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime")]) + [c, "-o", exe], capture_output=True)
        if p.returncode != 0:
            errors.append("the program of every kept code point does not build: %r" % (p.stdout + p.stderr)[:300])
        else:
            r = subprocess.run([exe], capture_output=True, timeout=60)
            if (r.returncode, r.stdout) != (0, (text + "\n").encode("utf-8") * 2):
                errors.append("escape_log() does not write every code point the test calls kept as it stands")
        for raw in [chr(cp).encode("utf-8") for cp in ESCAPED] + BROKEN:
            p = build(raw)
            out = p.stdout.decode("utf-8", errors="replace")
            if p.returncode != 1 or not ("IMPLICIT-FLOW-V0.1 R4" in out or "CWE-1007" in out):
                errors.append("%r, which escape_log() changes, is not refused" % raw)
    if errors:
        print("\n".join("FAIL " + e for e in errors))
        return 1
    print("implicit flow: of the code points beyond ASCII, input may choose the %d that escape_log() keeps, none of the %d that it escapes and none of %d broken forms"
          % (len(kept), len(ESCAPED), len(BROKEN)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
