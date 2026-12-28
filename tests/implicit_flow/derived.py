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
4. Lists and maps that have two names: what is computed is put in, as an element or a key, by one and read by the other.
5. Looking things up: what stands at a computed place, or under a computed key, is computed too.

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
# way for a list to have two names -> what the program declares, and what it does with a number: puts {} into the
# list by one name, and prints what it finds there by the other
SHARED = {
    "left in a list by a function, then changed": ("void f(List<List<int>> a, List<int> b) { a.push(b); }",
        "List<List<int>> a = new List<List<int>>(); List<int> b = new List<int>(); f(a, b); b.push({}); println(int_to_str(a[0][0]));"),
    "left in a list by a function, changed there": ("void f(List<List<int>> a, List<int> b) { a.push(b); }",
        "List<List<int>> a = new List<List<int>>(); List<int> b = new List<int>(); f(a, b); a[0].push({}); println(int_to_str(b[0]));"),
    "a struct's list, handed back by a function": ("struct Box { List<int> items; } List<int> get(Box b) { return b.items; }",
        "Box b = new Box{items: new List<int>()}; List<int> x = get(b); x.push({}); println(int_to_str(b.items[0]));"),
    "left in a struct by a function, then changed": ("struct Box { List<int> items; } void keep(Box b, List<int> l) { b.items = l; }",
        "Box b = new Box{items: new List<int>()}; List<int> l = new List<int>(); keep(b, l); l.push({}); println(int_to_str(b.items[0])); b.items.push(3);"),
    "the list of a struct in a struct, handed back": ("struct Box { List<int> items; } struct Outer { Box box; } List<int> get(Outer o) { return o.box.items; }",
        "Outer o = new Outer{box: new Box{items: new List<int>()}}; get(o).push({}); println(int_to_str(o.box.items[0]));"),
    "in a list and in a map": ("",
        "List<List<int>> a = new List<List<int>>(); a.push(new List<int>()); List<int> b = a[0]; b.push({}); List<int> c = a[0]; println(int_to_str(c[0])); Map<List<int>> m = new Map<List<int>>(); List<int> d = new List<int>(); m.set(\"x\", d); d.push({}); if (let e = m.get(\"x\")) { println(int_to_str(e[0])); }"),
    "in an enum": ("enum Held { L(List<int> l), No }",
        "List<int> d = new List<int>(); Held h = Held.L(d); d.push({}); match (h) { case L(x) { println(int_to_str(x[0])); } case No { } }"),
    "in a list, handed back": ("List<int> pick(List<List<int>> a) { return a[0]; }",
        "List<List<int>> a = new List<List<int>>(); a.push(new List<int>()); List<int> b = pick(a); b.push({}); println(int_to_str(a[0][0]));"),
    "in a struct in a list of lists": ("struct Box { List<int> items; } void f(List<List<Box>> a, Box b) { a[0].push(b); }",
        "Box b = new Box{items: new List<int>()}; List<List<Box>> a = new List<List<Box>>(); a.push(new List<Box>()); f(a, b); a[0][0].items.push({}); println(int_to_str(b.items[0]));"),
    "left in a struct by a function, changed there": ("struct Box { List<int> items; } void keep(Box b, List<int> l) { b.items = l; }",
        "Box b = new Box{items: new List<int>()}; List<int> l = new List<int>(); keep(b, l); b.items.push({}); println(int_to_str(l[0]));"),
    "handed back as an optional": ("List<int>? get(List<int> l) { return l; }",
        "List<int> l = new List<int>(); if (let x = get(l)) { x.push({}); } println(int_to_str(l[0]));"),
    "left in a list by a function that a function calls": ("void g(List<List<int>> a, List<int> b) { a.push(b); } void f(List<List<int>> a, List<int> b) { g(a, b); }",
        "List<List<int>> a = new List<List<int>>(); List<int> b = new List<int>(); f(a, b); a[0].push({}); println(int_to_str(b[0]));"),
    "the list of a struct in a list, handed back": ("struct Box { List<int> items; } List<int> first(List<Box> b) { return b[0].items; }",
        "List<Box> a = new List<Box>(); a.push(new Box{items: new List<int>()}); first(a).push({}); println(int_to_str(a[0].items[0]));"),
    "in a list in a list": ("",
        "List<List<List<int>>> a = new List<List<List<int>>>(); List<List<int>> b = new List<List<int>>(); List<int> c = new List<int>(); b.push(c); a.push(b); a[0][0].push({}); println(int_to_str(c[0]));"),
    "in an enum, handed back": ("enum Held { L(List<int> l), No } List<int> of(Held h) { match (h) { case L(x) { return x; } case No { } } return new List<int>(); }",
        "List<int> d = new List<int>(); Held h = Held.L(d); of(h).push({}); println(int_to_str(d[0]));"),
    "one of two lists, handed back": ("List<int> or(List<int>? a, List<int> b) { if (let x = a) { return x; } return b; }",
        "List<int> d = new List<int>(); or(none, d).push({}); println(int_to_str(d[0]));"),
    "left in a map by a function": ("void f(Map<List<int>> a, List<int> b) { a.set(\"k\", b); }",
        "Map<List<int>> a = new Map<List<int>>(); List<int> b = new List<int>(); f(a, b); if (let x = a.get(\"k\")) { x.push({}); } println(int_to_str(b[0]));"),
    "a new list of the list, handed back": ("List<List<int>> wrap(List<int> b) { List<List<int>> r = new List<List<int>>(); r.push(b); return r; }",
        "List<int> b = new List<int>(); wrap(b)[0].push({}); println(int_to_str(b[0]));"),
    "moved from one list to another by a function": ("void f(List<List<int>> a, List<List<int>> b) { b.push(a[0]); }",
        "List<List<int>> a = new List<List<int>>(); List<List<int>> b = new List<List<int>>(); a.push(new List<int>()); f(a, b); b[0].push({}); println(int_to_str(a[0][0]));"),
    "the list of a struct in a list in a struct, handed back": ("struct Box { List<int> items; } struct Outer { List<Box> boxes; } List<int> get(Outer o) { return o.boxes[0].items; }",
        "Outer o = new Outer{boxes: new List<Box>()}; o.boxes.push(new Box{items: new List<int>()}); List<int> x = get(o); x.push({}); println(int_to_str(o.boxes[0].items[0]));"),
    "put in place of an element": ("",
        "List<List<int>> a = new List<List<int>>(); a.push(new List<int>()); List<int> b = new List<int>(); a[0] = b; a[0].push({}); println(int_to_str(b[0]));"),
    "left in an element that is a list": ("",
        "List<List<List<int>>> a = new List<List<List<int>>>(); a.push(new List<List<int>>()); List<int> c = new List<int>(); a[0].push(c); a[0][0].push({}); println(int_to_str(c[0]));"),
    "left in a list that a function handed back": ("struct Box { List<List<int>> rows; } List<List<int>> get(Box b) { return b.rows; }",
        "Box o = new Box{rows: new List<List<int>>()}; List<int> c = new List<int>(); get(o).push(c); o.rows[0].push({}); println(int_to_str(c[0]));"),
    "left in an enum's list by a function": ("enum Held { L(List<List<int>> l), No } void f(Held h, List<int> b) { match (h) { case L(x) { x.push(b); } case No { } } }",
        "List<List<int>> d = new List<List<int>>(); List<int> b = new List<int>(); Held h = Held.L(d); f(h, b); d[0].push({}); println(int_to_str(b[0]));"),
    "the list of a struct that holds its own kind": ("struct T { List<int> v; List<T> kids; } T dig(T t) { return t.kids[0]; }",
        "T t = new T{v: new List<int>(), kids: new List<T>()}; t.kids.push(new T{v: new List<int>(), kids: new List<T>()}); dig(t).v.push({}); println(int_to_str(t.kids[0].v[0]));"),
    "handed back by a closure": ("",
        "List<int> a = new List<int>(); fn(int) -> List<int> f = |int b| -> List<int> { return a; }; f(0).push({}); println(int_to_str(a[0]));"),
    "changed by a closure": ("void sw(List<int> a, fn(List<int>) -> int f) { int _r = f(a); }",
        "List<int> b = new List<int>(); fn(List<int>) -> int g = |List<int> z| -> int { z.push({}); return 0; }; sw(b, g); println(int_to_str(b[0]));"),
    "moved within a generic struct by a function": ("struct Pair<T> { T a; T b; } void f(Pair<List<List<int>>> p) { p.a.push(p.b[0]); }",
        "Pair<List<List<int>>> p = new Pair<List<List<int>>>{a: new List<List<int>>(), b: new List<List<int>>()}; p.b.push(new List<int>()); f(p); p.a[0].push({}); println(int_to_str(p.b[0][0]));"),
    "left in the list of an enum": ("enum Held { L(List<List<int>> l), No }",
        "List<List<int>> d = new List<List<int>>(); List<int> b = new List<int>(); Held h = Held.L(d); match (h) { case L(x) { x.push(b); } case No { } } d[0].push({}); println(int_to_str(b[0]));"),
}
# way for a map to have two names -> the same: {} is a key, and keys() of the other name is printed
KEYS = {
    'a map, handed back by a function': ('Map<int> made(int v) { Map<int> m = new Map<int>(); m.set(int_to_str(v), 1); return m; }',
        'Map<int> k = made({}); println(join(k.keys(), ","));'),
    'a map, filled by a function': ('void put(Map<int> m, int v) { m.set(int_to_str(v), 1); }',
        'Map<int> k = new Map<int>(); put(k, {}); println(join(k.keys(), ","));'),
    'a map, printed by a function': ('void show(Map<int> m) { println(join(m.keys(), ",")); }',
        'Map<int> k = new Map<int>(); k.set(int_to_str({}), 1); show(k);'),
    'a map with another name': ('',
        'Map<int> k = new Map<int>(); Map<int> o = k; k.set(int_to_str({}), 1); println(join(o.keys(), ","));'),
    "a struct's map, filled": ('struct Holder { Map<int> m; }',
        'Holder h = new Holder{m: new Map<int>()}; h.m.set(int_to_str({}), 1); println(join(h.m.keys(), ","));'),
    "a struct's map, filled by another name": ('struct Holder { Map<int> m; }',
        'Holder h = new Holder{m: new Map<int>()}; Map<int> k = h.m; k.set(int_to_str({}), 1); println(join(h.m.keys(), ","));'),
    'a map, left in a struct': ('struct Holder { Map<int> m; }',
        'Map<int> k = new Map<int>(); k.set(int_to_str({}), 1); Holder h = new Holder{m: k}; println(join(h.m.keys(), ","));'),
    'a map, left in a list': ('',
        'Map<int> k = new Map<int>(); k.set(int_to_str({}), 1); List<Map<int>> a = new List<Map<int>>(); a.push(k); println(join(a[0].keys(), ","));'),
    'a map, left in an enum': ('enum Held { M(Map<int> m), No }',
        'Map<int> k = new Map<int>(); k.set(int_to_str({}), 1); Held h = Held.M(k); match (h) { case M(q) { println(join(q.keys(), ",")); } case No { } }'),
    'a map, as an optional': ('',
        'Map<int> k = new Map<int>(); k.set(int_to_str({}), 1); Map<int>? o = k; if (let q = o) { println(join(q.keys(), ",")); }'),
    'a map, filled by a closure': ('',
        'Map<int> k = new Map<int>(); fn(int) -> void f = |int x| { k.set(int_to_str(x), 1); }; f({}); println(join(k.keys(), ","));'),
    'a map in a generic struct': ('struct Pair<T> { T a; T b; }',
        'Map<int> k = new Map<int>(); Pair<Map<int>> p = new Pair<Map<int>>{a: k, b: new Map<int>()}; k.set(int_to_str({}), 1); println(join(p.a.keys(), ","));'),
}
# way to look something up -> the same: {} is the place or the key, and what is found there is printed
LOOKUPS = {
    'a value in a map, by its key': ('',
        'Map<string> t = new Map<string>(); for (int i = 0; i < 10; i += 1) { t.set(int_to_str(i), int_to_str(i)); } if (let s = t.get(int_to_str({}))) { println(s); }'),
    'an element of a list': ('',
        'List<int> t = new List<int>(); for (int i = 0; i < 256; i += 1) { t.push(i); } println(int_to_str(t[{}]));'),
    'an element of a list that also holds a number from input': ('',
        'List<int> t = new List<int>(); for (int i = 0; i < 256; i += 1) { t.push(i); } t.push(n); println(int_to_str(t[{}]));'),
    'an element taken out of a list': ('',
        'List<int> t = new List<int>(); for (int i = 0; i < 256; i += 1) { t.push(i); } t.push(n); println(int_to_str(t.remove_at({})));'),
    'a part of a text': ('',
        'string t = "0123456789"; println(t.slice(0, {}));'),
    'a part of a text that input is joined to': ('',
        'string t = int_to_str(n) + "0123456789"; println(t.slice(0, {}));'),
    'a part of bytes': ('',
        'Bytes t = bytes_of_text(line + taint("0123456789")); if (let q = text_of_bytes(t.slice(0, {}))) { println(escape_log(q)); }'),
    'where one element of a list was written': ('',
        'List<string> t = new List<string>(); for (int i = 0; i < 10; i += 1) { t.push("."); } t[{}] = "x"; println(join(t, ""));'),
    'where one element of a list in a struct was written': ('struct Row { List<int> of; }',
        'Row r = new Row{of: new List<int>()}; for (int i = 0; i < 10; i += 1) { r.of.push(0); } r.of[{}] = 1; println(int_to_str(r.of[0]));'),
    'where one element was put into a list': ('',
        'List<string> t = new List<string>(); for (int i = 0; i < 10; i += 1) { t.push("."); } t.insert({}, "x"); println(join(t, ""));'),
    'what is left of a list without one element': ('',
        'List<string> t = new List<string>(); for (int i = 0; i < 10; i += 1) { t.push(int_to_str(i)); } string _r = t.remove_at({}); println(join(t, ""));'),
    'what is left of a map without one key': ('',
        'Map<int> t = new Map<int>(); for (int i = 0; i < 10; i += 1) { t.set(int_to_str(i), i); } t.remove(int_to_str({})); println(join(t.keys(), ""));'),
    'a field of a record in a map': ('struct Row { int of; }',
        'Map<Row> t = new Map<Row>(); for (int i = 0; i < 10; i += 1) { t.set(int_to_str(i), new Row{of: i}); } if (let r = t.get(int_to_str({}))) { println(int_to_str(r.of)); }'),
    'an element of a list in a list': ('',
        'List<List<int>> t = new List<List<int>>(); for (int i = 0; i < 10; i += 1) { List<int> r = new List<int>(); r.push(i); t.push(r); } List<int> q = t[{}]; println(int_to_str(q[0]));'),
}
# Something is written into what was picked by a number: a record, a list or a map that has another place besides.
WRITES = {
    'a field of a record in a list': ('struct C { int n; List<int> l; }',
        'List<C> xs = new List<C>(); for (int i = 0; i < 40; i += 1) { xs.push(new C{n: 0, l: new List<int>()}); } xs[{}].n = 1; println(int_to_str(xs[3].n));'),
    'a field, added to': ('struct C { int n; List<int> l; }',
        'List<C> xs = new List<C>(); for (int i = 0; i < 40; i += 1) { xs.push(new C{n: 0, l: new List<int>()}); } xs[{}].n += 1; println(int_to_str(xs[3].n));'),
    'a field of a record taken from a list': ('struct C { int n; List<int> l; }',
        'List<C> xs = new List<C>(); for (int i = 0; i < 40; i += 1) { xs.push(new C{n: 0, l: new List<int>()}); } C c = xs[{}]; c.n = 1; println(int_to_str(xs[3].n));'),
    'a list in a record in a list': ('struct C { int n; List<int> l; }',
        'List<C> xs = new List<C>(); for (int i = 0; i < 40; i += 1) { xs.push(new C{n: 0, l: new List<int>()}); } xs[{}].l.push(5); if (xs[3].l.len() > 0) { println(int_to_str(xs[3].l[0])); }'),
    'a list in a list': ('',
        'List<List<int>> xs = new List<List<int>>(); for (int i = 0; i < 40; i += 1) { List<int> q = new List<int>(); q.push(0); xs.push(q); } xs[{}][0] = 1; println(int_to_str(xs[3][0]));'),
    'a list taken from a list': ('',
        'List<List<int>> xs = new List<List<int>>(); for (int i = 0; i < 40; i += 1) { List<int> q = new List<int>(); q.push(0); xs.push(q); } List<int> z = xs[{}]; z[0] = 1; println(int_to_str(xs[3][0]));'),
    'a record, by a function': ('struct C { int n; List<int> l; } void mark(C c) { c.n = 1; }',
        'List<C> xs = new List<C>(); for (int i = 0; i < 40; i += 1) { xs.push(new C{n: 0, l: new List<int>()}); } mark(xs[{}]); println(int_to_str(xs[3].n));'),
    'a record, by a function that picks it': ('struct C { int n; List<int> l; } void mark(List<C> c, int d) { c[d].n = 1; }',
        'List<C> xs = new List<C>(); for (int i = 0; i < 40; i += 1) { xs.push(new C{n: 0, l: new List<int>()}); } mark(xs, {}); println(int_to_str(xs[3].n));'),
    'a record, by its own method': ('struct C { int n; List<int> l; void mark() { self.n = 1; } }',
        'List<C> xs = new List<C>(); for (int i = 0; i < 40; i += 1) { xs.push(new C{n: 0, l: new List<int>()}); } xs[{}].mark(); println(int_to_str(xs[3].n));'),
    'a record in a map': ('struct C { int n; List<int> l; }',
        'Map<C> m = new Map<C>(); for (int i = 0; i < 40; i += 1) { m.set(int_to_str(i), new C{n: 0, l: new List<int>()}); } if (let c = m.get(int_to_str({}))) { c.n = 1; } if (let c = m.get("3")) { println(int_to_str(c.n)); }'),
    'a record in an enum': ('struct C { int n; List<int> l; } enum E { V(C c), No }',
        'List<E> t = new List<E>(); C a = new C{n: 0, l: new List<int>()}; for (int i = 0; i < 40; i += 1) { t.push(E.V(a)); } match (t[{}]) { case V(c) { c.n = 1; } case No { } } println(int_to_str(a.n));'),
    'the keys of a map in a list': ('',
        'List<Map<int>> xs = new List<Map<int>>(); for (int i = 0; i < 40; i += 1) { xs.push(new Map<int>()); } xs[{}].set("x", 1); println(join(xs[3].keys(), ","));'),
    'the keys of a map taken from a list': ('',
        'List<Map<int>> xs = new List<Map<int>>(); for (int i = 0; i < 40; i += 1) { xs.push(new Map<int>()); } Map<int> z = xs[{}]; z.set("x", 1); println(join(xs[3].keys(), ","));'),
    'the keys of a map, by a function': ('void mark(Map<int> m) { m.set("x", 1); }',
        'List<Map<int>> xs = new List<Map<int>>(); for (int i = 0; i < 40; i += 1) { xs.push(new Map<int>()); } mark(xs[{}]); println(join(xs[3].keys(), ","));'),
    'the keys of a map in a record in a list': ('struct H { Map<int> m; }',
        'List<H> xs = new List<H>(); for (int i = 0; i < 40; i += 1) { xs.push(new H{m: new Map<int>()}); } H h = xs[{}]; h.m.set("x", 1); println(join(xs[3].m.keys(), ","));'),
    'the keys of a map that a record was left with': ('struct H { Map<int> m; }',
        'List<Map<int>> xs = new List<Map<int>>(); for (int i = 0; i < 40; i += 1) { xs.push(new Map<int>()); } H h = new H{m: xs[{}]}; h.m.set("x", 1); println(join(xs[3].keys(), ","));'),
    'what a map in a list holds': ('',
        'List<Map<int>> xs = new List<Map<int>>(); for (int i = 0; i < 40; i += 1) { xs.push(new Map<int>()); } xs[3].set("x", 0); xs[{}].set("x", 1); if (let v = xs[3].get("x")) { println(int_to_str(v)); }'),
}
# way for a value to leave an actor, or to reach another -> what stands beside actor Main, what Main declares, and what
# it does with a number, {}. Main has the rest of its budget in b, a clock in self.clock and a directory in self.dir. An actor may
# not print, for that may wait, so most of these end in the exit status.
SPAWN = "if (let p = b.take_for(%s)) { match (spawn %s with p) { case Spawned(link) { %s link.release(); } case Refused(back, _k, _w) { back.give_back(); } } }"
TELL = "if (let c = link.credit()) { match (c.%s) { case Sent { } case Refused(credit, _k, _w) { credit.give_back(); } } }"
ASK = "if (let c = link.credit()) { match (c.%s) { case Sent { } case Refused(credit, k, _w) { k.release(); credit.give_back(); } } }"
SAYS = "actor struct Other { new () { } behaviour say(int n, Reply<int> r) { r.answer(n); } }"
KEEPS = "actor struct Other { int n; new (int n) { self.n = n; } behaviour put(int n) { self.n = n; } behaviour ask(Reply<int> r) { r.answer(self.n); } }"
GOT = "behaviour got(Answer<int> a) { match (a) { case Value(n) { set_exit_status(n); } case Refused(_w) { } } }"
DONE = "behaviour done(Answer<int> _a) { }"
STARTED = "if (%s != StartOutcome.Started) { set_exit_status(1); }"
OPENED = ('if (let t = host_%s(net_address("[::1]:80"), 10, 1, "loopback")) { NetDeadline w = net_deadline_after(self.clock, 5); %s '
          + STARTED + STARTED + " }")
ACTORS = {
    "a message, and an answer": (SAYS, GOT, SPAWN % ("Other", "Other()", ASK % "say({}, reply_to(got))")),
    "a message, kept and then answered": (KEEPS, GOT, SPAWN % ("Other", "Other(0)", TELL % "put({})" + ASK % "ask(reply_to(got))")),
    "a spawn, kept and then answered": (KEEPS, GOT, SPAWN % ("Other", "Other({})", ASK % "ask(reply_to(got))")),
    "a list in a message": ("actor struct Other { new () { } behaviour say(List<int> l, Reply<int> r) { r.answer(l[0]); } }", GOT,
                            "List<int> l = new List<int>(); l.push({}); " + SPAWN % ("Other", "Other()", ASK % "say(l, reply_to(got))")),
    "a list in an answer": ("actor struct Other { new () { } behaviour say(int n, Reply<List<int>> r) { List<int> l = new List<int>(); l.push(n); r.answer(l); } }",
                            "behaviour got(Answer<List<int>> a) { match (a) { case Value(l) { set_exit_status(l[0]); } case Refused(_w) { } } }",
                            SPAWN % ("Other", "Other()", ASK % "say({}, reply_to(got))")),
    "a record in a message": ("struct Box { int n; } actor struct Other { new () { } behaviour say(Box l, Reply<int> r) { r.answer(l.n); } }", GOT,
                              SPAWN % ("Other", "Other()", ASK % "say(new Box{n: {}}, reply_to(got))")),
    "the keys of a map in a message": ('actor struct Other { new () { } behaviour say(Map<int> l, Reply<string> r) { r.answer(join(l.keys(), "")); } }',
                                       DONE + ' behaviour got(Answer<string> a) { match (a) { case Value(s) { ' + STARTED % 'start_dir_write_log(self.dir, "a.log", s, reply_to(done))' + " } case Refused(_w) { } } }",
                                       "Map<int> l = new Map<int>(); l.set(int_to_str({}), 1); " + SPAWN % ("Other", "Other()", ASK % "say(l, reply_to(got))")),
    "a message sent by a function": (KEEPS + " void tell(Credit<Other>? got, int n) { if (let c = got) { match (c.put(n)) { case Sent { } case Refused(credit, _k, _w) { credit.give_back(); } } } }",
                                     GOT, SPAWN % ("Other", "Other(0)", "tell(link.credit(), {}); " + ASK % "ask(reply_to(got))")),
    "a message passed on": ("actor struct Between { Link<Other> to; new (Link<Other> to) { self.to = to; } behaviour say(int n, Reply<int> r) { "
                            "if (let c = self.to.credit()) { match (c.say(n, r)) { case Sent { } case Refused(credit, k, _w) { k.release(); credit.give_back(); } } } else { r.refuse(); } } } " + SAYS, GOT,
                            "if (let p = b.take_for(Other)) { match (spawn Other() with p) { case Spawned(to) { if (let q = b.take_for(Between)) { match (spawn Between(to) with q) { "
                            "case Spawned(link) { " + ASK % "say({}, reply_to(got))" + " link.release(); } case Refused(back, k, _w) { k.release(); back.give_back(); } } } else { to.release(); } } case Refused(back, _k, _w) { back.give_back(); } } }"),
    "a pool's worker": (SAYS, GOT, "Pool<Other> all = pool_new<Other>(); if (let p = b.take_for(Other)) { match (spawn Other() with p) { case Spawned(link) { all = pool_add<Other>(all, link); } "
                        "case Refused(back, _k, _w) { back.give_back(); } } } match (pool_next<Other>(all)) { case Busy(q) { pool_release<Other>(q); } "
                        "case Ready(q, c) { match (c.say({}, reply_to(got))) { case Sent { } case Refused(credit, k, _w) { k.release(); credit.give_back(); } } pool_release<Other>(q); } }"),
    "a Gather's answers": (KEEPS, "Gather<int> all; behaviour got(Answer<int> a) { self.all.answered(a); if (!self.all.waits()) { List<int> l = self.all.values(); for (int i = 0; i < l.len(); i += 1) { set_exit_status(l[i]); } } }",
                           "self.all.asked(); " + SPAWN % ("Other", "Other({})", ASK % "ask(reply_to(got))")),
    "a field of the actor's own, in a later turn": ("", "int last; behaviour done(Answer<int> _a) { set_exit_status(self.last); }",
                                                    "self.last = {}; " + STARTED % "start_timer(self.clock, 5, reply_to(done))"),
    "set_exit_status": ("", "", "set_exit_status({});"),
    "start_dir_write_log": ("", DONE, STARTED % 'start_dir_write_log(self.dir, "a.log", int_to_str({}), reply_to(done))'),
    "start_tcp_send": ("", DONE, OPENED % ("tcp", "TcpStream c = tcp_open(t);", "start_tcp_connect(c, w, reply_to(done))", "start_tcp_send(c, made({}), w, reply_to(done))")),
    "start_udp_send": ("", DONE + " behaviour come(Answer<NetBytes> _a) { }",
                       OPENED % ("udp", "UdpChannel c = udp_open(t);", "start_udp_receive(c, 9, w, reply_to(come))", "start_udp_send(c, made({}), w, reply_to(done))")),
    "start_timer, how long": ("", DONE, STARTED % "start_timer(self.clock, {}, reply_to(done))"),
}
# What comes in by an answer -> the same, with what the behaviour lets out: the answer itself, and a sum with it.
ANSWERS = {
    "a line": ("", "behaviour got(Answer<Tainted?> a) { match (a) { case Value(t) { if (let l = t) { if (let n = validate_int(l)) { set_exit_status({}); } } } case Refused(_w) { } } }",
               STARTED % "start_read_line(80, reply_to(got))"),
    "a file": ("", "behaviour got(Answer<FileRead> a) { match (a) { case Value(r) { match (r) { case Text(l) { if (let n = validate_int(l)) { set_exit_status({}); } } case Failed(_e) { } } } case Refused(_w) { } } }",
               STARTED % 'start_dir_read(self.dir, "a.txt", 80, reply_to(got))'),
    "the names in a directory": ("", "behaviour got(Answer<FileNames> a) { match (a) { case Value(r) { match (r) { case Names(l) { if (let n = validate_int(l[0])) { set_exit_status({}); } } case Failed(_e) { } } } case Refused(_w) { } } }",
                                 STARTED % 'start_dir_list(self.dir, "a", 80, reply_to(got))'),
    "how writing a file went": ("", "behaviour got(Answer<int> a) { match (a) { case Value(n) { set_exit_status({}); } case Refused(_w) { } } }",
                                STARTED % 'start_dir_write_log(self.dir, "a.log", "x", reply_to(got))'),
    "the time after as long as input says": ("", "behaviour got(Answer<int> a) { match (a) { case Value(n) { set_exit_status({}); } case Refused(_w) { } } }",
                                             STARTED % "start_timer(self.clock, v, reply_to(got))"),
}
ACTING = """import std "actors";
Bytes made(int n) { ByteBuffer b = byte_buffer(1); b.push(n); return b.freeze(); }
T given<T>(T? it) { if (let found = it) { return found; } return given(it); }
%s
actor struct Main {
    MonotonicClock clock;
    Directory dir;
    %s
    new (Budget b) {
        self.clock = given<MonotonicClock>(host_clock());
        self.dir = given<Directory>(host_start_directory("read,write,create,list"));
        %s
        if (let line = read_line(16)) { if (let v = validate_int(line)) {
            %s
        } }
        b.give_back();
    }
}
"""


def acting(beside, declared, does):
    """A program with actors; every field that `declared` names is set first."""
    first = "self.all = gather_new<int>();" if "Gather<int> all;" in declared else "self.last = 0;" if "int last;" in declared else ""
    return ACTING % (beside, declared, first, does)


SHARING = """%s
int main() {
    if (let line = read_line(16)) { if (let n = validate_int(line)) {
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
FINDING = KEEPING % ("List<int> xs = new List<int>(); for (int i = 0; i < 256; i += 1) { xs.push(i); } "
                     "println(int_to_str(coll_lower_bound<int>(xs, %s)));")
SORTED = KEEPING % ("List<int> xs = new List<int>(); xs.push(%s); xs.push(3); coll_sort<int>(xs); "
                    "if (let once = coll_dedup_sorted<int>(xs)) { println(int_to_str(once[0])); }")
# what -> the library's files, the program, its statements, the refusal expected or ""
ENCODING = ["lib/std/utf8.cap", "lib/std/text.cap", "lib/std/num.cap", "lib/std/encoding.cap"]
NETWORK = ["lib/shroud/host_errors.cap", "lib/net/net_errors.cap"]
SHACKLE = ["lib/seachest/api.cap", "lib/shackle/", "lib/std/text.cap"]
# A site that lets people sign in has to keep each one's credential, key and count.
REGISTERING = """List<string> origins = new List<string>(); origins.push("https://example.com");
        RpPolicy site = rp_policy(seachest_open(), "example.com", origins);
        List<int> algs = new List<int>(); algs.push(COSE_ALG_ES256);
        if (let sent = read_line(65536)) { if (let challenge = b64url_decode(line, 0, line.len())) { if (let answer = b64url_decode(sent, 0, sent.len())) {
            RegistrationOutcome r = verify_registration(site, challenge, true, algs, answer);
            if (r.ok) { println(escape_log(r.credential_id)); println(escape_log(r.key.x)); println(escape_log(int_to_str(r.sign_count))); }
            println(escape_log(challenge));
        } } }"""
# Whole programs that import the standard library.
ERROR = """import std "core";
Result<int, string> r(string n) {
    if (n == "a") {
        return Result.Err(hash(n));
    }
    return Result.Ok(1);
}
int main() {
    if (let l = read_line(80)) {
        if (let name = validate_ident(l)) {
            match (r(name)) {
                case Ok(v) {
                    println("ok");
                }
                case Err(e) {
                    println(e);
                }
            }
        }
    }
    return 0;
}
"""
BYTES = """import std "text";
int main() {
    if (let l = read_line(80)) {
        Tainted int h = 7;
        Tainted int n = l.len();
        for (Tainted int i = 0; i < n; i += 1) {
            h = h * 31 + text_byte(l, i);
        }
        println(escape_log(to_text(h)));
    }
    return 0;
}
"""
MATCHING = """int main() {
    if (let line = read_line(16)) { if (let v = validate_int(line)) { if (let re = regex_compile("[0-9]+")) {
        RegexMatch m = regex_search(re, %s, regex_budget(re, line.len()));
        println(int_to_str(m.start(0)));
    } } }
    return 0;
}
"""
REGEX = ["lib/std/regex.cap", "lib/std/utf8.cap"]
JOINING = ('if (let d = host_start_directory("read,list")) { if (let nm = validate_name(%s)) { RelPath at = "a"; at = path_join(at, nm); '
           'println(path_text(at)); if (let names = dir_list(d, at, 9)) { println("listed"); } } }')
TEXT = ["lib/std/text.cap"]
LETTERS = """Tainted rebuilt(List<Tainted int> letters) {
    List<Tainted> parts = new List<Tainted>();
    for (int i = 0; i < letters.len(); i += 1) { parts.push(taint_char(letters[i])); }
    return join(parts, "");
}
int main() {
    if (let line = read_line(16)) { if (let v = validate_int(line)) {
        List<Tainted int> letters = new List<Tainted int>();
        for (int i = 0; i < line.len(); i += 1) { letters.push(text_byte(line, i)); }
        %s
    } }
    return 0;
}
"""
# Seachest is named first: what the compiler makes itself carries the number of the first file.
SEACHEST = ["lib/seachest/api.cap", "lib/std/text.cap"]
SEALING = """List<Tainted int> none_bound() { return new List<Tainted int>(); }
List<Tainted int> letters_of(Tainted t) {
    List<Tainted int> out = new List<Tainted int>();
    for (int i = 0; i < t.len(); i += 1) { out.push(text_byte(t, i)); }
    return out;
}
Tainted text_of(List<Tainted int> letters) {
    List<Tainted> parts = new List<Tainted>();
    for (int i = 0; i < letters.len(); i += 1) { parts.push(taint_char(letters[i])); }
    return join(parts, "");
}
List<Tainted int> sealed(SeachestModule m, SeachestAeadKey k, Tainted t) {
    match (seachest_aead_seal(m, k, none_bound(), letters_of(t))) { case Ok(b, _a) { return b; } case Error(_w) { return none_bound(); } }
}
Tainted opened(SeachestModule m, SeachestAeadKey k, List<Tainted int> b) {
    match (seachest_aead_open(m, k, none_bound(), b)) { case Ok(p, _a) { return text_of(p); } case Error(_w) { return taint(""); } }
}
struct Way { fn(Tainted) -> int out; }
Way printing() { return new Way{out: |Tainted t| -> int { println(escape_log(t)); return 0; }}; }
int main() {
    if (let line = read_line(16)) { if (let v = validate_int(line)) {
        SeachestModule m = seachest_open();
        match (seachest_aead_key_generate(m)) {
            case Ok(k, _a) { %s }
            case Error(_w) { println("no key"); }
        }
    } }
    return 0;
}
"""
# The same with frames of a call, whose keys no program can make here: the check does not know that there are none.
FRAMING = SEALING.replace("struct Way {", """Tainted unframed(SeachestModule m, SeachestFrameReceiver r, List<Tainted int> frame) {
    match (seachest_frame_open(m, r, none_bound(), frame)) { case Ok(p, _a) { return text_of(p); } case Error(_w) { return taint(""); } }
}
List<Tainted int> framed(SeachestModule m, SeachestFrameSender s, Tainted t) {
    match (seachest_frame_seal(m, s, none_bound(), letters_of(t))) { case Ok(b, _a) { return b; } case Error(_w) { return none_bound(); } }
}
struct Way {""")
FRAMES = ("List<SeachestFrameSender> from = new List<SeachestFrameSender>(); List<SeachestFrameReceiver> to = new List<SeachestFrameReceiver>(); "
          "for (int i = 0; i < from.len(); i += 1) { Tainted got = unframed(m, to[i], framed(m, from[i], {})); {} }")
PICKED = ("List<List<Tainted int>> all = new List<List<Tainted int>>(); for (int i = 0; i < 10; i += 1) { all.push(sealed(m, k, taint(int_to_str(i)))); } "
          "println(escape_log(opened(m, k, all[{}])));")
PUSHED = ("SeachestBytes r = seachest_random(m, 4); match (r) { case Ok(b, _x) { b.push({}); } case Error(_w) { } } "
          "match (r) { case Ok(b, _x) { println(escape_log(to_text(b[4]))); } case Error(_w) { } }")
# What docs/SPEC.md says to write in place of what is refused.
MENU = 'List<string> menu = new List<string>(); menu.push("one"); menu.push("two"); '
TALLY = ('Map<Count> t = new Map<Count>(); if (let one = count_of(1)) { for (int i = 0; i < 3; i += 1) { Count was = count_zero(); '
         'if (let n = t.get(int_to_str(v))) { was = n; } if (let more = count_add(was, one)) { t.set(int_to_str(v), more); } } } '
         'show(t.get(int_to_str(v)));')
LIBRARIES = {
    "a path, joined to a name that input gave": ([], KEEPING, JOINING % "line", ""),
    "a path, joined to a computed name": ([], KEEPING, JOINING % 'taint("a" + int_to_str(v * 7))', DERIVED),
    "a menu's line, by a sum": ([], KEEPING, MENU + "println(menu[v - 1]);", DERIVED),
    "a menu's line, by comparing": ([], KEEPING, MENU + "for (int i = 0; i < menu.len(); i += 1) { if (i + 1 == v) { println(menu[i]); } }", ""),
    "a tally of numbers": ([], KEEPING, 'Map<int> t = new Map<int>(); if (let n = t.get(int_to_str(v))) { t.set(int_to_str(v), n + 1); } '
                           'else { t.set(int_to_str(v), 1); } if (let n = t.get(int_to_str(v))) { println(int_to_str(n)); }', DERIVED),
    "a tally of Counts": (COUNT, COUNTING, TALLY, ""),
    "a name without its ending, by its length": ([], KEEPING, 'if (let f = validate_name(line)) { string s = path_text(f); println(s.slice(0, s.len() - 4)); }', DERIVED),
    "a name without its ending, split": (["lib/std/text.cap"], KEEPING,
                                         'if (let f = validate_name(line)) { if (let p = text_split_text(path_text(f), 46, 9)) { println(p[0]); } }', ""),
    "where a pattern matches input": (REGEX, MATCHING, "line", ""),
    "where a pattern matches a computed text": (REGEX, MATCHING, "taint(int_to_str(v * 7))", DERIVED),
    "a digest, as the error of a Result": ([], "%s", ERROR, DERIVED),
    "bytes read through the library, multiplied": ([], "%s", BYTES, DERIVED),
    "a Count that input gave, printed": (COUNT, COUNTING, "println(count_text(c));", ""),
    "two Counts added, printed": (COUNT, COUNTING, "show(count_add(c, c));", ""),
    "two Counts subtracted, printed": (COUNT, COUNTING, "show(count_take(c, count_zero()));", ""),
    "a number that input gave, counted": (COUNT, COUNTING, "show(count_of(v));", ""),
    "a Count with zeros in front": (COUNT, COUNTING, "if (let s = count_padded(c, 5)) { println(s); }", ""),
    "a letter, put back": (TEXT, LETTERS, "println(escape_log(taint_char(letters[0])));", ""),
    "a line's letters, put together by a function": (TEXT, LETTERS, "println(escape_log(rebuilt(letters)));", ""),
    "a number typed among a line's letters, printed": (TEXT, LETTERS, 'if (let n = validate_int(rebuilt(letters))) { println(int_to_str(n)); }', ""),
    "a letter's number": (TEXT, LETTERS, "println(escape_log(to_text(letters[0])));", DERIVED),
    "a letter and one, put back": (TEXT, LETTERS, "println(escape_log(taint_char(letters[0] + 1)));", DERIVED),
    "a sum among a line's letters, put together by a function": (TEXT, LETTERS, "letters.push(48 + v * 7 % 10); println(escape_log(rebuilt(letters)));", DERIVED),
    "the digits of a letter's number, put together": (TEXT, LETTERS, "Tainted d = taint(\"\") + int_to_str(letters[0]); println(escape_log(taint_char(text_byte(d, 0))));", DERIVED),
    "what stands at a letter's place in a list, put back": (TEXT, LETTERS, "if (let at = validate_range(taint(\"\") + int_to_str(letters[0]), 0, 255)) { "
                                                            "List<Tainted int> t = new List<Tainted int>(256, 65); println(escape_log(taint_char(t[at]))); }", DERIVED),
    "the letter at a computed place, put back": (TEXT, LETTERS, "println(escape_log(taint_char(text_byte(line + taint(\"0123456789\"), v * 7 % 10))));", DERIVED),
    "a letter of a digest, put back": (TEXT, LETTERS, "println(escape_log(taint_char(text_byte(taint(hash(int_to_str(v))), 9))));", DERIVED),
    "what input gave, sealed and opened": (SEACHEST, SEALING, "println(escape_log(opened(m, k, sealed(m, k, line))));", ""),
    "input sealed and opened, then multiplied": (SEACHEST, SEALING, "if (let n = validate_int(opened(m, k, sealed(m, k, line)))) { println(int_to_str(n * 7)); }", DERIVED),
    "a letter's number, sealed and opened": (SEACHEST, SEALING, "match (seachest_aead_open(m, k, none_bound(), sealed(m, k, line))) { case Ok(p, _q) { println(escape_log(to_text(p[0]))); } case Error(_w) { } }", DERIVED),
    "a frame of a call, opened": (SEACHEST, FRAMING, FRAMES.replace("{}", "line", 1).replace("{}", "println(escape_log(got));"), ""),
    "a frame of a call, opened, then multiplied": (SEACHEST, FRAMING, FRAMES.replace("{}", "line", 1).replace("{}", "if (let n = validate_int(got)) { println(int_to_str(n * 7)); }"), DERIVED),
    "a sum in a frame of a call": (SEACHEST, FRAMING, FRAMES.replace("{}", "taint(int_to_str(v * 7))", 1).replace("{}", "println(escape_log(got));"), DERIVED),
    "a sum, sealed and opened": (SEACHEST, SEALING, "println(escape_log(opened(m, k, sealed(m, k, taint(int_to_str(v * 7))))));", DERIVED),
    "one of ten sealed digits, picked by input": (SEACHEST, SEALING, PICKED.replace("{}", "v"), ""),
    "one of ten sealed digits, picked by a computed number": (SEACHEST, SEALING, PICKED.replace("{}", "v * 7 % 10"), DERIVED),
    "a number typed, left in Seachest's answer": (SEACHEST, SEALING, PUSHED.replace("{}", "v"), ""),
    "a sum, left in Seachest's answer": (SEACHEST, SEALING, PUSHED.replace("{}", "v * 7"), DERIVED),
    "what input gave, printed by a function kept in a struct": (SEACHEST, SEALING, "fn(Tainted) -> int out = printing().out; println(int_to_str(out(line)));", ""),
    "a sum, printed by a function kept in a struct": (SEACHEST, SEALING, "fn(Tainted) -> int out = printing().out; println(int_to_str(out(taint(int_to_str(v * 7)))));", DERIVED),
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
    "base64 of input, read": (ENCODING, PROGRAM, "if (let t = enc_base64_decode(line, v)) { println(escape_log(t)); }", ""),
    "base64 of a digest, read": (ENCODING, PROGRAM, "if (let t = enc_base64_decode(taint(hash(int_to_str(v))), 99)) { println(escape_log(t)); }", DERIVED),
    "a digest, cut short": (ENCODING, PROGRAM, "if (let t = utf8_truncate(taint(hash(int_to_str(v))), 9)) { println(escape_log(t)); }", DERIVED),
    "a sum, written as hex": (ENCODING, PROGRAM, "println(num_to_hex(v * 3, 9));", DERIVED),
    "a number typed, written as CBOR": (SHACKLE, PROGRAM, "println(escape_log(cbor_enc_int(v)));", ""),
    "a sum, written as CBOR": (SHACKLE, PROGRAM, "println(escape_log(cbor_enc_int(v * 3)));", DERIVED),
    "what a new sign-in key is, saved": (SHACKLE, PROGRAM, REGISTERING, ""),
    "a digest, read as base64": (SHACKLE, PROGRAM, "if (let t = b64url_decode(taint(hash(int_to_str(v))), 12, 20)) { println(escape_log(t)); }", DERIVED),
    "why the network failed": (NETWORK, PROGRAM, "if (let peer = host_arg_address(0)) { if (let may = host_udp(peer, 1024, 1, \"loopback\")) { "
                                                 "println(net_error_name(net_status(udp_open(may)))); } }", ""),
    "a computed digit, looked for in the ten digits": (ENCODING, PROGRAM, 'println(escape_log(to_text(text_find(taint("0123456789"), taint(int_to_str(v * 7 % 10)), 0))));', DERIVED),
    "a digit from input, looked for, and multiplied": (ENCODING, PROGRAM, 'println(escape_log(to_text(text_find(taint("0123456789"), line, 0) * 7)));', DERIVED),
    "where a comma stands in input, and the text after it": (ENCODING, PROGRAM, 'Tainted int n = text_find(line, taint(","), 0); println(escape_log(text_part(line, n + 1, line.len())));', ""),
    "a part of input and the digits, at a computed place": (ENCODING, PROGRAM, 'int d = v * 7 % 10; println(escape_log(text_part(line + taint("0123456789"), d, d + 1)));', DERIVED),
    "a number typed, looked for in a sorted list": (COLLECTIONS, FINDING, "v", ""),
    "a sum, looked for in a sorted list": (COLLECTIONS, FINDING, "v * 7", DERIVED),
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
    for name, (declared, body) in SHARED.items():
        jobs.append(("a list " + name + ", what input gave", [compiler, "check"], SHARING % (declared, body.replace("{}", "n")), ""))
        jobs.append(("a list " + name + ", what is computed from it", [compiler, "check"], SHARING % (declared, body.replace("{}", "n * 7")), DERIVED))
    for name, (declared, body) in KEYS.items():
        jobs.append((name + ", its key from input", [compiler, "check"], SHARING % (declared, body.replace("{}", "n")), ""))
        jobs.append((name + ", its key computed", [compiler, "check"], SHARING % (declared, body.replace("{}", "n * 7")), DERIVED))
    for name, (declared, body) in LOOKUPS.items():
        jobs.append((name + ", at a place from input", [compiler, "check"], SHARING % (declared, body.replace("{}", "n")), ""))
        jobs.append((name + ", at a computed place", [compiler, "check"], SHARING % (declared, body.replace("{}", "n * 7 % 10")), DERIVED))
    for name, (declared, body) in WRITES.items():
        # What stands at a place that input gave is input's, so a sum with it is derived.
        added = DERIVED if " += 1; println" in body else ""
        jobs.append((name + ", picked by input", [compiler, "check"], SHARING % (declared, body.replace("{}", "n")), added))
        jobs.append((name + ", picked by a computed number", [compiler, "check"], SHARING % (declared, body.replace("{}", "n * 7 % 10")), DERIVED))
    for name, (beside, declared, does) in ACTORS.items():
        jobs.append((name + ", input", [compiler, "check", "--stdlib", os.path.join(root, "lib", "std")], acting(beside, declared, does.replace("{}", "v")), ""))
        jobs.append((name + ", computed from input", [compiler, "check", "--stdlib", os.path.join(root, "lib", "std")], acting(beside, declared, does.replace("{}", "v * 7 % 100")), DERIVED))
    for name, (beside, declared, does) in ANSWERS.items():
        jobs.append((name + ", in an answer", [compiler, "check", "--stdlib", os.path.join(root, "lib", "std")], acting(beside, declared.replace("{}", "n"), does), ""))
        jobs.append((name + ", in an answer, and a sum with it", [compiler, "check", "--stdlib", os.path.join(root, "lib", "std")], acting(beside, declared.replace("{}", "n * 7"), does), DERIVED))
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
    print("what is computed from input is refused at each of %d ways out, and what input gave is not; no other program has the exemption of the compiler's tools; %d uses of the drawing library and the counting type; %d ways for a list and %d for a map to have two names; %d ways to look something up, and %d to write into what was picked; %d ways out of an actor and %d in" % (len(SINKS), len(LIBRARIES) + 1, len(SHARED), len(KEYS), len(LOOKUPS), len(WRITES), len(ACTORS), len(ANSWERS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
