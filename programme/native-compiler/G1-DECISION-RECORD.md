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

## 4. Acknowledgement and acceptance

To be completed by David (or an outside reviewer he engages for an interface):

| Item | Decision / acknowledgement | By | Date |
|---|---|---|---|
| G1-C12, G1-C13 | | | |
| G1-C1 to G1-C11 | Decided as recommended in §3 (in his conversation with the review session: "Yes, OK to proceed", after the recommendations were revised under the design principle) | David | 23 December 2026 |
| I01–I07 frozen at v0.1.0 | | | |
| G1 accepted | | | |

## 5. Independent review and triage

*(GPT's findings and their dispositions, added when the review reports.)*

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
| I01 | (a) The exit-status rule holds on the CCAM route: the code fix is merged to `main`, so that the checker's `main_status` is applied on every route (`tools/native_driver.cap` lines 236–241 no longer turn it off for `--direct`), with a vector showing `int main() { return 256; }` rejected on the CCAM route as on the others (`G1-WP2-I01-CONTRACT.md` §4, §7). (b) I02 is frozen with or before it, since the scalar subset lowers to I02 v0.1.0 | G1-C1, G1-C3 |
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
