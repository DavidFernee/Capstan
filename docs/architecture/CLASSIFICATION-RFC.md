# RFC: Data classification in Capstan and Anchor

- **Status:** Draft. Design only: this RFC adds no code.
- **Author:** David Fernée (with Claude)
- **Date:** 4 December 2026
- **Requested by:** David (4 December 2026)
- **Area:** Capstan language and checker; Anchor (project creation, evidence); Gangway, Topsail, Bosun's Locker, Seachest
- **Related:** F1-LANGUAGE-CONTRACT.md §7 and F1-D04 (information-flow lattice and declassification); DESIGN-MAP.md v0.8 (`sensitive struct`); ANCHOR.md (component manifest: "data classifications and taint behaviour"); AUTH-FORMS-RFC.md N6 (defaults that cannot be loosened); CRYPTOGRAPHIC-ADMISSIBILITY.md (#807); MAINMAST-BROWSER-RFC.md (Tier 1 and Tier 2 authentication); the ISM's Guidelines for cryptography (September 2026)

## 1. Summary

A Capstan application states how sensitive its data is, and the compiler enforces the controls that follow. There are two layers:

1. **Project classification.** When an app is created in Anchor, the developer chooses its classification. The checker then enforces that level's control profile across the whole program and its dependencies.
2. **Data labels.** Data takes its classification **from its source**. A value read from a PROTECTED table is PROTECTED, without anyone remembering to mark it. Labelled data can flow to places cleared for its level or higher, never lower, unless it is explicitly declassified through an audited, grant-protected step.

The first scheme is the Australian Government's, as used by the ISM. Other national schemes, and organisations' own levels, follow later (§8).

## 2. Decisions recorded

| ID | Decision (David, 4 December 2026) |
|---|---|
| CL-D1 | Anchor offers a classification when an app is created. Choosing a level (for example SECRET) makes the compiler enforce that level's controls. |
| CL-D2 | Classification levels are part of the language: a level forces certain controls. |
| CL-D3 | Defaults are as secure as Capstan can make them. A classification may only add controls on top of the defaults; it never relaxes them. |
| CL-D4 | Classification is enforced according to the data's source: data takes the level of the source it came from. |
| CL-D5 | The first scheme is the ISM's. Other schemes, and organisation-defined levels, are added later. |
| CL-D6 | Build order: the project classification first, then data labels. |
| CL-D7 | A new project defaults to **OFFICIAL: Sensitive**, so data labels are on from the start. |
| CL-D8 | Only the project's **Business Owner** role may approve lowering a project's classification. |
| CL-D9 | The evidence pack uses ISM control identifiers and OSCAL. The project's ISM control library updates automatically from ASD's OSCAL releases (§7a). |
| CL-D10 | Schooner itself runs in the ISM configuration for its classification. No operating-system control can be set below that level without first lowering the classification (§6a). |
| CL-D11 | The Schooner Business Owner role may be held per machine or by an organisation for a whole fleet, provided either can be made secure (§6b sets the conditions). |
| CL-D12 | (6 December 2026; D1 in PROTECTED-BY-DEFAULT §3a) **Every input is classified automatically.** Each input source gives its values a label: command-line arguments, standard input, environment variables, files, request bodies and database reads. There is no unlabelled input. Unless a source declares a higher level, its values take the project's level; only `declassify` can lower a label (§5.1). |
| CL-D13 | (6 December 2026; D2 in PROTECTED-BY-DEFAULT §3a) **In Schooner, every file has a classification, and a file without one cannot exist.** The label is attached to every file-system object (including devices, pipes and sockets) when it is created, and Schooner refuses to create an object without one. A Capstan program's file read on Schooner takes the file's own label. |

## 3. The levels

The ISM applies its controls by these levels, using the PSPF classifications:

| Level | ISM applicability code |
|---|---|
| (no classification; Capstan's defaults) | NC (non-classified) |
| OFFICIAL: Sensitive | OS |
| PROTECTED | P |
| SECRET | S |
| TOP SECRET | TS |

They form a total order: NC < OS < P < S < TS. Caveats and information management markers (for example AUSTEO, or "Legal privilege") are left to stage CL3 (§9). They add compartments to the lattice rather than extra levels.

## 4. Layer 1: the project classification

### 4.1 In Anchor

The new-project flow asks for a classification. The default is OFFICIAL: Sensitive (CL-D7). The choice is written to the project manifest as a declarative field, for example `classification = "SECRET"`. Anchor shows, before the project is created, which controls the level will enforce and which ones are outside the compiler's reach (§7).

Raising the classification later is a one-line change. **Lowering it needs the Business Owner's approval** (CL-D8): the project records who holds the Business Owner role, and the checker refuses to build a project whose classification has dropped below the highest level recorded in its lock record until that role has signed the change with a hardware-bound key. Lowering is also refused while the project still declares sources or types above the new level. Existing data labelled at the old level stays at that level.

### 4.2 What the checker enforces

The profile is a table in the compiler, not configuration. As with AUTH-FORMS-RFC N6, a project can tighten a value but never loosen it.

| Control | Capstan default (all levels) | SECRET adds | TOP SECRET adds |
|---|---|---|---|
| Algorithms | ASD-Approved only; hybrid ECDH P-384 + ML-KEM-1024; hybrid ECDSA P-384 + ML-DSA-87; AES-256-GCM; SHA-384/512 preferred | — (the defaults already meet ISM-1761, -1763, -1767) | **No P-256** and **no SHA-256** anywhere, including HMAC and TOTP (ISM-1762, -1764, -1768) |
| RSA (verification only, ID-D7) | Modulus at least 2048 bits (ISM-0476) | At least 3072 bits (ISM-1765) | At least 3072 bits |
| TLS | TLS 1.3 only, AES-GCM (ISM-1139, -1369) | — | — |
| Web sign-in | Gangway, MFA compulsory, Tier 1 or Tier 2 | **Tier 2 only** (Mainmast with a hardware-held key); Tier 1 browsers refused | Tier 2 only |
| Security keys and passkeys | ES256 (P-256) or ES384 (P-384) (ISM-1763 allows P-256 at SECRET) | — | **ES384 or ES512 authenticators only**; P-256 keys are refused at registration and sign-in, and users without one must buy one (David, 8 December 2026; ISM-1764). The CTAP2 PIN/UV protocol and `hmac-secret` use ECDH P-256 and SHA-256, so they are refused too (ISM-1762, -1768); TOP SECRET needs user verification and a vault hardware factor that avoid them, still to be designed by Shackle and the vault owner |
| Sessions | Gangway's bounded defaults | Shorter idle and absolute lifetimes; no "remember me" | Shortest bounds; re-authentication for every sensitive action |
| Audit | Gangway's audit events | Audit of every access to labelled data, impossible to switch off; audit sinks must be at the project's level | As SECRET, plus tamper-evident audit records |
| Dependencies | Every dependency has an assurance bundle | A dependency must declare a classification at least as high as the project's | As SECRET |
| Deployment | — | The deployment manifest must declare the High Assurance Cryptographic Equipment used for data in transit over networks below the project's level (§7) | As SECRET |

For OFFICIAL: Sensitive and PROTECTED, Capstan's defaults already meet or exceed the ISM's algorithm requirements. At those levels the classification chiefly governs data labels (§5), audit and the evidence pack (§7).

## 5. Layer 2: data labels from their source (CL-D4)

### 5.1 Sources carry the level

Every source of data has a level, and values read from it carry that level:

- **Bosun's Locker:** tables and columns declare a level. A `PROTECTED` column yields PROTECTED values.
- **Topsail:** routes and API endpoints declare the level of what they accept. A request body on a PROTECTED endpoint is PROTECTED (and `Tainted`, as now).
- **Files and host input:** a file handle or input channel may be opened with a declared level, which can be higher than the project's but never lower. *Amended for CL-D12 (6 December 2026):* undeclared input is no longer rejected; it is labelled at the project's level. This is equally safe, because labels only rise. On Schooner a file read takes the file's own classification (CL-D13), so no declaration is needed there.
- **Values the program writes itself** (literals, constants) carry no label until combined with labelled data. `main`'s own outputs are at the project's level, so command-line tools need no change. The first implementation of these labels, for public routes and public types, merged in #897 (SPEC.md, "Behind a public route").
- **Types:** `classified(PROTECTED) struct CaseFile { … }` sets a floor for every value of the type, whatever its source.

This is the same idea as `Tainted`, which marks data by where it came from. The difference is that taint tracks *trust* while a label tracks *sensitivity*, so a value carries both independently. F1-LANGUAGE-CONTRACT §7 already warns against folding these into a single bit.

### 5.2 Flow rules

- **No write-down.** A sink (database column, endpoint response, file, log, message channel, GUI surface) also declares a level. Writing data to a sink below its level is a compile error.
- **Combining data takes the higher level.** A value computed from PROTECTED and SECRET inputs is SECRET.
- **Implicit flows count.** A branch or loop that depends on SECRET data raises the level of anything it writes. This is the hardest part of the design and is research item F1-D04. Until the checker handles implicit flows soundly, a classified project rejects writes to lower-level sinks inside such branches rather than allowing them.
- **Nothing above the project's level.** A program cannot read from a source above its own classification.
- **Secrets.** `Secret` values keep their existing rules and also carry a level.

### 5.3 Declassification

Lowering a value's level is possible only through `declassify`. It:

- requires a `Grant<Declassify<From, To>>`, which a policy in the application must authorise (an authorised officer's decision, for example);
- names the exact value and target level, never a whole scope;
- always writes an audit event, which cannot be disabled;
- cannot be wrapped in a generic helper, in the same way the checker already restricts grants (non-storable, non-returnable).

There is no other route down. In particular, no `trust()`-like escape hatch exists for labels.

## 6. Relation to existing work

- **`sensitive struct` (DESIGN-MAP v0.8)** becomes `classified(L) struct` with a level. "Every access is protected by default" still holds.
- **F1-D04** (the information-flow lattice) is the formal basis for §5. This RFC gives it a concrete first lattice: the five ISM levels.
- **The Anchor component manifest** already asks components to declare "data classifications"; this RFC defines what those declarations mean and how they are checked.
- **Schooner:** S0's confidentiality theorem (P-NI) is the operating-system counterpart. A Schooner domain can carry the project's level, so that the OS refuses to connect domains across levels without a declassifying service.

## 6a. Schooner at a classification (CL-D10)

Schooner applies the same rule to itself: the operating system has a classification, and its configuration is the ISM's for that level.

- **Set at install.** The installer asks for the system's classification as part of enrolment (Schooner identity RFC, §4), before anything is written to disk. The default is OFFICIAL: Sensitive, as for projects.
- **The configuration is the ISM baseline.** The OS's security settings (sign-in policy, session locks, logging and audit, application control, update policy, device and media control, network and cryptographic settings) are generated from the ISM baseline for that level (§7a) and Capstan's own defaults, whichever is stricter. The baseline becomes part of the declarative initial configuration that S0 assumption A6 requires.
- **Nothing below the level is representable.** Settings are changed only through the policy service, which holds the capability to change them. It accepts a change that tightens a control and refuses one that would take any control below the level's baseline. There is no setting, file or administrator override that bypasses this, because no other component holds that capability (S0, P-AUTH).
- **Lowering the classification is the only way down.** It needs the Business Owner's approval, signed with a hardware-bound key, plus the local administrator's two factors, and is always audited. Schooner refuses to lower its classification while it still holds data labelled above the new level; that data must first be removed or properly declassified.
- **Updates.** A new ISM release can tighten the baseline. Schooner applies tightened controls automatically through its signed update path (S-12). A release that relaxes a control is shown to the Business Owner but never relaxes a running system automatically.
- **Proof.** Because the baseline is part of the policy *P* in the S0 theorem, "no reachable state violates *P*" then includes "no reachable state has a control below the system's classification", for the controls the OS enforces. Controls outside the machine (physical, personnel, gateways) remain in the evidence pack.

## 6b. Who holds the Business Owner role for Schooner (CL-D11)

Either arrangement is allowed. Both must meet the same conditions, so that neither is the weaker route.

**Per machine.** The Business Owner is a person enrolled on that machine. Their approval is a signature from a hardware-bound key (their FIDO2 security key or the device's root of trust), given after their two factors.

**Fleet (organisation).** The Business Owner role is held by the organisation and managed through its identity provider (Entra ID, Okta or another provider behind the identity RFC's interface). Conditions:

- **The provider alone is never enough** (ID-D6). An approval is a statement signed with the organisation's own hardware-held key (an HSM or the Business Owner's security key). Each machine verifies it against the organisation's trust anchor, enrolled at install. A compromised provider tenant cannot lower any machine's classification.
- **Two people for lowering.** Lowering the classification of fleet machines needs the Business Owner and a second authorised person, each signing with their own hardware key.
- **Each machine still checks for itself.** A machine refuses a lowering approval while it holds data labelled above the new level, whatever the fleet approval says.
- **Scope is explicit.** An approval names the machines or group it applies to and an expiry. It cannot be replayed on other machines or later.
- **Tightening is unrestricted.** The fleet can raise a classification or tighten controls without the second signature.

**Moving between arrangements.** Enrolling a per-machine system into a fleet needs the local Business Owner's approval. Releasing a machine from a fleet needs the fleet's approval. Neither move changes the classification.

## 7. What the compiler cannot enforce

Being honest about the limits is part of the design:

- **Most ISM controls are not in code.** Personnel security clearances, accredited facilities, approved hardware, network separation and gateways are outside any compiler. For these, Anchor generates a **control checklist and evidence pack** for the chosen level. Each ISM control is marked as enforced by the compiler (with the test or proof), supported by Capstan (with what the organisation must still do), or outside scope. The pack is meant for an IRAP assessor and can be exported to compliance tools.
- **Choosing SECRET does not authorise an app for SECRET.** Authorisation needs an IRAP assessment and an authorising officer. What Capstan can claim is that the code-level controls for that level are enforced, with evidence.
- **Data in transit at SECRET and TOP SECRET** over networks of a lower classification generally needs ASD-approved High Assurance Cryptographic Equipment, not software encryption. Anchor requires the deployment manifest to name it, and refuses to call a configuration complete without it.
- **Covert and timing channels** are outside the flow rules, as in S0's assumption A7.

## 7a. The ISM control library and automatic updates (CL-D9)

ASD publishes the ISM in OSCAL, NIST's machine-readable format for security controls: a catalogue of every control, plus a baseline profile and resolved catalogue for each level (non-classified, OFFICIAL: Sensitive, PROTECTED, SECRET, TOP SECRET) and for the Essential Eight maturity levels. The authoritative source is cyber.gov.au; ASD also mirrors the files on GitHub (`AustralianCyberSecurityCentre/ism-oscal`).

- **Control identifiers.** The evidence pack refers to controls by their ISM identifiers (for example ISM-1139) and is written as OSCAL: the project's classification selects ASD's baseline profile, and Anchor produces an OSCAL component definition and an OSCAL assessment-results document showing, per control, whether it is enforced by the compiler (with the test or proof), supported by Capstan (with what the organisation must still do) or outside scope.
- **Automatic updates.** Anchor checks for new ISM OSCAL releases and updates the project's control library without anyone having to ask. Each update:
  1. is downloaded only from the authoritative source, and checked against the published digest (and signature, if ASD signs releases);
  2. is recorded in the project's lock record with its version and digest, so every build stays reproducible and says which ISM release it was assessed against;
  3. shows what changed: new controls start as "not yet assessed", changed controls are re-assessed, and the evidence pack is regenerated;
  4. **never weakens enforcement.** The compiler's control profile can only be tightened by an update. If an ISM release relaxes or withdraws a control that Capstan enforces, Capstan keeps enforcing it (CL-D3) and the change is shown to the Business Owner.
- **Offline and classified environments.** Systems without internet access import the same OSCAL release from removable media through the same checks.

## 8. Other schemes and organisation-defined levels (CL-D5)

The levels and their profiles are data, not syntax, so that more schemes can be added:

- **National schemes** later: for example the UK Government Security Classifications (OFFICIAL, SECRET, TOP SECRET) and their control baselines.
- **Organisation-defined levels:** an organisation can define its own labels (for example "Board confidential"). Each must map onto a level of a supported scheme. It inherits that level's control profile and can add controls, but never remove them (CL-D3).
- A project uses exactly one scheme. Data crossing between schemes needs an explicit, audited mapping, in the same way as declassification.

## 9. Staged plan

| Stage | Scope | Owner (proposed) | Gate |
|---|---|---|---|
| CL0 | This RFC approved | David | David's approval |
| CL1 | Project classification: Anchor's new-project choice, the manifest field, the checker's control-profile table (§4.2), dependency-level checks, the evidence-pack generator | Native-path lead (checker); Codex Anchor session (Anchor) | Negative compile tests for every row of §4.2 at every level; a test that no profile value can be loosened; evidence pack produced for each level |
| CL2 | Data labels from sources, no write-down, declassification with grants and audit (§5) | Native-path lead | Negative tests for write-down, combination and declassification without a grant; implicit flows rejected conservatively |
| CL3 | Caveats and information management markers as compartments; sound implicit-flow checking (F1-D04) | Native-path lead; proofs lane | Non-interference proof for the label rules on the checked subset |
| CL4 | Other national schemes and organisation-defined levels (§8) | Native-path lead; Codex Anchor session | Mapping tests; an organisation level cannot weaken its base profile |

## 10. Open questions for David

- **Q1.** *Decided as CL-D7: OFFICIAL: Sensitive.*
- **Q2.** *Decided as CL-D8: the project's Business Owner role.*
- **Q3.** *Decided as CL-D9: ISM control identifiers and OSCAL, with automatic updates.*
- **Q4.** *Decided as CL-D11: either, under the conditions in §6b.*
