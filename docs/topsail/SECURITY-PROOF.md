# What the proof of Topsail's requests and answers claims

**Status:** proved for the source of `request.cap`, `answer.cap` and `route.cap` in `lib/topsail/`: 53 functions, 278 different
statements. No server is built or claimed.

For every sequence of bytes a visitor can send, in any pieces:

| Claim | What is proved | What it rules out |
|---|---|---|
| **TP-1, it always answers** | none of the checks that Capstan makes as it runs can fail: no position outside its bytes, no overflow, no value outside a byte | a request that stops the server (CWE-248, 617), or that would read or write outside if a run-time check were missing (CWE-125, 787, 190) |
| **TP-2, no more than was agreed** | a line is at most 8 KiB, the head at most 32 KiB, and the body never longer than the limit the server gave when it opened the reader | a request that fills memory (CWE-400, 770, 789) |
| **TP-3, it ends** | every loop ends, and no function calls itself | a request that keeps the server busy for ever (CWE-835) |
| **TP-4, it reaches nothing** | the reader uses only its arguments: no file, line, clock or printing | a request that does something by being read |
| **TP-5, a refusal is a refusal** | the number to answer with is always from 400 to 505 | a refused request that is answered as if it were right |

For every answer that a program can make, of any size: TP-1, TP-3 and TP-4 hold for making it and for writing it, and for matching a path with a route's pattern. A body is
at most 16 MiB, a place to go at most 8,000 bytes, and the number is always from 200 to 505.

## What is tested, and not proved

That the reader refuses the right requests is tested, not a theorem: `tests/topsail/request.py` sends every kind of
request in [THREAT-MODEL.md](THREAT-MODEL.md)'s first table, whole and in pieces. So is that nothing is given before
the request is whole. Beside h11, a reader that shares nothing with it, 300 requests were read the same, and of 3,000
damaged ones none was let through that h11 read differently (`tests/topsail/against.py`, run by hand).

That an answer says what it should is tested too: `tests/topsail/answer.py` reads each kind back with Python's own HTTP reader
and compares every header, with names and text chosen to break out of them.

That a request reaches its own route and no handler runs for a visitor who is refused is tested (`tests/topsail/routes.py`), as are
13 changes that must not compile (`tests/topsail/refused.py`). The function that the compiler writes is not proved.

How many headers, fields and names there can be follows from checks that are read and tested, not from a statement of its own.

## What is left out

How long a visitor may take, how many may come at once, TLS and sign-in: none is built. TP-1 takes for
granted that there is memory for the buffers, and that `Html` and `JsonText` are what the language says they are.

## How it is proved, and what is trusted

As the network library is ([docs/net/SECURITY-PROOF.md](../net/SECURITY-PROOF.md) says it in full), with the same reader of source
and the same proof kernel: `tools/hol_topsail_check.py` writes the statements into `lib/hol/topsail_checks.cap`,
`lib/hol/topsail_tests.cap` has the kernel prove every one, and `tests/hol_topsail_mutants.py` breaks them in 33 ways,
each of which must be refused. Trusted: that the statements are the right ones, Capstan's compiler and runtime, the C
compiler where one is used, and the processor.
