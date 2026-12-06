# RFC: Schooner Networking

**Status:** draft for David's review; nothing here is implemented or proved. David asked to think
further about the botnet and egress measures when this RFC is reviewed (AC-D9 to AC-D11).
**Date:** 2026-12-07
**Programme:** Schooner
**Suite position:** RFC 7 of the Schooner suite ([attack-class closure](RFC-schooner-attack-class-closure.md) §8)
**Builds on:** David's decisions NS1–NS8 (`DESIGN-DECISIONS.md`, PR #896); DS1–DS11 and AC-D8 to
AC-D12 ([attack-class closure](RFC-schooner-attack-class-closure.md) §7a, §9);
[identity](RFC-schooner-identity.md) (enrolment, device trust); [resources](RFC-schooner-resources.md);
Seachest, Topsail and Mainmast

## 1. Summary

The decisions are made. This RFC turns them into one stack design, layer by layer, and settles the
open points the decisions left for the networking libraries. The guiding rule: **no byte from the
network is parsed until it is authenticated, nothing is accepted unless it belongs to a pre-approved
grammar, and nothing leaves except through the system client within human-scale limits per
destination.**

## 2. Structure

```text
  wire ──► NIC driver (unprivileged, DMA through IOMMU)
        ──► framing and authentication service  ── unauthenticated or unknown key: drop, count (NS5, NS6, DS2)
        ──► grammar parsers, one per protocol profile (NS1, NS2) ── refused: deauthorise and isolate sender (NS3)
        ──► typed packets to programs, labelled at the endpoint's classification (NS4)
  programs ──► system HTTP/TLS client ──► egress policy (DS10, DS11) ──► wire
```

Each box is an ordinary unprivileged Capstan domain with its own budget. None is in the kernel. A fault
in one restarts that one, and while it restarts there is no network, never an unfiltered one
(processes RFC §4, fail closed).

## 3. Enrolment and keys

- **Every peer is enrolled before it can talk** (DS2, authenticated-only connections). Enrolment
  happens through Schooner's device trust, configured before installation (ID-D2), or by an
  administrator through Gangway for a fleet. An enrolment record holds the peer's identity, its
  long-term public keys (approved, hybrid post-quantum signatures), its classification, its permitted
  protocol profiles and its budget.
- **Session keys** come from an authenticated key exchange between enrolled identities, using only
  Seachest's approved algorithms with hybrid post-quantum key establishment (the 2 December crypto
  decisions). The first packet of the exchange is itself authenticated under the enrolment key, so no
  unauthenticated packet ever starts expensive work (DS2).
- **Every packet carries a key identifier and an authentication tag.** The receiver looks up the key
  identifier (unknown: drop after one lookup), checks the tag with a symmetric MAC (wrong: drop after
  one check), and only then lets the packet reach a parser. Replay protection is a per-key sequence
  window.
- **Revocation.** Removing an enrolment, or NS3's deauthorisation, deletes the peer's keys from every
  table at once; switches receive the updated allow-list (DS6).

## 4. Layers

| Layer | Design |
|---|---|
| Link | Authenticated at the switch in an approved configuration (NS7): 802.1X-style port authentication with Schooner's enrolment credentials, and MACsec-style link protection where the hardware supports it, restricted to approved algorithms. |
| Addressing | IPv6 only is recommended (NS8 left it under consideration). No address is assigned before the endpoint authenticates. Neighbour and router discovery use Schooner's own authenticated form with Seachest signatures, or static, pre-provisioned tables (standard SEND signs with RSA, which Seachest only verifies). |
| Moving addresses | Hosts serving enrolled peers derive their current address from a key shared with those peers and the time, rotating on a schedule (DS7). Peers compute the same address; others see nothing fixed to target. |
| Transport | One transport profile per use, each a closed grammar: a datagram profile for real-time traffic and a reliable stream profile. Both run inside the authenticated envelope of §3, so TCP's unauthenticated handshake, SYN floods and sequence prediction do not arise between Schooner peers. |
| Application | Typed protocols defined in Capstan, one parser per grammar, proved total (NS2). Programs receive only typed values (NS4). |

## 5. Hosts outside Schooner

Most of the internet is not enrolled. Schooner reaches it only through:

- **Outbound web, for people and approved applications:** the system HTTP and TLS client (the one
  Mainmast uses) on ports 443 and, where David decides, 80 (DS10). The client sends only complete,
  well-formed requests, keeps browser-like connection limits and a human-scale request rate **per
  destination**, and may work faster in total across many sites (DS11, AC-D12). TLS is limited to the
  algorithms Seachest implements, with no downgrade (4 December decision).
- **An authenticating gateway** for anything else: a Schooner domain, held to NS1–NS8 on its inside,
  that speaks a stated set of external protocols on its outside and presents the results inside as
  typed, authenticated messages. Its outward contract is published.

There are **no inbound connections from unenrolled hosts**. A Schooner machine that must serve the
public (a public web site, say) does so through a gateway domain whose outward side is an ordinary
budgeted, rate-limited service, and whose inward side is enrolled like any other peer.

## 6. Name resolution, time and updates

With egress limited to 80 and 443, the three services every machine needs travel over the system
client or between enrolled peers:

| Service | Design |
|---|---|
| Names | Between Schooner peers, names come from the enrolment directory, not DNS. For the outside web, the system client resolves names with DNS over HTTPS to a resolver the configuration names, validating DNSSEC where present. No program does its own resolution. |
| Time | From enrolled time servers over the authenticated envelope; for standalone devices, an authenticated time protocol over 443. Moving addresses (DS7) and certificate checks need time within a stated tolerance, so a device that cannot confirm its time refuses those operations rather than guessing. |
| Updates | Over 443 from the update service, verified under the boot RFC's rules (allow-listed, measured, monotonic versions). |

## 7. Egress policy

| Rule | Source |
|---|---|
| Only Mainmast, the update service and applications whose manifest grants it may open outward connections | DS10, processes RFC §2 |
| No raw sockets; no program writes bytes to the network | DS11 |
| Per destination: browser-like connection limit, human-scale request rate, idle connections closed, stream resets capped, requests sent complete and at once | DS11, CO-EGRESS |
| No response larger than the request before authentication; no response at all to unauthenticated packets | DS3 |
| Sudden bursts of repetitive requests are a security event: the endpoint is isolated and flagged | DS10 |
| Outbound bytes per period, per domain, from its budget | resources RFC §6 |

## 8. Security response

A refused packet from an authenticated sender deauthorises and isolates that sender (NS3). An
unauthenticated packet is dropped and counted (NS6). Investigations are aggregated per source and
port and rate-limited (DS4), so a flood produces one investigation with a count, not millions. Each
investigation records: time window, port, packet count, sample headers (not payloads above the
port's classification), and the switch port that delivered them (NS7). Who receives investigations
is set by the configuration and recorded in the audit RFC.

## 9. Open points for David

These remain from the decisions and are the points David asked to revisit:

1. **Port 80.** Recommendation: port 80 carries nothing but a redirect to 443, or is closed entirely;
   plain HTTP cannot meet the approved-algorithm rule.
2. **IPv6 only.** Recommendation: yes, which removes ARP and DHCPv4 and gives room for moving addresses.
3. **Rate envelope numbers.** The per-destination connection and request limits need figures. The
   recommendation is to start from what major browsers do (around six connections per host for
   HTTP/1.1, one multiplexed connection for HTTP/2 and 3) and tune by measurement.
4. **Upstream allow-list (DS6) and moving addresses (DS7).** Both are approved for now; David wanted to
   think further about them here.

## 10. What this closes

| Attack | How |
|---|---|
| Pre-authentication parser bugs in kernels and appliances (CVE-2024-38063, SMBv1, SNMP, IKE, CDP, DHCP, Smart Install) | §3: no parser sees an unauthenticated byte; §4 grammars proved total |
| Spoofing, relay and reflection (NTLM reflection, CVE-2025-33073) | §3 authenticated, channel-bound packets |
| SSRF (I6) | §7: destinations by capability and manifest |
| Floods, reflection, amplification, Slowloris, HTTP/2 rapid reset | §3, §7 (DS2, DS3, DS10, DS11) |
| Botnet recruitment and use | §7, plus the takeover classes closed elsewhere (DS9) |
| Address-based targeting | §4 moving addresses (DS7) |

## 11. Work packages

1. **NW-1** Enrolment record format and key schedule, with Seachest.
2. **NW-2** The framing and authentication service, and its proof that no unauthenticated byte reaches a
   parser (part of CO-NET).
3. **NW-3** The first protocol profiles and their HOL-proved parsers (NS2).
4. **NW-4** The system HTTP/TLS client with the egress envelope, and CO-EGRESS.
5. **NW-5** Authenticated neighbour discovery and address assignment for IPv6.
6. **NW-6** Tests: every exploited network case in OS0 replayed as packets against the stack; floods at
   line rate; egress abuse attempts (Slowloris, rapid reset, header bombs) from a hostile application.

## 12. Status

Draft. Nothing here is implemented or proved.
