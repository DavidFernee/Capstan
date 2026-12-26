# G1 WP5: interface I05, effects and capabilities, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, re-grounded for the G1 close on 23 December 2026, awaiting
  acknowledgement by David or an outside reviewer he engages; under the G1 action plan
  (`G1-ACTION-PLAN.md`). David's decisions on every question this contract raised are written
  in (§13; the record is `G1-OPEN-DECISIONS-PROPOSED.md`). The two code conditions of freezing,
  `args()` returning tainted text (Q3) and the integer workspace descriptors retired in favour of
  `Directory` (Q2), are **met on `main` at `66ea208b`**; the evidence is in the section
  "Re-grounding for the G1 close (23 December 2026)" near the end, with its findings. David
  decided those findings on 23 December 2026 (G1-C4 and G1-C11, with G1-C5 and G1-C8), and the
  text carries the decisions. David decided findings RG-12 to RG-14, which train 6 raised, on 27
  December 2026 (G1-C14), and the text carries that too. Still unmet: the acknowledgements and the
  conditions of `G1-DECISION-RECORD.md` §6. Met since: integration train 4, whose platform prologue §4.2 describes [G1-C4, David,
  23 December 2026], merged to `main` on 25 December 2026 (UTC, `dfc764e2`), and the citations were
  re-checked at `main` `8625c498` (`G1-POST-MERGE-CITATIONS.md`). It becomes frozen when the
  acknowledgements in §13 are recorded; until then nothing here is normative. It is stacked on WP4 (I04, `G1-WP4-I04-CONTRACT.md`, branch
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
- **Grounding:** every value below was first read from the code at `main` commit `70d66f35`
  (6–9 December 2026), and re-read on 23 December 2026 at `main` `66ea208b`, with integration
  train 4's ASLR/DEP stack at `1a4204ec` where it changes the subject. File and line references
  are those of `66ea208b` unless marked otherwise. Where the candidate, or the #880 design, and
  the code disagree, §11 records it as a numbered finding; where the code changed after the first
  grounding in a way that touches the contract's meaning, the re-grounding section records it as
  a numbered finding (RG-n), and the text here is marked rather than silently changed. Nothing
  was chosen silently. `compiler/checker.cap` was read and not changed.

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
(`compiler/native.cap` lines 4680–4683 and 4690–4747):

| Word | Content |
| ---: | --- |
| 0 | the policy's id |
| 1 | the count of bound objects, 0..8 |
| 2–9 | the struct arguments, in their policy-argument roles, by identity |
| 10 | a reference to the argument record: every policy argument's value, in order |

A policy has at most 8 struct parameters (`compiler/checker.cap` line 6660). Binding is by role:
structs and collections by identity, strings by content, scalars by value, an enum by tag and
the values of its active variant (SPEC "Authorisation"; `tests/unit/grant_reference.py`
`equivalent`, lines 62–89).

### 3.2 Host capability

A host handle is a value of one of the closed handle types (SPEC "Types"). In the native runtime
it is one `RtHost` object (`lib/native/rt.cap` lines 3026–3043) with a kind tag:

| Kind | Handle | Kind | Handle |
| ---: | --- | ---: | --- |
| 1 | `DisplayConnection` | 7 | `Directory` |
| 2 | `ShmAuthority` | 8 | `NetDeadline` |
| 3 | `SharedMemory` | 9 | `TcpAuthority` |
| 4 | `MonotonicClock` | 10 | TCP connection |
| 5 | `BootClock` | 11 | `UdpAuthority` |
| 6 | `WallClock` | 12 | `UdpChannel` |
| 13 | `StandardOutput` | 14 | `NetAddress` (data, not an authority: §4.1) |
| 15 | `Environment` | | |

(lines 3014–3022; 5–7 by the comment at line 3018 and `rt_host_new(7)` at lines 3780 and 4181;
13–15 at lines 3155–3156 and 4975). Its other fields are the descriptor (−1 when none), the status
(0 live, otherwise a host error, permanent), a size or rights word, a live count, and the parent
authority it was made from, with further fields for network authorities and the environment.
Kinds 13 to 15 are those of I05 v0.1.0 [G1-C11, David, 23 December 2026]; a kind added later is a new I05 version.

### 3.3 Host errors

Closed list (`rt.cap` lines 3006–3013, 4730–4733 and 3419; SPEC `dir_error`): −1 invalid argument; −2
invalid capability (closed or revoked); −3 permission denied; −7 resource exhausted (the host:
`ENOMEM`, `ENOBUFS`, `EMFILE`, `ENFILE`); −8 over a declared limit; −11 timed out; −13 peer
closed; −14 protocol violation; −15 unsupported; −16 platform failure; −18 refused; −19
unreachable; −20 denied (rights, or a refused symlink or crossing); −21 not found; −22 exists;
−23 not a regular file. An error never carries a path or the system's message (CWE-209).

### 3.4 Input labels

Two label bits (`compiler/checker.cap` lines 15543–15545): `LB_REQ` = 1, the current public
request's own data; `LB_OTHER` = 2, everything else from outside. A value the program wrote
itself has none; combining values takes the union. `LB_ECHO` is true: the request's own data may
go back to that requester. The label sources of I05 v0.1.0 are the eleven builtins of `lb_source`
(`checker.cap` lines 15668–15671) [G1-C11, David, 23 December 2026]: `read_line`, `read_bytes`, `args`, `secret_env`,
`display_receive`, `display_read_fd`, `dir_read`, `dir_list`, `tcp_receive`, `udp_receive` and
`env_get`; and every `Tainted` value is labelled `LB_OTHER` (line 15711). (At the first grounding
the list had twelve: `read_file` and `workspace_read_file`, since removed from the language, and
not `env_get`; finding RG-6.)

### 3.5 Effect classes

Every builtin is in exactly one class. The classification is by allow-list, so a builtin added
later is in the most restricted class until it is classified.

| Class | Builtins | Where |
| --- | --- | --- |
| E0, computes or reads | conversions (`int_to_str`, `char_str`, `to_text`), `join`, `taint`, `taint_char`, the `validate_*` functions (`validate_ident`, `validate_int`, `validate_path`, `validate_name`, `validate_range`) and `escape_*` functions (`escape_c`, `escape_html`, `escape_log`, `escape_csv`, `escape_json`), `url`, the path functions `path_join`, `path_text`, `path_name` and `path_parent`, the C-text makers `c_ident`, `c_digits` and `c_string`, the `Bytes` makers and readers (`bytes`, `bytes_of_text`, `bytes_of_list`, `byte_buffer`, `text_of_bytes`, `Bytes.len`, `Bytes.at`, `Bytes.slice`, `Bytes.eq`, `ByteBuffer.len`, `ByteBuffer.at`), the `wrapping_*` functions, `hash`, `hash_verify`, `verify_password`, `needs_rehash`, `secret_eq`, `clock_now_ms`, `boot_clock_now_ms` [G1-C11, David, 23 December 2026]; at the candidate also `unmark`, which §4.5 bars and which is to be removed [G1-C14, David, 27 December 2026] | `rt_effect_builtin`, lines 14970–14983 |
| E1, output to the program's own log, or a change to the program's own memory | `print`, `println`, `flush`, `assert`, and the `ByteBuffer` mutators `ByteBuffer.push`, `ByteBuffer.set`, `ByteBuffer.append` and `ByteBuffer.freeze` [G1-C11, David, 23 December 2026] | `pe_builtin`, lines 15075–15081 |
| E2, critical effect | every other builtin, including every file write, `run`, `sql_query`, every `host_*`, `dir_*`, `display_*`, `shm_*`, network and `workspace_*` operation, and `exit` | the complement of E0 and E1 |
| Reading method | `len`, `at`, `get`, `has`, `keys`, `slice`; every other built-in method changes a collection | `rt_read_method`, lines 14988–14990 |

An assignment to a field or element, and any use of a constant that could change it, counts as a
change to state that outlives a request (`pe_effect_node`, lines 15142–15163).

**File contents (sink types, decision S2, kept strict by David on 9 December 2026).** A file
write takes a text type, fixed text or a declared format. `Bytes` alone is never written, and no
write takes a run-time `string`. The rule is decision S2 of `docs/proposals/SINK-TYPES-V0.1.md`
(approved 9 December 2026); its design is `docs/proposals/SINK-TYPES-S2-FILE-CONTENTS.md` (pull
request #1014). The checker at the first grounding commit predated the rule. [Re-grounded 23
December 2026: S2 is on `main` since #1117. A file write is `dir_write` beneath a `Directory`;
the generic writers take fixed text only (CWE-434 for run-time text), and every other format has
its typed writer (`compiler/checker.cap` 5349–5389). See finding RG-3.]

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
   the collector finds it unreachable (`rt_host_close`, `rt.cap` lines 3058–3075).
2. **Collection is not revocation.** Becoming unreachable ends no authority in any way a program
   can observe, and no finaliser runs (`NATIVE-CAPSTAN-GC.md` §5). A handle that is dropped
   without `host_close` keeps its descriptor open until the process ends.
3. **Cleanup grants nothing.** Reset, close, unwind and collection (I04) never create, widen or
   revive a grant or a capability.
4. **A grant is not a capability and not a reference.** A grant conveys no host right. A host
   capability satisfies no policy. A reference to an object is not permission to read its fields
   where a grant is required (§4.5).
5. **Attenuation is monotonic.** A derived capability has at most its parent's rights; asking for
   more gives none and −20 (`rt_dir_sub`, lines 4158–4187, the test at lines 4168–4171). Rights
   are a string literal, so the authority requested is visible in the source (CWE-732,
   `checker.cap` line 4917).
6. **Revocation reaches descendants.** A `Directory` is live only while every ancestor is
   (`rt_dir_live`, lines 3510–3517); a connection is poisoned when its authority is no longer
   live (`rt_net_check`, lines 5182–5190). Revocation never widens anything.
7. **Wrong kind stops.** A host operation given a handle of another kind stops the program
   (CWE-843, `rt_host_kind`, lines 3045–3047); it does not return an error that could be
   ignored. Static typing already refuses it at compile time.
8. **`NetAddress` is data, not an authority.** A `NetAddress` (kind 14) has the host types'
   rules (no `==`, printing, conversion or construction except by `net_address` from a literal or
   `host_arg_address` in `main` or a test), but it holds no resource and grants nothing: no value
   of it grants a connection. A connection is made only through a `TcpAuthority` or
   `UdpAuthority`, issued in `main` or a test from an address of the class the issuer names
   (SPEC lines 56, 603 and 1014–1016) [G1-C11, David, 23 December 2026].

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
   and the program of I05-S writes nothing to either.

In I05-S this holds because the profile has **no** source effect at all: the only system calls
the program makes are the emitter's `write` on descriptor 3 and `exit`
(`verification/ccam_direct_elf.cap` lines 59–91).

**The platform prologue is outside the program's effect set** [G1-C4, David, 23 December 2026]. With integration
train 4, every direct image starts with the ASLR and DEP start-up check (`runtime/capstan_startup_x64.s`,
pinned as `tools/ccam_startup_x64.hex`; `G1-WP6-I06-CONTRACT.md` §3.1). It is fixed platform code,
the same bytes in every image, and no part of the program: no source construct can add to it,
reach it, or skip it. Before any program code it makes only these system calls: `personality`;
`openat`, `read` and `close` on `/proc/sys/kernel/randomize_va_space` and `/proc/self/maps`,
read-only; and, on refusal, a `write` of its diagnostic to standard error and `exit_group` with
status 104. It never writes descriptor 3, and closes what it opens. A status-104 run is a start-up
refusal with no record, reported by status alone (`G1-WP3-I03-CONTRACT.md` §4.2). I05-S's effect
set, which is the program's, stays empty. Item 4's "nothing to standard output or standard error"
is a property of the program; the prologue's refusal diagnostic is the one exception, on a run in
which no program code runs.

It does not hold by any check in the general backends, which do not use the record transport:
finding F04. A profile that has both source effects and the record transport is ruled by items 1
to 3; the launcher's descriptors against the record's descriptor 3 are a G2 obligation with X07,
which blocks the G2 gate [G1-C5, G1-C8, David, 23 December 2026].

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
(`rt.cap` lines 1337–1345), and zeroes every new block (line 714); the C runtime has a separate
secret allocation kind and observed wipes of its hashing scratch and its secret scratch
(`tests/unit/test_runtime.c` lines 22–48 and 268–304). W2 for the native backend and W3 for both backends
are findings F08a–F08c. **W3 is a requirement of v0.1.0** (decision Q4, §13). It is stated as a
property of the emitted code, pins no code shape, and is to be built into the new code
generator; no backend meets it today. A controlled exit is out of scope (F08d).

**Comparison.** `secret_eq` is content-independent for operands of equal length and is not
length-hiding: both lengths are public (SPEC "Secret comparison"; `rt_ct_eq`, `rt.cap` lines
2915–2922). This is a scoped property of one operation, not constant-time execution in general.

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
   excludes termination by its own statement ("termination aside", `checker.cap` line 15536) and
   counts implicit flows at function granularity.
4. A later version may claim noninterference only after David approves an observer model (who
   sees which of the items in 2), the permitted declassifications, and the relational theorem to
   be proved (R06.05). That is a new I05 version.

### 4.5 Protected by default, as implemented (#880)

The rules below are what `main` enforces. They match `docs/SPEC.md` "Authorisation"; where they
differ from the design note `PROTECTED-BY-DEFAULT.md`, §11 says how.

- **Entry points (R1).** The entry points are `main`, tests, and routes; routes are the only
  ones another actor can invoke. Every route names a policy, and is `public` only by saying so
  with a `public policy` (`check_routes`, `checker.cap` lines 15374–15521; lines 15404–15415). A
  route's handler is `protected(P)` and takes `Grant<P>`, or for a public route is unprotected
  (lines 15488–15494). No two routes of one method can match one path (lines 15390–15399). There is
  no listener, accept or bind builtin, and neither runtime calls one (assumption A2;
  `tests/unit/no_listener_api.py`).
- **Before the decision.** A route's loader and policy run before access is decided, so through
  everything they reach they may use only class E0 and reading methods, and may assign to no
  field or element (lines 15418–15420 and 15433–15435; `rt_effect_node`, lines 15006–15041).
  [Re-grounded 23 December 2026: every policy, not only a route's, is now held to this rule
  (`check_policy_effects`, lines 15043–15061). A strengthening; see RG-6.]
- **Critical effects (R2, CWE-306).** Through everything a public route's handler and loader
  reach, only classes E0 and E1 are allowed. A class E2 builtin, or a change to state that
  outlives the request, is reachable only inside a protected function whose policy is not
  public; a protected function with a public policy is walked into like any other
  (`pe_effect_fn`, lines 15126–15136; lines 15441 and 15497).
- **Data (R3, CWE-862).** Behind a public route, a struct's fields and the payload of an enum
  that carries values are read or changed only under a grant, unless the type is a
  `public struct` or `public enum`; a public handler returns only such types (`pd_data_fn`, line
  15216; lines 15452, 15502 and 15506). A `sensitive struct` needs a grant everywhere, `main`
  included (lines 2591–2592).
- **Input labels (D1).** L1: a public struct or public enum, and everything it reaches, holds no
  labelled value. L2: what a public route's handler returns carries no `LB_OTHER` label; its own
  request's data may be echoed. The analysis is whole-program and alias-aware, runs only for a
  program with a public type or route (`lb_wanted`, line 16137), and refuses to compile if it has
  not reached a fixpoint in 200 rounds (lines 15546 and 16231).
- **Untrusted input (D3).** Input builtins return `Tainted`, which no sink accepts until it is
  validated or escaped for that sink's context. `args()` returns tainted text like every other
  input builtin: this was a **condition of freezing I05** (decision Q3, §13). The checker at the
  first grounding commit returned `List<string>` (finding F06e, issue #989). **Met at
  `66ea208b`:** `args()` returns `List<Tainted>` (`checker.cap` lines 5733–5744); the evidence is
  in the re-grounding section.
  Numbers and Booleans computed from input are labelled as well (`Tainted int`, `Tainted bool`),
  and where control repeats, a literal that the sink's encoder would have changed is refused under
  a choice that input made (CWE-20; `docs/SPEC.md`, "Text that input chooses"). The builtin
  `unmark()`, which clears the label of a number, is not to be used: the compiler refuses it in
  every program but its own, the reviewed count of its uses is 0 and stays 0, and it is to be
  removed from the language [G1-C14, David, 27 December 2026].
  **The compiler's own program is exempt.** When a program is exactly the files the compiler was
  built from, compared by digest, its labels are dropped by ordinary assignment and the rule on
  chosen text is not run (decision 16 of 13 December 2026, `IMPLICIT-FLOW-V0.1.md`; `label_exempt`
  and `check_choices` in `checker.cap`). That is a trusted part of the compiler. Removing
  `unmark()` does not remove it.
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
   committed descriptor are never resent (`rt_host_poison`, `rt.cap` lines 3077–3084).
6. **Provenance.** Untrusted bytes stay `Tainted` through aliases, aggregates, byte extraction
   and reconstruction (`taint_char`), calls and joins; a failed validator promotes nothing; a
   contextual value (`Html`, `LogText`, `CsvText`) is accepted only by the sink of its context.
7. **Secrets.** A `Secret` cannot be printed, concatenated, interpolated, read, compared with
   `==`, or hashed with `hash()`; the wipe scope is §4.3.
8. **I05-S.** The program performs no host effect other than the one result write and its exit.
   The process performs, besides, only the platform prologue's fixed, read-only start-up checks
   of §4.2, and on their refusal its diagnostic and status 104, before any program code [G1-C4, David, 23 December 2026].

## 6. Failure priority

### 6.1 Compile time

The checker rejects, with a closed list of codes for this interface: CWE-250 (an issuer outside
`main` or a test), CWE-306 (R2), CWE-613 (a grant stored, collected or returned), CWE-639 (a
protected parameter that the policy does not bind), CWE-732 (rights not a literal), CWE-807 (a
policy deciding on `Tainted` input), CWE-862 (missing grant, R1, R3, labels), CWE-863 (access
blocks), the secret and context codes CWE-116, CWE-117, CWE-20, CWE-200, CWE-208, CWE-256,
CWE-532 and CWE-916, and CWE-22 (paths, and the removed file builtins), CWE-918 (network
addresses) and CWE-434 (file formats) [G1-C11, David, 23 December 2026]. A rejected program produces no artifact, so
nothing below can happen.

### 6.2 At the entry of a protected function

In this order (`nx_grant_checks`, `compiler/native.cap` lines 4835–4894). The first failure
stops the program with status 101, before the function's first statement:

| Step | Check | Stop |
| ---: | --- | --- |
| 1 | the grant's policy id is this function's policy | CWE-863, "grant issued by a different policy" (line 4843) |
| 2 | for each parameter, left to right: a struct is the object bound in that role; any other type equals the value the policy saw | CWE-639 (lines 4867, 4871 and 4879) |
| 3 | the policy, evaluated again on the arguments it was issued for, still holds | CWE-367 (line 4892) |

### 6.3 A host operation

Kind (CWE-843, a stop), then liveness of the handle and its ancestors (−2), then the operation's
own argument and rights checks, then the declared limit (−8), then the host's result mapped to
§3.3. For `dir_sub`, exactly: liveness −2; rights literal −1; attenuation −20; path components
−1; the kernel's result (`rt.cap` lines 4158–4187). A bound outside its fixed range stops the
program (CWE-789) before anything is allocated or read.

### 6.4 Across interfaces

Checker rejection; then, per effect attempt, fuel and the I04 order
(`G1-WP4-I04-CONTRACT.md` §6); then §6.2 or §6.3; then the effect; and at the end I03's
transport. A wall-clock timeout is the host's or the launcher's and is never fuel (X10).

## 7. Bounded resource ledger

| Resource | Maximum | Where |
| --- | ---: | --- |
| Effects in I05-S | 0, plus one result record of at most 1,136 bytes | `G1-WP3-I03-CONTRACT.md` §7 |
| Object roles in a grant | 8 | `checker.cap` line 6660 |
| Grant | 88 bytes and one argument record of 8 bytes per policy argument | `native.cap` lines 4707 and 4729 |
| Label analysis | 200 rounds, then refusal | `checker.cap` lines 15546 and 16231 |
| `args` | 4,096 arguments, 2^20 bytes each, 2^24 together | SPEC "Built-in functions" |
| `read_file`, `read_bytes`, `dir_read` | 2^30 bytes | SPEC |
| `read_line`, `secret_env` | 2^20 bytes | SPEC; `rt.cap` lines 2480 and 2929 |
| `dir_list` | 2^20 names | SPEC |
| `display_send`, `display_receive`, `display_read_fd` | 2^20 bytes; timeouts 0..60,000 ms | SPEC |
| Shared memory under one authority | 2^30 bytes | SPEC |
| Network authority | 2^40 bytes in total, 64 live connections, 2^20 bytes per operation, 65,507 bytes per datagram, deadline 600,000 ms | `rt.cap` lines 4734–4737 and 5346 |
| Output of the reference call machine | 1 MiB, then the `output_limit` trap | `verification/ccam_core.cap` lines 401 and 578 (finding F10) |

Every bound is checked before the allocation or the host call it limits. Input, output and
effect attempts are bounded separately from steps, memory and wall time (X10).

## 8. Security metadata

- **Trust.** All input is untrusted, however well its sender is authenticated; authentication
  gives authority, never trust (#880 D3). The executable is untrusted by the launcher.
- **Trusted base.** The checker (R1–R3, labels, taint, secret and grant rules: both backends
  share it); the grant checks each backend emits; the runtime's host operations and their use of
  the kernel (`openat2` resolution beneath a directory, `O_CLOEXEC`); the launcher; and, in
  I05-S images, the platform prologue's pinned bytes and the wrap step that appends them (§4.2)
  [G1-C4, David, 23 December 2026].
- **Ambient file access in the current implementation.** At the first grounding commit
  `read_file` and the file-write builtins took any path the process could reach. That was ambient
  authority and no evidence of unforgeable authority (finding F05). It is outside I05-S. What a
  file write may carry is the strict S2 rule of §3.5. [Re-grounded 23 December 2026: those
  builtins are removed at `66ea208b`; every file operation is beneath a `Directory` (RG-3).]
- **Integer workspace descriptors.** `workspace_*` used an integer descriptor, which a program
  could forge by its number (finding F03). Replacing it with an opaque handle, or retiring it in
  favour of `Directory`, was a **condition of freezing I05** (decision Q2, §13): it is not left
  in the language under an "unassured" label. **Met at `66ea208b`:** retired in favour of
  `Directory` (`checker.cap` lines 5179–5192); the evidence is in the re-grounding section.
- **Recorded decisions.** Every `public` route, `public struct`, `public enum` and
  `public policy` is a visible, greppable declaration. `trust()` is not among them: it
  was removed from the language by train 6, and any use is an error in every build [G1-C14, David, 27 December 2026].
- **Public observables.** §4.4, item 2. No noninterference (D-G1-4).
- **Wipe.** §4.3; nothing after an external kill.
- **Not claimed.** That a `Directory` is a sandbox against a process with other authority; that
  `validate_path` confines (SPEC: "validation is not confinement"); constant-time execution.

## 9. Vectors

Each vector is **existing** (file, and line where one test holds several) or **missing** (a G2
task). `ref` is `tests/unit/grant_reference.py`, pure Python, run by `tests/run.sh` line 1400.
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
| N10 | grant and policy arguments stay rooted with a collection at every allocation | existing: `tests/gc/grant_roots.cap`; `tests/run.sh` 2496–2497 (C), 2191–2197 and 2506 (native) |
| N11 | an issuer called outside `main` or a test (host, boot clock, wall clock, network) | existing: `reject/host_issuer_outside_main.cap`, `boot_clock_issuer_outside_main.cap`, `wall_clock_issuer_outside_main.cap`, `net_issuer_outside_main.cap` (CWE-250) |
| N12 | attenuation: a sub-directory asking for more rights than its parent gets none and −20 | existing: `tests/fs/fs_ops.cap` 72; `tests/fs/fs_ops.py` 70 |
| N13 | revocation: after the parent is closed the child gives −2 | existing: `tests/fs/fs_ops.cap` 73–74; `fs_ops.py` 71 |
| N14 | a write through a read-only capability is denied | existing: `tests/fs/fs_ops.cap` 70 and 86–88; `fs_ops.py` 68 and 74–76 |
| M01 | step 1 of §6.2 (CWE-863): a grant whose policy id is another's | missing: typing forbids it from source; needs fault injection |
| M02 | the order of §6.2: a wrong role together with a policy that no longer holds stops with CWE-639 | missing |
| M03 | a host handle as a policy parameter: accepted or refused, and bound how | missing (F12) |
| M04 | a handle of the wrong kind stops with CWE-843 | missing: typing forbids it from source; needs fault injection |
| M05 | a closed handle: every operation of every kind gives −2 and makes no system call | missing as a systematic vector (N13 covers `Directory`) |
| M06 | an unreachable, unclosed handle is not closed by collection; a collected handle revokes nothing | missing |
| M07 | revocation for kinds other than `Directory` and network connections | missing (F02) |
| M08 | integer descriptor forgery through `workspace_read_file` and `workspace_close` | **existing at `66ea208b`** as a rejection: `tests/reject/paths_p16_descriptor_number.cap` (and its `.err` snapshot) tries descriptors 0–63 through `workspace_read_file` and is refused (CWE-22, "is removed"); `tests/diagnostics/workspace_{open,read_file,close}_rejects_excess_arguments.cap` pin the refusal of each name (Q2, RG-2) |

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
| W01 | C runtime: hashing scratch and secret scratch are wiped, observed by hooks | existing: `tests/unit/test_runtime.c` 22–48 and 268–304 |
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
| P01 | R1: unknown, unprotected or other-policy handlers; a public route with a non-public policy; a public policy hidden on a route not marked public; duplicate and overlapping routes | existing: `reject/route_*.cap` (54 files at `66ea208b`) |
| P02 | R2: a public handler writes directly, through a helper, through an open grant, by changing a constant | existing: `reject/route_public_handler_writes.cap`, `route_public_handler_helper.cap`, `route_public_handler_open_grant.cap`, `route_public_handler_constant.cap`, `route_public_handler_constant_init.cap`, `route_public_handler_alias.cap` (CWE-306) |
| P03 | a loader or policy that acts before the decision | existing: `reject/route_loader_*.cap` (8 files), `route_policy_effect.cap` |
| P04 | a builtin not on the allow-list is refused in a loader | existing: `reject/route_loader_unlisted_builtin.cap` |
| P05 | R3: a public handler reads a record, a field, an enum payload; returns a record, a nested record, an enum | existing: `reject/route_public_handler_reads_record.cap`, `route_public_handler_field.cap`, `route_public_handler_enum_payload.cap`, `route_public_handler_returns_record.cap`, `route_public_handler_returns_nested.cap`, `route_public_handler_returns_enum.cap`; `access_missing_behind_route.cap`; `public_sensitive_struct.cap` |
| P06 | labels: input into a public struct, by alias, by a callee's branch, as an enum payload; a public route serving a file, a list, shared state, an implicit flow; a public loader or policy deciding on labelled data | existing: `reject/label_*.cap` (24 files at `66ea208b`) |
| P07 | accepted counterparts: routes, public struct, public enum, public grant, a public loader reading constants | existing: `tests/accept/routes*.cap` (7 files) |
| P08 | assumption A2: no listener builtin and no `listen`, `accept` or `bind` in either runtime | existing: `tests/unit/no_listener_api.py` |
| P09 | the CWE-306 and CWE-862 attempts of the atlas | existing: `tests/cwe/atlas.py` |
| P10 | taint: untrusted text to a file, as trusted, through join, through a decoded byte, into HTML; wrong-context sinks | existing: `reject/file_write_tainted.cap`, `tainted_as_trusted.cap`, `tainted_join_laundering.cap`, `taint_char_trusted.cap`, `tainted_into_html.cap`, `csv_to_html_sink.cap`, `html_to_csv_sink.cap`, `html_to_generic_file.cap`, and the other `html_*`, `csv_*` files |
| M16 | a window as an entry point (D4): input that fails the session policy reaches no critical effect | missing: not implemented (F06b) |
| M17 | `args()` as untrusted input (D3) | **existing at `66ea208b`:** `tests/reject/paths_p01_args_read.cap`, `paths_p02_args_write.cap` (an argument is `Tainted`, never a path); the `.err` snapshots of `tests/reject/net_address_*.cap` pin `expected List<string>, found List<Tainted>` (Q3, RG-2) |
| M18 | a write of labelled data to a sink below its level | missing: no levels and no sink check exist (F06d) |
| M19 | a denied effect leaves the state and the trace unchanged, compared by snapshot | missing as a systematic matrix |
| M20 | an effect instruction presented to I05-S is rejected before emission, for every effect class | missing as a systematic matrix (D03 covers the path) |

Of these vectors, `ref` (N01–N06 and its earlier checks) and P08 were run for this package
(§12). The others need a built compiler and are run by CI.

## 10. Proof relation

The HOL kernel in Capstan is the proof of record (RFC Amendment 2). I05 must satisfy:

1. **Empty effect set (I05-S).** Every execution of a direct-profile image performs exactly the
   system calls of the fixed platform prologue (§4.2) followed, if the prologue passes control to
   the program, by those of the result emitter; the program's own effect set is empty. This is a
   property of the image, checked with I06's validator and proved with I07. The prologue's bytes
   are the pinned ones (I06 §3.1) [G1-C4, David, 23 December 2026].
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
   that succeeded. There is no exception for ordinary programs: `trust()` is removed, and
   `unmark()` is refused in them and is to be removed. The compiler's own exact program is outside
   this property (§4.5) [G1-C14, David, 27 December 2026].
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
| F01 | "distinguish policy `Grant<P>` from host resource capability and memory handle"; X06: "distinct identity namespaces" | distinct by static type and by tag only. In the native backend a grant and a host handle are both ordinary collected objects (`native.cap` 4707–4709; `rt.cap` 3026–3043), told apart by the checker's types, the grant's policy id and the handle's kind. There is no separate table and no generation on either | §4.1 freezes the rules, not a representation. Decided (Q1): static type and tag suffice for v0.1.0 |
| F02 | "revocation invalidates descendants (proposed)" | implemented for `Directory` (`rt_dir_live`) and for network connections (`rt_net_check`), and tested for `Directory`. Not established here for shared memory or the display | §4.1 rule 6 states it for those two kinds; M07 |
| F03 | "no integer-to-capability conversion"; "integer workspace descriptors are compatibility/TCB boundaries" | at the first grounding, `workspace_open` returned `int`, and `workspace_read_file` and `workspace_close` accepted any `int` as the root. **At `66ea208b`** the three names are refused as removed (`checker.cap` 5179–5192, CWE-22), and neither runtime implements them | Decided (Q2): retired in favour of `Directory`. **Met**; M08 exists as a rejection (RG-2) |
| F04 | X07: "ordinary source effects must not write terminal transport" | true of I05-S because it has no effects. Nothing in the general backends reserves a descriptor. [Re-grounded 23 December 2026: `write_file` and `workspace_close` are removed; a file is opened beneath a `Directory` with `RESOLVE_BENEATH` and `RESOLVE_NO_MAGICLINKS` (`rt.cap` 3412–3422), so a `/proc/self/fd` path is not followed; still, no descriptor is reserved by rule.] Those backends report by exit status, not by the record, so nothing conflicts today | §4.2 freezes the rule for any future profile that has both; M09; G2 task |
| F05 | "no implicit ambient authority or unregistered syscall" in assured profiles | at the first grounding, I05-L had ambient file access (`read_file`, `write_file` and its typed variants) beside `Directory` capabilities. **At `66ea208b`** those builtins are removed (`checker.cap` 5179–5192); `secret_env` is callable only in `main` or a test (SPEC line 994) | outside I05-S; stated in §8. Resolved in the code (RG-3) |
| F06a | #880 R1: "every entry-point form the language adds must name a policy or say public"; "the build's assurance report lists every public entry point" | routes only. No assurance-report listing of public entry points was found | §4.5; G2 task |
| F06b | #880 D4: windows are entry points with a session policy | not implemented: "until then R2 does not cover a GUI" (`checker.cap` 15066) | M16; recorded, outside v0.1.0 |
| F06c | #880 R2: "the list is a table in the checker" of critical effects (`write_file`, `run`, `sql_query`, storage writes) | an **allow-list** of what is safe (§3.5), so everything else, including every host operation and `exit`, is critical. Also covers changes to constants. Stricter than the design | §3.5 freezes the allow-list |
| F06d | #880 D1: every input is classified at the project's level; labels only rise; writing labelled data to a lower sink is refused; `declassify` | two label bits, request and other (§3.4). No levels, no sink check, no `declassify`; request echo is allowed (SPEC: David's decision of 7 December). The analysis runs only when the program has a public type or route | §3.4 and §4.5 state what is enforced; the level scheme is CLASSIFICATION-RFC work and a later I05 version (decided, Q7: I05 names no levels); M18 |
| F06e | #880 D3 and §5 item 6: `args()` returns `List<Tainted>` | at the first grounding, `args()` returned `List<string>`. **At `66ea208b`** it returns `List<Tainted>` (`checker.cap` 5733–5744; SPEC line 966) and is a label source (line 15669) | Decided (Q3): `args()` returns tainted text. **Met**; M17 exists (RG-2) |
| F06f | #880 R3: `public struct` | as designed, and `public enum` as well (`parser.cap` 1076–1081); access blocks for sensitive structs in a program with routes (CWE-863, `checker.cap` 16386–16520) go beyond the note | §4.5; §6.1 |
| F07 | "define low-equivalence on public inputs, authority and declared observable trace" | not defined anywhere. The label analysis excludes termination and is function-granular for implicit flows | deferred by D-G1-4 (§4.4). No definition is proposed here |
| F08a | SPEC "Memory and limits": "secrets are kept in their own memory and zeroed when collected" | true of the C runtime (a secret allocation kind). The native runtime has no secret kind (`rt.cap` 527–529); it zeroes every freed block instead | W1 is met by both, by different means; the SPEC sentence is not true of the native backend as worded. Docs lane |
| F08b | "track copies/spills" | no vector observes the native backend's working buffers of comparison or hashing after use | M12; G2 task |
| F08c | X08: wipe scopes "must include managed copies and spills" | neither backend wipes stack slots or registers after an operation on secret bytes | W3 is specified and unmet as far as this review found; M13. Decided (Q4): W3 is required, as a property, and is built into the new code generator |
| F08d | R06.04: "controlled exit wipe" | the native runtime ends the process without wiping the heap (`rt_exit`, `rt_main_status` and `rt_end`, `rt.cap` 406–431) | §4.3 leaves process exit out of scope. Decided (Q4): a controlled exit is out of scope |
| F09 | "equal-length content-independent comparison is scoped, not general constant time" | agrees (`rt_ct_eq`) | §4.3 |
| F10 | "scalar v0.1 admits no host effects" | the Capstan reference machines carry a literal byte-output instruction with a 1 MiB ceiling and an `output_limit` trap (`verification/ccam_core.cap` 401, 578, 592), and `tools/ccam_eval.cap` writes that output (lines 80–92). `docs/architecture/CCAM.md` does not describe it, and the direct profile rejects it | not part of I05-S. It is the one effect of the reference call machine, a literal with no data operand; decided (Q5): it is specified in a later I05 profile, and the direct profile keeps rejecting it |
| F11 | X06, from WP4 finding F12 | the compiler-arena model checks arena identity with a policy grant (`verification/ccam_heap.cap` 578–596), so a foreign memory reference is refused by the authorisation mechanism (CWE-639) | the meanings stay distinct; the model borrows one mechanism for the other. WP4 Q7 |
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

**Conditions of freezing I05.** Both had to be met in the code before the acknowledgements could
freeze this contract. Neither was met on `main` at `042a197b`. **Both are met on `main` at
`66ea208b`** (re-grounding section, Q2 and Q3):

1. `args()` returns tainted text (Q3): met.
2. The integer workspace descriptors are replaced by an opaque handle, or retired in favour of
   `Directory` (Q2): met, by retirement.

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
| Programme authority | David | D-G1-4 taken, 6 December 2026; Q1–Q8 decided, 9 December 2026; conditions Q2 and Q3 met at `66ea208b` (re-grounded 23 December 2026); G1-C4, G1-C5, G1-C8 and G1-C11 taken, 23 December 2026; acknowledgements and freeze pending |

No acknowledgement is recorded by this package. Its author prepared the contract and is not
recorded as acknowledging for any role. The separate producer and consumer sessions that were to
acknowledge no longer exist: David consolidated the work into one session on 9 December 2026. A
review by an agent that this session starts is not an acknowledgement (Q8). When the rows are acknowledged, the freeze is
recorded in `G1-DECISION-LEDGER.md` (X06 by §4.1, X07 by §4.2, X08 by §4.3, X11 by D-G1-4 and
§4.4) through the docs lane.

## Re-grounding for the G1 close (23 December 2026)

Prepared by a Claude sub-agent of the G1 close-out session. It changes no code, adds no test and
acknowledges nothing (Q8): it records what the code does now, so that David or an outside reviewer
he engages can acknowledge the contract against current evidence.

### Grounding commits

- First grounding: `main` `70d66f35` (6–9 December 2026); the conditions were last checked at
  `042a197b`.
- Re-grounding: `main` `66ea208b` (merge of #1204, trains 2 and 3). Every reference in §§1–11 was
  checked against it; stale line numbers and paths are corrected in place, and text whose meaning
  the code has moved is marked "[Re-grounded 23 December 2026: …]" with a pointer to a finding
  below.
- Integration train 4's ASLR/DEP stack, head `1a4204ec` (merge base with `main`: `66ea208b`),
  read where it touches I05: the direct-profile image (`bin/capstan` 252–264,
  `runtime/capstan_startup_x64.s`, `tools/ccam_startup.py`, `tests/unit/native_direct_elf.py`)
  and `lib/native/rt.cap` (lines after 277 move down by 249 when it merges).
- Run for this re-grounding: `python3 -I tests/unit/grant_reference.py` (59 self-checks passed)
  and `python3 -I tests/unit/no_listener_api.py` (passed; 133 builtins, neither runtime calls
  `listen`, `accept` or `bind`). Nothing that needs a built compiler was run; the vectors cited
  below are those `tests/run.sh` runs.

### Conditions Q2 and Q3

**Q3, `args()` returns tainted text: met at `66ea208b`.**

- Checker: the `args` handler returns `List<Tainted>` (`compiler/checker.cap` 5733–5744), with
  the comment citing SINK-TYPES-PATHS-V0.1 C13 and I05 Q3. `args` stays a label source
  (`lb_source`, 15669), and every `Tainted` value carries `LB_OTHER` (15711).
- Specification: `docs/SPEC.md` line 966 gives `args(max_count, max_bytes, max_total)` →
  `List<Tainted>`, "untrusted input for every caller"; the design is
  `docs/proposals/SINK-TYPES-PATHS-V0.1.md` C13 (line 342): no `args_trusted()`, no flag.
- Runtimes: `rt_args` (`lib/native/rt.cap` 2526) and `cap_args_bounded`
  (`runtime/capstan_rt.h` 1365) return the same byte strings as before. `Tainted` has the
  representation of `string` in both runtimes, so the change is in the type the checker gives,
  which is where taint is enforced; the bounds (CWE-789) are unchanged.
- Vectors: `tests/reject/paths_p01_args_read.cap` and `paths_p02_args_write.cap` (an argument is
  `Tainted`, never a path, CWE-22); the `.err` snapshots of `tests/reject/net_address_*.cap`
  record `expected List<string>, found List<Tainted>`, and `tests/snapshots.py` (run by
  `tests/run.sh` 1490–1493) fails if that message changes or disappears. The compiler itself reads
  its arguments as `List<Tainted>` (`compiler/main.cap` 169), so the self-build exercises the rule.
- Limit of the claim: outside `--release`, `trust()` still turns `Tainted` into `string` with an
  `AUDIT` warning (`checker.cap` 5926–5940), for an argument as for any input; under `--release`
  it is an error. That is the state §4.5 and §10 item 6 already record. [At the candidate, train 6,
  `trust()` is an error in every build: RG-14.]

**Q2, integer workspace descriptors retired in favour of `Directory`: met at `66ea208b`.**

- Checker: `workspace_open`, `workspace_read_file` and `workspace_close`, with `read_file`, the
  string-taking file writers and the string form of `host_directory`, are refused as removed
  (`compiler/checker.cap` 5179–5192, CWE-22), naming the replacement: `host_arg_directory`,
  `host_arg_parent`, `host_start_directory` or `host_temp_directory` in `main`, and `host_close` on
  a `Directory`. The names stay reserved (line 4870) for one release.
- Runtimes: neither implements them. `runtime/capstan_rt.h` and `lib/native/rt.cap` have no
  workspace builtin; what remains is the path-component validator `cap_workspace_components_ok`
  (`capstan_rt.h` 1570), which the `Directory` operations use, and a stale comment
  (`rt.cap` 4189).
- Specification: `docs/SPEC.md` line 967 lists them as removed; `tests/cwe/catalogue.csv` 375–376
  ("No descriptor is a number").
- Vectors: `tests/reject/paths_p16_descriptor_number.cap` tries descriptors 0–63 through
  `workspace_read_file` and is refused; `tests/diagnostics/workspace_open_rejects_excess_arguments.cap`,
  `workspace_read_file_…` and `workspace_close_…` pin each refusal, with their snapshots. The
  replacement's attenuation, revocation and rights are N12–N14.

Both conditions are therefore shown met, and the Status line no longer lists them.

### Findings

| ID | The contract said | The code does (file:line at `66ea208b` unless marked) | Proposed disposition |
| --- | --- | --- | --- |
| RG-1 | §4.2: in I05-S "the only system calls in a direct-profile image are the emitter's `write` on descriptor 3 and `exit`"; item 4: I05-S writes nothing to standard output or error; §5.2 item 8; §10 item 1 | True on `main`. **Train 4** gives every `--direct` image the ASLR/DEP start-up check as its entry point (`bin/capstan` 252–264; `tools/ccam_startup.py`; `tests/unit/native_direct_elf.py`, `startup_entry_is_the_check`). Before the program it calls `personality`, `openat` and `read` on `/proc/sys/kernel/randomize_va_space` and `/proc/self/maps`, and `close`; on refusal it writes to standard error and calls `exit_group` with status 104, with no record (`runtime/capstan_startup_x64.s` 315–503). It never writes descriptor 3; if descriptor 3 is closed at entry, an `openat` may be given 3 and closes it again before the program runs | **Contract change for David to accept**, before the freeze if train 4 merges first. Proposed: the start-up check is a fixed, read-only platform prologue outside the program's effect set; I05-S's program effect set stays empty; §4.2 item 4 and §5.2 item 8 exempt the prologue's refusal message and status 104, which is a `NoResult` for I03. I03's and I06's owners need to accept the same. Not changed in the text. **Disposed of by G1-C4** (David, 23 December 2026): the prologue is outside the program's effect set; I05-S's effect set stays empty; status 104 is a start-up refusal with no record (§4.2, §5.2 item 8, §8, §10 item 1; I03 §4.2; I06 §3.1) |
| RG-2 | §13: conditions Q2 and Q3 not met | Met (section above) | **Corrected in text**: Status, §4.5, §8, F03, F06e, M08, M17 and §13 |
| RG-3 | §3.5: the S2 file-contents rule is not on `main`; §8 and F05: ambient file access through `read_file` and the file writers | S2 is on `main` since #1117: the generic writers take fixed text only (CWE-434), every other format has its typed writer (`checker.cap` 5349–5389). `read_file` and the string-taking writers are removed (5179–5192); every file operation is beneath a `Directory` (`openat2` with `RESOLVE_BENEATH` and `RESOLVE_NO_MAGICLINKS`, `rt.cap` 3412–3422). `secret_env` is callable only in `main` or a test (CWE-250, `checker.cap` 6026–6031) | **Corrected in text** (marked). F05 is resolved in the code. No change of meaning: S2 was already the contract's rule |
| RG-4 | §6.1: a closed list of compile-time codes for this interface | The effect rules at `66ea208b` also reject with CWE-22 (paths, and the removed file builtins), CWE-918 (network addresses) and CWE-434 (file formats) | **Contract change for David to accept:** add the three codes to the closed list of I05 v0.1.0. **Disposed of by G1-C11** (David, 23 December 2026): added (§6.1) |
| RG-5 | §3.2: host kinds 1–12; §4.1: host capabilities as one namespace | Kinds 13 `StandardOutput`, 14 `NetAddress` and 15 `Environment` added (`rt.cap` 3155–3156, 4975). `NetAddress` is a value with the host types' rules that holds no resource and grants nothing (SPEC line 56); the authority is the `TcpAuthority` or `UdpAuthority` made from it (SPEC line 603) | **Corrected in text** (marked). **Contract change for David to accept:** one sentence in §4.1 saying that `NetAddress` shares the host types' rules but is not an authority. Q1 (no representation frozen) is unaffected. **Disposed of by G1-C11** (David, 23 December 2026): kinds 13–15 are v0.1.0's (§3.2), and `NetAddress` is data, not an authority: no value of it grants a connection (§4.1 rule 8) |
| RG-6 | §3.4: twelve label sources; §3.5: the E0 and E1 lists; §4.5: a route's loader and policy run before the decision | `lb_source` (15668–15671) lists eleven: `read_file` and `workspace_read_file` gone with those builtins, `env_get` added. E0 (`rt_effect_builtin`, 14970–14983) loses `read_file` and gains pure constructors and readers: `to_text`, `validate_name`, `validate_range`, `path_join`, `path_text`, `path_name`, `path_parent`, `escape_json`, `c_ident`, `c_digits`, `c_string`, and the `Bytes` makers and readers. E1 (`pe_builtin`, 15075–15081) gains the `ByteBuffer` mutators. Every policy, not only a route's, is held to the before-decision rule (`check_policy_effects`, 15043–15061), and every policy must be shown able to refuse (#1001; 12797–12832). `pe_builtin`'s comment (15071–15073) still mentions `read_file` | **Contract change for David to accept:** §1 makes a change to an effect's classification a new version, so the updated lists should be accepted as those of v0.1.0 before it freezes. The policy rules are strengthenings. The stale comment is for the language lane. **Disposed of by G1-C11** (David, 23 December 2026): the updated label sources and E0/E1 lists are v0.1.0's (§3.4, §3.5) |
| RG-7 | §4.5 and §10 item 6: `trust()` is an error under `--release` and is to be removed | As stated (`checker.cap` 5926–5940). `docs/architecture/CCAM-V02-MANAGED.md` line 311 says that `trust()` "is deleted from the language", which the checker does not bear out | None for this contract. The managed-profile document needs correcting; that is for the docs lane |
| RG-8 | F10 and Q5: the reference machine's byte output is for a later I05 profile; §4.1 and §4.3 rest on the checker and the runtimes | CCAM v0.2-M, normative since 13 December, now has at the machine level a capability manifest whose capabilities cannot be created, stored outside declared capability fields, or converted (`CCAM-V02-MANAGED.md` §8, lines 448–478); grants as records with `grant_of` (`verification/ccam_m_g2_roles_tests.cap` 88–662); an independent label checker (`verification/ccam_m_labels.cap`); and secret confinement and wiping (`ccam_m_label_tests.cap` 260, 276, 300; `ccam_m_heap_tests.cap` 74 and 194). Its `arg(i, max)` returns `bytes tainted?`, as Q3 requires. The direct profile still rejects the output instruction (`ccam_direct_elf.cap` 262–263) | **Deferral**, as Q5 decided: a later I05 profile can adopt v0.2-M §8. Recorded as supporting evidence for X06 and X08. M-LABEL-01 and M-SECRET-01 are properties of single traces, not noninterference (D-G1-4, §4.4) |
| RG-9 | §2: a program stops with status 101 before an effect that fails a check | An exit status outside 0..255 now stops with status 101, CWE-681 (#1134; `rt.cap` 406–414), before the `exit` effect, and v0.2-M traps it as `exit_status` | None: consistent with §2 |
| RG-10 | F08c: neither backend wipes stack slots or registers after an operation on secret bytes | Still so for `Secret` operations. The C runtime now clears SipHash's frame and registers after each hash (`cap_siphash_clear`, `runtime/capstan_rt.h` 741–856), and `tests/unit/test_runtime.c` 50–266 checks that no key or state word survives in the stack or the registers. SipHash's key is the map hash key, not a `Secret` | None: partial evidence for W3 on one C-runtime primitive. F08c and M13 stand |
| RG-11 | F04: `write_file` could name an inherited descriptor and `workspace_close` any number | Both removed. The decision 8 launcher (#1117, `bin/capstan-launch`) passes preopened directories as inherited descriptors, checked once against `CAPSTAN_PREOPENS`, bound to the PID and an argv digest; no descriptor number is visible to a program | **Corrected in text** (F04 marked). The rule of §4.2 for a future profile with both effects and the record stands; M09 is still missing |

### Vectors

Existing at `66ea208b` (paths in §9): N01–N14; **M08**, now as a rejection, and **M17**
(RG-2); D01–D03; W01–W04; P01–P10. Also relevant, not I05 vectors by ID: the v0.2-M role, label,
secret and heap vectors of RG-8, and `tests/seachest/zeroise/check.py`, which reads the native
process's memory and requires freed caller buffers to be absent.

Missing (G2 tasks): M01–M07; M09 and M10; M11 (partly covered by the zeroise check, which looks
at Seachest's buffers rather than a `Secret`); M12; M13 (W3; no backend meets it, Q4); M14; M15;
M16 (not implemented, F06b); M18 (no levels, Q7); M19; M20.

### Ready to freeze?

**Ready with conditions.** The two code conditions are met (Q2, Q3). No remaining code gap is
a condition of freezing: W3 is a decided requirement on the new code generator (Q4), and the
missing vectors are G2 tasks. The four contract changes, RG-1, RG-4, RG-5 and RG-6, were decided
by David on 23 December 2026 (G1-C4, G1-C11) and are in the text of v0.1.0, so no new version is
needed. Because §4.2, §5.2 item 8 and §10 item 1 now describe train 4's platform prologue, train 4
merged to `main` is a condition of freezing I05, as for I03 and I06 (G1-C4). With it, and the §13
rows acknowledged by David or an outside reviewer he engages, I05 can be acknowledged as frozen at
v0.1.0 (`G1-DECISION-RECORD.md` §6). [27 December 2026: train 4 is merged. Train 6 then changed what
the checker enforces; David chose train 6 as the candidate and decided findings RG-12 to RG-14
(G1-C14), and the text above carries that decision.]

### Ledger items

I05 resolves, subject to acknowledgement (the ledger itself is not edited here):

- **X06** (separate namespaces): §4.1. Evidence: N01–N06 (independent reference, run here), N07–N11
  (grant binding, storage, issuers), N12–N14 (attenuation, revocation, rights), M08 (no descriptor
  is a number), and RG-8's machine-level vectors. The ledger's "retirement" is answered by F13 and
  Q1: host handles have no generation, and a closed handle stays closed. Missing: M01–M07.
- **X07** (private result descriptor): §4.2. Evidence: D01–D03. Missing: M09 and M10. RG-1 is
  decided (G1-C4). The open part, the launcher's descriptors against the record's descriptor 3
  (I03 §14, R4), is a G2 obligation that blocks the G2 gate [G1-C5, G1-C8, David, 23 December
  2026].
- **X08** (wipe scope): §4.3. Evidence: W01–W04, RG-8's wiping vectors, the zeroise check, and
  I04's R13 and R14. Missing: M11–M15. W3 is specified and met by no backend (Q4).
- **X11** (noninterference): deferred by D-G1-4 and §4.4. No noninterference claim is made, and
  none of the evidence above is offered as one: the labels, `secret_eq` and the v0.2-M label and
  secret properties concern single executions.

It contributes to, without closing: **X09** (the checked-program precondition, §5.1 item 1;
closure is I01's) and **X10** (input, output and effect bounds kept apart from steps, memory and
wall time, §7; closure needs I03 and I04). The open parts of both are G2 obligations, each
blocking the G2 gate [G1-C8, David, 23 December 2026].

### Decisions of 23 December 2026

David took decisions G1-C1 to G1-C11 as recommended (`G1-DECISION-RECORD.md` §§3–4). For this
contract:

| Decision | Findings disposed of | Where applied |
| --- | --- | --- |
| G1-C4 (the start-up check is a fixed platform prologue outside the program's effect set; status 104 a start-up refusal with no record) | RG-1 | §4.2; §5.2 item 8; §8; §10 item 1 |
| G1-C5 (the launcher's descriptors against the record's descriptor 3 go to G2 with X07) | the X07 part of the ledger items | §4.2; ledger items |
| G1-C8 (open ledger parts are G2 obligations, each blocking the G2 gate) | the X07, X09 and X10 parts of the ledger items | §4.2; ledger items |
| G1-C11 (the updated lists are v0.1.0's; `NetAddress` is data, not an authority) | RG-4; RG-5; RG-6 | §3.2; §3.4; §3.5; §4.1 rule 8; §6.1 |

RG-2, RG-3 and RG-7 to RG-11 keep the dispositions given above. I05's compile-time rules and
I01's exit-status rule (G1-C3) are separate: CWE-681 is not added to §6.1's list, which is that of
the effect rules.

### After trains 4, 5 and 6 (27 December 2026)

Prepared by Claude (G1/G2 readiness session); the dispositions are David's (G1-C14, 27 December
2026). Trains 5 (`9a23d5b3`) and 6 (`fa12dbf5`) merged after
the re-grounding above. The label sources (§3.4), class E1, the reading methods, the host kinds and
the runtime (`lib/native/rt.cap`) are the same at `8625c498` as at train 4. Train 6 (untrusted text,
#1370) changed three things that this contract states. I05-S is untouched by all three: its effect
set is still empty, and its emitter is byte for byte the same.

| ID | The contract says | `main` at `8625c498` does | Proposed disposition |
| --- | --- | --- | --- |
| RG-12 | §3.5 lists the E0 builtins; §1 makes a change of classification a new version | `unmark(n)`, new in train 6, is in class E0 (`rt_effect_builtin`, `compiler/checker.cap` from line 15719). It turns a `Tainted int` or `Tainted bool` into a plain one, only when the program is exactly the compiler's own pinned files, and every site is reported in the audit. The source has none (`tests/unmark_ceiling.txt` is 0). `build_source_pins()`, also new, is on no list, so it is E2 by the allow-list rule | **Decided (G1-C14):** §3.5 records `unmark` as the candidate has it; §4.5 bars its use; it is to be removed from the language after the concurrency train, by a change that needs David's yes to merge. The removal takes one name off E0 and gives nothing new, and is recorded as an I05 correction then |
| RG-13 | §4.5 "Untrusted input (D3)"; §10 item 6: "no operation turns `Tainted` into a trusted or contextual type except a registered validator or escaper that succeeded" | Numbers and Booleans computed from input are labelled as well (`Tainted int`, `Tainted bool`). Where control repeats, a literal that the sink's encoder would have changed is refused under a choice that input made (CWE-20; `docs/SPEC.md`, "Text that input chooses"). The rule is tested, not proved. The compiler's own exact program is exempt from both (decision 16), without any call of `unmark()` | **Decided (G1-C14):** both rules are in §4.5, and `unmark()` is no exception in §10 item 6. The compiler's exemption is older than this decision; §4.5 and §10 item 6 now state it, because the contract did not |
| RG-14 | §8 and §10 item 6: `trust()` is an error under `--release` and is to be removed; RG-7 | Removed from the language: any use is an error (CWE-20) in every build (`compiler/checker.cap` line 6149) | **Done (G1-C14):** the sentences about `trust()` say "removed". RG-7's correction to `CCAM-V02-MANAGED.md` is no longer needed |
