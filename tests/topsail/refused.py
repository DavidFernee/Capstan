"""Changes to tests/topsail/routes.cap that must not compile, and what the compiler says of each.

    python3 -I tests/topsail/refused.py
"""

import concurrent.futures
import glob
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE = "tests/topsail/routes.cap"
RUN = "TopsailAnswer answer = run_routes(r);"
CHANGES = [
    ("a handler that answers a GET by acting", "    print(\" ran\");\n    List<TopsailPart>", "    exit(1);\n    List<TopsailPart>", "[CWE-650]", "exit()"),
    ("a handler that acts with another grant", "    print(\" ran\");\n    List<TopsailPart> to = new List<TopsailPart>();",
     "    if (let g = authorize MayRead(\"a\", \"a\")) { stop(g, \"a\", \"a\"); }\n    List<TopsailPart> to = new List<TopsailPart>();",
     "[CWE-650]", "exit()"),
    ("a handler that runs the routes again", "TopsailAnswer go(Grant<MayGo> _g, string where) {\n",
     "TopsailAnswer go(Grant<MayGo> _g, string where) {\n    if (let q = topsail_request(topsail_never()).request) { return run_routes(q); }\n", "[CWE-650]", "run_routes()"),
    ("a loader that runs the routes", "GoArgs? load_go(TopsailRequest r) {", "GoArgs? load_go(TopsailRequest r) { TopsailAnswer _x = run_routes(r); ", "[CWE-862]", "runs before the access check"),
    ("a way that changes something", "route GET \"/go/{where}\"", "route POST \"/go/{where}\"", "[CWE-352]", "route POST /go/{where} can't be run yet"),
    ("text as a page", "Html<Document> front() {\n    print(\" ran\");", "string front() { return \"<p>\"; }\nHtml<Document> old_front() {", "error", "must give Html<Document> or TopsailAnswer"),
    ("a request that is not Topsail's", RUN, "TopsailAnswer answer = run_routes(7);", "error", "run_routes()"),
    ("the compiler's own name", RUN, "TopsailAnswer answer = $routes(r);", "error", "unexpected"),
    ("a function of that name", "int main() {", "int run_routes() { return 1; }\n\nint main() {", "[CWE-694]", "run_routes"),
    ("a closure of that name", RUN, "fn(TopsailRequest) -> TopsailAnswer run_routes = |TopsailRequest _r| -> TopsailAnswer { return topsail_not_found(); };\n                " + RUN, "[CWE-694]", "run_routes"),
    ("a parameter of that name", "string? word(Bytes said) {", "string? word(Bytes said, int run_routes) {", "[CWE-694]", "run_routes"),
    ("a case of that name", "case Err(_e) { return topsail_refusal(500); }", "case Err(run_routes) { return topsail_refusal(500); }", "[CWE-694]", "run_routes"),
    ("no route at all", None, None, "error", "declares none"),
    ("a handler with no protection", "protected(MayGo) TopsailAnswer go(Grant<MayGo> _g, string where)", "TopsailAnswer go(string where)", "[CWE-862]", "must be protected(MayGo)"),
    ("another file's own loader", "policy MayGo load load_go handle go;", "policy MayGo load kept_load handle go;", "[CAP-PRIVATE]", "kept_load"),
    ("another topsail_is", None, "topsail_is", "routes.cap", "needs Topsail in the program, as it is"),
    ("a sealed answer handed on", "struct GoArgs { string where; }", None, "[CAP-PRIVATE]", "field 'where' of GoArgs is private"),
]
SEALED = "// Another file's struct, whose fields are its own.\nexport opaque struct GoArgs { string where; }\n\nexport GoArgs go_args(string where) { return new GoArgs{where: where}; }\n"
KEPT = "// Another file's loader, which it doesn't export.\nexport struct KeptArgs { string where; }\n\nKeptArgs? kept_load(TopsailRequest _r) { return none; }\n"


def refused(change):
    what, old, new, code, said = change
    with open(os.path.join(ROOT, SITE), encoding="utf-8") as f:
        text = f.read()
    files = ["tests/net/calls.cap", *sorted(glob.glob("lib/topsail/*.cap", root_dir=ROOT))]
    with tempfile.TemporaryDirectory() as d:
        if old is None and new:
            files.remove("lib/topsail/route.cap")
            text += "\nbool topsail_is(TopsailRequest _r) { return false; }\n"
        elif old is None:
            text = "\n".join(line for line in text.split("\n") if not line.startswith("route "))
        else:
            assert text.count(old) == 1, f"{what}: the text to change is not there once"
            text = text.replace(old, new or "")
        if new is None and old:
            text = text.replace("new GoArgs{where: where}", "go_args(where)")
            with open(f"{d}/sealed.cap", "w", encoding="utf-8") as f:
                f.write(SEALED)
            files.append(f"{d}/sealed.cap")
        if "kept_load" in text:
            # The first file named must lend nothing to the function that the compiler writes: here it is the loader's own.
            with open(f"{d}/kept.cap", "w", encoding="utf-8") as f:
                f.write(KEPT)
            files.insert(0, f"{d}/kept.cap")
        text += "\nprotected(MayRead) void stop(Grant<MayRead> _g, string _who, string _name) { exit(1); }\n"
        text += "\nTopsailReader topsail_never() { while (true) { } }\n"
        with open(f"{d}/routes.cap", "w", encoding="utf-8") as f:
            f.write(text)
        got = subprocess.run([f"{ROOT}/bin/capstan", "check", *files, f"{d}/routes.cap"], cwd=ROOT, capture_output=True, text=True, check=False)
    out = got.stdout + got.stderr
    errors = [line for line in out.split("\n") if ": error" in line]
    good = got.returncode == 1 and any(code in e and said in e for e in errors) and "the actor runtime" not in out and "runtime check" not in out
    return good, what, errors[:3] or out[:300]


# Without a route the name run_routes is a program's own.
OWN = "int twice(int run_routes) { return run_routes * 2; }\n\nint main() {\n    fn(int) -> int run_routes = |int x| x + 1;\n    println(int_to_str(run_routes(3) + twice(2)));\n    return 0;\n}\n"
# A handler may have the names that the compiler's function would like for itself.
NAMES = (("load_go", "router_a"), ("front", "router_r"), ("note_data", "router_g"))


def kept():
    with tempfile.TemporaryDirectory() as d:
        with open(f"{d}/own.cap", "w", encoding="utf-8") as f:
            f.write(OWN)
        got = subprocess.run([f"{ROOT}/bin/capstan", "run", f"{d}/own.cap"], cwd=ROOT, capture_output=True, text=True, check=False)
        assert got.stdout == "8\n", got
        with open(os.path.join(ROOT, SITE), encoding="utf-8") as f:
            text = f.read()
        for old, new in NAMES:
            text = re.sub(rf"\b{old}\b", new, text)
        with open(f"{d}/routes.cap", "w", encoding="utf-8") as f:
            f.write(text)
        files = ["tests/net/calls.cap", *sorted(glob.glob("lib/topsail/*.cap", root_dir=ROOT)), f"{d}/routes.cap"]
        got = subprocess.run([f"{ROOT}/bin/capstan", "check", *files], cwd=ROOT, capture_output=True, text=True, check=False)
        assert got.returncode == 0, got


def main():
    kept()
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        said = list(pool.map(refused, CHANGES))
    for good, what, errors in said:
        if not good or "-v" in sys.argv:
            print("ok  " if good else "FAIL", what, errors)
    if not all(good for good, *_ in said):
        sys.exit(1)
    print(f"Topsail's routes: {len(said)} ways round them don't compile")


main()
