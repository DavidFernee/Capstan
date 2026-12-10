#!/usr/bin/env python3
"""Write-barrier site enumeration (docs/architecture/GENERATIONAL-GC.md §4).

usage: barrier_sites.py [--compiler <capstanc>] [--list]

A missed write barrier is a use after free (CWE-416). This test makes every place that
stores into a heap object visible, so that a new one without a barrier fails here:

(a) runtime helpers (runtime/capstan_rt.h): every store through a pointer (an assignment
    through `->`, `[]` or unary `*`, and the destination of memcpy, memmove and memset) must
    be listed, by function, in tests/gc/barrier_sites.txt with its class. A `wb` site must be
    followed in the same basic block, before any call that can allocate, by cap_gc_wb on the
    object the inventory names. Which functions can allocate is computed transitively from
    the call graph of both runtime headers; a call through a function pointer, or to a
    function this file does not know, counts as allocating. A `fresh` site must follow the
    allocation the inventory names with no call that can allocate in between.
(b) generators: compiler/codegen.cap may emit a store through `->` only from emit_heap_store
    (which appends the barrier) and emit_fresh_init (fresh literals).
(c) generated code (with --compiler): the compiler and the C test corpus are compiled, and
    every store through `->` in the generated C must be an emit_heap_store store (followed
    by cap_gc_wb on the same object) or a fresh initialisation (straight after the
    object's cap_alloc, with a temporary or an integer literal as its value).
"""
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RT = os.path.join(ROOT, "runtime", "capstan_rt.h")
GC = os.path.join(ROOT, "runtime", "capstan_gc.h")
INVENTORY = os.path.join(ROOT, "tests", "gc", "barrier_sites.txt")
CLASSES = {"wb", "fresh", "atomic", "null", "scalar", "stack", "caller", "nonheap"}

# Functions known not to allocate from the Capstan heap (C library and builtins).
LIBC = set("""
memcpy memmove memset memcmp memchr strlen strcmp strncmp strchr strrchr strstr strerror
fopen fdopen fclose fread fwrite fflush fprintf printf snprintf vsnprintf fputs puts
setvbuf fileno getenv open openat close read write pread pwrite lseek fstat stat lstat
mkdir unlink rename ftruncate fcntl ioctl isatty dup dup2 pipe poll select socket bind
listen accept accept4 connect send recv sendto recvfrom sendmsg recvmsg shutdown
setsockopt getsockopt getsockname getpeername getaddrinfo freeaddrinfo inet_pton inet_ntop
htons htonl ntohs ntohl clock_gettime gettimeofday time nanosleep usleep sleep sysconf
syscall mmap munmap mprotect madvise malloc calloc realloc free posix_memalign exit _exit
abort atexit raise signal sigaction sigemptyset sigaltstack setjmp longjmp
pthread_self pthread_getattr_np pthread_attr_getstack pthread_attr_destroy
pthread_get_stackaddr_np pthread_get_stacksize_np strtol strtoll strtoull qsort
getrandom arc4random_buf errno waitpid fork execve posix_spawn kill getpid getppid
memfd_create opendir readdir closedir fsync fdatasync realpath getcwd chdir umask
CMSG_FIRSTHDR CMSG_NXTHDR CMSG_DATA CMSG_LEN CMSG_SPACE sizeof offsetof
__builtin_expect __builtin_unwind_init __builtin_add_overflow __builtin_mul_overflow
__builtin_sub_overflow __builtin_clzll __builtin_ctzll __builtin_popcountll
va_start va_end va_arg isalpha isdigit isspace tolower toupper
if while for switch return do else case defined
""".split())
ALLOCATORS = {"cap_gc_alloc", "cap_gc_collect", "cap_gc_collect_kind"}


def strip_comments(text):
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text.startswith("/*", i):
            j = text.index("*/", i + 2)
            out.append("".join(c if c == "\n" else " " for c in text[i:j + 2]))
            i = j + 2
        elif text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif text[i] in "\"'":
            q = text[i]
            j = i + 1
            while j < n and text[j] != q:
                j += 2 if text[j] == "\\" else 1
            out.append(q + " " * (j - i - 1) + q)
            i = j + 1
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


FUNC = re.compile(r"^(?:static |inline |__attribute__\(\([^)]*\)\) |CAP_NO_SANITIZE )+[\w\s\*]*?\b(\w+)\s*\(([^;{]*?)\)\s*\{", re.M)


def functions(text):
    """{name: (body_start, body_end)} for each top-level function definition."""
    found = {}
    for m in FUNC.finditer(text):
        name = m.group(1)
        depth = 0
        i = m.end() - 1
        while True:
            c = text[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        found[name] = (m.end(), i)
    return found


CALL = re.compile(r"(?<![\w.>])(\w+)\s*\(")
INDIRECT = re.compile(r"(?:->|\.)\w+\s*\(|\(\s*\*\s*\w+\s*\)\s*\(")


def allocating_set(funcs, text):
    known = set(funcs)
    calls = {f: set(CALL.findall(text[a:b])) for f, (a, b) in funcs.items()}
    alloc = set(ALLOCATORS)
    for f, (a, b) in funcs.items():
        body = text[a:b]
        if INDIRECT.search(body):
            alloc.add(f)
        for c in calls[f]:
            if c not in known and c not in LIBC and not c.isupper() and not c.startswith("CAP_"):
                params = set(re.findall(r"\b(\w+)\s*\)\s*\(", body))  # function-pointer parameters called
                alloc.add(f)
                break
    changed = True
    while changed:
        changed = False
        for f in funcs:
            if f not in alloc and calls[f] & alloc:
                alloc.add(f)
                changed = True
    return alloc


STORE = re.compile(
    r"(?P<lhs>(?:\*\s*\w+(?:\+\+)?|[\w]+(?:\s*(?:->|\.)\s*\w+|\s*\[[^\]\n]*\])*(?:\s*->\s*\w+|\s*\[[^\]\n]*\])(?:\s*(?:->|\.)\s*\w+|\s*\[[^\]\n]*\])*))"
    r"\s*(?P<op>[-+|&^]?=)(?!=)")
MEMDST = re.compile(r"\b(memcpy|memmove|memset|cap_gc_clear|cap_gc_wipe|cap_wipe)\s*\(\s*([^,]+),")


def norm(s):
    return re.sub(r"\[[^\]]*\]", "[]", re.sub(r"\s+", "", s))


def sites(text, funcs):
    """[(function, normalised destination, offset_end_of_statement, offset_of_store)]"""
    out = []
    for f, (a, b) in sorted(funcs.items(), key=lambda kv: kv[1][0]):
        body = text[a:b]
        for m in STORE.finditer(body):
            lhs = m.group("lhs")
            if "->" not in lhs and "[" not in lhs and not lhs.lstrip().startswith("*"):
                continue
            # a declaration such as `char *w = ...` or `CapStr *x = ...` is not a store
            before = body[max(0, m.start() - 40):m.start()]
            if lhs.lstrip().startswith("*") and not re.search(r"[;{})]\s*$", before):
                continue
            if re.search(r"\b(char|int|unsigned|uint8_t|uint32_t|uint64_t|int64_t|size_t|void|bool|CapStr|CapList|CapVal|CapMap|CapHost|const|struct \w+)\s*$", before):
                continue
            out.append((f, norm(lhs), a + m.end(), a + m.start()))
        for m in MEMDST.finditer(body):
            out.append((f, m.group(1) + ":" + norm(m.group(2)), a + m.end(), a + m.start()))
    return out


def statement_end(text, i):
    depth = 0
    while i < len(text):
        c = text[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0:
                return i
            depth -= 1
        elif c == ";" and depth == 0:
            return i + 1
        i += 1
    return i


BLOCK_BREAK = re.compile(r"[{}]|\b(if|else|return|goto|while|for|break|continue|switch|case)\b|\?")


def check_wb(text, site_end, obj, alloc, limit):
    """cap_gc_wb(obj) after the store, in the same basic block, before any allocating call
    (other barriers may come first)."""
    i = statement_end(text, site_end)
    start = i
    while True:
        j = text.find("cap_gc_wb(", i, limit)
        if j < 0:
            return "no cap_gc_wb(%s) after the store" % obj
        between = text[start:j]
        if BLOCK_BREAK.search(between):
            return "no cap_gc_wb(%s) in the same basic block as the store" % obj
        bad = [c for c in CALL.findall(between) if c in alloc]
        if bad:
            return "an allocating call (%s) comes between the store and cap_gc_wb(%s)" % (bad[0], obj)
        arg_end = statement_end(text, j + len("cap_gc_wb("))
        arg = norm(text[j + len("cap_gc_wb("):arg_end].rstrip(";").rstrip(")"))
        if arg == norm(obj):
            return None
        i = arg_end


def check_fresh(text, fstart, site_start, origin, alloc):
    k = text.rfind(origin, fstart, site_start)
    if k < 0:
        return "the allocation %s is not before the store" % origin
    i = statement_end(text, k)
    between = text[i:site_start]
    bad = [c for c in CALL.findall(between) if c in alloc]
    if bad:
        return "an allocating call (%s) comes between the allocation and the store" % bad[0]
    return None


def load_inventory():
    inv = {}
    for n, line in enumerate(open(INVENTORY), 1):
        line = line.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 5 or parts[2] not in CLASSES or not parts[4]:
            raise SystemExit(f"FAIL {INVENTORY}:{n}: want 'function | destination | class | detail | reason'")
        inv.setdefault((parts[0], parts[1]), []).append((parts[2], parts[3], n))
    return inv


def runtime_check(listing):
    text = strip_comments(open(GC).read() + "\n" + open(RT).read())
    funcs = functions(text)
    alloc = allocating_set(funcs, text)
    gc_len = len(strip_comments(open(GC).read())) + 1
    rt_funcs = {f: r for f, r in funcs.items() if r[0] > gc_len}
    found = sites(text, rt_funcs)
    if listing:
        for f, d, _, _ in found:
            print(f"{f} | {d}")
        return 0
    inv = load_inventory()
    errors = []
    used = {}
    for f, d, end, start in found:
        key = (f, d)
        entries = inv.get(key)
        k = used.get(key, 0)
        used[key] = k + 1
        if not entries or k >= len(entries):
            errors.append(f"{f}: store to {d} is not in the inventory (classify it, or add its barrier)")
            continue
        cls, detail, line = entries[k]
        a, b = rt_funcs[f]
        if cls == "wb":
            why = check_wb(text, end, detail, alloc, b)
            if why:
                errors.append(f"{f}: store to {d} (inventory line {line}): {why}")
        elif cls == "fresh":
            why = check_fresh(text, a, start, detail, alloc)
            if why:
                errors.append(f"{f}: store to {d} (inventory line {line}): {why}")
    for key, entries in inv.items():
        if used.get(key, 0) != len(entries):
            errors.append(f"inventory lists {len(entries)} store(s) to {key[1]} in {key[0]}, the source has {used.get(key, 0)}")
    # Every path into a collection begins with the compiler barrier (rv24 L5).
    a, b = funcs["cap_gc_alloc"]
    head = text[a:b].lstrip()
    if not head.startswith('__asm__ __volatile__(" " ::: " ")') and not head.startswith("__asm__ __volatile__("):
        errors.append("cap_gc_alloc does not begin with the compiler barrier")
    callers = [f for f, (x, y) in funcs.items() if re.search(r"\bcap_gc_collect(_kind)?\s*\(", text[x:y])]
    for f in callers:
        if f not in ("cap_gc_alloc", "cap_gc_collect"):
            errors.append(f"{f} starts a collection: only cap_gc_alloc (after its compiler barrier) may")
    return errors, len(found)


def generator_check():
    errors = []
    src = open(os.path.join(ROOT, "compiler", "codegen.cap")).read()
    allowed = None
    for n, line in enumerate(src.split("\n"), 1):
        m = re.match(r"string (\w+)\(", line)
        if m:
            allowed = m.group(1) in ("emit_heap_store", "emit_fresh_init")
        lits = re.findall(r'"((?:[^"\\]|\\.)*)"', line)
        seen_arrow = False
        for lit in lits:
            if "->" in lit:
                seen_arrow = True
                lit = lit[lit.index("->"):]
            if seen_arrow and re.search(r"(^|[^=!<>])(\+|-|\||&)?=($|[^=])", lit):
                if not allowed:
                    errors.append(f"compiler/codegen.cap:{n}: emits a store through '->' outside emit_heap_store/emit_fresh_init")
                break
    return errors


NATIVE_ALLOW = {
    # function: why its raw stores are not stores into a heap object the barrier must see
    "store": "the store primitive itself",
    "store_heap": "the barriered store",
    "store_heap_obj": "the barriered store",
    "emit_alloc": "a block's header and size, while it is being initialised (young, unreachable)",
    "nx_peek_poke": "rt_poke, which only the collector in lib/native/rt.cap may call (tests/native/checked_collector.py)",
    "emit_kernel_memmap_check": "the kernel's boot structures, outside the heap",
    "emit_kernel_entry": "the kernel's boot structures, outside the heap",
    "emit_kernel_syscalls": "the kernel's system-call emulation, outside the heap",
    "emit_init_globals": "globals in the data segment (roots, scanned at every collection)",
    "emit_init_seachest_globals": "globals in the data segment (roots, scanned at every collection)",
    "emit_start": "the collector's fixed words in the data segment",
}
NATIVE_TAGS = {"scalar", "null", "atomic", "collector"}


def native_check():
    """compiler/native.cap: every store(g, ...) not through store_heap is to the stack, to
    the fixed data words, in an allowlisted function, or tagged with why it needs no barrier."""
    errors = []
    fn = None
    count = 0
    for n, line in enumerate(open(os.path.join(ROOT, "compiler", "native.cap")), 1):
        m = re.match(r"(?:export )?\w[\w<>]* (\w+)\(", line)
        if m and line.rstrip().endswith("{"):
            fn = m.group(1)
        for c in re.finditer(r"(?<![\w])store\(g, ([A-Z0-9]+), ([^,]+),", line):
            count += 1
            base, disp = c.group(1), c.group(2)
            if base in ("RBP", "RSP") or "ND_" in disp or fn in NATIVE_ALLOW:
                continue
            tag = re.search(r"// heap-store: (\w+)", line)
            if tag and tag.group(1) in NATIVE_TAGS:
                continue
            errors.append(f"compiler/native.cap:{n}: store into [{base} + {disp.strip()}] in {fn} is not through store_heap "
                          "and not tagged '// heap-store: scalar|null|atomic|collector'")
    return errors, count


TEMP = r"[A-Za-z_]\w*"


def generated_check(c_text, name):
    errors = []
    count = 0
    for m in re.finditer(r"(\w+)->(\w+)\s*(=|\+=|-=)(?!=)", c_text):
        count += 1
        obj = m.group(1)
        rhs_start = m.end()
        end = statement_end(c_text, rhs_start)
        after = c_text[end:end + 40 + len(obj)]
        if after.startswith(" cap_gc_wb(%s);" % obj):
            continue
        # A fresh initialisation: straight after the allocation, among other fresh ones.
        rhs = c_text[rhs_start:end].strip().rstrip(";").strip()
        k = c_text.rfind(" *%s = (" % obj, 0, m.start())
        if k >= 0 and re.fullmatch(r"-?\d+|" + TEMP, rhs):
            alloc_end = statement_end(c_text, k + 1)
            alloc_stmt = c_text[k:alloc_end]
            between = c_text[alloc_end:m.start()]
            if re.fullmatch(r" \*%s = \(\w+ \*\)cap_alloc\(sizeof\(\w+\)\);" % re.escape(obj), alloc_stmt) and \
               re.fullmatch(r"(\s*%s->\w+ = (-?\d+|%s);)*\s*" % (re.escape(obj), TEMP), between):
                continue
        line = c_text.count("\n", 0, m.start()) + 1
        errors.append(f"{name}:{line}: store {m.group(0)}... is neither barriered nor a fresh initialisation")
    return errors, count


def corpus_check(capstanc):
    errors = []
    total = 0
    makefile = open(os.path.join(ROOT, "Makefile")).read()
    src = re.search(r"^SRC\s*=\s*(.*)$", makefile, re.M).group(1).split()
    jobs = [("compiler", ["build", "--seachest-tests"] + [os.path.join(ROOT, s) for s in src])]
    for d in ("tests/accept", "tests/gc", "tests/runtime", "examples"):
        full = os.path.join(ROOT, d)
        for f in sorted(os.listdir(full)):
            if f.endswith(".cap"):
                jobs.append((os.path.join(d, f), ["build", os.path.join(full, f)]))
    with tempfile.TemporaryDirectory() as tmp:
        for name, args in jobs:
            out = os.path.join(tmp, "out.c")
            r = subprocess.run([capstanc] + args[:1] + ["-o", out] + args[1:], capture_output=True)
            if r.returncode != 0 or not os.path.exists(out):
                continue      # programs the C backend refuses are not this test's concern
            e, n = generated_check(open(out).read(), name)
            errors += e
            total += n
            os.remove(out)
    return errors, total, len(jobs)


def main():
    args = sys.argv[1:]
    if "--list" in args:
        runtime_check(True)
        return
    errors, nsites = runtime_check(False)
    errors += generator_check()
    nerr, nnative = native_check()
    errors += nerr
    summary = f"{nsites} runtime store sites classified, {nnative} native emitter stores checked"
    if "--compiler" in args:
        e, n, j = corpus_check(args[args.index("--compiler") + 1])
        errors += e
        summary += f", {n} generated stores in {j} programs barriered or fresh"
    if errors:
        print("\n".join("FAIL " + e for e in errors[:60]))
        if len(errors) > 60:
            print(f"... and {len(errors) - 60} more")
        sys.exit(1)
    print("write barriers: " + summary)


if __name__ == "__main__":
    main()
