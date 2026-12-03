# RFC: Mainmast, the Capstan web browser

- **Status:** Draft. Design only: this RFC adds no code.
- **Author:** David Fernée (with Claude)
- **Date:** 3 December 2026
- **Requested by:** David (3 December 2026)
- **Area:** a new programme alongside Helm, Bosun's Locker, Topsail, Keel, Halyard, Shroud and Anchor (PLATFORM-PROGRAMME.md §1)
- **Related:** AUTH-FORMS-RFC.md (Gangway: §4.2 sessions, §4.4 CSRF, N7 device-bound sessions); the proposed Gangway amendment for cookieless sessions (requested on #25, 3 December 2026); docs/schooner/RFC-schooner-identity.md; SEACHEST-CRYPTO-MODULE.md; SHACKLE-FIDO-RFC.md

## 1. Summary

**Mainmast** is a web browser written entirely in Capstan. Its first purpose is to be the browser in which Capstan's web authentication reaches its full strength:

- **cookieless sessions** in which the browser itself signs every request, with no script involved;
- **hybrid post-quantum signatures** (ECDSA P-384 plus ML-DSA-87) from a key held in the device's hardware root of trust, which ordinary browsers cannot yet provide;
- Capstan's language guarantees applied to the browser itself, which is historically one of the largest sources of exploitable memory-safety bugs in any system.

Topsail and Gangway must still work in Chrome, Safari and Firefox. Mainmast is the higher assurance tier, not a requirement for using Capstan web apps (§4).

## 1a. Why people will switch

Being more secure has never, by itself, persuaded people to change browser. People stay with the browser that came with their device, that their sites work in, and that holds their passwords. Mainmast must be noticeably better within the first few minutes of use. Each claim below has a measurable target, published with every release.

| Advantage | What the user notices | Target |
|---|---|---|
| No tracking, by construction | No cross-site tracking at all, and no consent banners for non-essential storage | No cross-site storage or identifiers reachable by any third party (tested against a public tracking-test suite); non-essential consent prompts declined automatically |
| Phishing that does not work | A lookalike site gets nothing, even when the person is fooled | Passkeys and request signatures are bound to the real origin; a red-team phishing round captures no usable credential |
| Nothing to patch in a hurry | No emergency security updates for memory-safety exploits | Zero memory-safety vulnerabilities, backed by the Capstan Challenge |
| Passwords not held hostage | The Capstan vault and passkeys sync across Mac, Windows, Linux and phones without Apple or Google | Export and import in standard formats; works with no vendor account |
| Fast and light | Pages appear faster; the battery lasts longer | Page-load, memory and energy figures against Chrome, Safari and Firefox on a published page set |
| Not funded by advertising | A browser whose business model is not the user's attention | Stated in the project's governance |

**Compatibility is the gate.** A browser that is better in every other way but breaks someone's bank or e-mail is uninstalled within a day. Compatibility is therefore reported on the public web-platform-tests suite and on a fixed set of everyday sites, and a release does not claim general-web readiness until both pass agreed thresholds.

**First adopters.** Until compatibility reaches those thresholds, Mainmast is aimed where it is already clearly better: organisations and government deployments that need Tier 2 authentication, Schooner's default browser, and Capstan/Anchor apps.

## 2. Decisions recorded

| ID | Decision (David, 3 December 2026) |
|---|---|
| MM-D1 | Capstan's standard web authentication (Gangway, served by Topsail, available in the libraries and in Anchor) is cookieless. |
| MM-D2 | Capstan builds its own browser so that cookieless, hybrid post-quantum authentication is available natively. |
| MM-D3 | The browser is called **Mainmast**. |
| MM-D4 | Mainmast must be clearly better than the established browsers, or no one will switch (§1a). |
| MM-D5 | The engine is written in Capstan from the start: no interim third-party engine. Work begins after the C-free path is finished, with a one-week sprint to see how far a full engine can get (§6a). |
| MM-D6 | TLS: Tier 2 routes require the approved hybrid key exchange. Ordinary browsing uses the strongest suite the server offers **from among those Seachest implements**, and Mainmast shows the connection's strength. Mainmast implements no insecure or unapproved algorithm, so there is nothing to fall back to: a server that offers none of Seachest's algorithms gets a refused connection with a clear explanation (§5a). |
| MM-D7 | To begin with, Seachest adds neither RSA verification nor ML-KEM-768 for Mainmast. Sites that need either are refused. The decision can be revisited once the everyday-site figures (§6a) are known. |

Earlier decisions that bind Mainmast: the C-free rule (PLATFORM-PROGRAMME.md §1), ASD-Approved Cryptographic Algorithms (AACAs) only, as set out in the ISM's Guidelines for cryptography (#807, AUTH-FORMS-RFC §4.9), hybrid post-quantum by default, MFA for every account, and no downgrade path.

## 3. Goals and non-goals

**Goals**

- G1. Every request Mainmast sends to a Gangway-protected origin carries a signature from a session key that cannot leave the device's root of trust.
- G2. Session authentication works with JavaScript switched off.
- G3. Each site runs in its own isolated process, holding only the capabilities it has been granted (network to its own origin, its own storage). No ambient authority, consistent with Schooner's architecture.
- G4. Network connections use TLS 1.3 only, with Seachest's algorithms only (MM-D6). Tier 2 routes require the hybrid key exchange (ECDH P-384 plus ML-KEM-1024).
- G5. Web-platform coverage is measured, not asserted: progress is reported against the public web-platform-tests suite, in the way K0 measured kernel CVEs.

**Non-goals (for now)**

- Matching Chrome, Safari or Firefox on the general web. That is a multi-year effort; §6 stages it.
- Browser extensions.
- Proprietary media formats and DRM.

## 4. Authentication: two tiers

The cookieless protocol is defined once, in the Gangway amendment. Mainmast implements its higher tier.

| | Tier 1: ordinary browsers | Tier 2: Mainmast |
|---|---|---|
| Who signs requests | A service worker installed by the site | The browser itself |
| Session key held in | The browser's storage, marked non-exportable | The hardware root of trust (TPM, Secure Enclave, or the Schooner root of trust) |
| Signature | ECDSA P-384 | Hybrid ECDSA P-384 plus ML-DSA-87 |
| Needs JavaScript | Yes | No |
| Protection against script on the page | The key cannot be exported, but script can use it while the page is open | The page has no access to the key at all |

Topsail lets an application require Tier 2 for some or all routes (for example the password vault, administration, or government deployments). A Tier 1 browser reaching such a route gets a clear refusal that names Mainmast, never a weaker fallback.

## 5. Architecture

- **Process model.** A broker process holds the session keys, network and storage capabilities. Each site runs in its own renderer process with only the capabilities for its origin. On Schooner these are Schooner domains; on other systems, operating-system processes with the strictest sandbox the host offers.
- **Network.** A Capstan HTTP/1.1 and HTTP/2 client and a Capstan TLS 1.3 implementation, both using Seachest. HTTP/3 comes later.
- **Request signing.** In the broker. A renderer asks for a request to be sent; the broker adds the signature for that origin's session. Renderers never see keys.
- **TLS profile (MM-D6).** TLS 1.3 only. Cipher suite `TLS_AES_256_GCM_SHA384`. Key exchange, strongest first: the hybrid ECDH P-384 + ML-KEM-1024, then ECDH P-384, then ECDH P-256. Certificate signatures: ECDSA P-256 and P-384 with SHA-256 or SHA-384. Nothing else is implemented, so nothing else can be negotiated. See §5a for what this means for reaching the web.
- **Rendering.** HTML and CSS parsing, style, layout and painting, drawn through Shroud.
- **Script.** A JavaScript engine in Capstan comes in a later stage (§6). Until then Mainmast runs pages without script, which is enough for Anchor's server-rendered apps.
- **Shared code.** The HTML parser and sanitiser are shared with Topsail's renderer and Gangway's forms, so the server and the browser agree on how markup is parsed.

## 5a. What MM-D6 means for reaching the web

Measured against Seachest's algorithm list (SEACHEST-CRYPTO-MODULE.md §4):

- **Cipher suite:** almost every TLS 1.3 server offers AES-256-GCM. No problem.
- **Key exchange:** ECDH P-256 is near-universal. Post-quantum protection on the public web is rare for now: sites that offer it use ML-KEM-768 (usually with X25519), and Seachest implements only ML-KEM-1024. Most public connections will therefore be classical-only, and Mainmast says so.
- **Certificates: the main gap.** Many sites, and many certificate authorities' intermediate certificates, are signed with **RSA**. Seachest has no RSA, so Mainmast cannot verify those chains and must refuse those sites. RSA with a modulus of at least 2048 bits is an AACA for non-classified, OFFICIAL: Sensitive and PROTECTED systems until 2030 (ISM-0476), so adding verification would stay within the ASD-only rule. For now it is not added (MM-D7); this is a choice, not an ISM requirement.

The fixed set of everyday sites in §6a gives the actual figure.

### ASD sunset dates that affect Mainmast

The ISM (September 2026) approves several of the algorithms above **only until the end of 2030**:

- **ECDH and ECDSA on their own** (ISM-0474, ISM-0475). After 2030, ECDH is acceptable only inside a hybrid whose other component is approved (ISM-1996), so the P-384 + ML-KEM-1024 hybrid stays compliant but classical-only TLS does not.
- **P-256** is not approved for TOP SECRET at all (ISM-1762, ISM-1764).
- **SHA-256 and HMAC-SHA-256** are not approved beyond 2030 (ISM-1766 note), and not for TOP SECRET.
- **Tier 1** signs with ECDSA P-384 alone, because browsers do not offer ML-DSA. Unless browsers add ML-DSA before the end of 2030, Tier 1 stops being compliant then and only Tier 2 remains. ISM-1917 also requires new applications and libraries to support ML-DSA-87, ML-KEM-1024, SHA-384, SHA-512 and AES-256 by 2030, which Mainmast does from the start.

## 6. Staged plan

| Stage | Scope | Gate |
|---|---|---|
| MM0 | This RFC approved; the Gangway cookieless amendment approved | David's approval |
| MM1 | Broker, network stack, TLS 1.3 (hybrid), Tier 2 request signing, a plain-text and simple-HTML viewer | Signs into a Gangway test app with Tier 2; a stolen session record is useless without the device; TLS conformance vectors |
| MM2 | HTML and CSS layout sufficient for Anchor's generated apps; forms; per-site processes | Every Anchor template app works in Mainmast; process-isolation tests |
| MM3 | JavaScript engine (Capstan), DOM, fetch | A published web-platform-tests baseline |
| MM4 | General web: wider CSS, media, HTTP/3, accessibility, standards work | Rising web-platform-tests coverage, reported release by release |

## 6a. The one-week engine sprint (MM-D5)

After the C-free path is finished, a one-week sprint measures how far a complete engine can get. The result is reported against these targets, not described in general terms:

| Component | Measure | Sprint target |
|---|---|---|
| HTML parsing | html5lib tokenizer and tree-construction tests | 100% |
| CSS | WPT `css-syntax`, `css-cascade` and selector tests | Report pass rate; aim above 80% |
| Layout | Block, inline and flexbox layout; WPT `css-flexbox` | Anchor template apps render correctly; flexbox pass rate reported |
| Network | TLS 1.3 client and HTTP/1.1 and HTTP/2 | Loads the fixed everyday-site set over TLS |
| Authentication | Tier 2 request signing | Signs into a Gangway test app |
| JavaScript | Test262 | Pass rate reported, whatever it is |
| Everyday sites | A fixed, published set of 25 sites (news, Wikipedia, banking login pages, webmail) | Each scored: renders, usable, or broken |

Whatever the sprint does not finish continues through MM2 to MM4. The honest expectation is that HTML parsing, CSS parsing and basic layout are achievable in a week; a JavaScript engine and general-web compatibility are not.

## 7. Standards

Once Tier 2 is working, the cookieless signing protocol (and the hybrid signature profile) can be offered for standardisation, through the IETF (as a profile alongside DPoP, RFC 9449, and HTTP Message Signatures, RFC 9421) or the W3C. That is the route by which ordinary browsers could eventually reach Tier 2.

## 8. Open questions for David

- **Q1.** Is Mainmast cross-platform (macOS, Windows, Linux, Schooner), or a Schooner component? This RFC assumes cross-platform, since Anchor apps run on all of them.
- **Q2.** Should MM1 and MM2 aim only at Capstan apps (Topsail and Anchor), leaving the general web to MM3 and MM4 as proposed?
- **Q3.** Is a script-free browser acceptable as the first release, with the JavaScript engine following in MM3?
- **Q4.** Which session should own the Mainmast lane?
- **Q5.** *Decided as MM-D6 (David, 4 December 2026).*
- **Q6.** *Decided as MM-D7 (David, 4 December 2026): no RSA verification, to begin with.*
- **Q7.** *Decided as MM-D7: no ML-KEM-768, to begin with.*
