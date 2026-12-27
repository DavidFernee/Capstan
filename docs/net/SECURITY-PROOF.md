# What the network library's security proof claims

**Status:** the claims are written, and the table at the end says which are proved, and for what. Nothing
is claimed for a part that is not in the table.

David, 27 December 2026: "We do need to finish the network library in Capstan... No vulnerabilities are
allowed, so it will be fun to write and prove that stack..."

A network vulnerability is something sent to a machine that makes it do anything other than take the
message or refuse it: run code, change or reveal memory, stop, use up the machine, or believe the wrong
sender. The proof is about everything that can be sent, not about what was tried.

## The parts

| Part | File | What it does |
|---|---|---|
| Packets | `lib/net/packet.cap` | Ethernet, IPv6, UDP, TCP's headers, finding a neighbour on the wire |
| Connections | `lib/net/tcp.cap` | TCP, for the side that calls; no program can be called |
| Names | `lib/net/names.cap` | the DNS question for a name's IPv6 addresses, and its answer |
| Certificates | `lib/net/certificate.cap` | whether a chain of certificates belongs to a host, now, under a root |
| TLS | `lib/net/tls.cap` | TLS 1.3, for the side that calls |
| Web requests | `lib/net/http.cap` | HTTP/1.1 requests and answers |
| A request and its answer | `lib/net/exchange.cap` | the parts above joined, over packets, for a machine that has no other TCP: port 443, public addresses |
| Keys | `lib/net/tls_keys.cap` | the way to Seachest, which keeps every key; **outside the proof** |
| A client for Linux | `lib/net/https.cap` | the same parts over the machine's own TCP; **outside the proof** |
| Schooner's network program | `kernel/network_stack.cap` | carries programs' requests to the sites the plan gives them; **outside the proof** |
| Roots | `lib/net/roots.cap` | 38 authorities from Mozilla's list, those with P-256 or P-384 keys |

What cannot be said with the library: IPv4, plain HTTP, a server, TLS before 1.3, any cipher but
AES-256-GCM with SHA-384, an RSA certificate, a certificate that is let through although it is wrong, or
TLS data sent before the server is known. There is no setting for any of them.

## The claims

For every sequence of bytes that arrives, in any pieces and at any time:

| Claim | What is proved | What it rules out |
|---|---|---|
| **NP-1, it always answers** | none of the checks that Capstan makes as it runs can fail: no position outside its bytes, no overflow, no division by zero, no bad shift, no value outside a byte | a message that stops the program (CWE-617, 248), or that would read or write out of bounds (CWE-125, 787) even if a run-time check were missing; integer overflow (CWE-190) |
| **NP-2, no more than was agreed** | what a connection keeps stays within fixed limits, whatever is sent | a sender that fills memory (CWE-400, 770, 789) |
| **NP-3, it ends** | each call takes a bounded number of steps, and a sender that never says anything useful is cut off | a message that keeps the machine busy for ever (CWE-835) |
| **NP-4, it reaches nothing** | the parts use only their arguments: no file, line, clock, device or printing. Time is given to them | a message that sends anything out by itself |
| **NP-5, nothing before the checks** | TLS gives the program no byte, and takes none from it, until the certificates, the signature and the server's Finished were each marked right | a site that is believed before it is known (CWE-295, 287, 322) |

## What the claims leave out

- **What is said by the right site.** A site that is what it says can still say something false or harmful.
- **The mathematics.** That P-384, ML-KEM-1024, AES-256-GCM and SHA-384 cannot be broken is assumed. So is
  Seachest's use of them, which its own tests check; it is not proved.
- **The authorities.** If one of the 38 roots, or anyone it trusts, gives a certificate for a site to
  someone else, that certificate is right. The library looks at no list of withdrawn certificates and asks for no
  proof that a certificate was made public (Certificate Transparency). Where Mozilla trusts a root only for
  certificates issued before some date, that date is not in the list the roots come from.
- **The date.** It is given by the caller. With a wrong one, an old certificate can pass.
- **Timing, sizes and who talks to whom.** Someone who watches the line sees the addresses, the site's name (it is
  sent in the clear, as in every TLS 1.3 without encrypted hello), when, and how much. Secrets are kept in Seachest,
  which is written to take the same time whatever they are, and that is tested, not proved.
- **A line that is cut.** Anyone on the way can stop a conversation. The library says "cut short" and never takes
  part of an answer for the whole.
- **Names.** An answer to a plain DNS question can be forged. The certificate is what makes a site
  sure, so a wrong address gives a refusal, never another site's page. DNSSEC is not checked.
- **Behaving wrongly without harm.** A connection could be slow, or refuse something that is right, and meet
  NP-1 to NP-5. That is tested against other people's software, not proved.
- **Everything underneath:** the tool that reads the source into logic, Capstan's compiler and runtime, the C
  compiler where one is used, the processor, and on Linux the machine's own TCP.

So what may be said is: *no message from the network can make these parts fail, grow without limit, run for
ever, or hand a program anything before the site's checks were passed, if the compiler, Seachest and
the processor are right.*

## How it is proved

As Halyard's decoders are ([SECURITY-PROOF.md](../media/SECURITY-PROOF.md) says it in full), with the same
reader and the same proof kernel:

1. `tools/hol_net_check.py` reads the source, follows every path, and for every operation that could fail
   writes down one statement: from what is known there, it cannot. The statements are in `lib/hol/net_checks.cap`.
2. `lib/hol/net_tests.cap` has the kernel prove every one. A statement that cannot be proved fails the test.
3. What is true of a connection between calls is written beside its struct (`always`), and shown to hold
   when it is made and after every change. The structs are `opaque`, so no other code can make or change one.
4. `tests/hol_net_mutants.py` breaks the library on purpose in 71 ways, one at a time. Each must be refused.

**What is trusted.** The kernel checks the statements, not that they are the right ones: that is the reading.
For `tls_keys.cap` the reading takes what its notes promise as given (how long what comes back can be), since
Seachest is written in a wider part of the language than the reading knows.

## Where it stands

"Proved" is for the source: 142 functions, 1,226 different statements.

| Part | NP-1 | NP-2 | NP-3 | NP-4 | NP-5 |
|---|---|---|---|---|---|
| Packets | proved | proved | proved | by the reading | - |
| Connections (TCP) | proved | proved | proved, for each call | by the reading | - |
| Names | proved | proved | proved | by the reading | - |
| Certificates | proved | in part | proved | by the reading | - |
| TLS | proved | proved | proved, for each call | by the reading | in part |
| Web requests | proved | in part | proved, for each call | by the reading | - |
| A request and its answer | proved | proved | proved, for each call | by the reading | - |
| Keys, the Linux client, Schooner's program, the roots | not proved | not proved | not proved | not proved | not proved |

- **NP-1** takes for granted that there is memory for the buffers.
- **NP-2, in part.** Every buffer has a proved limit. How many headers and certificates a list holds follows from
  the limit on what they are read from, and is not a statement of its own.
- **NP-3.** Proved: every loop ends, and no function calls itself. How long a sender can go on is bounded by counts
  (tries, empty records, new keys, the length of a conversation), and those limits are proved to hold. Not proved: a
  number of steps for each byte.
- **NP-5, in part.** Proved: bytes are kept for the program only while the connection is marked open, and it is
  marked open only when the three marks for certificates, signature and Finished are set. That each mark is set after
  its check said yes, and that the check is right, is a few lines of `tls.cap` and `certificate.cap` which are read
  and tested, not a theorem.

## Tested so far

All against programs on the same machine, never against anyone else's.

- **Packets:** 300 segments, 300 datagrams and the neighbour answer agree with scapy, both ways.
- **Names:** 300 answers agree with dnspython.
- **TCP:** against gVisor's TCP, up to 200,000 bytes there and back, and with 5% and 15% of all packets lost.
  Recovery is slow (30 seconds for 30,000 bytes at 15%), because pieces that come out of order are not kept.
- **TLS:** against OpenSSL and Go, on all three key exchanges, one of which resists a quantum computer
  (SecP384r1MLKEM1024). About 20 wrong certificates and servers are refused, each for its reason. 60 conversations with
  one bit changed were never believed.
- **Whole pages on Linux:** five from Python's own HTTPS server come as they were sent, up to 200,000 bytes, and four wrong
  ones are refused (`tests/net/page.py`).
- **Whole pages on Schooner:** a program asks for them through the network program and the card's, on QEMU's ARM board; the other
  end is a router, a directory of names and five sites in the test (`tests/helm/internet.py`, which is in the test suite). Answers of up
  to 120,000 bytes come as they were sent, with one frame in 13 lost and forged or damaged ones between.
- **Seachest's part:** against a server written from the standards in `tests/seachest/tls/check.py`.
- **Web answers:** 300 agree with h11; 3,000 damaged ones never stopped the parser.
- **Roots:** all 38 agree with the `cryptography` package's reading of the certificates.

`tests/net/against.py`, `tls.py`, `http.py`, `page.py` and `roots.py` need those programs, so they are run by hand and are not in
the test suite.

## Standards

[TLS 1.3, RFC 9846](https://www.rfc-editor.org/rfc/rfc9846.html);
[the hybrid key exchange](https://datatracker.ietf.org/doc/html/draft-ietf-tls-ecdhe-mlkem-03);
[certificates, RFC 5280](https://www.rfc-editor.org/rfc/rfc5280.html) and
[names in them, RFC 9525](https://www.rfc-editor.org/rfc/rfc9525.html);
[TCP, RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html);
[IPv6, RFC 8200](https://www.rfc-editor.org/rfc/rfc8200.html);
[HTTP/1.1, RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html).
