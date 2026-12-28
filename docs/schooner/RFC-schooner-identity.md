# RFC: Schooner Identity — Passwordless Sign-in, Install-time Enrolment and Recovery

- **Status:** Draft
- **Author:** David Fernée (with Claude)
- **Date:** 3 December 2026
- **Area:** Schooner (operating system): boot and platform layer, system policy and identity service; Capstan auth libraries; Seachest
- **Amended by:** [phone sign-in](RFC-schooner-phone-signin.md) (draft, 27 December 2026), which adds Schooner's own phone app (David's decision), televisions, devices with no screen and Macs
- **Related:** ARCHITECTURE.md §3 ("System policy and identity") and S-12; S0 security theorem (assumptions A2 and A6); RFC-schooner-driver-model.md §7.4 (Trusted Hardware Base); Capstan auth decisions of 2 December 2026 (MFA compulsory, passkey-only sign-in allowed, trusted devices through a library function, hardware unlock factor for the vault, ASD-Approved Cryptographic Algorithms only, hybrid post-quantum by default); #807 (approved-only cryptographic policy)

## 1. Summary

Schooner has no passwords. A person proves who they are with two factors that are bound to hardware:

- **something they have**: a device key created inside the machine's hardware root of trust, which never leaves it;
- **something they are**: a biometric matched inside hardware, never by Schooner's ordinary software.

Both are set up **before Schooner is installed**. The installer is itself a small, signed Schooner image whose first stage enrols the person. Nothing is written to the target disk until enrolment has succeeded.

Recovery uses a **2-of-3 threshold**: a hardware security key, a federated identity (Entra ID, Google, Apple, Okta or another provider behind one interface), and a third factor (a second device, a trusted person or an organisation's escrow). No single factor can recover a machine. **No identity provider, alone, can unlock or recover a Schooner device.**

## 2. Decisions recorded

David's decisions of 3 December 2026:

| ID | Decision |
|---|---|
| ID-D1 | Schooner is passwordless. No password or other memorised secret is a sign-in or recovery factor anywhere in the system. |
| ID-D2 | Biometrics and device trust are configured before installation: enrolment is the first stage of the installer, and installation does not proceed without it. |
| ID-D3 | Recovery may use a federated identity, but only as **one factor**. It is never sufficient on its own. |
| ID-D4 | Facebook (Meta) identity is not accepted as a factor. |
| ID-D5 | The identity provider is replaceable: Okta and other providers must be usable in place of Entra ID, Google or Apple, through one interface. |
| ID-D6 | The on-device factor stays compulsory under any provider. Okta, or any other provider, cannot be used to recover or unlock a device unless multiple factors are used. |
| ID-D7 | (4 December 2026) Seachest adds RSA signature **verification only**, so that identity-provider tokens signed with RSA can be checked. It is allowed because RSA is an ASD-Approved Cryptographic Algorithm until the end of 2030 (ISM-0476), and it must be removed when that approval ends. |

These follow from earlier Capstan decisions: MFA is compulsory, there is no downgrade path (a refused factor fails closed rather than falling back to something weaker), and only ASD-Approved Cryptographic Algorithms (AACAs), as listed in the ISM's Guidelines for cryptography, may be used.

## 3. Goals and non-goals

**Goals**

- G1. No reachable sign-in, unlock or recovery path accepts fewer than two independent factors.
- G2. No path accepts a memorised secret as a factor.
- G3. Compromise of any one party (an identity provider, an escrow service, a stolen security key or a stolen device) gives no access to a Schooner machine or its data.
- G4. A Schooner machine can be unlocked offline and during an identity-provider outage.
- G5. Biometric templates never leave the matching hardware.
- G6. The identity provider can be changed without changing Schooner itself.
- G7. Every cryptographic operation meets the approved-only policy (#807), with hybrid post-quantum by default.

**Non-goals**

- Proving that biometric matching is accurate. Schooner states the sensor's error rates and liveness claims as assumptions (§9); it does not prove them.
- Protecting someone who is physically forced to present a biometric. §8 offers mitigation, not a guarantee.
- Making the S0 theorem cover authentication. S0 proves that authority is enforced, not that it is granted wisely (S0 §2). Identity decides *who receives* the initial capabilities; S0 then guarantees that nobody else can exercise them.

## 4. Install-time enrolment

The installer is a minimal Schooner image, signed under the release keys covered by S-12. It runs these stages in order. Any failure stops installation; there is no "skip" option and no reduced mode.

1. **Verify the installer.** Firmware secure boot verifies the installer's signature. The installer measures itself into the root of trust.
2. **Verify the device.** The installer requires a hardware root of trust: TPM 2.0 on x86-64 and ARM64, or a discrete root of trust (OpenTitan or Caliptra class) on RISC-V. (Macs with Apple silicon have no TPM; [phone sign-in](RFC-schooner-phone-signin.md) §7 proposes what they need instead.) It checks the root of trust's endorsement certificate against the vendor chain and records the platform's measured state.
3. **Create the device key.** The root of trust generates a non-exportable device key pair, bound to the measured boot state. The public half becomes the device's identity.
4. **Enrol the biometric.** The biometric is enrolled on hardware that matches in place: a match-on-sensor reader, a secure element, or a biometric FIDO2 authenticator. The template is stored there and never reaches Schooner's ordinary memory. The installer refuses sensors that do not provide liveness (presentation-attack) detection. An ordinary webcam is refused; [phone sign-in](RFC-schooner-phone-signin.md) §8a says what a face camera needs.
5. **Enrol the recovery factors** (§6). At least the hardware security key is enrolled at install. The federated identity and the third factor may be enrolled at install or within a bounded period afterwards; until both are, the setup screen says plainly that recovery is incomplete.
6. **Choose the classification.** The installer asks for the system's classification (default OFFICIAL: Sensitive) and generates the OS configuration from the ISM baseline for that level. No control can later be set below that level without lowering the classification (CLASSIFICATION-RFC.md §6a, decision CL-D10).
7. **Install.** The volume key for full-disk encryption is generated in the installer and sealed to the device key, the boot measurements and user presence. An altered boot chain therefore cannot release it.
8. **Provision authority.** The identity service receives its capabilities from the declarative initial-configuration description (S0 assumption A6). The enrolled person's first capabilities are derived from that description, never from a default account. That person is the machine's first administrator (PH-D4, [phone sign-in](RFC-schooner-phone-signin.md) §9a). No password is set or asked for at any stage.

## 5. Daily unlock

- **Unlock** = biometric matched in hardware **and** the device key in the root of trust, with the boot measurements matching the sealed state.
- Both factors are local, so unlock works offline (G4).
- Machines without a biometric sensor, televisions and devices with no screen are covered by [phone sign-in](RFC-schooner-phone-signin.md) §5 and §6.
- In an organisation, policy may *additionally* require a sign-in to the organisation's identity provider before network resources or organisation data are released. That sign-in is extra. It never replaces the on-device factors (ID-D6).
- After a configurable number of failed biometric attempts, or after a configured idle time, the device requires the hardware security key as well.

## 6. Recovery: a 2-of-3 threshold

The recovery secret protects the volume key and the vault. It is split so that any **two** of these three factors recover it, and no single factor does:

| Factor | Held by | Notes |
|---|---|---|
| R1 | Hardware security key (FIDO2) | Compulsory, enrolled at install. A second hardware key is recommended. |
| R2 | Federated identity | Released only after the provider proves a phishing-resistant sign-in (§7). |
| R3 | Second device, trusted person, or organisation escrow | An organisation would normally hold R3 in its own escrow. |

**Construction.** Shamir secret sharing is not itself on the approved list, so the threshold is built from approved key wrapping only. For each of the three pairs {R1,R2}, {R1,R3} and {R2,R3}, the recovery secret is wrapped twice in sequence, once under each member's key, using an approved hybrid (conventional plus post-quantum) KEM and AES key wrap. Three wrapped copies are stored. Recovering any one copy needs both members of its pair.

**What R2 actually holds.** A provider such as Okta authenticates people; it cannot store secrets for them. R2 therefore has two parts: a share-wrapping key held by a **recovery escrow service**, and the provider's authentication, which is the only thing that makes the escrow service release it. The escrow service sees only a wrapped value that is useless without a second factor, so its compromise alone gives nothing (G3).

**Re-enrolment.** After recovery, every factor that may have been exposed is replaced, and the three wrapped copies are rebuilt.

**Total loss.** If two factors are lost, the data cannot be recovered. Schooner says so clearly at install time. This follows from the no-downgrade rule.

## 7. The identity-provider interface

Every provider sits behind **one interface**, implemented as a plug-in that runs as an ordinary Schooner service, outside the kernel and outside the S0 trusted base. A plug-in holds exactly one capability: to ask the escrow service to release its own R2 share. It can mint no other authority.

The interface speaks OpenID Connect, with SAML 2.0 for organisations that need it. This covers Microsoft Entra ID, Okta, Google, Apple, Ping Identity, Keycloak and in-house providers. Changing provider is a change of configuration and plug-in, not of Schooner (ID-D5).

A provider is accepted only if:

1. **It proves phishing-resistant sign-in.** The provider's token must carry authentication-method or authentication-context claims showing phishing-resistant authentication (for example FIDO2, Okta FastPass, or an Entra authentication-strength policy). Schooner checks those claims before releasing anything. A provider that cannot assert this is refused.
2. **Its tokens are verified with ASD-approved algorithms.** Token signatures are checked against the provider's published keys using AACAs that Seachest implements. Mainstream providers do not yet sign tokens with post-quantum algorithms, so post-quantum protection is supplied on Schooner's side, by the hybrid wrapping in §6. Entra ID, Google, Apple and Okta sign ID tokens with RSA (RS256) by default, so Seachest adds RSA signature verification only (ID-D7):
   - **Verification only.** No RSA signing, key generation, encryption or key transport.
   - **Modulus:** at least 2048 bits for non-classified, OFFICIAL: Sensitive and PROTECTED deployments (ISM-0476); at least 3072 bits for SECRET and TOP SECRET deployments (ISM-1765).
   - **Padding:** PKCS#1 v1.5 (as RS256 uses) and PSS, with SHA-2 (FIPS 186-5).
   - **Sunset:** removed at the end of 2030 unless the ISM extends the approval. By then, providers that cannot sign with an algorithm Seachest keeps (ECDSA inside a hybrid, or ML-DSA) can no longer serve as R2.
3. **It never holds the volume key or the recovery secret.** It authenticates; Schooner unwraps locally.
4. **It is not on the exclusion list.** Facebook (Meta) identity is excluded (ID-D4).

**Guidance by provider**

- **Microsoft Entra ID:** the default for organisations. Authentication-strength policies can require phishing-resistant methods, and Schooner can check this. It is also how BitLocker escrows recovery keys, which administrators already understand.
- **Okta:** equivalent for organisations, with FastPass or FIDO2 required by policy.
- **Google and Apple:** accepted for individuals. They count as R2 only if the account has its strongest protection enabled (Google's Advanced Protection Program; Apple's Advanced Data Protection with security keys), as far as the provider's claims let Schooner check it. Otherwise the person is told that R2 is weak and is asked to use R3 instead.

**Changing provider.** Moving R2 to a new provider requires the other two factors, or the biometric plus the device key on the enrolled machine. R2 is then re-wrapped for the new provider and the old share is revoked. Without this, anyone who took over the provider account could simply swap the provider.

## 8. Coercion, accessibility and missing hardware

- **Coercion.** A "lockdown" gesture immediately makes the hardware security key compulsory for the next unlock, so a biometric alone no longer opens the machine. A [silent call for help](RFC-schooner-duress.md) is proposed beside it.
- **People who cannot use a biometric.** Schooner has no fallback for them. David decided on 27 December 2026 that there is no PIN anywhere, including one checked only inside a security key (PH-D2). [Phone sign-in](RFC-schooner-phone-signin.md) §8 records what this costs.
- **Machines without a biometric sensor.** A biometric FIDO2 authenticator (a key with its own fingerprint reader) can supply the biometric. *Open question Q1.*
- **Machines without a hardware root of trust.** Not supported. The installer refuses them (§4, stage 2).

## 9. Effect on the S0 assumption ledger and the Trusted Hardware Base

- **A2 (boot hand-over):** §4 stages 1–2 and 6 give S-12's measured boot a concrete form. A2 is not discharged until the measured-boot chain is specified and checked.
- **A6 (initial configuration is the intended policy):** §4 stage 8 requires the enrolled identity's capabilities to come from the reviewed declarative description.
- **New Trusted Hardware Base entries** (RFC-schooner-driver-model.md §7.4): the root of trust (key generation, non-exportability, sealing); the biometric matcher (error rates, liveness, template confinement); FIDO2 authenticators (attestation, user verification).
- **Outside the trusted base:** identity providers and the escrow service. By §6 and §7, compromising either one alone breaks no goal in §3.

## 10. Prototype path

- **H0 (QEMU):** use a software TPM (swtpm) for the root of trust and a simulated match-on-sensor device that implements the same interface. Every report must state that the biometric is simulated.
- **RISC-V proof target:** model the root of trust's interface in the specification; do not claim hardware support from emulator results (ARCHITECTURE.md §7).
- **Libraries:** device verification, FIDO2 and the threshold wrapping are Capstan library functions, so that no application writes its own (Capstan auth decision of 2 December 2026). Cryptography comes from Seachest.

## 11. Open questions

- **Q1.** On a machine with no built-in biometric sensor, should Schooner accept a biometric FIDO2 authenticator in its place, or refuse to install? *Proposed answer: accept it ([phone sign-in](RFC-schooner-phone-signin.md), PH-P4).*
- **Q2.** *Decided as PH-D2 (David, 27 December 2026): no PIN anywhere, including one checked on the security key.*
- **Q3.** For individuals using Google or Apple, who operates the R2 escrow service: a Schooner-run service, the person's own end-to-end-encrypted cloud storage, or something else?
- **Q4.** How long may R2 and R3 enrolment be deferred after installation (§4, stage 5)?
- **Q5.** Should a second hardware security key be compulsory rather than recommended?
- **Q6.** *Decided as ID-D7 (David, 4 December 2026): RSA signature verification only, until the end of 2030.*
