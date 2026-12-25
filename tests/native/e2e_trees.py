"""Runs the model compiler (lib/hol/e2e_model.cap) on function trees from tools/e2e_tree.cap.

The trees become string literals of a program written here, so to the model they are the program's
own text and not input that would have to be declared trusted.
"""
import os
import subprocess


def literal(text):
    if not all(32 <= ord(c) < 127 for c in text):
        raise RuntimeError("a tree holds a byte outside printable ASCII")
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def run_model(root, tmp, trees):
    """trees: (name, nv, tree) triples. Returns {name: the model's line for it}."""
    prog = os.path.join(tmp, "e2e_trees_main.cap")
    calls = ["    status = status | e2e_model(s, %s, %s, %s);" % tuple(literal(x) for x in t) for t in trees]
    with open(prog, "w", encoding="ascii") as fh:
        fh.write("int main() {\n    E2E s = e2e_setup();\n    int status = 0;\n" + "\n".join(calls) + "\n    return status;\n}\n")
    r = subprocess.run([os.path.join(root, "bin", "capstan"), "run", os.path.join(root, "lib", "hol", "e2e_model.cap"), prog],
                       capture_output=True, text=True)
    out = dict(line.split("\t", 1) for line in r.stdout.splitlines() if "\t" in line)
    if not out:
        raise RuntimeError("the model printed nothing: " + (r.stdout + r.stderr)[-600:])
    return out
