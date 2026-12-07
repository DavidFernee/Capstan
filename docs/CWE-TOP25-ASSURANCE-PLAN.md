# 2025 CWE Top 25 assurance work plan

Target: **all 25 of MITRE's 2025 CWE Top 25**, for the April 2027 conference (David, 7 December
2026). This replaces the 4 December plan, which claimed 18 and said all 25 would not be claimed.
The tracking issue is [#861](https://github.com/DavidFernee/Capstan/issues/861); this document is
kept in line with it through the docs lane. The standing and layer columns below are copied from
the generated atlas ([CWE-ATLAS.md](CWE-ATLAS.md), "The 2025 CWE Top 25") at `main` `289f244d`; the
atlas governs where they differ. Starting evidence revision for the predicates:
`6f14253d3196efd88e8d563cf887b7a217ad8371`. Freeze a release candidate for validation of new work.

**Every claim states its scope in the claim itself.** Two of the 25 (863 and 20) are prevented
*relative to a stated specification*: what remains is a wrong specification, which is a
requirements error. The papers say so in the headline, not in a footnote.

**Each claim names the layer that removes the weakness** (David, 7 December; the atlas records it
per attempt, #894, so the paper's table is generated from the tests):

- **language:** the checker and type system, including the typed contracts it enforces on builtins;
- **runtime:** checks the compiler always emits, ending in a safe stop;
- **stdlib:** what the shipped library offers, or does not offer (no deserialiser, no unchecked
  copy, no outbound network);
- **webserver:** Topsail (planned);
- **auth:** the authentication libraries, Gangway and Mainmast (planned).

The outer layers cannot be routed around because of assumption A2: Capstan offers no listening or
serving API except declared entry points, so a program can bypass Topsail or Gangway only through
`trust()`. The assumptions each layer rests on are stated with it: the operating system (A1), the
browser (352) and the format parsers (434).

Each row proposes a predicate for a C-free supported profile. Review its adequacy against the full
CWE definition before counting a full-entry guarantee. Application-dependent rows quantify over
applications satisfying a stated contract, with separate evidence that deployment enforces that
contract. A missing feature earns no unconditional claim about applications that need the feature.

| CWE | Standing (atlas) | Layers (atlas) | Candidate predicate | First implementation or proof obligation |
|---|---|---|---|---|
| 79 | Prevented: rejected at compile time | language | Untrusted text cannot become active HTML or script at a supported browser sink | Close all sink and context typing gaps |
| 89 | Prevented: attempt compiles but has no effect | language, stdlib | Untrusted SQL values cannot alter the parsed query structure | Prove parameterisation across database adapter |
| 352 | Not applicable (yet) | — | Protected browser state changes require a valid request-bound anti-forgery check | Define session and request contract and enforce at middleware |
| 862 | Prevented under a stated threat-model assumption | language | Every protected effect requires the matching authority | Prove complete mediation for declared effects |
| 787 | Prevented: stopped safely at run time | runtime | Every covered write stays within its live object | Checker, lowering and runtime refinement |
| 22 | Possible only through an audited escape hatch | partial: language, stdlib | Covered file access stays within a granted directory | Specify symlink and race semantics at filesystem interface |
| 416 | Prevented: rejected at compile time | language | No covered access uses a freed object | Prove managed heap and collector invariants |
| 125 | Prevented: stopped safely at run time | runtime | Every covered read stays within its live object | Share object-bounds proof with CWE-787 |
| 78 | Prevented: attempt compiles but has no effect | language, stdlib | Untrusted values cannot change executable or shell syntax in supported process APIs | Prove adapter and child interpretation assumptions |
| 94 | Inexpressible: no such construct or API exists | language | External data cannot become executable code through supported interfaces | Audit dynamic loading and code-generation boundaries |
| 120 | Prevented: rejected at compile time | stdlib | Every covered copy fits the destination | Inventory copies and prove length and capacity invariants |
| 434 | Not applicable (yet) | — | Uploads cannot become executable or escape the declared storage policy | Define upload-type, storage and serving contract |
| 476 | Prevented: rejected at compile time | language | Optional absence never reaches a dereference | Prove checker and native representation correspondence |
| 121 | Inexpressible: no such construct or API exists | language | Covered writes cannot escape their stack objects | Prove frame and stack-slot isolation, separately from exhaustion |
| 502 | Inexpressible: no such construct or API exists | stdlib | Decoding untrusted input cannot instantiate behaviour or violate the closed schema | Specify decoder admission and prove correspondence |
| 122 | Prevented: stopped safely at run time | runtime | Covered writes cannot escape their heap objects | Prove allocator and lowering preserve object boundaries |
| 863 | Logic or design decision: beyond any language | — | Effects satisfy a supplied authorisation policy | State policy as an independent specification and prove implementation refinement |
| 20 | Logic or design decision: beyond any language | partial: language | Unvalidated data cannot cross an interface with a declared input predicate | Prove provenance and validator adequacy for each predicate |
| 284 | Prevented: rejected at compile time | language | All declared resource accesses are mediated by policy | Identify bypass paths and quantify over the deployment boundary |
| 200 | Prevented: rejected at compile time | language | Covered observations cannot disclose data above the permitted classification | Define observations, declassification and trusted sinks |
| 306 | Prevented under a stated threat-model assumption | language | Every declared critical operation requires authenticated identity | Bind verified identity to the dispatch contract |
| 918 | Inexpressible: no such construct or API exists | stdlib | Covered outbound requests stay within authorised destinations | Specify connectivity, name resolution and redirect policy |
| 77 | Prevented: rejected at compile time | language | Untrusted arguments cannot change command structure at supported sinks | Verify supported command grammars and adapters |
| 639 | Prevented: stopped safely at run time | language, runtime | A grant for one object cannot authorise access to another object | Prove identity binding through lookup and access |
| 770 | Prevented: stopped safely at run time | runtime | Covered allocations respect declared budgets under admitted workloads | Prove accounting across API, runtime and concurrency boundaries |

**Prevented now: 20.** #861's 19 counted neither 862 nor 79; since then D1's input labels (#897)
and the across-statements HTML rule (#910) moved both to prevented, and 22 is counted below as
remaining, because its prevention still runs through the audited `trust()`. Keep the 20 green and
back them with proof: tie the run-time and memory verdicts to the HOL end-to-end proof, and restate
R2, R3 and D1 as predicates proved against the checker. For 79, typed `Html` (#911, design #912)
makes invalid HTML inexpressible, which strengthens the claim (David, 7 December).

## The remaining five

- **22, path traversal (stdlib).** Prevented today only through the audited `trust()`. To make it
  clean, file access becomes capability-scoped (a granted directory, SEC-STDLIB-001), so no
  `trust()` is needed.
- **352, CSRF (webserver and auth).** Cookieless authentication (David, 3 December;
  AUTH-FORMS-RFC Amendment 1). Every protected route requires a request signature the page itself
  computes, so there is no ambient credential for a forged cross-site request to carry. The route
  dispatcher refuses a protected route without a verified signature, with no opt-out except
  `trust()`. Needs Topsail and Gangway, plus a checker rule.
- **434, unrestricted upload (webserver).** Builds on the Schooner file-safety decision (#881): the
  upload API takes a declared format type, and bytes that do not parse as that format are refused;
  files are stored in classified storage, never served as code, and only with their fixed content
  type; there is no "accept anything" form.
- **863, incorrect authorisation (language; a logic error turned into a specification error,
  David, 5 December).** The program states its authorisation rule as a short declarative
  specification, separate from the policy code, and HOL proves the policy implements it. Claim:
  every effect satisfies its stated authorisation specification.
- **20, improper input validation (language).** All input is already `Tainted` (D3). Every
  interface states its input predicate, and each standard validator is proved in HOL to accept
  exactly that predicate. Claim: no unvalidated data crosses an interface with a declared predicate.

## Beyond the Top 25: integrity by construction (David, 7 December)

- **353, 354 and 345: `Sealed<T>`.** Data read back from storage or received from outside arrives
  sealed. The only way to get the `T` out is to verify it (an authenticated decryption, a MAC or a
  signature, with Seachest's approved algorithms); there is no unchecked escape, not even
  `trust()`. The matching writes and sends seal automatically. Layers: stdlib and Schooner (it
  matches NS5's authenticated packets and v0.6 `open()`'s tag check); the language adds one rule, that
  a `Sealed<T>` cannot be used as a `T`. The stated limit is key management. After D1.

## Execution order

1. D1, input labels (862). Done (#897).
2. Templates (79). The across-statements rule is done (#910); typed `Html` is in progress (#911).
3. The authorisation specification and its proofs (863).
4. Input predicates (20).
5. 352 and 434, as Topsail, Gangway and the formats land.

About six to eight weeks of focused work (#861). Alongside, for every row:

- Freeze predicates, supported profile, environmental assumptions and mapping acceptance criteria.
- Establish shared foundations: frame and object bounds, collector correctness, authority and
  provenance, and resource accounting.
- Bind source and runtime results to executable evidence at one frozen revision. Record
  machine-check replay, independent reproduction, and any residual obligations.
- Publish a per-row disposition and count only rows meeting the declared threshold. Preserve
  separate counts for scoped guarantees and full-entry executable guarantees.

## Already done from the 4 December list

CWE-798 extended to comments (CWE-615, #888); CWE-72 and six relatives (#890); CWE-1389 (#887);
XSS same-expression contexts.

## Rules

- Claim items on #25 before starting.
- Atlas changes need `tools/k0/study.py` re-run, as CLAUDE.md says.
- Never weaken an atlas test: a closed gap is reclassified by its test failing.
- This document is changed through the docs lane.

The register contains proposed obligations, not 25 completed proofs. "Prevented" is the atlas's
verdict for the attempts it holds, under the stated scope; it is not a proof. The signed relocation
guard and its isolated endpoint tests are useful leads for the native correspondence work. They do
not discharge the shared compiler proof.
