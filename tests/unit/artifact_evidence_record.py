#!/usr/bin/env python3
"""The #871 evidence record is well-formed and is the record the artifact theorem names.

verification/artifacts/a871/EVIDENCE.json is the first instance of interface I07
(programme/native-compiler/G1-WP7-I07-CONTRACT.md). This checks what can be checked without a
compiler, on every run:

  1. the record has the fields section 3 of the contract lists, and every digest is 64
     lowercase hexadecimal digits;
  2. the covered range is self-consistent: its length, its two addresses, its bytes and their
     SHA-256 agree;
  3. the open fields are four bytes each, inside the covered bytes, disjoint, of a known kind
     with that kind's own fields, and 32 bytes in all;
  4. the pinned source has the recorded SHA-256;
  5. the theorem's byte constant and its first parameter (lib/hol/x64enc_eval_tests.cap) are the
     record's covered bytes and start address;
  6. each of these checks can fail: a record changed in one place is reported.

It does not rebuild the artifact, so it cannot tell a stale record from a current one, and it
does not compare the compiler's or the runtime's digest, which change with every change to them:
tools/artifact_evidence.py does both, with a compiler. It adds no check to that tool.

usage: artifact_evidence_record.py [ROOT]
"""
import copy
import hashlib
import json
import os
import re
import sys

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RECORD = os.path.join("verification", "artifacts", "a871", "EVIDENCE.json")
THEOREM = os.path.join("lib", "hol", "x64enc_eval_tests.cap")
TOP = ("issue", "status", "source", "compiler", "build", "artifact", "covered", "open_fields",
       "assumptions", "path_note", "not_claimed", "check")
KINDS = {"rel32": ("target_symbol",), "data_address": ("value", "data_hex"), "immediate": ("value",)}
DIGEST = re.compile(r"^[0-9a-f]{64}$")


def problems(rec, theorem_text, source_bytes):
    """Every way the record is malformed or disagrees with the theorem's constants; [] if none."""
    out = []
    for key in TOP:
        if key not in rec:
            out.append("no field %s" % key)
    if out:
        return out
    digests = (("source", rec["source"].get("sha256")), ("native compiler", rec["compiler"].get("native_cap", {}).get("sha256")),
               ("runtime", rec["compiler"].get("runtime", {}).get("sha256")), ("artifact", rec["artifact"].get("sha256")),
               ("covered bytes", rec["covered"].get("sha256")))
    for name, value in digests:
        if not isinstance(value, str) or not DIGEST.match(value):
            out.append("the %s digest is not 64 lowercase hexadecimal digits" % name)
    if not re.match(r"^[0-9a-f]{40}$", str(rec["compiler"].get("revision", ""))):
        out.append("the compiler revision is not a 40-digit commit")
    if not isinstance(rec["artifact"].get("size"), int) or rec["artifact"]["size"] <= 0:
        out.append("the artifact size is not a positive integer")
    cov = rec["covered"]
    try:
        data = bytes.fromhex(cov["bytes"])
        start, end = int(cov["start"], 16), int(cov["end"], 16)
    except (KeyError, TypeError, ValueError):
        return out + ["the covered range does not parse"]
    if cov["bytes"] != data.hex():
        out.append("the covered bytes are not lowercase hexadecimal")
    if not (len(data) == cov.get("length") == end - start) or not data:
        out.append("the covered length, addresses and bytes disagree")
    if hashlib.sha256(data).hexdigest() != cov.get("sha256"):
        out.append("the covered bytes do not have the recorded digest")
    if hashlib.sha256(source_bytes).hexdigest() != rec["source"].get("sha256"):
        out.append("the pinned source does not have the recorded digest")
    used = set()
    for fld in rec["open_fields"]:
        offset, kind = fld.get("offset"), fld.get("kind")
        if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0 or offset + 4 > len(data):
            out.append("an open field lies outside the covered bytes")
            continue
        if used & set(range(offset, offset + 4)):
            out.append("open fields overlap at %d" % offset)
        used.update(range(offset, offset + 4))
        if kind not in KINDS:
            out.append("unknown open-field kind %s" % kind)
        elif any(not isinstance(fld.get(k), str) or not fld.get(k) for k in KINDS[kind]):
            out.append("the %s field at %d lacks %s" % (kind, offset, " or ".join(KINDS[kind])))
        if not isinstance(fld.get("meaning"), str) or not fld.get("meaning"):
            out.append("the open field at %d has no meaning" % offset)
    if len(used) != 32:
        out.append("the open fields cover %d bytes, not 32" % len(used))
    m = re.search(r'const string A871_BYTES = "([0-9a-f]*)";', theorem_text)
    if not m or m.group(1) != cov["bytes"]:
        out.append("the theorem's bytes are not the record's covered bytes")
    m = re.search(r'p\.push\("(\d+)"\);', theorem_text)
    if not m or int(m.group(1)) != start:
        out.append("the theorem's first parameter is not the covered start address")
    return out


def main():
    with open(os.path.join(ROOT, RECORD)) as fh:
        rec = json.load(fh)
    with open(os.path.join(ROOT, THEOREM)) as fh:
        theorem = fh.read()
    with open(os.path.join(ROOT, rec["source"]["path"]), "rb") as fh:
        source = fh.read()
    errs = problems(rec, theorem, source)

    # Each check can fail. A mutation changes one thing in a copy of the record (or of the
    # theorem's text, or of the source) and must be reported.
    def mutated(change, text=theorem, src=source):
        bad = copy.deepcopy(rec)
        change(bad)
        return problems(bad, text, src)

    def flip_byte(r):
        b = r["covered"]["bytes"]
        r["covered"]["bytes"] = ("0" if b[0] != "0" else "1") + b[1:]

    def shorten(r):
        r["covered"]["bytes"] = r["covered"]["bytes"][:-2]

    def move_end(r):
        r["covered"]["end"] = "%#x" % (int(r["covered"]["end"], 16) + 1)

    def duplicate(r):
        r["open_fields"].append(dict(r["open_fields"][0]))

    def overlap(r):
        r["open_fields"][1]["offset"] = r["open_fields"][0]["offset"] + 3

    def outside(r):
        r["open_fields"][-1]["offset"] = r["covered"]["length"] - 3

    def drop_field(r):
        del r["open_fields"][0]

    def unknown_kind(r):
        r["open_fields"][0]["kind"] = "absolute64"

    def untargeted(r):
        next(f for f in r["open_fields"] if f["kind"] == "rel32").pop("target_symbol")

    def no_assumptions(r):
        del r["assumptions"]

    def short_digest(r):
        r["artifact"]["sha256"] = r["artifact"]["sha256"][:-1]

    def upper_digest(r):
        r["artifact"]["sha256"] = r["artifact"]["sha256"].upper()

    controls = (("a changed covered byte", flip_byte), ("a shortened covered range", shorten), ("a moved end address", move_end),
                ("a duplicated open field", duplicate), ("overlapping open fields", overlap), ("an open field outside the range", outside),
                ("a missing open field", drop_field), ("an unknown open-field kind", unknown_kind),
                ("a rel32 field with no target", untargeted), ("a record with no assumptions", no_assumptions),
                ("a 63-digit digest", short_digest), ("an upper-case digest", upper_digest))
    for name, change in controls:
        if not mutated(change):
            errs.append("%s was not reported" % name)
    m = re.search(r'const string A871_BYTES = "([0-9a-f])', theorem)
    if m:
        other = theorem[:m.start(1)] + ("0" if m.group(1) != "0" else "1") + theorem[m.end(1):]
        if not mutated(lambda r: None, text=other):
            errs.append("a theorem about other bytes was not reported")
    if not mutated(lambda r: None, src=source + b"\n"):
        errs.append("a changed source was not reported")
    if errs:
        print("\n".join("artifact_evidence_record: " + e for e in errs))
        return 1
    print("#871 evidence record: %d covered bytes and %d open fields are self-consistent, the source has its recorded digest and "
          "the theorem's constants are the record's; %d changed records, a theorem about other bytes and a changed source are reported"
          % (rec["covered"]["length"], len(rec["open_fields"]), len(controls)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
