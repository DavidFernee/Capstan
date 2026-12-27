# G2 review packet: the scalar evaluator

- **Status:** prepared 27 December 2026 by Claude (G1/G2 readiness session) for David to give to an
  independent reviewer. It has not been sent to anyone, and it accepts nothing.
- **Our own conclusion, for the reviewer to test:** G2 cannot pass on this commit. A useful review
  confirms or corrects the list of what is missing.

## What to review

| Item | Value |
|---|---|
| Repository | https://github.com/DavidFernee/Capstan |
| Candidate, chosen by David on 27 December 2026 | `fa12dbf56aca3610e3a0a563033eb1d153fa8116` |
| Its tree | `95f8b82c6a715e8d0b7bd6493cfc21bcfe72f8dd` |
| Same tree on `main`, before concurrency (#1355) merged | `8625c4983362c9fdf37dd0455b4183fb7ee4b626` |

Read in this order, in `programme/native-compiler/`:

1. `G2-ACCEPTANCE-MATRIX.md`: requirements, code, tests, Lean, blockers, proofs owed, untested
   behaviour and results.
2. `G1-DECISION-RECORD.md` §3b, §3c, §4a, §5a, §5b and §6: what David has decided and
   signed, and what is open.
3. `G1-CONTRACT-MANIFEST.md`: the exact bytes of the seven contracts, and which changed since the
   reviewed commit `93b49242`.
4. `G1-DECISION-LEDGER.md`, `G1-POST-MERGE-CITATIONS.md` and `G1-BUILD-READINESS.md`: the evidence.

The code is the candidate's. These documents are newer than it and come from the pull request that
adds this file.

## Questions for the reviewer

1. Is the reading of G2 right (matrix §1): CAP-004's scalar evaluator, plus the blockers of G1-C2,
   G1-C7, G1-C8 and G1-C10?
2. David decided on 28 December 2026 that all the missing vectors of matrix §5 belong to G2. Is that table
   complete, and is anything in it owed to a later gate by a contract's own words?
3. For each row of matrix §3, do the named tests exercise the requirement, and do the named theorems
   say what the row says?
4. Is "TESTED, proof owed" enough for any row, or does "Lean correspondence" require P2 and P3
   (matrix §6) to be proved before G2 passes? Unmerged #1399 now proves both for
   programs that the validator accepts, if the validator returns, and without `EMIT_BYTES`: are those
   limits, and its use of a second CCAM model (linked to `Machine.lean` for programs without
   calls only), acceptable for the rows it covers?
5. Is anything missing from matrix §§4 to 7?
6. Of the five contracts that changed since `93b49242` (I01, I03, I04, I05, I06), do the changes alter any
   normative text beyond David's recorded decisions? I05's rules did change, by G1-C14, and I04's heap
   promise by G1-C15.
7. Does the argument in `HEAP-GUARANTEE.md` section 2 hold for the native collector?

## How to repeat the checks

On Linux x86-64 with GCC, musl-tools, Python 3.12 and Lean 4.19.0:

```sh
git clone https://github.com/DavidFernee/Capstan && cd Capstan
git checkout fa12dbf56aca3610e3a0a563033eb1d153fa8116
git rev-parse 'HEAD^{tree}'          # 95f8b82c6a715e8d0b7bd6493cfc21bcfe72f8dd
make && make test-toolchain
F="compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap"
bin/capstan test verification/ccam_core.cap verification/ccam_core_tests.cap
bin/capstan test verification/ccam_calls.cap verification/ccam_initial_state_tests.cap
bin/capstan test $F verification/ccam_lowering.cap
bin/capstan test $F verification/ccam_native_x64.cap
bin/capstan test verification/ccam_direct_elf_tests.cap
bin/capstan test lib/hol/ccam_tests.cap && bin/capstan test lib/hol/ccam_lower_tests.cap
python3 -I scripts/generate_ccam_sf_lean_vectors.py --check
python3 -I tests/test_ccam_sf_vector_schema.py && python3 -I scripts/run-ccam-sf-vectors.py
python3 -I tests/unit/native_direct_elf.py bin/capstan-test   # slow: allow half an hour or more
# The fuzz: build the evaluator, then compare it with native code on 340 programs of seed 101.
build/capstanc build -o /tmp/ev.c $F verification/ccam_core.cap verification/ccam_calls.cap \
  verification/ccam_lowering.cap tools/ccam_eval.cap
tools/capstan-cc -O2 -std=gnu11 -w -Iruntime /tmp/ev.c -o /tmp/ev.bin
printf '#!/bin/sh\nexec python3 -I -S "%s/bin/capstan-launch" /tmp/ev.bin "$@"\n' "$PWD" > /tmp/ev
chmod +x /tmp/ev
python3 -I tests/native/ccam_fuzz.py /tmp/ev build/capstanc lib/native/rt.cap 340 101
(cd verification/lean && lake build CapstanVerification --wfail && lake env lean AxiomAudit.lean)
bash tests/run.sh --full             # everything; hours. GitHub runs it in thirteen parts
```

The contracts' hashes are checked by the command in `G1-CONTRACT-MANIFEST.md`.

## Limits of the evidence

- This session prepared the matrix, and Claude sessions wrote much of the code it describes. That is not
  an independent review.
- The candidate's Lean theorems are about models. None reads the Capstan source.
- Pull requests #1398, #1399 and #1402 are not in the candidate. #1399 at `256831fd` is cited as
  additional evidence only: its theorems do read the evaluator's source, whose files are the same in the
  candidate, within the limits in matrix §6.
- The limits of the full run are listed in `G1-BUILD-READINESS.md`, "Runs after the split".

## For the reviewer to fill in

| Field | |
|---|---|
| Name and organisation | ______ |
| Previous involvement with the programme | ______ |
| Commit and tree reviewed | ______ |
| What was run again, and what was only read | ______ |
| Findings | ______ |
| Recommendation (PASS, CONDITIONAL PASS, FAIL, UNKNOWN) | ______ |
| Date | ______ |
