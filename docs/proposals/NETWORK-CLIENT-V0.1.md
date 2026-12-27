# Network client capabilities v0.1 (TCP and UDP, Linux)

**Status:** design note for the net lane's first implementation. It extends the
[host-I/O contract](CAPABILITY-IO-HOST-API-V0.1.md) (capstan-host-io/0.1) with a network profile,
net/0.1, and follows the interim conventions recorded for Shroud in
[SHROUD-LINUX-HOST.md](../SHROUD-LINUX-HOST.md). It is not an approved standard-library declaration.  
**Design basis:** Schooner's network-stack decisions NS1–NS8 (`docs/schooner/DESIGN-DECISIONS.md` §3,
[#896](https://github.com/DavidFernee/Capstan/pull/896)), applied as far as a library on a host
operating system can apply them (§2). David's direction, 7 December 2026; and David's decision of
the same day that **Schooner allows no IPv4 in any form, tunnelled or otherwise**, so IPv4 is a
build-time option that is absent by default (§2).  
**First consumer:** Aldis, the secure messenger (`research/aldis/SPECIFICATION.md`, P12 transport),
which needs TCP and UDP client connections to its server and relays.  
**Requirements it answers:** [STDLIB-V06.md](../STDLIB-V06.md) requirement 9 and row P2 (network
access must be capability- and budget-bound, with mandatory monotonic deadlines, bounded streams,
no private or link-local access by default, and slow-peer and oversized-response tests);
[PROTECTED-BY-DEFAULT.md](../architecture/PROTECTED-BY-DEFAULT.md) assumption A2 (no listener).

## 1. What v0.1 gives a program

A program can open outbound TCP connections and connected UDP channels to **one numeric address
and one port per authority**, over IPv6 (IPv4 exists only in a build that opts in), within a byte
budget and a live-connection budget, with every blocking step bounded by an absolute monotonic
deadline. The library is in two layers:

- **The transport** (§5): builtins that move bytes. Its receive builtins give raw, `Tainted` bytes
  and may be called only by the network library itself (`lib/net/`), never by an application.
- **The authenticated layer** (§6, `lib/net/sealed.cap`): what applications use. Every datagram or
  record is authenticated with Seachest's approved AEAD before any parser sees it; what fails is
  dropped and counted as a security event; what authenticates but is refused by the declared
  grammar ends the association.

Out of scope for v0.1, and listed in §10: listening sockets of any kind, and multi-handle readiness waits.

**Since 27 December 2026** `lib/net/` also has TLS 1.3, certificates, web requests and DNS answers of its
own, and `lib/net/https.cap` asks a site for a page over the transport above.
[docs/net/SECURITY-PROOF.md](../net/SECURITY-PROOF.md) says what is proved of them and what is not. On
Linux a program cannot yet connect to an address that it looked up: an address comes from the operator.

## 2. Schooner's network decisions in a host library

| Decision | What a host library can do, and what net/0.1 does |
|---|---|
| **NS1** allowlist grammars | Every byte an application receives passes a declared, bounded grammar: the sealed layer's frame format (§6.1), with exact lengths and versions, and refusal of unknown versions, reserved bits, inconsistent lengths and non-canonical encodings. Address text is parsed the same way (§3): one canonical form, everything else refused. |
| **NS2** one total parser per grammar, proved | Each grammar has one parser, a total function from bytes to a typed value or a refusal, written so it can be proved later (HOL4, as for Aldis): no loops without a bound, no partial reads, no state outside its result. The proofs are a next step (§10). |
| **NS3** refusal is a security response | A message that authenticates but is refused by its grammar, or replays a sequence number, comes from the authenticated peer (or someone holding its key): the association is closed at once (deauthorised and isolated at the library level) and a security event is recorded, rate-limited so that it cannot be used to flood whoever reads the events. |
| **NS4** programs see only typed values | Applications receive the sealed layer's typed messages, still `Tainted` (D3). The raw receive builtins are reserved for `lib/net/` (compile-time error CWE-20 elsewhere). |
| **NS5** authenticate before parsing | The sealed layer opens each frame with Seachest's AEAD (AES-256-GCM) before anything looks at its contents; the only bytes read before authentication are the fixed-size header that says how many bytes to authenticate, and that header is itself authenticated (it is the AEAD's associated data). |
| **NS6** unauthenticated input dropped, investigated | A datagram that fails authentication is dropped and counted (`net_sealed_events`), never delivered and never answered; it cannot close the association, because a forger could otherwise use the response against the true peer. On TCP, where the stream cannot be resynchronised, an unauthenticated record ends the connection. Investigation beyond counting belongs to the program and to Schooner. |
| **NS7** switches drop unauthenticated traffic | Network elements: Schooner's, outside a host library. |
| **NS8** no address without authentication | Address assignment: Schooner's, outside a host library. |

**IP versions.** IPv6 is the only family in the default design. David decided on 7 December 2026
that Schooner allows no IPv4 in any form, tunnelled or otherwise. IPv4 is kept only as an opt-in,
client-side outer transport for Aldis on stock phones: a large share of users, and phones on
IPv4-only Wi-Fi, can reach only IPv4 addresses. It is therefore a **build-time option**, not a
capability that is merely withheld:

- Without `capstanc --net-ipv4` (the default, and every Schooner build), the IPv4 family does not
  exist in the program. The checker refuses its issuers (`host_tcp4`, `host_udp4`). The generated C
  does not define `CAPSTAN_NET_IPV4`, so the C runtime's IPv4 code is not compiled. The native
  backend does not emit the runtime's IPv4 functions (`rt_net4_...`). No other runtime code names
  `AF_INET`: every socket takes its family from its authority, and only an IPv4 issuer can make an
  IPv4 authority. So no code path, type or grant can produce an IPv4 socket. `tests/net/` checks
  this on the preprocessed C and on the native executable's symbol map.
- IPv6 cannot be used to reach IPv4 either. IPv4-mapped (`::ffff:0:0/96`), IPv4-compatible, NAT64
  (`64:ff9b::/96`, `64:ff9b:1::/48`), Teredo and 6to4 addresses are never granted (§3).
- With `--net-ipv4`, IPv4 is a separately granted family with its own issuers. It is client-only
  and uses the operating system's socket layer, so Capstan never parses an IPv4 header.

## 3. Addresses and their classes

Address text is parsed into its value, then printed back in its one canonical form, and must equal
it: anything with two spellings is refused.

- **IPv6:** RFC 5952 canonical text only: lowercase hexadecimal, no leading zeros in a group, `::`
  for the longest run of two or more zero groups (the first, on a tie) and never for one group, no
  embedded IPv4 notation, no zone index.
- **IPv4:** four decimal octets 0–255 with no leading zeros (so `010.0.0.1` is refused, not read as
  octal, CWE-1389), and no short, hexadecimal or integer forms (`127.1`, `0x7f.0.0.1`,
  `2130706433`).

The issuer passes a `reach`, which must be one of the string literals `"public"`, `"private"` or
`"loopback"` (checked at compile time), and the address's class must equal it, or no authority is
issued. Classes are an allowlist, in the spirit of NS1:

| Family | `"loopback"` | `"private"` | `"public"` | Never granted |
|---|---|---|---|---|
| IPv6 | `::1` | `fc00::/7` (unique local) | `2000::/3` except the never-granted ranges | everything else, including `::`, `fe80::/10` (link-local), `ff00::/8` (multicast), `::ffff:0:0/96` (IPv4-mapped: use an IPv4 grant), `64:ff9b::/96` and `64:ff9b:1::/48` (NAT64, which can reach private IPv4), `2001::/23` (IETF special-purpose, including Teredo), `2002::/16` (6to4), `2001:db8::/32` and `3fff::/20` (documentation) |
| IPv4 | `127.0.0.0/8` | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10` | everything else | `0.0.0.0/8`, `169.254.0.0/16` (link-local, including cloud metadata), `192.0.0.0/24`, `192.0.2.0/24`, `198.18.0.0/15`, `198.51.100.0/24`, `203.0.113.0/24`, `224.0.0.0/4`, `240.0.0.0/4` |

So the class is visible in review and cannot be changed by input: if `main` reads a relay address
from a configuration file and says `"public"`, a hostile configuration naming `::1`, `fd00::5`,
`127.0.0.1` or `169.254.169.254` gets no authority (server-side request forgery, CWE-918). Because
there is no DNS, there is no rebinding: the address that was checked is the address connected to,
for the authority's whole life.

## 4. Deadlines

The time lane's Chronometer (`lib/std/chronometer.cap`) has its own `Deadline`, a library value
over a `Clock`. net/0.1's host calls cannot take a library struct, so they keep a minimal host
handle of their own, named `NetDeadline` so the two never collide, and designed to be swapped for
the Chronometer's type (§10, item 5):

- `net_deadline_after(clock: MonotonicClock, ms: int) -> NetDeadline`: the instant `ms` (0..600,000)
  milliseconds after the clock's current reading. It may be called anywhere: holding a clock is the
  authority to measure time. From a closed or poisoned clock, or with `ms` out of range, it gives a
  deadline that is already invalid, so every operation using it fails (fail closed, with no `none`
  to forget to check).
- `net_deadline_left_ms(d: NetDeadline) -> int`: milliseconds remaining (0 once passed), or a negative
  HostError if the deadline or its clock is invalid.

Every operation samples time through the deadline's own clock, so the clock's regression check
applies and closing the clock invalidates its deadlines. A deadline is never built from a bare
`int`, a peer's timestamp or wall-clock time. One deadline can bound a whole exchange (connect,
send, read the reply), so a slow peer trickling one byte at a time cannot extend it.

## 5. The transport (interim, without `Result` or affine types)

Types: `TcpAuthority`, `UdpAuthority`, `TcpStream`, `UdpChannel`, `NetDeadline` (host handles: no `==`,
printing, interpolation, conversion or construction; no descriptor number, address bytes or pointer
is visible). Errors are the negative HostError codes of `lib/shroud/host_errors.cap`, plus two that
the contract taxonomy lacks, in `lib/net/net_errors.cap`: `NET_REFUSED` (-18, connection refused or
port closed) and `NET_UNREACHABLE` (-19, no route).

| Builtin | Result | Meaning |
|---|---|---|
| `host_tcp(address, max_bytes, max_live, reach)`, `host_tcp4(...)` | `TcpAuthority?` | issuers, IPv6 and (only in a `--net-ipv4` build) IPv4, in `main` or a test only (CWE-250). `address` is a `NetAddress` (address and port), made only by `net_address("...")` from a checked literal or `host_arg_address(i)` ([SINK-TYPES-NETWORK-V0.1.md](SINK-TYPES-NETWORK-V0.1.md)); `none` if its class is not `reach` or its family not the issuer's, `max_bytes` is not 1..2^40, `max_live` not 1..64, or the platform has no support |
| `host_udp(...)`, `host_udp4(...)` | `UdpAuthority?` | the same, for UDP |
| `net_deadline_after(clock, ms)`, `net_deadline_left_ms(d)` | `NetDeadline`, `int` | §4 |
| `tcp_connect(auth, deadline)` | `TcpStream` | a connected stream, or a poisoned one whose `net_status` says why (holding no reservation) |
| `tcp_send(s, bytes, deadline)` | `int` | `bytes` is `Bytes`, never text. Sends all of 1..2^20 bytes: 0; budget exceeded or invalid deadline: an error, nothing sent, stream intact; any other failure poisons the stream |
| `tcp_receive(s, max, deadline)` | `Tainted?` | `lib/net/` only (CWE-20). 1..`max` bytes; `""` if the deadline passed first (stream intact); `none` once the peer closed (`HOST_PEER_CLOSED`) or the stream is poisoned. `max` is 1..2^20, a literal or named constant (CWE-789). Bytes that would exceed the budget poison the stream (`HOST_LIMIT_EXCEEDED`) and are discarded |
| `udp_open(auth)` | `UdpChannel` | a connected UDP channel; no packet is sent |
| `udp_send(ch, bytes, deadline)` | `int` | `bytes` is `Bytes`, never text: one datagram of 1..65,507 bytes, whole or not at all |
| `udp_receive(ch, max, deadline)` | `Tainted?` | `lib/net/` only (CWE-20). One datagram; `""` if none arrived in time; `none` if poisoned. Datagrams longer than `max` (seen with `MSG_TRUNC`) and empty datagrams are dropped whole, never partly delivered |
| `net_status(x)` | `int` | 0 or the error that poisoned a `TcpStream` or `UdpChannel` |
| `host_close(x)` | | closes any of these exactly once and releases a connection's reservation |

Principles the transport keeps:

1. **No ambient authority.** The only route to the network is an authority issued in `main` and
   passed down, as for `host_display()` and `host_shm()`.
2. **Every wait has a deadline** (contract §5.2): no infinite wait, no relative timeout restarted
   after `EINTR` or partial progress.
3. **Budgets.** Bytes sent and received through any connection of the authority are cumulative and
   never released; sends are checked before any system call, and receives read at most one byte
   more than the remaining budget, so a response that does not fit is refused, not truncated into
   something that looks complete. Live connections are reserved before the descriptor is created
   and released exactly once, when it is closed or poisoned, including when the connect fails.
4. **Fail closed.** Any error other than a receive deadline poisons the connection: its descriptor
   closed at once, and every later operation returns the same error. Partial sends are never resumed.
5. **Revocation.** Closing an authority poisons every connection it issued
   (`HOST_INVALID_CAPABILITY`) at its next operation. Closing a clock invalidates its deadlines.
6. **Outbound only (A2).** No builtin binds, listens or accepts. A UDP channel is connected, so the
   kernel delivers only datagrams from the granted address and port; its local port is chosen by the
   kernel. `tests/unit/no_listener_api.py` is unchanged and still passes.

Ignoring the result of a send is warning CWE-252. The receive builtins are input sources for the D1
input-label analysis. No network builtin is allowed in a route's loader or policy.

### 5.1 Error mapping (Linux)

| errno | HostError |
|---|---|
| `ECONNREFUSED` | `NET_REFUSED` |
| `ENETUNREACH`, `EHOSTUNREACH` | `NET_UNREACHABLE` |
| `ETIMEDOUT` | `HOST_TIMED_OUT` |
| `ECONNRESET`, `EPIPE`, `ENOTCONN` | `HOST_PEER_CLOSED` |
| `EACCES`, `EPERM` | `HOST_PERMISSION_DENIED` |
| `EAFNOSUPPORT`, `EPROTONOSUPPORT`, `ESOCKTNOSUPPORT`, `ENOSYS`, and `EINVAL` from `socket` | `HOST_UNSUPPORTED` |
| `ENOMEM`, `ENOBUFS`, `EMFILE`, `ENFILE`, `EADDRNOTAVAIL` | `HOST_RESOURCE_EXHAUSTED` |
| `EMSGSIZE` | `HOST_LIMIT_EXCEEDED` |
| anything else | `HOST_PLATFORM_FAILURE` |

The platform's error number is never returned to the program.

### 5.2 Linux binding

Both backends make the same decisions in the same order: the C runtime (`runtime/capstan_rt.h`,
section "Network clients") and the C-free native runtime (`lib/native/rt.cap`, section "network
clients"), over one-system-call intrinsics in `compiler/native.cap`.

| System call | Used for | Handling |
|---|---|---|
| `socket(family of the authority, SOCK_STREAM or SOCK_DGRAM, SOCK_NONBLOCK, SOCK_CLOEXEC)` | connect, open | `AF_INET6`, or `AF_INET` only in a `--net-ipv4` build; descriptor never visible; closed on every failed path |
| `connect` | connect, open | `EINPROGRESS` and `EINTR` lead to a readiness wait; an immediate result is accepted |
| `poll` | every wait | finite timeout computed from the absolute deadline each time round |
| `getsockopt(SO_ERROR)` | connect completion | writability alone is not success (contract §6.1) |
| `sendmsg` (`MSG_NOSIGNAL`, `MSG_DONTWAIT`) | send | exact progress; zero progress is failure |
| `recvmsg` (`MSG_DONTWAIT`) | receive | `MSG_TRUNC` drops a long datagram |
| `close` | close, poison | exactly once |

The native backend reuses the existing `sendmsg`, `recvmsg` and `poll` intrinsics and adds three:
`socket`, `connect` of a prepared address, and `getsockopt(SO_ERROR)`. The address structure is
built in checked Capstan.

**Unsupported kernels fail closed.** If `socket` reports that the family or flags are not supported
(`EAFNOSUPPORT` on a kernel without IPv6, `EINVAL` before `SOCK_NONBLOCK`, `ENOSYS` under a seccomp
filter), the connection is poisoned with `HOST_UNSUPPORTED`; nothing is retried in a weaker mode, and
IPv6 never silently falls back to IPv4. On other platforms the C backend's issuers give `none`; the
native backend is Linux x86-64 only.

## 6. The authenticated layer (`lib/net/sealed.cap`)

Applications talk to a peer through a sealed association, `SealedUdp`: a UDP channel, a Seachest
module, a send key and a receive key (which may be the same key), a `MonotonicClock` for events,
and the role this end sends as (initiator or responder). v0.1 implements datagrams; sealed TCP
records follow the same grammar and are a next step.

| Function | Meaning |
|---|---|
| `sealed_udp(channel, module, send_key, receive_key, clock, initiator)` | an association |
| `sealed_send(p, message, deadline)` | seals and sends one message of 1..65,467 bytes; 0 or a HostError |
| `sealed_receive(p, deadline)` | `Message(Tainted)`, `Timeout` or `Closed(reason)` |
| `sealed_unauthenticated(p)`, `sealed_refused(p)`, `sealed_events(p)`, `sealed_closed(p)` | the counters, the rate-limited event record and the state | Key establishment is not part of
v0.1: the key comes from the application (Aldis's own handshake, or a key provisioned in advance, as
NS's "first contact" note expects); TLS is a next step.

### 6.1 Frame grammar (net-sealed/1)

```
frame  = header sealed
header = version:u8 (= 1)  flags:u8 (= 0)  length:u16be  sequence:u64be      ; 12 bytes
sealed = Seachest AEAD output (IV || ciphertext || tag) of exactly `length` bytes
```

- The header is the AEAD's associated data, followed by `"net-sealed/1"` and the sender's role, so a
  frame cannot be reflected back to its sender or moved to another position in the sequence.
- `version` must be 1, `flags` must be 0 (reserved bits refused), `length` must be 28..65,507 minus
  the header and must equal the bytes that follow (datagrams) or be read exactly (TCP records).
- `sequence` must be greater than the last accepted one: replays and reordering are refused.
- The plaintext is the application's message, which the application then parses with its own
  declared grammar; the sealed layer gives it as `Tainted`.

### 6.2 Responses

| What arrives | Datagram (UDP) | Record (TCP) |
|---|---|---|
| Wrong version, flags or length, before authentication | dropped, counted as an unauthenticated event | connection closed (the stream cannot be resynchronised), counted |
| Fails authentication | dropped, counted (NS6); the association continues | connection closed, counted |
| Authenticates, but replays or goes back in sequence | association closed, security event (NS3) | association closed, security event |
| Authenticates and is in sequence | delivered, `Tainted` | delivered, `Tainted` |

Security events are counted per association and in total, and recorded at most once per second per
association, so an attacker cannot turn them into a flood. What an investigation then does, and who
receives it, is the program's and Schooner's (#896's "investigations" item).

## 7. Tests

`tests/net/` builds each test program from both backends and runs it against local peers written in
Python on `::1` and `127.0.0.1` (with `"loopback"` authorities):

- IPv4 absent by default: without `--net-ipv4`, `host_tcp4` does not compile, and neither the
  preprocessed C nor the native executable contains IPv4 code; with it, IPv4 works;
- issue: canonical and non-canonical IPv6 and IPv4 text, every class against every `reach`, port and
  budget ranges; compile-time rejection of an issuer outside `main`, a non-literal `reach`, a
  computed receive bound, and a raw receive outside `lib/net/`;
- TCP: a round trip; a refused connection (`NET_REFUSED`, no reservation left behind); a peer that
  accepts and says nothing (`""` at the deadline, stream intact); a slow peer sending one byte at a
  time (one absolute deadline ends the exchange); a peer that never reads (send times out and
  poisons); an oversized response (`HOST_LIMIT_EXCEEDED`, bytes discarded); the peer closing; the
  live-connection budget and its release; revocation; a deadline from a closed clock;
- UDP: a round trip; a datagram longer than the bound dropped whole; a closed port poisons with
  `NET_REFUSED`; the byte budget;
- sealed layer: round trips; forged, truncated, wrong-version, reserved-bit and wrong-direction
  datagrams dropped and counted with the association intact; a replayed authentic datagram closes
  the association with a security event;
- unsupported kernel: the program runs under a seccomp filter (a small C launcher in the test) that
  makes `socket` fail with `ENOSYS`, and must report `HOST_UNSUPPORTED` with no handle leaked.

## 8. Differences from the contract

As for Shroud: no `Result` (negative codes and poisoned handles instead), no `PendingSend` (TCP
sends are all-or-poison), no affine ownership (`host_close` is idempotent and invalidating; an
unclosed handle keeps its descriptor until exit). New here: two error variants, `NET_REFUSED` and
`NET_UNREACHABLE`, which a later contract revision should adopt or map.

## 9. Trust and what is not claimed

The kernel's TCP/IP stack is trusted to deliver only what the connected peer address sent, and is
not proved. The reservation of raw receives for `lib/net/` is pinned by content (`PRIV_NET_RECEIVE`
in the Makefile, with the closure rule of CSOURCE-V0.2 §12; review rv37 B2): a file elsewhere, or
under any other path that ends in `lib/net/`, gets no raw receive. Nothing here
proves NS1–NS2: the parsers are written to be provable, and the proofs are a next step.

## 10. Next steps

1. **HOL4 proofs** of the address parsers and the frame parser (NS2): total, accepting exactly the
   canonical forms and the grammar.
2. **DNS.** The question and its answer are read and proved (`lib/net/names.cap`). Left: a resolver
   capability bound to named hosts, returning addresses checked against the same class table, so
   rebinding to a private address is refused at connect time.
3. **TLS.** Done for web requests (`lib/net/tls.cap`). Left: the expected server name carried by the authority,
   and the sealed layer's key from TLS's exporter.
4. **Server sockets** only through a declared entry point with a policy (R1/R2 of
   PROTECTED-BY-DEFAULT), with `tests/unit/no_listener_api.py` changed with them.
5. Pinning `lib/net/` like Seachest, attenuation of authorities,
   a multi-handle readiness wait, and swapping `NetDeadline` for the Chronometer's `Deadline`.
