#!/usr/bin/env python3
"""Every way to make a Seachest module handle that is not the production one is a test service.

    check.py CAPSTANC CC [CFLAGS...]

A handle whose DRBG the caller seeds (seachest_open_known_answer_test) makes every key, nonce and
IV the caller's choice, and a test handle runs no integrity test, so only Seachest's pinned tests
may open one (CWE-489). This check is structural, so that a new constructor cannot slip past:

- it reads lib/seachest/api.cap and finds every public function that returns a SeachestModule,
  or that reaches (through api.cap's own functions) a marker: a handle built with
  `test_mode: true`, a DRBG instantiated, reseeded or assigned (`sc_drbg_instantiate(`,
  `sc_drbg_reseed(`, `.drbg =`, a `drbg:` field other than `sc_unseeded_drbg()`), except the two
  production seeding sites, which are matched exactly (seachest_seed's seeding from the entropy
  source, and seachest_draw's reseed from seachest_conditioned);
- every marker must lie inside a function body the scan parsed, so that a declaration it cannot
  read (a signature wrapped over two lines, say) fails the check instead of hiding a marker;
- each must be a production constructor (seachest_open, seachest_open_digests), which may reach
  neither, or be refused by the real checker as a test service: an ordinary program calling it,
  with its arguments taken from parameters, must fail with error[CWE-489].
"""
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
API = os.path.join(ROOT, "lib/seachest/api.cap")
PRODUCTION = {"seachest_open", "seachest_open_digests"}
MARKS = (re.compile(r"test_mode:\s*true"), re.compile(r"\bsc_drbg_instantiate\("), re.compile(r"\bsc_drbg_reseed\("),
         re.compile(r"\.drbg\s*=(?!=)"), re.compile(r"\bdrbg:(?!\s*sc_unseeded_drbg\(\))"))
# The production seeding sites, matched exactly: the DRBG seeded from the module's own entropy
# source, and reseeded from it (seachest_conditioned). Any other seeding is a marker.
PRODUCTION_SITES = {
    "seachest_seed": "m.drbg = sc_seed_drbg_started(m.entropy, m.noise, seachest_text_bytes(\"Seachest \" + SEACHEST_VERSION));",
    "seachest_draw": "bool reseeded = sc_drbg_reseed(m.drbg, input, new List<Tainted int>());",
}


def functions(text, spans):
    out = {}
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        m = re.match(r"^(private\s+)?([A-Za-z][A-Za-z0-9_<>, ?]*?)\s+([a-z][a-z0-9_]*)\((.*)\)\s*\{", lines[i])
        if m:
            j = i
            if not lines[i].rstrip().endswith("}") or lines[i].count("{") != lines[i].count("}"):
                j = i + 1
                while j < len(lines) and lines[j] != "}":
                    j += 1
            body = "\n".join(re.sub(r"//.*", "", ln) for ln in lines[i:j + 1])
            out[m.group(3)] = (bool(m.group(1)), m.group(2).strip(), m.group(4), body)
            spans.append((i, j))
            i = j
        i += 1
    return out


def main():
    capstanc = sys.argv[1]
    text = open(API).read()
    spans = []
    fns = functions(text, spans)
    # Every marker lies in a parsed function body (comments aside).
    for k, line in enumerate(text.split("\n")):
        code = re.sub(r"//.*", "", line)
        if any(r.search(code) for r in MARKS) and not any(a <= k <= b for a, b in spans):
            print("FAIL lib/seachest/api.cap:%d: a test-handle or DRBG-seeding marker outside any function the scan "
                  "parsed; make the declaration one the scan reads: %s" % (k + 1, line.strip()))
            return 1

    def marks(name, body):
        for line in body.split("\n"):
            if any(r.search(line) for r in MARKS):
                if PRODUCTION_SITES.get(name) == line.strip():
                    if name == "seachest_draw" and "List<Tainted int> input = seachest_conditioned(m);" not in body:
                        return True
                    continue
                return True
        return False

    marked = {n for n, (_p, _r, _a, b) in fns.items() if marks(n, b)}
    for site in PRODUCTION_SITES:
        if site not in fns or PRODUCTION_SITES[site] not in fns[site][3]:
            print("FAIL the production seeding site in %s is not where the scan expects it: review this test" % site)
            return 1
    reach = set(marked)
    changed = True
    while changed:
        changed = False
        for n, (_p, _r, _a, b) in fns.items():
            if n not in reach and any(re.search(r"\b" + re.escape(m) + r"\(", b) for m in reach):
                reach.add(n)
                changed = True
    flagged = sorted(n for n, (priv, ret, _a, _b) in fns.items()
                     if not priv and (n in reach or ret == "SeachestModule"))
    if "seachest_open_known_answer_test" not in flagged or "seachest_open_for_failure_test" not in flagged:
        print("FAIL the scan no longer finds the known test handles: %s" % flagged)
        return 1
    with tempfile.TemporaryDirectory() as d:
        for n in flagged:
            priv, ret, args, _b = fns[n]
            if n in PRODUCTION:
                if n in reach:
                    print("FAIL %s, a production constructor, reaches a test handle or a caller-seeded DRBG" % n)
                    return 1
                continue
            params = [a.strip() for a in args.split(",") if a.strip()]
            names = ["p%d" % i for i in range(len(params))]
            decl = ", ".join("%s %s" % (p.rsplit(" ", 1)[0], q) for p, q in zip(params, names))
            prog = os.path.join(d, n + ".cap")
            open(prog, "w").write("void use(%s) {\n    %s v = %s(%s);\n    println(\"x\");\n}\nvoid main() { }\n"
                                  % (decl, ret, n, ", ".join(names)))
            r = subprocess.run([capstanc, "check", API, prog], capture_output=True, text=True, timeout=300)
            if r.returncode == 0 or ("error[CWE-489]: %s() is for Seachest's own tests" % n) not in r.stdout:
                print("FAIL %s makes a non-production handle but is not a test service (exit %d):\n%s"
                      % (n, r.returncode, r.stdout[-800:]))
                return 1
    print("seachest test handles: %d public functions make a handle or reach a test handle or caller-seeded DRBG; "
          "the production constructors reach neither, and every other one (%s) is a test service an ordinary "
          "program cannot call" % (len(flagged), ", ".join(n for n in flagged if n not in PRODUCTION)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
