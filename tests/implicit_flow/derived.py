#!/usr/bin/env python3
"""What is computed from input may only be compared (decision 14b): every way out, and who is exempt.

tests/reject/derived_*.cap holds the routes a derived value may take inside a program. This test holds the ends:

1. Each kind of text, bytes and status that a builtin takes outside the program: refused when it is computed from
   a number that input gave, and accepted when it is that number itself, which shows that the program is right.
2. The exemption of the compiler's own tools (docs/SPEC.md, "Compilers"). An ordinary program that takes in the
   compiler's pinned modules prints no digest that they compute. An evaluator is refused by the production
   compiler, which also refuses --privileged-tests, and by the test compiler without that option.

Usage: derived.py <capstanc> <test capstanc> <repository root>
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

DERIVED = "error[CWE-916]: what is derived from input"
DIR = 'if (let d = host_start_directory("write,create")) { println(int_to_str(%s)); }'
NET = ('if (let t = host_%s(net_address("[::1]:80"), 10, 1, "loopback")) { if (let k = host_clock()) { '
       'NetDeadline w = net_deadline_after(k, 5); %s; println(int_to_str(%s)); } }')
# way out -> statements, with {} for a number: what input gave, or what is computed from it
SINKS = {
    "print": "print(int_to_str({}));",
    "println": "println(int_to_str({}));",
    "stdout_write": "if (let o = host_stdout()) { LogText l = escape_log(taint(int_to_str({}))); println(int_to_str(stdout_write(o, l))); }",
    "dir_write_log": DIR % 'dir_write_log(d, "a.log", int_to_str({}))',
    "dir_write_html": 'Html h = "<p>" + escape_html(taint(int_to_str({}))) + "</p>"; ' + DIR % 'dir_write_html(d, "a.html", h)',
    "dir_write_csv": "CsvText c = escape_csv(taint(int_to_str({}))); " + DIR % 'dir_write_csv(d, "a.csv", c)',
    "tcp_send": NET % ("tcp", "TcpStream c = tcp_connect(t, w)", "tcp_send(c, made({}), w)"),
    "udp_send": NET % ("udp", "UdpChannel c = udp_open(t)", "udp_send(c, made({}), w)"),
    "display_send": "if (let c = host_display()) { println(int_to_str(display_send(c, made({}), none, 100))); }",
    "exit": "exit({});",
    "main's answer": "return {};",
}
PROGRAM = """Bytes made(int n) { ByteBuffer b = byte_buffer(1); b.push(n); return b.freeze(); }
int main() {
    if (let line = read_line(16)) { if (let v = validate_int(line)) {
        %s
    } }
    return 0;
}
"""
# way to have the compiler's own SHA-256 -> a program
PINNED = {
    "text_sha256()": "int main() { if (let x = read_line(99)) { println(text_sha256(x)); } return 0; }\n",
    "text_hashes()": "int main() { if (let x = read_line(99)) { List<Tainted> xs = new List<Tainted>(); xs.push(x); "
                     "List<string> h = text_hashes(xs); println(h[0]); } return 0; }\n",
    "source_pins()": "int main() { if (let x = read_line(99)) { List<Tainted> xs = new List<Tainted>(); xs.push(x); "
                     "println(source_pins(text_hashes(xs))); } return 0; }\n",
}
FRONT = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
         "compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap"]
EVALUATOR = FRONT + ["verification/ccam_core.cap", "verification/ccam_calls.cap", "verification/ccam_lowering.cap", "tools/ccam_eval.cap"]


def main():
    compiler, testing, root = sys.argv[1], sys.argv[2], sys.argv[3]
    front = [os.path.join(root, f) for f in FRONT]
    evaluator = [os.path.join(root, f) for f in EVALUATOR]
    jobs = []   # what, command, source of the program or "", the refusal expected or ""
    for name, body in SINKS.items():
        jobs.append((name + ", what input gave", [compiler, "check"], PROGRAM % body.replace("{}", "v"), ""))
        jobs.append((name + ", what is computed from it", [compiler, "check"], PROGRAM % body.replace("{}", "v + 1"), DERIVED))
    for name, source in PINNED.items():
        jobs.append((name + " of the compiler in another program", [compiler, "check"] + front, source, DERIVED))
    jobs.append(("an evaluator, production compiler", [compiler, "check"] + evaluator, "", DERIVED))
    jobs.append(("an evaluator, production compiler with --privileged-tests", [compiler, "check", "--privileged-tests"] + evaluator, "", "--privileged-tests"))
    jobs.append(("an evaluator, test compiler", [testing, "check"] + evaluator, "", DERIVED))
    jobs.append(("an evaluator, test compiler with --privileged-tests", [testing, "check", "--privileged-tests"] + evaluator, "", ""))
    errors = []
    with tempfile.TemporaryDirectory() as work:
        def check(job):
            i, (_, command, source, _) = job
            path = []
            if source:
                path = [os.path.join(work, "d%d.cap" % i)]
                with open(path[0], "w", encoding="utf-8") as f:
                    f.write(source)
            p = subprocess.run(command + path, capture_output=True, text=True, errors="replace")
            return p.returncode, p.stdout + p.stderr
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(check, enumerate(jobs)))
    for (what, _, _, want), (code, said) in zip(jobs, results):
        if not want and code != 0:
            errors.append("%s: refused: %s" % (what, said[:400]))
        elif want and code == 0:
            errors.append("%s: accepted" % what)
        elif want and want not in said:
            errors.append("%s: refused for another reason: %s" % (what, said[:400]))
    if errors:
        print("\n".join("FAIL " + e for e in errors))
        return 1
    print("what is computed from input is refused at each of %d ways out, and what input gave is not; no other program has the exemption of the compiler's tools" % len(SINKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
