# RFC: the key that seals Schooner's saves on a Mac

**Status:** draft for David. Nothing here is built. The virtual machine can keep Schooner's storage in a file
(`tools/schooner_mac/flash.c`), but only the storage test's image uses it, with a key that is written in that test.

Every save is sealed, and the first key has to come from outside Schooner ([storage RFC](RFC-schooner-storage.md) §5): 256
bits, drawn once on the machine where Schooner runs. Without it there is no storage, and no setting changes that. It is
never in an image, in the storage file or beside it.

## Where macOS can keep it

| | Who can read the saves if they copy the storage file | What it needs |
|---|---|---|
| **A. The login keychain** | Nobody without David's login. A program running as David can ask for the key, and macOS then asks David. | A new item in David's keychain. The board is signed without a name, so we expect macOS to ask again after each new version of it. |
| **B. A key in the Mac's Secure Enclave** that wraps Schooner's key | Nobody, on any other machine, even with David's login | Apple's engineers say that using it needs [a registered App ID and a provisioning profile](https://developer.apple.com/forums/thread/728150), so an Apple developer account and a signature with David's name |
| **C. A file that only David's account may read** | Whoever can read that file: every program that runs as David, and every backup | Nothing |

**Proposal:** B for anything that David would keep real work in, and A until there is a developer account. C is not offered: it would
be a key lying beside what it locks. Both A and B change what the Mac keeps for David, so **each is David's decision**, and
the first start would say what it is about to do.

What is not known yet: how often macOS asks under A, which has to be tried on the Mac.

## How it reaches the kernel

The board asks macOS for the key before the machine starts, and answers one firmware call with it, **once**. After that the
call is refused until the next start. The kernel makes that call before any program runs, gives the words to the storage
program (`start_with_key` in `kernel/helm/live.cap`) and overwrites its own copy. No other program can make a firmware
call. If macOS refuses the key, the board says so and starts nothing: it never falls back to another key.

An exchange that only macOS and the kernel see still passes through the board, which is C and trusted as firmware is.

## What would show that it works

1. A start without the key, or with macOS's answer refused, ends before any program runs.
2. A second firmware call is refused, and so is one from a program.
3. The storage file, moved to another machine or read with another key, gives nothing (`tests/helm/storage.py` does the
   second already).
4. The key is not in the storage file, the image, or what the board prints.
