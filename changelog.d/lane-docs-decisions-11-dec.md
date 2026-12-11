- Decision record `docs/architecture/DECISIONS-2026-12-11.md` (David, 11 December 2026):
  - `Secret` is moved between actors, not copied;
  - ARM64 x18 is excluded by a register type in A3;
  - the termination defaults are set (exact ratchet; manifests, `..=`/`step`/`while let` and never-returning calls as follow-ups);
  - #1001's D2 reading is confirmed;
  - discarding a `Result` or enum result becomes error CWE-252;
  - std/path is superseded by path types;
  - privileged pins beyond the compiler are accepted for now;
  - #921's workflow is approved.
  No code changes.
