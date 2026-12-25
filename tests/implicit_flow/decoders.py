#!/usr/bin/env python3
"""An audited decoder gives what it reads with its label (IMPLICIT-FLOW-V0.1 I6).

A pinned decoder may take input apart byte by byte, so a function of one that gave a plain int, bool
or string made from a byte would hand every program a way to rebuild that byte unlabelled. This test
lists every exported function of a pinned decoder in a library that takes input and gives something
unlabelled: each must be in ALLOWED, with the reason it cannot be used that way.

Usage: decoders.py <repository root>
"""
import pathlib
import re
import sys

ALLOWED = {
    ("lib/shackle/seachest_port.cap", "shk_ecdsa_verify"): "the declared yes, no or error of a signature check",
    ("lib/shroud/geom.cap", "number_key"): "validate_ident()'s answer, a validator any program may call",
    ("lib/shroud/wayland_wire_registry.cap", "wayland_global_add"): "whether the table took the entry",
    ("lib/net/sealed.cap", "sealed_send"): "the host's status for the packet sent",
}
EXPORT = re.compile(r"^export ([\w<>? ]+?) (\w+(?:<[^({]*>)?)\(([^{]*?)\)\s*\{", re.M | re.S)
INPUT = re.compile(r"\b(Tainted|Bytes|ByteBuffer|ByteInt)\b")
PLAIN = re.compile(r"(?<!Tainted )\b(int|bool|string)\b")


def pinned(root):
    text = (root / "compiler" / "seachest_pin.cap").read_text(encoding="utf-8")
    return [p for p in re.findall(r'pins\.push\("[0-9a-f]{64} ([^"]+)"\);', text) if p.startswith("lib/")]


def unlabelled(text):
    """(name, result type) of each exported function that takes input and gives a plain result."""
    text = re.sub(r"//[^\n]*", "", text)
    return [(m[2], m[1]) for m in EXPORT.finditer(text) if INPUT.search(m[3]) and PLAIN.search(m[1])]


def main():
    root = pathlib.Path(sys.argv[1])
    paths, found, errors, exported = pinned(root), set(), [], 0
    for path in paths:
        text = (root / path).read_text(encoding="utf-8")
        exported += len(EXPORT.findall(text))
        for name, result in unlabelled(text):
            found.add((path, name))
            if (path, name) not in ALLOWED:
                errors.append("%s: %s() takes input and gives a plain %s; label it, or say in this test why it cannot rebuild a byte" % (path, name, result))
    for path, name in sorted(set(ALLOWED) - found):
        errors.append("%s: %s() is listed here but gives nothing unlabelled any more" % (path, name))
    # The test's own refusals.
    for wrong in ("export int f(Tainted t, int i) {\n", "export bool? f(\n    int a,\n    Tainted int c) {\n", "export List<int> f(Bytes b) {\n"):
        if not unlabelled(wrong):
            errors.append("this test does not see %r" % wrong)
    if errors or not paths or not exported:
        print("\n".join("FAIL " + e for e in errors) or "FAIL no pinned decoder found")
        return 1
    print("implicit flow: of %d functions exported by %d library decoders, only %d give a plain answer about input, each listed with its reason" % (exported, len(paths), len(found)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
