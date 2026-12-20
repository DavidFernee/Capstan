#!/usr/bin/env python3
"""An independent encoder for CCAM v0.2-M canonical fragments (amendment 1, G2-4c;
docs/architecture/CCAM-V02-VALIDATOR.md section 2b), checked against the pin the Capstan
validator computes for the vector module lib/pinned_vector (tests/ccam/fragment-pins.txt,
verification/ccam_m_g2_pinned_tests.cap). If the two disagree, section 2b is not precise enough
to reproduce, or one implementation has drifted from it.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "tests" / "ccam" / "fragment-pins.txt"


def u32(n: int) -> bytes:
    return n.to_bytes(4, "big")


def i64(n: int) -> bytes:
    return n.to_bytes(8, "big", signed=True)


def s(x: str) -> bytes:
    b = x.encode("utf-8")
    return u32(len(b)) + b


def boolean(b: bool) -> bytes:
    return b"\x01" if b else b"\x00"


def ints(xs) -> bytes:
    return u32(len(xs)) + b"".join(i64(x) for x in xs)


def strs(xs) -> bytes:
    return u32(len(xs)) + b"".join(s(x) for x in xs)


def instr(op, regs=(), has_dst=False, imm=0, targets=(), flag=False, name="", args=(), cases=(), payload=b""):
    return (s(op) + ints(list(regs)) + boolean(has_dst) + i64(imm) + ints(list(targets)) + boolean(flag)
            + s(name) + ints(list(args)) + strs(list(cases)) + u32(len(payload)) + payload)


def fragment(module, descriptors, functions) -> bytes:
    out = s("ccam-0.2-m/fragment/1") + s(module)
    descriptors = sorted(descriptors, key=lambda d: d["name"].encode())
    out += u32(len(descriptors))
    for d in descriptors:
        out += s(d["kind"]) + s(d["name"]) + boolean(d["exported"]) + strs(sorted(d["attributes"], key=str.encode)) + s(d["grant_of"]) + s(d["sink"])
        out += u32(len(d["fields"]))
        for f in d["fields"]:
            out += s(f["type"]) + boolean(f["mutable"]) + s(f["private_to"])
        out += s(d["element"]) + strs(d["members"])
    functions = sorted(functions, key=lambda f: f["name"].encode())
    out += u32(len(functions))
    for f in functions:
        out += s(f["name"]) + boolean(f["exported"]) + s(f["role"]) + s(f["policy"]) + ints(f["borrowed"]) + strs(f["register_types"]) + i64(f["parameter_count"])
        out += s(f["return_type"]) + u32(len(f["instructions"])) + b"".join(f["instructions"])
    return out


def digest(frag: bytes) -> str:
    # SHA-256 of the fragment written as lower-case hex (section 2b).
    return hashlib.sha256(frag.hex().encode("ascii")).hexdigest()


class FragmentPins(unittest.TestCase):
    def test_pinned_vector_reproduces(self):
        token = {"kind": "record", "name": "Token", "exported": True, "attributes": ["opaque"], "grant_of": "", "sink": "",
                 "fields": [{"type": "int", "mutable": False, "private_to": ""}], "element": "", "members": []}
        secret = {"kind": "record", "name": "Secret", "exported": False, "attributes": [], "grant_of": "", "sink": "",
                  "fields": [{"type": "int", "mutable": False, "private_to": ""}], "element": "", "members": []}
        make = {"name": "make", "exported": True, "role": "", "policy": "", "borrowed": [], "register_types": ["int", "ref Token"],
                "parameter_count": 0, "return_type": "ref Token",
                "instructions": [instr("const_i", [0], imm=41),
                                 instr("new_record", [1], name="Token", args=[0]),
                                 instr("ret", [1])]}
        value = {"name": "value", "exported": True, "role": "", "policy": "", "borrowed": [], "register_types": ["ref Token", "int"],
                 "parameter_count": 1, "return_type": "int",
                 "instructions": [instr("get_field", [1, 0], imm=0), instr("ret", [1])]}
        hidden = {"name": "hidden", "exported": False, "role": "", "policy": "", "borrowed": [], "register_types": ["int", "ref Secret"],
                  "parameter_count": 0, "return_type": "int",
                  "instructions": [instr("const_i", [0], imm=5),
                                   instr("new_record", [1], name="Secret", args=[0]),
                                   instr("get_field", [0, 1], imm=0),
                                   instr("ret", [0])]}
        frag = fragment("lib/pinned_vector", [token, secret], [value, hidden, make])
        pins = dict(line.split() for line in PINS.read_text().splitlines()
                    if line.strip() and not line.startswith("#"))
        self.assertEqual(digest(frag), pins["lib/pinned_vector"])


if __name__ == "__main__":
    unittest.main()
