#!/usr/bin/env python3
"""Write-barrier site enumeration (docs/architecture/GENERATIONAL-GC.md §4).

usage: barrier_sites.py [--compiler <capstanc>] [--list]

A missed write barrier is a use after free (CWE-416). This test makes every place that
stores into a heap object visible, so that a new one without a barrier fails here:

(a) runtime helpers (runtime/capstan_rt.h, runtime/capstan_actors.h): every store through a pointer (an assignment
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
ACTORS = os.path.join(ROOT, "runtime", "capstan_actors.h")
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
pause sched_yield syscall mmap munmap mprotect madvise malloc calloc realloc free posix_memalign exit _exit
abort atexit raise signal sigaction sigemptyset sigaltstack setjmp longjmp
pthread_self pthread_getattr_np pthread_attr_getstack pthread_attr_destroy
pthread_get_stackaddr_np pthread_get_stacksize_np strtol strtoll strtoull qsort
getrandom arc4random_buf errno waitpid fork execve posix_spawn kill getpid getppid
memfd_create opendir readdir closedir fsync fdatasync realpath getcwd chdir umask
CMSG_FIRSTHDR CMSG_NXTHDR CMSG_DATA CMSG_LEN CMSG_SPACE sizeof offsetof
__atomic_load_n __atomic_store_n __atomic_compare_exchange_n
__builtin_expect __builtin_unwind_init __builtin_add_overflow __builtin_mul_overflow
__builtin_sub_overflow __builtin_clzll __builtin_ctzll __builtin_popcountll
va_start va_end va_arg isalpha isdigit isspace tolower toupper
if while for switch return do else case defined
""".split())
ALLOCATORS = {"cap_gc_alloc", "cap_gc_collect", "cap_gc_collect_kind", "cap_heap_collect_at_rest"}
# Macros known not to allocate. Any other name that is not a function of the headers and not
# in LIBC counts as allocating, whatever its case (review rv33 item 4).
NONALLOC_MACROS = {"CAP_LOC_FILE", "CAP_LOC_LINE", "CAP_UNLIKELY", "S_ISDIR", "S_ISLNK", "S_ISREG"}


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
            if c not in known and c not in LIBC and c not in NONALLOC_MACROS:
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
        if c in "\"'":
            # A C string or character literal: its brackets and semicolons are text (the
            # compiler's own messages hold some), so step over it, escapes included.
            q = c
            i += 1
            while i < len(text) and text[i] != q:
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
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


def check_fresh(text, fstart, site_start, origin, alloc, dest):
    """A fresh store: the destination's object was produced by the allocation `origin`
    (that statement assigns the destination's base variable), and no call that can allocate
    comes between that allocation and the store."""
    base = re.match(r"(?:\w+:)?&?\*?\s*(\w+)", dest).group(1)
    k = text.rfind(origin, fstart, site_start)
    if k < 0:
        return "the allocation %s is not before the store" % origin
    start = max(text.rfind(c, fstart, k) for c in ";{}") + 1
    if not re.search(r"\b%s\s*=(?!=)" % re.escape(base), text[start:k]):
        return "the allocation %s does not produce %s, the object stored into" % (origin, base)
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


def loose_definitions(text):
    """Every name that a line-start declaration gives a body to, found without FUNC's shape
    assumptions: a check that functions() missed none (review rv33 item 5)."""
    names = set()
    for m in re.finditer(r"^[A-Za-z_][^;{}=\n]*?\b(\w+)\s*\(", text, re.M):
        depth = 0
        i = m.end() - 1
        while i < len(text):
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        rest = text[i + 1:i + 300].lstrip()
        if rest.startswith("{") or (rest.startswith("__attribute__") and "{" in rest.split(";")[0]):
            names.add(m.group(1))
    return names


def runtime_check(listing):
    text = strip_comments(open(GC).read() + "\n" + open(RT).read() + "\n" + open(ACTORS).read())
    funcs = functions(text)
    for path in (GC, RT, ACTORS):
        one = strip_comments(open(path).read())
        missed = loose_definitions(one) - set(functions(one))
        if missed:
            raise SystemExit(f"FAIL {path}: the function parser missed {sorted(missed)}")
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
            why = check_fresh(text, a, start, detail, alloc, d)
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
        if f not in ("cap_gc_alloc", "cap_gc_alloc_body", "cap_gc_collect", "cap_heap_collect_at_rest"):
            errors.append(f"{f} starts a collection: only cap_gc_alloc and cap_heap_collect_at_rest (after their compiler barriers) may")
    # An actor's heap is also collected between two of its handlers, when no compiled code of the
    # actor is running (concurrency plan, P2). That entry begins with the same barrier.
    a, b = funcs["cap_heap_collect_at_rest"]
    if not text[a:b].lstrip().startswith("__asm__ __volatile__("):
        errors.append("cap_heap_collect_at_rest does not begin with the compiler barrier")
    # cap_gc_alloc_body is the allocator itself, split from its entry so that an allocation that
    # collects takes its roots in an entry frame of its own (#1190). It is reached only through
    # cap_gc_alloc, after the barrier: directly, or through cap_gc_alloc_collecting,
    # cap_gc_alloc_below_entry and cap_gc_alloc_body_out_of_line, which nothing else calls.
    reach = {"cap_gc_alloc_body": {"cap_gc_alloc", "cap_gc_alloc_body_out_of_line"},
             "cap_gc_alloc_body_out_of_line": {"cap_gc_alloc_below_entry"},
             "cap_gc_alloc_below_entry": {"cap_gc_alloc_collecting"},
             "cap_gc_alloc_collecting": {"cap_gc_alloc"}}
    for callee, allowed in reach.items():
        if callee not in funcs:
            errors.append(f"{callee} is missing: the allocator's entry and body are expected as in #1190")
            continue
        for f, (x, y) in funcs.items():
            if f != callee and re.search(r"\b" + callee + r"\s*\(", text[x:y]) and f not in allowed:
                errors.append(f"{f} calls {callee}: only {sorted(allowed)} may, so every allocation passes cap_gc_alloc's barrier")
    return errors, len(found)


def generator_check():
    errors = []
    src = open(os.path.join(ROOT, "compiler", "codegen.cap")).read()
    allowed = None
    for n, line in enumerate(src.split("\n"), 1):
        # A generator returns string, or C source as CSource or CChunk (CSOURCE-V0.2).
        m = re.match(r"(?:string|CSource|CChunk) (\w+)\(", line)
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
    "emit_gates": "the kernel's processor tables, outside the heap",
    "emit_protections": "one of the kernel's own words, an integer",
    "x86_come_back": "the kernel's page of saved registers, outside the heap",
    "emit_machine_enter": "the kernel's page of saved registers, outside the heap",
    "emit_program_start": "a program's own words in its data segment, all integers",
    "emit_program_syscalls": "a program's own words, and buffers the runtime gave on its stack or in fixed words",
}
NATIVE_FILES = ("native.cap", "native_schooner.cap", "native_schooner_arm.cap", "native_mac.cap")
NATIVE_TAGS = {"scalar", "null", "atomic", "collector"}
NATIVE_COPY_TAGS = {"atomic", "fresh", "null", "nonheap", "stack", "collector"}


def native_check(src=None, name="native.cap"):
    """the files of NATIVE_FILES (`name`): every store(g, ...) not through store_heap is to the stack, to
    the fixed data words, in an allowlisted function, or tagged with why it needs no barrier.
    A store whose base is not a register name (a variable) is reported, since what it
    addresses cannot be read from the call (rv33 item 6). Byte stores (storeb) and block
    copies or fills (rep movsb, rep stosb) carry a `// heap-copy:` tag saying why they need
    no barrier, unless their function is allowlisted."""
    errors = []
    fn = None
    count = 0
    if src is None:
        src = open(os.path.join(ROOT, "compiler", name)).read()
    for n, line in enumerate(src.split("\n"), 1):
        m = re.match(r"(?:export )?\w[\w<>]* (\w+)\(", line)
        if m and line.rstrip().endswith("{"):
            fn = m.group(1)
        for c in re.finditer(r"(?<![\w])store\(g, ([^,]+), ([^,]+),", line):
            count += 1
            base, disp = c.group(1).strip(), c.group(2)
            if fn in NATIVE_ALLOW:
                continue
            if not re.fullmatch(r"R[A-Z0-9]+", base):
                errors.append(f"compiler/{name}:{n}: store through '{base}', not a named register, in {fn}: "
                              "use store_heap, or a register the check can classify")
                continue
            if base in ("RBP", "RSP") or "ND_" in disp:
                continue
            tag = re.search(r"// heap-store: (\w+)", line)
            if tag and tag.group(1) in NATIVE_TAGS:
                continue
            errors.append(f"compiler/{name}:{n}: store into [{base} + {disp.strip()}] in {fn} is not through store_heap "
                          "and not tagged '// heap-store: scalar|null|atomic|collector'")
        copy = re.search(r"(?<![\w])(storeb\(g,|rep_movsb\(g\)|rep_stos[bq]\(g\)|nb\(g, 243\);)", line)
        if copy and fn not in NATIVE_ALLOW and fn not in ("storeb", "rep_movsb", "rep_stosb", "rep_stosq", "repe_cmpsb"):
            if copy.group(1) == "nb(g, 243);" and "nb(g, 170)" not in src.split("\n")[n] and "170" not in line:
                continue          # a rep prefix for something other than stosb (repe cmpsb)
            count += 1
            tag = re.search(r"// heap-copy: (\w+)", line)
            if not (tag and tag.group(1) in NATIVE_COPY_TAGS):
                errors.append(f"compiler/{name}:{n}: byte store or block copy in {fn} without a "
                              "'// heap-copy: atomic|fresh|null|nonheap|stack|collector' tag")
    return errors, count


TEMP = r"[A-Za-z_]\w*"


def object_before(c_text, i):
    """The expression whose `->` starts at i: identifiers, `->`, `.`, and balanced
    parentheses or brackets, read backwards."""
    # The emitter writes `o -> f` with spaces, as C source built as CSource separates tokens
    # (CSOURCE-V0.2): spaces right before a `->` belong to it.
    j = i
    while j > 0 and c_text[j - 1] == " ":
        j -= 1
    while j > 0:
        c = c_text[j - 1]
        if c.isalnum() or c == "_" or c == ".":
            j -= 1
        elif c == ">" and j >= 2 and c_text[j - 2] == "-":
            j -= 2
            while j > 0 and c_text[j - 1] == " ":
                j -= 1
        elif c in ")]":
            close, open_ = c, "(" if c == ")" else "["
            depth = 0
            k = j - 1
            while k >= 0:
                if c_text[k] == close:
                    depth += 1
                elif c_text[k] == open_:
                    depth -= 1
                    if depth == 0:
                        break
                k -= 1
            j = k
        else:
            break
    return c_text[j:i]


STORE_ARROW = re.compile(r"->\s*(\w+)((?:\s*\.\s*\w+|\s*\[[^\]]*\])*)\s*(=|\+=|-=|\*=|/=|\|=|&=|\^=|<<=|>>=)(?!=)")


def generated_check(c_text, name):
    """Every store through `->` (whatever the object expression, and with any member or
    index after the field) is emit_heap_store's shape, `o->f = v; cap_gc_wb(o);` with o a
    plain name, or a fresh initialisation straight after o's allocation."""
    errors = []
    count = 0
    for m in STORE_ARROW.finditer(c_text):
        count += 1
        raw = object_before(c_text, m.start())
        obj = raw.strip()
        plain = re.fullmatch(TEMP, obj) is not None and not m.group(2).strip()
        rhs_start = m.end()
        end = statement_end(c_text, rhs_start)
        after = c_text[end:end + 40 + len(obj)]
        if plain and m.group(3) == "=" and after.startswith(" cap_gc_wb(%s);" % obj):
            continue
        rhs = c_text[rhs_start:end].strip().rstrip(";").strip()
        k = max(c_text.rfind(" *%s = (" % obj, 0, m.start()), c_text.rfind(" * %s = (" % obj, 0, m.start())) if plain else -1
        if k >= 0 and m.group(3) == "=" and re.fullmatch(r"-?\d+|" + TEMP, rhs):
            alloc_end = statement_end(c_text, k + 1)
            alloc_stmt = c_text[k:alloc_end]
            between = c_text[alloc_end:m.start() - len(raw)]
            if re.fullmatch(r" \* ?%s = \(\w+ \*\)cap_alloc\(sizeof\(\w+\)\);" % re.escape(obj), alloc_stmt) and \
               re.fullmatch(r"(\s*%s\s*->\s*\w+ = (-?\d+|%s);)*\s*" % (re.escape(obj), TEMP), between):
                continue
        line = c_text.count("\n", 0, m.start()) + 1
        errors.append(f"{name}:{line}: store {obj}{m.group(0)[:40]}... is neither barriered nor a fresh initialisation")
    return errors, count


def corpus_check(capstanc):
    errors = []
    total = 0
    makefile = open(os.path.join(ROOT, "Makefile")).read()
    src = re.search(r"^SRC\s*=\s*(.*)$", makefile, re.M).group(1).split()
    # The compiler reaches Seachest's internals by its pinned text, with no option; a program
    # whose flags hold a test option is built by the test compiler (option B, CSOURCE-V0.2 §12).
    test_compiler = os.path.join(ROOT, "build", "capstanc-test")
    jobs = [("compiler", ["build"] + [os.path.join(ROOT, s) for s in src])]
    for d in ("tests/accept", "tests/gc", "tests/runtime", "examples"):
        full = os.path.join(ROOT, d)
        for f in sorted(os.listdir(full)):
            if f.endswith(".cap"):
                # A program's own compiler flags (its `// flags:` line), as tests/run.sh builds it.
                flags = re.findall(r"^// flags: (.*)$", open(os.path.join(full, f), encoding="latin-1").read(), re.M)
                jobs.append((os.path.join(d, f), ["build", "--stdlib", os.path.join(ROOT, "lib", "std")]
                             + (flags[0].split() if flags else []) + [os.path.join(full, f)]))
    with tempfile.TemporaryDirectory() as tmp:
        for name, args in jobs:
            out = os.path.join(tmp, "out.c")
            compiler = test_compiler if any(o in args for o in ("--privileged-tests", "--seachest-tests")) else capstanc
            r = subprocess.run([compiler] + args[:1] + ["-o", out] + args[1:], capture_output=True)
            if r.returncode != 0 or not os.path.exists(out):
                errors.append(f"{name}: did not compile, so its stores were not checked: "
                              + (r.stdout + r.stderr).decode(errors="replace")[-300:])
                continue
            e, n = generated_check(open(out).read(), name)
            errors += e
            total += n
            os.remove(out)
    # A floor near the corpus's size on 11 December 2026 (2044 stores, 154 programs): a check
    # that silently saw nothing would pass.
    if len(jobs) < 150 or total < 2000:
        errors.append(f"the corpus check saw only {total} stores in {len(jobs)} programs (floor: 2000 in 150)")
    return errors, total, len(jobs)


def self_test():
    """The checks must reject each shape they exist to reject (review rv33 items 2, 3, 6)."""
    fails = []

    def gen(snippet, want_errors):
        e, n = generated_check(snippet, "self-test")
        if n == 0 or bool(e) != want_errors:
            fails.append(f"generated_check {'accepted' if want_errors else 'rejected'}: {snippet!r} ({e})")

    gen("({ __auto_type _t1 = u_o; _t1->f_x = v; cap_gc_wb(_t1); })", False)
    gen("({ S_T *_t1 = (S_T *)cap_alloc(sizeof(S_T)); _t1->f_a = _t2; _t1->tag = 3; _t1; })", False)
    gen("(u_o)->f_x = 1;", True)
    gen("({ _t1->f_a.b = 1; cap_gc_wb(_t1); })", True)
    gen("({ _t1->f_a[2] = 1; cap_gc_wb(_t1); })", True)
    gen("({ _t1->f_x = v; })", True)
    gen("({ _t1->f_x = v; cap_gc_wb(_t2); })", True)
    gen("({ _t1->f_x += 1; cap_gc_wb(_t1); })", True)
    gen("({ u_a->f_b->f_c = v; cap_gc_wb(u_a); })", True)
    gen("({ S_T *_t1 = (S_T *)cap_alloc(sizeof(S_T)); _t1->f_a = fn_make(); _t1; })", True)
    alloc = {"cap_alloc"}
    fresh_fn = "{ A = cap_alloc(1); B = cap_alloc(2); A->f = y; }"
    cases = [(fresh_fn, "cap_alloc(1)", "A->f", True),     # allocate A, allocate B, store into A
             (fresh_fn, "cap_alloc(2)", "A->f", True),     # the named allocation is B's
             ("{ A = cap_alloc(1); A->f = y; }", "cap_alloc(1)", "A->f", False)]
    for text, origin, dest, bad in cases:
        why = check_fresh(text, 0, text.index(dest), origin, alloc, dest)
        if bool(why) != bad:
            fails.append(f"check_fresh {'accepted' if bad else 'rejected'} {dest} after {origin} in {text!r}")
    e, _ = native_check("void x(NGen g) {\n    store(g, base, 8, RAX);\n    storeb(g, RDX, 0, RAX);\n"
                        "    rep_movsb(g);\n    store(g, RDX, 8, RAX);\n}")
    if len(e) != 4:
        fails.append(f"native_check found {len(e)} of 4 planted stores: {e}")
    if fails:
        raise SystemExit("FAIL self-test: " + "; ".join(fails))


def main():
    args = sys.argv[1:]
    self_test()
    if "--list" in args:
        runtime_check(True)
        return
    errors, nsites = runtime_check(False)
    errors += generator_check()
    nerr, nnative = [], 0
    for name in NATIVE_FILES:
        found, stores = native_check(name=name)
        nerr += found
        nnative += stores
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
