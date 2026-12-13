# Decisions of 13 December 2026

David Fernée made these decisions in his conversation with the Claude review session on
13 December 2026 (times are Melbourne, UTC+11). Each is recorded here in the same turn.

1. **The native backend goes through CCAM before it is optimised** (11:06–11:08). David chose to
   carry out the migration plan of RFC Amendment 1 (§21.3) before any native optimisation:
   - **RFC Amendment 1 is approved:** CCAM v0.2-M, the managed profile
     (`docs/architecture/CCAM-V02-MANAGED.md`), becomes the normative target of source lowering
     for the whole language. Amendment 2's dependencies on v0.2-M no longer wait.
   - Work starts with §21.3 step 1 (the v0.2-M validator and evaluator in Capstan, with
     conformance vectors), then step 2 (source lowering for the whole language, accepted when the
     compiler runs in the evaluator with output identical to the C and native builds), then
     step 3 (`compiler/native.cap` lowers from validated v0.2-M).
   - Native optimisation (the stages of `NATIVE-OPTIMISATION-TRACK.md`, designed in PR #1091) builds
     its SSA form only from validated CCAM, as RFC §3.4 requires, and starts after step 3. No
     deviation is added for it. Runtime improvements that do not change the generated code shape
     may continue meanwhile.
2. **Native benchmark gate** (08:31): the nightly native benchmarks are gated on instruction
   counts (cachegrind), with each limit set just above the measured figure and only ever
   tightened as the native optimisation stages land ("Let's tighten as the optimisation stages
   land"). The C-backend gate is unchanged. Implemented in PR #1088.
3. **No laboratory named before it has quoted** (08:31), restating the rule of 3 December: the
   laboratory names were removed from the qualification programme (#1082) before it merged.
4. **Superseded pull requests closed** (08:31): #1011, #1013, #1014 and #1017 (superseded by
   #1074) and #981 (superseded by the path types, decision 6 of 11 December).
5. **Merge the queue and report the repository state** (08:31), and **continue concurrency
   (v0.7) today, provided the pull requests get in** (10:52).

## Recorded for review, not a decision of David's

- **#1074, CSOURCE-V0.2 §12 option B** (test authority only in a separately built test
  toolchain, PR #1085), requested by the GPT-6.2 second review. No decision of David's on this
  was found in the repository or the coordination issue. The review session adopted option B
  under David's principle that vulnerabilities must be inexpressible (a production compiler able
  to grant test authority leaves the hole expressible), and told David on 13 December, who did
  not object. David may still redirect it.
