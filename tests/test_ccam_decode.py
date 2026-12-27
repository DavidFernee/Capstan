#!/usr/bin/env python3
"""Tests of the CCAM v0.1 JSON decoder (verification/ccam_decode.cap), interface I02.

Every case goes through the built decoder, which must give the category and byte offset that
I02 section 5 asks for, or the whole typed program. The expected answers come from two places: the
named vectors of I02 section 7 state theirs by hand, and `Reference` below, a second decoder
written from the contract in another shape (a recursive parser over a tree), says what every case,
including the generated ones, must give. The reference is itself checked against Python's json module.
Every accepted program is also run, so a program that the decoder accepts and the evaluator's own
validator refuses fails the test.
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "verification" / "ccam_sf_vectors.json"
I64_MAX = (1 << 63) - 1
I64_MIN = -(1 << 63)
MAX_LINE = 1 << 20

LIMITS = {
    "document": 16 << 20, "depth": 64, "string": 1 << 20, "members": 16, "elements": 1 << 20,
    "tokens": 1 << 20, "number": 4096, "functions": 4096, "name": 1024, "names": 256 << 10,
    "function_registers": 4096, "registers": 1 << 18, "arguments": 1 << 18, "instructions": 65536,
}
# Each operation: its number in ccam_core.cap, and its fields with the JSON type and where the
# in-memory instruction keeps each. A register's CCAM type follows the colon.
OPS = {
    "const_i": (1, {"dst": "reg:int", "value": "int"}),
    "const_b": (2, {"dst": "reg:bool", "value": "bool"}),
    "move": (0, {"dst": "reg:", "src": "reg:"}),
    "not_b": (0, {"dst": "reg:bool", "src": "reg:bool"}),
    "jump": (0, {"target": "target"}),
    "branch": (0, {"cond": "reg:bool", "if_true": "target", "if_false": "target"}),
    "call": (0, {"dst": "reg?", "function": "string", "args": "args"}),
    "ret": (0, {"src": "reg:"}),
    "ret_void": (0, {}),
    "trap": (0, {"reason": "string"}),
}
for _name in ("add_i", "sub_i", "mul_i", "div_i", "rem_i"):
    OPS[_name] = (0, {"dst": "reg:int", "lhs": "reg:int", "rhs": "reg:int"})
for _name in ("eq_i", "lt_i"):
    OPS[_name] = (0, {"dst": "reg:bool", "lhs": "reg:int", "rhs": "reg:int"})


def op_numbers() -> dict[str, int]:
    """The operations' numbers, read from the evaluator's own constants."""
    found = {}
    for name in ("ccam_core.cap", "ccam_calls.cap"):
        text = (ROOT / "verification" / name).read_text()
        for op, number in re.findall(r"const int CCAM_OP_([A-Z_]+) = (\d+);", text):
            found[op.lower()] = int(number)
    return found


class Reject(Exception):
    def __init__(self, category: str, offset: int):
        super().__init__(category, offset)
        self.category, self.offset = category, offset


class Node:
    """A JSON value: kind, source span, and value (dict items, list, bytes or the token)."""

    def __init__(self, kind, start, end, value):
        self.kind, self.start, self.end, self.value = kind, start, end, value


class Reference:
    NUMBER = re.compile(rb"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
    NUMBER_PREFIX = re.compile(
        rb"-?(?:(?:0|[1-9][0-9]*)(?:\.(?:[0-9]+(?:[eE](?:[+-]?[0-9]*)?)?)?|[eE](?:[+-]?[0-9]*)?)?)?")
    SPACE = re.compile(rb"[ \t\r\n]*")
    PLAIN = re.compile(rb"[ !#-\[\]-~]+")    # ASCII that needs no thought inside a string
    ESCAPES = {34: 34, 92: 92, 47: 47, 98: 8, 102: 12, 110: 10, 114: 13, 116: 9}

    def __init__(self, data: bytes, limits: dict[str, int], ops: dict[str, int]):
        self.d, self.ops = data, ops
        self.lim = {name: min(most, limits.get(name, most)) for name, most in LIMITS.items()}
        self.errors: list[tuple[int, str]] = []

    # step 2
    def width(self, at: int) -> int:
        for n in range(1, 5):
            try:
                if len(self.d[at:at + n].decode("utf-8")) == 1:
                    return n
            except UnicodeDecodeError:
                pass
        return 0

    def bad(self, at: int):
        if at < len(self.d) and self.width(at) == 0:
            raise Reject("invalid_utf8", at)
        raise Reject("json_grammar", min(at, len(self.d)))

    def space(self):
        self.at = self.SPACE.match(self.d, self.at).end()

    def token(self):
        if self.tokens >= self.lim["tokens"]:
            raise Reject("token_limit_exceeded", self.at)
        self.tokens += 1

    def hex4(self, at: int) -> int:
        for i in range(4):
            if not re.fullmatch(rb"[0-9a-fA-F]", self.d[at + i:at + i + 1]):
                self.bad(at + i)
        return int(self.d[at:at + 4], 16)

    def string(self) -> Node:
        start, out = self.at, bytearray()
        at = start + 1
        while True:
            if at >= len(self.d):
                raise Reject("json_grammar", len(self.d))
            c, here = self.d[at], at
            if c == 34:
                self.at = at + 1
                return Node("string", start, at + 1, bytes(out))
            if c < 32:
                raise Reject("json_grammar", at)
            run = self.PLAIN.match(self.d, at, at + self.lim["string"] - len(out))
            if run:
                piece = run.group()
                at = run.end()
            elif c != 92:
                n = self.width(at)
                if n == 0:
                    raise Reject("invalid_utf8", at)
                piece = self.d[at:at + n]
                at += n
            else:
                e = self.d[at + 1] if at + 1 < len(self.d) else -1
                if e in self.ESCAPES:
                    piece = bytes([self.ESCAPES[e]])
                    at += 2
                elif e != 117:
                    self.bad(at + 1)
                else:
                    unit = self.hex4(at + 2)
                    at += 6
                    if 0xD800 <= unit < 0xDC00 and self.d[at:at + 2] == b"\\u":
                        low = self.hex4(at + 2)
                        at += 6
                        if not 0xDC00 <= low < 0xE000:
                            raise Reject("invalid_utf8", here)
                        unit = 0x10000 + ((unit - 0xD800) << 10) + low - 0xDC00
                    elif 0xD800 <= unit < 0xE000:
                        raise Reject("invalid_utf8", here)
                    piece = chr(unit).encode()
            if len(out) + len(piece) > self.lim["string"]:
                raise Reject("string_limit_exceeded", here)
            out += piece

    def value(self, depth: int) -> Node:
        self.space()
        start = self.at
        c = self.d[start] if start < len(self.d) else -1
        if c in (123, 91):
            if depth >= self.lim["depth"]:
                raise Reject("nesting_limit_exceeded", start)
            self.token()
            self.count_element(start)
            self.at += 1
            return self.container(start, depth + 1, c == 123)
        if c >= 0 and c in b"\"-0123456789tfn":
            self.token()
            self.count_element(start)
        if c == 34:
            return self.string()
        if c == 45 or 48 <= c <= 57:
            found = self.NUMBER.match(self.d, start)
            prefix = self.NUMBER_PREFIX.match(self.d, start)
            stop = start + self.lim["number"]
            # A longer prefix than the longest number means that the number broke off after it.
            broken = found is None or prefix.end() > found.end()
            if prefix.end() > stop:
                raise Reject("token_limit_exceeded", stop)
            if broken:
                self.bad(prefix.end())
            self.at = found.end()
            return Node("number", start, self.at, self.d[start:self.at])
        for word in (b"true", b"false", b"null"):
            if c == word[0]:
                for i, letter in enumerate(word):
                    if self.d[start + i:start + i + 1] != bytes([letter]):
                        self.bad(start + i)
                self.at += len(word)
                return Node(word.decode(), start, self.at, None)
        self.bad(start)

    def count_element(self, start: int):
        if self.elements and self.elements[-1] is not None:
            if self.elements[-1] >= self.lim["elements"]:
                raise Reject("array_limit_exceeded", start)
            self.elements[-1] += 1

    def container(self, start: int, depth: int, is_object: bool) -> Node:
        close = 125 if is_object else 93
        items: list = []
        self.elements.append(None if is_object else 0)
        self.space()
        if self.d[self.at:self.at + 1] != bytes([close]):
            while True:
                if is_object:
                    self.space()
                    if self.d[self.at:self.at + 1] != b'"':
                        self.bad(self.at)
                    self.token()
                    if len(items) >= self.lim["members"]:
                        raise Reject("member_limit_exceeded", self.at)
                    key = self.string()
                    if any(key.value == other.value for other, _ in items):
                        raise Reject("duplicate_key", key.start)
                    self.space()
                    if self.d[self.at:self.at + 1] != b":":
                        self.bad(self.at)
                    self.token()
                    self.at += 1
                    items.append((key, self.value(depth)))
                else:
                    items.append(self.value(depth))
                self.space()
                if self.d[self.at:self.at + 1] != b",":
                    break
                self.token()
                self.at += 1
            if self.d[self.at:self.at + 1] != bytes([close]):
                self.bad(self.at)
        self.token()
        self.at += 1
        self.elements.pop()
        return Node("object" if is_object else "array", start, self.at, items)

    def scan(self) -> Node:
        self.at, self.tokens, self.elements = 0, 0, []
        root = self.value(0)
        self.space()
        if self.at < len(self.d):
            self.bad(self.at)
        return root

    # steps 3 to 10
    def note(self, category: str, offset: int):
        self.errors.append((offset, category))

    def end_step(self):
        if self.errors:
            offset, category = min(self.errors, key=lambda e: e[0])
            raise Reject(category, offset)

    def fields(self, node: Node, wanted: dict[str, str]) -> dict[str, Node]:
        """Checks an object's fields against {name: kinds}, and returns those it has."""
        found = {}
        for key, value in node.value:
            name = key.value.decode()
            if name not in wanted:
                self.note("unknown_field", key.start)
                continue
            found[name] = value
            kinds, _, inside = wanted[name].partition(">")
            if value.kind not in kinds.split():
                self.note("wrong_type", value.start)
            elif inside:
                for element in value.value:
                    if element.kind != inside:
                        self.note("wrong_type", element.start)
        if len(found) < len(wanted):
            self.note("missing_field", node.end - 1)
        return found

    @staticmethod
    def exact(token: bytes):
        """The number's value, or the category of why it is not an integer of 64 bits."""
        mantissa, _, exponent = token.decode().lower().partition("e")
        # An exponent of more than nine digits is as good as one of nine: no token is that long.
        power = int((exponent.lstrip("+-").lstrip("0") or "0")[:9])
        if exponent.startswith("-"):
            power = -power
        sign, digits, scale = Decimal(mantissa).as_tuple()
        text = "".join(map(str, digits)).lstrip("0")
        if not text:
            return 0
        scale += power
        whole = len(text) + scale
        if whole > 19:
            return "number_out_of_range"
        kept = text.rstrip("0")
        scale += len(text) - len(kept)
        if scale < 0:
            return "nonintegral_number"
        value = int(kept) * 10**scale * (-1 if sign else 1)
        return value if I64_MIN <= value <= I64_MAX else "number_out_of_range"

    def number(self, node: Node, index: bool):
        value = self.exact(node.value)
        if isinstance(value, str):
            self.note(value, node.start)
        elif index and value < 0:
            self.note("number_out_of_range", node.start)
        node.number = value

    def decode(self):
        if len(self.d) > self.lim["document"]:
            raise Reject("document_limit_exceeded", -1)
        root = self.scan()
        if root.kind != "object":
            raise Reject("wrong_type", root.start)
        top = self.fields(root, {"entry": "string", "functions": "array"})
        self.end_step()
        functions = []
        for node in top["functions"].value:
            if node.kind != "object":
                self.note("wrong_type", node.start)
                continue
            functions.append(self.fields(node, {
                "name": "string", "register_types": "array>string", "parameter_count": "number",
                "return_type": "string", "instructions": "array>object"}))
        self.end_step()
        self.step_types(functions)
        self.end_step()
        for fn in functions:
            self.number(fn["parameter_count"], True)
            for code in fn["code"]:
                for name, node in code["fields"].items():
                    if node.kind == "number":
                        self.number(node, not (code["op"] == "const_i" and name == "value"))
                    elif node.kind == "array":
                        for element in node.value:
                            self.number(element, True)
        self.end_step()
        by_name = {fn["name"].value: i for i, fn in enumerate(functions)}
        entry = by_name.get(top["entry"].value)
        if entry is None or functions[entry]["parameter_count"].number or functions[entry]["result"] == "bool":
            self.note("invalid_entry", top["entry"].start)
        self.end_step()
        for fn in functions:
            for code in fn["code"]:
                self.step_references(fn, code, functions, by_name)
        self.end_step()
        for fn in functions:
            self.step_flow(fn)
        self.end_step()
        self.step_limits(functions)
        return functions, entry, by_name

    def step_types(self, functions):
        seen = set()
        for fn in functions:
            name = fn["name"].value
            if not name or len(name) > self.lim["name"] or b"\0" in name:
                self.note("invalid_name", fn["name"].start)
            if name in seen:
                self.note("duplicate_function", fn["name"].start)
            seen.add(name)
            fn["registers"] = [r.value.decode() for r in fn["register_types"].value]
            for node, tag in zip(fn["register_types"].value, fn["registers"]):
                if tag not in ("int", "bool"):
                    self.note("unknown_type_tag", node.start)
            fn["result"] = fn["return_type"].value.decode()
            if fn["result"] not in ("int", "bool", "void"):
                self.note("unknown_type_tag", fn["return_type"].start)
            count = self.exact(fn["parameter_count"].value)
            if isinstance(count, int) and count > len(fn["registers"]):
                self.note("invalid_signature", fn["parameter_count"].start)
            fn["code"] = [self.step_instruction(node) for node in fn["instructions"].value]

    def step_instruction(self, node: Node) -> dict:
        op = next((v for k, v in node.value if k.value == b"op"), None)
        if op is None:
            self.note("missing_field", node.end - 1)
        elif op.kind != "string":
            self.note("wrong_type", op.start)
        elif op.value.decode() not in OPS:
            self.note("unknown_op", op.start)
        else:
            name = op.value.decode()
            kinds = {"int": "number", "bool": "true false", "string": "string", "args": "array>number",
                     "target": "number", "reg?": "number null"}
            wanted = {f: kinds.get(k, "number") for f, k in OPS[name][1].items()}
            found = self.fields(node, {"op": "string", **wanted})
            return {"op": name, "op_node": op, "node": node,
                    "fields": {f: n for f, n in found.items() if f != "op"}}
        return {}

    def register(self, fn, node: Node):
        if node.number >= len(fn["registers"]):
            self.note("invalid_register", node.start)
            return None
        return fn["registers"][node.number]

    def step_references(self, fn, code, functions, by_name):
        op, f = code["op"], code["fields"]
        types = {}
        for name, kind in OPS[op][1].items():
            if kind == "target" and f[name].number >= len(fn["code"]):
                self.note("invalid_target", f[name].start)
            if kind.startswith("reg:"):
                types[name] = self.register(fn, f[name])
                want = kind[4:]
                if want and types[name] not in (None, want):
                    self.note("operand_type", f[name].start)
        if op == "move" and None not in types.values() and types["dst"] != types["src"]:
            self.note("operand_type", f["src"].start)
        if op == "ret" and types["src"] not in (None, fn["result"]):
            self.note("return_type", f["src"].start)
        if op == "ret_void" and fn["result"] != "void":
            self.note("return_type", code["op_node"].start)
        if op == "trap" and not re.fullmatch(rb"[a-z][a-z0-9_]{0,63}", f["reason"].value):
            self.note("invalid_trap_reason", f["reason"].start)
        if op != "call":
            return
        dst = "void" if f["dst"].kind == "null" else self.register(fn, f["dst"])
        given = [self.register(fn, a) for a in f["args"].value]
        if f["function"].value not in by_name:
            self.note("unknown_callee", f["function"].start)
            return
        callee = functions[by_name[f["function"].value]]
        wanted = callee["registers"][:callee["parameter_count"].number]
        if len(given) != len(wanted):
            self.note("call_arity", f["args"].start)
        for node, have, want in zip(f["args"].value, given, wanted):
            if have not in (None, want):
                self.note("call_type", node.start)
        if dst not in (None, callee["result"]):
            self.note("invalid_destination", f["dst"].start)

    def step_flow(self, fn):
        if not fn["code"]:
            self.note("fall_through", fn["instructions"].start)
            return
        seen, work = {0}, [0]
        while work:
            pc = work.pop()
            code = fn["code"][pc]
            op, f = code["op"], code["fields"]
            if op == "jump":
                after = [f["target"].number]
            elif op == "branch":
                after = [f["if_true"].number, f["if_false"].number]
            elif op in ("ret", "ret_void", "trap"):
                after = []
            else:
                after = [pc + 1]
                if pc + 1 == len(fn["code"]):
                    self.note("fall_through", code["node"].start)
                    after = []
            for to in after:
                if to not in seen:
                    seen.add(to)
                    work.append(to)

    def step_limits(self, functions):
        lim = self.lim
        widest = max(len(fn["registers"]) for fn in functions)
        arguments = sum(len(c["fields"]["args"].value) for fn in functions for c in fn["code"] if c["op"] == "call")
        for category, over in (
                ("function", len(functions) > lim["functions"]),
                ("name", sum(len(fn["name"].value) for fn in functions) > lim["names"]),
                ("register", widest > lim["function_registers"] or
                 sum(len(fn["registers"]) for fn in functions) > lim["registers"]),
                ("argument", arguments > lim["arguments"]),
                ("instruction", sum(len(fn["code"]) for fn in functions) > lim["instructions"])):
            if over:
                raise Reject(f"aggregate_{category}_limit_exceeded", -1)

    # what the driver prints for the program
    PLACES = {"dst": 1, "lhs": 2, "rhs": 3, "src": 4, "target": 5, "if_true": 6, "if_false": 7,
              "cond": 2, "value": 8}

    def answer(self) -> str:
        try:
            functions, entry, by_name = self.decode()
        except Reject as e:
            return f"{e.category} {e.offset}"
        out = [f"accept -1 entry {entry}"]
        for fn in functions:
            tags = {"int": 1, "bool": 2, "void": 3}
            out.append("F" + "".join(f".{b}" for b in fn["name"].value))
            out.append("".join(f":{tags[t]}" for t in fn["registers"]))
            out.append(f"{fn['parameter_count'].number} {tags[fn['result']]}")
            for code in fn["code"]:
                op, f = code["op"], code["fields"]
                row, flag, reason = [self.ops[op]] + [0] * 8, "false", ""
                for name, node in f.items():
                    if op == "call":
                        continue
                    if op == "trap":
                        reason = node.value.decode()
                    elif node.kind in ("true", "false"):
                        flag = node.kind
                    else:
                        row[2 if op in ("not_b", "ret") and name == "src" else self.PLACES[name]] = node.number
                text = ",".join(map(str, row)) + f",{flag},{reason}"
                if op == "call":
                    dst = -1 if f["dst"].kind == "null" else f["dst"].number
                    text += f",{by_name[f['function'].value]},{dst}" + "".join(f":{a.number}" for a in f["args"].value)
                out.append(text)
        return " ".join(out)


# ---- documents ---------------------------------------------------------------------------------

def fn(name="main", registers=(), parameters=0, result="void", code=({"op": "ret_void"},)):
    return {"name": name, "register_types": list(registers), "parameter_count": parameters,
            "return_type": result, "instructions": list(code)}


def program(*functions, entry="main") -> bytes:
    return json.dumps({"entry": entry, "functions": list(functions)}, separators=(",", ":"),
                      ensure_ascii=False).encode()


def const(value: str) -> bytes:
    """A program that returns the number spelled `value`."""
    return program(fn(registers=["int"], result="int", code=[
        {"op": "const_i", "dst": 0, "value": "@"}, {"op": "ret", "src": 0}])).replace(b'"@"', value.encode())


def with_code(code: str, registers='["int","bool"]', result="void", extra=b"") -> bytes:
    text = ('{"entry":"main","functions":[{"name":"main","register_types":%s,"parameter_count":0,'
            '"return_type":"%s","instructions":[%s]}' % (registers, result, code)).encode()
    return text + extra + b"]}"


class Cases:
    def __init__(self):
        self.rows = []

    def add(self, label, data, expect=None, at=None, limits=None, steps=-1):
        """`expect` is the start of the answer; `at` is an offset, or bytes to find in the document."""
        if isinstance(at, bytes):
            assert data.count(at) == 1, (label, at)
            at = data.index(at)
        if at is not None:
            expect = f"{expect} {at}"
        self.rows.append((label, data, expect, limits or {}, steps))


CALLEE = ',{"name":"f","register_types":["int","bool"],"parameter_count":2,"return_type":"int",' \
         '"instructions":[{"op":"ret","src":0}]}'
RET = '{"op":"ret_void"}'


def number_cases(c: Cases):
    for text, value in (("1.0", 1), ("1e0", 1), ("100e-2", 1), ("-0", 0), ("-0.0", 0), ("0e999999", 0),
                        ("0", 0), ("9223372036854775807", I64_MAX), ("-9223372036854775808", I64_MIN),
                        ("9223372036854775807.0", I64_MAX), ("-9223372036854775808e0", I64_MIN),
                        ("0.00012e5", 12), ("12000E-3", 12), ("1e18", 10**18), ("0.0e-" + "9" * 4000, 0),
                        ("9223372036854775807" + "0" * 40 + "e-40", I64_MAX), ("1e+" + "0" * 4000 + "2", 100),
                        ("0." + "0" * 4000 + "7e4001", 7)):
        c.add(f"number {text[:30]}", const(text), "accept -1")
        c.rows[-1] += (f" halt {value} steps 2",)
    for text, category in (("9223372036854775808", "number_out_of_range"), ("-9223372036854775809", "number_out_of_range"),
                           ("1e-1", "nonintegral_number"), ("1e999999", "number_out_of_range"),
                           ("1e-999999", "nonintegral_number"), ("1e" + "9" * 4000, "number_out_of_range"),
                           ("-1e-" + "9" * 4000, "nonintegral_number"), ("1e19", "number_out_of_range"),
                           ("9999999999999999999", "number_out_of_range"), ("9223372036854775807.5", "nonintegral_number"),
                           ("12345678901234567890.5", "number_out_of_range"), ("9" * 4096, "number_out_of_range"),
                           ("true", "wrong_type"), ("null", "wrong_type"), ('"1"', "wrong_type")):
        c.add(f"number {text[:30]}", const(text), category, const("@").index(b"@"))
    for text, inside in (("01", 1), ("+1", 0), ("--1", 1), ("1.", 2), ("1e", 2), ("1e+", 3), ("-", 1), (".5", 0),
                         ("1.e1", 2), ("0x1", 1), ("NaN", 0), ("-Infinity", 1), ("tru", 3), ("nulL", 3)):
        c.add(f"number grammar {text}", const(text), "json_grammar", const("@").index(b"@") + inside)
    for text in ("9" * 4097, "0." + "0" * 4095, "1e" + "0" * 4095, "1" + "0" * 4095 + ".5"):
        c.add("number of 4,097 bytes or more", const(text), "token_limit_exceeded", const("@").index(b"@") + 4096)


def index_cases(c: Cases):
    for text, category in ((str(I64_MAX), "invalid_register"), (str(I64_MAX + 1), "number_out_of_range"),
                           ("-1", "number_out_of_range"), ("2", "invalid_register"), ("0.5", "nonintegral_number")):
        data = with_code('{"op":"const_i","dst":%s,"value":0},' % text + RET)
        c.add(f"register {text}", data, category, data.index(b'"dst":') + 6)
    c.add("register spelled 1e0", with_code('{"op":"const_b","dst":1e0,"value":true},' + RET), "accept -1")
    data = with_code('{"op":"jump","target":2},' + RET)
    c.add("target equal to the count", data, "invalid_target", b"2}")
    data = program(fn(registers=["int"], parameters=2))
    c.add("more parameters than registers", data, "invalid_signature", b'2,"return')
    data = program(fn(registers=["int"], parameters=-1))
    c.add("negative parameter count", data, "number_out_of_range", b'-1,"return')


def string_cases(c: Cases):
    good = program(fn())
    for old, new, second in (
            (b'{"entry":"main",', b'{"entry":"main","entry":"main",', b'"entry":"main","functions'),
            (b'{"entry":"main",', b'{"entry":"main","\\u0065ntry":"main",', b'"\\u0065ntry'),
            (b'"parameter_count":0', b'"parameter_count":0,"n\\u0061me":"x"', b'"n\\u0061me'),
            (b'{"op":"ret_void"}', b'{"op":"ret_void","\\u006fp":1}', b'"\\u006fp'),
            (b'"parameter_count":0', b'"parameter_count":{"a":{"\\n":1,"\\u000A":2}}', b'"\\u000A')):
        c.add("duplicate key", good.replace(old, new), "duplicate_key", second)
    c.add("unknown top field", good.replace(b'{"entry"', b'{"extra":1,"entry"'), "unknown_field", 1)
    c.add("missing top field", b'{"entry":"main"}', "missing_field", 15)
    c.add("unknown function field", good.replace(b'"name"', b'"x":1,"name"'), "unknown_field", b'"x"')
    c.add("missing function field", good.replace(b'"parameter_count":0,', b""), "missing_field", len(good) - 23)
    c.add("wrong types", good.replace(b'"name":"main"', b'"name":7'), "wrong_type", b"7")
    c.add("not an object", b"[]", "wrong_type", 0)
    c.add("function not an object", b'{"entry":"m","functions":[3]}', "wrong_type", 26)
    c.add("register type not a string", program(fn(registers=[5])), "wrong_type", b"5")
    c.add("instruction not an object", with_code("7"), "wrong_type", b"7")
    c.add("empty document", b"", "json_grammar", 0)
    c.add("two values", good + b" 1", "json_grammar", len(good) + 1)
    c.add("byte order mark", b"\xef\xbb\xbf" + good, "json_grammar", 0)
    c.add("trailing comma", good[:-1] + b",}", "json_grammar", len(good))
    named = program(fn(name="@"), entry="@")
    at = named.index(b"@")
    for label, text, category, inside in (
            ("lone high surrogate", rb"a\ud800", "invalid_utf8", 1), ("lone low surrogate", rb"\udc00", "invalid_utf8", 0),
            ("high surrogate twice", rb"\ud800\ud800", "invalid_utf8", 0), ("overlong slash", b"\xc0\xaf", "invalid_utf8", 0),
            ("overlong of three", b"\xe0\x80\xaf", "invalid_utf8", 0), ("overlong of four", b"\xf0\x80\x80\xaf", "invalid_utf8", 0),
            ("encoded surrogate", b"\xed\xa0\x80", "invalid_utf8", 0), ("above U+10FFFF", b"\xf4\x90\x80\x80", "invalid_utf8", 0),
            ("truncated", b"x\xe2\x82", "invalid_utf8", 1), ("continuation alone", b"\x80", "invalid_utf8", 0),
            ("control byte", b"\x01", "json_grammar", 0), ("raw NUL", b"\0", "json_grammar", 0),
            ("bad escape", rb"\x41", "json_grammar", 1), ("bad hex digit", rb"\u00g1", "json_grammar", 4)):
        c.add(label, named.replace(b"@", text), category, at + inside)
    for label, text in (("NUL in a name", rb"a\u0000b"), ("empty name", b"")):
        c.add(label, named.replace(b"@", text), "invalid_name", named.rindex(b'"@"') + len(text) - 1)
    for text in (rb"\ud83d\ude00", "é€😀".encode(), rb"\"\\\/\b\f\n\r\t", b"\x7f", b"\xf4\x8f\xbf\xbf", b"\xed\x9f\xbf"):
        c.add("name accepted", named.replace(b"@", text), "accept -1")
    c.add("canonically equivalent names differ", program(fn(), fn(name="é"), fn(name="e\u0301")), "accept -1")
    twice = program(fn(), fn(name="q"), fn(name="@"), fn(name="b")).replace(b"@", rb"\u0071")
    c.add("same name by an escape", twice, "duplicate_function", b'"\\u0071')
    c.add("truncated at the end", good[:-1], "json_grammar", len(good) - 1)


def rule_cases(c: Cases):
    good = program(fn())
    c.add("no functions", b'{"entry":"main","functions":[]}', "invalid_entry", 9)
    c.add("entry absent", program(fn(), entry="nope"), "invalid_entry", 9)
    c.add("entry returns bool", program(fn(registers=["bool"], result="bool", code=[{"op": "ret", "src": 0}])), "invalid_entry", 9)
    c.add("entry takes a parameter", program(fn(registers=["int"], parameters=1)), "invalid_entry", 9)
    c.add("unknown register type", program(fn(registers=["float"])), "unknown_type_tag", b'"float"')
    c.add("unknown return type", good.replace(b'"void"', b'"Void"'), "unknown_type_tag", b'"Void"')
    c.add("no instructions", program(fn(code=[])), "fall_through", b"[]}]")
    for text, category, at in (
            ('{"op":"emit_bytes"}', "unknown_op", b'"emit_bytes"'), ('{"op":3}', "wrong_type", b"3}"),
            ('{"dst":0}', "missing_field", b"}]}]}"), ('{"op":"ret_void","src":0}', "unknown_field", b'"src"'),
            ('{"op":"const_i","dst":0}', "missing_field", b"}]}]}"),
            ('{"op":"const_i","dst":0,"value":true}', "wrong_type", b"true"),
            ('{"op":"const_b","dst":1,"value":0}', "wrong_type", b"0}"),
            ('{"op":"const_i","dst":null,"value":0}', "wrong_type", b"null"),
            ('{"op":"const_i","dst":1,"value":0}', "operand_type", b'1,"value'),
            ('{"op":"move","dst":0,"src":1},' + RET, "operand_type", b"1}"),
            ('{"op":"not_b","dst":1,"src":0},' + RET, "operand_type", b"0},"),
            ('{"op":"lt_i","dst":0,"lhs":0,"rhs":0},' + RET, "operand_type", b'0,"lhs'),
            ('{"op":"add_i","dst":0,"lhs":0,"rhs":1},' + RET, "operand_type", b"1}"),
            ('{"op":"branch","cond":0,"if_true":1,"if_false":1},' + RET, "operand_type", b'0,"if_true'),
            ('{"op":"branch","cond":1,"if_true":1,"if_false":9},' + RET, "invalid_target", b"9"),
            ('{"op":"ret","src":0}', "return_type", b"0}]"),
            ('{"op":"trap","reason":"Bad"}', "invalid_trap_reason", b'"Bad"'),
            ('{"op":"trap","reason":""}', "invalid_trap_reason", b'""'),
            ('{"op":"trap","reason":"%s"}' % ("a" * 65), "invalid_trap_reason", b'"aaa'),
            ('{"op":"trap","reason":"%s"}' % ("a" * 64), "accept", -1),
            ('{"op":"trap","reason":"d\\u0069v_0"}', "accept", -1),
            ('{"op":"const_i","dst":0,"value":0}', "fall_through", b'{"op"'),
            ('{"op":"call","dst":0,"function":"g","args":[0,1]},' + RET, "unknown_callee", b'"g"'),
            ('{"op":"call","dst":0,"function":"f","args":[0]},' + RET, "call_arity", b"[0]"),
            ('{"op":"call","dst":0,"function":"f","args":[0,0]},' + RET, "call_type", b"0]"),
            ('{"op":"call","dst":0,"function":"f","args":[0,7]},' + RET, "invalid_register", b"7]"),
            ('{"op":"call","dst":1,"function":"f","args":[0,1]},' + RET, "invalid_destination", b'1,"function'),
            ('{"op":"call","dst":null,"function":"f","args":[0,1]},' + RET, "invalid_destination", b"null"),
            ('{"op":"call","dst":0,"function":"main","args":[]},' + RET, "invalid_destination", b'0,"function'),
            ('{"op":"call","dst":0,"function":"f","args":[0,1]}', "fall_through", b'{"op":"call"')):
        extra = CALLEE.encode() if '"call"' in text else b""
        c.add(text[:60], with_code(text, extra=extra), category, at)
    c.add("code after a return may end anywhere", with_code(RET + ',{"op":"const_i","dst":0,"value":0}'), "accept -1")


def priority_cases(c: Cases):
    # Two faults in different steps: the earlier step wins, though its byte comes later.
    late_type = with_code('{"op":"const_i","dst":9,"value":1e-1},{"op":"nop"}')
    c.add("step 5 before step 6 and 8", late_type, "unknown_op", b'"nop"')
    c.add("step 6 before step 8", with_code('{"op":"const_i","dst":9,"value":1e-1}'), "nonintegral_number", b"1e-1")
    c.add("step 7 before step 8", with_code('{"op":"const_i","dst":9,"value":1}').replace(b'"entry":"main"', b'"entry":"x"'),
          "invalid_entry", 9)
    c.add("step 8 before step 9", with_code('{"op":"const_i","dst":0,"value":1},{"op":"jump","target":9}'), "invalid_target", b"9")
    c.add("step 2 before step 3", b'{"x":1,"y":01}', "json_grammar", 12)
    c.add("step 3 before step 4", b'{"entry":"m","functions":[{}],"z":1}', "unknown_field", 30)
    c.add("step 4 before step 5", with_code('{"op":"nop"},7'), "wrong_type", b"7")
    c.add("step 9 before step 10", with_code('{"op":"const_i","dst":0,"value":1}'), "fall_through", b'{"op"', {"registers": 1})
    c.add("step 1 before step 2", b"x" * 9, "document_limit_exceeded", -1, {"document": 8})
    # Two in one step: the first byte wins, whatever the category.
    c.add("wrong type, then unknown field", b'{"entry":1,"z":1,"functions":[]}', "wrong_type", 9)
    c.add("unknown field, then wrong type", b'{"z":1,"entry":1,"functions":[]}', "unknown_field", 1)
    c.add("a later function's fault comes second", program(fn(registers=["x"]), fn(name="")), "unknown_type_tag", b'"x"')
    c.add("aggregates in their order", program(fn(registers=["int"]), fn(name="b")), "aggregate_name_limit_exceeded", -1,
          {"names": 4, "registers": 0, "instructions": 1})


def limit_cases(c: Cases):
    good = program(fn())
    pad = 1 << 16
    room = LIMITS["document"] - len(good)
    space = (b" " * (pad - 1) + b"\n") * (room // pad + 1)
    c.add("document of 16 MiB", space[-room:] + good, "accept -1")
    c.add("document of 16 MiB and a byte", space[-room - 1:] + good, "document_limit_exceeded", -1)
    c.add("fault in the last byte of 16 MiB", space[-room:] + good[:-1] + b"]", "json_grammar", LIMITS["document"] - 1)
    c.add("64 containers", b"[" * 64 + b"]" * 64, "wrong_type", 0)
    c.add("65 containers", b"[" * 65 + b"]" * 65, "nesting_limit_exceeded", 64)
    c.add("a million brackets", b"[" * 1000000, "nesting_limit_exceeded", 64)
    c.add("string of 1 MiB", b'"' + b"a" * (1 << 20) + b'"', "wrong_type", 0)
    c.add("string of 1 MiB and a byte", b'"' + b"a" * (1 << 20) + b'a"', "string_limit_exceeded", 1 + (1 << 20))
    c.add("escaped string of 1 MiB and a byte", b'"\\n' + b"a" * (1 << 20) + b'"', "string_limit_exceeded", 2 + (1 << 20))
    keys = [b'"k%d":0' % i for i in range(17)]
    c.add("16 members", b"{" + b",".join(keys[:16]) + b"}", "unknown_field", 1)
    c.add("17 members", b"{" + b",".join(keys) + b"}", "member_limit_exceeded", len(b"{" + b",".join(keys[:16]) + b","))
    n = (LIMITS["tokens"] - 2) // 2
    c.add("1,048,576 tokens", b"[[]" + b",0" * (n - 1) + b"]", "wrong_type", 0)
    c.add("1,048,577 tokens", b"[" + b"0," * (n) + b"0]", "token_limit_exceeded", 2 * n + 2)
    c.add("4,096 functions", program(fn(), *(fn(name=f"f{i}") for i in range(4095))), "accept -1")
    c.add("4,097 functions", program(fn(), *(fn(name=f"f{i}") for i in range(4096))), "aggregate_function_limit_exceeded", -1)
    c.add("name of 1,024 bytes", program(fn(name="é" * 512), entry="é" * 512), "accept -1")
    c.add("name of 1,025 bytes", program(fn(name="a" * 1025)), "invalid_name", b'"aaa')
    names = [fn()] + [fn(name="%04d" % i + "x" * 1020) for i in range(255)] + [fn(name="y" * 1020)]
    c.add("256 KiB of names", program(*names), "accept -1")
    c.add("256 KiB of names and a byte", program(*names, fn(name="z")), "aggregate_name_limit_exceeded", -1)
    wide = [fn(name="main" if i == 0 else f"w{i}", registers=["int"] * 4096) for i in range(64)]
    c.add("262,144 registers", program(*wide), "accept -1")
    c.add("262,145 registers", program(*wide, fn(name="z", registers=["int"])), "aggregate_register_limit_exceeded", -1)
    c.add("4,097 registers in a function", program(fn(registers=["int"] * 4097)), "aggregate_register_limit_exceeded", -1)
    taker = fn(name="t", registers=["int"] * 4096, parameters=4096)
    call = {"op": "call", "dst": None, "function": "t", "args": [0] * 4096}
    one = {"op": "call", "dst": None, "function": "u", "args": [0]}
    ends = [{"op": "ret_void"}]
    single = fn(name="u", registers=["int"], parameters=1)
    c.add("262,144 arguments", program(fn(registers=["int"], code=[call] * 64 + ends), taker, single), "accept -1")
    c.add("262,145 arguments", program(fn(registers=["int"], code=[call] * 64 + [one] + ends), taker, single),
          "aggregate_argument_limit_exceeded", -1)
    c.add("65,536 instructions", program(fn(code=ends * 65536)), "accept -1")
    c.add("65,537 instructions", program(fn(code=ends * 65535), fn(name="b", code=ends * 2)), "aggregate_instruction_limit_exceeded", -1)
    # The limits that a document under the real ceilings cannot reach alone, and each once more, lowered.
    c.add("3 elements", b"[0,0,0]", "wrong_type", 0, {"elements": 3})
    c.add("4 elements", b"[0,0,0,[]]", "array_limit_exceeded", 7, {"elements": 3})
    c.add("elements are counted per array", b"[[0,0],[0,0]]", "wrong_type", 0, {"elements": 2})
    c.add("limits cannot be raised", b"[" * 65, "nesting_limit_exceeded", 64, {"depth": 1000})
    # A choice of names that makes a careless sort or table slow.
    c.add("4,096 long names in falling order", program(fn(), *(fn(name="x" * 59 + "%04d" % (4095 - i)) for i in range(4095))),
          "accept -1")


def corpus_cases(c: Cases):
    """The single-frame corpus as documents; its results must come out of the decoded program too."""
    rejected = {"SF-015": "invalid_register", "SF-016": "operand_type", "SF-017": "invalid_target", "SF-018": "fall_through"}
    for v in json.loads(CORPUS.read_text())["vectors"]:
        verdict = v["expected"]["normative_validation"]
        if v["id"] == "SF-X01" or verdict not in ("accept", "reject"):
            continue
        result = v["return_type"]
        main = fn(registers=v["register_types"], result=result, code=v["instructions"])
        if result == "bool":
            main["name"] = "f"
            test = fn(registers=["bool", "int"], result="int", code=[
                {"op": "call", "dst": 0, "function": "f", "args": []},
                {"op": "branch", "cond": 0, "if_true": 2, "if_false": 4},
                {"op": "const_i", "dst": 1, "value": 1}, {"op": "jump", "target": 5},
                {"op": "const_i", "dst": 1, "value": 0}, {"op": "ret", "src": 1}])
            data = program(test, main)
        else:
            data = program(main)
        if verdict == "reject":
            c.add(v["id"], data, rejected[v["id"]])
            continue
        steps = -1 if result == "bool" else v["max_steps"]
        c.add(v["id"], data, "accept -1", steps=steps)
        outcome = v["expected"].get("outcome")
        if outcome is None:
            continue
        end = {"halt_void": " halt void ", "trap": f" trap {outcome.get('code')} {outcome.get('pc')} "}.get(outcome["kind"])
        if outcome["kind"] == "halt":
            end = f" halt {int(outcome['value']['value'])} "
        c.rows[-1] += (end,)


def random_program(r: random.Random) -> dict:
    """A program that is valid, or nearly."""
    count = r.randint(1, 4)
    names = r.sample(["main", "f", "g", "é", "e\u0301", "m", "mai", "main2", "\\", '"'], count)
    shapes = []
    for i in range(count):
        registers = [r.choice(["int", "bool"]) for _ in range(r.randint(0, 5))]
        shapes.append((registers, 0 if i == 0 else r.randint(0, len(registers)),
                       r.choice(["int", "void"] if i == 0 else ["int", "bool", "void"])))
    out = []
    for i, (registers, parameters, result) in enumerate(shapes):
        def reg(kind):
            fits = [k for k, t in enumerate(registers) if kind in ("", t)]
            return r.choice(fits) if fits else None
        size, code = r.randint(1, 7), []
        for pc in range(size):
            op = r.choice(list(OPS)) if pc < size - 1 else r.choice(["ret", "ret_void", "trap", "jump"])
            if op in ("ret", "ret_void"):
                op = "ret_void" if result == "void" else "ret"
            row = {"op": op}
            for name, kind in OPS[op][1].items():
                if kind.startswith("reg:"):
                    row[name] = reg(kind[4:] or (result if op == "ret" else ""))
                elif kind == "target":
                    row[name] = r.randrange(size)
                elif kind == "int":
                    row[name] = r.choice([0, 1, -1, I64_MAX, I64_MIN, r.getrandbits(40)])
                elif kind == "bool":
                    row[name] = r.random() < 0.5
            if op == "trap":
                row["reason"] = r.choice(["stop", "a_1"])
            if op == "move" and row["src"] is not None:
                row["dst"] = reg(registers[row["src"]])
            if op == "call":
                k = r.randrange(count)
                row["function"] = names[k]
                row["args"] = [reg(t) for t in shapes[k][0][:shapes[k][1]]]
                row["dst"] = None if shapes[k][2] == "void" else reg(shapes[k][2])
                if None in row["args"] or (row["dst"] is None) != (shapes[k][2] == "void"):
                    row = {"op": "trap", "reason": "none"}
            elif None in row.values():
                row = {"op": "trap", "reason": "none"}
            code.append(row)
        out.append(fn(names[i], registers, parameters, result, code))
    r.shuffle(out)
    return {"entry": names[0], "functions": out}


def spell(r: random.Random, value) -> bytes:
    """One of the many ways to write a value: member order, spaces, escapes and number forms."""
    gap = lambda: r.choice([b""] * 6 + [b" ", b"\n", b"\t \r"])
    if isinstance(value, dict):
        items = list(value.items())
        r.shuffle(items)
        return b"{" + b",".join(gap() + spell(r, k) + gap() + b":" + gap() + spell(r, v) + gap() for k, v in items) + b"}"
    if isinstance(value, list):
        return b"[" + gap() + b",".join(gap() + spell(r, v) + gap() for v in value) + b"]"
    if isinstance(value, str):
        text = b""
        for ch in value:
            text += ("\\u%04x" % ord(ch)).encode() if r.random() < 0.05 else json.dumps(ch, ensure_ascii=False)[1:-1].encode()
        return b'"' + text + b'"'
    text = json.dumps(value)
    if type(value) is int and r.random() < 0.2:
        text = r.choice([text + ".0", text + "e0", text + (".000E-2" if value == 0 else "00E-2"), text + ".00e+0"])
    return text.encode()


BITS = [b'"', b"\\", b"{", b"}", b"[", b"]", b",", b":", b"0", b"-", b"1e", b".", b"9" * 19, b"null", b"true", b'""',
        b"\\u", b"\\ud800", b"\xff", b"\xe2\x82", b"\xed\xa0\x80", b"\0", b" ", b'"op"', b'"int"', b'"bool"', b'"void"', b"-1", b"7",
        b"1e-1", b'"x":1,', b"[],", b"{}"]


def generated_cases(c: Cases, r: random.Random, count: int):
    for i in range(count):
        value = random_program(r)
        kind = i % 4
        if kind == 1:    # one value replaced by another
            spots = []

            def walk(node):
                for key, child in (node.items() if isinstance(node, dict) else enumerate(node)):
                    spots.append((node, key))
                    if isinstance(child, (dict, list)):
                        walk(child)
            walk(value)
            node, key = r.choice(spots)
            action = r.random()
            if action < 0.2:
                del node[key]
            elif action < 0.3 and isinstance(node, dict):
                node["extra"] = 0
            else:
                node[key] = r.choice([0, 1, 2, 9, -1, 0.5, 1e30, None, True, "int", "bool", "void", "main", "f", "", [], {}, "ret", [0, 1]])
        data = spell(r, value)
        if kind == 0 and i % 8 == 0:    # the plain writing of the same program must decode alike
            c.add(f"generated {i}, plain", json.dumps(value, ensure_ascii=False).encode(), steps=200)
            c.rows[-1] += ("same as the next",)
        if kind == 2:    # bytes changed
            for _ in range(r.randint(1, 3)):
                at = r.randrange(len(data) + 1)
                data = data[:at] + r.choice(BITS) + data[at + r.choice([0, 0, 1, 2, 5]):]
        limits = {}
        if kind == 3:    # low limits
            for name in r.sample(list(LIMITS), r.randint(1, 3)):
                limits[name] = r.choice([0, 1, 2, 3, 5, 8, 20, 60, 200])
        c.add(f"generated {i}", data, limits=limits, steps=200)


def encode(data: bytes, limits: dict[str, int], steps: int) -> bytes:
    lines, joined = data.split(b"\n"), 1
    if any(len(line) > MAX_LINE for line in lines):
        assert len(lines) == 1
        lines, joined = [data[i:i + MAX_LINE] for i in range(0, len(data), MAX_LINE)], 0
    numbers = [len(lines), joined, steps] + [limits.get(name, -1) for name in LIMITS]
    return b"".join(b"%d\n" % n for n in numbers) + b"\n".join(lines) + b"\n"


def check_reference(label: str, data: bytes, expected: str):
    """Python's json must agree with the reference about which documents are JSON."""
    category = expected.split()[0]
    if category.endswith("limit_exceeded") or category == "duplicate_key":
        return
    try:
        json.loads(data.decode("utf-8"), parse_constant=lambda name: 1 / 0, parse_int=len, parse_float=len)
        valid = True
    except (ValueError, ZeroDivisionError):
        valid = False
    # json accepts a lone surrogate escape, which I02 refuses as invalid_utf8.
    if valid != (category not in ("json_grammar", "invalid_utf8")) and not (
            category == "invalid_utf8" and valid and re.search(rb"\\u[dD][89a-fA-F]", data)):
        raise SystemExit(f"{label}: the reference says {category} but json disagrees")


def main() -> int:
    ops = op_numbers()
    c = Cases()
    for group in (number_cases, index_cases, string_cases, rule_cases, priority_cases, corpus_cases, limit_cases):
        group(c)
    named = len(c.rows)
    generated_cases(c, random.Random(20261228), 6000)

    with tempfile.TemporaryDirectory(prefix="ccam-decode-") as tmp:
        driver = Path(tmp) / "driver"
        built = subprocess.run([str(ROOT / "bin/capstan"), "build", str(ROOT / "verification/ccam_decode_driver.cap"),
                                "--release", "-o", str(driver)], capture_output=True, text=True, timeout=600)
        if built.returncode != 0:
            print(built.stdout[-3000:] + built.stderr[-3000:], file=sys.stderr)
            return 1
        feed = b"".join(encode(row[1], row[3], row[4]) for row in c.rows)
        ran = subprocess.run([str(driver)], input=feed, capture_output=True, timeout=600)
    answers = ran.stdout.decode("utf-8", "replace").splitlines()
    if ran.returncode != 0 or len(answers) != len(c.rows):
        where = c.rows[len(answers) - 1][0] if answers else "the start"
        print(f"driver stopped with {ran.returncode} after {len(answers)} of {len(c.rows)} answers, near {where}: "
              f"{ran.stderr.decode('utf-8', 'replace')[-1000:]}", file=sys.stderr)
        return 1

    failures, categories, plain = [], {}, None
    for row, got in zip(c.rows, answers):
        label, data, expect, limits, _ = row[:5]
        reference = Reference(data, limits, ops).answer()
        check_reference(label, data, reference)
        category = got.split()[0]
        categories[category] = categories.get(category, 0) + 1
        if category == "accept":
            matches = got.startswith(reference + " ") and "MACHINE-REFUSED" not in got
            if not re.match(r"(halt|trap) ", got[len(reference) + 1:]):
                matches = False
        else:
            matches = got == reference
        if expect is not None and not (got + " ").startswith(expect + " "):
            matches = False
        if len(row) > 5 and row[5] == "same as the next":
            plain = got
        elif len(row) > 5 and row[5] not in got + " ":
            matches = False
        elif label.startswith("generated") and plain is not None:
            matches, plain = matches and got == plain, None
        if not matches:
            failures.append(f"{label}\n  document  {data[:300]!r}\n  expected  {(expect or '')[:300]}\n"
                            f"  reference {reference[:300]}\n  decoder   {got[:300]}")
    wanted = re.findall(r'return "([a-z_0-9]+)";', (ROOT / "verification/ccam_decode.cap").read_text()
                        .split("ccam_decode_category(int code)")[1].split("\n}")[0])
    unseen = [name for name in wanted if name not in categories and name != "unknown_category"]
    if unseen:
        failures.append(f"categories that no case reached: {', '.join(unseen)}")
    if failures:
        print("\n".join(failures[:12]), file=sys.stderr)
        print(f"{len(failures)} of {len(c.rows)} cases failed", file=sys.stderr)
        return 1
    print(f"CCAM decoder: {named} named and {len(c.rows) - named} generated documents, "
          f"{categories['accept']} accepted and run, all {len(wanted) - 2} refusals reached")
    return 0


if __name__ == "__main__":
    sys.exit(main())
