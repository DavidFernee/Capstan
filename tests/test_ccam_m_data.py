#!/usr/bin/env python3
"""Structs, lists, maps, optionals, constants, enums, closures, bit operations and output in the CCAM
v0.2-M lowering (migration plan steps 2.4 to 2.11 and 2.14).

As tests/test_ccam_m_strings.py, whose driver and comparison this uses: the lowering
(verification/ccam_lowering_m.cap) is run through tools/ccam_m_eval.cap and compared with a build
of the same program (the C backend and its runtime): the same status, the same output and the same
run-time check message, byte for byte. Nothing is compared with a value written here.

1. PROGRAMS: written for one rule each (the order values are evaluated in, what a second name for
   a list or struct sees, every bounds check of a list at both of its edges, a list that shrinks
   while an element is assigned, a constant's initialiser that fails, private and exported types
   of several modules, closures of several modules).
2. Generated programs (fixed seed, CCAM_M_DATA_SEED to change it): lists of int, string, bool,
   structs and lists, with every list operation, optionals, enums and match; and of maps with
   keys set, removed and set again in rising, falling and mixed orders; and of output: text of
   random bytes printed whole, joined, interpolated and kept as LogText, with numbers, until the
   end, an exit or a failed check.
3. Negative controls: deliberately wrong lowerings, each of which must be told apart from the
   build on the programs of part 1.
4. What the lowering does not open yet is refused (status 3) with its step, never run.

Run: python3 -I tests/test_ccam_m_data.py (after make; CC as tests/run.sh sets it).
"""
import concurrent.futures
import importlib.util
import os
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ccam_m_strings", os.path.join(ROOT, "tests", "test_ccam_m_strings.py"))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
WORKERS = max(2, min(4, os.cpu_count() or 2))
GENERATED = 60
MAPS = 16
PRINTING = 40
LABELLED = 40
BINARY = 24

RESULT = "enum Result<T, E> { Ok(T value), Err(E error) }\n"
# Shared by the programs below: a trace of the order things happen in, and lists to fail on.
TRACE = """struct Trace { int n; }
int note(Trace t, int v) { t.n = (t.n * 7 + v) % 100003; return v; }
List<int> three() { List<int> l = new List<int>(); l.push(10); l.push(20); l.push(30); return l; }
int shrink(List<int> l) { l.clear(); return 5; }
"""


def main_of(body, before=""):
    return before + "int main() {\n" + body + "\n}\n"


def failing(statement):
    return main_of("    List<int> l = three();\n    int x = 1;\n    " + statement + "\n    return (x + l.len()) % 200;", TRACE)


# A policy with a parameter of every kind that a grant can hold; main asks it about (u, D(Y(4), true), 5, true, "x", u, l).
ROLES = """enum T { X, Y(int? n) }
enum S { A(int r), B(int s, string t), C, D(T q, bool? b) }
sensitive struct U { int id; List<int> l; }
policy P(U u, S s, int? n, bool b, string? t, U? v, List<int> l) { return u.id > 0 && b; }
protected(P) int f(Grant<P> g, U u, S s, int? n, bool b, string? t, U? v, List<int> l) { println("user " + int_to_str(u.id)); return u.id; }
protected(P) int one(Grant<P> g, S s) { return 5; }
protected(P) int only(Grant<P> g) { return 1; }
test "nobody" { assert_denied P(new U{id: 0, l: new List<int>()}, S.C, 1, false, none, none, new List<int>()); }
"""


def roles(call):
    return main_of("""    U u = new U{id: 3, l: new List<int>()};
    U w = new U{id: 3, l: new List<int>()};
    List<int> l = new List<int>();
    U? nobody = none;
    if (let g = authorize P(u, S.D(T.Y(4), true), 5, false, "x", u, l)) { return 99; }
    if (let g = authorize P(u, S.D(T.Y(4), true), 5, true, "x", u, l)) {
        int before = one(g, S.D(T.Y(4), true)) + only(g);
        return before * 10 + """ + call + """;
    }
    return 0;""", ROLES)


PROGRAMS = {
    "standard_output": """const string NAME = "a<" + "b\\\\\\"";
struct Page { JsonText body; StandardOutput? to; List<StandardOutput> all; }
JsonText item(int n) { JsonText j = "{\\"n\\": "; j += int_to_str(n); j = j + ", \\"s\\": \\"" + NAME + "\\"}"; return j; }
int main() {
    if (let out = host_stdout()) {
        Page p = new Page{body: "", to: none, all: new List<StandardOutput>()};
        p.to = out; p.all.push(out); println("first");
        print("no line end, ");
        int r = stdout_write(out, "fixed\\ttext\\n");
        p.body += item(3) + ", " + item(-7);
        r += stdout_write(p.all[0], p.body + "\\n");
        r += stdout_write(out, html"<p>{taint("<&>")}</p>");
        CsvText row = "x," + escape_csv(taint("=1,2")); r += stdout_write(out, row + "\\n");
        LogText line = escape_log(taint("a\\nb\\\\")); r += stdout_write(out, line);
        r += stdout_write(out, "{\\"k\\": \\"" + escape_json(taint("\\" \\t")) + "\\"}\\n");
        r += stdout_write(out, "[\\"" + escape_json(taint(char_str(255) + "/" + char_str(1))) + "\\", \\"" + escape_json("own") + "\\"]\\n");
        r += stdout_write(out, "");
        println(int_to_str(r));
        if (let again = host_stdout()) {
            host_close(out); host_close(out);
            println(int_to_str(stdout_write(out, "lost\\n")) + " " + int_to_str(stdout_write(again, "kept\\n")));
            println(int_to_str(stdout_write(p.all[0], row)));
        }
    }
    return 0;
}
""",
    "urls": """struct Link { Url to; Url? other; List<Url> all; }
void show(string label, Url? u) { if (let v = u) { println(escape_log(label) + ": " + escape_log(html"<a href=\\"{v}\\">x</a>")); } else { println(escape_log(label) + ": none"); } }
int main() {
    string long = "http://";
    while (long.len() < 2048) { long += "x"; }
    if (let u = url(long)) { println("2048"); }
    if (let u = url(long + "x")) { println("2049"); }
    List<Url> all = new List<Url>();
    if (let u = url(taint("https://a.example/?q=1&r=2#f"))) {
        Link k = new Link{to: u, other: none, all: all};
        k.other = k.to; k.all.push(u);
        Html<Phrasing> h = html"<a href=\\"{k.all[0]}\\">{taint("<go>")}</a>";
        println(escape_log(h)); show("same", k.other);
    }
    List<string> l = new List<string>();
    l.push(""); l.push("a b"); l.push("javascript:alert(1)"); l.push("JaVaScRiPt:x"); l.push("HTTPS://x"); l.push("MailTo:a@b"); l.push("httpx:/"); l.push("http"); l.push(":x");
    l.push("a/b:c"); l.push("?a:b"); l.push("#a:b"); l.push("//host/x"); l.push("a\\\\b"); l.push("a\\"b"); l.push("a'b"); l.push("a`b"); l.push("a<b"); l.push("a>b"); l.push("a" + char_str(127)); l.push("a" + char_str(128)); l.push("a\\n");
    l.push("a!~"); l.push("https"); l.push("httpshttps:x"); l.push("data:x"); l.push("mailtoo:x"); l.push("mailt:o"); l.push("http" + char_str(0) + ":x");
    for (int i = 0; i < l.len(); i += 1) { show(l[i], url(taint(l[i]))); show("own", url(l[i])); }
    return 0;
}
""",
    "demonstration_sinks": """int note(string s, int v) { println(s); return v; }
int main() {
    Tainted t = taint("x' OR 1=1 --\\n\\\\");
    sql_query("SELECT 1"); sql_query("SELECT * FROM t WHERE a = ? AND b = ?\\n", t, int_to_str(note("first", 3))); sql_query("a\\tb ?", "");
    run("ls"); run("head", "--lines=" + int_to_str(note("second", 0)), $"--bytes={note("third", 7)}", "-v");
    for (int i = 2; i > -5; i -= 1) { run("kill", "--pid=" + int_to_str(i)); }
    return 0;
}
""",
    "linear_values": main_of("""    Obj o = new Obj{count: 0, most: 0};
    Ref? none_yet = none;
    if (let r = none_yet) { put(r); return 1; }
    for (int i = 0; i < 5; i += 1) {
        match (try_get(o, i)) {
            case Ok(r) {
                if (r.count() > 1) { put(r); break; }
                Ref moved = pass(r);
                put(moved);
            }
            case Err(why) { println(why); }
        }
    }
    Pair p = new Pair{a: get(o), b: none, id: 4};
    p = swap(p, get(o));
    int seen = p.both() * 10 + p.a.count();
    Ref a = p.a;
    put(a);
    if (let b = p.b) { put(b); seen += 100; }
    destroy(p);
    return seen + o.count + o.most;""", """struct Obj { int count; int most; }
linear struct Ref { Obj obj; int count() { return self.obj.count; } }
linear struct Pair { Ref a; Ref? b; int id; int both() { return self.a.count() + self.a.obj.most + self.id; } }
enum Result<T, E> { Ok(T value), Err(E error) }
Ref get(Obj o) { o.count += 1; if (o.count > o.most) { o.most = o.count; } return new Ref{obj: o}; }
void put(Ref r) { r.obj.count -= 1; destroy(r); }
T pass<T>(T x) { T y = x; return y; }
Result<Ref, string> try_get(Obj o, int i) { if (i % 2 == 1) { return Result<Ref, string>.Err($"busy {i}"); } return Result.Ok(get(o)); }
Pair swap(Pair p, Ref with) { Ref old = p.a; p.a = with; if (let b = p.b) { put(b); } p.b = old; return p; }
"""),
    "binary": main_of("""    ByteBuffer b = byte_buffer(l_of(3).len());
    for (int i = 0; i < 21; i += 1) { b.push(i * 12); }
    Bytes all = b.freeze();
    b.append(all.slice(3, all.at(1)));
    b.append(b.freeze());
    b.set(b.len() - 1, 255);
    b.set(0, all.at(2));
    println($"{b.len()} {b.at(0)} {b.at(b.len() - 1)} {all.len()}");
    Bytes text = bytes("a\\0" + "é");
    if (text == bytes_of_text("a" + char_str(0) + "é")) { println("same"); }
    if (text != text.slice(0, 2)) { println("other"); }
    if (let t = text_of_bytes(text.slice(2, 4))) { println(escape_log(t) + escape_log(char_str(text.at(0)))); }
    if (let t = text_of_bytes(text)) { println("text"); }
    List<ByteInt> seen = new List<ByteInt>();
    for (int i = 0; i < all.len(); i += 5) { seen.push(all.at(i) ^ 85); }
    seen.sort();
    seen.push(-1);
    if (let none_of = bytes_of_list(seen)) { println("a byte"); }
    if (let last = seen.pop()) { println(int_to_str(last) + "," + int_to_str(sum(seen, l_of(9)))); }
    if (let some = bytes_of_list(seen)) { println(int_to_str(some.at(0)) + " " + int_to_str(some.len())); }
    if (let some = bytes_of_list(l_of(256))) { println(int_to_str(some.at(255))); }
    if (let some = bytes_of_list(l_of(257))) { println("too much"); }
    if (let some = bytes_of_list(l_of(0))) { println("empty " + int_to_str(some.len())); }
    return 0;""", """List<int> l_of(int n) { List<int> l = new List<int>(); for (int i = 0; i < n; i += 1) { l.push(i); } return l; }
ByteInt sum(List<ByteInt> l, List<int> table) {
    ByteInt s = 0;
    for (int i = 0; i < l.len(); i += 1) { s = s * 3 + table[l[i] % table.len()]; }
    return s;
}
"""),
    "binary_position_first": failing("ByteBuffer b = byte_buffer(9); b.push(1); b.set(\n        x, 300);"),
    "binary_byte": failing("ByteBuffer b = byte_buffer(9); b.push(1); b.set(x - 1, x - 2);"),
    "binary_push": failing("ByteBuffer b = byte_buffer(9); b.push(255); b.push(255 + x);"),
    "binary_capacity": failing("ByteBuffer b = byte_buffer((1 << 30) + x); b.push(1);"),
    "binary_reversed": failing("Bytes b = bytes(\"abcd\").slice(x + 2, x + 1); println(int_to_str(b.len()));"),
    "binary_part_of_a_part": failing("Bytes b = bytes(\"abcd\").slice(x, 3); println(int_to_str(b.at(1))); println(int_to_str(b.at(2)));"),
    "grant_every_kind": roles('f(g, u, S.D(T.Y(4), true), 5, true, "x", u, l)'),
    "grant_other_object": roles('f(g, w, S.D(T.Y(4), true), 5, true, "x", u, l)'),
    "grant_other_variant": roles('f(g, u, S.C, 5, true, "x", u, l)'),
    "grant_other_value_within": roles('f(g, u, S.D(T.Y(5), true), 5, true, "x", u, l)'),
    "grant_other_number": roles('f(g, u, S.D(T.Y(4), true), 6, true, "x", u, l)'),
    "grant_other_truth": roles('f(g, u, S.D(T.Y(4), true), 5, false, "x", u, l)'),
    "grant_other_text": roles('f(g, u, S.D(T.Y(4), true), 5, true, "y", u, l)'),
    "grant_missing_object": roles('f(g, u, S.D(T.Y(4), true), 5, true, "x", nobody, l)'),
    "grant_other_list": roles('f(g, u, S.D(T.Y(4), true), 5, true, "x", u, new List<int>())'),
    "grant_out_of_date": main_of("""    U u = new U{id: 1};
    if (let g = authorize P(u, "a")) {
        println(int_to_str(f(g, u)));
        u.id = 2;
        return f(g, u);
    }
    return 0;""", """struct U { int id; }
policy P(U u, string s) { return u.id == s.len(); }
protected(P) int f(Grant<P> g, U u) { return u.id; }
test "p" { assert_denied P(new U{id: 2}, ""); }
"""),
    "struct_literal_order": main_of("""    Trace t = new Trace{n: 1};
    Three a = new Three{c: note(t, 3), a: note(t, 1), b: note(t, 2)};
    return (t.n + a.a * 100 + a.b * 10 + a.c) % 251;""", TRACE + "struct Three { int a; int b; int c; }\n"),
    "payload_and_argument_order": main_of("""    Trace t = new Trace{n: 1};
    E e = E.Two(note(t, 4), note(t, 5));
    match (e) { case Two(a, b) { return (t.n + a * 10 + b + sub(note(t, 9), note(t, 2))) % 251; } case Never { return 1; } }""",
                                          TRACE + "enum E { Never, Two(int a, int b) }\nint sub(int a, int b) { return a - b; }\n"),
    "struct_names_share": main_of("""    P a = new P{x: 1, in: new Q{y: 2}};
    P b = a;
    b.x = 40;
    Q q = a.in;
    q.y += 3;
    b.in.y += 10;
    P c = new P{x: a.x, in: a.in};
    c.x += 1;
    c.in = new Q{y: 100};
    return a.x + a.in.y + c.x;""", "struct Q { int y; }\nstruct P { int x; Q in; }\n"),
    "assign_field_order": main_of("""    Trace t = new Trace{n: 2};
    P p = new P{x: 5};
    pick(t, p).x = note(t, 6);
    pick(t, p).x += bump(p);
    return (t.n + p.x) % 251;""", TRACE + """struct P { int x; }
P pick(Trace t, P p) { t.n += 3; return p; }
int bump(P p) { p.x = 90; return 1; }
"""),
    "assign_index_order": main_of("""    Trace t = new Trace{n: 2};
    List<int> l = three();
    l[note(t, 1)] = note(t, 6);
    int i = 2;
    l[i] += note(t, 3) + move(l);
    return (t.n + l[0] + l[1] * 3 + l[2] * 5) % 251;""", TRACE + "int move(List<int> l) { l[2] = 1000; return 1; }\n"),
    "fields_and_methods": main_of("""    Account a = new Account{name: "x", total: 0, open: true};
    for (int i = 0; i < 5; i += 1) { a.add(i * 3); }
    a.name += "yz";
    a.open = !a.open;
    if (a.open || a.shut()) { return a.total + a.name.len(); }
    return 0;""", """struct Account { private int total; string name; bool open;
    void add(int n) { self.total += n; }
    bool shut() { return !self.open; }
}
"""),
    "optionals": main_of("""    int r = first(new List<int>()) + first(three()) * 2;
    N tail = new N{v: 1, next: none, label: none, n: none, b: none};
    N head = new N{v: 2, next: tail, label: "ab", n: 7, b: false};
    N? at = head;
    bool more = true;
    while (more) {
        if (let one = at) {
            r += one.v;
            if (let s = one.label) { r += s.len(); } else if (let k = one.n) { r += k * 50; } else { r += 3; }
            if (let k = one.n) { r += k; }
            if (let b = one.b) { if (b) { r += 100; } else { r += 11; } }
            at = one.next;
        } else { more = false; }
    }
    head.n = none; tail.n = head.v; head.next = none; tail.label = "q";
    if (let k = head.n) { r += k * 90; }
    if (let k = tail.n) { r += k; }
    if (let s = pass("abc")) { r += s.len(); }
    if (let s = pass(none)) { r += 99; }
    return r % 251;""", TRACE + """struct N { int v; N? next; string? label; int? n; bool? b; }
int? head_of(List<int> l) { if (l.len() == 0) { return none; } return l[0]; }
int first(List<int> l) { if (let v = head_of(l)) { return v; } return 4; }
string? pass(string? s) { return s; }
"""),
    "list_growth": main_of("""    List<int> l = new List<int>();
    int sum = 0;
    for (int i = 0; i < 70; i += 1) { l.push(i); sum = (sum * 3 + l[l.len() - 1] + l[i / 2]) % 10007; }
    List<int> same = l;
    while (l.len() > 1) { if (let v = same.pop()) { sum = (sum * 3 + v) % 10007; } }
    same.push(5);
    return (sum + l.len() * 7 + l[1]) % 251;"""),
    "list_edit": main_of("""    List<string> l = new List<string>();
    l.insert(0, "c"); l.insert(0, "a"); l.insert(1, "b"); l.insert(3, "e"); l.insert(3, "d");
    for (int i = 0; i < 6; i += 1) { l.insert(l.len(), "f" + l[i]); }
    string out = join(l, "-");
    string a = l.remove_at(0);
    string b = l.remove_at(l.len() - 1);
    string c = l.remove_at(4);
    l[2] += "!"; l[0] = l[1];
    out += "|" + join(l, "") + "|" + a + b + c;
    l.clear();
    out += join(l, ",") + "#";
    l.push("z");
    out += join(l, ",");
    return digest(out);""", "int digest(string s) { int h = 7; for (int i = 0; i < s.len(); i += 1) { h = (h * 31 + s.at(i)) % 100003; } return h % 251; }\n"),
    "list_sort": main_of("""    int r = 0;
    for (int n = 0; n < 24; n += 1) {
        List<int> l = new List<int>();
        List<string> w = new List<string>();
        int x = n * 37 + 5;
        for (int i = 0; i < n; i += 1) {
            x = (x * 109 + 89) % 1009;
            l.push(x % 17 - 8);
            w.push("ab\\0ba\\xc3\\xa9b".slice(x % 4, x % 4 + x % 5));
        }
        l.sort(); w.sort();
        l.push(3);
        for (int i = 0; i < n; i += 1) { r = (r * 5 + l[i] + 8 + w[i].len()) % 100003; }
        r = (r + mix(join(w, "."))) % 100003;
    }
    return r % 251;""", "int mix(string s) { int h = 7; for (int i = 0; i < s.len(); i += 1) { h = (h * 31 + s.at(i)) % 100003; } return h; }\n").replace("\\xc3\\xa9", "é"),
    "list_kinds": main_of("""    List<bool> b = new List<bool>(3, true);
    b[1] = false; b.push(false); b.insert(0, false);
    bool gone = b.remove_at(4);
    int r = 0;
    for (int i = 0; i < b.len(); i += 1) { r = r * 2; if (b[i]) { r += 1; } }
    if (let last = b.pop()) { if (last && !gone) { r += 40; } }
    List<List<int>> g = new List<List<int>>(2, three());
    g[0][1] = 7; g.push(new List<int>()); g[2].push(g[1][1]);
    List<P> ps = new List<P>();
    ps.push(new P{x: 4}); ps.insert(0, new P{x: 9}); ps[1].x += g[2][0];
    P moved = ps.remove_at(0);
    ps[0] = moved; moved.x += 1;
    if (let p = ps.pop()) { r += p.x; }
    if (let p = ps.pop()) { r += 100; }
    return r + g[1].len() + ps.len();""", TRACE + "struct P { int x; }\n"),
    "read_empty": main_of("    List<string> l = new List<string>();\n    return l[0].len();"),
    "read_in_index": failing("x = l[l[0]];"),
    "read_negative": failing("x = l[x - 2];"),
    "read_length": failing("x = l[\n        3];"),
    "read_far": failing("x = l[-9223372036854775807 - 1];"),
    "read_last": failing("x = l[2];"),
    "receiver_before_index": failing("x = l[l.remove_at(0)] + l[1];"),
    "write_negative": failing("l[-1] = 4;"),
    "write_length": failing("l[3] = 4;"),
    "write_last": failing("l[2] = 4;"),
    "write_after_shrink": failing("l[1] = shrink(l);"),
    "write_value_first": failing("l[7] = l[8];"),
    "add_length": failing("l[3] += 4;"),
    "add_after_shrink": failing("l[1] += shrink(l);"),
    "remove_negative": failing("x = l.remove_at(-1);"),
    "remove_length": failing("x = l.remove_at(3);"),
    "insert_negative": failing("l.insert(-1, 4);"),
    "insert_past": failing("l.insert(4, 4);"),
    "insert_length": failing("l.insert(3, 4);"),
    "insert_value_first": failing("l.insert(2, shrink(l));"),
    "size_negative": failing("List<int> m = new List<int>(x - 2, 1); x = m.len();"),
    "size_limit": failing("List<bool> m = new List<bool>(17592186044417, true); x = m.len();"),
    "size_zero": failing("List<string> m = new List<string>(0, \"a\"); m.push(\"b\"); x = m[0].len();"),
    "constants": main_of("""    if (!ON || OFF) { return 1; }
    int r = LOW + TOTAL + NAME.len() * 3 + TABLE.len() + TABLE[4] + FIRST.x;
    if (let n = MAYBE) { r += n; }
    if (NAME + "!" == GREETING) { r += 60; }
    match (KIND) { case B { r += 5; } else { r += 9; } }
    return r % 251;""", """const string GREETING = "hi " + "you!";
const int LOW = -7; const int BASE = 5; const bool ON = true; const bool OFF = !ON; const string NAME = "hi you";
const int TOTAL = BASE * 2 + twice(BASE);
const List<int> TABLE = numbers(TOTAL);
struct P { int x; }
enum K { A, B }
const P FIRST = new P{x: TABLE[3]};
const int? MAYBE = 11;
const K KIND = K.B;
int twice(int x) { return x * BASE; }
List<int> numbers(int n) { List<int> l = new List<int>(); for (int i = 0; i < n; i += 1) { l.push(i * i); } return l; }
"""),
    "constant_fails": main_of("    return LATE + EARLY;", TRACE + "const int EARLY = 3;\nconst int LATE = three()\n    [EARLY];\n"),
    "enum_tags": main_of("""    List<C> l = new List<C>();
    l.push(C.Red); l.push(C.Green); l.push(C.Blue); l.push(C.Red);
    int r = 0;
    for (int i = 0; i < l.len(); i += 1) { for (int j = 0; j < l.len(); j += 1) {
        r = r * 2 % 10007;
        if (l[i] == l[j]) { r += 1; }
        if (l[i] != C.Green && next(l[j]) == l[i]) { r += 5; }
    } }
    return r % 251;""", "enum C { Red, Green, Blue }\nC next(C c) { match (c) { case Green { return C.Blue; } case Red { return C.Green; } case Blue { return C.Red; } } }\n"),
    "match_control": main_of("""    List<S> l = new List<S>();
    for (int i = 0; i < 12; i += 1) {
        if (i % 4 == 0) { l.push(S.Dot); } else if (i % 4 == 1) { l.push(S.Sq(i)); } else if (i % 4 == 2) { l.push(S.Named("n", none)); } else { l.push(S.Named("mm", l[i - 1])); }
    }
    int r = 0;
    for (int i = 0; i < l.len(); i += 1) {
        match (l[i]) {
            case Dot { while (r % 5 != 3) { r += 1; } if (i == 4) { continue; } r += 2; }
            case Sq(side) { side += 1; r += side; if (r > 5000) { break; } }
            case Named(name, inner) { r += name.len() * 7; if (let s = inner) { match (s) { case Named(n, m) { r += n.len(); } else { r += 50; } } } }
        }
        match (l[i]) { case Sq(side) { r += side * 3; } else { r += 1; } }
        r += i;
        if (i == 10) { break; }
    }
    return r % 251;""", "enum S { Dot, Sq(int side), Named(string name, S? inner) }\n"),
    "result_and_try": main_of("""    int r = 0;
    for (int i = 0; i < 20; i += 1) { match (eighth(i)) { case Ok(v) { r += v * 40; } case Err(e) { r += e.len(); } } }
    return r % 251;""", RESULT + """Result<int, string> half(int x) { if (x % 2 != 0) { return Result.Err("odd" + "er".slice(0, x % 3)); } return Result.Ok(x / 2); }
Result<int, string> eighth(int x) { int a = half(x)?; int b = half(a)?; return Result.Ok(half(b)? + 1); }
"""),
    "generics": main_of("""    Pair<int, string> p = new Pair<int, string>{a: 3, b: "four"};
    Pair<string, List<int>> q = new Pair<string, List<int>>{a: p.b, b: new List<int>(p.a, 6)};
    List<Pair<int, string>> l = new List<Pair<int, string>>(2, p);
    l[1].a += 5;
    return last(q.b) + last(l).a * 10 + q.a.len();""", """struct Pair<A, B> { A a; B b; }
T last<T>(List<T> l) { return l[l.len() - 1]; }
"""),
    "closures": main_of("""    int k = 7;
    P p = new P{x: 1};
    fn(int) -> int add = |int x| x + k;
    k = 100;
    List<fn(int) -> int> l = new List<fn(int) -> int>();
    fn(int) -> int twofold = |int x| x * 2;
    l.push(add); l.push(twofold);
    l.push(|int x| -> int { p.x += x; return p.x; });
    int r = 0;
    for (int i = 0; i < 6; i += 1) { fn(int) -> int f = l[i % 3]; r = (r * 3 + twice(f, i)) % 10007; }
    H h = new H{f: l[0]};
    fn(int) -> int g = h.f;
    return (r + g(1) + p.x) % 251;""", """struct P { int x; }
struct H { fn(int) -> int f; }
int twice(fn(int) -> int f, int x) { return f(f(x)); }
"""),
    "function_type_without_a_closure": main_of("    List<fn(int) -> int> l = new List<fn(int) -> int>();\n    if (l.len() > 0) { return call(l[0]); }\n    return 6;",
                                               "int call(fn(int) -> int f) { return f(1); }\n"),
    "bits": main_of("""    int r = 0;
    int x = 81985529216486895;
    for (int i = 0; i < 64; i += 1) {
        x = wrapping_add(wrapping_mul(x, 6364136223846793005), 1442695040888963407);
        int n = (x >>> 58) & 63;
        r = r ^ (x >> n) ^ wrapping_shl(~x, n) ^ (x >>> (63 - n));
        r = wrapping_sub(r, (x | r) & 0xFFFF);
        r = r ^ ((x >> 40) << (i % 40));
    }
    return (r >>> 56) ^ 3;"""),
    "shift_edges": main_of("""    int least = -9223372036854775807 - 1;
    if ((-1 << 63) != least || (least >> 63) != -1 || (least >>> 63) != 1 || (1 << 62) != 4611686018427387904) { return 1; }
    return (5 << 0) + (-3 >> 1) + 7;"""),
    "shift_overflow": failing("x = x\n        << 63;"),
    "shift_overflow_negative": failing("x = -3 << 62;"),
    "shift_left_count": failing("x = x << (l.len() + 61);"),
    "shift_right_count": failing("x = x >> -l.len();"),
    "shift_logical_count": failing("x = x >>> (64 * x);"),
    "shift_wrapping_count": failing("x = wrapping_shl(x, 64 * x);"),
    "map_order": main_of("""    Map<int> m = new Map<int>();
    m.set("b", 1); m.set("", 2); m.set("a", 3); m.set("b\\0", 4); m.set("é", 5); m.set("b", 6);
    int r = seen(m);
    if (!m.remove("b") || m.remove("b") || m.has("b")) { return 1; }
    m.set("b", 7); m.set("a", 8);
    r = (r * 31 + seen(m)) % 100003;
    if (!m.remove("") || !m.remove("b")) { return 2; }
    List<string> before = m.keys();
    m.set("z", 9); before.push("own");
    r = (r * 31 + seen(m) + before.len()) % 100003;
    for (int i = 0; i < before.len(); i += 1) { if (m.remove(before[i])) { r += 3; } }
    r = (r * 31 + seen(m)) % 100003;
    if (!m.remove("z")) { return 3; }
    r += m.keys().len();
    m.set("again", 10);
    return (r * 31 + seen(m)) % 251;""", """int seen(Map<int> m) {
    int h = 7;
    List<string> k = m.keys();
    for (int i = 0; i < k.len(); i += 1) {
        for (int j = 0; j < k[i].len(); j += 1) { h = (h * 31 + k[i].at(j)) % 100003; }
        if (let v = m.get(k[i])) { h = (h * 31 + v) % 100003; }
    }
    return h;
}
"""),
    "map_removal": main_of("""    string letters = "mfthcpwadgjnrvybeikloqsuxz";
    int r = 1;
    for (int gone = 0; gone < letters.len(); gone += 1) {
        Map<int> m = new Map<int>();
        for (int i = 0; i < letters.len(); i += 1) { m.set(letters.slice(i, i + 1), i); }
        for (int k = 0; k < 9; k += 1) {
            int i = (gone + k * 5) % letters.len();
            if (!m.remove(letters.slice(i, i + 1))) { return 1; }
            for (int j = 0; j < letters.len(); j += 1) { if (let v = m.get(letters.slice(j, j + 1))) { r = (r * 3 + v) % 10007; } else { r = (r * 5 + 1) % 10007; } }
        }
    }
    return r % 251;"""),
    "map_kinds": main_of("""    Trace t = new Trace{n: 1};
    Map<P> people = new Map<P>();
    people.set(name(t, 1), new P{x: note(t, 2), tags: new Map<bool>()});
    pick(t, people).set(name(t, 3), new P{x: note(t, 4), tags: new Map<bool>()});
    Map<P> same = people;
    if (let p = same.get("n3")) { p.x += 40; p.tags.set("q", true); p.tags.set("r", false); }
    int r = t.n;
    if (let p = people.get("n3")) { r += p.x; if (let q = p.tags.get("q")) { if (q) { r += 7; } } if (let q = p.tags.get("r")) { if (!q) { r += 11; } } }
    Map<List<string>> lists = new Map<List<string>>();
    lists.set("a", people.keys());
    if (let l = lists.get("a")) { l.push("more"); }
    if (let l = lists.get("a")) { r += l.len() * 13; }
    Map<string> text = new Map<string>(); text.set("k", "v" + "w");
    if (let s = text.get("k")) { r += s.len(); }
    if (let s = text.get("K")) { r += 100; }
    Map<E> kinds = new Map<E>(); kinds.set("e", E.B(5));
    if (let e = kinds.get("e")) { match (e) { case A { r += 1; } case B(n) { r += n; } } }
    List<Map<int>> scopes = new List<Map<int>>(); scopes.push(new Map<int>()); scopes[0].set("x", 21);
    if (let v = scopes[0].get("x")) { r += v; }
    return r % 251;""", TRACE + """struct P { int x; Map<bool> tags; }
enum E { A, B(int n) }
string name(Trace t, int k) { note(t, k); return "n0n1n2n3".slice(k * 2, k * 2 + 2); }
Map<P> pick(Trace t, Map<P> m) { t.n += 3; return m; }
"""),
    "output_text": main_of("""    string s = "a\\n" + char_str(27) + "\\\\é" + char_str(200);
    print(s); println(s); println(""); print("fixed\\t\\\\ \\0|" + SEP + s + SEP);
    println($"{s}{-7}{s.len() == 7}{!true}|");
    println(HEAD + " " + int_to_str(-9223372036854775807 - 1));
    say("h\\n", s); say(HEAD, "x"); say(HEAD + SEP, HEAD); flush();
    string t = $"<{s.len()}{true}{s}>" + int_to_str(0);
    println(t);
    return t.len();""", """const string SEP = " |\\n"; const string HEAD = "[" + SEP + "]";
void say(const string head, string s) { println(head + ": " + s + head); again("t\\t" + head, 2); }
void again(const string t, int n) { if (n > 0) { print(t); again(t, n - 1); } }
"""),
    "output_logtext": main_of("""    string s = "q" + char_str(13);
    LogText a = "one\\n"; a += s; a += " two\\n"; a = a + s + tag(3, s);
    println(a); println(escape_log(s) + "!"); println(escape_log(escape_log(s)));
    R r = new R{line: "f\\n", more: none}; r.line += s; r.more = "m\\n"; println(r.line);
    if (let m = r.more) { print(m); } r.more = escape_log(s) + "\\n"; if (let m = r.more) { print(m); }
    List<LogText> l = new List<LogText>(2, escape_log("z\\n")); l.push("p\\n"); l.insert(0, s); l[1] = "w\\n"; l[2] += s;
    for (int i = 0; i < l.len(); i += 1) { print(l[i]); }
    Map<LogText> m = new Map<LogText>(); m.set("k", "v\\n"); m.set("s", s); if (let v = m.get("k")) { print(v); } if (let v = m.get("s")) { print(v); }
    E e = E.L("e\\n"); match (e) { case L(t) { print(t); } case N { } }
    fn(int) -> LogText f = |int n| tag(n, s); println(f(4));
    return 0;""", """struct R { LogText line; LogText? more; }
enum E { L(LogText t), N }
LogText tag(int n, string s) { if (n == 4) { return "four\\n"; } return $"{n}/" + s; }
"""),
    "output_order": main_of("""    println($"{say(1)} {say(2)}" + int_to_str(say(3)));
    fn(int) -> int f = |int x| say(x) + 1;
    List<fn(int) -> int> l = new List<fn(int) -> int>(); l.push(f);
    print(int_to_str(run(l[0], 5)) + "\\n");
    if (say(6) > 9 && say(7) > 0) { println("never"); }
    return 3;""", """int say(int n) { print("say " + int_to_str(n) + "\\n"); return n; }
int run(fn(int) -> int f, int x) { return f(x) * 10; }
"""),
    "exit_in_a_call": main_of("    println(\"a\");\n    leave(new List<int>(4, 1));\n    println(\"b\");\n    return 1;",
                                "void leave(List<int> l) { for (int i = 0; i < l.len(); i += 1) { if (i == 2) { exit(i + 253); } } }\n"),
    "exit_above": failing("print(\"x\"); exit(x + 255);"),
    "exit_below": failing("print(\"x\"); exit(\n        x - 2);"),
    "char_above": failing("print(char_str(x + 254) + \"y\"); print(char_str(x + 255));"),
    "char_below": failing("print(char_str(x - 1)); print(char_str(x - 2));"),
    "assert_fails": failing("assert(x == 1); print(\"ok\\n\"); assert(\n        x == 2);"),
    "tree": main_of("""    T root = new T{key: 50, left: none, right: none};
    int x = 7;
    for (int i = 0; i < 40; i += 1) { x = (x * 109 + 89) % 101; add(root, x); }
    List<int> out = new List<int>();
    walk(root, out);
    int r = 0;
    for (int i = 0; i < out.len(); i += 1) { r = (r * 7 + out[i]) % 10007; }
    return (r + out.len()) % 251;""", """struct T { int key; T? left; T? right; }
void add(T t, int k) {
    if (k == t.key) { return; }
    if (k < t.key) { if (let l = t.left) { add(l, k); } else { t.left = new T{key: k, left: none, right: none}; } return; }
    if (let r = t.right) { add(r, k); } else { t.right = new T{key: k, left: none, right: none}; }
}
void walk(T t, List<int> out) { if (let l = t.left) { walk(l, out); } out.push(t.key); if (let r = t.right) { walk(r, out); } }
"""),
    # Input's labels (step 2.14): untrusted text, and the numbers and truth values computed from it.
    "labels_everywhere": """struct P { Tainted t; Tainted int n; Tainted? o; Tainted int? k; Tainted bool b; }
enum E { A(Tainted t, Tainted int n), B }
Tainted glue(Tainted a, string b) { return a + b + "|" + a; }
Tainted int size(Tainted t) { return t.len() * 2 - 1; }
void show(Tainted t) { println(escape_log(t)); }
int main() {
    Tainted t = taint("x\\ny"); Tainted u = taint("plain"); t += "!" + $"{size(t)}"; t += u;
    show($"{t} {t.len()} {t == "q"} {t != u}"); show(t);
    P p = new P{t: taint("lit"), n: 4, o: taint("some"), k: 9, b: true}; p.n += t.len(); p.t = glue(p.t, "z"); p.b = p.b && !(p.n < 3);
    show($"{p.t} {p.n} {p.b}");
    if (let o = p.o) { show(o); } p.o = none; if (let k = p.k) { show($"{k}"); } p.k = t.len(); if (let k = p.k) { show($"{k}"); }
    if (t.len() > 3) { println("long"); } else { println("short"); }
    List<Tainted> l = new List<Tainted>(); l.push(t); l.push(taint("a")); l.push(u); show(join(l, "; ")); show(join(new List<Tainted>(), "; "));
    List<Tainted int> ns = new List<Tainted int>(3, 7); ns.push(u.len()); ns[0] = 5; ns[1] += size(t); ns[2] -= 1;
    for (int i = 0; i < 4; i += 1) { print($"{ns[i]},"); }
    println($"{ns[2]}|{t.len()}|{t == u}|" + int_to_str(t.len()));
    List<Tainted bool> bs = new List<Tainted bool>(2, false); bs[1] = t.len() == 3; bs.push(true); println($"{bs[0]}{bs[1]}{bs[2]}{bs.len()}");
    Map<Tainted> m = new Map<Tainted>(); m.set("k", t); m.set("k", taint("v")); if (let v = m.get("k")) { show(v); }
    Map<Tainted int> mi = new Map<Tainted int>(); mi.set("a", 1); mi.set("b", t.len()); if (let v = mi.get("b")) { println($"{v}"); }
    E e = E.A(taint("p"), 3);
    match (e) { case A(x, n) { show($"{x}{-n}{~n}{n << 3}{n / 2}{n % 2}{wrapping_mul(n, 7)}"); } case B { } }
    Tainted bool b = false; b = t == u || b; println($"{b == true} {b != (u.len() == 5)}");
    return 0;
}
""",
    "decisions": """const string A = "yes";
const string AB = A + "/" + "no";
int main() {
    Tainted t = taint("yes");
    bool a = t == "yes"; bool b = A != t; bool c = t + "/no" == AB; bool d = $"{t}" == "y"; bool e = "ye" + "s" == t;
    println($"{a}{b}{c}{d}{e}");
    int n = 0; if (t == "a" + "b") { n = 1; } if (t != AB) { n += 2; }
    return n;
}
""",
    "a_line_for_each": """int main() {
    Tainted t = taint("abc");
    for (int i = 0; i < 3; i += 1) { if (t.len() == 3) { println("hello"); println(""); } else { println("other"); } }
    return 0;
}
""",
    "a_labelled_size": """int main() {
    Tainted t = taint("yes"); List<Tainted> l = new List<Tainted>(t.len(), t); l[1] = taint("no");
    println($"{l.len()} " + escape_log(join(l, " ")));
    List<Tainted int> e = new List<Tainted int>(t.len() - 3, 1); println($"{e.len()}");
    List<Tainted int> n = new List<Tainted int>(t.len() - 4, 1);
    return 0;
}
""",
    "a_labelled_byte": """int main() {
    Tainted t = taint("yes");
    print(escape_log(char_str(t.len() + 70) + char_str(t.len() + 7)));
    print(escape_log(char_str(0 - t.len())));
    return 0;
}
""",
    "types_named_as_labels": """struct log { int n; }
struct tainted { int n; }
int main() {
    List<LogText> a = new List<LogText>(); a.push("x"); List<log> b = new List<log>(); b.push(new log{n: 1});
    List<Tainted> c = new List<Tainted>(); c.push(taint("q")); List<tainted> d = new List<tainted>(); d.push(new tainted{n: 2});
    println($"{a.len()}{b[0].n}{c.len()}{d[0].n}");
    return 0;
}
""",
    "a_labelled_index": """int main() {
    Tainted t = taint("yes"); List<Tainted int> l = new List<Tainted int>(4, 6); l[t.len()] = 9;
    println($"{l[t.len()]}{l[t.len() - 1]}");
    println($"{l[t.len() + 1]}");
    return 0;
}
""",
}

# What an escaper changes or a validator refuses, and what each lets through.
PIECES = [b"a", b"Z_9", b" ", b"&", b"<", b">", b'"', b"'", b"\\", b"?", b"\t", b"\r", b"\f", b"\x00", b"\x1b", b"\x7f", b"\x80",
          b"\xc3\xa9", b"\xc3", b"\xe2\x80\xa8", b"\xe2\x80\xa9", b"\xe2\x80", b"\xed\xa0\x80", b"\xf0\x9f\x98\x80", b"\xf4\x90\x80\x80",
          b"=", b"+", b"-", b"@", b"\xef\xbc\x9d", b"\xef\xbc\xa0", b"\xef\xbc"]


def mixed(k):
    rng = random.Random(k)
    return b"".join(rng.choice(PIECES) for _ in range(rng.randint(2, 40)))


# Programs that read input (step 2.10), with the command lines and standard input each is run with.
READING = {
    "binary_input": ("""struct Kept { Bytes b; Tainted t; ByteInt? first; }
LogText show(Bytes b) {
    LogText out = "";
    for (int i = 0; i < b.len(); i += 1) { out += int_to_str(b.at(i)) + " "; }
    return out;
}
int main() {
    List<int> table = new List<int>();
    for (int i = 0; i < 7; i += 1) { table.push(i * i); }
    for (int line = 0; line < 9; line += 1) {
        if (let t = read_line(99)) { one(t, table); }
    }
    return 0;
}
void one(Tainted t, List<int> table) {
    Kept k = new Kept{b: bytes_of_text(t), t: t, first: none};
    if (k.b.len() > 0) { k.first = k.b.at(0); }
    if (let f = k.first) { println($"first {f} picks {table[f % 7]}"); }
    println($"{t.len()} picks {table[t.len() % 7]}");
    println(show(k.b));
    List<Tainted int> sizes = new List<Tainted int>(3, t.len());
    if (let n = bytes_of_list(sizes)) { println(show(n)); }
    List<ByteInt> back = new List<ByteInt>();
    for (int i = 0; i < k.b.len(); i += 1) { back.push(k.b.at(k.b.len() - 1 - i)); }
    if (let r = bytes_of_list(back)) {
        if (let u = text_of_bytes(r)) { println(escape_log(u)); } else { println("not text"); }
        if (r == k.b) { println("reads the same both ways"); }
    }
}
""", [([], b"abc\nabba\n\n\xc3\xa9\na\x00\n"), ([], b"\xff\xfe\n")]),
    "arguments": ("""Tainted text(Tainted t) { return t + "!"; }
int main() {
    List<Tainted> a = args(4, 10, 20);
    for (int i = 0; i < a.len(); i += 1) { println($"{i} {a[i].len()} " + escape_log(text(a[i]))); if (a[i] == "--stop") { println("stop"); break; } }
    return 0;
}
""", [((), b""), (("a", b"x\xff\ny", "", "\\\\"), b""), (("--stop", "b"), b""), (("1", "2", "3", "4", "5"), b""), (("12345678901",), b""),
      (("1234567890", "1234567890"), b""), (("1234567890", "1234567890", "1"), b""), (("1234567890", "123", "1234567", "1"), b"")]),
    "lines_and_bytes": ("""Tainted? next(int max) { return read_line(max); }
int main() {
    while (true) { if (let l = next(8)) { println("line " + escape_log(l)); if (l == "bytes") { break; } } else { println("end"); return 1; } }
    if (let b = read_bytes(5)) { println(escape_log(b)); } else { println("no bytes"); }
    if (let b = read_bytes(0)) { println($"{b.len()}"); }
    if (let b = read_bytes(500)) { println(escape_log(b)); }
    if (let _b = read_bytes(1)) { println("more"); } else { println("none"); }
    return 0;
}
""", [((), b""), ((), b"\n"), ((), b"ab"), ((), b"ab\n\nbytes\n\0\1\xffxyz\\?\"\n12"), ((), b"12345678\n123456789\n"), ((), b"bytes"),
      ((), b"bytes\n12345"), ((), b"bytes\n" + bytes(range(256)) * 3)]),
    "bounds": ("""int number(Tainted t) { if (t == "low") { return 0 - 1; } if (t == "over") { return (1 << 20) + 1; } if (t == "max") { return 1 << 20; } return 0; }
int main() {
    List<Tainted> a = args(3, 1 << 20, 1 << 24);
    if (a[0] == "line") { if (let l = read_line(number(a[1]))) { println(escape_log(l)); } }
    if (a[0] == "bytes") { if (let b = read_bytes(number(a[1]) * 1024)) { println(escape_log(b)); } }
    if (a[0] == "count") { println($"{args(number(a[1]), 5, 5).len()}"); }
    if (a[0] == "each") { println($"{args(3, number(a[1]), 5).len()}"); }
    if (a[0] == "total") { println($"{args(3, 5, number(a[1]) * 16).len()}"); }
    return 0;
}
""", [((what, n), b"ab") for what in ("line", "bytes", "count", "each", "total") for n in ("low", "over", "max", "none")]),
    "escapers": ("""int main() {
    if (let t = read_bytes(4096)) {
        println(escape_log(escape_html(t))); println(escape_log(escape_csv(t)));
        println(escape_log(escape_json(t))); println(escape_log(escape_c(t))); println(escape_log(t));
        println(escape_log(escape_csv(escape_json(t)) + ",x," + escape_csv(t)));
    }
    return 0;
}
""", [((), b"")] + [((), c) for c in (bytes(range(256)), b"  =1", b"  ", b"=", b"-1", b"\x0b1", b" @", b"\xef\xbc\x8b1")] + [((), mixed(k)) for k in range(12)]),
    "validators": ("""int main() {
    List<Tainted> a = args(3, 400, 1200);
    if (let id = validate_ident(a[0])) { println("name " + id); } else { println("no name"); }
    if (let n = validate_int(a[0])) { println($"number {n}"); } else { println("no number"); }
    if (let n = validate_range(a[0], -5, 5)) { println($"near {n}"); } else { println("not near"); }
    if (a.len() > 2) { if (let hi = validate_int(a[2])) { if (let lo = validate_int(a[1])) { if (let n = validate_range(a[0], lo, hi)) { return n; } } } }
    if (let n = validate_range(a[0], 0, a[0].len())) { println($"within its length {n}"); }
    return 100;
}
""", [((x,), b"") for x in ("a", "_9", "9a", "", "a-b", "x" * 255, "x" * 256, "0", "-0", "00", "+1", " 1", "1 ", "-", "5", "6", "-5", "-6",
                            "9223372036854775807", "9223372036854775808", "-9223372036854775808", "-9223372036854775809", "99999999999999999999")]
      + [(("7", "7", "9"), b""), (("7", "5", "7"), b""), (("7", "8", "9"), b""), (("7", "9", "5"), b"")]),
    "paths": (r"""const string DIR = "logs";
const RelPath FIXED = "a/b/é.txt";
const string DEEP = DIR + "/2026";
enum Where { At(RelPath path), Named(PathName name), Nowhere }
struct Entry { PathName name; RelPath? under; int size; }
string show(RelPath p) { return path_text(p); }
RelPath? some(bool yes) { if (yes) { return "x/y"; } return none; }
Where find(string s) {
    if (let n = validate_name(s)) { return Where.Named(n); }
    if (let p = validate_path(s)) { return Where.At(p); }
    return Where.Nowhere;
}
void tell(string s) {
    match (find(s)) {
        case At(p) { println("path " + path_text(p) + " name " + path_text(path_name(p))); }
        case Named(n) { println("name " + path_text(n) + " as path " + show(n)); }
        case Nowhere { println("refused"); }
    }
}
int main() {
    println(FIXED);
    println(show(DIR) + " " + show(DEEP) + " " + show("k" + "/" + DIR));
    println($"{path_join(DIR, "x" + "y", FIXED)} {path_name(FIXED)}");
    RelPath qw = "q/w.txt"; RelPath r = path_join(DEEP, path_name(qw));
    println(r); print(r); println("");
    PathName only = "one";
    RelPath wide = only;
    println(to_text(wide)); println(to_text(only));
    if (let u = path_parent(wide)) { println("no " + path_text(u)); } else { println("no parent"); }
    if (let u = path_parent(r)) { println(u); if (let v = path_parent(u)) { println(v); } }
    if (let s = some(true)) { println(s); }
    if (let s = some(false)) { println(s); } else { println("none"); }
    List<RelPath> l = new List<RelPath>(); l.push("a/b"); l.push(only); l.push(path_join("z", only));
    for (int i = 0; i < l.len(); i += 1) { println(l[i]); }
    Map<PathName> m = new Map<PathName>(); m.set("k", "v.txt");
    if (let v = m.get("k")) { println(v); }
    Entry e = new Entry{name: "f.c", under: "src", size: 3};
    if (let u = e.under) { println(path_join(u, e.name)); }
    e.under = none; e.name = "g.c"; println(e.name);
    bool same = r == "logs/2026/w.txt"; bool other = only != path_name(path_join("a", "one")); println($"{same} {other} {wide == only}");
    tell("a"); tell("a/b"); tell("../a"); tell(""); tell("/a"); tell("con"); tell("a//b"); tell("\\"); tell("cafe\\"); tell("é/x");
    List<Tainted> a = args(64, 5000, 100000);
    for (int i = 0; i < a.len(); i += 1) {
        if (let p = validate_path(a[i])) { println("ok " + path_text(p) + " | " + path_text(path_name(p))); if (let u = path_parent(p)) { println(u); } }
        else { println("bad"); }
        if (let n = validate_name(a[i])) { println(n); if (path_text(n) == "name") { println("is name"); } }
    }
    return 0;
}
""", [((), b""), (("name", "a/b/c", "../x", "a b", "a//b", "/a"), b""), (("\uff2e\uff35\uff2c", "\uac00", "x~1", "PROGRA\uff5e1", "e\u0301", "\u00e9/\u212b"), b""),
      ((b"\xff/a", b"a\n", "aux.c/b", "COM\u00b9", "x" * 255 + "/" + "y" * 255, "x" * 256), b""), (("a/" * 2047 + "ab", "a/" * 2048 + "b"), b"")]),
    "typed_text": ("""const string HEAD = "x,y";
struct Page { Html body; List<CsvText> rows; }
Html cell(Tainted t) { return "<td>" + escape_html(t) + "</td>"; }
CsvText row(CsvText first, int n) { return first + "," + int_to_str(n) + $",{n + 1},{n > 2}"; }
Html? maybe(Tainted bool b) { if (b) { return "<b>x</b>"; } return none; }
int main() {
    List<Tainted> a = args(8, 200, 800);
    Html page = "<table>";
    page = "<p>start</p>";
    List<CsvText> rows = new List<CsvText>();
    Map<Html> cells = new Map<Html>();
    int sum = 0;
    for (int i = 0; i < a.len(); i += 1) {
        page += "<p>" + escape_html(a[i]) + "</p>";
        cells.set("k" + int_to_str(i), $"<i>{escape_html(a[i])}</i>");
        println(escape_log(escape_json(a[i])));
        println(escape_log(escape_c(a[i])));
        if (let id = validate_ident(a[i])) { println("ident " + id + " " + int_to_str(id.len())); } else { println("no ident"); }
        if (let n = validate_int(a[i])) { println("int " + int_to_str(n)); sum = n % 7; } else { println("no int"); }
        if (let n = validate_range(a[i], -5, 5)) { println("range " + int_to_str(n)); } else { println("no range"); }
        if (let n = validate_range(a[i], 0, a[i].len())) { println("len range " + int_to_str(n)); }
    }
    if (a.len() > 1) { rows.push(row(escape_csv(a[0]), 7)); rows.push(row(escape_csv(a[1]), -7)); }
    Page p = new Page{body: page, rows: rows};
    println(escape_log(p.body));
    println(escape_log(p.rows[0])); println(escape_log(p.rows[1]));
    if (let c = cells.get("k0")) { println(escape_log(c)); }
    if (let m = maybe(a.len() > 1)) { println(escape_log(m)); } else { println("none"); }
    CsvText line = "h," + HEAD;
    line += "," + escape_csv("z");
    println(escape_log(line));
    println(escape_log(escape_html("<&>")));
    Html<Flow> t = html"<p class=\\"c\\">{a.len()}</p>";
    println(escape_log(t));
    return sum & 7;
}
""", [(("a<b", "42", "=1", "x'\"\\?", "-3", "id_9", b"\x01\xe2\x80\xa8"), b""), ((), b""), (("9",), b"")]),
    "a_filter": ("""// Reads until the end, and stops the program from a function that has every authority.
int seen(Map<Tainted int> m, Tainted l) {
    if (l == "quit") { exit(9); }
    println($"{l.len()}:" + escape_log(l)); m.set("lines", 1);
    return 1;
}
int main() {
    int n = 0; Map<Tainted int> m = new Map<Tainted int>();
    while (true) { if (let l = read_line(100)) { n += seen(m, l); } else { break; } }
    println($"{n} {m.keys().len()}");
    return 0;
}
""", [((), b""), ((), b"one\ntwo\r\n\xe2\x80\xae\nlast"), ((), b"a\nquit\nb\n")]),
}

# The environment, and secrets: name: (program, [(arguments, variables)]).
ENVIRONMENT = {
    "environment": ("""struct Keys { Secret main; Secret? spare; List<Secret> old; }
void show(Environment e, string label, Tainted? v) {
    if (let t = v) { println(label + " " + int_to_str(t.len()) + " [" + escape_log(t) + "]"); } else { println(label + " none"); }
}
bool right(Secret k, Tainted t) { return secret_eq(k, t); }
int main() {
    if (let e = host_env("A,B,C")) {
        show(e, "a", env_get(e, "A", 5)); show(e, "b", env_get(e, "B", 0)); show(e, "c", env_get(e, "C", 1048576));
        if (let k = secret_env("K", 64)) {
            Keys ks = new Keys{main: k, spare: none, old: new List<Secret>()};
            ks.spare = k; ks.old.push(k);
            string answer = "no";
            if (right(ks.main, taint("X=hunter2"))) { answer = "yes"; }
            println(answer + " " + to_text(secret_eq(ks.old[0], "x")) + to_text(secret_eq(ks.main, ks.old[0])));
        } else { println("no key"); }
        host_close(e);
    }
    return 0;
}
""", [
        ((), ("A=hello", "B=", "K=X=hunter2")), ((), ("A=hello",)), ((), ("A=hello!",)), ((), ("A=1", "B=1")),
        ((), ("A=1", "K=" + "s" * 64)), ((), ("A=1", "K=" + "s" * 65)),
    ]),
    "environments": ("""enum Got { Key(Secret k), Env(Environment e), Nothing }
Got pick(Environment e, Secret? k) { if (let s = k) { return Got.Key(s); } return Got.Env(e); }
int main() {
    List<Environment> all = new List<Environment>();
    Map<Secret> keys = new Map<Secret>();
    if (let e = host_env("A")) { all.push(e); }
    if (let e = host_env("B,A")) { all.push(e); }
    if (let k = secret_env("K", 8)) { keys.set("k", k); }
    if (let d = host_start_directory("read")) { List<Directory> ds = new List<Directory>(); ds.push(d); println(int_to_str(ds.len())); }
    for (int i = 0; i < all.len(); i += 1) {
        if (let t = env_get(all[i], "A", 9)) { println(int_to_str(i) + escape_log(t)); }
        match (pick(all[i], keys.get("k"))) {
            case Key(k) { println(to_text(secret_eq(k, "abc"))); }
            case Env(e) { if (let b = env_get(e, "B", 9)) { println("b" + escape_log(b)); } else { println("no b"); } }
            case Nothing { }
        }
        host_close(all[i]);
        host_close(all[i]);
    }
    int most = 1048577;
    if (let t = env_get(all[0], "A", most)) { println("late"); }
    return 0;
}
""", [((), ("A=x", "B=y", "K=abc")), ((), ("A=x", "K=abd")), ((), ("A=x", "B=y"))]),
    # The program that the C and native backends and stage 0 are compared on.
    "environment_agreement": (open(os.path.join(ROOT, "tests", "env", "env_ops.cap"), encoding="utf-8").read(), [
        (a, ("CAP_ENV_SETX=wrong", "CAP_ENV_SET=h\u00e9llo", "CAP_ENV_EMPTY=", "CAP_ENV_BIG=12345", "CAP_ENV_OTHER=other", "CAP_ENV_SECRET=X=hunter2"))
        for a in ((), ("big",), ("limit",), ("closed",), ("other",))
    ]),
}

# Programs of two files: main.cap imports other.cap. The driver takes no imports, so it is given both
# files, with the import (always line 1) taken out.
MODULES = {
    "linear": ("""import "other.cap";
enum Got { One(Out out, int k), Two(In a, In b), Nothing(string why) }
Got pick(Log g, int k) {
    if (k == 0) { return Got.Nothing("none"); }
    if (k == 1) { return Got.One(make(g, 5), 7); }
    return Got.Two(make_in(g, 1), make_in(g, 2));
}
int use(Log g, int k) {
    Out o = make(g, k);
    int n = o.mid.in.show(k) + o.mid.in.id + o.mid.both() + o.deep() + o.mid.in.with(make_in(g, 8));
    while (n > 100) {
        In? x = none;
        if (n % 2 == 0) { n -= 40; }
        if (let y = x) { end_in(y); }
        if (n > 5000) { end(o); return n; }
        In z = make_in(g, n);
        n = n / 2;
        if (n % 3 == 0) { end_in(z); continue; }
        end_in(z);
    }
    if (n < 50) { end(o); return n; }
    end(o);
    return -n;
}
int main() {
    Log g = new Log{text: ""};
    for (int k = 0; k < 4; k += 1) {
        match (pick(g, k)) {
            case One(o, k2) { g.text += int_to_str(k2 + o.id); end(o); }
            case Two(a, b) { end_in(b); g.text += int_to_str(a.id); end_in(a); }
            case Nothing(why) { g.text += why; }
        }
    }
    println(int_to_str(use(g, 2)) + " " + int_to_str(use(g, 5)));
    println(g.text);
    return 0;
}
""", """export struct Log { string text; }
export linear struct In { Log log; int id; int show(int k) { self.log.text += "s" + int_to_str(self.id * k); return self.id + k; } int with(In other) { int n = self.id * 10 + other.id; end_in(other); return n; } }
export linear struct Mid { In in; In? more; int id; int both() { return self.in.show(2) * self.in.id; } }
export linear struct Out { Mid mid; int id; int deep() { return self.mid.in.show(3) + self.mid.both() + self.mid.in.id; } }
export In make_in(Log g, int id) { g.text += "+"; return new In{log: g, id: id}; }
export void end_in(In i) { i.log.text += "-"; destroy(i); }
export Out make(Log g, int id) {
    if (id > 3) { return new Out{mid: new Mid{in: make_in(g, id), more: make_in(g, id + 1), id: id}, id: id}; }
    return new Out{mid: new Mid{in: make_in(g, id), more: none, id: id}, id: id};
}
export void end(Out o) {
    int before = o.mid.in.show(o.mid.in.id) + o.mid.in.with(make_in(o.mid.in.log, 9)) + o.mid.id;
    Mid m = o.mid;
    int n = m.in.id + before;
    In i = m.in;
    i.log.text += int_to_str(n);
    if (let s = m.more) { s.log.text += "m"; end_in(s); } else { i.log.text += "n"; }
    destroy(m);
    end_in(i);
    destroy(o);
}
"""),
    "policy": ("""import "other.cap";
int main() {
    Doc d = make(4);
    if (let g = authorize Owns(4, d)) { println("yes"); int n = open(g, 4, d); return n + open(g, 4, make(4)); }
    return 0;
}
""", """export sensitive struct Doc { int owner; string text; }
export Doc make(int o) { return new Doc{owner: o, text: "t"}; }
export policy Owns(int u, Doc d) { return u == d.owner; }
export protected(Owns) int open(Grant<Owns> g, int u, Doc d) { println(d.text); return d.owner; }
test "p" { assert_denied Owns(1, make(2)); }
"""),
    "exported_types": ("""import "other.cap";
int main() {
    Shape s = square(4);
    List<Shape> l = new List<Shape>(); l.push(s); l.push(Shape.Dot); l.push(Shape.Tagged(new Tag{n: 5}));
    Counter c = counter(3);
    c.add(2);
    return area(l) + LIMIT + SIZES[1] + c.value() + own(3);
}
struct Hidden { int n; }
const Hidden KEPT = new Hidden{n: 2};
int own(int k) { return KEPT.n * k; }
""", """export struct Tag { int n; }
export enum Shape { Dot, Sq(int side), Tagged(Tag tag) }
export const int LIMIT = 9;
const int SECOND = LIMIT + 1;
export const List<int> SIZES = sizes();
struct Hidden2 { int n; }
export struct Counter { private int n; void add(int k) { self.n += k; } int value() { return self.n; } }
export Counter counter(int n) { return new Counter{n: n}; }
export List<int> sizes() { List<Hidden2> l = new List<Hidden2>(); l.push(new Hidden2{n: LIMIT}); List<int> out = new List<int>(); out.push(l[0].n); out.push(SECOND); return out; }
export Shape square(int n) { return Shape.Sq(n); }
export int area(List<Shape> l) { int t = 0; for (int i = 0; i < l.len(); i += 1) { match (l[i]) { case Dot { t += 1; } case Sq(a) { t += a * a; } case Tagged(g) { t += g.n; } } } return t; }
"""),
    "closures": ("""import "other.cap";
int main() {
    int k = 4;
    fn(int) -> int near = |int x| x + k;
    fn(int) -> int far = times(k);
    return run(near, 5) + run(far, 6) + far(k);
}
""", """export int run(fn(int) -> int f, int x) { return f(x) * 2; }
export fn(int) -> int times(int n) { return |int x| x * n; }
"""),
    "failing_in_the_other": ("""import "other.cap";
int main() { return at(new List<int>(2, 3), 2); }
""", """// a line, so that the line differs
export int at(List<int> l, int i) { return l[i]; }
"""),
}

# Deliberately wrong lowerings: (name, text in the lowering, replacement).
MUTANTS = [
    ("a negative number in an argument of run()", "ccam_lower_m_const_i(l, 0), ccam_lower_m_diagnostic(l, e, CCAM_LOWER_M_MSG_RUN_NEGATIVE", "ccam_lower_m_const_i(l, -2), ccam_lower_m_diagnostic(l, e, CCAM_LOWER_M_MSG_RUN_NEGATIVE"),
    ("the first argument of run() and sql_query() for each", 'ccam_lower_m_encoded(l, "escape_log", CCAM_LOWER_M_LOG, parts[i])', 'ccam_lower_m_encoded(l, "escape_log", CCAM_LOWER_M_LOG, parts[0])'),
    ("a number in quotation marks in CsvText", "    if (to != CCAM_LOWER_M_CSV) {", "    if (to != \"\") {"),
    ("a buffer that keeps its bytes when it is frozen", '    ccam_lower_m_list_call(l, li, "clear", ccam_m_ints1(0), "");\n', ""),
    ("halves of binary data joined the wrong way round", '"bytes_concat", CCAM_LOWER_M_BINARY, left, right)', '"bytes_concat", CCAM_LOWER_M_BINARY, right, left)'),
    ("a number of 256 taken for a byte", "int most = ccam_lower_m_const_i(l, 255);", "int most = ccam_lower_m_const_i(l, 256);"),
    ("a buffer's position checked after the byte", """        ccam_lower_m_check_index(l, a[0], a[1], ccam_lower_m_diagnostic(l, e, CCAM_LOWER_M_MSG_BUFFER_AT, CCAM_LOWER_M_CWE_WRITE), false);
        ccam_lower_m_check_byte(l, value, not_byte);
""", """        ccam_lower_m_check_byte(l, value, not_byte);
        ccam_lower_m_check_index(l, a[0], a[1], ccam_lower_m_diagnostic(l, e, CCAM_LOWER_M_MSG_BUFFER_AT, CCAM_LOWER_M_CWE_WRITE), false);
"""),
    ("the escaper of JSON for that of C", "return ccam_lower_m_encoded(l, e.s, CCAM_LOWER_M_STRING,", "return ccam_lower_m_encoded(l, \"escape_json\", CCAM_LOWER_M_STRING,"),
    ("a list index check that admits the length",
     'ccam_lower_m_emit_check(l, ccam_lower_m_op(l, "lt_i", "bool", i, length), diag);\n    }',
     'ccam_lower_m_check_not_lt(l, length, i, diag);\n    }'),
    ("an element written before the list's length is checked again",
     '        ccam_lower_m_check_index(l, list, i, ccam_lower_m_diagnostic(l, st, CCAM_LOWER_M_MSG_LIST_INDEX, CCAM_LOWER_M_CWE_WRITE), false);\n', ''),
    ("a struct literal's values in the order they are written", "            args[at] = v;\n", "            args[i] = v;\n"),
    ("if-let with its branches swapped", "ccam_m_branch_none(v, absent, present));\n    ccam_lower_m_place(l, present);\n    int x",
     "ccam_m_branch_none(v, present, absent));\n    ccam_lower_m_place(l, present);\n    int x"),
    ("every enum value equal", "ccam_m_const_i(tag, i)", "ccam_m_const_i(tag, 0)"),
    ("a sort that ignores the last run",
     "ccam_lower_m_less(l, width, n), begin, done", "ccam_lower_m_less(l, ccam_lower_m_plus(l, width, width), n), begin, done"),
    ("a list that is copied when it is pushed to",
     "    int cap = ccam_lower_m_unary(l, \"array_len\", \"int\", items);\n", "    int cap = ccam_lower_m_const_i(l, 0);\n"),
    ("a shift count of 64 let through", "ccam_lower_m_const_i(l, 63), count, diag", "ccam_lower_m_const_i(l, 64), count, diag"),
    (">>> that copies the sign", 'if (e.s == ">>>") { op = "ushr_i"; }', 'if (e.s == ">>>") { op = "shr_i"; }'),
    ("a map entry that keeps its place when it is removed",
     "    ccam_lower_m_put(l, ccam_lower_m_some_entry(l, mt, before, first), CCAM_LOWER_M_ENTRY_AFTER, after);\n",
     "    ccam_lower_m_some_entry(l, mt, before, first);\n"),
    ("a key set again that leaves the old value", "    ccam_lower_m_put(l, t, CCAM_LOWER_M_ENTRY_VALUE, 2);\n", ""),
    ("a removal that loses the smaller side", "    ccam_lower_m_put(l, next, CCAM_LOWER_M_ENTRY_LEFT, smaller);\n", ""),
    ("clear() that keeps the length", "    ccam_lower_m_set_length(l, 0, zero);\n", ""),
    ("fixed text encoded as computed text is", "    if (e.k == N_STR) { return ccam_lower_m_fixed(l, e, to); }\n",
     "    if (e.k == N_STR) { return ccam_lower_m_encoded(l, ccam_lower_m_encoder(to), to, ccam_lower_m_expr(l, e)); }\n"),
    ("a function's fixed text given as another parameter's", "args.push(ccam_lower_m_typed(l, e.kids[i], CCAM_LOWER_M_LOG)); }", "args.push(ccam_lower_m_typed(l, e.kids[e.kids.len() - 1], CCAM_LOWER_M_LOG)); }"),
    ("println without its line feed", "ccam_lower_m_do(l, CCAM_LOWER_M_CAP_STDOUT, e.s, ccam_m_ints1(text));",
     'ccam_lower_m_do(l, CCAM_LOWER_M_CAP_STDOUT, "print", ccam_m_ints1(text));'),
    ("a truth value turned over when it is labelled", "    return ccam_lower_m_not(l, opposite);\n", "    return opposite;\n"),
    ("a number changed when it is labelled", '    if (to_binary || have == "int") {\n        int zero = ccam_lower_m_const_i(l, 0);', '    if (to_binary || have == "int") {\n        int zero = ccam_lower_m_const_i(l, 1);'),
    ("a decision that ignores !=", '    ccam_lower_m_emit(l, ccam_m_op3("bytes_eq", d, v[0], v[1]));\n    if (e.s == "!=") {', '    ccam_lower_m_emit(l, ccam_m_op3("bytes_eq", d, v[0], v[1]));\n    if (e.s == "") {'),
    ("a list of a labelled size with one element too few", "\n    int i = ccam_lower_m_move(l, ccam_lower_m_reg(l, \"int\"), zero);", "\n    int i = ccam_lower_m_move(l, ccam_lower_m_reg(l, \"int\"), ccam_lower_m_const_i(l, 1));"),
    ("an argument's length that is not taken from the total", "        ccam_lower_m_move(l, left, ccam_lower_m_minus(l, left, size));\n", ""),
    ("one argument too many let through", "ccam_lower_m_check_not_lt(l, bound[0], n, ccam_lower_m_diagnostic", "ccam_lower_m_check_not_lt(l, ccam_lower_m_const_i(l, 4096), n, ccam_lower_m_diagnostic"),
    ("a limit of a line that is not checked", "int max = CCAM_LOWER_M_INPUT_MAX;", "int max = CCAM_LOWER_M_BYTES_MAX;"),
    ("a grant for another object reported as another value", "if (of.k == TY_STRUCT) { message = CCAM_LOWER_M_MSG_GRANT_ROLE; }", ""),
    ("a grant whose first value is not compared", "        for (int k = 1; k < f.n; k += 1) {\n            // Its second form", "        for (int k = 2; k < f.n; k += 1) {\n            // Its second form"),
    ("a linear value whose end is left out", '            if (v >= 0) { ccam_lower_m_emit(l, ccam_m_op1("destroy", v)); }\n', ""),
    ("a receiver that is taken and not borrowed", "        made.borrowed = borrowed;\n", ""),
    ("a field that is lent and not put back", "    ccam_lower_m_give_back(l, back);\n    return dst;\n", "    return dst;\n"),
    ("a variable longer than its bound let through", "    ccam_lower_m_check_not_lt(l, max, size, ccam_lower_m_diagnostic(l, e, long,", "    ccam_lower_m_check_not_lt(l, size, size, ccam_lower_m_diagnostic(l, e, long,"),
    ("a secret compared with itself", 'ccam_m_op3("secret_eq", same, secret, with)', 'ccam_m_op3("secret_eq", same, secret, secret)'),
    ("true and false swapped", "ccam_m_branch(b, yes, no)", "ccam_m_branch(b, no, yes)"),
    ("a status and a character of 256 let through", "ccam_lower_m_check_upto(l, v, 255, diag);", "ccam_lower_m_check_upto(l, v, 256, diag);"),
]

# (name, program, what the driver says, after "ccam: unsupported: ").
REFUSED = [
    ("a lockable struct", "lockable struct L { int n; }\nint main() { return 0; }\n", "gated: lockable structs (concurrency)"),
    ("input compared with a constant parameter", 'bool is(Tainted t, const string s) { return t == s; }\nint main() { if (is(taint("a"), "a")) { return 1; } return 0; }\n', "gated: input compared with a constant parameter"),
    ("fixed text for a protected function", """struct U { int id; }
policy P(U u, string s) { return u.id == s.len(); }
protected(P) int f(Grant<P> g, U u, const string s) { return u.id; }
test "p" { assert_denied P(new U{id: 2}, ""); }
int main() { U u = new U{id: 1}; if (let g = authorize P(u, "a")) { return f(g, u, "a"); } return 0; }
""", "gated: a const string parameter of a protected function"),
]


class Gen:
    """Random programs over lists of each kind of element, optionals, a struct and an enum. An
    index is mostly in range (a number modulo the length, or 0 for an empty list, which fails)."""

    def __init__(self, rng):
        self.rng = rng
        self.lines = []
        self.lists = {"int": [], "string": [], "bool": [], "P": [], "E": []}
        self.n = 0

    def value(self, kind):
        r = self.rng
        if kind == "int":
            ints = self.lists["int"]
            if ints and r.random() < 0.3:
                return "tail(%s, %d)" % (r.choice(ints), r.randint(-9, 9))
            return "(%d)" % r.randint(-50, 50)
        if kind == "string":
            return '"%s"' % "".join(r.choice("abcz") for _ in range(r.randint(0, 4)))
        if kind == "bool":
            return r.choice(["true", "false", "r % 2 == 0"])
        if kind == "P":
            return "new P{%s}" % ", ".join(r.sample(["x: " + self.value("int"), "s: " + self.value("string"),
                                                     "o: " + r.choice(["none", "3", "r"])], 3))
        return r.choice(["E.A", "E.B(%s)" % self.value("int"), "E.C(%s, %s)" % (self.value("string"), r.choice(["none", self.value("P")]))])

    def index(self, name, extra=0):
        if self.rng.random() < 0.03:
            return self.rng.choice(["-1", "%s.len() + %d" % (name, extra), "%s.len() + 3" % name])
        return "at(%d, %s.len() + %d)" % (self.rng.randint(0, 99), name, extra)

    def read(self, kind, e):
        return {"int": "r = mix(r, %s);", "string": "r = mix(r, text(%s));", "bool": "if (%s) { r = mix(r, 1); }",
                "P": "r = mix(r, point(%s));", "E": "r = mix(r, kind(%s));"}[kind] % e

    def statement(self, depth):
        r = self.rng
        kind = r.choice(sorted(self.lists))
        if not self.lists[kind] or r.random() < 0.08:
            self.n += 1
            name = "l%d" % self.n
            make = r.choice(["new List<%s>()" % kind, "new List<%s>(%d, %s)" % (kind, r.randint(1, 9), self.value(kind))])
            self.lines.append("List<%s> %s = %s;" % (kind, name, make))
            if depth == 0:
                self.lists[kind].append(name)
            return
        name = r.choice(self.lists[kind])
        k = r.random()
        if k < 0.25:
            self.lines.append("%s.push(%s);" % (name, self.value(kind)))
        elif k < 0.33:
            self.lines.append("%s.insert(%s, %s);" % (name, self.index(name, 1), self.value(kind)))
        elif k < 0.43:
            self.lines.append("if (%s.len() > 0) { %s }" % (name, self.read(kind, "%s.remove_at(%s)" % (name, self.index(name)))))
        elif k < 0.52:
            self.lines.append("if (let v = %s.pop()) { %s } else { r = mix(r, 77); }" % (name, self.read(kind, "v")))
        elif k < 0.70:
            self.lines.append("if (%s.len() > 0) { %s }" % (name, self.read(kind, "%s[%s]" % (name, self.index(name)))))
        elif k < 0.80:
            if kind in ("int", "string") and r.random() < 0.5:
                self.lines.append("if (%s.len() > 0) { int j = %s; %s[j] += %s; }" % (name, self.index(name), name, self.value(kind)))
            else:
                self.lines.append("if (%s.len() > 0) { %s[%s] = %s; }" % (name, name, self.index(name), self.value(kind)))
        elif k < 0.84 and kind in ("int", "string"):
            self.lines.append("%s.sort();" % name)
        elif k < 0.86:
            self.lines.append("%s.clear();" % name)
        elif k < 0.92 and depth < 2:
            self.lines.append("for (int i%d = 0; i%d < %d; i%d += 1) {" % (len(self.lines), len(self.lines), r.randint(1, 6), len(self.lines)))
            for _ in range(r.randint(1, 3)):
                self.statement(depth + 1)
            self.lines.append("}")
        elif kind == "P":
            i = self.index(name)
            self.lines.append("if (%s.len() > 0) { P p = %s[%s]; p.x = r %% 50; p.o = %s; p.s += \"y\"; }" % (name, name, i, r.choice(["none", "p.x", "8"])))
        elif kind == "string":
            self.lines.append("r = mix(r, text(join(%s, %s)));" % (name, self.value("string")))
        else:
            self.lines.append("r = mix(r, %s.len());" % name)

    def program(self):
        for _ in range(self.rng.randint(15, 40)):
            self.statement(0)
        for kind in sorted(self.lists):
            for name in self.lists[kind]:
                self.lines.append("for (int i = 0; i < %s.len(); i += 1) { %s }" % (name, self.read(kind, name + "[i]")))
        return """struct P { int x; string s; int? o; }
enum E { A, B(int n), C(string s, P? p) }
int mix(int r, int v) { return ((r * 31 + v) % 100003 + 100003) % 100003; }
int at(int k, int n) { if (n <= 0) { return 0; } return k % n; }
int tail(List<int> l, int other) { if (l.len() == 0) { return other; } return l[l.len() - 1] % 1000; }
int text(string s) { int h = s.len(); for (int i = 0; i < s.len(); i += 1) { h = mix(h, s.at(i)); } return h; }
int point(P p) { int h = mix(p.x, text(p.s)); if (let o = p.o) { h = mix(h, o); } return h; }
int kind(E e) { match (e) { case A { return 1; } case B(n) { return n * 3; } case C(s, p) { if (let q = p) { return mix(text(s), point(q)); } return text(s); } } }
int main() {
    int r = 1;
    """ + "\n    ".join(self.lines) + "\n    return r % 251;\n}\n"


def map_program(rng):
    """A random program over two maps: keys in a random, rising or falling order, some of them
    removed and set again, and every answer and the order of keys() in its status."""
    lines = []
    count = rng.choice([12, 60, 300])
    for name in ("a", "b"):
        order = rng.choice(["i", "%d - i" % count, "(i * %d + %d) %% %d" % (rng.randrange(1, 999, 2), rng.randint(0, 99), rng.choice([count, 2 * count]))])
        lines.append("for (int i = 0; i < %d; i += 1) { int k = %s; %s.set(key(k), i * %d); }" % (count, order, name, rng.randint(1, 99)))
    for _ in range(rng.randint(3, 9)):
        name = rng.choice("ab")
        k = "(i * %d + %d) %% %d" % (rng.randint(1, 999), rng.randint(0, 99), rng.choice([count, 2 * count]))
        what = rng.choice(["if (%s.remove(key(k))) { r = mix(r, k); }", "%s.set(key(k), r);", "if (%s.has(key(k))) { r = mix(r, i); }",
                           "if (let v = %s.get(key(k))) { r = mix(r, v); } else { r = mix(r, 5); }"]) % name
        lines.append("for (int i = 0; i < %d; i += 1) { int k = %s; %s }" % (rng.randint(1, count), k, what))
        lines.append("r = all(r, %s);" % name)
    return """int mix(int r, int v) { return ((r * 31 + v) % 100003 + 100003) % 100003; }
string key(int k) { string d = "0a1b2c3d4e"; return d.slice(k % 7, k % 10) + d.slice(k / 10 % 10, k / 10 % 10 + 1) + d.slice(k / 100 % 10, k / 100 % 10 + 1); }
int all(int r, Map<int> m) {
    List<string> k = m.keys();
    for (int i = 0; i < k.len(); i += 1) { r = mix(r, k[i].at(k[i].len() - 1) + k[i].len()); if (let v = m.get(k[i])) { r = mix(r, v); } }
    return r;
}
int main() {
    int r = 1;
    Map<int> a = new Map<int>(); Map<int> b = new Map<int>();
    """ + "\n    ".join(lines) + "\n    return all(all(r, a), b) % 251;\n}\n"


def printing_program(rng):
    """A random program that prints. Text comes from any bytes: fixed text is written with the escapes
    a literal has, and computed text is joined from char_str() of bytes chosen to meet escape_log's
    rules (controls, a backslash, parts of UTF-8 characters, marks that turn or break a line)."""
    pieces = [b"\n", b"\r", b"\x1b[1m", b"\\", b"\\x41", b"\0", b"\x7f", b"\xc3\xa9", b"\xc3", b"\xa9", b"\xe2\x80\xae", b"\xe2\x80",
              b"\xe2\x80\xa8", b"\xf0\x9f\x98\x80", b"\xf0\x9f", b"\xc2\x85", b"\xef\xbb\xbf", b"\xff", b"a", b" ", b'"', b"{}", b"%s"]

    def fixed():
        return S.literal(rng)[0]

    def computed():
        b = b"".join(rng.choice(pieces) for _ in range(rng.randint(1, 4)))
        return "(" + " + ".join("char_str(%d)" % c for c in b) + ")"

    def number():
        return rng.choice(["i", "i * -7", "s.len()", "(%s)" % S.int_text(rng.choice([0, -1, 2**63 - 1, -(2**63), rng.randint(-999, 999)]))])

    def part():
        return rng.choice([fixed, computed, lambda: "s", lambda: "t", lambda: "FIXED", lambda: "head", lambda: "log",
                           lambda: "int_to_str(%s)" % number(), lambda: '$"{%s}={%s}|{s}"' % (number(), rng.choice(["i > 1", "s == t"]))])()

    def text(log=True):
        parts = [part() for _ in range(rng.randint(1, 4))]
        return " + ".join(x for x in parts if log or x != "log") or fixed()

    lines = []
    for _ in range(rng.randint(5, 14)):
        k = rng.random()
        if k < 0.45:
            lines.append("%s(%s);" % (rng.choice(["print", "println"]), text()))
        elif k < 0.55:
            lines.append("log %s %s;" % (rng.choice(["=", "+="]), rng.choice([text(), fixed()])))
        elif k < 0.65:
            lines.append("logs.push(%s); print(logs[logs.len() - 1]);" % text())
        elif k < 0.75:
            lines.append("%s = %s;" % (rng.choice("st"), text(False)))
        elif k < 0.85:
            lines.append("if (i %% 2 == %d) { println(%s); } else { print(%s); }" % (rng.randint(0, 1), text(), text()))
        elif k < 0.93:
            lines.append("if (i < 2) { show(%s, i + 1, %s); }" % (rng.choice([fixed(), "head", "FIXED", "head + " + fixed()]), text(False)))
        else:
            lines.append(rng.choice(["flush();", "if (i == 2) { exit(%d); }" % rng.choice([0, 9, 255, 256]),
                                     "assert(i < %d);" % rng.randint(1, 4), "print(char_str(i * 100 + %d));" % rng.randint(0, 99)]))
    return """const string FIXED = "fi" + %s;
void show(const string head, int i, string s) {
    string t = s + "t";
    LogText log = "";
    List<LogText> logs = new List<LogText>();
    %s
}
int main() { show(%s, 0, %s); return 0; }
""" % (fixed(), "\n    ".join(lines), fixed(), computed())


def binary_program(rng):
    """A random program over two buffers, two values of Bytes and a number read out of them. A position or a
    value is mostly in range; one that is not ends the program at its check."""
    def position(of, end=0):
        if rng.random() < 0.02:
            return rng.choice(["-1", of + ".len() + 1", "n - 100000"])
        return "at(%s, %s.len() + %d)" % (rng.choice(["n", str(rng.randint(0, 99))]), of, end)

    def value():
        if rng.random() < 0.02:
            return rng.choice(["256", "-1", "n + 256"])
        return rng.choice(["n & 255", str(rng.randint(0, 255)), "(n * 7 + %d) %% 256" % rng.randint(0, 99)])

    lines = []
    for _ in range(rng.randint(25, 60)):
        a, b, c, d = rng.choice("xy"), rng.choice("xy"), rng.choice("pq"), rng.choice("pq")
        lines.append(rng.choice([
            "for (int i = 0; i < %d; i += 1) { %s.push((n + i * %d) & 255); }" % (rng.randint(1, 20), a, rng.randint(1, 255)),
            "%s.push(%s);" % (a, value()),
            "if (%s.len() > 0) { %s.set(%s, %s); }" % (a, a, position(a), value()),
            "if (%s.len() < 300) { %s.append(%s); }" % (a, a, c),
            "%s = %s.freeze();" % (c, a),
            "if (%s.len() > 0) { n = mix(n, %s.at(%s)); }" % (a, a, position(a)),
            "if (%s.len() > 0) { n = mix(n, %s.at(%s)); }" % (c, c, position(c)),
            "{ ByteInt from = %s; %s = %s.slice(from, from + at(%d, %s.len() - from + 1)); }" % (position(c, 1), d, c, rng.randint(0, 99), c),
            "if (%s == %s) { n = mix(n, %s.len()); } else { n = mix(n, 5); }" % (c, d, c),
            "if (let t = text_of_bytes(%s)) { println(escape_log(t)); n = mix(n, bytes_of_text(t + char_str(n & 255)).len()); }" % c,
            "if (let made = bytes_of_list(numbers(n, %d))) { %s = made; } else { n = mix(n, 3); }" % (rng.randint(0, 12), c),
            "println(show(%s));" % c,
        ]))
    return """ByteInt mix(ByteInt n, ByteInt v) { return ((n * 31 + v) %% 100003 + 100003) %% 100003; }
ByteInt at(ByteInt k, ByteInt n) { if (n <= 0) { return 0; } return k %% n; }
List<ByteInt> numbers(ByteInt n, int count) {
    List<ByteInt> l = new List<ByteInt>();
    for (int i = 0; i < count; i += 1) { l.push((n + i * 13) %% 260); }
    return l;
}
LogText show(Bytes b) {
    ByteInt h = 1;
    for (int i = 0; i < b.len(); i += 1) { h = mix(h, b.at(i)); }
    return int_to_str(b.len()) + ":" + int_to_str(h);
}
int main() {
    ByteInt n = %d;
    ByteBuffer x = byte_buffer(%d);
    ByteBuffer y = byte_buffer(0);
    Bytes p = bytes("%s");
    Bytes q = bytes("a\\0b");
    """ % (rng.randint(0, 999), rng.randint(0, 40), "".join(rng.choice("abc é") for _ in range(rng.randint(0, 9)))) + "\n    ".join(lines) + """
    println(show(p) + " " + show(q) + " " + show(x.freeze()) + " " + show(y.freeze()) + " " + int_to_str(n));
    return 0;
}
"""


def labelled_program(rng):
    """A random program over untrusted text and the numbers and truth values computed from it: locals, a
    struct's fields, a list, functions, decisions, and branches and lines printed as input decides."""
    word = lambda: '"%s"' % "".join(rng.choice("abc 9") for _ in range(rng.randint(0, 3)))
    plain = lambda: rng.choice(["i", str(rng.randint(-9, 9)), "7"])

    def text(depth=0):
        k = rng.randrange(9 if depth < 2 else 4)
        if k < 4:
            return rng.choice(["t", "u", "p.t", "l[i]"])
        if k == 4:
            return "taint(%s)" % word()
        if k == 5:
            return "(%s + %s)" % (text(depth + 1), rng.choice([word(), text(depth + 1)]))
        if k == 6:
            return "glue(%s, %s)" % (text(depth + 1), rng.choice([word(), "s"]))
        if k == 7:
            return "int_to_str(%s)" % number(depth + 1)
        return '$"{%s}:{%s}"' % (number(depth + 1), truth(depth + 1))

    def number(depth=0):
        k = rng.randrange(8 if depth < 2 else 3)
        if k < 3:
            return rng.choice(["n", "p.n", "t.len()", "u.len()", "ns[i]"])
        if k < 6:
            a, b = number(depth + 1), rng.choice([plain(), number(depth + 1)])
            return "(%s %s %s)" % ((a, rng.choice("+-"), b) if rng.random() < 0.5 else (b, rng.choice("+-"), a))
        if k == 6:
            return "(%s %% 97)" % number(depth + 1)
        return "half(%s)" % rng.choice([number(depth + 1), plain()])

    def truth(depth=0):
        k = rng.randrange(8 if depth < 2 else 4)
        if k < 2:
            return rng.choice(["b", "p.b"])
        if k == 2:
            return "(%s %s %s)" % (number(depth + 1), rng.choice(["<", "<=", "==", "!=", ">"]), rng.choice([plain(), number(depth + 1)]))
        if k == 3:
            return "(%s %s %s)" % (text(depth + 1), rng.choice(["==", "!="]), rng.choice([word(), "WORD", "s", text(depth + 1)]))
        if k == 4:
            return "!%s" % truth(depth + 1)
        if k == 5:
            return "(%s %s %s)" % (truth(depth + 1), rng.choice(["==", "!="]), rng.choice(["true", "i > 1", truth(depth + 1)]))
        return "(%s %s %s)" % (rng.choice(["i > 1", truth(depth + 1)]), rng.choice(["&&", "||"]), truth(depth + 1))

    def statement(depth=0):
        k = rng.randrange(12 if depth < 2 else 9)
        if k < 2:
            return "%s %s %s;" % (rng.choice(["t", "u", "p.t"]), "=", text())
        if k < 4:
            return "%s %s (%s) %% 1000;" % (rng.choice(["n", "p.n", "ns[i]"]), rng.choice(["=", "+=", "-="]), number())
        if k == 4:
            return "%s = %s;" % (rng.choice(["b", "p.b"]), truth())
        if k == 5:
            return "l.push(%s); ns.push(%s);" % (text(), rng.choice([plain(), number()]))
        if k < 8:
            return "println(%s);" % rng.choice(["escape_log(%s)" % text(), 'escape_log(join(l, %s))' % word(), '$"{%s} {%s}"' % (number(), truth())])
        if k == 8:
            return "p.o = %s; if (let o = p.o) { %s }" % (rng.choice(["none", number()]), "println($\"{o}\");")
        return "if (%s) { %s } else { %s }" % (truth(), statement(depth + 1), statement(depth + 1))

    return """struct P { Tainted t; Tainted int n; Tainted bool b; Tainted int? o; }
const string WORD = "a" + "b";
Tainted glue(Tainted a, string b) { if (a.len() > 60) { return a; } return a + b; }
Tainted int half(Tainted int n) { return n / 2; }
int main() {
    Tainted t = taint(%s); Tainted u = taint(%s); Tainted int n = %d; Tainted bool b = false; string s = "ab";
    P p = new P{t: t, n: 3, b: true, o: none};
    List<Tainted> l = new List<Tainted>(); l.push(u); l.push(t); l.push(taint("")); l.push(t);
    List<Tainted int> ns = new List<Tainted int>(4, 5);
    for (int i = 0; i < 4; i += 1) {
        if (t.len() > 200) { t = u; } if (u.len() > 200) { u = taint(""); } if (p.t.len() > 200) { p.t = u; } s = s + "c";
        %s
    }
    println(escape_log(t + u) + $"{n} {p.n} {b}");
    return s.len();
}
""" % (word(), word(), rng.randint(-9, 9), "\n        ".join(statement() for _ in range(rng.randint(5, 14))))


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def run_two(driver, d):
    """The driver's run of the two files of directory d (run_build's is of its main.cap)."""
    apart = tempfile.mkdtemp(dir=d)
    shutil.copy(os.path.join(d, "other.cap"), apart)
    with open(os.path.join(d, "main.cap"), encoding="utf-8") as f:
        text = f.read()
    with open(os.path.join(apart, "main.cap"), "w", encoding="utf-8") as f:
        f.write(text.replace('import "other.cap";\n', "\n", 1))
    r = subprocess.run(S.LAUNCH + [driver, "main.cap", "other.cap"], cwd=apart, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       check=False, timeout=600)
    return r.returncode, S.plain(r.stdout.decode("latin-1")), r.stderr.decode("latin-1")


def main():
    seed = int(os.environ.get("CCAM_M_DATA_SEED", "20261226"))
    top = tempfile.mkdtemp(prefix="ccam-m-data-")
    S.BIN_DIR[0] = top
    ex = concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS)
    try:
        programs = []
        for name in sorted(PROGRAMS):
            p = os.path.join(top, name + ".cap")
            with open(p, "w", encoding="utf-8") as f:
                f.write(PROGRAMS[name])
            programs.append((name, p))
        written = len(programs)
        for name in sorted(READING):
            text, runs = READING[name]
            p = os.path.join(top, name + ".cap")
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            programs += [("%s given %r and %r" % (name, a, b), p, a, b) for a, b in runs]
        read_only = len(programs) - written
        for name in sorted(ENVIRONMENT):
            text, runs = ENVIRONMENT[name]
            p = os.path.join(top, name + ".cap")
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            programs += [("%s given %r in the environment %r" % (name, a, e), p, a, b"", e) for a, e in runs]
        generated = []
        for k in range(GENERATED):
            p = os.path.join(top, "g%03d.cap" % k)
            with open(p, "w", encoding="utf-8") as f:
                f.write(Gen(random.Random(seed * 1000 + k)).program())
            generated.append(("generated %d (seed %d)" % (k, seed), p))
        maps = []
        for k in range(MAPS):
            p = os.path.join(top, "map%03d.cap" % k)
            with open(p, "w", encoding="utf-8") as f:
                f.write(map_program(random.Random(seed * 2000 + k)))
            maps.append(("generated map program %d (seed %d)" % (k, seed), p))
        printing = []
        for k in range(PRINTING):
            p = os.path.join(top, "print%03d.cap" % k)
            with open(p, "w", encoding="utf-8") as f:
                f.write(printing_program(random.Random(seed * 3000 + k)))
            printing.append(("generated printing program %d (seed %d)" % (k, seed), p))
        labelled = []
        for k in range(LABELLED):
            p = os.path.join(top, "label%03d.cap" % k)
            with open(p, "w", encoding="utf-8") as f:
                f.write(labelled_program(random.Random(seed * 4000 + k)))
            labelled.append(("generated labelled program %d (seed %d)" % (k, seed), p))
        binary = []
        for k in range(BINARY):
            p = os.path.join(top, "binary%03d.cap" % k)
            with open(p, "w", encoding="utf-8") as f:
                f.write(binary_program(random.Random(seed * 5000 + k)))
            binary.append(("generated binary program %d (seed %d)" % (k, seed), p))
        generated += maps + printing + labelled + binary
        modules = []
        for name in sorted(MODULES):
            d = os.path.join(top, "modules-" + name)
            os.makedirs(d)
            for file, text in zip(("main.cap", "other.cap"), MODULES[name]):
                with open(os.path.join(d, file), "w", encoding="utf-8") as f:
                    f.write(text)
            modules.append((name, d))

        # The driver and the wrong ones are built while the programs are.
        text = open(S.LOWER, encoding="utf-8").read()
        lowerings = [("m", S.LOWER)]
        for k, (name, old, new) in enumerate(MUTANTS):
            if text.count(old) != 1:
                fail("negative control '%s': its text is not in the lowering exactly once" % name)
            vdir = os.path.join(top, "mutant%d" % k, "verification")
            shutil.copytree(os.path.join(ROOT, "verification"), vdir)
            with open(os.path.join(vdir, "ccam_lowering_m.cap"), "w", encoding="utf-8") as f:
                f.write(text.replace(old, new))
            lowerings.append(("mutant%d" % k, os.path.join(vdir, "ccam_lowering_m.cap")))
        drivers = [ex.submit(S.build_driver, os.path.join(top, n + "-driver"), low) for n, low in lowerings]
        built = [ex.submit(S.run_build, *x[1:]) for x in programs + generated]
        two = [ex.submit(S.run_build, os.path.join(d, "main.cap")) for _, d in modules]
        for (name, _), done in zip(lowerings, drivers):
            if done.result():
                fail("building the %s driver: %s" % (name, done.result()))
        built = [b.result() for b in built]
        two = [b.result() for b in two]
        driver = os.path.join(top, "m-driver")

        # 1 and 2. Every program ends as its build does.
        for (name, *_), b in list(zip(programs + generated, built)) + list(zip(modules, two)):
            if b[0] < 0:
                fail("%s does not compile: %s" % (name, b[1][-1500:]))
        ran = list(ex.map(lambda x: S.run_driver(driver, *x[1:]), programs + generated))
        ends = {"exit": 0, "check": 0}
        long_lines = 0
        for (name, p, *_), m, b in zip(programs + generated, ran, built):
            # What stops inside an effect has no message of the source's yet.
            line = S.outcome_line(m[1]) == "@@ccam trap effect_failed"
            diff = S.compare(m, b, line)
            if line and diff == "messageless":
                long_lines += 1
            elif diff:
                fail("%s: %s\n%s" % (name, diff, open(p, encoding="utf-8").read()))
            if p.startswith(os.path.join(top, "g0")):
                ends["exit" if b[2] == "" else "check"] += 1
        if long_lines != 7:
            fail("%d runs end inside an effect, not 7 (two at a line that is too long, five at an environment)" % long_lines)
        if min(ends.values()) < 3:
            fail("the generated programs do not cover both outcomes: %r (seed %d)" % (ends, seed))
        for (name, d), b in zip(modules, two):
            diff = S.compare(run_two(driver, d), b)
            if diff:
                fail("modules %s: %s" % (name, diff))
        print("pass  v0.2-M data (steps 2.4 to 2.12, 2.14 and 2.15): %d programs written for a rule each, %d that read input (%d runs), %d that read their environment and secrets (%d runs), %d of two modules and %d generated ones"
              " (%d over maps, %d that print, %d over input, %d over binary data; of the rest %d end normally, %d at a list's check; seed %d) end as their build does, with the build's message, file, line and CWE"
              % (written, len(READING), read_only, len(ENVIRONMENT), len(programs) - written - read_only, len(modules), len(generated), len(maps), len(printing), len(labelled), len(binary), ends["exit"], ends["check"], seed))

        # 3. Negative controls.
        caught = []
        for k, (name, _, _) in enumerate(MUTANTS):
            mdriver = os.path.join(top, "mutant%d-driver" % k)
            results = list(ex.map(lambda x, md=mdriver: S.run_driver(md, *x[1:]), programs))
            told = sum(1 for m, b in zip(results, built) if S.compare(m, b, True) not in ("", "messageless"))
            if told == 0:
                fail("negative control '%s' is not told apart from the build on any program" % name)
            caught.append("%s (%d programs)" % (name, told))
        print("pass  v0.2-M data: the differential tells apart " + ", ".join(caught))

        # 4. What is refused.
        for name, prog, message in REFUSED:
            p = os.path.join(top, "refused.cap")
            with open(p, "w", encoding="utf-8") as f:
                f.write(prog)
            s, o, _ = S.run_driver(driver, p)
            if s != 3 or ("ccam: unsupported: " + message) not in o:
                fail("refused %s: status %d, output %r" % (name, s, o[-500:]))
        print("pass  v0.2-M data: " + ", ".join(r[0] for r in REFUSED) + " refused (status 3), never run")
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    main()
