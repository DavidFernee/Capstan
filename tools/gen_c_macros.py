#!/usr/bin/env python3
"""The C vocabulary of CSource against the macros C defines (compiler/checker.cap, c_vocab_rows()).

    gen_c_macros.py --check    check every configuration on this host (tests/run.sh)
    gen_c_macros.py --list     the same, and print each macro of the vocabulary and its expansion

Fixed text of C source names only the words of the vocabulary, names in the namespace cv_ and
its own CAPSTAN_ macros (docs/SPEC.md, "Fixed text of C source"; David, 10 December 2026). That is
a positive rule, so what a host's headers define beyond the vocabulary does not matter. Two things
about the headers do, and this tool checks both, live, with the compilers of the host it runs on:

  1. every word of the vocabulary that is a macro (NULL, bool, stdout, main, INT64_C, CAP_LIT ...)
     expands to tokens the rules allow: not empty; no '[', ']', '#' or '##'; no steering word
     (asm, _Pragma, __attribute__ ...) or other name reserved for the implementation; parentheses
     that close; no argument used twice; except where EXPANSION_EXCEPTIONS says why;
  2. no macro and no identifier of the listed headers and the runtime's begins with cv_.

It runs in every configuration the build can compile generated C in on this host: each C compiler
the host has (the rule: the configuration set is keyed by the compilers found, gcc and clang, with
Apple's gcc, which is clang, counted once; CAPSTAN_C_COMPILERS="gcc clang" makes each one listed
required), each standard from C11 to C23 in its ISO and GNU forms, and the build's flags (plain,
optimised and fortified, sanitised, the network switch on): 6 x 4 = 24 for each compiler, 48 with
both, each one preprocessed, none skipped. The result names the host, the compilers and their
versions, and the C library (glibc's version on Linux, the SDK's on macOS). The supported hosts are
Linux with glibc and macOS. Where it cannot run every configuration of the compilers it found (no
compiler, another system or C library, a standard not supported, a required compiler missing) it
says NOT CHECKED and exits with status 2: it does not claim a pass for a configuration it has not
seen. Its output is deterministic: configurations and names are sorted.

A vocabulary macro may expand differently on each platform. Where an expansion holds a name the
rule otherwise refuses, the exception is listed for that macro (EXPANSION_EXCEPTIONS, every
platform) or for that macro on one platform (PLATFORM_EXCEPTIONS), each with its reason, and the
check refuses any other.
"""
import os
import platform
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKER = os.path.join(ROOT, "compiler", "checker.cap")
COMPILERS = ["gcc", "clang"]
STDS = ["gnu11", "c11", "gnu17", "c17", "gnu2x", "c2x"]
OPTS = [[], ["-O2", "-D_FORTIFY_SOURCE=2", "-fPIE"], ["-O1", "-fsanitize=address,undefined"], ["-DCAPSTAN_NET_IPV4=1"]]
STEERING = {"asm", "__asm", "__asm__", "_Pragma", "__pragma", "__attribute__", "__attribute", "__declspec"}
# A macro of the vocabulary whose expansion holds what the rules otherwise refuse, and why that
# is safe.
EXPANSION_EXCEPTIONS = {
    # The runtime's main(...) closes Clang's region attribute with a fixed _Pragma and then
    # declares main with the arguments as its parameters: they reach no pragma or attribute.
    # (Preprocessed, the _Pragma is a "#pragma clang attribute pop" line: hence '#'.)
    "main": {"_Pragma", "#"},
    # A keyword reserved for the implementation that bool stands for before C23, and that true
    # and false are cast to by GCC's <stdbool.h> in gnu2x and c2x ("((_Bool)+1u)", GCC 11).
    "bool": {"_Bool"},
    "true": {"_Bool"},
    "false": {"_Bool"},
    # INT64_C joins the suffix L or LL to its argument; the checker admits only one c_digits()
    # result there (c_mark_intc), and digits with the suffix are one integer constant.
    "INT64_C": {"##"},
    # The program entry, written once after the runtime's include and never with arguments: a
    # fixed constructor (priority 101) that runs the ASLR and DEP start-up check
    # (runtime/capstan_platform.h). No text of the program reaches the attribute.
    "CAP_PROGRAM_ENTRY": {"__attribute__"},
}


# Per platform (platform.system()): an expansion of a vocabulary macro that holds a reserved name
# on that platform only, and why that is safe.
PLATFORM_EXCEPTIONS = {
    "Darwin": {
        # Apple's <stdio.h> declares `extern FILE *__stdoutp;` and defines stdout as that one
        # identifier: a variable of type FILE *, no call, no attribute.
        "stdout": {"__stdoutp"},
    },
}


def fail(msg):
    print("C vocabulary: " + msg)
    sys.exit(1)


def not_checked(msg):
    print("C vocabulary: NOT CHECKED on this host: " + msg)
    sys.exit(2)


def checker():
    return open(CHECKER).read()


def headers():
    m = re.search(r'const string C_HEADERS = "([^"]*)";', checker())
    if not m:
        fail("C_HEADERS not found in compiler/checker.cap")
    return m.group(1).split()


def vocabulary():
    src = checker()
    a = src.find("// ---- C vocabulary of CSource fixed text")
    b = src.find("// ---- end of the C vocabulary ----")
    if a < 0 or b < 0:
        fail("the vocabulary's markers are not in compiler/checker.cap")
    words = re.findall(r'v\.push\("([A-Za-z_]\w*)"\);', src[a:b])
    if len(words) < 100 or len(set(words)) != len(words):
        fail("the vocabulary in compiler/checker.cap is not a list of distinct names (%d)" % len(words))
    return sorted(words)


def namespace():
    m = re.search(r'const string C_NAMESPACE = "([A-Za-z_]+)";', checker())
    if not m:
        fail("C_NAMESPACE not found in compiler/checker.cap")
    return m.group(1)


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True)
    except OSError as e:
        return subprocess.CompletedProcess(cmd, 127, b"", str(e).encode())


def first_line(cmd):
    p = run(cmd)
    if p.returncode != 0:
        return None
    text = (p.stdout or p.stderr).decode("latin-1").strip()
    return text.splitlines()[0].strip() if text else None


def compilers():
    """The C compilers this host has, each once: [(command, name and version)]."""
    want = os.environ.get("CAPSTAN_C_COMPILERS", "").split()
    found, seen = [], set()
    for cc in want or COMPILERS:
        banner = first_line([cc, "--version"])
        if banner is None:
            if want:
                not_checked("%s is required (CAPSTAN_C_COMPILERS) and not installed" % cc)
            continue
        if banner in seen:
            continue                # Apple's gcc is clang: the same compiler under two names
        seen.add(banner)
        v = first_line([cc, "-dumpfullversion"]) or first_line([cc, "-dumpversion"])
        kind = "clang" if "clang" in banner.lower() else cc
        found.append((cc, "%s %s" % (kind, v)))
    if not found:
        not_checked("no C compiler (gcc or clang) is installed")
    return found


def host_key(found):
    """The host, the compilers and the C library, or why the host is not one this can check."""
    system = platform.system()
    key = ["%s-%s" % (system, platform.machine())] + [k for _, k in found]
    if system == "Linux":
        libc = first_line(["getconf", "GNU_LIBC_VERSION"])
        if libc is None:
            not_checked("the C library is not glibc (getconf GNU_LIBC_VERSION gives nothing)")
    elif system == "Darwin":
        sdk = first_line(["xcrun", "--show-sdk-version"]) or first_line(["sw_vers", "-productVersion"])
        if sdk is None:
            not_checked("the macOS SDK version is unknown (xcrun and sw_vers give nothing)")
        libc = "macOS SDK " + sdk
    else:
        not_checked("the host is %s; the supported hosts are Linux with glibc and macOS" % system)
    key.append(libc)
    return ", ".join(key)


def unit(work):
    path = os.path.join(work, "all.c")
    with open(path, "w") as f:
        for h in headers():
            if h.startswith("capstan_"):
                f.write('#include "%s"\n' % h)
            else:
                f.write("#include <%s>\n" % h)
    return path


def tokens(text):
    return re.findall(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|[A-Za-z_]\w*|\d\w*|##|\S', text)


def fault(name, params, body, toks, system=None):
    """What is wrong with the expansion `toks` of the macro `name`, or ""."""
    exc = EXPANSION_EXCEPTIONS.get(name, set()) | PLATFORM_EXCEPTIONS.get(system or platform.system(), {}).get(name, set())
    if not toks:
        return "is empty"
    if ({"[", "]", "#", "##"} - exc) & set(toks):
        return "holds a bracket or '#'"
    if (STEERING - exc) & set(toks):
        return "holds " + ", ".join(sorted((STEERING - exc) & set(toks)))
    reserved = {t for t in toks if re.match(r"_[_A-Z]", t)} - exc
    if reserved:
        return "holds a name reserved for the implementation (a builtin or a macro of its own): " + ", ".join(sorted(reserved))
    if "#" in body and not ({"#", "##"} & exc):
        return "quotes or joins its arguments"
    depth = 0
    for t in toks:
        depth += (t == "(") - (t == ")")
        if depth < 0:
            return "closes a parenthesis it did not open"
    if depth != 0:
        return "does not close its parentheses"
    if params is not None:
        arity = len([x for x in params.split(",") if x.strip()])
        for i in range(arity):
            if toks.count("cv_arg_%d" % i) > 1:
                return "repeats an argument"
    return ""


def controls():
    """The expansion check refuses what review rounds rv13 and rv15 used."""
    for toks, why in [([], "is empty"), (tokens("__attribute__ ((weak))"), "holds __attribute__"),
                      (tokens("( * __errno_location ( ) )"), "reserved"), (tokens("[ x"), "bracket"),
                      (tokens("( x"), "close"), (tokens("cv_arg_0 + cv_arg_0"), "repeats")]:
        got = fault("cv_control", "a", "", toks)
        if why not in got:
            fail("negative control: %r gave %r, not %r" % (" ".join(toks), got, why))
    # The platform exceptions hold on their platform only, and the GCC 11 true and false pass.
    if fault("stdout", None, "", ["__stdoutp"], "Darwin") or "reserved" not in fault("stdout", None, "", ["__stdoutp"], "Linux"):
        fail("control: Darwin's stdout exception is not confined to Darwin")
    if fault("true", None, "", tokens("( ( _Bool ) + 1u )"), "Linux") or "reserved" not in fault("NULL", None, "", tokens("( ( _Bool ) 0 )"), "Linux"):
        fail("control: _Bool is allowed beyond bool, true and false, or not for them")


def check(listing):
    controls()
    found = compilers()
    key = host_key(found)
    words = vocabulary()
    ns = namespace()
    rt = "-I" + os.path.join(ROOT, "runtime")
    configs = 0
    seen = {}           # macro of the vocabulary -> set of (config, expansion)
    with tempfile.TemporaryDirectory() as work:
        path = unit(work)
        head = open(path).read()
        for cc, _ in found:
            for std in STDS:
                for opt in OPTS:
                    conf = " ".join([cc, "-std=" + std] + opt)
                    flags = [cc, "-std=" + std] + opt + [rt]
                    p = run(flags + ["-dM", "-E", path])
                    if p.returncode != 0:
                        not_checked("%s does not preprocess the headers: %s" % (conf, p.stderr.decode("latin-1")[:300]))
                    defs = {}
                    for m in re.finditer(r"^#define ([A-Za-z_]\w*)(\(([^)]*)\))?(?: (.*))?$", p.stdout.decode("latin-1"), re.M):
                        defs[m.group(1)] = (m.group(3), m.group(4) or "")
                    if len(defs) < 800 or "NULL" not in defs or "CAPSTAN_RT_H" not in defs:
                        fail("%s gave too few macros to trust (%d)" % (conf, len(defs)))
                    hit = sorted(n for n in defs if n.startswith(ns))
                    if hit:
                        fail("%s defines macros in the namespace %s: %s" % (conf, ns, ", ".join(hit[:8])))
                    uses = []
                    for i, name in enumerate(w for w in words if w in defs):
                        params = defs[name][0]
                        if params is None:
                            use = name
                        else:
                            arity = len([x for x in params.split(",") if x.strip()])
                            use = "%s(%s)" % (name, ", ".join("cv_arg_%d" % j for j in range(arity)))
                        uses.append((name, use))
                    src = os.path.join(work, "use.c")
                    with open(src, "w") as f:
                        f.write(head)
                        for i, (name, use) in enumerate(uses):
                            f.write("\n@@@ %d @@@ %s @@@ end @@@\n" % (i, use))
                    e = run(flags + ["-E", "-P", src])
                    if e.returncode != 0:
                        fail("%s does not expand the vocabulary's macros: %s" % (conf, e.stderr.decode("latin-1")[:300]))
                    out = e.stdout.decode("latin-1")
                    text = re.sub(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', " ", out)
                    hit = sorted(set(x for x in re.findall(r"[A-Za-z_]\w*", text) if x.startswith(ns) and not x.startswith("cv_arg_")))
                    if hit:
                        fail("%s: the headers name identifiers in the namespace %s: %s" % (conf, ns, ", ".join(hit[:8])))
                    got = dict((int(m.group(1)), m.group(2)) for m in re.finditer(r"@@@ (\d+) @@@(.*?)@@@ end @@@", out, re.S))
                    for i, (name, use) in enumerate(uses):
                        if i not in got:
                            fail("%s does not expand %s" % (conf, use))
                        toks = tokens(got[i])
                        why = fault(name, defs[name][0], defs[name][1], toks)
                        if why:
                            fail("the vocabulary's macro %s %s when %s expands it: %s" % (use, why, conf, " ".join(toks)[:200]))
                        seen.setdefault(name, set()).add((conf, " ".join(toks)))
                    configs += 1
    if configs != len(found) * len(STDS) * len(OPTS):
        not_checked("only %d configurations ran" % configs)
    if listing:
        for name in sorted(seen):
            for exp in sorted(set(x for _, x in seen[name])):
                n = len([1 for c, x in seen[name] if x == exp])
                print("%-28s %3d configuration(s): %s" % (name, n, exp[:150]))
    print("C vocabulary: %d words, %d of them macros somewhere; %d configurations on %s: every macro of the vocabulary expands safely, and no macro or name of the headers begins with %s"
          % (len(words), len(seen), configs, key, ns))


def main():
    if "--check" not in sys.argv and "--list" not in sys.argv:
        print(__doc__)
        sys.exit(2)
    check("--list" in sys.argv)


if __name__ == "__main__":
    main()
