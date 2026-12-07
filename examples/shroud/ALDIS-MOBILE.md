# Aldis mobile App M0

Fixture-only Shroud prototype. No cryptography, network, identity verification or real messages. Never present fixture status as a security guarantee.

Build from the repository root using the C-backed toolchain used by the Shroud gallery.
```sh
make build/capstanc
mkdir -p build/aldis-mobile-frames
./build/capstanc build --strict -o build/aldis-mobile.c lib/shroud/*.cap examples/shroud/aldis_mobile.cap
cc -O2 -Iruntime build/aldis-mobile.c -o build/aldis-mobile
./build/aldis-mobile build/aldis-mobile-frames
```
The build and render still need a verification run. A successful run writes five 390 × 780 PNGs, numbered 0 through 4 for inbox, conversation, identity, calls and files. The program checks Shroud accessibility diagnostics for each screen. Scripted event tests and golden comparisons remain pending.

## Workflow
Unlock -> identity setup -> contact verification -> inbox -> conversation.
Conversation branches to call or attachment admission. Revocation or key changes invalidate the session; no silent downgrade. Trusted status is derived from protocol state, never remote text. Notification payloads carry no plaintext. File previews require bounded decoding and explicit admission.

The [Aldis protocol specification](../../research/aldis/SPECIFICATION.md) in [PR #917](https://github.com/DavidFernee/Capstan/pull/917) governs verified marks, key-change warnings, call consent before sound and delivery receipts being off by default.

## Shared Shroud backlog
- Touch input, safe-area layout, multiline editing, grapheme/IME support, virtualized history.
- Typed actions, bounded async effects, accessibility bridges, secure clipboard.
- Image and live video surfaces with bounded frame queues.
- Android and iOS hosts: lifecycle, permissions, protected storage, notifications and signing. Native ARM64 and platform executable/ABI support are separate compiler prerequisites.

## Gates
- **App M0** — Compile and render all five screens, test navigation, check accessibility and compare golden images.
- **App M1** — Build the Android host and test it on physical devices.
- **App M2** — Build the iOS host and test it on physical devices.
- **App M3** — Link the protocol implementation to the [Aldis proof register](../../research/aldis/THEOREMS.md). This gate depends on the P4 session-setup and P5 ratchet implementation refinement proofs at Proof M6 of the [Aldis proof roadmap](../../research/aldis/ROADMAP.md) ([PR #917](https://github.com/DavidFernee/Capstan/pull/917)). Test offline delivery, revocation, identity and storage.
- **App M4** — Integrate bounded media and test call security.
- **App M5** — Complete independent security review and signed release packaging.

Do not weaken bootstrap or security contracts to obtain mobile support. Keep protocol work in the existing Aldis research lane; this example does not modify it.
