# G1 WP5: interface I05, effects and capabilities, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, decisions recorded, awaiting two conditions and acknowledgement
  (9 December 2026), under the G1 action plan (`G1-ACTION-PLAN.md`). David's decisions on every
  question this contract raised are written in (§13; the record is
  `G1-OPEN-DECISIONS-PROPOSED.md`). **I05 cannot freeze until both conditions are met in the
  code:** `args()` returns tainted text (Q3), and the integer workspace descriptors are replaced
  by an opaque handle or retired in favour of `Directory` (Q2). Neither is met on `main`. After
  that it becomes frozen when the acknowledgements in §13 are recorded, by David or an outside
  reviewer he engages; until then nothing here is normative. It is stacked on WP4 (I04, `G1-WP4-I04-CONTRACT.md`, branch
  `lane/native/g1-wp4-i04`) and depends on WP2 (I01) and WP3 (I03,
  `G1-WP3-I03-CONTRACT.md`, branch `lane/native/g1-wp3-i03`).
- **Author:** Claude (review session, native-programme sub-agent).
- **Interface:** I05, effects, authority and host calls (`INTERFACE-CONTROL.md`; `docs/SPEC.md`
  "Types", "Built-in functions", "Secret comparison", "Authorisation", "Memory and limits";
  `docs/architecture/PROTECTED-BY-DEFAULT.md`, #880; `docs/architecture/C-FREE-EXECUTION.md`
  §§3–5 and 12; `G0-SUPPLEMENTAL-DISPOSITION.md` R06.01–R06.06). It replaces the candidate
  `G1-B05-EFFECTS-CONTRACT.md`.
- **Producers:** Security (the rules), Runtime (the host operations and the grant checks).
  **Consumers:** CCAM (the machine that must admit or reject effects), Native (the backend).
- **Grounding:** every value below was read from the code at `main` commit `70d66f35`. Where the
  candidate, or the #880 design, and the code disagree, §11 records it as a numbered finding;
  nothing was chosen silently. Line numbers for `tests/unit/grant_reference.py` are those of this
  package's commit. `compiler/checker.cap` was read and not changed.

## 1. Version and identity

This contract is **I05 v0.1.0**. It has two scopes, named in every artifact that relies on one:

| Name | What it covers | Reference today |
| --- | --- | --- |
| **I05-S v0.1.0**, the scalar assured profile | a validated I02 v0.1.0 program compiled by the direct profile. Its effect set is **empty**. Its one channel to the host is the private terminal result of I03 | `verification/ccam_direct_elf.cap`; `G1-WP3-I03-CONTRACT.md` |
| **I05-L v0.1.0**, the checked language | the authority and effect rules that the checker and the two runtimes enforce for the whole language: grants, host capabilities, taint and context, secrets, and protection by default behind an entry point | `compiler/checker.cap`; `compiler/native.cap`; `lib/native/rt.cap`; `runtime/capstan_rt.h` |

I05-L is a statement of what is enforced, for the consumers that must preserve it. It is **not**
a claim that the native compiler programme's assured path supports these effects: only I05-S is
in the assured path today, and an artifact that needs an effect outside I05-S is rejected before
emission, never compiled by another path without an explicit profile selection
(`G1-BUILD-READINESS.md`, step 4).

A change to a namespace rule, an effect's classification, a check's order, a wipe scope, a label
rule or a bound is a new I05 version.

Outside I05 v0.1.0: threads, callbacks and signal-time mutation (R06.06); any noninterference
claim (§4.4); the HTTP dispatch of routes, which comes with Topsail ("until then routes are
checked only", SPEC "Authorisation"); classification levels and write-down checks at sinks
(finding F06d).

## 2. Inputs and outputs

- **Input (compile time):** a checked program. **Output:** `Accept`, or `Reject(code)` with one
  code from §6.1. A rejected program has no artifact.
- **Input (run time):** one effect attempt: a builtin, its operands, and for a protected call the
  grant. **Output:** exactly one of the following:
  - the effect happens, once, and its result is returned;
  - the effect does not happen and a value says so (`none`, `false`, or a negative host error of
    §3.3);
  - the program stops with status 101 and a CWE code (§6.2), before the effect.
- **Isolation:** a denied or failed effect leaves no partial effect that the contract of that
  builtin does not name. A host failure is never reported as a machine trap, and a machine trap
  is never reported as a host failure (X03; `G1-WP4-I04-CONTRACT.md` §4.5).

## 3. Schema

### 3.1 Policy grant

`Grant<P>` is a value of one policy `P`. In the native backend it is an 88-byte object
(`compiler/native.cap` lines 4102–4105 and 4126–4161):

| Word | Content |
| ---: | --- |
| 0 | the policy's id |
| 1 | the count of bound objects, 0..8 |
| 2–9 | the struct arguments, in their policy-argument roles, by identity |
| 10 | a reference to the argument record: every policy argument's value, in order |

A policy has at most 8 struct parameters (`compiler/checker.cap` line 3305). Binding is by role:
structs and collections by identity, strings by content, scalars by value, an enum by tag and
the values of its active variant (SPEC "Authorisation"; `tests/unit/grant_reference.py`
`equivalent`, lines 73–103).

### 3.2 Host capability

A host handle is a value of one of the closed handle types (SPEC "Types"). In the native runtime
it is one `RtHost` object (`lib/native/rt.cap` lines 1911–1923) with a kind tag:

| Kind | Handle | Kind | Handle |
| ---: | --- | ---: | --- |
| 1 | `DisplayConnection` | 7 | `Directory` |
| 2 | `ShmAuthority` | 8 | `NetDeadline` |
| 3 | `SharedMemory` | 9 | `TcpAuthority` |
| 4 | `MonotonicClock` | 10 | TCP connection |
| 5 | `BootClock` | 11 | `UdpAuthority` |
| 6 | `WallClock` | 12 | `UdpChannel` |

(lines 1899–1907; 5–7 by the comment at line 1903 and `rt_host_new(7)` at line 2424). Its other
fields are the descriptor (−1 when none), the status (0 live, otherwise a host error, permanent),
a size or rights word, a live count, and the parent authority it was made from.

### 3.3 Host errors

Closed list (`rt.cap` lines 1891–1898 and 2807–2810; SPEC `dir_error`): −1 invalid argument; −2
invalid capability (closed or revoked); −3 permission denied; −7 resource exhausted (the host:
`ENOMEM`, `ENOBUFS`, `EMFILE`, `ENFILE`); −8 over a declared limit; −11 timed out; −13 peer
closed; −14 protocol violation; −15 unsupported; −16 platform failure; −18 refused; −19
unreachable; −20 denied (rights, or a refused symlink or crossing); −21 not found; −22 exists;
−23 not a regular file. An error never carries a path or the system's message (CWE-209).

### 3.4 Input labels

Two label bits (`compiler/checker.cap` lines 5961–5964): `LB_REQ` = 1, the current public
request's own data; `LB_OTHER` = 2, everything else from outside. A value the program wrote
itself has none; combining values takes the union. `LB_ECHO` is true: the request's own data may
go back to that requester. The label sources are the twelve builtins of `lb_source` (lines
6086–6090): `read_file`, `read_line`, `read_bytes`, `args`, `secret_env`, `workspace_read_file`,
`display_receive`, `display_read_fd`, `dir_read`, `dir_list`, `tcp_receive`, `udp_receive`; and
every `Tainted` value is labelled `LB_OTHER` (line 6127).

### 3.5 Effect classes

Every builtin is in exactly one class. The classification is by allow-list, so a builtin added
later is in the most restricted class until it is classified.

| Class | Builtins | Where |
| --- | --- | --- |
| E0, computes or reads | conversions, `join`, `taint`, `taint_char`, the `validate_*` and `escape_*` functions, `url`, the `wrapping_*` functions, `hash`, `hash_verify`, `verify_password`, `needs_rehash`, `secret_eq`, `read_file`, `clock_now_ms`, `boot_clock_now_ms` | `rt_effect_builtin`, lines 5402–5410 |
| E1, output to the program's own log | `print`, `println`, `flush`, `assert` | `pe_builtin`, lines 5485–5489 |
| E2, critical effect | every other builtin, including every file write, `run`, `sql_query`, every `host_*`, `dir_*`, `display_*`, `shm_*`, network and `workspace_*` operation, and `exit` | the complement of E0 and E1 |
| Reading method | `len`, `at`, `get`, `has`, `keys`, `slice`; every other built-in method changes a collection | `rt_read_method`, lines 5414–5416 |

An assignment to a field or element, and any use of a constant that could change it, counts as a
change to state that outlives a request (lines 5550–5571).

**File contents (sink types, decision S2, kept strict by David on 9 December 2026).** A file
write takes a text type, fixed text or a declared format. `Bytes` alone is never written, and no
write takes a run-time `string`. The rule is decision S2 of `docs/proposals/SINK-TYPES-V0.1.md`
(approved 9 December 2026); its design is `docs/proposals/SINK-TYPES-S2-FILE-CONTENTS.md` (pull
request #1014, not yet on `main`). The checker at the grounding commit predates the rule; what
it accepts in a file write is not part of this contract.

## 4. Frozen values

### 4.1 Three namespaces (X06)

Memory handles, policy grants and host capabilities are three kinds of identity. Each has its own
issuer, its own lifetime rule and its own way to end. None converts to another, and none
converts to or from an integer.

| | Memory handle (I04) | Policy grant | Host capability |
| --- | --- | --- | --- |
| Names | storage | a decision: policy `P` approved these arguments | a resource of the host and rights over it |
| Issued by | allocation, or region creation | `authorize P(args)` only, and only if `P` holds | a `host_*` issuer, only in `main` or a test (CWE-250); or derived from a parent with at most its rights |
| Cannot be | converted to an integer, compared as one | constructed, stored in a field, collection or constant, or returned (CWE-613); taken by an unprotected function (CWE-862) | constructed, compared with `==`, printed or converted to an integer |
| Ends | when unreachable (G), at close or frame exit (R), never (A) | with the call it was passed to; it is re-evaluated at every protected entry | at `host_close`, exactly once; or when an ancestor is closed |
| After its end | I04 §4.2: stale, never reused under the same identity | the policy is evaluated again; if it no longer holds the program stops (CWE-367) | every operation gives `HOST_INVALID_CAPABILITY` (−2); a closed handle stays closed |

The cross rules, frozen:

1. **Revocation is not collection.** Closing or revoking a host capability frees no memory and
   invalidates no memory handle. The handle's object stays allocated, with its status set, until
   the collector finds it unreachable (`rt_host_close`, `rt.cap` lines 1942–1953).
2. **Collection is not revocation.** Becoming unreachable ends no authority in any way a program
   can observe, and no finaliser runs (`NATIVE-CAPSTAN-GC.md` §5). A handle that is dropped
   without `host_close` keeps its descriptor open until the process ends.
3. **Cleanup grants nothing.** Reset, close, unwind and collection (I04) never create, widen or
   revive a grant or a capability.
4. **A grant is not a capability and not a reference.** A grant conveys no host right. A host
   capability satisfies no policy. A reference to an object is not permission to read its fields
   where a grant is required (§4.5).
5. **Attenuation is monotonic.** A derived capability has at most its parent's rights; asking for
   more gives none and −20 (`rt_dir_sub`, lines 2436–2463, the test at line 2446). Rights are a
   string literal, so the authority requested is visible in the source (CWE-732,
   `checker.cap` line 2144).
6. **Revocation reaches descendants.** A `Directory` is live only while every ancestor is
   (`rt_dir_live`, lines 2357–2364); a connection is poisoned when its authority is no longer
   live (`rt_net_check`, lines 3069–3077). Revocation never widens anything.
7. **Wrong kind stops.** A host operation given a handle of another kind stops the program
   (CWE-843, `rt_host_kind`, lines 1929–1931); it does not return an error that could be
   ignored. Static typing already refuses it at compile time.

How these are kept apart today is by static type and by tag, not by separate tables (finding
F01). That suffices for v0.1.0, which freezes the rules and no representation (decision Q1, §13).

### 4.2 The private result descriptor (X07)

1. The descriptor that carries the terminal result (descriptor 3 in I03 v0.1.0) is authority of
   the **launcher**, lent to the executable's result emitter and to nothing else.
2. No source-level effect, in any profile that reports by the terminal record, may read, write,
   close, duplicate, truncate or name that descriptor, by number or by a path that resolves to
   it.
3. The host, not the reader, bounds what is written there (1,136 bytes), and a record followed
   by any trailing byte is rejected (`G1-WP3-I03-CONTRACT.md` §5.1 and §6).
4. The result is not general program output. Standard output and standard error are separate,
   and I05-S writes nothing to either.

In I05-S this holds because the profile has **no** source effect at all: the only system calls
in a direct-profile image are the emitter's `write` on descriptor 3 and `exit`
(`verification/ccam_direct_elf.cap` lines 59–91). It does not hold by any check in the general
backends, which do not use the record transport: finding F04.

### 4.3 Wipe scope (X08)

**In scope.** For a `Secret` in controlled execution:

- W1. its managed backing is wiped before that storage is reused or released;
- W2. every copy of its bytes that the runtime or a library makes in managed storage (the
  working buffers of comparison, hashing and key derivation) is wiped before that storage is
  reused or released;
- W3. every copy that compiler-generated code spills to a stack slot or leaves in a register
  beyond the operation that needed it is within the scope: a conforming backend either makes no
  such copy of secret bytes or overwrites it;
- W4. allocator metadata never overwrites a wiped payload with data derived from it, and a
  failed wipe never publishes the storage as reusable (`NATIVE-CAPSTAN-GC.md` §8).

**Out of scope, and never claimed:** the host's copy of an environment variable (`secret_env`
"does not remove the host process-environment copy", SPEC); kernel buffers, pipes, files and
descriptors; swap, core dumps and physical remanence; a process ended by a signal or by the
host; a controlled process exit (decision Q4, §13); and the moment of wiping, which is that of reuse or release, not of the last use.
Reachability is not destruction: no rule says a secret is erased when it goes out of scope.

**Reset.** A region reset or close never exposes earlier contents; that is I04 §4.4.

What exists: the native collector zeroes the payload of every block it frees, of any type
(`rt.cap` lines 957–963), and zeroes every new block (line 630); the C runtime has a separate
secret allocation kind and observed wipes of its hashing scratch
(`tests/unit/test_runtime.c` lines 22–60). W2 for the native backend and W3 for both backends
are findings F08a–F08c. **W3 is a requirement of v0.1.0** (decision Q4, §13). It is stated as a
property of the emitted code, pins no code shape, and is to be built into the new code
generator; no backend meets it today. A controlled exit is out of scope (F08d).

**Comparison.** `secret_eq` is content-independent for operands of equal length and is not
length-hiding: both lengths are public (SPEC "Secret comparison"; `rt_ct_eq`, `rt.cap` lines
1800–1807). This is a scoped property of one operation, not constant-time execution in general.

### 4.4 Noninterference is deferred (decision D-G1-4, X11)

David decided on 6 December 2026: defer, explicitly; functional trace simulation is not
noninterference. So I05 v0.1.0 makes **no noninterference claim**, for any profile, and no
document may cite I05, I03, I06 or I07 as evidence of one.

Stated exactly:

1. Agreement between a native execution and the reference machine (the same outcome, trap,
   location and step count) is functional correctness. It says nothing about what an observer
   learns about secret inputs.
2. The terminal record, the trap's identity and location, the step count, every length, the
   exit status, timing, cache state and memory use are **public** to whoever can observe them,
   and each may depend on secret or labelled data (`G1-WP3-I03-CONTRACT.md` §8).
3. Taint soundness, the context types, the input labels of §4.5 and `secret_eq` are not
   relational properties and do not imply one. The label analysis is a static flow analysis; it
   excludes termination by its own statement ("termination aside", `checker.cap` line 5954) and
   counts implicit flows at function granularity.
4. A later version may claim noninterference only after David approves an observer model (who
   sees which of the items in 2), the permitted declassifications, and the relational theorem to
   be proved (R06.05). That is a new I05 version.

### 4.5 Protected by default, as implemented (#880)

The rules below are what `main` enforces. They match `docs/SPEC.md` "Authorisation"; where they
differ from the design note `PROTECTED-BY-DEFAULT.md`, §11 says how.

- **Entry points (R1).** The entry points are `main`, tests, and routes; routes are the only
  ones another actor can invoke. Every route names a policy, and is `public` only by saying so
  with a `public policy` (`check_routes`, `checker.cap` lines 5798–5939; lines 5829–5838). A
  route's handler is `protected(P)` and takes `Grant<P>`, or for a public route is unprotected
  (lines 5904–5912). No two routes of one method can match one path (lines 5818–5820). There is
  no listener, accept or bind builtin, and neither runtime calls one (assumption A2;
  `tests/unit/no_listener_api.py`).
- **Before the decision.** A route's loader and policy run before access is decided, so through
  everything they reach they may use only class E0 and reading methods, and may assign to no
  field or element (lines 5844 and 5854; `rt_effect_node`, lines 5426–5470).
- **Critical effects (R2, CWE-306).** Through everything a public route's handler and loader
  reach, only classes E0 and E1 are allowed. A class E2 builtin, or a change to state that
  outlives the request, is reachable only inside a protected function whose policy is not
  public; a protected function with a public policy is walked into like any other
  (`pe_effect_fn`, lines 5534–5544; lines 5862 and 5917).
- **Data (R3, CWE-862).** Behind a public route, a struct's fields and the payload of an enum
  that carries values are read or changed only under a grant, unless the type is a
  `public struct` or `public enum`; a public handler returns only such types (`pd_data_fn`, line
  5632; lines 5873, 5922 and 5928). A `sensitive struct` needs a grant everywhere, `main`
  included (line 416).
- **Input labels (D1).** L1: a public struct or public enum, and everything it reaches, holds no
  labelled value. L2: what a public route's handler returns carries no `LB_OTHER` label; its own
  request's data may be echoed. The analysis is whole-program and alias-aware, runs only for a
  program with a public type or route (`lb_wanted`, line 6554), and refuses to compile if it has
  not reached a fixpoint in 200 rounds (line 6648).
- **Untrusted input (D3).** Input builtins return `Tainted`, which no sink accepts until it is
  validated or escaped for that sink's context. `args()` returns tainted text like every other
  input builtin: this is a **condition of freezing I05** (decision Q3, §13). The checker at the
  grounding commit still returns `List<string>` (finding F06e, issue #989), so the condition is
  not met.
- **`main` and tests.** Code reached only from `main` or a test is not subject to R2, R3 or the
  labels: the operating system authenticated the user who runs it (assumption A1).

## 5. Pre- and postconditions

### 5.1 Preconditions

1. The program was accepted by the checker at the commit that the artifact binds (I01, X09): no
   annotation in an untrusted input can promote a context, a label or a grant, and lowering
   preserves every sink and policy decision.
2. I05-S: the program is a validated I02 v0.1.0 program in the direct profile. It contains no
   effect instruction.
3. I05-L: host handles are issued in `main` or a test and passed to the code that needs them.
4. Execution is single-threaded, with no callback and no signal-time mutation (R06.06).

### 5.2 Postconditions

1. **Denial before effect.** If `authorize P(args)` does not hold, no grant exists and no
   function protected by `P` is entered. If a protected function is entered, the three checks of
   §6.2 passed first, in order, before its first statement.
2. **No ambient widening.** No effect of class E2 happens behind a public entry point without a
   grant of a policy that is not public.
3. **Monotonic authority.** For every derived capability, rights(child) ⊆ rights(parent), at
   creation and for as long as both exist.
4. **Closed stays closed.** After `host_close(h)` or the closing of an ancestor, every operation
   on `h` returns −2 and performs no host operation.
5. **Poisoning.** A host operation that fails part-way poisons the handle, so partial bytes or a
   committed descriptor are never resent (`rt_host_poison`, `rt.cap` lines 1955–1962).
6. **Provenance.** Untrusted bytes stay `Tainted` through aliases, aggregates, byte extraction
   and reconstruction (`taint_char`), calls and joins; a failed validator promotes nothing; a
   contextual value (`Html`, `LogText`, `CsvText`) is accepted only by the sink of its context.
7. **Secrets.** A `Secret` cannot be printed, concatenated, interpolated, read, compared with
   `==`, or hashed with `hash()`; the wipe scope is §4.3.
8. **I05-S.** The process performs no host effect other than the one result write and its exit.

## 6. Failure priority

### 6.1 Compile time

The checker rejects, with a closed list of codes for this interface: CWE-250 (an issuer outside
`main` or a test), CWE-306 (R2), CWE-613 (a grant stored, collected or returned), CWE-639 (a
protected parameter that the policy does not bind), CWE-732 (rights not a literal), CWE-807 (a
policy deciding on `Tainted` input), CWE-862 (missing grant, R1, R3, labels), CWE-863 (access
blocks), and the secret and context codes CWE-116, CWE-117, CWE-20, CWE-200, CWE-208, CWE-256,
CWE-532 and CWE-916. A rejected program produces no artifact, so nothing below can happen.

### 6.2 At the entry of a protected function

In this order (`nx_grant_checks`, `compiler/native.cap` lines 4256–4315). The first failure
stops the program with status 101, before the function's first statement:

| Step | Check | Stop |
| ---: | --- | --- |
| 1 | the grant's policy id is this function's policy | CWE-863, "grant issued by a different policy" (line 4264) |
| 2 | for each parameter, left to right: a struct is the object bound in that role; any other type equals the value the policy saw | CWE-639 (lines 4288, 4292 and 4300) |
| 3 | the policy, evaluated again on the arguments it was issued for, still holds | CWE-367 (line 4313) |

### 6.3 A host operation

Kind (CWE-843, a stop), then liveness of the handle and its ancestors (−2), then the operation's
own argument and rights checks, then the declared limit (−8), then the host's result mapped to
§3.3. For `dir_sub`, exactly: liveness −2; rights literal −1; attenuation −20; path components
−1; the kernel's result (`rt.cap` lines 2436–2463). A bound outside its fixed range stops the
program (CWE-789) before anything is allocated or read.

### 6.4 Across interfaces

Checker rejection; then, per effect attempt, fuel and the I04 order
(`G1-WP4-I04-CONTRACT.md` §6); then §6.2 or §6.3; then the effect; and at the end I03's
transport. A wall-clock timeout is the host's or the launcher's and is never fuel (X10).

## 7. Bounded resource ledger

| Resource | Maximum | Where |
| --- | ---: | --- |
| Effects in I05-S | 0, plus one result record of at most 1,136 bytes | `G1-WP3-I03-CONTRACT.md` §7 |
| Object roles in a grant | 8 | `checker.cap` line 3305 |
| Grant | 88 bytes and one argument record of 8 bytes per policy argument | `native.cap` lines 4129 and 4153 |
| Label analysis | 200 rounds, then refusal | `checker.cap` lines 5964 and 6648 |
| `args` | 4,096 arguments, 2^20 bytes each, 2^24 together | SPEC "Built-in functions" |
| `read_file`, `read_bytes`, `dir_read` | 2^30 bytes | SPEC |
| `read_line`, `secret_env` | 2^20 bytes | SPEC; `rt.cap` line 1815 |
| `dir_list` | 2^20 names | SPEC |
| `display_send`, `display_receive`, `display_read_fd` | 2^20 bytes; timeouts 0..60,000 ms | SPEC |
| Shared memory under one authority | 2^30 bytes | SPEC |
| Network authority | 2^40 bytes in total, 64 live connections, 2^20 bytes per operation, 65,507 bytes per datagram, deadline 600,000 ms | `rt.cap` lines 2811–2814 and 3233 |
| Output of the reference call machine | 1 MiB, then the `output_limit` trap | `verification/ccam_core.cap` lines 401 and 578 (finding F10) |

Every bound is checked before the allocation or the host call it limits. Input, output and
effect attempts are bounded separately from steps, memory and wall time (X10).

## 8. Security metadata

- **Trust.** All input is untrusted, however well its sender is authenticated; authentication
  gives authority, never trust (#880 D3). The executable is untrusted by the launcher.
- **Trusted base.** The checker (R1–R3, labels, taint, secret and grant rules: both backends
  share it); the grant checks each backend emits; the runtime's host operations and their use of
  the kernel (`openat2` resolution beneath a directory, `O_CLOEXEC`); the launcher.
- **Ambient file access in the current implementation.** At the grounding commit `read_file`
  and the file-write builtins take any path the process can reach. That is ambient authority and
  no evidence of unforgeable authority (finding F05). It is outside I05-S. What a file write may
  carry is the strict S2 rule of §3.5.
- **Integer workspace descriptors.** `workspace_*` uses an integer descriptor, which a program
  can forge by its number (finding F03). Replacing it with an opaque handle, or retiring it in
  favour of `Directory`, is a **condition of freezing I05** (decision Q2, §13): it is not left
  in the language under an "unassured" label.
- **Recorded decisions.** Every `public` route, `public struct`, `public enum` and
  `public policy` is a visible, greppable declaration. `trust()` is not among them: it is an
  error under `--release` (pull request #1001), so no release build contains one, and it is to
  be removed.
- **Public observables.** §4.4, item 2. No noninterference (D-G1-4).
- **Wipe.** §4.3; nothing after an external kill.
- **Not claimed.** That a `Directory` is a sandbox against a process with other authority; that
  `validate_path` confines (SPEC: "validation is not confinement"); constant-time execution.

## 9. Vectors

Each vector is **existing** (file, and line where one test holds several) or **missing** (a G2
task). `ref` is `tests/unit/grant_reference.py`, pure Python, run by `tests/run.sh` line 1090.
N01–N06 are added by this package (`ref` lines 180–218); they pin what the independent reference
decides today and change no behaviour. `reject/` and `runtime/` are `tests/reject/` and
`tests/runtime/`.

### 9.1 Namespaces and grants (X06)

| ID | Vector | Status |
| --- | --- | --- |
| N01 | identities of different kinds are not interchangeable, even over one token | existing: `ref` 182–186 |
| N02 | an integer or a byte string is never an object identity | existing: `ref` 187–191 |
| N03 | two objects swapped between their policy roles are refused | existing: `ref` 192–199; `runtime/grant_wrong_role_order.cap` (CWE-639) |
| N04 | the policy is evaluated again on the issued arguments; a change of state denies | existing: `ref` 200–208; `runtime/grant_after_change.cap` (CWE-367) |
| N05 | a grant of one policy never enters another's function | existing: `ref` 209–211; `reject/route_handler_other_policy.cap` |
| N06 | a type with no binding rule raises; no rule is invented | existing: `ref` 212–218 |
| N07 | a grant used for another object, another scalar, another enum payload | existing: `runtime/grant_for_other_object.cap`, `grant_scalar_argument.cap`, `grant_enum_payload.cap` (CWE-639) |
| N08 | a grant stored in a field, put in a collection, or returned | existing: `reject/grant_stored.cap`, `grant_in_collection.cap`, `grant_returned.cap`, `generic_grant_field.cap` (CWE-613) |
| N09 | a grant taken by an unprotected function; a policy called directly; a policy that permits all, ignores its object, or decides on tainted input | existing: `reject/grant_outside_protected.cap`, `policy_called_directly.cap`, `policy_permits_all.cap`, `policy_ignores_object.cap`, `policy_tainted_input.cap` |
| N10 | grant and policy arguments stay rooted with a collection at every allocation | existing: `tests/gc/grant_roots.cap`; `tests/run.sh` 1768–1769 |
| N11 | an issuer called outside `main` or a test (host, boot clock, wall clock, network) | existing: `reject/host_issuer_outside_main.cap`, `boot_clock_issuer_outside_main.cap`, `wall_clock_issuer_outside_main.cap`, `net_issuer_outside_main.cap` (CWE-250) |
| N12 | attenuation: a sub-directory asking for more rights than its parent gets none and −20 | existing: `tests/fs/fs_ops.cap` 57; `tests/fs/fs_ops.py` 51 |
| N13 | revocation: after the parent is closed the child gives −2 | existing: `tests/fs/fs_ops.cap` 58–59; `fs_ops.py` 52 |
| N14 | a write through a read-only capability is denied | existing: `tests/fs/fs_ops.cap` 55–56 |
| M01 | step 1 of §6.2 (CWE-863): a grant whose policy id is another's | missing: typing forbids it from source; needs fault injection |
| M02 | the order of §6.2: a wrong role together with a policy that no longer holds stops with CWE-639 | missing |
| M03 | a host handle as a policy parameter: accepted or refused, and bound how | missing (F12) |
| M04 | a handle of the wrong kind stops with CWE-843 | missing: typing forbids it from source; needs fault injection |
| M05 | a closed handle: every operation of every kind gives −2 and makes no system call | missing as a systematic vector (N13 covers `Directory`) |
| M06 | an unreachable, unclosed handle is not closed by collection; a collected handle revokes nothing | missing |
| M07 | revocation for kinds other than `Directory` and network connections | missing (F02) |
| M08 | integer descriptor forgery through `workspace_read_file` and `workspace_close` | missing; today it is accepted (F03). No test was written to pin the acceptance. The descriptors are replaced or retired before I05 freezes (Q2) |

### 9.2 The private result descriptor (X07)

| ID | Vector | Status |
| --- | --- | --- |
| D01 | descriptor 3 closed or full: status 76, nothing on standard output or error | existing: `tests/unit/native_direct_elf.py`, T01 and T02 of `G1-WP3-I03-CONTRACT.md` §9.3 |
| D02 | trailing bytes after a record are rejected | existing: R02 of the same, §9.2 |
| D03 | a program outside the direct profile (any effect) is rejected with no executable | existing: T04 of the same |
| M09 | a profile with source effects and the record transport refuses a source write, close or path that reaches the result descriptor | missing: no such profile exists (F04) |
| M10 | the host limit on the sink stops an oversized write | missing (I03 M16) |

### 9.3 Wipe scope (X08)

| ID | Vector | Status |
| --- | --- | --- |
| W01 | C runtime: hashing scratch and secret scratch are wiped, observed by hooks | existing: `tests/unit/test_runtime.c` 22–60 |
| W02 | secret reclamation records the wipe before the slot is published as free; an un-wiped free secret slot is rejected | existing: `verification/gc_model.cap` 449, 492, 502 |
| W03 | a secret printed, concatenated, interpolated, read, compared with `==`, or hashed | existing: `reject/secret_logged.cap`, `secret_concat.cap`, `interpolated_secret.cap`, `secret_as_string.cap`, `secret_method.cap`, `secret_timing_compare.cap`, `hash_of_secret.cap` |
| W04 | region reset and close expose no earlier contents | existing: R13 and R14 of `G1-WP4-I04-CONTRACT.md` §9.1 |
| M11 | native: a freed secret's payload is zero before the block is reused, observed | missing |
| M12 | native: the working buffers of `secret_eq`, hashing and key derivation after use (W2) | missing (F08b) |
| M13 | a stack spill of secret bytes after the frame returns (W3), both backends | missing (F08c) |
| M14 | `secret_eq`: equal-length operands differing at the first and at the last byte take the same number of steps | missing |
| M15 | `secret_env`: a value of exactly `max` bytes, and one over (CWE-789) | missing as a named vector |

### 9.4 Protected by default (#880) and information flow

| ID | Vector | Status |
| --- | --- | --- |
| P01 | R1: unknown, unprotected or other-policy handlers; a public route with a non-public policy; a public policy hidden on a route not marked public; duplicate and overlapping routes | existing: `reject/route_*.cap` (51 files) |
| P02 | R2: a public handler writes directly, through a helper, through an open grant, by changing a constant | existing: `reject/route_public_handler_writes.cap`, `route_public_handler_helper.cap`, `route_public_handler_open_grant.cap`, `route_public_handler_constant.cap`, `route_public_handler_constant_init.cap`, `route_public_handler_alias.cap` (CWE-306) |
| P03 | a loader or policy that acts before the decision | existing: `reject/route_loader_*.cap` (8 files), `route_policy_effect.cap` |
| P04 | a builtin not on the allow-list is refused in a loader | existing: `reject/route_loader_unlisted_builtin.cap` |
| P05 | R3: a public handler reads a record, a field, an enum payload; returns a record, a nested record, an enum | existing: `reject/route_public_handler_reads_record.cap`, `route_public_handler_field.cap`, `route_public_handler_enum_payload.cap`, `route_public_handler_returns_record.cap`, `route_public_handler_returns_nested.cap`, `route_public_handler_returns_enum.cap`; `access_missing_behind_route.cap`; `public_sensitive_struct.cap` |
| P06 | labels: input into a public struct, by alias, by a callee's branch, as an enum payload; a public route serving a file, a list, shared state, an implicit flow; a public loader or policy deciding on labelled data | existing: `reject/label_*.cap` (19 files) |
| P07 | accepted counterparts: routes, public struct, public enum, public grant, a public loader reading constants | existing: `tests/accept/routes*.cap` (7 files) |
| P08 | assumption A2: no listener builtin and no `listen`, `accept` or `bind` in either runtime | existing: `tests/unit/no_listener_api.py` |
| P09 | the CWE-306 and CWE-862 attempts of the atlas | existing: `tests/cwe/atlas.py` |
| P10 | taint: untrusted text to a file, as trusted, through join, through a decoded byte, into HTML; wrong-context sinks | existing: `reject/file_write_tainted.cap`, `tainted_as_trusted.cap`, `tainted_join_laundering.cap`, `taint_char_trusted.cap`, `tainted_into_html.cap`, `csv_to_html_sink.cap`, `html_to_csv_sink.cap`, `html_to_generic_file.cap`, and the other `html_*`, `csv_*` files |
| M16 | a window as an entry point (D4): input that fails the session policy reaches no critical effect | missing: not implemented (F06b) |
| M17 | `args()` as untrusted input (D3) | missing: `args()` returns trusted strings (F06e). Required before I05 freezes (Q3) |
| M18 | a write of labelled data to a sink below its level | missing: no levels and no sink check exist (F06d) |
| M19 | a denied effect leaves the state and the trace unchanged, compared by snapshot | missing as a systematic matrix |
| M20 | an effect instruction presented to I05-S is rejected before emission, for every effect class | missing as a systematic matrix (D03 covers the path) |

Of these vectors, `ref` (N01–N06 and its earlier checks) and P08 were run for this package
(§12). The others need a built compiler and are run by CI.

## 10. Proof relation

The HOL kernel in Capstan is the proof of record (RFC Amendment 2). I05 must satisfy:

1. **Empty effect set (I05-S).** Every execution of a direct-profile image performs exactly the
   system calls of the result emitter. This is a property of the image, checked with I06's
   validator and proved with I07.
2. **Denial before effect.** In every execution, a class E2 effect behind a public entry point
   is preceded by a successful evaluation of a policy that is not public, on the arguments the
   protected function received (§6.2).
3. **Grant correspondence.** A protected function is entered only with a grant of its own
   policy whose bound arguments equal the supplied ones under the relation of §3.1; the
   independent reference is `tests/unit/grant_reference.py`.
4. **Authority monotonicity.** rights(child) ⊆ rights(parent) is an invariant of every
   reachable state, and no transition makes a closed or revoked capability live.
5. **Namespace separation.** No term of one identity kind is accepted where another is expected:
   a typing theorem of the checker, preserved by lowering.
6. **Sink context.** A value reaches a sink only with that sink's context type, and no operation
   turns `Tainted` into a trusted or contextual type except a registered validator or escaper
   that succeeded. `trust()` is no exception to this: it is an error under `--release` (pull
   request #1001) and is to be removed.
7. **Checker soundness for R2, R3, L1 and L2.** If the checker accepts, no execution from a
   public entry point performs a class E2 effect without a grant, reads a non-public type
   without a grant, or stores or returns a labelled value where L1 or L2 forbids it. This is the
   proof #880 §5 item 9 places after #871.
8. **Wipe.** In controlled execution, storage in the scope of §4.3 holds no secret byte at the
   moment it is reused or released.
9. **Refinement.** Each of 2–6 holds of the native artifact, not only of the source.

Not applicable, with the reason:

- **Noninterference** has no theorem in I05 v0.1.0: it is deferred by decision D-G1-4 (§4.4).
  Item 7 is a safety property of executions, not a relation between two executions. Nothing
  here may be read as noninterference.
- **Host behaviour** (the kernel's path resolution, descriptor semantics, the environment) has
  no theorem: it is the trusted base, stated in §8.
- **Timing** of `secret_eq` has no theorem beyond the count of loop iterations: machine timing
  is outside the model.

At G1 this relation is the specification. Proving it is G3. None of it is proved today.

## 11. Findings: where the candidate, the design and the code disagree

| ID | Candidate (`G1-B05`) or design (#880) | Code today | Disposition proposed |
| --- | --- | --- | --- |
| F01 | "distinguish policy `Grant<P>` from host resource capability and memory handle"; X06: "distinct identity namespaces" | distinct by static type and by tag only. In the native backend a grant and a host handle are both ordinary collected objects (`native.cap` 4129–4131; `rt.cap` 1911–1927), told apart by the checker's types, the grant's policy id and the handle's kind. There is no separate table and no generation on either | §4.1 freezes the rules, not a representation. Decided (Q1): static type and tag suffice for v0.1.0 |
| F02 | "revocation invalidates descendants (proposed)" | implemented for `Directory` (`rt_dir_live`) and for network connections (`rt_net_check`), and tested for `Directory`. Not established here for shared memory or the display | §4.1 rule 6 states it for those two kinds; M07 |
| F03 | "no integer-to-capability conversion"; "integer workspace descriptors are compatibility/TCB boundaries" | `workspace_open` returns `int`, and `workspace_read_file` and `workspace_close` accept any `int` as the root (`checker.cap` 2561–2577; `runtime/capstan_rt.h` 1091–1095 and 1142). A program can name any descriptor by number. The native backend does not implement these builtins | outside I05-S; M08. Decided (Q2): replaced by an opaque handle, or retired in favour of `Directory`, as a condition of freezing I05 (§8) |
| F04 | X07: "ordinary source effects must not write terminal transport" | true of I05-S because it has no effects. Nothing in the general backends reserves a descriptor: `write_file` takes any path, including one that names an inherited descriptor, and `workspace_close` takes any number. Those backends report by exit status, not by the record, so nothing conflicts today | §4.2 freezes the rule for any future profile that has both; M09; G2 task |
| F05 | "no implicit ambient authority or unregistered syscall" in assured profiles | I05-L has ambient file access (`read_file`, `write_file` and its typed variants) beside `Directory` capabilities; R2 limits it only behind a public entry point | outside I05-S; stated in §8 |
| F06a | #880 R1: "every entry-point form the language adds must name a policy or say public"; "the build's assurance report lists every public entry point" | routes only. No assurance-report listing of public entry points was found | §4.5; G2 task |
| F06b | #880 D4: windows are entry points with a session policy | not implemented: "until then R2 does not cover a GUI" (`checker.cap` 5475–5476) | M16; recorded, outside v0.1.0 |
| F06c | #880 R2: "the list is a table in the checker" of critical effects (`write_file`, `run`, `sql_query`, storage writes) | an **allow-list** of what is safe (§3.5), so everything else, including every host operation and `exit`, is critical. Also covers changes to constants. Stricter than the design | §3.5 freezes the allow-list |
| F06d | #880 D1: every input is classified at the project's level; labels only rise; writing labelled data to a lower sink is refused; `declassify` | two label bits, request and other (§3.4). No levels, no sink check, no `declassify`; request echo is allowed (SPEC: David's decision of 7 December). The analysis runs only when the program has a public type or route | §3.4 and §4.5 state what is enforced; the level scheme is CLASSIFICATION-RFC work and a later I05 version (decided, Q7: I05 names no levels); M18 |
| F06e | #880 D3 and §5 item 6: `args()` returns `List<Tainted>` | `args()` returns `List<string>` (`checker.cap` 2621–2629; SPEC). It is a label source (line 6087) but its text is trusted | M17. Decided (Q3): `args()` returns tainted text, as a condition of freezing I05 (§4.5) |
| F06f | #880 R3: `public struct` | as designed, and `public enum` as well (`parser.cap` 812); access blocks for sensitive structs in a program with routes (CWE-863, `checker.cap` 6753–6858) go beyond the note | §4.5; §6.1 |
| F07 | "define low-equivalence on public inputs, authority and declared observable trace" | not defined anywhere. The label analysis excludes termination and is function-granular for implicit flows | deferred by D-G1-4 (§4.4). No definition is proposed here |
| F08a | SPEC "Memory and limits": "secrets are kept in their own memory and zeroed when collected" | true of the C runtime (a secret allocation kind). The native runtime has no secret kind (`rt.cap` 447–449); it zeroes every freed block instead | W1 is met by both, by different means; the SPEC sentence is not true of the native backend as worded. Docs lane |
| F08b | "track copies/spills" | no vector observes the native backend's working buffers of comparison or hashing after use | M12; G2 task |
| F08c | X08: wipe scopes "must include managed copies and spills" | neither backend wipes stack slots or registers after an operation on secret bytes | W3 is specified and unmet as far as this review found; M13. Decided (Q4): W3 is required, as a property, and is built into the new code generator |
| F08d | R06.04: "controlled exit wipe" | the native runtime ends the process without wiping the heap (`rt_exit`, `rt.cap` 367–376) | §4.3 leaves process exit out of scope. Decided (Q4): a controlled exit is out of scope |
| F09 | "equal-length content-independent comparison is scoped, not general constant time" | agrees (`rt_ct_eq`) | §4.3 |
| F10 | "scalar v0.1 admits no host effects" | the Capstan reference machines carry a literal byte-output instruction with a 1 MiB ceiling and an `output_limit` trap (`verification/ccam_core.cap` 401, 578, 592), and `tools/ccam_eval.cap` prints that output (lines 78–87). `docs/architecture/CCAM.md` does not describe it, and the direct profile rejects it | not part of I05-S. It is the one effect of the reference call machine, a literal with no data operand; decided (Q5): it is specified in a later I05 profile, and the direct profile keeps rejecting it |
| F11 | X06, from WP4 finding F12 | the compiler-arena model checks arena identity with a policy grant (`verification/ccam_heap.cap` 576–591), so a foreign memory reference is refused by the authorisation mechanism (CWE-639) | the meanings stay distinct; the model borrows one mechanism for the other. WP4 Q7 |
| F12 | "validated authority operands" | the independent grant reference has binding rules for `int`, `bool`, `string`, struct, list, map, `Secret`, optional and enum, and none for a host handle (N06). What the checker and the backends do with a host handle as a policy parameter was not established | M03 |
| F13 | "stale generations fail closed, no reuse/wrap" for host authority | host handles have no generation. A closed handle keeps its object and its permanent status, so it cannot be confused with a later one; the descriptor number is reused by the kernel but is never visible | §4.1; no generation is required by v0.1.0 (decided, Q1) |
| F14 | "bound input/output and effect attempts before allocation or dispatch" | inputs and outputs are bounded per call (§7). There is no bound on the **number** of effect attempts other than steps and the network authority's byte and connection budgets | §7 states what exists. Decided (Q6): no separate budget for effect attempts in v0.1.0 |
| F15 | "password hash policy and mandatory bounded-input rules remain separate enforced obligations" | agrees: CWE-916, CWE-256 and CWE-789 are enforced by the checker and the runtime and are not restated here | none |

## 12. What was run for this package

- `python3 -I tests/unit/grant_reference.py`: 59 self-checks passed (41 before this package,
  and the 18 of N01–N06).
- `python3 -I tests/unit/no_listener_api.py`: passed (93 builtins; neither runtime calls
  `listen`, `accept` or `bind`).
- `python3 -I scripts/changelog.py check`.

Not run: `make`, `tests/run.sh`, and every vector that needs a built compiler (all of §9 except
`ref` and P08). No behaviour was changed; `compiler/checker.cap` was not edited.

## 13. Decisions, conditions and acknowledgements required to freeze

Every question this contract raised is decided. Each line below is Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`),
where each answer is recorded as "Accepted as proposed". The answers to Q2 and Q3 are in the
revised form that file gives, under its governing rule: no answer records a known hole and
freezes around it; the hole is closed first.

**Conditions of freezing I05.** Both must be met in the code before the acknowledgements can
freeze this contract. Neither is met on `main` at `042a197b`, and no open branch does either.

1. `args()` returns tainted text (Q3).
2. The integer workspace descriptors are replaced by an opaque handle, or retired in favour of
   `Directory` (Q2).

- **Q1. Representation of the namespaces (F01, F13).** Separation by static type and tag
  suffices. v0.1.0 freezes the rules of §4.1 and no representation.
- **Q2. Integer workspace descriptors (F03).** Replace with an opaque handle, or retire in
  favour of `Directory`, as a condition of freezing I05. A descriptor that can be forged by its
  number is not left in the language under an "unassured" label.
- **Q3. `args()` (F06e).** `args()` returns tainted text as a condition of freezing I05. The
  contract does not freeze around a known injection source.
- **Q4. Wipe scope (F08c, F08d).** W3 (spills) is a requirement of v0.1.0, stated as a property
  and built into the new code generator. A controlled process exit is out of scope (§4.3).
- **Q5. The reference machine's byte output (F10).** It is specified in a later I05 profile. The
  direct profile keeps rejecting it, so I05-S has no effect.
- **Q6. A bound on effect attempts (F14).** No separate budget in v0.1.0; steps and the
  per-authority budgets stand (§7).
- **Q7. The level scheme (F06d).** Left entirely to the classification RFC; I05 names no levels.
- **Q8. Acknowledgement procedure.** The acknowledging party for every role is David or an outside reviewer he engages. The author of
  this contract, and any agent the author starts, must not acknowledge (Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`)).

| Role | Who | Acknowledged |
| --- | --- | --- |
| Producer: Security | David, or an outside reviewer he engages (Q8) | pending |
| Producer: Runtime | David, or an outside reviewer he engages (Q8) | pending |
| Consumer: CCAM | David, or an outside reviewer he engages (Q8) | pending |
| Consumer: Native | David, or an outside reviewer he engages (Q8) | pending |
| Independent review (a review, not an acknowledgement) | the reviewer agent | pending |
| Programme authority | David | D-G1-4 taken, 6 December 2026; Q1–Q8 decided, 9 December 2026; two conditions (Q2, Q3), acknowledgements and freeze pending |

No acknowledgement is recorded by this package. Its author prepared the contract and is not
recorded as acknowledging for any role. The separate producer and consumer sessions that were to
acknowledge no longer exist: David consolidated the work into one session on 9 December 2026. A
review by an agent that this session starts is not an acknowledgement (Q8). When the rows are acknowledged, the freeze is
recorded in `G1-DECISION-LEDGER.md` (X06 by §4.1, X07 by §4.2, X08 by §4.3, X11 by D-G1-4 and
§4.4) through the docs lane.
