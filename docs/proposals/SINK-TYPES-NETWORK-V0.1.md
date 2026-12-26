# Network addresses v0.1: no string names a peer

**Status:** implements the network half of decision S4 of
[SINK-TYPES-V0.1.md](SINK-TYPES-V0.1.md) (approved by David, 9 December 2026). Decisions N1 to N4
in section 7 go beyond S4 as recorded; each is implemented as recommended, to be confirmed by
David. Written against `main` at `9f2a52c1`, on branch `lane/language/sink-network`. Coordination
issue: [#1033](https://github.com/DavidFernee/Capstan/issues/1033).
**Author:** Claude (review session, network sub-agent).
**Companion:** the directory half of S4 is [SINK-TYPES-PATHS-V0.1.md](SINK-TYPES-PATHS-V0.1.md)
(branch `lane/language/sink-paths`), whose issuers this design follows.

## 1. What is wrong

S4: "Addresses and directory roots chosen at run time: allow only (a) literals and (b) a value
picked from a literal allow-list, with operator-supplied values through a separately named issuer
that the audit counts. An address taken from a request is server-side request forgery whatever its
reach class."

On `main` the four network issuers take the peer as a `string` and the port as an `int`:

```java
host_tcp(string address, int port, int max_bytes, int max_live, "reach")   // and host_tcp4, host_udp, host_udp4
```

`reach` is a literal (`"public"`, `"private"`, `"loopback"`) and the runtime refuses an address
whose class differs, so input cannot move a `"public"` authority onto loopback. But inside the
class it may choose any peer and any port, and the class `"private"` is a whole network. Both of
these compile with `capstanc check --release` on `main` and were run on Linux x86-64:

| | Program | Observed |
|---|---|---|
| R1 | `host_tcp(escape_c(taint(a[0])), port, 65536, 1, "private")`, with `port` from `validate_int(a[1])` | argument `fd00:ec2::254`, port 80: authority granted |
| R2 | `host_tcp("fd00:ec2::" + int_to_str(n), 80, 65536, 1, "private")`, `n` from `validate_int(read_line())` | input `254`: authority granted |

`fd00:ec2::254` is the IPv6 address of the AWS instance metadata service, and it is in
`fc00::/7`, so `"private"`. The port is a second route of the same kind: with a fixed host, input
that picks the port picks the service (a cache on 6379, an admin console on 8080). No laundering
rule can stop these: `escape_c`, a validated integer's digits and a concatenation all produce a
legitimate `string`. The rule of SINK-TYPES-V0.1 section 2 is the cure: the issuer must not take a
string at all.

There is no other network sink. No builtin resolves a name, binds or listens; `tcp_connect` and
`udp_open` take an authority, and `tcp_send`/`udp_send` take bytes for a peer already fixed.
`host_display()` connects to a Unix socket named by the session (`$WAYLAND_DISPLAY`), not to a
network address; it is listed in section 6.

## 2. The rule, as a programmer reads it

> **No string names a peer.** A network issuer takes a `NetAddress`, which is an address and a
> port together. Program text makes one only from a literal the compiler has checked; the operator
> makes one by position on the command line. No `string`, `Tainted` or `int` converts to it.

```java
int main() {
    // A literal: checked at compile time, class and all.
    NetAddress relay = net_address("[2001:db8:1::7]:443");          // error: documentation range, never granted
    NetAddress relay = net_address("[2606:4700::1111]:443");        // ok, class public

    // The operator's choice, by position: "[fd00::5]:8443" as argument 0.
    if (let peer = host_arg_address(0)) {
        if (let auth = host_tcp(peer, 1048576, 4, "private")) { ... }   // none unless the operator named a private address
    }

    // A value picked from a literal allow-list, keyed by input (lib/net/address.cap).
    List<NetChoice> regions = new List<NetChoice>();
    regions.push(new NetChoice{key: "east", address: net_address("[2606:4700::1111]:443")});
    regions.push(new NetChoice{key: "west", address: net_address("[2a00:1450:4009:81f::200e]:443")});
    if (let a = net_pick(regions, request_region)) { ... }          // request_region is Tainted
    return 0;
}
```

| | |
|---|---|
| `NetAddress` | an IP address and a port; a host type: no `==`, no printing, no interpolation, no conversion to or from anything, no field access |
| `net_address("text")` → `NetAddress` | `text` must be a string literal: `[` canonical IPv6 `]:` port, or (in a `--net-ipv4` build) dotted-quad IPv4 `:` port. The compiler parses it with the runtime's grammar (section 3, C3) and refuses it, `error[CWE-918]`, if it is not canonical, the port is not 1..65535 written without leading zeros, or the address is in no class (never granted). Callable anywhere: it confers no authority |
| `host_arg_address(i)` → `NetAddress?` | the operator's choice: command-line argument `i` (0 is the first after the program's name), parsed by the runtime with the same grammar. `main` or a test only (CWE-250); `i` is an `int`; none if there is no such argument, it does not parse, its address is never granted, or the process is set-user-ID or set-group-ID. Every call is reported as an `AUDIT` warning naming the argument, in every build; it never fails a build |
| `net_pick(table, key)` → `NetAddress?` | `lib/net/address.cap`: the address of the first `NetChoice` whose `key` equals `key` (a `Tainted`); none if there is none. Ordinary Capstan, no compiler support |
| `host_tcp(a, max_bytes, max_live, "reach")` → `TcpAuthority?`, `host_udp(...)` → `UdpAuthority?` | as before, with the address and port replaced by one `NetAddress` (IPv6). `host_tcp4` and `host_udp4` (a `--net-ipv4` build only) take an IPv4 `NetAddress`. A literal whose class or family is not the issuer's is a compile-time error; an operator's address of the wrong class or family gives none at run time |

What a programmer sees when they try anything else:

```
error[CWE-918]: a network address is a NetAddress, not text: found string in host_tcp() address;
  write net_address("[...]:port") with a literal, pick one from literals (net_pick), or take the
  operator's with host_arg_address(i) in main
```

## 3. Every choice, and why

**C1. The port is part of the address.** An address with a free port is not an allow-list: the
peer is a service, and the service is chosen by the port. One value also means one review site
per peer. Alternative: a `NetPort` type beside a `NetHost`. Rejected: two types to construct, and
no use for either alone.

**C2. A host type, not a text type.** A `NetAddress` is parsed once, where it is made, into the
socket address the authority will hold; nothing ever reads it back as text. It is represented as
a host handle (`CapHost` in C, `RtHost` natively) of a new kind, `CAP_HK_NET_ADDRESS`, so it
inherits the host types' rules (opaque, not comparable, not printable, not constructible; SPEC
"Types") with no new type machinery. Unlike the other host types it owns no resource:
`host_close()` refuses it at compile time. Alternative: a text type with a run-time string
representation, as `RelPath` is. Rejected: it would need a new kind in both backends for no gain,
and would put a printable address in reach of `println` and of log forging.

**C3. One grammar, three implementations, one test.** The literal is checked by the compiler and
the operator's argument by the runtime, with the same grammar: `[` RFC 5952 canonical IPv6 `]:`
port, or strict dotted-quad IPv4 `:` port (no leading zeros, no short, octal, hexadecimal or
integer forms, CWE-1389); a port is 1 to 65535 in decimal without a sign or leading zero. The
bracket form is RFC 3986's; it is required even where it is not ambiguous, so every address has
one spelling. The compiler's parser (`compiler/checker.cap`, `na_*`) is a transcription of the
native runtime's (`lib/native/rt.cap`, `rt_net_parse_ipv6`, `rt_net4_parse`, `rt_net_class6`,
`rt_net4_class`), and `tests/net/address.py` runs the same table of texts through the checker (as
literals) and through `host_arg_address()` on both backends and requires the three to agree.

**C4. A literal in no class is a compile-time error.** It could never be granted, so writing one
is a mistake the compiler can see. The same holds for a literal whose class is not the `reach` of
the issuer it is passed to directly (`host_tcp(net_address("[::1]:80"), ..., "public")`), and for
a literal of the wrong family (an IPv4 literal to `host_tcp`, or any IPv4 literal outside a
`--net-ipv4` build).

**C5. `reach` stays, and is what restricts an issuer by class.** S4 asked whether an issuer can be
restricted by class: it can, and it already is. `reach` is mandatory and literal on every network
issuer, and the runtime refuses an address of another class, so `host_tcp(host_arg_address(0),
..., "public")` cannot be pointed at loopback, a unique-local network or link-local by the
operator either. `host_arg_address` itself takes no class: the class belongs to the authority,
which is where the budgets and the review are. Alternative: `host_arg_address(i, "reach")`. Not
done: it would state the class twice, once where it constrains nothing.

**C6. `reach` does not make a request-derived address safe.** S4 says so, and the type now makes
the question moot: no constructor takes `Tainted` or `string`, so no request reaches an issuer,
whatever its class. The class rule remains as a second line for the operator's choice and for
literals, not as a filter on input.

**C7. Pick is a library function.** A `NetAddress` can only come from a literal or the operator,
so any selection among `NetAddress` values the program holds is a selection from an allow-list;
the type already guarantees what S4's (b) asks. `net_pick()` names the idiom and makes it one call;
a program may equally write `if (region == "east") { a = net_address("..."); }`. Which address
the input selects is the program's logic (SINK-TYPES-V0.1, limit 3).

**C8. The operator by position, as with directories.** `host_arg_address(i)` follows
`host_arg_directory(i, ...)` of the paths design (its C7, C11, C13): an index cannot carry text,
so `host_arg_address(taint(...))` cannot be written; the runtime reads `argv` itself; a set-ID
process gets none, because its `argv` belongs to a less privileged caller (`getauxval(AT_SECURE)`
on Linux, `issetugid()` on macOS, `/proc/self/auxv` natively). No issuer takes an address from the
environment or a file: a deployment that keeps its peers in a configuration file passes them as
arguments, where `ps` and the audit see them.

**C9. The audit counts operator addresses.** Each `host_arg_address()` call is reported as
`warning[AUDIT]: network address chosen by the operator: host_arg_address(0)`, in every build.
Unlike `trust()`'s audit warning, `--release` does not turn it into an error, because taking a
peer from the operator is the intended way for a deployable program to be configured; the line
is there so that a reviewer, or a script over the build log, counts every such site.

**C10. No host names, so no DNS rebinding.** There is no resolver in either runtime, and a
`NetAddress` is an IP literal. The address the checker or the runtime classified is the socket
address the authority holds and connects to for its whole life; nothing is looked up again. When
names are added (decision N3) the same holds if resolution is itself an issuer in `main` that
classifies and pins each resolved address in the authority.

**C11. Five listed metadata and credential endpoints are never granted.** On `main` the IPv4
link-local range, `169.254.0.0/16` (where AWS, Azure, GCP and OpenStack serve metadata over IPv4),
is never granted, and neither is Oracle Cloud's `192.0.0.192` (`192.0.0.0/24`). Five more
addresses sit inside classes that are granted, and are now in no class, on all three
implementations:

| Address | Service | Class it was in |
|---|---|---|
| `fd00:ec2::254` | AWS instance metadata (IPv6) | `fc00::/7`, `"private"` |
| `fd00:ec2::23` | AWS EKS Pod Identity Agent (IPv6) | `fc00::/7`, `"private"` |
| `fd20:ce::254` | GCP metadata (IPv6) | `fc00::/7`, `"private"` |
| `100.100.100.200` | Alibaba Cloud metadata | `100.64.0.0/10`, `"private"` |
| `168.63.129.16` | Azure host endpoint | `"public"` |

These are exactly the addresses enforced; no other metadata or credential endpoint is known to
the checker or the runtimes, and an exact address is refused, not its neighbours. Decision N2.

**C12. Literals anywhere, authority only in `main`.** `net_address` confers nothing, so a library
may hold its default relay as a literal and export it; only `main` or a test turns it into an
authority. This differs from the paths design's D2 (no literal root, even in `main`): a literal
root of `/` is the whole file system, while a literal address is one peer with a fixed class.

## 4. Why it is sound

**Claim.** Every socket address a Capstan program connects to was either written as a literal in
its source, where the compiler classified it, or given to the process as one of its command-line
arguments, outside a set-ID process.

1. Only the four network issuers make an authority, and each takes its peer as a `NetAddress`
   (the checker's signatures; `tcp_connect` and `udp_open` connect only to their authority's
   socket address, which no builtin changes).
2. Only `net_address` and `host_arg_address` make a `NetAddress`. It is a host type: the program
   cannot construct, convert, compare or inspect one (SPEC "Types", the host-handle rules), and
   `mismatch()` refuses every other type where one is expected, with CWE-918.
3. `net_address` takes only a literal (`N_STR`), so its value is in the source; `host_arg_address`
   takes an `int`, so its value is `argv[i + 1]`.
4. Type soundness carries a `NetAddress` unchanged through helpers, generics, closures, struct
   fields, lists, maps and optionals (SINK-TYPES-V0.1 section 5).

| Route on `main` | Why it does not reach an issuer now |
|---|---|
| a computed `string` (R1's `escape_c`, R2's digits, `+`, `$"..."`, a `const string`) | no `string` converts to `NetAddress`: CWE-918 at the argument |
| `Tainted` from a request, a file or the network | the same |
| an `int` port from input | there is no port parameter; the port is inside the `NetAddress` |
| a generic `T` or closure returning `string` | its instance has type `string`: the same |
| a struct field of type `string` | the same |
| `net_address(s)` with a computed `s` | `net_address` takes a literal only: CWE-918 |
| `host_arg_address(i)` with input-chosen `i` | it is callable only in `main` or a test, and picks among the operator's own arguments; the audit lists the call |

What is left to trust: the three parsers agree (tested, C3); the class tables are right (the
existing issue test, extended to the metadata addresses); the runtime keeps `argv` intact.

## 5. What changes

### 5.1 File by file

| File | Change |
|---|---|
| `compiler/ast.cap` | `NetAddress` is a host type name |
| `compiler/checker.cap` | `net_address`, `host_arg_address`; the four issuers take `(NetAddress, int, int, "reach")`; the literal grammar and classes (`na_*`); `mismatch()` reports CWE-918 for a `NetAddress` expected; `host_close()` refuses a `NetAddress` |
| `compiler/codegen.cap`, `compiler/native.cap` | the two new builtins' runtime names (`rt_net4_` forms in a `--net-ipv4` native build) |
| `runtime/capstan_rt.h` | `CAP_HK_NET_ADDRESS`; `cap_net_address`, `cap_host_arg_address`; the issuers take one; the metadata exclusions |
| `lib/native/rt.cap` | the same |
| `lib/net/address.cap` (new) | `NetChoice`, `net_pick` |
| `tests/net/` | the issue, TCP, UDP and sealed tests take their peer from the command line; `address.cap`/`address.py` check the three parsers agree and `net_pick` |
| `tests/reject/`, `tests/diagnostics/` | one reject test per route of section 4; the existing ones restated |
| `tests/cwe/atlas.py` | CWE-918: "reject", restated (section 5.3) |
| `docs/SPEC.md` | the network rows |

Stage 0 (`bootstrap/capstan0.py`) runs no network code and has no network builtins; nothing
changes there. A program using them under stage 0 is refused as before ("unknown function").

### 5.2 The size of the breakage

Every call site of the issuers on `main` at `9f2a52c1`, in `*.cap`: 44 calls in 12 files, all in
`tests/`. None in `lib/`, `tools/`, `examples/`, `compiler/` or the Aldis, Shroud and Schooner
trees: `lib/net/sealed.cap` receives authorities, it never issues them.

| File | Calls | Migration |
|---|---|---|
| `tests/net/issue.cap` | 11 | the class table moves to the command line (`host_arg_address`), driven by `tests/net/address.py`, which also runs every text through the checker |
| `tests/net/tcp4_client.cap` | 22 | its IPv4 class table moves to `address.py`; two literals and the operator's peer remain |
| `tests/net/tcp_client.cap`, `udp_client.cap` | 1 each | `host_arg_address(1)`; the harness passes `[::1]:PORT` (or `127.0.0.1:PORT`) |
| `tests/net/sealed.cap` | 2 | `host_arg_address(0)`, `(1)` |
| `tests/reject/net_*.cap` (5), `tests/diagnostics/net_*4_not_in_build.cap` (2) | 7 | `net_address(...)` literals |

The Python harnesses (`tcp_client.py`, `udp_client.py`, `sealed.py`; 9 textual references) change
how they make the IPv4 variant and pass `[::1]:PORT` or `127.0.0.1:PORT` instead of a port.
New: `tests/net/address.py`, `tests/net/pick.cap`, and fifteen reject tests and one diagnostic
test, one per route of section 4.

### 5.3 The atlas

CWE-918 is recorded as "absent" (no HTTP client), which overclaims since the network client
landed: R1 and R2 are SSRF in the CWE's own terms (the program sends a request to a peer the input
chose). It becomes "reject": `host_tcp` given an address from `args()` is `error[CWE-918]`, with
the note that the class rule and the operator issuer remain, and that which literal the input
selects is the program's logic.

## 6. What is not promised

1. **The operator named the right peer.** An operator who passes the metadata address of a
   different cloud is refused only if it is in section C11's list.
2. **Metadata reached through translation.** NAT64 with a network-specific prefix (RFC 6052,
   section 2.2) maps IPv4 into a prefix the network operator chooses, often inside `2000::/3`,
   so the address that reaches `169.254.169.254` (or any private IPv4 address) looks public.
   The well-known prefixes `64:ff9b::/96` and `64:ff9b:1::/48` are never granted, but a
   network-specific prefix cannot be recognised without knowing it, so this is not closed. The
   same holds for any translator or proxy on the path.
3. **The peer is who it says.** That is the sealed layer's job (`lib/net/sealed.cap`), not the
   address's.
4. **Bytes on an authorised connection.** `tcp_send` and `udp_send` take `Bytes` (since 25 December 2026), never
   text, and only `lib/net/` should call them (SINK-TYPES-V0.1, inventory row "tcp_send, udp_send bytes";
   limit 2). An HTTP request target or header built from input is the protocol library's sink type,
   to be designed with the first protocol library.
5. **`host_display()`** connects to the Unix socket the session names in `$WAYLAND_DISPLAY` and
   `$XDG_RUNTIME_DIR`. That is the session's designation of its display, issued in `main`; it is
   not a network address and is unchanged.

## 7. Decisions asked of David

S4 is implemented as recorded. These go beyond it; each is implemented as recommended.

| | Question | Options | Recommendation |
|---|---|---|---|
| N1 | Is the port part of the address? | (a) one `NetAddress` of address and port; (b) an address type and a free `int` port; (c) a port type | (a): a port chosen by input chooses the service (section 1). Implemented |
| N2 | Metadata and credential endpoints inside granted classes (`fd00:ec2::254`, `fd00:ec2::23`, `fd20:ce::254`, `100.100.100.200`, `168.63.129.16`)? | (a) never granted, like `169.254.0.0/16`; (b) leave them to `reach` | (a). A program that truly needs one would get its own issuer, reviewed as such. Implemented |
| N3 | Host names | (a) none in v0.1 (IP literals only, as the runtime is today); (b) literal names resolved at issue, each result classified and pinned in the authority | (a) now; (b) when a protocol needs it, as an issuer in `main`, so rebinding stays closed (C10) |
| N4 | Operator addresses: from the command line only? | (a) `host_arg_address(i)` only; (b) also from the environment or a configuration file | (a), as the paths design's C12: a configuration file's text is `Tainted` and is exactly what S4 refuses. Implemented |

## 8. Prior art

- RFC 3986 section 3.2.2 (bracketed IPv6 literals in an authority), RFC 5952 (canonical IPv6 text).
- OWASP, *Server-Side Request Forgery Prevention Cheat Sheet*: allow-lists of address and port,
  never deny-lists; refuse redirects and re-resolution.
- Capsicum and CloudABI: network access as a capability granted at start, not a name looked up by
  the program.
