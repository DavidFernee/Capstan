# 2025 CWE Top 25 assurance work plan

Target: April 2027. Scope: MITRE’s 2025 CWE Top 25. Starting evidence revision: `6f14253d3196efd88e8d563cf887b7a217ad8371`. Freeze a release candidate for validation of new work.

Each row proposes a predicate for a C-free supported profile. Review its adequacy against the full CWE definition before counting a full-entry guarantee. Application-dependent rows quantify over applications satisfying a stated contract, with separate evidence that deployment enforces that contract. A missing feature earns no unconditional claim about applications that need the feature.

| CWE | Candidate predicate | First implementation or proof obligation |
|---|---|---|
| 79 | Untrusted text cannot become active HTML or script at a supported browser sink | Close all sink and context typing gaps |
| 89 | Untrusted SQL values cannot alter the parsed query structure | Prove parameterisation across database adapter |
| 352 | Protected browser state changes require a valid request-bound anti-forgery check | Define session and request contract and enforce at middleware |
| 862 | Every protected effect requires the matching authority | Prove complete mediation for declared effects |
| 787 | Every covered write stays within its live object | Checker, lowering and runtime refinement |
| 22 | Covered file access stays within a granted directory | Specify symlink and race semantics at filesystem interface |
| 416 | No covered access uses a freed object | Prove managed heap and collector invariants |
| 125 | Every covered read stays within its live object | Share object-bounds proof with CWE-787 |
| 78 | Untrusted values cannot change executable or shell syntax in supported process APIs | Prove adapter and child interpretation assumptions |
| 94 | External data cannot become executable code through supported interfaces | Audit dynamic loading and code-generation boundaries |
| 120 | Every covered copy fits the destination | Inventory copies and prove length and capacity invariants |
| 434 | Uploads cannot become executable or escape the declared storage policy | Define upload-type, storage and serving contract |
| 476 | Optional absence never reaches a dereference | Prove checker and native representation correspondence |
| 121 | Covered writes cannot escape their stack objects | Prove frame and stack-slot isolation, separately from exhaustion |
| 502 | Decoding untrusted input cannot instantiate behaviour or violate the closed schema | Specify decoder admission and prove correspondence |
| 122 | Covered writes cannot escape their heap objects | Prove allocator and lowering preserve object boundaries |
| 863 | Effects satisfy a supplied authorisation policy | State policy as an independent specification and prove implementation refinement |
| 20 | Unvalidated data cannot cross an interface with a declared input predicate | Prove provenance and validator adequacy for each predicate |
| 284 | All declared resource accesses are mediated by policy | Identify bypass paths and quantify over the deployment boundary |
| 200 | Covered observations cannot disclose data above the permitted classification | Define observations, declassification and trusted sinks |
| 306 | Every declared critical operation requires authenticated identity | Bind verified identity to the dispatch contract |
| 918 | Covered outbound requests stay within authorised destinations | Specify connectivity, name resolution and redirect policy |
| 77 | Untrusted arguments cannot change command structure at supported sinks | Verify supported command grammars and adapters |
| 639 | A grant for one object cannot authorise access to another object | Prove identity binding through lookup and access |
| 770 | Covered allocations respect declared budgets under admitted workloads | Prove accounting across API, runtime and concurrency boundaries |

## Execution order

1. Freeze predicates, supported profile, environmental assumptions and mapping acceptance criteria for all 25.
2. Establish shared foundations first: frame and object bounds, collector correctness, authority and provenance, and resource accounting.
3. Implement missing web and deployment contracts and prove their enforcement. Prove application intent against supplied specifications where relevant.
4. Bind source and runtime results to executable evidence at one frozen revision. Record machine-check replay, independent reproduction, and any residual obligations.
5. Publish a per-row disposition and count only rows meeting the declared threshold. Preserve separate counts for scoped guarantees and full-entry executable guarantees.

The register contains proposed obligations, not 25 completed proofs. The signed relocation guard and its isolated endpoint tests are useful leads for the native correspondence work. They do not discharge the shared compiler proof.
