#!/usr/bin/env python3
"""The token rule of CCAM v0.2-M's C source text (verification/ccam_m_ctext.cap; amendment 1, G2-6; CWE-94).

A CSource is safe because each part is whole tokens of C and a join leaves every token as it was. This checks
both against a tokenizer written here from the standards, for every text of up to three bytes over an alphabet
that has a byte of each kind. A text that the rule takes leaves no token open and is the same tokens in C11, C23
and C++. Where two texts may meet, the tokens of the join are those of the one and then those of the other.

Run: python3 -I tests/test_ccam_m_ctext.py (after make; CC as in tests/run.sh).
"""
import itertools
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = os.environ.get("CC", os.path.join(ROOT, "tools", "capstan-cc"))
ALPHABET = "eL1.+-<:%>=&*/\"'\\?#|[( \n"
C11 = ["...", "<<=", ">>=", "%:%:", "->", "++", "--", "<<", ">>", "<=", ">=", "==", "!=", "&&", "||", "*=", "/=", "%=", "+=", "-=", "&=",
       "^=", "|=", "##", "<:", ":>", "<%", "%>", "%:"]
DIALECTS = {"C11": C11, "C23": C11 + ["::"], "C++": C11 + ["::", ".*", "->*", "<=>"]}
DIGRAPHS = {"<:", ":>", "<%", "%>", "%:", "%:%:"}
ENCODINGS = {"L", "u", "U", "u8"}
RAW = {"R", "LR", "uR", "UR", "u8R"}


class Open(Exception):
    """A token that does not end, or a text with bytes that change what stands around them."""


def word(c):
    return c.isalnum() or c == "_"


def tokens(s, dialect):
    """The tokens of s, by longest match; a blank or comment is none."""
    if "??" in s or "\\\n" in s:
        raise Open("trigraph or splice")
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c in " \n":
            i += 1
            continue
        if s.startswith("//", i):
            end = s.find("\n", i)
            if end < 0:
                raise Open("line comment")
            i = end
            continue
        if s.startswith("/*", i):
            end = s.find("*/", i + 2)
            if end < 0:
                raise Open("comment")
            i = end + 2
            continue
        j = i
        if c.isdigit() or (c == "." and i + 1 < len(s) and s[i + 1].isdigit()):
            j += 1
            while j < len(s) and (word(s[j]) or s[j] == "." or (s[j] in "+-" and s[j - 1] in "eEpP") or
                                  (s[j] == "'" and j + 1 < len(s) and word(s[j + 1]) and dialect != "C11")):
                j += 1
        elif word(c):
            while j < len(s) and word(s[j]):
                j += 1
            if j < len(s) and s[j] == '"' and s[i:j] in RAW:
                raise Open("raw string")
        if j < len(s) and s[j] in "\"'" and (j == i or s[i:j] in ENCODINGS):
            quote = s[j]
            j += 1
            while j < len(s) and s[j] != quote:
                if s[j] == "\n":
                    raise Open("literal")
                j += 2 if s[j] == "\\" else 1
            if j >= len(s):
                raise Open("literal")
            j += 1
            # A suffix is part of the literal in C++.
            while j < len(s) and word(s[j]):
                j += 1
        if j == i:
            j = i + max([len(p) for p in DIALECTS[dialect] if s.startswith(p, i)] + [1])
            if c == "\\":
                raise Open("backslash")
        out.append(s[i:j])
        i = j
    return out


def main():
    top = tempfile.mkdtemp()
    c = os.path.join(top, "t.c")
    exe = os.path.join(top, "t")
    r = subprocess.run([os.path.join(ROOT, "build", "capstanc"), "build", "-o", c, os.path.join(ROOT, "verification", "ccam_m_ctext.cap"),
                        os.path.join(ROOT, "tests", "ccam", "ctext_pairs.cap")], cwd=ROOT, capture_output=True, text=True, check=False)
    if r.returncode == 0:
        r = subprocess.run([CC, "-O1", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", exe], capture_output=True, text=True, check=False)
    if r.returncode != 0:
        print("FAIL cannot build tests/ccam/ctext_pairs.cap:\n" + (r.stdout + r.stderr)[-2000:])
        return 1
    r = subprocess.run([sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch"), exe], capture_output=True, text=True, check=False)
    subprocess.run(["rm", "-r", top], check=True)
    lines = iter(r.stdout.split("\n"))
    whole = {}
    wrong = []
    for n in (1, 2, 3):
        said = next(lines)
        texts = ["".join(t) for t in itertools.product(ALPHABET, repeat=n)]
        if len(said) != len(texts):
            print("FAIL the program said %d of %d texts: %s" % (len(said), len(texts), r.stdout[-500:] + r.stderr[-500:]))
            return 1
        whole[n] = [t for t, bit in zip(texts, said) if bit == "1"]
        for t in whole[n]:
            read = []
            for dialect in DIALECTS:
                try:
                    read.append(tokens(t, dialect))
                except Open as e:
                    wrong.append("%r is taken as whole tokens, with an open %s in %s" % (t, e, dialect))
            if any(r != read[0] for r in read) or any(x in DIGRAPHS for r in read for x in r):
                wrong.append("%r is taken as whole tokens, which are %r" % (t, read))
    short = whole[1] + whole[2]
    met = asked = 0

    def judge(a, b, bit):
        nonlocal met, asked
        asked += 1
        if bit != "1":
            return
        met += 1
        for dialect in DIALECTS:
            try:
                got = tokens(a + b, dialect)
                want = tokens(a, dialect) + tokens(b, dialect)
            except Open as e:
                wrong.append("%r meets %r with an open %s in %s" % (a, b, e, dialect))
                continue
            if got != want:
                wrong.append("%r meets %r, and the tokens change to %r in %s" % (a, b, got, dialect))

    for a in short:
        for b, bit in zip(short, next(lines)):
            judge(a, b, bit)
    for t in whole[3]:
        for b, bit in zip(whole[1], next(lines)):
            judge(t, b, bit)
        for a, bit in zip(whole[1], next(lines)):
            judge(a, t, bit)
    # Texts that must be able to meet, or the rule would hold for saying no to all.
    if met < asked // 4:
        wrong.append("only %d of %d pairs may meet" % (met, asked))
    if wrong:
        print("FAIL %d: %s" % (len(wrong), "\n".join(wrong[:20])))
        return 1
    print("pass  v0.2-M C source text: %d of %d pairs of short texts may meet, and every token of each stays as it was in C11, C23 and C++" % (met, asked))
    return 0


if __name__ == "__main__":
    sys.exit(main())
