# G1 WP4: interface I04, memory and resources, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, re-grounded for the G1 close on 23 December 2026, awaiting
  acknowledgement by David or an outside reviewer he engages; under the G1 action plan
  (`G1-ACTION-PLAN.md`). The re-grounding, with its findings, is the section "Re-grounding for
  the G1 close (23 December 2026)" near the end; decisions recorded 9 December 2026. David's decisions on every question this
  contract raised are written in (§13; the record is `G1-OPEN-DECISIONS-PROPOSED.md`). It becomes
  frozen when the acknowledgements in §13 are recorded, by David or an outside reviewer he
  engages; until then nothing here is normative. It depends on WP2 (I01, `G1-WP2-I01-CONTRACT.md`) for the source rules of X05 and on
  WP3 (I03, `G1-WP3-I03-CONTRACT.md`, branch `lane/native/g1-wp3-i03`) for how an outcome is
  reported.
- **Author:** Claude (review session, native-programme sub-agent).
- **Interface:** I04, runtime objects, references, roots, allocation and their resource limits
  (`INTERFACE-CONTROL.md`; `docs/architecture/CCAM-MEMORY-EXTENSION.md` §§1–10;
  `docs/architecture/NATIVE-CAPSTAN-GC.md` §§3–7;
  `docs/architecture/C-FREE-MEMORY-INTEGRATION-REVIEW.md` §1). It replaces the candidate
  `G1-B04-MEMORY-CONTRACT.md`.
- **Producers:** Runtime (the memory manager of each profile), CCAM (the machine semantics).
  **Consumers:** Native (the backend that lowers to it), Formal (the proof of record).
- **Grounding:** every value below was first read from the code at `main` commit `70d66f35`
  (6–9 December 2026), and re-read on 23 December 2026 at `main` `66ea208b`, with integration
  train 4's ASLR/DEP stack at `1a4204ec` where it changes the subject. File and line references
  below are those of `66ea208b` unless marked otherwise. Where the candidate and the code
  disagree, §11 records it as a numbered finding; where the code changed after the first
  grounding in a way that touches the contract's meaning, the re-grounding section records it as
  a numbered finding (RG-n) instead of changing the text. Nothing was chosen silently. This
  package changes no code and adds no test (§12 says why).

## 1. Version and identity

This contract is **I04 v0.1.0**. It has three profiles and one extension, each named in every
artifact that uses it. There is no default profile and no fallback from one to another.

| Name | What it is | Reference today |
| --- | --- | --- |
| **I04-A v0.1.0** | process-lifetime typed arena for the compiler's own data: records, fixed-capacity arrays, byte strings; nothing is freed before the process ends | `verification/ccam_heap.cap` |
| **I04-R v0.1.0** | frame-exclusive scratch regions: fixed-capacity byte regions with typed scalar views, reset and close | `verification/ccam_memory_reservation.cap`, `ccam_memory_region_model.cap`, `ccam_memory_store_model.cap`, `ccam_memory_unwind_model.cap`, `ccam_memory_flow_validator.cap` |
| **I04-G v0.1.0** | precise, non-moving, stop-the-world, single-threaded collecting heap, generational or not [G1-C9, David, 23 December 2026] | logical models: `verification/gc_model.cap`, `gc_handle_model.cap`; second reference: the CCAM v0.2-M evaluator `verification/ccam_m_eval.cap`, with its heap envelope [G1-C10, David, 23 December 2026]; implementation: `lib/native/rt.cap` with the maps and the write barrier emitted by `compiler/native.cap` |
| **I04-PA v0.1.0** | extension: physical allocation failure, distinguished from logical quota (decision D-G1-3, §4.5) | §4.5 |

A change to any state field, trap name, check order, ceiling or zeroing rule is a new version of
the profile it belongs to.

Outside I04 v0.1.0:

- **Scalar CCAM v0.1 has no memory operations.** I02 v0.1.0 rejects every extension opcode and
  type tag as `unknown_op` or `unknown_type_tag` (`G1-WP1-I02-CONTRACT.md` §5, step 5), and the
  checked-source lowering rejects every aggregate (`verification/ccam_lowering.cap` line 197,
  `unsupported_source_type`). A program that needs I04-R or I04-G declares the profile in a
  versioned envelope; the version is never inferred from an unfamiliar opcode
  (`CCAM-MEMORY-EXTENSION.md` §1). That envelope does not exist yet (finding F07).
- The C collector `runtime/capstan_gc.h` (conservative, with stack scanning). It is the
  compatibility backend and is cited below only where the native runtime mirrors its statuses.
- Concurrency, finalisers, weak references, moving collection, interior references and
  user-visible free (`NATIVE-CAPSTAN-GC.md` §5). Generational collection is not outside: it is
  admitted within I04-G under the conditions of §5.1 item 4 and §8 [G1-C9, David, 23 December
  2026].

## 2. Inputs and outputs

- **Input:** one memory operation of one profile, its operands, the profile's state and its
  configured limits (§7). In I04-R the caller is identified by its frame, a positive integer.
- **Output:** exactly one of the following:
  - `Ok(state', value)`: the new state and, for a load or a reservation, the value or view;
  - `Trap(name)`: one name from the profile's closed list in §6, with the state unchanged
    except as §5.2 says;
  - `Stop(status)`: the profile's integrity check failed and the process ends (§6.4);
  - in I04-PA only, `PhysicalFailure` (§4.5).
- **Isolation:** no output carries a native address. A reference is never convertible to or from
  an integer, and never comparable as one (`CCAM-MEMORY-EXTENSION.md` §3; `ccam_heap.cap` lines
  34–35, where the identity and reference types are `opaque`).

## 3. State schema

### 3.1 I04-R: scratch regions

All integers are signed 64-bit. Field names are those of `ccam_memory_store_model.cap`.

| Object | Fields | Lines |
| --- | --- | --- |
| Manager | `regions` (the table), `next_identity` (≥ 1), `live_regions`, `live_capacity`, `max_regions`, `max_capacity` | 22–29 |
| Region | `open`, `identity` (≥ 1, never reused), `generation` (≥ 1 while open, 0 when closed), `owner_frame` (≥ 1), `capacity`, `used`, `bytes` (each 0..255, length = `capacity` while open) | 12–20 |
| View | `identity`, `generation`, `owner_frame`, `offset`, `count`, `element_size`, `alignment` | 38–46 |

Layouts form a closed table (`ccam_memory_reservation.cap` lines 35–39):

| Layout | Size | Alignment | Encoding |
| --- | ---: | ---: | --- |
| `i64` | 8 | 8 | two's complement, little-endian (`ccam_memory_store_model.cap` lines 357–372, 390–411) |
| `bool` | 1 | 1 | exactly `0x00` or `0x01`; any other byte read is `scratch_corrupt_bool` (lines 336–339) |

The state invariant is `ccam_mem_manager_valid` (lines 96–137): the ledger equals the sum over
open regions, identities are unique and below `next_identity`, `0 ≤ used ≤ capacity`, and a closed
region has generation 0, capacity 0, used 0 and only zero bytes. Every operation checks it first
and returns `invalid_memory_manager` without change if it fails.

### 3.2 I04-A: compiler arena

Heap (`ccam_heap.cap` lines 64–75): `objects`, an opaque `identity`, `max_bytes`, `max_objects`,
`bytes_used`, `max_work`, `work_used`, `max_temporary_bytes`, `temporary_peak_bytes`, `next_id`.
A reference is the pair (arena identity, object id), opaque outside the module (line 35). Object
ids start at 1 and are never reused; id 0 is the invalid sentinel (lines 588–591). Object kinds:
record 1, array 2, bytes 3, optional 4, map 5, tainted bytes 6, log 7 (lines 14–19, 236, 326).
Logical charges: record header 16 bytes, array header 24, bytes header 8, slot 16 (lines 23–26).

### 3.3 I04-G: collecting heap

I04-G v0.1.0 is stated as properties: root completeness, no false reclamation and zeroing
(§4.4 item 4; §5.2 items 5 and 6; §10 item 8). It requires no representation of a reference
(decision Q6, §13). The handle model below is a reference model, and the address-based native
runtime is the implementation that must have the properties. The CCAM v0.2-M reference evaluator
(`verification/ccam_m_eval.cap`, lines 410–445: the heap envelope, and collection that is
unobservable and wipes what it frees) is a second reference for I04-G, for the envelope of §4.5
and the zeroing of §4.4 [G1-C10, David, 23 December 2026].

The reference model's state is that of `gc_handle_model.cap` (lines 24–49): a heap with a positive
`heap_token`, a table of immutable layouts (`descriptor_id`, `field_count`, reference offsets and
their target descriptors), and a dense table of slots (`slot_id`, `generation` ≥ 1, `allocated`,
`retired`, `descriptor_id`). A handle is (`heap_token`, `slot_id`, `generation`). Allocation kinds
are traced 1, atomic 2 and secret 3 (`gc_model.cap` lines 13–15).

The current native runtime does not use the model's representation (finding F08). In the
current runtime a block is `[descriptor | three header bits][size][payload]` (bit 0 the mark,
bit 1 remembered by the write barrier, bit 2 the saved mark of `CAPSTAN_GC_GEN_VERIFY`), a
reference is the payload's address, and the layout kinds are atomic 1, reference array 2 and
fixed 3 (`rt.cap` lines 464–478 and 527–529; the header bits came with generational collection,
finding RG-1). This describes the implementation at the grounding commit. It is not a requirement
of I04-G v0.1.0, and it may change with the code generator without a new version of the profile,
provided the properties hold.

## 4. Frozen values

### 4.1 Profile separation

1. A, R and G are three state spaces. There is no conversion between an A reference, an R region
   or view, and a G handle, in either direction, implicit or explicit.
2. They share no identity namespace. An identity of one profile presented to another is rejected
   by type before execution; it is never looked up.
3. No theorem, test or review of one profile is evidence for another. In particular the
   arithmetic of `ccam_memory_reservation.cap` is shared code, but each profile states its own
   containment claim.
4. One artifact may use more than one profile only if each is declared, and each keeps its own
   ledger (§7). Budgets are not exchangeable between profiles, nor with fuel, source admission or
   wall time (X10, `G1-WP3-I03-CONTRACT.md` §5.3).
5. Native addresses are not source-visible in any profile.

Grounding: the profiles are three disjoint sets of files with disjoint types (§1);
`C-FREE-MEMORY-INTEGRATION-REVIEW.md` §1 states the rule for A and R; the A reference is opaque
and bound to its arena (`ccam_heap.cap` lines 578–600; `tests/run.sh` lines 1424–1473).

### 4.2 Fault order

For one dispatched memory instruction of I04-R the order is frozen as follows. The first failing
step decides the outcome.

| Step | Check | Outcome | Implemented today |
| ---: | --- | --- | --- |
| 0 | structural admission of the whole program, before any execution | validation error, never a trap | lifecycle only: `ccam_memory_flow_validator.cap` (F07) |
| 1 | fuel, before dispatch; the instruction then costs exactly one step, including when it traps | `step_limit_exceeded` | no (F02) |
| 2 | operands read left to right: register index, then initialised | `invalid_register`, `uninitialised_register` | no (F02) |
| 3 | the state invariant of §3.1 | `invalid_memory_manager` | lines 272, 241, 434, 459 |
| 4 | identity known, and for a view its generation equal to the region's | `stale_region_capability` | lines 273–278 |
| 5 | region open | `region_closed` | line 279 |
| 6 | caller is the owner frame, and the view's owner is the region's | `wrong_region_owner` | lines 280–283 |
| 7 | layout in the closed table | `scratch_type_mismatch` | lines 284–287 |
| 8 | `0 ≤ index < count` | `scratch_range_error` | line 288 |
| 9 | checked offset arithmetic | `scratch_arithmetic_overflow` | lines 289–294 |
| 10 | the element lies inside the reserved prefix, the capacity and the storage; the offset is aligned | `scratch_range_error`; `scratch_type_mismatch` | lines 295–301 |
| 11 | the instruction's layout equals the view's | `scratch_type_mismatch` | lines 311, 332, 352, 386 |
| 12 | a `bool` load decodes to 0 or 1 | `scratch_corrupt_bool` | lines 336–339 |

Lines are those of `ccam_memory_store_model.cap`. Steps 3–10 are `ccam_mem_check`, used unchanged
by every load and store. So a capability fault (4–6) always precedes an index fault (8): this
settles the conflict between `CCAM-MEMORY-EXTENSION.md` §6.3 (index first) and §7 (capability
first) in favour of §7, as the candidate proposed and as the code does (finding F01).

Operations on a region and not a view use steps 3–6 and then their own:

| Operation | After step 6 | Lines |
| --- | --- | --- |
| reserve | region state valid (`invalid_region_state`); `count ≥ 0` and layout in the table (`invalid_layout_or_count`); `count × size` (`scratch_arithmetic_overflow`); aligned start and end (`scratch_arithmetic_overflow`); `end ≤ capacity` (`scratch_exhausted`) | `ccam_memory_reservation.cap` 32–62 |
| reset | generation + 1 representable (§4.3) | 444–447 |
| close | none | 458–486 |

Creation has no capability, and its order is (`ccam_memory_store_model.cap` lines 143–210):
invariant; request validity (`invalid_region_request`); table full (`region_limit_exceeded`);
checked aggregate addition (`scratch_arithmetic_overflow`); aggregate limit
(`region_limit_exceeded`); identity source exhausted (`scratch_arithmetic_overflow`); and only
then backing admission (§4.5). A deterministic quota fault therefore always precedes an admission
failure. `ccam_assurance_memory_tests.cap` lines 5–38 pins exactly this precedence over 5,491
combinations of budget, capacity and injection point.

For I04-A the allocation order is (`ccam_heap.cap` lines 604–630): layout validity; accounting
validity (`invalid_heap_accounting`); `object_limit`; `heap_limit`; `work_limit`;
`temporary_limit`; `object_id_limit`. For I04-G handle resolution the order is
(`gc_handle_model.cap` lines 147–192): heap valid; foreign heap; handle in range; stale
generation; unallocated; layout mismatch.

### 4.3 Generation and identity ceilings

The ceiling of every generation and identity counter is **2^63 − 1** (`CCAM_I64_MAX`,
`verification/ccam_core.cap` line 7; `GCH_MAX_GENERATION`, `gc_handle_model.cap` line 18). No
counter wraps and no identity is reused.

| Profile | Counter | At the ceiling | Lines |
| --- | --- | --- | --- |
| R | region generation | `reset` fails before any change: generation, cursor and bytes are as before. `close` and frame unwind still succeed, so cleanup is always possible | store model 444–447; region model 179–182 and test 275–284 |
| R | region identity (`next_identity`) | `create` fails before admission; no slot, capacity or identity is consumed | store model 179–185 |
| G (model) | slot generation | reclaiming a slot at the ceiling **retires** it for the life of the heap; allocation skips retired slots and reports no capacity when none is left | `gc_handle_model.cap` 368, 377–379, 403–409; tests 795–821 |
| A | object id (`next_id`) | allocation fails with `object_id_limit`; nothing is charged | `ccam_heap.cap` 626–628 |

A closed R region is not retired: its slot is reused by a later `create`, which takes a new
identity and generation 1 (lines 211–218). Reuse is safe because the identity, not the slot,
names the region.

The trap reported at an R ceiling is `scratch_arithmetic_overflow`, the name also used for
byte-offset overflow. I04-R v0.1.0 keeps that name; a name of its own for the ceiling is for a
later version (finding F04; decision Q3, §13).

### 4.4 Zeroing

1. **Creation.** Every byte of a new region is zero before the region is published
   (`ccam_memory_store_model.cap` lines 189–204).
2. **Reset.** `reset` sets **every byte of the full capacity** to zero, sets the cursor to 0 and
   advances the generation, in one transition (lines 448–451; test "reset zeroes backing storage
   and refreshes generation", line 632). So a view reserved after a reset reads `i64` 0 and
   `bool` false, which is canonical, and never a byte written before the reset.
3. **Close and unwind.** `close` zeroes the full capacity, including padding and the unused tail,
   before it releases the capacity from the ledger (lines 469–481; test at line 653). Frame unwind
   does the same for every region the frame owns, after a preflight that changes nothing if any
   region or the ledger is inconsistent (`ccam_memory_unwind_model.cap` lines 33–78).
4. **G.** A new block's payload is zero before its reference is returned (`rt.cap` line 714, in
   `rt_init_block`), and the payload of every block the collector frees is zeroed at the sweep
   (lines 1337–1345), whatever its kind. (Under the test-only `CAPSTAN_GC_VERIFY` a freed block
   is instead quarantined, never reused, and filled with a pattern: lines 1375–1400.)
5. **A.** Nothing is zeroed, because nothing is reused; a field or element is unreadable until it
   has been written (`uninitialised_field`, `uninitialised_element`).

The guarantee is about controlled execution and the declared backing. It says nothing about an
external kill, a core dump, swap or physical remanence. Wiping of secrets and their copies is
I05's (X08, WP5).

### 4.5 Physical allocation failure against logical quota (X04, decision D-G1-3)

David decided on 6 December 2026: distinguish physical allocation failure from logical quota, in
a versioned extension; deterministic quota stays separate. So:

**In the base profiles**, every resource outcome of I04-R and I04-A is a deterministic function
of the program, its input and the configured limits: `region_limit_exceeded` and
`scratch_exhausted` in R; `object_limit`, `heap_limit`, `work_limit`, `temporary_limit` and
`object_id_limit` in A.

**The heap limit in G is an envelope, stated by size and count** [G1-C10, David, 23 December 2026;
restated by G1-C15, David, 28 December 2026]. The configuration declares a heap limit `H` in bytes.
Just before an allocation let `L` be the total size of the live blocks, `B` how many live blocks
there are, and `s` the size of the block asked for. Each implementation states a function
`need(L, B, s)`. **An allocation with `need(L, B, s) ≤ H` must succeed.** Otherwise it may stop at
the heap limit (`heap_exhausted` in v0.2-M; status 101 with CWE-400 in the native runtime, §6.4),
and only an allocation may. So a program that stays within `need` at every allocation never fails
for memory, and running out is a defined stop at an allocation. Outside `need` the outcome is
deterministic for one implementation and one configuration, but it is not a portable function of the
program: it may depend on the collection policy, and the C and native builds may differ near the limit.

| Implementation | `need(L, B, s)` | Blocks are counted as |
| --- | --- | --- |
| CCAM v0.2-M (`docs/architecture/CCAM-V02-MANAGED.md` §7) | `L + s`, with `H` its heap guarantee `G` | its objects, by that section's sizes |
| native runtime, `H` = `CAPSTAN_MAX_HEAP` | `L + B × max(4088, s − 8) + s` | the runtime's own blocks: 16 bytes of header and the contents rounded up to 8, at least 24, with up to 16 spare bytes |

The count is needed because the native collector does not move objects: small live blocks can lie
between dead ones and leave no gap that is large enough. An earlier text promised success by size
alone. No runtime here keeps that near the limit: a program with 105 KB reachable stops under a limit
of 4 MB. `HEAP-GUARANTEE.md` has the argument for the native formula, which covers the generational
policy, the C runtime's formula (outside I04-G), and the test, `tests/gc/heap_guarantee.py`. The argument
is by hand; no proof is claimed.

Limits of the native statement: it is about the runtime's own blocks, and becomes one about CCAM's
objects only when the backend lowers those one to one; it does not cover actors' heaps, which are
outside v0.1.0; and if less than `CAPSTAN_MAX_HEAP` could be reserved, `H` is what was reserved and the
stop is status 102 (F06a, below). Stating this relation was a **G2 obligation** (G1-C10, G1-C8). Its
review is still owed, and until then no native program may be described as having a heap guarantee.

None of these outcomes ever reports a failure of the host to provide backing, and a host failure
is never reported under one of their names.

**The extension I04-PA v0.1.0** adds one outcome, `PhysicalFailure`, with these rules:

1. It means only that backing which the logical ledger had already admitted could not be
   obtained. It is decided after every deterministic check of §4.2 has passed.
2. It publishes nothing: no region, object, identity, generation or ledger change is visible
   after it (`ccam_memory_store_model.cap` lines 186–210; tests at lines 534 and 549).
3. It is not a quota outcome and carries no quota name. Two runs of one program under one budget
   may differ in it; they may not differ in any base outcome.
4. In a **reference evaluator** it arises only from an explicit admission oracle that is part of
   the declared machine configuration (the model's `fail_after_bytes`, lines 141, 152 and
   186–210, where −1 disables it). Under that oracle it is deterministic and is reported with the
   name `allocation_failed`. Without the oracle the name cannot occur.
5. In a **native execution** it is a platform failure, not a machine trap: it has no function,
   PC or step count of its own. Under I03 v0.1.0 the platform record kind is reserved (decision
   D-G1-2), so it has no record and the launcher reports `NoResult`
   (`G1-WP3-I03-CONTRACT.md` §4.3). It is never shown as a located trap.
6. A producer that cannot tell the two apart does not conform to I04-PA; it must not guess.

What exists today already separates them in the two runtimes, by process status:

| Cause | Native runtime (`lib/native/rt.cap`) | C runtime (`runtime/capstan_gc.h`) |
| --- | --- | --- |
| Logical heap limit reached | status **101**, `memory limit exceeded (raise it with CAPSTAN_MAX_HEAP) [CWE-400 prevented]` (lines 450–460, 907) | status 101, CWE-400 (lines 725, 753, 1444, 1491) |
| The host refuses memory | status **102**, `capstan: out of memory` (lines 270–273; `compiler/native.cap` lines 4118 and 4255) | status 102 (lines 227–229, 238–244, 733, 1450–1453) |

The host-handle API makes the same distinction in its error codes: `RESOURCE_EXHAUSTED` (−7) for
the kernel's `ENOMEM`, `ENOBUFS`, `EMFILE` and `ENFILE`, and `LIMIT_EXCEEDED` (−8) for a
program-declared budget (`rt.cap` lines 3008–3009 and 3093–3097).

Three places where today's native runtime blurs the line are findings F06a–F06c. The launcher
deadline is external and is not fuel (X04's last clause; `G1-WP3-I03-CONTRACT.md` §5.3).

**Decided for F06a (Q5; David, 9 December 2026).** When the address space refuses the configured
heap limit, a native runtime never reports the resulting shortage as the logical quota. If it
continues with a smaller reservation, it records that less than the limit was reserved, and
running out of that smaller heap stops with status 102 (`capstan: out of memory`), never with
status 101 and the CWE-400 "memory limit exceeded" message. Status 101 with CWE-400 is reported
only when the configured limit itself was reserved and reached. Pull request #1019
(`lane/runtime/hardening`, commit `fa55223d`) implements it, and it is on `main` since train
#1037 (`a75a3a2f`): the start-up reservation halves down to 1 MiB and records the shortfall
(`ND_HEAP_SHORT`, `compiler/native.cap` lines 4167–4232), and `rt_heap_exhausted` then stops
with status 102 (`rt.cap` lines 450–460).

### 4.6 A retained aggregate reference across a right-hand side (X05)

For an assignment `target = rhs` or `target op= rhs` whose target is `a[i]` or `a.f`:

1. the receiver `a` and the index `i` are evaluated once, before `rhs`, left to right;
2. for a compound assignment the old value is read then, with its own bounds check;
3. the receiver is **rooted** while `rhs` runs: at every safepoint reached during `rhs` it is
   published to the collector as a live reference, so a collection during `rhs` cannot free or
   move it;
4. after `rhs`, the location is **validated again** before the store: the index is checked
   against the receiver's length at that moment;
5. a field target keeps the receiver object, not the path that led to it: if `rhs` replaces
   `xs[0]`, `xs[0].f op= rhs` still writes the old object.

Rules 1 to 5 are the requirement, stated as properties of the execution. How the receiver is
held is not part of it. What the current emitter does (`nx_assign`, `compiler/native.cap` lines
3088–3182, at `66ea208b`): it pushes the receiver on the machine stack with
`tpush(g, true)` (lines 3125 and 3149), which marks that stack slot as a reference in the
safepoint record, and the index with `tpush(g, false)` (line 3151); it reads the old element with
a CWE-125 check (line 3155); and it runs `list_slot` again with a CWE-787 check after the
right-hand side (line 3169). The emitted code shape will change with the code generator, and the
compiler-correctness theorems 4 to 6 are re-proved once for the final shape; the rules above bind
whatever shape that is. The scalar subset has no aggregate, so the rule is vacuous
for I02 v0.1.0 and binds I04-G (and I04-A when it gains mutation through references).

## 5. Pre- and postconditions

### 5.1 Preconditions

1. The profile and its limits are fixed before the first operation and do not change.
2. The limits are within the profile's ceilings (§7); otherwise the manager is not created
   (`invalid_heap_limits`, `ccam_heap.cap` lines 141–157) or every operation reports
   `invalid_memory_manager` (`ccam_memory_store_model.cap` lines 97–102).
3. I04-R: the program passed the lifecycle validation of step 0. Every reachable normal return
   has closed its regions (`live_region_on_return`, `ccam_memory_flow_validator.cap` line 281);
   no call is made while a region or view is live (lines 270 and 275); no view is copied or
   escapes (lines 141 and 143); at a join the incoming states are equal (line 96). The dynamic
   checks of §4.2 stay mandatory whatever the validator proved.
4. I04-G: collection starts only at a safepoint for which the compiler has published every live
   reference (`NATIVE-CAPSTAN-GC.md` §3). Execution is single-threaded; there is no callback and
   no mutation from a signal handler. Under generational collection, a minor collection's roots
   are the published references together with the remembered set, and at the start of every
   minor collection invariant (I) of `docs/architecture/GENERATIONAL-GC.md` §2 holds: every old
   object that holds the address of a young object is remembered. The write barrier that
   maintains (I) is emitted by the compiler alone, on every store of a reference into the heap
   (`compiler/native.cap` lines 1040–1113). No source construct can omit it, perform it, or reach
   the remembered set, so no program can make (I) false [G1-C9, David, 23 December 2026].

### 5.2 Postconditions

1. **Atomic failure.** A trap changes no payload byte, destination, owner, cursor, generation,
   identity source or ledger entry. Under a machine (F02) the only change is the one charged step
   and the terminal state. Grounding: every failing path returns the manager it was given
   (`ccam_mem_error`, lines 73–80); `ccam_assurance_memory_tests.cap` lines 41–70 checks that a
   rejected write preserves every byte.
2. **Reservation.** On success `used' = end`, the view's offset is aligned, and padding is
   charged to the cursor; a zero-count view is valid and never indexable
   (`ccam_memory_reservation.cap` tests at lines 75–103; region model test at line 312).
3. **Close.** Releases exactly the region's original capacity from the ledger, once (store model
   lines 469–481; test at line 668). A second close is `region_closed`.
4. **Unwind.** Every frame exit (normal return, trap, limit termination) closes each region the
   frame owns exactly once and leaves every other frame's regions untouched; a second unwind of
   the same frame closes nothing (`ccam_memory_unwind_model.cap` tests at lines 86–165).
5. **Collection (G).** Every object reachable from the published roots stays allocated. Sweep
   starts only after the roots are validated and the mark work is complete; if validation fails
   or the work bound is reached, nothing is reclaimed (`gc_model.cap` lines 137–229; tests at
   lines 395–447).
6. **Roots (G).** The compiler publishes live references before a safepoint and reloads them
   after it; a reference held only in an unreported location across a safepoint is a compiler
   defect, detected in test mode by `CAPSTAN_GC_VERIFY` (`rt.cap` lines 925–934 and 1375–1386).

## 6. Failure priority and closed trap lists

### 6.1 I04-R

`stale_region_capability`, `region_closed`, `wrong_region_owner`, `scratch_type_mismatch`,
`scratch_range_error`, `scratch_arithmetic_overflow`, `scratch_exhausted`, `scratch_corrupt_bool`,
`region_limit_exceeded`, and in I04-PA `allocation_failed`. Their order is §4.2.

Three more names are returned by the reference model for inputs that a validated program cannot
supply: `invalid_memory_manager`, `invalid_region_request` and `invalid_region_state` /
`invalid_layout_or_count`. Under a machine they are admission failures of a direct API call, not
machine traps (the candidate's rule). Unwind has its own three: `invalid_frame_owner`,
`region_metadata_corrupt` and `region_accounting_corrupt`.

### 6.2 I04-A

Resource: `object_limit`, `heap_limit`, `work_limit`, `temporary_limit`, `object_id_limit`.
Access: `invalid_reference`, `object_type_mismatch`, `invalid_field_index`, `array_bounds`,
`byte_bounds`, `uninitialised_field`, `uninitialised_element`, and the layout and shape names of
`ccam_heap.cap`. A reference from another arena **is a trap of the memory profile** (decision
Q7, §13). Known difference: in the reference model today it produces no trap name and stops the
process with status 101 and CWE-639, through the authorisation mechanism (finding F12; vector
A04 pins today's behaviour; M19).

### 6.3 I04-G

Model statuses (`gc_handle_model.cap` lines 8–22): invalid heap 2, foreign heap 3, invalid handle
4, stale handle 5, unallocated 6, layout mismatch 7, no capacity 8, invalid descriptor 9, invalid
field 10, field kind mismatch 11. Collection (`gc_model.cap` lines 17–19): ok 1, invalid 2,
worklist full 3.

### 6.4 Process statuses of the native runtime

| Status | Meaning | Lines in `rt.cap` |
| ---: | --- | --- |
| 101 | a run-time check stopped the program, including the heap limit (CWE-400), stack overflow (CWE-674, `compiler/native.cap` lines 790–800), an exit status outside 0..255 (CWE-681, lines 406–414) and a failed integrity check inside the collector | 263–267, 450–460, 575–582 |
| 102 | the host refused memory | 270–273 |
| 103 | no secure randomness | 50 and 103–104; `compiler/native.cap` lines 1569 and 1818 |
| 104 | train 4 only (`1a4204ec`): the start-up check refused to run without ASLR and DEP; not on `main` at `66ea208b` (finding RG-5). It is not a memory outcome and changes no ledger. At the transport it is a start-up refusal with no record, reported by status alone (`G1-WP3-I03-CONTRACT.md` §4.2) [G1-C4, David, 23 December 2026] | train 4 `rt.cap` lines 275–307 and 519–522 |

Across interfaces the order is: I01 and I02 rejection (no execution); then, per instruction, fuel
before dispatch; then the I04 order of §4.2; then, at the end, I03's transport. A quota fault and
a physical failure never compete: the quota is decided first (§4.2, creation).

## 7. Bounded resource ledger

Each row is a separate accounting domain. None is derived from another, and none is a bound on
resident memory, allocator overhead, page rounding or fragmentation.

| Profile | Resource | Ceiling | Where |
| --- | --- | ---: | --- |
| R | open regions | 8 | `CCAM_MEM_MAX_REGIONS`, store model line 9 |
| R | aggregate logical capacity of open regions | 4,096 bytes | `CCAM_MEM_MAX_BYTES`, line 10 |
| R | region and view registers per function (validator) | 8 and 32 | `ccam_memory_flow_validator.cap` lines 23–24 |
| R | instructions per function (validator) | 4,096 | line 25 |
| R | generation, identity | 2^63 − 1 | §4.3 |
| R | work of reset, close and unwind | proportional to capacity, so at most 4,096 byte writes per region | lines 450, 472 |
| A | logical bytes | 64 MiB | `CCAM_HEAP_MAX_BYTES`, `ccam_heap.cap` line 27 |
| A | objects | 65,536 | line 28 |
| A | fields per record; array capacity | 4,096; 65,536 | lines 29–30 |
| A | work units | 134,217,728 | line 146 |
| A | temporary peak | 64 MiB | line 147 |
| A | tainted and log objects; map entries and key bytes | 4,096 bytes each; 4,096 each | lines 20–21, 327–328 |
| G (model) | layouts; slots; fields per layout | 4,096; 65,536; 4,096 | `gc_handle_model.cap` lines 15–17 |
| G (model) | mark worklist | the configured capacity; exhaustion fails closed | `gc_model.cap` lines 160, 187 |
| G (current native runtime) | heap limit | `CAPSTAN_MAX_HEAP`; default three quarters of physical memory, 16 GiB if unknown; never above 2^48 | `rt.cap` lines 350–391 |
| G (current native runtime) | start-up heap | 1 MiB | `RT_BOOT_HEAP`, line 572 |
| G (current native runtime) | reserve beyond the limit, for the limit's own message | 64 KiB | `NX_PANIC_RESERVE`, `compiler/native.cap` line 107 |
| G (current native runtime) | block-start bitmap; mark stack | heap/64 + 4 KiB; heap/2 + 4 KiB, reserved beside the heap and not charged to the limit | `compiler/native.cap` lines 4167–4200; `rt.cap` lines 650–654 |
| G (current native runtime) | first collection; smallest block | after 4 MiB allocated (thereafter set by the generational policy, at least 4 MiB); 24 bytes | `compiler/native.cap` lines 4242–4244; `rt.cap` lines 531–532 |

Rules: a charge is computed with checked arithmetic before the storage it pays for grows
(`ccam_heap.cap` lines 604–630; store model lines 165–178); metadata is never allocated from the
managed heap it describes (the native collector "allocates nothing", `rt.cap` line 478); a
physical failure publishes no partial allocation (§4.5).

The rows marked "G (current native runtime)" describe what the current runtime and the current
emitter do, with their values at the grounding commit. They are not ceilings of I04-G v0.1.0 and
may change with the code generator. What I04-G requires of any native runtime is the property:
one logical heap limit, fixed before the first allocation; metadata that is never allocated from
the managed heap it describes; and no loop without a bound fixed before it starts (the rules
above, §4.5 and §8).

The R ceilings of 8 regions and 4,096 aggregate bytes, and the A ceilings of 64 MiB and 65,536
objects, are **frozen as the reference-model ceilings of v0.1.0**. Raising one is a new version
of its profile (decision Q2, §13).

## 8. Security metadata

- **Trust.** The program is untrusted; the validator's acceptance does not remove a dynamic
  check. The trusted base of I04 is the memory manager of the profile, the compiler's layout,
  frame and safepoint maps (G), the write barrier the compiler emits for generational collection
  (G) [G1-C9, David, 23 December 2026], and the host's memory mapping.
- **Unforgeable references.** No integer-to-reference conversion exists in any profile. In A the
  reference types are opaque to importing modules (`tests/run.sh` lines 1424–1445). In the native
  runtime the raw-memory intrinsics are callable only from `rt.cap`, and each use is checked
  first (`rt.cap` lines 533–553; `tests/native/checked_collector.py`).
- **Non-disclosure.** §4.4: no operation exposes bytes written under an earlier generation, by a
  closed region, or by a freed block. Allocator metadata is not readable through a view.
- **Namespaces.** A memory reference is not a policy grant and not a host capability; closing or
  collecting memory revokes no authority, and revoking authority frees no memory (X06, WP5).
- **Not claimed.** No bound on resident memory. No guarantee after an external kill. No secrecy
  of which trap occurred, of step counts or of lengths: these are public, and no noninterference
  claim is made (decision D-G1-4, X11).
- **Denial of service.** Every loop in §7 is bounded by a ceiling fixed before it starts.

## 9. Vectors

Each vector is **existing** (file and line of the test) or **missing** (a G2 task). `store`,
`region`, `resv`, `unwind` and `flow` are the `ccam_memory_*` models; `assure` is
`verification/ccam_assurance_memory_tests.cap`; `gch` and `gc` are the G models. All are run by
`tests/run.sh` (lines 251–259, 597–615 and 638–676 at `66ea208b`) or by the systematic suites
(`tools/assurance/systematic_suites.json` line 43). None was run for this package (§12).

### 9.1 I04-R

| ID | Vector | Status |
| --- | --- | --- |
| R01 | exact capacity succeeds, one byte over is `scratch_exhausted` | existing: `resv` 82 |
| R02 | alignment padding is charged | existing: `resv` 75 |
| R03 | multiplication and end-offset overflow | existing: `resv` 124 |
| R04 | failed reservation leaves cursor and bytes unchanged | existing: `resv` 89; `region` 249; `store` 620 |
| R05 | zero-count view is valid and not indexable | existing: `resv` 97; `region` 312 |
| R06 | negative and count-equal index | existing: `region` 300 |
| R07 | table and aggregate limits, exact and one over, atomically | existing: `store` 488, 524 |
| R08 | quota precedes injected admission failure, for every budget, capacity and injection point | existing: `assure` 5–38 |
| R09 | admission failure at every byte boundary preserves the manager; consumes no slot, capacity or identity | existing: `store` 534, 549 |
| R10 | stale view after reset; fresh view after reset starts at offset 0 | existing: `region` 259; `store` 603 |
| R11 | wrong owner cannot reserve, use a view, or close | existing: `region` 234; `store` 643 |
| R12 | generation ceiling: reset fails, state unchanged | existing: `region` 275 |
| R13 | reset zeroes the backing bytes | existing: `store` 632 |
| R14 | close wipes the full capacity and releases exactly the original capacity; double close | existing: `store` 653, 668; `region` 286 |
| R15 | `i64` MIN, MAX, −1, 0, 1 round trips; every byte against an independent oracle | existing: `store` 565; `tests/keel/ccam_memory_oracle.py` |
| R16 | `bool` round trip and a non-canonical byte | existing: `store` 584 |
| R17 | owner, generation and index varied together; a rejected write preserves every byte | existing: `assure` 41–70 |
| R18 | unwind closes and wipes the frame's regions only; idempotent; rejects corrupt metadata without partial cleanup; normal return and trap use the same cleanup | existing: `unwind` 86–165; `assure` 72 |
| R19 | lifecycle validation: use before create, use after close, live region on return, overwrite, join mismatch, lifecycle loops, calls with live capabilities, view copy and escape | existing: `flow` 323–721 |
| R20 | forged ledger or region metadata is rejected before any operation | existing: `store` 501, 512 |
| M01 | zero fuel together with a stale capability: `step_limit_exceeded`, zero steps | missing: needs the v0.2 machine (F02) |
| M02 | stale capability together with an invalid index: `stale_region_capability` | missing as a named vector; R17 covers the combinations by loop |
| M03 | wrong owner together with a layout mismatch: `wrong_region_owner` | missing |
| M04 | generation ceiling followed by close and by unwind: both succeed | missing |
| M05 | reset, then a read of newly reserved storage: zero, and `bool` false | missing as one vector (R13 reads the bytes; no test reserves and loads after a reset) |
| M06 | use after close before the slot is reused, and after it is reused: the outcome in each case (F03) | missing |
| M07 | identity ceiling at creation | missing |
| M08 | exact step count of each trapping memory instruction against the reference machine | missing (F02) |
| M09 | the same vectors run against a native backend | missing: no native lowering of I04-R exists |

### 9.2 I04-A

| ID | Vector | Status |
| --- | --- | --- |
| A01 | byte and object budgets, exact and one over, atomically | existing: `ccam_heap.cap` 1581, 1693 |
| A02 | work and temporary budgets compose; malformed budgets rejected | existing: 1477, 1534 |
| A03 | over-budget concatenation and growth rejected before mutation | existing: 1682, 1783, 1854 |
| A04 | reference from another arena is rejected (status 101, CWE-639) | existing: `ccam_heap_cross_arena.cap`; `tests/run.sh` 1447–1458 (and the tainted probes, 1460–1473) |
| A05 | references cannot be constructed or inspected outside the module | existing: `tests/run.sh` 1424–1445 |
| M10 | `object_id_limit` at the ceiling | missing |
| M11 | physical failure of the arena's backing (I04-PA) | missing: the model has no admission oracle (F06d) |
| M19 | a reference from another arena is a trap of the memory profile, not a CWE-639 stop (Q7) | missing: today it is the stop that A04 pins (F12) |

### 9.3 I04-G

| ID | Vector | Status |
| --- | --- | --- |
| G01 | foreign heap, stale generation, unallocated slot, out-of-range slot, wrong descriptor, negative generation | existing: `gch` 590–635, 823 |
| G02 | reuse advances the generation; the old handle is rejected | existing: `gch` 767–793 |
| G03 | maximum-generation release retires the slot; allocation fails atomically when every free slot is retired | existing: `gch` 795–821 |
| G04 | trace: missing, duplicate, scalar-offset and stale reference fields publish no partial edges | existing: `gch` 419–506 |
| G05 | cycles, duplicate roots and edges, empty roots; stale or unallocated root rejected before sweep | existing: `gc` 325–425, 513–548 |
| G06 | worklist exhaustion and zero capacity fail closed without sweeping | existing: `gc` 427–447 |
| G07 | a missing root is shown to cause false reclamation (negative control) | existing: `gc` 550 |
| G08 | native: heap limit stops with CWE-400; an invalid limit with CWE-1284 | existing: `tests/runtime/heap_limit.cap`, `invalid_heap_limit.cap` |
| G09 | native: collecting at every allocation with freed blocks quarantined, every program behaves as its C build | existing: `tests/run.sh` 2063–2076 |
| G10 | native: removed call records or frame descriptors are detected | existing: `tests/run.sh` 2077–2091; `tests/native/strip_roots.py` |
| G11 | native: each injected collector fault stops with status 101 | existing: `tests/native/checked_collector.py` |
| G12 | native: about 1 GiB of garbage within a 16 MiB heap; a large late block near the limit | existing: `tests/run.sh` 2092–2100 (`tests/gc/churn.cap`, `tests/native/heap_headroom.cap`) |
| M12 | native: the host refuses memory at start-up: status 102, and never the CWE-400 message | missing |
| M13 | native: the address space refuses the full reservation; the effective limit and the status then reported (F06a): status 102, never the CWE-400 message (Q5, decided) | **existing since #1019**: `tests/native/heap_limits.cap`, `heap_limits_idle.cap`; `tests/run.sh` 2129–2158 (C and native agree; `ulimit -v` cases give 102). Not run for this package |
| M14 | native: a freed block's payload is zero before reuse, observed | missing as a direct test of the collector; partly observed by `tests/seachest/zeroise/check.py` (run by `tests/seachest/check.py`), which reads the native process's memory and requires freed caller lists to be absent (G09 relies on the quarantine pattern) |
| M15 | root-chain cycle and invalid safepoint map rejected before sweep, on the native runtime | missing (the frame walk checks only that frames ascend, `rt.cap` lines 1057–1058; strict ascent rules out a cycle but not a malformed map) |
| M16 | metadata exhaustion before publication | missing: the native runtime reserves its metadata at start-up and has no such state |

### 9.4 X05

| ID | Vector | Status |
| --- | --- | --- |
| X01 | the right-hand side shrinks the list: the retained index is checked again and the store stops with CWE-787 | existing: `tests/runtime/compound_assignment_invalidated_index.cap` |
| X02 | the right-hand side replaces `xs[0]`: the field write updates the old object | existing: `tests/accept/compound_field_receiver_identity.cap` |
| X03 | the old value is read before the right-hand side; the target is evaluated once | existing: `tests/accept/compound_assignment_order.cap`, `compound_assignment_sequence.cap`, `compound_assignment_lvalue_once.cap` |
| X04 | the same programs with a collection at every allocation | existing: G09 includes `tests/accept` and `tests/runtime` |
| M17 | a plain (not compound) `xs[i] = f(xs)` where `f` shrinks `xs` | missing as a named vector |
| M18 | the receiver is the only reference to its object while the right-hand side allocates | missing as a named vector |

## 10. Proof relation

The HOL kernel in Capstan is the proof of record (RFC Amendment 2). I04 must satisfy, per
profile:

1. **Finite arithmetic.** Every size, offset, alignment and ledger computation is checked; no
   intermediate value leaves the signed 64-bit range unobserved.
2. **Containment.** An accepted access reads or writes only bytes inside the view's interval,
   which lies inside the reserved prefix of an open region of the same identity and generation
   (invariants M1, M6, M9 and M10 of `CCAM-MEMORY-EXTENSION.md` §9).
3. **No alias, no escape (R).** No two live region registers name one region generation; no view
   outlives its region generation or leaves its frame (M11, M12, M14, M16).
4. **Failure atomicity.** For every operation and every failing step of §4.2, the state after
   equals the state before (M7, M8), up to the charged step.
5. **Order.** The outcome of an operation with several faults is the one of the lowest step of
   §4.2.
6. **Zeroing.** After `create` or `reset`, every byte a later load can read is zero until it is
   stored (§4.4).
7. **No reuse.** No identity or (slot, generation) pair is issued twice in one heap incarnation
   (§4.3). For I04-G this is a property of the reference model (§3.3, decision Q6).
8. **Root completeness and no false reclaim (G).** Every object reachable from the published
   roots is allocated after a collection; the roots published at a safepoint include every
   reference live after it. For a minor collection, invariant (I) holds at its start and the
   remembered set is among its roots, so no young object reachable from an old one is reclaimed
   [G1-C9, David, 23 December 2026].
9. **Refinement.** Each implementation refines its profile's model: the reference evaluator once
   it exists, then the native backend, instruction by instruction, including the error
   transitions.
10. **Separation.** No statement proved about one profile is used for another (§4.1).
11. **Heap envelope (G).** An allocation with `need(L, B, s) ≤ H` succeeds, and only an allocation
    stops at the heap limit (§4.5) [G1-C10, David, 23 December 2026; G1-C15, David, 28 December
    2026].

Not applicable, with the reason: **I04-PA** has no theorem about when a physical failure occurs,
because the host's allocator is outside the machine model; the obligations are only that it
publishes nothing (item 4) and is never reported under a base name. **Resident memory** has no
theorem: the ledger is logical. **Noninterference** is deferred (D-G1-4).

At G1 this relation is the specification. Proving it is G3. Nothing here is proved today: the
models are executable Capstan with tests, and `NATIVE-CAPSTAN-GC.md` §14 lists what is not claimed.

## 11. Findings: where the candidate and the code disagree

| ID | Candidate (`G1-B04`) or design | Code today | Disposition proposed |
| --- | --- | --- | --- |
| F01 | resolve "§6.3 index-first versus §7 capability-first" | the code is capability-first (`ccam_mem_check`, store model 268–303). `CCAM-MEMORY-EXTENSION.md` §6.3 still says index first | §4.2 freezes capability-first; the docs lane is asked to correct §6.3 |
| F02 | "checks fuel before dispatch, charges exactly one step, reads operands left-to-right" | no machine executes a memory instruction. The models are pure transition functions with no fuel, registers or steps; the unwind model says it is "not yet wired into ccam_calls.cap" | steps 1–2 of §4.2 are specification only; M01 and M08; G2 task |
| F03 | "stale generations fail closed" | true, but which name is reported after a close depends on slot reuse: a region-level use of a closed identity is `region_closed` until the slot is reused, then `stale_region_capability` (`ccam_mem_find` finds closed slots, lines 89–94, 216–218). A view on a closed region is always `stale_region_capability`, because close sets the generation to 0 (region model test 294–295) | deterministic, so §4.2 keeps it; M06 pins it. Decided (Q4): the two names stay as the code reports them |
| F04 | "reject reset before mutation at generation ceiling; retire exhausted slots, reserve cleanup ability" | R: reset is rejected atomically and close still works, but the trap is the general `scratch_arithmetic_overflow` and nothing is retired (a closed slot is reused under a new identity). Retirement exists only in the G model | §4.3 states each profile as it is. Decided (Q3): the name stays for v0.1.0 |
| F05 | "specify reset zero-initialization before exposing new reservations, including bool canonicality" | implemented in the store model (line 450) and tested on the bytes; the single-region model has no bytes | §4.4; M05 |
| F06a | "do not identify arbitrary host OOM with deterministic quota exhaustion" | at the first grounding: at start-up the native runtime reserved the heap limit and, **if the address space refused, halved it** down to 64 MiB, then stopped with status 101 and the CWE-400 message on reaching the smaller heap. A physical condition was reported as the logical quota. **At `66ea208b`:** the halving goes down to 1 MiB and records the shortfall (`compiler/native.cap` 4167–4232, `ND_HEAP_SHORT`), and running out then stops with status 102 (`rt.cap` 450–460) | **Decided (Q5; David, 9 December 2026):** a physical cause is not reported as quota; the stop is status 102 (§4.5). **Implemented on `main`** by #1019 (train #1037); M13 exists |
| F06b | as above | the heap is mapped `MAP_NORESERVE` (`compiler/native.cap` 3940–3944). After start-up a host that cannot back a page ends the process by a signal, not by status 102 | recorded. I03 already reports a signal as `NoResult`. Status 102 covers start-up only |
| F06c | as above | while the collector flag is set (start-up, and while the limit's own message is built) a bump that does not fit calls `rt_oom`, status 102 (`rt.cap` 869–873). Exhausting the fixed 1 MiB start-up heap, which is a logical bound, is thus reported as out of memory | recorded; G2 task. Train 4 bounds what its start-up check reads so that it is refused (status 104) before the start-up heap could run out (train 4 `rt.cap` 447–449) |
| F06d | "allocation failure at each preflight" | only the R store model has an admission oracle. A has none; the G models have none | M11; G2 task |
| F06e | `CCAM-MEMORY-EXTENSION.md` §6.1: a native physical failure "must map to the same observable `allocation_failed` outcome", and §7 lists it among the dynamic traps | superseded by D-G1-3 and §4.5: it is a platform failure natively, and a named outcome only under a declared oracle | the docs lane is asked to amend §6.1, §7 and §12 item 2 |
| F07 | "v0.1 rejects extension opcodes; versioned envelope required for R/G"; "propose register operands for capacity/count" | I02 rejects them. But there is no v0.2 schema, envelope, opcode encoding or evaluator; the flow validator works on its own fifteen abstract opcodes (lines 7–21) that carry no capacity or count, and "is not yet connected to CCAM decoding" (`CCAM-MEMORY-EXTENSION.md` §13) | decided (Q1): v0.1.0 freezes the state, fault order, ceilings and zeroing of I04-R; its instruction schema is a later version |
| F08 | "handle identity includes nonrecycled heap incarnation, slot, generation; retire exhausted slots" | true of `gc_handle_model.cap` only. The native runtime's reference is an address; a freed block is reused with no generation; there is no heap token. The model also assumes token uniqueness without modelling it (`NATIVE-CAPSTAN-GC.md` §4) | §3.3 states both. Safety of the native runtime rests on root completeness and not on stale-handle rejection. Decided (Q6): I04-G states properties; the handle model is a reference model |
| F09 | "no partial reclaim on invalid metadata or worklist exhaustion" | model: yes. Native: the mark stack cannot overflow by construction and a violation stops with status 101 before the sweep (`rt.cap` 940, "mark stack overflow", CWE-787). But a corrupted block size found **during** the sweep stops the process part-way through it (lines 1299, 1323, 1358), and a word that is not a block start is ignored during marking, not rejected, outside verify mode (lines 925–929) | the process ends, so no partially swept heap is ever used; recorded as a difference from the model |
| F10 | "normal exit requires explicit close; controlled traps unwind owned regions exactly once" | the validator rejects a live region on return; the unwind model is idempotent and tested; neither is connected to a machine | §5; G2 task |
| F11 | "separate logical payload, object/region count, metadata, temporary peak, native mapping/guard overhead, and work budgets" | R has payload and region count only. A has bytes, objects, work and temporary peak. Native G has one heap limit; its bitmap and mark stack are outside it | §7 lists what exists; a metadata and mapping ledger is a G2 task |
| F12 | (not in the candidate) | in A, a reference from another arena does not return `invalid_reference`. The identity check is a protected call under a policy grant (`ccam_heap.cap` 578–596; since 9 December the policy is no longer public and refuses a dead identity, lines 578–581), so a foreign reference stops the process with status 101 and CWE-639 (`tests/run.sh` 1447–1458). The memory profile's identity check is implemented with the authorisation mechanism | recorded for X06 (WP5): the namespaces are distinct in meaning but the model borrows one mechanism for the other. Decided (Q7): a foreign-arena reference is a trap of the memory profile; today's stop is a known difference (§6.2, M19) |
| F13 | "sweep only after complete validated root chain" | native: the frame walk checks only that each frame is above its callee (`rt.cap` 1057–1058, CWE-835) and that table reads lie in the compiler's tables; there is no frame limit and no check for a repeated frame beyond the ascent | M15; G2 task |
| F14 | (not in the candidate) | `docs/SPEC.md` "Memory and limits" (line 1361) says secrets are "kept in their own memory". The native runtime has no secret kind (kinds 1–3, `rt.cap` 527–529); it zeroes every freed block instead | passed to WP5 (X08) |

## 12. What was run for this package

- `python3 -I scripts/changelog.py check`.

Not run: `make`, `tests/run.sh`, and every vector of §9. All of them are Capstan tests or need a
built compiler, and the machine is shared. **No test was added:** a vector for I04 would be a
Capstan test, and one that could not be run here could not be shown to pass against current
behaviour. The missing vectors of §9 are G2 tasks. No behaviour was changed.

## 13. Decisions and acknowledgements required to freeze

Every question this contract raised is decided. Each line below is Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`),
where each answer is recorded as "Accepted as proposed"; the requirement is stated in the section
named.

- **Q1. Scope of the freeze for I04-R (F07).** v0.1.0 freezes the state, the fault order, the
  ceilings and the zeroing rules. The instruction schema (opcodes, the envelope, and whether
  capacity and count are registers or literals) is a later version.
- **Q2. Ceilings (§7).** 8 regions and 4,096 aggregate bytes for I04-R, and 64 MiB and 65,536
  objects for I04-A, are frozen as the reference-model ceilings of v0.1.0. Raising one is a new
  version.
- **Q3. A name for the ceiling (F04).** Reaching a generation or identity ceiling keeps the name
  `scratch_arithmetic_overflow` in v0.1.0. A name of its own is for a later version (§4.3).
- **Q4. Use after close (F03).** The two names stay as the code reports them; the outcome is
  deterministic (§4.2).
- **Q5. The halving reservation (F06a).** Decision I04-5, under D-G1-3: a physical cause is not
  reported as quota. A native runtime whose address space refused the configured limit stops
  with status 102 (`capstan: out of memory`) when the memory it could reserve runs out, and never
  with the logical-quota message. The requirement is §4.5; the implementation is pull request
  #1019 (commit `fa55223d`), which is on `main` since train #1037 (`a75a3a2f`; RG-4). This contract changes no code.
- **Q6. Handles in the native collector (F08).** I04-G states properties: root completeness, no
  false reclamation and zeroing. The address-based runtime implements them, and the
  generation-tagged handle model is a reference model. No representation is required (§3.3).
- **Q7. Arena identity by grant (F12).** A foreign-arena reference is a trap of the memory
  profile. Today's CWE-639 stop from the authorisation mechanism is recorded as a known
  difference (§6.2, M19).
- **Q8. The name `allocation_failed` (§4.5).** Kept, as the oracle's outcome in I04-PA.
- **Q9. Acknowledgement procedure.** The acknowledging party for every role is David or an outside reviewer he engages. The author of
  this contract, and any agent the author starts, must not acknowledge (Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`)).

| Role | Who | Acknowledged |
| --- | --- | --- |
| Producer: Runtime | David, or an outside reviewer he engages (Q9) | pending |
| Producer: CCAM | David, or an outside reviewer he engages (Q9) | pending |
| Consumer: Native | David, or an outside reviewer he engages (Q9) | pending |
| Consumer: Formal | David, or an outside reviewer he engages (Q9) | pending |
| Independent review (a review, not an acknowledgement) | the reviewer agent | pending |
| Programme authority | David | D-G1-3 taken, 6 December 2026; Q1–Q9 decided, 9 December 2026; G1-C8, G1-C9 and G1-C10 taken, 23 December 2026; acknowledgements and freeze pending |

No acknowledgement is recorded by this package. Its author prepared the contract and is not
recorded as acknowledging for any role. The separate producer and consumer sessions that were to
acknowledge no longer exist: David consolidated the work into one session on 9 December 2026. A
review by an agent that this session starts is not an acknowledgement (Q9). When the rows are acknowledged, the freeze is
recorded in `G1-DECISION-LEDGER.md` (X04 by D-G1-3 and §4.5, X05 by §4.6) through the docs lane.

## Re-grounding for the G1 close (23 December 2026)

Prepared by a Claude sub-agent of the G1 close-out session. It changes no code, adds no test and
acknowledges nothing (Q9): it records what the code does now, so that David or an outside reviewer
he engages can acknowledge the contract against current evidence.

### Grounding commits

- First grounding: `main` `70d66f35` (6–9 December 2026), as stated in the header.
- Re-grounding: `main` `66ea208b` (merge of #1204, trains 2 and 3). Every reference in §§1–11 was
  checked against it and the stale ones corrected in place.
- Integration train 4's ASLR/DEP stack, head `1a4204ec` (merge base with `main`: `66ea208b`),
  read where it touches I04: `lib/native/rt.cap`, `compiler/native.cap`, `runtime/capstan_gc.h`
  and `tests/run.sh`. When it merges, `rt.cap` lines after 277 move down by 249 (one inserted
  block, the start-up check); `compiler/native.cap` lines 2126–4127 move down by 5 and those
  after 4127 by 17; `tests/run.sh` lines in §9 move down by about 64.
- Unchanged since the first grounding, so their line references stand:
  `ccam_memory_region_model.cap`, `ccam_memory_flow_validator.cap`,
  `ccam_assurance_memory_tests.cap`, `ccam_heap_cross_arena.cap`,
  `tools/assurance/systematic_suites.json`, `tests/keel/ccam_memory_oracle.py`,
  `docs/architecture/CCAM-MEMORY-EXTENSION.md` and `NATIVE-CAPSTAN-GC.md`. The store,
  reservation, unwind, `gc_model`, `gc_handle_model`, `ccam_core` and `ccam_lowering` models
  changed only by `export` markers on existing lines, so their line numbers stand too.
  `ccam_heap.cap` gained two lines at 32 and three at 578 (references corrected).

### Findings

| ID | The contract said | The code does (file:line at `66ea208b` unless marked) | Proposed disposition |
| --- | --- | --- | --- |
| RG-1 | §1: I04-G is a "precise, non-moving, stop-the-world, single-threaded collecting heap"; "moving or generational collection" is outside I04 v0.1.0. §5.1 item 4: the roots are what the compiler publishes at a safepoint | Generational collection is **on by default** in the native runtime since #1075 and #1101: `rt.cap` 350–362 sets `RT_D_GEN` unless `CAPSTAN_GC_GEN=0`; marks are sticky (464–478); a minor collection marks from the roots and the remembered set (`rt_gc_collect`, 1197–1244), which the write barrier emitted on every heap store maintains (`compiler/native.cap` 1040–1113). It is still precise, non-moving, stop-the-world and single-threaded. A minor collection's root completeness now also rests on invariant (I) of `docs/architecture/GENERATIONAL-GC.md` (line 32). Checks: `CAPSTAN_GC_GEN_VERIFY` (`rt.cap` 1123–1195); `tests/run.sh` 2188–2200 (native verification mode, `tests/gc/gen_verify_native.py` barrier fault injection, `gen_policy_native.py`) | **Contract change for David to accept.** Proposed: admit generational collection within I04-G v0.1.0, which states properties (Q6), by adding the write barrier to the trusted base (§8) and invariant (I) to §5.1 item 4 and §10 item 8. The alternative is to name `CAPSTAN_GC_GEN=0` as the only conforming configuration. Not changed in the text. **Disposed of by G1-C9** (David, 23 December 2026): admitted within I04-G, with the write barrier emitted by the compiler alone and in the trusted base (§1, §5.1 item 4, §8, §10 item 8) |
| RG-2 | §4.5: in the base profiles every resource outcome, "the heap limit in G" included, is a deterministic function of the program, its input and the configured limits | CCAM v0.2-M (`docs/architecture/CCAM-V02-MANAGED.md` §7, lines 426–446), normative since 13 December, makes `heap_exhausted` a **may** outcome once the reachable size exceeds a declared `heap_guarantee` G, and requires each backend to state the relation between G and its heap limit (§11 item 3). No document states that relation for the native runtime (only the CCAM-V02 documents mention `heap_guarantee`). The native stop at the limit depends on the collection policy (`rt.cap` 1197–1244; a full collection always precedes the stop, 899–907), and the C and native builds can differ near the limit | **Contract change for David to accept.** Proposed: restate the G base outcome as v0.2-M's envelope (must succeed within G; may stop with CWE-400 above it), deterministic for one implementation and configuration but not a portable function of the program; the G-to-limit relation is a G2 obligation on the native backend. I04-A and I04-R are unaffected. **Disposed of by G1-C10 and G1-C8** (David, 23 December 2026): the envelope is adopted (§4.5, §10 item 11); the relation of `G` to the native heap limit is a G2 obligation that blocks the G2 gate |
| RG-3 | F07: "there is no v0.2 schema, envelope, opcode encoding or evaluator" | True of I04-R only. The managed profile now has a closed schema (`docs/architecture/ccam-v0.2-m.schema.json`), a declared profile name `"ccam-0.2-m"`, a fail-closed validator (`verification/ccam_m.cap`) and a reference evaluator with the heap envelope (`verification/ccam_m_eval.cap` 410–425) and unobservable, wiping collection (427–445) (#1095–#1098). v0.2-M keeps scratch regions as a separate profile (`CCAM-V02-MANAGED.md` lines 39–40) and calls a never-freeing arena a conforming implementation of its heap (line 26) | **Corrected here** for the facts. **Contract change for David to accept:** name `ccam_m_eval.cap` as a second reference for I04-G beside the `gc_model` and `gc_handle_model` models, and record that I04-A is the arena special case of v0.2-M §5. Q1 (no instruction schema for I04-R in v0.1.0) is unaffected. **Disposed of in part by G1-C10** (David, 23 December 2026): `ccam_m_eval.cap` is a second reference for I04-G (§1, §3.3). Recording I04-A as the arena special case of v0.2-M §5 was not part of the decision and is not made here |
| RG-4 | §4.5 and F06a: the decided status-102 rule was "implemented by #1019, not yet on `main`" | On `main` since train #1037 (`a75a3a2f`): `compiler/native.cap` 4167–4232, `rt.cap` 450–460; vector M13 exists (`tests/native/heap_limits.cap`, `heap_limits_idle.cap`; `tests/run.sh` 2129–2158) | **Corrected in text.** No change of meaning: the requirement was already decided (Q5) |
| RG-5 | §6.4: process statuses 101, 102 and 103 | Train 4 adds status **104**: the program refuses to run without ASLR and DEP, before any program code, on the start-up heap (train 4 `rt.cap` 275–307, 519–522; `compiler/native.cap` 4130–4141). It is not a memory outcome and changes no ledger: the start-up heap is used again from its beginning afterwards | **Corrected in text** (row added, marked train 4). Its classification at the transport (a `NoResult`, like a signal) is for I03's owner. **Settled by G1-C4** (David, 23 December 2026): a start-up refusal with no record, reported by status alone (§6.4; I03 §4.2) |
| RG-6 | §6.4 row 101 | Exit status outside 0..255 is now a failed run-time check, status 101, CWE-681 (#1134; `rt.cap` 406–414) | **Corrected in text.** No change of meaning |
| RG-7 | F12: the arena identity check is a protected call under a public policy | The policy is no longer public and refuses a dead identity (`ccam_heap.cap` 578–581), after #1001 (policies must be able to refuse; public policies only on routes). A foreign reference still stops with CWE-639 | **Corrected in text.** F12, Q7 and M19 stand unchanged |
| RG-8 | F01 and F06e asked the docs lane to amend `CCAM-MEMORY-EXTENSION.md` §6.1, §6.3, §7 and §12 | That file is unchanged since the first grounding | **Deferral** to the docs lane; not a freeze blocker, since §4.2 and §4.5 of this contract govern |
| RG-9 | M14: no direct observation that a freed block's payload is zero | `tests/seachest/zeroise/check.py` reads the native process's memory and requires freed caller lists (entropy input, nonce) to be absent | **Corrected in text:** partly existing; a direct collector test stays a G2 task |
| RG-10 | §1: the C collector is outside I04 | Train 4 gives the C collector the same `CAPSTAN_GC_VERIFY` quarantine as the native one (train 4 `runtime/capstan_gc.h` 48–55, 456–481, 1263, 1291–1301, 1365–1377; `tests/run.sh` 2645–2664) | None: informational, outside I04 |

### Vectors

Existing, at `66ea208b` (paths and lines in §9): R01–R20; A01–A05; G01–G12; X01–X04; and **M13**,
now existing (RG-4). Also relevant, though not I04 vectors by ID: the v0.2-M heap vectors
(`verification/ccam_m_heap_tests.cap` 32, 44 and 74: unobservable collection, reclaiming only the
unreachable, wiping log; `verification/ccam_m_eval_tests.cap` 331 and 348: allocation within G
succeeds, unreachable objects do not count against G), and the native generational checks of
RG-1.

Missing (G2 tasks unless noted): M01 and M08 (need a machine that executes memory instructions,
F02); M02–M07; M09 (no native lowering of I04-R); M10; M11 (no admission oracle in A); M12; M14
as a direct collector test (RG-9); M15; M16; M17; M18; M19 (the stop that A04 pins is today's
behaviour, Q7). None of these was run for this re-grounding.

### Ready to freeze?

**Ready with conditions.** No code gap blocks freezing I04 v0.1.0: the one decided requirement
that the code did not meet (Q5, F06a) is now on `main` with its vector, and the remaining missing
vectors are G2 tasks under `G1-ACTION-PLAN.md` §1. The two contract changes that touched the
meaning of I04-G, RG-1 (generational collection) and RG-2 (the heap envelope), and RG-3's second
reference, were decided by David on 23 December 2026 (G1-C9, G1-C10) and are in the text of
v0.1.0, so no new version is needed. David restated the envelope by size and count on 28 December 2026
(G1-C15, §4.5), before any freeze, so it is part of v0.1.0 too. The review of the native relation is
a G2 obligation that blocks the G2 gate (G1-C10, G1-C8), not a condition of freezing. I04 can be
acknowledged as frozen at v0.1.0 once the §13 rows are acknowledged by David or an outside
reviewer he engages (`G1-DECISION-RECORD.md` §6).

### Ledger items

I04 resolves, subject to acknowledgement (the ledger itself is not edited here):

- **X04** (physical failure against quota): deferred to the versioned extension I04-PA by D-G1-3
  (§4.5). Evidence: R08 and R09 (quota precedes an injected admission failure, and a failure
  publishes nothing); the native and C runtimes separate status 101 (CWE-400) from status 102;
  M13 now shows the halved reservation reports 102. Missing: M11 and M12.
- **X05** (a retained aggregate reference across a right-hand side): resolved by §4.6. Evidence:
  X01–X04 (shrink and replacement right-hand sides, order, collection at every allocation); the
  emitter roots the receiver and checks the index again (`compiler/native.cap` 3125, 3149, 3169).
  Missing: M17 and M18. The safepoint-liveness proof the ledger names is G3.

It contributes to, without closing: **X10** (separate ledgers, §7; closure also needs I03 §5.3;
the implemented limits, and the relation of the heap guarantee to the native heap limit, are a G2
obligation that blocks the G2 gate [G1-C8, G1-C10, David, 23 December 2026]),
**X08** (reset and close never expose earlier contents, R13 and R14; closure is I05's §4.3), and
**X02** (fuel before dispatch is step 1 of §4.2, specification only, F02; closure is I02's). The
I04 statements make no noninterference claim (§8; D-G1-4, X11).

### Decisions of 23 December 2026

David took decisions G1-C1 to G1-C11 as recommended (`G1-DECISION-RECORD.md` §§3–4). For this
contract:

| Decision | Findings disposed of | Where applied |
| --- | --- | --- |
| G1-C4 (status 104 a start-up refusal with no record) | RG-5 (its classification at the transport) | §6.4 |
| G1-C8 (open ledger parts are G2 obligations, each blocking the G2 gate) | the X10 part of the ledger items | §4.5; ledger items |
| G1-C9 (generational collection admitted within I04-G; the write barrier emitted by the compiler alone, in the trusted base) | RG-1 | §1; §5.1 item 4; §8; §10 item 8 |
| G1-C10 (CCAM v0.2-M's heap envelope; the `G`-to-limit relation a G2 obligation; `ccam_m_eval.cap` a second reference) | RG-2; RG-3 in part | §1; §3.3; §4.5; §10 item 11 |
| G1-C15 (28 December 2026: the envelope restated by live bytes, live blocks and the size asked for) | RG-2 | §4.5; §10 item 11 |

RG-4 and RG-6 to RG-10 keep the dispositions given above. RG-3's further proposal, to record I04-A
as the arena special case of v0.2-M §5, was not among the decisions and is not made.
