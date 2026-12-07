# Schooner design decisions

**Status:** decisions recorded; nothing here is implemented yet. Each is David's decision, quoted
where his words define it, with the date. The Schooner lane designs and implements them. The
networking decisions (NS) are to be worked out in detail when Capstan's networking libraries are
written. Discussion: #881 (files and media), #895 (networking), #880 (classification).

Every decision here is held to the same standard as the rest of Schooner: an insecure state must
not be representable, and each guarantee is to be proved in HOL, with the proof kernel the
compiler proofs use.

## 1. Every file has a classification (D2, 6 December 2026)

> We'll classify all files in Schooner, we'll use the linux concept that everything is a file and
> every file must have a classification attached, a file without a classification cannot exist.

The classification is attached to every file-system object (files, devices, pipes and sockets)
and set when it is created. Schooner refuses to create an object without one. A program reading a
file takes the file's classification as its label (PROTECTED-BY-DEFAULT.md, D1), and writing
labelled data to a file below its level is refused.

## 2. No file can damage a program that reads it (SF1–SF4, 6 December 2026)

> I'd like Schooner to guarantee that no file can have any input that could damage any program
> with a file read, this includes audio and video files. … We can also post a Schooner native Audio
> and Video format that guarantees input for commercial players by type. It cannot exist in an
> unsafe form or the filetype is invalid.

**The guarantee:** no file on Schooner can cause memory corruption, code execution or unbounded
resource use in any program that reads it, whatever its contents, audio and video included.
Whether a file is harmful depends on the program that reads it (Stagefright, 2015; FORCEDENTRY,
2021), so the guarantee comes from three layers together.

| ID | Decision |
| --- | --- |
| SF1 | **Readers are safe by construction.** Programs on Schooner are written in Capstan, so no file content can corrupt memory or become code, and every read is bounded (CWE-400, CWE-789). A program not written in Capstan runs only in a sandbox with declared outputs, or is refused. |
| SF2 | **Every file has a declared format, and a file without one cannot exist** (as for classification, §1). Schooner checks the content against the format's validator when the file is written; a file that fails is not stored as that type. A PDF cannot be stored as a GIF. |
| SF3 | **Media from outside are rebuilt on the way in** (content disarm and reconstruction). Halyard's decoders, written in Capstan, decode and re-encode in canonical form, discarding metadata and anything outside the format. Programs receive the file Schooner wrote, never the original bytes. Size, duration and resolution limits are checked before decoding. |
| SF4 | **Schooner-native audio and video formats, safe by type.** A file of these types cannot exist in an unsafe form: an unsafe form is, by definition, not a valid file of the type. |

**SF4, the native formats** (names to be chosen):

- **Validity is the type.** The type is exactly the set of byte strings its reference validator
  accepts, and the validator is written in Capstan and is to be proved.
- **One encoding per value.** The grammar is canonical and total:
  - every length, offset and count is bounded and checked;
  - there are no free-form metadata blocks, embedded scripts or fonts, or references outside
    the file;
  - there are no vendor extensions, and the set of versions is closed.
- **Resources are declared up front.** The header states the duration, rate or resolution, frame
  count and peak bitrate, within caps fixed by the type, so a player can reserve everything before
  decoding.
- **A restricted codec profile.** The payload uses one fixed profile of an open, royalty-free codec
  (candidates: Opus for audio, AV1 for video), and the validator checks the bitstream against it.
- **For commercial players:** the specification, validator and a reference decoder are published
  as a library. A player can rely on structure, canonical form and resource bounds by type alone.
  Bugs inside a player's own decoder, triggered by a valid stream, are outside any format's
  control. A player that uses the reference decoder, or is written in Capstan, gets the full SF1
  guarantee.

**Not covered:** a well-formed file that misleads a program, such as a valid but wrong
configuration, or audio carrying hidden voice commands. These fall under D3 (all input is
untrusted) and the session policy (D4): nothing in a file can trigger an action that needs a
grant, and voice commands must pass the session policy.

## 3. The network stack accepts only authenticated, pre-approved packets (NS1–NS8, 7 December 2026)

> Malformed packets (or any strange packets) cannot be accepted by the operating system, and
> result in a security response (such as immediate deauthorisation and isolation of the endpoint).
> We will prove that no packet, other than what is pre-approved, can be accepted via HOL.
>
> Packets are all authenticated and cannot be forged. Unauthenticated packets are immediately
> dropped and an investigation triggered as to their source.
>
> In an approved configuration, the switches will be dropping all unauthenticated traffic too, so
> it shouldn't be difficult to find them if any are ever sent. You shouldn't be able to get an IP
> address on this network without authentication. We may just force IPv6 only.

| ID | Decision |
| --- | --- |
| NS1 | **Allowlist, not blocklist.** A packet is accepted only if its bytes are a sentence of a pre-approved packet grammar: a declared protocol profile giving exact framing, versions, options and lengths. Anything else is refused, including unknown options, reserved bits, inconsistent lengths, overlapping fragments and non-canonical encodings. |
| NS2 | **One parser per grammar, proved in HOL.** Each parser is a total function from bytes to "accepted, as a typed packet" or "refused", proved to accept exactly its grammar's sentences and to yield their meaning. Composed across layers, this gives the headline theorem: **no packet outside the pre-approved grammars reaches any program**. |
| NS3 | **A refused packet triggers a security response.** It is recorded as a security event, and the authenticated endpoint it came from is deauthorised and isolated. |
| NS4 | **Programs see only typed packets.** A program never receives raw network bytes, only values of the accepted packet type, still `Tainted` (D3) and labelled at the endpoint's classification (D1, D2). |
| NS5 | **Every packet is authenticated, before any parsing,** cryptographically with Seachest's approved algorithms, so no packet can be forged and NS3's response always reaches the true sender. |
| NS6 | **An unauthenticated packet is dropped immediately and an investigation of its source is triggered.** No unauthenticated byte reaches a parser, and a forged packet cannot turn the response against anyone. |
| NS7 | **The switches drop unauthenticated traffic too** in an approved configuration. An unauthenticated packet reaching a host therefore points to a misconfigured or compromised element, and its port locates it. |
| NS8 | **No address without authentication.** Address assignment happens only after the endpoint has authenticated. IPv6 only is under consideration. |

**To be worked out with the networking libraries:**

- **First contact.** The key-exchange packets are authenticated too, so a device can speak only to
  peers whose keys it already trusts. Those keys come from Schooner's device trust, configured
  before installation.
- **Every layer.** Address resolution, router discovery and configuration need authenticated
  forms, or must be absent. Under IPv6 only, standard SEcure Neighbor Discovery (RFC 3971) signs
  with RSA, which Seachest verifies but does not create (4 December decision). So neighbour and
  router discovery would use Schooner's own authenticated form, with Seachest's approved
  signatures, or static, pre-provisioned neighbour tables.
- **Hosts outside Schooner.** They are reached through an authenticating gateway that is itself held
  to NS1–NS8, with its outward contract stated.
- **Investigations.** What an investigation records and who receives it, with reporting that is
  rate-limited and aggregated so that it cannot be used to flood the security team.

## Related

- `docs/architecture/PROTECTED-BY-DEFAULT.md`: D1 (every input classified), D2, D3 (all input
  untrusted) and D4 (windows are entry points).
- `docs/architecture/CLASSIFICATION-RFC.md`: the classification levels and Schooner at a
  classification.
- `docs/media/HALYARD.md`: the media services (SF3, SF4).
- `docs/schooner/ARCHITECTURE.md`: the system decomposition these decisions constrain.
