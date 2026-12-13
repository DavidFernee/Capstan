"""No runtime opens a path taken from the command line (decision 18; SINK-TYPES-PATHS-V0.1 section 2.1).

A program gets a Directory for a command-line argument only as a descriptor its launcher opened and
passed (bin/capstan-launch, CAPSTAN_PREOPENS); a program cannot obtain a Directory from any string.
This reads the three runtimes' source and checks:

  issuers   the functions behind host_arg_directory, host_arg_parent and arg_name, the reading of
            CAPSTAN_PREOPENS, and every runtime function they call (one level), open nothing by
            name: no open, open64, openat, openat64, creat, fopen, opendir, syscall() or SYS_open*, no
            component walk, and no process-relative directory (AT_FDCWD, or -100 in the native
            runtime, even through a variable). The one open allowed there is of a fixed /proc
            file (the native runtime's process ID).
  argv      the command line is read only by the functions that read an argument's text
            (cap_fs_arg, the args builtin, host_arg_address), and none of them opens anything.
  absolute  every open that is not beneath a descriptor (open, fopen, openat at AT_FDCWD) names a
            fixed path, a literal; the only exception, the C runtime's cap_fs_open_root, is called
            only with a literal (/tmp, /private/tmp).

So CodeQL's path-injection pattern (data from argv or the environment reaching a path argument)
has nothing to match: what flows from argv is an argument's last name, opened only beneath a
passed descriptor by the component walk under the exact-name rule, and what flows from the
environment is a descriptor number.

Usage: python3 -I tests/unit/no_path_opens.py ROOT
"""
import re, sys


def bodies(src, pattern):
    """name -> body of each function whose header matches pattern (brace-balanced from its '{')."""
    out = {}
    for m in re.finditer(pattern, src, re.M):
        i = src.index("{", m.end() - 1)
        depth, j = 0, i
        while True:
            if src[j] == "{": depth += 1
            elif src[j] == "}":
                depth -= 1
                if depth == 0: break
            j += 1
        out[m.group("name")] = src[i:j + 1]
    return out


def py_bodies(src):
    out = {}
    for m in re.finditer(r"^def (?P<name>\w+)\(.*?:\n((?:[ \t]+.*\n|\n)*)", src, re.M):
        out[m.group("name")] = m.group(2)
    return out


def check_issuers(fails, label, table, names, forbidden, callee):
    """Each function in names, and each function of table it calls, must not match forbidden."""
    seen = []
    for name in names:
        if name not in table:
            fails.append("%s: %s not found" % (label, name))
            continue
        for f in [name] + [c for c in callee.findall(table[name]) if c in table and c != name]:
            if f in seen: continue
            seen.append(f)
            m = forbidden.search(table[f])
            if m:
                via = "" if f == name else " (called by %s)" % name
                fails.append("%s: %s%s opens by name or from the process's directory: %s" % (label, f, via, m.group(0)))
    return seen


def main():
    root = sys.argv[1]
    fails = []
    c = open(root + "/runtime/capstan_rt.h", encoding="utf-8").read()
    n = open(root + "/lib/native/rt.cap", encoding="utf-8").read()
    s0_all = open(root + "/bootstrap/capstan0.py", encoding="utf-8").read()
    s0 = s0_all[s0_all.index("PRELUDE = r'''"):]
    s0 = s0[:s0.index("\n'''\n")]

    # The C runtime.
    cf = bodies(c, r"^static [^;{=]*?\b(?P<name>cap_\w+)\([^;{]*\)\s*\{")
    c_opens = re.compile(r"\b(open|open64|openat|openat64|creat|creat64|fopen|fopen64|opendir|fdopendir|syscall)\s*\(|\bSYS_open\w*|\bAT_FDCWD\b"
                         r"|\bcap_fs_(walk|step|open_root)\s*\(|\bcap_dir_open_\w+\s*\(")
    c_issuers = ["cap_host_arg_directory", "cap_host_arg_parent", "cap_fs_issue_preopen", "cap_fs_preopen_fd",
                 "cap_fs_arg", "cap_arg_name", "cap_fs_arg_cut", "cap_preopens_init", "cap_preopens_parse",
                 "cap_preopen_digest", "cap_preopen_number"]
    check_issuers(fails, "C runtime", cf, c_issuers, c_opens, re.compile(r"\b(cap_\w+)\s*\("))
    argv_readers = ["cap_fs_arg", "cap_args_bounded", "cap_host_arg_address", "cap_preopen_digest"]
    for name, body in cf.items():
        if "cap_argv" in body and name not in argv_readers:
            fails.append("C runtime: %s reads the command line (only %s may)" % (name, ", ".join(argv_readers)))
    for name in argv_readers:
        if name in cf and c_opens.search(cf[name]): fails.append("C runtime: %s reads the command line and opens" % name)
    for m in re.finditer(r"\b(?P<f>open|fopen)\s*\((?P<arg>[^,]*),", c):
        arg = m.group("arg").strip()
        if arg.startswith('"'): continue
        fn = [k for k, b in cf.items() if m.group(0) in b]
        if arg == "root->data" and fn == ["cap_fs_open_root"]: continue
        fails.append("C runtime: %s(%s, ...) names a path that is not a literal" % (m.group("f"), arg))
    for m in re.finditer(r"\bcap_fs_open_root\((\w+)\)", c):
        if not re.search(r"CapStr \*%s = cap_str_new\(\"/[a-z/]+\", \d+\);" % m.group(1), c):
            fails.append("C runtime: cap_fs_open_root(%s) is not given a literal" % m.group(1))
    if re.search(r"\bopenat\s*\(\s*AT_FDCWD", c): fails.append("C runtime: openat(AT_FDCWD, ...) opens relative to the process")

    # The native runtime.
    nf = bodies(n, r"^(?:[A-Za-z<>?\[\]]+\s+)(?P<name>rt_\w+)\([^;{]*\)\s*\{")
    n_opens = re.compile(r"\brt_(sys_openat2?|fs_walk\w*|dir_open_\w+)\s*\(|\brt_open_ro\((?!\"/proc/self/[a-z]+\"\))|-\s*100\b")
    n_issuers = ["rt_host_arg_directory", "rt_host_arg_parent", "rt_fs_issue_preopen", "rt_fs_preopen_fd",
                 "rt_fs_arg", "rt_arg_name", "rt_fs_arg_cut", "rt_fs_preopens_init", "rt_fs_preopens_scan",
                 "rt_fs_digest_matches", "rt_fs_digest_byte", "rt_fs_getpid", "rt_fs_num_end", "rt_fs_num_val",
                 "rt_fs_preopens_value"]
    check_issuers(fails, "native runtime", nf, n_issuers, n_opens, re.compile(r"\b(rt_\w+)\s*\("))
    for m in re.finditer(r"\brt_sys_openat2?\(\s*-100\s*,\s*(?P<arg>[^,]*),|\brt_open_ro\((?P<arg2>[^)]*)\)", n):
        arg = (m.group("arg") or m.group("arg2") or "").strip()
        if arg.startswith('"') or arg == "string path": continue   # rt_open_ro's own definition
        fails.append("native runtime: %s opens a path that is not a literal" % m.group(0))
    open_ro_callers = [k for k, b in nf.items() if re.search(r"\brt_open_ro\((?!\")", b) and k != "rt_open_ro"]
    if open_ro_callers: fails.append("native runtime: rt_open_ro given a non-literal in %s" % open_ro_callers)

    # Stage 0's runtime (its PRELUDE).
    pf = py_bodies(s0)
    p_opens = re.compile(r"\bos\.(open|openat)\s*\(|(?<![\w.])open\s*\(|\b_fs_walk\s*\(|\b_dir_open\w*\s*\(|\bAT_FDCWD\b|\bos\.(scandir|listdir|stat)\s*\(")
    p_issuers = ["b_host_arg_directory", "b_host_arg_parent", "_fs_issue_preopen", "_fs_preopens_parse", "_fs_siphash13",
                 "_fs_arg", "b_arg_name", "_fs_arg_cut"]
    check_issuers(fails, "stage 0", pf, p_issuers, p_opens, re.compile(r"\b(_\w+|b_\w+)\s*\("))
    if "_FS_PREOPENS = {}" in s0 and "def _fs_issue_preopen" in s0:
        top = s0[s0.index("_FS_PREOPENS = {}"):s0.index("def _fs_issue_preopen")]
        if p_opens.search(top): fails.append("stage 0: the start-up reading of CAPSTAN_PREOPENS opens by name")
    else:
        fails.append("stage 0: the start-up reading of CAPSTAN_PREOPENS not found")
    for name, body in pf.items():
        if "sys.argv" in body and name not in ("_fs_arg", "b_args", "_args_bounded", "b_host_arg_address", "_net_arg", "_fs_preopens_parse"):
            if p_opens.search(body): fails.append("stage 0: %s reads the command line and opens" % name)
    for m in re.finditer(r"\bos\.open\((?P<arg>[^,]*),(?P<rest>[^\n]*)", s0):
        if "dir_fd=" in m.group("rest"): continue
        if m.group("arg").strip().startswith(('b"', '"')): continue
        fails.append("stage 0: os.open(%s, ...) opens a path that is not a literal, not beneath a descriptor" % m.group("arg"))
    for m in re.finditer(r"(?<![\w.])open\((?P<arg>[^,)]*)", s0):
        arg = m.group("arg").strip()
        if re.fullmatch(r'"[^"]*"( % \w+)?', arg): continue   # a literal, or one with a number formatted in
        fails.append("stage 0: open(%s) names a path that is not a literal" % arg)

    if fails:
        for f in fails: print("FAIL  " + f)
        sys.exit(1)
    print("pass  no runtime opens a path from the command line (decision 18): the issuers of the C runtime, the native "
          "runtime and stage 0 open nothing by name, the command line is read only to name an argument, and every open "
          "not beneath a descriptor names a fixed path")


if __name__ == "__main__":
    main()
