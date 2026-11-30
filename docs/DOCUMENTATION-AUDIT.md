# Documentation audit, 30 November 2026

**Baseline:** `main` at `ee10482` (after #720). **Requested by:** the project owner, with
[RFC Amendment 2](architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md#22-amendment-2-the-proof-route-one-semantics-three-verification-roles).
**Scope:** every Markdown file in the repository (263 files, about 3.9 MB), checked
against the current direction: the compiler proved correct in Capstan's HOL kernel
before the native backend becomes the default, with Lean restating key statements and the
executable models serving as the oracle. This is a documentation audit, not a security
review or a test of the claims made.

## Method

1. Every relative link was resolved against the tree: **none is broken**.
2. Every document was searched for claims the direction contradicts: Lean as the primary
   proof environment, "no compiler proof exists", the native backend as a prototype that
   lacks a collector or the whole language, and status lines tied to superseded pull
   requests.
3. Documents with a dated status or snapshot were checked for whether they present
   themselves as current.
4. The README, design map, RFC and proof documents were read in full where they state the
   programme's position.

## Findings and what was done

| # | Finding | Action in this change |
|---|---|---|
| 1 | No single current status: the position was spread across the README, the design map (dated 25 November), the CAP-008 assessment (27 November) and the work board (25 November), which disagreed | New [STATUS.md](STATUS.md); the design map's status paragraph points to it; the assessment and work board are marked as historical snapshots |
| 2 | RFC §11 names Lean 4 as the primary proof environment; the owner chose Capstan HOL on 29 November | RFC Amendment 2 (§22) added; notes at §11 and §13 |
| 3 | [FORMAL-VERIFICATION.md](architecture/FORMAL-VERIFICATION.md) describes the Lean programme as the strategy | New §0 with the current strategy; §2 marked superseded; the rest kept as a record |
| 4 | Ten documents present Lean as the primary formalisation (the verification matrix, the integrated assurance architecture, `formal/README.md`, the refinement contract and others) | A direction note under the title of eight; content unchanged, since these remain valid records of the Lean work. The other two are pinned evidence (finding 11) |
| 5 | [HOL-KERNEL.md](architecture/HOL-KERNEL.md) says "about 960 lines" and "no compiler proof exists yet"; its closing section says everything above the kernel is still to be written | Status and closing section corrected (about 1,300 lines; theorems 4 and 5 proved; the planned remedies) |
| 6 | [E2E-SLICE.md](architecture/E2E-SLICE.md) is headed "plan" although theorems 1 to 5 are proved | Status corrected, with the amendment's effect on step 7 and on the next steps |
| 7 | The design map's §3.2 shows Lean as the proof layer and omits the production native backend; its status paragraph cites PR #212 as the native work | §3.2 rewritten to the current target and both native paths; status paragraph replaced |
| 8 | [CCAM.md](architecture/CCAM.md)'s status does not mention that `compiler/native.cap` bypasses CCAM | Not changed here: see finding 11 |
| 9 | [C-FREE-BOOTSTRAP.md](C-FREE-BOOTSTRAP.md) does not say when the native backend becomes the default | Rule added (Amendment 2, D8) |
| 10 | The README's verification section lists theorems up to the 64-bit immediates and gives no direction | Updated (see the README) |
| 11 | `docs/architecture/CCAM.md`, `docs/assurance/C-FREE-TYPE-SAFETY.md` and `docs/assurance/CCAM-CONCRETE-REFINEMENT-CONTRACT.md` are evidence pinned by `docs/assurance/execution-boundaries.json`; any edit makes `scripts/assurance-validate.py` fail until the boundary register is re-reviewed and re-baselined | Left unchanged. They need: CCAM.md, a sentence that `compiler/native.cap` does not lower through CCAM; the other two, the direction note. Make these with a re-review of the boundary register by its owner |

## Classification

| Location | Files | Character | Position after this change |
|---|---|---|---|
| `README.md`, `docs/STATUS.md`, `docs/DESIGN-MAP.md` | 3 | Entry points | Current |
| `docs/` top level | 45 | Specification, CWE coverage, testing, product designs (Shroud, Keel, Anchor) | Current for their subjects; the generated files (`CWE-ATLAS.md`, `CONFORMANCE.md`, `K0-KERNEL-CVES.md`) are produced by scripts |
| `docs/architecture/` | 46 | RFC, CCAM, proof and native designs | RFC, CCAM, HOL-KERNEL, E2E-SLICE and FORMAL-VERIFICATION current; most others are proposals whose status lines say so |
| `docs/assurance/` | 30 | Threat model, assurance cases, formal matrices | Current, with Lean-era documents carrying the direction note |
| `programme/native-compiler/` | 42 | Stage-gate records (G0, G1), traceability, assessment | Records of their dates; not maintained as current status |
| `docs/programme/` | 3 | Ecosystem programme, stage gates, work board (25 November) | Programme and gates as proposed; the work board is historical |
| `docs/research/`, `research/` | 34 | Surveys, proposals, dated reviews | Research records; not status |
| `docs/media/`, `docs/keel/`, `docs/schooner/`, `docs/database/` | 37 | Product designs | Not affected by this direction; not reviewed in depth |
| `formal/` | 7 | Lean proofs and their records | Lean's new role applies |

## Recommendations not carried out

These change file locations or remove material, which other sessions refer to, so they
are left for the owner's decision:

1. **Archive superseded records.** Move dated snapshots and closed gate records
   (`programme/native-compiler/G0-*`, the CAP-008 assessment, `docs/programme/WORK-BOARD.md`,
   dated research inventories) under an `archive/` folder, leaving links that still resolve.
2. **One programme folder.** `programme/native-compiler/` and `docs/programme/` overlap;
   fold them into one.
3. **Distinct names.** `docs/architecture/FORMAL-VERIFICATION.md` (proof strategy) and
   `docs/assurance/FORMAL-VERIFICATION.md` (runtime model proofs) share a name; rename the
   second.
4. **Generate the status page.** Produce `STATUS.md`'s figures (theorems proved, native
   milestones, test counts) from the repository in CI, so it cannot drift.
5. **Fewer new documents.** Prefer amending a governing document over adding a new one;
   the ratio of documentation (about 3.9 MB) to compiler source (about 9,000 lines) is
   high, and each new document is another thing to keep current.
