# The native backend

`compiler/native.cap` turns a checked Capstan program straight into an x86-64
Linux executable. No C compiler, assembler, linker or C library is involved: the
compiler writes the ELF file itself, and the program makes its own system calls.

```sh
capstan native --x64 program.cap -o program      # or: capstanc native -o program --rt lib/native/rt.cap program.cap
```

It is the production route to a C-free Capstan (DESIGN-MAP section 4, `docs/C-FREE-BOOTSTRAP.md`).
The C backend stays as the reference: every native test builds the same program
with both backends and requires identical standard output, standard error and exit status.

## Status (29 November 2026)

| Milestone | Criterion | Status |
|---|---|---|
| **N1** lexer | `compiler/lexer.cap`, compiled natively, lexes every `.cap` file in the repository with tokens and diagnostics identical to the C build | **done**: 698 files; corrupted sources fuzzed in `--full` |
| N2 front end | the parser and checker, compiled natively, give identical diagnostics on `tests/accept`, `tests/reject` and `tests/diagnostics` | next: needs `Map`, `remove_at`, `insert` |
| N3 compiler | `capstanc`, compiled natively, writes C output byte-identical to the C-built compiler's for its own source | |
| N4 C-free self-hosting | the natively compiled compiler compiles itself natively, and that executable reproduces itself byte for byte (a native fixpoint): no C toolchain in the loop | |
| N5 collector | a precise garbage collector for native programs; the GC conformance programs pass under `CAPSTAN_GC_STRESS` | |
| N6 whole language | enums and `match`, policies and grants, maps, secrets, the escapes, crypto and the remaining I/O builtins: every conformance program and example compiles natively | 56 of 86 today |
| N7 retire C | tools, Shroud and the test programs run natively on Linux; the C backend remains only as the differential oracle; macOS and Windows targets | |

`tests/run.sh` reports the current coverage on every run ("N of M conformance
programs and examples compile natively and behave identically").

## What a native program looks like

- **Values.** Every value is one 64-bit word: integers, booleans (0 or 1), and
  references to heap objects. `none` is 0; an optional `int` or `bool` refers to a box.
  Strings are `[length][bytes][NUL]`; lists are `[length][capacity][items]`; a struct
  is one word per field, in declaration order.
- **Calls.** Arguments are pushed left to right; the result returns in `rax`; the
  caller removes the arguments. Temporaries live on the stack, so operands are always
  evaluated left to right, as the language requires.
- **Checks.** Every run-time check the C backend makes is made here, with the same
  message, CWE and status 101: overflow in `+ - * / << unary -`, division by zero,
  shift counts, list and string indexes, slices, `char_str`, allocation limits, and the
  bounds on `args()` and `read_file()`. The C backend's range analysis may leave out a
  check it has proved cannot fail; the native backend keeps every check.
- **Deep recursion** stops with the C runtime's CWE-674 message: each function
  compares the stack pointer with a limit derived from `RLIMIT_STACK` at start-up.
- **Memory.** One region, reserved at start-up and allocated by bumping a pointer.
  Its size is the C runtime's heap limit (`CAPSTAN_MAX_HEAP`, or three quarters of
  physical memory); exceeding it stops the program with the same CWE-400 check.
  Nothing is freed until the collector (N5) arrives, so a long-running program that
  creates garbage can hit the limit sooner than its C build.
- **Pages.** Code is mapped read+execute, data read+write, and the stack is not
  executable: no page is ever both writable and executable.
- **Unsupported constructs are refused.** A program using something the backend
  cannot compile yet gets an error naming it, and no executable is written.

## The runtime, and where it is written

The native runtime is in two parts.

1. **`lib/native/rt.cap`, in Capstan.** The validators (`validate_ident`,
   `validate_int`), the escapes (`escape_c`, `escape_log`), `read_file`, `args`, the
   panic message, and the start-up checks of `CAPSTAN_MAX_HEAP` and
   `CAPSTAN_GC_STRESS`. This is ordinary checked Capstan: its own arithmetic, indexes
   and slices are checked like any program's. Each function names the C runtime
   function it mirrors, and `tests/run.sh` compares them on real sources and random bytes.
2. **Machine-code routines, emitted by `compiler/native.cap`.** The small core that
   Capstan cannot express in itself: the bump allocator, string and list primitives
   (`concat`, equality, `slice`, `join`, `push`, `pop`), `int_to_str`, buffered output,
   and the system calls. Ten declarations in `rt.cap` are marked `INTRINSIC`: their
   bodies there exist only for the checker, and the backend substitutes these
   routines. It does so only for those exact names, declared in that file.

There is no hand-written assembly and no C anywhere in a native executable. The
trusted computing base is the compiler (as for the C backend) plus the machine-code
routines in `native.cap`, which are generated by reviewable Capstan code and tested
against the C runtime.

## How it is tested

`tests/run.sh`, section "native backend":

- every conformance program and example that the backend accepts, built both ways,
  identical on all three output channels, including the programs that are meant to
  stop (stack overflow, heap limit, bad environment settings);
- `tests/native/features.cap` (structs, optionals, lists, strings, recursion, signed
  division and shifts, escapes, validators) and `tests/native/checks.cap` (each of 18
  run-time checks made to fail in turn);
- `tests/native/unsupported.cap`: refusal with a diagnostic and no executable;
- **N1**: `tests/native/lexdump.cap` with `compiler/ast.cap` and `compiler/lexer.cap`,
  over every `.cap` file in the repository; with `--full`, also over randomly
  corrupted sources (bad escapes, invalid UTF-8, Trojan Source characters).

## Speed

Unoptimised: no register allocation and every check kept. On the N1 workload the
native lexer takes about twice as long as the C build at `-O2` (202 ms against
107 ms for 80 files). Its executable is smaller (62 KB against 79 KB) and has no
dependencies.
