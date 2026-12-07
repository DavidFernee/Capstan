# RFC: Schooner Session, Shroud and Trusted Path

**Status:** decisions SE-D1 to SE-D4 approved by David (7 December 2026); nothing here is implemented or proved
**Date:** 2026-12-07
**Programme:** Schooner
**Suite position:** RFC 11 of the Schooner suite ([attack-class closure](RFC-schooner-attack-class-closure.md) §8)
**Builds on:** [protected by default](../architecture/PROTECTED-BY-DEFAULT.md) D4 (windows are entry
points; the session policy), [driver model](RFC-schooner-driver-model.md) §8.1 (trusted path),
[identity](RFC-schooner-identity.md) (sign-in and unlock), [files](RFC-schooner-files.md) (the file
picker), Shroud, Mainmast

## 1. Summary

The last line of many attacks is the person at the screen: a fake prompt, a spoofed dialog, a
notification hidden from view, a click injected by another program, a remote session driving a
window. This RFC defines the user's session so that **what the user sees and does can be trusted by
the system, and what the system asks of the user can be trusted by the user.** It closes the
user-interface classes in the study: UI misrepresentation, hidden foreground-service notifications,
synthetic input, consent-prompt bypass, and the TCC-style consent systems layered over ambient access.

## 2. The session

- A **session** belongs to one signed-in user on one seat (keyboard, pointer, display). It is created
  by the identity service after passwordless sign-in (ID-D1) and holds the user's root capabilities:
  their storage, their enrolled peers, their classification ceiling.
- Programs in the session receive capabilities from the session only through the mechanisms below.
  There is no ambient "the user's files" or "the user's camera" a program can reach by being in the
  session.
- Locking the session revokes nothing but stops all input delivery and hides all content until unlock
  through the trusted path.

## 3. The trusted path

- **Secure attention.** A key combination that no program can intercept or synthesise (handled by the
  input driver before any program sees input) always brings up the trusted path.
- **A reserved screen region and style** that only the trusted-path domain can draw. Programs cannot draw
  over it, imitate its frame, or capture it.
- **Everything security-relevant happens there:** sign-in and unlock, granting a capability to a program,
  choosing files (the file picker), approving a device binding, vault unlock, declassification
  approvals, and any decision under C-TRUST. Nothing else ever asks the user a security question.
- **No heuristic prompts.** There is no "this file came from the internet, are you sure?" dialog to
  click through: whether code runs is decided by the allow-list (C-TRUST), not by asking.

## 4. Granting capabilities through the user

| Need | How the program gets it |
|---|---|
| A file or folder the user chooses | The trusted file picker returns a capability to exactly what was chosen (files RFC §2) |
| Camera, microphone, location, screen | A trusted-path prompt names the program (from its signed manifest) and the device; approval returns a capability, revocable from the session at any time, with an always-visible indicator while in use |
| Network access | Only as the program's manifest allows (networking RFC §7); not grantable by a prompt |
| Another program's data | Only through a typed channel both programs' manifests declare, approved on the trusted path |

A program cannot ask repeatedly to wear the user down: a refused request is remembered for the
session, and repeated requests are rate-limited and recorded.

## 5. Input integrity

- **Input from the physical seat only** satisfies the session policy (D4). Synthetic input, input from
  another program, remote-display input and input from another user all fail it; a window driven that
  way cannot reach a critical effect or protected data.
- **No program can inject input into another,** read another's input, or read another's window
  contents. Screen capture is a capability granted through §4, with an indicator.
- **Focus is honest.** A program cannot steal focus to capture keystrokes meant for another; focus
  changes only through user action or the trusted path.

## 6. Output integrity

- **Every window is labelled** with its program's identity (from the signed manifest) and the
  classification of what it shows. Programs cannot draw these labels.
- **Notifications cannot be hidden.** A program running in the background with an active device
  capability (camera, microphone, location, screen) shows an indicator drawn by Shroud, not by the
  program. This closes the hidden foreground-service class (CVE-2023-21237).
- **Overlays are restricted.** A program cannot draw over another program's window, so tapjacking and
  clickjacking overlays do not arise.

## 7. Remote sessions and AI agents

- **Remote display** is a separate session type with its own policy: content is shown at the remote
  viewer's clearance, input from it fails the local session policy, and the local user sees an
  indicator while it is active.
- **AI agents** working for the user (AC-D12) run as programs with their own manifests. They act
  through typed interfaces, not by synthesising clicks, so they never satisfy the session policy for
  actions that need the user's own approval: those still go to the trusted path for the person to
  decide.

## 8. What this closes

| Attack class (OS0) | How |
|---|---|
| A5 UI misrepresentation, spoofed prompts, hidden notifications (CVE-2023-21237) | §3 reserved trusted path; §6 Shroud-drawn labels and indicators |
| A5 consent-prompt and TCC bypasses (Sploitlight, CVE-2025-31199) | §4 capabilities from the trusted path, not consent layered over ambient access |
| A3 programs reaching devices or data without a grant | §2 no ambient session authority |
| I5 clickjacking and overlay attacks | §6 no overlays |
| Synthetic input and remote control of windows | §5 session policy (D4) |

## 9. Decisions (David, 7 December 2026)

David approved all four decisions on 7 December 2026.

| ID | Decision |
|---|---|
| SE-D1 | **Every security decision happens on the trusted path**, with a reserved region programs cannot draw on, and there are no heuristic "are you sure?" prompts. |
| SE-D2 | **Device access (camera, microphone, location, screen) is a revocable capability** granted on the trusted path, with an always-visible Shroud indicator while in use. |
| SE-D3 | **No overlays, no input injection, no reading other windows,** and focus changes only by user action. |
| SE-D4 | **AI agents act through typed interfaces and never satisfy the session policy** for actions that need the user's own approval. |

## 10. Work packages

1. **SE-1** Trusted-path domain: secure attention handling in the input driver, the reserved region, and
   the prompt and picker components in Shroud.
2. **SE-2** Session service with the identity service: creation, lock, unlock and capability holding.
3. **SE-3** Window labels, device indicators and the no-overlay rule in Shroud's compositor.
4. **SE-4** Tests: spoofed prompts, injected input, focus stealing, hidden indicators, and the exploited UI
   cases from OS0.

## 11. Status

Decisions approved; the rest is a draft. Nothing here is implemented or proved.
