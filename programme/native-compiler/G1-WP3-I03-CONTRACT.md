# G1 WP3: interface I03, the terminal result, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, decisions recorded, awaiting acknowledgement (9 December 2026),
  under the G1 action plan (`G1-ACTION-PLAN.md`). David's decisions on every question this
  contract raised are written in (§13; the record is `G1-OPEN-DECISIONS-PROPOSED.md`). It becomes
  frozen when the acknowledgements in §13 are recorded, by David or an outside reviewer he
  engages; until then nothing here is normative. It is stacked logically on WP1 (I02, `G1-WP1-I02-CONTRACT.md`): the program whose
  result is reported is a validated I02 v0.1.0 program.
- **Author:** Claude (review session, native-programme sub-agent).
- **Interface:** I03, the terminal outcome of one native execution of a validated scalar CCAM
  program, carried from the executable to its launcher (`docs/architecture/CCAM.md` §§5–6,
  `docs/architecture/CCAM-NATIVE-BACKEND.md` "Experimental versioned terminal record",
  `research/native-bootstrap/NATIVE-RESULT-ABI.md` §§2–5). It replaces the candidate
  `G1-B03-RESULT-CONTRACT.md`.
- **Producers:** Native (the emitter of the record), CCAM (the outcome it must equal).
  **Consumers:** the launcher (which reads the record), Formal (the proof of record).
- **Grounding:** every value below was read from the code at `main` commit `70d66f35`. Where the
  candidate and the code disagree, §11 records it as a finding; nothing was chosen silently. Line
  numbers for `tests/unit/native_direct_elf.py` are those of this package's commit.

## 1. Version and identity

This contract is **I03 v0.1.0**. It describes the record that `capstan native --direct
--direct-record` emits today (wire format `CCAMRES`, record version 1), adds no field, and binds:

- `docs/architecture/CCAM.md` §§5–6 (steps, limits and observable outcomes) at the commit that
  freezes this contract;
- the record layout of `NATIVE-RESULT-ABI.md` §3, as corrected by §3 and §4 below;
- the emitter `verification/ccam_direct_elf.cap` (`ccam_direct_record`, lines 95–137, and
  `ccam_direct_write_result`, lines 70–91) as the reference producer.

The contract version (v0.1.0) and the record's own version field (1) are different numbers. A
change to any field, code, sentinel, status, bound or rejection rule is a new I03 version, and a
change to the bytes is also a new record version.

Outside I03 v0.1.0, and never accepted as an I03 result:

- raw-result mode (eight bytes on descriptor 3, status 77 on a failed write, statuses 70–74 for
  traps; `ccam_direct_elf.cap` lines 437 and 457–463);
- the assembler-backed profile (`verification/ccam_native_x64.cap`), which reports by exit status.

## 2. Inputs and outputs

- **Input to the producer:** a validated I02 program `P`, its entry function, and the budget: a step
  limit `maxSteps` in 0..10,000,000 (`CCAM_MAX_STEPS`, `verification/ccam_calls.cap` line 21;
  default 1,000,000, `tools/native_driver.cap` line 51) and the profile's fixed call depth of 16
  frames including the entry (`CCAM_DIRECT_CALL_DEPTH`, `ccam_direct_elf.cap` line 12).
- **Input to the consumer:** the process's termination (exit status, signal or deadline expiry),
  the bytes found in the result sink, and the function table of `P`.
- **Output of the consumer:** exactly one of the following:
  - `Result(outcome, steps)`, where `outcome` is `Halt(v)`, `HaltVoid` or
    `Trap(code, function, pc, detail)` as in CCAM.md §6;
  - `NoResult(category)`, with one category from §6's closed list.
- **Isolation:** `NoResult` exposes no part of the sink's bytes as an outcome. A transport failure
  is never reported as a machine trap, and a machine trap is never reported as a transport failure.
  The process exit status is not the returned value and is not a trap code.

A program outside the direct profile, a malformed program and an out-of-range budget are rejected
by the compiler. They produce no executable and so no record (`ccam_direct_elf.cap` lines 307–348;
`tools/native_driver.cap` lines 63–67).

## 3. Record schema

All integers are little-endian (`native_elf_field`, `verification/native_elf64.cap` line 9). The
record is a 48-byte header followed by the name bytes and then the detail bytes, and nothing else.

| Offset | Width | Field | Value |
| ---: | ---: | --- | --- |
| 0 | 8 | magic | the bytes `CCAMRES` and one zero byte |
| 8 | 2 | version | 1 |
| 10 | 2 | kind | 0 integer return, 1 void return, 2 CCAM trap; 3 reserved (§4.3) |
| 12 | 4 | code | 0 for a return; a trap code from §4.4 for a trap |
| 16 | 8 | value | the signed 64-bit return value for kind 0; otherwise 0 |
| 24 | 8 | steps | instructions executed, including one that traps (CCAM.md §5) |
| 32 | 4 | function_index | zero-based index in `P`'s function table; `0xffffffff` for a return |
| 36 | 4 | pc | zero-based instruction index; `0xffffffff` for a return |
| 40 | 4 | function_name_len | 0 for a return; 1..1,024 for a trap |
| 44 | 4 | detail_len | 0, except 1..64 for an explicit trap |
| 48 | name_len | function_name | the exact name bytes of function `function_index` |
| 48 + name_len | detail_len | detail | the exact reason bytes of the `trap` instruction |

The record is 48 to **1,136** bytes (48 + 1,024 + 64). Its length is exactly
`48 + function_name_len + detail_len`.

Per kind:

| Kind | code | value | function_index, pc | name | detail |
| --- | --- | --- | --- | --- | --- |
| 0 integer return | 0 | any signed 64-bit | both `0xffffffff` | empty | empty |
| 1 void return | 0 | 0 | both `0xffffffff` | empty | empty |
| 2 CCAM trap | §4.4 | 0 | the trap's location; neither is `0xffffffff` | the function's name | the reason for `explicit_trap`, otherwise empty |

The entry function returns `int` or `void`. A `bool` is never a terminal value (CCAM.md §6;
`ccam_direct_elf.cap` lines 314–319).

For a trap, `pc` is the instruction that trapped. For `step_limit_exceeded` it is the instruction
that was about to run, and that instruction is not counted in `steps`
(`CCAM-NATIVE-BACKEND.md` lines 179–180). For `call_depth_exceeded` it is the call instruction in
the caller, which is counted.

## 4. Frozen values

### 4.1 The no-location sentinel

Both location fields are **`0xffffffff`** (4,294,967,295) on every record with no machine location,
which in v0.1.0 means every return (`ccam_direct_elf.cap` lines 101–102). Function 0 and PC 0 are
real locations and never mean "none". The older prose that calls the sentinel zero
(`NATIVE-RESULT-ABI.md` §3.1, "zero function/PC sentinels") is superseded.

### 4.2 Process status

| Status | Meaning |
| ---: | --- |
| 0 | the complete record was written; it may describe a return or a CCAM trap |
| **76** | the record could not be transported; the sink's bytes, if any, are discarded |

A record-mode executable exits with no other status of its own choosing: each terminal path ends in
`ccam_direct_write_result(code, length, 76)` (`ccam_direct_elf.cap` line 136). Status 76 says
nothing about the machine outcome, which is lost. The producer makes no second attempt on another
channel, and writes nothing to standard output or standard error.

Within I03, status 76 has this one meaning. Status 77 belongs to raw-result mode and is not part of
I03.

### 4.3 The platform kind is reserved (decision D-G1-2)

David decided on 6 December 2026 to reserve the platform record kind and to enable it, with its
registry of codes, in a later version. So in I03 v0.1.0:

- kind **3** is reserved. No producer emits it, and a consumer rejects it as it rejects any unknown
  kind (`tests/unit/native_direct_elf.py` lines 84–85);
- there is no table of platform codes, and no number in §4.4 may be used for a platform failure;
- a platform failure has no record. The only one this profile can report is a failed transport,
  and it is reported by status 76 alone. The launcher reports it as `NoResult` and never invents a
  trap, a location or a step count for it (X03).

Enabling kind 3 needs a registered code table, the canonical contents of its location, name and
detail fields, and its step count. That is a new I03 version.

### 4.4 Trap codes

| Code | Canonical trap | v0.1.0 |
| ---: | --- | --- |
| 1 | `integer_overflow` | admitted |
| 2 | `division_by_zero` | admitted |
| 6 | `step_limit_exceeded` | admitted |
| 7 | `call_depth_exceeded` | admitted |
| 8 | `explicit_trap` | admitted; the only code with a detail |
| 3, 4, 5, 9, 10 | `uninitialised_register`, `invalid_register`, `register_type_mismatch`, `invalid_program_counter`, `invalid_instruction` | numbers assigned, not admitted |

The five admitted codes are the ones the reference producer can emit (`ccam_direct_elf.cap` lines
388 and 457–463) and the only ones the consumer accepts (`native_direct_elf.py` lines 55–61 and
81). The direct profile rejects, at compile time, a program in which a register could be read
before it is written (`ccam_direct_profile`, `ccam_direct_elf.cap` lines 234–299), so code 3 cannot
arise. Code 0 and every code above 10 are unknown. A consumer rejects every code that is not
admitted. Codes 3, 4, 5, 9 and 10 keep their assigned numbers and stay not admitted in v0.1.0
(decision Q4, §13); admitting one is a new I03 version.

## 5. Transport: conditions on the launcher and the producer

### 5.1 Preconditions (the launcher)

1. Descriptor 3 is open for writing on a regular file (or memfd) that is empty, at offset zero,
   not in append mode, and has no other writer.
2. The sink is new for this execution. No byte from an earlier execution can be read as this one's.
3. The host limits the sink to 1,136 bytes. Checking the length after reading does not limit what
   an untrusted executable writes.
4. The launcher sets a wall-clock deadline before it starts the process (§5.3).

### 5.2 Bounded writes (the producer)

The producer holds the whole record in a buffer of fixed size before it writes
(`ccam_direct_elf.cap` lines 118–127); no length read at run time sizes anything. It writes with
Linux `write(2)` on descriptor 3 and nothing else. The bounds frozen for v0.1.0 are:

| Resource | Maximum |
| --- | ---: |
| Writes that make progress (at least one byte each) | 1,136 |
| Retries after `EINTR`, in total for the record | 16 |
| Write attempts in total | 1,152 |

A write that returns zero, a count larger than what remained, or any error other than `EINTR` is a
transport failure, as is the seventeenth `EINTR`. No loop runs without one of these bounds.

The reference producer is stricter than these bounds allow: it makes **one** attempt and treats any
result other than the full length as a transport failure (`ccam_direct_elf.cap` lines 70–91). It
never exceeds the bounds, but it does not continue after a short write or retry after `EINTR`.
That single-write producer **conforms to v0.1.0 as a restricted producer**: it is within every
bound and fails closed with status 76 (finding F01; decision Q2, §13). A producer that continues
after a short write or retries after `EINTR` within the bounds conforms too; building one is an
optional G2 task.

### 5.3 The launcher deadline (X10)

The launcher enforces a finite wall-clock deadline, fixed before the process starts. When it
expires the launcher kills the process, discards the sink and reports `NoResult`.

The deadline is **not** fuel. It is not in the record, is not derived from `maxSteps`, and cannot be
exchanged for steps, bytes or memory. Four budgets stay separate (X10): source admission (I01),
machine steps and call depth (this record's `steps`, bounded by `maxSteps`), runtime work and bytes
(I04), and wall time (this deadline). A `step_limit_exceeded` trap is a `Result`; a deadline expiry
is a `NoResult`. Neither is ever reported as the other.

The only deadline in the repository today is the test harness's five seconds
(`native_direct_elf.py` lines 48, 322, 405, 411 and 448). The contract is the rules above; no
number is normative. **5 seconds** is the conformance harness's value, and any other launcher's
value is that launcher's configuration, subject to the rules (decision Q3, §13).

### 5.4 Postconditions

- **Status 0:** the sink holds exactly one record satisfying §3 and §4, and
  `Result(outcome, steps)` equals the outcome and step count of the reference machine for the same
  `P`, entry, `maxSteps` and call depth 16. For a trap, `function_name` is the name of function
  `function_index` in `P`, and `pc` is less than that function's instruction count.
- **Status 76:** the sink may hold a strict prefix of a record, or nothing. No result exists.
- **Any other termination** (another status, a signal, the deadline): no result exists.
- **Consumer:** it accepts only status 0 with a record that passes every check of §6, and it
  decodes an accepted record to one outcome only (the decoding is injective: every field is either
  returned or fixed by the others).

## 6. Failure priority

The producer's order, for one execution:

1. Compiler rejection (profile, validation, budget): no executable, so nothing later can happen.
2. Step limit, checked before each instruction is dispatched (`ccam_direct_elf.cap` lines 379–381).
3. The instruction's own trap (overflow, zero divisor, call depth, explicit trap), which consumes
   its step.
4. Transport failure. It replaces whatever outcome 2 or 3 or a normal return produced: the outcome
   is lost and the status is 76.

The consumer's order, with a closed list of `NoResult` categories. The first failing step wins:

| Step | Check | Category |
| ---: | --- | --- |
| 1 | the process ended by itself, before the deadline, with status 0 | `abnormal_termination` |
| 2 | the sink holds 48 to 1,136 bytes | `record_size` |
| 3 | magic and version; `function_name_len` ≤ 1,024; `detail_len` ≤ 64; length exactly 48 + both | `record_framing` |
| 4 | kind is 0, 1 or 2 | `unsupported_kind` |
| 5 | the per-kind rules of §3 and the code table of §4.4 | `return_fields` or `trap_fields` |
| 6 | for a trap: index, name and PC agree with `P`'s function table; the detail matches the reason grammar `[a-z][a-z0-9_]{0,63}`; `steps` ≤ `maxSteps`, and ≥ 1 for a return | `trap_binding` or `step_count` |

Steps 1 to 5 are what the test consumer does today, in this order (`native_direct_elf.py` lines
64–86); it reports steps 1 and 2 under one message. Step 6 is specified here and not implemented
(finding F04). A diagnostic never echoes the sink's bytes beyond the category.

## 7. Bounded resource ledger

| Resource | Maximum | Where |
| --- | ---: | --- |
| Records per execution | 1 | every terminal path ends in exit (`ccam_direct_elf.cap` lines 59–63) |
| Record | 1,136 bytes | 48 + 1,024 + 64 |
| Header | 48 bytes | `RESULT_HEADER`, `native_direct_elf.py` line 54 |
| Function name | 1,024 bytes | `CCAM_MAX_FUNCTION_NAME_BYTES`, `ccam_calls.cap` line 18 |
| Detail | 64 bytes | the reason grammar, CCAM.md §3 |
| Producer stack | 3,184 bytes | 256 registers of 8 bytes and one record (`ccam_direct_elf.cap` lines 2–3) |
| Write attempts | 1,152 | §5.2 (the reference producer: 1) |
| `EINTR` retries | 16 | §5.2 (the reference producer: 0) |
| Steps reported | `maxSteps`, at most 10,000,000 | `CCAM_MAX_STEPS`; the wire field is 64 bits |
| Call depth | 16 frames | `CCAM_DIRECT_CALL_DEPTH` |
| Sink | 1,136 bytes, enforced by the host | §5.1 |
| Wall time | the launcher's deadline; 5 seconds in the harness | §5.3 |
| Consumer work | one read of at most 1,136 bytes, one pass | §6 |

The producer allocates nothing: the record's length is a constant of the emitted image. The
consumer allocates nothing sized by a length field before step 3 has bounded that field.

## 8. Security metadata

- The executable is untrusted by the launcher. An accepted record is well-formed; it is not proof
  that the native code computed what the reference machine computes. That is I06 and I07.
- Descriptor 3 is authority that the launcher gives and holds privately (X07). The executable opens
  no path, reads no environment variable and has no other channel for the result. The scalar
  profile has no source operation that writes to a descriptor (byte output is outside the direct
  profile, `CCAM-NATIVE-BACKEND.md` lines 95–96), so no source program can forge or damage a
  record. I05 (WP5) owns the rule for later profiles.
- Everything in a record is public to whoever holds the sink: the outcome, the trap's code,
  location and reason, the step count and the lengths. These can depend on secret data. No
  noninterference claim is made (decision D-G1-4, X11); functional agreement with the reference
  machine is not noninterference.
- A platform failure is never shown as a located machine trap (X03, §4.3).
- The trusted base of this interface is the launcher and its consumer, the host kernel's file and
  process semantics, and the bytes of the validated program's function table.

## 9. Vectors

Each vector is **existing** (with its test file and line) or **missing**, in which case it becomes
a G2 task. `py` is `tests/unit/native_direct_elf.py`, which `tests/run.sh` line 855 runs on Linux
x86-64; `oracle` is `tests/unit/native_assurance_oracle.py`; `gen` is
`tests/unit/native_direct_elf_vectors.cap`. V01–V13 are decoder vectors that this package adds in
`check_i03_vectors` (`py` lines 134–225); they pin today's behaviour and change none.

### 9.1 Byte-exact records

| ID | Vector | Status |
| --- | --- | --- |
| V01 | the 48 bytes of "integer 42 after two steps", written out in hexadecimal | existing: `py` 149–156 |
| V02 | the 53 bytes of an explicit trap at function 0, PC 0, name `main`, detail `x` | existing: `py` 157–164 |
| V03 | signed-64 values MIN, MAX, −1, 0, 1, 255, 256, −2^32 decode unchanged | existing: `py` 166–168 |
| V12 | the largest record, 1,136 bytes (name 1,024, detail 64), accepted | existing: `py` 207–211 |
| E01 | emitted: integer 42, two steps, both sentinels | existing: `py` 440–443 |
| E02 | emitted: void return after one step | existing: `py` 451–462 |
| E03 | emitted: MIN as a return value | existing: `py` 259 and 311; `gen` 78 |
| E04 | emitted: MIN, MAX, −1, 0 and ±3 results of five operators under five budgets (1,225 cases) | existing: `oracle` 12 and 49–71 |
| E05 | emitted: traps 1, 2, 6 and 8 with exact steps, PC and name, against the reference machine | existing: `py` 247–257 and 289–312 |
| E06 | emitted: trap 7 in a non-entry function (index 1, PC 1, 32 steps) | existing: `py` 476–485 |
| E07 | emitted: trap 2 in a non-entry function (index 1, PC 2) | existing: `py` 487–496 |
| E08 | emitted: function 0, PC 0, zero steps (fuel zero) | existing: `py` 452–462; decoder V08, `py` 188–189 |
| E09 | emitted: fuel exhausted before an instruction, against a trap that consumes its step | existing: `py` 248–255; `gen` 68–71 and 105 |
| E10 | emitted: the largest record (name 1,024 bytes, reason 64 bytes) | existing: `py` 257 and 293; `gen` 7 and 110 |
| M01 | emitted in record mode from source: 255 and 256 (raw mode only today, `py` 333) | missing |
| M02 | emitted: an explicit reason of exactly one byte | missing (decoder only, V02) |
| M03 | emitted: the whole tuple of a multi-function program compared with the reference machine by the generator, not with hand-written numbers | missing |

### 9.2 Mutations the consumer rejects

| ID | Vector | Status |
| --- | --- | --- |
| R01 | one bit changed in magic, version, kind, code, either location or either length of an integer return | existing: `py` 101–104 |
| R02 | every truncation of a 48-byte record; one trailing byte; 1,137 zero bytes | existing: `py` 105–106, 114–115 |
| R03 | a void return with a code, a value or a changed location | existing: `py` 107–113 |
| R04 | a trap with a changed code, a value or function index 1 of 1; PC 252; a detail on a trap that is not explicit; one byte short | existing: `py` 118–130 |
| V04 | kind 3 (reserved), 4 and 65,535, with and without a location | existing: `py` 170–175 |
| V05 | versions 0, 2 and 65,535 | existing: `py` 176–178 |
| V06 | a return whose location is zero in either field (the historical zero sentinel) | existing: `py` 180–184 |
| V07 | a trap carrying the sentinel in either field | existing: `py` 185–187 |
| V09 | trap codes 0, 3, 4, 5, 9, 10, 11 and `0xffffffff`; a detail on codes 1, 2, 6, 7 | existing: `py` 191–197 |
| V10 | a trap with no name; a trap with a value | existing: `py` 198–200 |
| V11 | a return with a code, a name or a detail | existing: `py` 201–205 |
| V12 | 1,137 bytes; a name of 1,025 bytes; a detail of 65; declared lengths that the bytes do not match; lengths of `0xffffffff`; an empty sink | existing: `py` 212–220 |
| M04 | a trap whose name is not the name of `function_index` in `P` | missing: the consumer accepts it today (F04) |
| M05 | a trap whose PC is at or past the end of its function but below 252 | missing: accepted today (F04) |
| M06 | a name that is not valid UTF-8, or contains a zero byte | missing: accepted today (F04) |
| M07 | an explicit trap with an empty detail, or one outside the reason grammar | missing: accepted today (F04) |
| M08 | `steps` above `maxSteps`; a return with zero steps | missing: accepted today (F04) |
| M09 | a sink holding a valid record followed by a second one | missing as a named vector (the length rule rejects it) |

### 9.3 Termination and transport

| ID | Vector | Status |
| --- | --- | --- |
| V13 | a canonical record with status 1, 70–74, 76, 77, 255 or a signal is rejected | existing: `py` 116–117 and 222–225 |
| T01 | descriptor 3 closed: status 76, nothing on standard output or error | existing: `py` 444–450 |
| T02 | sink full (`/dev/full`): status 76 | existing: `py` 444–450 |
| T03 | short write with part of the record left in the sink: status 76, 1 to 1,135 bytes | existing: `py` 317–325 |
| T04 | a rejected compilation replaces no executable and leaves no staging file | existing: `py` 432–439, 464 and 499 |
| T05 | nothing is written to standard output or standard error | existing: `py` 50 |
| M10 | a short write followed by writes that complete the record: status 0 | missing: needs the bounded-retry producer (F01) |
| M11 | `EINTR` 16 times then success; `EINTR` 17 times: status 76 | missing (F01) |
| M12 | a write that returns zero; a write that returns more than was asked | missing |
| M13 | a blocked write, ended by the launcher's deadline: no result | missing: needs a launcher (F02) |
| M14 | a process that writes a complete record and is then killed, or runs past the deadline | missing end to end (decoder: V13) |
| M15 | a sink that already holds a record from an earlier run | missing (F03) |
| M16 | an executable that writes more than 1,136 bytes is stopped by the host's limit, not by the reader | missing (F03) |
| M17 | no producer path emits kind 3 | missing as a test; true by inspection (`ccam_direct_record` is called with kinds 0, 1 and 2 only: lines 142, 388, 416 and 434) |

Of these vectors, V01–V13 were run for this package (§12). The emitted vectors (E, T) were not
run here: they need a built compiler, and CI runs them.

## 10. Proof relation

The HOL kernel in Capstan is the proof of record (RFC Amendment 2). I03 must satisfy, over an
encoder `encode` and a decoder `decode` defined on byte strings:

1. **Round trip:** `decode (encode r) = Accept r` for every outcome `r` of §3, and `encode` is
   total on the outcomes of a validated program within the ledger of §7.
2. **Canonical form:** `decode b = Accept r` implies `b = encode r`. So one outcome has one byte
   string, and `decode` is injective on what it accepts.
3. **Bounds:** `encode r` is at most 1,136 bytes, and `decode` reads no byte beyond the length it
   has checked.
4. **Agreement:** when the process exits with status 0, `decode (sink)` equals the reference
   machine's outcome and step count for the same program and budget. This is the terminal case of
   the simulation theorem between the native image and the machine model (I06 and I07; the
   end-to-end theorems of `docs/architecture/E2E-CALLS.md` state the machine side).
5. **No fabrication:** if the process does not exit with status 0 before the deadline, the
   consumer returns `NoResult`. If it exits with status 76, no outcome is claimed.
6. **Reservation:** `encode` never produces kind 3, and `decode` never accepts it.
7. **Write bound:** the producer's write loop ends within 1,152 attempts.

Not applicable here, with the reason: the deadline (§5.3) is a property of the host's clock and
scheduler, outside the machine model, so no theorem is stated about wall time; item 5 covers only
what the consumer does once the launcher reports an expiry. Noninterference is deferred (D-G1-4).

At G1 this relation is the specification. Proving it is G3.

## 11. Findings: where the candidate and the code disagree

| ID | Candidate (`G1-B03`) | Code today | Disposition proposed |
| --- | --- | --- | --- |
| F01 | bounded retry: 1,136 progress writes and 16 `EINTR` retries | one write; a short write or `EINTR` is status 76 (`ccam_direct_elf.cap` 70–91). The candidate itself calls this "a restricted profile, not claimed compliant" | freeze the bounds (§5.2). Decided (Q2): the single-write producer conforms as a restricted producer; a retrying producer is an optional G2 task |
| F02 | a launcher with a deadline, accepting only an exact canonical record | no launcher exists in Capstan. The only consumer is the Python test function `decode_record`, and the only deadline is `subprocess`'s 5-second timeout | freeze the rules (§5.3, §6); the launcher is a G2 task. Decided (Q3): the rules only are normative; 5 seconds is the harness's value |
| F03 | a fresh, exclusive sink whose size the host limits | the harness opens the sink with the shell's `3>file`, which truncates an existing file, reuses one path across cases (`py` 377) and reads the whole file before checking its length (`py` 51). Only T03 sets a host limit | §5.1 keeps the candidate's rule; G2 task |
| F04 | reject an index and name that disagree, a PC outside the function, invalid UTF-8, a wrong detail | the consumer checks none of these. It accepts any non-empty name, any PC below 252 whatever the function's length, any detail bytes on code 8 including none, and any step count. Probed directly on 9 December 2026 | §6 step 6 specifies the checks; vectors M04–M08; G2 task. No test was written to pin the acceptance |
| F05 | "unknown code" is rejected | the ABI table assigns codes 1–10, but the producer emits and the consumer accepts only 1, 2, 6, 7 and 8 | §4.4: five admitted, five assigned and not admitted |
| F06 | status 76 is "reserved for record transport failure" | true in record mode. But the assembler-backed profile exits with 76 for an output-limit trap (`ccam_native_x64.cap` 486–487; `tests/run.sh` 968), and with 77 for an output failure, the number raw mode uses for a failed result write | no conflict inside I03, which excludes both profiles (§1). A launcher must know which profile it started. Decided (Q5): left as it is for v0.1.0; the assembler-backed profile's output-limit status is renumbered when that profile next changes |
| F07 | the comparison is against "the same validated CCAM and budget" | the budget is narrower than CCAM.md §5: steps to 10,000,000, not 2^63−1, and a fixed depth of 16, not a configured `maxDepth`. The producer computes `steps` in 32 bits (`ccam_direct_elf.cap` 133–135), which is exact within that limit | §2 and §7 state the profile's limits; a larger budget is a new version |
| F08 | the sentinel is `0xffffffff`; the zero-sentinel prose is historical | agrees with the code. `NATIVE-RESULT-ABI.md` still says "zero function/PC sentinels" in §3.1 and "not implemented" in its status line | §4.1; the docs lane is asked to correct the record |
| F09 | "explicit reason 1/64 bytes", "0/256", "void" vectors | 64 bytes, void and MIN exist end to end; 1 byte, 255 and 256 exist only at the decoder or in raw mode | M01, M02 |
| F10 | (not in the candidate) | `CCAM-NATIVE-BACKEND.md` line 111 lists raw-mode statuses 70–73; the emitter also uses 74 for call depth (`ccam_direct_elf.cap` 463) | outside I03; noted for the docs lane |

## 12. What was run for this package

- `check_record_mutations()` in `tests/unit/native_direct_elf.py`, which now includes V01–V13: it
  passed (Python only; no compiler is needed).
- A direct probe of `decode_record` with the records of M04–M08, to confirm finding F04.
- `python3 -I scripts/changelog.py check`.

Not run: `make`, `tests/run.sh`, and the emitted vectors (E01–E10, T01–T05), which need a built
compiler. No behaviour was changed.

## 13. Decisions and acknowledgements required to freeze

Every question this contract raised is decided. Each line below is Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`),
where each answer is recorded as "Accepted as proposed"; the requirement is stated in the section
named.

- **Q1. Acknowledgement procedure.** The acknowledging party for every role is David or an outside reviewer he engages. The author of
  this contract, and any agent the author starts, must not acknowledge (Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`)).
  The same rule applies to the pending rows of WP1 and WP2.
- **Q2. The single-write producer (F01).** It conforms to I03 v0.1.0 as a restricted producer:
  it is within every bound and fails closed with status 76. A retrying producer is an optional G2
  task (§5.2).
- **Q3. The deadline's value (§5.3).** The rules are normative and no number is. 5 seconds is the
  conformance harness's value.
- **Q4. Codes 3, 4, 5, 9 and 10 (§4.4).** They keep their assigned numbers and are not admitted.
- **Q5. Status 76 in the assembler-backed profile (F06).** Left as it is for v0.1.0, as a
  separate profile outside I03. Its output-limit status is renumbered when that profile next
  changes, so that 76 then has one meaning across the native backends.

| Role | Who | Acknowledged |
| --- | --- | --- |
| Producer: Native | David, or an outside reviewer he engages (Q1) | pending |
| Producer: CCAM | David, or an outside reviewer he engages (Q1) | pending |
| Consumer: Formal | David, or an outside reviewer he engages (Q1) | pending |
| Consumer: launcher | David, or an outside reviewer he engages (Q1) | pending |
| Programme authority | David | D-G1-2 taken, 6 December 2026; Q1–Q5 decided, 9 December 2026; acknowledgements and freeze pending |

No acknowledgement is recorded by this package. Its author prepared the contract and is not
recorded as acknowledging for any role. When the rows are acknowledged, the freeze is recorded in
`G1-DECISION-LEDGER.md` (X03 resolved by D-G1-2 and §4.3; X10's wall-time part by §5.3) through the
docs lane, as for WP1 and WP2, which made no ledger entry of their own.
