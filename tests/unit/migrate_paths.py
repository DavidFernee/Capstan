#!/usr/bin/env python3
"""tools/migrate/paths.py moves a call to the line before only where it runs exactly when that line
would (rv14 L1): a whole statement, a declaration's initialiser, or the value of an `if (let ...)`
that begins a statement. In an `else if`, a loop condition or an operand of `&&` or `||` the site
is listed and left as written, and `a[i]` is an argument only where `a` holds args() in the same
function.

  python3 -I tests/unit/migrate_paths.py ROOT
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(sys.argv[1])
SRC = '''int helper() {
    List<Tainted> b = args(4, 4096, 16384);
    return 0;
}
int main() {
    List<Tainted> a = args(4, 4096, 16384);
    if (let x = read_file(a[0], 100)) { println("x"); }
    if (a.len() > 1 && write_file(a[1], "y")) { println("w"); }
    if (false) { } else if (let z = read_file(a[2], 10)) { println("z"); }
    Tainted? q = read_file(a[3], 5);
    write_file(a[1], "s");
    while (let r = read_file(a[0], 1)) { break; }
    bool ok = true || write_file(a[1], "short");
    if (let u = read_file(b[0], 1)) { }
    return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "t.cap")
    open(p, "w").write(SRC)
    r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/migrate/paths.py"), "--write", p], capture_output=True, text=True)
    out = open(p).read()
    fails = []
    listed = {int(l.split(":")[1]) for l in r.stdout.splitlines() if l.startswith(("t.cap", "/", ".")) and ":" in l}
    for line in (8, 9, 12, 13, 14):
        if line not in listed:
            fails.append(f"line {line} not listed")
    for kept in ('if (a.len() > 1 && write_file(a[1], "y"))', 'else if (let z = read_file(a[2], 10))',
                 'while (let r = read_file(a[0], 1))', 'bool ok = true || write_file(a[1], "short");', 'read_file(b[0], 1)'):
        if kept not in out:
            fails.append(f"changed: {kept}")
    for made in ("if (let x = arg_file_0)", "Tainted? q = arg_file_3;", 'arg_wrote_1 = dir_write(arg_dir_1, arg_name_1, "s");'):
        if made not in out:
            fails.append(f"not rewritten: {made}")
    if 'write_file(a[1], "s");' in out:
        fails.append("the whole-statement write was left behind")
    if fails:
        print("migrate paths: " + "; ".join(fails))
        print(out)
        sys.exit(1)
    print("migrate paths: 3 calls moved where they run exactly when the line before does; 5 sites in conditions, short circuits, a loop and another function's args() listed and left as written")
