#!/usr/bin/env python3
"""Inheriting changes no authorisation decision. Usage: tests/inheritance/authorisation.py CAPSTANC

Each case is one public or protected route (or data behind it) written twice, with a parent inherited and
with the same parent held in a field. For each rule of interface I05 section 4.5 (R1 entry points, R2
critical effects, R3 data, L1 and L2 labels) there is a case that is accepted and one that is refused,
and the two ways of writing it must be treated alike: both accepted, or both refused under the same code.
"""

import os
import re
import subprocess
import sys
import tempfile

COMMON = """struct Request { string user; int id; }
struct HomeArgs { string user; }
HomeArgs? load_home(Request r) { return new HomeArgs{user: r.user}; }
"""
MAIN = "int main() { return 0; }\n"
PUBLIC = 'public policy Anyone(string user) { return true; }\nroute GET "/" public policy Anyone load load_home handle home;\n'
# What one requester left behind, handed to another.
REMEMBERED = """const List<string> SEEN = new List<string>();
policy NonEmpty(string u) { return u.len() > 0; }
protected(NonEmpty) string all(Grant<NonEmpty> g, string u) { SEEN.push(u); return join(SEEN, ","); }
string seen(string user) { if (let g = authorize NonEmpty(user)) { return all(g, user); } return ""; }
test "d" { assert_denied NonEmpty(""); }
"""

# (rule, the code it is refused under or None, the inherited way, the held way)
CASES = [
    ("R1", None,
     """open struct Base { public int id; }
struct Staff extends Base { public bool admin; }
struct ShowArgs { Staff s; }
policy Admin(Staff s) { return s.admin && s.id > 0; }
ShowArgs? find(Request r) { return new ShowArgs{s: new Staff{Base: new Base{id: r.id}, admin: true}}; }
protected(Admin) string show(Grant<Admin> g, Staff s) { return int_to_str(s.id); }
route GET "/staff" policy Admin load find handle show;
test "d" { assert_denied Admin(new Staff{Base: new Base{id: 0}, admin: true}); }
""",
     """struct Base { public int id; }
struct Staff { public Base held; public bool admin; }
struct ShowArgs { Staff s; }
policy Admin(Staff s) { return s.admin && s.held.id > 0; }
ShowArgs? find(Request r) { return new ShowArgs{s: new Staff{held: new Base{id: r.id}, admin: true}}; }
protected(Admin) string show(Grant<Admin> g, Staff s) { return int_to_str(s.held.id); }
route GET "/staff" policy Admin load find handle show;
test "d" { assert_denied Admin(new Staff{held: new Base{id: 0}, admin: true}); }
"""),
    ("R1", "CWE-862",
     """open struct Base { public int id; }
struct Staff extends Base { public bool admin; }
struct ShowArgs { Staff s; }
policy Admin(Staff s) { return s.admin; }
ShowArgs? find(Request r) { return new ShowArgs{s: new Staff{Base: new Base{id: r.id}, admin: true}}; }
string show(Staff s) { return int_to_str(s.id); }
route GET "/staff" policy Admin load find handle show;
test "d" { assert_denied Admin(new Staff{Base: new Base{id: 0}, admin: false}); }
""",
     """struct Base { public int id; }
struct Staff { public Base held; public bool admin; }
struct ShowArgs { Staff s; }
policy Admin(Staff s) { return s.admin; }
ShowArgs? find(Request r) { return new ShowArgs{s: new Staff{held: new Base{id: r.id}, admin: true}}; }
string show(Staff s) { return int_to_str(s.held.id); }
route GET "/staff" policy Admin load find handle show;
test "d" { assert_denied Admin(new Staff{held: new Base{id: 0}, admin: false}); }
"""),
    ("R2", None,
     PUBLIC + """public open struct Base { public int id; int next() { return self.id + 1; } Self up() { self.id += 1; return self; } }
public struct Page extends Base { public string title; }
string home(string user) { Page p = new Page{Base: new Base{id: 1}, title: "t"}; return int_to_str(p.up().next()); }
""",
     PUBLIC + """public struct Base { public int id; int next() { return self.id + 1; } Base up() { self.id += 1; return self; } }
public struct Page { public Base held; public string title; }
Page up(Page p) { p.held.up(); return p; }
string home(string user) { Page p = new Page{held: new Base{id: 1}, title: "t"}; return int_to_str(up(p).held.next()); }
"""),
    ("R2", "CWE-306",
     PUBLIC + """public open struct Base { public int id; int wipe() { sql_query("DELETE FROM records"); return self.id; } }
public struct Page extends Base { public string title; }
string home(string user) { return int_to_str(new Page{Base: new Base{id: 1}, title: "t"}.wipe()); }
""",
     PUBLIC + """public struct Base { public int id; int wipe() { sql_query("DELETE FROM records"); return self.id; } }
public struct Page { public Base held; public string title; }
string home(string user) { return int_to_str(new Page{held: new Base{id: 1}, title: "t"}.held.wipe()); }
"""),
    ("R2, offered", "CWE-306",
     PUBLIC + """public open struct Base { public int id; Self wipe() { sql_query("DELETE FROM records"); return self; } }
public opaque struct Page extends Base offering wipe { int n; }
string home(string user) { new Page{Base: new Base{id: 1}, n: 1}.wipe(); return "ok"; }
""",
     PUBLIC + """public struct Base { public int id; Base wipe() { sql_query("DELETE FROM records"); return self; } }
public opaque struct Page { Base held; int n; Page wipe() { self.held.wipe(); return self; } }
string home(string user) { new Page{held: new Base{id: 1}, n: 1}.wipe(); return "ok"; }
"""),
    ("R3", "CWE-862",
     PUBLIC + """open struct Base { public int id; }
struct Card extends Base { public int pin; }
const Card CARD = new Card{Base: new Base{id: 5}, pin: 1};
string home(string user) { return int_to_str(CARD.id); }
""",
     PUBLIC + """struct Base { public int id; }
struct Card { public Base held; public int pin; }
const Card CARD = new Card{held: new Base{id: 5}, pin: 1};
string home(string user) { return int_to_str(CARD.held.id); }
"""),
    ("R3, made in the handler", "CWE-862",
     PUBLIC + """open struct Base { public int id; int show() { return self.id; } }
struct Card extends Base { public int pin; }
string home(string user) { return int_to_str(new Card{Base: new Base{id: 5}, pin: 1}.show()); }
""",
     PUBLIC + """struct Base { public int id; int show() { return self.id; } }
struct Card { public Base held; public int pin; }
string home(string user) { return int_to_str(new Card{held: new Base{id: 5}, pin: 1}.held.show()); }
"""),
    ("L1", "CWE-862",
     PUBLIC + """public open struct Base { public string note; }
public struct Page extends Base { public int id; }
string home(string user) { return "ok"; }
int main() { Page p = new Page{Base: new Base{note: ""}, id: 1}; if (let t = read_line(9)) { if (let v = validate_ident(t)) { p.note = v; } } return 0; }
""",
     PUBLIC + """public struct Base { public string note; }
public struct Page { public Base held; public int id; }
string home(string user) { return "ok"; }
int main() { Page p = new Page{held: new Base{note: ""}, id: 1}; if (let t = read_line(9)) { if (let v = validate_ident(t)) { p.held.note = v; } } return 0; }
"""),
    ("L2", None,
     PUBLIC + """public open struct Base { public string note; }
public struct Page extends Base { public int id; }
Page home(string user) { return new Page{Base: new Base{note: user}, id: 1}; }
""",
     PUBLIC + """public struct Base { public string note; }
public struct Page { public Base held; public int id; }
Page home(string user) { return new Page{held: new Base{note: user}, id: 1}; }
"""),
    ("L2", "CWE-862",
     PUBLIC + REMEMBERED + """public open struct Base { public int id; string note(string user) { return seen(user); } }
public struct Page extends Base { public string title; }
string home(string user) { return new Page{Base: new Base{id: 1}, title: "t"}.note(user); }
""",
     PUBLIC + REMEMBERED + """public struct Base { public int id; string note(string user) { return seen(user); } }
public struct Page { public Base held; public string title; }
string home(string user) { return new Page{held: new Base{id: 1}, title: "t"}.held.note(user); }
"""),
]


def codes(compiler, tmp, source):
    path = os.path.join(tmp, "case.cap")
    with open(path, "w", encoding="utf-8") as f:
        f.write(COMMON + source + ("" if "int main()" in source else MAIN))
    p = subprocess.run([compiler, "build", path, "-o", os.path.join(tmp, "out.c")], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=120, check=False)
    return p.returncode, sorted(set(re.findall(r"error\[([\w-]+)\]", p.stdout))), p.stdout


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        for rule, want, inherited, held in CASES:
            a, b = codes(argv[1], tmp, inherited), codes(argv[1], tmp, held)
            expected = (0, []) if want is None else (1, [want])
            for how, got in (("inherited", a), ("held", b)):
                if got[:2] != expected:
                    bad.append("%s, %s: expected %s, got status %d %s\n%s" % (rule, how, want or "acceptance", *got))
    if bad:
        print("\n".join(bad))
        return 1
    print("inheritance: %d authorisation cases are decided alike, inherited or held" % len(CASES))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
