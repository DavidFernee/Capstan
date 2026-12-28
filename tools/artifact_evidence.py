#!/usr/bin/env python3
"""Evidence for #871: one pinned production native artifact, checked against its record.

verification/artifacts/a871/EVIDENCE.json records, for one pinned source, the exact
`capstan native --x64` artifact built from it: the source, runtime, native-compiler and artifact
digests, the build command, the covered symbol and byte range, and each byte the end-to-end model
leaves open, with what that byte must resolve to in the linked image. This program rebuilds the
artifact with the compiler at hand and checks every recorded fact:

  1. the source, compiler/native.cap and lib/native/rt.cap digests are the recorded ones;
  2. the rebuilt artifact's digest is the recorded one (so the record is not stale);
  3. the covered slice (f, from its map address to the next symbol's) has the recorded bytes;
  4. every open field resolves as recorded: rel32 fields reach the recorded symbol, data fields
     reach the recorded bytes in the data segment, immediates have the recorded value;
  5. the end-to-end model's code for f (lib/hol/e2e_model.cap, through tools/e2e_tree.cap) agrees
     with the covered bytes everywhere except exactly the recorded open offsets.

The image records each input's file name for run-time check messages: the source's path beneath
--root and the runtime's last name, never an absolute name (SINK-TYPES-PATHS-V0.1 section 5.4). The
build therefore runs from the repository root with --root . and the recorded relative path; a
source named relative to anywhere else gives a different image, and the record would rightly be
refused.

  6. the artifact has the recorded size and, on Linux x86-64, exits with the recorded status.

When a digest, an address or a theorem constant is stale it says so before it runs the model, which
takes minutes, and does not run it. `--write` pins the record and the theorem's constants again. It
writes only if the model still gives the artifact's bytes, with the same open fields: if the shape
of the code changed, the record, the theorem and its proof need a person. The theorem must then be
proved again: `bin/capstan test lib/hol/x64enc_eval_tests.cap` (four minutes).

It also checks that it can fail: a copy of the artifact with one covered byte changed, and a
record with a wrong digest, must each be refused.

This is evidence input for the in-logic correspondence (#871's next step). It is not a theorem:
the comparison in step 5 is executed here, not proved in the kernel.

usage: artifact_evidence.py ROOT CAPSTANC TMPDIR [--write]
"""
import hashlib
import re
import json
import os
import platform
import struct
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests", "native"))
import e2e_trees  # noqa: E402

BASE = 0x400000
RECORD = os.path.join("verification", "artifacts", "a871", "EVIDENCE.json")


def sha256_file(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def build(root, capstanc, src, tmp):
    # The image records each input's name: the source's path beneath --root, and the runtime's
    # last name (SINK-TYPES-PATHS-V0.1 section 5.4), so the build runs from the repository root
    # with --root . and the source's recorded relative path.
    exe = os.path.abspath(os.path.join(tmp, "a871.n"))
    mp = os.path.abspath(os.path.join(tmp, "a871.map"))
    r = subprocess.run([os.path.abspath(capstanc), "native", "-o", exe, "--rt", "lib/native/rt.cap",
                        "--map", mp, "--root", ".", src], capture_output=True, text=True, cwd=root)
    if r.returncode != 0:
        raise RuntimeError("native compile failed: " + (r.stdout + r.stderr)[-400:])
    syms = []
    with open(mp) as fh:
        for line in fh:
            parts = line.split()
            if len(parts) >= 2:
                syms.append((int(parts[0], 16), parts[1]))
    with open(exe, "rb") as fh:
        image = fh.read()
    return exe, image, syms


def segments(image):
    phoff, = struct.unpack_from("<Q", image, 0x20)
    phentsize, phnum = struct.unpack_from("<HH", image, 0x36)
    out = []
    for i in range(phnum):
        p_type, p_flags, p_offset, p_vaddr, _p_paddr, p_filesz, p_memsz, _ = struct.unpack_from("<IIQQQQQQ", image, phoff + i * phentsize)
        if p_type == 1:
            out.append((p_offset, p_vaddr, p_filesz, p_memsz))
    return out


def read_va(image, segs, va, n):
    for off, vaddr, filesz, memsz in segs:
        if vaddr <= va and va + n <= vaddr + filesz:
            return image[off + va - vaddr:off + va - vaddr + n]
    return None


def file_offset(image, va, n):
    """The file offset of n bytes at virtual address va, from the PT_LOAD program headers."""
    for off, vaddr, filesz, _memsz in segments(image):
        if vaddr <= va and va + n <= vaddr + filesz:
            return off + va - vaddr
    raise RuntimeError("%#x..%#x is in no loaded segment's file bytes" % (va, va + n))


def covered(image, syms, symbol):
    start = [a for a, n in syms if n == symbol]
    if len(start) != 1:
        raise RuntimeError("no single symbol %s in the map" % symbol)
    after = sorted(a for a, n in syms if a > start[0])
    if not after:
        raise RuntimeError("no symbol after %s" % symbol)
    o = file_offset(image, start[0], after[0] - start[0])
    return start[0], after[0], image[o:o + after[0] - start[0]]


# The instruction forms whose 4-byte operand the model leaves open, by the bytes just before the
# operand: a rel32 is a jump or call displacement; a data address is an imm32 that must lie in
# the data segment; anything else is a plain immediate. The record's kind must be this one.
REL32_PREFIXES = ("e8", "e9") + tuple("0f " + "%02x" % c for c in range(0x80, 0x90))
ADDRESS_PREFIXES = ("68", "49 c7 c3", "48 c7 c0")


def derived_kind(data, o, segs):
    before = data[max(0, o - 3):o].hex(" ")
    raw, = struct.unpack_from("<I", data, o)
    if any(before.endswith(p) for p in REL32_PREFIXES):
        return "rel32"
    in_data = any(vaddr <= raw < vaddr + memsz for off, vaddr, filesz, memsz in segs if vaddr >= 0x10000000)
    if any(before.endswith(p) for p in ADDRESS_PREFIXES) and in_data:
        return "data_address"
    return "immediate"


def source_tree(root, src, symbol):
    """The number of variables and the tree of the source's function, as the model takes them."""
    conv = [os.path.join(root, "bin", "capstan"), "run"] + [os.path.join(root, "compiler", m + ".cap") for m in ("ast", "lexer", "parser")]
    conv += [os.path.join(root, "tools", "e2e_tree.cap"), "--", src, symbol]
    r = subprocess.run(conv, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("tree conversion failed: " + r.stdout.strip()[-300:])
    nv, tree = r.stdout.strip().splitlines()[-1].split("\t", 1)
    return nv, tree


def model_bytes(root, src, symbol, tmp):
    nv, tree = source_tree(root, src, symbol)
    v = e2e_trees.run_model(root, tmp, [("a871", nv, tree)]).get("a871", "ERROR nothing printed for a871")
    if v.startswith("ERROR"):
        raise RuntimeError("the model gave no code: " + v[:300])
    return v.split(), nv, tree


def check(root, rec, image, syms, mb):
    """Every way the artifact can disagree with its record; [] when it agrees. Without the model's
    bytes (mb is None) the comparison with the model is left out."""
    errs = []
    if len(image) != rec["artifact"]["size"]:
        errs.append("the artifact has %d bytes, not the recorded %d" % (len(image), rec["artifact"]["size"]))
    if hashlib.sha256(image).hexdigest() != rec["artifact"]["sha256"]:
        errs.append("artifact digest %s is not the recorded %s" % (hashlib.sha256(image).hexdigest(), rec["artifact"]["sha256"]))
    cov = rec["covered"]
    start, end, data = covered(image, syms, cov["symbol"])
    if start != int(cov["start"], 16) or end != int(cov["end"], 16):
        errs.append("covered range %#x..%#x is not the recorded %s..%s" % (start, end, cov["start"], cov["end"]))
    if data.hex() != cov["bytes"]:
        errs.append("covered bytes differ from the record")
    if hashlib.sha256(data).hexdigest() != cov["sha256"]:
        errs.append("covered-byte digest differs from the record")
    segs = segments(image)
    names = {}
    for a, n in syms:
        names.setdefault(a, n)
    open_offsets = set()
    offsets = [fld["offset"] for fld in rec["open_fields"]]
    if len(offsets) != len(set(offsets)):
        errs.append("an open field is listed more than once")
    for fld in rec["open_fields"]:
        o = fld["offset"]
        open_offsets.update(range(o, o + 4))
        if o + 4 > len(data):
            errs.append("open field at %d lies outside the covered bytes" % o)
            continue
        raw, = struct.unpack_from("<I", data, o)
        dk = derived_kind(data, o, segs)
        if dk != fld["kind"]:
            errs.append("open field at %d is recorded as %s, but its instruction makes it %s" % (o, fld["kind"], dk))
            continue
        if fld["kind"] == "rel32":
            rel = raw - (1 << 32) if raw >= 1 << 31 else raw
            target = start + o + 4 + rel
            if names.get(target) != fld["target_symbol"]:
                errs.append("rel32 at %d reaches %#x (%s), not %s" % (o, target, names.get(target), fld["target_symbol"]))
        elif fld["kind"] == "data_address":
            got = read_va(image, segs, raw, len(bytes.fromhex(fld["data_hex"])))
            if raw != int(fld["value"], 16) or got is None or got.hex() != fld["data_hex"]:
                errs.append("data address at %d is %#x holding %s, not %s holding %s"
                            % (o, raw, got.hex() if got else None, fld["value"], fld["data_hex"]))
        elif fld["kind"] == "immediate":
            if raw != int(fld["value"], 16):
                errs.append("immediate at %d is %#x, not %s" % (o, raw, fld["value"]))
        else:
            errs.append("unknown open-field kind %s" % fld["kind"])
    if mb is None:
        return errs
    nb = data.hex(" ").split()
    model_open = {i for i, b in enumerate(mb) if b == "??"}
    if model_open != open_offsets:
        errs.append("the model leaves open offsets %s; the record names %s"
                    % (sorted(model_open - open_offsets)[:8], sorted(open_offsets - model_open)[:8]))
    if len(mb) != len(nb):
        errs.append("model has %d bytes, the covered slice %d" % (len(mb), len(nb)))
    diff = [i for i in range(min(len(mb), len(nb))) if mb[i] != "??" and mb[i] != nb[i]]
    if diff:
        errs.append("model and artifact differ at covered byte %d" % diff[0])
    return errs


THEOREM_TEST = "lib/hol/x64enc_eval_tests.cap"


def unescape(s):
    return s.replace("\\\\", "\\")


def theorem_values(rec, image, syms, nv):
    """The theorem's parameters and the start of its statement, for this record and artifact."""
    start, _end, data = covered(image, syms, rec["covered"]["symbol"])
    def field(word):
        hits = [f for f in rec["open_fields"] if word in f["meaning"]]
        if len(hits) != 1:
            raise RuntimeError("no single open field for %s" % word)
        return hits[0]
    vals = {}
    for key, word in (("desc", "frame descriptor"), ("data", "loaded into r11"), ("lim", "stack limit"), ("msg", "panic message"),
                      ("cwe", "panic CWE"), ("line", "panic location"), ("so", "stack-overflow"), ("prt", "panic routine")):
        f = field(word)
        raw, = struct.unpack_from("<I", data, f["offset"])
        if f["kind"] == "rel32":
            rel = raw - (1 << 32) if raw >= 1 << 31 else raw
            vals[key] = start + f["offset"] + 4 + rel
        else:
            vals[key] = raw
    want = [str(start), str(vals["so"]), "\\k. %d" % vals["msg"], "\\k. %d" % vals["cwe"], "\\k. %d" % vals["line"],
            str(vals["prt"]), "n2w %d" % vals["desc"], "n2w %d" % vals["data"], "n2w %d" % vals["lim"]]
    stmt = "ENC %s %s (%s) (%s) (%s) %s (FNC (%s) (%s) (%s) %s %s " % (want[0], want[1], want[2], want[3], want[4], want[5],
                                                                    want[6], want[7], want[8], want[1], nv)
    return want, stmt


def theorem_constants(text, rec, image, syms, nv, tree):
    """The constants of the in-logic theorem (THEOREM_TEST) are this record's: the covered bytes,
    the source's tree, f's address, the rel32 targets and the open fields' values. [] when they are."""
    errs = []
    cov = rec["covered"]
    def literal(name):
        m = re.search(r'const string %s = "((?:[^"\\]|\\.)*)";' % name, text)
        return unescape(m.group(1)) if m else None
    if literal("A871_BYTES") != cov["bytes"]:
        errs.append("the theorem's bytes are not the record's covered bytes")
    if literal("A871_TREE") != tree:
        errs.append("the theorem's tree is not the source's")
    try:
        want, stmt = theorem_values(rec, image, syms, nv)
    except RuntimeError as e:
        return errs + [str(e)]
    got = [unescape(x) for x in re.findall(r'p\.push\("((?:[^"\\]|\\.)*)"\);', text)]
    if got != want:
        errs.append("the theorem's parameters %s are not the record's %s" % (got, want))
    m = re.search(r'xv_enc\(v, s, "(\d+)", A871_TREE, p\)', text)
    if not m or m.group(1) != nv:
        errs.append("the theorem's variable count is not the source's %s" % nv)
    m = re.search(r'HolTerm want = atm\(v\.ctx, "((?:[^"\\]|\\.)*)" \+ A871_TREE \+ " 0\)"\);', text)
    if not m or unescape(m.group(1)) != stmt:
        errs.append("the theorem's statement is not %s... 0)" % stmt)
    return errs


def digests(root, rec):
    """The recorded source, compiler and runtime digests that are not those of the files."""
    errs = []
    for name, part in (("source", rec["source"]), ("native compiler", rec["compiler"]["native_cap"]), ("runtime", rec["compiler"]["runtime"])):
        got = sha256_file(os.path.join(root, part["path"]))
        if got != part["sha256"]:
            errs.append("the %s %s has digest %s, not the recorded %s" % (name, part["path"], got, part["sha256"]))
    return errs


def git(root, *args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, cwd=root)
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout.strip()


def pinned(root, rec, image, syms):
    """The record with today's digests and addresses. The open fields keep their offsets, kinds and
    meanings, and an immediate its value; check() then says whether they still describe the artifact."""
    new = json.loads(json.dumps(rec))
    parts = [new["compiler"]["native_cap"], new["compiler"]["runtime"]]
    paths = [p["path"] for p in parts]
    if git(root, "status", "--porcelain", "--", *paths):
        raise RuntimeError("commit %s first: the record names the commit that holds them" % " and ".join(paths))
    new["compiler"]["revision"] = git(root, "log", "-1", "--format=%H", "--", *paths)
    for part in parts:
        part["sha256"] = sha256_file(os.path.join(root, part["path"]))
    new["artifact"]["sha256"] = hashlib.sha256(image).hexdigest()
    new["artifact"]["size"] = len(image)
    cov = new["covered"]
    start, end, data = covered(image, syms, cov["symbol"])
    cov.update(start="%#x" % start, end="%#x" % end, length=len(data), bytes=data.hex(), sha256=hashlib.sha256(data).hexdigest())
    for fld in new["open_fields"]:
        if fld["kind"] == "data_address" and fld["offset"] + 4 <= len(data):
            fld["value"] = "%#x" % struct.unpack_from("<I", data, fld["offset"])
    return new


def repinned_theorem(text, rec, image, syms, nv):
    """THEOREM_TEST's text with the record's constants."""
    want, statement = theorem_values(rec, image, syms, nv)
    text = re.sub(r'(const string A871_BYTES = ")[^"]*(";)', lambda m: m.group(1) + rec["covered"]["bytes"] + m.group(2), text, count=1)
    values = iter(want)
    text = re.sub(r'p\.push\("(?:[^"\\]|\\.)*"\);', lambda m: 'p.push("%s");' % next(values).replace("\\", "\\\\"), text)
    return re.sub(r'(atm\(v\.ctx, ")(?:[^"\\]|\\.)*(" \+ A871_TREE \+ " 0\)"\))',
                  lambda m: m.group(1) + statement.replace("\\", "\\\\") + m.group(2), text, count=1)


def main():
    args = [a for a in sys.argv[1:] if a != "--write"]
    write = "--write" in sys.argv[1:]
    root, capstanc, tmp = args
    with open(os.path.join(root, RECORD)) as fh:
        rec = json.load(fh)
    with open(os.path.join(root, THEOREM_TEST)) as fh:
        ttext = fh.read()
    src = rec["source"]["path"]
    exe, image, syms = build(root, capstanc, src, tmp)
    if write:
        rec = pinned(root, rec, image, syms)
        errs = digests(root, rec) + check(root, rec, image, syms, None)
    else:
        errs = digests(root, rec) + check(root, rec, image, syms, None)
        nv, tree = source_tree(root, os.path.join(root, src), rec["covered"]["symbol"])
        errs += theorem_constants(ttext, rec, image, syms, nv, tree)
    if errs:
        for e in errs:
            print("artifact_evidence: " + e)
        if not write:
            print("artifact_evidence: if the compiler or the runtime was changed on purpose, pin the record again with --write (see the head of this file)")
        return 1
    mb, nv, tree = model_bytes(root, os.path.join(root, src), rec["covered"]["symbol"], tmp)
    errs += check(root, rec, image, syms, mb)
    if write:
        ttext = repinned_theorem(ttext, rec, image, syms, nv)
        errs += theorem_constants(ttext, rec, image, syms, nv, tree)
        if errs:
            for e in errs:
                print("artifact_evidence: not written: " + e)
            return 1
        with open(os.path.join(root, RECORD), "w") as fh:
            fh.write(json.dumps(rec, indent=2, ensure_ascii=False) + "\n")
        with open(os.path.join(root, THEOREM_TEST), "w") as fh:
            fh.write(ttext)
        print("artifact_evidence: pinned %s; now prove the theorem again: bin/capstan test %s" % (rec["artifact"]["sha256"][:16], THEOREM_TEST))
        return 0
    if platform.system() == "Linux" and platform.machine() == "x86_64":
        os.chmod(exe, 0o700)
        status = subprocess.run([exe], capture_output=True, timeout=60).returncode
        if status != rec["artifact"]["exit_status"]:
            errs.append("the artifact exits with status %d, not the recorded %d" % (status, rec["artifact"]["exit_status"]))
    # ... and a theorem about another artifact (one byte, one parameter) must be refused
    first = re.search(r'const string A871_BYTES = "([0-9a-f])', ttext)
    if first:
        flipped = "0" if first.group(1) != "0" else "1"
        if not theorem_constants(ttext[:first.start(1)] + flipped + ttext[first.end(1):], rec, image, syms, nv, tree):
            errs.append("a theorem test with a changed byte was not refused")
    # (the panic routine's address, the third plain-number parameter, off by one; found, not hard-coded, so a
    # re-pin that moves it keeps this check meaningful)
    pushes = list(re.finditer(r'p\.push\("(\d+)"\);', ttext))
    if len(pushes) < 3:
        errs.append("the theorem test's parameters were not found")
    else:
        m6 = pushes[2]
        changed = ttext[:m6.start(1)] + str(int(m6.group(1)) + 1) + ttext[m6.end(1):]
        if not theorem_constants(changed, rec, image, syms, nv, tree):
            errs.append("a theorem test with a changed parameter was not refused")
    # The check must be able to fail.
    start, _end, data = covered(image, syms, rec["covered"]["symbol"])
    fixed = min(i for i in range(len(data)) if mb[i] != "??")
    bad = bytearray(image)
    bad[start - BASE + fixed] ^= 0x01
    if not check(root, rec, bytes(bad), syms, mb):
        errs.append("a copy with covered byte %d changed was not refused" % fixed)
    # The same changed copy, with the record's whole-image digest updated to match it: the
    # byte-level and model checks must still refuse it.
    consistent = json.loads(json.dumps(rec))
    consistent["artifact"]["sha256"] = hashlib.sha256(bytes(bad)).hexdigest()
    if not check(root, consistent, bytes(bad), syms, mb):
        errs.append("a changed copy with a matching whole-image digest was not refused")
    # An open field's kind downgraded to a plain immediate must be refused.
    weak = json.loads(json.dumps(rec))
    for fld in weak["open_fields"]:
        if fld["kind"] != "immediate":
            raw, = struct.unpack_from("<I", data, fld["offset"])
            for key in ("target_symbol", "data_hex"):
                fld.pop(key, None)
            fld["kind"], fld["value"] = "immediate", "%#x" % raw
            break
    if not check(root, weak, image, syms, mb):
        errs.append("a record that downgrades an open field to an immediate was not refused")
    dup = json.loads(json.dumps(rec))
    dup["open_fields"].append(dict(dup["open_fields"][0]))
    if not check(root, dup, image, syms, mb):
        errs.append("a record listing an open field twice was not refused")
    for part in (rec["source"], rec["compiler"]["native_cap"], rec["compiler"]["runtime"]):
        kept, part["sha256"] = part["sha256"], "0" * 64
        if len(digests(root, rec)) != 1:
            errs.append("a changed %s was not refused" % part["path"])
        part["sha256"] = kept
    stale = json.loads(json.dumps(rec))
    stale["artifact"]["sha256"] = "0" * 64
    if not check(root, stale, image, syms, mb):
        errs.append("a record with a wrong artifact digest was not refused")
    if errs:
        for e in errs:
            print("artifact_evidence: " + e)
        return 1
    print("artifact_evidence: %s: %d covered bytes of %s match the record and the model (%d open, each resolved); "
          "a changed byte (with or without a matching digest), a downgraded or duplicated field, a changed source, compiler or runtime and a stale record are refused; "
          "the in-logic theorem's constants are this record's" % (rec["artifact"]["sha256"][:16], len(data), rec["covered"]["symbol"], len(rec["open_fields"]) * 4))
    return 0


if __name__ == "__main__":
    sys.exit(main())
