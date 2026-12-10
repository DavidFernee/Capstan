#!/usr/bin/env python3
"""Independent AArch64 oracle for the A0 encoder (research/arm64).

Compiles oracle_dump.cap with the native Capstan compiler, runs it, and checks
every word it prints, in both directions and against two unrelated toolchains:

  1. assemble:     the same instruction text assembled by LLVM (llvm-mc) and by
                   GNU as must produce the encoder's word, byte for byte;
  2. disassemble:  the encoder's bytes disassembled by LLVM (llvm-mc
                   --disassemble) and GNU objdump must decode to the intended
                   instruction and operands;
  3. rejections:   every input the encoder refuses that assembly syntax can
                   express must also be refused by both assemblers, except the
                   policy refusals below, which the architecture allows and
                   Capstan refuses on purpose; each must be refused by the encoder.

External tools are verification oracles only; nothing here is a dependency of
the compiler. Exit status 0 means every comparison agreed.

Usage: python3 -I research/arm64/oracle.py [--capstanc build/capstanc-native]
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "research", "arm64")

LLVM_MC = os.environ.get("LLVM_MC", "llvm-mc")
LLVM_OBJCOPY = os.environ.get("LLVM_OBJCOPY", "llvm-objcopy")
GNU_AS = os.environ.get("GNU_AS", "aarch64-linux-gnu-as")
GNU_OBJCOPY = os.environ.get("GNU_OBJCOPY", "aarch64-linux-gnu-objcopy")
GNU_OBJDUMP = os.environ.get("GNU_OBJDUMP", "aarch64-linux-gnu-objdump")
TRIPLE = "aarch64-linux-gnu"

# Encodings the architecture allows but Capstan refuses by design. B.VS with a
# zero displacement branches to itself (an infinite loop on overflow) and is the
# fixup placeholder's word, which only bytes.cap may emit (see encoder.cap).
POLICY_REFUSALS = {("bvs", 0)}


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
    except FileNotFoundError:
        return "MISSING"
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    for l in lines:
        if "version" in l.lower() or "GNU" in l:
            return l
    return lines[0] if lines else "unknown"


def asm_text(case):
    f = case[0]
    if f == "movz":
        rd, imm, shift = case[1:4]
        return f"movz x{rd}, #{imm}, lsl #{shift}"
    if f in ("adds", "subs"):
        rd, rn, rm = case[1:4]
        return f"{f} x{rd}, x{rn}, x{rm}"
    if f == "bvs":
        d = case[1]
        return f"b.vs .{'+' if d >= 0 else '-'}{abs(d)}"
    if f == "ret":
        return f"ret x{case[1]}"
    raise ValueError(case)


def assemble(lines, tmp, tag):
    src = os.path.join(tmp, f"{tag}.s")
    with open(src, "w") as fh:
        fh.write("\t.text\n")
        for l in lines:
            fh.write(f"\t{l}\n")
    out = {}
    lo = os.path.join(tmp, f"{tag}.llvm.o")
    lb = os.path.join(tmp, f"{tag}.llvm.bin")
    run([LLVM_MC, f"-triple={TRIPLE}", "-filetype=obj", "-o", lo, src])
    run([LLVM_OBJCOPY, "-O", "binary", "--only-section=.text", lo, lb])
    out["llvm"] = open(lb, "rb").read()
    go = os.path.join(tmp, f"{tag}.gnu.o")
    gb = os.path.join(tmp, f"{tag}.gnu.bin")
    run([GNU_AS, "-o", go, src])
    run([GNU_OBJCOPY, "-O", "binary", "--only-section=.text", go, gb])
    out["gnu"] = open(gb, "rb").read()
    return out


def rejects(line, tmp):
    src = os.path.join(tmp, "neg.s")
    with open(src, "w") as fh:
        fh.write(f"\t.text\n\t{line}\n")
    res = {}
    r = subprocess.run([LLVM_MC, f"-triple={TRIPLE}", "-filetype=obj", "-o",
                        os.path.join(tmp, "neg.llvm.o"), src], capture_output=True, text=True)
    res["llvm"] = r.returncode != 0
    r = subprocess.run([GNU_AS, "-o", os.path.join(tmp, "neg.gnu.o"), src],
                       capture_output=True, text=True)
    res["gnu"] = r.returncode != 0
    return res


def to_signed64(v):
    v &= (1 << 64) - 1
    return v - (1 << 64) if v >> 63 else v


def parse_int(tok):
    tok = tok.strip().lstrip("#")
    return int(tok, 0)


def expect_disasm(case, mnem, ops, pc, toolchain):
    """True if a disassembled (mnemonic, operands) matches the intended case."""
    f = case[0]
    ops = [o.strip() for o in ops.split("//")[0].split(",")] if ops.strip() else []
    if f == "movz":
        rd, imm, shift = case[1:4]
        if not ops or ops[0] != f"x{rd}":
            return False
        if mnem == "mov" and len(ops) == 2:
            return to_signed64(parse_int(ops[1])) == to_signed64(imm << shift)
        if mnem == "movz":
            sh = 0
            if len(ops) == 3:
                m = re.fullmatch(r"lsl\s+#(\w+)", ops[2])
                if not m:
                    return False
                sh = parse_int(m.group(1))
            return parse_int(ops[1]) == imm and sh == shift
        return False
    if f in ("adds", "subs"):
        rd, rn, rm = case[1:4]
        return mnem == f and ops == [f"x{rd}", f"x{rn}", f"x{rm}"]
    if f == "bvs":
        if mnem != "b.vs" or len(ops) != 1:
            return False
        tok = ops[0].split()[0]
        if toolchain == "llvm":
            return parse_int(tok) == case[1]
        return int(tok, 16) == (pc + case[1]) & ((1 << 64) - 1)
    if f == "ret":
        rn = case[1]
        return mnem == "ret" and (ops == [] if rn == 30 else ops == [f"x{rn}"])
    return False


def disasm_llvm(words, tmp):
    src = os.path.join(tmp, "dis.txt")
    with open(src, "w") as fh:
        for w in words:
            fh.write(" ".join(f"0x{(w >> (8 * i)) & 0xFF:02x}" for i in range(4)) + "\n")
    out = run([LLVM_MC, f"-triple={TRIPLE}", "--disassemble", src]).stdout
    rows = []
    for l in out.splitlines():
        l = l.strip()
        if not l or l.startswith(".text"):
            continue
        parts = l.split(None, 1)
        rows.append((parts[0], parts[1] if len(parts) > 1 else ""))
    return rows


def disasm_gnu(words, tmp):
    b = os.path.join(tmp, "dis.bin")
    with open(b, "wb") as fh:
        for w in words:
            fh.write(w.to_bytes(4, "little"))
    out = run([GNU_OBJDUMP, "-D", "-b", "binary", "-m", "aarch64", "--no-show-raw-insn", b]).stdout
    rows = []
    for l in out.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$", l)
        if m:
            ops = re.sub(r"\s*<[^>]*>", "", m.group(3))
            rows.append((m.group(2), ops))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--capstanc", default=os.path.join(ROOT, "build", "capstanc-native"))
    args = ap.parse_args()

    print("tool versions:")
    print(f"  capstanc-native: {version([args.capstanc])}")
    print(f"  llvm-mc:         {version([LLVM_MC, '--version'])}")
    print(f"  GNU as:          {version([GNU_AS, '--version'])}")
    print(f"  GNU objdump:     {version([GNU_OBJDUMP, '--version'])}")

    tmp = tempfile.mkdtemp(prefix="a64-oracle-")
    try:
        exe = os.path.join(tmp, "oracle_dump")
        run([args.capstanc, "native", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"),
             os.path.join(HERE, "encoder.cap"), os.path.join(HERE, "oracle_dump.cap")])
        os.chmod(exe, 0o700)
        dump = run([exe]).stdout.splitlines()

        pos, neg, policy = [], [], set()
        for line in dump:
            parts = line.split()
            form, nums, word = parts[0], [int(x) for x in parts[1:-1]], parts[-1]
            case = tuple([form] + nums)
            if case in POLICY_REFUSALS:
                if word != "none":
                    print(f"FAIL encoder emitted a word Capstan refuses by policy: {line}")
                    return 1
                policy.add(case)
            elif word == "none":
                neg.append(case)
            else:
                w = int(word)
                if not 0 <= w <= 0xFFFFFFFF:
                    print(f"FAIL encoder word out of range: {line}")
                    return 1
                pos.append((case, w))
        if policy != POLICY_REFUSALS:
            print(f"FAIL policy refusals missing from the dump: {sorted(POLICY_REFUSALS - policy)}")
            return 1
        print(f"encoder cases: {len(pos)} positive, {len(neg)} rejected, {len(policy)} refused by policy")

        failures = 0
        # 1. Assemble the same instructions with both toolchains.
        bins = assemble([asm_text(c) for c, _ in pos], tmp, "pos")
        for tc, blob in bins.items():
            if len(blob) != 4 * len(pos):
                print(f"FAIL {tc}: assembled {len(blob)} bytes, expected {4 * len(pos)}")
                failures += 1
                continue
            bad = 0
            for i, (case, w) in enumerate(pos):
                got = int.from_bytes(blob[4 * i:4 * i + 4], "little")
                if got != w:
                    bad += 1
                    if bad <= 10:
                        print(f"FAIL {tc} assemble {asm_text(case)}: assembler {got:08x}, Capstan {w:08x}")
            print(f"assemble/{tc}: {len(pos) - bad}/{len(pos)} words identical")
            failures += bad

        # 2. Disassemble the encoder's bytes with both toolchains.
        words = [w for _, w in pos]
        for tc, rows in (("llvm", disasm_llvm(words, tmp)), ("gnu", disasm_gnu(words, tmp))):
            if len(rows) != len(pos):
                print(f"FAIL {tc} disassembly produced {len(rows)} rows for {len(pos)} words")
                failures += 1
                continue
            bad = 0
            for i, ((case, w), (mn, ops)) in enumerate(zip(pos, rows)):
                if not expect_disasm(case, mn, ops, 4 * i, tc):
                    bad += 1
                    if bad <= 10:
                        print(f"FAIL {tc} disassemble {w:08x} ({asm_text(case)}): got '{mn} {ops}'")
            print(f"disassemble/{tc}: {len(pos) - bad}/{len(pos)} decode as intended")
            failures += bad

        # 3. Rejections must be rejected by both assemblers too.
        bad = 0
        for case in neg:
            line = asm_text(case)
            res = rejects(line, tmp)
            for tc, refused in res.items():
                if not refused:
                    bad += 1
                    print(f"FAIL {tc} accepted '{line}', which the encoder rejects")
        print(f"rejections: {len(neg)} cases, {2 * len(neg) - bad}/{2 * len(neg)} also refused by the assemblers")
        failures += bad

        if failures:
            print(f"oracle: {failures} disagreement(s)")
            return 1
        print("oracle: encoder agrees with LLVM and GNU in every case")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
