# Paths v0.1: a name is not a place

**Status: design accepted by David on 9 December 2026 (20:37 AEDT, in conversation), with decision D4
changed to Unicode names; the decisions are recorded in section 7.1. Nothing in this document is
implemented yet.** It is written against
`main` at `2cf6ae08`. Coordination issue: [#1033](https://github.com/DavidFernee/Capstan/issues/1033).
It follows the sink types ([SINK-TYPES-V0.1.md](SINK-TYPES-V0.1.md): step 3 "paths", step 6
"`args()` returns `List<Tainted>`", decision S4) and uses the method of the CSV design
(`SINK-TYPES-CSV-V0.1.md`, branch `lane/language/sink-csv`): where a spelling rule had ways round
it, the rule moves into the type. It closes three open items together: paths as a sink, `args()`
as untrusted input (#989; I05 decision Q3), and the integer workspace descriptors (I05 decision
Q2), which with the ambient file builtins are finding F05 of the I05 contract (section 6).
**Author:** Claude (review session, paths-design sub-agent).

## 1. What is wrong

A file is reached today by a `string`. The string does two jobs at once: it says *where the
program is allowed to be* and *which file it wants there*. Nothing in the language holds the
first, so every file builtin has the authority of the whole process, from any function.

### 1.1 What exists

| Builtin | The path is | The checker refuses | The runtime refuses |
|---|---|---|---|
| `read_file(path, max)` | `string` | `Tainted` (CWE-20), `Secret` (CWE-200) | empty, a NUL byte, anything but a regular file. Links are followed |
| `write_file`, `write_html_file`, `write_log_file`, `write_csv_file` (and `write_c_file` on `lane/language/sink-stack`) | `string` | the same | empty, a NUL byte. Opened with `fopen(path, "wb")`: links followed, the file truncated in place |
| `workspace_open(root)` → `int`, `workspace_read_file(int, relative, max)`, `workspace_close(int)` | `string`, and the root is a descriptor **number** | nothing | `.`, `..`, absolute, links (`openat2`). Linux only; the native backend does not have them |
| `host_directory(root, "rights")` → `Directory?` | `string` root; rights a literal | a call outside `main` or a test (CWE-250); rights that are not a literal (CWE-732) | a root that is not absolute or has a link in it |
| `dir_sub`, `dir_read`, `dir_list`, `dir_write`, `dir_create`, `dir_make`, `dir_remove` | a `Directory`, and a `string` beneath it | nothing about the string | `.`, `..`, absolute, NUL (−1); a link or a mount crossing (−20); a hard link or a non-regular file (−23). Verified: `p00` |
| `validate_path(t)` → `string?` | | | the alphabet `A–Z a–z 0–9 _ - .` and `/`; the segment rules of SPEC |
| `args(n, bytes, total)` → `List<string>` | | | bounds only |
| `secret_env("NAME", max)` → `Secret?` | | a `Secret` is not a path (`p23`) | |
| `import "x.cap"`; `capstanc -o`, `--stdlib`, `--rt`, `--map`, source files | strings from `args()` | an import with `..`, absolute, or outside the alphabet (CWE-22) | nothing more |

There is no `file_exists`, no listing outside `dir_list`, and no `fs` or `io` module in `lib/std`
on `main`; `std/path` and `std/fs` exist on `lane/stdlib/path` and `lane/stdlib/fs-lib` (#981),
where `Path` is a library struct whose text is handed to `dir_*` as a `string`. No grant or policy
governs file access as such: R2 keeps a critical effect behind a grant only below a public entry
point, and `read_file` is in class E0 ("computes or reads"), so not even that applies to it.
`--path-prefix-map OLD=NEW` rewrites the names a native executable records; it grants and
refuses nothing.

**The one rule.** `expect_type(..., TY_STR, "read_file() path")` in `compiler/checker.cap`:
`Tainted` is not `string`, so `write_file("/tmp/x-" + t, …)` is `error[CWE-20]` (`p22`). The
routes round it are the ones SINK-TYPES-V0.1 section 1 describes, and four more that no taint
rule could see:

1. A run-time string that is not `Tainted`: an argument (P01, P02), a value compared into
   existence (P08), the output of a validator meant for something else (P05, P06), a number (P20).
2. Fixed text is not examined at all: `..`, an absolute path, NUL, a device, `/proc`, `/dev/stdout`
   (P03, P04, P09, P12, P13, P14, P19).
3. The operating system resolves the string, not the checker: links, a second resolution, case
   (P06, P07, P15, P21).
4. A capability's root is itself a string (P17), and its names are strings (P18).
5. A descriptor is a number (P16).

### 1.2 Reproducers

In [sink-paths-reproducers/](sink-paths-reproducers/) (`.cap.txt`, deliberately not in `tests/`).
Compiled with `capstanc build --release` by the checker of `main` (`2cf6ae08`) and of
`lane/language/sink-stack` (`698a4462`): both accept and refuse the same programs. Run on Linux
x86-64 in the directory the README there builds.

| | Program | Checker | Observed |
|---|---|---|---|
| P00 | baseline: `dir_read(d, "../…")`, absolute, NUL, a link, a hard link | accepted | all refused at run time: −1, −1, −1, −20, −23 |
| P01 | `read_file(args()[0], …)` | accepted | `/etc/passwd`: 2,792 bytes; `../victim/secret.txt`: 15 bytes |
| P02 | `write_file(args()[0], …)` | accepted | created `../victim/p02-created.txt` |
| P03 | `const string UP = "../../…/etc/hostname"` | accepted | read |
| P04 | a helper with no parameter reads `/etc/passwd` and writes an absolute path | accepted | both done; `main` shows nothing |
| P05 | `read_file("/etc/" + validate_ident(line), …)` | accepted | input `passwd`: 2,792 bytes |
| P06 | `read_file(validate_path(line), …)`, where `uploads/report` is a link | accepted | 2,792 bytes of `/etc/passwd` (CWE-59) |
| P07 | `write_file(validate_path(line), …)`, where `uploads/out.txt` is a link | accepted | the link's target outside the directory was overwritten (CWE-61) |
| P08 | a `string` built from input by comparison with an alphabet | accepted | input `/etc/passwd`: 2,792 bytes |
| P09 | `read_file("/proc/self/environ", …)` | accepted | the whole environment, 17,437 bytes, as `Tainted` text: what `secret_env()` keeps as `Secret` |
| P10 | a path read from `manifest.txt`, validated, opened | accepted | 2,792 bytes of `/etc/passwd` through the link |
| P11 | a name from the network (`Tainted`), validated, opened | accepted | the same |
| P12 | `read_file("p12.txt\0.png", …)`, and the write | accepted | none and `false`: refused only when it runs (CWE-158) |
| P13 | `write_file("outdir/", …)`; `write_file("./a//b/../p13.txt", …)` | accepted | `false`; written to `a/p13.txt` |
| P14 | `write_file` to `NUL`, `report.txt:hidden`, `COM1.txt`, `x/..namedfork/rsrc` | accepted | three ordinary files made on Linux; on Windows the first is the null device and the second an alternate data stream (CWE-67, CWE-69) |
| P15 | `if (p == "secret.key") { deny }` then `read_file(p, …)` | accepted | `SECRET.KEY` is not denied; on Linux the open then fails, on a case-insensitive volume (APFS, NTFS) it opens the file (CWE-178). Not observed: no such volume was available |
| P16 | a helper counts descriptors into `workspace_read_file(fd, …)`, then `workspace_close(1)` | accepted | "descriptor 4 forged: read 3 bytes"; standard output closed, the next line lost, exit status 0 |
| P17 | `host_directory("/", "read,write,create,list")`; `host_directory(args()[0], …)` | accepted | the whole file system as one `Directory`; a root for any argument |
| P18 | `dir_create(d, name, …)` with `-rf`, `a\nINFO forged line`, `CON`, `report.txt:hidden`, `café` in two normalisation forms, `.git` | accepted | all seven created (each returned 0) |
| P19 | `write_file("/dev/stdout", copy(input))` | accepted | a forged log line and a terminal escape on standard output: the print rule (S1) bypassed by path |
| P20 | `read_file($"/proc/{pid}/cmdline", …)`, `pid` from `validate_range` | accepted | another process's command line, 199 bytes |
| P21 | read `spool/job.txt`, decide, write `spool/job.txt` | accepted | the file was swapped for a link in between; the target outside was overwritten (CWE-367) |
| P22 | baseline: `write_file("/tmp/x-" + t, …)`, `t` `Tainted` | **refused**, CWE-20 | |
| P23 | baseline: `read_file(secret, …)` | **refused**, CWE-200 | |
| P24 | `capstanc build -o out.c`, where `out.c` is a link | | the link's target was replaced by generated C |
| P25 | `capstanc check /etc/passwd` | | the file's first line is printed in the diagnostic |
| P26 | `import "lib/inside.cap"`, a link to a file outside the project | accepted | the outside file is compiled in; the lexical rule (`import "../…"`) does refuse |
| P27 | `capstanc check --stdlib fakestd` | | `import std "core"` loads `fakestd/core.cap` |

The atlas says of CWE-22, 23, 36 and 73 "Prevented: rejected at compile time", and of CWE-367
"Inexpressible: there is no separate existence check". P01 to P11 and P21 are counter-examples.

## 2. The rule, as a programmer reads it

> **No string names a place.** A file operation takes a `Directory`, which is the authority, and
> a `RelPath`, which is a name beneath it. Program text cannot make a `Directory`; only a
> validator makes a `RelPath`.
>
> Two decisions govern this section where it is read alone: which names a `PathName` may hold is
> D4 (section 7: Unicode names in NFC, not only portable ASCII), and a path is never an argument
> of `run()` until programs declare their interfaces (S3a, [SINK-TYPES-V0.1.md](SINK-TYPES-V0.1.md)
> section 7).

Three types:

| Type | What it is | The only ways to make one |
|---|---|---|
| `Directory` | a directory the program was given, with rights (`read`, `write`, `create`, `list`) | an issuer, in `main` or a test only (below); `dir_sub(d, p, "rights")`, with at most `d`'s rights |
| `PathName` | one name: 1 to 255 bytes of `A–Z a–z 0–9 _ - .`, that today's `validate_path()` accepts as a segment (not `.`, not `..`, no leading `-`, `..` or `._`, no trailing `.`, not a Windows device name) | fixed text the compiler has validated; `validate_name(t)`; `arg_name(i)`; `path_name(p)` |
| `RelPath` | one or more `PathName`s: a path that goes down and never up | a `PathName`; fixed text the compiler has validated; `validate_path(t)`; `path_join(a, b, ...)` |

```java
int main() {
    List<Tainted> a = args(8, 4096, 8192);
    if (a.len() < 2) { return 2; }
    if (let reports = host_arg_directory(0, "read,create")) {      // the operator's first argument
        if (let name = validate_name(a[1])) {                      // "q3.csv", never "../q3.csv"
            return summarise(reports, name);
        }
    }
    return 1;
}

int summarise(Directory reports, PathName name) {
    if (let text = dir_read(reports, path_join("incoming", name), 1048576)) {
        CsvText out = ...;
        return dir_create(reports, path_join("summaries", name), out);
    }
    return dir_error(reports);
}
```

**Names.**

- `+` and `+=` are not defined on `PathName` or `RelPath`, with anything. There is no
  interpolation into them and `join()` does not take them. A separator is written by
  `path_join()` and by nothing else.
- Fixed text (a literal, a `const string`, a join of those) converts to `PathName` or `RelPath`
  **only whole**, and only if the compiler's own run of the validator accepts its value:
  `dir_read(d, "fonts/DejaVuSans-Latin.ttf", n)` compiles; `"../x"`, `"/etc/passwd"`, `"a//b"`,
  `"out/"`, `"NUL"`, `"x.txt:s"` and `"a\0b"` are `error[CWE-22]` (CWE-158 for the NUL, CWE-67
  for the device) at the literal.
- A computed name goes through a validator, which takes `Tainted` or `string`:
  `validate_name($"report-{n}.csv")` → `PathName?`. A number is not a path hole (choice C6).
- `path_join(a, b, ...)` takes two or more `RelPath` values (a `PathName` and valid fixed text are
  ones) and is total. Depth (64 names) and length (4,096 bytes) are limits of the operation that
  uses the path (−8, as now), not of the value.
- Out of a path: `path_text(p)` → `string`; `path_name(p)` → the last `PathName`;
  `path_parent(p)` → `RelPath?`; `==` between two paths compares bytes. A `RelPath` may fill a
  hole of `print()` and `LogText` and is an `Arg` of `run()` (its alphabet has no control byte and
  no leading `-`).

**Operations.** Each takes a `Directory` first and a `RelPath` second; none takes a `string`:

| | |
|---|---|
| `dir_read(d, p, max)` → `Tainted?`, `dir_list(d, p, max)` and `dir_list(d, max)` (for `d` itself) → `List<Tainted>?` | as now |
| `dir_write(d, p, data)`, `dir_create(d, p, data)`, `dir_make(d, p)`, `dir_remove(d, p)` → `int` | as now; `data` is whatever decision S2 lets a file hold. As implemented (rv14 B2): `dir_write` and `dir_create` take fixed text or `Bytes`; each text format has its own sink bound to its extensions (`dir_write_html` .html/.htm, `dir_write_csv` .csv, `dir_write_log` .log/.txt, `dir_write_json` .json, `dir_write_c` .c/.h), checked at compile time for a fixed name and at run time (−25, `HOST_FS_FORMAT_MISMATCH`) for a validated one; `CSource`, `JsonText` and `Bytes` are made only by the encoders of the modules SPEC lists |
| `dir_sub(d, p, "rights")` → `Directory?`, `dir_error(d)`, `host_close(d)` | as now |

`read_file`, `write_file`, `write_html_file`, `write_log_file`, `write_csv_file`, `write_c_file`,
`workspace_open`, `workspace_read_file`, `workspace_close` and the string form of
`host_directory` are **removed**. There is no operation that asks a question about a name
(no "exists", no "is a directory"): a program finds out by doing (`dir_create` fails with
`HOST_FS_EXISTS`; `dir_read` gives none and `dir_error` says why).

**Roots.** Four issuers, callable only in `main` or a test (CWE-250, the existing rule), each with
rights as a literal (CWE-732, the existing rule). None takes text from the program:

| Issuer | Whose choice it carries |
|---|---|
| `host_start_directory("rights")` → `Directory?` | the directory the operator started the program in |
| `host_temp_directory()` → `Directory?` | nobody's: a new, empty directory only this process can open, in the system's temporary location (not `$TMPDIR`), all rights |
| `host_arg_directory(i, "rights")` → `Directory?` | the operator's: command-line argument `i` names a directory |
| `host_arg_parent(i, "rights")` → `Directory?`, with `arg_name(i)` → `PathName?` | the operator's: argument `i` names a file; the program gets the directory that holds it and the file's own name |

The index `i` is a position in `args()`; one outside it gives none. No value the program computed
is ever a root's name, and the program does not open the argument either: its launcher does
(section 2.1). Argument text is resolved once, as the operator's shell would resolve it (relative
to the start directory, links in the directory part followed); from then on everything is relative
to the opened directory. The
last component of a file argument is never followed: `-o out.c` where `out.c` is a link is
refused (P24). In a set-user-ID or set-group-ID process the three issuers that carry the
operator's choice give none: there the caller is not the authority. A test's natural root is
`host_temp_directory()`.

**2.1 Preopened directories (decision 18, 13 December 2026).** A program never opens a path
string taken from its command line: whatever launches it opens each directory and passes the
handle already open, as WASI preopens are (decision 8, built as a launcher). The runtimes (C,
native, stage 0) open nothing for `host_arg_directory` and `host_arg_parent`. They read the
environment variable

    CAPSTAN_PREOPENS=PID:DIGEST;I:K:F,I:K:F,...

once, before `main`, and the issuers use only what was accepted then:

- `PID` is the process the launcher ran (it execs the program, which keeps the ID). `DIGEST` is
  16 lowercase hexadecimal digits of SipHash-1-3 with key 0 over the program's arguments, each as
  its length in decimal, `:` and its bytes. The variable is bound to one process and one command
  line: a program the launched one runs (as a child, or by exec with other arguments) and a
  program launched with the wrong `--command-words` get nothing, even though they inherit it.
  The program's own name (`argv[0]`) is not part of the digest: the positions the issuers take
  start after it, and the process ID already ties the variable to the exec the launcher made.
  Adding it is an open option (on the backlog), not a gap in the binding.
- `I` is an argument's position, `K` is `d` (the directory argument `I` names, for
  `host_arg_directory`) or `p` (the directory that holds its last name, for `host_arg_parent`)
  and `F` is a descriptor number of 3 or more. The variable holds digits, two letters, hex digits
  and separators, never a path.
- The whole variable is refused, by every runtime, if it is over 64 KiB (it fails closed: a
  launch passing that many directories gives none), malformed, bound to another process or other
  arguments, or if any entry is listed twice, names a position past the last argument, or names a
  descriptor that is not an open directory at start-up, or if its entries name more than 1024
  distinct descriptors (each distinct descriptor is checked once).
- An accepted variable's descriptors are marked close-on-exec and kept open for the whole run,
  so a number can never come to name a descriptor the program opened itself (with other rights);
  each issue is a fresh duplicate, close-on-exec. The C runtime and stage 0 then remove the
  variable from the environment; a native program's environment cannot change after start-up,
  and its runtime records in one fixed word (`RT_D_PREOPENS`) that the variable was accepted. The
  native runtime checks it on its 1 MiB start-up heap, before the heap proper exists, so nothing
  it allocates stays and `CAPSTAN_MAX_HEAP` limits the program exactly as before. That check
  allocates a 17-byte copy of the start of each environment entry (to find the variable), the
  variable's value (at most 64 KiB: a longer one is refused before it is copied), one short
  `/proc/self/stat` line, and one stat result for each distinct descriptor (at most 1024): the
  digest is computed as a stream over the argument bytes and the entries are parsed in place, so
  the number and size of the arguments do not matter.
- Issuing does not check the variable again. The C runtime and stage 0 look the argument up in
  the table recorded at start-up; the native runtime finds its entry in the same accepted text
  in one linear pass, allocating only a copy of the variable on the program's heap, and recomputes
  no digest.
- The argument must still exist (position, length, and for `p` a last name that `validate_name`
  accepts), and in a set-ID process nothing is issued, as before.

`bin/capstan-launch [--command-words N] PROGRAM [ARG...]` is the launcher. For each argument it
opens, relative to the start directory and following links as the shell would, the directory the
argument names (if it is one) and the directory that holds its last name (the argument up to its
last `/`, or `.`); it does not guess which arguments are paths, so the program's authority is
exactly what it was when the runtime opened the argument itself. On Linux the directories are
opened `O_PATH` (search permission is enough, as in the runtimes), elsewhere read-only; always at
descriptor 4 or above, since descriptor 3 is where a native image writes its result record, (a closed standard descriptor is first opened on `/dev/null`). A missing
directory or parent gets no descriptor and the issuer gives none; a file argument's last name is
not opened by the launcher at all, and the runtime opens it only beneath the passed directory, so
a link there is still refused (`HOST_FS_DENIED`). The launcher is a Python script using only the
interpreter's built-in modules (`errno`, `os`, `sys`): bash cannot open `O_PATH`, and a
search-only directory (mode 0711) must stay usable. Run without `-I -S` (by its shebang), it runs
itself again isolated before doing anything, so `PYTHONPATH` and site packages never apply.
`build/capstanc` and the other toolchain programs are built as `build/NAME.bin` with `build/NAME`
a wrapper that finds itself through any symlink (`readlink -f`) and runs `NAME.bin` through the
launcher, so every existing command line keeps working; `bin/capstan run`, `bin/capstan native`
(its drivers) and the test harnesses run compiled programs through it. Another launcher may write
the variable itself, following the rules above. Run with no launcher, a program gets no Directory
from any argument. `tests/fs/fs_launch.py` tests the runtimes and the launcher, the refusals above
included; `tests/unit/no_path_opens.py` checks the runtimes' source: no issuer, and no runtime
function an issuer calls, opens a path or uses the process's directory, and every open not beneath
a descriptor names a fixed path.

**Untrusted text.**

- `args(max_count, max_bytes, max_total)` returns `List<Tainted>`. Comparing an argument with
  fixed text (`a[i] == "--release"`) stays allowed, so option parsing reads as before. Out of an
  argument: `validate_int`, `validate_range`, `validate_ident`, `validate_name`, `validate_path`,
  `url`, the `escape_*` functions, and the two issuers above by position.
- The environment: `secret_env()` is the only reader and gives a `Secret`, which is not a path
  (`p23`). If a plain reader is ever added it returns `Tainted`. No issuer takes its root from the
  environment (choice C12).
- File contents (`dir_read`), names (`dir_list`) and network input are `Tainted` already. A name
  among them becomes a `PathName` or `RelPath` through the validators, and is then a name beneath
  a `Directory` the program already holds, never a new place.

## 3. Every choice, and why

**C1. Authority and name are two values.** The alternative, one validated type that
`read_file()` takes (`std/path` today), fails on P06, P07, P10 and P21: validation is not
confinement (STDLIB-V06 section 2, findings 1, 2 and 12). What confines is resolution beneath a
descriptor, and a descriptor needs a value to live in. That value is `Directory`, which exists.

**C2. Fixed text is a path only whole; `+` is not defined.** This is the CSV lesson (its C3) with
one difference. In a path the grammar is `/`, `.`, `..`, a leading `/`, NUL, and on Windows `\`
and `:`. If fixed text may be joined to a path, the programmer may write them: `p + "/../x"`,
`"/" + p`, `p + "\0.png"`. So nothing joins. Unlike a CSV field, though, a *whole* literal can be
checked completely by the compiler, with the function `validate_path()` runs, because nothing is
adjacent to it. Alternative A, a text type with literal joins (`dir + "/" + name`), reintroduces
the grammar. Alternative B, no literal at all, makes each of the 125 literal call sites of
section 5.2 unwrap an optional that the compiler could have decided.

**C3. The alphabet stays `validate_path()`'s.** A name is ASCII letters, digits, `_`, `-`, `.`.
The alternative is "any byte but `/` and NUL", which is all that confinement needs on Linux and
macOS. It is refused because of P18: `-rf` (an option to the next program, CWE-88), a line break
(a forged log line, CWE-117), `CON` and `x:stream` (another object on Windows, CWE-67, CWE-69),
two spellings of `café` (one name or two, by file system, CWE-178). With the narrow alphabet a
path is also printable and an `Arg` without further escaping. The cost: a file whose name has a
space or a non-ASCII letter cannot be opened by name; `dir_list` still shows it, as `Tainted`
text. Of the 2,469 files this repository tracks, none has such a name. Decision D4.

**C4. Two types, one kind.** `PathName` exists because "one name, no separator" is the check an
upload name, a listed entry and `arg_name()` need, and because `path_name(p)` has to return
something. Both are one type kind with two names, as `CsvField` and `CsvText` are (CSV C7): a
`PathName` converts to a `RelPath`, not the reverse.

**C5. `path_join()` is total.** The alternative, an optional result because of the depth and
length limits, puts a check on every join for a failure the operation reports anyway (−8).

**C6. A number is not a path hole.** In every text type an `int` hole is safe. In a path `-5`
leads with `-`, and P20 shows a number selecting another process. `validate_name($"job-{n}")`
costs one unwrap and uses the one rule.

**C7. A root is designated by position, not by value.** SINK-TYPES-V0.1 S4 (approved) allows a
literal root in `main`, and an operator-supplied one "through a separately named issuer that the
audit counts". This design keeps the second half and drops the first: P17's
`host_directory("/", "read,write,create,list")` is the whole process's authority, spelled in
`main`. A `Tainted` parameter would not do either, because `taint("/etc")` makes `Tainted` from
fixed text. An index cannot carry text. This narrows an approved decision, so it is decision D2.

**C8. The start directory is a root.** Without it every program that reads `fonts/…` beside
itself needs an argument. It is the operator's choice as much as an argument is, it is issued in
`main` with literal rights, and the audit counts it. The alternative (arguments only) is stricter
and breaks the 104 relative-literal call sites instead of rewriting them. Decision D5.

**C9. The temporary directory is new and private.** Not `$TMPDIR` (the environment choosing a
place, CWE-427) and not a shared `/tmp` name (CWE-377, CWE-379): created with a random name,
mode 0700, exclusively. The runtime removes it at `host_close` if it is empty.

**C10. The operator's file is a directory and a name.** `capstanc x.cap` needs `x.cap` and what
it imports beside it; `-o out.c` is replaced atomically, which needs a temporary file in the same
directory. So the unit the operating system works in is the parent directory. The alternative, a
`File` capability, is narrower authority for a lone read and is worth having later; it adds a
handle type and its own read and write for every content type. Decision D6.

**C11. No operator authority in a set-ID process.** There `argv` and the working directory
belong to a less privileged caller. `getauxval(AT_SECURE)` on Linux, `issetugid()` on macOS.

**C12. No root from the environment, and no `env()` reader in this version.** A wrapper that
wants `$HOME/.config/app` passes it as an argument, where the audit and `ps` can see it.
`host_display()` does take a socket path from `$WAYLAND_DISPLAY` and `$XDG_RUNTIME_DIR` inside
the runtime; that is the session's designation of its display, issued in `main`, and it is listed
in section 6 as what remains.

**C13. `args()` is `Tainted` for every caller at once.** No `args_trusted()`, no flag. The
operator is authority, not a source of well-formed text: the same bytes arrive when a script
passes a request field as an argument.

**C14. `workspace_*` is retired, not rewrapped.** `Directory` already does each of its three
operations on both backends and on macOS; the native backend never had `workspace_*`. I05 Q2
allows either; retiring leaves one mechanism.

**C15. No builtin answers a question about a name.** A check by name followed by a use by name
is two resolutions (P21). Each operation resolves once and makes its checks on the descriptor it
opened. Anything added later that reports on a file takes a handle.

**C16. The exact-name rule.** An operation acts only on the directory entry whose stored name is,
byte for byte, the name asked for. Where the file system would treat another spelling as the same
name (case folding, an 8.3 short name, a normalisation form), the operation fails with a new
error, `HOST_FS_NAME_COLLISION` (−24), instead of opening, replacing or removing that entry. This
closes P15 in both directions: a deny-list and an allow-list written in bytes mean the same on
every volume. Section 4.4 says how each platform checks it. Decision D8.

**C17. Representation.** One new type kind (`TY_PATH`) with two names; at run time a path is the
runtime's string. `path_join()` is lowered by the checker to joins with `"/"`, and `path_text()`
to the value itself, so they need no runtime function. New in each runtime: `validate_name`, the
four issuers, `arg_name`, and the exact-name check. `path_name()` and `path_parent()` belong in
`lib/std/path.cap`, written over `path_text()` and the validators.

**C18. The names `RelPath` and `PathName`.** SINK-TYPES-V0.1 and `lane/stdlib/path` say `Path`.
`lib/shroud/path.cap` already exports `struct Path` (a geometric outline, used in 8 files), and a
compiler-known type of that name would refuse it. `RelPath` also says the one thing a reader must
know. Decision D3.

**C19. Compatibility: breaking, on purpose, in stacked steps.** As CSV C9: the string form is the
defect, so there is no release in which both are accepted. Section 5.3 orders the work so the
tree compiles after each pull request. Decision D7.

**C20. What is not promised.** That the operator named the right directory. That two operations
see the same file when something with write authority *inside* the root changes it between them
(they both stay inside). Which file among those it may reach the input makes the program pick
(SINK-TYPES-V0.1, limit 3: authorisation's business). And `run()`: it is a demonstration sink and
prints; before it executes anything, the program is a `PathName` beneath a `Directory`
(`execveat`), never a search of `$PATH` (CWE-426, CWE-427).

## 4. Why it is sound

**Claim.** Every file-system object a program touches is reached by a `dir_*` operation on a
pair (`d`, `p`), and lies beneath the directory that an issuer opened for `d` or for the
`Directory` that `d` was attenuated from.

**4.1 Only a `Directory` is authority, and the program cannot make one.** It is an opaque host
handle: not constructible, not convertible from or to `int`, not comparable, not printable (SPEC
"Types"; I05 section 4.1, with its seven cross rules). Its sources are the four issuers and
`dir_sub`. The issuers are callable in `main` and tests only and take, besides literal rights,
nothing or an `int`. So the only influence a program has over *where* is which of the operator's
own arguments it asks for.

**4.2 Only a `RelPath` is a name, and every one satisfies the invariant.** Let N be "a
`validate_path()` segment" and I be "one or more N, joined by `/`". By induction over the
constructors: fixed text is I because the compiler ran the validator on its value;
`validate_name` and `validate_path` return I or none; `arg_name` returns N or none;
`path_join` of I values is I; `path_name` and `path_parent` of I are N and I. Nothing else has
the type and nothing converts to it. The routes, one by one:

| Route | Why it does not reach a path |
|---|---|
| a helper, a generic, a struct field, a list or map element, an optional, a closure, an interface method | they carry a `RelPath` as a `RelPath` (type soundness); none of them makes one |
| `+`, `+=`, interpolation, `join()` | not defined on the type, with any operand |
| a constant | fixed text: validated by the compiler where it converts |
| a `string`, however computed (P05, P08, P20) | no operation takes one; a laundered string has nowhere to go (SINK-TYPES-V0.1 section 2) |
| `taint(s)`, `Bytes`, `Secret`, `int` | `Tainted` is accepted by validators only; the others convert to nothing here |

No rule reads a spelling, so there is nothing to route round.

**4.3 Resolution stays beneath the root.** Given I, no component is empty, `.`, `..` or
absolute. The runtime opens each component relative to the descriptor of the one before, without
following a link. A single name opened that way is an entry of that directory, so each step
descends exactly one level, and the object reached is beneath the root. Then:

- *Links.* A symbolic link at any component, the last included, is refused (−20). A regular file
  with more than one hard link is not read or replaced (−23). A mount point is not
  crossed (−20).
- *Races inside one operation.* None is by name: the file is opened once, and its type, link
  count and size are checked on the descriptor before and after the read. A replacement is a
  rename inside the parent's descriptor; a creation is exclusive.
- *Races between operations.* Each resolves again beneath the same root. Something with write
  authority inside the root can change which object a name means; it cannot make it mean an
  object outside (P21 ends with −20 or −23, not with a write through the link).
- *A directory moved out of the root during the walk.* The descriptor in hand still names a
  directory that was beneath the root when it was opened; with no `..` there is no way up from it.

**4.4 What the runtime must guarantee, by platform.**

| | Beneath, no links | Exact name (C16) |
|---|---|---|
| Linux 5.6 or later | `openat2` with `RESOLVE_BENEATH`, `RESOLVE_NO_SYMLINKS`, `RESOLVE_NO_MAGICLINKS`, `RESOLVE_NO_XDEV`: one call. Exists (`cap_dir_open_beneath`, `rt_sys_openat2`) | on a folding directory (ext4, f2fs or tmpfs `casefold`, xfs `ascii-ci`, vfat, exfat, ntfs, cifs; an unknown file system counts as folding): the parent is listed and must hold an entry with exactly these bytes and the opened file's inode. Elsewhere the kernel compares bytes already. A directory with search permission only cannot be listed, and no kernel interface gives the stored spelling of an entry reached by another (`/proc/self/fd/N` shows the dentry's name, which on ext4 and f2fs is the spelling of whichever lookup made it), so the name is accepted only where it is provably exact. Unicode (ext4, f2fs, tmpfs, overlayfs whose flag is set or unreadable): a probe spelling made of code points Unicode 3.2 assigned, which every kernel's tables (Unicode 12.1 and later) fold together with the name, must miss; without one, the name with U+00AD inserted must miss (every kernel drops default-ignorable code points, `mkutf8data.c` `ignore_init`) and the name must be the only spelling of its fold key under the pinned UCD 15.1.0 tables (C+F case folding and canonical decomposition, `tools/unicode/gen_names.py`, block `unicode-fold`). xfs: the ascii-ci flag (`XFS_IOC_FSGEOMETRY`), and where it is set or unreadable a probe with the first letter's case swapped (or its first byte C0 to DE swapped, as kernels before 6.3 folded Latin-1). Other file systems that cannot be listed are refused (rv14 B1) |
| Linux before 5.6 | fails closed today (−15). The component walk below is the same argument and may replace that; it is compiled in already (`CAP_FS_FORCE_WALK`) | as above |
| macOS | no `openat2`: one component at a time, `openat(previous, name, O_NOFOLLOW \| O_CLOEXEC)`, device compared. Exists (`cap_fs_walk`). `O_NOFOLLOW_ANY` and `O_RESOLVE_BENEATH`, where the SDK has them, are added as a second line, not relied on | APFS and HFS+ fold case by default: `fcntl(fd, F_GETPATH)` on the opened descriptor gives the stored name; its last component must equal the name asked for |
| Windows | **not supported today**: every issuer gives none, so there is no file access at all. When a runtime exists: `NtCreateFile` relative to the directory handle (`RootDirectory`), with `OBJ_DONT_REPARSE`, or one component at a time with `FILE_OPEN_REPARSE_POINT` and a refusal of any handle that has `FILE_ATTRIBUTE_REPARSE_POINT` (links, junctions, mount points). N already excludes `\`, `:`, device names and trailing dots | the handle's own name (`FILE_NAME_INFORMATION`) must equal the name asked for; this also refuses 8.3 short names |
| Stage 0 (Python) | `os.open(name, O_NOFOLLOW, dir_fd=previous)` per component. Exists | the same rule as the host it runs on |

Issuance: the launcher opens the directories `host_arg_directory` and `host_arg_parent` issue,
with `O_DIRECTORY`; the directory part is the operator's namespace and its links are followed,
once. The runtime only checks and duplicates the descriptor it is given (section 2.1). `host_temp_directory` uses
`mkdtemp` semantics (exclusive, 0700) in a fixed location per platform.

**4.5 What is trusted.** The two validators (small, total, three implementations that a
differential test must hold together, as for `validate_path` today); the walk; the kernel. The
type argument needs no data-flow fact, so it has the form of the claim of SINK-TYPES-V0.1
section 5 and belongs in the same HOL statement.

## 5. What changes

### 5.1 File by file

- `compiler/ast.cap`, `compiler/parser.cap`: the kind `TY_PATH`, the names `RelPath` and
  `PathName`, `type_str()`.
- `compiler/checker.cap`: the conversion of fixed text (it calls a Capstan copy of the validator
  on the constant's value); no `+`, `+=`, interpolation or `join` on the kind; `validate_name`,
  `validate_path` (now `RelPath?`, from `Tainted` or `string`), `path_join` and `path_text` (both
  lowered), `arg_name`; the four issuers under the CWE-250 rule, with `fs_check_rights`; the
  second parameter of every `dir_*`; `dir_list` with two arguments; `args()` returns
  `List<Tainted>`; the removed builtins give "removed: use … (SINK-TYPES-PATHS-V0.1)" for one
  release, then are unknown; `rt_effect_builtin` and `lb_source` lose `read_file` and
  `workspace_read_file`; reserved names; `mangle()`.
- `compiler/codegen.cap`, `compiler/native.cap`: the kind maps to the string representation; the
  builtin tables gain six names and lose ten. No new code shape.
- `bootstrap/capstan0.py`: `b_validate_name`, the issuers, `b_arg_name`, the exact-name check;
  `b_read_file`, `b_write_file` and `b_host_directory` go. Stage 0 does not type-check, so the
  rest is the compiler's.
- `runtime/capstan_rt.h`, `lib/native/rt.cap`: the same functions; `cap_read_file_max`,
  `cap_write_file`, `cap_workspace_*` and their native counterparts go; `cap_args_bounded` is
  unchanged (the type is the checker's). The run-time component check in `dir_*` stays, as a
  second line.
- `lib/std/path.cap`, `lib/std/fs.cap` (#981): rebased on the compiler's types. `path_parse` and
  the struct go; `path_name`, `path_parent`, `path_depth`, `path_starts_with` and the `Result`
  wrappers of `std/fs` stay.
- `compiler/main.cap`: section 5.4.
- `tools/`: `fmt.cap` (the file is `host_arg_parent(i, "read,write")` and `arg_name(i)`; its
  `trust()` goes with S2); `lsp.cap` (a workspace `Directory` and a standard-library `Directory`
  in place of `read_file(srv.stdlib + rel, …)`); `native_driver.cap` and
  `native_aggregate_driver.cap` (`workspace_*` becomes `host_arg_directory` and `dir_read`, one
  for one); `inventory.cap`, `native_check.cap`, `ccam_eval.cap`, `e2e_tree.cap`,
  `assurance/evidence_admission.cap`.
- `lib/`: `shroud/png.cap` (`write_file(path, …)` takes a `Directory` and a `RelPath`);
  `hol/e2e_model.cap`.
- `bin/capstan`, `Makefile`, `tests/run.sh` and the Python drivers: `--root` where they pass
  absolute source paths to `capstanc native`.
- `tests/cwe/atlas.py` (41 uses of the removed builtins in its attempts): rewritten; the rows for
  CWE-22, 23, 36, 59, 61, 73, 158, 178, 367, 426 and 427 are restated ("no value reaches the
  operation that a validator did not build; no operation resolves outside a `Directory`"), and
  `tools/k0/study.py` is re-run (CLAUDE.md).
- `docs/SPEC.md` (types, the builtin table, "Text types"), `SINK-TYPES-V0.1.md` (the inventory
  rows for paths, S4 as narrowed), `STDLIB-V06.md` section 2, the I05 contract (section 6): by
  request to the docs lane.
- New tests: P01 to P23 as reject tests, one per route of section 4.2; P00 extended with the
  exact-name rule on a folding directory; the issuers in a set-ID process; a differential test of
  `validate_name` across the three runtimes.

### 5.2 The size of the breakage, measured

On `main` at `2cf6ae08`, 1,385 `.cap` files. Scripts: `sink-paths-reproducers/measure/`.

**Path builtins.** 210 call sites in 135 files.

| | Sites | Of which |
|---|---:|---|
| ambient (`read_file` 69, `write_file` 61, `write_html_file` 28, `write_csv_file` 8, `write_log_file` 1, `host_directory` 6, `workspace_open` 3) | 176 | 104 a relative literal, 15 an absolute literal, 1 empty, 56 computed |
| beneath a `Directory` (`dir_*`, `workspace_read_file`) | 34 | 21 a valid literal (unchanged), 11 computed, 1 `""`, 1 with `..` (a test of the refusal) |

By directory: tests 147 sites in 95 files, verification 25 in 22, tools 17 in 8, examples 13 in 5,
compiler 6 in 3, lib 2 in 2. Of the 176 ambient sites, 134 are in `main` or a `test` block, where
the issuer can be called on the spot; 42 are in 39 helper functions, each of which gains a
`Directory` parameter (tests 31, compiler 3, verification 2, and one each in tools, lib and
examples). Outside `.cap` files: `tests/cwe/atlas.py` 41, `tests/unit/read_file_bounds.py` 9,
seven other drivers 9.

**`args()`.** 50 files call it. Measured without building a compiler: in a copy of the tree each
call was wrapped in a function returning `List<Tainted>` and the program re-checked with its
companion files. Of the 38 programs that check cleanly today, **33 stop compiling**, with 94
first errors (a lower bound: fixing a declaration moves the error to its next use). The other 12
are six tests that are refusals already and six programs whose file set the script could not
assemble (five examples and `tests/shroud/vectors.cap`).

| First errors | What the fix is |
|---:|---|
| 13 | `read_file(a[i], …)`: an issuer by position, or `validate_path(a[i])` beneath a root |
| 5 | `host_directory(a[i], …)`: `host_arg_directory(i, …)` |
| 13 | `taint(a[i])`: delete the `taint()` |
| 21 | a `string` variable initialised or assigned from an argument: declare it `Tainted`, or validate |
| 34 | an argument passed to a function, pushed to a list or stored in a field that wants `string` (16 of them in `tests/unit/native_direct_elf_vectors.cap`): the parameter becomes `Tainted`, or the argument is validated |
| 5 | `println(a[i])`: `escape_log()` |
| 3 | others (`verify_password`, `needs_rehash`, a list type) |

The compiler's own driver has 7 (`compiler/main.cap` lines 140, 160, 181, 189, 211, 216, 221:
the command, each option's value, and the file list).

**Names.** `RelPath` and `PathName` occur nowhere in the tree. `Path` occurs in 8 files.

### 5.3 Order of work and migration

Each step is a stacked pull request that leaves the tree compiling.

1. The types, the validators, `path_join`, `path_text`; `dir_*` take `RelPath`. The 21 literal
   sites keep compiling; the 11 computed ones are fixed by hand in the same change.
2. The four issuers and `arg_name`; the exact-name rule; `host_directory` kept for now.
3. `tools/migrate/paths.py`, a source rewriter in the manner of `tools/migrate/add_exports.py`.
   It does the mechanical part: in `main` and tests, `read_file("lit", n)` becomes
   `dir_read(cwd, "lit", n)` under one `host_start_directory()` whose rights it computes from the
   calls it rewrote; `host_directory(a[i], r)` becomes `host_arg_directory(i, r)`; `taint(a[i])`
   loses its `taint`. It lists what it could not do: the 39 helpers, the 56 computed paths, the
   15 absolute literals.
4. Call sites, a directory at a time (tests, verification, examples, tools, lib), by the tool and
   then by hand.
5. `args()` returns `List<Tainted>`, with `compiler/main.cap` (5.4) and the tools.
6. Remove the ten builtins; regenerate the atlas; the reproducers become reject tests.

Steps 1 to 4 change no behaviour of a program that already compiles. Step 5 meets I05 Q3 and
step 6 meets Q2 and F05.

### 5.4 `capstanc` under the rule

The compiler opens files named on its command line, so it is the test of the design. It holds
three directories, each with the rights it uses:

```java
int main() {
    List<Tainted> a = args(256, 4096, 1048576);
    ...
    int out_at = -1; int stdlib_at = -1; int root_at = -1;
    List<int> file_at = new List<int>();
    for (int i = 1; i < a.len(); i += 1) {
        if (a[i] == "--release") { ctx.release = true; }
        else if (a[i] == "-o") { out_at = i + 1; i += 1; }
        else if (a[i] == "--stdlib") { stdlib_at = i + 1; i += 1; }
        else if (a[i] == "--root") { root_at = i + 1; i += 1; }
        ...
        else { file_at.push(i); }
    }
    Directory? src = none;                                   // sources: read only
    if (root_at >= 0) { src = host_arg_directory(root_at, "read"); }
    else { src = host_start_directory("read"); }
    Directory? std = host_arg_directory(stdlib_at, "read");  // the standard library: read only
    Directory? out_dir = host_arg_parent(out_at, "write,create");
    PathName? out_name = arg_name(out_at);
    List<Source> sources = new List<Source>();
    for (int k = 0; k < file_at.len(); k += 1) {
        int i = file_at[k];
        if (let p = validate_path(a[i])) {                   // compiler/ast.cap: beneath the source root
            sources.push(new Source{root: src, path: p});
        } else if (let name = arg_name(i)) {                 // /abs/dir/x.cap: its own directory is its root
            sources.push(new Source{root: host_arg_parent(i, "read"), path: name});
        } else { println("capstanc: argument " + int_to_str(i) + " does not name a source file"); return 2; }
    }
    ...
    return dir_write(out_dir, out_name, generated);          // atomic; never through a link
}
```

- `read_source(Directory root, RelPath path, int limit)` replaces `read_source(string, int)`.
  `Ctx.files` holds `path_text(p)`: a diagnostic can print it, where the raw argument could not
  be printed.
- An import is resolved beneath the root of the file that imports it: `import_ok(spec)` becomes
  `validate_path(spec)`, joined to the importer's parent. P26 is refused by the walk (−20).
  `import std "name"` is `validate_name(name + ".cap")` beneath `std`. P27 remains what it is: the
  operator named the library.
- P24 is refused (`out.c` is a link: −23). P25 becomes a read of a file beneath a root the
  operator named, which is what the operator asked for.
- The name a native executable records is `path_text(p)`: relative by construction. An absolute
  name cannot be recorded because the program never holds one, which is I06 Q6 ("refuse or map")
  met by the first branch. `--path-prefix-map` has nothing left to map and goes; `bin/capstan`
  passes `--root`.
- `--map` and `--rt` are a file argument each, as `-o` and the sources are.
- **Compatibility: symlinked imports.** An import is opened beneath the importer's directory one
  component at a time, never through a link, so a source tree that reaches a module through a
  symbolic link (a vendored library linked in, a `lib` directory that is a link) no longer
  compiles: the import fails with −20. Copy the module, or name its directory on the command line
  (`--root`, or the file itself as an argument), whose own links the operator's shell resolves
  once. The same holds for `capstan native` and the language server. `capstanc -o` likewise
  refuses an output that is a link (−23), and C output is written only to a name ending in `.c`
  or `.h` (S2).

### 5.5 Privileged format constructors (rv22 B1: closed by option A)

S2 as implemented (rv14 B2) lets builtins make a file format from a `string`. Each was refused
outside an allow-list that `fmt_constructor_allowed` in `compiler/checker.cap` checked against the
**path of the calling source file**. Independent review rv22 showed that this is not a boundary: a
program's own file at `proj/compiler/evil.cap` matched `compiler/` and could call all three, and
wrote `<script>` into `page.html`. David's option A (CSOURCE-V0.2.md section 11) replaces it: the
privileged modules are identified by their **content**, pinned by SHA-256 in a table that every
build of the compiler generates from the Makefile's lists (CSOURCE-V0.2.md section 12). The path
rule and `fmt_constructor_allowed` are gone. In the integration with the sink-type stack,
`c_source()` was removed (the emitter builds `CSource` itself), and the binary format is named
`FileBytes`, because `Bytes` is the S2 data type that no sink accepts.

| Constructor | Makes | Allowed (by content) | Why that module |
|---|---|---|---|
| `json_text(s)` | `JsonText` | Shroud's `lib/shroud/a11y.cap`, and the compiler's own modules | `a11y_json_text()`: the accessibility tree, every value through `escape_json()` |
| `file_bytes(s)` | `FileBytes` | the compiler's own modules | native images, the `--map` symbol map (`compiler/main.cap`) |
| | | `tools/native_driver.cap`, `tools/native_aggregate_driver.cap`, and the verification modules built into them (`verification/ccam_native_x64.cap`, the CCAM aggregate programs the aggregate driver imports) | native images and CCAM output |
| | | `tools/fmt.cap` | the operator's own source, rewritten after checking that only whitespace changed |
| | | `lib/shroud/png.cap` | `png_write()`: PNG of a `Pixmap` |
| | | tests only, with `--privileged-tests`: the other CCAM verification programs that call it (`verification/`), `tests/unit/native_direct_elf_vectors.cap`, `tests/unit/native_assurance_vectors.cap`, `tests/io/input_and_files.cap`, `tests/shroud/png_budget.cap` | ELF test vectors, CCAM output and runtime tests that every byte value survives a write |

Neither accepts `Tainted`. Every call site is listed in the changelog of rv14 B2. Where `FileBytes` may be written (rv27, replacing rv22's deny-list of text
extensions, which no list can complete: `phtml`, `php5`, `hta`, `svgz`, `jspx`, `ps1`, `cgi` and
more were missing): only by the writer of its maker's format. `dir_write` and `dir_create` refuse
`Bytes`; the writers are `dir_write_png` (`.png`: Shroud's `png_write`), `dir_write_bin` (`.bin`,
`.elf`: CCAM and the byte-survival tests), `dir_write_asm` (`.s`: CCAM), `dir_write_cap` (`.cap`:
the formatter), `dir_write_exec` (a name with no `.`: the ELF test vectors) and `arg_write(i, data)`
for the file the operator named (the compiler's executables and `--map` symbol maps, and the native
drivers), whose name the operator, not the program, chose. Every typed writer requires exactly one
`.` in the last name, followed by ASCII equal, without ASCII case, to one of its extensions, so a
name of two extensions (`x.php.png`) or a look-alike extension (`a.jſ`, `x.ｈｔｍｌ`) does not fit:
no character outside ASCII equals one inside it, by case folding or by best fit, and D9 refuses
every best-fit `.` in a name.

*A rename race.* `dir_write` of an existing file checks the exact name and then renames over it:
two steps. On a folding volume another process with write access to the directory may, between
them, put an entry with another spelling in its place, which the rename then replaces. This is
the race of section 4.3 (something with write authority inside the root can change which object a
name means); it never reaches outside the root.

## 6. How this closes I05 F05, in the contract's terms

The contract is `G1-WP5-I05-CONTRACT.md` at `d2d4ece2` (`lane/native/g1-contracts-frozen`,
pull request #1030), scope I05-L. Nothing here touches I05-S, whose effect set is empty.

| Contract | Today | After this design |
|---|---|---|
| **F05**, "no implicit ambient authority": "I05-L has ambient file access (`read_file`, `write_file` and its typed variants) beside `Directory` capabilities; R2 limits it only behind a public entry point" | P01 to P11 | the builtins do not exist. Every file effect takes a host capability of kind 7, issued under section 4.1's rule ("a `host_*` issuer, only in `main` or a test; or derived from a parent with at most its rights"). Section 8's paragraph "Ambient file access in the current implementation" is deleted, and "Not claimed: that a `Directory` is a sandbox against a process with other authority" loses its file case: the process has no other file authority |
| **F03**, decision **Q2**, vector **M08**: "`workspace_read_file` and `workspace_close` accept any `int` as the root" | P16 | retired in favour of `Directory` (the second of the two options Q2 allows). Section 4.1's "none converts to or from an integer" holds without exception. M08 becomes a reject test: the names are unknown |
| **F06e**, decision **Q3**, vector **M17**: "`args()` returns trusted strings" | P01, P02, P17 | `args()` returns `List<Tainted>`; it is already a label source of section 3.4 (`LB_OTHER`), and now its type says so. M17 is the reject tests of section 5.1 |
| **F04**, X07, vector **M09**: "`write_file` takes any path, including one that names an inherited descriptor" | P19 (`/dev/stdout`); `/proc/self/fd/3` likewise | no path names a descriptor: `/dev` and `/proc` are not beneath any root unless the operator names them, a crossing into them is refused (−20), and `dir_write` replaces regular files only (−23). M09's "path that reaches the result descriptor" is refused by type for program text and by the walk for a root |
| Section 3.4, label sources | twelve, with `read_file` and `workspace_read_file` | ten |
| Section 3.5, class E0 | includes `read_file`: a file read needs no grant even behind a public entry | `read_file` leaves E0. `dir_read` and `dir_list` are E2 today; whether a read through a capability is E0 is the I05 author's question, not decided here |
| Section 3.3, host errors | a closed list ending at −23 | one more, −24 name collision (C16), if D8 is accepted |

Both conditions of freezing in section 13 are then met in the code by steps 5 and 6 of
section 5.3. What stays ambient in I05-L after this, so that the contract does not overstate:
`host_display()` reads a socket path from the environment (C12); `print()` and `exit()` need no
capability; network reach is decision S4's other half. Related, in I06: Q6 (5.4).

## 7. Decisions asked of David

| | Question | Recommendation |
|---|---|---|
| D1 | Adopt the rule of section 2: no file operation takes a string; `read_file`, the `write_*_file` family, `workspace_*` and string roots are removed? | Yes |
| D2 | Narrow S4 for directories: no literal root, even in `main`; a root comes from the start directory, a new temporary directory, or an argument by position (C7)? | Yes. `host_directory("/", …)` is otherwise still expressible |
| D3 | The names: `RelPath` and `PathName` (C18), or `Path` with Shroud's `struct Path` renamed in 8 files? | `RelPath` and `PathName` |
| D4 | Names are the portable ASCII alphabet only, so a file called `my notes.txt` or `résumé.txt` cannot be opened by name in v0.1 (C3)? The alternative is a second, wider class of name that can be opened but not printed or passed to `run()` | Yes for v0.1; the wider class when a program needs it |
| D5 | The start directory is a root (`host_start_directory`) (C8)? | Yes |
| D6 | The operator's file is its parent directory and a name; a link as the last component is refused; no `File` capability in v0.1 (C10)? | Yes |
| D7 | Staging: all six steps of section 5.3 in v0.6, with no release in which the string builtins and the new rule are both accepted (C19); and I05 freezes after step 6? | Yes. Steps 1 to 4 can merge as they are ready; 5 and 6 are the breaking ones |
| D8 | The exact-name rule (C16): an operation fails with −24 where the file system would match a different spelling? It costs a check per operation on case-folding volumes and adds one host error | Yes; without it CWE-178 stays a property of the volume |

### 7.1 Decisions (David, 9 December 2026)

David accepted D1, D2, D3, D5, D6, D7 and D8 as recommended above, and decided D4 differently from
this document's first draft: names are Unicode from v0.1, not the portable ASCII alphabet.

| | Decision |
|---|---|
| D1 | Adopted. No file operation takes a string; `read_file`, the `write_*_file` family, `workspace_*` and string roots are removed. |
| D2 | No literal root, even in `main`. This narrows the S4 approved earlier. |
| D3 | `RelPath` and `PathName`. |
| D4 | **Unicode names in v0.1.** A `PathName` is valid UTF-8 in Normalization Form C. A name that is not already NFC is refused, never changed, so the name the program holds is the name on disk. Refused code points: controls (Cc), format and bidirectional controls (Cf), surrogates, private use, unassigned, line and paragraph separators, and the separators, NUL and reserved device names as in C3. U+0020 is allowed inside a name, not as its first or last character; a name does not end with `.`. The tables come from one pinned version of the Unicode Character Database, generated into the C runtime, the native runtime and stage 0, with an agreement test across the three as the escapers have. The compiler runs the same validator on a whole literal. Where C3 and the rest of this document say "portable ASCII alphabet", this decision governs. Confusable characters (a Latin and a Cyrillic letter that look alike) are a display matter and are outside what a path type promises. |
| D5 | The start directory is a root. |
| D6 | An operator's file is its parent directory and a name; a link as the last component is refused; no `File` capability in v0.1. |
| D7 | All six steps of section 5.3 in v0.6, with no release in which the string builtins and the new rule are both accepted; I05 freezes after step 6. |
| D8 | The exact-name rule: an operation fails with −24 where the file system would match a different spelling. With D4 this rule is what makes Unicode names sound across volumes that fold case or normalise. |

David also asked that the CWE atlas's claims for CWE-22, 23, 36, 73 and 367 be corrected now, before
the implementation: section 1.2's reproducers show they are not prevented today.

## 8. Prior art

- Capability file systems with descriptor-relative resolution: Capsicum (Watson, Anderson,
  Laurie and Kennaway, USENIX Security 2010); WASI preopened directories; Rust `cap-std`.
- Go 1.24 `os.Root`: one API over `openat2`, a component walk, and `NtCreateFile` with
  `OBJ_DONT_REPARSE`; the per-platform table of section 4.4 follows the same division.
- Linux `openat2(2)` (5.6): `RESOLVE_BENEATH`, `RESOLVE_NO_SYMLINKS`, `RESOLVE_NO_MAGICLINKS`,
  `RESOLVE_NO_XDEV`. macOS `open(2)`: `O_NOFOLLOW_ANY`, `O_RESOLVE_BENEATH`, `O_UNIQUE`.
- Designation as authority (the command line as a powerbox): Miller, "Robust Composition", 2006;
  Seaborn's Plash. The confused deputy: Hardy, 1988.
- SINK-TYPES-V0.1 section 9, for types whose values are safe by construction.

**D9 (David, 10 December 2026): Windows best-fit characters are refused.** In addition to the D4 categories, a name may not contain any character that a Windows best-fit ("A" API) conversion maps to `/`, `\`, `.` or `:` (the WorstFit attack), for example U+FF0F, U+FF3C, U+FF0E, U+FF1A, U+2215 and U+00A5. The set is generated from the Windows best-fit tables into the same pinned name tables as D4.

*As implemented, extended after review rv22.* David decided D9 as "refuse characters Windows
best-fit turns into path syntax"; review rv22 applied the same reasoning to every byte D4 refuses.
From the 15 published tables (`bestfit874`, `932`, `936`, `949`, `950`, `1250`–`1258` and `1361`,
pinned by SHA-256 in `tools/unicode/bestfit.py`, which writes `tools/unicode/bestfit-map.txt`):

- refused anywhere in a name: every character that any table turns into a control (0x00–0x1F,
  0x7F; code page 874 turns ☺, ◙, ♪, ← and others into 0x01–0x1F and ⌂ into 0x7F), `"`, `*`,
  `/`, `:`, `<`, `>`, `?`, `\`, `|` or `.` (63 code points);
- refused by position, on the name's best-fit image under each code page: an image that begins
  with `-` (U+2010, U+2011, U+2212, U+FF0D, box-drawing characters and others), that is a Windows
  device name (`ＮＵＬ`, `ＣＯＮ.txt`), or that is an 8.3 alias `NAME~N` produced by a `~`
  look-alike (`PROGRA～1`). An image equal to the name is D4's business, not D9's.

Two limits. `?` is also the default character a conversion writes for a character the code page
has no mapping for at all, so not every `?` in a converted name can be prevented by refusing
characters; a program that passes names to an "A" API must not. And the OEM code pages (437, 850
and the others a console uses) are not in the published best-fit set, so their conversions are not
derived here; they would be added the same way from pinned tables.

*DBCS trail bytes (rv27, a follow-up, not refused).* In the double-byte code pages a character's
second byte can be `0x5C` (`\`) or `0x2F` (`/`): in code page 932 `ソ` is `83 5C`. Windows' own "A"
path functions read such names by character (`CharNextA`), but a program that scans the bytes
itself splits the name there. The published tables give 50 such characters in 932, 127 in 936, 128
in 950 and 91 in 1361 (none in 949), among them `α`, `十`, `予`, `功` and `ソ`, which ordinary
Japanese, Chinese and Greek names use; refusing them would refuse those names, so this is left as
a decision for David rather than done here. The derivation is cheap: `bestfit.py` already reads
every WCTABLE entry, and the same generated-table route would carry the set.
