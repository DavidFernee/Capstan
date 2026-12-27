"""Exercise the opt-in aggregate CLI; explicitly probe the complete production compiler.

Three fixtures hold exact text of compiler/ast.cap with a test's main() after it. A copy of the
compiler's code in another program has none of the compiler's authority (IMPLICIT-FLOW-V0.1 R1,
decision 16): the driver refuses it, which this test checks first. To run the exact text all the
same, the test builds a driver of its own from a privileged table that also pins those three
fixtures (pinned_driver). No table that is built or released pins them.

The driver is C-hosted. This test is not S1 evidence.
"""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

SOURCE_FILES = (
    "compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap",
    "compiler/checker.cap", "compiler/ranges.cap", "compiler/codegen.cap", "compiler/native.cap", "compiler/native_arm.cap", "compiler/native_schooner.cap", "compiler/native_schooner_arm.cap", "compiler/native_mac.cap",
    "compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap",
    "compiler/privileged_pin.cap", "build/privileged_table.cap", "compiler/authority_production.cap", "compiler/main.cap",
)

def run(root, cli, output, *files):
    return subprocess.run(
        [str(cli), "native", "--direct", "--direct-aggregate",
         "--root", str(root), "-o", str(output), *files],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300,
    )

def pinned_driver(repo, where, fixtures):
    """bin/capstan-test over this repository, with a table that also pins `fixtures` as compiler text."""
    shutil.copytree(repo / "bin", where / "bin")
    (where / "build").mkdir()
    for entry in repo.iterdir():
        if entry.name not in ("bin", "build", ".git"):
            (where / entry.name).symlink_to(entry)
    for entry in (repo / "build").iterdir():
        if entry.name != "privileged_table.cap":
            (where / "build" / entry.name).symlink_to(entry)
    pinned = []
    for i, text in enumerate(fixtures):
        path = where / ("pinned%d.cap" % i)
        path.write_text(text)
        pinned.append(str(path))
    subprocess.run([sys.executable, "-I", str(repo / "tools/privileged_table.py"),
                    str(where / "build/privileged_table.cap"), "--compiler", *pinned],
                   cwd=repo, check=True, stdout=subprocess.PIPE)
    return where / "bin/capstan-test"

def main():
    repo = Path(sys.argv[1]).resolve()
    # --direct and --direct-aggregate are offered only by the test toolchain (bin/capstan-test).
    cli = repo / "bin/capstan-test"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "fixture.cap"
        helper = root / "helper.cap"
        out = root / "program"
        helper.write_text("export struct Item { int value; }\nexport int get(Item x) { return x.value; }\n")
        source.write_text('import "helper.cap";\nint main() { Item x = new Item{value: 42}; return get(x); }\n')
        p = run(root, cli, out, "fixture.cap")
        assert p.returncode == 0, p.stdout.decode(errors="replace")
        raw = out.read_bytes()
        assert raw.startswith(b"\x7fELF") and os.access(out, os.X_OK)
        q = subprocess.run([str(out)], capture_output=True, timeout=5)
        assert (q.returncode, q.stdout, q.stderr) == (0, struct.pack("<q",42), b"")
        original = raw
        source.write_text("int main() { return true; }\n")
        p = run(root, cli, out, "fixture.cap")
        assert p.returncode != 0 and out.read_bytes() == original, p.stdout
        source.write_text("int main() { return 1; }\n")
        p = run(root, cli, out, "../fixture.cap")
        assert p.returncode != 0 and out.read_bytes() == original, p.stdout

        # Exercise the production layouts and functions with all six Diag fields observable.
        ast = (repo / "compiler/ast.cap").read_text()
        # Start at the beginning of Diag's line, so its `export` comes too.
        declarations = ast[ast.rindex("\n", 0, ast.index("struct Diag {")) + 1:ast.index("void error_at(")]
        source.write_text(declarations + """
int main() {
    Ctx c = new Ctx{files: new List<string>(), sources: new List<Tainted>(), diags: new List<Diag>(), release: false, strict: true, keep_checks: false, seachest_tests: false};
    report(c, 2, 42, true, "FIRST", "message");
    report_at(c, 3, 7, 9, false, "SECOND", "another");
    if (c.diags.len() != 2) { return 1; }
    Diag a = c.diags[0];
    Diag b = c.diags[1];
    if (a.file != 2 || a.line != 42 || a.col != 0 || !a.error || a.code != "FIRST" || a.msg != "message") { return 2; }
    if (b.file != 3 || b.line != 7 || b.col != 9 || b.error || b.code != "SECOND" || b.msg != "another") { return 3; }
    return 42;
}
""")
        p = run(root, cli, out, "fixture.cap")
        assert p.returncode == 0, p.stdout.decode(errors="replace")
        q = subprocess.run([str(out)], capture_output=True, timeout=5)
        assert (q.returncode, q.stdout, q.stderr) == (0, struct.pack("<q", 42), b""), q

        # Production source_excerpt is the next real compiler admission
        # boundary. Read the exact function and record declarations, not
        # a hand-written equivalent. This deliberately scoped probe is
        # supplementary; the full compiler probe below remains mandatory.
        excerpt = ast[ast.index("LogText? source_excerpt("):ast.index("int error_count(")]
        assert excerpt.count("LogText? source_excerpt(") == 1
        excerpt_fixture = declarations + excerpt + r"""
int main() {
    Ctx c = new Ctx{files: new List<string>(), sources: new List<Tainted>(), diags: new List<Diag>(), release: false, strict: true, keep_checks: false, seachest_tests: false};
    c.files.push("input.cap");
    c.sources.push(taint("first\n" + char_str(27) + "[31msecond\n"));
    Diag first = new Diag{file: 0, line: 1, col: 3, error: true, code: "FIRST", msg: "first"};
    Diag hostile = new Diag{file: 0, line: 2, col: 5, error: true, code: "SECOND", msg: "second"};
    Diag missing = new Diag{file: 0, line: 4, col: 1, error: true, code: "MISSING", msg: "missing"};
    Diag outside = new Diag{file: 1, line: 1, col: 1, error: true, code: "FILE", msg: "missing file"};
    Diag zero = new Diag{file: 0, line: 0, col: 1, error: true, code: "ZERO", msg: "invalid line"};
    if (let x = source_excerpt(c, first)) { LogText again = escape_log(x); } else { return 11; }
    if (let x = source_excerpt(c, hostile)) { LogText again = escape_log(x); } else { return 12; }
    if (let x = source_excerpt(c, missing)) { return 13; }
    if (let x = source_excerpt(c, outside)) { return 14; }
    if (let x = source_excerpt(c, zero)) { return 15; }
    return 42;
}
"""
        # Exercise exact production print_diags and source_excerpt together.
        # Candidate result ABI appends the existing binary return word after
        # the emitted text; compare the whole stream, including hostile input.
        printer = ast[ast.index("int error_count("):ast.index("// ---- constructors")]
        printer_fixture = declarations + excerpt + printer + r"""
int main() {
    Ctx c = new Ctx{files: new List<string>(), sources: new List<Tainted>(), diags: new List<Diag>(), release: false, strict: true, keep_checks: false, seachest_tests: false};
    c.files.push("input.cap");
    c.sources.push(taint("first\n" + char_str(27) + "[31msecond\n"));
    report_at(c, 0, 1, 3, true, "FIRST", "message");
    report_at(c, 0, 2, 5, false, "", "another");
    print_diags(c);
    return 42;
}
"""
        # Compile the entire production AST module, unchanged, with only
        # a test entry appended. No declaration pruning or replacement.
        module_fixture = ast + r"""
int main() {
    CompileBudget budget = new_compile_budget();
    Node node = mk_node_s(N_INT, "n", 0, 1);
    Node parent = mk_node(N_BLOCK, 0, 1);
    parent.kids.push(node);
    List<Node> roots = new List<Node>(); roots.push(parent);
    if (!charge_ast_nodes(budget, roots) || budget.ast_nodes != 2) { return 1; }
    Type a = mk_wrap(TY_LIST, mk_type(TY_INT));
    Type b = mk_wrap(TY_LIST, mk_type(TY_INT));
    if (!type_eq(a, b) || type_str(a) != "List<int>") { return 2; }
    if (!assignable(mk_type(TY_NONE), mk_wrap(TY_OPT, mk_type(TY_INT)))) { return 3; }
    if (lower("AbC") != "abc" || !contains("abc", "bc")) { return 4; }
    if (edit_distance("a", "b") != 1) { return 5; }
    List<string> candidates = new List<string>(); candidates.push("cat");
    if (suggest("car", candidates) != " (did you mean 'cat'?)") { return 6; }
    return 42;
}
"""
        source.write_text(excerpt_fixture)
        before = out.read_bytes()
        p = run(root, cli, out, "fixture.cap")
        assert p.returncode != 0 and b"reserved for the audited decoders" in p.stdout, ("a copy of compiler text", p.stdout.decode(errors="replace"))
        assert out.read_bytes() == before, "rejection must not publish executable"
        print("An exact copy of compiler text in another program: refused by the production table")
        shadow = root / "shadow"
        shadow.mkdir()
        pinned = pinned_driver(repo, shadow, (excerpt_fixture, printer_fixture, module_fixture))

        p = run(root, pinned, out, "fixture.cap")
        assert p.returncode == 0, ("production source_excerpt admission", p.stdout.decode(errors="replace"))
        q = subprocess.run([str(out)], capture_output=True, timeout=5)
        assert (q.returncode, q.stdout, q.stderr) == (0, struct.pack("<q", 42), b""), ("production source_excerpt execution", q)
        print("Production source_excerpt candidate: exact source admitted and present/absent paths executed")
        # The current result ABI exposes only an integer. This probe does
        # not observe the returned log bytes; the isolated native leaf
        # differential tests cover those transforms separately.

        source.write_text(printer_fixture)
        p = run(root, pinned, out, "fixture.cap")
        assert p.returncode == 0, ("production print_diags admission", p.stdout.decode(errors="replace"))
        q = subprocess.run([str(out)], capture_output=True, timeout=5)
        expected = (b"input.cap:1:3: error[FIRST]: message\n"
                    b"    first\n      ^\n"
                    b"input.cap:2:5: warning: another\n"
                    b"    \\x1b[31msecond\n        ^\n")
        assert (q.returncode, q.stdout, q.stderr) == (0, expected + struct.pack("<q", 42), b""), ("production print_diags", q)
        print("Production print_diags candidate: exact source emitted expected diagnostic bytes")

        source.write_text(module_fixture)
        # Admission of the whole module is a milestone, not yet a guarantee.
        # Until the candidate backend admits it, require a fail-closed
        # rejection (no executable published) and record the frontier, as the
        # complete-compiler probe below does. Once admitted, execution must be
        # exact.
        if out.exists():
            out.unlink()
        p = run(root, pinned, out, "fixture.cap")
        if p.returncode != 0:
            assert not out.exists(), "rejection must not publish executable"
            assert b"candidate aggregate backend rejected complete checked module" in p.stdout, p.stdout
            print(p.stdout.decode(errors="replace"))
            print("Complete production ast.cap candidate admission: BLOCKED (see diagnostic above)")
        else:
            q = subprocess.run([str(out)], capture_output=True, timeout=5)
            assert (q.returncode, q.stdout, q.stderr) == (0, struct.pack("<q", 42), b""), ("complete production ast.cap execution", q)
            print("Complete production ast.cap candidate: all declarations admitted and constructor/type/collection helpers executed")

        # The complete checked compiler is the actual target. Do not prune
        # declarations, rename functions, or substitute a synthetic subset.
        probe = root / "compiler-probe"
        # The compiler reaches Seachest's internals (its loader pins Seachest's files, its
        # native backend seals Seachest's image), which only a build that says so may do.
        p = run(repo, cli, probe, *SOURCE_FILES)
        print(p.stdout.decode(errors="replace"))
        if p.returncode != 0:
            assert not probe.exists(), "rejection must not publish executable"
            if b"Seachest sources are rejected by the native workspace loader" in p.stdout:
                assert b"lib/seachest/sha256.cap:0:" in p.stdout, p.stdout
                print("Complete compiler candidate admission: BLOCKED (workspace loader rejects Seachest sources)")
            else:
                assert b"candidate aggregate backend rejected complete checked module" in p.stdout, p.stdout
                print("Complete compiler candidate admission: BLOCKED (see diagnostic above)")
        else:
            # A produced ELF is still not acceptance: verify actual compiler CLI.
            q = subprocess.run([str(probe), "--version"], capture_output=True, timeout=5)
            assert q.returncode == 0 and q.stdout.startswith(b"Capstan "), (q.returncode, q.stdout, q.stderr)
            print("Complete compiler candidate emitted and version executed; C-hosted driver is NOT S1")
    print("Aggregate native CLI fixture and fail-closed workspace checks passed")

if __name__ == "__main__":
    main()
