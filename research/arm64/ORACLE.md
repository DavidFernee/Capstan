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
from the AARCHMRS open-source package (BSD 3-clause, per the file's own `_meta.license`).

| Input | Value |
|---|---|
| Release | `AARCHMRS_OPENSOURCE_A_profile-2025-03` (architecture v9Ap6-A, build 445, schema 2.5.5) |
| `Instructions.json` sha256 | `46225f370080e5ff095f1f1961d60d286e5336dc31b4e33ae1638484d4ebaa04` |
| Source | CI downloads it from developer.arm.com (`mrs_fetch.sh`) and refuses any other digest. Developed against GitHub's mirror of `kernel.googlesource.com/.../maz/AARCHMRS` with the same digest, since this workspace cannot reach Arm's site |

For each word: Arm's 4,296 A64 instruction encodings are matched (fixed bits from every level of
the hierarchy, plus every `condition` expression, in three-valued logic where anything not
evaluable, such as a feature test, counts as "maybe"). Exactly the intended encoding must match
definitely, no other encoding even possibly, and each operand must sit in the field Arm names.

| Form | Arm encoding | Words | Result |
|---|---|---|---|
| MOVZ | `MOVZ_64_movewide` | 262,744 | all decode uniquely, fields as intended |
| ADDS | `ADDS_64_addsub_shift` | 29,791 | all |
| SUBS | `SUBS_64_addsub_shift` | 29,791 | all |
| B.VS | `B_only_condbranch` | 524,288 | all |
| RET | `RET_64R_branch_reg` | 31 | all |

Seeded defects are each caught and named: an extended-register ADDS base decodes as
`ADDS_64S_addsub_ext`, bit 4 set as `BC_only_condbranch`, a wrong RET opcode as
`BLR_64_branch_reg`, and a wrong `hw` field as a field mismatch. CI repeats one of these on every
run.

Not covered by Arm's package, and so not by this check: the decode pseudocode's operand meanings
(imm19 sign-extended and scaled by 4, MOVZ shifting by `hw`×16, condition code 0110 meaning VS).
LLVM and GNU cover those today; the Sail-validated `a64m` model (stage A5) is to cover them
against Arm's pseudocode.
