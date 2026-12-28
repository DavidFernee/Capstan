#!/usr/bin/env python3
"""Whether Anchor's list of Capstan's own functions (lib/anchor/known.cap) agrees with the compiler.

Each one is called with the types the list gives, and its answer is put where it can't fit, so that the
compiler names the type it really gives back.     known_test.py CAPSTAN
"""
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
# Names the compiler has that nobody should be offered.
LEFT_OUT = {
    "trust", "read_file", "write_file", "write_html_file", "write_log_file", "write_csv_file",
    "workspace_open", "workspace_read_file", "workspace_close", "host_directory",  # taken out of the language
    "unmark", "build_source_pins", "os_random_bytes", "json_text", "file_bytes", "tcp_receive", "udp_receive", "net_bytes",
    "dir_write_c", "dir_write_asm", "dir_write_cap", "dir_write_exec", "arg_write_c",
    "c_ident", "c_digits", "c_string",  # only for pinned files
    "Bytes", "ByteBuffer", "ByteInt",  # types
}
fail = []


def rows():
    text = (ROOT / "lib/anchor/known.cap").read_text(encoding="utf-8")
    for of, said, what in re.findall(r'^    know\(l, "", "(\w*)", "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)"\);$', text, re.M):
        yield of, said.replace('\\"', '"'), what


def split(inside):
    parts, deep, now = [], 0, ""
    for c in inside:
        deep += (c in "<(") - (c in ">)")
        if c == "," and deep == 0:
            parts.append(now.strip())
            now = ""
        else:
            now += c
    return parts + [now.strip()] if now.strip() else parts


# What to write where fixed words are wanted.
FIXED = {"rights": '"read"', "prefix": '"cv_a_"', "address": '"[::1]:443"', "reach": '"loopback"', "names": '"HOME"',
         "name": '"PATH_A"', "query": '"select 1"', "program": '"true"', "words": '"a"', "max": "9"}
built = re.search(r"List<string> builtin_names\(.*?\n}", (ROOT / "compiler/checker.cap").read_text(encoding="utf-8"), re.S).group(0)
names = {n for n in re.findall(r'push\("(\w+)"\)', built) if not n.startswith("seachest_")}
listed, want, lines = set(), {}, ["linear struct Once { int a; }"]
for of, said, what in rows():
    m = re.fullmatch(r"(.+?) (\w+)\((.*)\)", said)
    if not m or not what.endswith("."):
        fail.append(f"can't be read: {said}")
        continue
    gives, name, inside = m.groups()
    params, args = [], []
    if of:
        params.append(({"List": "List<int>", "Map": "Map<int>"}.get(of, of)) + " it")
    else:
        listed.add(name)
    FIXED["name"] = '"HOME"' if name == "env_get" else '"PATH_A"'
    for p in split(inside):
        p = p.replace("...", "")
        kind, word = p.rsplit(" ", 1)
        if kind.startswith("const "):
            args.append(FIXED[word])
        elif name == "path_join":
            args.append('"a"')
        elif kind == "Arg":
            args.append('"a"')
        elif name in ("dir_write", "dir_create") and word == "data":
            args.append('"a"')
        else:
            kind = re.sub(r"\bT\b", "int" if of or name != "host_close" else "MonotonicClock", kind)
            if name == "destroy":
                kind = "Once"
            params.append(f"{kind} {word}_")
            args.append(word + "_")
    call = f"{name}({', '.join(args)})"
    if of:
        call = "it." + call
    gives = re.sub(r"\bT\b", "int", gives)
    # Some may only be called in main or a test, so all are.
    lines.append(f"test \"{len(lines)}\" {{ " + " ".join(f"{p} = none;" for p in params) + (f" {call};" if gives == "void" else f" List<List<bool>> z = {call};") + " }")
    want[len(lines)] = (said, gives, call)
for n in sorted(names - listed - LEFT_OUT):
    fail.append(f"the compiler has {n}(), and Anchor neither offers it nor leaves it out on purpose")
for n in sorted(listed - names):
    fail.append(f"Anchor offers {n}(), and the compiler has no such function")

got = {n: [] for n in want}
with tempfile.TemporaryDirectory() as t:
    f = pathlib.Path(t) / "calls.cap"
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    run = subprocess.run([sys.argv[1], "check", "--net-ipv4", str(f)], capture_output=True, text=True)
    for n, said in re.findall(r"calls\.cap:(\d+):\d+: error(?:\[[\w-]+\])?: (.*)", run.stdout + run.stderr):
        got[int(n)].append(said)
for n, (said, gives, call) in want.items():
    # What the test sets up is refused as well (nothing can be none), and says nothing about the call.
    left = [g for g in got[n] if not re.search(r"in initialiser of '(it|\w+_)'", g)]
    if gives != "void":
        right = [g for g in left if "initialiser of 'z'" in g and ((g + ". ").split("found ")[-1].startswith(gives + ". ") or g.startswith(gives + " cannot be"))]
        if not right:
            fail.append(f"{said}: the compiler doesn't say it gives {gives}")
        left = [g for g in left if g not in right]
    for g in left:
        fail.append(f"{said}: {g}")
if len(want) < 120 or not all(got[n] for n in want if want[n][1] != "void"):
    fail.append("the calls weren't checked")
print("\n".join(fail) or f"{len(want)} functions and methods are as the compiler has them")
sys.exit(bool(fail))
