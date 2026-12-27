# Annex C (normative) Implementation-defined behaviour and limits

## C.1 Implementation-defined behaviour

An implementation shall document its choice for each of the following. The second column gives
the reference implementation's (§4.5), verified in the source named.

| Property | Reference implementation |
|---|---|
| The wording of diagnostics, and what they identify beyond file and line (§4.2) | `file:line:column: error[code]: message` (the column and the code are not always present), followed by the source line |
| The wording of the message written when a program stops (§15.3) | `file:line: runtime check failed: description [identifier prevented]`; for `CWE-674`, the same without `file:line:`; `runtime/capstan_rt.h` |
| The status reported when a program stops (§15.3) | 101 |
| How a program establishes ASLR and DEP before it starts, and the status and diagnostic when it is refused (§15.1) | on Linux: the personality (the Linux execution domain, with no flag outside an allow-list of flags that leave memory alone: `ADDR_NO_RANDOMIZE` and `READ_IMPLIES_EXEC` are refused), `/proc/sys/kernel/randomize_va_space` equal to 2 (full randomisation; 1 and 0 are refused), a position-independent executable, no writable and executable line in `/proc/self/maps` and no executable stack, and no loaded object with a writable and executable `PT_LOAD` or a `PT_GNU_STACK` that is executable or absent; on macOS: `MH_PIE` and a nonzero slide, no image with `MH_ALLOW_STACK_EXECUTION` or a writable and executable segment, and no writable and executable region (submaps included); other systems are refused. Status 104, with `capstan: refusing to run: reason; to fix it, ... [ASLR and DEP are mandatory: ...]`; `runtime/capstan_platform.h`. Nothing of the program runs before the check, a constructor that runs before every other (priority 101): on Linux programs are static-pie against musl (`tools/capstan-cc`), with no dynamic loader and no library, and a program refuses to run if its executable has a `PT_INTERP` or a `DT_NEEDED`, so one linked dynamically (as a C compiler links by default, or with AddressSanitizer) is refused too; the program makes its `PT_GNU_RELRO` read-only, which musl's static start-up does not, and refuses to run if it is still writable. On macOS they are signed with the hardened runtime, and a program refuses to run unless the kernel reports the hardened runtime for it (`csops`, `CS_RUNTIME`) and every other loaded image is in the dyld shared cache or is dyld. The native backend's and the CCAM routes' executables make the same check (`lib/native/rt.cap`, `runtime/capstan_startup_x64.s`) and are not yet position-independent (docs/NATIVE-BACKEND.md) |
| How the status of a program that finishes is represented to the environment (§15.2) | passed unchanged to the C library's `exit` (the native backend: the `exit_group` system call); a value outside 0 to 255 never reaches it (§15.2) |
| When unreachable storage is reclaimed (§14.6) | by a garbage collector, at times it chooses; `runtime/capstan_gc.h` |

## C.2 Implementation limits

An implementation may impose the following limits and no others on programs of the stable
core. It shall document each value. A program that exceeds a translation limit is rejected
with a diagnostic; a program that exceeds an execution limit stops as §B.3 specifies.

**Translation limits**

| Limit | Reference implementation | Source |
|---|---|---|
| Size of one source file | 16,777,216 bytes | `compiler/ast.cap` |
| Number of source files in a program | 256 | `compiler/ast.cap` |
| Total size of a program's source files | 33,554,432 bytes | `compiler/ast.cap` |
| Number of tokens in a program | 500,000 | `compiler/ast.cap` |
| Number of syntax tree nodes in a program | 250,000 | `compiler/ast.cap` |
| Depth of nesting of expressions, statements and chains of operators | 1,000 | `compiler/parser.cap` |
| Length of an identifier (§5.4; a constraint, not a limit an implementation may change) | 255 bytes | `runtime/capstan_rt.h` |
| Type parameters of one declaration (§8.2; likewise a constraint) | 8 | `compiler/parser.cap` |
| Tokens in the type arguments of a generic call or enum value written in an expression (§A.8.2) | 64, counted from the `<` | `compiler/parser.cap` |
| Instances of one generic declaration (§8.4) | 256 | `compiler/checker.cap` |
| Instances in a program (§8.4) | 4,096 | `compiler/checker.cap` |
| Depth of nesting of type arguments (§8.4) | 32 | `compiler/checker.cap` |
| Number of syntax errors reported before translation is abandoned | 50 | `compiler/parser.cap` |
| Storage for the variables and temporary values of one function (native backend only) | 8,192 words | `compiler/native.cap` |

**Execution limits**

| Limit | Reference implementation | Source |
|---|---|---|
| Depth of active calls (`CWE-674`) | until the stack the operating system gives the process is exhausted; not a fixed number of calls | `runtime/capstan_gc.h` |
| Storage in use (`CWE-400`) | three quarters of the machine's physical memory, or the value of the environment variable `CAPSTAN_MAX_HEAP` | `runtime/capstan_gc.h` |
| Size of one string, list or map (`CWE-789`) | 2^48 bytes | `runtime/capstan_gc.h`, `runtime/capstan_rt.h` |
| Address space a program needs before `main` runs | about 3 MiB with the C backend; about 4.5 MiB with the native backend, which maps a 1 MiB start-up heap, a heap of at least 1 MiB with its collector tables, and its input and output buffers before `main`. With less (`ulimit -v`), a native program stops before `main` with status 102 ("out of memory"), never `CWE-400`; a C program below its minimum is not started by the system's loader | `compiler/native.cap` (`NX_BOOT_HEAP`), `runtime/capstan_gc.h` |
| Number of elements `n` in `new List<T>(n, v)` (`CWE-789`, §13.4) | 2^44, for every element type and in both backends | `runtime/capstan_rt.h` (`CAP_LIST_FILL_MAX`), `lib/native/rt.cap` |

## C.3 The environment of the reference implementation (informative)

The reference runtime reads the environment variables `CAPSTAN_MAX_HEAP` (the storage limit: a
decimal number of bytes, optionally followed by `K`, `M` or `G`), `CAPSTAN_GC_STRESS`,
`CAPSTAN_GC_STATS`, `CAPSTAN_GC_GEN` (`0` makes every collection full; collection is
generational otherwise), `CAPSTAN_GC_GEN_VERIFY` (`1` checks every minor collection against
a full one) and `CAPSTAN_GC_VERIFY` (`1` quarantines every freed block and stops the program with
`CWE-416` if one changes). An invalid value of the first stops the program at start-up with `CWE-1284`, and
of the others with `CWE-20`. Generational collection is arranged not to change what fits
within the storage limit: above an eighth of it every collection is full, and a full collection
always runs before the limit is reported exceeded. These variables are not part of the language.

## C.4 Reserved names

The names of built-in functions and built-in types cannot be declared (§7.1). The set grows
with the parts of the language that are not yet stable; an implementation shall document it.
At the verified commit the reference implementation reserves the following.

**Built-in types** (not available as the name of a struct, enum, interface, type parameter,
function, constant, parameter, variable or binding): `int`, `bool`, `string`, `void`, `List`,
`Map`, and, from parts that are not yet stable, `Tainted`, `Secret`, `Html`, `Url`, `LogText`,
`CsvText`, `Arg`, `RelPath`, `PathName`, `CSource`, `CChunk`, `JsonText`, `FileBytes`, `Bytes`,
`ByteBuffer`, `ByteInt`, `Grant`, `DisplayConnection`, `ShmAuthority`, `SharedMemory`,
`MonotonicClock`, `BootClock`, `WallClock`, `Directory`, `StandardOutput`, `NetDeadline`,
`TcpAuthority`, `TcpStream`, `UdpAuthority`, `UdpChannel`, `NetAddress`, `NetBytes` and `Self`. The words `fn`, `Opt` and `to`, with which the implementation
spells generated names, are not available as the name of a struct, enum, interface or type
parameter, and remain available for the other declarations.

**Built-in functions of the stable core** (not available as the name of a struct, enum,
function or constant, or of a parameter, variable or binding of a function type; available for
one of another type, §7.1): `int_to_str`, `char_str`, `wrapping_add`, `wrapping_sub`,
`wrapping_mul`, `wrapping_shl`.

**Built-in functions from parts that are not yet stable**: the list returned by
`builtin_names` in `compiler/checker.cap`, which includes `print`, `println`, `to_text`,
`exit`, `assert` and `join`.
