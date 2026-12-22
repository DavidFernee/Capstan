# Decisions of 11 December 2026

David accepted each recommendation below on 11 December 2026 (12:29 Melbourne). Each entry names the design document it changes or the work it starts. Where the change is not yet implemented, this record is the authority until the implementing pull request updates its own document.

1. **`Secret` is moved, not copied, when sent between actors.** This changes concurrency decision D25 (corrected from "D18" on 13 December 2026: D25 is the decision on secrets across actors) and the A4 sendable classification (`docs/SPEC.md`, "Concurrency: sendable classification"): `Secret` moves from Copy to Move. The sender gives it up, so only one copy of the key material exists. A10 enforces the move, as it does for every Move type.
2. **ARM64 register x18 is excluded by type.** A register type that cannot hold x18 (R4) or register 31 is introduced with the A3 register allocator. Until then the encoder accepts x18; nothing allocates registers yet. See `research/arm64/` and the proof-route record (#947).
3. **Termination defaults** (`docs/proposals/TERMINATION-V0.1.md`):
   - The ratchet stays exact, with no slack.
   - Coverage of the 146 programs that only check when concatenated is a follow-up, through their build manifests.
   - `..=`, `step` and `while (let …)` belong to stage 2.
   - T9: a call to a user function that never returns (every path ends in `exit` or a call to such a function) counts as not returning. This is inferred by the checker.
4. **#1001, reading of D2 confirmed.** A policy with no denial test, or with denial tests the compiler cannot evaluate, is an error in every build, not only under `--release`.
5. **Ignored results (CWE-252).** Discarding the result of a call whose type is a `Result` or any enum is an error (`error[CWE-252]`). The language lane implements it; std/collections' `SetAdd` and similar enums rely on it.
6. **std/path is superseded by path types.** #971 is closed. std/fs (#981) is rebuilt on `RelPath`/`PathName` once lane/language/sink-paths lands.
7. **Privileged pins beyond the compiler are accepted for now.** The formatter, the native drivers with their CCAM modules, and Shroud's `png.cap`/`a11y.cap` are each pinned by content for the one encoder they use (CSOURCE-V0.2 §12). They are narrowed to the compiler alone once S2's declared file formats (`FileFormat<T>`) exist.
8. **#921's workflow is approved.** `.github/workflows/arm64-a0.yml` may merge. It has `contents: read`, no secrets, a pinned checkout, and downloads Arm's machine-readable specification checked against pinned SHA-256 digests.

9. **Environment capabilities (#1071), two questions moved to v0.7:**
   - `secret_env` taking the `Environment` authority;
   - a per-authority compile-time grant check.
   Both are on the v0.7 roadmap. Until then, `secret_env` is callable only in `main` or a test, and the per-authority check is a stop at run time.
10. **std/regex (#1072), accepted for v0.1:**
    - no patterns built at run time;
    - pattern validity checked at run time;
    - the strict syntax subset: ASCII `\d \w \s`, `$` only at the end of input, and the documented difference on empty iterations.
    An investigation of compile-time checking of library constants such as regex patterns is on the v0.7 roadmap.

The same day David also decided the native optimisation track (`NATIVE-OPTIMISATION-TRACK.md`, #1064), and the Sunday plan: land finished v0.6 work, start optimisation stage O1, and continue v0.7 from A5.
