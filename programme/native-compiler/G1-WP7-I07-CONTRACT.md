# G1 WP7: interface I07, certificates, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, re-grounded for the G1 close on 23 December 2026, awaiting
  acknowledgement by David or an outside reviewer he engages, under the G1 action plan
  (`G1-ACTION-PLAN.md`). David decided finding R2 of the re-grounding section on 23 December 2026,
  with WP6's R1: I07 v0.1.0 freezes the certificate class (schema and validator), not the #871
  instance, and gains the position-independent open-field kind now (G1-C7, G1-C6). Still unmet:
  the acknowledgements, and the conditions of `G1-DECISION-RECORD.md` §6, among them I06 frozen
  first. David's decisions on every question this
  contract raised are written in (§14; the record is `G1-OPEN-DECISIONS-PROPOSED.md`). It becomes
  frozen when the acknowledgements in §14 are recorded, by David or an outside reviewer he
  engages; until then nothing here is normative. It is stacked on WP6 (I06, `G1-WP6-I06-CONTRACT.md`): a certificate binds the exact
  bytes of an I06 executable.
- **Author:** Claude (review session, native-programme sub-agent).
- **Interface:** I07, the record that binds one executable to its source, compiler, profile, budget
  and evidence, and the decision of the validator that checks that record (architecture RFC §6.2
  and §12; `INTERFACE-CONTROL.md`, "Optimisation/certificate and exact artifact binding"). It
  replaces the I07 half of the candidate `G1-I06-I07-CONTRACT.md`.
- **Producers:** Formal (the theorem and its checker), Native (the artifact and its record).
  **Consumers:** Security, and whoever relies on a certified executable.
- **Grounding:** first grounded at `main` commit `70d66f35`; re-grounded at `main` commit
  `66ea208b` and at integration train 4's head `1a4204ec` (23 December 2026; see the re-grounding
  section). Paths and line numbers are those of `66ea208b`. The only
  certificate-like object in the repository is the #871 evidence record and its theorem, so this
  contract is illustrated by that first instance. The instance does not define the class: its
  bytes, addresses, open fields and theorem constants are those of the current emitter, and it
  is to be re-pinned when the code generator's shape is final (decision Q1, §14). Where the candidate and the code disagree, §12
  records it as a finding; nothing was chosen silently.

## 1. Version and identity

This contract is **I07 v0.1.0**. It has one certificate class, the **artifact-slice certificate**:
a statement about a named range of bytes of one executable, with everything it rests on recorded
beside it. The class is defined by §2 to §8 and §11, and **I07 v0.1.0 freezes the class**: the
record schema and the validator's rules, not any instance [G1-C7, David, 23 December 2026]. Its first and only instance today
is #871, an instance to be re-pinned, not the definition. **#871 is stale** (re-grounding R1): its
compiler digests no longer match `main`, and the validator refuses it on train 4. It is not cited
as current evidence of anything, the I06/I07 binding included; re-pinning it and re-proving its
theorem are G2 work [G1-C7, David, 23 December 2026]:

| Part | Where | Added by |
| --- | --- | --- |
| The record | `verification/artifacts/a871/EVIDENCE.json` | #876 |
| The pinned source | `verification/artifacts/a871/checked_add.cap` | #876 |
| The theorem | `lib/hol/x64enc_eval_tests.cap`, over `lib/hol/x64enc.cap` and `lib/hol/x64enc_eval.cap` | #882 |
| The record's validator | `tools/artifact_evidence.py` | #876, extended by #882 and #879 |

The artifact of an I07 v0.1.0 certificate is a conforming I06 v0.1.0 executable, a static-pie
image (WP6 §3.0) [G1-C6, David, 23 December 2026]. #871's artifact is a layout-P image in the present fixed-address form
(`capstan native --x64`; WP6 §3.2), which does not conform to I06 v0.1.0, so the instance cannot
be `accepted` under v0.1.0 as it stands (§3.3, §8.3).

Outside I07 v0.1.0:

- certificates for optimisation passes and pass chains. The candidate specifies them; the
  compiler has no optimisation pass and emits no compilation trace (`docs/assurance/NATIVE-BACKEND-ASSURANCE.md`
  §1 "Certified: not met"; finding F02). A pass certificate is a later version;
- signatures, trust roots and provenance attestations. They authenticate who made a claim, not
  whether it is true (RFC §12), and are the release pipeline's concern;
- noninterference (decision D-G1-4);
- a fallback compilation. v0.1.0 has no optimised path to fall back from. No unsupported profile
  is ever substituted for the one a certificate names (X12).

A change to any field, digest rule, result or bound below is a new I07 version.

## 2. Inputs and outputs

- **Input to the validator:** the record; the files it names (source, compiler, runtime); a
  compiler with which to rebuild the artifact, or the artifact's bytes; and the theorem.
- **Output of the validator:** exactly one result from this closed list.

| Result | Meaning | Certifies |
| --- | --- | --- |
| `accepted` | every check of §5 passed | yes, and only what §9.1 says |
| `rejected` | a check of §5 failed: the record, the artifact or the theorem is not what the record says | no |
| `unknown` | the validator could not complete a check for a reason that is not a verdict: a file could not be read, the compiler could not be run, the record uses a version or field the validator does not know | no |
| `timeout` | the validator's deadline expired (§7) | no |
| `over_budget` | a parse, work or memory limit of §7 was reached | no |

Only `accepted` certifies. The other four are never reported as `accepted`, never retried into
`accepted` by relaxing a limit, and never replaced by a certificate for other bytes. A consumer
treats all four as "not certified" (X12). They are kept distinct so that a host failure is not read
as evidence against the artifact, nor a rejection as a host failure.

Hints from the producer (the symbol map, the open-field list, the build command) are untrusted: the
validator re-derives or checks each one (§5).

## 3. Record schema

The record is one JSON object, UTF-8. §3.1 lists the fields of the first instance, which v0.1.0
keeps with their names. §3.2 lists what v0.1.0 requires and the first instance lacks. The values
quoted from the instance (its sizes, addresses and counts) are the current emitter's at the
grounding commit. They are not part of the contract and change when the instance is re-pinned.

### 3.1 Fields present in the first instance

Line numbers are those of `EVIDENCE.json`.

| Field | Content | Line |
| --- | --- | ---: |
| `issue` | the tracking issue, `#871` | 2 |
| `status` | one sentence on what the record is | 3 |
| `source.path`, `source.sha256` | the pinned source file and its digest | 4–7 |
| `compiler.revision` | the 40-digit commit that first holds the compiler and runtime used | 9 |
| `compiler.note` | free text: the history of re-pins | 10 |
| `compiler.native_cap.path`, `.sha256` | `compiler/native.cap` and its digest | 11–14 |
| `compiler.runtime.path`, `.sha256` | `lib/native/rt.cap` and its digest | 15–18 |
| `build.command` | the exact command, run from the repository root | 21 |
| `build.driver`, `build.path_spelling` | which spellings of the command reproduce the digest (#879) | 22–23 |
| `build.host` | `Linux x86-64` | 24 |
| `artifact.sha256`, `artifact.size` | the digest and length (201,848 bytes) of the whole executable | 27–28 |
| `artifact.exit_status` | the status the artifact exits with (2) | 29 |
| `covered.symbol` | the function the certificate is about, `f` | 32 |
| `covered.start`, `covered.end`, `covered.length` | its address range, `0x400f94` to `0x40106d`, 217 bytes | 33–35 |
| `covered.bytes`, `covered.sha256` | those bytes in hexadecimal, and their digest | 36–37 |
| `covered.range_rule` | how the range is found: from the symbol's address in the map to the next symbol's | 38 |
| `open_fields[]` | each 4-byte field the model leaves open (§3.3) | 40–93 |
| `assumptions[]` | what the statement rests on outside the logic (§8.3) | 94–101 |
| `path_note` | which path this artifact's execution takes | 102 |
| `not_claimed[]` | what the certificate does not say | 103–107 |
| `check` | the command that validates the record | 108 |

### 3.2 Fields v0.1.0 requires and the first instance lacks

| Field | Content | Finding |
| --- | --- | --- |
| `schema` | the string `I07/0.1.0`; a validator returns `unknown` for any other | F03 |
| `profile` | the I06 contract version and layout (`I06/0.1.0`, layout `P`), and the digest of the frozen contract file that defines it | F04 |
| `budget` | the execution budget the statement holds under, as explicit numbers, and the validator's own limits (§7), always recorded. A certificate always states a budget: there is no `none` (decision Q2, §14) | F04 |
| `statement` | the exact theorem statement the certificate rests on, as text, and the file and test that prove it | F05 |
| `checker` | the identity of what checked the theorem: the digest of `lib/hol/kernel.cap`, and the digests of the definitions the statement uses | F06 |
| `validator` | the digest of the record's validator | F06 |
| `result` | absent from a record; a result belongs to a validation run, not to the record | — |

The first instance has `build.host` where `profile` is required, no budget of any kind, the
statement only as a comment and a test in another file, and no checker or validator identity.

### 3.3 Open fields

An open field is four bytes of the covered range that the model does not determine and that the
certificate's statement takes as a parameter. Each has an `offset` from `covered.start`, a `kind`,
a `meaning`, and by kind:

| Kind | Further fields | The validator checks |
| --- | --- | --- |
| `rel32` | `target_symbol` | the displacement, from the end of the field, reaches the base-relative offset the map gives that symbol (WP6 §4, rel32) |
| `riprel32` | `target_offset`, `data_hex` | the displacement, from the end of its instruction, reaches `target_offset`, a base-relative offset inside a data segment, and the image holds `data_hex` there (WP6 §4, riprel32) [G1-C7, David, 23 December 2026] |
| `immediate` | `value` | the field holds `value`, and `value` is not an address |

These three kinds are a closed list. The **position-independent** kind `riprel32` replaces the
first instance's `data_address` (an absolute `imm32` naming a data address at a fixed load
address), which is not a kind of I07 v0.1.0: under I06 v0.1.0 no image holds an absolute address
(WP6 §3.0 item 3), and a record that names one is `rejected` [G1-C7, David, 23 December 2026]. Every address a record or a
statement names (`covered.start`, `covered.end`, a target, a theorem parameter) is an offset from
the load base, never an absolute address.

The kind is not taken from the record: the validator derives it from the bytes before the field
and refuses a record that says otherwise (`tools/artifact_evidence.py` lines 105–120 and 173–176
do this today for the three kinds of the first instance; deriving `riprel32` is not implemented).
The first instance has eight open fields, 32 of the 217 bytes: two `rel32`, four `data_address`
and two `immediate`; its four `data_address` fields have no conforming counterpart until it is
re-pinned against a static-pie image.

### 3.4 Digests

Every digest in an I07 v0.1.0 record is a SHA-256 that is **domain-separated and framed**
(decision Q3, §14): what is hashed begins with a versioned tag that names the kind of thing
hashed and carries its length unambiguously, so that the same bytes are never a valid digest of
two kinds of thing. A digest is written as 64 lowercase hexadecimal digits, in a field whose name
says what was hashed.

The first instance does not do this: it has the plain SHA-256 of one file's or one range's exact
bytes, told apart only by the field it stands in (`artifact_evidence.py` lines 44–46, 150 and
158; finding F07). Every digest in it changes when it is re-pinned, which it must be for the new
code shape in any case. The exact tags and the framing encoding are not yet written down; fixing
them is part of that re-pin (a G2 task).

A digest binds bytes. It says nothing about what the bytes mean.

The record itself has no digest and nothing refers to it by one. A certificate is identified in
v0.1.0 by the digest of the record file's bytes at a named commit.

## 4. What a certificate binds (X12)

X12 requires that the version, the source, the checked program, the validated CCAM and the native
artifact are bound together, and that no unsupported profile is substituted. For v0.1.0:

| Bound item | How | In the first instance |
| --- | --- | --- |
| Source | `source.sha256` | yes: checked (`artifact_evidence.py` lines 264–269) |
| Compiler | `compiler.revision`; the digests of `native.cap` and `rt.cap` | partly: the two digests are checked; the revision is not checked against anything, and the front end (`compiler/ast.cap`, `lexer.cap`, `parser.cap`, `checker.cap`), `compiler/main.cap` and the compiler binary are not in the record (finding F08) |
| Checked program (I01) | the snapshot digest of WP2 | no: layout P's compiler has no snapshot object |
| Validated CCAM (I02) | the program digest | no: layout P does not lower through CCAM (WP6 §1). The statement names a `cap_sem` tree instead, produced by `tools/e2e_tree.cap` |
| Profile | `profile` (§3.2) | no: a host string only |
| Budget | `budget` (§3.2); always stated, never `none` | no |
| Artifact (I06) | `artifact.sha256` and `artifact.size` | yes: the artifact is rebuilt and its digest compared (line 150) |
| Covered range | `covered.*` | yes (lines 152–159) |
| Statement | `statement` (§3.2) | by constants only: the validator compares the theorem file's byte constant, tree, parameters and statement text with the record (lines 214–256) |
| Checker and validator | `checker`, `validator` (§3.2) | no |
| Symbol map | by the rebuild that also produces the artifact | yes, in the same build (lines 49–67); the map is not stored or digested |

A certificate for one artifact is never evidence for another. The validator refuses a record whose
artifact digest differs (line 150), and also refuses a changed artifact presented with a record
whose digest was updated to match it, because the covered bytes and the model still disagree
(lines 300–305).

Source maps and symbol names are attribution, not semantics: a wrong name cannot make a false
statement true, but the first instance finds the covered range *through* the map (`covered.range_rule`),
so there the map is load-bearing and must be the one the same build produced (finding F09).

## 5. The validator's checks, in order (failure priority)

The first failing step decides the result. Steps marked *today* are what `tools/artifact_evidence.py`
does; the others are required by v0.1.0 and not implemented.

| Step | Check | On failure | Today |
| ---: | --- | --- | --- |
| 1 | the record is read within the limits of §7 and parses as one JSON object with no duplicate key | `over_budget`, `unknown` (unreadable) or `rejected` (malformed) | parsed with `json.load`, which keeps the last of two duplicate keys and has no size limit (lines 261–262) |
| 2 | `schema` is `I07/0.1.0`; every required field is present; no unknown field | `unknown` (other version) or `rejected` | not done: a missing field raises a Python error; unknown fields are ignored |
| 3 | the profile and budget are the ones the validator was asked to certify for | `rejected` | not done |
| 4 | the source, compiler and runtime files have the recorded digests | `rejected` | lines 264–269 |
| 5 | the artifact, rebuilt by the recorded command or supplied, has the recorded digest and size | `rejected`; `unknown` if the compiler cannot be run | line 150; the size is not compared; a failed build raises (lines 57–58) |
| 6 | the covered range is where the record says, with the recorded bytes and digest | `rejected` | lines 152–159 |
| 7 | open fields: no duplicate, each inside the range, each of its derived kind, each resolving as recorded | `rejected` | lines 164–193 |
| 8 | the model leaves open exactly the recorded offsets and agrees with every other covered byte | `rejected` | lines 194–203, by running the model outside the logic |
| 9 | the theorem's constants and statement are the record's | `rejected` | lines 214–256 |
| 10 | the theorem is proved by the checker of record, with no hypotheses, within the limits of §7; it has been replayed by the independent checker and is listed in the key-theorem manifest (decision Q5, §14) | `rejected` (not proved, not replayed or not listed), `timeout`, `over_budget` | separate: `tests/run.sh` proves it in the HOL shards (library `x64enc_eval`, listed at line 118 and run by `hol_run`, lines 127–130); the validator does not run or await it. The theorem is not replayed and not in the manifest (finding F12) |
| 11 | the validator can fail: a changed covered byte, a changed byte with a matching digest, a downgraded field, a duplicated field, a stale digest, a theorem about other bytes and a changed parameter are each refused | `unknown` (the validator is not sound enough to trust) | lines 277–324 |

Today's validator has two outcomes, exit status 0 and 1, and an uncaught Python error also ends
with status 1. So `rejected`, `unknown` and a crash are one status, and `timeout` and `over_budget`
do not exist: no call in the tool has a time limit (lines 55, 128 and 135). Finding F10.

Steps 4 to 9 accumulate their errors and print all of them (lines 325–328); the result is still
`rejected`. A diagnostic names the check and the two values compared. It does not print the source
or the artifact's bytes beyond the digests and offsets involved.

## 6. Conditions

### 6.1 Preconditions

1. The artifact is an I06 v0.1.0 executable of the layout the record's `profile` names. In v0.1.0
   the image validator's acceptance (WP6 §5) is a precondition, not something the certificate
   proves. Nothing checks it for the first instance (finding F11).
2. The build is reproducible in the sense of WP6 §8.2: the recorded command, run from the
   repository root at the recorded compiler, gives the recorded digest (#879).
3. The files the record names are read from one checkout, at one commit.

### 6.2 Postconditions

- **`accepted`:** the statement of §9.1 holds of the bytes whose digest is `artifact.sha256`, under
  the record's assumptions and the trust basis of §8, for the profile and budget recorded.
- **Any other result:** nothing is certified. The artifact may still be correct.
- **Stability:** the same record, files and compiler give the same result. A change to the
  compiler or the runtime changes the artifact's digest, so the record is re-pinned or it is
  `rejected` as stale; a stale record is never `accepted`.
- **No widening:** acceptance of one artifact says nothing of another function, source, compiler
  revision, layout or target (`EVIDENCE.json` lines 103–107).

## 7. Bounded resource ledger

The validator's limits are its own. They are not guest fuel, are not in the executable's budget,
and cannot be exchanged for steps (X10).

| Resource | v0.1.0 | Today |
| --- | --- | --- |
| Record file | at most 1 MiB (decided, Q4) | no limit; the first instance is 7,167 bytes at `66ea208b` |
| Open fields | at most 4,096, each 4 bytes (decided, Q4) | no limit; 8 |
| Covered range | at most the code of one I06 image | 217 bytes |
| Artifact | the I06 ceiling of its layout (WP6 §7) | 201,848 bytes; read whole |
| JSON nesting | at most 8 levels (decided, Q4) | Python's default |
| Build of the artifact | a deadline set before it starts | none (line 55) |
| Model evaluation (step 8) | a deadline | none (lines 128 and 135) |
| Proof of the theorem (step 10) | a wall-clock deadline and a peak-memory limit, both recorded in `budget`; by default 40 minutes and 6 GB (decided, Q4) | none for this theorem. It takes about 14 minutes (`changelog.d/lane-hol-x64enc-871.md`); `tests/run.sh` runs it with no limit (`hol_run`, lines 127–130), and `ci.yml` sets no job timeout |
| Counterexample output | bounded: at most eight offsets per message | lines 197–198 |
| Recursion | none in the validator | none |

The repository has one harness that enforces such limits and reports them distinctly:
`tests/hol_replay_budget.py`, which fails a replay that exceeds its minutes ("over the time
budget") or its peak memory ("over the memory budget"). `tests/run.sh` applies it, with 6 GB and 40
minutes, to the replay of theorems 1 to 6 in the full run (line 1920), not to the #871 theorem.

The numbers in the v0.1.0 column that have no counterpart today (1 MiB, 4,096 fields, 8 levels) are
the contract's limits, and the proof of a certificate's theorem has by default 40 minutes and 6 GB,
the values `tests/hol_replay_budget.py` is run with (decision Q4, §14). The other deadlines' values
are left to the validator's configuration. Every limit a validation ran under is recorded in
`budget`.

## 8. Security metadata and the validator's trust basis

### 8.1 What is trusted

An `accepted` result for the first instance rests on all of the following. None is proved correct.

| # | Trusted item | Why it is trusted | Reduced by |
| ---: | --- | --- | --- |
| 1 | The HOL kernel, `lib/hol/kernel.cap`: ten rules, definitions, and three axioms (eta, choice, infinity) | on inspection, like HOL Light's (`docs/architecture/HOL-KERNEL.md` "It is not itself proved") | forged theorems are refused by the compiler (`tests/run.sh` lines 1803–1836); an independent replay checker exists (`lib/hol/replay.cap`) but is **not** applied to this theorem (finding F12) |
| 2 | The Capstan compiler, C compiler and runtime that compile and run the kernel | the kernel is a Capstan program | `HOL-KERNEL.md` "Circularity" |
| 3 | The definitions the statement uses: `ENC`, `ENCI`, `REL32`, `FNC`, the model compiler and the machine model | a theorem means what its definitions say | they are readable in `lib/hol/x64enc.cap` and the libraries under it; the #871 statement is **not** in the key-theorem manifest that pins such closures (`docs/architecture/KEY-THEOREMS.md`; finding F12) |
| 4 | The test that states the theorem: the term parser, the comparison of the proved statement with the intended one, the check for no hypotheses, and the conversion of the result to hexadecimal (`x64enc_eval_tests.cap` lines 18–33 and 51–66) | ordinary Capstan code | small; readable |
| 5 | `tools/artifact_evidence.py`, Python and its `hashlib`, `json` and `struct` | it performs every binding of §4 | its own negative controls (step 11) |
| 6 | `tools/e2e_tree.cap` with the compiler's lexer and parser, which turn the source into the tree the statement names | unverified | the model's code is compared with the artifact's bytes (step 8) |
| 7 | SHA-256 | collision resistance | — |
| 8 | That the processor reads the covered bytes as the instructions `ENC` encodes | an ISA reading of `native.cap`'s templates, outside the logic (`x64enc.cap` lines 28–30) | — |
| 9 | The loader, the kernel and the rest of the image, as the record's assumptions state them (§8.3) | assumed | — |

**Not trusted:** the native compiler, for the covered bytes. It produced them, and the certificate
checks them; it is not believed because it emitted a record. For every other byte of the image it
*is* trusted, through item 9.

### 8.2 Security properties of the interface

- A certificate is always public in v0.1.0 (decision Q6, §14): it holds the source's digest and
  path, the covered bytes and addresses.
  The first instance's source is public. A certificate for a private source would disclose 217
  bytes of its code and the strings its open fields name; v0.1.0 makes no provision to redact them.
- The validator runs the recorded build command's fixed form (`capstanc native -o … --rt … --map …
  --root .`, lines 55–56), never a command string taken from the record: `build.command` is
  documentation. The three file paths, however, are taken from the record and joined to the
  repository root with no check that they stay inside it (lines 264–271); v0.1.0 requires that
  they do (finding F16).
- Approval of a certificate (who accepts it, and for what release) is separate from its validity
  and is not part of I07.
- No noninterference claim is made (D-G1-4).

### 8.3 Assumptions

The loader assumption of every I07 v0.1.0 certificate is stated relative to the load base, as
I06 states it (WP6 §8.1 and §10 item 4): the image is mapped at a base `B` chosen at random for
the execution, each segment at `B` + its address, and start-up has applied the image's relative
relocations and sealed `PT_GNU_RELRO` before the covered code runs. No certificate assumes a
fixed load address [G1-C7, David, 23 December 2026].

The first instance's assumptions, recorded in `EVIDENCE.json` lines 94–101, are those of the
present fixed-address form. Assumption 1 no longer holds under I06 v0.1.0, and the re-pin restates
them relative to the load base:

1. the loader maps the code segment at `0x400000` from file offset 0 and the data at `0x10000000`,
   and applies no relocation;
2. `f` is entered at its map address with a return address on the stack, and `rbp`, `rsp` and the
   stack limit are as the runtime's start-up code sets them;
3. the frame descriptor and the words at the data base are set by the runtime before `f` runs;
4. `rt_panic` does not return;
5. `rt:stack_overflow` does not return into `f`;
6. the covered slice is `f` alone.

## 9. The #871 theorem: what it proves and what it does not

This section describes the one instance, as it stands at the grounding commit. It is stale
(re-grounding R1) and is not cited as current evidence [G1-C7, David, 23 December 2026]. Its 217 bytes at
`0x400f94`, its eight open fields and the theorem's constants are what the current emitter
produces for this source. They are not requirements of I07. When the code generator's shape is
final and theorems 4 to 6 are re-proved, the instance is re-pinned and these values change; the
class and its rules (§2 to §8, §11) do not.

### 9.1 What it proves

The statement, proved in the kernel with no hypotheses (`x64enc_eval_tests.cap` lines 51–66):

```
|- ENC 4198292 4351569 (\k. 268441176) (\k. 268441152) (\k. 7) 4207335
       (FNC (n2w 268441208) (n2w 268435456) (n2w 4176) 4351569 3 TREE 0)
   = [85; 72; 137; 229; ...]        (217 numerals)
```

In words: take the instruction list that the model compiler `FNC` gives for `TREE` (three
variables); encode it with the in-logic encoder `ENC`, placed at address 4198292 (`0x400f94`), with
the stack-overflow stop at 4351569 (`0x426651`), `rt_panic` at 4207335 (`0x4032e7`), the panic's
message word 268441176 (`0x10001658`), CWE word 268441152 (`0x10001640`) and line 7, the frame
descriptor at 268441208 (`0x10001678`), the data base 268435456 (`0x10000000`) and the stack-limit
offset 4176 (`0x1050`). The result is exactly that list of 217 numbers.

Both sides are closed terms, so the theorem is a computation carried out by inference: it says that
two fixed expressions are equal. `TREE` is the constant `A871_TREE` (line 15) and the 217 numbers
are the constant `A871_BYTES` (line 16).

What follows from the theorem *together with* an `accepted` validation, under the trust basis of
§8.1:

- `A871_BYTES` are the 217 bytes at `0x400f94`–`0x40106d` of the file whose SHA-256 is
  `b6773be4…2b390`, built from the source whose SHA-256 is `e3c847df…4796f` (validator steps 4–6
  and 9; executed, not proved);
- `TREE` is the tree `tools/e2e_tree.cap` gives for `f` in that source (step 9; executed);
- so the production compiler's bytes for `f` equal the encoding of the model compiler's code for
  `f`, for all 217 bytes, with the 32 open bytes taking the values they have in the artifact.

`ENC` is guarded: an operand the processor would read differently from the model (an immediate
that does not sign-extend back, an uninterpreted condition code, a jump outside the list) encodes
to the impossible byte 256, so the equation can only fail on a form the encoder does not model
(`x64enc.cap` lines 19–26).

### 9.2 What it does not prove

1. **Nothing about behaviour.** The theorem equates two byte lists. That the model compiler's code
   computes what the source means is a different theorem (theorem 6, `lib/hol/fn_correct.cap`),
   stated over a list of model instructions (`AT code k (FNC …)`), not over bytes in memory.
2. **Not that the processor executes these bytes as those instructions.** That link, from `ENC`'s
   bytes to the model machine's instructions, is outside the logic (§8.1 item 8). So the two
   theorems are not composed into one statement about the artifact's execution.
3. **Not that the bytes are the artifact's.** No digest and no file appears in the theorem. The
   link from `A871_BYTES` to the file is made by `tools/artifact_evidence.py`, in Python.
4. **Not that `TREE` is the source.** The conversion is unverified code.
5. **Not what the open fields mean.** The eight open fields are parameters, given the artifact's
   own values. That `0x4032e7` is `rt_panic` and that the words at `0x10001658` spell the message
   is checked by the Python tool against the symbol map and the data; that `rt_panic` does not
   return is an assumption.
6. **Nothing about the other 201,631 bytes:** `main`, the runtime, the start-up code, the
   collector, the data, the ELF header. Nor that the image is a valid I06 image.
7. **Nothing about other inputs or paths.** `f` has no inputs; this artifact takes the normal path
   and returns 2. The overflow sequence is among the covered bytes and is never executed here
   (`EVIDENCE.json` line 102).
8. **Nothing about any other function, source, compiler revision, layout or target**, and nothing
   about the compiler in general.
9. **Not independently re-checked.** The proof is checked by the kernel that produced it. The
   separate replay checker replays theorems 1 to 6 only.
10. **No profile, no budget, no deadline.** The theorem and its record bind neither, and its proof
    runs with no time or memory limit.

### 9.3 Standing of the instance today

- The theorem is re-proved on every run of the HOL shards (`tests/run.sh`, library
  `x64enc_eval`, listed at line 118 and first in `HOL_FIRST`, line 122).
- The validator is to run nightly and at each release until the code shape is final, and then on
  every merge train (decision Q7, §14). In addition, it runs on **every pull request that changes
  a covered artifact**, so that no drift can pass silently [G1-C7, David, 23 December 2026]. A covered artifact is any file
  whose digest a current certificate record binds (its source, `compiler/native.cap`,
  `lib/native/rt.cap`, and the other compiler files the record must bind, §4), the record itself,
  the file that states its theorem, the definitions the theorem uses, and the validator. Such a
  pull request either re-pins the record and the theorem, or fails. Building this check is a G2
  obligation that blocks the G2 gate [G1-C8, David, 23 December 2026]. Today none of these runs, as the next point says.
- The record's validator is run by nothing: no line of `tests/run.sh`, the `Makefile`, `scripts/`
  or `.github/workflows/` calls `tools/artifact_evidence.py` (still so at `66ea208b`). #876 left the CI target open because
  the artifact's digest changes with every change to the compiler or the runtime, and issue #871's
  criterion "a reproducible CI target" is unchecked. So between hand runs, nothing detects a record
  that has gone stale or a theorem whose constants no longer match an artifact (finding F01).
- This package adds `tests/unit/artifact_evidence_record.py`, which needs no compiler and so can
  run everywhere: it checks the record's shape and self-consistency, the source's digest, and that
  the theorem's byte constant and first parameter are the record's. It cannot detect a stale
  record and does not replace the validator.

## 10. Vectors

Each vector is **existing** (with its file and line) or **missing**, in which case it becomes a G2
task. `tool` is `tools/artifact_evidence.py`; `rec` is `tests/unit/artifact_evidence_record.py`,
added by this package and run by `tests/run.sh` line 2398. A vector in `tool` exists as code but
runs only when the tool is run by hand (finding F01).

### 10.1 Accepted

| ID | Vector | Status |
| --- | --- | --- |
| A01 | the first instance: record, rebuilt artifact, model and theorem constants agree | existing in `tool` 259–332; not run by CI. **Fails** on train 4's head, and the record's compiler digests already differ on `66ea208b` (re-grounding R1). Not current evidence until re-pinned and re-proved (G2) [G1-C7, David, 23 December 2026] |
| A02 | the record is well-formed and self-consistent, the source has its digest, and the theorem's bytes and start address are the record's | existing: `rec` 41–96 and 106 |
| A03 | the theorem is proved with no hypotheses and its result is `A871_BYTES` | existing: `lib/hol/x64enc_eval_tests.cap` 35–67, run by `tests/run.sh` (lines 118 and 127–130) |
| A04 | the artifact is reproduced from another checkout and other spellings of the command | existing for the same source shape: `tests/unit/native_path_names.py`, `tests/run.sh` 1982 |

### 10.2 Rejected: substitution and mutation

| ID | Vector | Status |
| --- | --- | --- |
| B01 | one covered byte of the artifact changed | existing in `tool` 293–299 |
| B02 | the same change with the record's artifact digest updated to match (a valid-looking record for different bytes) | existing in `tool` 300–305 |
| B03 | a stale record: a wrong artifact digest | existing in `tool` 321–324; observed for the real record on train 4 (re-grounding R1) |
| B04 | an open field downgraded to a plain immediate | existing in `tool` 306–316 |
| B05 | an open field listed twice | existing in `tool` 317–320; `rec` 125–126 |
| B06 | a theorem about other bytes | existing in `tool` 277–282; `rec` 160–164 |
| B07 | a theorem with one parameter changed | existing in `tool` 283–292 |
| B08 | a covered byte changed in the record; a shortened range; a moved end address | existing: `rec` 115–123 |
| B09 | overlapping open fields; a field outside the range; a missing field; an unknown kind; a `rel32` with no target | existing: `rec` 128–141 |
| B10 | a record with no assumptions; a 63-digit digest; an upper-case digest | existing: `rec` 143–150 |
| B11 | a changed source file | existing: `rec` 165–166; in `tool` by step 4, with no negative control |
| M01 | a changed `compiler/native.cap` or `lib/native/rt.cap` with an unchanged record | missing as a control (step 4 would refuse it) |
| M02 | a different compiler binary that gives the same `native.cap` digest | missing: not bound (F08) |
| M03 | a record with a duplicate JSON key, an unknown field, or a missing required field | missing: accepted or a crash today (step 1 and 2) |
| M04 | a record for another profile or layout, or with another budget | missing: no such field (F04) |
| M05 | a record with another `schema` version: `unknown`, not `rejected` | missing (F03) |
| M06 | a symbol map from another build | missing (F09) |
| M07 | a theorem proved from a changed definition of `ENC` or `FNC` | missing: no checker identity (F06) |
| M08 | a statement with a hypothesis, or proved for a different tree | partly existing: `x64enc_eval_tests.cap` 58 and 63 assert it for the true theorem; no negative control |
| M09 | pass omission, reordering and duplication; an invalid trap removal, an effect reorder, a fuel change | not applicable to v0.1.0: there are no passes (F02) |

### 10.3 Unknown, timeout and over budget

| ID | Vector | Status |
| --- | --- | --- |
| M10 | the compiler cannot be run: `unknown`, distinct from `rejected` | missing: a Python error with status 1 today (F10) |
| M11 | the record file is unreadable or is not JSON: `unknown` or `rejected` as §5 says | missing |
| M12 | the proof exceeds its deadline: `timeout`, and nothing is certified | missing for this theorem; the mechanism exists for the replay (`tests/hol_replay_budget.py` 20–24 and 33–35) |
| M13 | the proof exceeds its memory limit: `over_budget` | missing for this theorem; the same harness, lines 38–40 |
| M14 | a record of more than 1 MiB, or with more than 4,096 open fields: `over_budget` | missing |
| M15 | after `timeout`, a rerun with a longer deadline is a new validation with its budget recorded, never a silent retry | missing |
| M16 | a record whose `source.path` is absolute or leaves the repository: `rejected` before any file is opened | missing (F16) |

Of these vectors, A02 and those in `rec` were run for this package (§13). `tool` and the theorem
were not run here: they need a built compiler, and the theorem about fourteen minutes.

## 11. Proof relation

The HOL kernel in Capstan is the proof of record (RFC Amendment 2). For I07 the relation has two
parts.

**The certificate's statement** (per instance): a theorem of the kernel, with no hypotheses, whose
statement is the one in the record, replayed by the independent checker and listed in the
key-theorem manifest (decision Q5). For the first instance it has the form of §9.1:
`ENC params (FNC params tree 0) = bytes`, where `ENC` and `FNC` are today's encoder and model
compiler; the statement of a re-pinned instance follows the definitions the re-proof uses.

**The validator** (once): over a decoder `decode` for records and a function `validate`:

1. **Canonical records:** `decode b = Accept r` implies that `b` is the one encoding of `r`; a
   duplicate key, an unknown field or an unknown version is not accepted.
2. **Binding:** if `validate` returns `accepted` for record `r` and files `F`, then every digest
   in `r` is the SHA-256 of the corresponding bytes in `F`, the covered bytes are the bytes of the
   artifact at the covered range, and the statement's constants are those bytes and the record's
   open-field values.
3. **Closed results:** `validate` returns exactly one of the five results of §2, and returns
   `accepted` only if every step of §5 passed within the limits of §7.
4. **Monotonic refusal:** changing any bound byte of the artifact, the source or the record, with
   everything else fixed, never turns another result into `accepted`.
5. **Termination:** `validate` ends within its limits; when a limit is reached the result is
   `timeout` or `over_budget`.

Towards a statement about execution, three further links are needed and none exists: the decoding
of `ENC`'s bytes as the model machine's instructions; the composition with theorem 6; and the load
relation of WP6 §10 item 4. They are I06 and E01 obligations and are listed in §9.2 so that the
first instance is not read as having them.

Not applicable here, with the reason: SHA-256's collision resistance is an assumption, not a
theorem; the pass-preservation relations of the candidate (outcome, trap order, effects, fuel) have
no subject in v0.1.0, which has no passes; noninterference is deferred (D-G1-4).

At G1 this relation is the specification. Proving it is G3; the validator today is a Python
program and is proved in no sense.

## 12. Findings: where the candidate and the code disagree

| ID | Candidate (`G1-I06-I07`, I07 half) or plan | Code today | Disposition proposed |
| --- | --- | --- | --- |
| F01 | the plan cites the #871 theorem as the first instance of the I06/I07 binding | the theorem is re-proved on every run; the tool that binds it to the artifact, `tools/artifact_evidence.py`, is called by no test, script or workflow (§9.3) | G2 task: the CI target #876 deferred; this package adds the compiler-free part only (`rec`). Decided (Q7): nightly and at release until the code shape is final, then per train. Decided (G1-C7, 23 December 2026): also on every pull request that changes a covered artifact, a G2 obligation that blocks the G2 gate (§9.3) |
| F02 | input includes exact pre- and post-pass representations, versioned pass identifiers, and a chain from each pass's output to the next input | the native compiler has no optimisation pass and emits no trace; layout P does not pass through CCAM | decided (Q1): v0.1.0 has one certificate class, the artifact slice (§1), with #871 as an instance to be re-pinned; pass certificates are a later version |
| F03 | versioned schema; stale version rejected | the record has no version field | §3.2 `schema`; G2 task |
| F04 | bind semantic and target profiles, policy and budgets | `build.host` is the only profile information; there is no budget anywhere in the record or the theorem | §3.2 `profile` and `budget`. Decided (Q2): the profile digest is that of the frozen I06 contract file, with the layout's name; a budget is always stated, never `none`; validator limits are always recorded |
| F05 | the certificate binds all fields | the statement is not in the record: it is a comment and a test in `lib/hol/x64enc_eval_tests.cap`, matched to the record by regular expressions over that file's text (`tool` 220–255) | §3.2 `statement`; G2 task |
| F06 | validator identity is an input; TCB inventory | no digest of the kernel, of the definitions or of the validator is recorded | §3.2 `checker` and `validator`; §8.1 is the inventory |
| F07 | versioned, domain-separated SHA-256 with unambiguous length framing | plain SHA-256 of file bytes, lowercase hexadecimal, told apart by field name | decided (Q3): domain-separated, framed digests from v0.1.0 (§3.4); the first instance is re-pinned with them |
| F08 | compiler identity | `compiler.revision` is recorded and compared with nothing; only two of the compiler's source files are digested, and the binary that built the artifact is whatever path the validator is given | §4; G2 task |
| F09 | hints are untrusted | the covered range is found through the symbol map, which the same build writes and nothing digests (WP6 G10) | §4; needs WP6's F08 (a mapping from the emitter) |
| F10 | explicit rejected, unknown, timeout and over-budget results; finite limits and an external deadline | two exit statuses; an uncaught error is the same status as a rejection; no time limit on any step; no size limit on the record | §2, §5 and §7 specify them; G2 task |
| F11 | the certificate binds I06's exact artifact bytes and the validator's identity | the artifact's digest is bound; that `native_check` accepts the artifact is checked nowhere for this instance | §6.1 item 1; G2 task |
| F12 | TCB: checker/kernel, formal semantics and soundness theorem | the theorem is checked by the kernel alone: the independent replay (`tests/run.sh` 1850–1928) covers theorems 1 to 6 and the CCAM v0.1 correspondence, and the key-theorem manifest does not list the #871 statement | §8.1. Decided (Q5): replay by the independent checker and a manifest entry are required before `accepted` (§5 step 10) |
| F13 | (not in the candidate) | stale text in the instance. `EVIDENCE.json` line 3 says "not a theorem" and line 105 says the comparison is not proved, though #882 proved the byte equation; line 10 says `f` moved to `0x400d97` where line 33 gives `0x400f94`; line 97 and the theorem file's line 11 give the frame descriptor as `0x10001608` where the open field (line 45) and the theorem's parameter give `0x10001678` | no effect on any check; the record's owner is asked to correct the text at the next re-pin. This package does not edit the record |
| F14 | counterexamples bounded, secrets redacted | counterexamples are bounded (eight offsets); nothing is redacted, and the record holds the covered bytes in clear | §8.2. Decided (Q6): a certificate is always public in v0.1.0 |
| F15 | a fallback may start a new, independently validated unoptimised compilation | there is no optimised compilation to fall back from | §1; not applicable to v0.1.0 |
| F16 | hints are untrusted; explicit finite parse limits | `source.path` and the two compiler paths come from the record and are opened, and the source passed to the compiler, without confining them to the repository (`tool` 264–271) | §8.2; G2 task; missing vector M16 |

## 13. What was run for this package

- `python3 -I tests/unit/artifact_evidence_record.py`: passed (217 covered bytes, 8 open fields, 12
  changed records, a theorem about other bytes and a changed source reported).
- A direct read-only comparison, in Python, of `EVIDENCE.json` with the files it names at this
  commit: the source, `compiler/native.cap` and `lib/native/rt.cap` have the recorded digests; the
  theorem's byte constant is the record's; the two `rel32` fields resolve to the theorem's
  addresses 4351569 and 4207335.
- `python3 -I tests/unit/run_shards.py --self-test` and `bash -n tests/run.sh`, after registering
  the new test at `tests/run.sh` line 1673 (line 2398 at `66ea208b`).
- `python3 -I scripts/changelog.py check`.

Not run: `make`, `tests/run.sh`, `tools/artifact_evidence.py` (it needs a built compiler) and the
theorem (about fourteen minutes). So this package did not observe the artifact's digest being
reproduced, nor the theorem being proved, at this commit. No behaviour was changed; neither the
record nor the validator was edited.

## 14. Decisions and acknowledgements required to freeze

Every question this contract raised is decided. Each line below is Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`),
where each answer is recorded as "Accepted as proposed". The answers to Q2 and Q3 are in the
revised form that file gives.

- **Q1. Scope of v0.1.0 (F02).** One certificate class, the artifact slice. The contract defines
  the class, with #871 as an instance to be re-pinned. Pass certificates are a later version.
- **Q2. What a profile digest covers (F04).** The digest of the frozen I06 contract file, with
  the layout's name. A certificate always states a budget; there is no `none`. The validator's
  limits are always recorded (§3.2).
- **Q3. Digest framing (F07).** Domain-separated (framed) digests from v0.1.0 (§3.4).
- **Q4. The validator's limits (§7).** 1 MiB, 4,096 fields and 8 levels; the proof of a
  certificate's theorem has by default 40 minutes and 6 GB.
- **Q5. Independent re-checking (F12).** A certificate's theorem is replayed by the independent
  checker and listed in the key-theorem manifest before the certificate can be `accepted`
  (§5 step 10).
- **Q6. Private sources (F14).** A certificate is always public in v0.1.0.
- **Q7. The CI target (F01).** The validator runs nightly and at each release until the code
  shape is final, and then on every merge train.
- **Q8. Acknowledgement procedure.** The acknowledging party for every role is David or an outside reviewer he engages. The author of
  this contract, and any agent the author starts, must not acknowledge (Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`)).

| Role | Who | Acknowledged |
| --- | --- | --- |
| Producer: Formal | David, or an outside reviewer he engages (Q8) | pending |
| Producer: Native | David, or an outside reviewer he engages (Q8) | pending |
| Consumer: Security | David, or an outside reviewer he engages (Q8) | pending |
| Programme authority | David | Q1–Q8 decided, 9 December 2026; G1-C6, G1-C7 and G1-C8 taken, 23 December 2026; acknowledgements and freeze pending |

No acknowledgement is recorded by this package. David consolidated the work into one session on
9 December 2026, so the separate producer and consumer sessions the plan assumed no longer exist.
A review by an agent that this session starts is not an acknowledgement for any role above (Q8).
The author prepared the contract and is not recorded as acknowledging for any
role. When the rows are acknowledged, the freeze is recorded in `G1-DECISION-LEDGER.md` (X12 by §4
and §2; X10's validator-budget part by §7) through the docs lane.

## Re-grounding for the G1 close (23 December 2026)

Prepared by Claude (G1 close-out session) for David's acknowledgement. It records no
acknowledgement and changes no decision of §14.

### Grounding commits

- `main` at `66ea208b` (merge of #1204, trains 2 and 3). Every path and line number in §1 to §12
  is now of this commit.
- Integration train 4's head, `1a4204ec` (#1160–#1162, #1171 and #1185, the ASLR and DEP stack),
  not yet on `main`. It does not touch the record, the validator or the theorem, but it changes the
  artifact.
- The first grounding, `70d66f35` (9 December 2026).

What was run:
- `python3 -I tests/unit/artifact_evidence_record.py .` on both trees: passed.
- The SHA-256 of the three files the record names, on both trees.
- `python3 -I tools/artifact_evidence.py . build/capstanc DIR` on train 4's head, with its built
  compiler: about 2 minutes 20 seconds, exit status 1, 11 errors (R1).

Not run: the theorem (about 14 minutes), `tests/run.sh`, and the validator on `main`, which had
no built compiler here.

### Findings

| ID | The contract said | The code does | Disposition |
| --- | --- | --- | --- |
| R1 | §9.3: the first instance pins `compiler/native.cap` `ef959137…`, `lib/native/rt.cap` `657a19a9…`, and an artifact `b6773be4…` with `f` at `0x400f94` | **The instance is stale.** On `66ea208b` the two files hash to `d9ee12ec…` and `cd7cc10e…`, so step 4 refuses the record; the artifact was not rebuilt there. On train 4's head the validator returns `rejected` with these errors: both compiler digests; artifact digest `db0f4347…`; covered range `0x40133c..0x401415`; covered bytes and their digest; the three data-address fields (offsets 5, 103 and 111) at new addresses; the theorem's parameters and statement. It reported no wrong open-field kind, no rel32 reaching another symbol, and no disagreement between the model and the artifact. So `f`'s 185 fixed bytes still equal the model's code, and only addresses moved. The theorem is still proved on every run, but about constants that no longer match a current artifact. Nothing noticed, because nothing runs the validator (F01) | **Deferral (G2):** re-pin the record and re-prove the theorem with the new constants. The class freezes, not the instance (Q1), so this does not block freezing I07. It does mean that #871 cannot be cited as current evidence of the I06/I07 binding (action plan §2) until it is re-pinned and Q7's nightly run exists. **Disposed of by G1-C7** (David, 23 December 2026): the class freezes, not the instance; #871 is not cited as current evidence; re-pinning and re-proving it are G2 work (§1, §9) |
| R2 | §3.3: three open-field kinds, `rel32`, `data_address` (an absolute `imm32` inside the data segment) and `immediate`. §8.3 assumption 1: the loader maps the code at `0x400000` and the data at `0x10000000`, with no relocation. §9.1: the theorem's parameters are absolute addresses | WP6's R1: the decisions of 15 December 2026 make native executables position-independent next, and train 4 records fixed addresses as a deviation (Annex E.1.2). Under static-pie no absolute data address can be an operand. Data is reached through a `rip`-relative displacement, which none of the three kinds describes (`artifact_evidence.py` lines 107–122 derive the kinds from the bytes before the field), and assumption 1 becomes false | **Contract decision for David, paired with WP6 R1.** Under WP6 option (a), I07 v0.1.0 stays as written for I06/0.1.0 images, and a position-independent instance needs I07 v0.2.0, with a fourth kind (a `rip`-relative data displacement) and assumptions stated relative to the load base. Under option (c), §3.3, §8.3 and §9.1 change now. Separately, §6.2 "No widening" should say that `accepted` says nothing about the executable's conformance to spec §15.1. That is proposed text, not made here. **Disposed of by G1-C7 with G1-C6** (David, 23 December 2026): option (c); v0.1.0 gains the position-independent kind `riprel32` now, in place of `data_address`, and every address and assumption is base-relative (§3.3, §8.3). The §6.2 sentence was not among the decisions and is not made |
| R3 | §9.2 item 6: nothing is said about the start-up code | On train 4 the start-up code calls the ASLR and DEP check `rt_platform_check` before anything else (`compiler/native.cap` `emit_start`, train 4). It sits outside every covered range, and it is what moved `f` (R1) | No change: §9.2 item 6 already excludes it. Recorded so that no certificate is read as covering the start-up check |
| R4 | §3.1 and §8.2: the build command, and `artifact_evidence.py`'s fixed form, as of `70d66f35`; the record is 7,129 bytes | Since `d97e6f0f` the record and the tool build with `--root .`, and `--path-prefix-map` is gone (`artifact_evidence.py` lines 49–58; `EVIDENCE.json` lines 21–23). The record is 7,167 bytes | Corrected in text |
| R5 | F12: the theorem is not replayed and is not in the key-theorem manifest | Unchanged. `lib/hol/seal_gen.cap` lines 63–64 import `x64enc_eval` for sealing theories, but no replay test replays it: `tests/run.sh` lines 1850–1928 replay theorems 1 to 6 and the CCAM v0.1 correspondence. `docs/architecture/KEY-THEOREMS.md` has no #871 entry | Unchanged (Q5). **Code gap before any `accepted` result**, not before freezing the contract: step 10 cannot pass for any instance today |
| R6 | F01 and Q7: the validator runs nightly and at release | Nothing runs it at `66ea208b`: there is no call in `tests/run.sh`, the `Makefile`, `scripts/` or `.github/workflows/`, and `ci.yml` sets no `timeout-minutes`. R1 shows the cost | **Code gap (G2), recommended before G1 evidence cites #871.** Q7 is decided and not implemented. **Disposed of by G1-C7 and G1-C8** (David, 23 December 2026): besides Q7's schedule, the validator runs on every pull request that changes a covered artifact; building that is a G2 obligation that blocks the G2 gate (§9.3) |
| R7 | F02 and Q1: pass certificates are a later version | The native optimiser design (#1091, documentation only) plans `-O` with per-pass translation validation on every compile, and states that `-O` leaves the default bytes, the #871 record and the encoder theorems untouched. That holds of the default code shape. The record itself is stale (R1) | No change to v0.1.0. When `-O` lands, any certificate for an optimised compile is a later I07 version. Per-compile translation validation is evidence for that compile, not a proof about the optimiser |
| R8 | line numbers of `70d66f35` | `tools/artifact_evidence.py` moved by 1 to 2 lines from line 44 on, and `tests/run.sh` throughout. `EVIDENCE.json`, `x64enc_eval_tests.cap`, `x64enc.cap`, `tests/hol_replay_budget.py` and `artifact_evidence_record.py` did not move | Corrected in text throughout |

What the evidence supports, unchanged: the #871 theorem is an equation between two closed terms
in the logic, about the model compiler `FNC` and the encoder `ENC`. It is not a proof about
`compiler/native.cap`. Its link to the artifact's bytes is made by `tools/artifact_evidence.py`
in Python, by execution. The end-to-end slice's `tests/native/e2e_tv.py` is translation
validation by test. Neither is a proof (§9.2).

### Vectors

Existing, as listed in §10 with corrected lines: A01–A04 and B01–B11. A02 and the `rec` vectors
were run here and pass. A01 is a positive vector that **fails** today (R1). B03's case, a record
whose artifact digest is not the artifact's, was observed on the real record on train 4, and it
was rejected as §5 requires. M08 exists in part.

Missing: M01–M07 and M09–M16, as in §10. None has been added since 9 December. Two more come from
R1, R2 and R6:

| ID | Vector | Status |
| --- | --- | --- |
| M17 | the re-pinned instance accepted by the validator in a scheduled CI run, with a recorded time and memory budget (Q4, Q7) | missing (R1, R6) |
| M18 | a record for a static-pie image with `riprel32` fields accepted; a record with a `data_address` field, or any absolute address, `rejected`; a `riprel32` field whose target is outside the data, or whose bytes are not a `rip`-relative operand, `rejected` (§3.3) [G1-C7, David, 23 December 2026] | missing |
| M19 | a pull request that changes a covered artifact without re-pinning its record fails CI, before merge; one that re-pins it passes (§9.3) [G1-C7, David, 23 December 2026] | missing |

### Ledger items

This contract does not edit `G1-DECISION-LEDGER.md`. It bears on:

- **X12** (version and artifact digests bound through compilation; source maps authenticated
  separately). **Specified** in §2–§4. Evidence:
  - the artifact digest is bound and a mismatch is rejected (`artifact_evidence.py` line 150; B02
    at lines 300–305; B03 at lines 321–324; observed on the real record on train 4, R1);
  - the source digest is bound (lines 264–269);
  - the build is reproducible (A04; WP6 §8.2).

  **Not resolved in code:**
  - profile rejection (M04) and the budget (F04);
  - a schema version (F03, M05);
  - the binding of the checked program and the CCAM program (§4; layout P has neither);
  - the symbol map, which is load-bearing and not authenticated (F09, M06).

  X12 is resolvable at G1 as a recorded specification. These open parts are a G2 obligation that
  blocks the G2 gate [G1-C8, David, 23 December 2026].
- **X10** (validator limits distinct from fuel, external deadline). **Specified** in §7 (Q4:
  1 MiB, 4,096 fields, 8 levels, 40 minutes and 6 GB). **Not implemented**: the tool has no limit
  or deadline (F10). The mechanism exists for the replay only (`tests/hol_replay_budget.py`). M12
  to M15 are missing. Implementing them is a G2 obligation that blocks the G2 gate [G1-C8, David, 23 December 2026].
- **X11** (noninterference). Deferred by D-G1-4. I07 makes no noninterference claim (§1, §8.2).
  The resolution belongs to I05.
- **X09** (checked snapshot). Not resolved here. A certificate cannot bind a checked program
  until I01's snapshot exists (§4), which is a G2 obligation that blocks the G2 gate (I01 §3)
  [G1-C2, G1-C8, David, 23 December 2026].

### Readiness

Ready to freeze at v0.1.0 **with conditions**. David decided R1, R2 and R6 on 23 December 2026
(G1-C7, with G1-C6 and G1-C8), and the text carries the decisions:

1. WP6 (I06) freezes first, because a record's `profile` names the frozen I06 contract file
   (`G1-DECISION-RECORD.md` §6).
2. What freezes is the class (§2 to §8 and §11, with the `riprel32` kind of §3.3), not the #871
   instance, which is stale and is not cited as current evidence (G1-C7).

Before any certificate can be `accepted`, these are needed, all G2:
- a conforming static-pie artifact (WP6 §3.0) to certify;
- the re-pin and re-proof (R1);
- the scheduled run (Q7) and the run on every pull request that changes a covered artifact
  (G1-C7; a G2 obligation that blocks the G2 gate, M19);
- the replay and the manifest entry (R5);
- the validator's results, limits, schema and `riprel32` derivation (F03, F04, F10, F16, M18).

None is needed to settle a G1 ambiguity.

### Decisions of 23 December 2026

David took decisions G1-C1 to G1-C11 as recommended (`G1-DECISION-RECORD.md` §§3–4). For this
contract:

| Decision | Findings disposed of | Where applied |
| --- | --- | --- |
| G1-C6 (I06 is static-pie; no fixed-address image conforms) | R2, with G1-C7 | §1 |
| G1-C7 (freeze the class, not the #871 instance; #871 not current evidence; the position-independent kind now; the validator on every pull request that changes a covered artifact) | R1; R2; R6; F01 in part | Status; §1; §3.3; §8.3; §9; §9.3; §10 (A01, M18, M19); §12 F01 |
| G1-C8 (open ledger parts are G2 obligations, each blocking the G2 gate) | R6; the X09, X10 and X12 ledger items | §9.3; ledger items |

R3, R4, R5, R7 and R8 keep the dispositions given above. R2's further proposal, a sentence in §6.2
that `accepted` says nothing of conformance to spec §15.1, was not among the decisions and is not
made.
