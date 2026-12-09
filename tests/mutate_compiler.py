#!/usr/bin/env python3
"""Mutation testing of the compiler: does the test suite notice a compiler bug?

    mutate_compiler.py COUNT SEED [file.cap[:FROM-TO] ...]
    mutate_compiler.py COUNT week [file.cap[:FROM-TO] ...]     the nightly gate's seed (below)
    mutate_compiler.py --replay REPORT      re-run the survivors listed in an earlier report
    mutate_compiler.py --check-list         check tests/mutation/known-survivors.txt
    mutate_compiler.py --key "file.cap line N"   list entries for that line's sites

A campaign is gated by tests/mutation/known-survivors.txt (see tests/mutation/README.md):
it fails on a survivor that is not listed or on a listed mutant that is killed.

Makes COUNT mutants of the compiler, each with one small change of the kind a
programmer might make by mistake (a flipped comparison, && for ||, an inverted
boolean, an off-by-one, a deleted diagnostic or guard). Each mutant is built
and run against the suite's behavioural oracles until one fails ("killed"):

  1. every reject and diagnostics test must still fail with its expected message, and every
     recovery test must report exactly its syntax errors;
  2. every runtime test must still stop with its CWE;
  3. every conformance and io program must still give its expected output;
  4. the range-analysis counts must still hold;
  5. the compiler's own sources must still pass --strict --release (no false warnings);
  6. the lint table, the examples (--release and their tests), the interval property
     tests (built from the mutant's own sources) and the CWE atlas must still pass;
  7. the mutant's built-in copy of Seachest must still be what tools/seachest/embed.py
     writes, and a program's altered Seachest file must still be refused
     (tests/unit/seachest_builtins_integrity.py);
  8. on x86-64 Linux, native executables must still record the names of their sources as
     tests/unit/native_path_names.py requires;
  9. a short differential fuzzing campaign against stage 0 must still agree.

A mutant that survives all of them points at behaviour no test pins down. The
report lists every survivor with its change, so it can be turned into a test or
recognised as equivalent (a change that cannot alter behaviour). Mutants that do
not compile are discarded and replaced.

Defaults to mutating compiler/ranges.cap and compiler/checker.cap.

Which mutants a campaign builds depends only on SEED and on the sources: the candidate sites
are ordered by SHA-256 of the seed and each site's key (the drift-tolerant key the
known-survivors list uses), and the first COUNT that compile are built. So a seed names the
same mutants on every machine and Python version, and an edit elsewhere in the compiler
changes the sample only at the sites it touches. With SEED given as `week`, the seed is the
ISO year and week in UTC (202650 for 2026-W50), or the value of MUTATION_SEED if that is set:
a week of nightly runs tests the same mutants, and `MUTATION_SEED=202650` reproduces one.
The seed is printed first and in the summary line.
"""
import datetime, glob, hashlib, os, platform, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = os.environ.get("CC", "cc")
# The modules a mutant is built from its own copy of, and so the ones that can be mutated. The
# last two hold the compiler's built-in copy of Seachest and the check of a program's own copy
# against it (CWE-494); until 9 December 2026 they were built into every mutant but never mutated.
NAMES = ("ast", "lexer", "parser", "checker", "ranges", "codegen", "native", "main", "seachest_embed", "seachest_pin")
# Every source file of the compiler, in the Makefile's order (SRC): the modules above, and
# lib/seachest/sha256.cap, which the compiler is built with.
# tools/assurance/test_mutation_campaign.py fails if this list and the Makefile's differ.
SOURCES = ("compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap", "compiler/ranges.cap",
           "compiler/codegen.cap", "compiler/native.cap", "compiler/seachest_embed.cap", "lib/seachest/sha256.cap",
           "compiler/seachest_pin.cap", "compiler/main.cap")
# The compiler reaches Seachest's internals, which only a build that says so may do (as in
# the Makefile and tests/run.sh).
SELF_FLAGS = ["--seachest-tests"]
RT = os.path.join(ROOT, "runtime")
CF = ["-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function", "-Wno-unused-parameter", "-Wno-unused-variable",
      "-Wno-unused-but-set-variable", "-Wno-infinite-recursion", "-Wno-for-loop-analysis", "-I" + RT]   # as in tests/run.sh
try:   # tests/run.sh adds these for clang, whose -Wall covers idioms of the generated C
    if "clang" in subprocess.run([CC, "--version"], capture_output=True, text=True).stdout:
        CF += ["-Wno-parentheses-equality", "-Wno-gnu-statement-expression", "-Wno-gnu-auto-type"]
except OSError:
    pass

# (pattern, replacement) pairs applied at one match each.
OPERATORS = [
    (r"(?<![<>=!])<(?![<=])(?=\s)", "<="), (r"<=", "<"), (r"(?<![<>=!-])>(?![>=])(?=\s)", ">="), (r">=", ">"),
    (r"==", "!="), (r"!=", "=="), (r"&&", "||"), (r"\|\|", "&&"),
    (r"\btrue\b", "false"), (r"\bfalse\b", "true"),
    (r"(?<=[\s(])!(?=[a-z(])", ""),
    (r"\+ 1\b", "- 1"), (r"- 1\b", "+ 1"), (r"\+=", "-="),
    (r"return true;", "return false;"), (r"return false;", "return true;"),
]
# Each alternative must still match a line of the modules the nightly gate mutates:
# tools/assurance/test_mutation_campaign.py fails when one stops matching (as `mark`, which
# was removed, and `rg_declare` and `bound`, whose every call moved inside a one-line `if`,
# had by December 2026, so that no range fact's recording was ever deleted).
LINE_DELETIONS = [r"^\s*(error_at|warn_at|report_at|report)\(", r"^\s*if \(.*\) \{ return [^}]*; \}$", r"^\s*(learn|forget)\(",
                  r"^\s*if \(.*\) \{ (rg_declare|bound)\(.*\); \}"]


def sites(text):
    """Every possible single mutation of a file: (kind, start, end, replacement, description)."""
    out = []
    lines = text.split("\n")
    offsets, pos = [], 0
    for l in lines:
        offsets.append(pos)
        pos += len(l) + 1
    for n, line in enumerate(lines):
        code = line.split("//")[0]
        if not code.strip() or code.lstrip().startswith(("struct ", "const ", "import ")):
            continue
        # skip string literals: only mutate outside quotes
        quoted = [m.span() for m in re.finditer(r'"(?:\\.|[^"\\])*"', code)]
        for pat, rep in OPERATORS:
            for m in re.finditer(pat, code):
                if any(a <= m.start() < b for a, b in quoted):
                    continue
                out.append((offsets[n] + m.start(), offsets[n] + m.end(), rep, f"line {n + 1} col {m.start() + 1}: '{m.group(0)}' -> '{rep}'"))
        for pat in LINE_DELETIONS:
            if re.search(pat, code) and code.rstrip().endswith((";", "}")) and code.count("{") == code.count("}"):
                out.append((offsets[n], offsets[n] + len(line), "", f"line {n + 1}: deleted '{line.strip()[:70]}'"))
    return out


# ---- known survivors: a ratchet that only shrinks -------------------------------------
#
# tests/mutation/known-survivors.txt lists mutants of pre-existing code that are known to
# survive; tests/mutation/baseline-sites.txt is the frozen inventory of every mutation
# site that existed when the list was created. See tests/mutation/README.md.
KNOWN = os.path.join(ROOT, "tests/mutation/known-survivors.txt")
BASELINE = os.path.join(ROOT, "tests/mutation/baseline-sites.txt")
INVENTORY_FILES = ("ast", "lexer", "parser", "checker", "ranges", "codegen", "native", "main")
# Modules that became mutable after the list was created have an inventory of their own,
# frozen on the day they joined: (file, modules, heading).
LATER_BASELINES = (
    (os.path.join(ROOT, "tests/mutation/baseline-sites-seachest.txt"), ("seachest_embed", "seachest_pin"),
     "# Every mutation site of compiler/seachest_embed.cap and compiler/seachest_pin.cap when they joined the\n"
     "# mutation gate (9 December 2026): file, operator, rank on the line, hash of the normalised line.\n"
     "# Frozen; see README.md.\n"),
)


def _norm(line):
    if line.lstrip().startswith("//"):
        return ""
    words = line.split("//")[0].split()
    # `export` (module visibility, V0.5 section 6) changes no behaviour, so a site's identity
    # ignores it: adding it to a declaration does not turn the code near it into new code.
    if words[:1] == ["export"]:
        words = words[1:]
    return " ".join(words)


def _h(text):
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _line_of(text):
    """offset -> 0-based line number, for many lookups."""
    import bisect
    starts = [0] + [i + 1 for i, c in enumerate(text) if c == "\n"]
    return lambda off: bisect.bisect_right(starts, off) - 1


def _op(site):
    head, _, rest = site[3].partition(": ")
    return rest if " col " in head else "deleted"


def _keys(name, text, ss):
    """Keys for the sites ss of one file, in order. A key survives line drift: the file,
    the operator, the site's rank among same-operator sites on its line, a hash of the
    line's normalised text and a hash of the two normalised lines either side."""
    lines, line_of = text.split("\n"), _line_of(text)
    every = sites(text)
    by_line = {}
    for x in every:
        by_line.setdefault((line_of(x[0]), _op(x)), []).append(x[0])
    out = []
    for site in ss:
        n, op = line_of(site[0]), _op(site)
        rank = sorted(by_line.get((n, op), [site[0]])).index(site[0])
        ctx = "\n".join(_norm(lines[i]) for i in range(max(0, n - 2), min(len(lines), n + 3)) if i != n)
        out.append((name, op, rank, _h(_norm(lines[n])), _h(ctx)))
    return out


def site_key(name, text, site):
    return _keys(name, text, [site])[0]


def all_keys(texts, names=None):
    """{key: description} for every site of the named files."""
    out = {}
    for name in names or texts:
        ss = sites(texts[name])
        for k, site in zip(_keys(name, texts[name], ss), ss):
            out[k] = f"{name}.cap {site[3]}"
    return out


def week_seed(day=None):
    """The nightly gate's seed: ISO year * 100 + ISO week, in UTC. 9 December 2026 -> 202650."""
    year, week, _ = (day or datetime.datetime.now(datetime.timezone.utc).date()).isocalendar()
    return year * 100 + week


def resolve_seed(arg, env=None, day=None):
    """(seed, where it came from) for a SEED argument: a number, or `week` for the ISO week's
    seed unless MUTATION_SEED overrides it. Raises ValueError on anything else."""
    env = os.environ if env is None else env
    if arg != "week":
        if not arg.isdecimal():
            raise ValueError(f"SEED must be a non-negative whole number or `week`, not {arg!r}")
        return int(arg), "given on the command line"
    override = env.get("MUTATION_SEED", "")
    if override:
        if not override.isdecimal():
            raise ValueError(f"MUTATION_SEED must be a non-negative whole number, not {override!r}")
        return int(override), "from MUTATION_SEED"
    seed = week_seed(day)
    return seed, f"ISO week {seed // 100}-W{seed % 100:02d} (UTC); reproduce with MUTATION_SEED={seed}"


def order_pool(pool, texts, seed):
    """The candidates (name, site) in the order a campaign with this seed tries them: by
    SHA-256 of the seed and the site's key. No random-number generator is involved, so the
    order is the same everywhere, and a site keeps its place while its key is unchanged."""
    by_name = {}
    for name, site in pool:
        by_name.setdefault(name, []).append(site)
    ranked = []
    for name in sorted(by_name):
        for key, site in zip(_keys(name, texts[name], by_name[name]), by_name[name]):
            digest = hashlib.sha256(f"{seed}\t{format_key(key, '')}".encode()).hexdigest()
            ranked.append((digest, site[0], name, site))
    ranked.sort(key=lambda x: x[:3])
    return [(name, site) for _, _, name, site in ranked]


def format_key(key, note):
    return "\t".join([key[0], key[1], str(key[2]), key[3], key[4], note])


def parse_known(text):
    """Entries of a known-survivors file: {key: note}. Raises ValueError on a bad line."""
    entries = {}
    for i, line in enumerate(text.split("\n"), 1):
        if not line.strip() or line.startswith("#"):
            continue
        f = line.split("\t")
        if len(f) != 6 or not f[2].isdecimal() or not f[5].strip():
            raise ValueError(f"known-survivors line {i}: want file, operator, rank, line hash, context hash and a note, tab-separated")
        key = (f[0], f[1], int(f[2]), f[3], f[4])
        if key in entries:
            raise ValueError(f"known-survivors line {i}: duplicate entry")
        entries[key] = f[5]
    return entries


def parse_baseline(text):
    return {tuple(l.split("\t")[:3]) + (l.split("\t")[3],) for l in text.split("\n") if l and not l.startswith("#")}


def baseline_key(key):
    return (key[0], key[1], str(key[2]), key[3])


def list_problems(known, baseline, current):
    """Problems with the list itself, found without running anything: entries whose site no
    longer exists (stale) and entries for code that was not in the baseline inventory."""
    out = []
    for key, note in sorted(known.items()):
        if key not in current:
            out.append(f"STALE known survivor {format_key(key, note)!r}: no such mutation site in the current "
                       f"sources (the code changed or was removed); delete this entry from tests/mutation/known-survivors.txt")
        elif baseline_key(key) not in baseline:
            out.append(f"NOT PRE-EXISTING known survivor {current[key]}: only code in the baseline inventory "
                       f"may be listed; kill this mutant with a test and delete the entry")
    return out


def gate(results, known, baseline):
    """Decide a campaign against the list. results: (key, description, why_killed_or_None).
    Returns (messages, failed)."""
    msgs, failed = [], False
    for key, desc, why in results:
        if why is None and key in known:
            msgs.append(f"  known    {desc}  ({known[key]})")
        elif why is None and baseline_key(key) in baseline:
            failed = True
            msgs.append(f"  SURVIVED {desc}: not on the known-survivors list. The code predates the list, so it may be "
                        f"either killed by a new test (preferred) or, if it is equivalent or deliberately accepted, added "
                        f"in a reviewed PR as: {format_key(key, '<why it survives>')}")
        elif why is None:
            failed = True
            msgs.append(f"  SURVIVED {desc}: new or changed code since the list was created; its tests are too weak. "
                        f"Kill this mutant with a test; it may not be added to the known-survivors list")
        elif key in known:
            failed = True
            msgs.append(f"  KILLED   {desc} ({why}), but it is on the known-survivors list: delete "
                        f"{format_key(key, known[key])!r} from tests/mutation/known-survivors.txt (the list only shrinks)")
    return msgs, failed


def load_list():
    """(known, baseline), or None when the list has not been set up."""
    if not os.path.exists(KNOWN) or not os.path.exists(BASELINE):
        return None
    baseline = parse_baseline(open(BASELINE).read())
    for path, _, _ in LATER_BASELINES:
        baseline |= parse_baseline(open(path).read())
    return parse_known(open(KNOWN).read()), baseline


class Ran:
    def __init__(self, returncode, stdout, stderr):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def _limit_output():
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))   # a runaway writer gets SIGXFSZ


def run(cmd, input=None, timeout=60, env=None, cwd=None):
    """Run cmd with its output going to files capped at 64 MB, so a runaway program
    (a mutant's, say) cannot exhaust this process's memory. None on timeout."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            p = subprocess.run(cmd, input=input, stdout=out, stderr=err, timeout=timeout, env=env, cwd=cwd,
                               preexec_fn=_limit_output)
        except subprocess.TimeoutExpired:
            return None
        out.seek(0)
        err.seek(0)
        return Ran(p.returncode, out.read(8 << 20), err.read(1 << 20))


def expect(path, key):
    m = re.search(rf"^// {key}: (.*)$", open(path, encoding="latin-1").read(), re.M)
    return m.group(1).strip() if m else None


def oracles(mc, d):
    """Run the oracles with mutant compiler mc; return why it was killed, or None."""
    out = os.path.join(d, "o.c")
    exe = os.path.join(d, "o")
    for f in sorted(glob.glob(os.path.join(ROOT, "tests/reject/*.cap")) + glob.glob(os.path.join(ROOT, "tests/diagnostics/*.cap"))):
        flags = (expect(f, "flags") or "").split()
        r = run([mc, "build", "-o", out] + flags + [f])
        if r is None or r.returncode != 1 or expect(f, "expect") not in r.stdout.decode(errors="replace"):
            return f"{os.path.relpath(f, ROOT)} no longer rejected as expected"
    for f in sorted(glob.glob(os.path.join(ROOT, "tests/recovery/*.cap"))):
        want = re.findall(r"^// error: (.*)$", open(f, encoding="latin-1").read(), re.M)
        r = run([mc, "check", f])
        got = re.findall(r"^\S*\.cap:(\d+:\d+): error: (.*)$", r.stdout.decode(errors="replace"), re.M) if r else None
        if r is None or r.returncode != 1 or [f"{a}: {m}" for a, m in got] != want:
            return f"{os.path.relpath(f, ROOT)} reports different syntax errors"
    many = os.path.join(d, "many.cap")
    with open(many, "w") as fh:
        fh.write("".join(f"int f{i}() {{ return +; ; }}\n" for i in range(80)))
    r = run([mc, "check", many])
    if r is None or r.stdout.decode(errors="replace").count(": error: ") != 50:
        return "a file with 80 syntax errors no longer reports exactly 50"
    with open(many, "w") as fh:
        fh.write("int main() {\n" + "".join(f"  int x{i} = +;\n" for i in range(80)) + "  return 0;\n}\n")
    r = run([mc, "check", many])
    if r is None or r.stdout.decode(errors="replace").count(": error: ") != 50:
        return "a block with 80 syntax errors no longer reports exactly 50"
    with open(many, "w") as fh:
        fh.write("int main() { return " + "(" * 1100 + " 1; }\nint f() { return +; }\n")
    r = run([mc, "check", many])
    if r is None or r.stdout.decode(errors="replace").count(": error: ") != 1:
        return "too-deep nesting no longer stops parsing with one error"
    for f in sorted(glob.glob(os.path.join(ROOT, "tests/runtime/*.cap"))):
        r = run([mc, "build", "-o", out, f])
        if r is None or r.returncode != 0 or run([CC] + CF + [out, "-o", exe]).returncode != 0:
            return f"{os.path.relpath(f, ROOT)} no longer compiles"
        env = dict(os.environ)
        for kv in (expect(f, "env") or "").split():
            k, _, v = kv.partition("=")
            env[k] = v
        p = run([exe], env=env)
        if p is None or p.returncode != 101 or expect(f, "expect-runtime") not in p.stderr.decode(errors="replace"):
            return f"{os.path.relpath(f, ROOT)} no longer stops with {expect(f, 'expect-runtime')}"
    for f in sorted(glob.glob(os.path.join(ROOT, "tests/accept/*.cap")) + glob.glob(os.path.join(ROOT, "tests/io/*.cap"))):
        r = run([mc, "build", "-o", out] + (expect(f, "flags") or "").split() + [f])
        if r is None or r.returncode != 0 or run([CC] + CF + [out, "-o", exe]).returncode != 0:
            return f"{os.path.relpath(f, ROOT)} no longer compiles"
        io = "/tests/io/" in f
        stdin = open(f[:-4] + ".in", "rb").read() if io else b""
        scratch = tempfile.mkdtemp(dir=d)
        p = run([exe] + ([scratch] if io else []), input=stdin)
        if p is None or p.returncode != 0 or p.stdout != open(f[:-4] + ".out", "rb").read():
            return f"{os.path.relpath(f, ROOT)} output changed"
        want = expect(f, "expect-proved")
        if want is not None and len(re.findall(r"cap_[a-z_]*_proved\(", open(out).read())) != int(want):
            return f"{os.path.relpath(f, ROOT)} proves a different number of checks"
    r = run([mc, "check", "--strict", "--release"] + SELF_FLAGS + compiler_sources())
    if r is None or r.returncode != 0:
        return "the compiler's own sources no longer pass --strict --release"
    for f in sorted(glob.glob(os.path.join(ROOT, "examples/*.cap"))):
        r = run([mc, "check", "--release", f])
        t = run([mc, "test", "-o", out, f])
        if r is None or t is None or r.returncode or t.returncode or run([CC] + CF + [out, "-o", exe]).returncode:
            return f"{os.path.relpath(f, ROOT)} no longer passes --release"
        p = run([exe])
        if p is None or p.returncode != 0:
            return f"{os.path.relpath(f, ROOT)} tests fail"
    why = seachest_oracles(mc, d)
    if why is not None:
        return why
    if platform.system() == "Linux" and platform.machine() == "x86_64":    # as tests/run.sh: native executables run here only
        r = run([sys.executable, "-I", os.path.join(ROOT, "tests/unit/native_path_names.py"), ROOT, mc], timeout=900)
        if r is None or r.returncode != 0:
            return "tests/unit/native_path_names.py failed"
    env = dict(os.environ, CAPSTANC=mc, CAPSTAN_SRC=(os.path.join(d, "compiler") if os.path.isdir(os.path.join(d, "compiler")) else os.path.join(ROOT, "compiler")), FUZZ_FAILURES=os.path.join(d, "fuzz-failures"))
    for script, what in (("tests/unit/lint_table.py", "the lint table"), ("tests/unit/ranges_props.py", "the interval property tests"),
                         ("tests/cwe/atlas.py", "the CWE atlas")):
        p = run([sys.executable, "-I", os.path.join(ROOT, script)], env=env, timeout=1200)
        if p is None or p.returncode != 0:
            return f"{what} failed"
    p = run([sys.executable, "-I", os.path.join(ROOT, "tests/fuzz/gen.py"), "30", "11"], env=env, timeout=900)
    if p is None or p.returncode != 0:
        return "differential fuzzing found a disagreement"
    return None


def seachest_oracles(mc, d):
    """The oracles for the compiler's built-in Seachest and its pin check, or None."""
    own = os.path.join(d, "compiler", "seachest_embed.cap")
    if os.path.isfile(own):     # a mutant: its copy must be the one the generator writes
        r = run([sys.executable, "-I", os.path.join(ROOT, "tools/seachest/embed.py"), "--check", own])
        if r is None or r.returncode != 0:
            return "the built-in copy of Seachest is no longer what tools/seachest/embed.py writes"
    r = run([sys.executable, "-I", os.path.join(ROOT, "tests/unit/seachest_builtins_integrity.py"), mc, CC] + CF, timeout=900)
    if r is None or r.returncode != 0:
        return "tests/unit/seachest_builtins_integrity.py failed"
    return None


def compiler_sources(srcdir=None):
    """The compiler's source files in build order. With srcdir, the modules in NAMES are the
    (mutated) copies there; lib/seachest/sha256.cap is never mutated and stays in the tree,
    since the compiler identifies Seachest's files by their lib/seachest/ path."""
    out = []
    for rel in SOURCES:
        name = os.path.basename(rel)[:-4]
        own = srcdir is not None and rel.startswith("compiler/") and name in NAMES
        out.append(os.path.join(srcdir, name + ".cap") if own else os.path.join(ROOT, rel))
    return out


def build_mutant(src_texts, target, mutation, d):
    start, end, rep, _ = mutation
    srcdir = os.path.join(d, "compiler")
    os.makedirs(srcdir, exist_ok=True)
    for n, text in src_texts.items():
        if n == target:
            text = text[:start] + rep + text[end:]
        open(os.path.join(srcdir, n + ".cap"), "w").write(text)
    c = os.path.join(d, "mutant.c")
    r = run([os.path.join(ROOT, "build/capstanc"), "build"] + SELF_FLAGS + ["-o", c] + compiler_sources(srcdir), cwd=d)
    if r is None or r.returncode != 0:
        return None
    exe = os.path.join(d, "capstanc")
    result = run([CC, "-O1", "-std=gnu11", "-w", "-I" + RT, c, "-o", exe], timeout=600)
    if result is None or result.returncode != 0:
        return None
    return exe


def replay(log):
    """Mutants named by SURVIVED lines of an earlier report, to check they are now killed."""
    texts = {n: open(os.path.join(ROOT, f"compiler/{n}.cap")).read() for n in NAMES}
    wanted = []
    for line in open(log):
        m = re.search(r"SURVIVED (\w+)\.cap (line \d+(?: col \d+)?: .*)$", line.rstrip())
        if m:
            wanted.append((m.group(1), m.group(2)))
    items = []
    for target, desc in wanted:
        strip = re.sub(r" col \d+", "", desc)
        hits = [s for s in sites(texts[target]) if s[3] == desc or re.sub(r" col \d+", "", s[3]) == strip and " col " not in desc]
        if len(hits) != 1:
            raise ValueError(f"replay mutation is missing or ambiguous: {target}: {desc}")
        items.append((target, hits[0]))
    return texts, items


def list_tool(cmd, args):
    """--key "file.cap line N[ col C: OP]": print list entries for the matching sites (to add a
    reviewed, pre-existing survivor); --check-list: check the list against the sources;
    --write-baseline: write the inventory once, when the list is created."""
    texts = {n: open(os.path.join(ROOT, f"compiler/{n}.cap")).read() for n in NAMES}
    current = all_keys(texts)
    if cmd == "--key":
        want = " ".join(args)
        hits = [(k, d) for k, d in current.items() if d == want or d.startswith(want + " ") or d.startswith(want + ":")]
        for k, d in hits:
            print(f"{format_key(k, '<why it survives>')}\t# {d}")
        return 0 if hits else 1
    if cmd == "--write-baseline":
        first = (BASELINE, INVENTORY_FILES,
                 "# Every compiler mutation site when tests/mutation/known-survivors.txt was created:\n"
                 "# file, operator, rank on the line, hash of the normalised line. Frozen; see README.md.\n")
        missing = [inv for inv in (first,) + LATER_BASELINES if not os.path.exists(inv[0])]
        if not missing:
            print("the baseline inventories are frozen; each is written once, when its modules join the gate", file=sys.stderr)
            return 2
        for path, names, heading in missing:
            rows = sorted({"\t".join(baseline_key(k)) for k in all_keys(texts, names)})
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(heading)
                f.write("\n".join(rows) + "\n")
        return 0
    known, baseline = load_list()
    problems = list_problems(known, baseline, current)
    print("\n".join(problems) if problems else f"known-survivors list: {len(known)} entries, all present and pre-existing")
    return 1 if problems else 0


def main():
    # A mutant may loop while allocating; cap every compiler and program it builds
    # well below the machine's memory so that only the mutant fails.
    os.environ.setdefault("CAPSTAN_MAX_HEAP", "1G")
    if sys.argv[1] in ("--key", "--check-list", "--write-baseline"):
        return list_tool(sys.argv[1], sys.argv[2:])
    if sys.argv[1] == "--replay":
        try:
            texts, pool = replay(sys.argv[2])
        except (ValueError, KeyError) as exc:
            print(f"incomplete replay: {exc}", file=sys.stderr)
            return 2
        count, seed = len(pool), 0
        return campaign(texts, pool, count, seed)
    count = int(sys.argv[1])
    try:
        seed, origin = resolve_seed(sys.argv[2])
    except ValueError as exc:
        print(f"incomplete mutation campaign: {exc}", file=sys.stderr)
        return 2
    print(f"compiler mutation testing: seed {seed} ({origin})", flush=True)
    targets = sys.argv[3:] or ["compiler/ranges.cap", "compiler/checker.cap"]
    texts = {n: open(os.path.join(ROOT, f"compiler/{n}.cap")).read() for n in NAMES}
    try:
        known = load_list()
    except ValueError as exc:
        print(f"invalid known-survivors list: {exc}", file=sys.stderr)
        return 2
    if known is not None:
        problems = list_problems(known[0], known[1], all_keys(texts))
        if problems:
            print("\n".join(problems))
            print(f"known-survivors gate: FAILED: {len(problems)} problem(s) with tests/mutation/known-survivors.txt; run tests/mutate_compiler.py --check-list")
            return 1
    pool = []
    for t in targets:        # file.cap, or file.cap:FROM-TO to mutate only those lines
        path, _, span = t.partition(":")
        name = os.path.basename(path)[:-4]
        lo, _, hi = span.partition("-")
        if name not in texts:
            print(f"incomplete mutation campaign: {t} is not a compiler module that can be mutated ({', '.join(NAMES)})", file=sys.stderr)
            return 2
        found = 0
        for site in sites(texts[name]):
            line = int(re.match(r"line (\d+)", site[3]).group(1))
            if not span or int(lo) <= line <= int(hi or lo):
                pool.append((name, site))
                found += 1
        if not found:    # a target that has drifted away from the sources must not be skipped silently
            print(f"incomplete mutation campaign: {t} has no mutation sites", file=sys.stderr)
            return 2
    return campaign(texts, order_pool(pool, texts, seed), count, seed, known)


def campaign(texts, pool, count, seed, known=None):
    # Duplicate operator descriptions must not inflate the executed sample size.
    unique = {}
    for target, mutation in pool:
        unique.setdefault((target, *mutation[:3]), (target, mutation))
    pool = list(unique.values())
    if count <= 0 or len(pool) < count:
        print(f"incomplete mutation campaign: requested {count}, {len(pool)} distinct candidates", file=sys.stderr)
        return 2
    # A broken oracle must not turn every mutant into a spurious kill.
    with tempfile.TemporaryDirectory() as baseline_dir:
        baseline = os.path.join(ROOT, "build/capstanc")
        try:
            why = oracles(baseline, baseline_dir)
        except (OSError, ValueError, AttributeError) as exc:
            print(f"mutation baseline error: {exc}", file=sys.stderr)
            return 2
        if why is not None:
            print(f"mutation baseline failed: {why}", file=sys.stderr)
            return 2
    work = tempfile.mkdtemp()
    results, i = [], 0

    def one(item):
        target, mutation = item
        d = tempfile.mkdtemp(dir=work)
        mc = build_mutant(texts, target, mutation, d)
        if mc is None:
            shutil.rmtree(d, ignore_errors=True)
            return None
        why = oracles(mc, d)
        shutil.rmtree(d, ignore_errors=True)
        return (target, mutation[3], why, mutation)

    jobs = int(os.environ.get("JOBS", "2"))
    with ThreadPoolExecutor(jobs) as ex:
        while len(results) < count and i < len(pool):
            batch = pool[i:i + min(jobs * 2, count - len(results))]
            i += len(batch)
            for res in ex.map(one, batch):
                if res is not None and len(results) < count:
                    results.append(res)
                    status = "killed  " if res[2] else ("SURVIVED" if known is None else "survived")
                    print(f"  {status} {res[0]}.cap {res[1]}" + (f"  ({res[2]})" if res[2] else ""), flush=True)
    killed = sum(1 for _, _, why, _ in results if why)
    print(f"compiler mutation testing: {killed} of {len(results)} mutants killed ({100.0 * killed / max(1, len(results)):.0f}%), seed {seed}")
    shutil.rmtree(work, ignore_errors=True)
    if len(results) != count:
        print(f"incomplete mutation campaign: requested {count}, executed {len(results)}; candidates attempted {i}", file=sys.stderr)
        return 2
    if known is None:
        return 0 if killed == len(results) else 1
    known_entries, baseline = known
    keyed = [(site_key(t, texts[t], m), f"{t}.cap {desc}", why) for t, desc, why, m in results]
    msgs, failed = gate(keyed, known_entries, baseline)
    print("known-survivors gate:")
    for m in msgs:
        print(m)
    unlisted = sum(1 for k, _, w in keyed if w is None and k not in known_entries)
    relisted = sum(1 for k, _, w in keyed if w is not None and k in known_entries)
    print("known-survivors gate: " + (f"FAILED: {unlisted} survivor(s) not on the list, {relisted} listed mutant(s) now killed (delete their entries)"
                                      if failed else f"passed; {killed} of {len(keyed)} killed, {len(keyed) - killed} survivor(s) all on the list"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
