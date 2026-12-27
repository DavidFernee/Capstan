#!/usr/bin/env python3
"""What is computed from input may only be compared (decision 14b): every way out, and who is exempt.

tests/reject/derived_*.cap holds the routes a derived value may take inside a program. This test holds the ends:

1. Each kind of text, bytes and status that a builtin takes outside the program: refused when it is computed from
   a number that input gave, and accepted when it is that number itself, which shows that the program is right.
2. The exemption of the compiler's own tools (docs/SPEC.md, "Compilers"). An ordinary program that takes in the
   compiler's pinned modules prints no digest that they compute. An evaluator is refused by the production
   compiler, which also refuses --privileged-tests, and by the test compiler without that option.
3. The two libraries that compute with input for a program: the drawing library (lib/shroud), whose pictures may be
   saved and shown, and the counting type (lib/std/count.cap). What a program computes itself stays derived when it
   is drawn or counted, and neither library does a program's own sums for it to print.

Usage: derived.py <capstanc> <test capstanc> <repository root>
"""
import glob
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
COUNT = ["lib/std/count.cap"]
COLLECTIONS = ["lib/std/core.cap", "lib/std/collections.cap"]
SHROUD = ["lib/shroud/"]    # all of it
COUNTING = """void show(Count? c) { if (let v = c) { println(count_text(v)); } }
int main() {
    if (let line = read_line(16)) { if (let v = validate_int(line)) { if (let c = count_read(line, 0, 9999)) {
        %s
    } } }
    return 0;
}
"""
DRAWING = """void put(Directory d, Pixmap pm) { if (let n = validate_name("a.png")) { if (!png_write(d, n, pm)) { println("no"); } } }
int main() {
    if (let d = host_start_directory("read,write,create")) { if (let raw = dir_read(d, "a.ttf", 9000000)) { if (let f = font_load(raw)) {
        if (let line = read_line(16)) { if (let v = validate_int(line)) {
            Pixmap pm = new_pixmap(64, 64);
            Canvas cv = new_canvas(pm);
            %s
        } }
    } } }
    return 0;
}
"""
KEEPING = """int main() {
    if (let line = read_line(16)) { if (let v = validate_int(line)) {
        %s
    } }
    return 0;
}
"""
QUEUE = KEEPING % ("if (let q = coll_queue_new<int>(9)) { match (q.push(%s)) { case Pushed { } case Full { println(\"full\"); } } "
                   "if (let x = q.pop()) { println(int_to_str(x)); } }")
SET = KEEPING % ("if (let q = coll_set_new<int>(9)) { match (q.add(%s)) { case Added { } case Present { } case Full { println(\"full\"); } } "
                 "List<int> xs = q.items(); println(int_to_str(xs[0])); }")
SORTED = KEEPING % ("List<int> xs = new List<int>(); xs.push(%s); xs.push(3); coll_sort<int>(xs); "
                    "if (let once = coll_dedup_sorted<int>(xs)) { println(int_to_str(once[0])); }")
# what -> the library's files, the program, its statements, the refusal expected or ""
LIBRARIES = {
    "a Count that input gave, printed": (COUNT, COUNTING, "println(count_text(c));", ""),
    "two Counts added, printed": (COUNT, COUNTING, "show(count_add(c, c));", ""),
    "two Counts subtracted, printed": (COUNT, COUNTING, "show(count_take(c, count_zero()));", ""),
    "a number that input gave, counted": (COUNT, COUNTING, "show(count_of(v));", ""),
    "a Count with zeros in front": (COUNT, COUNTING, "if (let s = count_padded(c, 5)) { println(s); }", ""),
    "a product, counted": (COUNT, COUNTING, "show(count_of(v * 3));", DERIVED),
    "a remainder, counted": (COUNT, COUNTING, "show(count_of(v % 10));", DERIVED),
    "a letter, counted": (COUNT, COUNTING, "show(count_of(int_to_str(v).at(0)));", DERIVED),
    "letters, added as Counts": (COUNT, COUNTING, "Count sum = count_zero(); string s = int_to_str(v); for (int i = 0; i < s.len(); i += 1) { "
                                 "if (let one = count_of(s.at(i))) { if (let more = count_add(sum, one)) { sum = more; } } } println(count_text(sum));", DERIVED),
    "a digest, read as a Count": (COUNT, COUNTING, 'show(count_read(taint(hash(int_to_str(v))), 0, 9999));', DERIVED),
    "a Count's text, read again and multiplied": (COUNT, COUNTING, "if (let n = validate_int(taint(count_text(c)))) { println(int_to_str(n * 3)); }", DERIVED),
    "a digit of a Count's text": (COUNT, COUNTING, "println(int_to_str(count_text(c).at(0)));", DERIVED),
    "a Count's own number": (COUNT, COUNTING, "println(int_to_str(c.n));", "private"),
    "a Count made without the library": (COUNT, COUNTING, "println(count_text(new Count{n: v}));", "private"),
    "a number out of a queue": (COLLECTIONS, QUEUE, "v", ""),
    "a sum out of a queue": (COLLECTIONS, QUEUE, "v * 3", DERIVED),
    "a number out of a set": (COLLECTIONS, SET, "v", ""),
    "a sum out of a set": (COLLECTIONS, SET, "v * 3", DERIVED),
    "numbers sorted, each once": (COLLECTIONS, SORTED, "v", ""),
    "sums sorted, each once": (COLLECTIONS, SORTED, "v * 3", DERIVED),
    "typed text, drawn": (SHROUD, DRAWING, "draw_text(cv, f, fx(12), int_to_str(v), fx(2), fx(20), 0xFF000000); put(d, pm);", ""),
    "a place that input gave, drawn at": (SHROUD, DRAWING, "cv.fill_rect(rect_px(v, 0, 5, 5), solid(0xFF000000)); put(d, pm);", ""),
    "a digest, drawn": (SHROUD, DRAWING, "draw_text(cv, f, fx(12), hash(int_to_str(v)), fx(2), fx(20), 0xFF000000); put(d, pm);", DERIVED),
    "a sum, drawn as text": (SHROUD, DRAWING, "draw_text(cv, f, fx(12), int_to_str(v + 1), fx(2), fx(20), 0xFF000000); put(d, pm);", DERIVED),
    "a sum, drawn as a color": (SHROUD, DRAWING, "cv.fill_rect(rect_px(0, 0, 5, 5), solid(v * 3)); put(d, pm);", DERIVED),
    "letters read out of a text, drawn": (SHROUD, DRAWING, "List<Tainted int> cps = text_codepoints(int_to_str(v)); "
                                          "Tainted int _e = draw_glyphs(cv, f, fx(12), cps, 0, 1, fx(2), fx(20), 0xFF000000); put(d, pm);", DERIVED),
    "a sum that the drawing library does, printed": (SHROUD, DRAWING, "if (let r = checked_add(v, 13)) { println(escape_log(char_str(r))); }", DERIVED),
    "a sum in an event's place, printed": (SHROUD, DRAWING, "Event e = event_on_drawn(pointer_event(EV_POINTER_MOVE, v, 0, 0), new_pixmap(31, 1), 1, 1); "
                                           "println(escape_log(char_str(e.x)));", DERIVED),
    "a sum that the library puts in a list, printed": (SHROUD, DRAWING, "List<Tainted int> sum = new List<Tainted int>(); sum.push(v); bool _b = frame_text_budget_add(sum, 13); "
                                                       "println(escape_log(char_str(sum[0])));", DERIVED),
    "a sum in the library's record, printed": (SHROUD, DRAWING, "if (let r = checked_rect_offset(rect(v, 0, 1, 1), 13, 0)) { println(escape_log(char_str(r.x))); }", DERIVED),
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
    for name, (files, program, body, want) in LIBRARIES.items():
        library = []
        for f in files:
            library += sorted(glob.glob(os.path.join(root, f, "*.cap"))) if f.endswith("/") else [os.path.join(root, f)]
        jobs.append((name, [compiler, "check", "--stdlib", os.path.join(root, "lib", "std")] + library, program % body, want))
    # The library is known by its content: the same module, changed in one word, does a program's own sums.
    with open(os.path.join(root, COUNT[0]), encoding="utf-8") as f:
        changed = f.read().replace("a.n + b.n", "a.n * b.n")
    jobs.append(("a changed counting type", [compiler, "check"], changed + COUNTING % "show(count_add(c, c));", DERIVED))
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
    print("what is computed from input is refused at each of %d ways out, and what input gave is not; no other program has the exemption of the compiler's tools; %d uses of the drawing library and the counting type" % (len(SINKS), len(LIBRARIES) + 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
