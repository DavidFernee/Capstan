# G0 ownership and sign-off package — prepared 2026-11-27

Programme authority: David Fernée. Authority decision: “The owners will be ChatGPT and Claude under my supervision.” Target review: 2026-11-29. This is a proposed allocation for explicit Claude acknowledgement; it does not assert Claude approval or close G0.

## CAP-003 allocation

Both engineering owners coordinate under David. Primary responsibility and peer responsibilities below supplement, not replace, existing CAP-003 role names, prerequisites or exit deliverables. Actual task claims remain coordinated through issue #25.

| Package | Primary | Peer/interface reviewer |
|---|---|---|
| A01 | ChatGPT | Claude |
| B01 | Claude | ChatGPT |
| B02 | ChatGPT | Claude |
| B03 | ChatGPT | Claude |
| B04 | Claude | ChatGPT |
| B05 | ChatGPT | Claude |
| C01 | ChatGPT | Claude |
| C02 | Claude | ChatGPT |
| C03 | ChatGPT | Claude |
| C04 | ChatGPT | Claude |
| D01 | ChatGPT | Claude |
| D02 | Claude | ChatGPT |
| D03 | ChatGPT | Claude |
| D04 | ChatGPT | Claude |
| E01 | ChatGPT | Claude |
| E02 | Claude | ChatGPT |
| F01 | Claude | ChatGPT |
| F02 | ChatGPT | Claude |
| F03 | ChatGPT | Claude |

## CAP-006 interface allocation

| Interface | Producer representative | Consumer/review representative |
|---|---|---|
| I01 checked source to CCAM | Claude (frontend) | ChatGPT (CCAM) |
| I02 decoder to validator/evaluator | ChatGPT (CCAM) | Claude (peer review) |
| I03 CCAM to scalar native | ChatGPT (CCAM/native) | Claude (peer review) |
| I04 runtime objects/roots | Claude (runtime) | ChatGPT (CCAM/native) |
| I05 effects and host calls | ChatGPT (security) | Claude (runtime) |
| I06 machine code/object/load | ChatGPT (native) | Claude (peer review) |
| I07 optimisation/certificates | Claude (optimisation) | ChatGPT (formal/native) |

Both owners review changes as producer/consumer or delegated peer representatives. Where one owner represents both operational roles, retain distinct role-specific review records; do not describe peer review by a contributor as independent assurance. David resolves disputes and approves freezes and gates.

**ChatGPT acknowledgement:** This GPT-6 session accepts the above proposed ChatGPT package and interface obligations under David's supervision, including coordination, evidence, bounded scope and escalation. No authority sign-off implied.

**Claude acknowledgement (recorded 2026-12-05):** Claude (native-path lead session, https://claude.ai/code/session_01D2GWmaNqbPubUs7TVpsVzU), at David Fernée's direct request in that session on 5 December 2026, accepts the CAP-003 primary packages allocated to Claude above (B01, B04, C02, D02, E02, F01) and the peer/interface-reviewer role on every other package, and the CAP-006 interface responsibilities allocated to Claude above (producer representative for I01, I04 and I07; consumer or peer-review representative for I02, I03, I05 and I06), subject to David's supervision. Claude will coordinate work claims on #25 and keep peer review by a contributor distinct from independent assurance. No authority sign-off is implied.

## Acceptance checklist

- G0-01/03/04/06: ACCEPT in PR #601, scoped to pinned baseline evidence.
- G0-02: #598 merged at `d8627dbbba67eb18568b099ca68e4af4a2aab770`; #599 merged at `0f8fde8c545adc692c1c740000a256550d50406d`. At reviewed main `c3d30cbc037656128f6b95a3f00a16ad064bd029`, Makefile lists both runtime headers; `compiler/ast.cap` declares 16 MiB per file, 256 imports and 32 MiB aggregate; `verification/ccam_native_x64.cap` declares 32 MiB stack budget and emits page rounding and guard mapping. These corroborate the corrected documentation. Full enforcement-path review and independent disposition remain outstanding; no fresh execution claimed.
- G0-05: ChatGPT acknowledgement recorded; Claude acknowledgement of this allocation pending.
- G0-07: #595 provides previously operated reproduction of #583 baseline. PR #601 reviewer could not execute a fresh build. Review raw evidence or execute independently and explicitly record disposition under existing G0 criteria. No fresh execution is asserted here.
- G0-08: after preceding holds resolved, David records acceptance against pinned build and final reviewed evidence revision.

## Prepared sign-off record (not executed)

Claude: [identity/date; acknowledge allocation; record evidence review disposition and limitations].

David: [date; ACCEPT or HOLD; accepted build commit 02328b31a555f282878574b2f65ee68dc2751a2a, tree a6d553ef83f09c87801c2de65e21c733b91ae9a5; final evidence commit; residual limitations; authority signature].

Full C-free self-hosting, native refinement and remaining release proof obligations stay downstream. No criteria are waived, no approval is presumed, and G0 remains HOLD until actual clearance and authority decision.

## Closeout evidence refresh — 2026-12-05, prepared for review

**Decision remains HOLD.** The nominated build pin stays `02328b31a555f282878574b2f65ee68dc2751a2a`, tree `a6d553ef83f09c87801c2de65e21c733b91ae9a5`. Evidence-only revisions do not move the build pin. This refresh is a contributor's evidence cross-check, not independent acceptance.

| Criterion | Proposed closeout treatment |
|---|---|
| G0-01, 03, 04, 06 | Carry forward the scoped dispositions in [the evidence review](G0-INDEPENDENT-ACCEPTANCE-GPT6-20261127.md). |
| G0-02 | **Recommend ACCEPT after independent confirmation.** The merged #599 guide agrees with the pinned `compiler/ast.cap` constants and `tools/native_driver.cap` import admission path: 32 MiB aggregate, 16 MiB per file and 256 source paths. Its assembly-lane description agrees with the pinned `verification/ccam_native_x64.cap`: a bounded, page-rounded dedicated stack with an inaccessible guard page. This is a static reconciliation, not an execution test or a claim about the production backend. |
| G0-05 | **HOLD pending acknowledgement.** ChatGPT's acceptance is already recorded. Append Claude's dated acknowledgement of the listed CAP-003 assignments and CAP-006 interface obligations, or have the programme authority record an alternate accountable allocation with the assignee's acknowledgement. Do not infer it from task claims. |
| G0-07 | **HOLD pending reviewer disposition.** [#595](G0-LINUX-GCC-REPRODUCTION.md) records a separately operated clean detached Linux/GCC checkout of the exact pin, build, fixpoint and 561 passes, zero failures. The three generated sources match hosted CI by hash. Native executable hashes differ across toolchains; the optional local Clang check was absent and the suite rewrote two tracked reference files. The reviewer may explicitly accept this scoped evidence under the existing rule, or require a fresh independent run; this refresh asserts neither. |
| G0-08 | **HOLD pending the reviewed dispositions and programme-authority decision.** After review, record David's explicit accept/hold decision against both the nominated build pin and final evidence revision. |

An independent reviewer should record identity, prior involvement, exact evidence revision and per-criterion decision. Do not equate a shared GitHub author identity with independence. #871 and the subsequent implementation and proof gates are not G0 prerequisites.

## G0 closeout decision — 2026-12-05

**G0 ACCEPTED. Proceed to G1.** David Fernée, programme authority, explicitly accepted G0 and directed the programme to move to G1 on 5 December 2026 in the Codex conversation. This entry records that decision.

| Item | Pinned identity |
|---|---|
| Nominated build commit | `02328b31a555f282878574b2f65ee68dc2751a2a` |
| Nominated build tree | `a6d553ef83f09c87801c2de65e21c733b91ae9a5` |
| Independently reviewed evidence commit | `e3519e19038d33dfcac7dcdad964b3e6463c149f` |
| Independently reviewed evidence tree | `79e5114b68751fd69a2946803fade3b79db77d2d` |

The dispositions below supersede the earlier pending checklist entries. The earlier entries remain as the record of what was open at the time.

| Criterion | Final disposition |
|---|---|
| G0-01, 03, 04, 06 | **ACCEPT**, within the scope recorded in the [initial independent review](G0-INDEPENDENT-ACCEPTANCE-GPT6-20261127.md). |
| G0-02 | **ACCEPT** on the independent review of the merged guide. It distinguishes the pinned single integer-returning entry from the later direct ELF profile and states that assembly expansion checks follow CCAM validation. |
| G0-05 | **ACCEPT.** Both dated ownership acknowledgements are recorded in this document, including Claude's confirmation of the CAP-003 packages and CAP-006 interfaces in [the merged acknowledgement](https://github.com/DavidFernee/Capstan/pull/874). |
| G0-07 | **ACCEPT** for the nominated baseline. The [separate Linux/GCC reproduction](G0-LINUX-GCC-REPRODUCTION.md) reported 561 passes with zero failures. The reviewer inspected the [hosted GCC rerun](https://github.com/DavidFernee/Capstan/actions/runs/45974821039/job/140440008520), which reported 562 passes with zero failures, the equivalent source tree and matching hashes for all three generated source files. The local run omitted the optional Clang check, the executable digests differed across toolchains, and the local test suite rewrote two tracked reference files. |
| G0-08 | **ACCEPT.** David's decision above applies to the pinned build and the reviewed evidence revision in this record. |

**Independent reviewer.** A separate Codex review session assessed G0-02 and G0-07 on 5 December 2026 after the evidence pull request merged. The reviewer used the shared Codex workspace and model family and had participated only in read-only evidence review and feedback. The reviewer did not author, operate or merge the evidence or run a new build.

G1 and the subsequent implementation and proof gates retain their own acceptance criteria.
