# G1 decision record (WP9)

- **Status:** prepared 23 December 2026, reconciled 27 December 2026 (proposed; §5a). Decisions
  G1-C1 to G1-C11 **taken by David on 23 December 2026** (§4), with G1-C3 revised to reading (ii),
  G1-C12 withdrawn and G1-C13 accepted the same day; the contracts carry them. **David signed
  on 28 December 2026** (§4a): the seven contracts are acknowledged and frozen at v0.1.0 and G1 is
  accepted, with effect when #1428 merges. Prepared by Claude
  (review session) at David's request ("closing out G1", 23 December 2026), two months ahead of
  `G1-ACTION-PLAN.md` §6.
- **Candidate commit:** the head of integration train 6, `fa12dbf56aca3610e3a0a563033eb1d153fa8116`
  (tree `95f8b82c6a715e8d0b7bd6493cfc21bcfe72f8dd`), chosen by David on 27 December 2026 (§3c) for G1
  and G2. It replaces train 4's head, `38c9e81456a0f38a1cc65215614e51f4655fb51a`, whose own full run
  did not pass (`G1-BUILD-READINESS.md`). Contracts
  re-grounded against `main` 66ea208b and the train 4 stack 1a4204ec, with citations re-checked at
  `main` 8625c498 (`G1-POST-MERGE-CITATIONS.md`).
- **G0 acceptance identity:** accepted by David on 5 December 2026
  (`G0-OWNER-ACKNOWLEDGEMENT-AND-SIGNOFF.md`, #875).
- **Independent review:** GPT, of this pull request and the candidate commit (exit criterion 5); its
  findings and their triage are added below before David decides (§5, §5a for the second review and
  §5b for the final one, a **conditional pass**).
- **Files under review:** `G1-CONTRACT-MANIFEST.md` pins each contract by its SHA-256 and blob.

## 0. Scope (GPT review H05)

G1 freezes the **scalar v0.1 interfaces** I01–I07 of the native-compiler programme, at v0.1.0. It
does **not** assure the managed CCAM v0.2-M compiler programme (the migration plan's steps 2 and 3):
v0.2-M's profile, validator and evaluator are on `main`, but no G1 contract covers them, and
accepting G1 implies nothing about them. Where a contract cites v0.2-M (I04's heap envelope, I05's
labels, I07's field kinds), the citation is a reference model or a later version, not a frozen
v0.2-M interface. v0.2-M receives its own contracts and gate.

## 1. Exit criteria (`G1-ACTION-PLAN.md` §7)

| # | Criterion | Position |
|---|---|---|
| 1 | I01–I07 frozen at exact versions | Each is a v0.1.0 freeze candidate, re-grounded, carrying decisions G1-C1 to G1-C11 and G1-C13; acknowledged and frozen by David on 28 December 2026, in the order of §6 (§4a), with effect when #1428 merges |
| 2 | X01–X12 resolved, deferred by a recorded decision, or rejected | `G1-DECISION-LEDGER.md`, close-out table: X09 open (snapshot not built), X10 specified only, X07 and X12 in part; by G1-C8 each open part is a G2 obligation blocking the G2 gate |
| 3 | D-G1-1 to D-G1-6 recorded | Recorded (6 December 2026), in §3a and now in the ledger. D-G1-6's file type is settled by G1-C6: static-pie |
| 4 | Build-readiness matrix on the exact candidate commit | Full green run on the candidate David chose, train 6's head (§3c; `G1-BUILD-READINESS.md`, with its limits). It was not met on train 4's head, whose full run was cancelled in Ubuntu clang at GitHub's six-hour limit |
| 5 | Independent review, findings triaged | GPT's three reviews, triaged in §5, §5a and §5b. David accepts GPT as the reviewer (§4, 28 December 2026). The final pinned files were reviewed on 28 December 2026: conditional pass, with nothing left to do at G1 but the acknowledgements and the freezes, which David gave the same day (§4a) |

## 2. Interfaces

| Interface | Contract | Version | Verdict after re-grounding | Decisions it needs |
|---|---|---|---|---|
| I02 CCAM program bytes | `G1-WP1-I02-CONTRACT.md` | v0.1.0 | Ready once acknowledged | G1-C1 |
| I01 checked source | `G1-WP2-I01-CONTRACT.md` | v0.1.0 | Ready with conditions | G1-C1, G1-C2, G1-C3 |
| I03 result transport | `G1-WP3-I03-CONTRACT.md` | v0.1.0 | Ready with conditions | G1-C3, G1-C4, G1-C5 (G1-C12 is withdrawn, §4) |
| I04 memory | `G1-WP4-I04-CONTRACT.md` | v0.1.0 | Ready with conditions | G1-C9, G1-C10, G1-C15 |
| I05 effects and capabilities | `G1-WP5-I05-CONTRACT.md` | v0.1.0 | Ready with conditions; conditions Q2 and Q3 **met** on `main`; RG-12 to RG-14 decided (§3b) | G1-C4, G1-C11, G1-C14 |
| I06 target image | `G1-WP6-I06-CONTRACT.md` | v0.1.0 | Ready with conditions: specifies static-pie (G1-C6); the fixed-address emitter is a recorded gap blocking the default and release routes | G1-C6, G1-C4, G1-C13 |
| I07 certificates | `G1-WP7-I07-CONTRACT.md` | v0.1.0 | Ready with conditions (I06 first) | G1-C7 |

## 3. Decisions for David

Each has a recommendation; the contract's re-grounding section has the evidence. The
recommendations follow the language's design principle, that every vulnerability be inexpressible
(revised 23 December 2026 at David's direction): where a choice would leave a weakness expressible
on some route or in some conforming configuration, the recommendation removes it, even at the cost
of a code obligation.

- **G1-C1. Which record of I01 and I02 stands.** #25 (6 December) says #884 and #886 were merged
  "frozen" with David's approval; the contracts say a contract freezes only on acknowledgement, and
  none is recorded. *Recommended:* they were freeze candidates; they freeze with this record.
- **G1-C2. I01's checked boundary (X09).** The contract chooses an immutable checked snapshot; the
  code revalidates in part. *Recommended:* confirm the snapshot, as a type only the checker can construct, so that a lowering
cannot be handed an unchecked or altered tree at all (not merely refuse one it notices); building
it is a G2 obligation that blocks the G2 gate.
- **G1-C3. I01 and the exit-status rule (CWE-681, #1134).** *[Superseded the same day by reading
  (ii): see "G1-C3, revised question" below and §4. No code fix is owed.]* `main`'s status range is checked on the
  production routes and not on the CCAM route, so acceptance depends on the route. *Recommended:*
  the rule holds on every route: the checker applies it on the CCAM route too, so no route admits a
  program another refuses, and the process boundary keeps its run-time check (CWE-681, status 101).
  The CCAM route's gap is a code fix before I01 freezes.
- **G1-C4. The ASLR/DEP start-up check (train 4) in direct images.** Every `--direct` image starts
  with the check, which may exit with status 104 and write to standard error before any record, and
  opens files under /proc. I03, I05 and I06 forbid each of these as written. *Recommended:* a fixed
  platform prologue outside the program's effect set: status 104 is a start-up refusal with no
  record, reported by status alone (as D-G1-2), and I06 specifies both the emitter's image and the
  published (wrapped) image.
- **G1-C5. I03 is the test toolchain's evidence interface.** Since decision 3 of 14 December only
  `capstan-test` emits the record. *Recommended:* say so; a production transport is a later version.
  The launcher's descriptors against the record's descriptor 3 (I03 R4) go to G2 with X07.
- **G1-C6. Native executable type.** I06 freezes a fixed-address `ET_EXEC` image; decisions 4, 9
  and 10 of 15 December make native executables position-independent next, and train 4 records the
  present layouts as deviation Annex E.1.2. Options: (a) freeze v0.1.0 as an interim profile under
  E.1.2, static-pie as v0.2.0; (b) hold I06 until native PIE exists; (c) specify static-pie now, a
  code gap. *Recommended:* (c). Freezing the fixed-address
  image as a conforming profile, even an interim one, would make a load address an attacker can
  predict part of the interface; specifying static-pie makes it inexpressible in any conforming
  image. The present emitter is then a recorded code gap (Annex E.1.2): it blocks the native backend
  from becoming the default or a release route until native PIE lands, and no fixed-address image
  may be published as conforming to I06.
- **G1-C7. I07 freezes the class, not the instance.** The only instance, the #871 artifact record,
  is stale (the compiler's code has moved; the validator refuses it at train 4 with 11 errors), and
  the theorem is not replayed by the independent checker. *Recommended:* freeze the certificate
  schema and validator; re-pin and re-prove #871 and add the nightly check (Q7) in G2; #871 is not
  cited as current evidence. With G1-C6 (c), I07 v0.1.0 gains the position-independent field kind now. And because a stale
  certificate went unnoticed, the validator runs on every pull request that changes a covered
  artifact, so drift cannot pass silently (G2, blocking).
- **G1-C8. Open ledger parts as G2 obligations.** X09 (snapshot), X10 (implemented limits and
  deadlines), X07 (launcher descriptors) and X12 (profile, budget and map binding), with the missing
  vectors listed in the ledger. *Recommended:* accept them as G2 obligations, each blocking the G2
  gate.
- **G1-C9. Generational collection in I04.** It is on by default (#1075, #1101); I04 v0.1.0 put it
  outside. *Recommended:* admit it within I04-G, with the write barrier emitted by the compiler alone (no
  source construct can omit or perform it) and in the trusted base.
- **G1-C10. The heap envelope.** I04 says the heap-limit outcome is deterministic; CCAM v0.2-M makes
  `heap_exhausted` possible above the guarantee. *Recommended:* adopt the envelope; relating the
  guarantee to the native heap limit is a G2 obligation. Accept `ccam_m_eval.cap` as a second
  reference for I04-G.
- **G1-C11. I05's lists.** The compile-time codes (add CWE-22, CWE-918, CWE-434), host kinds
  13–15 (NetAddress is not an authority), the label sources and the E0/E1 classes have changed
  since 9 December. *Recommended:* accept the updated lists as v0.1.0's, with NetAddress stated as data, not an
  authority (no value of it grants a connection).

- **G1-C3, revised question (GPT B04).** GPT asks that the fix keep CCAM's signed 64-bit result.
  The direct route's `main` value is not a process status: it is CCAM's Halt value, written whole to
  the record, and the process exits 0, so nothing is narrowed. Two consistent readings of C3:
  (i) as decided, the checker refuses an out-of-range literal status from `main` on every route,
  including the direct route, which then cannot express a Halt value outside 0..255 from `main`
  (the CCAM tests would return such values from another function, and C12 adds the trap); or
  (ii) the rule binds every route that turns `main`'s value into a process status, and none of those
  narrows without the check; the direct route makes no process status, keeps the full signed 64-bit
  Halt value, and is a test-toolchain evidence route only (G1-C5), so C12 is withdrawn. Both make
  silent narrowing (CWE-681) inexpressible on every route. *Recommended:* (ii), which keeps CCAM's
  result semantics and the existing vectors, with I01 stating that the direct route is not a
  process-status route and that `capstan build`, `capstan native` and every release route apply the
  rule.
- **G1-C12. The exit-status rule on the record route (from applying G1-C3).** In record mode
  `main`'s value is written into the record and the process exits 0, so a computed status of 256 is
  reported as Halt(256) rather than stopping with status 101; CCAM v0.2-M traps it (`exit_status`,
  G2-17), but I03 v0.1.0's closed code list has no such code. *Recommended (design principle):* add
  the `exit_status` trap code to I03 v0.1.0, so the record route reports a failed run-time check as
  every other route does, and no route can report an out-of-range status as a result.
  *[Withdrawn 23 December 2026 with G1-C3 reading (ii): §4.]*
- **G1-C13. The image validator of record (I06 R4).** Train 4 adds a post-link check and a start-up
  check, but `bin/capstan` never runs `native_check`, which I06 names as the validator of record.
  *Recommended (design principle):* `native_check` stays the validator of record, and the driver
  runs it before publishing any native image, so no image it has not validated can be published;
  until it does, this is a code gap blocking the native backend's default and release routes (with
  G1-C6).

## 3a. All decisions in one place (GPT review B03)

| Id | Decision | Taken |
|---|---|---|
| D-G1-1 | Keep v0.1's integer reading of JSON numbers; a strict profile is a new version | David, 6 December 2026 |
| D-G1-2 | Reserve the platform record kind until its registry is approved | David, 6 December 2026 |
| D-G1-3 | Physical failure and quota distinguished in a versioned extension (I04-PA) | David, 6 December 2026 |
| D-G1-4 | Noninterference deferred explicitly | David, 6 December 2026 |
| D-G1-5 | Keep both source-ceiling layers, the tighter applying | David, 6 December 2026 |
| D-G1-6 | First frozen target Linux x86-64 SysV static ELF; file type settled by G1-C6 (static-pie) | David, 6 December 2026; G1-C6, 23 December 2026 |
| G1-C1 to G1-C11 | As §3 | David, 23 December 2026 |
| G1-C3 revised to reading (ii); G1-C12 withdrawn; G1-C13 accepted | By the design principle, at David's direction (§4) | 23 December 2026 |

**Versioned deferrals and G2 obligations.** X04 is deferred to **I04 v0.2.0** (the I04-PA
extension); X11 to **I05 v0.2.0** (the observer model and relational property). The open parts of
X07, X09, X10 and X12 are G2 obligations (G1-C8), each blocking the G2 gate, and land as **v0.2.0**
of the interfaces they change: X07 in I03 and I05, X09 in I01, X10 in I01, I02, I06 and I07, X12 in
I01 and I07. Also G2 obligations blocking the G2 gate: the snapshot type (G1-C2), the heap-guarantee
relation (G1-C10), the #871 re-pin and re-proof with a freshness check on every change to a covered
artifact (G1-C7, GPT H02), and independent validation of the start-up check's jump target (GPT H01;
implemented in train 4, see `tools/ccam_startup.py` `verify` and `tests/unit/ccam_startup_verify.py`).

**Named acknowledgements.** Each interface's producer and consumer roles are those its contract
names (I02: CCAM/Formal, Native; I01: Frontend, CCAM and Security; I03: Native, CCAM/Formal and the
launcher; I04: Runtime, CCAM, Native and Formal; I05: Security and Runtime, CCAM and Native; I06:
Native, Formal, Security and Integration; I07: Formal, Native and Security). Every role is held by an
agent lane, so under §6 each acknowledgement is David's (or an outside reviewer's he engages); none
is an agent's. They are recorded in §4.

## 3b. Raised after train 6 (27 December 2026)

- **G1-C14. I05's rules after train 6. Decided by David, 27 December 2026.** Train 6 (#1370) labelled
  numbers computed from input, refused fixed text that input chooses where control repeats, removed
  `trust()`, and added `unmark()`, which clears the label of a number. David accepted the first
  three into I05 v0.1.0, and chose that `unmark()` be removed from the language, not accepted as an
  exception. The removal is a compiler change of its own, which could start once concurrency merged
  (27 December 2026), and merging it needs David's yes; until then its count of uses stays 0. I05 §§3.5, 4.5, 8 and 10 item 6 carry this
  (findings RG-12 to RG-14). The assured scalar scope, I05-S, is not affected.
  *Told to David after the choice, because the card did not say it:* the compiler's own exact program
  is exempt from these rules by an earlier decision (decision 16 of 13 December 2026), without any
  call of `unmark()`. Removing `unmark()` leaves that exemption in place; I05 §4.5 now states it.
- **G1-C15. The heap promise by size and count. Decided by David, 28 December 2026.** I04 §4.5 promised
  that an allocation succeeds while the reachable size stays within a guarantee `G`. Neither runtime
  moves objects, so neither can keep that near its limit. David chose to restate the promise with the
  live bytes, the number of live blocks and the size asked for (`HEAP-GUARANTEE.md` section 6, option 1).
  *Its cost:* a program's author has to bound how many objects it keeps, not only their size.
- **I01's ceilings.** A change of two I01 §5 ceilings (tokens 500,000 to 1,000,000; syntax nodes
  250,000 to 500,000) has been proposed for after the concurrency train. David has not decided it.
  Freezing I01 v0.1.0 first is sound, and makes that change a new I01 version. *Recommended:* freeze
  first; the assured scalar programs are far below both ceilings.

## 3c. Which commit is the candidate (for David; second review, R4)

Criterion 4 asks for the build-readiness matrix on the **exact** candidate commit. The split run on
`e49ccc97` is **not** a pass on `38c9e814`: it is another commit, and it is recorded as evidence only.

| Option | Commit and tree | For | Against |
|---|---|---|---|
| A. Keep train 4, and run it again with the split workflow | `38c9e814`, tree `66d06d61` | No re-baseline. GPT's preferred resolution | Needs a new workflow that checks out one commit and runs another's scripts, and 6 to 8 hours of GitHub's queue. That commit has the contracts before their re-grounding and has no decision record, so the frozen texts would have to be pinned elsewhere |
| B. Re-baseline to train 5 | `9a23d5b36892bf59d33607ccc1a8659fc1c8b9dc`, tree `d79d144809ff2b5acb0128ac9d03164dd9926536` | Full run green in one attempt on the exact commit ([51819811739](https://github.com/DavidFernee/Capstan/actions/runs/51819811739)); it holds the contracts, the decision record and the split workflow; I05's lists are exact there | Behind `main`: it lacks train 6's untrusted-text rules, and G2 would start from an older compiler |
| **C. Re-baseline to train 6 (recommended)** | `fa12dbf56aca3610e3a0a563033eb1d153fa8116`, tree `95f8b82c6a715e8d0b7bd6493cfc21bcfe72f8dd` (`main` `8625c498` has the same tree) | Full run green on the exact commit ([51880414391](https://github.com/DavidFernee/Capstan/actions/runs/51880414391)); everything in B; the same commit serves as the G2 candidate | One Mac part passed on the second attempt, because GitHub had no Mac for the first; needs G1-C14 before I05 freezes |

The scalar sources that I02, I03 and layout S rest on (`verification/ccam_core.cap`, `ccam_calls.cap`,
`ccam_direct_elf.cap`, `ccam_native_x64.cap`, `native_elf64.cap`, `CCAM.md`, `CCAM-JSON-DECODER.md`,
`ccam-v0.1.schema.json`) are byte for byte the same from `66ea208b` to `8625c498`, so the choice does
not change them. Concurrency (#1355) changes the checker and merged on 27 December 2026 as `828a6848`,
after the choice below, so `main` has moved past all of these commits; it does not change those files.
The candidate is a commit, not a branch.

**David's choice:** option C, train 6 (`fa12dbf5`, tree `95f8b82c`), as the version that G1 and G2 are
judged on. Taken on a decision card in the project thread. **Date:** 27 December 2026. It accepts
neither gate and freezes no contract. G1-C14 (§3b) was therefore needed
before I05 freezes; David took it the same day.

## 4. Acknowledgement and acceptance

Completed by David, or recorded from David's own answers:

| Item | Decision / acknowledgement | By | Date |
|---|---|---|---|
| G1-C3 (revised), G1-C12, G1-C13 | David directed that these be answered by the design principle (every vulnerability inexpressible: "I think you can answer them with the design principle!"). Applied: **G1-C3 reading (ii)**: the 0..255 rule binds every route that turns `main`'s value into a process status, and none narrows without the check; the direct route makes no process status, keeps CCAM's full signed 64-bit Halt value and is a test-toolchain evidence route only (G1-C5); silent narrowing (CWE-681) is inexpressible on every route. **G1-C12 withdrawn** (it followed only from reading (i)). **G1-C13 accepted**: `native_check` is the validator of record and the driver runs it before publishing any native image; until it does, that gap blocks the native backend's default and release routes | David (by the principle), applied by the review session | 23 December 2026 |
| G1-C1 to G1-C11 | Decided as recommended in §3 (in his conversation with the review session: "Yes, OK to proceed", after the recommendations were revised under the design principle) | David | 23 December 2026 |
| I01–I07 frozen at v0.1.0 | All seven acknowledged for every role and frozen, in the order of §4a; effective when #1428 merges | David (decision card in the project thread) | 28 December 2026 |
| Candidate commit (§3c) | Train 6, `fa12dbf5`, tree `95f8b82c` | David | 27 December 2026 |
| G1-C14 (§3b) | Train 6's untrusted-text rules accepted into I05 v0.1.0; `unmark()` to be removed from the language | David (decision card in the project thread) | 27 December 2026 |
| G1-C15 (§3b) | I04's heap promise restated by live bytes, live blocks and the size asked for | David (decision card in the project thread) | 28 December 2026 |
| Reviewer eligibility (§5a, R5) | GPT accepted as the independent reviewer for G1, knowing that it has prior involvement in the programme and claims no organisational independence. David sends it the final files | David (decision card in the project thread) | 28 December 2026 |
| G1 accepted | Accepted, with X01 to X12 acknowledged in `G1-DECISION-LEDGER.md` and their open parts carried to G2; effective when #1428 merges | David (decision card in the project thread) | 28 December 2026 |

### 4a. The acknowledgements and the freeze

David signed on 28 December 2026 (Melbourne), by choosing "Sign and freeze all seven" on the decision card
"Sign gate G1, freezing all seven contracts now?" in the project thread. The card said that the choice
was the signature and listed what it covers: the seven contracts for all 28 producer and consumer
roles, the 12 cross-contract items with their unfinished parts carried to G2, the freeze at v0.1.0 in
the order below, and the acceptance of G1. An agent wrote this record from that answer; no agent
acknowledged anything (Q1 of 9 December 2026).

**It takes effect when the pull request that holds this record (#1428) merges**, which David approves
separately. Until then the contracts on `main` are freeze candidates.

What is frozen is the text at commit `498efe91d864620af869df8b0b55ea536365c0a2`, by the full SHA-256 in
`G1-CONTRACT-MANIFEST.md`, which is the text the final review read (§5b).

| Order | Contract | SHA-256 begins | Roles acknowledged | By | Date |
|---|---|---|---|---|---|
| 1 | I02 | `d8ceef4fdd970706…` | Producer: CCAM; Consumer: Formal; Consumer: Native; Consumer: Frontend (§9) | David | 28 December 2026 |
| 2 | I04 | `82586792223ecc4a…` | Producer: Runtime; Producer: CCAM; Consumer: Native; Consumer: Formal (§13) | David | 28 December 2026 |
| 3 | I01 | `eed8d1cb767070e8…` | Producer: Frontend; Consumer: CCAM; Consumer: Formal; Consumer: Native; Consumer: Security (§9) | David | 28 December 2026 |
| 4 | I03 | `2f0bdba550f41e0f…` | Producer: Native; Producer: CCAM; Consumer: Formal; Consumer: launcher (§13) | David | 28 December 2026 |
| 5 | I05 | `57f7335fc73f05d1…` | Producer: Security; Producer: Runtime; Consumer: CCAM; Consumer: Native (§13) | David | 28 December 2026 |
| 6 | I06 | `670182f94ed7e1de…` | Producer: Native; Consumer: Formal; Consumer: Security; Consumer: Integration (§13) | David | 28 December 2026 |
| 7 | I07 | `d1b4dbebccf9887b…` | Producer: Formal; Producer: Native; Consumer: Security (§14) | David | 28 December 2026 |

The contract files keep the words "freeze candidate" and "pending" in their own status lines and role
tables: a change to them would change the hashes that were reviewed and signed. This table is the
record those rows ask for, and it prevails over them. From the freeze on, a change to a contract is a
new version and needs David's approval. That includes the proposed rise of the program size ceilings
in I01, which David was told would need a new version.

Accepting G1 says nothing about G2, which is open, and is not a claim that the implementation meets the
contracts (`G2-ACCEPTANCE-MATRIX.md`).

## 5. Independent review and triage

**GPT, 23 December 2026**, of PR head `027c052c` against the candidate implementation `1a4204ec`
(the train 4 stack). Verdict: **hold G1 acceptance pending corrections**; I02 ready; I01, I03, I04
and I05 ready with conditions; I06 and I07 not ready. It independently checked the 24 scalar CCAM
vectors, the 59 grant-reference self-checks, the artifact-record consistency and its negative
controls, the two stale #871 digests, and the candidate's formal-verification CI. It made no change
to the repository. Triage:

| Finding | Disposition |
|---|---|
| B01 Decisions not yet in the contracts | Done after the reviewed head: `3a988b50` writes G1-C1 to G1-C11 into all seven contracts, each change marked; for the second review |
| B02 Build matrix not run on the candidate | Open: train 4's full run (Ubuntu GCC and Clang, macOS Clang, CodeQL, formal verification) on its exact head, recorded in `G1-BUILD-READINESS.md`; condition of every freeze (§6) |
| B03 Ledger not final | §3a consolidates D-G1-1 to D-G1-6 and G1-C1 to G1-C13, gives each deferral its version and each G2 obligation its interface version, and names the acknowledging roles; the ledger records G1-C8 |
| B04 I01 exit status on the direct CCAM route | Settled by G1-C3 reading (ii) (§4): the direct route keeps the signed 64-bit Halt value and makes no process status; `tools/native_driver.cap` is consistent with it, and I01 states which routes are process-status routes. The I01 condition in §6 changes accordingly |
| H01 Start-up jump target not validated | Fixed in train 4 (#1185): `verify` checks that the jump lands in the program before the check and not in padding, `wrap` refuses an already wrapped image (I06 N16), with negative controls in `tests/unit/ccam_startup_verify.py` |
| H02 #871 stale | Agreed and already so recorded (G1-C7): not cited as current evidence; re-pin, re-prove and a freshness check on every change are G2 obligations |
| H03 Descriptor 3, record against launcher | G2 obligation with X07 (G1-C5), landing in I03 and I05 v0.2.0 |
| H04 Generational collection in I04 | Done in `3a988b50` (G1-C9, G1-C10): I04 §5.1 item 4, §8, §10 item 8 (invariant (I), the remembered set, the compiler-only barrier) and §4.5 (the envelope; the relation to the native heap limit a G2 obligation) |
| H05 Scope | §0 |

## 5a. Second review and triage (proposed 27 December 2026)

**GPT (OpenAI Codex), 26 December 2026**, "Capstan G1 | Second readiness review for Claude": a
follow-up evidence review of #1208 at `93b49242c121f7f62c95055bf964ea48258b1612`, the records then on
`main`, and #1217. Recommendation: **hold promotion**. It says itself that GPT has prior programme
involvement, claims no organisational independence and no authority to sign, and did not rebuild,
repeat the vector tests, check every citation, or reproduce proofs. David accepted it as the reviewer on
28 December 2026 (§4). That accepts the reviewer, not the contracts: its review is not recorded
here as an acknowledgement, and David's sign-off should not read as if it were one. The seven
contracts at the reviewed commit are the same files as on `main` `8625c498`. Triage:

| Finding | Assessment, checked against `main` 8625c498 | Disposition | Owner | Evidence | Date |
|---|---|---|---|---|---|
| R1 All seven contracts are still candidates | Agreed | **Open.** Files pinned; citations re-checked; the "train 4 merged" conditions of I03, I05 and I06 marked met. The role acknowledgements are David's | David | `G1-CONTRACT-MANIFEST.md`, `G1-POST-MERGE-CITATIONS.md` | 27 December 2026 |
| R2 X01–X12 need producer and consumer acknowledgements | Agreed: no name or date was recorded for any row | **Prepared, open.** The ledger has a row for each X item with its versioned deferral and blank acknowledgement fields | David | `G1-DECISION-LEDGER.md`, "Acknowledgements" | 27 December 2026 |
| R3 Ledger not reconciled | Agreed: it still said "G0 HOLD" and "all decisions pending", omitted D-G1-5 and D-G1-6, and called G1-C4 pending | **Done**, by an added reconciliation; the original text is kept | This session | `G1-DECISION-LEDGER.md`, "Reconciliation" | 27 December 2026 |
| R4 No green matrix on the exact candidate | Agreed for train 4. New since the review: trains 5 and 6 each passed a full run on one exact commit, with the split workflow in it | **Resolved by re-baselining:** David chose train 6 (§3c) | David | `G1-BUILD-READINESS.md`, "Runs after the split" | 27 December 2026 |
| R5 Triage, reviewer eligibility, final set | Agreed | **Reviewer accepted, review open.** This table is the triage. David accepted GPT as the reviewer on 28 December 2026 (§4); the final pinned files still need a review of what changed since `93b49242` | David | The manifest lists what changed | 27 December 2026 |
| R6 §6 and the I03 row are out of date | Agreed. Reading (i) of G1-C3 was also left in I01 (Status, §2, §10.2, §10.5, §10.6) and I03 (§4.2, §14.6), which the review did not report | **Done** | This session | §2, §6; I01 §10.7; I03 §4.2 | 27 December 2026 |

**Contract checks the review asked for.**

| Contract | Result |
|---|---|
| I02 | Unchanged. Its bound documents are the same files as at the grounding commit. The 23 scalar vectors ran in memory at `8625c498`, not through a decoder, because no decoder exists |
| I04 | Unchanged at the time of that review. G1-C9 and G1-C10 stand. Since then G1-C15 (28 December 2026) restates the heap promise in §4.5; its native relation awaits review as part of G2 |
| I01 | Reading (ii) is now stated everywhere; the 0..255 rule binds process-status routes only |
| I03 | §§4.2, 7 and 8 re-checked: the start-up check's source and the emitter are unchanged since train 4's stack; status 104 stands |
| I05 | §§4.2, 5.2 and 10 re-checked for the prologue: they hold. Train 6 changed §§3.5, 4.5, 8 and 10 item 6 (RG-12 to RG-14, G1-C14). Descriptor allocation stays under X07 |
| I06 | §§3.1 and 8.1 re-checked: they hold. The padding and repeat-wrap refusals ran and passed at `8625c498` (`tests/unit/ccam_startup_verify.py`), so N16 is closed. Fixed-address output is still barred from conforming publication and from default or release use |
| I07 | Unchanged. Freezes after I06. The #871 record is still refused by its own tool at `8625c498`, with 11 errors, and is not cited |

## 5b. Final review of the pinned files (28 December 2026)

**Recommendation: CONDITIONAL PASS.** "Proceed with G1 closure, subject to acknowledgements and the
prescribed freeze sequence. Do not declare G2 readiness." David sent the reviewer the files that
`G1-CONTRACT-MANIFEST.md` pins, and pasted the reply into the project on 28 December 2026. The reply
does not name its author; it is recorded as GPT's, the reviewer David accepted (§4), because it answers
the package David sent it. It is a review. It is not an acknowledgement by any role and not David's
sign-off.

**What it checked, in its own terms:** the seven contract files, their hashes against the manifest, the
complete change since the reviewed commit, the decision-record sections it was pointed to, and the heap
argument. **What it did not:** the CI runs, the implementation's source, the allocator's behaviour and
the formal proofs "were read as referenced evidence, not independently reproduced". This record must
not be cited as a fresh run of the build matrix or of any test.

| Finding | The review's disposition |
|---|---|
| R1 All seven contracts are still candidates | Open correctly, until they are acknowledged |
| R2 Producer and consumer acknowledgements | Open correctly. No agent may presume or supply them |
| R3 Ledger | Resolved |
| R4 Candidate baseline | Resolved: train 6, kept distinct from the split run's evidence |
| R5 Reviewer eligibility | Resolved procedurally; the lack of organisational independence is disclosed |
| R6 Freeze conditions and I03's corrections | Resolved |

It found no unauthorised change of substance in the contracts, and asks for no further decision on
G1-C14 or G1-C15. What it asks to be kept:

| Point | Disposition | Where |
|---|---|---|
| `unmark()` must still be removed; its presence in the candidate compiler is no acceptance of it | Kept as an obligation (G1-C14) | #1470, done when it merges |
| The heap bound is accepted as a formulation. Three things are still to be shown about the native runtime: that `L`, `B` and `s` are exactly the allocator's blocks; the 4,096-byte coalescing rule through collection and allocation; and that alignment, reservation and the allocator's boundaries support the last step | G2 obligations, blocking the G2 gate. I04 §4.5 keeps its sentence that no native program may be described as having a heap guarantee until then | `G2-ACCEPTANCE-MATRIX.md` B6 |
| The other G2 obligations stay visible and out of G1: snapshot, certificate validator, #871, decoder and vectors, launcher descriptors, budget and map bindings | Kept (§6, "Not conditions of freezing") | `G2-ACCEPTANCE-MATRIX.md` section 4 |
| The fixed-address emitter stays out of default and release use | Kept (§6; G1-C6) | I06 Annex E.1.2 |
| Order of freezing: I02, I04, I01, I03, I05, I06, I07 | Agrees with §6 | `G1-CONTRACT-MANIFEST.md` |

**Position after it.** For every interface, general conditions 1 and 2 of §6 are met. Condition 3, the
acknowledgements, was David's; David gave them later the same day (§4a), which closes R1 and R2. No contract file changed after the review, so the hashes it
checked are the ones to freeze.

## 6. Conditions before freezing

Every item below must be true before the interface it names can be acknowledged as frozen at
v0.1.0. The acknowledgement itself (§4) comes last, after the independent review and the train 4
run. No interface is frozen by this record until then.

**For every interface, I01 to I07:**

1. GPT's independent review of this pull request and of the candidate commit has reported, and
   its findings are triaged in §5, with none against the interface left without a disposition
   (exit criterion 5).
2. Integration train 4's full run (Ubuntu gcc, Ubuntu clang, macOS clang, CodeQL, formal
   verification) is green on the candidate commit and recorded in `G1-BUILD-READINESS.md`
   (exit criterion 4). [27 December 2026: not met for train 4's head. David has since chosen
   train 6 (§3c), so this condition reads on `fa12dbf5`, whose full run passed.]
3. Each role of the contract's acknowledgement table is acknowledged by David or an outside
   reviewer he engages, and by no agent (decision Q1 of 9 December 2026).

**For each interface, in addition:**

| Interface | Conditions | Decision |
| --- | --- | --- |
| I02 | none beyond the three above | G1-C1 |
| I01 | I02 is frozen with or before it, since the scalar subset lowers to I02 v0.1.0. (The exit-status condition is withdrawn: by G1-C3 reading (ii) the direct route makes no process status, and every process-status route already applies the rule.) | G1-C1, G1-C3 |
| I03 | (a) Integration train 4 is merged to `main`, because §4.2, §7 and §8 describe its platform prologue and status 104 (G1-C4); the contract's train 4 citations are re-checked against `main` after the merge. (b) I02 is frozen with or before it | G1-C4, G1-C5 |
| I04 | none beyond the three above | G1-C9, G1-C10, G1-C15 |
| I05 | Integration train 4 is merged to `main`, because §4.2, §5.2 and §10 describe its platform prologue (G1-C4); the citations are re-checked after the merge | G1-C4, G1-C11 |
| I06 | (a) Integration train 4 is merged to `main`, because §3.1 specifies layout S's published image and §8.1 the prologue (G1-C4); the citations are re-checked after the merge. (b) I03 is frozen with or before it, since the executable is what produces the I03 record | G1-C4, G1-C6 |
| I07 | I06 is frozen first, because a record's `profile` names the frozen I06 contract file (decision Q2 of 9 December 2026) | G1-C7 |

**Position on 27 December 2026.** Train 4 merged to `main` on 25 December 2026 (UTC, `dfc764e2`), and
the citations were re-checked at `8625c498`, so condition (a) of I03 and I06 and the condition of I05
are met. I05 also needed G1-C14 (§3b), which David took on 27 December 2026.

**Position on 28 December 2026.** Every condition above is met: the final review reported (§5b), the full run on
`fa12dbf5` passed, and David acknowledged every role (§4a).

So the order is: I02 and I04 when the general conditions hold; I01 with or after I02; I03 with or
after I02; I05 when the general conditions hold; I06 with or after I03; I07 after I06. (An earlier
text of this sentence made I01 wait for a CCAM exit-status fix. That condition was withdrawn with
G1-C3 reading (ii).)

**Not conditions of freezing.** The following were decided as obligations elsewhere, and none
holds a freeze:

- the immutable checked snapshot (G1-C2), X09, X10, X07's launcher descriptors and X12's profile,
  budget and map binding (G1-C8), the relation of the heap guarantee to the native heap limit
  (G1-C10), the re-pin and re-proof of #871, and the certificate validator's run on every pull
  request that changes a covered artifact (G1-C7): each is a G2 obligation that **blocks the G2
  gate**;
- native position-independent executables (G1-C6): the fixed-address emitters are a recorded code
  gap (Annex E.1.2) that **blocks the native backend from becoming the default or a release
  route**, and no fixed-address image may be published as conforming to I06 in the meantime.
