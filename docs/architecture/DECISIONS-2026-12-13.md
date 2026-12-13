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

6. **CCAM v0.2-M amendment, group 1 accepted as a set** (11:54), the fifteen answers of
   `docs/proposals/CCAM-V02-M-AMENDMENT-1.md` (#1100) needed to start §21.3 step 2. Among them:
   a variant converts to its group only through an explicit instruction, and `match_tag` must
   list every variant, so type confusion cannot be written; constants become write-once globals
   set by a generated `init` before the entry; `relabel` is deleted, so every label change is an
   intrinsic that computes its result (escapers, validators, `taint`); `trust()` is deleted.
   **The profile is completed in place as `ccam-0.2-m`** rather than renumbered, since no proof
   is yet stated against it.
7. **The password builtins are removed** (11:54): `hash_password` and `needs_rehash` leave the
   language, recording in the repository the passwordless decision of 8 December 2026 ("no
   password authentication anywhere in Capstan"). SPEC is updated by the pull request that
   removes them.
8. **Directories reach programs as already-open handles** (11:54): a program never opens a path
   string taken from its command line. Whatever launches the program (`bin/capstan`, or the
   shell) opens the directory and passes the handle, as WASI preopens do; `main` receives only
   the handle. Done as a follow-up immediately after #1074; it removes the two CodeQL
   path-injection alerts by removing the pattern, not by dismissing them.

9. **Implicit flow closed: option D of `docs/proposals/IMPLICIT-FLOW-V0.1.md` (#1106)** (12:43),
   decisions I1–I9 accepted as recommended, with I7 (a cap on decision-table size) not adopted for
   now. Text chosen by input counts as input: `Tainted` text has no character, byte or positional
   access outside an audited list of decoder modules (I2, I6); scalars drawn from input stay
   labelled (`Tainted int`, `Tainted bool`; I3, which also settles CCAM Q-L6); a labelled integer
   still prints as plain digits (I4); under control that input decides, no literal text may reach a
   sink, join a text type, be stored outside the region or be returned, unless the condition is a
   declared decision (a whole-value comparison with fixed text, a validator's yes/no,
   `parse_enum`, a constant-pattern match), and inside a loop whose trip count comes from input a
   decision does not declassify (I5). This replaces S6's acceptance of implicit flow (I1). CCAM
   mirrors the rule in the same release, so Q-L7 becomes a rule (I8). The test that accepts the
   attack moves to `tests/reject` (I9).
10. **Audited decoders may unmark numbers** (13:35): a decoder module on the audited list (I2,
    I6) may explicitly turn a `Tainted int` or `Tainted bool` it has decoded into an unlabelled
    scalar, so that, for example, the compiler can use the value of a literal it has read. The
    exception covers numbers only, never text or bytes. Every unmarking site is counted in the
    audit, and CI holds the count under a ceiling that only a reviewed change may raise. The
    per-byte test and rule R4 still apply to an unmarked number, so it cannot be turned back into
    text that escapes the label. The value remains attacker-chosen; size and resource limits
    (#1102) are unaffected. The implementation carries adversarial tests that try to launder text
    through unmarked numbers (character-by-character rebuilding, lookup tables, loops counted by
    input), and David asked to see how the rule stands up to them.
11. **A labelled number turned into a string gives untrusted text** (14:12), amending I4: the
    adversarial tests for decision 10 (#1110) showed that `int_to_str(n)` or `$"{n}"` of a
    `Tainted int` gave trusted text, and comparing that text with fixed text (`d == "60"`) was an
    unlabelled decision that reopened the per-byte channel without any decoder. Converting a
    labelled number to a string, by `int_to_str`, interpolation or any other conversion, now
    gives `Tainted` text. Printing a labelled number directly (`print`/`println` with a number
    hole) still writes its plain digits, because the output routine encodes what it prints and
    allows no comparison. The same holds for validators: a labelled number's digits wrapped back
    in `taint` cannot launder it through `validate_int`.
12. **The compiler goes through Seachest's public interface** (14:13): the compiler's three uses
    of SHA-256 (pinning Seachest's files, sealing the native image, checking privileged pins) call
    a public Seachest service instead of `sc_sha256`, and the compiler's privilege to reach
    Seachest's internals (`PRIV_SEACHEST_INTERNAL`) is removed with its pin list. Because opening
    a full module handle seeds the DRBG, which a hash does not need, Seachest gains a digest-only
    handle that runs the SHA-256 self-test and the integrity test and refuses every service that
    needs randomness; its design needs the Seachest lane's review. Any error from it stops the
    build. Done as its own pull request immediately after #1074 and #1085, so that it does not
    delay them; until then Seachest's security policy states the compiler's current exception.
13. **The compiler uses a small public SHA-256 function, not the full module** (15:29),
    amending decision 12: the first implementation (#1112) made the compiler compile all of
    Seachest, which cost about 50% more self-compile time, 46% more allocation and a 20% larger
    native compiler, and broke the 64 MiB native self-compile test through the integrity test
    over the compiler's own image. Instead Seachest offers one small public function that runs
    the SHA-256 known-answer test once per process (refusing, and entering the error state, if it
    fails) and returns the digest, marked not approved; it calls the same internal SHA-256 as
    the module, so there is one implementation. The compiler includes only that file and
    `sha256.cap`; `PRIV_SEACHEST_INTERNAL` is still removed. The digest-only handle built in #1112
    stays available to programs that want approved digests without a DRBG. Both need the
    Seachest lane's review. Separately, David asked whether storing a password as a plain hash
    (CWE-916) can be made inexpressible; that is being investigated as its own piece of work.
14. **Fast hashes of input closed** (15:41), from the CWE-916 investigation, which found that main
    accepts at least four ways to store a fast hash of typed input (`hash()` of validated or
    escaped text, a hand-written hash over its bytes, Seachest's SHA-256 over copied-out bytes),
    while the atlas lists CWE-916, 759 and 760 as prevented:
    a. CWE-916, 759 and 760 are closed by the passwordless design (decision 7; no password field
       in typed Html, Gangway or Shroud) together with the rules below, and the atlas says
       plainly that a password typed into free text cannot be recognised by the compiler.
    b. An unkeyed digest of input-derived data may only be compared with an expected value (a
       declared decision yielding a bool); it can never be stored, sent or printed.
    c. Input digests that must be stored or published (ETags, deduplication) go through AES-CMAC
       under an opaque, deployment-held Seachest key, so a leaked store cannot be attacked
       offline. Unkeyed digests of program-owned data (the compiler's pins, decision 13) are
       unaffected.
    d. (15:50) "Came from input" survives validators and escapers: see decision 15.
15. **An origin mark that validation does not remove** (15:50). Text and values computed from
    input carry a "came from input" mark separate from the `Tainted` label. Validators
    (`validate_*`, `parse_enum`) and escapers (`escape_*`) still remove `Tainted`, so validated
    text reaches SQL, HTML, files and output as before, but they keep the origin mark, and it
    flows through anything computed from the value (joins, slices, interpolation, numbers
    derived from it). The mark has two effects: an unkeyed digest of marked data falls under
    decision 14b (compare only; store or publish through 14c's AES-CMAC); and a comparison of
    marked text counts as a decision about input, so it does not declassify inside a loop whose
    trip count comes from input (I5) and R4 governs what is written under it. No validator is
    exempt (a PIN is a short number; an identifier validator accepts most passwords). This
    closes `hash(validate_ident(x))`, `hash(escape_json(x))`, and rebuilding input piece by piece
    through `validate_ident(part) == "lt"` inside a loop over the input's parts.
16. **The pinned compiler compiling itself counts as one audited decoder** (15:55). Under
    decision 15 and R4/I5 the compiler could not compile itself: it validates identifiers from
    the source, loops over declarations whose number the source decides, compares names and
    stores results under those comparisons. When every file of the program is in the compiler's
    pinned set (the whole-program rule recorded under decision 10), every file counts as an
    audited decoder, so the compiler's own decisions about its source declassify, including on
    origin-marked text and unmarked numbers inside loops counted by input. Only that exact
    program qualifies; a copy of any compiler file in another program gets nothing, and every
    program the compiler compiles is checked under the full rules. The compiler's output stays
    protected by the C-source sink type.
17. **Actor Main's constructor may wait, narrowly** (15:55), confirming #1093's exemption in the
    form the re-review required: it covers only waits the constructor performs itself, only
    before it starts any other actor (checked statically: no waiting call reachable after the
    first spawn), and every closure it creates, directly or transitively, must still pass the
    no-waiting check. No actor, Main included, may read a constant that holds a function value.
18. **Decision 8 is built as a launcher** (16:52). The runtimes (C, native, stage 0) never open a
    path: `host_arg_directory` and `host_arg_parent` take only descriptors the launcher passed
    (numbers only, never a path), check each is a directory, duplicate it close-on-exec, and
    otherwise give none. A launcher script outside the program opens each directory named on the
    command line (the directory itself, or a file argument's parent) and passes the handles;
    `build/capstanc` becomes a wrapper over the real compiler binary so existing commands keep
    working, and `bin/capstan run` and the test harnesses run compiled programs through the
    launcher. A file's last name is opened only beneath its passed handle, under the exact-name
    rule. This removes the two CodeQL path-injection alerts by removing the pattern, and lands in
    the same train as #1074 and #1085.
19. **Decoded numbers keep their label everywhere** (18:21: "Let's do the responsible thing. We
    want a production language, not a high school project."). Once the bytes and length of
    untrusted text are labelled (step 3), every number a decoder produces from input (UTF-8 code
    points, text positions, Wayland fields, CBOR integers) stays labelled or origin-marked through
    the decoder's interface and every consumer (Shroud, Shackle, Aldis, the language server, the
    tools). Comparisons of such numbers are decisions about input, arithmetic keeps the mark, and
    only turning one into text or using it to look up trusted text is refused. Library decoders do
    not hand back ordinary numbers (that would let a decoder rebuild input as trusted text one code
    point at a time), and the byte-by-byte rule of decision 9 is not narrowed. Accepted cost:
    several days of migration across the decoders and their consumers.

## Recorded for review, not a decision of David's

- **#1074, CSOURCE-V0.2 §12 option B** (test authority only in a separately built test
  toolchain, PR #1085), requested by the GPT-6.2 second review. No decision of David's on this
  was found in the repository or the coordination issue. The review session adopted option B
  under David's principle that vulnerabilities must be inexpressible (a production compiler able
  to grant test authority leaves the hole expressible), and told David on 13 December, who did
  not object. David may still redirect it.
- **Rule R4 extended to numbers, within decision 9.** The adversarial tests for decision 10
  (#1110) showed that R4 as written covers only literal text, so `if (b == 60) { k = 60; }`
  followed by `char_str(k)` rebuilt input under a clean label, and a counting loop
  (`while (k < unmark(x)) k += 1;`) did the same inside a decoder. The review session treats as
  part of decision 9, which this closes without adding any permission: R4 covers every write to
  a variable outside the region under control that input decides, numbers included, and a
  decoder's declared decisions do not declassify unmarked values inside a loop whose trip count
  comes from input. David was told on 13 December and may redirect it.
- **The right to unmark (decision 10) applies only to a whole pinned program.** Pinning a
  decoder's text alone let any program include an exact copy of the compiler's lexer and use it
  to unmark its own input. The review session narrows decision 10, adding no permission: unmark
  is allowed only when every file of the program is in a pinned set (in practice the compiler
  building itself, whose pins are computed from its sources when it is built), so no other
  program gets it, even with an exact copy of a decoder. David was told on 13 December and may
  redirect it.
- **No `unmark` in the lexer; validators give origin-marked values; decision 16 covers value
  flows.** So that programs and tools that include the lexer keep compiling, the lexer reads
  literal values through `validate_int`, which (under decision 15) returns an origin-marked
  `int` rather than a `Tainted int`, so the `unmark` ceiling stays 0. The origin mark is
  enforced in types (sound through lists and fields across functions), and decision 16's
  exemption for the whole pinned compiler covers its value flows (assignments, fields,
  parameters) as well as its decisions, since otherwise the compiler could not keep
  identifiers in plain strings. Repository tools that include compiler files, and mutants of
  the compiler in mutation testing, get the exemption only from the test toolchain (#1085)
  under an explicit option, never from the production compiler. Ordinary programs get the full
  rules. Recorded by the review session; David was told on 13 December and may redirect it.
