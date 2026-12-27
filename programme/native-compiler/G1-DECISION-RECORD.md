# G1 decision record (WP9)

- **Status:** prepared 23 December 2026; decisions G1-C1 to G1-C11 **taken by David on 23 December
  2026** (§4); the contracts carry them; the interfaces are not yet acknowledged as frozen and G1 is
  **not accepted**. Prepared by Claude
  (review session) at David's request ("closing out G1", 23 December 2026), two months ahead of
  `G1-ACTION-PLAN.md` §6.
- **Candidate commit:** the head of integration train 4, recorded in `G1-BUILD-READINESS.md`
  ("Candidate run") once its full run is green. Contracts re-grounded against `main` 66ea208b and
  the train 4 stack 1a4204ec.
- **G0 acceptance identity:** accepted by David on 5 December 2026
  (`G0-OWNER-ACKNOWLEDGEMENT-AND-SIGNOFF.md`, #875).
- **Independent review:** GPT, of this pull request and the candidate commit (exit criterion 5); its
  findings and their triage are added below before David decides.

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
| 1 | I01–I07 frozen at exact versions | Each is a v0.1.0 freeze candidate, re-grounded, carrying decisions G1-C1 to G1-C11; none is frozen until acknowledged, in the order and under the conditions of §6 |
| 2 | X01–X12 resolved, deferred by a recorded decision, or rejected | `G1-DECISION-LEDGER.md`, close-out table: X09 open (snapshot not built), X10 specified only, X07 and X12 in part; by G1-C8 each open part is a G2 obligation blocking the G2 gate |
| 3 | D-G1-1 to D-G1-6 recorded | Recorded (6 December 2026). D-G1-6's file type is settled by G1-C6: static-pie |
| 4 | Build-readiness matrix on the exact candidate commit | Train 4's full run (Ubuntu gcc, Ubuntu clang, macOS clang, CodeQL, formal verification), recorded in `G1-BUILD-READINESS.md` |
| 5 | Independent review, findings triaged | GPT's review, triaged in §5 |

## 2. Interfaces

| Interface | Contract | Version | Verdict after re-grounding | Decisions it needs |
|---|---|---|---|---|
| I02 CCAM program bytes | `G1-WP1-I02-CONTRACT.md` | v0.1.0 | Ready once acknowledged | G1-C1 |
| I01 checked source | `G1-WP2-I01-CONTRACT.md` | v0.1.0 | Ready with conditions | G1-C1, G1-C2, G1-C3 |
| I03 result transport | `G1-WP3-I03-CONTRACT.md` | v0.1.0 | Ready with conditions | G1-C4, G1-C5, G1-C12 |
| I04 memory | `G1-WP4-I04-CONTRACT.md` | v0.1.0 | Ready with conditions | G1-C9, G1-C10 |
| I05 effects and capabilities | `G1-WP5-I05-CONTRACT.md` | v0.1.0 | Ready with conditions; conditions Q2 and Q3 **met** on `main` | G1-C4, G1-C11 |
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
- **G1-C3. I01 and the exit-status rule (CWE-681, #1134).** `main`'s status range is checked on the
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

## 4. Acknowledgement and acceptance

To be completed by David (or an outside reviewer he engages for an interface):

| Item | Decision / acknowledgement | By | Date |
|---|---|---|---|
| G1-C3 (revised), G1-C12, G1-C13 | David directed that these be answered by the design principle (every vulnerability inexpressible: "I think you can answer them with the design principle!"). Applied: **G1-C3 reading (ii)**: the 0..255 rule binds every route that turns `main`'s value into a process status, and none narrows without the check; the direct route makes no process status, keeps CCAM's full signed 64-bit Halt value and is a test-toolchain evidence route only (G1-C5); silent narrowing (CWE-681) is inexpressible on every route. **G1-C12 withdrawn** (it followed only from reading (i)). **G1-C13 accepted**: `native_check` is the validator of record and the driver runs it before publishing any native image; until it does, that gap blocks the native backend's default and release routes | David (by the principle), applied by the review session | 23 December 2026 |
| G1-C1 to G1-C11 | Decided as recommended in §3 (in his conversation with the review session: "Yes, OK to proceed", after the recommendations were revised under the design principle) | David | 23 December 2026 |
| I01–I07 frozen at v0.1.0 | | | |
| G1 accepted | | | |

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
   (exit criterion 4).
3. Each role of the contract's acknowledgement table is acknowledged by David or an outside
   reviewer he engages, and by no agent (decision Q1 of 9 December 2026).

**For each interface, in addition:**

| Interface | Conditions | Decision |
| --- | --- | --- |
| I02 | none beyond the three above | G1-C1 |
| I01 | I02 is frozen with or before it, since the scalar subset lowers to I02 v0.1.0. (The exit-status condition is withdrawn: by G1-C3 reading (ii) the direct route makes no process status, and every process-status route already applies the rule.) | G1-C1, G1-C3 |
| I03 | (a) Integration train 4 is merged to `main`, because §4.2, §7 and §8 describe its platform prologue and status 104 (G1-C4); the contract's train 4 citations are re-checked against `main` after the merge. (b) I02 is frozen with or before it | G1-C4, G1-C5 |
| I04 | none beyond the three above | G1-C9, G1-C10 |
| I05 | Integration train 4 is merged to `main`, because §4.2, §5.2 and §10 describe its platform prologue (G1-C4); the citations are re-checked after the merge | G1-C4, G1-C11 |
| I06 | (a) Integration train 4 is merged to `main`, because §3.1 specifies layout S's published image and §8.1 the prologue (G1-C4); the citations are re-checked after the merge. (b) I03 is frozen with or before it, since the executable is what produces the I03 record | G1-C4, G1-C6 |
| I07 | I06 is frozen first, because a record's `profile` names the frozen I06 contract file (decision Q2 of 9 December 2026) | G1-C7 |

So the order is: I02 and I04 when the general conditions hold; I01 once the CCAM exit-status fix
has landed; I03, I05 and I06 once train 4 has merged; I07 after I06.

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
