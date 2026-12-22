# A0 external encoding oracle

## Status of the earlier report

The first version of this file (PR #921, commit `4ae3ce4`) reported that nine words had been
checked with Clang 17.0.0 in an environment where neither the Capstan compiler nor QEMU was
available. That run cannot be reproduced or inspected from the repository, so it is not relied on.
All nine of its words were independently reproduced on 2026-12-07 by the run below.

## Reproduced oracle run (2026-12-07)

Environment: Ubuntu 24.04.5 LTS, x86-64, Python 3.13.

| Tool | Version |
|---|---|
| Capstan native compiler | `build/capstanc-native`, Capstan 0.4.0, built by `make native` at `4ae3ce4` (both fixpoints reached; sha256 `a55360ee…3ae553`) |
| LLVM | `llvm-mc` 18.1.3 (Ubuntu package `llvm-18 1:18.1.3-1ubuntu1`), triple `aarch64-linux-gnu` |
| GNU | `aarch64-linux-gnu-as` / `objdump` / `objcopy` 2.42 (Ubuntu package `binutils-aarch64-linux-gnu 2.42-4ubuntu2.11`) |

Command (from the repository root):

```sh
make native
python3 -I research/arm64/oracle.py --capstanc build/capstanc-native
```

`oracle.py` compiles `oracle_dump.cap` together with `encoder.cap` using the native compiler, runs
it, and checks every word the encoder actually produced. Nothing in the oracle is derived from
the encoder's constants: the instruction text is built from the operands alone.

| Check | Cases | Result |
|---|---|---|
| Assemble the same text with LLVM; compare bytes | 846,645 | all identical |
| Assemble the same text with GNU as; compare bytes | 846,645 | all identical |
| Disassemble the encoder's bytes with LLVM; mnemonic and operands as intended | 846,645 | all agree |
| Disassemble the encoder's bytes with GNU objdump; mnemonic and operands as intended | 846,645 | all agree |
| Inputs the encoder rejects, expressed as assembly; both assemblers also reject | 8 × 2 | all rejected |

Coverage of the positive cases: MOVZ, every imm16 at every shift for `x0`, and every register
`x1`–`x30` at imm16 0, 1, 32767, 32768 and 65535 at every shift; ADDS and SUBS, every register
triple in `x0`–`x30`; B.VS, every encodable displacement from −2^20 to 2^20 − 4; RET, every
register `x0`–`x30`. The rejections are MOVZ imm16 65536 and −1, shifts 8 and 64, and B.VS
displacements 2, −2, 2^20 and −2^20 − 4. Register 31 cannot be written as `x31` in assembly, so
its rejection is checked only by the Capstan tests.

The oracle was also run against a deliberately broken encoder (SUBS base and MOVZ `hw` position
altered) and reported 907,334 disagreements, so it is not vacuous.

These are agreement results with two independent implementations, not proofs. Both assemblers
could share a misreading of the architecture. No machine-readable specification (Arm's ASL
release or a Sail model of AArch64) has been used yet; that is the route to a checked statement
of the encodings.

## Arm's machine-readable specification (A2, 2026-12-08)

`mrs_check.py` decodes every word the encoder produces with Arm's own table of A64 encodings,
from the AARCHMRS open-source package (BSD 3-clause; the licence recorded in the file's `_meta` is
printed in every CI log).

| Input | Value |
|---|---|
| Release | `AARCHMRS_OPENSOURCE_A_profile_FAT-2026-09` (`vFATAp2-A`, build 868, schema 2.9.6, 21 Sep 2026) |
| Archive sha256 | `d5bf3f538663fb18be081ba8e9f08b188ed06f81dd19d4aa2da5b2795103a4ec` |
| `Instructions.json` sha256 | `ef75f3ec02df1b9b9c0612f4ea259d6710ac3de686b097d8f9c83d1d97aa800a` |
| Source | `mrs_fetch.sh` downloads it from developer.arm.com in CI and refuses any other digest |

**How the digests were obtained.** Arm publishes no digest this repository can check against, and
this workspace cannot reach Arm's site. Both digests were first observed on a GitHub-hosted runner
downloading directly from developer.arm.com over TLS, then pinned (trust on first use). Arm's
2025-03 permalink no longer resolves.

**Cross-check on an earlier release.** The same check was run locally on release 2025-03
(`v9Ap6-A`, build 445, schema 2.5.5; `Instructions.json` sha256 `46225f37…4ebaa04`), taken from
GitHub's mirror of kernel.org's AARCHMRS repository, with identical results. Two releases, 18
months apart and with different schemas, agree with the encoder.

For each word: every A64 instruction encoding in Arm's table is matched (fixed bits from every
level of the hierarchy, plus every `condition` expression, in three-valued logic where anything
not evaluable, such as a feature test, counts as "maybe"). Exactly the intended encoding must
match definitely, no other encoding even possibly, and each operand must sit in the field Arm names.

| Form | Arm encoding | Words | Result (2026-09, CI) |
|---|---|---|---|
| MOVZ | `MOVZ_64_movewide` | 262,744 | all decode uniquely, fields as intended |
| ADDS | `ADDS_64_addsub_shift` | 29,791 | all |
| SUBS | `SUBS_64_addsub_shift` | 29,791 | all |
| B.VS | `B_only_condbranch` | 524,288 (524,287 from 10 December: zero displacement refused) | all |
| RET | `RET_64R_branch_reg` | 31 | all |

Seeded defects are each caught and named: an extended-register ADDS base decodes as
`ADDS_64S_addsub_ext`, bit 4 set as `BC_only_condbranch`, a wrong RET opcode as
`BLR_64_branch_reg`, and a wrong `hw` field as a field mismatch. CI repeats the first on every run,
and since 10 December requires that it fail for that defect alone: every ADDS word decoded as
`ADDS_64S_addsub_ext` and every other form still in agreement, not merely a non-zero exit status.

**The checker is itself mutation-tested.** CI runs two seeded mutants of `mrs_check.py` on every
run, each against a case only the removed logic can reject:

- *Field comparison removed.* The encoder is seeded with ADDS's Rn and Rm swapped, so every word
  still decodes uniquely to `ADDS_64_addsub_shift`. The real checker must reject exactly the 28,830
  words with Rn ≠ Rm (961 of 29,791 pass), each reported as a field mismatch with that encoding
  alone matching, and every other form must agree; the copy without the field comparison must
  pass the same encoder.
- *Uniqueness removed.* `--self-test-duplicate adds` gives Arm's table a second copy of
  `ADDS_64_addsub_shift`. The real checker must reject all 29,791 ADDS words as matching both,
  and every other form must agree; a copy that accepts any word the intended encoding matches
  (`ok = target in definite`) must pass.

Either mutation site going missing, or either outcome changing, fails the job.

**A short dump fails.** `mrs_check.py` requires exactly the number of words per form in the
table above (`EXPECTED_WORDS`), so a truncated dump or a form that stops being covered fails rather
than passing on fewer words; CI checks this on every run with a dump cut to 1,000 lines.

**Missing or different input fails; it never skips.** `mrs_fetch.sh` exits non-zero if Arm's
server cannot be reached or either digest differs, which fails the job before the check runs.
`mrs_check.py` fails if `Instructions.json` is missing or is not the pinned file; it hashes the
raw bytes and compares them with the pin before parsing them, so a different file is never parsed.
A leaf of the A64 hierarchy whose `_type` is neither `Instruction.Instruction` nor
`Instruction.InstructionAlias` stops the check, as does an alias carrying encoding bits or
children, so an encoding in a construct the checker does not know cannot be skipped unchecked. Its
`--allow-unpinned` option, for trying a newer release locally, is refused when `CI` or
`GITHUB_ACTIONS` is set.

Not covered by Arm's package, and so not by this check: the decode pseudocode's operand meanings
(imm19 sign-extended and scaled by 4, MOVZ shifting by `hw`×16, condition code 0110 meaning VS).
LLVM and GNU cover those today; the Sail-validated `a64m` model (stage A5) is to cover them
against Arm's pseudocode.

## Re-run after the opaque-type change (2026-12-10)

Same command and tool versions (LLVM 18.1.3; GNU Binutils 2.42, package `2.42-4ubuntu2.11`), on
Ubuntu 24.04 x86-64 with the native compiler built from this branch merged with `main` at
`a64ddee` (both fixpoints reached).

| Check | Cases | Result |
|---|---|---|
| Assemble with LLVM / GNU as; compare bytes | 846,644 | all identical |
| Disassemble with LLVM / GNU objdump; as intended | 846,644 | all agree |
| Rejections also refused by both assemblers | 8 × 2 | all rejected |
| Refusals by policy (encoder must refuse; assemblers accept) | 1 (`b.vs .+0`) | refused by the encoder |

One case fewer than before: B.VS with a zero displacement is now refused by the encoder (a branch
to itself, and the fixup placeholder's word). `oracle.py` lists it in `POLICY_REFUSALS` and fails if
the encoder emits it or if the dump stops covering it.
