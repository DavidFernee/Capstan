# Aldis mobile M0

Fixture-only Shroud prototype. No cryptography, network, identity verification or real messages. Never present fixture status as a security guarantee.

Build from repository root using the existing compiler:
```sh
capstanc native -o aldis-mobile lib/shroud/*.cap examples/shroud/aldis_mobile.cap
mkdir -p out
./aldis-mobile out
```
Proposed command, pending build verification. Five 390x780 PNG screens: inbox, conversation, identity, calls, files. The program checks accessibility diagnostics; scripted event and golden tests remain to be added.

## Workflow
Unlock -> identity setup -> contact verification -> inbox -> conversation.
Conversation branches to call or attachment admission. Revocation or key changes invalidate the session; no silent downgrade. Trusted status is derived from protocol state, never remote text. Notification payloads carry no plaintext. File previews require bounded decoding and explicit admission. 

## Shared Shroud backlog
- Touch input, safe-area layout, multiline editing, grapheme/IME support, virtualized history.
- Typed actions, bounded async effects, accessibility bridges, secure clipboard.
- Image and live video surfaces with bounded frame queues.
- Android and iOS hosts: lifecycle, permissions, protected storage, notifications and signing. Native ARM64 and platform executable/ABI support are separate compiler prerequisites.

## Gates
M0: compile, render, navigation tests, accessibility and golden images.
M1/M2: Android/iOS host builds and physical device tests.
M3: protocol implementation linked to Aldis proof register; offline delivery, revocation, identity and storage tests.
M4: bounded media integration and call security tests.
M5: independent security review and signed release packaging.

Do not weaken bootstrap or security contracts to obtain mobile support. Keep protocol work in the existing Aldis research lane; this example does not modify it.
