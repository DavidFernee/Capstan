#!/usr/bin/env python3
"""Differential testing of the native backend against CCAM, the reference machine.

    ccam_fuzz.py CCAM_EVAL CAPSTANC RT COUNT [SEED]

Generates COUNT random programs inside the CCAM scalar subset (int and bool locals,
checked arithmetic, comparisons, short-circuit operators, if/else, bounded loops,
non-recursive calls, literal output) and requires that each one behaves identically when
run by the CCAM evaluator (tools/ccam_eval.cap) and when compiled by the native backend:
the same output and the same outcome (normal exit, or a trap). Every program prints its
computed values as 64 binary digits, so whole 64-bit results are compared, not only the
low byte of the exit status.

Values are biased towards the edges (0, +-1, INT64_MIN, INT64_MAX, powers of two) so that
overflow, division by zero and INT64_MIN / -1 are exercised; a program that traps must
trap in both, at the same point in its output, and with the same check (CCAM's
integer_overflow is the native CWE-190 check, division_by_zero CWE-369).
"""
import os
import random
import re
import subprocess
import sys
import tempfile

EDGE = [0, 1, -1, 2, -2, 3, 7, -7, 63, 64, 255, 256, 65535, 2**31 - 1, -(2**31), 2**32,
        2**62, -(2**62), 2**63 - 1, -(2**63) + 1, -(2**63), -(2**63), 3037000499, -3037000499, 1000000007]


# The run-time check each CCAM trap corresponds to in the native backend.
TRAP_CWE = {"integer_overflow": "CWE-190", "division_by_zero": "CWE-369"}


def lit(r):
    v = r.choice(EDGE) if r.random() < 0.6 else r.randint(-1000, 1000)
    if v == -(2**63):
        return "(-9223372036854775807 - 1)"
    return str(v) if v >= 0 else "(%d)" % v


class Gen:
    def __init__(self, r):
        self.r = r

    def int_expr(self, names, calls, depth):
        r = self.r
        if depth <= 0 or r.random() < 0.25:
            return r.choice(names) if names and r.random() < 0.7 else lit(r)
        k = r.random()
        if k < 0.55:
            op = r.choice(["+", "-", "*", "/", "%", "+", "-", "*"])
            return "(%s %s %s)" % (self.int_expr(names, calls, depth - 1), op,
                                   self.int_expr(names, calls, depth - 1))
        if k < 0.65:
            return "(-%s)" % self.int_expr(names, calls, depth - 1)
        if k < 0.85 and calls:
            f = r.choice(calls)
            return "%s(%s, %s)" % (f, self.int_expr(names, calls, depth - 1),
                                   self.int_expr(names, calls, depth - 1))
        return r.choice(names) if names else lit(r)

    def bool_expr(self, names, calls, depth):
        r = self.r
        k = r.random()
        if depth <= 0 or k < 0.5:
            op = r.choice(["<", "<=", ">", ">=", "==", "!="])
            return "(%s %s %s)" % (self.int_expr(names, calls, depth - 1), op,
                                   self.int_expr(names, calls, depth - 1))
        if k < 0.8:
            op = r.choice(["&&", "||"])
            return "(%s %s %s)" % (self.bool_expr(names, calls, depth - 1), op,
                                   self.bool_expr(names, calls, depth - 1))
        if k < 0.9:
            return "(!%s)" % self.bool_expr(names, calls, depth - 1)
        return r.choice(["true", "false"])

    def block(self, names, calls, depth, indent, loop):
        r = self.r
        out = []
        names = list(names)
        for _ in range(r.randint(1, 4)):
            k = r.random()
            pad = "    " * indent
            if k < 0.3:
                n = "v%d" % r.randint(0, 10**6)
                out.append("%sint %s = %s;" % (pad, n, self.int_expr(names, calls, 3)))
                names.append(n)
            elif k < 0.5 and [v for v in names if v[0] == "v"]:
                # Loop counters and parameters are never assigned, so every loop ends.
                n = r.choice([v for v in names if v[0] == "v"])
                op = r.choice(["=", "+=", "-="])
                out.append("%s%s %s %s;" % (pad, n, op, self.int_expr(names, calls, 2)))
            elif k < 0.65 and depth > 0:
                out.append("%sif (%s) {" % (pad, self.bool_expr(names, calls, 2)))
                out.append('%s    print("t");' % pad)
                out += self.block(names, calls, depth - 1, indent + 1, loop)
                out.append("%s} else {" % pad)
                out.append('%s    print("f");' % pad)
                out += self.block(names, calls, depth - 1, indent + 1, loop)
                out.append("%s}" % pad)
            elif k < 0.75 and depth > 0:
                i = "i%d" % r.randint(0, 10**6)
                out.append("%sfor (int %s = 0; %s < %d; %s += 1) {" % (pad, i, i, r.randint(0, 6), i))
                out += self.block(names + [i], calls, depth - 1, indent + 1, True)
                out.append("%s}" % pad)
            elif k < 0.8 and loop:
                out.append("%sif (%s) { %s }" % (pad, self.bool_expr(names, calls, 1),
                                                r.choice(["break;", "continue;"])))
            elif k < 0.9 and names:
                out.append("%semit(%s);" % (pad, r.choice(names)))
            else:
                out.append('%sprint("%s");' % (pad, r.choice(["a", "b", "c", "\\n"])))
        return out

    def program(self):
        r = self.r
        lines = [
            "void emit(int v) {",
            "    int x = v;",
            "    for (int i = 0; i < 64; i += 1) {",
            '        if (x % 2 != 0) { print("1"); } else { print("0"); }',
            "        x = x / 2;",
            "    }",
            '    println("");',
            "}",
            "",
        ]
        calls = []
        for f in range(r.randint(0, 3)):
            name = "f%d" % f
            lines.append("int %s(int a, int b) {" % name)
            lines += self.block(["a", "b"], calls, 2, 1, False)
            lines.append("    return %s;" % self.int_expr(["a", "b"], calls, 3))
            lines.append("}")
            lines.append("")
            calls.append(name)
        lines.append("int main() {")
        body = self.block([], calls, 3, 1, False)
        lines += body
        lines.append("    int result = %s;" % self.int_expr([], calls, 3))
        lines.append("    emit(result);")
        # main's result is the process status, which must be in 0..255 (CWE-681 otherwise);
        # result % 256 is negative for a negative result, so it is brought into range.
        lines.append("    return (result % 256 + 256) % 256;")
        lines.append("}")
        return "\n".join(lines) + "\n"


def native_outcome(capstanc, rt, src, d):
    exe = os.path.join(d, "n")
    p = subprocess.run([capstanc, "native", "-o", exe, "--rt", rt, src],
                       capture_output=True, text=True)
    if p.returncode != 0:
        return None, p.stdout + p.stderr
    os.chmod(exe, 0o700)
    q = subprocess.run([exe], capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
    outcome = "exit %d" % q.returncode
    m = re.search(r"runtime check failed: .*\[(CWE-\d+) prevented\]", q.stderr.decode(errors="replace"))
    if q.returncode == 101 and m:
        # Status 101 alone is not a trap: main may return 101.
        cwe = m.group(1)
        # CCAM has one integer_overflow trap; the native and C backends name overflow
        # below INT64_MIN CWE-191 (integer underflow) and above INT64_MAX CWE-190.
        outcome = "trap " + ("CWE-190" if cwe == "CWE-191" else cwe)
    return q.stdout + b"\n@@ccam " + outcome.encode() + b"\n", q.stderr.decode(errors="replace")


def plain(out):
    """What the driver's output says, before escape_log(): the driver writes data with print()."""
    return re.sub(br"\\\\|\\x[0-9a-f]{2}", lambda m: b"\\" if m.group(0) == b"\\\\" else bytes([int(m.group(0)[2:], 16)]), out)


def ccam_outcome(ccam, src):
    p = subprocess.run([ccam, src], capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
    out = plain(p.stdout)
    i = out.rfind(b"\n@@ccam ")
    if i < 0:
        return None, out.decode(errors="replace")
    tail = out[i + 8:].split()
    if tail[0] == b"trap":
        code = tail[1].decode() if len(tail) > 1 else ""
        if "step" in code or "depth" in code:
            return None, code
        cwe = TRAP_CWE.get(code, "unmapped " + code)
        return out[:i] + b"\n@@ccam trap " + cwe.encode() + b"\n", code
    return out[:i] + b"\n@@ccam exit %d\n" % (int(tail[1]) & 255), ""


def main():
    ccam, capstanc, rt, count = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    traps = 0
    rejected = 0
    n = 0
    done = 0
    with tempfile.TemporaryDirectory() as d:
        while done < count:
            n += 1
            text = Gen(random.Random(seed * 1000003 + n)).program()
            src = os.path.join(d, "p.cap")
            with open(src, "w") as fh:
                fh.write(text)
            want, why = ccam_outcome(ccam, src)
            if want is None and ": error" in why:
                # The checker refuses it (for example a constant division by zero):
                # not a test of either backend.
                rejected += 1
                if rejected > 4 * count + 100:
                    print("generator produces too many programs the checker refuses")
                    return 1
                continue
            if want is None and "step" in why:
                rejected += 1
                continue
            done += 1
            if want is None:
                print("program %d (seed %d): CCAM did not run it: %s" % (n, seed, why.strip()[:300]))
                print(text)
                return 1
            got, err = native_outcome(capstanc, rt, src, d)
            if got != want:
                print("program %d (seed %d): native and CCAM differ" % (n, seed))
                print(text)
                print("CCAM:   %r" % want[-400:])
                print("native: %r" % (got[-400:] if got else err[:400]))
                return 1
            if b"\n@@ccam trap " in want:
                traps += 1
    print("%d programs identical under CCAM and native (%d trap; %d refused by the checker or over budget, skipped)"
          % (count, traps, rejected))
    return 0


if __name__ == "__main__":
    sys.exit(main())
