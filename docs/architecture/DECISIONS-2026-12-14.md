# Decisions of 14 December 2026

David Fernée made these decisions in his conversation with the Claude review session on
14 December 2026 (times are Melbourne, UTC+11). Each is recorded here in the same turn.

1. **Seachest's internals carry labels; no permanent exemption** (08:09). This settles how the
   implicit-flow work (decisions 9–11 and 15–19 of 13 December) reaches Seachest, the
   cryptographic module, at step 3b-3. Two options were put to David: (a) label Seachest's
   internals throughout, or (b) exempt Seachest's pinned files internally, as decision 16 of
   13 December does for the compiler. David chose (a), carried out in stages, because (b) would
   leave laundering of attacker data expressible inside Seachest, guarded only by review and
   pinning ("Our design principle must always be to make vulnerabilities inexpressible"):
   - **Boundary rule first.** Seachest's public functions take attacker-supplied bytes as
     labelled values (`List<Tainted int>`): messages that are digested or MACed, tags and
     signatures being verified, ciphertext and associated data being opened, peer public keys,
     KEM ciphertexts, wrapped keys, and passwords. HKDF salt and info and KDF fixed info are
     always labelled; a parameter's type never depends on where a caller's data came from.
     Results computed from labelled input are labelled. The compiler enforces that a public
     Seachest function with a labelled input returns only labelled results. The only
     exceptions are a verification's declared yes/no, which is a decision like a validator's,
     and a fixed set of error categories. Imported keys and seal plaintexts stay program-owned,
     and opaque key handles are unchanged.
   - **A transitional exemption that only shrinks.** Seachest files not yet converted are
     listed by name in a transitional list. Each listed file may drop and re-add labels
     internally, and the list may only lose entries. This is the same rule as the implicit-flow
     stack's transitional list. No file is added to the list once it has left it.
   - **Conversion file by file.** Parsing-heavy files go first: point decoding, RSA, and
     ML-KEM and ML-DSA decoding. Every branch on attacker bytes becomes a declared validator.
     Each conversion must pass all known-answer vectors, the ACVP runner and the constant-time
     tests unchanged. A conversion changes types, not generated instructions.
   - **The end state is no exemption.** The work is complete when the list is empty and nothing
     in Seachest is trusted to keep labels right on its own. Decision 16's exemption for the
     pinned compiler is unaffected.
2. **CCAM v0.2-M amendment 1, the rest of the amendment approved as recommended** (10:05). David
   approved all 23 items of "Decisions for David" in `docs/proposals/CCAM-V02-M-AMENDMENT-1.md`
   (#1100, head a19db9ee), each as that list recommends ("Yes, continue"). In particular:
   - **R1 and R2 replace G1-7 and G1-8**, re-approved in their revised form after decisions 15
     and 19 of 13 December:
     - intrinsics, validators and escapers keep the origin mark, and refuse derived operands;
     - a value derived from marked input, a digest included, may only be compared, which closes
       decision 14b by every route.
   - **G1-6 is confirmed with decision 17** and definite assignment over init. A second write or
     an early read of a write-once global is a validation error.
   - **G2-3:** `Map` uses a deterministic table with a bounded worst case and no random key, so
     the compiler does not need Seachest's DRBG (decision 13).
   - **G2-14:** linearity is checked in v0.2-M, reversing G3-2.
   - **G2-15:** decision 16's exemption for the pinned compiler is carried in CCAM keyed to the
     validator's own pinned input, never a flag the lowering sets.
   - **G2-16:** a binary label for `Bytes` and `ByteInt`, so binary data never becomes text.
   - **G2-17 (Q-E3):** an `exit` status outside 0..255 is a failed run-time check (CWE-681,
     status 101), in the source language and in CCAM together.
   - **The remaining items are approved as listed:**
     - G2-1, G2-2, G2-4 to G2-12 and G3-3;
     - G3-1 (the actor profile, designed after step 3);
     - G3-4 (lock discipline in the validator).

     G2-13 is editorial.
3. **The `exit` status is fixed in the language now** (10:05). It has been a live bug: the C
   runtime keeps only the low 8 bits of the status, so `exit(256)` reports success. It is fixed in
   the source language straight away, separately from the CCAM work, as G2-17 specifies.
4. **Only `authorize` runs a policy; the language's rule stands** (11:02, corrected 12:28). An
   independent review of CCAM's authorisation rules (#1132) found that CCAM let ordinary code call
   a policy directly. A policy reads sensitive fields and returns a `bool`, so repeated calls would
   leak sensitive data one bit at a time. David answered from the governing rule: "vulnerabilities
   should be inexpressible by design".
   - The review session first recorded this as "only policies and `authorize` may call a policy".
     That was wrong. The source language already refuses every direct call of a policy, including
     a call from another policy (CWE-862), so that wording would have widened it.
   - Asked at 12:27 whether the language needed to change, David confirmed it does not ("Yes,
     please continue"). Only `authorize` (and the evaluations the compiler generates, such as the
     router's and each protected call's re-check) runs a policy.
   - The CCAM validator is brought into line: no other function, a policy included, may call a
     policy.
   - Making that refusal clearer in the language (#1138: a policy is not a value, a message naming
     the rule, more reject tests) is in scope; allowing policies to call each other is not.

5. **macOS jitter entropy is credited at 2 bits per sample** (20:00). The weekly
   `seachest-entropy` assessment fails the SP 800-90B restart sanity check on macOS far more often
   than its false-positive rate allows: 6 of 22 assessments at 16 MiB and 1,024 steps or more,
   against at most about 1% per assessment. Some macOS runs also measured 2.18 and 2.39 bits per
   sample, below the 3 credited. Linux passes in every configuration it ships. Keys were never
   weak: every seed also absorbs 256 bits from the operating system, uncredited, and the program
   stops if it cannot read them. But the credited claim on macOS was not supported.
   - Seachest credits H = 2 on macOS and keeps H = 3 elsewhere. The health-test cutoffs and the
     number of samples conditioned per block follow from H. No program can choose the value.
   - The operating system's input stays mixed into every seed.
   - The weekly workflow is changed to assess the 64 MiB walk that actually ships, through the
     module's own sampling. No 90B run has ever assessed it.
   - macOS stays at 2 bits until a 64 MiB assessment passes the non-IID and restart tests on
     repeated runs. If one measures below 2 bits, macOS becomes unsupported for Seachest's
     entropy.
   - The review session had leaned towards declaring macOS unsupported now. David chose 2 bits,
     and the review session agreed: the lowest measured value is above 2, and the health tests
     at H = 2 fail closed at run time if the source does worse.
6. **Train #1142 (#1138) landed past the merge train's macOS hold** (20:00). The hold was caused
   by the weekly entropy measurement above, not by main's own CI. The merge train is being
   changed so that its macOS hold considers only main's CI workflows. Until that change is on
   main, David approved (20:03) landing trains past the hold, on two conditions: every check on
   the train is green, and main's own CI is green.
7. **The severity goal is SB-4, scoped to what the language answers for** (22:27–22:28). #1149 (from the
   Codex lane) proposed a CVSS v4.0 Base ceiling of 3.9. David set the stronger goal himself,
   if it can be proved: SB-4, every in-scope finding scores 0.0, so all six impacts are None.
   - "In-scope" means a finding the language is answerable for. That is either a program
     behaving outside the meaning of its source, at any stage (checker, CCAM, lowering, native
     code, runtime or host adapters), or an instance of a weakness class Capstan claims to
     exclude, as the CWE atlas lists. No language can bound the impact of an application that
     does what its author wrote.
   - SB-4 is proved one guarantee or weakness class at a time, first for a named profile
     (Aldis on Linux native). It is a research goal, not a v1.0 release gate.
   - The review session leads the CVSS work. #1149 is to be split into three parts: the
     transaction-model results, the CVSS table proofs (as a research appendix kept out of CI),
     and the release-rule text.
   - Order (22:31): "We'll finish the language and proofs first." The CVSS work, including the
     release-scorecard rule (should a release be blocked by any unresolved Medium-or-worse
     finding in Capstan's own deliverables?), comes after the language and its proofs are
     complete.
