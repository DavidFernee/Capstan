# ARM64 proof route (decision record)

**Status:** decided. David accepted R1–R4 on 8 December 2026, and confirmed them again on
9 December 2026 ("R1-R4 are OK for now, we can revisit all of that as we go"). They stand, open to
revision as the work proceeds (section 8). Documentation only. No formal correctness claim is made
for any ARM64 code.
**Stacked on:** #921 (A0/A1). **Written:** 8 December 2026; recorded as a decision 10 December 2026.

## 1. Why it was decided now

A0/A1 has five instruction forms, checked by exhaustive tests and by agreement with LLVM and GNU.
A real backend needs a few hundred forms. Every form added before the proof route was fixed would
have been a form whose encoding and meaning might later have to be re-derived against whatever model
was chosen. Fixing the route at five forms cost little; fixing it at three hundred would have cost a
great deal.

## 2. What the repository already decides

- **Schooner's proof ISA is RISC-V** (decision D1, `docs/schooner/S0-SECURITY-THEOREM.md`, 2 Dec
  2026). ARM64 does not replace it. It is a *product* target: Aldis on iOS and
  Android runs on ARM64 phones, so the native compiler needs an ARM64 backend whatever the kernel
  proofs target.
- **Proofs are done in Capstan** (option A, RFC Amendment 2): a HOL proof kernel written in Capstan
  is the proof of record; Lean restates key theorem statements; executable models are test oracles.
- **The x86-64 method:** `lib/hol/x64m.cap` is a hand-written HOL machine model of the instructions
  `compiler/native.cap` emits; `ce_correct`, `cs_correct` and `fn_correct` prove the model compiler
  correct against it; `x64enc.cap` defines the byte encoding in the logic. What stays outside the
  logic, by its own account, is that the processor decodes those bytes as the model says.
- **CAP-ASM-001** (proposed, `docs/rfc/ASSEMBLY-TRUST-GAPS.md`): each ISA must name an authoritative
  machine-readable semantics, pinned by version, against which native refinement is stated; until a
  proof against it exists, every emitted form must be differentially checked against a decoder that
  shares nothing with Capstan's source. A0 meets the interim half of this for its five forms.

## 3. Authoritative sources for AArch64

| Source | What it gives | Licence and versions |
|---|---|---|
| Arm Machine Readable Specification (AARCHMRS), open-source package | `Instructions.json`: every A64 encoding as fixed bits and named fields, assembly syntax, architectural conditions, links to operations; `Features.json`; `Registers.json` | Arm's BSD-licensed open-source subset (terms in the package's `docs/notice.html`, to be recorded on import). Quarterly releases; latest seen: `AARCHMRS_OPENSOURCE_A_profile_FAT-2026-09` |
| Sail Arm models (`rems-project/sail-arm`) | Complete Armv9.4-A, Armv9.3-A and Armv8.5-A semantics, translated automatically from Arm's internal ASL (the source of the Arm ARM pseudocode). Sail generates a C emulator and Isabelle, HOL4 and Rocq definitions; a Lean 4 backend is in use in recent work | BSD 3-Clause Clear, by agreement with Arm |

Neither loads into Capstan's HOL kernel as it stands. The route below is how they are connected.

## 4. The route: three layers, each tied to an authoritative source

### L1 Encoding — from Arm's `Instructions.json`

1. **Now (A2):** a checker reads a pinned `Instructions.json` and decodes every word the encoder
   produces against Arm's table of all A64 encodings. Each word must match exactly the intended
   encoding, with every operand in the field Arm gives it. This is a third oracle, and the first
   that is Arm's own data rather than another implementation. It must refuse what it cannot
   interpret: Arm's forum records some variants with missing constant bits. The A2 checker is a
   Python verification tool, like `oracle.py`; the generator of HOL definitions in step 2 is
   written in Capstan, because its output enters the logic.
2. **In the logic:** the same generator emits HOL definitions (`a64dec`) into Capstan's kernel,
   pinned by release name and sha256. For every emitted form, prove that decoding the encoder's word
   gives back the form and its operands, for all operands, as `x64enc.cap` does for x86. The
   generator is untrusted: its output is pinned and reviewed like `key_theorems.cap`, and checked
   against LLVM and GNU.

This closes the encoding half of CAP-ASM-001 against Arm's data.

### L2 Semantics — hand-written `a64m`, validated against Sail

1. **Model:** a hand-written HOL model `a64m` of exactly the forms the backend emits (X0–X30, SP,
   NZCV, PC, memory), in the style of `x64m`, so that the existing proof machinery carries over.
2. **Validation (test link to the authority):** differential execution in CI, with the Sail-generated
   C emulator as the reference. For every emitted form: random register, flag and memory states, plus
   boundary values (zero, ±1, the signed extremes, every overflow edge). Compare every architectural
   effect. This is evidence, not proof, but it ties `a64m` to Arm's own pseudocode rather than to
   our reading of the manual.
3. **Proof link (later, the Lean leg):** restate `a64m`'s step rules in Lean and prove them against
   Sail's Lean output for the same instructions. This fits Amendment 2's role for Lean, and is the
   step that turns the validation into a machine-checked statement.

### L3 Compiler — CCAM to A64, against `a64m`

Reuse the x86-64 end-to-end structure: model compiler for expressions, statements and functions;
correctness theorems against `a64m`; byte equality with the production artifact through `a64dec`.
This is the second-ISA cost that D1 already anticipated for RISC-V, paid for ARM64 because of Aldis.

## 5. Alternatives considered

| Option | For | Against |
|---|---|---|
| Hand-write everything, as for x86 today | Cheapest; method proven in this repo | Leaves CAP-ASM-001's shared-misreading gap open; tests against our own reading |
| **Chosen (R2, R3): generate encodings from AARCHMRS; hand-write `a64m`; validate against Sail; Lean link later** | Authoritative at each layer; keeps proofs in Capstan; incremental | Two generators to maintain; the semantics link is testing until the Lean step lands |
| Translate Sail output wholesale into Capstan HOL | Most authoritative | The Armv9 model is very large; the translator becomes trusted; likely to strain the HOL replay budget. Revisit once the kernel can bear it |
| Prove in HOL4, Isabelle or Rocq directly against Sail | Existing tooling (Islaris, s2n-bignum style) | Breaks option A (proofs in Capstan). Only if David revisits that decision |

## 6. Architecture profile

A target profile is pinned (R4) so that both the model and the encoder cover exactly what is used:
Armv8.0-A base A64 for code generation, with FEAT_PAuth (Armv8.3) and FEAT_BTI (Armv8.5) as
hardening that the platform ABI may require. The Sail Armv8.5-A model covers both. Register x18 is
never allocated (platform register on Apple targets; shadow call stack on Android). The profile is
recorded beside the pinned AARCHMRS and Sail versions as toolchain inputs.

## 7. Staging, with an evidence gate for each stage

| Stage | Content | Gate |
|---|---|---|
| A2 | AARCHMRS generator; encoder checked against Arm's table; pinned inputs | All emitted forms agree with AARCHMRS, LLVM and GNU; generator refuses incomplete encodings |
| A3 | More forms (loads, stores, calls, compares, logical ops); `a64dec` in HOL; round-trip theorems | Round trip proved for every emitted form |
| A4 | Minimal ELF image, QEMU execution, AAPCS64 | Executed vectors in CI |
| A5 | `a64m`; differential execution against the Sail emulator | Every emitted form validated, boundaries included |
| A6 | Model compiler and correctness theorems against `a64m` | Theorems in the key-theorem manifest |
| later | Lean link to Sail; Mach-O and Android ELF; PAC/BTI | Per the platform RFCs |

## 8. Decisions

David accepted R1–R4 on 8 December 2026 and confirmed them on 9 December 2026, to be revisited as
the work proceeds. A change to any of them is recorded here, dated, with the decision it replaces.

- **R1.** ARM64 is a product target for Aldis with its own compiler proof; RISC-V stays
  Schooner's proof ISA.
- **R2.** Arm's AARCHMRS `Instructions.json` is the pinned encoding authority from A2.
- **R3.** Semantics: a hand-written `a64m` validated against the Sail emulator, with the Lean proof
  link later, rather than a wholesale Sail-to-Capstan-HOL translation now.
- **R4.** Profile: Armv8.0-A base plus PAuth and BTI; x18 is never allocated.

## 9. Limits

Everything before the Lean link is evidence, not proof: agreement with Arm's data and with Arm's
pseudocode as Sail executes it. The ASL-to-Sail translation is Cambridge's, validated by them
against Arm's internal test suite; it is not Arm's own artifact. Hardware may deviate from the
architecture (errata, faults); that stays outside every ISA model, as A1 in the S0 theorem says.
