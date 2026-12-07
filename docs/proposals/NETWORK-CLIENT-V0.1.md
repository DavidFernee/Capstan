# Network client capabilities v0.1 (TCP and UDP, Linux)

**Status:** design note for the net lane's first implementation (TCP client, then connected UDP).
It extends the [host-I/O contract](CAPABILITY-IO-HOST-API-V0.1.md) (capstan-host-io/0.1) with a
network profile, net/0.1, and follows its interim conventions as recorded for Shroud in
[SHROUD-LINUX-HOST.md](../SHROUD-LINUX-HOST.md). It is not an approved standard-library declaration.  
**First consumer:** Aldis, the secure messenger (`research/aldis/SPECIFICATION.md`, P12 transport),
which needs TCP and UDP client connections to its server and relays.  
**Requirements it answers:** [STDLIB-V06.md](../STDLIB-V06.md) requirement 9 and row P2 (network
access must be capability- and budget-bound, with mandatory monotonic deadlines, bounded streams,
no private or link-local access by default, and slow-peer and oversized-response tests);
[PROTECTED-BY-DEFAULT.md](../architecture/PROTECTED-BY-DEFAULT.md) assumption A2 (no listener).

## 1. What v0.1 gives a program

A program can open outbound TCP connections and connected UDP channels to **one numeric IPv4
address and one port per authority**, within a byte budget and a live-connection budget, with every
blocking step bounded by an absolute monotonic deadline. Everything it receives is `Tainted`.

Out of scope for v0.1, and listed as next steps in §9: DNS, TLS, IPv6, listening sockets of any
kind, and multi-handle readiness waits.

## 2. Principles

1. **No ambient authority.** There is no way to name a host and connect. The only route to the
   network is an authority value (`TcpAuthority`, `UdpAuthority`) that `main` (or a test) issues and
   passes down, exactly as `host_display()` and `host_shm()` work today (compile-time error CWE-250
   anywhere else). Library code, Aldis's transport included, receives authorities as arguments.
2. **Unforgeable, opaque handles.** Authorities, connections and deadlines are host handles
   (`TY_HOST`): no `==`, printing, interpolation, conversion to `int` or construction. No descriptor
   number, address bytes or pointer is ever visible. A closed handle stays closed, so descriptor
   reuse cannot redirect it.
3. **The authority is the policy.** Each authority binds protocol (by its type), one address, one
   port, an address class the issuer acknowledged, a cumulative byte budget and a live-connection
   budget. Nothing a connection does can widen them.
4. **Every wait has a deadline.** Connect, send and receive each take a `Deadline`: an absolute
   instant on a `MonotonicClock`. There is no infinite wait and no relative timeout that restarts
   after `EINTR` or partial progress (contract §5.2).
5. **Bounded, tainted input.** Every receive names its maximum, which must be an integer literal or
   a named constant (CWE-789, as for `display_read_fd`), and returns `Tainted`. Received bytes count
   against the authority's byte budget before they are handed to the program.
6. **Fail closed.** Any error other than a receive deadline poisons the connection: its descriptor is
   closed at once, its live-connection reservation released exactly once, and every later operation
   returns the same error. Partial sends are never resumed.
7. **Revocation.** Closing an authority revokes every connection it issued: their next operation
   poisons them with `HOST_INVALID_CAPABILITY`. Closing a clock does the same to its deadlines.
8. **Outbound only (A2).** No builtin binds, listens or accepts. A UDP channel is connected, so the
   kernel delivers only datagrams from the granted address and port; its local port is chosen by the
   kernel at connect time. `tests/unit/no_listener_api.py` is unchanged and still passes.

## 3. Address policy

The address is parsed strictly: four decimal octets 0–255 separated by dots, with no leading zeros
(so `010.0.0.1` is refused rather than read as octal, CWE-1389), no whitespace, no other forms
(`0x7f.1`, `2130706433`, `127.1`). Its class is then computed:

| Class | Ranges |
|---|---|
| `"loopback"` | 127.0.0.0/8 |
| `"private"` | 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 100.64.0.0/10 (shared address space) |
| never granted | 0.0.0.0/8, 169.254.0.0/16 (link-local, including cloud metadata), 192.0.0.0/24, 192.0.2.0/24, 198.18.0.0/15, 198.51.100.0/24, 203.0.113.0/24, 224.0.0.0/4 (multicast), 240.0.0.0/4 (reserved and broadcast) |
| `"public"` | everything else |

The issuer passes a `reach` argument, which must be one of the string literals `"public"`,
`"private"` or `"loopback"` (checked at compile time), and the address's class must equal it, or
no authority is issued. The effect is that the class is visible in review and cannot be changed by
input: if `main` reads a relay address from a configuration file and says `"public"`, a hostile
configuration naming `127.0.0.1`, `10.0.0.5` or `169.254.169.254` gets no authority (server-side
request forgery, CWE-918). There is no way to grant link-local or multicast in v0.1.

Because there is no DNS, there is no rebinding: the address that was checked is the address that
is connected to, for the authority's whole life.

## 4. Deadlines

A lane `time` is adding a monotonic clock and deadlines in parallel. Until its type exists, net/0.1
defines a minimal one, designed to be swapped for it:

- `deadline_after(clock: MonotonicClock, ms: int) -> Deadline`: the instant `ms` (0..600,000)
  milliseconds after the clock's current reading. It may be called anywhere: holding a clock is the
  authority to measure time. From a closed or poisoned clock, or with `ms` out of range, it gives a
  deadline that is already invalid, so every operation using it fails (fail closed, no `none` to
  forget to check).
- `deadline_left_ms(d: Deadline) -> int`: milliseconds remaining (0 once passed), or a negative
  HostError if the deadline or its clock is invalid.

Every operation samples time through the deadline's own clock, so the clock's regression check
(`clock_now_ms` poisons a clock that goes backwards) applies, and closing the clock invalidates its
deadlines. A deadline is never built from a bare `int`, a peer's timestamp or wall-clock time.

One deadline can bound a whole exchange (connect, send the request, read the reply), which is the
point of absolute deadlines: a slow peer that trickles one byte at a time cannot extend it.

## 5. Language surface (interim, without `Result` or affine types)

Types: `TcpAuthority`, `UdpAuthority`, `TcpStream`, `UdpChannel`, `Deadline` (host handles).
Errors are the negative HostError codes of `lib/shroud/host_errors.cap`, plus two that the contract
taxonomy lacks, in `lib/net/net_errors.cap`: `NET_REFUSED` (-18, the peer refused the connection or
the port is closed) and `NET_UNREACHABLE` (-19, no route to the network or host).

| Builtin | Result | Meaning |
|---|---|---|
| `host_tcp(address, port, max_bytes, max_live, reach)` | `TcpAuthority?` | issuer (`main` or a test only, CWE-250); `none` if the address does not parse, its class is not `reach`, `port` is not 1..65535, `max_bytes` not 1..2^40, `max_live` not 1..64, or the platform has no support |
| `host_udp(address, port, max_bytes, max_live, reach)` | `UdpAuthority?` | the same, for UDP |
| `deadline_after(clock, ms)`, `deadline_left_ms(d)` | `Deadline`, `int` | §4 |
| `tcp_connect(auth, deadline)` | `TcpStream` | a connected stream, or a poisoned one whose `net_status` says why (no live reservation is held for it) |
| `tcp_send(s, bytes, deadline)` | `int` | sends all of 1..2^20 bytes and gives 0; budget exceeded gives `HOST_LIMIT_EXCEEDED` with nothing sent and the stream intact; any other failure poisons the stream and gives its error |
| `tcp_receive(s, max, deadline)` | `Tainted?` | 1..`max` bytes; `""` if the deadline passed first (stream intact); `none` once the peer closed (`HOST_PEER_CLOSED`) or the stream is poisoned. `max` is 1..2^20, a literal or named constant. Bytes that would exceed the byte budget poison the stream (`HOST_LIMIT_EXCEEDED`) and are discarded |
| `udp_open(auth)` | `UdpChannel` | a connected UDP channel; no packet is sent |
| `udp_send(ch, bytes, deadline)` | `int` | one datagram of 1..65,507 bytes, sent whole or not at all; 0, or budget exceeded or deadline passed (nothing sent, channel intact), or an error that poisons the channel |
| `udp_receive(ch, max, deadline)` | `Tainted?` | one datagram; `""` if none arrived in time; `none` if poisoned. Datagrams longer than `max` (detected with `MSG_TRUNC`) and empty datagrams are dropped, never partially delivered, and the wait continues |
| `net_status(x)` | `int` | 0 or the error that poisoned a `TcpStream` or `UdpChannel` |
| `host_close(x)` | | closes any of these exactly once and releases a connection's live reservation |

Ignoring the result of `tcp_send` or `udp_send` is warning CWE-252. `tcp_receive` and
`udp_receive` are input sources for the D1 input-label analysis. None of these builtins is allowed in
a route's loader or policy (they are not in `rt_effect_builtin`'s allow-list).

### 5.1 Budgets

- **Bytes** (cumulative, never released): every byte sent and every byte received through any
  connection of the authority. Sends are checked before any system call; receives read at most one
  byte more than the remaining budget, so a response that does not fit is detected and refused, not
  truncated into something that looks complete.
- **Live connections**: reserved by `tcp_connect` and `udp_open` before the descriptor is created,
  released exactly once when it is closed or poisoned, including when the connect itself fails.

### 5.2 Error mapping (Linux)

| errno | HostError |
|---|---|
| `ECONNREFUSED` | `NET_REFUSED` |
| `ENETUNREACH`, `EHOSTUNREACH` | `NET_UNREACHABLE` |
| `ETIMEDOUT` | `HOST_TIMED_OUT` |
| `ECONNRESET`, `EPIPE`, `ENOTCONN` | `HOST_PEER_CLOSED` |
| `EACCES`, `EPERM` | `HOST_PERMISSION_DENIED` |
| `EAFNOSUPPORT`, `EPROTONOSUPPORT`, `ESOCKTNOSUPPORT`, `ENOSYS`, `EINVAL` from `socket` | `HOST_UNSUPPORTED` |
| `ENOMEM`, `ENOBUFS`, `EMFILE`, `ENFILE`, `EADDRNOTAVAIL` | `HOST_RESOURCE_EXHAUSTED` |
| `EMSGSIZE` | `HOST_LIMIT_EXCEEDED` |
| anything else | `HOST_PLATFORM_FAILURE` |

The platform's error number is never returned to the program.

## 6. Linux binding

Both backends make the same decisions in the same order: the C runtime
(`runtime/capstan_rt.h`, section "Network clients") and the C-free native runtime
(`lib/native/rt.cap`, section "network clients"), over one-system-call intrinsics in
`compiler/native.cap`.

| System call | Used for | Handling |
|---|---|---|
| `socket(AF_INET, SOCK_STREAM or SOCK_DGRAM, SOCK_NONBLOCK, SOCK_CLOEXEC)` | connect, open | descriptor never visible; closed on every failed path |
| `connect` | connect, open | `EINPROGRESS` and `EINTR` lead to a readiness wait; an immediate result is accepted |
| `poll` | every wait | finite timeout computed from the absolute deadline each time round; `EINTR` recomputes |
| `getsockopt(SO_ERROR)` | connect completion | writability alone is not success (contract §6.1) |
| `sendmsg` (`MSG_NOSIGNAL`, `MSG_DONTWAIT`) | send | exact progress; zero progress is failure |
| `recvmsg` (`MSG_DONTWAIT`) | receive | `MSG_TRUNC` drops a long datagram; any control data is a protocol violation |
| `close` | close, poison | exactly once |

The native backend reuses the existing `sendmsg`, `recvmsg` and `poll` intrinsics and adds three:
`socket`, `connect` of a prepared address, and `getsockopt(SO_ERROR)`. The address structure is
built in checked Capstan.

**Unsupported kernels fail closed.** If `socket` reports that the family or the flags are not
supported (`EAFNOSUPPORT`, `EINVAL` for kernels before `SOCK_NONBLOCK`, `ENOSYS` under a seccomp
filter), the connection is poisoned with `HOST_UNSUPPORTED` and nothing is retried in a weaker mode.
On platforms other than Linux the issuers give `none` (C backend); the native backend is Linux
x86-64 only.

## 7. Tests

`tests/net/` builds each test program from both backends and runs it against local peers
implemented in Python on 127.0.0.1 (with `"loopback"` authorities), checking:

- issue: address parsing (leading zeros, short and long forms, out-of-range octets), every address
  class against every `reach`, port and budget ranges; compile-time rejection of an issuer outside
  `main`, a non-literal `reach`, and a computed receive bound;
- TCP: a round trip; a refused connection (`NET_REFUSED`, no live reservation left behind); a peer
  that accepts and says nothing (receive gives `""` at the deadline, stream intact); a slow peer that
  sends one byte at a time (one absolute deadline ends the exchange); a peer that never reads (send
  times out and poisons); an oversized response (`HOST_LIMIT_EXCEEDED`, bytes discarded); the peer
  closing (`none`, `HOST_PEER_CLOSED`); the live-connection budget and its release; revocation by
  closing the authority; a deadline from a closed clock;
- UDP: a round trip; a datagram longer than the bound is dropped whole; a refused port
  (ICMP port unreachable) poisons with `NET_REFUSED`; the byte budget;
- unsupported kernel: the program runs under a seccomp filter (a small C launcher in the test) that
  makes `socket` fail with `ENOSYS`, and must report `HOST_UNSUPPORTED` with no handle leaked.

## 8. Differences from the contract

As for Shroud: no `Result` (negative codes and poisoned handles instead), no `PendingSend` (TCP
sends are all-or-poison), no affine ownership (`host_close` is idempotent and invalidating; an
unclosed handle keeps its descriptor until exit). New here: two error variants, `NET_REFUSED` and
`NET_UNREACHABLE`, which a later contract revision should adopt or map.

## 9. Next steps

1. **DNS.** A resolver capability bound to named hosts, returning addresses that are then checked
   against the same class policy, so rebinding to a private address is refused at connect time;
   the resolver itself over this UDP/TCP layer, with bounded, tainted parsing in Capstan.
2. **TLS 1.3 client** in Capstan over Seachest, with the hybrid P-384 + ML-KEM-1024 key exchange
   Aldis P12 needs, certificate verification that cannot be switched off by ordinary code, and the
   authority carrying the expected server name or pinned key.
3. **IPv6**, with the same strict parsing and class table (loopback, ULA, link-local, multicast,
   IPv4-mapped forms resolved to their IPv4 class).
4. **Server sockets** only through a declared entry point with a policy (R1/R2 of
   PROTECTED-BY-DEFAULT), and `tests/unit/no_listener_api.py` changed with it.
5. **Attenuation** (`net_attenuate(auth, max_bytes, max_live)` giving a smaller child authority), a
   multi-handle readiness wait, and swapping `Deadline` for the time lane's type.
