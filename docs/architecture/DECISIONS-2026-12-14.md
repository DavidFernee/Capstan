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
